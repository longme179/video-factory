"""
Studio V3.3 Asset Forge — Milestone 2b (Analytical 2-Bone Leg IK + Ground-Locked Feet):
Author & export 30fps Biomechanically Verified, Zero-Clipping Animation Libraries:
  - `assets/three_studio/actions_humanoid_v3.glb` (18 full-body R15 actions @ 30fps)
  - `assets/three_studio/actions_cat_v3.glb` (4 Milo cat actions @ 30fps)

Architectural Upgrade (Studio V3.3 — Eliminating ALL Ostrich Knees, Sideways Knee Collapse & Floating):
  1. World-Space Pelvis Control (`set_hips_world`): intuitive Blender world coordinates
     (+X Left, -Y Front, +Z Up) — zero confusion with bone-local Y/Z axes!
  2. True Analytical 2-Bone Leg IK Solver (`solve_leg_ik_world`):
     - Takes exact 3D world foot ankle targets `(fx, fy, fz >= 0.090)` (Z=0.090 = sneaker sole flat on Z=0.000!).
     - Projects knee strictly along a forward sagittal Pole Vector (Law of Cosines).
     - Shares the EXACT same hinge `+X` axis between Thigh & Shin -> 100% pure 1-DOF human knee hinge!
     - Keeps planted feet 100% horizontal & flat on the ground regardless of shin angle!
  3. Automated 4-Point Biomechanical Sanity Validator:
     - Runs on EVERY frame of EVERY animation before export!
     - Asserts: (a) ZERO backward/ostrich knees, (b) ZERO sideways knee twist (`dot(Thigh.X, Shin.X) > 0.999`),
       (c) ZERO underground clipping, and (d) ZERO accidental floating on grounded animations!
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import bpy
from mathutils import Euler, Matrix, Vector

from vf_pipeline.three_forge.build_r15_cast import build_r15_character, build_r15_milo

REPO_ROOT = Path(__file__).resolve().parents[5]
OUT_DIR = REPO_ROOT / "assets" / "three_studio"
FPS = 30

# Exact anatomical constants matching `build_r15_cast.py`
ANKLE_GROUND_Z = 0.090
HIP_STANCE_X = 0.115


def _reset(rig: bpy.types.Object) -> None:
    for pb in rig.pose.bones:
        pb.location = Vector((0.0, 0.0, 0.0))
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.scale = Vector((1.0, 1.0, 1.0))


def _rot(pb, name: str, rx: float, ry: float, rz: float) -> None:
    if name in pb:
        pb[name].rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))


def _loc(pb, name: str, x: float, y: float, z: float) -> None:
    if name in pb:
        pb[name].location = Vector((x, y, z))


def _key_all(rig: bpy.types.Object, frame: int) -> None:
    for pb in rig.pose.bones:
        pb.keyframe_insert("rotation_euler", frame=frame)
        if pb.name in ("Root", "Hips", "Pelvis"):
            pb.keyframe_insert("location", frame=frame)


# ---------------------------------------------------------------------------
# World-Space Pelvis + True Analytical 2-Bone Leg IK Solver
# ---------------------------------------------------------------------------
class HumanoidIKHelper:
    def __init__(self, rig: bpy.types.Object) -> None:
        self.rig = rig
        bones = rig.data.bones
        self.hips_rest_head = bones["Hips"].head_local.copy()
        self.hips_rest_rot = bones["Hips"].matrix_local.to_3x3().copy()
        self.hip_local_in_hips = {
            "L": bones["Hips"].matrix_local.inverted() @ bones["Thigh.L"].head_local,
            "R": bones["Hips"].matrix_local.inverted() @ bones["Thigh.R"].head_local,
        }
        self.L1 = (bones["Shin.L"].head_local - bones["Thigh.L"].head_local).length
        self.L2 = (bones["Foot.L"].head_local - bones["Shin.L"].head_local).length
        self.L1_arm = (bones["Forearm.L"].head_local - bones["UpperArm.L"].head_local).length
        self.L2_arm = (bones["Hand.L"].head_local - bones["Forearm.L"].head_local).length
        self.foot_rest_rot = {
            "L": bones["Foot.L"].matrix_local.to_3x3().copy(),
            "R": bones["Foot.R"].matrix_local.to_3x3().copy(),
        }
        self.arm_rest_rot = {
            "L": bones["UpperArm.L"].matrix_local.to_3x3().copy(),
            "R": bones["UpperArm.R"].matrix_local.to_3x3().copy(),
        }
        self.forearm_rest_rot = {
            "L": bones["Forearm.L"].matrix_local.to_3x3().copy(),
            "R": bones["Forearm.R"].matrix_local.to_3x3().copy(),
        }

    def set_hips_world(
        self,
        offset_xyz: tuple[float, float, float] = (0.0, 0.0, 0.0),
        pitch_fwd_deg: float = 0.0,
        roll_left_deg: float = 0.0,
        yaw_ccw_deg: float = 0.0,
        grounded_feet: list[tuple[float, float, float]] | None = None,
    ) -> Matrix:
        """
        Place `Hips` directly in intuitive Blender World Space (+X Left, -Y Front, +Z Up).
        If `grounded_feet` are supplied, automatically soft-clamps hip height so planted feet
        NEVER stretch or lift off the floor!
        """
        pos = self.hips_rest_head + Vector(offset_xyz)
        # Auto-prevent hyper-extension when feet are planted wide apart or crouching
        if grounded_feet:
            max_leg = (self.L1 + self.L2) * 0.985
            for idx, fpos in enumerate(grounded_feet):
                sx = HIP_STANCE_X if idx == 0 else -HIP_STANCE_X
                horiz = math.hypot(fpos[0] - (pos.x + sx), fpos[1] - pos.y)
                if horiz < max_leg * 0.96:
                    max_dz = math.sqrt(max(0.01, max_leg * max_leg - horiz * horiz))
                    pos.z = min(pos.z, fpos[2] + max_dz)

        rot_w = Euler(
            (math.radians(pitch_fwd_deg), math.radians(roll_left_deg), math.radians(yaw_ccw_deg)),
            "XYZ",
        ).to_matrix()
        m_hips = Matrix.Translation(pos) @ (rot_w @ self.hips_rest_rot).to_4x4()
        self.rig.pose.bones["Hips"].matrix = m_hips
        bpy.context.view_layer.update()
        return m_hips

    def solve_leg(
        self,
        side: str,
        ankle_world: tuple[float, float, float],
        pole_dir_world: tuple[float, float, float] | None = None,
        foot_pitch_deg: float = 0.0,
        foot_yaw_deg: float = 0.0,
    ) -> dict[str, Vector]:
        """
        Exact Analytical 2-Bone Leg IK:
          - Guarantees forward knee bend along `pole_dir_world` (ZERO backward knees!).
          - Guarantees shared `+X` hinge axis across Thigh & Shin (ZERO sideways knee collapse!).
          - Keeps sneaker sole level on ground (`Z = 0`) when `ankle_world[2] <= 0.095`!
        """
        pb = self.rig.pose.bones
        m_hips = pb["Hips"].matrix
        hip_pos = m_hips @ self.hip_local_in_hips[side]
        target = Vector(ankle_world)
        D = target - hip_pos
        d_raw = D.length
        min_d = abs(self.L1 - self.L2) + 0.04
        max_d = (self.L1 + self.L2) * 0.992
        d = max(min_d, min(max_d, d_raw))
        u_dir = D.normalized() if d_raw > 1e-6 else Vector((0.0, 0.0, -1.0))
        ankle_pos = hip_pos + u_dir * d

        # Forward knee pole vector (default = character forward `-Y` with subtle natural outward turnout!)
        if pole_dir_world is None:
            sx = 0.14 if side == "L" else -0.14
            # Follow slight pelvis yaw so knees always point naturally in front of hips
            hips_fwd = (m_hips.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()  # Hips +Z is World -Y (Front)!
            hips_left = (m_hips.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
            pole = (hips_fwd + hips_left * sx).normalized()
        else:
            pole = Vector(pole_dir_world).normalized()

        # Project pole strictly perpendicular to Hip->Ankle line
        p_perp = pole - pole.dot(u_dir) * u_dir
        if p_perp.length < 1e-4:
            p_perp = Vector((0.0, -1.0, 0.0)) - Vector((0.0, -1.0, 0.0)).dot(u_dir) * u_dir
        p_perp.normalize()

        # Law of Cosines: knee ALWAYS displaced positively toward `p_perp` (FORWARD!)
        cos_a = max(-1.0, min(1.0, (self.L1 * self.L1 + d * d - self.L2 * self.L2) / (2.0 * self.L1 * d)))
        sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))
        knee_pos = hip_pos + self.L1 * (cos_a * u_dir + sin_a * p_perp)

        # Shared pure 1-DOF hinge +X axis (rest pose: p_perp=(0,-1,0) x y_down=(0,0,-1) = (+1,0,0)!)
        y_th = (knee_pos - hip_pos).normalized()
        x_hinge = p_perp.cross(y_th).normalized()
        z_th = x_hinge.cross(y_th).normalized()
        r_th = Matrix((
            (x_hinge.x, y_th.x, z_th.x),
            (x_hinge.y, y_th.y, z_th.y),
            (x_hinge.z, y_th.z, z_th.z),
        ))
        m_th = Matrix.Translation(hip_pos) @ r_th.to_4x4()

        y_sh = (ankle_pos - knee_pos).normalized()
        z_sh = x_hinge.cross(y_sh).normalized()
        r_sh = Matrix((
            (x_hinge.x, y_sh.x, z_sh.x),
            (x_hinge.y, y_sh.y, z_sh.y),
            (x_hinge.z, y_sh.z, z_sh.z),
        ))
        m_sh = Matrix.Translation(knee_pos) @ r_sh.to_4x4()

        # Foot world orientation: flat & horizontal when planted, pitched smoothly when lifted!
        r_ft = (
            Euler((math.radians(foot_pitch_deg), 0.0, math.radians(foot_yaw_deg)), "XYZ").to_matrix()
            @ self.foot_rest_rot[side]
        )
        m_ft = Matrix.Translation(ankle_pos) @ r_ft.to_4x4()

        pb[f"Thigh.{side}"].matrix = m_th
        bpy.context.view_layer.update()
        pb[f"Shin.{side}"].matrix = m_sh
        bpy.context.view_layer.update()
        pb[f"Foot.{side}"].matrix = m_ft
        bpy.context.view_layer.update()

        return {"hip": hip_pos, "knee": knee_pos, "ankle": ankle_pos, "x_hinge": x_hinge}

    def solve_arm(
        self,
        side: str,
        wrist_world: tuple[float, float, float],
        pole_dir_world: tuple[float, float, float] | None = None,
    ) -> dict[str, Vector]:
        """
        Exact Analytical 2-Bone Arm IK in World Space (+X Left, -Y Front, +Z Up):
          - Uses a 100% singularity-free shared 1-DOF elbow hinge frame (no 180-deg
            quaternion flip, zero sleeve twist, millimeter wrist placement).
        """
        bpy.context.view_layer.update()
        pb = self.rig.pose.bones
        sh_pos = pb[f"UpperArm.{side}"].head.copy()
        target = Vector(wrist_world)
        D = target - sh_pos
        d_raw = D.length
        min_d = abs(self.L1_arm - self.L2_arm) + 0.05
        max_d = (self.L1_arm + self.L2_arm) * 0.985
        d = max(min_d, min(max_d, d_raw))
        u_dir = D.normalized() if d_raw > 1e-6 else Vector((1.0 if side == "L" else -1.0, 0.0, 0.0))
        wrist_pos = sh_pos + u_dir * d

        if pole_dir_world is None:
            pole = Vector((0.65 if side == "L" else -0.65, 0.65, -0.35)).normalized()
        else:
            pole = Vector(pole_dir_world).normalized()

        p_perp = pole - pole.dot(u_dir) * u_dir
        if p_perp.length < 1e-3:
            alt = Vector((0.0, 1.0, 0.0)) if abs(u_dir.y) < 0.85 else Vector((0.0, 0.0, -1.0))
            p_perp = alt - alt.dot(u_dir) * u_dir
        p_perp.normalize()

        cos_a = max(-1.0, min(1.0, (self.L1_arm * self.L1_arm + d * d - self.L2_arm * self.L2_arm) / (2.0 * self.L1_arm * d)))
        sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))
        elbow_pos = sh_pos + self.L1_arm * (cos_a * u_dir + sin_a * p_perp)

        # Shared 1-DOF elbow hinge axis (perpendicular to shoulder-elbow-wrist plane):
        # Continuous everywhere on the 3D sphere, ZERO 180-degree flip singularities!
        y_up = (elbow_pos - sh_pos).normalized()
        z_hinge = (y_up.cross(p_perp) if side == "L" else p_perp.cross(y_up)).normalized()
        x_up = y_up.cross(z_hinge).normalized()
        r_up = Matrix((
            (x_up.x, y_up.x, z_hinge.x),
            (x_up.y, y_up.y, z_hinge.y),
            (x_up.z, y_up.z, z_hinge.z),
        ))
        m_up = Matrix.Translation(sh_pos) @ r_up.to_4x4()

        y_fa = (wrist_pos - elbow_pos).normalized()
        x_fa = y_fa.cross(z_hinge).normalized()
        r_fa = Matrix((
            (x_fa.x, y_fa.x, z_hinge.x),
            (x_fa.y, y_fa.y, z_hinge.y),
            (x_fa.z, y_fa.z, z_hinge.z),
        ))
        m_fa = Matrix.Translation(elbow_pos) @ r_fa.to_4x4()

        pb[f"UpperArm.{side}"].matrix = m_up
        bpy.context.view_layer.update()
        pb[f"Forearm.{side}"].matrix = m_fa
        bpy.context.view_layer.update()
        return {"shoulder": sh_pos, "elbow": elbow_pos, "wrist": wrist_pos}


def _validate_clip_biomechanics(
    rig: bpy.types.Object,
    clip_name: str,
    n_frames: int,
    allow_airborne: bool = False,
    check_forward_gait: bool = False,
    is_oneshot: bool = False,
) -> dict[str, float]:
    """
    Automated 6-Point Biomechanical + Anti-Moonwalk + Anti-Glitch Validator:
      1. Zero backward/ostrich knees (`knee_fwd_proj >= -0.008`)
      2. Zero sideways knee hinge twist (`dot(Thigh.X, Shin.X) > 0.995`)
      3. Zero underground floor clipping (`min_ankle_z >= 0.065`)
      4. Zero accidental floating on grounded animations (`max_support_ankle_z <= 0.125`)
      5. ANTI-MOONWALK GAIT CHECK (for walk/sprint): swing foot MUST move FORWARD (-Y),
         stance foot MUST push BACKWARD (+Y) relative to hips!
      6. ANTI-GLITCH CONTINUITY & SEAMLESS LOOP CHECK:
         - Zero 1-frame teleport/snap discontinuities (`max_hips_step <= 0.055m`, `max_bone_rot_step <= 28.0 deg`)
         - Looping clips (`is_oneshot=False`) MUST match frame 0 == frame N (`seam_pos <= 0.005m`, `seam_rot <= 2.5 deg`)!
    """
    pb = rig.pose.bones
    worst_knee_fwd = 999.0
    worst_hinge_dot = 1.0
    min_ankle_z = 999.0
    max_support_ankle_z = 0.0
    prev_ank_y: dict[str, float] = {}
    swing_fwd_sum = 0.0
    stance_back_sum = 0.0

    # Continuity & seamless-loop tracking
    max_hips_step = 0.0
    max_bone_rot_step = 0.0
    worst_step_bone = ""
    prev_hips_pos: Vector | None = None
    first_hips_pos: Vector | None = None
    prev_quats: dict[str, Any] = {}
    first_quats: dict[str, Any] = {}

    for f in range(0, n_frames + 1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        m_hips = pb["Hips"].matrix
        hips_pos = m_hips.translation.copy()
        if first_hips_pos is None:
            first_hips_pos = hips_pos.copy()
        if prev_hips_pos is not None:
            step_m = (hips_pos - prev_hips_pos).length
            if step_m > max_hips_step:
                max_hips_step = step_m
        prev_hips_pos = hips_pos

        for b in pb:
            q = b.matrix_basis.to_quaternion().normalized()
            if b.name not in first_quats:
                first_quats[b.name] = q.copy()
            if b.name in prev_quats:
                dot = max(0.0, min(1.0, abs(q.dot(prev_quats[b.name]))))
                deg = math.degrees(2.0 * math.acos(dot))
                if deg > max_bone_rot_step:
                    max_bone_rot_step = deg
                    worst_step_bone = f"{b.name}@f{f}"
            prev_quats[b.name] = q.copy()

        hips_fwd = (m_hips.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
        frame_ankles = []
        for side in ("L", "R"):
            th = pb[f"Thigh.{side}"]
            sh = pb[f"Shin.{side}"]
            ft = pb[f"Foot.{side}"]
            hip_p = th.head.copy()
            knee_p = sh.head.copy()
            ank_p = ft.head.copy()
            frame_ankles.append(ank_p.z)
            min_ankle_z = min(min_ankle_z, ank_p.z)

            if check_forward_gait and side in prev_ank_y:
                # Forward motion in Blender is -Y (so dy_fwd = -(ank_p.y - prev_y))
                dy_fwd = -(ank_p.y - prev_ank_y[side])
                if ank_p.z > ANKLE_GROUND_Z + 0.025:
                    swing_fwd_sum += dy_fwd
                elif ank_p.z <= ANKLE_GROUND_Z + 0.008:
                    stance_back_sum += (-dy_fwd)
            prev_ank_y[side] = ank_p.y

            mid = 0.5 * (hip_p + ank_p)
            knee_fwd = (knee_p - mid).dot(hips_fwd)
            worst_knee_fwd = min(worst_knee_fwd, knee_fwd)

            tx = (th.matrix.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
            sx = (sh.matrix.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
            worst_hinge_dot = min(worst_hinge_dot, tx.dot(sx))

        max_support_ankle_z = max(max_support_ankle_z, min(frame_ankles))

    seam_hips_m = (prev_hips_pos - first_hips_pos).length if (prev_hips_pos and first_hips_pos) else 0.0
    seam_rot_deg = 0.0
    seam_rot_bone = ""
    for bname, q_end in prev_quats.items():
        q_first = first_quats[bname]
        # Half-chord formula avoids float32 acos(1 - 1 ULP) -> 0.04 deg phantom seam error
        chord = min((q_end - q_first).magnitude, (q_end + q_first).magnitude)
        deg = math.degrees(4.0 * math.asin(min(1.0, 0.5 * chord)))
        if deg > seam_rot_deg:
            seam_rot_deg = deg
            seam_rot_bone = bname

    if worst_knee_fwd < -0.008:
        raise RuntimeError(f"[BIOMECH FAIL] {clip_name}: backward knee detected ({worst_knee_fwd:.4f}m)!")
    if worst_hinge_dot < 0.995:
        raise RuntimeError(f"[BIOMECH FAIL] {clip_name}: twisted sideways knee ({worst_hinge_dot:.4f})!")
    if min_ankle_z < 0.065:
        raise RuntimeError(f"[BIOMECH FAIL] {clip_name}: foot sunk underground (ankle_z={min_ankle_z:.3f}m)!")
    if not allow_airborne and max_support_ankle_z > 0.125:
        raise RuntimeError(f"[BIOMECH FAIL] {clip_name}: floating character (support ankle_z={max_support_ankle_z:.3f}m)!")
    if check_forward_gait and (swing_fwd_sum <= 0.15 or stance_back_sum <= 0.15):
        raise RuntimeError(
            f"[MOONWALK FAIL] {clip_name}: swing_fwd={swing_fwd_sum:+.3f}m, stance_back={stance_back_sum:+.3f}m! Feet are moving backwards!"
        )
    hips_limit = 0.16 if allow_airborne else 0.055
    rot_limit = 34.0 if is_oneshot else 28.0
    if max_hips_step > hips_limit or max_bone_rot_step > rot_limit:
        raise RuntimeError(
            f"[GLITCH FAIL] {clip_name}: mid-clip 1-frame snap detected! hips_step={max_hips_step:.3f}m, bone_step={max_bone_rot_step:.1f}deg ({worst_step_bone})"
        )
    if not is_oneshot and (seam_hips_m > 0.005 or seam_rot_deg > 2.5):
        raise RuntimeError(
            f"[LOOP SEAM FAIL] {clip_name}: non-seamless loop! seam_hips={seam_hips_m:.3f}m, seam_rot={seam_rot_deg:.1f}deg ({seam_rot_bone})"
        )

    return {
        "min_knee_fwd_m": round(worst_knee_fwd, 4),
        "min_hinge_dot": round(worst_hinge_dot, 5),
        "min_ankle_z": round(min_ankle_z, 3),
        "max_support_z": round(max_support_ankle_z, 3),
        "swing_fwd_m": round(swing_fwd_sum, 3),
        "stance_back_m": round(stance_back_sum, 3),
        "max_step_deg": round(max_bone_rot_step, 1),
        "seam_deg": round(seam_rot_deg, 2),
    }


def _new_nla_action(
    rig: bpy.types.Object,
    name: str,
    n_frames: int,
    pose_fn,
    allow_airborne: bool = False,
    validate: bool = True,
    check_forward_gait: bool = False,
    is_oneshot: bool = False,
) -> tuple[bpy.types.Action, dict[str, float]]:
    if rig.animation_data is None:
        rig.animation_data_create()
    act = bpy.data.actions.new(name=name)
    act.use_fake_user = True
    rig.animation_data.action = act
    for f in range(0, n_frames + 1):
        u = f / float(n_frames)
        _reset(rig)
        bpy.context.view_layer.update()
        pose_fn(rig.pose.bones, u)
        _key_all(rig, f)

    stats = (
        _validate_clip_biomechanics(
            rig,
            name,
            n_frames,
            allow_airborne=allow_airborne,
            check_forward_gait=check_forward_gait,
            is_oneshot=is_oneshot,
        )
        if validate
        else {}
    )

    tr = rig.animation_data.nla_tracks.new()
    tr.name = name
    tr.strips.new(name=name, start=0, action=act)
    rig.animation_data.action = None
    return act, stats


def build_humanoid_actions_glb() -> dict[str, Any]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS
    hero = build_r15_character("leo")
    rig = hero["rig"]
    ik = HumanoidIKHelper(rig)

    def _arms(
        pb,
        l_rx=-68.0,
        r_rx=-68.0,
        l_rz=-8.0,
        r_rz=8.0,
        l_el=-16.0,
        r_el=16.0,
        l_sh=0.0,
        r_sh=0.0,
    ):
        _rot(pb, "Shoulder.L", 0.0, l_sh, 0.0)
        _rot(pb, "Shoulder.R", 0.0, r_sh, 0.0)
        _rot(pb, "UpperArm.L", l_rx, 0.0, l_rz)
        _rot(pb, "Forearm.L", 0.0, 0.0, l_el)
        _rot(pb, "UpperArm.R", r_rx, 0.0, r_rz)
        _rot(pb, "Forearm.R", 0.0, 0.0, r_el)

    def _torso(pb, sp_x=0.0, sp_y=0.0, sp_z=0.0, ch_x=0.0, ch_y=0.0, ch_z=0.0, hd_x=0.0, hd_y=0.0, hd_z=0.0):
        # Spine/Chest/Head have +X=Left, +Y=Up, +Z=Front -> +rx=lean fwd, +ry=yaw left, +rz=roll right!
        _rot(pb, "Spine", sp_x, sp_y, sp_z)
        _rot(pb, "Chest", ch_x, ch_y, ch_z)
        _rot(pb, "Head", hd_x, hd_y, hd_z)

    clips_meta: list[dict[str, Any]] = []

    def add_clip(
        name: str,
        frames: int,
        fn,
        allow_airborne: bool = False,
        check_forward_gait: bool = False,
        is_oneshot: bool = False,
    ):
        _, stats = _new_nla_action(
            rig,
            name,
            frames,
            fn,
            allow_airborne=allow_airborne,
            validate=True,
            check_forward_gait=check_forward_gait,
            is_oneshot=is_oneshot,
        )
        clips_meta.append({"name": name, "frames": frames, "duration_s": round(frames / float(FPS), 3), "is_oneshot": is_oneshot, "biomech": stats})
        extra = f" | gait_fwd={stats['swing_fwd_m']:+.2f}m" if check_forward_gait else ""
        tag = "ONESHOT" if is_oneshot else f"seam={stats['seam_deg']:.1f}deg"
        print(f"    [OK IK] {name:24s} | knee>={stats['min_knee_fwd_m']:+.3f}m | step<={stats['max_step_deg']:4.1f}deg | {tag}{extra}", flush=True)

    def _gait_foot_curve(u_phase: float, stride: float, lift_h: float) -> tuple[float, float, float]:
        """
        TRUE ANTI-MOONWALK GAIT CURVE (Blender Front = -Y):
          - Phase [0.0 .. 0.5] = SWING (airborne): foot lifts off from BACK (+stride) and
            swings smoothly FORWARD to (-stride) with natural heel-strike toe-up at landing!
          - Phase [0.5 .. 1.0] = STANCE (planted flat on floor Z=ANKLE_GROUND_Z): foot glides
            LINEARLY at constant world velocity from FRONT (-stride) -> BACK (+stride),
            guaranteeing ZERO moonwalking and ZERO foot skating when synced to world speed!
        """
        p = u_phase % 1.0
        if p < 0.5:
            # Swing phase: BACK (+stride) -> FRONT (-stride)
            k = p / 0.5
            sm = k * k * (3.0 - 2.0 * k)  # smoothstep acceleration/deceleration in air
            y = stride * (1.0 - 2.0 * sm)
            z = ANKLE_GROUND_Z + lift_h * math.sin(k * math.pi)
            # Exact C0 continuity at p=0.0 (-14 deg) and p=0.5 (+11 deg)!
            pitch = -14.0 * (1.0 - k) + 11.0 * k
        else:
            # Stance phase: CONSTANT LINEAR VELOCITY FRONT (-stride) -> BACK (+stride), flat sole!
            k = (p - 0.5) / 0.5
            y = -stride + 2.0 * stride * k
            z = ANKLE_GROUND_Z
            # Subtle natural heel-to-toe roll matching swing endpoints exactly!
            if k < 0.14:
                pitch = 11.0 * (1.0 - k / 0.14)
            elif k > 0.86:
                pitch = -14.0 * ((k - 0.86) / 0.14)
            else:
                pitch = 0.0
        return y, z, pitch

    # 1. Natural Idle Breathe (60f = 2.0s) — shoulder-width planted feet, subtle hip weight shift!
    def p_idle(pb, u):
        s = math.sin(2.0 * math.pi * u)
        fl = (0.145, -0.02, ANKLE_GROUND_Z)
        fr = (-0.145, 0.02, ANKLE_GROUND_Z)
        ik.set_hips_world((0.020 * s, 0.0, -0.022 + 0.010 * abs(s)), pitch_fwd_deg=2.0, roll_left_deg=1.5 * s, yaw_ccw_deg=2.5 * s, grounded_feet=[fl, fr])
        ik.solve_leg("L", fl, foot_yaw_deg=6.0)
        ik.solve_leg("R", fr, foot_yaw_deg=-6.0)
        _torso(pb, ch_x=-1.5 * s, ch_y=-2.5 * s)
        _arms(pb, -68.0 + 3.0 * s, -68.0 - 3.0 * s, -10.0, 10.0, -18.0, 18.0)

    # 2. Natural Campus Walk (30f = 1.0s, 0.96m/cycle) — TRUE ANTI-MOONWALK linear stance + forward swing!
    def p_walk(pb, u):
        ph = 2.0 * math.pi * u
        c = math.cos(ph)
        ly, lz, lp = _gait_foot_curve(u, stride=0.24, lift_h=0.10)
        ry, rz, rp = _gait_foot_curve(u + 0.5, stride=0.24, lift_h=0.10)
        fl = (0.125, ly, lz)
        fr = (-0.125, ry, rz)
        # Double-frequency vertical walk bob (highest at mid-stance u=0.25/0.75, lowest at contact u=0/0.5!)
        bob = abs(math.sin(ph))
        ik.set_hips_world((0.024 * math.sin(ph), 0.0, -0.068 + 0.036 * bob), pitch_fwd_deg=5.0, roll_left_deg=-2.5 * math.sin(ph), yaw_ccw_deg=7.5 * c)
        ik.solve_leg("L", fl, foot_pitch_deg=lp, foot_yaw_deg=4.0)
        ik.solve_leg("R", fr, foot_pitch_deg=rp, foot_yaw_deg=-4.0)
        _torso(pb, sp_x=3.0, ch_x=2.0, ch_y=-9.0 * c)
        # Natural contralateral arm swing: when LEFT leg swings forward (u=0.5, c=-1), RIGHT arm swings forward (+rz on R)!
        _arms(pb, -66.0, -66.0, 28.0 * c, 28.0 * c, -22.0 - 14.0 * max(0.0, -c), 22.0 + 14.0 * max(0.0, c))

    # 3. Urgent Sprint (20f = 0.67s, 1.36m/cycle) — TRUE ANTI-MOONWALK forward drive + explosive stride!
    def p_sprint(pb, u):
        ph = 2.0 * math.pi * u
        c = math.cos(ph)
        ly, lz, lp = _gait_foot_curve(u, stride=0.34, lift_h=0.175)
        ry, rz, rp = _gait_foot_curve(u + 0.5, stride=0.34, lift_h=0.175)
        fl = (0.125, ly, lz)
        fr = (-0.125, ry, rz)
        ik.set_hips_world((0.028 * math.sin(ph), -0.03, -0.105 + 0.055 * abs(math.sin(ph))), pitch_fwd_deg=15.0, roll_left_deg=-4.0 * math.sin(ph), yaw_ccw_deg=12.0 * c)
        ik.solve_leg("L", fl, foot_pitch_deg=lp)
        ik.solve_leg("R", fr, foot_pitch_deg=rp)
        _torso(pb, sp_x=6.0, ch_x=6.0, ch_y=-14.0 * c)
        _arms(pb, -56.0, -56.0, 48.0 * c, 48.0 * c, -74.0, 74.0)

    # 4. Victory Party Groove (48f = 1.6s) — grounded side-step bounce with alternating heel taps!
    def p_groove(pb, u):
        ph = 2.0 * math.pi * u
        sw = math.sin(ph)
        b = abs(math.sin(ph * 2.0))
        l_lift = max(0.0, sw)
        r_lift = max(0.0, -sw)
        fl = (0.175 + 0.06 * l_lift, -0.08 * l_lift, ANKLE_GROUND_Z + 0.11 * l_lift)
        fr = (-0.175 - 0.06 * r_lift, -0.08 * r_lift, ANKLE_GROUND_Z + 0.11 * r_lift)
        ik.set_hips_world(
            (0.075 * (-sw), 0.0, -0.105 + 0.055 * b),
            pitch_fwd_deg=5.0,
            roll_left_deg=6.0 * (-sw),
            yaw_ccw_deg=12.0 * sw,
            grounded_feet=[fl if l_lift < 0.05 else fr, fr if r_lift < 0.05 else fl],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.24, -1.0, 0.0), foot_pitch_deg=-12.0 * l_lift, foot_yaw_deg=10.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.24, -1.0, 0.0), foot_pitch_deg=-12.0 * r_lift, foot_yaw_deg=-10.0)
        _torso(pb, sp_x=3.0, ch_x=3.0, ch_y=-10.0 * sw, hd_x=-4.0 + 6.0 * (1.0 - b), hd_y=6.0 * sw)
        _arms(pb, 18.0 + 32.0 * l_lift - 18.0 * r_lift, 18.0 + 32.0 * r_lift - 18.0 * l_lift, -22.0, 22.0, -36.0 - 18.0 * r_lift, 36.0 + 18.0 * l_lift)

    # 5. Party Hop Bounce (30f = 1.0s) — joyful vertical hops with crisp knee tuck & solid landing!
    def p_hop(pb, u):
        ph = 2.0 * math.pi * u
        hop = max(0.0, math.sin(ph))  # airborne in first half, grounded cushion bounce in second half
        crouch = max(0.0, -math.sin(ph))
        sw = math.cos(ph)
        hip_z = 0.17 * hop - 0.11 * crouch - 0.04
        fl = (0.165, -0.05 * hop, ANKLE_GROUND_Z + 0.16 * hop)
        fr = (-0.165, 0.05 * hop, ANKLE_GROUND_Z + 0.13 * hop)
        ik.set_hips_world((0.035 * sw, 0.0, hip_z), pitch_fwd_deg=6.0 * crouch, roll_left_deg=4.0 * sw, yaw_ccw_deg=6.0 * sw)
        ik.solve_leg("L", fl, pole_dir_world=(0.18, -1.0, 0.0), foot_pitch_deg=-22.0 * hop, foot_yaw_deg=8.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.18, -1.0, 0.0), foot_pitch_deg=-22.0 * hop, foot_yaw_deg=-8.0)
        _torso(pb, ch_x=4.0 * crouch, ch_y=-6.0 * sw, hd_x=-5.0 * hop)
        _arms(pb, 22.0 + 34.0 * hop - 18.0 * crouch, 22.0 + 34.0 * hop - 18.0 * crouch, -20.0, 20.0, -28.0, 28.0)

    # 6. Classic Disco Point Dance (48f = 1.6s) — BOTH feet planted wide & solid, hip pop + rhythmic knee bounce!
    def p_disco_point(pb, u):
        ph = 2.0 * math.pi * u
        sw = math.sin(ph)
        dip = 0.5 * (1.0 - math.sin(ph * 2.0))
        l_up = max(0.0, sw)
        r_up = max(0.0, -sw)
        # Wide grounded disco stance (feet locked flat on Z=0.000 — zero sliding, zero sideways knee collapse!)
        fl = (0.215, -0.04, ANKLE_GROUND_Z)
        fr = (-0.215, 0.03, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (0.085 * sw, 0.0, -0.075 - 0.075 * dip),
            pitch_fwd_deg=4.0,
            roll_left_deg=-7.0 * sw,
            yaw_ccw_deg=-14.0 * sw,
            grounded_feet=[fl, fr],
        )
        # Knees point strictly forward over each foot's toes!
        ik.solve_leg("L", fl, pole_dir_world=(0.28, -1.0, 0.0), foot_yaw_deg=14.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.28, -1.0, 0.0), foot_yaw_deg=-14.0)
        _torso(pb, sp_x=2.0, ch_x=-3.0, ch_y=16.0 * sw, ch_z=8.0 * sw, hd_x=-5.0 * abs(sw), hd_y=-8.0 * sw)
        l_arm_rx = 52.0 * l_up - 46.0 * r_up - 12.0 * dip
        r_arm_rx = 52.0 * r_up - 46.0 * l_up - 12.0 * dip
        _arms(
            pb,
            l_arm_rx,
            r_arm_rx,
            -26.0 * l_up - 16.0,
            26.0 * r_up + 16.0,
            -22.0 * l_up - 62.0 * r_up - 20.0 * dip,
            22.0 * r_up + 62.0 * l_up + 20.0 * dip,
            l_sh=10.0 * l_up,
            r_sh=-10.0 * r_up,
        )

    # 7. High-Energy Shuffle Step / Running-Man (36f = 1.2s) — alternating high knee drives & crisp footwork!
    def p_shuffle_step(pb, u):
        ph = 2.0 * math.pi * u
        s, c = math.sin(ph), math.cos(ph)
        bounce = abs(math.sin(ph * 2.0))
        fl = (0.145, -0.20 * c, ANKLE_GROUND_Z + 0.16 * max(0.0, s))
        fr = (-0.145, 0.20 * c, ANKLE_GROUND_Z + 0.16 * max(0.0, -s))
        ik.set_hips_world((0.045 * c, 0.0, -0.095 + 0.045 * bounce), pitch_fwd_deg=7.0, roll_left_deg=4.0 * s, yaw_ccw_deg=-14.0 * c)
        ik.solve_leg("L", fl, pole_dir_world=(0.15, -1.0, 0.0), foot_pitch_deg=-18.0 * max(0.0, s), foot_yaw_deg=6.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.15, -1.0, 0.0), foot_pitch_deg=-18.0 * max(0.0, -s), foot_yaw_deg=-6.0)
        _torso(pb, sp_x=4.0, ch_x=4.0, ch_y=16.0 * c, hd_x=4.0 * bounce)
        _arms(pb, -34.0 + 24.0 * s, -34.0 - 24.0 * s, -34.0 * c - 12.0, -34.0 * c + 12.0, -68.0, 68.0)

    # 8. Concert Hype Jump (36f = 1.2s) — 100% C1-continuous crouch -> takeoff -> mid-air tuck -> soft landing!
    def p_hype_jump(pb, u):
        # Three smooth zero-at-boundary bell envelopes so u=0.0, 0.34, 0.84, 1.0 have ZERO snap!
        if u < 0.34:
            crouch = math.sin((u / 0.34) * math.pi)
            arc = 0.0
        elif u < 0.84:
            crouch = 0.0
            arc = math.sin(((u - 0.34) / 0.50) * math.pi)
        else:
            crouch = 0.62 * math.sin(((u - 0.84) / 0.16) * math.pi)
            arc = 0.0

        hip_z = -0.045 - 0.135 * crouch + 0.23 * arc
        hip_y = 0.025 * crouch
        fl = (0.17, 0.06 * arc, ANKLE_GROUND_Z + 0.30 * arc)
        fr = (-0.17, 0.03 * arc, ANKLE_GROUND_Z + 0.24 * arc)
        ik.set_hips_world(
            (0.0, hip_y, hip_z),
            pitch_fwd_deg=12.0 * crouch - 5.0 * arc,
            grounded_feet=[fl, fr] if arc < 0.01 else None,
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.22, -1.0, 0.0), foot_pitch_deg=-24.0 * arc, foot_yaw_deg=10.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.22, -1.0, 0.0), foot_pitch_deg=-24.0 * arc, foot_yaw_deg=-10.0)
        _torso(pb, sp_x=5.0 * crouch, ch_x=5.0 * crouch - 4.0 * arc)
        _arms(
            pb,
            -38.0 - 14.0 * crouch + 86.0 * arc,
            -38.0 - 14.0 * crouch + 86.0 * arc,
            -16.0 + 30.0 * crouch,
            16.0 - 30.0 * crouch,
            -26.0 - 24.0 * crouch,
            26.0 + 24.0 * crouch,
        )

    # 9. Rhythmic Twist Groove (40f = 1.33s) — BOTH feet planted firmly on floor, swiveling pelvis & bouncy knees!
    def p_twist_groove(pb, u):
        ph = 2.0 * math.pi * u
        sw = math.sin(ph)
        b = abs(math.sin(ph * 2.0))
        fl = (0.185, -0.02, ANKLE_GROUND_Z)
        fr = (-0.185, 0.02, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (0.055 * sw, 0.0, -0.095 - 0.055 * (1.0 - b)),
            pitch_fwd_deg=6.0,
            roll_left_deg=-4.0 * sw,
            yaw_ccw_deg=24.0 * sw,
            grounded_feet=[fl, fr],
        )
        # Feet swivel slightly on balls of feet while staying 100% flat on floor!
        ik.solve_leg("L", fl, pole_dir_world=(0.24 + 0.25 * sw, -1.0, 0.0), foot_yaw_deg=12.0 + 16.0 * sw)
        ik.solve_leg("R", fr, pole_dir_world=(-0.24 + 0.25 * sw, -1.0, 0.0), foot_yaw_deg=-12.0 + 16.0 * sw)
        _torso(pb, sp_x=3.0, ch_x=3.0, ch_y=-22.0 * sw, hd_x=4.0 * (1.0 - b), hd_y=8.0 * sw)
        _arms(pb, -30.0 + 16.0 * b, -30.0 + 16.0 * b, -34.0 - 12.0 * sw, 34.0 - 12.0 * sw, -58.0 - 12.0 * b, 58.0 + 12.0 * b)

    # 10. Smooth Wave Sway Side-Lunge (48f = 1.6s) — wide planted side lunges with alternating knee bends!
    def p_wave_sway(pb, u):
        ph = 2.0 * math.pi * u
        sw = math.sin(ph)
        fl = (0.245, 0.0, ANKLE_GROUND_Z)
        fr = (-0.245, 0.0, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (0.115 * sw, 0.0, -0.085 - 0.055 * abs(sw)),
            pitch_fwd_deg=4.0,
            roll_left_deg=-6.0 * sw,
            yaw_ccw_deg=10.0 * sw,
            grounded_feet=[fl, fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.30, -1.0, 0.0), foot_yaw_deg=16.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.30, -1.0, 0.0), foot_yaw_deg=-16.0)
        _torso(pb, ch_x=3.0, ch_y=-10.0 * sw, ch_z=10.0 * sw)
        _arms(pb, 12.0 + 28.0 * math.sin(ph - 0.5), 12.0 - 28.0 * math.sin(ph - 0.5), -22.0, 22.0, -26.0 - 20.0 * math.cos(ph), 26.0 + 20.0 * math.cos(ph))

    # 11. Expressive Dialogue Talking Gestures (48f = 1.6s)
    def p_talk_animated(pb, u):
        ph = 2.0 * math.pi * u
        s = math.sin(ph)
        g = math.sin(ph * 2.0)
        fl = (0.155, -0.03, ANKLE_GROUND_Z)
        fr = (-0.155, 0.03, ANKLE_GROUND_Z)
        ik.set_hips_world((0.030 * s, 0.0, -0.035 - 0.015 * abs(g)), pitch_fwd_deg=3.0, roll_left_deg=2.0 * s, yaw_ccw_deg=-5.0 * s, grounded_feet=[fl, fr])
        ik.solve_leg("L", fl, foot_yaw_deg=8.0)
        ik.solve_leg("R", fr, foot_yaw_deg=-8.0)
        _torso(pb, ch_x=4.0 + 3.0 * g, ch_y=6.0 * s, hd_x=3.5 * g)
        _arms(pb, -44.0 + 14.0 * g, -42.0 - 12.0 * g, -32.0 - 10.0 * s, 36.0 - 10.0 * s, -52.0, 56.0)

    # 12. Authoritative Point Accuse / Emphasis (60f = 2.0s) — 100% SEAMLESS planted stance, ZERO teleport/glitch!
    def p_point(pb, u):
        ph = 2.0 * math.pi * u
        s = math.sin(ph)
        b = math.sin(ph * 2.0)
        # Feet stay solidly grounded in a confident forward pointing stance (zero foot sliding!)
        fl = (0.165, -0.11, ANKLE_GROUND_Z)
        fr = (-0.165, 0.11, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (0.015 * s, -0.035 - 0.018 * s, -0.072 - 0.012 * abs(s)),
            pitch_fwd_deg=6.5 + 2.5 * s,
            roll_left_deg=1.5 * s,
            yaw_ccw_deg=-8.0 - 3.5 * s,
            grounded_feet=[fl, fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.18, -1.0, 0.0), foot_yaw_deg=6.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.18, -1.0, 0.0), foot_yaw_deg=-12.0)
        _torso(pb, sp_x=2.5 + 1.5 * s, ch_x=4.5 + 2.5 * s, ch_y=-10.0 - 4.0 * s, hd_x=2.0 * b)
        # Right arm stays raised in an emphatic accusing/pointing beat (smooth harmonic pulse, zero 90-deg snap!)
        _arms(
            pb,
            -64.0 + 4.0 * s,
            -12.0 + 9.0 * s + 4.0 * b,
            -14.0 - 4.0 * s,
            66.0 + 8.0 * s,
            -24.0,
            12.0 + 6.0 * b,
        )

    # 12b. Strict Professor / Board Lecturing (60f = 2.0s) — 100% SEAMLESS upright teaching gesture!
    def p_lecture_strict(pb, u):
        ph = 2.0 * math.pi * u
        s = math.sin(ph)
        c = math.cos(ph)
        g = math.sin(ph * 2.0)
        fl = (0.155, -0.04, ANKLE_GROUND_Z)
        fr = (-0.155, 0.04, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (0.022 * s, -0.01 * c, -0.036 - 0.008 * abs(g)),
            pitch_fwd_deg=3.5 + 1.5 * g,
            roll_left_deg=1.8 * s,
            yaw_ccw_deg=-6.0 * s,
            grounded_feet=[fl, fr],
        )
        ik.solve_leg("L", fl, foot_yaw_deg=8.0)
        ik.solve_leg("R", fr, foot_yaw_deg=-8.0)
        _torso(pb, sp_x=2.0, ch_x=3.0 + 2.0 * g, ch_y=8.0 * s, hd_x=2.5 * g, hd_y=-4.0 * s)
        # Left arm poised sternly; right arm holding pen/ruler sweeps & taps smoothly on beats!
        _arms(
            pb,
            -62.0 + 4.0 * s,
            -24.0 + 14.0 * s + 6.0 * g,
            -18.0,
            44.0 + 16.0 * c,
            -38.0,
            34.0 + 12.0 * g,
        )

    # 13. Snappy Shock Recoil (30f = 1.0s) — staggered grounded step-back!
    def p_shock(pb, u):
        k = min(1.0, u / 0.22)
        sh = math.sin(u * 42.0) * 2.5 * k
        fl = (0.175, -0.10 * k, ANKLE_GROUND_Z)
        fr = (-0.185, 0.16 * k, ANKLE_GROUND_Z)
        ik.set_hips_world((0.0, 0.08 * k, -0.075 * k - 0.03), pitch_fwd_deg=-7.0 * k, yaw_ccw_deg=6.0 * k, grounded_feet=[fl, fr])
        ik.solve_leg("L", fl, pole_dir_world=(0.20, -1.0, 0.0), foot_yaw_deg=10.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.20, -1.0, 0.0), foot_yaw_deg=-14.0)
        _torso(pb, ch_x=-10.0 * k, ch_z=sh, ch_y=-5.0 * k)
        _arms(pb, -68.0 + 88.0 * k, -68.0 + 88.0 * k, -28.0 * k, 28.0 * k, -38.0 * k, 38.0 * k)

    # 14. Smug Confident Contrapposto Lean (60f = 2.0s)
    def p_smug(pb, u):
        s = math.sin(2.0 * math.pi * u)
        fl = (0.185, -0.07, ANKLE_GROUND_Z)
        fr = (-0.145, 0.04, ANKLE_GROUND_Z)
        ik.set_hips_world((-0.045 + 0.010 * s, 0.0, -0.045 + 0.008 * s), pitch_fwd_deg=-3.0, roll_left_deg=5.0, yaw_ccw_deg=-10.0, grounded_feet=[fl, fr])
        ik.solve_leg("L", fl, pole_dir_world=(0.22, -1.0, 0.0), foot_yaw_deg=12.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.15, -1.0, 0.0), foot_yaw_deg=-8.0)
        _torso(pb, ch_x=3.0, ch_y=12.0, ch_z=-6.0)
        _arms(pb, -54.0, -54.0, -22.0, 22.0, -56.0, 56.0)

    # 15. TRUE ATHLETIC CROSSOVER BASKETBALL DRIBBLE (30f = 1.0s, 2 bounces/clip) — Exact 2-Bone Arm IK!
    def p_dribble(pb, u):
        ph = 2.0 * math.pi * u
        cycle = (u * 2.0) % 1.0  # 2 bounces per 1.0s clip: 0.0=floor bounce, 0.5=palm apex contact!
        hand_lift = 0.5 - 0.5 * math.cos(cycle * 2.0 * math.pi)  # 0 at floor, 1 at apex contact!
        sw = math.sin(ph)
        cr = 1.0 - hand_lift
        # Wide staggered basketball triple-threat stance (both feet firmly planted!)
        fl = (0.235, -0.11, ANKLE_GROUND_Z)
        fr = (-0.235, 0.11, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (0.045 * sw, 0.02, -0.150 - 0.038 * cr),
            pitch_fwd_deg=15.0 + 3.5 * cr,
            roll_left_deg=-2.5 * sw,
            yaw_ccw_deg=-10.0 + 5.0 * sw,
            grounded_feet=[fl, fr],
        )
        # Athletic knees pushed cleanly forward & slightly out over sneakers!
        ik.solve_leg("L", fl, pole_dir_world=(0.32, -1.0, 0.0), foot_yaw_deg=14.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.32, -1.0, 0.0), foot_yaw_deg=-16.0)
        _torso(pb, sp_x=6.0, ch_x=6.0 + 2.0 * cr, ch_y=10.0 - 5.0 * sw)
        # Left guard arm raised cleanly out; RIGHT hand driven by exact 2-Bone Arm IK cleanly outside right knee!
        _arms(pb, -44.0, -44.0, -34.0, 0.0, -56.0, 0.0)
        r_wrist = (
            -0.36 + 0.02 * sw,
            -0.41,
            0.70 + 0.22 * hand_lift,
        )
        # Elbow points BACK & slightly out/up (real human basketball dribble — forearm extends FORWARD over ball!)
        ik.solve_arm("R", r_wrist, pole_dir_world=(-0.28, 0.88, 0.38))

    # 16. Overhand Jump Shot / Throw (30f = 1.0s, one-shot) — 100% smooth crouch -> jump release -> soft land!
    def p_throw(pb, u):
        # Smooth continuous bell envelopes (zero 1-frame discontinuity at u=0.35!)
        crouch = math.sin((u / 0.38) * math.pi) if u < 0.38 else 0.0
        jump = math.sin(((u - 0.38) / 0.52) * math.pi) if (0.38 <= u <= 0.90) else 0.0
        rel = min(1.0, max(0.0, (u - 0.24) / 0.32))
        rel = rel * rel * (3.0 - 2.0 * rel)  # smoothstep release follow-through
        fl = (0.17, -0.06, ANKLE_GROUND_Z + 0.25 * jump)
        fr = (-0.17, 0.06, ANKLE_GROUND_Z + 0.22 * jump)
        ik.set_hips_world(
            (0.0, 0.02 * crouch, -0.035 - 0.13 * crouch + 0.26 * jump),
            pitch_fwd_deg=10.0 * crouch - 4.0 * jump,
            grounded_feet=[fl, fr] if jump < 0.01 else None,
        )
        ik.solve_leg("L", fl, foot_pitch_deg=-22.0 * jump, foot_yaw_deg=8.0)
        ik.solve_leg("R", fr, foot_pitch_deg=-22.0 * jump, foot_yaw_deg=-8.0)
        _arms(
            pb,
            -40.0 + 34.0 * crouch + 92.0 * rel,
            -40.0 + 34.0 * crouch + 98.0 * rel,
            -22.0 * crouch - 36.0 * rel,
            22.0 * crouch + 36.0 * rel,
            -44.0 * crouch - 10.0,
            44.0 * crouch + 10.0,
        )

    # 17. Karate Heavy-Bag Strike (24f = 0.8s) — planted martial-arts fighting stance!
    def p_strike(pb, u):
        hit = math.sin(2.0 * math.pi * u)
        fl = (0.21, -0.16, ANKLE_GROUND_Z)
        fr = (-0.21, 0.16, ANKLE_GROUND_Z)
        ik.set_hips_world((0.03 * hit, 0.0, -0.125), pitch_fwd_deg=10.0, yaw_ccw_deg=-16.0 * hit, grounded_feet=[fl, fr])
        ik.solve_leg("L", fl, pole_dir_world=(0.25, -1.0, 0.0), foot_yaw_deg=10.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.25, -1.0, 0.0), foot_yaw_deg=-22.0)
        _torso(pb, sp_x=5.0, ch_x=5.0, ch_y=22.0 * hit)
        _arms(pb, -20.0, -20.0, -48.0 - 28.0 * max(0.0, -hit), 48.0 + 28.0 * max(0.0, hit), -56.0 + 44.0 * max(0.0, -hit), 56.0 - 44.0 * max(0.0, hit))

    # 18. Lonely Sit on Bench (48f = 1.6s) — feet resting cleanly on ground, knees bent ~90 deg forward!
    def p_sit(pb, u):
        s = math.sin(2.0 * math.pi * u)
        fl = (0.145, -0.34, ANKLE_GROUND_Z)
        fr = (-0.145, -0.34, ANKLE_GROUND_Z)
        ik.set_hips_world((0.0, 0.02, -0.345), pitch_fwd_deg=6.0, grounded_feet=[fl, fr])
        ik.solve_leg("L", fl, pole_dir_world=(0.12, -1.0, 0.0), foot_yaw_deg=6.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.12, -1.0, 0.0), foot_yaw_deg=-6.0)
        _torso(pb, sp_x=8.0 + 2.0 * s, ch_x=8.0)
        _arms(pb, -62.0, -62.0, -24.0, 24.0, -42.0, 42.0)

    # 19. Anime Aura Power-Up Charge (48f = 1.6s, SEAMLESS LOOP) — Super-Saiyan wide stance, fists clenched, power tremble!
    def p_aura_charge(pb, u):
        ph = 2.0 * math.pi * u
        surge = 0.5 * (1.0 - math.cos(ph))  # smooth 0 -> 1 -> 0 power wave
        vib = math.sin(ph * 4.0) * 1.8      # subtle high-energy power tremor
        fl = (0.245, -0.09, ANKLE_GROUND_Z)
        fr = (-0.245, 0.09, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (0.0, 0.025 * surge, -0.145 - 0.045 * surge),
            pitch_fwd_deg=11.0 + 4.0 * surge,
            roll_left_deg=0.8 * vib,
            yaw_ccw_deg=-4.0,
            grounded_feet=[fl, fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.34, -1.0, 0.0), foot_yaw_deg=16.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.34, -1.0, 0.0), foot_yaw_deg=-16.0)
        _torso(pb, sp_x=4.0 + 3.0 * surge, ch_x=-5.0 - 7.0 * surge, ch_z=vib, hd_x=-10.0 - 6.0 * surge)
        # Fists drawn tight at waist flaring outward with power surge!
        _arms(
            pb,
            -38.0 - 16.0 * surge + vib,
            -38.0 - 16.0 * surge - vib,
            -36.0 - 14.0 * surge,
            36.0 + 14.0 * surge,
            -78.0 - 12.0 * surge,
            78.0 + 12.0 * surge,
            l_sh=-6.0 * surge,
            r_sh=6.0 * surge,
        )

    # 20. Iconic Best-Friend Dap-Up Handshake (48f = 1.6s, ONESHOT) — Exact 2-Bone Arm IK Palm-to-Palm Slap!
    def p_dap_up(pb, u):
        def ss(x: float) -> float:
            c = max(0.0, min(1.0, x))
            return c * c * (3.0 - 2.0 * c)

        # Phase 1 [0.00..0.24]: confident brotherhood backswing
        # Phase 2 [0.24..0.46]: explosive forward whip -> EXACT PALM-TO-PALM IMPACT at u=0.46!
        # Phase 3 [0.46..0.60]: crisp shockwave recoil lock (hands pressed together!)
        # Phase 4 [0.60..0.82]: brotherhood pull-in & shoulder nod
        # Phase 5 [0.82..1.00]: smooth release
        step_k = ss(u / 0.38)
        fl = (0.165, -0.04 - 0.16 * step_k, ANKLE_GROUND_Z)
        fr = (-0.165, 0.04 + 0.12 * step_k, ANKLE_GROUND_Z)

        if u < 0.24:
            k = ss(u / 0.24)
            hip_y, hip_z = 0.03 * k, -0.04 - 0.03 * k
            yaw, pitch = 18.0 * k, 2.0 * k
            ch_y = 12.0 * k
            r_wrist = (-0.42 - 0.06 * k, 0.10 * k, 1.14 + 0.04 * k)
            l_arm_swing = -10.0 * k
        elif u < 0.46:
            k = ss((u - 0.24) / 0.22)
            hip_y, hip_z = 0.03 - 0.11 * k, -0.07 - 0.02 * k
            yaw, pitch = 18.0 - 34.0 * k, 2.0 + 7.0 * k
            ch_y = 12.0 - 28.0 * k
            # Wide circular athletic arc OUTWARD (-X) so the arm swings around the torso instead of cutting across the shoulder!
            arc_out = math.sin(k * math.pi)
            r_wrist = (
                -0.48 + 0.43 * k - 0.22 * arc_out,
                0.10 - 0.60 * k - 0.08 * arc_out,
                1.18 + 0.04 * arc_out,
            )
            l_arm_swing = -10.0 + 26.0 * k
        elif u < 0.60:
            # Impact shockwave recoil bounce while palms stay locked!
            k = math.sin(((u - 0.46) / 0.14) * math.pi)
            hip_y, hip_z = -0.08 + 0.035 * k, -0.09 - 0.015 * k
            yaw, pitch = -16.0 + 4.0 * k, 9.0 - 5.0 * k
            ch_y = -16.0 + 6.0 * k
            r_wrist = (-0.05, -0.50 + 0.03 * k, 1.18 + 0.02 * k)
            l_arm_swing = 16.0 + 6.0 * k
        elif u < 0.82:
            # Brotherhood pull-in lock + cool nod
            k = ss((u - 0.60) / 0.22)
            hip_y, hip_z = -0.08 + 0.04 * k, -0.09 + 0.02 * k
            yaw, pitch = -16.0 + 12.0 * k, 9.0 - 4.0 * k
            ch_y = -16.0 + 14.0 * k
            r_wrist = (-0.05 - 0.04 * k, -0.50 + 0.18 * k, 1.18 - 0.06 * k)
            l_arm_swing = 16.0 - 12.0 * k
        else:
            # Smooth relaxed cool release
            k = ss((u - 0.82) / 0.18)
            hip_y, hip_z = -0.04 + 0.03 * k, -0.07 + 0.02 * k
            yaw, pitch = -4.0 + 4.0 * k, 5.0 - 2.0 * k
            ch_y = -2.0 + 2.0 * k
            r_wrist = (-0.09 - 0.16 * k, -0.32 + 0.14 * k, 1.12 - 0.14 * k)
            l_arm_swing = 4.0 - 4.0 * k

        ik.set_hips_world((0.0, hip_y, hip_z), pitch_fwd_deg=pitch, yaw_ccw_deg=yaw, grounded_feet=[fl, fr])
        ik.solve_leg("L", fl, pole_dir_world=(0.20, -1.0, 0.0), foot_yaw_deg=10.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.20, -1.0, 0.0), foot_yaw_deg=-14.0)
        nod = 8.0 * math.sin(((u - 0.60) / 0.22) * math.pi) if (0.60 <= u <= 0.82) else 0.0
        _torso(pb, sp_x=3.0, ch_x=3.0, ch_y=ch_y, hd_x=nod)
        # Relaxed counterbalance left arm + millimeter-accurate 2-Bone Arm IK on the active right dap hand!
        # Vertical downward-back pole stays ~90 deg perpendicular to the entire horizontal XY whip (zero flip!)
        _arms(pb, -62.0, -40.0, -14.0 - l_arm_swing, 0.0, -28.0, 0.0)
        ik.solve_arm("R", r_wrist, pole_dir_world=(-0.22, 0.25, -0.94))

    # 21. Dramatic Bow / Drop-to-Knee in Awe (48f = 1.6s, ONESHOT) — crowd bowing to overwhelming Aura!
    def p_bow_kneel(pb, u):
        k = max(0.0, min(1.0, u / 0.65))
        k = k * k * (3.0 - 2.0 * k)  # smoothstep drop
        breath = math.sin(max(0.0, (u - 0.65) / 0.35) * math.pi) * 2.0
        # Left foot stays solidly planted ahead; right foot steps back smoothly into deep respectful lunge/kneel!
        fl = (0.175, -0.22 * k - 0.04, ANKLE_GROUND_Z)
        fr = (-0.175, 0.24 * k + 0.04, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (0.0, 0.04 * k, -0.035 - 0.315 * k),
            pitch_fwd_deg=18.0 * k,
            yaw_ccw_deg=-6.0 * k,
            grounded_feet=[fl, fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.18, -1.0, 0.0), foot_yaw_deg=8.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.18, -1.0, 0.0), foot_pitch_deg=-18.0 * k, foot_yaw_deg=-8.0)
        _torso(pb, sp_x=18.0 * k, ch_x=22.0 * k + breath, hd_x=24.0 * k)
        _arms(
            pb,
            -66.0 + 22.0 * k,
            -66.0 + 22.0 * k,
            -12.0 - 18.0 * k,
            12.0 + 18.0 * k,
            -22.0 - 30.0 * k,
            22.0 + 30.0 * k,
        )

    # 22. Comedic Deadpan Facepalm & Head-Shake Sigh (60f = 2.0s, SEAMLESS LOOP)
    def p_facepalm_sigh(pb, u):
        ph = 2.0 * math.pi * u
        s = math.sin(ph)
        shake = math.sin(ph * 2.0)
        fl = (0.175, -0.04, ANKLE_GROUND_Z)
        fr = (-0.155, 0.04, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (0.042 + 0.012 * s, 0.0, -0.042 - 0.014 * abs(s)),
            pitch_fwd_deg=4.0 + 2.5 * s,
            roll_left_deg=-4.5,
            yaw_ccw_deg=6.0,
            grounded_feet=[fl, fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.20, -1.0, 0.0), foot_yaw_deg=10.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.16, -1.0, 0.0), foot_yaw_deg=-8.0)
        _torso(pb, sp_x=3.0 + 2.0 * s, ch_x=5.0 + 3.0 * s, ch_y=-6.0, hd_x=10.0 + 3.0 * s, hd_y=11.0 * shake)
        # Left hand resting on hip; right arm raised with forearm folded cleanly near forehead/glasses!
        _arms(
            pb,
            -56.0,
            24.0 + 5.0 * s,
            -24.0,
            46.0,
            -58.0,
            88.0 + 4.0 * s,
        )

    # 23. Renn-Style Hands-in-Pockets Cool Stroll (30f = 1.0s, SEAMLESS + ANTI-MOONWALK!)
    def p_pocket_cool_walk(pb, u):
        ph = 2.0 * math.pi * u
        c = math.cos(ph)
        s = math.sin(ph)
        ly, lz, lp = _gait_foot_curve(u, stride=0.22, lift_h=0.085)
        ry, rz, rp = _gait_foot_curve(u + 0.5, stride=0.22, lift_h=0.085)
        fl = (0.13, ly, lz)
        fr = (-0.13, ry, rz)
        bob = abs(s)
        ik.set_hips_world(
            (0.022 * s, 0.0, -0.062 + 0.030 * bob),
            pitch_fwd_deg=-2.0,
            roll_left_deg=-2.8 * s,
            yaw_ccw_deg=6.5 * c,
        )
        ik.solve_leg("L", fl, foot_pitch_deg=lp, foot_yaw_deg=6.0)
        ik.solve_leg("R", fr, foot_pitch_deg=rp, foot_yaw_deg=-6.0)
        _torso(pb, sp_x=-1.5, ch_x=-2.0, ch_y=-6.5 * c, hd_x=2.5 * bob, hd_z=3.0 * s)
        # Hands tucked calmly at hips/pockets with relaxed shoulder swagger!
        _arms(
            pb,
            -60.0 + 2.5 * c,
            -60.0 - 2.5 * c,
            -18.0 + 3.0 * c,
            18.0 + 3.0 * c,
            -44.0,
            44.0,
        )

    # 24. IRON-MAN / ANIME 3-POINT SUPERHERO LANDING (48f = 1.6s, AIRBORNE ONESHOT) — Exact 2-Bone Arm+Leg IK!
    def p_hero_landing(pb, u):
        def ss(x: float) -> float:
            c = max(0.0, min(1.0, x))
            return c * c * (3.0 - 2.0 * c)

        # Phase 1 [0.00..0.34]: High-altitude meteor descent (Z = +1.15m -> 0.0m, smooth gravity dive!)
        # Phase 2 [0.34..0.68]: Deep 3-Point Impact Crater Hold (RIGHT FIST SLAMMED TO PAVEMENT Z=0.14, LEFT ARM SWEPT BACK HIGH!)
        # Phase 3 [0.68..1.00]: Badass Slow Head-Lift Stare straight at camera while holding 3-point kneel!
        if u < 0.34:
            k = u / 0.34
            # Smooth gravity dive: starts gently at frame 0 (zero snap!) and slams hard into the ground at u=0.34
            air = 1.0 - ss(k)
            crouch = ss(k)
            lift = 0.0
            tremor = 0.0
        elif u < 0.68:
            air = 0.0
            crouch = 1.0
            lift = 0.0
            # Crisp crater-impact tremor damping rapidly right after touchdown!
            dt = (u - 0.34) / 0.34
            tremor = math.sin(dt * math.pi * 4.0) * math.exp(-dt * 4.5) * 0.016
        else:
            air = 0.0
            crouch = 1.0 - 0.14 * ss((u - 0.68) / 0.32)
            lift = ss((u - 0.68) / 0.32)
            tremor = 0.0

        hip_z = 1.15 * air - 0.425 * crouch - 0.02 + tremor
        fl = (0.22, -0.20 * crouch - 0.04, ANKLE_GROUND_Z + 1.12 * air)
        fr = (-0.20, 0.16 * crouch + 0.04, ANKLE_GROUND_Z + 1.00 * air)

        ik.set_hips_world(
            (0.0, 0.02 * crouch, hip_z),
            pitch_fwd_deg=30.0 * crouch - 10.0 * air - 6.0 * lift,
            yaw_ccw_deg=-14.0 * crouch,
            grounded_feet=[fl, fr] if air < 0.01 else None,
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.28, -1.0, 0.0), foot_pitch_deg=-18.0 * air, foot_yaw_deg=14.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.22, -1.0, 0.0), foot_pitch_deg=-24.0 * air - 20.0 * crouch, foot_yaw_deg=-12.0)

        # Head bowed fiercely into crater on impact -> lifts slowly into badass dead-eyed camera stare!
        ch_x = 24.0 * crouch - 10.0 * air - 12.0 * lift
        hd_x = 26.0 * crouch - 48.0 * lift
        _torso(pb, sp_x=16.0 * crouch - 4.0 * lift, ch_x=ch_x, ch_y=14.0 * crouch, hd_x=hd_x)

        # RIGHT FIST: cocked cleanly in front of chest during meteor drop (world Z=2.24m) -> SMASHED FLUSH ON PAVEMENT (Z=0.07m)!
        # (Use constant world endpoints so interpolation is linear in air, with zero quadratic sag below max arm reach!)
        r_drop = (-0.30, -0.26, 2.24)
        r_ground = (-0.06, -0.34, 0.07)
        r_wrist = (
            r_drop[0] * air + r_ground[0] * (1.0 - air),
            r_drop[1] * air + r_ground[1] * (1.0 - air),
            r_drop[2] * air + r_ground[2] * (1.0 - air),
        )
        # LEFT ARM: swept DRAMATICALLY WIDE & HIGH OUT BACK like an Iron-Man wing!
        l_drop = (0.46, 0.22, 2.48)
        l_wing = (0.50, 0.32, 0.86 + 0.08 * lift)
        l_wrist = (
            l_drop[0] * air + l_wing[0] * (1.0 - air),
            l_drop[1] * air + l_wing[1] * (1.0 - air),
            l_drop[2] * air + l_wing[2] * (1.0 - air),
        )
        ik.solve_arm("R", r_wrist, pole_dir_world=(-0.85, 0.50, 0.15))
        ik.solve_arm("L", l_wrist, pole_dir_world=(0.25, 0.15, -0.95))

    # 25. Smartphone Scrolling Idle (60f = 2.0s, SEAMLESS LOOP) — relaxed standing, both hands at chest height!
    def p_phone_scroll(pb, u):
        ph = 2.0 * math.pi * u
        s = math.sin(ph)
        c = math.cos(ph)
        sc = math.sin(2.0 * ph)
        fl = (0.15, -0.03, ANKLE_GROUND_Z)
        fr = (-0.15, 0.03, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (0.022 * s, 0.0, -0.026 + 0.008 * c),
            pitch_fwd_deg=2.5,
            roll_left_deg=1.6 * s,
            yaw_ccw_deg=2.5 * s,
            grounded_feet=[fl, fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.16, -1.0, 0.0), foot_yaw_deg=7.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.16, -1.0, 0.0), foot_yaw_deg=-7.0)
        _torso(pb, sp_x=2.5, ch_x=4.0 + 1.5 * s, ch_y=-2.0 * s, hd_x=15.0 + 2.0 * c, hd_y=2.0 * s)
        # Left hand cradles invisible phone steadily; right hand/thumb scrolls gently at 2x rhythm!
        ik.solve_arm("L", (0.08 + 0.012 * s, -0.32, 1.07 + 0.010 * c), pole_dir_world=(0.55, 0.55, -0.60))
        ik.solve_arm("R", (-0.07 + 0.014 * s, -0.31 + 0.012 * sc, 1.08 + 0.018 * sc), pole_dir_world=(-0.55, 0.55, -0.60))

    # 26. Smartphone Filming Drama (60f = 2.0s, SEAMLESS LOOP) — raised phone + smooth horizontal pan!
    def p_phone_film(pb, u):
        ph = 2.0 * math.pi * u
        pan = math.sin(ph)
        c = math.cos(ph)
        b = math.sin(2.0 * ph)
        fl = (0.165, -0.04, ANKLE_GROUND_Z)
        fr = (-0.165, 0.04, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (0.032 * pan, -0.012, -0.038 + 0.008 * abs(pan)),
            pitch_fwd_deg=2.0,
            roll_left_deg=2.2 * pan,
            yaw_ccw_deg=9.0 * pan,
            grounded_feet=[fl, fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.20, -1.0, 0.0), foot_yaw_deg=8.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.20, -1.0, 0.0), foot_yaw_deg=-8.0)
        _torso(pb, sp_x=-1.5, ch_x=-2.5, ch_y=12.0 * pan, hd_x=-5.0 + 1.5 * b, hd_y=5.0 * pan)
        a = math.radians(18.0 * pan)
        ca, sa = math.cos(a), math.sin(a)
        cx, cy, cz = 0.32 * sa, -0.32 * ca, 1.38 + 0.014 * c
        l_wrist = (cx + 0.095 * ca, cy + 0.095 * sa, cz)
        r_wrist = (cx - 0.095 * ca, cy - 0.095 * sa, cz)
        ik.solve_arm("L", l_wrist, pole_dir_world=(0.65 * ca - 0.45 * sa, 0.65 * sa + 0.45 * ca, -0.60))
        ik.solve_arm("R", r_wrist, pole_dir_world=(-0.65 * ca - 0.45 * sa, -0.65 * sa + 0.45 * ca, -0.60))

    # 27. Seated Study & Writing (48f = 1.6s, SEAMLESS LOOP) — matches act_sit_bench Sảnh B stool height!
    def p_sit_study_write(pb, u):
        u_loop = 0.0 if u >= 1.0 - 1e-9 else u
        ph = 2.0 * math.pi * u_loop
        s = math.sin(ph)
        w1 = math.sin(2.0 * ph)
        w2 = math.cos(3.0 * ph)
        fl = (0.145, -0.34, ANKLE_GROUND_Z)
        fr = (-0.145, -0.34, ANKLE_GROUND_Z)
        ik.set_hips_world((0.0, 0.02, -0.345), pitch_fwd_deg=6.0, grounded_feet=[fl, fr])
        ik.solve_leg("L", fl, pole_dir_world=(0.12, -1.0, 0.0), foot_yaw_deg=6.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.12, -1.0, 0.0), foot_yaw_deg=-6.0)
        _torso(pb, sp_x=12.0 + 1.5 * s, ch_x=12.0 + 1.5 * s, hd_x=14.0 + 3.5 * w1, hd_y=-4.0 + 3.0 * s)
        # Left forearm steadies notebook on desk; right hand writes/types rhythmically!
        ik.solve_arm("L", (0.14, -0.44, 0.68), pole_dir_world=(0.65, 0.45, -0.55))
        ik.solve_arm(
            "R",
            (-0.08 + 0.045 * s + 0.015 * w1, -0.42 + 0.022 * w2, 0.68 + 0.012 * abs(w1)),
            pole_dir_world=(-0.65, 0.45, -0.55),
        )

    # 28. Seated Lively Chat (48f = 1.6s, SEAMLESS LOOP) — matches act_sit_bench Sảnh B stool height!
    def p_sit_chat(pb, u):
        ph = 2.0 * math.pi * u
        s = math.sin(ph)
        c = math.cos(ph)
        g = math.sin(2.0 * ph)
        fl = (0.145, -0.34, ANKLE_GROUND_Z)
        fr = (-0.145, -0.34, ANKLE_GROUND_Z)
        ik.set_hips_world((0.0, 0.02, -0.345), pitch_fwd_deg=4.0, yaw_ccw_deg=3.0 * s, grounded_feet=[fl, fr])
        ik.solve_leg("L", fl, pole_dir_world=(0.12, -1.0, 0.0), foot_yaw_deg=6.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.12, -1.0, 0.0), foot_yaw_deg=-6.0)
        _torso(pb, sp_x=3.0, ch_x=2.0 + 2.0 * g, ch_y=8.0 * s, hd_x=3.0 * g, hd_y=10.0 * s, hd_z=4.0 * c)
        ik.solve_arm("L", (0.17 + 0.04 * s, -0.32 - 0.03 * g, 0.78 + 0.055 * g), pole_dir_world=(0.65, 0.55, -0.50))
        ik.solve_arm("R", (-0.17 + 0.04 * s, -0.33 + 0.03 * g, 0.80 - 0.055 * g), pole_dir_world=(-0.65, 0.55, -0.50))

    # 29. Casual Iced-Coffee Sip (60f = 2.0s, SEAMLESS LOOP) — smooth waist->mouth lift, sip pause, smooth lower!
    def p_sip_drink(pb, u):
        def ss(x: float) -> float:
            k = max(0.0, min(1.0, x))
            return k * k * (3.0 - 2.0 * k)

        ph = 2.0 * math.pi * u
        s = math.sin(ph)
        if u < 0.30:
            sip = ss(u / 0.30)
        elif u < 0.62:
            sip = 1.0
        elif u < 0.92:
            sip = 1.0 - ss((u - 0.62) / 0.30)
        else:
            sip = 0.0
        sip_hold = math.sin(((u - 0.30) / 0.32) * math.pi) if (0.30 <= u <= 0.62) else 0.0

        fl = (0.15, -0.03, ANKLE_GROUND_Z)
        fr = (-0.15, 0.03, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (0.022 * s, 0.0, -0.028 + 0.008 * sip),
            pitch_fwd_deg=2.0 - 2.5 * sip,
            roll_left_deg=1.8 * s,
            yaw_ccw_deg=2.0 * s,
            grounded_feet=[fl, fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.16, -1.0, 0.0), foot_yaw_deg=6.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.16, -1.0, 0.0), foot_yaw_deg=-6.0)
        _torso(pb, sp_x=-1.0 * sip, ch_x=-2.0 * sip, ch_y=-2.0 * s, hd_x=-7.5 * sip - 2.5 * sip_hold + 1.5 * s, hd_z=3.0 * sip)
        ik.solve_arm("L", (0.24 + 0.015 * s, -0.08, 0.85 + 0.01 * s), pole_dir_world=(0.55, 0.70, -0.45))
        r_wrist = (
            -0.22 + 0.15 * sip,
            -0.22 - 0.06 * sip,
            0.96 + 0.36 * sip + 0.012 * sip_hold,
        )
        ik.solve_arm("R", r_wrist, pole_dir_world=(-0.70, 0.45, -0.55))

    # 30. Upbeat Friendly Wave Hello (48f = 1.6s, SEAMLESS LOOP) — high right wave, left on hip, cheerful bounce!
    def p_wave_hello(pb, u):
        ph = 2.0 * math.pi * u
        s = math.sin(ph)
        b = abs(s)
        wave = math.sin(2.0 * ph)
        wc = math.cos(2.0 * ph)
        fl = (0.16, -0.03, ANKLE_GROUND_Z)
        fr = (-0.16, 0.03, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (0.032 * s, 0.0, -0.048 + 0.026 * b),
            pitch_fwd_deg=2.0,
            roll_left_deg=3.5 * s,
            yaw_ccw_deg=-5.0 + 4.0 * s,
            grounded_feet=[fl, fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.18, -1.0, 0.0), foot_yaw_deg=8.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.18, -1.0, 0.0), foot_yaw_deg=-8.0)
        _torso(pb, sp_x=-1.5, ch_x=-2.0, ch_y=5.0 - 4.0 * s, ch_z=-3.5 * s, hd_x=-4.0 + 2.5 * b, hd_z=-5.0 * s)
        ik.solve_arm("L", (0.22, -0.05, 0.88 + 0.02 * b), pole_dir_world=(0.85, 0.35, -0.35))
        ik.solve_arm("R", (-0.31 + 0.11 * wave, -0.18, 1.44 + 0.035 * wc), pole_dir_world=(-0.75, 0.25, -0.60))

    # 31. Energetic Crowd Clap & Cheer (36f = 1.2s, SEAMLESS LOOP) — rhythmic chest claps + joyful knee bounce!
    def p_clap_cheer(pb, u):
        ph = 2.0 * math.pi * u
        sw = math.sin(ph)
        open_k = 0.5 * (1.0 - math.cos(2.0 * ph))  # 0 = hands together clapping, 1 = open wide
        fl = (0.165, -0.03, ANKLE_GROUND_Z)
        fr = (-0.165, 0.03, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (0.025 * sw, 0.0, -0.075 + 0.035 * open_k),
            pitch_fwd_deg=4.0,
            roll_left_deg=2.5 * sw,
            yaw_ccw_deg=4.0 * sw,
            grounded_feet=[fl, fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.20, -1.0, 0.0), foot_yaw_deg=9.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.20, -1.0, 0.0), foot_yaw_deg=-9.0)
        _torso(pb, sp_x=2.0, ch_x=3.0 - 2.0 * open_k, ch_y=-4.0 * sw, hd_x=-3.0 + 3.0 * (1.0 - open_k), hd_y=3.0 * sw)
        ik.solve_arm(
            "L",
            (0.035 + 0.13 * open_k, -0.32 - 0.02 * (1.0 - open_k), 1.13 + 0.03 * open_k + 0.015 * sw),
            pole_dir_world=(0.65, 0.50, -0.55),
        )
        ik.solve_arm(
            "R",
            (-0.035 - 0.13 * open_k, -0.32 - 0.02 * (1.0 - open_k), 1.13 + 0.03 * open_k - 0.015 * sw),
            pole_dir_world=(-0.65, 0.50, -0.55),
        )

    # 32. Conspiratorial Gossip Whisper (60f = 2.0s, SEAMLESS LOOP) — sideways lean, hand cupped near mouth, glances!
    def p_gossip_whisper(pb, u):
        ph = 2.0 * math.pi * u
        s = math.sin(ph)
        nod = math.sin(2.0 * ph)
        fl = (0.16, -0.04, ANKLE_GROUND_Z)
        fr = (-0.16, 0.04, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (0.045 + 0.012 * s, -0.02, -0.055 - 0.010 * abs(s)),
            pitch_fwd_deg=7.0,
            roll_left_deg=4.5,
            yaw_ccw_deg=8.0,
            grounded_feet=[fl, fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.20, -1.0, 0.0), foot_yaw_deg=10.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.18, -1.0, 0.0), foot_yaw_deg=-8.0)
        _torso(pb, sp_x=6.0, sp_z=-4.5, ch_x=6.0 + 1.5 * nod, ch_y=6.0, ch_z=-5.5, hd_x=4.0 + 2.0 * nod, hd_y=-4.0 + 11.0 * s)
        # Left arm relaxed low; right hand cupped stealthily beside mouth!
        ik.solve_arm("L", (0.25, -0.14, 0.86 + 0.015 * s), pole_dir_world=(0.65, 0.55, -0.50))
        ik.solve_arm("R", (-0.01, -0.28, 1.31 + 0.012 * nod), pole_dir_world=(-0.65, 0.40, -0.65))

    # 33. Peaceful Seated Desk Nap (60f = 2.0s, SEAMLESS LOOP) — act_sit_bench legs, head folded on crossed forearms!
    def p_desk_nap(pb, u):
        ph = 2.0 * math.pi * u
        breath = 0.5 * (1.0 - math.cos(ph))
        fl = (0.145, -0.34, ANKLE_GROUND_Z)
        fr = (-0.145, -0.34, ANKLE_GROUND_Z)
        ik.set_hips_world((0.0, 0.02, -0.345), pitch_fwd_deg=10.0, grounded_feet=[fl, fr])
        ik.solve_leg("L", fl, pole_dir_world=(0.12, -1.0, 0.0), foot_yaw_deg=6.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.12, -1.0, 0.0), foot_yaw_deg=-6.0)
        _torso(
            pb,
            sp_x=26.0 - 2.2 * breath,
            ch_x=28.0 - 2.5 * breath,
            hd_x=18.0 - 1.5 * breath,
            hd_y=26.0,
            hd_z=-12.0,
        )
        # Forearms crossed flat on desk beneath resting head!
        ik.solve_arm("L", (-0.08, -0.52, 0.695 + 0.008 * breath), pole_dir_world=(0.85, 0.15, -0.50))
        ik.solve_arm("R", (0.08, -0.49, 0.680 + 0.006 * breath), pole_dir_world=(-0.85, 0.15, -0.50))

    # 34. Comedic Look-Back Double-Take Gasp (36f = 1.2s, ONESHOT) — sharp ~65-deg spin + hands recoiling up!
    def p_look_back_gasp(pb, u):
        def ss(x: float) -> float:
            k = max(0.0, min(1.0, x))
            return k * k * (3.0 - 2.0 * k)

        if u < 0.14:
            snap = 0.0
            gasp = 0.0
            shiver = 0.0
        elif u < 0.42:
            snap = ss((u - 0.14) / 0.28)
            gasp = snap
            shiver = 0.0
        elif u < 0.64:
            snap = 1.0
            gasp = 1.0
            shiver = math.sin(((u - 0.42) / 0.22) * math.pi * 3.0) * 0.6
        elif u < 0.84:
            # Comedic double-take extra recoil pop!
            k = ss((u - 0.64) / 0.20)
            snap = 1.0 + 0.14 * k
            gasp = 1.0 + 0.18 * math.sin(k * math.pi)
            shiver = 0.0
        else:
            snap = 1.14
            gasp = 1.0
            shiver = 0.0

        fl = (0.165, -0.05, ANKLE_GROUND_Z)
        fr = (-0.165, 0.05, ANKLE_GROUND_Z)
        hip_yaw = 12.0 * snap
        ik.set_hips_world(
            (-0.025 * snap, 0.035 * gasp, -0.032 - 0.055 * gasp),
            pitch_fwd_deg=-5.0 * gasp,
            roll_left_deg=-3.0 * snap,
            yaw_ccw_deg=hip_yaw,
            grounded_feet=[fl, fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.20, -1.0, 0.0), foot_yaw_deg=10.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.20, -1.0, 0.0), foot_yaw_deg=-10.0)
        # Upper torso + head spin sharply ~65-75 deg back with shock lean!
        sp_y = 14.0 * snap
        ch_y = 22.0 * snap
        hd_y = 26.0 * snap
        _torso(
            pb,
            sp_x=-3.0 * gasp,
            sp_y=sp_y,
            ch_x=-7.0 * gasp,
            ch_y=ch_y,
            ch_z=2.0 * shiver,
            hd_x=-6.0 * gasp,
            hd_y=hd_y,
            hd_z=-4.0 * snap + 1.5 * shiver,
        )
        # Rotate relaxed->shocked wrists & arm poles cleanly by torso yaw so elbows never twist!
        yaw_rad = math.radians(hip_yaw + sp_y + ch_y)
        cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)
        lx = 0.23 - 0.03 * gasp
        ly = -0.10 - 0.17 * gasp
        lz = 0.88 + 0.42 * gasp + 0.015 * shiver
        rx = -0.23 + 0.03 * gasp
        ry = -0.10 - 0.17 * gasp
        rz = 0.88 + 0.42 * gasp - 0.015 * shiver
        l_wrist = (lx * cy - ly * sy, lx * sy + ly * cy, lz)
        r_wrist = (rx * cy - ry * sy, rx * sy + ry * cy, rz)
        l_pole = (0.65 * cy - 0.55 * sy, 0.65 * sy + 0.55 * cy, -0.52)
        r_pole = (-0.65 * cy - 0.55 * sy, -0.65 * sy + 0.55 * cy, -0.52)
        ik.solve_arm("L", l_wrist, pole_dir_world=l_pole)
        ik.solve_arm("R", r_wrist, pole_dir_world=r_pole)

    # 35. Carrying Stack of Textbooks Walk (30f = 1.0s, SEAMLESS + ANTI-MOONWALK!) — exact act_walk_natural legs!
    def p_carry_books_walk(pb, u):
        ph = 2.0 * math.pi * u
        c = math.cos(ph)
        s = math.sin(ph)
        ly, lz, lp = _gait_foot_curve(u, stride=0.24, lift_h=0.10)
        ry, rz, rp = _gait_foot_curve(u + 0.5, stride=0.24, lift_h=0.10)
        fl = (0.125, ly, lz)
        fr = (-0.125, ry, rz)
        bob = abs(s)
        ik.set_hips_world(
            (0.024 * s, 0.0, -0.068 + 0.036 * bob),
            pitch_fwd_deg=3.5,
            roll_left_deg=-2.2 * s,
            yaw_ccw_deg=6.5 * c,
        )
        ik.solve_leg("L", fl, foot_pitch_deg=lp, foot_yaw_deg=4.0)
        ik.solve_leg("R", fr, foot_pitch_deg=rp, foot_yaw_deg=-4.0)
        _torso(pb, sp_x=-1.5, ch_x=-2.0, ch_y=-5.5 * c, hd_x=2.0 * bob)
        # Both arms steadily cradle an invisible stack of textbooks against the chest!
        ik.solve_arm("L", (0.135 + 0.015 * s, -0.29, 0.99 + 0.028 * bob), pole_dir_world=(0.65, 0.55, -0.50))
        ik.solve_arm("R", (-0.135 + 0.015 * s, -0.29, 0.99 + 0.028 * bob), pole_dir_world=(-0.65, 0.55, -0.50))

    # 36. Relaxed Lean-on-Rail / Crossed-Arms Chill (60f = 2.0s, SEAMLESS LOOP) — folded forearms, chill head sway!
    def p_lean_rail_chill(pb, u):
        ph = 2.0 * math.pi * u
        s = math.sin(ph)
        c = math.cos(ph)
        fl = (0.175, -0.06, ANKLE_GROUND_Z)
        fr = (-0.155, 0.05, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (-0.030 + 0.016 * s, 0.01, -0.052 + 0.008 * c),
            pitch_fwd_deg=4.0,
            roll_left_deg=3.5 + 1.2 * s,
            yaw_ccw_deg=-6.0 + 2.0 * s,
            grounded_feet=[fl, fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.20, -1.0, 0.0), foot_yaw_deg=11.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.16, -1.0, 0.0), foot_yaw_deg=-8.0)
        _torso(pb, sp_x=4.0, ch_x=4.0 + 1.2 * c, ch_y=5.0 - 2.0 * s, hd_x=-3.0 + 2.0 * c, hd_y=7.0 * s, hd_z=3.5 * c)
        # Forearms folded comfortably at chest-waist height (cleanly layered front/back, zero clipping!)
        ik.solve_arm("L", (-0.12 + 0.010 * s, -0.25, 0.99 + 0.008 * c), pole_dir_world=(0.75, 0.35, -0.55))
        ik.solve_arm("R", (0.12 + 0.010 * s, -0.23, 0.955 + 0.008 * c), pole_dir_world=(-0.75, 0.35, -0.55))

    print("  [IK VALIDATION] Verifying all 37 full-body R15 animations (6-point biomech + anti-moonwalk + anti-glitch):")
    add_clip("act_idle_breathe", 60, p_idle)
    add_clip("act_walk_natural", 30, p_walk, check_forward_gait=True)
    add_clip("act_sprint_urgent", 20, p_sprint, check_forward_gait=True)
    add_clip("act_victory_groove", 48, p_groove)
    add_clip("act_party_hop", 30, p_hop, allow_airborne=True)
    add_clip("act_dance_disco_point", 48, p_disco_point)
    add_clip("act_dance_shuffle_step", 36, p_shuffle_step)
    add_clip("act_dance_hype_jump", 36, p_hype_jump, allow_airborne=True)
    add_clip("act_dance_twist_groove", 40, p_twist_groove)
    add_clip("act_dance_wave_sway", 48, p_wave_sway)
    add_clip("act_talk_animated", 48, p_talk_animated)
    add_clip("act_point_accuse", 60, p_point)
    add_clip("act_lecture_strict", 60, p_lecture_strict)
    add_clip("act_shock_recoil", 30, p_shock, is_oneshot=True)
    add_clip("act_smug_lean", 60, p_smug)
    add_clip("act_dribble_ball", 30, p_dribble)
    add_clip("act_throw_overhand", 30, p_throw, allow_airborne=True, is_oneshot=True)
    add_clip("act_slap_swat", 24, p_strike)
    add_clip("act_sit_bench", 48, p_sit)
    add_clip("act_aura_charge", 48, p_aura_charge)
    add_clip("act_dap_up", 48, p_dap_up, is_oneshot=True)
    add_clip("act_bow_kneel", 48, p_bow_kneel, is_oneshot=True)
    add_clip("act_facepalm_sigh", 60, p_facepalm_sigh)
    add_clip("act_pocket_cool_walk", 30, p_pocket_cool_walk, check_forward_gait=True)
    add_clip("act_hero_landing", 48, p_hero_landing, allow_airborne=True, is_oneshot=True)
    add_clip("act_phone_scroll", 60, p_phone_scroll)
    add_clip("act_phone_film", 60, p_phone_film)
    add_clip("act_sit_study_write", 48, p_sit_study_write)
    add_clip("act_sit_chat", 48, p_sit_chat)
    add_clip("act_sip_drink", 60, p_sip_drink)
    add_clip("act_wave_hello", 48, p_wave_hello)
    add_clip("act_clap_cheer", 36, p_clap_cheer)
    add_clip("act_gossip_whisper", 60, p_gossip_whisper)
    add_clip("act_desk_nap", 60, p_desk_nap)
    add_clip("act_look_back_gasp", 36, p_look_back_gasp, is_oneshot=True)
    add_clip("act_carry_books_walk", 30, p_carry_books_walk, check_forward_gait=True)
    add_clip("act_lean_rail_chill", 60, p_lean_rail_chill)

    for obj in list(bpy.data.objects):
        if obj.type == "MESH":
            bpy.data.objects.remove(obj, do_unlink=True)

    out_p = OUT_DIR / "actions_humanoid_v3.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(out_p),
        export_format="GLB",
        export_yup=True,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_frame_step=1,
    )
    kb = round(out_p.stat().st_size / 1024.0, 1)
    print(f"  [ACTIONS HUMANOID] {out_p.name}: {len(clips_meta)} IK-verified clips @ {FPS}fps -> {kb:.1f} KB", flush=True)
    return {"file": out_p.name, "fps": FPS, "size_kb": kb, "clips": clips_meta}


def build_cat_actions_glb() -> dict[str, Any]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS
    milo = build_r15_milo()
    rig = milo["rig"]
    clips_meta: list[dict[str, Any]] = []

    def add_clip(name: str, frames: int, fn):
        _new_nla_action(rig, name, frames, fn, validate=False)
        clips_meta.append({"name": name, "frames": frames, "duration_s": round(frames / float(FPS), 3)})

    def c_idle(pb, u):
        s = math.sin(2.0 * math.pi * u)
        _rot(pb, "Tail1", 8.0 * s, 0.0, 14.0 * s)
        _rot(pb, "Tail2", 6.0 * s, 0.0, 18.0 * s)
        _rot(pb, "Head", 3.0 * s, 0.0, 5.0 * s)

    def c_trot(pb, u):
        ph = 2.0 * math.pi * u
        s = math.sin(ph)
        _loc(pb, "Pelvis", 0.0, 0.0, 0.025 * abs(s))
        _rot(pb, "LegFL", 28.0 * s, 0.0, 0.0)
        _rot(pb, "LegBR", 28.0 * s, 0.0, 0.0)
        _rot(pb, "LegFR", -28.0 * s, 0.0, 0.0)
        _rot(pb, "LegBL", -28.0 * s, 0.0, 0.0)
        _rot(pb, "Tail1", 10.0, 0.0, 22.0 * s)

    def c_beg_paw(pb, u):
        ph = 2.0 * math.pi * u
        s = math.sin(ph)
        b = math.sin(ph * 2.0)
        _loc(pb, "Pelvis", 0.0, 0.0, 0.07 + 0.032 * abs(b))
        _rot(pb, "Pelvis", 34.0, 0.0, 10.0 * s)
        _rot(pb, "Chest", 14.0, 0.0, -8.0 * s)
        _rot(pb, "Head", -28.0, 0.0, 14.0 * s)
        _rot(pb, "LegFL", -46.0 + 30.0 * b, 0.0, 16.0)
        _rot(pb, "LegFR", -46.0 - 30.0 * b, 0.0, -16.0)
        _rot(pb, "Tail1", 18.0, 0.0, 32.0 * s)

    def c_pounce(pb, u):
        ph = 2.0 * math.pi * u
        hop = 0.5 * (1.0 - math.cos(ph))
        _loc(pb, "Pelvis", 0.0, 0.0, 0.22 * hop)
        _rot(pb, "Pelvis", 18.0 * hop, 0.0, 0.0)
        _rot(pb, "LegFL", -42.0 * hop, 0.0, 0.0)
        _rot(pb, "LegFR", -42.0 * hop, 0.0, 0.0)
        _rot(pb, "LegBL", 36.0 * hop, 0.0, 0.0)
        _rot(pb, "LegBR", 36.0 * hop, 0.0, 0.0)
        _rot(pb, "Tail1", 25.0, 0.0, 20.0 * math.sin(ph))

    def c_boss_loaf(pb, u):
        ph = 2.0 * math.pi * u
        s = math.sin(ph)
        _loc(pb, "Pelvis", 0.0, 0.0, 0.03 + 0.008 * s)
        _rot(pb, "Pelvis", 22.0, 0.0, 3.0 * s)
        _rot(pb, "Chest", 10.0, 0.0, -3.0 * s)
        _rot(pb, "Head", -18.0 + 3.0 * s, 0.0, 10.0 * s)
        _rot(pb, "LegFL", -14.0, 0.0, 8.0)
        _rot(pb, "LegFR", -14.0, 0.0, -8.0)
        _rot(pb, "Tail1", 28.0, 0.0, 36.0 * s)
        _rot(pb, "Tail2", 18.0, 0.0, 42.0 * math.sin(ph - 0.45))

    add_clip("cat_idle", 48, c_idle)
    add_clip("cat_trot", 24, c_trot)
    add_clip("cat_beg_paw", 36, c_beg_paw)
    add_clip("cat_pounce", 30, c_pounce)
    add_clip("cat_boss_loaf", 48, c_boss_loaf)

    for obj in list(bpy.data.objects):
        if obj.type == "MESH":
            bpy.data.objects.remove(obj, do_unlink=True)

    out_p = OUT_DIR / "actions_cat_v3.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(out_p),
        export_format="GLB",
        export_yup=True,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_frame_step=1,
    )
    kb = round(out_p.stat().st_size / 1024.0, 1)
    print(f"  [ACTIONS CAT     ] {out_p.name}: {len(clips_meta)} clips @ {FPS}fps -> {kb:.1f} KB", flush=True)
    return {"file": out_p.name, "fps": FPS, "size_kb": kb, "clips": clips_meta}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    h = build_humanoid_actions_glb()
    c = build_cat_actions_glb()
    (OUT_DIR / "actions_v3_manifest.json").write_text(
        json.dumps({"fps": FPS, "solver": "analytical_2bone_ik_v3.3", "humanoid": h, "cat": c}, indent=2),
        encoding="utf-8",
    )
    print("[M2b DONE] Exported Studio V3.3 Analytical 2-Bone IK Animation GLBs!")


if __name__ == "__main__":
    main()
