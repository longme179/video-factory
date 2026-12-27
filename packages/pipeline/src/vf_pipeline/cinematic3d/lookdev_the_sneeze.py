"""
Phase 1 Look-Dev Checkpoint for Cinematic V2 Pilot: "THE SNEEZE" (`itt04_the_sneeze`).
Renders 6 distinct 1080x1920 hero stills in Blender 5.2 EEVEE Next (AgX, raytracing,
thin-lens DOF, Poly Haven CC0 2K HDRIs & 1K PBR textures, 2D UV-swap cartoon faces,
Geometry/linked instancing, NASA Earth orbit) + a 3x2 contact sheet for user sign-off.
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
    ASSET_ROOT,
    MANIFEST,
    add_area_light,
    add_sun_light,
    clear_image_cache,
    create_camera,
    load_image,
    make_aurora_material,
    make_pbr_material,
    make_stylized_material,
    setup_eevee_cinematic,
    setup_hdri_world,
)
from vf_pipeline.cinematic3d.characters import (
    _link,
    _make_cylinder,
    _make_rounded_box,
    _make_sphere,
    build_baker,
    build_boss_ironjaw,
    build_kael,
    build_minion,
    build_penguin,
)

OUT_DIR = REPO_ROOT / "episodes" / "itt04_the_sneeze" / "lookdev"


def reset_scene() -> bpy.types.Scene:
    clear_image_cache()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    setup_eevee_cinematic(scene, width=1080, height=1920, fps=24, samples=48, glare_threshold=1.1)
    return scene


def _add_grass_patch(center: tuple[float, float], radius_x: float, radius_y: float, count: int, seed: int = 7) -> None:
    rng = random.Random(seed)
    blade_mat = make_stylized_material("GrassBlade", (0.14, 0.34, 0.09), roughness=0.62)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.055, radius2=0.004, depth=0.38)
    mesh = bpy.data.meshes.new("GrassBladeMesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(blade_mat)
    for i in range(count):
        obj = bpy.data.objects.new(f"Grass_{i}", mesh)
        gx = center[0] + rng.uniform(-radius_x, radius_x)
        gy = center[1] + rng.uniform(-radius_y, radius_y)
        sc = rng.uniform(0.65, 1.45)
        obj.location = Vector((gx, gy, 0.14 * sc))
        obj.scale = (sc, sc, sc)
        obj.rotation_euler = (math.radians(rng.uniform(-16, 16)), math.radians(rng.uniform(-16, 16)), rng.uniform(0, 6.28))
        _link(obj)


def _add_glow_ring(
    name: str,
    location: tuple[float, float, float],
    radius: float,
    minor_radius: float,
    rotation_deg: tuple[float, float, float] = (90, 0, 0),
    color: tuple[float, float, float] = (1.0, 0.84, 0.32),
    strength: float = 10.0,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_torus_add(
        major_radius=radius,
        minor_radius=minor_radius,
        major_segments=48,
        minor_segments=16,
        location=location,
        rotation=tuple(math.radians(a) for a in rotation_deg),
    )
    obj = bpy.context.active_object
    obj.name = name
    mat = make_stylized_material(f"Glow_{name}", color, roughness=0.2, emission=color, emission_strength=strength)
    obj.data.materials.append(mat)
    obj.visible_shadow = False
    return obj


# ---------------------------------------------------------------------------
# SHOT 01: Hero Close-Up — Kael on Golden Sunset Hilltop with Parted Clouds
# ---------------------------------------------------------------------------
def render_shot_01() -> Path:
    scene = reset_scene()
    setup_hdri_world(scene, "sunset_golden", strength=1.15, rotation_z_deg=210.0)

    # Warm golden rim sun + crisp face key/fill for Mini-Pixar polish
    add_sun_light("SunsetRim", (72, 10, 145), energy=5.0, color=(1.0, 0.68, 0.34), angle_deg=3.0)
    add_area_light("FaceKey", (-1.8, -2.5, 2.4), (0, 0, 1.7), energy=95.0, color=(1.0, 0.88, 0.72), size=1.8)
    add_area_light("CoolFill", (2.2, -1.8, 1.8), (0, 0, 1.6), energy=45.0, color=(0.68, 0.76, 1.0), size=2.4)

    # Grassy hilltop & glowing parted chasm behind Kael
    hill_mat = make_stylized_material("SunsetHill", (0.14, 0.28, 0.08), roughness=0.82)
    _make_sphere("Hilltop", 12.0, scale=(1.4, 1.4, 0.22), mat=hill_mat, location=(0.0, 2.0, -2.55), segments=32)
    _add_grass_patch((0.0, 0.6), 4.5, 4.0, 160, seed=11)

    # Glowing wind-parted golden beam + billowing parted sunset clouds behind Kael
    beam_mat = make_stylized_material("SkyRiftBeam", (1.0, 0.90, 0.65), emission=(1.0, 0.82, 0.42), emission_strength=8.5)
    _make_rounded_box("WindChasm", (0.28, 22.0, 0.08), 0.04, 2, beam_mat, (0.0, 12.0, 0.08))

    cloud_warm = make_stylized_material("CloudWarm", (0.98, 0.62, 0.44), roughness=0.92, emission=(0.95, 0.48, 0.30), emission_strength=0.45)
    cloud_violet = make_stylized_material("CloudViolet", (0.52, 0.34, 0.56), roughness=0.95, emission=(0.32, 0.18, 0.42), emission_strength=0.25)
    rng = random.Random(42)
    for side in (-1, 1):
        for i in range(14):
            cx = side * rng.uniform(2.8, 8.5)
            cy = rng.uniform(10.0, 24.0)
            cz = rng.uniform(2.0, 11.5)
            r = rng.uniform(1.1, 2.6)
            _make_sphere(f"Cloud_{side}_{i}", r, scale=(1.5, 0.9, 0.72), mat=cloud_warm if i % 2 == 0 else cloud_violet, location=(cx, cy, cz), segments=16)

    # Subtle glowing breeze swirl behind Kael's shoulder
    _add_glow_ring("BreezeAura1", (0.0, 2.6, 2.6), 1.35, 0.032, (82, 8, 0), (1.0, 0.88, 0.55), 7.5)
    _add_glow_ring("BreezeAura2", (0.0, 5.2, 3.4), 2.15, 0.04, (86, -6, 0), (1.0, 0.76, 0.36), 6.0)

    # Build Kael holding pepper shaker with cool half-lidded eyes
    kael = build_kael("Kael", location=(0.0, 0.0, 0.0), rotation_z_deg=6.0, face_key="kael_cool", hold_pepper=True)
    kael["head"].rotation_euler = (math.radians(-4), math.radians(3), math.radians(-8))

    cam = create_camera("Cam_01", (-0.42, -3.45, 1.72), (0.04, 0.0, 1.62), lens_mm=54.0, fstop=2.0)
    scene.camera = cam
    out = OUT_DIR / "01_kael_hero_sunset.png"
    scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    return out


# ---------------------------------------------------------------------------
# SHOT 02: Low-Angle Fortress Shield & Boss Ironjaw Taunt
# ---------------------------------------------------------------------------
def render_shot_02() -> Path:
    scene = reset_scene()
    setup_hdri_world(scene, "sunset_golden", strength=1.25, rotation_z_deg=210.0)
    add_sun_light("HeroSun", (52, -16, 138), energy=5.2, color=(1.0, 0.78, 0.46), angle_deg=2.5)
    add_area_light("ShieldFill", (-2.8, -6.8, 4.6), (0, 0, 3.8), energy=420.0, color=(1.0, 0.90, 0.76), size=4.5)

    ground_mat = make_stylized_material("FieldGround", (0.16, 0.28, 0.09), roughness=0.85)
    _make_rounded_box("Ground", (40.0, 40.0, 0.4), 0.05, 2, ground_mat, (0, 0, -0.2))
    _add_grass_patch((0.0, -3.5), 5.0, 4.0, 110, seed=21)

    wood_mat = make_pbr_material("ShieldWood", "rustic_wood", tint=(0.82, 0.62, 0.44), tint_strength=0.4, scale=1.6, normal_strength=1.3)
    iron_mat = make_stylized_material("ShieldIron", (0.20, 0.16, 0.28), roughness=0.36, metallic=0.72)
    gold_mat = make_stylized_material("ShieldGold", (1.0, 0.78, 0.20), roughness=0.22, metallic=0.92, coat=0.25)

    # Colossal wooden fortress shield wall (Z = 0..5.8)
    _make_rounded_box("FortressShieldMain", (5.2, 0.55, 5.8), 0.14, 4, wood_mat, (0.0, 0.0, 2.9))
    # Iron framing borders & horizontal brace bands
    _make_rounded_box("ShieldTrimL", (0.28, 0.66, 5.9), 0.06, 3, iron_mat, (-2.62, 0.0, 2.95))
    _make_rounded_box("ShieldTrimR", (0.28, 0.66, 5.9), 0.06, 3, iron_mat, (2.62, 0.0, 2.95))
    _make_rounded_box("ShieldTrimTop", (5.55, 0.68, 0.30), 0.08, 3, gold_mat, (0.0, 0.0, 5.85))
    for bz in (1.2, 4.5):
        _make_rounded_box(f"ShieldBand_{bz}", (5.35, 0.62, 0.22), 0.04, 2, iron_mat, (0.0, 0.0, bz))
        for rx in (-2.2, -1.1, 0.0, 1.1, 2.2):
            _make_sphere(f"Rivet_{bz}_{rx}", 0.09, mat=gold_mat, location=(rx, -0.32, bz), segments=12)

    # Giant iconic golden Stop-Hand emblem crest in center of shield!
    _make_cylinder("CrestPlate", 1.25, 0.16, verts=8, mat=iron_mat, location=(0.0, -0.30, 3.05), rotation_deg=(90, 22.5, 0))
    _make_cylinder("CrestRim", 1.32, 0.10, verts=8, mat=gold_mat, location=(0.0, -0.26, 3.05), rotation_deg=(90, 22.5, 0))
    _make_rounded_box("HandPalm", (0.76, 0.14, 0.72), 0.07, 3, gold_mat, (0.0, -0.40, 2.86))
    for fx, fz, fh in ((-0.32, 3.44, 0.56), (-0.11, 3.55, 0.68), (0.11, 3.55, 0.68), (0.32, 3.40, 0.52)):
        _make_rounded_box(f"Finger_{fx}", (0.15, 0.13, fh), 0.04, 3, gold_mat, (fx, -0.40, fz))
    thumb = _make_rounded_box("HandThumb", (0.16, 0.13, 0.44), 0.04, 3, gold_mat, (-0.52, -0.40, 2.95))
    thumb.rotation_euler = (0, math.radians(38), 0)

    # Stuck comedy arrows bristling out of the wooden shield
    feather = make_stylized_material("ArrowFeather", (0.90, 0.18, 0.16), roughness=0.6)
    for idx, (ax, az, rot_x, rot_z) in enumerate(((-1.6, 2.1, 78, 12), (1.75, 4.1, 84, -18), (-1.9, 4.8, 72, 22), (1.4, 1.8, 86, -8), (0.8, 4.9, 75, -14))):
        shaft = _make_cylinder(f"Arrow_{idx}", 0.025, 1.05, verts=8, mat=wood_mat, location=(ax, -0.65, az), rotation_deg=(rot_x, 0, rot_z))
        _make_rounded_box(f"Fletch_{idx}", (0.02, 0.18, 0.22), 0.005, 1, feather, (0, 0, -0.45), shaft)

    # Boss Ironjaw leaning proudly over top edge of the colossal shield!
    boss = build_boss_ironjaw("Boss", location=(0.0, 0.20, 4.85), face_key="boss_smug", scale=1.22, include_cape=True)
    boss["torso"].rotation_euler = (math.radians(16), 0.0, 0.0)
    boss["head"].rotation_euler = (math.radians(8), 0.0, 0.0)
    boss["arm_l"].rotation_euler = (math.radians(-115), math.radians(-22), math.radians(-28))
    boss["arm_r"].rotation_euler = (math.radians(-115), math.radians(22), math.radians(28))

    # Tiny Kael seen from behind in lower-left foreground for epic David-vs-Goliath scale
    build_kael("KaelFG", location=(-1.15, -5.2, 0.0), rotation_z_deg=168.0, face_key="kael_deadpan", hold_pepper=False)

    cam = create_camera("Cam_02", (-0.32, -7.8, 1.55), (0.0, 0.0, 3.65), lens_mm=28.0, fstop=3.5)
    scene.camera = cam
    out = OUT_DIR / "02_boss_fortress_shield.png"
    scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    return out


# ---------------------------------------------------------------------------
# SHOT 03: Comedic Reverse-Angle Twist — Wooden Scaffold & Parting Minion Army
# ---------------------------------------------------------------------------
def render_shot_03() -> Path:
    scene = reset_scene()
    setup_hdri_world(scene, "sunset_golden", strength=1.05, rotation_z_deg=165.0)
    add_sun_light("BackSun", (64, 14, -45), energy=4.5, color=(1.0, 0.74, 0.42), angle_deg=2.5)
    add_area_light("MinionKey", (2.5, -7.2, 2.6), (0.7, -4.6, 1.3), energy=140.0, color=(1.0, 0.90, 0.78), size=2.2)

    ground_mat = make_stylized_material("FieldGround3", (0.15, 0.27, 0.09), roughness=0.84)
    _make_rounded_box("Ground3", (50.0, 50.0, 0.4), 0.05, 2, ground_mat, (0, 0, -0.2))
    _add_grass_patch((0.0, -2.0), 6.0, 5.5, 110, seed=31)

    wood_mat = make_pbr_material("ScaffoldWood", "rustic_wood", tint=(0.74, 0.54, 0.36), tint_strength=0.45, scale=2.0, normal_strength=1.35)
    iron_mat = make_pbr_material("ScaffoldIron", "metal_armor", tint=(0.24, 0.22, 0.28), scale=2.5, metallic_override=0.85, roughness_scale=0.6)

    # Back of the colossal shield at Y=+5.2 + hilariously rickety tall wooden scaffold!
    _make_rounded_box("ShieldBackWall", (5.4, 0.45, 6.0), 0.12, 3, wood_mat, (0.0, 5.2, 3.0))
    _make_rounded_box("ScaffoldDeck", (2.6, 1.8, 0.20), 0.04, 2, wood_mat, (0.0, 4.1, 4.55))
    # 4 tall wooden stilts + X cross-braces
    for sx in (-1.15, 1.15):
        for sy in (3.35, 4.85):
            _make_rounded_box(f"Post_{sx}_{sy}", (0.20, 0.20, 4.6), 0.03, 2, wood_mat, (sx, sy, 2.3))
    for bz in (1.4, 3.0):
        b1 = _make_rounded_box(f"BraceA_{bz}", (2.6, 0.12, 0.14), 0.02, 1, wood_mat, (0.0, 3.35, bz))
        b1.rotation_euler = (0, math.radians(28), 0)
        b2 = _make_rounded_box(f"BraceB_{bz}", (2.6, 0.12, 0.14), 0.02, 1, wood_mat, (0.0, 3.35, bz))
        b2.rotation_euler = (0, math.radians(-28), 0)
    # Ladder rungs up side
    for rz in (0.7, 1.4, 2.1, 2.8, 3.5, 4.2):
        _make_rounded_box(f"Rung_{rz}", (0.65, 0.09, 0.09), 0.02, 1, iron_mat, (-1.15, 3.22, rz))

    # Boss Ironjaw perched atop the tall scaffold waving arrogantly ("NOT NOW!")
    boss = build_boss_ironjaw("BossScaffold", location=(0.0, 4.1, 4.65), rotation_z_deg=180.0, face_key="boss_laugh", scale=1.08)
    boss["arm_r"].rotation_euler = (math.radians(-125), 0.0, math.radians(20))
    boss["arm_l"].rotation_euler = (math.radians(-95), 0.0, math.radians(-22))

    # Parted Army of Minions (two crisp side ranks leaving an empty center danger lane!)
    for row in range(5):
        my = 3.2 - row * 1.45
        for side in (-1, 1):
            for col in range(3):
                mx = side * (1.85 + col * 1.05)
                build_minion(
                    f"Army_{row}_{side}_{col}",
                    location=(mx, my, 0.0),
                    rotation_z_deg=180.0 + (-18 * side),
                    face_key="minion_nervous",
                    with_spear=True,
                    scale=0.80,
                )

    # Glowing golden sneeze-ring zooming down the empty center lane toward the Boss!
    _add_glow_ring("DangerRing1", (0.0, -1.6, 2.2), 0.42, 0.028, (90, 0, 0), (1.0, 0.80, 0.22), 7.0)
    _add_glow_ring("DangerRing2", (0.0, -0.2, 2.55), 0.26, 0.022, (90, 0, 0), (1.0, 0.90, 0.48), 6.0)

    # Foreground right Hero Nervous Minion pointing back & looking worried ("Uh... boss?")
    fg_minion = build_minion("HeroMinion", location=(0.82, -4.65, 0.0), rotation_z_deg=22.0, face_key="minion_nervous", with_spear=False, scale=0.90)
    fg_minion["head"].rotation_euler = (math.radians(-10), 0.0, math.radians(-12))
    fg_minion["arm_l"].rotation_euler = (math.radians(-108), math.radians(-18), math.radians(24))

    cam = create_camera("Cam_03", (0.32, -7.25, 1.55), (0.18, 1.2, 2.55), lens_mm=34.0, fstop=2.8)
    scene.camera = cam
    out = OUT_DIR / "03_scaffold_minion_army.png"
    scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    return out


# ---------------------------------------------------------------------------
# SHOT 04: Snowy Mountain + Blazing Knight Cutout + Aurora + Penguin Colony
# ---------------------------------------------------------------------------
def render_shot_04() -> Path:
    scene = reset_scene()
    setup_hdri_world(scene, "night_starry", strength=0.75, rotation_z_deg=45.0, bg_tint=(0.35, 0.55, 0.95))
    add_sun_light("MoonLight", (48, -22, 130), energy=1.6, color=(0.55, 0.80, 1.0), angle_deg=4.0)
    add_area_light("AuroraGlow", (0.0, 8.0, 14.0), (0, 2, 1), energy=450.0, color=(0.15, 0.98, 0.62), size=12.0)
    add_area_light("PenguinKey", (-1.4, -3.5, 1.8), (0.0, -1.8, 0.7), energy=55.0, color=(0.75, 0.92, 1.0), size=1.6)

    snow_mat = make_stylized_material("ArcticSnow", (0.86, 0.93, 1.0), roughness=0.72)
    peak_snow = make_pbr_material("PeakSnow", "snow_ground", tint=(0.90, 0.95, 1.0), tint_strength=0.25, scale=4.0, roughness_scale=0.85, normal_strength=0.7)
    ice_mat = make_stylized_material("IceSheet", (0.52, 0.80, 0.95), roughness=0.14, coat=0.7)
    rock_mat = make_stylized_material("MountainRock", (0.18, 0.22, 0.30), roughness=0.88)

    # Icy foreground snow shelf
    _make_rounded_box("SnowShelf", (40.0, 35.0, 0.5), 0.08, 2, snow_mat, (0.0, 8.0, -0.25))
    _make_rounded_box("IceGroove", (1.6, 22.0, 0.08), 0.02, 2, ice_mat, (0.0, 6.0, 0.02))

    # Crisp moonlit snowy alpine peak (flat-faceted stylized low-poly alpine crags + bright snow fill!)
    add_area_light("MountainFill", (0.0, 4.0, 11.0), (0.0, 21.0, 7.5), energy=2200.0, color=(0.76, 0.88, 1.0), size=14.0)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=13.5, radius2=0.85, depth=17.0)
    m_peak = bpy.data.meshes.new("SnowPeak")
    bm.to_mesh(m_peak)
    bm.free()
    peak = bpy.data.objects.new("SnowPeak", m_peak)
    peak.location = Vector((0.0, 21.5, 8.2))
    peak.data.materials.append(peak_snow)
    _link(peak)
    # Flanking rocky peaks
    for px, py, pz, r, h in ((-11.0, 24.0, 5.2, 8.0, 11.5), (11.5, 25.0, 5.8, 8.5, 12.5)):
        _make_cylinder(f"SidePeak_{px}", r * 0.45, h, verts=7, mat=rock_mat, location=(px, py, pz), rotation_deg=(0, 8 if px < 0 else -8, 15))

    # Blazing Looney-Tunes KNIGHT-SHAPED Glowing Silhouette Cutout cleanly recessed on front slope!
    hole_core = make_stylized_material("CutoutCore", (1.0, 0.94, 0.65), emission=(1.0, 0.84, 0.36), emission_strength=4.2)
    hole_rim = make_stylized_material("CutoutRim", (1.0, 0.36, 0.04), emission=(1.0, 0.34, 0.03), emission_strength=3.2)
    k_root = bpy.data.objects.new("KnightCutout", None)
    k_root.location = Vector((0.0, 12.6, 6.8))
    k_root.rotation_euler = (math.radians(-35), 0.0, 0.0)
    _link(k_root)
    parts = [
        ((0, 0, 0.0), (1.15, 0.3, 1.45), (0, 0, 0)),
        ((0, 0, 1.30), (0.92, 0.3, 0.92), (0, 0, 0)),
        ((0, 0, 2.02), (0.36, 0.3, 0.58), (0, 0, 0)),
        ((-1.25, 0, 0.55), (1.30, 0.3, 0.48), (0, 32, 0)),
        ((1.25, 0, 0.55), (1.30, 0.3, 0.48), (0, -32, 0)),
        ((-0.58, 0, -1.35), (0.52, 0.3, 1.35), (0, 18, 0)),
        ((0.58, 0, -1.35), (0.52, 0.3, 1.35), (0, -18, 0)),
    ]
    for idx, (loc, scl, rot) in enumerate(parts):
        rim = _make_rounded_box(f"Rim_{idx}", (scl[0] + 0.30, 0.25, scl[2] + 0.30), 0.12, 3, hole_rim, (loc[0], loc[1] + 0.15, loc[2]), k_root)
        rim.rotation_euler = tuple(math.radians(a) for a in rot)
        core = _make_rounded_box(f"Core_{idx}", scl, 0.10, 3, hole_core, loc, k_root)
        core.rotation_euler = tuple(math.radians(a) for a in rot)
    # Warm point light spilling golden glow across the snow below
    pl_d = bpy.data.lights.new("CutoutGlow", type="POINT")
    pl_d.energy = 8000.0
    pl_d.color = (1.0, 0.70, 0.28)
    pl_o = bpy.data.objects.new("CutoutGlow", pl_d)
    pl_o.location = Vector((0.0, 13.0, 6.8))
    _link(pl_o)

    # Tiny cozy warm-lit cabin at base of mountain for massive scale!
    wood = make_pbr_material("CabinWood", "rustic_wood", scale=3.0)
    win_glow = make_stylized_material("CabinWin", (1.0, 0.82, 0.35), emission=(1.0, 0.72, 0.22), emission_strength=9.0)
    _make_rounded_box("TinyCabin", (1.6, 1.2, 1.05), 0.04, 2, wood, (3.2, 12.8, 0.52))
    _make_rounded_box("CabinRoof", (1.9, 1.5, 0.45), 0.06, 2, snow_mat, (3.2, 12.8, 1.2))
    _make_rounded_box("CabinWindow", (0.36, 0.08, 0.36), 0.01, 1, win_glow, (3.2, 12.18, 0.55))

    # Glowing Aurora Borealis ribbons across the starry sky!
    aurora_mat = make_aurora_material()
    for idx, (az, ay, amp) in enumerate(((15.5, 22.0, 2.2), (18.5, 25.5, -2.5))):
        bm_a = bmesh.new()
        uv_l = bm_a.loops.layers.uv.new("UVMap")
        cols, rows = 28, 4
        grid = []
        for r in range(rows + 1):
            row = []
            v = r / rows
            for c in range(cols + 1):
                u = c / cols
                x = (u - 0.5) * 32.0
                y = ay + math.sin(u * math.pi * 2.4 + idx) * amp
                z = az + (v - 0.5) * 7.5 + math.cos(u * math.pi * 1.8) * 1.2
                row.append(bm_a.verts.new((x, y, z)))
            grid.append(row)
        for r in range(rows):
            for c in range(cols):
                f = bm_a.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
                f.smooth = True
                for lp, uv in zip(f.loops, ((c / cols, r / rows), ((c + 1) / cols, r / rows), ((c + 1) / cols, (r + 1) / rows), (c / cols, (r + 1) / rows))):
                    lp[uv_l].uv = uv
        ma = bpy.data.meshes.new(f"Aurora_{idx}")
        bm_a.to_mesh(ma)
        bm_a.free()
        ao = bpy.data.objects.new(f"Aurora_{idx}", ma)
        ao.data.materials.append(aurora_mat)
        ao.visible_shadow = False
        _link(ao)

    # Penguin Colony (72 instanced background penguins + 1 grumpy hero penguin in foreground!)
    rng_p = random.Random(55)
    for row in range(6):
        py = 0.6 + row * 1.35
        for col in range(-5, 6):
            if col == 0 and row < 2:
                continue
            px = col * 0.92 + rng_p.uniform(-0.18, 0.18)
            build_penguin(f"Peng_{row}_{col}", (px, py, 0.0), rotation_z_deg=rng_p.uniform(-16, 16), scale=rng_p.uniform(0.75, 0.95), hero_face=False)
    # Hero foreground grumpy penguin deadpanning right at camera!
    build_penguin("HeroPenguin", (0.0, -1.75, 0.0), rotation_z_deg=4.0, scale=1.18, hero_face=True)

    cam = create_camera("Cam_04", (0.0, -4.15, 1.15), (0.0, 4.5, 2.75), lens_mm=34.0, fstop=2.2)
    cam.data.dof.focus_distance = 2.45
    scene.camera = cam
    out = OUT_DIR / "04_snow_mountain_penguins.png"
    scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    return out


# ---------------------------------------------------------------------------
# SHOT 05: Warm Fantasy Lantern Market + Friendly Baker + Sneeze Wind Streak
# ---------------------------------------------------------------------------
def render_shot_05() -> Path:
    scene = reset_scene()
    setup_hdri_world(scene, "night_starry", strength=0.65, rotation_z_deg=110.0, bg_tint=(0.35, 0.30, 0.72))
    add_sun_light("TwilightMoon", (52, -16, 140), energy=1.2, color=(0.56, 0.66, 1.0), angle_deg=4.0)
    add_area_light("BakerWarmKey", (1.6, -2.8, 2.4), (-0.3, -1.4, 1.35), energy=130.0, color=(1.0, 0.78, 0.44), size=1.8)

    cobble = make_pbr_material("MarketCobble", "cobble_stone", tint=(0.82, 0.78, 0.74), tint_strength=0.35, scale=4.0, normal_strength=1.3)
    wood = make_pbr_material("MarketWood", "rustic_wood", tint=(0.74, 0.52, 0.34), tint_strength=0.4, scale=2.2, normal_strength=1.2)
    awning_red = make_pbr_material("AwningRed", "knit_fabric", tint=(0.76, 0.14, 0.12), scale=8.0, normal_strength=0.8)
    awning_gold = make_pbr_material("AwningGold", "knit_fabric", tint=(0.94, 0.68, 0.18), scale=8.0, normal_strength=0.8)
    plaster = make_stylized_material("MarketPlaster", (0.82, 0.72, 0.58), roughness=0.85)
    lantern_glow = make_stylized_material("LanternGlow", (1.0, 0.76, 0.28), emission=(1.0, 0.62, 0.16), emission_strength=9.5)
    cap_dark = make_stylized_material("LanternCap", (0.14, 0.10, 0.08), roughness=0.5)

    # Winding cobblestone street
    _make_rounded_box("MarketStreet", (14.0, 32.0, 0.3), 0.04, 2, cobble, (0.0, 8.0, -0.15))

    # Medieval timber-framed stalls & cottages flanking both sides of the alley
    for side in (-1, 1):
        for idx, sy in enumerate((0.5, 4.8, 9.2, 13.8)):
            bx = side * 3.6
            # Cottage facade + roof
            _make_rounded_box(f"House_{side}_{idx}", (2.4, 3.8, 4.8), 0.08, 3, plaster, (bx + side * 0.9, sy, 2.4))
            _make_rounded_box(f"TimberV_{side}_{idx}", (0.22, 0.22, 4.9), 0.03, 2, wood, (bx - side * 0.25, sy - 1.6, 2.45))
            _make_rounded_box(f"TimberH_{side}_{idx}", (2.5, 3.9, 0.22), 0.03, 2, wood, (bx + side * 0.85, sy, 2.5))
            # Market stall counter + striped awning
            _make_rounded_box(f"Stall_{side}_{idx}", (1.1, 2.6, 1.05), 0.05, 2, wood, (bx - side * 0.7, sy, 0.52))
            aw = _make_rounded_box(f"Awning_{side}_{idx}", (1.5, 2.8, 0.14), 0.04, 2, awning_red if idx % 2 == 0 else awning_gold, (bx - side * 0.65, sy, 2.45))
            aw.rotation_euler = (0.0, math.radians(-18 * side), 0.0)
            # Warm lit cottage window
            _make_rounded_box(f"Win_{side}_{idx}", (0.12, 0.85, 0.95), 0.02, 1, lantern_glow, (bx - side * 0.32, sy, 3.55))

    # Overhead festoon glowing paper lanterns casting lush warm orange light!
    for idx, ly in enumerate((-0.4, 2.6, 5.8, 9.2, 12.8)):
        for lx, lz in ((-1.35, 3.65), (0.0, 3.35), (1.35, 3.65)):
            _make_sphere(f"Lantern_{idx}_{lx}", 0.24, scale=(1.0, 1.0, 1.28), mat=lantern_glow, location=(lx, ly, lz), segments=16)
            _make_cylinder(f"LCapT_{idx}_{lx}", 0.12, 0.06, verts=12, mat=cap_dark, location=(lx, ly, lz + 0.30))
            _make_cylinder(f"LCapB_{idx}_{lx}", 0.12, 0.06, verts=12, mat=cap_dark, location=(lx, ly, lz - 0.30))
        if idx < 4:
            pl = bpy.data.lights.new(f"LanternLight_{idx}", type="POINT")
            pl.energy = 320.0
            pl.color = (1.0, 0.68, 0.26)
            pl.shadow_soft_size = 0.6
            plo = bpy.data.objects.new(f"LanternLight_{idx}", pl)
            plo.location = Vector((0.0, ly, 3.0))
            _link(plo)

    # Friendly Baker in foreground-left holding tray of golden buns
    baker = build_baker("Baker", location=(-0.52, -1.35, 0.0), rotation_z_deg=-18.0, face_key="town_happy")
    baker["head"].rotation_euler = (math.radians(-4), 0.0, math.radians(16))

    # Crisp golden sneeze wind-streak zipping cleanly down right side of alley (clear of Baker's face!)
    streak_mat = make_stylized_material("WindStreak", (1.0, 0.86, 0.36), emission=(1.0, 0.78, 0.24), emission_strength=6.5)
    _make_cylinder("StreakCore", 0.028, 16.0, verts=12, mat=streak_mat, location=(0.78, 5.0, 2.25), rotation_deg=(90, 0, -3))
    _add_glow_ring("MarketRing1", (0.76, 1.2, 2.25), 0.32, 0.018, (90, 0, -3), (1.0, 0.84, 0.32), 6.0)
    _add_glow_ring("MarketRing2", (0.86, 4.2, 2.25), 0.44, 0.020, (90, 0, -3), (1.0, 0.74, 0.22), 5.0)

    cam = create_camera("Cam_05", (-0.05, -4.45, 1.56), (-0.12, 1.8, 1.82), lens_mm=38.0, fstop=2.2)
    cam.data.dof.focus_distance = 3.15
    scene.camera = cam
    out = OUT_DIR / "05_lantern_market_town.png"
    scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    return out


# ---------------------------------------------------------------------------
# SHOT 06: Earth From Orbit + Fresnel Atmosphere + Flailing Boss Ironjaw
# ---------------------------------------------------------------------------
def _make_earth_materials() -> tuple[bpy.types.Material, bpy.types.Material, bpy.types.Material]:
    # 1. Surface (NASA day + ocean specular)
    m_earth = bpy.data.materials.new("EarthSurface")
    m_earth.use_nodes = True
    nt = m_earth.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex_day = nt.nodes.new("ShaderNodeTexImage")
    tex_day.image = load_image(MANIFEST["earth"]["earth_day.jpg"]["file"], "sRGB")
    tex_spec = nt.nodes.new("ShaderNodeTexImage")
    tex_spec.image = load_image(MANIFEST["earth"]["earth_spec.jpg"]["file"], "Non-Color")
    nt.links.new(tex_day.outputs["Color"], bsdf.inputs["Base Color"])
    # Invert spec -> roughness so oceans glint softly while continents stay matte
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 0.85
    nt.links.new(tex_spec.outputs["Color"], inv.inputs[1])
    nt.links.new(inv.outputs["Value"], bsdf.inputs["Roughness"])

    # 2. Cloud layer (Three.js earth_clouds_1024.png stores clouds in ALPHA channel!)
    m_clouds = bpy.data.materials.new("EarthClouds")
    if hasattr(m_clouds, "surface_render_method"):
        m_clouds.surface_render_method = "BLENDED"
    ntc = m_clouds.node_tree
    bsdfc = ntc.nodes.get("Principled BSDF")
    tc = ntc.nodes.new("ShaderNodeTexImage")
    tc.image = load_image(MANIFEST["earth"]["earth_clouds.png"]["file"], "sRGB")
    bsdfc.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bsdfc.inputs["Roughness"].default_value = 0.9
    mult_c = ntc.nodes.new("ShaderNodeMath")
    mult_c.operation = "MULTIPLY"
    mult_c.inputs[1].default_value = 0.72
    ntc.links.new(tc.outputs["Alpha"], mult_c.inputs[0])
    ntc.links.new(mult_c.outputs["Value"], bsdfc.inputs["Alpha"])

    # 3. Fresnel glowing cyan-blue atmospheric halo ONLY at the outer horizon limb!
    m_atmo = bpy.data.materials.new("EarthAtmosphere")
    if hasattr(m_atmo, "surface_render_method"):
        m_atmo.surface_render_method = "BLENDED"
    nta = m_atmo.node_tree
    nta.nodes.clear()
    out = nta.nodes.new("ShaderNodeOutputMaterial")
    transp = nta.nodes.new("ShaderNodeBsdfTransparent")
    emit = nta.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (0.18, 0.68, 1.0, 1.0)
    emit.inputs["Strength"].default_value = 4.2
    lw = nta.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.25
    ramp = nta.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.58, (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.96, (0.85, 0.85, 0.85, 1.0)
    nta.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    mix = nta.nodes.new("ShaderNodeMixShader")
    nta.links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    nta.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nta.links.new(emit.outputs["Emission"], mix.inputs[2])
    nta.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m_earth, m_clouds, m_atmo


def render_shot_06() -> Path:
    scene = reset_scene()
    setup_hdri_world(scene, "space")
    add_sun_light("SpaceSun", (35, -30, 55), energy=5.5, color=(1.0, 0.96, 0.88), angle_deg=1.0)
    add_area_light("EarthBounce", (0.0, 1.5, -2.8), (0.0, -1.6, 0.8), energy=160.0, color=(0.35, 0.72, 1.0), size=4.0)
    add_area_light("BossFrontKey", (-2.2, -5.0, 2.2), (0.0, -1.6, 0.85), energy=90.0, color=(1.0, 0.94, 0.86), size=2.0)

    # Starfield backdrop
    star_mat = make_stylized_material("StarDot", (1.0, 0.98, 0.92), emission=(1.0, 0.97, 0.92), emission_strength=6.5)
    bm_s = bmesh.new()
    bmesh.ops.create_icosphere(bm_s, subdivisions=1, radius=0.045)
    m_star = bpy.data.meshes.new("StarMesh")
    bm_s.to_mesh(m_star)
    bm_s.free()
    m_star.materials.append(star_mat)
    rng = random.Random(77)
    for i in range(160):
        so = bpy.data.objects.new(f"Star_{i}", m_star)
        so.location = Vector((rng.uniform(-16, 16), rng.uniform(12, 32), rng.uniform(-12, 18)))
        sc = rng.uniform(0.4, 1.6)
        so.scale = (sc, sc, sc)
        _link(so)

    # Earth globe + cloud sphere + atmospheric halo (use primitive_uv_sphere_add so NASA equirectangular UVs exist!)
    m_earth, m_clouds, m_atmo = _make_earth_materials()
    earth_center = (0.0, 6.2, -2.2)

    def _uv_sphere(name: str, radius: float, mat: bpy.types.Material, rot_deg: tuple[float, float, float]) -> bpy.types.Object:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=radius, location=earth_center)
        obj = bpy.context.active_object
        obj.name = name
        obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        for p in obj.data.polygons:
            p.use_smooth = True
        obj.data.materials.append(mat)
        return obj

    e1 = _uv_sphere("EarthGlobe", 4.4, m_earth, (18, 0, -55))
    e2 = _uv_sphere("EarthClouds", 4.47, m_clouds, (18, 0, -40))
    e3 = _uv_sphere("EarthAtmo", 4.66, m_atmo, (0, 0, 0))
    e2.visible_shadow = False
    e3.visible_shadow = False

    # Blazing golden orbital contrail ring circling Earth!
    _add_glow_ring("OrbitContrail", earth_center, 4.92, 0.055, (74, 18, 0), (1.0, 0.82, 0.28), 11.0)
    _add_glow_ring("OrbitCore", earth_center, 4.92, 0.022, (74, 18, 0), (1.0, 0.97, 0.80), 16.0)

    # Boss Ironjaw tumbling & screaming wildly in low Earth orbit (disable shadows so he doesn't eclipse Earth!)
    boss = build_boss_ironjaw("BossOrbit", location=(0.0, -1.65, 0.15), rotation_z_deg=12.0, face_key="boss_scream", scale=0.74)
    for o in bpy.data.objects:
        if o.name.startswith("BossOrbit"):
            o.visible_shadow = False
    boss["root"].rotation_euler = (math.radians(-16), math.radians(14), math.radians(10))
    boss["arm_l"].rotation_euler = (math.radians(-148), math.radians(-26), math.radians(-28))
    boss["arm_r"].rotation_euler = (math.radians(-152), math.radians(26), math.radians(28))
    boss["leg_l"].rotation_euler = (math.radians(32), math.radians(-18), 0.0)
    boss["leg_r"].rotation_euler = (math.radians(-28), math.radians(18), 0.0)
    # Golden speed-rings behind flailing Boss
    _add_glow_ring("OrbitBoom1", (-0.35, -0.7, 0.85), 0.78, 0.025, (82, 18, 0), (1.0, 0.82, 0.28), 6.5)

    cam = create_camera("Cam_06", (0.0, -5.65, 0.65), (0.0, 0.8, 0.20), lens_mm=38.0, fstop=3.2)
    cam.data.dof.focus_distance = 4.15
    scene.camera = cam
    out = OUT_DIR / "06_earth_from_orbit.png"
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
        render_shot_05(),
        render_shot_06(),
    ]
    print("=== RENDERED 6 LOOK-DEV STILLS ===")
    for p in renders:
        print(f"  {p} ({p.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
