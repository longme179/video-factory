"""Organic handheld POV camera rig backed by real optical-tracked motion curves
from EatTheFuture/camera_shakify + 1:1 synchronized footstep stride impulses from `pacing_42s.py`.

42-second "arrived in an unfamiliar midnight place" choreography:
- 00.0-04.2s: Standing still, looking slowly left & right across empty dark Sảnh B (0 footsteps)
- 04.2-11.2s: Slow unhurried walk East (~1.2 m/s) synced 1:1 to every real CC0 tile footstep
- 11.2-13.0s: Curious brief pause near Bàn 13 looking at tables & slim 2-bar metallic railing
- 13.0-20.4s: Slow walk down 2 steps into lobby facing 3 dark elevators (flickering fluorescent)
- 20.8-24.8s: CLATTER FROM BASEMENT -> 4 FULL SECONDS frozen hesitation staring at `xuống nhà xe`
- 24.8-29.2s: Slow reluctant approach to the dark stairwell mouth
- 29.2-35.6s: Careful 9-step concrete stairwell descent synced 1:1 to concrete stair footsteps
- 35.6-42.0s: Emerge onto Poolrooms mosaic terrace, halt at water's edge, slow awe pan!
"""

from __future__ import annotations

import math
from typing import Any

import bpy
import mathutils

from .camera_shakify_data import SHAKE_LIST
from .pacing_42s import DURATION_42S, STEP_EVENTS_42S


def _eval_shake_channel(pts: list[tuple[int, float]], frame_f: float) -> float:
    if not pts:
        return 0.0
    f0 = pts[0][0]
    f1 = pts[-1][0]
    span = max(1, f1 - f0)
    local = (frame_f - f0) % (2.0 * span)
    if local > span:
        local = 2.0 * span - local
    target = f0 + local
    lo, hi = 0, len(pts) - 1
    while lo < hi - 1:
        mid = (lo + hi) // 2
        if pts[mid][0] <= target:
            lo = mid
        else:
            hi = mid
    x0, y0 = pts[lo]
    x1, y1 = pts[hi]
    if x1 == x0:
        return y0
    t = (target - x0) / (x1 - x0)
    return y0 + (y1 - y0) * t


def sample_shakify(preset_key: str, time_s: float, speed: float = 1.0) -> tuple[mathutils.Vector, mathutils.Euler]:
    _, fps, channels = SHAKE_LIST[preset_key]
    frame_f = time_s * fps * speed
    loc = mathutils.Vector((
        _eval_shake_channel(channels.get(("location", 0), []), frame_f),
        _eval_shake_channel(channels.get(("location", 1), []), frame_f),
        _eval_shake_channel(channels.get(("location", 2), []), frame_f),
    ))
    rot = mathutils.Euler((
        _eval_shake_channel(channels.get(("rotation_euler", 0), []), frame_f),
        _eval_shake_channel(channels.get(("rotation_euler", 1), []), frame_f),
        _eval_shake_channel(channels.get(("rotation_euler", 2), []), frame_f),
    ), "XYZ")
    return loc, rot


def _eval_hermite_waypoints(waypoints: list[tuple[float, tuple[float, float, float]]], time_s: float) -> mathutils.Vector:
    """Monotonic-safe Hermite interpolation respecting true stops with zero overshoot."""
    if time_s <= waypoints[0][0]:
        return mathutils.Vector(waypoints[0][1])
    if time_s >= waypoints[-1][0]:
        return mathutils.Vector(waypoints[-1][1])
    idx = 0
    for i in range(len(waypoints) - 1):
        if waypoints[i][0] <= time_s <= waypoints[i + 1][0]:
            idx = i
            break
    t0, p1_t = waypoints[idx]
    t1, p2_t = waypoints[idx + 1]
    dt = max(1e-6, t1 - t0)
    u = (time_s - t0) / dt
    p1 = mathutils.Vector(p1_t)
    p2 = mathutils.Vector(p2_t)

    def _tangent(k: int) -> mathutils.Vector:
        if k <= 0 or k >= len(waypoints) - 1:
            return mathutils.Vector((0.0, 0.0, 0.0))
        dt_prev = max(1e-6, waypoints[k][0] - waypoints[k - 1][0])
        dt_next = max(1e-6, waypoints[k + 1][0] - waypoints[k][0])
        v_prev = (mathutils.Vector(waypoints[k][1]) - mathutils.Vector(waypoints[k - 1][1])) / dt_prev
        v_next = (mathutils.Vector(waypoints[k + 1][1]) - mathutils.Vector(waypoints[k][1])) / dt_next
        if v_prev.length < 0.04 or v_next.length < 0.04 or v_prev.dot(v_next) <= 0.0:
            return mathutils.Vector((0.0, 0.0, 0.0))
        return 0.5 * (v_prev + v_next)

    m1 = _tangent(idx) * dt
    m2 = _tangent(idx + 1) * dt
    u2 = u * u
    u3 = u2 * u
    return (2.0 * u3 - 3.0 * u2 + 1.0) * p1 + (u3 - 2.0 * u2 + u) * m1 + (-2.0 * u3 + 3.0 * u2) * p2 + (u3 - u2) * m2


def _eval_scalar_curve(keys: list[tuple[float, float]], time_s: float) -> float:
    if time_s <= keys[0][0]:
        return keys[0][1]
    if time_s >= keys[-1][0]:
        return keys[-1][1]
    for i in range(len(keys) - 1):
        t0, v0 = keys[i]
        t1, v1 = keys[i + 1]
        if t0 <= time_s <= t1:
            u = (time_s - t0) / max(1e-6, (t1 - t0))
            u_s = u * u * (3.0 - 2.0 * u)
            return v0 + (v1 - v0) * u_s
    return keys[-1][1]


def _eval_synced_footstep_impulse(time_s: float) -> tuple[float, float, float]:
    """Compute exact physical camera stride bob (vertical dip, lateral sway, subtle pitch nod)
    locked 1:1 to `STEP_EVENTS_42S` so EVERY camera dip lands on the exact millisecond of its SFX!"""
    vert_y = 0.0
    lat_x = 0.0
    pitch_x = 0.0
    for idx, (t_step, surf, gain) in enumerate(STEP_EVENTS_42S):
        dt = time_s - t_step
        if -0.22 <= dt <= 0.48:
            # Heel strike dip peaks sharply at dt = +0.04s, rises smoothly before & rebounds after
            dip = -math.exp(-((dt - 0.04) / 0.11) ** 2)
            rise = 0.35 * math.exp(-((dt + 0.14) / 0.10) ** 2) + 0.28 * math.exp(-((dt - 0.24) / 0.13) ** 2)
            amp = (0.032 if surf == "stairs" else 0.026) * gain
            vert_y += (dip + rise) * amp
            side = 1.0 if (idx % 2 == 0) else -1.0
            lat_x += side * math.exp(-((dt - 0.05) / 0.16) ** 2) * (0.014 * gain)
            pitch_x += dip * (0.0085 * gain)
    return vert_y, lat_x, pitch_x


def build_sanhb_to_poolrooms_pov_rig(
    scene: bpy.types.Scene,
    fps: int = 24,
    duration_s: float = DURATION_42S,
    lens_mm: float = 21.0,
) -> dict[str, Any]:
    """Create the unhurried 42s One-Shot POV camera + volumetric handheld phone torch."""
    total_frames = int(round(duration_s * fps))
    scene.frame_start = 1
    scene.frame_end = total_frames
    scene.render.fps = fps

    for nm in ("POV_Walk_Cam", "POV_Phone_Torch", "POV_Phone_Bounce"):
        old = bpy.data.objects.get(nm)
        if old is not None:
            bpy.data.objects.remove(old, do_unlink=True)

    cam_data = bpy.data.cameras.new("POV_Walk_Cam")
    cam_data.lens = lens_mm
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.08
    cam_data.clip_end = 220.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = 5.5
    cam_data.dof.aperture_fstop = 4.5

    cam_obj = bpy.data.objects.new("POV_Walk_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    torch_data = bpy.data.lights.new("POV_Phone_Torch", type="SPOT")
    torch_data.energy = 210.0
    torch_data.color = (0.94, 0.96, 1.0)
    torch_data.spot_size = math.radians(34.0)
    torch_data.spot_blend = 0.44
    torch_data.shadow_soft_size = 0.04
    torch_obj = bpy.data.objects.new("POV_Phone_Torch", torch_data)
    scene.collection.objects.link(torch_obj)

    spill_data = bpy.data.lights.new("POV_Phone_Bounce", type="POINT")
    spill_data.energy = 2.6
    spill_data.color = (0.86, 0.92, 1.0)
    spill_data.shadow_soft_size = 0.22
    spill_obj = bpy.data.objects.new("POV_Phone_Bounce", spill_data)
    scene.collection.objects.link(spill_obj)

    # =========================================================================
    # 42-SECOND UNHURRIED "ARRIVED IN AN UNFAMILIAR PLACE" WAYPOINTS (~1.2 m/s!)
    # =========================================================================
    pos_waypoints: list[tuple[float, tuple[float, float, float]]] = [
        # 00.0-04.2s: STANDING STILL looking around in unfamiliar dark Sảnh B (0 footsteps!)
        (0.0,  (72.5, 82.8, 2.05)),
        (4.2,  (72.5, 82.8, 2.05)),
        # 04.2-11.2s: Slow unhurried first walk East (~1.3 m/s -> 7 synced tile steps!)
        (7.8,  (77.5, 82.9, 2.05)),
        (11.2, (82.4, 83.0, 2.05)),
        # 11.2-13.0s: Brief curious pause near Bàn 13 (1.8s stillness, 0 footsteps!)
        (13.0, (82.45, 83.0, 2.05)),
        # 13.0-20.4s: Slow walk -> step down 2 granite steps (X=91.6) -> stop facing 3 elevators
        (16.8, (88.4, 83.2, 2.05)),
        (18.2, (91.9, 83.5, 1.92)),
        (20.4, (95.6, 84.1, 1.82)),
        # 20.4-24.8s: 20.80s CLATTER -> 4 FULL SECONDS OF FROZEN HESITATION! (0 footsteps!)
        (22.8, (95.62, 84.12, 1.82)),
        (24.8, (95.70, 84.20, 1.82)),
        # 24.8-29.2s: Slow reluctant cautious approach to top of `xuống nhà xe` (4 hesitant steps)
        (27.0, (98.2, 87.6, 1.82)),
        (29.2, (100.55, 91.3, 1.80)),
        # 29.2-35.6s: Slow careful 9-step concrete descent (`xuống nhà xe`, Z=+0.22 -> -3.18m)
        (31.4, (100.62, 94.3, 0.60)),
        (33.5, (100.62, 97.3, -0.68)),
        (35.6, (100.62, 100.3, -1.62)),
        # 35.6-37.7s: Final 3 gentle steps onto Poolrooms terrace -> 37.7-42.0s silent awe halt!
        (37.7, (100.50, 104.8, -1.62)),
        (42.0, (100.42, 105.2, -1.63)),
    ]

    look_waypoints: list[tuple[float, tuple[float, float, float]]] = [
        # 00.0-04.2s: "Where am I?" — slow disoriented sweep left -> right -> forward
        (0.0,  (80.0, 82.8, 1.85)),
        (1.6,  (76.5, 89.0, 1.48)),   # Slow curious look left at dark empty tables & North brick parapet
        (3.2,  (78.0, 78.2, 1.45)),   # Slow look right across shadowy rows of tables & columns
        (4.4,  (84.0, 82.8, 1.78)),   # Settling gaze ahead as first slow step begins
        # 04.4-13.0s: Walking slowly, glancing down at empty red tables & pausing near Bàn 13
        (7.5,  (82.5, 80.6, 1.30)),   # Curious glance at empty red study table
        (10.5, (90.5, 82.5, 1.65)),
        (12.1, (91.5, 79.0, 1.36)),   # Curious pause looking at slim 2-bar metallic railing & lobby beyond
        # 13.0-20.8s: Stepping down into wide lobby, focusing on 3 dark stainless elevators
        (15.6, (94.0, 83.2, 1.65)),
        (18.0, (101.8, 84.3, 1.68)),
        (20.95,(101.8, 84.6, 1.66)),  # Facing elevators right as basement clatter hits at 20.80s!
        # 21.0-24.8s: HUMAN REACTION — turns head ONLY toward stairwell & hesitates for 4 full seconds!
        (21.85,(100.6, 92.4, 1.40)),  # Head & volumetric flashlight snap smoothly onto `xuống nhà xe`!
        (23.1, (100.2, 92.8, 1.30)),  # Frozen staring & listening to dying concrete echo
        (23.9, (101.5, 90.0, 1.48)),  # Brief cautious check toward dark glass door
        (24.9, (100.6, 93.0, 1.25)),  # Slowly commits to walk toward stairwell
        # 24.9-29.2s: Reluctant approach + peering down into dark concrete steps
        (27.5, (100.6, 94.2, 0.92)),
        (29.2, (100.6, 96.4, -0.35)),
        # 29.2-35.6s: Descending cautiously down dark concrete stairwell toward luminous turquoise water
        (32.0, (100.6, 99.6, -1.65)),
        (34.8, (100.6, 105.0, -2.02)),
        # 35.6-42.0s: Poolrooms reveal — slow quiet awe pan across animated caustics & turquoise ripples!
        (37.2, (100.6, 114.8, -2.05)),
        (39.0, (94.4,  117.8, -2.18)),
        (40.8, (106.4, 119.5, -2.20)),
        (42.0, (101.2, 125.0, -2.05)),
    ]

    # Ambient walk-sway multiplier (goes to 0.04 during every stationary pause!)
    walk_sway_keys = [
        (0.0,  0.04),  # Standing still looking around
        (4.0,  0.04),
        (4.6,  0.52),  # Slow walk
        (10.8, 0.50),
        (11.3, 0.04),  # Brief curious pause
        (12.8, 0.04),
        (13.4, 0.52),  # Walk down to lobby
        (20.1, 0.48),
        (20.6, 0.03),  # Frozen hesitation!
        (24.6, 0.03),
        (25.2, 0.36),  # Slow reluctant approach
        (29.3, 0.52),  # Careful stairwell descent
        (35.4, 0.44),
        (37.5, 0.04),  # Silent awe halt at water's edge
        (42.0, 0.04),
    ]

    torch_energy_keys = [
        (0.0,  210.0),
        (24.5, 215.0),
        (31.5, 235.0),  # Strong visible volumetric cone inside dark concrete stairwell
        (34.8, 105.0),
        (36.5, 16.0),
        (38.2, 0.0),
        (42.0, 0.0),
    ]

    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        base_pos = _eval_hermite_waypoints(pos_waypoints, t)
        look_tgt = _eval_hermite_waypoints(look_waypoints, t)

        w_sway = _eval_scalar_curve(walk_sway_keys, t)
        s_walk_loc, s_walk_rot = sample_shakify("WALK_TO_THE_STORE", t, speed=0.72)
        s_inv_loc, s_inv_rot = sample_shakify("INVESTIGATION", t + 3.2, speed=0.74)
        s_cls_loc, s_cls_rot = sample_shakify("THE_CLOSEUP", t, speed=0.90)

        # Exact 1:1 footstep stride bob synced to `STEP_EVENTS_42S`!
        step_vert, step_lat, step_pitch = _eval_synced_footstep_impulse(t)

        local_loc = (
            s_walk_loc * (0.16 * w_sway)
            + s_inv_loc * (0.12 * (0.30 + 0.70 * w_sway))
            + s_cls_loc * 0.45
        )
        local_loc.y += step_vert
        local_loc.x += step_lat

        local_rot = mathutils.Euler((
            s_walk_rot.x * (0.14 * w_sway) + s_inv_rot.x * 0.15 + s_cls_rot.x * 0.35 + step_pitch,
            s_walk_rot.y * (0.14 * w_sway) + s_inv_rot.y * 0.14 + s_cls_rot.y * 0.35,
            s_walk_rot.z * (0.16 * w_sway) + s_inv_rot.z * 0.15 + s_cls_rot.z * 0.30,
        ), "XYZ")

        direction = (look_tgt - base_pos).normalized()
        base_quat = direction.to_track_quat("-Z", "Y")
        final_quat = base_quat @ local_rot.to_quaternion()
        final_pos = base_pos + (base_quat @ local_loc)

        cam_obj.location = final_pos
        cam_obj.rotation_mode = "QUATERNION"
        cam_obj.rotation_quaternion = final_quat
        cam_obj.keyframe_insert(data_path="location", frame=f)
        cam_obj.keyframe_insert(data_path="rotation_quaternion", frame=f)

        # Handheld phone torch with natural 0.20s wrist lag
        t_lag = max(0.0, t - 0.20)
        lag_dir = (_eval_hermite_waypoints(look_waypoints, t_lag) - _eval_hermite_waypoints(pos_waypoints, t_lag)).normalized()
        lag_quat = lag_dir.to_track_quat("-Z", "Y") @ mathutils.Euler((
            s_inv_rot.x * 0.26,
            s_inv_rot.y * 0.26,
            s_inv_rot.z * 0.20,
        ), "XYZ").to_quaternion()
        hand_offset = base_quat @ mathutils.Vector((0.18, -0.22, -0.10))
        torch_obj.location = final_pos + hand_offset
        torch_obj.rotation_mode = "QUATERNION"
        torch_obj.rotation_quaternion = lag_quat
        torch_obj.keyframe_insert(data_path="location", frame=f)
        torch_obj.keyframe_insert(data_path="rotation_quaternion", frame=f)

        e_torch = _eval_scalar_curve(torch_energy_keys, t)
        torch_data.energy = e_torch
        torch_data.keyframe_insert(data_path="energy", frame=f)

        spill_obj.location = final_pos + hand_offset
        spill_obj.keyframe_insert(data_path="location", frame=f)
        spill_data.energy = e_torch * 0.013
        spill_data.keyframe_insert(data_path="energy", frame=f)

    return {
        "camera": cam_obj,
        "torch": torch_obj,
        "spill": spill_obj,
        "total_frames": total_frames,
    }
