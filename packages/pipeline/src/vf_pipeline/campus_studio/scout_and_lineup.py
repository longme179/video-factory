"""
Render the Reusable HCMUE-in-3D Studio World Verification Pack:
  1. Wide 1920x1080 Full 6-Character Cast Lineup inside Sảnh B (right next to elevators & Pepsi machine!)
  2. 6 Vertical (1080x1920) Stage & 3-Mood Scout Stills across HCMUE-in-3D:
     - S04_CANTEEN   (daylight_ghibli)
     - S03_LOBBY_B   (daylight_ghibli)
     - S02_LOBBY_A   (golden_dusk)
     - S07_BAOBAB    (golden_dusk)
     - S06_LIBRARY_G (midnight_neon + glowing neon footsteps!)
     - S10_GYM       (daylight_ghibli)
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parents[5]
SRC_DIR = REPO_ROOT / "packages" / "pipeline" / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from vf_pipeline.campus_studio.characters import (
    build_campus_cat,
    build_humanoid_cast,
)
from vf_pipeline.campus_studio.stages import (
    CAMPUS_STAGES,
    add_stage_fill_lights,
    apply_lighting_mood,
    ground_z_at,
    load_campus_world,
    set_stage_camera,
)
from vf_pipeline.cinematic3d.materials import make_stylized_material

OUT_DIR = REPO_ROOT / "assets" / "campus_studio" / "scout"


def _clear_cast() -> None:
    col = bpy.data.collections.get("80_Campus_Cast")
    if col:
        for o in list(col.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    for o in list(bpy.data.objects):
        if o.name.startswith("Mood_Stage") or o.name.startswith("NeonPrint_"):
            bpy.data.objects.remove(o, do_unlink=True)


def _pose_casual(rig: bpy.types.Object, arm_l_x: float = -8, arm_r_x: float = -12, head_z: float = 0) -> None:
    pb = rig.pose.bones
    pb["UpperArm.L"].rotation_euler = (math.radians(arm_l_x), 0, math.radians(6))
    pb["Forearm.L"].rotation_euler = (math.radians(-18), 0, 0)
    pb["UpperArm.R"].rotation_euler = (math.radians(arm_r_x), 0, math.radians(-6))
    pb["Forearm.R"].rotation_euler = (math.radians(-22), 0, 0)
    pb["Head"].rotation_euler = (0, 0, math.radians(head_z))


def _add_neon_footprints(scene: bpy.types.Scene, start_xy: tuple[float, float]) -> None:
    """Add ref01-inspired glowing cyan & crimson neon footprints raycasted right onto wet campus pavement/steps!"""
    cyan = make_stylized_material("NeonCyanPrint", (0.15, 0.92, 1.0), emission=(0.15, 0.92, 1.0), emission_strength=10.0)
    red = make_stylized_material("NeonRedPrint", (1.0, 0.14, 0.24), emission=(1.0, 0.14, 0.24), emission_strength=12.0)
    sx, sy = start_xy
    for i in range(6):
        px = sx + (-0.24 if i % 2 == 0 else 0.24)
        py = sy - i * 0.65
        pz = ground_z_at(scene, px, py, max_z=3.0, fallback_z=0.0) + 0.03
        mat = cyan if i < 3 else red
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=0.14)
        m = bpy.data.meshes.new(f"NeonPrintM_{i}")
        bm.to_mesh(m)
        bm.free()
        o = bpy.data.objects.new(f"NeonPrint_{i}", m)
        o.location = Vector((px, py, pz))
        o.scale = (0.78, 1.50, 0.06)
        o.data.materials.append(mat)
        o.visible_shadow = False
        scene.collection.objects.link(o)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    scene = load_campus_world(mood="daylight_ghibli", width=1920, height=1080, fps=24, samples=32)

    # ------------------------------------------------------------------
    # 1. WIDE 1920x1080 FULL 6-CHARACTER CAST LINEUP IN SẢNH B!
    # ------------------------------------------------------------------
    fz = 0.45
    lineup_y = 79.4
    cast_xs = [
        ("minh", 72.2, 10),
        ("linh", 73.15, 4),
        ("thay_hung", 74.15, -2),
        ("khai", 75.15, -6),
        ("chu_nam", 76.1, -10),
    ]
    for key, x, rz in cast_xs:
        c = build_humanoid_cast(key, location=(x, lineup_y, fz), rotation_z_deg=rz, scene=scene)
        _pose_casual(c["rig"], arm_l_x=-6, arm_r_x=-14 if key != "linh" else -55, head_z=-rz * 0.5)
    build_campus_cat("BeMuop", location=(73.65, lineup_y - 0.72, fz), rotation_z_deg=14, scene=scene)

    add_stage_fill_lights(scene, (74.2, lineup_y, fz), mood="daylight_ghibli")
    set_stage_camera(
        scene,
        "S03_LOBBY_B",
        loc_override=(74.2, 74.5, fz + 1.15),
        target_override=(74.2, lineup_y, fz + 0.92),
        lens_override=35.0,
        fstop_override=3.5,
    )
    lineup_out = OUT_DIR / "00_cast_lineup_sanh_b.png"
    scene.render.filepath = str(lineup_out)
    bpy.ops.render.render(write_still=True)
    print(f"Saved Cast Lineup: {lineup_out}")

    # Switch to 1080x1920 vertical 9:16 for the 6-stage & 3-mood scout stills!
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920

    # ------------------------------------------------------------------
    # 2. STAGE 01: S04_CANTEEN (daylight_ghibli) — Right beside REAL Kebab Cart + Red Umbrellas + Cat!
    # ------------------------------------------------------------------
    _clear_cast()
    apply_lighting_mood(scene, "daylight_ghibli")
    # CanteenPatio_KebabCart_01 is at xy=(131.54, 40.5) on sunny outdoor patio!
    mz = ground_z_at(scene, 130.1, 39.2, max_z=2.5)
    lz = ground_z_at(scene, 131.2, 39.0, max_z=2.5)
    nz = ground_z_at(scene, 132.3, 40.2, max_z=2.5)
    cz = ground_z_at(scene, 130.65, 38.4, max_z=2.5)
    c_minh = build_humanoid_cast("minh", location=(130.1, 39.2, mz), rotation_z_deg=14, scene=scene)
    c_linh = build_humanoid_cast("linh", location=(131.2, 39.0, lz), rotation_z_deg=-16, scene=scene)
    c_nam = build_humanoid_cast("chu_nam", location=(132.3, 40.2, nz), rotation_z_deg=-25, scene=scene)
    build_campus_cat("BeMuop", location=(130.65, 38.4, cz), rotation_z_deg=18, scene=scene)
    _pose_casual(c_minh["rig"], -10, -25, -8)
    _pose_casual(c_linh["rig"], -62, -15, 10)
    _pose_casual(c_nam["rig"], -22, -48, 12)
    add_stage_fill_lights(scene, (131.0, 39.5, mz), "daylight_ghibli")
    set_stage_camera(scene, "S04_CANTEEN", loc_override=(130.4, 34.4, mz + 1.48), target_override=(131.2, 40.2, mz + 1.25), lens_override=32.0, fstop_override=2.4)
    scene.render.filepath = str(OUT_DIR / "01_canteen_daylight.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # 3. STAGE 02: S03_LOBBY_B (daylight_ghibli) — Angled to frame BOTH Elevators & Pepsi Machine!
    # ------------------------------------------------------------------
    _clear_cast()
    fz = 0.45
    c_minh = build_humanoid_cast("minh", location=(75.2, 80.8, fz), rotation_z_deg=-20, scene=scene)
    c_hung = build_humanoid_cast("thay_hung", location=(73.8, 80.5, fz), rotation_z_deg=20, scene=scene)
    _pose_casual(c_minh["rig"], -15, -35, 12)
    _pose_casual(c_hung["rig"], -55, -12, -14)
    add_stage_fill_lights(scene, (74.8, 80.8, fz), "daylight_ghibli")
    # Camera angled from SW looking NE so elevators (x=71) & Pepsi vending machine (x=76.75) BOTH frame crisply!
    set_stage_camera(scene, "S03_LOBBY_B", loc_override=(72.4, 76.0, fz + 1.28), target_override=(75.2, 81.8, fz + 1.18), lens_override=26.0, fstop_override=2.6)
    scene.render.filepath = str(OUT_DIR / "02_sanh_b_elevators.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # 4. STAGE 03: S02_LOBBY_A (golden_dusk) — Grand Compass Interior w/ Warm Golden Sunset Shafts
    # ------------------------------------------------------------------
    _clear_cast()
    apply_lighting_mood(scene, "golden_dusk")
    az = 4.15
    c_khai = build_humanoid_cast("khai", location=(76.2, 31.8, az), rotation_z_deg=-24, scene=scene)
    c_minh = build_humanoid_cast("minh", location=(74.6, 30.8, az), rotation_z_deg=35, scene=scene)
    _pose_casual(c_khai["rig"], -6, -10, 14)
    _pose_casual(c_minh["rig"], -20, -32, -16)
    add_stage_fill_lights(scene, (75.5, 31.4, az), "golden_dusk")
    set_stage_camera(scene, "S02_LOBBY_A", loc_override=(72.8, 27.9, az + 1.25), target_override=(76.0, 31.8, az + 1.12), lens_override=32.0, fstop_override=2.2)
    scene.render.filepath = str(OUT_DIR / "03_sanh_a_golden_dusk.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # 5. STAGE 04: S07_BAOBAB (golden_dusk) — 1993 Baobab Tree Courtyard w/ Rich Amber Sunset!
    # ------------------------------------------------------------------
    _clear_cast()
    bz = ground_z_at(scene, 49.8, 118.8, max_z=2.0)
    c_linh = build_humanoid_cast("linh", location=(49.8, 118.8, bz), rotation_z_deg=12, scene=scene)
    build_campus_cat("BeMuop", location=(50.65, 118.4, bz), rotation_z_deg=-25, scene=scene)
    _pose_casual(c_linh["rig"], -12, -68, -8)
    add_stage_fill_lights(scene, (50.1, 118.8, bz), "golden_dusk")
    set_stage_camera(scene, "S07_BAOBAB", loc_override=(48.8, 114.2, bz + 1.32), target_override=(50.4, 121.0, bz + 1.80), lens_override=28.0, fstop_override=2.4)
    scene.render.filepath = str(OUT_DIR / "04_baobab_golden_dusk.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # 6. STAGE 05: S06_LIBRARY_G (midnight_neon) — Raycasted Exact Floor Z + Full "THƯ VIỆN" Sign + Footprints!
    # ------------------------------------------------------------------
    _clear_cast()
    apply_lighting_mood(scene, "midnight_neon")
    kz = ground_z_at(scene, 62.2, 111.2, max_z=3.0)
    print(f"Library G exact raycast floor_z = {kz}m")
    c_khai = build_humanoid_cast("khai", location=(62.2, 111.2, kz), rotation_z_deg=-8, scene=scene)
    _pose_casual(c_khai["rig"], -8, -14, 10)
    _add_neon_footprints(scene, (62.2, 110.2))
    add_stage_fill_lights(scene, (62.2, 111.2, kz), "midnight_neon")
    # Pull camera back slightly so full "THƯ VIỆN" header AND glowing footprints on foreground pavement BOTH show!
    set_stage_camera(scene, "S06_LIBRARY_G", loc_override=(61.6, 104.8, kz + 1.45), target_override=(62.3, 112.5, kz + 1.75), lens_override=24.0, fstop_override=2.2)
    scene.render.filepath = str(OUT_DIR / "05_library_g_midnight_neon.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # 7. STAGE 06: S10_GYM (daylight_ghibli) — Framing 3-Tier Bleachers + I ♥ HCMUE + Glossy Hardwood!
    # ------------------------------------------------------------------
    _clear_cast()
    apply_lighting_mood(scene, "daylight_ghibli")
    gz = ground_z_at(scene, 139.8, 124.8, max_z=2.5, fallback_z=0.47)
    c_hung = build_humanoid_cast("thay_hung", location=(140.5, 125.2, gz), rotation_z_deg=-22, scene=scene)
    c_minh = build_humanoid_cast("minh", location=(139.0, 124.8, gz), rotation_z_deg=20, scene=scene)
    _pose_casual(c_hung["rig"], -12, -55, 12)
    _pose_casual(c_minh["rig"], -45, -45, -10)
    add_stage_fill_lights(scene, (139.8, 125.0, gz), "daylight_ghibli")
    # Aim straight North toward the 3-tier bleachers (y=130.5..133.3) & back wall!
    set_stage_camera(scene, "S10_GYM", loc_override=(138.8, 120.2, gz + 1.32), target_override=(140.4, 130.5, gz + 1.65), lens_override=24.0, fstop_override=2.6)
    scene.render.filepath = str(OUT_DIR / "06_gym_arena_daylight.png")
    bpy.ops.render.render(write_still=True)

    print("=== SCOUT & LINEUP COMPLETE ===")


if __name__ == "__main__":
    main()
