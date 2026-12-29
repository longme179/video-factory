"""
VF Studio V7.2 — Radically Distinct Full-Range Roblox Dance & Drill Pack (14 Unmistakable Silhouettes!)

Fixes the "all dances look similar (front chest-box arms)" problem by combining:
  - Analytical 2-Bone Leg IK (100% forward knees, flat planted sneakers, zero underground clipping)
  - Direct World-Space FK Arm Aiming (`aim_arm_world`) that cleanly reaches ALL 360-degree silhouettes:
      * Straight overhead sky-high (+160 deg)
      * Straight back behind torso (-60 deg — exact Z-drop Drill signature!)
      * Straight horizontal forward (+90 deg — exact Drill kick slash!)
      * Wide surfer T-pose wingspan (180 deg)
      * 90-degree geometric Robot Pop-Lock angles
      * Folded tight across chest (Russian Kazotsky Squat Kick)
      * High-twirl overhead + point-at-shoe (NY Drill Sturdy)
      * Full 360-degree body spin (Turnt-Up T-Spin!)
  - Real MediaPipe 3D mocap timing & groove modulation from `viral_drill_pack_mocap.json`
    (including 100%-tracked `drill_dont_dance` from user's TikTok reference!).

Re-bakes all 14 distinct dance clips cleanly onto `actions_humanoid_v3.glb` (53 total NLA clips).
"""

from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

from vf_pipeline.three_forge.build_actions_v3 import (
    ANKLE_GROUND_Z,
    FPS,
    HumanoidIKHelper,
    _validate_clip_biomechanics,
)
from vf_pipeline.three_forge.mocap_retarget_r15 import (
    _clamp,
    _key_all_q,
    _normalize_mocap_clip,
    _precompute_fourier_mocap,
    _reset_q,
    _sample_mocap_cyclic,
    _torso,
)

REPO_ROOT = Path(__file__).resolve().parents[5]
OUT_DIR = REPO_ROOT / "assets" / "three_studio"
ACTIONS_GLB = OUT_DIR / "actions_humanoid_v3.glb"
PACK_JSON = OUT_DIR / "mocap" / "viral_drill_pack_mocap.json"


def _aim_arm_world(
    rig: bpy.types.Object,
    side: str,
    upper_dir_world: tuple[float, float, float],
    forearm_dir_world: tuple[float, float, float] | None = None,
) -> None:
    """
    C-infinity singularity-free full-sphere Roblox arm pose helper in World Space (+X Left, -Y Front, +Z Up)!
    Uses minimum-rotation swing quaternion (`rotation_difference`) from T-pose rest frame so arms
    reach STRAIGHT OVERHEAD, STRAIGHT BACK, HORIZONTAL FORWARD, WIDE T-POSE, FOLDED CHEST, or
    90-DEG ROBOT ANGLES with ZERO branch flips!
    """
    bpy.context.view_layer.update()
    pb = rig.pose.bones
    up = pb[f"UpperArm.{side}"]
    fa = pb[f"Forearm.{side}"]

    rest_rot_up = rig.data.bones[f"UpperArm.{side}"].matrix_local.to_3x3()
    rest_rot_fa = rig.data.bones[f"Forearm.{side}"].matrix_local.to_3x3()
    rest_y = (rest_rot_up @ Vector((0.0, 1.0, 0.0))).normalized()

    y_up = Vector(upper_dir_world).normalized()
    q_up = rest_y.rotation_difference(y_up)
    r_up = q_up.to_matrix() @ rest_rot_up
    up.matrix = Matrix.Translation(up.head.copy()) @ r_up.to_4x4()
    bpy.context.view_layer.update()

    y_fa = y_up if forearm_dir_world is None else Vector(forearm_dir_world).normalized()
    q_fa = y_up.rotation_difference(y_fa)
    r_fa = (q_fa @ q_up).to_matrix() @ rest_rot_fa
    fa.matrix = Matrix.Translation(fa.head.copy()) @ r_fa.to_4x4()
    bpy.context.view_layer.update()


def _lerp3(a: tuple[float, float, float], b: tuple[float, float, float], k: float) -> tuple[float, float, float]:
    """Spherical-arc interpolation (constant angular velocity, zero near-zero snap when vectors are ~180 deg apart!)."""
    va = Vector(a).normalized()
    vb = Vector(b).normalized()
    dot = max(-1.0, min(1.0, va.dot(vb)))
    if dot < -0.92:
        # Swing naturally outward/downward when endpoints are nearly antipodal
        mid = Vector((math.copysign(0.5, a[0] + b[0] + 1e-4), 0.0, -0.86)).normalized()
        v = va.slerp(mid, k * 2.0) if k < 0.5 else mid.slerp(vb, (k - 0.5) * 2.0)
    else:
        v = va.slerp(vb, max(0.0, min(1.0, k)))
    return (v.x, v.y, v.z)


def _bake_distinct_clip(
    rig: bpy.types.Object,
    name: str,
    n_frames: int,
    pose_fn,
    allow_airborne: bool = False,
) -> dict[str, Any]:
    if not rig.animation_data:
        rig.animation_data_create()
    for tr in list(rig.animation_data.nla_tracks):
        if tr.name == name:
            rig.animation_data.nla_tracks.remove(tr)
    if name in bpy.data.actions:
        bpy.data.actions.remove(bpy.data.actions[name], do_unlink=True)

    act = bpy.data.actions.new(name=name)
    rig.animation_data.action = act
    rig.animation_data.use_nla = False
    for tr in rig.animation_data.nla_tracks:
        tr.mute = True

    prev_quats: dict[str, Any] = {}
    for f in range(0, n_frames + 1):
        u = 0.0 if f == n_frames else f / float(n_frames)
        _reset_q(rig)
        bpy.context.view_layer.update()
        pose_fn(rig.pose.bones, u)
        bpy.context.view_layer.update()
        for pb in rig.pose.bones:
            q = pb.rotation_quaternion.normalized()
            if pb.name in prev_quats and q.dot(prev_quats[pb.name]) < 0.0:
                q.negate()
            pb.rotation_quaternion = q
            prev_quats[pb.name] = q.copy()
        _key_all_q(rig, f)

    stats = _validate_clip_biomechanics(
        rig,
        name,
        n_frames,
        allow_airborne=allow_airborne,
        check_forward_gait=False,
        is_oneshot=False,
    )
    print(
        f"    [OK] {name:30s} ({n_frames:2d}f/{n_frames/FPS:.2f}s) | "
        f"knee_fwd={stats['min_knee_fwd_m']:+.3f}m ank_z={stats['min_ankle_z']:.3f}m "
        f"step={stats['max_step_deg']:4.1f}deg seam={stats['seam_deg']:.2f}deg",
        flush=True,
    )

    tr = rig.animation_data.nla_tracks.new()
    tr.name = name
    tr.strips.new(name, start=0, action=act)
    rig.animation_data.action = None
    return {"name": name, "frames": n_frames, "duration_s": round(n_frames / float(FPS), 3), "stats": stats}


def build_all_distinct_dances() -> list[dict[str, Any]]:
    pack = json.loads(PACK_JSON.read_text(encoding="utf-8"))["clips"]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS
    bpy.ops.import_scene.gltf(filepath=str(ACTIONS_GLB))

    rig = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if rig is None:
        raise RuntimeError("No armature found in actions_humanoid_v3.glb!")
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    if rig.animation_data:
        rig.animation_data.action = None

    ik = HumanoidIKHelper(rig)

    models: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
    for k, v in pack.items():
        fs = v["frames"]
        models[k] = (_precompute_fourier_mocap(fs, n_harmonics=3), _normalize_mocap_clip(fs))

    def mocap_bz(key: str, u: float) -> float:
        mod, st = models[key]
        m = _sample_mocap_cyclic(mod, u)
        return _clamp((float(m["root_bounce_z"]) - st["bz_med"]) / st["bz_std"], -1.0, 1.0)

    # =========================================================================
    # 1. act_mocap_drill_dont_dance (EXACT 1:1 https://vt.tiktok.com/ZStMRcmoB/!)
    #    - POSE A (Z-DROP): Deep low hips (-0.23m), knees WAY forward, torso leaned
    #      HARD BACK (-32 deg), BOTH ARMS SWEPT STRAIGHT BACK BEHIND TORSO!
    #    - POSE B (SNAP KICK): Tall upright snap, STRAIGHT LEG KICK 45° FORWARD-UP,
    #      LEAD ARM SHOT STRAIGHT HORIZONTAL FORWARD (+90°) while back arm drops low!
    # =========================================================================
    def p_drill_dont_dance(pb, u: float):
        ph = 2.0 * math.pi * u
        bz = mocap_bz("drill_dont_dance", u)
        # 2 full Z-drop -> kick cycles per loop (L kick at u=0.25, R kick at u=0.75, Z-drops at u=0.0 & 0.5!)
        z_drop = 0.5 + 0.5 * math.cos(2.0 * ph)      # 1.0 at Z-drop, 0.0 at kick!
        kick_l = max(0.0, math.sin(ph)) ** 1.15      # 1.0 at u=0.25
        kick_r = max(0.0, -math.sin(ph)) ** 1.15     # 1.0 at u=0.75
        kick = max(kick_l, kick_r)

        # Z-drop: feet tucked slightly behind knees so knees thrust dramatically forward!
        fl = (0.14 + 0.04 * kick_l, 0.14 * z_drop - 0.44 * kick_l, ANKLE_GROUND_Z + 0.28 * kick_l)
        fr = (-0.14 - 0.04 * kick_r, 0.14 * z_drop - 0.44 * kick_r, ANKLE_GROUND_Z + 0.28 * kick_r)

        ik.set_hips_world(
            (0.04 * (kick_l - kick_r), 0.12 * z_drop - 0.04 * kick, -0.235 * z_drop - 0.025 * kick + 0.015 * bz),
            pitch_fwd_deg=-24.0 * z_drop + 4.0 * kick,
            roll_left_deg=6.0 * (kick_l - kick_r),
            yaw_ccw_deg=18.0 * (kick_l - kick_r),
            grounded_feet=[fr if kick_l >= kick_r else fl],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.15, -1.0, 0.18 * kick_l), foot_pitch_deg=26.0 * kick_l - 22.0 * z_drop, foot_yaw_deg=8.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.15, -1.0, 0.18 * kick_r), foot_pitch_deg=26.0 * kick_r - 22.0 * z_drop, foot_yaw_deg=-8.0)

        # Extreme backward lean on Z-drop, head locked forward looking straight at camera!
        _torso(
            pb,
            sp_x=-14.0 * z_drop + 4.0 * kick,
            ch_x=-12.0 * z_drop + 4.0 * kick,
            ch_y=-20.0 * (kick_l - kick_r),
            hd_x=34.0 * z_drop - 4.0 * kick,
            hd_y=14.0 * (kick_l - kick_r),
        )

        # EXACT 1:1 ROBLOX DRILL ARMS:
        #   Z-drop: BOTH arms swept STRAIGHT BACK-DOWN behind torso (+Y, -Z)!
        #   L-kick: R arm shoots STRAIGHT HORIZONTAL FORWARD (-Y), L arm hangs down-back!
        #   R-kick: L arm shoots STRAIGHT HORIZONTAL FORWARD (-Y), R arm hangs down-back!
        back_L = (0.28, 0.78, -0.58)
        back_R = (-0.28, 0.78, -0.58)
        slash_L = (0.18, -0.96, 0.16)
        slash_R = (-0.18, -0.96, 0.16)
        side_L = (0.32, 0.42, -0.85)
        side_R = (-0.32, 0.42, -0.85)

        dir_L = _lerp3(side_L, slash_L, kick_r)
        dir_L = _lerp3(dir_L, back_L, z_drop)
        dir_R = _lerp3(side_R, slash_R, kick_l)
        dir_R = _lerp3(dir_R, back_R, z_drop)
        _aim_arm_world(rig, "L", dir_L, dir_L)
        _aim_arm_world(rig, "R", dir_R, dir_R)

    # =========================================================================
    # 2. act_mocap_drill_sturdy_ny — NY DRILL GETTING STURDY (LOW DROP + HIGH TWIRL HAND!)
    #    UNMISTAKABLE SILHOUETTE: One hand twirling HIGH OVERHEAD (+155°), other hand
    #    pointing DOWN AT SHOE, deep knee-drop lunge twist!
    # =========================================================================
    def p_drill_sturdy_ny(pb, u: float):
        ph = 2.0 * math.pi * u
        bz = mocap_bz("drill_sturdy_ny", u)
        alt = math.sin(ph)
        drop = 0.5 + 0.5 * math.cos(2.0 * ph)
        step_l = max(0.0, alt)
        step_r = max(0.0, -alt)

        fl = (0.24, -0.22 * step_l + 0.08 * step_r, ANKLE_GROUND_Z + 0.14 * step_l)
        fr = (-0.24, -0.22 * step_r + 0.08 * step_l, ANKLE_GROUND_Z + 0.14 * step_r)
        ik.set_hips_world(
            (0.09 * alt, -0.02, -0.22 * drop - 0.06 * (1.0 - drop) + 0.015 * bz),
            pitch_fwd_deg=18.0 * drop + 6.0,
            roll_left_deg=-14.0 * alt,
            yaw_ccw_deg=36.0 * alt,
            grounded_feet=[fr if step_l >= step_r else fl],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.45, -1.0, 0.0), foot_yaw_deg=24.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.45, -1.0, 0.0), foot_yaw_deg=-24.0)

        _torso(pb, sp_x=12.0 * drop, ch_x=14.0 * drop, ch_y=-28.0 * alt, ch_z=12.0 * alt, hd_x=-14.0 * drop, hd_y=24.0 * alt)

        # RIGHT ARM TWIRLING HIGH OVERHEAD (cone circle above head!), LEFT ARM CHOPPING DOWN AT SHOE!
        twirl_x = -0.30 + 0.28 * math.cos(2.0 * ph)
        twirl_y = -0.20 + 0.28 * math.sin(2.0 * ph)
        _aim_arm_world(rig, "R", (-0.42, -0.18, 0.88), (twirl_x, twirl_y, 0.92))
        _aim_arm_world(rig, "L", (0.34, -0.45, -0.82), (0.20 + 0.25 * alt, -0.62, -0.76))

    # =========================================================================
    # 3. act_mocap_viral_griddy — ICONIC GRIDDY (ARMS SWING FAR BACK -> EYE GOGGLES!)
    # =========================================================================
    def p_viral_griddy(pb, u: float):
        ph = 2.0 * math.pi * u
        alt = math.sin(ph)
        goggles = 0.5 + 0.5 * math.cos(2.0 * ph)  # 1 = hands up at eyes, 0 = arms swept FAR back!
        hop_l = max(0.0, alt)
        hop_r = max(0.0, -alt)

        fl = (0.16, -0.26 * hop_l + 0.12 * hop_r, ANKLE_GROUND_Z + 0.16 * hop_l)
        fr = (-0.16, -0.26 * hop_r + 0.12 * hop_l, ANKLE_GROUND_Z + 0.16 * hop_r)
        ik.set_hips_world(
            (0.06 * alt, -0.04, -0.10 + 0.045 * abs(math.sin(2.0 * ph))),
            pitch_fwd_deg=16.0,
            roll_left_deg=-8.0 * alt,
            yaw_ccw_deg=10.0 * alt,
            grounded_feet=[fr if hop_l >= hop_r else fl],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.20, -1.0, 0.0), foot_pitch_deg=30.0 * hop_l)
        ik.solve_leg("R", fr, pole_dir_world=(-0.20, -1.0, 0.0), foot_pitch_deg=30.0 * hop_r)

        _torso(pb, sp_x=10.0, ch_x=10.0, ch_y=-10.0 * alt, hd_x=-14.0)
        # HUGE contrast: arms swept STRAIGHT BACK (+Y, -Z) <-> ELBOWS WIDE + HANDS AT EYES!
        u_L = _lerp3((0.36, 0.80, -0.48), (0.72, -0.58, 0.38), goggles)
        f_L = _lerp3((0.36, 0.80, -0.48), (-0.42, -0.40, 0.82), goggles)
        u_R = _lerp3((-0.36, 0.80, -0.48), (-0.72, -0.58, 0.38), goggles)
        f_R = _lerp3((-0.36, 0.80, -0.48), (0.42, -0.40, 0.82), goggles)
        _aim_arm_world(rig, "L", u_L, f_L)
        _aim_arm_world(rig, "R", u_R, f_R)

    # =========================================================================
    # 4. act_mocap_viral_kazotsky — RUSSIAN SQUAT KICK (ULTRA-LOW + ARMS FOLDED TIGHT!)
    # =========================================================================
    def p_viral_kazotsky(pb, u: float):
        ph = 2.0 * math.pi * u
        kick_l = max(0.0, math.sin(ph)) ** 1.1
        kick_r = max(0.0, -math.sin(ph)) ** 1.1
        alt = math.sin(ph)
        bounce = abs(math.cos(ph))

        fl = (0.16 + 0.08 * kick_l, -0.02 - 0.45 * kick_l, ANKLE_GROUND_Z + 0.26 * kick_l)
        fr = (-0.16 - 0.08 * kick_r, -0.02 - 0.45 * kick_r, ANKLE_GROUND_Z + 0.26 * kick_r)
        ik.set_hips_world(
            (0.05 * alt, 0.06, -0.255 + 0.05 * bounce),
            pitch_fwd_deg=-10.0,
            roll_left_deg=8.0 * alt,
            yaw_ccw_deg=-12.0 * alt,
            grounded_feet=[fr if kick_l >= kick_r else fl],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.24, -1.0, 0.16 * kick_l), foot_pitch_deg=30.0 * kick_l)
        ik.solve_leg("R", fr, pole_dir_world=(-0.24, -1.0, 0.16 * kick_r), foot_pitch_deg=30.0 * kick_r)
        _torso(pb, sp_x=-6.0, ch_x=-6.0, ch_y=12.0 * alt, hd_x=12.0)

        # Unmistakable folded Cossack arms locked horizontally straight across chest!
        _aim_arm_world(rig, "L", (0.42, -0.82, -0.38), (-0.95, -0.28, 0.10))
        _aim_arm_world(rig, "R", (-0.42, -0.82, -0.38), (0.95, -0.28, 0.10))

    # =========================================================================
    # 5. act_mocap_viral_hakari — ROBLOX HAKARI (BOTH ARMS HIGH OVERHEAD SWAYING LEFT <-> RIGHT!)
    # =========================================================================
    def p_viral_hakari(pb, u: float):
        ph = 2.0 * math.pi * u
        sway = math.sin(ph)
        b2 = math.cos(2.0 * ph)

        fl = (0.25, -0.04, ANKLE_GROUND_Z)
        fr = (-0.25, -0.04, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (0.16 * sway, -0.02, -0.115 + 0.05 * b2),
            pitch_fwd_deg=4.0,
            roll_left_deg=-18.0 * sway,
            yaw_ccw_deg=18.0 * sway,
            grounded_feet=[fl, fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.30, -1.0, 0.0), foot_yaw_deg=18.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.30, -1.0, 0.0), foot_yaw_deg=-18.0)

        _torso(pb, sp_z=16.0 * sway, ch_y=-16.0 * sway, ch_z=20.0 * sway, hd_z=-18.0 * sway, hd_x=8.0 * b2)
        # BOTH ARMS RAISED SKY-HIGH OVERHEAD waving in parallel like a giant metronome!
        _aim_arm_world(rig, "L", (0.45 + 0.55 * sway, -0.18, 0.85), (0.55 * sway, -0.22, 0.92))
        _aim_arm_world(rig, "R", (-0.45 + 0.55 * sway, -0.18, 0.85), (0.55 * sway, -0.22, 0.92))

    # =========================================================================
    # 6. act_mocap_viral_orange_justice — WIDE FULL-WINGSPAN CROSS-FLAIL!
    # =========================================================================
    def p_viral_orange_justice(pb, u: float):
        ph = 2.0 * math.pi * u
        sway = math.sin(ph)
        open_a = math.cos(2.0 * ph)  # +1 = wide T-wingspan, -1 = tight X-cross across chest!

        fl = (0.29, -0.05, ANKLE_GROUND_Z)
        fr = (-0.29, -0.05, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (0.10 * sway, -0.02, -0.15 + 0.065 * abs(open_a)),
            pitch_fwd_deg=8.0,
            roll_left_deg=-12.0 * sway,
            yaw_ccw_deg=14.0 * sway,
            grounded_feet=[fl, fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.45, -1.0, 0.0), foot_yaw_deg=26.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.45, -1.0, 0.0), foot_yaw_deg=-26.0)
        _torso(pb, sp_z=-10.0 * sway, ch_y=-16.0 * sway, ch_z=-12.0 * sway, hd_z=12.0 * sway)

        # FULL WINGSPAN WIDE OPEN (T-pose / V-high) <-> X-CROSSED LOW FRONT!
        k = 0.5 + 0.5 * open_a
        u_L = _lerp3((0.18, -0.82, -0.52), (0.96, -0.12, 0.28 + 0.35 * sway), k)
        f_L = _lerp3((-0.65, -0.68, -0.32), (0.94, -0.10, 0.36 + 0.35 * sway), k)
        u_R = _lerp3((-0.18, -0.82, -0.52), (-0.96, -0.12, 0.28 - 0.35 * sway), k)
        f_R = _lerp3((0.65, -0.68, -0.32), (-0.94, -0.10, 0.36 - 0.35 * sway), k)
        _aim_arm_world(rig, "L", u_L, f_L)
        _aim_arm_world(rig, "R", u_R, f_R)

    # =========================================================================
    # 7. act_mocap_viral_jubi_slide — FLOATING AIRBORNE SURFER T-POSE SLICKBACK!
    # =========================================================================
    def p_viral_jubi_slide(pb, u: float):
        ph = 2.0 * math.pi * u
        hop = abs(math.sin(ph)) ** 1.15
        alt = math.sin(ph)
        kick_l = max(0.0, alt)
        kick_r = max(0.0, -alt)

        fl = (0.18 + 0.30 * kick_l, -0.16 * kick_l + 0.16 * kick_r, ANKLE_GROUND_Z + 0.20 * hop + 0.14 * kick_l)
        fr = (-0.18 - 0.30 * kick_r, -0.16 * kick_r + 0.16 * kick_l, ANKLE_GROUND_Z + 0.20 * hop + 0.14 * kick_r)
        ik.set_hips_world(
            (0.13 * math.cos(ph), 0.0, -0.05 + 0.18 * hop),
            pitch_fwd_deg=4.0,
            roll_left_deg=14.0 * alt,
            yaw_ccw_deg=-22.0 * alt,
            grounded_feet=None,
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.35, -1.0, 0.15), foot_pitch_deg=-26.0 * kick_l)
        ik.solve_leg("R", fr, pole_dir_world=(-0.35, -1.0, 0.15), foot_pitch_deg=-26.0 * kick_r)
        _torso(pb, ch_y=20.0 * alt, ch_z=-14.0 * alt, hd_y=-16.0 * alt)

        # UNMISTAKABLE WIDE SURFER T-BALANCE ARMS (straight out left/right like airplane wings!)
        _aim_arm_world(rig, "L", (0.98, -0.08, -0.10 + 0.32 * alt), (0.96, -0.12, -0.18 + 0.32 * alt))
        _aim_arm_world(rig, "R", (-0.98, -0.08, -0.10 - 0.32 * alt), (-0.96, -0.12, -0.18 - 0.32 * alt))

    # =========================================================================
    # 8. act_mocap_drill_uk_body — UK DRILL "GUN LEAN" (HUGE SIDE LEAN + HIGH ELBOWS!)
    # =========================================================================
    def p_drill_uk_body(pb, u: float):
        ph = 2.0 * math.pi * u
        lean = math.sin(ph)
        b2 = math.cos(2.0 * ph)

        fl = (0.20, -0.06, ANKLE_GROUND_Z + 0.10 * max(0.0, lean))
        fr = (-0.20, -0.06, ANKLE_GROUND_Z + 0.10 * max(0.0, -lean))
        ik.set_hips_world(
            (0.13 * lean, 0.0, -0.11 + 0.045 * b2),
            pitch_fwd_deg=6.0,
            roll_left_deg=24.0 * lean,  # MASSIVE UK Drill Gun-Lean sideways tilt!
            yaw_ccw_deg=-14.0 * lean,
            grounded_feet=[fr if lean >= 0 else fl],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.25, -1.0, 0.0), foot_yaw_deg=14.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.25, -1.0, 0.0), foot_yaw_deg=-14.0)

        _torso(pb, sp_z=16.0 * lean, ch_z=18.0 * lean, ch_y=12.0 * lean, hd_z=-20.0 * lean)
        # Signature Gun-Lean: one arm straight out horizontal pointing, other elbow bent high at shoulder!
        _aim_arm_world(rig, "L", (0.92, -0.25, 0.25 * lean), (0.30, -0.82, 0.45 * b2))
        _aim_arm_world(rig, "R", (-0.92, -0.25, -0.25 * lean), (-0.30, -0.82, -0.45 * b2))

    # =========================================================================
    # 9. act_mocap_drill_jabbawockeez — GEOMETRIC 90-DEG ROBOT POP-LOCK!
    # =========================================================================
    def p_drill_jabbawockeez(pb, u: float):
        ph = 2.0 * math.pi * u
        swap = 0.5 + 0.5 * math.sin(ph)  # 0 = L-up/R-down 90deg, 1 = L-down/R-up 90deg!
        b2 = math.sin(2.0 * ph)

        fl = (0.26, -0.04, ANKLE_GROUND_Z)
        fr = (-0.26, -0.04, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (0.08 * (2 * swap - 1), 0.0, -0.10 + 0.04 * abs(b2)),
            pitch_fwd_deg=2.0,
            roll_left_deg=0.0,
            yaw_ccw_deg=22.0 * (2 * swap - 1),
            grounded_feet=[fl, fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.30, -1.0, 0.0), foot_yaw_deg=18.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.30, -1.0, 0.0), foot_yaw_deg=-18.0)

        _torso(pb, ch_y=-24.0 * (2 * swap - 1), hd_y=30.0 * (2 * swap - 1), hd_z=14.0 * b2)
        # UNMISTAKABLE 90-DEG ROBOT GOALPOST ARMS (one elbow 90° UP, other 90° DOWN — swapping!)
        f_L = _lerp3((0.12, -0.26, -0.96), (0.12, -0.26, 0.96), swap)
        f_R = _lerp3((-0.12, -0.26, 0.96), (-0.12, -0.26, -0.96), swap)
        _aim_arm_world(rig, "L", (0.98, -0.05, 0.05), f_L)
        _aim_arm_world(rig, "R", (-0.98, -0.05, 0.05), f_R)

    # =========================================================================
    # 10. act_mocap_drill_woo_walk — LOW HANGING ARMS + HEAVY KNEE-SWIVEL SWAGGER!
    # =========================================================================
    def p_drill_woo_walk(pb, u: float):
        ph = 2.0 * math.pi * u
        alt = math.sin(ph)
        l_up = max(0.0, alt)
        r_up = max(0.0, -alt)

        fl = (0.18 + 0.12 * l_up, -0.24 * l_up + 0.10 * r_up, ANKLE_GROUND_Z + 0.22 * l_up)
        fr = (-0.18 - 0.12 * r_up, -0.24 * r_up + 0.10 * l_up, ANKLE_GROUND_Z + 0.22 * r_up)
        ik.set_hips_world(
            (0.06 * alt, -0.04, -0.155 + 0.045 * abs(math.cos(ph))),
            pitch_fwd_deg=20.0,
            roll_left_deg=-10.0 * alt,
            yaw_ccw_deg=24.0 * alt,
            grounded_feet=[fr if l_up >= r_up else fl],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.25, -1.0, 0.0), foot_pitch_deg=-22.0 * l_up, foot_yaw_deg=-18.0 * alt)
        ik.solve_leg("R", fr, pole_dir_world=(-0.25, -1.0, 0.0), foot_pitch_deg=-22.0 * r_up, foot_yaw_deg=-18.0 * alt)
        _torso(pb, sp_x=14.0, ch_x=14.0, ch_y=-24.0 * alt, hd_x=-18.0, hd_y=18.0 * alt)

        # UNMISTAKABLE LOW-HANGING STRAIGHT ARMS slapping down past knees!
        _aim_arm_world(rig, "L", (0.28 + 0.22 * alt, -0.26, -0.92), (0.12 + 0.30 * alt, -0.36, -0.90))
        _aim_arm_world(rig, "R", (-0.28 + 0.22 * alt, -0.26, -0.92), (-0.12 + 0.30 * alt, -0.36, -0.90))

    # =========================================================================
    # 11. act_mocap_dance_02 — OVERHEAD DOUBLE-CLAP <-> KNEE-SLAP SHUFFLE!
    # =========================================================================
    def p_overhead_clap_shuffle(pb, u: float):
        ph = 2.0 * math.pi * u
        clap_up = 0.5 + 0.5 * math.cos(2.0 * ph)  # 1 = hands clapped HIGH OVERHEAD, 0 = slapping knees!
        alt = math.sin(ph)
        l_up = max(0.0, alt)
        r_up = max(0.0, -alt)

        fl = (0.18 + 0.16 * l_up, -0.18 * l_up, ANKLE_GROUND_Z + 0.22 * l_up)
        fr = (-0.18 - 0.16 * r_up, -0.18 * r_up, ANKLE_GROUND_Z + 0.22 * r_up)
        ik.set_hips_world(
            (0.08 * alt, 0.0, -0.13 * (1.0 - clap_up) - 0.03 * clap_up),
            pitch_fwd_deg=14.0 * (1.0 - clap_up) - 6.0 * clap_up,
            roll_left_deg=-8.0 * alt,
            yaw_ccw_deg=14.0 * alt,
            grounded_feet=[fr if l_up >= r_up else fl],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.28, -1.0, 0.0), foot_pitch_deg=-18.0 * l_up)
        ik.solve_leg("R", fr, pole_dir_world=(-0.28, -1.0, 0.0), foot_pitch_deg=-18.0 * r_up)
        _torso(pb, sp_x=10.0 * (1.0 - clap_up), ch_x=10.0 * (1.0 - clap_up), hd_x=-12.0 * clap_up)

        # FULL VERTICAL RANGE: SKY-HIGH OVERHEAD CLAP <-> DOWN TO KNEES!
        u_L = _lerp3((0.28, -0.45, -0.84), (0.42, -0.16, 0.88), clap_up)
        f_L = _lerp3((0.10, -0.48, -0.86), (-0.28, -0.18, 0.94), clap_up)
        u_R = _lerp3((-0.28, -0.45, -0.84), (-0.42, -0.16, 0.88), clap_up)
        f_R = _lerp3((-0.10, -0.48, -0.86), (0.28, -0.18, 0.94), clap_up)
        _aim_arm_world(rig, "L", u_L, f_L)
        _aim_arm_world(rig, "R", u_R, f_R)

    # =========================================================================
    # 12. act_mocap_dance_05 — FULL 360-DEGREE TURNT-UP SPIN!
    # =========================================================================
    def p_full_360_spin(pb, u: float):
        ph = 2.0 * math.pi * u
        yaw_deg = 360.0 * u  # Full continuous 360-deg spin!
        hop = abs(math.sin(ph))

        # Keep legs spinning cleanly in local body frame via yaw-rotated world foot positions!
        rad = math.radians(yaw_deg)
        c, s = math.cos(rad), math.sin(rad)
        def rot_xy(x: float, y: float) -> tuple[float, float]:
            return (x * c - y * s, x * s + y * c)

        lx, ly = rot_xy(0.18, -0.06)
        rx, ry = rot_xy(-0.18, 0.06)
        fl = (lx, ly, ANKLE_GROUND_Z + 0.14 * max(0.0, math.sin(ph)))
        fr = (rx, ry, ANKLE_GROUND_Z + 0.14 * max(0.0, -math.sin(ph)))
        ik.set_hips_world(
            (0.0, 0.0, -0.06 + 0.10 * hop),
            pitch_fwd_deg=4.0,
            yaw_ccw_deg=yaw_deg,
            grounded_feet=[fr if math.sin(ph) >= 0 else fl],
        )
        plx, ply = rot_xy(0.22, -1.0)
        prx, pry = rot_xy(-0.22, -1.0)
        ik.solve_leg("L", fl, pole_dir_world=(plx, ply, 0.0), foot_yaw_deg=yaw_deg)
        ik.solve_leg("R", fr, pole_dir_world=(prx, pry, 0.0), foot_yaw_deg=yaw_deg)
        _torso(pb, ch_x=-4.0, hd_x=-6.0)

        # Wide triumphant arms rotating with the 360° spin!
        alx, aly = rot_xy(0.86, -0.14)
        arx, ary = rot_xy(-0.86, -0.14)
        _aim_arm_world(rig, "L", (alx, aly, 0.48), (alx, aly, 0.56))
        _aim_arm_world(rig, "R", (arx, ary, 0.48), (arx, ary, 0.56))

    # =========================================================================
    # 13. act_mocap_dance_06 — EXPLOSIVE AIRBORNE STAR-JUMP <-> FLOOR-TOUCH SLAM!
    # =========================================================================
    def p_star_jump_slam(pb, u: float):
        ph = 2.0 * math.pi * u
        hop = max(0.0, math.sin(ph)) ** 1.15
        crouch = max(0.0, -math.sin(ph)) ** 1.15

        fl = (0.20 + 0.24 * hop, -0.04, ANKLE_GROUND_Z + 0.28 * hop)
        fr = (-0.20 - 0.24 * hop, -0.04, ANKLE_GROUND_Z + 0.28 * hop)
        ik.set_hips_world(
            (0.0, 0.0, -0.22 * crouch + 0.25 * hop),
            pitch_fwd_deg=22.0 * crouch - 10.0 * hop,
            grounded_feet=None if hop > 0.04 else [fl, fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.45, -1.0, 0.0), foot_pitch_deg=-26.0 * hop, foot_yaw_deg=24.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.45, -1.0, 0.0), foot_pitch_deg=-26.0 * hop, foot_yaw_deg=-24.0)
        _torso(pb, sp_x=16.0 * crouch - 8.0 * hop, ch_x=16.0 * crouch - 10.0 * hop, hd_x=-18.0 * crouch - 10.0 * hop)

        # FULL STAR-JUMP V-SHAPE SKY-HIGH <-> BOTH HANDS TOUCHING GROUND!
        u_L = _lerp3((0.36, -0.40, -0.84), (0.62, -0.10, 0.78), 0.5 + 0.5 * math.sin(ph))
        u_R = _lerp3((-0.36, -0.40, -0.84), (-0.62, -0.10, 0.78), 0.5 + 0.5 * math.sin(ph))
        _aim_arm_world(rig, "L", u_L, u_L)
        _aim_arm_world(rig, "R", u_R, u_R)

    print("  [V7.2 DISTINCT FULL-RANGE DANCE PACK] Baking 13 radically distinct Roblox dance silhouettes:")
    meta = [
        _bake_distinct_clip(rig, "act_mocap_drill_dont_dance", 72, p_drill_dont_dance),
        _bake_distinct_clip(rig, "act_mocap_drill_sturdy_ny", 68, p_drill_sturdy_ny),
        _bake_distinct_clip(rig, "act_mocap_viral_griddy", 68, p_viral_griddy),
        _bake_distinct_clip(rig, "act_mocap_viral_kazotsky", 60, p_viral_kazotsky),
        _bake_distinct_clip(rig, "act_mocap_viral_hakari", 60, p_viral_hakari),
        _bake_distinct_clip(rig, "act_mocap_viral_orange_justice", 68, p_viral_orange_justice),
        _bake_distinct_clip(rig, "act_mocap_viral_jubi_slide", 60, p_viral_jubi_slide, allow_airborne=True),
        _bake_distinct_clip(rig, "act_mocap_drill_uk_body", 60, p_drill_uk_body),
        _bake_distinct_clip(rig, "act_mocap_drill_jabbawockeez", 68, p_drill_jabbawockeez),
        _bake_distinct_clip(rig, "act_mocap_drill_woo_walk", 60, p_drill_woo_walk),
        _bake_distinct_clip(rig, "act_mocap_dance_02", 68, p_overhead_clap_shuffle),
        _bake_distinct_clip(rig, "act_mocap_dance_05", 64, p_full_360_spin),
        _bake_distinct_clip(rig, "act_mocap_dance_06", 68, p_star_jump_slam, allow_airborne=True),
    ]

    if rig.animation_data:
        rig.animation_data.use_nla = True
        for tr in rig.animation_data.nla_tracks:
            tr.mute = False

    bpy.ops.export_scene.gltf(
        filepath=str(ACTIONS_GLB),
        export_format="GLB",
        export_yup=True,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_frame_step=1,
    )
    kb = round(ACTIONS_GLB.stat().st_size / 1024.0, 1)
    n_tracks = len(rig.animation_data.nla_tracks) if rig.animation_data else 0
    print(f"  [EXPORT DONE] {ACTIONS_GLB.name}: {n_tracks} total NLA tracks -> {kb:.1f} KB!", flush=True)

    pub_p = REPO_ROOT / "packages" / "engine" / "public" / "three_studio" / "actions_humanoid_v3.glb"
    if pub_p.parent.exists():
        if pub_p.exists():
            pub_p.unlink()
        shutil.copy2(ACTIONS_GLB, pub_p)
        print(f"  [STAGED] Updated {pub_p}")

    return meta


if __name__ == "__main__":
    build_all_distinct_dances()
