"""
7.5-Second Fluid Motion & Reusable HCMUE-in-3D Studio Showreel (`180 frames @ 24fps`, `1080x1920`).
Showcases our upgraded 6-Character Shared-Armature Stylized Anime/Chibi Cast (`1:3.8`) across
3 distinct campus stages and ALL 3 lighting moods:
  - Shot 1 (0.0–2.5s, f 0..59):   S04_CANTEEN (Daylight Ghibli) — Minh & Linh biomechanical walk + Bé Mướp trot & hop!
  - Shot 2 (2.5–5.0s, f 60..119): S02_LOBBY_A (Golden Dusk)     — Minh Pixar anticipation double-take shock + Khải walk-by!
  - Shot 3 (5.0–7.5s, f 120..179):S06_LIBRARY_G (Midnight Neon) — 120 BPM Viral Groove Dance + glowing neon footprints!
"""

from __future__ import annotations

import argparse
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
    set_character_face,
)
from vf_pipeline.campus_studio.motion_lib import (
    apply_cat_trot_and_hop,
    apply_double_take_shock,
    apply_viral_groove_dance,
    apply_walk_cycle,
)
from vf_pipeline.campus_studio.stages import (
    add_stage_fill_lights,
    apply_lighting_mood,
    ground_z_at,
    load_campus_world,
    set_stage_camera,
)
from vf_pipeline.cinematic3d.materials import make_stylized_material

OUT_DIR = REPO_ROOT / "assets" / "campus_studio" / "showreel"
FRAMES_DIR = OUT_DIR / "frames"


def smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


def _clear_cast() -> None:
    col = bpy.data.collections.get("80_Campus_Cast")
    if col:
        for o in list(col.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    for o in list(bpy.data.objects):
        if o.name.startswith("Mood_Stage") or o.name.startswith("NeonPrint_"):
            bpy.data.objects.remove(o, do_unlink=True)


def _add_neon_footprints(scene: bpy.types.Scene, start_xy: tuple[float, float]) -> None:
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
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--start-frame", type=int, default=0)
    ap.add_argument("--end-frame", type=int, default=180)
    args = ap.parse_args(argv)

    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    scene = load_campus_world(mood="daylight_ghibli", width=1080, height=1920, fps=24, samples=28)

    # Track which shot is currently staged (0, 1, or 2)
    active_shot = -1
    shot_ctx: dict = {}

    for fi in range(args.start_frame, args.end_frame):
        shot_id = 0 if fi < 60 else (1 if fi < 120 else 2)

        if shot_id != active_shot:
            _clear_cast()
            if shot_id == 0:
                # SHOT 1 (f 0..59): Daylight Ghibli — Canteen C Kebab Patio Walk + Bé Mướp Trot & Hop!
                apply_lighting_mood(scene, "daylight_ghibli")
                z0 = ground_z_at(scene, 130.6, 39.2, max_z=2.5)
                minh = build_humanoid_cast("minh", location=(129.4, 39.6, z0), rotation_z_deg=26, scene=scene)
                linh = build_humanoid_cast("linh", location=(130.45, 39.8, z0), rotation_z_deg=18, scene=scene)
                nam = build_humanoid_cast("chu_nam", location=(132.3, 40.4, ground_z_at(scene, 132.3, 40.4, 2.5)), rotation_z_deg=-25, scene=scene)
                cat = build_campus_cat("BeMuop", location=(129.95, 38.6, z0), rotation_z_deg=22, scene=scene)

                # Animate natural 2.5s walk strides across the sunny patio!
                apply_walk_cycle(minh["rig"], 0, 59, stride_frames=22, travel_vec=(0.95, -1.75, 0.0), energy=1.05)
                apply_walk_cycle(linh["rig"], 0, 59, stride_frames=20, travel_vec=(0.75, -1.85, 0.0), energy=1.12)
                apply_cat_trot_and_hop(cat["rig"], 0, 59, travel_vec=(0.85, -1.70, 0.0), hop_frame=32)
                # Chú Năm friendly wave from Kebab Cart
                nam["rig"].pose.bones["UpperArm.R"].rotation_euler = (math.radians(-115), 0, math.radians(-22))
                nam["rig"].pose.bones["Forearm.R"].rotation_euler = (math.radians(-35), 0, 0)

                add_stage_fill_lights(scene, (130.6, 39.0, z0), "daylight_ghibli")
                shot_ctx = {"z0": z0, "minh": minh}

            elif shot_id == 1:
                # SHOT 2 (f 60..119): Golden Dusk — Sảnh A Grand Compass Double-Take Shock + Khải Walk-By!
                apply_lighting_mood(scene, "golden_dusk")
                az = 4.15
                minh = build_humanoid_cast("minh", location=(75.2, 30.8, az), rotation_z_deg=18, scene=scene)
                khai = build_humanoid_cast("khai", location=(77.8, 32.6, az), rotation_z_deg=-85, scene=scene)

                # Minh relaxed idle -> 3-frame crouch anticipation -> whip-turn startled recoil at f=86!
                apply_double_take_shock(minh["rig"], 60, shock_frame=86, end_frame=119)
                # Khải walks mysteriously across background right-to-left!
                apply_walk_cycle(khai["rig"], 60, 119, stride_frames=26, travel_vec=(-3.6, -0.4, 0.0), energy=0.90)

                add_stage_fill_lights(scene, (75.6, 31.4, az), "golden_dusk")
                shot_ctx = {"az": az, "minh": minh}

            else:
                # SHOT 3 (f 120..179): Midnight Neon — Library G 120 BPM Viral Groove Dance + Neon Footprints!
                apply_lighting_mood(scene, "midnight_neon")
                kz = ground_z_at(scene, 62.2, 111.0, max_z=3.0)
                minh = build_humanoid_cast("minh", location=(61.45, 111.0, kz), rotation_z_deg=6, scene=scene)
                linh = build_humanoid_cast("linh", location=(62.65, 111.0, kz), rotation_z_deg=-6, scene=scene)
                cat = build_campus_cat("BeMuop", location=(62.05, 110.25, kz), rotation_z_deg=0, scene=scene)

                apply_viral_groove_dance(minh["rig"], 120, 179, beat_frames=12)
                apply_viral_groove_dance(linh["rig"], 120, 179, beat_frames=12)
                apply_cat_trot_and_hop(cat["rig"], 120, 179, travel_vec=None, hop_frame=148)
                _add_neon_footprints(scene, (62.05, 109.6))

                add_stage_fill_lights(scene, (62.1, 111.0, kz), "midnight_neon")
                shot_ctx = {"kz": kz, "minh": minh}

            active_shot = shot_id
            print(f"[showreel] Staged Shot {shot_id + 1} at frame {fi}", flush=True)

        # Evaluate exact Blender Armature Bezier F-Curves at frame `fi`!
        scene.frame_set(fi)

        # Beat-synced 2D Face Swap & Smooth Camera Choreography per shot
        if shot_id == 0:
            u = smoothstep((fi - 0) / 59.0)
            z0 = shot_ctx["z0"]
            set_stage_camera(
                scene,
                "S04_CANTEEN",
                loc_override=lerp3((130.0, 34.4, z0 + 1.48), (130.9, 32.8, z0 + 1.38), u),
                target_override=lerp3((130.4, 39.4, z0 + 1.15), (131.0, 38.2, z0 + 1.10), u),
                lens_override=32.0,
                fstop_override=2.4,
            )
        elif shot_id == 1:
            u = smoothstep((fi - 60) / 59.0)
            az = shot_ctx["az"]
            # Instant face-swap right on the startled whip-turn frame!
            set_character_face(shot_ctx["minh"]["face"], "minh_happy.png" if fi < 88 else "minh_shock.png")
            cam_u = smoothstep((fi - 82) / 16.0) if fi >= 82 else 0.0
            set_stage_camera(
                scene,
                "S02_LOBBY_A",
                loc_override=lerp3((73.4, 27.6, az + 1.30), (74.2, 28.4, az + 1.36), cam_u),
                target_override=lerp3((75.6, 31.2, az + 1.22), (75.2, 30.8, az + 1.34), cam_u),
                lens_override=lerp(30.0, 42.0, cam_u),
                fstop_override=2.2,
            )
        else:
            u = smoothstep((fi - 120) / 59.0)
            kz = shot_ctx["kz"]
            set_stage_camera(
                scene,
                "S06_LIBRARY_G",
                loc_override=lerp3((61.2, 105.4, kz + 1.32), (62.8, 104.6, kz + 1.62), u),
                target_override=lerp3((62.05, 111.0, kz + 1.15), (62.05, 111.6, kz + 1.68), u),
                lens_override=25.0,
                fstop_override=2.4,
            )

        scene.render.filepath = str(FRAMES_DIR / f"frame_{fi:04d}.png")
        bpy.ops.render.render(write_still=True)

    print(f"[showreel] Finished frames {args.start_frame}..{args.end_frame - 1}")


if __name__ == "__main__":
    main()
