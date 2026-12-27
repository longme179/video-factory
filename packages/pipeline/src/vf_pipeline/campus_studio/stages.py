"""
HCMUE-in-3D Reusable Studio World (`tools/worlds/HCMUE-in-3D/models/hcmue_campus_3d.blend`):
  - 12 verified 1:1 metric vertical (1080x1920) shooting stages with exact `floor_z`
    and character spawn coordinates.
  - 3 one-click cinematic lighting moods (`daylight_ghibli`, `golden_dusk`, `midnight_neon`)
    plus Blender 5.2 EEVEE Next + AgX + Raytracing + Bloom + Thin-Lens DOF setup.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

from vf_pipeline.cinematic3d.materials import (
    clear_image_cache,
    setup_eevee_cinematic,
    setup_hdri_world,
)

REPO_ROOT = Path(__file__).resolve().parents[5]
HCMUE_BLEND = REPO_ROOT / "tools" / "worlds" / "HCMUE-in-3D" / "models" / "hcmue_campus_3d.blend"

# 12 Verified 1:1 Metric Camera Stages inside `hcmue_campus_3d.blend`
# All coordinates are in Blender meters (Z-up) verified directly from mesh bounding boxes.
CAMPUS_STAGES: dict[str, dict[str, Any]] = {
    "S01_GATE": {
        "title": "Cổng 1 & Cầu thang đỏ Nhà A",
        "zone": "Zone 1 — 280 An Dương Vương",
        "floor_z": 0.0,
        "spawn": (76.5, 6.2, 0.0),
        "facing_deg": 180.0,  # faces South toward camera (-Y)
        "cam_loc": (76.5, 0.8, 1.85),
        "cam_target": (76.5, 14.0, 5.2),
        "lens_mm": 26.0,
        "fstop": 3.2,
    },
    "S02_LOBBY_A": {
        "title": "Sảnh A — La bàn 8 cánh (Nội thất)",
        "zone": "Zone 1 — Lầu 1 Nhà A",
        "floor_z": 4.15,
        "spawn": (76.5, 31.5, 4.15),
        "facing_deg": 145.0,
        "cam_loc": (69.5, 26.8, 5.75),
        "cam_target": (77.5, 32.5, 5.45),
        "lens_mm": 26.0,
        "fstop": 2.4,
    },
    "S03_LOBBY_B": {
        "title": "Sảnh B — Thang máy & Máy Pepsi (Nội thất mở)",
        "zone": "Zone 2 — Tầng trệt Nhà B",
        "floor_z": 0.45,
        "spawn": (74.2, 79.2, 0.45),
        "facing_deg": 220.0,
        "cam_loc": (81.8, 74.2, 1.95),
        "cam_target": (73.5, 81.2, 1.75),
        "lens_mm": 28.0,
        "fstop": 2.4,
    },
    "S04_CANTEEN": {
        "title": "Căn tin Dãy C — Xe Kebab, Dù đỏ & Mèo trường",
        "zone": "Zone 2 — Sân & Căn tin Nhà C",
        "floor_z": 0.16,
        "spawn": (130.5, 46.5, 0.16),
        "facing_deg": 165.0,
        "cam_loc": (128.8, 37.8, 1.85),
        "cam_target": (131.5, 49.5, 1.65),
        "lens_mm": 28.0,
        "fstop": 2.4,
    },
    "S05_ROTUNDA": {
        "title": "Vòm kính Nhà C & Xe Kebab",
        "zone": "Zone 2 — Sân dù đỏ",
        "floor_z": 0.0,
        "spawn": (132.5, 36.8, 0.0),
        "facing_deg": 180.0,
        "cam_loc": (134.8, 28.5, 1.65),
        "cam_target": (131.5, 48.0, 8.5),
        "lens_mm": 24.0,
        "fstop": 3.2,
    },
    "S06_LIBRARY_G": {
        "title": "Tháp Thư viện G 11 tầng & Kiosk sách 24/7",
        "zone": "Zone 4 — Thư viện G",
        "floor_z": 0.0,
        "spawn": (62.5, 111.8, 0.0),
        "facing_deg": 180.0,
        "cam_loc": (60.5, 102.5, 1.75),
        "cam_target": (63.5, 118.0, 9.5),
        "lens_mm": 24.0,
        "fstop": 2.8,
    },
    "S07_BAOBAB": {
        "title": "Sân Cây Bao Báp 1993",
        "zone": "Zone 4 — Cây Bao Báp",
        "floor_z": 0.0,
        "spawn": (49.5, 118.5, 0.0),
        "facing_deg": 180.0,
        "cam_loc": (46.5, 112.0, 1.65),
        "cam_target": (51.0, 124.0, 3.2),
        "lens_mm": 28.0,
        "fstop": 2.4,
    },
    "S08_NUCLEAR_ALLEY": {
        "title": "Hẻm Lab Vật lý Hạt nhân (Cây Có Độc)",
        "zone": "Zone 4 — Giáp ranh KHTN",
        "floor_z": 0.0,
        "spawn": (26.5, 138.0, 0.0),
        "facing_deg": 180.0,
        "cam_loc": (25.5, 130.5, 1.65),
        "cam_target": (31.0, 143.0, 2.5),
        "lens_mm": 30.0,
        "fstop": 2.2,
    },
    "S09_SAN_M": {
        "title": "Sân bóng rổ Sân M xanh dương",
        "zone": "Zone 5 — Sân M & Tòa H",
        "floor_z": 0.0,
        "spawn": (25.5, 204.0, 0.0),
        "facing_deg": 180.0,
        "cam_loc": (22.5, 195.5, 1.75),
        "cam_target": (25.5, 218.0, 2.6),
        "lens_mm": 28.0,
        "fstop": 2.8,
    },
    "S10_GYM": {
        "title": "Nhà thi đấu TDTT (Nội thất sàn gỗ)",
        "zone": "Zone 3 — Nhà thi đấu",
        "floor_z": 0.47,
        "spawn": (138.5, 123.5, 0.47),
        "facing_deg": 135.0,
        "cam_loc": (132.5, 119.2, 2.05),
        "cam_target": (141.5, 126.5, 2.0),
        "lens_mm": 24.0,
        "fstop": 2.4,
    },
    "S11_COLONIAL": {
        "title": "Dãy cổ Pháp mái ngói đỏ (THTH)",
        "zone": "Zone 6 — Khu THTH",
        "floor_z": 0.0,
        "spawn": (26.0, 236.0, 0.0),
        "facing_deg": 180.0,
        "cam_loc": (22.0, 227.0, 1.75),
        "cam_target": (29.0, 244.0, 4.5),
        "lens_mm": 26.0,
        "fstop": 2.8,
    },
    "S12_PLAZA": {
        "title": "Sân trung tâm A–B–C & Cờ dây",
        "zone": "Zone 2 — Quảng trường trung tâm",
        "floor_z": 0.0,
        "spawn": (56.0, 56.0, 0.0),
        "facing_deg": 110.0,
        "cam_loc": (45.0, 53.0, 2.2),
        "cam_target": (74.0, 62.0, 5.5),
        "lens_mm": 26.0,
        "fstop": 3.2,
    },
}


def ground_z_at(scene: bpy.types.Scene, x: float, y: float, max_z: float = 6.5, fallback_z: float = 0.0) -> float:
    """Raycast straight down against campus architecture so characters ALWAYS stand millimeter-exact on stairs/slabs!"""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    # Temporarily hide cast collection during raycast so we only hit static campus floors
    cast_col = bpy.data.collections.get("80_Campus_Cast")
    prev_hide = cast_col.hide_viewport if cast_col else False
    if cast_col:
        cast_col.hide_viewport = True
    try:
        hit, loc, normal, _, obj, _ = scene.ray_cast(depsgraph, Vector((x, y, max_z)), Vector((0.0, 0.0, -1.0)), distance=max_z + 2.0)
        if hit and normal.z > 0.55:
            return round(float(loc.z), 4)
    finally:
        if cast_col:
            cast_col.hide_viewport = prev_hide
    return fallback_z


def load_campus_world(
    mood: str = "daylight_ghibli",
    width: int = 720,
    height: int = 1280,
    fps: int = 24,
    samples: int = 16,
    fast_mode: bool = True,
    hide_static_cat: bool = True,
) -> bpy.types.Scene:
    """Open `hcmue_campus_3d.blend`, configure Blender 5.2 EEVEE Next (Fast-EEVEE default: 6-10x faster!)."""
    clear_image_cache()
    bpy.ops.wm.open_mainfile(filepath=str(HCMUE_BLEND))
    scene = bpy.context.scene

    for o in list(bpy.data.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)
    if hide_static_cat:
        static_cat = bpy.data.objects.get("BlockC_Canteen_CampusCat")
        if static_cat:
            static_cat.hide_render = True
            static_cat.hide_viewport = True

    for o in bpy.data.objects:
        if o.type == "MESH" and any(k in o.name.lower() for k in ("baobab", "tree", "foliage", "canopy", "bush")):
            for p in o.data.polygons:
                p.use_smooth = True
    for m in bpy.data.materials:
        if "gym" in m.name.lower() and "wood" in m.name.lower() or "court" in m.name.lower():
            if m.node_tree:
                bsdf = m.node_tree.nodes.get("Principled BSDF")
                if bsdf and "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                    bsdf.inputs["Roughness"].default_value = 0.24
                if bsdf and "Coat Weight" in bsdf.inputs:
                    bsdf.inputs["Coat Weight"].default_value = 0.35

    setup_eevee_cinematic(
        scene,
        width=width,
        height=height,
        fps=fps,
        samples=samples,
        glare_threshold=1.15 if mood != "midnight_neon" else 0.92,
    )
    if fast_mode:
        eevee = scene.eevee
        for attr, val in (
            ("use_raytracing", False),
            ("use_volumetric_shadows", False),
            ("shadow_resolution_scale", 0.5),
            ("shadow_ray_count", 1),
            ("shadow_step_count", 4),
        ):
            if hasattr(eevee, attr):
                setattr(eevee, attr, val)
        # Fast PNG compression (level 1 saves ~0.25s/frame on CPU disk write!)
        scene.render.image_settings.compression = 15
    apply_lighting_mood(scene, mood)
    return scene


def apply_lighting_mood(scene: bpy.types.Scene, mood: str) -> None:
    """Apply one of 3 rich, unmistakably distinct cinema lighting moods across the entire 3.06-ha campus."""
    for o in list(bpy.data.objects):
        if o.type == "LIGHT" and o.name.startswith("Mood_"):
            bpy.data.objects.remove(o, do_unlink=True)

    col = bpy.data.collections.get("99_Cameras_Lighting") or scene.collection

    def _add_sun(name: str, rot_deg: tuple[float, float, float], energy: float, color: tuple[float, float, float], angle_deg: float = 2.5):
        ld = bpy.data.lights.new(name, type="SUN")
        ld.energy = energy
        ld.color = color
        ld.angle = math.radians(angle_deg)
        obj = bpy.data.objects.new(name, ld)
        obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        col.objects.link(obj)
        return obj

    if mood == "daylight_ghibli":
        # Bright vibrant Ghibli/Pixar warm-sunny tropical daylight!
        setup_hdri_world(scene, "alpine_snow", strength=1.65, rotation_z_deg=60.0, bg_tint=(1.0, 0.96, 0.86))
        _add_sun("Mood_SunMain", (42, 16, -35), energy=6.5, color=(1.0, 0.94, 0.78), angle_deg=2.0)
        _add_sun("Mood_SkyBounce", (130, 0, 145), energy=1.35, color=(0.74, 0.90, 1.0), angle_deg=35.0)
        scene.view_settings.exposure = 0.35

    elif mood == "golden_dusk":
        # Unmistakable rich 2900K amber-crimson sunset (dramatic golden hour!)
        setup_hdri_world(scene, "sunset_golden", strength=1.45, rotation_z_deg=225.0, bg_tint=(1.0, 0.50, 0.24))
        _add_sun("Mood_SunDusk", (76, 10, 138), energy=7.8, color=(1.0, 0.46, 0.14), angle_deg=3.0)
        _add_sun("Mood_DuskFill", (118, 0, -45), energy=0.95, color=(0.62, 0.44, 0.88), angle_deg=32.0)
        scene.view_settings.exposure = 0.28

    elif mood == "twilight_moody":
        # Atmospheric late-dusk / twilight: NOT bright midday, NOT dark midnight!
        # Cool lavender-slate sky + low warm amber horizon rim casting long dramatic campus shadows.
        setup_hdri_world(scene, "sunset_golden", strength=0.72, rotation_z_deg=210.0, bg_tint=(0.66, 0.56, 0.78))
        _add_sun("Mood_SunTwilight", (78, 12, 132), energy=2.9, color=(1.0, 0.64, 0.36), angle_deg=4.0)
        _add_sun("Mood_TwilightSky", (125, 0, -45), energy=0.68, color=(0.48, 0.64, 0.94), angle_deg=38.0)
        scene.view_settings.exposure = -0.05

    elif mood == "midnight_neon":
        # Moody cyan-moonlit campus + glowing emissive practicals!
        setup_hdri_world(scene, "night_starry", strength=0.45, rotation_z_deg=85.0, bg_tint=(0.20, 0.38, 0.85))
        _add_sun("Mood_Moon", (54, -18, 138), energy=1.25, color=(0.35, 0.68, 1.0), angle_deg=4.5)
        scene.view_settings.exposure = 0.22
        for m in bpy.data.materials:
            if any(k in m.name.lower() for k in ("asphalt", "terrazzo", "marble", "floor", "granite")):
                if m.node_tree:
                    bsdf = m.node_tree.nodes.get("Principled BSDF")
                    if bsdf and "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                        bsdf.inputs["Roughness"].default_value = min(bsdf.inputs["Roughness"].default_value, 0.22)
    else:
        raise ValueError(f"Unknown mood: {mood}")


def add_stage_fill_lights(
    scene: bpy.types.Scene,
    focus_pt: tuple[float, float, float],
    mood: str = "daylight_ghibli",
) -> list[bpy.types.Object]:
    """Add localized cinema key, bounce, and rim lights so interiors & character silhouettes pop cleanly!"""
    col = bpy.data.collections.get("99_Cameras_Lighting") or scene.collection
    fx, fy, fz = focus_pt
    lights = []
    if mood == "midnight_neon":
        specs = [
            ("Mood_StageKey", (fx - 2.6, fy - 3.2, fz + 2.6), 340.0, (0.30, 0.88, 1.0), 2.2),
            ("Mood_StageRim", (fx + 2.4, fy + 2.2, fz + 2.4), 560.0, (1.0, 0.20, 0.56), 1.8),
            ("Mood_StageBackCyan", (fx - 1.8, fy + 2.5, fz + 2.2), 420.0, (0.20, 0.92, 1.0), 2.0),
        ]
    elif mood == "golden_dusk":
        specs = [
            ("Mood_StageKey", (fx - 3.2, fy - 3.0, fz + 2.4), 520.0, (1.0, 0.54, 0.18), 2.6),
            ("Mood_StageRim", (fx + 2.8, fy + 2.6, fz + 2.6), 640.0, (1.0, 0.44, 0.12), 2.2),
            ("Mood_StageFill", (fx + 2.6, fy - 2.4, fz + 1.8), 180.0, (0.72, 0.52, 0.95), 3.2),
        ]
    elif mood == "twilight_moody":
        specs = [
            ("Mood_StageKey", (fx - 3.0, fy - 3.0, fz + 2.6), 240.0, (1.0, 0.70, 0.42), 2.8),
            ("Mood_StageFill", (fx + 2.8, fy - 2.4, fz + 2.2), 135.0, (0.54, 0.68, 0.96), 3.4),
            ("Mood_StageRim", (fx + 2.2, fy + 2.6, fz + 2.8), 260.0, (0.95, 0.60, 0.34), 2.4),
        ]
    else:
        specs = [
            ("Mood_StageKey", (fx - 2.8, fy - 3.2, fz + 3.0), 580.0, (1.0, 0.95, 0.84), 3.0),
            ("Mood_StageFill", (fx + 3.0, fy - 2.4, fz + 2.4), 320.0, (0.80, 0.92, 1.0), 3.6),
            ("Mood_StageRim", (fx + 1.8, fy + 2.8, fz + 2.8), 340.0, (1.0, 0.96, 0.86), 2.4),
        ]
    for name, loc, energy, col_rgb, size in specs:
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.color = col_rgb
        ld.size = size
        obj = bpy.data.objects.new(name, ld)
        obj.location = Vector(loc)
        direction = Vector((fx, fy, fz + 1.15)) - obj.location
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        col.objects.link(obj)
        lights.append(obj)
    return lights


# Zone collections kept visible for each stage (hides distant 3.06-ha zones -> ~4x faster EEVEE renders!)
STAGE_VISIBLE_ZONES: dict[str, set[str]] = {
    "S00_AERIAL_INTRO": {
        "00_Terrain_Roads_Context",
        "01_Zone1_Gate_BlockA",
        "02_Zone2_Parking_BlockB_BlockC",
        "03_Zone3_Gym_Gate221",
        "04_Zone4_LibraryG_HallD",
        "07_Trees_Props_Perimeter",
    },
    "S01_GATE": {"00_Terrain_Roads_Context", "01_Zone1_Gate_BlockA", "02_Zone2_Parking_BlockB_BlockC", "07_Trees_Props_Perimeter"},
    "S02_LOBBY_A": {"00_Terrain_Roads_Context", "01_Zone1_Gate_BlockA"},
    "S03_LOBBY_B": {"00_Terrain_Roads_Context", "02_Zone2_Parking_BlockB_BlockC", "01_Zone1_Gate_BlockA"},
    "S04_CANTEEN": {"00_Terrain_Roads_Context", "02_Zone2_Parking_BlockB_BlockC", "01_Zone1_Gate_BlockA", "07_Trees_Props_Perimeter"},
    "S05_ROTUNDA": {"00_Terrain_Roads_Context", "02_Zone2_Parking_BlockB_BlockC", "01_Zone1_Gate_BlockA", "07_Trees_Props_Perimeter"},
    "S06_LIBRARY_G": {"00_Terrain_Roads_Context", "04_Zone4_LibraryG_HallD", "02_Zone2_Parking_BlockB_BlockC", "07_Trees_Props_Perimeter"},
    "S07_BAOBAB": {"00_Terrain_Roads_Context", "04_Zone4_LibraryG_HallD", "02_Zone2_Parking_BlockB_BlockC", "07_Trees_Props_Perimeter"},
    "S08_NUCLEAR_ALLEY": {"00_Terrain_Roads_Context", "04_Zone4_LibraryG_HallD", "07_Trees_Props_Perimeter"},
    "S09_SAN_M": {"00_Terrain_Roads_Context", "05_Zone5_North_BlockH_CourtM", "06_Zone6_THTH_BlockI_J", "07_Trees_Props_Perimeter"},
    "S10_GYM": {"00_Terrain_Roads_Context", "03_Zone3_Gym_Gate221"},
    "S11_COLONIAL": {"00_Terrain_Roads_Context", "06_Zone6_THTH_BlockI_J", "05_Zone5_North_BlockH_CourtM", "07_Trees_Props_Perimeter"},
    "S12_PLAZA": {"00_Terrain_Roads_Context", "01_Zone1_Gate_BlockA", "02_Zone2_Parking_BlockB_BlockC", "04_Zone4_LibraryG_HallD", "07_Trees_Props_Perimeter"},
}


def cull_distant_zones(stage_id: str) -> None:
    """Hide distant campus zone collections not needed by `stage_id` for 3–5x faster EEVEE rendering."""
    keep = STAGE_VISIBLE_ZONES.get(stage_id)
    if not keep:
        return
    always_keep = {"80_Campus_Cast", "99_Cameras_Lighting"}
    for col in bpy.data.collections:
        if col.name in always_keep or col.name in keep:
            col.hide_render = False
        elif col.name[:2].isdigit():
            col.hide_render = True


def set_stage_camera(
    scene: bpy.types.Scene,
    stage_id: str,
    cam_name: str = "StudioCam",
    loc_override: tuple[float, float, float] | None = None,
    target_override: tuple[float, float, float] | None = None,
    lens_override: float | None = None,
    fstop_override: float | None = None,
) -> bpy.types.Object:
    st = CAMPUS_STAGES[stage_id]
    cam = bpy.data.objects.get(cam_name)
    if cam is None or cam.type != "CAMERA":
        cd = bpy.data.cameras.new(cam_name)
        cd.clip_start = 0.08
        cd.clip_end = 600.0
        cam = bpy.data.objects.new(cam_name, cd)
        scene.collection.objects.link(cam)
    loc = Vector(loc_override or st["cam_loc"])
    tgt = Vector(target_override or st["cam_target"])
    cam.location = loc
    direction = tgt - loc
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = float(lens_override or st["lens_mm"])
    fstop = fstop_override if fstop_override is not None else st.get("fstop")
    if fstop:
        cam.data.dof.use_dof = True
        cam.data.dof.focus_distance = direction.length
        cam.data.dof.aperture_fstop = float(fstop)
    else:
        cam.data.dof.use_dof = False
    scene.camera = cam
    return cam
