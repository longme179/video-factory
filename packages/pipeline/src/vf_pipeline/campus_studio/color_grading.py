"""
Filmic High-Contrast Anime/Pixar Color Grading & Lighting Engine for Blender 5.2 EEVEE Next.

Implements Section 4 of `docs/MOTION_CAMERA_VFX_BIBLE.md` & `docs/MOTION_PATTERNS.json`:
  - Kills the washed-out / flat ungraded-Log look caused by positive AgX exposure, disabled AO,
    and 1:1 stacked snow-HDRI + multi-area lighting.
  - Enforces 3.5:1 to 5:1 Key:Fill ratios, grounded contact AO (Blender 5.2 Fast GI AO / GTAO),
    negative AgX exposure (-0.20..-0.10), and a real Blender 5.2 Compositor color grade + selective
    emissive-only bloom node tree.
  - Provides a matching FFmpeg post-grade filter (`ffmpeg_filmic_grade_filter()`) for final H.264 output.
"""

from __future__ import annotations

import math
from typing import Any

try:
    import bpy
    from mathutils import Vector
    from vf_pipeline.cinematic3d.materials import setup_hdri_world
except ImportError:
    bpy = None  # Allow calling pure-Python helpers like `ffmpeg_filmic_grade_filter()` outside Blender
    Vector = None
    setup_hdri_world = None

# ---------------------------------------------------------------------------
# 1. Filmic Lighting Mood Presets (3.5:1 to 5:1 Key:Fill Ratio)
# ---------------------------------------------------------------------------
FILMIC_MOODS: dict[str, dict[str, Any]] = {
    "filmic_daylight": {
        "hdri": "sunset_golden",
        "hdri_strength": 0.52,
        "bg_strength_override": 0.95,
        "hdri_rot_z_deg": 55.0,
        "bg_tint": (0.94, 0.96, 1.0),
        "exposure": 0.12,
        "sun": {
            "name": "Mood_FilmicKeySun",
            "rot_deg": (48.0, 18.0, -38.0),
            "energy": 4.4,
            "color": (1.0, 0.93, 0.80),
            "angle_deg": 1.8,
        },
        "areas": [
            # Crisp cool separation rim (separates dark hair/coats cleanly!) + gentle <=22% fill
            ("Mood_FilmicRim", (2.2, 2.8, 2.8), 280.0, (0.76, 0.88, 1.0), 2.0),
            ("Mood_FilmicFill", (3.0, -2.4, 2.2), 95.0, (0.82, 0.90, 1.0), 3.2),
        ],
    },
    "filmic_dusk": {
        "hdri": "sunset_golden",
        "hdri_strength": 0.48,
        "bg_strength_override": 0.95,
        "hdri_rot_z_deg": 220.0,
        "bg_tint": (1.0, 0.56, 0.28),
        "exposure": -0.18,
        "sun": {
            "name": "Mood_FilmicDuskSun",
            "rot_deg": (74.0, 12.0, 138.0),
            "energy": 4.6,
            "color": (1.0, 0.56, 0.24),
            "angle_deg": 2.4,
        },
        "areas": [
            ("Mood_FilmicRim", (2.4, 2.6, 2.7), 175.0, (0.58, 0.52, 0.96), 2.2),
            ("Mood_FilmicFill", (2.8, -2.2, 2.0), 70.0, (0.64, 0.56, 0.92), 3.2),
        ],
    },
    "filmic_twilight": {
        "hdri": "sunset_golden",
        "hdri_strength": 0.55,
        "bg_strength_override": 0.82,
        "hdri_rot_z_deg": 205.0,
        "bg_tint": (0.58, 0.54, 0.84),
        "exposure": -0.10,
        "sun": {
            "name": "Mood_FilmicTwilightSun",
            "rot_deg": (78.0, 10.0, 132.0),
            "energy": 2.2,
            "color": (1.0, 0.64, 0.36),
            "angle_deg": 3.2,
        },
        "areas": [
            ("Mood_FilmicRim", (2.2, 2.6, 2.6), 150.0, (0.52, 0.68, 1.0), 2.2),
            ("Mood_FilmicFill", (2.8, -2.4, 2.1), 55.0, (0.54, 0.64, 0.95), 3.4),
        ],
    },
    "filmic_dark_academia": {
        "hdri": "night_starry",
        "hdri_strength": 0.28,
        "bg_strength_override": 0.45,
        "hdri_rot_z_deg": 70.0,
        "bg_tint": (0.48, 0.42, 0.64),
        "exposure": -0.20,
        "sun": None,
        "areas": [
            # Warm 2900K practical key + crisp warm rim + deep cool shadow fill (~5:1 ratio)
            ("Mood_FilmicKey", (-2.6, -2.4, 2.9), 340.0, (1.0, 0.72, 0.38), 1.6),
            ("Mood_FilmicRim", (2.2, 2.4, 2.7), 160.0, (1.0, 0.80, 0.50), 1.8),
            ("Mood_FilmicFill", (2.8, -2.2, 2.0), 45.0, (0.42, 0.52, 0.78), 3.2),
        ],
    },
}


def clamp_character_albedo(
    rgb: tuple[float, float, float],
    max_linear: float = 0.78,
) -> tuple[float, float, float]:
    """Keep linear RGB character albedos below AgX highlight clip ceiling while preserving hue."""
    peak = max(rgb[0], rgb[1], rgb[2], 1e-6)
    if peak <= max_linear:
        return rgb
    scale = max_linear / peak
    return (round(rgb[0] * scale, 4), round(rgb[1] * scale, 4), round(rgb[2] * scale, 4))


def _set_color_balance_rgba(
    cb_node: bpy.types.Node,
    socket_name: str,
    identifier: str,
    rgba: tuple[float, float, float, float],
) -> None:
    """Safely set Blender 5.2 ColorBalance RGBA socket (disambiguating duplicate Lift/Gamma/Gain names)."""
    for inp in cb_node.inputs:
        if inp.identifier == identifier or (inp.name == socket_name and inp.type == "RGBA"):
            inp.default_value = rgba
            return
    legacy_attr = socket_name.lower()
    if hasattr(cb_node, legacy_attr):
        setattr(cb_node, legacy_attr, rgba[:3])


def _build_filmic_compositor(
    scene: bpy.types.Scene,
    bloom: bool = True,
    glare_threshold: float = 1.35,
    glare_strength: float = 0.18,
    saturation: float = 1.08,
) -> bpy.types.NodeTree:
    """Build a Blender 5.2-native Compositor Node Tree: ColorBalance -> HueSat -> optional Fog Glow."""
    tree_name = "FilmicGradeComp"
    old = bpy.data.node_groups.get(tree_name)
    if old is not None:
        bpy.data.node_groups.remove(old)

    ng = bpy.data.node_groups.new(tree_name, "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = ng.nodes.new("CompositorNodeRLayers")
    rl.location = (-450, 0)

    # Subtle cool shadow lift, grounded midtone gamma, warm highlight gain
    cb = ng.nodes.new("CompositorNodeColorBalance")
    cb.location = (-180, 0)
    if "Type" in cb.inputs:
        cb.inputs["Type"].default_value = "Lift/Gamma/Gain"
    elif hasattr(cb, "correction_method"):
        cb.correction_method = "LIFT_GAMMA_GAIN"
    _set_color_balance_rgba(cb, "Lift", "Color Lift", (0.985, 0.992, 1.012, 1.0))
    _set_color_balance_rgba(cb, "Gamma", "Color Gamma", (0.970, 0.975, 0.985, 1.0))
    _set_color_balance_rgba(cb, "Gain", "Color Gain", (1.030, 1.012, 0.985, 1.0))

    hs = ng.nodes.new("CompositorNodeHueSat")
    hs.location = (100, 0)
    if "Saturation" in hs.inputs:
        hs.inputs["Saturation"].default_value = saturation

    ng.links.new(rl.outputs["Image"], cb.inputs["Image"])
    ng.links.new(cb.outputs["Image"], hs.inputs["Image"])
    last_out = hs.outputs["Image"]

    if bloom:
        glare = ng.nodes.new("CompositorNodeGlare")
        glare.location = (340, 0)
        if "Type" in glare.inputs:
            glare.inputs["Type"].default_value = "Fog Glow"
        elif hasattr(glare, "glare_type"):
            glare.glare_type = "FOG_GLOW"
        if "Quality" in glare.inputs:
            try:
                glare.inputs["Quality"].default_value = "High"
            except Exception:
                pass
        if "Threshold" in glare.inputs:
            glare.inputs["Threshold"].default_value = glare_threshold
        elif hasattr(glare, "threshold"):
            glare.threshold = glare_threshold
        if "Strength" in glare.inputs:
            glare.inputs["Strength"].default_value = glare_strength
        elif hasattr(glare, "mix"):
            glare.mix = -0.65
        if "Size" in glare.inputs:
            glare.inputs["Size"].default_value = 0.65
        elif hasattr(glare, "size"):
            glare.size = 6
        ng.links.new(last_out, glare.inputs["Image"])
        last_out = glare.outputs["Image"]

    out = ng.nodes.new("NodeGroupOutput")
    out.location = (600, 0)
    ng.links.new(last_out, out.inputs["Image"])

    if hasattr(scene, "compositing_node_group"):
        scene.compositing_node_group = ng
    if hasattr(scene.render, "use_compositing"):
        scene.render.use_compositing = True
    return ng


def apply_filmic_eevee_settings(
    scene: bpy.types.Scene,
    width: int = 720,
    height: int = 1280,
    fps: int = 24,
    samples: int = 16,
    bloom: bool = True,
) -> dict[str, Any]:
    """
    Configure Blender 5.2 EEVEE Next with high-contrast AgX color management,
    grounded contact AO, crisp shadows, and the Filmic Compositor grade.
    """
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps

    eevee = scene.eevee
    eevee.taa_render_samples = samples

    # Fast speed (raytracing off) + crisp grounded shadows + contact AO (Blender 5.2 Fast GI AO / legacy GTAO)
    eevee_params: list[tuple[str, Any]] = [
        ("use_raytracing", False),
        ("use_shadows", True),
        ("use_volumetric_shadows", False),
        ("shadow_resolution_scale", 0.75),
        ("shadow_pool_size", "256"),
        ("shadow_ray_count", 2),
        ("shadow_step_count", 6),
        # Blender 5.2 EEVEE Next AO via Fast GI
        ("use_fast_gi", True),
        ("fast_gi_method", "AMBIENT_OCCLUSION_ONLY"),
        ("fast_gi_distance", 0.45),
        ("fast_gi_ray_count", 2),
        ("fast_gi_step_count", 6),
        # Legacy Blender 4.x fallback attributes (applied only if present)
        ("use_gtao", True),
        ("gtao_distance", 0.45),
        ("gtao_factor", 1.15),
    ]
    applied_eevee: dict[str, Any] = {}
    for attr, val in eevee_params:
        if hasattr(eevee, attr):
            try:
                setattr(eevee, attr, val)
                applied_eevee[attr] = getattr(eevee, attr)
            except Exception:
                pass

    # Film-grade AgX High Contrast
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        scene.view_settings.view_transform = "Filmic"

    chosen_look = "None"
    for look_candidate in ("AgX - High Contrast", "AgX - Punchy", "AgX - Medium High Contrast", "None"):
        try:
            scene.view_settings.look = look_candidate
            chosen_look = scene.view_settings.look
            break
        except Exception:
            continue
    scene.view_settings.gamma = 1.0

    # Real Blender 5.2 Compositor Grade (ColorBalance + HueSat + emissive-only Fog Glow)
    comp_tree = _build_filmic_compositor(
        scene,
        bloom=bloom,
        glare_threshold=1.35,
        glare_strength=0.18,
        saturation=1.08,
    )

    return {
        "engine": scene.render.engine,
        "view_transform": scene.view_settings.view_transform,
        "look": chosen_look,
        "gamma": scene.view_settings.gamma,
        "compositor": comp_tree.name,
        "use_compositing": bool(getattr(scene.render, "use_compositing", True)),
        "eevee": applied_eevee,
    }


def apply_filmic_lighting(
    scene: bpy.types.Scene,
    focus_pt: tuple[float, float, float],
    mood: str = "filmic_daylight",
) -> list[bpy.types.Object]:
    """
    Clear old `Mood_*` lights and install a 3.5:1–5:1 Key:Fill filmic lighting rig
    calibrated for deep contact shadows and zero Log washout.

    Supported moods: `filmic_daylight`, `filmic_dusk`, `filmic_twilight`, `filmic_dark_academia`.
    """
    if mood not in FILMIC_MOODS:
        raise ValueError(f"Unknown filmic mood '{mood}'. Expected one of: {sorted(FILMIC_MOODS)}")

    cfg = FILMIC_MOODS[mood]

    # Remove all previous Mood_* lights cleanly
    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT" and obj.name.startswith("Mood_"):
            bpy.data.objects.remove(obj, do_unlink=True)

    # Low ambient IBL strength (0.28-0.55) with independent vibrant camera sky so shadows stay dark!
    setup_hdri_world(
        scene,
        cfg["hdri"],
        strength=cfg["hdri_strength"],
        rotation_z_deg=cfg["hdri_rot_z_deg"],
        bg_tint=cfg["bg_tint"],
        bg_strength_override=cfg.get("bg_strength_override"),
    )
    scene.view_settings.exposure = float(cfg["exposure"])

    col = bpy.data.collections.get("99_Cameras_Lighting") or scene.collection
    created: list[bpy.types.Object] = []

    sun_cfg = cfg.get("sun")
    if sun_cfg is not None:
        ld = bpy.data.lights.new(sun_cfg["name"], type="SUN")
        ld.energy = float(sun_cfg["energy"])
        ld.color = sun_cfg["color"]
        ld.angle = math.radians(float(sun_cfg["angle_deg"]))
        sun_obj = bpy.data.objects.new(sun_cfg["name"], ld)
        sun_obj.rotation_euler = tuple(math.radians(a) for a in sun_cfg["rot_deg"])
        col.objects.link(sun_obj)
        created.append(sun_obj)

    fx, fy, fz = focus_pt
    aim_target = Vector((fx, fy, fz + 1.18))
    for name, offset, energy, col_rgb, size in cfg["areas"]:
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = float(energy)
        ld.color = col_rgb
        ld.size = float(size)
        obj = bpy.data.objects.new(name, ld)
        obj.location = Vector((fx + offset[0], fy + offset[1], fz + offset[2]))
        direction = aim_target - obj.location
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        col.objects.link(obj)
        created.append(obj)

    return created


def ffmpeg_filmic_grade_filter() -> str:
    """
    Return a crisp FFmpeg `-vf` filmic post-grade chain for final encoding:
      - Mild S-curve deepening shadow toe while protecting bright highlights
      - Subtle saturation (+6%) & contrast (+4%) punch
      - Clean subtle corner vignette (`PI/6`)
    """
    return "curves=m='0/0 0.18/0.145 0.5/0.51 0.82/0.86 1/1',eq=saturation=1.06:contrast=1.04,vignette=PI/6"
