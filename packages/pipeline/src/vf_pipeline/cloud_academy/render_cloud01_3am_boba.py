"""
Full 24fps Animated Blender 5.2 EEVEE Next Renderer for:
  "4TB OF 3AM THOUGHTS" (`cloud01_3am_boba`) — Cloud IT Academy (100% Original Pop-Mart Vinyl-Toy)

Audio-First architecture:
  - Reads `episodes/cloud01_3am_boba/build/timeline.json` for exact frame-accurate sync.
  - 23 dynamic animated shots across 4 rich Pastel Sky IT Academy scenes + 2.00s pure black blackout.
  - Supports `--start-frame` and `--end-frame` for multi-shard parallel RTX 4050 rendering.
  - Pure black blackout frames are written directly via Pillow (0.001s/frame) for guaranteed #000000.
"""

from __future__ import annotations

import argparse
import json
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
    build_boba_cup,
    build_chief_patch,
    build_mochi_intern,
    build_server_bot,
    make_cloud_decal_material,
)

BUILD_DIR = REPO_ROOT / "episodes" / "cloud01_3am_boba" / "build"
FRAMES_DIR = BUILD_DIR / "frames"


def smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


def set_face_tex(obj: bpy.types.Object, tex_file: str, emissive: bool = False, strength: float = 3.0) -> None:
    mat = make_cloud_decal_material(tex_file, emissive=emissive, emission_strength=strength, alpha_blend=not emissive)
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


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
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(size) * 0.35), segments=3, affect="EDGES", clamp_overlap=True)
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
    emission_strength: float = 2.5,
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


def _set_cam(
    cam: bpy.types.Object,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    lens_mm: float = 42.0,
    fstop: float | None = 2.4,
    roll_deg: float = 0.0,
    focus_override: float | None = None,
) -> None:
    cam.location = Vector(loc)
    direction = Vector(target) - cam.location
    rot_q = direction.to_track_quat("-Z", "Y")
    cam.rotation_euler = rot_q.to_euler()
    if abs(roll_deg) > 0.01:
        cam.rotation_euler.rotate_axis("Z", math.radians(roll_deg))
    cam.data.lens = lens_mm
    if fstop is not None:
        cam.data.dof.use_dof = True
        cam.data.dof.focus_distance = focus_override if focus_override is not None else direction.length
        cam.data.dof.aperture_fstop = fstop
    else:
        cam.data.dof.use_dof = False


def _add_server_rack(name: str, loc: tuple[float, float, float], rot_deg=(0, 0, 0), glitch: bool = False) -> bpy.types.Object:
    root = bpy.data.objects.new(name, None)
    root.location = Vector(loc)
    root.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    _link(root)
    body = make_stylized_material("SrvPearl", (0.94, 0.96, 0.99), roughness=0.22, coat=0.72)
    mint = make_stylized_material("SrvMint", (0.58, 0.92, 0.86), roughness=0.28, coat=0.45)
    col = (1.0, 0.20, 0.62) if glitch else (0.24, 0.92, 1.0)
    glow = make_stylized_material(f"SrvGlow_{glitch}", col, emission=col, emission_strength=6.0)
    _box(f"{name}_B", (1.22, 0.88, 3.25), 0.14, body, (0, 0, 1.62), parent=root)
    _box(f"{name}_T", (1.28, 0.80, 0.20), 0.06, mint, (0, 0, 3.20), parent=root)
    for bz in (0.65, 1.15, 1.65, 2.15, 2.65):
        _box(f"{name}_L_{bz}", (0.84, 0.06, 0.10), 0.02, glow, (0, -0.44, bz), parent=root)
    return root


def _add_holo_earth(loc: tuple[float, float, float], radius: float = 1.2, glitch: bool = False) -> tuple[bpy.types.Object, list[bpy.types.Object]]:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=44, ring_count=22, radius=radius, location=loc)
    earth = bpy.context.active_object
    earth.name = "HoloEarth"
    for p in earth.data.polygons:
        p.use_smooth = True
    mat = bpy.data.materials.new("HoloEarthMat")
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_image(MANIFEST["earth"]["earth_day.jpg"]["file"], "sRGB")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.85 if not glitch else 1.45
    bsdf.inputs["Roughness"].default_value = 0.25
    earth.data.materials.append(mat)
    earth.visible_shadow = False

    ring_col = (1.0, 0.22, 0.68) if glitch else (0.35, 0.95, 1.0)
    rmat = make_stylized_material(f"HoloRing_{glitch}", ring_col, emission=ring_col, emission_strength=5.8)
    r1 = _torus("HoloRing1", radius * 1.32, 0.025, rmat, loc, (72, 14 if glitch else 8, 0))
    rings = [r1]
    if glitch:
        rings.append(_torus("HoloRing2", radius * 1.48, 0.022, rmat, loc, (26, -38, 12)))
    return earth, rings


def _build_pastel_world(scene: bpy.types.Scene, glitch: bool = False) -> tuple[list[bpy.types.Object], bpy.types.Object]:
    if glitch:
        setup_hdri_world(scene, "sunset_golden", strength=0.95, rotation_z_deg=240.0, bg_tint=(0.95, 0.45, 0.85))
    else:
        setup_hdri_world(scene, "alpine_snow", strength=1.15, rotation_z_deg=110.0, bg_tint=(1.0, 0.90, 0.86))

    floor_mat = make_stylized_material(
        f"SkyMarble_{glitch}",
        (0.95, 0.94, 0.98) if not glitch else (0.86, 0.78, 0.94),
        roughness=0.14,
        coat=0.75,
    )
    trim_gold = make_stylized_material("SkyGoldTrim", (0.98, 0.80, 0.36), roughness=0.20, metallic=0.88)
    floor = _box("TerraceFloor", (18.0, 24.0, 0.36), 0.08, floor_mat, (0.0, 4.0, -0.18))
    _box("FloorEdgeGold", (18.2, 0.16, 0.14), 0.03, trim_gold, (0.0, 16.0, 0.02))

    c_peach = make_stylized_material(
        f"CloudPeach_{glitch}",
        (1.0, 0.86, 0.82) if not glitch else (1.0, 0.54, 0.80),
        roughness=0.92,
        emission=(1.0, 0.78, 0.74) if not glitch else (0.95, 0.30, 0.70),
        emission_strength=0.45,
    )
    c_cream = make_stylized_material("CloudCream", (0.98, 0.96, 1.0), roughness=0.94, emission=(0.86, 0.92, 1.0), emission_strength=0.35)
    rng = random.Random(101)
    clouds = []
    for i in range(28):
        cx = rng.uniform(-16.0, 16.0)
        cy = rng.uniform(12.5, 27.0)
        cz = rng.uniform(-2.0, 11.0)
        r = rng.uniform(1.4, 3.0)
        clouds.append(_sphere(f"Cloud_{i}", r, (1.55, 0.85, 0.68), c_peach if i % 2 == 0 else c_cream, (cx, cy, cz), segments=16))
    return clouds, floor


def _reset_scene() -> bpy.types.Scene:
    clear_image_cache()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    # 28 samples w/ raytracing + AgX + bloom renders ~0.35s/frame on RTX 4050 while staying super clean!
    setup_eevee_cinematic(scene, width=1080, height=1920, fps=24, samples=28, glare_threshold=1.15)
    scene.view_settings.exposure = 0.12
    return scene


# ===========================================================================
# SCENE BUILDERS (Built once per scene group, animated smoothly per frame!)
# ===========================================================================
def build_scene_peaceful(scene: bpy.types.Scene) -> dict:
    """Used for Act 0 (Hook + Pearl Drop + Slurp) AND Act 5 (Peaceful Reboot + Twist + Loop)."""
    clouds, _ = _build_pastel_world(scene, glitch=False)
    add_sun_light("PastelSun", (48, -22, 145), energy=3.6, color=(1.0, 0.92, 0.82), angle_deg=4.0)
    add_area_light("Key", (-1.8, -2.4, 2.3), (0, 0, 1.3), energy=115.0, color=(1.0, 0.96, 0.92), size=2.2)
    boba_glow = add_area_light("VioletGlow", (0.0, -0.65, 1.1), (0, 0, 1.4), energy=15.0, color=(0.88, 0.22, 1.0), size=0.5)

    for sx in (-3.2, -1.7, 1.7, 3.2):
        _add_server_rack(f"Srv_{sx}", (sx, 5.2 + abs(sx) * 0.4, 0.0), (0, 0, -14 if sx > 0 else 14), glitch=False)
    earth, rings = _add_holo_earth((0.0, 6.2, 2.4), radius=1.18, glitch=False)
    sign_3am = _ui_panel("Sign3AM", 1.75, 0.88, "ui_server_3am.png", (1.85, 3.2, 2.45), (0, 0, -18), 2.3)

    # Glossy ivory desk counter for Mochi's boba & rolling pearl twist!
    desk_mat = make_stylized_material("DeskIvory", (0.97, 0.96, 0.99), roughness=0.14, coat=0.8)
    desk = _box("Desk", (1.6, 0.75, 0.72), 0.06, desk_mat, (0.85, -0.55, 0.36))

    # Loose animated glowing 4TB 3AM violet pearl (drops into cup in Act 0 & rolls on desk in Act 5!)
    pearl_mat = make_stylized_material("Loose3AMPearl", (0.86, 0.16, 1.0), roughness=0.12, emission=(0.85, 0.14, 1.0), emission_strength=4.8)
    loose_pearl = _sphere("Loose3AMPearl", 0.052, mat=pearl_mat, location=(1.25, -0.55, 0.77), segments=20)
    desk_boba = build_boba_cup("DeskBoba", desk, (-0.18, -0.05, 0.36), (0, 0, 0), glowing_3am_pearl=False)

    # Characters
    mochi = build_mochi_intern("Mochi", (0.0, 0.0, 0.0), 4.0, face_tex="mochi_cute.png", hold_boba=True)
    patch = build_chief_patch("Patch", (-1.55, 1.4, 0.0), (0, 0, 18), face_tex="boss_relief.png")
    bot1 = build_server_bot("Bot1", (-1.85, 2.5, 1.05), (0, 0, 22), screen_tex="bot_happy.png", scale=0.84, accent_color=(0.25, 0.95, 0.88))
    bot2 = build_server_bot("Bot2", (2.15, 2.8, 1.25), (0, 0, -24), screen_tex="bot_happy.png", scale=0.80, accent_color=(0.25, 0.95, 0.88))

    # Find straw pearl inside Mochi's held boba for smooth slurp-up animation!
    straw_pearl = bpy.data.objects.get("Mochi_Boba_3AMPearl")
    cam = create_camera("Cam", (0.0, -3.4, 1.5), (0.0, 0.0, 1.3), lens_mm=48.0, fstop=2.2)
    scene.camera = cam
    return {
        "cam": cam,
        "clouds": clouds,
        "earth": earth,
        "rings": rings,
        "mochi": mochi,
        "patch": patch,
        "bot1": bot1,
        "bot2": bot2,
        "boba_glow": boba_glow,
        "straw_pearl": straw_pearl,
        "desk": desk,
        "desk_boba": desk_boba,
        "loose_pearl": loose_pearl,
        "sign_3am": sign_3am,
    }


def build_scene_chaos(scene: bpy.types.Scene) -> dict:
    """Used for Act 2 (Zero-G Glitch Chaos) & Act 3 (10.5s Anti-Gravity Parkour Montage!)."""
    clouds, _ = _build_pastel_world(scene, glitch=True)
    add_sun_light("GlitchSun", (48, -20, 135), energy=3.0, color=(1.0, 0.82, 0.90), angle_deg=3.5)
    alarm_light = add_area_light("MagentaAlert", (2.8, -2.5, 3.8), (0, 0, 1.8), energy=220.0, color=(1.0, 0.22, 0.66), size=3.0)
    add_area_light("CyanFill", (-2.6, -3.2, 2.2), (0, 0, 1.8), energy=165.0, color=(0.55, 0.94, 1.0), size=2.6)

    # Tilted floating glass server monoliths
    srvs = [
        _add_server_rack("SrvC1", (-2.6, 3.8, 0.6), (14, -22, 18), glitch=True),
        _add_server_rack("SrvC2", (2.8, 4.8, 1.1), (-16, 18, -22), glitch=True),
        _add_server_rack("SrvC3", (-1.9, 1.6, -1.1), (18, 28, -14), glitch=True),
        _add_server_rack("SrvC4", (2.0, 3.5, 0.3), (-14, -24, 20), glitch=True),
    ]
    earth, rings = _add_holo_earth((0.0, 6.0, 3.4), radius=1.32, glitch=True)
    cd_panel = _ui_panel("CountdownHolo", 3.25, 1.62, "ui_countdown.png", (0.12, 4.9, 5.05), (10, 0, 0), 2.7)

    mochi = build_mochi_intern("MochiChaos", (0.0, -0.3, 1.0), -18.0, face_tex="mochi_determined.png", hold_boba=False)
    patch = build_chief_patch("PatchChaos", (-0.1, 0.3, 1.55), (-14, 24, -8), face_tex="boss_furious.png")
    bot1 = build_server_bot("Bot404_1", (1.28, -1.25, 0.95), (12, -18, -26), screen_tex="bot_404.png", scale=0.92, accent_color=(1.0, 0.22, 0.66))
    bot2 = build_server_bot("BotPanic_2", (-1.55, 0.9, 2.5), (-10, 22, 24), screen_tex="bot_panic.png", scale=0.84, accent_color=(1.0, 0.78, 0.20))
    bot3 = build_server_bot("Bot404_3", (1.55, 2.3, 3.3), (18, 12, -18), screen_tex="bot_404.png", scale=0.80, accent_color=(1.0, 0.22, 0.66))

    # Swirling anti-gravity sticky notes, coffee mugs & neon speed streaks
    mug_mat = make_stylized_material("MugMat", (1.0, 0.94, 0.86), roughness=0.22, coat=0.7)
    coffee_mat = make_stylized_material("CoffeeMat", (0.28, 0.14, 0.08), roughness=0.14, coat=0.9)
    note_y = make_stylized_material("StickyY", (1.0, 0.90, 0.36), roughness=0.55)
    note_p = make_stylized_material("StickyP", (1.0, 0.56, 0.78), roughness=0.55)
    rng = random.Random(202)
    floaters = []
    for i in range(16):
        o = _box(
            f"Note_{i}",
            (0.24, 0.24, 0.015),
            0.004,
            note_y if i % 2 == 0 else note_p,
            (rng.uniform(-2.6, 2.6), rng.uniform(-1.2, 4.2), rng.uniform(0.5, 4.4)),
            (rng.uniform(0, 180), rng.uniform(0, 180), rng.uniform(0, 180)),
        )
        floaters.append((o, Vector(o.location), rng.uniform(1.0, 2.5), rng.uniform(0, 6.28)))
    mugs = []
    for idx, pos in enumerate(((-1.05, -1.0, 1.45), (0.95, 0.4, 2.15), (-0.4, 1.5, 1.1))):
        m = _capsule(f"Mug_{idx}", 0.12, 0.12, 0.24, mug_mat, pos, (38, -24, 15))
        b = _sphere(f"Blob_{idx}", 0.095, (1.2, 0.9, 1.1), coffee_mat, (0.14, -0.06, 0.22), parent=m)
        mugs.append((m, Vector(pos), idx * 1.7))

    streak_m = make_stylized_material("CyanStreak", (0.35, 0.96, 1.0), emission=(0.35, 0.96, 1.0), emission_strength=7.5)
    streaks = [
        _capsule(f"Spd_{i}", 0.018, 0.018, 3.6, streak_m, (sx, sy, sz), (78, -16, 10))
        for i, (sx, sy, sz) in enumerate(((-1.35, 1.0, 2.1), (1.30, 0.8, 1.5), (-0.75, 2.6, 3.1), (0.85, 2.2, 2.8)))
    ]

    cam = create_camera("Cam", (0.15, -4.6, 1.7), (0.0, 0.6, 2.0), lens_mm=34.0, fstop=2.5)
    scene.camera = cam
    return {
        "cam": cam,
        "clouds": clouds,
        "alarm_light": alarm_light,
        "srvs": srvs,
        "earth": earth,
        "rings": rings,
        "cd_panel": cd_panel,
        "mochi": mochi,
        "patch": patch,
        "bots": [bot1, bot2, bot3],
        "floaters": floaters,
        "mugs": mugs,
        "streaks": streaks,
    }


def build_scene_plug(scene: bpy.types.Scene) -> dict:
    """Used for Act 4 (Giant Red Earth Power Plug Climax + OS Reboot Light Burst)."""
    clouds, _ = _build_pastel_world(scene, glitch=False)
    add_sun_light("ClimaxSun", (50, -18, 140), energy=3.8, color=(1.0, 0.90, 0.78), angle_deg=3.0)
    add_area_light("PlugKey", (-2.2, -3.2, 2.4), (0.2, 0.2, 1.4), energy=155.0, color=(1.0, 0.96, 0.90), size=2.4)
    spark_light = add_area_light("SparkGlow", (0.7, -0.4, 1.4), (0.0, 0.0, 1.4), energy=110.0, color=(0.32, 0.94, 1.0), size=1.0)

    ivory = make_stylized_material("PillarIvory", (0.95, 0.95, 0.98), roughness=0.22, coat=0.65)
    socket_dark = make_stylized_material("SocketDark", (0.14, 0.16, 0.24), roughness=0.32)
    red_plug = make_stylized_material("GiantRedPlug", (0.96, 0.14, 0.20), roughness=0.18, coat=0.92)
    brass = make_stylized_material("PlugBrass", (0.98, 0.78, 0.24), roughness=0.18, metallic=0.95)
    cord_dark = make_stylized_material("PlugCord", (0.16, 0.18, 0.26), roughness=0.38, coat=0.35)
    arc_mat = make_stylized_material("ElectricArc", (0.38, 0.96, 1.0), emission=(0.38, 0.96, 1.0), emission_strength=10.5)

    _box("PowerPillar", (1.8, 1.8, 5.2), 0.16, ivory, (1.55, 0.4, 2.6))
    # Properly shifted left so ALL of "EARTH POWER / DO NOT UNPLUG" fits cleanly inside 9:16 frame!
    warn_sign = _ui_panel("PlugWarnSign", 1.50, 0.75, "ui_plug_warn.png", (1.10, -0.54, 2.75), (0, 0, 0), 2.2)
    status_holo = _ui_panel("StatusHolo", 2.65, 1.32, "ui_cd_00.png", (-0.35, 3.8, 4.15), (6, 0, 0), 2.6)
    _box("OutletPlate", (0.14, 0.95, 0.95), 0.04, socket_dark, (0.65, 0.4, 1.42))

    # Movable Giant Red Plug Group!
    plug_root = bpy.data.objects.new("PlugRoot", None)
    plug_root.location = Vector((0.28, 0.4, 1.42))
    _link(plug_root)
    _box("RedPlugBody", (0.62, 0.54, 0.54), 0.14, red_plug, (0.0, 0.0, 0.0), parent=plug_root)
    _capsule("PlugGrip", 0.20, 0.16, 0.34, red_plug, (-0.38, 0.0, 0.0), (0, 90, 0), parent=plug_root)
    _box("Prong1", (0.38, 0.08, 0.14), 0.02, brass, (0.36, -0.14, 0.0), parent=plug_root)
    _box("Prong2", (0.38, 0.08, 0.14), 0.02, brass, (0.36, 0.14, 0.0), parent=plug_root)
    _capsule("CableOut", 0.10, 0.10, 1.8, cord_dark, (-1.25, 0.0, -0.25), (0, 74, 0), parent=plug_root)

    spark_ring = _torus("SparkRing", 0.30, 0.018, arc_mat, (0.56, 0.4, 1.42), (0, 90, 0))
    spark_bolts = [
        _capsule("SparkB1", 0.014, 0.014, 0.38, arc_mat, (0.52, 0.35, 1.24), (35, 70, 20)),
        _capsule("SparkB2", 0.014, 0.014, 0.38, arc_mat, (0.52, 0.35, 1.58), (-35, 70, -20)),
    ]

    mochi = build_mochi_intern("MochiPlug", (-0.68, 0.32, 0.0), 78.0, face_tex="mochi_determined.png", hold_boba=False)
    bot = build_server_bot("BotWatch", (-1.15, 2.35, 1.85), (4, 12, -16), screen_tex="bot_panic.png", scale=0.88, accent_color=(1.0, 0.78, 0.22))
    earth, rings = _add_holo_earth((-0.35, 7.2, 3.65), radius=1.45, glitch=True)

    cam = create_camera("Cam", (-0.25, -5.25, 1.65), (0.05, 0.5, 1.80), lens_mm=34.0, fstop=2.4)
    scene.camera = cam
    return {
        "cam": cam,
        "clouds": clouds,
        "spark_light": spark_light,
        "plug_root": plug_root,
        "spark_ring": spark_ring,
        "spark_bolts": spark_bolts,
        "warn_sign": warn_sign,
        "status_holo": status_holo,
        "mochi": mochi,
        "bot": bot,
        "earth": earth,
        "rings": rings,
    }


def _set_visible(obj: bpy.types.Object | None, vis: bool) -> None:
    if obj is None:
        return
    obj.hide_render = not vis
    for ch in obj.children_recursive:
        ch.hide_render = not vis


def main() -> None:
    # Parse args after `--`
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--start-frame", type=int, default=0)
    ap.add_argument("--end-frame", type=int, default=-1)
    args = ap.parse_args(argv)

    tl = json.loads((BUILD_DIR / "timeline.json").read_text())
    fps = tl["fps"]
    total_frames = tl["total_frames"]
    m = tl["markers"]
    cues_by_id = {c["id"]: c for c in tl["cues"]}

    f_start = max(0, args.start_frame)
    f_end = total_frames if args.end_frame < 0 else min(total_frames, args.end_frame)
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)

    # Pre-build a pure #000000 1080x1920 PNG in pure Python stdlib (zero Pillow dep inside Blender!)
    import struct, zlib

    def _make_black_png_bytes(w: int, h: int) -> bytes:
        def _chunk(ctype: bytes, data: bytes) -> bytes:
            c = ctype + data
            return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)
        ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
        raw = b"\x00" + (b"\x00" * (w * 3))
        idat = zlib.compress(raw * h, level=1)
        return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")

    black_png_bytes = _make_black_png_bytes(1080, 1920)

    # Determine which scene group each frame belongs to so we only rebuild scenes 3-4 times total!
    def scene_group_for_time(t: float) -> str:
        if t < m["chaos_start"]:
            return "peaceful_intro"
        if t < m["plug_start"]:
            return "chaos_parkour"
        if t < m["blackout_start"]:
            return "plug_climax"
        if t < m["blackout_end"]:
            return "blackout"
        if t < m["reboot_chime"] + 1.35:
            return "plug_reboot"
        return "peaceful_outro"

    active_group: str | None = None
    ctx: dict = {}

    for fi in range(f_start, f_end):
        out_png = FRAMES_DIR / f"frame_{fi:04d}.png"
        t = fi / float(fps)
        grp = scene_group_for_time(t)

        if grp == "blackout":
            out_png.write_bytes(black_png_bytes)
            continue

        # Build / switch Blender scene only when group transitions
        need_type = "peaceful" if grp.startswith("peaceful") else ("chaos" if grp == "chaos_parkour" else "plug")
        if active_group != need_type:
            scene = _reset_scene()
            if need_type == "peaceful":
                ctx = build_scene_peaceful(scene)
            elif need_type == "chaos":
                ctx = build_scene_chaos(scene)
            else:
                ctx = build_scene_plug(scene)
            active_group = need_type
            print(f"[shard] Built Blender scene '{need_type}' at frame {fi} (t={t:.2f}s)")

        scene = bpy.context.scene

        # ==============================================================
        # ANIMATE EXACT FRAME STATE (23 DYNAMIC SHOTS!)
        # ==============================================================
        if grp == "peaceful_intro":
            _set_visible(ctx["patch"]["root"], False)
            _set_visible(ctx["desk"], False)
            _set_visible(ctx["mochi"]["root"], True)
            ctx["earth"].rotation_euler = (math.radians(16), 0, math.radians(-50 + t * 22))
            ctx["bot1"].location.z = 1.05 + 0.14 * math.sin(t * 3.4)
            ctx["bot2"].location.z = 1.25 + 0.14 * math.cos(t * 2.9)

            # Shot 1 (0.0 -> 2.1s): Sweeping wide pastel Cloud IT Academy reveal!
            if t < 2.1:
                u = smoothstep(t / 2.1)
                set_face_tex(ctx["mochi"]["face"], "mochi_cute.png")
                _set_visible(ctx["loose_pearl"], False)
                if ctx["straw_pearl"]:
                    ctx["straw_pearl"].location.z = 0.12
                ctx["mochi"]["root"].location = Vector((0.0, 0.0, 0.02 * abs(math.sin(t * 4.5))))
                ctx["mochi"]["head"].rotation_euler = (math.radians(4 * math.sin(t * 2.5)), 0, math.radians(8 * math.sin(t * 1.8)))
                ctx["boba_glow"].data.energy = 8.0
                _set_cam(ctx["cam"], lerp3((-1.2, -5.2, 2.2), (-0.35, -3.5, 1.55), u), lerp3((0.0, 2.5, 1.9), (0.0, 0.3, 1.35), u), lens_mm=lerp(36, 48, u), fstop=2.4)

            # Shot 2 (2.1 -> slurp_start): Glowing 4TB pearl drops from 3AM server into cup!
            elif t < m["slurp_start"]:
                u = smoothstep((t - 2.1) / max(0.01, m["slurp_start"] - 2.1))
                set_face_tex(ctx["mochi"]["face"], "mochi_cute.png")
                _set_visible(ctx["loose_pearl"], True)
                # Pearl arcs cleanly from above into Mochi's boba dome lid right on pearl_plop!
                plop_u = max(0.0, min(1.0, (t - 2.1) / max(0.01, m["pearl_plop"] - 2.1)))
                px = lerp(0.85, 0.0, plop_u)
                py = lerp(-0.1, -0.43, plop_u)
                pz = lerp(2.15, 1.04, plop_u * plop_u)
                ctx["loose_pearl"].location = Vector((px, py, pz))
                if t >= m["pearl_plop"]:
                    _set_visible(ctx["loose_pearl"], False)
                    ctx["boba_glow"].data.energy = 34.0
                else:
                    ctx["boba_glow"].data.energy = 14.0
                if ctx["straw_pearl"]:
                    ctx["straw_pearl"].location.z = 0.14 if t < m["pearl_plop"] else 0.24
                _set_cam(ctx["cam"], lerp3((0.45, -2.15, 1.48), (0.18, -1.85, 1.18), u), (0.08, -0.35, 1.18), lens_mm=56.0, fstop=1.9)

            # Shot 3 (slurp_start -> glitch_zap): Hero close-up — giant violet pearl zips UP the straw!
            elif t < m["glitch_zap"]:
                u = smoothstep((t - m["slurp_start"]) / max(0.01, m["glitch_zap"] - m["slurp_start"]))
                _set_visible(ctx["loose_pearl"], False)
                set_face_tex(ctx["mochi"]["face"], "mochi_cute.png" if u < 0.65 else "mochi_slurp_glitch.png")
                if ctx["straw_pearl"]:
                    ctx["straw_pearl"].location.z = lerp(0.22, 0.47, u)
                ctx["boba_glow"].data.energy = lerp(28.0, 58.0, u)
                ctx["mochi"]["torso"].scale = Vector((1.0 + 0.04 * math.sin(u * math.pi), 1.0, 1.0 - 0.03 * math.sin(u * math.pi)))
                _set_cam(ctx["cam"], lerp3((-0.24, -2.55, 1.38), (-0.12, -2.05, 1.44), u), (0.0, -0.1, 1.38), lens_mm=60.0, fstop=1.8)

            # Shot 4 (glitch_zap -> chaos_start): Shock glitch zoom-in ("Uh... why is this boba spicy?")!
            else:
                u = smoothstep((t - m["glitch_zap"]) / max(0.01, m["chaos_start"] - m["glitch_zap"]))
                _set_visible(ctx["loose_pearl"], False)
                set_face_tex(ctx["mochi"]["face"], "mochi_slurp_glitch.png")
                if ctx["straw_pearl"]:
                    ctx["straw_pearl"].location.z = 0.49
                jitter = 0.025 * math.sin(t * 48.0) * (1.0 - u)
                ctx["mochi"]["head"].rotation_euler = (math.radians(-6 + 4 * math.sin(t * 14)), math.radians(5 * math.cos(t * 12)), math.radians(-4))
                ctx["boba_glow"].data.energy = 65.0 + 25.0 * math.sin(t * 32.0)
                _set_cam(ctx["cam"], (-0.22 + jitter, lerp(-2.35, -2.75, u), 1.45 + jitter * 0.5), (0.02, 0.0, 1.36), lens_mm=54.0, fstop=2.0, roll_deg=4.0 * math.sin(t * 18) * (1.0 - u))

        elif grp == "chaos_parkour":
            # Animate continuous anti-gravity world chaos!
            ctx["alarm_light"].data.energy = 175.0 + 115.0 * (0.5 + 0.5 * math.sin(t * 11.0))
            ctx["earth"].rotation_euler = (math.radians(48 + 14 * math.sin(t * 3.0)), math.radians(24 * math.cos(t * 2.5)), math.radians(t * 65))
            for idx, r in enumerate(ctx["rings"]):
                r.rotation_euler = (math.radians(72 + t * 55 * (1 if idx == 0 else -1)), math.radians(22 + t * 35), 0)
            for o, base_pos, spd, ph in ctx["floaters"]:
                o.location = base_pos + Vector((0.22 * math.sin(t * spd + ph), 0.15 * math.cos(t * spd), 0.35 * math.sin(t * spd * 0.8 + ph)))
                o.rotation_euler = (t * spd * 0.9, t * spd * 0.7, ph)
            for mug, base_pos, ph in ctx["mugs"]:
                mug.location = base_pos + Vector((0.18 * math.sin(t * 2.2 + ph), 0.0, 0.32 * math.cos(t * 1.9 + ph)))
                mug.rotation_euler = (math.radians(35 + t * 48), math.radians(-24 + t * 32), ph)
            for idx, b in enumerate(ctx["bots"]):
                b.location.z += 0.0  # driven per-shot below

            who_e = cues_by_id["boss_who"]["end"]
            bot_e = cues_by_id["bot_404"]["end"]
            reb_e = cues_by_id["boss_reboot"]["end"]

            # ---- ACT 2: ZERO-G CHAOS DIALOGUE (Shots 5-8) ----
            if t < who_e + 0.10:
                # Shot 5: Furious Chief Patch floating upside-down/tilted!
                u = smoothstep((t - m["chaos_start"]) / max(0.01, (who_e + 0.10) - m["chaos_start"]))
                _set_visible(ctx["mochi"]["root"], False)
                _set_visible(ctx["patch"]["root"], True)
                _set_visible(ctx["cd_panel"], False)
                for s in ctx["streaks"]:
                    _set_visible(s, False)
                ctx["patch"]["root"].location = Vector((-0.15, 0.25, 1.55 + 0.25 * math.sin(t * 3.2)))
                ctx["patch"]["root"].rotation_euler = (math.radians(-14 + 10 * math.sin(t * 4)), math.radians(22 + 12 * math.cos(t * 3)), math.radians(-8))
                ctx["patch"]["arm_l"].rotation_euler = (math.radians(-145 + 24 * math.sin(t * 14)), 0, math.radians(-28))
                ctx["patch"]["arm_r"].rotation_euler = (math.radians(-135 - 24 * math.sin(t * 14)), 0, math.radians(32))
                ctx["bots"][0].location = Vector((1.28, -1.25, 0.95 + 0.22 * math.sin(t * 4.5)))
                ctx["bots"][0].rotation_euler = (math.radians(12), math.radians(-18), math.radians(-26 + 15 * math.sin(t * 6)))
                ctx["bots"][1].location = Vector((-1.55, 0.9, 2.55 + 0.25 * math.cos(t * 3.8)))
                ctx["bots"][2].location = Vector((1.55, 2.3, 3.45 + 0.22 * math.sin(t * 3.5)))
                shake = 0.04 * math.sin(t * 38.0)
                _set_cam(ctx["cam"], (0.18 + shake, lerp(-4.8, -4.15, u), 1.72 + shake), (0.05, 0.5, 2.0), lens_mm=34.0, fstop=2.8, roll_deg=-6.0 + 3.0 * math.sin(t * 7))

            elif t < bot_e + 0.14:
                # Shot 6: Close-up spinning 404 Server-Bot ("ERROR 404! GRAVITY LOST!")!
                u = smoothstep((t - (who_e + 0.10)) / max(0.01, (bot_e + 0.14) - (who_e + 0.10)))
                _set_visible(ctx["mochi"]["root"], False)
                _set_visible(ctx["patch"]["root"], True)
                _set_visible(ctx["cd_panel"], False)
                ctx["bots"][0].location = Vector((0.0, -1.2, 1.45 + 0.18 * math.sin(t * 8.0)))
                ctx["bots"][0].rotation_euler = (math.radians(10 * math.sin(t * 12)), math.radians(16 * math.cos(t * 10)), math.radians(18 * math.sin(t * 6)))
                _set_cam(ctx["cam"], lerp3((0.35, -3.35, 1.95), (-0.15, -2.75, 2.05), u), (0.0, -1.2, 2.15), lens_mm=50.0, fstop=2.0, roll_deg=5.0 * math.sin(t * 10))

            elif t < reb_e + 0.10:
                # Shot 7: Wide Chaos + Hologram Countdown 00:29.9!
                u = smoothstep((t - (bot_e + 0.14)) / max(0.01, (reb_e + 0.10) - (bot_e + 0.14)))
                _set_visible(ctx["mochi"]["root"], False)
                _set_visible(ctx["patch"]["root"], True)
                _set_visible(ctx["cd_panel"], True)
                set_face_tex(ctx["cd_panel"], "ui_countdown.png", emissive=True, strength=2.8)
                ctx["cd_panel"].location = Vector((0.0, 4.6, 4.75))
                ctx["patch"]["root"].location = Vector((-0.65, 0.2, 1.35 + 0.20 * math.sin(t * 4.5)))
                ctx["patch"]["root"].rotation_euler = (math.radians(-8), math.radians(14), math.radians(-16))
                ctx["patch"]["arm_r"].rotation_euler = (math.radians(-115), 0, math.radians(-10))
                ctx["bots"][0].location = Vector((1.45, 0.4, 2.15 + 0.25 * math.sin(t * 5)))
                _set_cam(ctx["cam"], lerp3((0.4, -5.6, 1.55), (-0.15, -5.0, 2.05), u), (0.0, 2.5, 3.0), lens_mm=30.0, fstop=3.2, roll_deg=-4.0)

            elif t < m["parkour_start"]:
                # Shot 8: Heroic Snap-Cut on Mochi ("On it!")!
                u = smoothstep((t - (reb_e + 0.10)) / max(0.01, m["parkour_start"] - (reb_e + 0.10)))
                _set_visible(ctx["mochi"]["root"], True)
                _set_visible(ctx["patch"]["root"], False)
                _set_visible(ctx["cd_panel"], True)
                set_face_tex(ctx["cd_panel"], "ui_countdown.png", emissive=True, strength=2.7)
                ctx["mochi"]["root"].location = Vector((0.0, -0.5, lerp(0.15, 0.72, u)))
                ctx["mochi"]["root"].rotation_euler = (math.radians(lerp(0, 14, u)), 0, math.radians(-12))
                ctx["mochi"]["arm_l"].rotation_euler = (math.radians(-135), 0, math.radians(-18))
                ctx["mochi"]["arm_r"].rotation_euler = (math.radians(-45), 0, math.radians(16))
                _set_cam(ctx["cam"], lerp3((-0.35, -3.25, 1.25), (-0.15, -2.85, 1.45), u), (0.0, -0.5, 1.55), lens_mm=44.0, fstop=2.0)

            # ---- ACT 3: 10.5s ZERO-DIALOGUE PARKOUR MONTAGE (Shots 9-15, rapid 1.5s cuts!) ----
            else:
                pt = t - m["parkour_start"]
                _set_visible(ctx["mochi"]["root"], True)
                _set_visible(ctx["patch"]["root"], False)
                _set_visible(ctx["cd_panel"], True)
                for s in ctx["streaks"]:
                    _set_visible(s, True)
                    s.location.y = ((s.location.y - 0.55) % 6.0) - 1.5

                # Live ticking countdown board!
                if pt < 2.8:
                    set_face_tex(ctx["cd_panel"], "ui_countdown.png", emissive=True, strength=2.7)
                elif pt < 5.6:
                    set_face_tex(ctx["cd_panel"], "ui_cd_21.png", emissive=True, strength=2.8)
                elif pt < 8.4:
                    set_face_tex(ctx["cd_panel"], "ui_cd_12.png", emissive=True, strength=2.9)
                else:
                    set_face_tex(ctx["cd_panel"], "ui_cd_04.png", emissive=True, strength=3.1)

                shot_idx = min(6, int(pt / 1.5))
                u = smoothstep((pt - shot_idx * 1.5) / 1.5)
                ctx["cd_panel"].location = Vector((0.15, 5.0, 5.15))

                if shot_idx == 0:
                    # Shot 9: First big zero-G leap off tilting server rack!
                    ctx["mochi"]["root"].location = Vector((lerp(-0.9, 0.35, u), lerp(0.4, -0.6, u), 0.75 + 0.95 * math.sin(u * math.pi)))
                    ctx["mochi"]["root"].rotation_euler = (math.radians(22), math.radians(-16), math.radians(-24))
                    ctx["mochi"]["arm_l"].rotation_euler = (math.radians(-135), 0, math.radians(-18))
                    ctx["mochi"]["leg_l"].rotation_euler = (math.radians(-48), 0, 0)
                    ctx["mochi"]["leg_r"].rotation_euler = (math.radians(48), 0, 0)
                    ctx["bots"][0].location = Vector((1.65, 2.2, 2.15 + 0.25 * math.sin(t * 7)))
                    _set_cam(ctx["cam"], lerp3((-0.9, -4.4, 1.3), (-0.45, -4.1, 1.5), u), (0.0, 0.8, 2.2), lens_mm=32.0, fstop=2.2, roll_deg=8.0)

                elif shot_idx == 1:
                    # Shot 10: Mid-air barrel roll dodging giant floating coffee mugs!
                    ctx["mochi"]["root"].location = Vector((lerp(0.65, -0.45, u), -0.8, 1.45 + 0.22 * math.sin(u * math.pi)))
                    ctx["mochi"]["root"].rotation_euler = (math.radians(25), math.radians(lerp(-30, 330, u)), math.radians(12))
                    ctx["mochi"]["arm_l"].rotation_euler = (math.radians(-110), 0, math.radians(-30))
                    ctx["mochi"]["arm_r"].rotation_euler = (math.radians(-110), 0, math.radians(30))
                    _set_cam(ctx["cam"], (0.35, -3.55, 1.85), (0.0, -0.8, 1.75), lens_mm=42.0, fstop=2.0, roll_deg=-10.0)

                elif shot_idx == 2:
                    # Shot 11: Heroic low-angle server-rack wall-slide with 00:21.4 overhead!
                    ctx["mochi"]["root"].location = Vector((lerp(-0.7, 0.5, u), lerp(0.8, -0.3, u), lerp(1.65, 0.85, u)))
                    ctx["mochi"]["root"].rotation_euler = (math.radians(-18), math.radians(22), math.radians(-32))
                    ctx["mochi"]["leg_l"].rotation_euler = (math.radians(-58), 0, 0)
                    ctx["mochi"]["leg_r"].rotation_euler = (math.radians(-22), 0, 0)
                    _set_cam(ctx["cam"], lerp3((0.8, -4.3, 1.1), (0.2, -3.9, 1.35), u), (0.0, 1.2, 2.3), lens_mm=30.0, fstop=2.2, roll_deg=11.0)

                elif shot_idx == 3:
                    # Shot 12: Slaloming cleanly between two spinning 404 Server-Bots!
                    ctx["mochi"]["root"].location = Vector((0.0, lerp(1.5, -1.2, u), 1.35 + 0.35 * math.sin(u * math.pi)))
                    ctx["mochi"]["root"].rotation_euler = (math.radians(35), math.radians(10 * math.sin(t * 14)), 0)
                    ctx["bots"][0].location = Vector((lerp(-1.1, -1.6, u), 0.1, 1.85))
                    ctx["bots"][0].rotation_euler = (0, 0, t * 8.0)
                    ctx["bots"][2].location = Vector((lerp(1.1, 1.6, u), 0.1, 2.05))
                    ctx["bots"][2].rotation_euler = (0, 0, -t * 8.0)
                    _set_cam(ctx["cam"], (0.0, -4.2, 1.65), (0.0, 0.2, 1.85), lens_mm=36.0, fstop=2.2, roll_deg=-7.0)

                elif shot_idx == 4:
                    # Shot 13: Epic upward shot — Mochi vaulting beneath giant glitching Earth & 00:12.6!
                    ctx["mochi"]["root"].location = Vector((lerp(-0.55, 0.45, u), -0.6, 0.95 + 0.85 * math.sin(u * math.pi)))
                    ctx["mochi"]["root"].rotation_euler = (math.radians(18), math.radians(-20), math.radians(-18))
                    _set_cam(ctx["cam"], (-0.45, -4.45, 0.95), (0.0, 2.5, 3.15), lens_mm=28.0, fstop=2.8, roll_deg=9.0)

                elif shot_idx == 5:
                    # Shot 14: Superman dive straight toward camera-right through cyan speed lines!
                    ctx["mochi"]["root"].location = Vector((lerp(-0.85, 0.65, u), lerp(1.2, -1.4, u), 1.75))
                    ctx["mochi"]["root"].rotation_euler = (math.radians(68), math.radians(-12), math.radians(-26))
                    ctx["mochi"]["arm_l"].rotation_euler = (math.radians(-165), 0, 0)
                    ctx["mochi"]["arm_r"].rotation_euler = (math.radians(-165), 0, 0)
                    ctx["mochi"]["leg_l"].rotation_euler = (math.radians(24), 0, 0)
                    ctx["mochi"]["leg_r"].rotation_euler = (math.radians(32), 0, 0)
                    _set_cam(ctx["cam"], (0.55, -4.15, 1.65), (0.0, -0.2, 1.85), lens_mm=34.0, fstop=2.0, roll_deg=-12.0)

                else:
                    # Shot 15: Bouncy hero skid-landing right before the Power Pillar (00:04.2!)
                    bounce = abs(math.sin(u * math.pi)) * (1.0 - u)
                    ctx["mochi"]["root"].location = Vector((lerp(-0.8, 0.0, u), -0.5, bounce * 1.1))
                    ctx["mochi"]["root"].rotation_euler = (math.radians(-12 * (1.0 - u)), 0, math.radians(15))
                    sq = 1.0 - 0.14 * math.exp(-((u - 0.72) ** 2) / 0.015)
                    ctx["mochi"]["torso"].scale = Vector((1.0 / sq, 1.0 / sq, sq))
                    ctx["mochi"]["arm_l"].rotation_euler = (math.radians(-85), 0, math.radians(-28))
                    ctx["mochi"]["arm_r"].rotation_euler = (math.radians(-85), 0, math.radians(28))
                    _set_cam(ctx["cam"], lerp3((0.45, -4.5, 1.15), (-0.15, -3.7, 1.42), u), (0.0, 0.5, 1.85), lens_mm=34.0, fstop=2.2)

        elif grp == "plug_climax":
            ctx["earth"].rotation_euler = (math.radians(48), math.radians(20), math.radians(t * 70))
            ctx["bot"].location.z = 1.85 + 0.18 * math.sin(t * 7.0)
            ctx["spark_light"].data.energy = 85.0 + 130.0 * (0.5 + 0.5 * math.sin(t * 46.0))
            ctx["spark_ring"].scale = Vector((1.0 + 0.2 * math.sin(t * 36),) * 3)
            for idx, sb in enumerate(ctx["spark_bolts"]):
                sb.rotation_euler = (math.radians(35 * math.sin(t * 32 + idx)), math.radians(70), math.radians(20 * math.cos(t * 28)))

            pop_vo_s = cues_by_id["mochi_pop"]["start"]
            if t < pop_vo_s:
                # Shot 16: Wide Climax — Mochi bracing sneakers & yanking Giant Red Plug!
                u = smoothstep((t - m["plug_start"]) / max(0.01, pop_vo_s - m["plug_start"]))
                set_face_tex(ctx["status_holo"], "ui_cd_04.png", emissive=True, strength=2.8)
                tug = 0.06 * math.sin(t * 28.0)
                ctx["plug_root"].location.x = lerp(0.32, 0.14, u) + tug * 0.4
                ctx["mochi"]["root"].location = Vector((-0.68 - u * 0.14 + tug, 0.32, 0.0))
                ctx["mochi"]["torso"].rotation_euler = (math.radians(-24 - 10 * u), 0, 0)
                ctx["mochi"]["head"].rotation_euler = (math.radians(16), 0, math.radians(-58))
                ctx["mochi"]["arm_l"].rotation_euler = (math.radians(-92), 0, math.radians(12))
                ctx["mochi"]["arm_r"].rotation_euler = (math.radians(-92), 0, math.radians(-12))
                _set_cam(ctx["cam"], lerp3((-0.18, -5.35, 1.65), (-0.28, -4.85, 1.62), u), (0.08, 0.5, 1.82), lens_mm=34.0, fstop=2.4)

            elif t < m["plug_pop"]:
                # Shot 17: Intense Tight Strain Close-Up ("Hnnnngh... POP!") — prongs sliding out, 00:00.8!
                u = smoothstep((t - pop_vo_s) / max(0.01, m["plug_pop"] - pop_vo_s))
                set_face_tex(ctx["status_holo"], "ui_cd_00.png", emissive=True, strength=3.2)
                vib = 0.035 * math.sin(t * 62.0)
                ctx["plug_root"].location.x = lerp(0.14, -0.05, u) + vib * 0.4
                ctx["mochi"]["root"].location = Vector((-0.82 - u * 0.16 + vib, 0.32, 0.0))
                ctx["mochi"]["torso"].rotation_euler = (math.radians(-35), 0, 0)
                ctx["mochi"]["head"].rotation_euler = (math.radians(22), 0, math.radians(-62))
                _set_cam(ctx["cam"], (-0.25 + vib, -3.15, 1.52 + vib * 0.5), (-0.15, 0.35, 1.42), lens_mm=48.0, fstop=2.0, roll_deg=5.0 * math.sin(t * 42))

            else:
                # Shot 18: EXPLOSIVE POP RECOIL right before 2.00s pure black blackout!
                u = smoothstep((t - m["plug_pop"]) / max(0.01, m["blackout_start"] - m["plug_pop"]))
                ctx["plug_root"].location = Vector((lerp(-0.08, -1.15, u), 0.4, lerp(1.42, 1.75, u)))
                ctx["plug_root"].rotation_euler = (0, math.radians(-32 * u), 0)
                ctx["mochi"]["root"].location = Vector((lerp(-0.98, -2.15, u), 0.32, lerp(0.0, 0.65, u)))
                ctx["mochi"]["root"].rotation_euler = (0, math.radians(-42 * u), math.radians(78))
                ctx["spark_light"].data.energy = 420.0 * (1.0 - u)
                _set_cam(ctx["cam"], (-0.35, -4.65, 1.62), (-0.2, 0.4, 1.55), lens_mm=34.0, fstop=2.6, roll_deg=-9.0 * u)

        elif grp == "plug_reboot":
            # Shot 20: Warm OS Reboot Light Bloom out of black — plug snapped back in & ONLINE!
            u = smoothstep((t - m["blackout_end"]) / 1.35)
            scene.view_settings.exposure = lerp(-4.5, 0.15, min(1.0, u * 1.4))
            set_face_tex(ctx["status_holo"], "ui_reboot_ok.png", emissive=True, strength=2.6)
            set_face_tex(ctx["mochi"]["face"], "mochi_cute.png")
            _set_visible(ctx["spark_ring"], False)
            for sb in ctx["spark_bolts"]:
                _set_visible(sb, False)
            ctx["spark_light"].data.energy = 35.0
            ctx["plug_root"].location = Vector((0.36, 0.4, 1.42))
            ctx["plug_root"].rotation_euler = (0, 0, 0)
            ctx["mochi"]["root"].location = Vector((-0.42, 0.32, 0.0))
            ctx["mochi"]["root"].rotation_euler = (0, 0, math.radians(24))
            ctx["mochi"]["torso"].rotation_euler = (0, 0, 0)
            ctx["mochi"]["head"].rotation_euler = (math.radians(-6), 0, math.radians(-18))
            ctx["mochi"]["arm_l"].rotation_euler = (math.radians(-30), 0, math.radians(-12))
            ctx["mochi"]["arm_r"].rotation_euler = (math.radians(-30), 0, math.radians(12))
            ctx["earth"].rotation_euler = (math.radians(16), 0, math.radians(-50 + t * 18))
            _set_cam(ctx["cam"], lerp3((-0.15, -4.8, 1.55), (-0.1, -5.35, 1.75), u), (0.05, 0.5, 1.95), lens_mm=34.0, fstop=2.4)

        else:  # peaceful_outro (Shots 21-23: Relief + Rolling Pearl Twist + Seamless Loop-Out!)
            scene.view_settings.exposure = 0.12
            ctx["earth"].rotation_euler = (math.radians(16), 0, math.radians(-50 + t * 20))
            ctx["bot1"].location.z = 1.05 + 0.14 * math.sin(t * 3.0)
            ctx["bot2"].location.z = 1.25 + 0.14 * math.cos(t * 2.8)
            ctx["boba_glow"].data.energy = 10.0

            if t < m["twist_start"]:
                # Shot 21: Chief Patch peaceful relief ("Phew. Nobody on Earth even noticed.")!
                u = smoothstep((t - (m["reboot_chime"] + 1.35)) / max(0.01, m["twist_start"] - (m["reboot_chime"] + 1.35)))
                _set_visible(ctx["patch"]["root"], True)
                _set_visible(ctx["mochi"]["root"], True)
                _set_visible(ctx["desk"], True)
                _set_visible(ctx["loose_pearl"], False)
                set_face_tex(ctx["mochi"]["face"], "mochi_cute.png")
                set_face_tex(ctx["patch"]["face"], "boss_relief.png")
                ctx["patch"]["root"].location = Vector((-0.55, 0.15, 0.0))
                ctx["patch"]["root"].rotation_euler = (0, 0, math.radians(-14))
                ctx["patch"]["arm_r"].rotation_euler = (math.radians(-58 + 10 * math.sin(t * 5)), 0, math.radians(-22))
                ctx["mochi"]["root"].location = Vector((0.82, 0.25, 0.0))
                ctx["mochi"]["root"].rotation_euler = (0, 0, math.radians(16))
                _set_cam(ctx["cam"], lerp3((-0.35, -3.55, 1.55), (-0.55, -3.15, 1.62), u), (-0.42, 0.15, 1.52), lens_mm=48.0, fstop=2.0)

            elif t < m["loop_start"]:
                # Shot 22: Deadpan Twist — ANOTHER glowing violet pearl rolls across desk to fresh boba!
                u = smoothstep((t - m["twist_start"]) / max(0.01, m["loop_start"] - m["twist_start"]))
                _set_visible(ctx["patch"]["root"], False)
                _set_visible(ctx["mochi"]["root"], True)
                _set_visible(ctx["desk"], True)
                _set_visible(ctx["loose_pearl"], True)
                set_face_tex(ctx["mochi"]["face"], "mochi_cute.png")
                ctx["mochi"]["root"].location = Vector((0.0, 0.15, 0.0))
                ctx["mochi"]["root"].rotation_euler = (0, 0, math.radians(-12))
                ctx["mochi"]["head"].rotation_euler = (math.radians(lerp(0, 18, u)), 0, math.radians(lerp(0, -18, u)))
                # Pearl rolls smoothly across ivory desk toward fresh boba cup!
                ctx["loose_pearl"].location = Vector((lerp(1.48, 0.72, u), -0.60, 0.77))
                _set_cam(ctx["cam"], lerp3((0.15, -3.15, 1.48), (0.45, -2.55, 1.25), u), (0.35, -0.35, 1.12), lens_mm=50.0, fstop=2.0)

            else:
                # Shot 23: Seamless Loop-Out ("And that's why...") — pearl pops into cup + pulls smoothly into Shot 1 framing!
                u = smoothstep((t - m["loop_start"]) / max(0.01, tl["duration_s"] - m["loop_start"]))
                _set_visible(ctx["patch"]["root"], False)
                _set_visible(ctx["desk"], False)
                _set_visible(ctx["mochi"]["root"], True)
                _set_visible(ctx["loose_pearl"], False)
                set_face_tex(ctx["mochi"]["face"], "mochi_cute.png")
                if ctx["straw_pearl"]:
                    ctx["straw_pearl"].location.z = 0.14
                ctx["mochi"]["root"].location = Vector((0.0, 0.0, 0.0))
                ctx["mochi"]["root"].rotation_euler = (0, 0, math.radians(4.0))
                ctx["mochi"]["head"].rotation_euler = (0, 0, 0)
                _set_cam(ctx["cam"], lerp3((-0.35, -3.5, 1.55), (-1.2, -5.2, 2.2), u), lerp3((0.0, 0.3, 1.35), (0.0, 2.5, 1.9), u), lens_mm=lerp(48, 36, u), fstop=2.4)

        scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)

    print(f"[shard] Finished frames {f_start}..{f_end - 1}")


if __name__ == "__main__":
    main()
