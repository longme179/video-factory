"""
Phase 1 Look-Dev Checkpoint for 100% Original Series:
  "4TB OF 3AM THOUGHTS" — Cloud IT Academy (`cloud01_3am_boba`)
Pop-Mart Vinyl-Toy Chibi + Hovering LED Server-Bots + Pastel Sky IT Office
(Blender 5.2 EEVEE Next @ 1080x1920, AgX, Raytracing, Thin-Lens DOF, Bloom).
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parents[5]
SRC_DIR = REPO_ROOT / "packages" / "pipeline" / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from vf_pipeline.cinematic3d.materials import (
    MANIFEST,
    add_area_light,
    add_sun_light,
    clear_image_cache,
    create_camera,
    load_image,
    make_stylized_material,
    setup_eevee_cinematic,
    setup_hdri_world,
)
from vf_pipeline.cloud_academy.characters import (
    _capsule,
    _link,
    _sphere,
    _torus,
    build_chief_patch,
    build_mochi_intern,
    build_server_bot,
    make_cloud_decal_material,
)

OUT_DIR = REPO_ROOT / "episodes" / "cloud01_3am_boba" / "lookdev"


def reset_scene() -> bpy.types.Scene:
    clear_image_cache()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    setup_eevee_cinematic(scene, width=1080, height=1920, fps=24, samples=48, glare_threshold=1.12)
    scene.view_settings.exposure = 0.12
    return scene


def _box(
    name: str,
    size: tuple[float, float, float],
    bevel: float,
    mat: bpy.types.Material,
    location: tuple[float, float, float],
    rotation_deg: tuple[float, float, float] = (0, 0, 0),
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(size) * 0.35), segments=4, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    obj.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    obj.data.materials.append(mat)
    return _link(obj, parent)


def _ui_panel(
    name: str,
    width: float,
    height: float,
    tex_file: str,
    location: tuple[float, float, float],
    rotation_deg: tuple[float, float, float] = (0, 0, 0),
    emission_strength: float = 2.6,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    hw, hh = width / 2.0, height / 2.0
    v0 = bm.verts.new((-hw, 0, -hh))
    v1 = bm.verts.new((hw, 0, -hh))
    v2 = bm.verts.new((hw, 0, hh))
    v3 = bm.verts.new((-hw, 0, hh))
    f = bm.faces.new((v0, v1, v2, v3))
    uv_l = bm.loops.layers.uv.new("UVMap")
    for lp, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp[uv_l].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    obj.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    obj.data.materials.append(make_cloud_decal_material(tex_file, emissive=True, emission_strength=emission_strength, alpha_blend=True))
    obj.visible_shadow = False
    return _link(obj)


def _add_pastel_sky_backdrop(glitch: bool = False) -> None:
    """Dreamy Pixar-Soul / Ghibli pastel cloud sea & floating ivory sky-terrace."""
    scene = bpy.context.scene
    if glitch:
        setup_hdri_world(scene, "sunset_golden", strength=0.95, rotation_z_deg=240.0, bg_tint=(0.95, 0.45, 0.85))
    else:
        setup_hdri_world(scene, "alpine_snow", strength=1.15, rotation_z_deg=110.0, bg_tint=(1.0, 0.90, 0.86))

    # Glossy pastel ivory-marble terrace floor with soft raytraced reflections!
    floor_mat = make_stylized_material(
        "SkyMarbleFloor",
        (0.95, 0.94, 0.98) if not glitch else (0.86, 0.78, 0.94),
        roughness=0.14,
        coat=0.75,
    )
    trim_gold = make_stylized_material("SkyGoldTrim", (0.98, 0.80, 0.36), roughness=0.20, metallic=0.88)
    _box("TerraceFloor", (16.0, 22.0, 0.36), 0.08, floor_mat, (0.0, 4.0, -0.18))
    _box("FloorEdgeGold", (16.2, 0.16, 0.14), 0.03, trim_gold, (0.0, 15.0, 0.02))

    # Dreamy puffy peach-cream & lavender clouds billowing around the floating sky academy!
    c_peach = make_stylized_material(
        "CloudPeach",
        (1.0, 0.86, 0.82) if not glitch else (1.0, 0.56, 0.80),
        roughness=0.92,
        emission=(1.0, 0.78, 0.74) if not glitch else (0.95, 0.32, 0.72),
        emission_strength=0.45,
    )
    c_cream = make_stylized_material(
        "CloudCream",
        (0.98, 0.96, 1.0),
        roughness=0.94,
        emission=(0.86, 0.92, 1.0),
        emission_strength=0.35,
    )
    rng = random.Random(101)
    for i in range(34):
        cx = rng.uniform(-16.0, 16.0)
        cy = rng.uniform(12.0, 28.0)
        cz = rng.uniform(-2.5, 11.5)
        r = rng.uniform(1.4, 3.2)
        _sphere(f"PastelCloud_{i}", r, (1.55, 0.85, 0.68), c_peach if i % 2 == 0 else c_cream, (cx, cy, cz), segments=18)


def _add_server_monolith(
    name: str,
    location: tuple[float, float, float],
    rotation_deg: tuple[float, float, float] = (0, 0, 0),
    glitch: bool = False,
) -> bpy.types.Object:
    """Sleek pearl-white & mint rounded Cloud Server Rack with glowing data light bars."""
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    root.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    _link(root)

    body_mat = make_stylized_material("ServerPearl", (0.94, 0.96, 0.99), roughness=0.22, coat=0.72)
    mint_mat = make_stylized_material("ServerMint", (0.58, 0.92, 0.86), roughness=0.28, coat=0.45)
    bar_col = (1.0, 0.22, 0.62) if glitch else (0.24, 0.92, 1.0)
    bar_mat = make_stylized_material(f"ServerGlow_{glitch}", bar_col, emission=bar_col, emission_strength=6.5)

    _box(f"{name}_Cab", (1.25, 0.92, 3.3), 0.14, body_mat, (0, 0, 1.65), parent=root)
    _box(f"{name}_Frame", (1.30, 0.82, 0.22), 0.06, mint_mat, (0, 0, 3.25), parent=root)
    for bz in (0.65, 1.15, 1.65, 2.15, 2.65):
        _box(f"{name}_Bar_{bz}", (0.86, 0.06, 0.11), 0.025, bar_mat, (0, -0.46, bz), parent=root)
    return root


def _add_holo_earth(location: tuple[float, float, float], radius: float = 1.15, glitch: bool = False) -> bpy.types.Object:
    """Floating holographic NASA Earth running on the Cloud IT Academy's central pedestal!"""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=radius, location=location)
    obj = bpy.context.active_object
    obj.name = "HoloEarth"
    for p in obj.data.polygons:
        p.use_smooth = True
    mat = bpy.data.materials.new("HoloEarthMat")
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_image(MANIFEST["earth"]["earth_day.jpg"]["file"], "sRGB")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.85 if not glitch else 1.4
    bsdf.inputs["Roughness"].default_value = 0.25
    obj.data.materials.append(mat)
    obj.rotation_euler = (math.radians(18 if not glitch else 52), math.radians(0 if not glitch else 28), math.radians(-50))
    obj.visible_shadow = False

    ring_col = (1.0, 0.22, 0.68) if glitch else (0.35, 0.95, 1.0)
    ring_mat = make_stylized_material(f"HoloRing_{glitch}", ring_col, emission=ring_col, emission_strength=6.0)
    _torus("HoloOrbit1", radius * 1.32, 0.026, ring_mat, location, (72, 18 if glitch else 8, 0))
    if glitch:
        _torus("HoloOrbit2", radius * 1.48, 0.022, ring_mat, location, (28, -42, 12))
    return obj


# ---------------------------------------------------------------------------
# SHOT 01: Hero Close-Up — Mochi Slurps the Glowing 4TB 3AM Boba Pearl!
# ---------------------------------------------------------------------------
def render_shot_01() -> Path:
    scene = reset_scene()
    _add_pastel_sky_backdrop(glitch=False)
    add_sun_light("PastelSun", (48, -22, 145), energy=3.6, color=(1.0, 0.92, 0.82), angle_deg=4.0)
    add_area_light("MochiKey", (-1.8, -2.4, 2.2), (0, 0, 1.3), energy=110.0, color=(1.0, 0.96, 0.92), size=2.2)
    add_area_light("VioletBobaGlow", (0.0, -0.65, 1.05), (0.0, 0.0, 1.42), energy=28.0, color=(0.88, 0.28, 1.0), size=0.45)

    # Pastel Cloud Server Hall framing Mochi symmetrically in dreamy bokeh!
    for sx in (-3.2, -1.7, 1.7, 3.2):
        _add_server_monolith(f"Srv_{sx}", (sx, 5.2 + abs(sx) * 0.4, 0.0), (0, 0, -14 if sx > 0 else 14), glitch=False)
    _add_holo_earth((0.0, 6.2, 2.35), radius=1.15, glitch=False)
    _ui_panel("Sign3AM", 1.7, 0.85, "ui_server_3am.png", (2.05, 3.2, 2.55), (0, 0, -18), emission_strength=2.2)

    # Background cute happy Server-Bot peacefully hovering
    build_server_bot("BotBG", (-1.65, 2.5, 1.05), (0, 0, 22), screen_tex="bot_happy.png", scale=0.85, accent_color=(0.25, 0.95, 0.88))

    # Hero MOCHI slurping the glowing violet 4TB 3AM boba pearl!
    mochi = build_mochi_intern("Mochi", location=(0.0, 0.0, 0.0), rotation_z_deg=4.0, face_tex="mochi_slurp_glitch.png", hold_boba=True)
    mochi["head"].rotation_euler = (math.radians(-4), math.radians(3), math.radians(-5))

    cam = create_camera("Cam_01", (-0.28, -3.15, 1.46), (0.02, 0.0, 1.28), lens_mm=52.0, fstop=2.2)
    scene.camera = cam
    out = OUT_DIR / "01_mochi_boba_slurp.png"
    scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    return out


# ---------------------------------------------------------------------------
# SHOT 02: Anti-Gravity Glitch Chaos — Furious Chief Patch & 404 Server-Bots!
# ---------------------------------------------------------------------------
def render_shot_02() -> Path:
    scene = reset_scene()
    _add_pastel_sky_backdrop(glitch=True)
    add_sun_light("GlitchSun", (52, -15, 130), energy=2.8, color=(1.0, 0.78, 0.90), angle_deg=4.0)
    add_area_light("MagentaAlert", (2.8, -2.5, 3.8), (0, 0, 1.8), energy=220.0, color=(1.0, 0.25, 0.68), size=3.0)
    add_area_light("CyanFill", (-2.8, -3.2, 2.0), (0, 0, 1.8), energy=150.0, color=(0.45, 0.92, 1.0), size=2.6)

    # Tilted floating server racks + glitching holographic Earth!
    _add_server_monolith("SrvTiltL", (-3.1, 4.8, 0.9), (12, -18, 22), glitch=True)
    _add_server_monolith("SrvTiltR", (3.2, 5.4, 1.2), (-14, 16, -24), glitch=True)
    _add_holo_earth((0.0, 5.8, 3.3), radius=1.25, glitch=True)

    # Chief Patch floating upside-down/tilted in anti-gravity screaming furiously!
    patch = build_chief_patch("ChiefPatch", location=(-0.15, 0.2, 1.55), rotation_deg=(-14, 24, -8), face_tex="boss_furious.png")
    patch["arm_l"].rotation_euler = (math.radians(-145), 0, math.radians(-28))
    patch["arm_r"].rotation_euler = (math.radians(-135), 0, math.radians(32))

    # 3 Hovering LED Server-Bots flashing glowing magenta "404!" & yellow panic faces!
    build_server_bot("Bot404_FG", (1.28, -1.35, 0.85), (12, -18, -26), screen_tex="bot_404.png", scale=0.92, accent_color=(1.0, 0.22, 0.66))
    build_server_bot("BotPanic_L", (-1.55, 0.85, 2.55), (-10, 22, 24), screen_tex="bot_panic.png", scale=0.82, accent_color=(1.0, 0.78, 0.20))
    build_server_bot("Bot404_Top", (1.55, 2.4, 3.55), (18, 12, -18), screen_tex="bot_404.png", scale=0.78, accent_color=(1.0, 0.22, 0.66))

    # Floating anti-gravity office mugs & pastel sticky notes swirling everywhere!
    mug_mat = make_stylized_material("CoffeeMug", (1.0, 0.94, 0.86), roughness=0.22, coat=0.7)
    coffee_mat = make_stylized_material("FloatingCoffee", (0.28, 0.14, 0.08), roughness=0.14, coat=0.9)
    note_y = make_stylized_material("StickyYellow", (1.0, 0.90, 0.36), roughness=0.55)
    note_p = make_stylized_material("StickyPink", (1.0, 0.56, 0.78), roughness=0.55)
    rng = random.Random(202)
    for i in range(18):
        _box(
            f"Sticky_{i}",
            (0.24, 0.24, 0.015),
            0.004,
            note_y if i % 2 == 0 else note_p,
            (rng.uniform(-2.6, 2.6), rng.uniform(-1.5, 4.2), rng.uniform(0.4, 4.4)),
            (rng.uniform(0, 180), rng.uniform(0, 180), rng.uniform(0, 180)),
        )
    for mx, my, mz in ((-1.15, -1.1, 1.35), (0.85, 1.6, 0.95)):
        _capsule(f"Mug_{mx}", 0.11, 0.11, 0.22, mug_mat, (mx, my, mz), (38, -24, 15))
        _sphere(f"CoffeeBlob_{mx}", 0.09, (1.2, 0.9, 1.1), coffee_mat, (mx + 0.14, my - 0.08, mz + 0.22))

    cam = create_camera("Cam_02", (0.18, -4.65, 1.72), (0.05, 0.6, 2.05), lens_mm=34.0, fstop=2.8, roll_deg=-6.0)
    scene.camera = cam
    out = OUT_DIR / "02_boss_and_bots_chaos.png"
    scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    return out


# ---------------------------------------------------------------------------
# SHOT 03: Anti-Gravity Hero Dash & 30s Holographic Countdown!
# ---------------------------------------------------------------------------
def render_shot_03() -> Path:
    scene = reset_scene()
    _add_pastel_sky_backdrop(glitch=True)
    add_sun_light("ActionSun", (44, -26, 150), energy=3.4, color=(1.0, 0.86, 0.78), angle_deg=3.0)
    add_area_light("ActionKey", (-2.2, -3.0, 2.6), (0.0, 0.0, 1.8), energy=170.0, color=(1.0, 0.95, 0.90), size=2.4)
    add_area_light("NeonRim", (2.6, 1.5, 3.2), (0.0, 0.0, 1.8), energy=220.0, color=(1.0, 0.26, 0.72), size=2.5)

    # Stepping-stone floating server monoliths tilted mid-air across the cloud chasm!
    _add_server_monolith("DashSrv1", (-1.8, 1.4, -1.2), (18, 28, -16), glitch=True)
    _add_server_monolith("DashSrv2", (2.1, 3.8, 0.4), (-16, -24, 22), glitch=True)
    _add_server_monolith("DashSrv3", (-2.8, 6.8, 1.6), (10, 32, -12), glitch=True)

    # Giant blazing holographic 00:29.4 REALITY REBOOT countdown clearly above Mochi!
    _ui_panel("CountdownHolo", 3.3, 1.65, "ui_countdown.png", (0.15, 4.9, 4.95), (10, 0, 0), emission_strength=2.6)

    # Hero MOCHI leaping heroically through zero-G toward camera-right!
    mochi = build_mochi_intern("MochiDash", location=(-0.22, -0.35, 0.95), rotation_z_deg=-24.0, face_tex="mochi_determined.png", hold_boba=False)
    mochi["root"].rotation_euler = (math.radians(22), math.radians(-16), math.radians(-22))
    mochi["arm_l"].rotation_euler = (math.radians(-135), 0, math.radians(-18))
    mochi["arm_r"].rotation_euler = (math.radians(42), 0, math.radians(16))
    mochi["leg_l"].rotation_euler = (math.radians(-48), 0, 0)
    mochi["leg_r"].rotation_euler = (math.radians(52), 0, 0)

    # Panicked Server-Bot tumbling behind Mochi + glowing speed streaks
    build_server_bot("BotChase", (1.65, 2.2, 2.05), (22, -28, -18), screen_tex="bot_404.png", scale=0.82, accent_color=(1.0, 0.24, 0.68))
    streak_c = make_stylized_material("CyanStreak", (0.35, 0.96, 1.0), emission=(0.35, 0.96, 1.0), emission_strength=8.0)
    for idx, (sx, sy, sz) in enumerate(((-1.3, 1.2, 2.2), (1.2, 0.9, 1.4), (-0.8, 2.6, 3.0))):
        _capsule(f"SpeedLine_{idx}", 0.018, 0.018, 3.8, streak_c, (sx, sy, sz), (78, -18, 12))

    cam = create_camera("Cam_03", (-0.65, -4.35, 1.35), (0.0, 1.0, 2.35), lens_mm=32.0, fstop=2.2, roll_deg=8.0)
    cam.data.dof.focus_distance = 4.05
    scene.camera = cam
    out = OUT_DIR / "03_antigravity_dash_countdown.png"
    scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    return out


# ---------------------------------------------------------------------------
# SHOT 04: Comedic Climax — Pulling the GIANT RED EARTH POWER PLUG!
# ---------------------------------------------------------------------------
def render_shot_04() -> Path:
    scene = reset_scene()
    _add_pastel_sky_backdrop(glitch=False)
    add_sun_light("ClimaxSun", (50, -18, 140), energy=3.8, color=(1.0, 0.90, 0.78), angle_deg=3.0)
    add_area_light("PlugKey", (-2.0, -3.0, 2.4), (0.4, 0.2, 1.4), energy=150.0, color=(1.0, 0.96, 0.90), size=2.2)
    add_area_light("SparkGlow", (0.8, -0.4, 1.4), (0.0, 0.0, 1.4), energy=90.0, color=(0.32, 0.94, 1.0), size=1.0)

    # Ivory Sky-Circuit Power Pillar on the right!
    ivory = make_stylized_material("PillarIvory", (0.95, 0.95, 0.98), roughness=0.22, coat=0.65)
    socket_dark = make_stylized_material("SocketDark", (0.14, 0.16, 0.24), roughness=0.32)
    red_plug = make_stylized_material("GiantRedPlug", (0.96, 0.14, 0.20), roughness=0.18, coat=0.92)
    brass = make_stylized_material("PlugBrass", (0.98, 0.78, 0.24), roughness=0.18, metallic=0.95)
    cord_dark = make_stylized_material("PlugCord", (0.16, 0.18, 0.26), roughness=0.38, coat=0.35)
    arc_mat = make_stylized_material("ElectricArc", (0.38, 0.96, 1.0), emission=(0.38, 0.96, 1.0), emission_strength=11.0)

    _box("PowerPillar", (1.8, 1.8, 5.2), 0.16, ivory, (1.55, 0.4, 2.6))
    _ui_panel("PlugWarnSign", 1.55, 0.78, "ui_plug_warn.png", (1.42, -0.53, 2.75), (0, 0, 0), emission_strength=2.2)

    # Giant recessed wall outlet on left face of pillar (X = 0.65)
    _box("OutletPlate", (0.14, 0.95, 0.95), 0.04, socket_dark, (0.65, 0.4, 1.42))
    # MASSIVE CHUNKY GLOSSY RED POWER PLUG halfway pulled out with brass prongs sparking!
    plug_x = 0.12
    _box("RedPlugBody", (0.62, 0.54, 0.54), 0.14, red_plug, (plug_x, 0.4, 1.42))
    _capsule("PlugGrip", 0.20, 0.16, 0.34, red_plug, (plug_x - 0.38, 0.4, 1.42), (0, 90, 0))
    # Two shiny brass prongs exposed halfway out of socket!
    _box("Prong1", (0.36, 0.08, 0.14), 0.02, brass, (0.48, 0.26, 1.42))
    _box("Prong2", (0.36, 0.08, 0.14), 0.02, brass, (0.48, 0.54, 1.42))
    # Thick power cable trailing out left
    _capsule("CableOut", 0.10, 0.10, 1.8, cord_dark, (plug_x - 1.25, 0.4, 1.15), (0, 74, 0))
    # Electric spark arcs snapping between prongs and socket!
    _torus("SparkRing", 0.30, 0.018, arc_mat, (0.56, 0.4, 1.42), (0, 90, 0))
    for sz in (1.24, 1.58):
        _capsule(f"SparkBolt_{sz}", 0.014, 0.014, 0.38, arc_mat, (0.52, 0.35, sz), (35, 70, 20))

    # MOCHI leaning way back bracing sneakers & tugging the giant red plug with all his might!
    mochi = build_mochi_intern("MochiPull", location=(-0.78, 0.32, 0.0), rotation_z_deg=78.0, face_tex="mochi_determined.png", hold_boba=False)
    mochi["torso"].rotation_euler = (math.radians(-28), 0, 0)
    mochi["head"].rotation_euler = (math.radians(18), 0, math.radians(-58))
    mochi["arm_l"].rotation_euler = (math.radians(-92), 0, math.radians(12))
    mochi["arm_r"].rotation_euler = (math.radians(-92), 0, math.radians(-12))

    # Panicked Server-Bot floating wide-eyed right behind watching Mochi yank Earth's power!
    build_server_bot("BotWatch", (-1.15, 2.35, 1.85), (4, 12, -16), screen_tex="bot_panic.png", scale=0.88, accent_color=(1.0, 0.78, 0.22))
    # Holographic Earth flickering in background sky
    _add_holo_earth((-0.35, 7.2, 3.65), radius=1.45, glitch=True)

    cam = create_camera("Cam_04", (-0.18, -5.25, 1.65), (0.12, 0.5, 1.82), lens_mm=34.0, fstop=2.5)
    cam.data.dof.focus_distance = 5.65
    scene.camera = cam
    out = OUT_DIR / "04_giant_red_earth_plug.png"
    scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    return out


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    renders = [
        render_shot_01(),
        render_shot_02(),
        render_shot_03(),
        render_shot_04(),
    ]
    print("=== RENDERED 4 CLOUD IT ACADEMY LOOK-DEV STILLS ===")
    for p in renders:
        print(f"  {p} ({p.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
