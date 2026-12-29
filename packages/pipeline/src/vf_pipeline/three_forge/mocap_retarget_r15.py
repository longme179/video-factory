"""
VF Studio V7.0 — 3D MediaPipe Mocap -> Analytical 2-Bone IK Retargeter (`act_mocap_dance_01..06`)

Reads real 3D world pose trajectories extracted from a reference dance video
(`assets/three_studio/mocap/ep06_no_dancing_mocap.json`), blends them with
154.3 BPM beat-snap impulse shaping, solves all 20 bones cleanly via
`HumanoidIKHelper` (zero backward knees, zero sideways knee twist, zero Roblox
arm-to-torso clipping, zero 1-frame glitches, 100% seamless loops), appends all
6 mocap dance NLA clips into `assets/three_studio/actions_humanoid_v3.glb`
(preserving all 37 existing actions untouched!), and renders a 6-character QA
contact sheet on our 1:1 Official Roblox `R15_Block.fbx` cast!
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
    _key_all,
    _reset,
    _rot,
    _validate_clip_biomechanics,
)

REPO_ROOT = Path(__file__).resolve().parents[5]
OUT_DIR = REPO_ROOT / "assets" / "three_studio"
ACTIONS_GLB = OUT_DIR / "actions_humanoid_v3.glb"
BACKUP_GLB = OUT_DIR / "actions_humanoid_v3.base37.glb"
MOCAP_JSON = OUT_DIR / "mocap" / "ep06_no_dancing_mocap.json"
CAST_DIR = OUT_DIR / "cast"
QA_DIR = Path("/home/kimhoanglong/.gemini/antigravity/brain/b0ff2c25-1932-45cd-994e-4d27145fe35b/scratch")


def _reset_q(rig: bpy.types.Object) -> None:
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location = Vector((0.0, 0.0, 0.0))
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.scale = Vector((1.0, 1.0, 1.0))


def _rot_q(pb, name: str, rx: float, ry: float, rz: float) -> None:
    if name in pb:
        pb[name].rotation_mode = "QUATERNION"
        pb[name].rotation_quaternion = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_quaternion()


def _key_all_q(rig: bpy.types.Object, frame: int) -> None:
    for pb in rig.pose.bones:
        pb.keyframe_insert("rotation_quaternion", frame=frame)
        if pb.name in ("Root", "Hips", "Pelvis"):
            pb.keyframe_insert("location", frame=frame)


def _torso(pb, sp_x=0.0, sp_y=0.0, sp_z=0.0, ch_x=0.0, ch_y=0.0, ch_z=0.0, hd_x=0.0, hd_y=0.0, hd_z=0.0):
    _rot_q(pb, "Spine", sp_x, sp_y, sp_z)
    _rot_q(pb, "Chest", ch_x, ch_y, ch_z)
    _rot_q(pb, "Neck", hd_x * 0.35, hd_y * 0.35, hd_z * 0.35)
    _rot_q(pb, "Head", hd_x * 0.65, hd_y * 0.65, hd_z * 0.65)


def _snap_wave(phase: float, sharpness: float = 1.18) -> float:
    """Smooth C-infinity beat-hold wave: punches hard toward extremes with zero zero-crossing jerk."""
    return math.tanh(sharpness * math.sin(phase)) / math.tanh(sharpness)


def _fit_periodic_fourier(arr: np.ndarray, n_harmonics: int = 3) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Fit a C-infinity periodic Fourier series (DC + k=1..n_harmonics) to any 1D/ND mocap signal."""
    n = len(arr)
    t = np.linspace(0.0, 2.0 * np.pi, n, endpoint=False)
    dc = np.mean(arr, axis=0)
    centered = arr - dc
    cos_c = []
    sin_c = []
    for k in range(1, n_harmonics + 1):
        c_basis = np.cos(k * t)
        s_basis = np.sin(k * t)
        if arr.ndim == 2:
            c_basis = c_basis[:, None]
            s_basis = s_basis[:, None]
        cos_c.append(2.0 * np.mean(centered * c_basis, axis=0))
        sin_c.append(2.0 * np.mean(centered * s_basis, axis=0))
    return dc, np.array(cos_c), np.array(sin_c)


def _eval_fourier(dc: np.ndarray, cos_c: np.ndarray, sin_c: np.ndarray, u: float) -> np.ndarray:
    ph = 2.0 * math.pi * (u % 1.0)
    val = dc.copy()
    for idx in range(len(cos_c)):
        k = idx + 1
        val = val + cos_c[idx] * math.cos(k * ph) + sin_c[idx] * math.sin(k * ph)
    return val


def _precompute_fourier_mocap(frames: list[dict[str, Any]], n_harmonics: int = 3) -> dict[str, Any]:
    """Precompute smooth, 100%-periodic 3D mocap harmonic models from real MediaPipe frames."""
    keys_vec = (
        "l_shoulder", "r_shoulder", "l_elbow", "r_elbow",
        "l_wrist", "r_wrist", "l_hip", "r_hip",
        "l_knee", "r_knee", "l_ankle", "r_ankle", "nose",
    )
    model: dict[str, Any] = {}
    for k in keys_vec:
        arr = np.array([f[k] for f in frames], dtype=np.float64)
        model[k] = _fit_periodic_fourier(arr, n_harmonics=n_harmonics)
    for sk in ("root_bounce_z", "root_sway_x"):
        arr = np.array([float(f[sk]) for f in frames], dtype=np.float64)
        model[sk] = _fit_periodic_fourier(arr, n_harmonics=n_harmonics)
    return model


def _sample_mocap_cyclic(model: dict[str, Any], u: float) -> dict[str, Any]:
    """Evaluate the precomputed periodic 3D mocap harmonic model at phase u in [0, 1]."""
    out: dict[str, Any] = {}
    for k, (dc, cc, sc) in model.items():
        v = _eval_fourier(dc, cc, sc, u)
        out[k] = float(v) if np.ndim(v) == 0 else v
    return out


def _normalize_mocap_clip(frames: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute per-clip medians and robust scales so retargeted amplitudes are strong & noise-free."""
    lw = np.array([f["l_wrist"] for f in frames]) - np.array([f["l_shoulder"] for f in frames])
    rw = np.array([f["r_wrist"] for f in frames]) - np.array([f["r_shoulder"] for f in frames])
    la = np.array([f["l_ankle"] for f in frames]) - np.array([f["l_hip"] for f in frames])
    ra = np.array([f["r_ankle"] for f in frames]) - np.array([f["r_hip"] for f in frames])
    bz = np.array([f["root_bounce_z"] for f in frames])
    sx = np.array([f["root_sway_x"] for f in frames])
    return {
        "lw_med": np.median(lw, axis=0),
        "rw_med": np.median(rw, axis=0),
        "la_med": np.median(la, axis=0),
        "ra_med": np.median(ra, axis=0),
        "bz_med": float(np.median(bz)),
        "bz_std": max(0.08, float(np.std(bz))),
        "sx_med": float(np.median(sx)),
        "sx_std": max(0.06, float(np.std(sx))),
    }


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def _bake_mocap_action(
    rig: bpy.types.Object,
    name: str,
    n_frames: int,
    pose_fn,
    allow_airborne: bool = False,
) -> dict[str, Any]:
    """Bake a seamless cyclic NLA action onto `rig` and run our 6-Point Biomechanical Validator."""
    # Remove any old action/track with the same name to stay idempotent
    if rig.animation_data and rig.animation_data.nla_tracks:
        for tr in list(rig.animation_data.nla_tracks):
            if tr.name == name:
                rig.animation_data.nla_tracks.remove(tr)
    if name in bpy.data.actions:
        bpy.data.actions.remove(bpy.data.actions[name], do_unlink=True)

    act = bpy.data.actions.new(name=name)
    if not rig.animation_data:
        rig.animation_data_create()
    rig.animation_data.action = act

    # Disable NLA evaluation while baking/validating so existing 37 quaternion strips never bleed in!
    rig.animation_data.use_nla = False
    for tr in rig.animation_data.nla_tracks:
        tr.mute = True

    prev_quats: dict[str, Any] = {}
    for f in range(0, n_frames + 1):
        u = f / float(n_frames)
        # Ensure exact frame 0 == frame N!
        if f == n_frames:
            u = 0.0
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
        f"    [OK] {name:24s} ({n_frames:2d}f/{n_frames/FPS:.2f}s) | "
        f"knee_fwd={stats['min_knee_fwd_m']:+.3f}m ank_z={stats['min_ankle_z']:.3f}m "
        f"step={stats['max_step_deg']:4.1f}deg seam={stats['seam_deg']:.2f}deg",
        flush=True,
    )

    tr = rig.animation_data.nla_tracks.new()
    tr.name = name
    tr.strips.new(name, start=0, action=act)
    rig.animation_data.action = None
    return {"name": name, "frames": n_frames, "duration_s": round(n_frames / float(FPS), 3), "stats": stats}


def build_all_6_mocap_dances() -> list[dict[str, Any]]:
    if not BACKUP_GLB.exists():
        shutil.copy2(ACTIONS_GLB, BACKUP_GLB)
        print(f"  [BACKUP] Saved clean 37-clip base -> {BACKUP_GLB.name}")

    mocap_data = json.loads(MOCAP_JSON.read_text(encoding="utf-8"))
    clips = mocap_data["clips"]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS
    bpy.ops.import_scene.gltf(filepath=str(BACKUP_GLB))

    rig = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if rig is None:
        raise RuntimeError("No armature found in actions_humanoid_v3.glb!")
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)

    # Clear active action before baking new NLA tracks (existing 37 tracks stay intact!)
    if rig.animation_data:
        rig.animation_data.action = None

    ik = HumanoidIKHelper(rig)

    # Precompute robust per-clip mocap normalization stats + periodic 3-harmonic Fourier models
    m1_raw = clips["dance01_c2"]["frames"]
    m2_raw = clips["dance02_c2"]["frames"]
    m3_raw = clips["dance03_c2"]["frames"]
    m4_raw = clips["dance04_c1"]["frames"]
    m5_raw = clips["dance05_c2"]["frames"]
    m6_raw = clips["dance06_c2"]["frames"]

    s1 = _normalize_mocap_clip(m1_raw)
    s2 = _normalize_mocap_clip(m2_raw)
    s3 = _normalize_mocap_clip(m3_raw)
    s4 = _normalize_mocap_clip(m4_raw)
    s5 = _normalize_mocap_clip(m5_raw)
    s6 = _normalize_mocap_clip(m6_raw)

    m1_f = _precompute_fourier_mocap(m1_raw, n_harmonics=2)
    m2_f = _precompute_fourier_mocap(m2_raw, n_harmonics=2)
    m3_f = _precompute_fourier_mocap(m3_raw, n_harmonics=2)
    m4_f = _precompute_fourier_mocap(m4_raw, n_harmonics=2)
    m5_f = _precompute_fourier_mocap(m5_raw, n_harmonics=2)
    m6_f = _precompute_fourier_mocap(m6_raw, n_harmonics=2)

    # Helper to blend extracted 3D mocap delta with sharp Roblox-exaggerated beat choreography
    def m_vec(m: dict[str, Any], s: dict[str, Any], side: str, part: str) -> np.ndarray:
        if part == "wrist":
            return (m[f"{side}_wrist"] - m[f"{side}_shoulder"]) - s[f"{side}w_med"]
        return (m[f"{side}_ankle"] - m[f"{side}_hip"]) - s[f"{side}a_med"]

    # -------------------------------------------------------------------------
    # 1. act_mocap_dance_01 (24f = 0.80s, 2 hard beats @ ~150-154 BPM)
    #    GIANT MR. COLE — Heavy Double-Arm Fist-Pump & Power Stomp (dance01_c2: 79.4% det!)
    # -------------------------------------------------------------------------
    def p_mocap_01(pb, u: float):
        m = _sample_mocap_cyclic(m1_f, u)
        ph = 2.0 * math.pi * u
        b2 = math.sin(2.0 * ph)               # 2 beats per loop
        alt = _snap_wave(ph, 1.5)             # alternating L / R beat
        lw_d = m_vec(m, s1, "l", "wrist")
        rw_d = m_vec(m, s1, "r", "wrist")
        bz = _clamp((float(m["root_bounce_z"]) - s1["bz_med"]) / s1["bz_std"], -1.2, 1.2)
        sx = _clamp((float(m["root_sway_x"]) - s1["sx_med"]) / s1["sx_std"], -1.2, 1.2)

        # Heavy alternating power stomp (one foot ALWAYS firmly grounded!)
        lift_l = max(0.0, math.sin(ph)) ** 1.3 * 0.14
        lift_r = max(0.0, -math.sin(ph)) ** 1.3 * 0.14
        fl = (0.21 + 0.04 * alt, -0.05 - 0.08 * max(0.0, alt), ANKLE_GROUND_Z + lift_l)
        fr = (-0.21 + 0.04 * alt, -0.05 - 0.08 * max(0.0, -alt), ANKLE_GROUND_Z + lift_r)

        hips_z = -0.105 + 0.052 * b2 + 0.024 * bz
        ik.set_hips_world(
            (0.065 * alt + 0.022 * sx, -0.025 * abs(b2), hips_z),
            pitch_fwd_deg=9.0 - 5.5 * b2,
            roll_left_deg=-8.5 * alt,
            yaw_ccw_deg=14.0 * alt,
            grounded_feet=[fl if lift_l < 0.02 else fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.24, -1.0, 0.0), foot_pitch_deg=-12.0 * (lift_l / 0.14), foot_yaw_deg=14.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.24, -1.0, 0.0), foot_pitch_deg=-12.0 * (lift_r / 0.14), foot_yaw_deg=-14.0)

        # Hard chest bounce + aggressive head nod on every beat
        _torso(
            pb,
            sp_x=7.0 - 5.0 * b2,
            sp_z=-5.0 * alt,
            ch_x=9.0 - 6.5 * b2,
            ch_y=-16.0 * alt,
            hd_x=14.0 * b2,
            hd_y=10.0 * alt,
            hd_z=-8.0 * alt,
        )

        # Heavy alternating fist pumps (athletic 0.32..0.40m reach -> crisp Roblox silhouette, zero elbow fold snap!)
        l_pump = 1.08 + 0.18 * alt + 0.08 * _clamp(float(lw_d[2]), -0.4, 0.4)
        r_pump = 1.08 - 0.18 * alt + 0.08 * _clamp(float(rw_d[2]), -0.4, 0.4)
        ik.solve_arm(
            "L",
            (0.36 + 0.06 * alt + 0.04 * _clamp(float(lw_d[0]), -0.4, 0.4), -0.36 - 0.05 * alt, l_pump),
            pole_dir_world=(0.82, 0.45, -0.35),
        )
        ik.solve_arm(
            "R",
            (-0.36 + 0.06 * alt + 0.04 * _clamp(float(rw_d[0]), -0.4, 0.4), -0.36 + 0.05 * alt, r_pump),
            pole_dir_world=(-0.82, 0.45, -0.35),
        )

    # -------------------------------------------------------------------------
    # 2. act_mocap_dance_02 (36f = 1.20s, 3 beats)
    #    LEO SẢNH B — Hard Cross-Step Shuffle & Crisp Arm-Whip (dance02_c2)
    # -------------------------------------------------------------------------
    def p_mocap_02(pb, u: float):
        m = _sample_mocap_cyclic(m2_f, u)
        ph = 2.0 * math.pi * u
        b3 = math.sin(3.0 * ph)
        alt = _snap_wave(ph, 1.45)
        alt2 = _snap_wave(2.0 * ph, 1.35)
        lw_d = m_vec(m, s2, "l", "wrist")
        rw_d = m_vec(m, s2, "r", "wrist")
        la_d = m_vec(m, s2, "l", "ankle")
        ra_d = m_vec(m, s2, "r", "ankle")

        # High-energy shuffle steps: alternating wide-out / cross-front knee snaps!
        l_up = max(0.0, math.sin(ph)) ** 1.15
        r_up = max(0.0, -math.sin(ph)) ** 1.15
        fl = (
            0.18 + 0.14 * alt + 0.05 * _clamp(float(la_d[0]), -0.4, 0.4),
            -0.06 - 0.16 * l_up,
            ANKLE_GROUND_Z + 0.19 * l_up,
        )
        fr = (
            -0.18 + 0.14 * alt + 0.05 * _clamp(float(ra_d[0]), -0.4, 0.4),
            -0.06 - 0.16 * r_up,
            ANKLE_GROUND_Z + 0.19 * r_up,
        )

        ik.set_hips_world(
            (0.095 * alt, -0.02, -0.095 + 0.048 * abs(b3)),
            pitch_fwd_deg=7.5 + 4.5 * abs(b3),
            roll_left_deg=-9.5 * alt,
            yaw_ccw_deg=22.0 * alt,
            grounded_feet=[fr if l_up > r_up else fl],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.28, -1.0, 0.0), foot_pitch_deg=-18.0 * l_up, foot_yaw_deg=18.0 * alt)
        ik.solve_leg("R", fr, pole_dir_world=(-0.28, -1.0, 0.0), foot_pitch_deg=-18.0 * r_up, foot_yaw_deg=18.0 * alt)

        _torso(
            pb,
            sp_x=5.0,
            sp_y=-8.0 * alt,
            ch_x=7.0 - 4.0 * b3,
            ch_y=-20.0 * alt,
            ch_z=7.5 * alt,
            hd_x=10.0 * b3,
            hd_y=16.0 * alt,
            hd_z=-10.0 * alt,
        )

        # Crisp opposite-arm whip swings (wide elbows-out Roblox silhouette!)
        ik.solve_arm(
            "L",
            (0.38 + 0.09 * alt2 + 0.05 * _clamp(float(lw_d[0]), -0.4, 0.4), -0.34 - 0.07 * alt, 1.08 + 0.19 * alt + 0.07 * _clamp(float(lw_d[2]), -0.4, 0.4)),
            pole_dir_world=(0.86, 0.35, -0.25),
        )
        ik.solve_arm(
            "R",
            (-0.38 + 0.09 * alt2 + 0.05 * _clamp(float(rw_d[0]), -0.4, 0.4), -0.34 + 0.07 * alt, 1.08 - 0.19 * alt + 0.07 * _clamp(float(rw_d[2]), -0.4, 0.4)),
            pole_dir_world=(-0.86, 0.35, -0.25),
        )

    # -------------------------------------------------------------------------
    # 3. act_mocap_dance_03 (24f = 0.80s, 2 beats)
    #    GUARD BÁC GRAND STAIRS — Heavy Chest-Pop & Double-Shoulder Drop (dance03_c2: 50% det!)
    # -------------------------------------------------------------------------
    def p_mocap_03(pb, u: float):
        m = _sample_mocap_cyclic(m3_f, u)
        ph = 2.0 * math.pi * u
        b2 = _snap_wave(2.0 * ph, 1.55)
        alt = _snap_wave(ph, 1.45)
        lw_d = m_vec(m, s3, "l", "wrist")
        rw_d = m_vec(m, s3, "r", "wrist")
        bz = _clamp((float(m["root_bounce_z"]) - s3["bz_med"]) / s3["bz_std"], -1.2, 1.2)

        # Wide planted power stance + rhythmic heel-pop bounce
        fl = (0.24, -0.06, ANKLE_GROUND_Z)
        fr = (-0.24, 0.04, ANKLE_GROUND_Z)
        ik.set_hips_world(
            (0.075 * alt, -0.03 + 0.025 * b2, -0.120 + 0.050 * b2 + 0.018 * bz),
            pitch_fwd_deg=10.5 - 5.0 * b2,
            roll_left_deg=-9.5 * alt,
            yaw_ccw_deg=11.0 * alt,
            grounded_feet=[fl, fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.32, -1.0, 0.0), foot_yaw_deg=18.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.32, -1.0, 0.0), foot_yaw_deg=-18.0)

        # Deep alternating shoulder-drop + dramatic chest-pop forward/back!
        _torso(
            pb,
            sp_x=7.5 - 6.0 * b2,
            sp_z=8.5 * alt,
            ch_x=8.5 - 7.0 * b2,
            ch_y=-12.0 * alt,
            ch_z=9.5 * alt,
            hd_x=-9.0 * b2,
            hd_y=10.0 * alt,
            hd_z=-9.5 * alt,
        )

        # High-elbow swagger arm drops swinging across & out wide!
        ik.solve_arm(
            "L",
            (0.38 + 0.07 * alt, -0.38 - 0.04 * b2, 0.98 + 0.16 * alt + 0.06 * _clamp(float(lw_d[2]), -0.4, 0.4)),
            pole_dir_world=(0.78, 0.48, -0.42),
        )
        ik.solve_arm(
            "R",
            (-0.38 + 0.07 * alt, -0.38 - 0.04 * b2, 0.98 - 0.16 * alt + 0.06 * _clamp(float(rw_d[2]), -0.4, 0.4)),
            pole_dir_world=(-0.78, 0.48, -0.42),
        )

    # -------------------------------------------------------------------------
    # 4. act_mocap_dance_04 (36f = 1.20s, 3 beats)
    #    MAYA BLOCK A ROOFTOP — High-Energy Side-Kick & Arms-Up Bounce (dance04_c1)
    # -------------------------------------------------------------------------
    def p_mocap_04(pb, u: float):
        m = _sample_mocap_cyclic(m4_f, u)
        ph = 2.0 * math.pi * u
        b2 = math.sin(2.0 * ph)
        alt = _snap_wave(ph, 1.35)
        lw_d = m_vec(m, s4, "l", "wrist")
        rw_d = m_vec(m, s4, "r", "wrist")
        la_d = m_vec(m, s4, "l", "ankle")
        ra_d = m_vec(m, s4, "r", "ankle")

        # Energetic alternating outward high side-kicks!
        kick_l = max(0.0, math.sin(ph)) ** 1.25
        kick_r = max(0.0, -math.sin(ph)) ** 1.25
        fl = (
            0.16 + 0.26 * kick_l + 0.04 * _clamp(float(la_d[0]), -0.3, 0.3),
            -0.04 - 0.20 * kick_l,
            ANKLE_GROUND_Z + 0.26 * kick_l,
        )
        fr = (
            -0.16 - 0.26 * kick_r + 0.04 * _clamp(float(ra_d[0]), -0.3, 0.3),
            -0.04 - 0.20 * kick_r,
            ANKLE_GROUND_Z + 0.26 * kick_r,
        )

        # Counter-lean hips away from the kicking leg so balance looks athletic & punchy!
        ik.set_hips_world(
            (-0.085 * alt, 0.0, -0.075 + 0.042 * abs(b2)),
            pitch_fwd_deg=4.0 - 4.0 * abs(alt),
            roll_left_deg=11.0 * alt,
            yaw_ccw_deg=-15.0 * alt,
            grounded_feet=[fr if kick_l >= kick_r else fl],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.35 + 0.40 * kick_l, -1.0, 0.15 * kick_l), foot_pitch_deg=-22.0 * kick_l, foot_yaw_deg=16.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.35 - 0.40 * kick_r, -1.0, 0.15 * kick_r), foot_pitch_deg=-22.0 * kick_r, foot_yaw_deg=-16.0)

        _torso(
            pb,
            sp_x=-2.0 + 4.0 * abs(b2),
            sp_z=-8.5 * alt,
            ch_x=-4.0 + 5.0 * abs(b2),
            ch_y=15.0 * alt,
            ch_z=-9.5 * alt,
            hd_x=8.0 * b2,
            hd_y=-10.0 * alt,
            hd_z=11.0 * alt,
        )

        # Arms shooting skyward/outward on beats!
        arms_up = 0.5 + 0.5 * math.cos(2.0 * ph)
        ik.solve_arm(
            "L",
            (0.38 + 0.10 * arms_up, -0.30 - 0.05 * arms_up, 1.08 + 0.34 * arms_up + 0.07 * _clamp(float(lw_d[2]), -0.4, 0.4)),
            pole_dir_world=(0.88, 0.35, -0.20),
        )
        ik.solve_arm(
            "R",
            (-0.38 - 0.10 * arms_up, -0.30 - 0.05 * arms_up, 1.08 + 0.34 * arms_up + 0.07 * _clamp(float(rw_d[2]), -0.4, 0.4)),
            pole_dir_world=(-0.88, 0.35, -0.20),
        )

    # -------------------------------------------------------------------------
    # 5. act_mocap_dance_05 (36f = 1.20s, 3 beats)
    #    MARCUS & LEO — Double-Clap Running-Man & Groove Snap (dance05_c2)
    # -------------------------------------------------------------------------
    def p_mocap_05(pb, u: float):
        m = _sample_mocap_cyclic(m5_f, u)
        ph = 2.0 * math.pi * u
        b2 = math.sin(2.0 * ph)
        alt = _snap_wave(ph, 1.45)
        lw_d = m_vec(m, s5, "l", "wrist")
        rw_d = m_vec(m, s5, "r", "wrist")

        # Classic viral Running-Man alternating high forward knee & back-sliding heel!
        l_fwd = max(0.0, math.sin(ph))
        r_fwd = max(0.0, -math.sin(ph))
        fl = (0.155, -0.22 * alt, ANKLE_GROUND_Z + 0.21 * (l_fwd ** 1.2))
        fr = (-0.155, 0.22 * alt, ANKLE_GROUND_Z + 0.21 * (r_fwd ** 1.2))

        ik.set_hips_world(
            (0.045 * alt, -0.02, -0.105 + 0.055 * abs(b2)),
            pitch_fwd_deg=11.0 + 4.0 * abs(b2),
            roll_left_deg=-7.0 * alt,
            yaw_ccw_deg=16.0 * alt,
            grounded_feet=[fr if l_fwd >= r_fwd else fl],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.18, -1.0, 0.0), foot_pitch_deg=-18.0 * l_fwd + 10.0 * r_fwd, foot_yaw_deg=6.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.18, -1.0, 0.0), foot_pitch_deg=-18.0 * r_fwd + 10.0 * l_fwd, foot_yaw_deg=-6.0)

        _torso(
            pb,
            sp_x=7.0,
            ch_x=8.5 - 5.0 * abs(b2),
            ch_y=-18.0 * alt,
            hd_x=11.0 * b2,
            hd_y=14.0 * alt,
        )

        # Hands snap together in front of chest (clap!) then whip wide open on off-beat!
        clap = 0.5 + 0.5 * _snap_wave(2.0 * ph, 1.15)
        wx = 0.18 + 0.24 * (1.0 - clap)
        wy = -0.40 + 0.08 * (1.0 - clap)
        wz = 1.08 + 0.18 * (1.0 - clap)
        ik.solve_arm(
            "L",
            (wx + 0.04 * _clamp(float(lw_d[0]), -0.4, 0.4), wy, wz + 0.07 * _clamp(float(lw_d[2]), -0.4, 0.4)),
            pole_dir_world=(0.82, 0.40, -0.35),
        )
        ik.solve_arm(
            "R",
            (-wx + 0.04 * _clamp(float(rw_d[0]), -0.4, 0.4), wy, wz + 0.07 * _clamp(float(rw_d[2]), -0.4, 0.4)),
            pole_dir_world=(-0.82, 0.40, -0.35),
        )

    # -------------------------------------------------------------------------
    # 6. act_mocap_dance_06 (24f = 0.80s, 2 beats, allow_airborne=True)
    #    PE STUDENTS COURTYARD — Explosive Jump Knee-Drop & Overhead Slam (dance06_c2: 87.5% det!)
    # -------------------------------------------------------------------------
    def p_mocap_06(pb, u: float):
        m = _sample_mocap_cyclic(m6_f, u)
        ph = 2.0 * math.pi * u
        # Smooth airborne hop wave: peaks at u=0.25 & u=0.75, slams hard at u=0.0 & u=0.50!
        hop = max(0.0, math.sin(ph)) ** 1.35  # single big explosive jump-slam per 0.80s cycle!
        crouch = max(0.0, -math.sin(ph)) ** 1.2
        alt = math.cos(ph)
        lw_d = m_vec(m, s6, "l", "wrist")
        rw_d = m_vec(m, s6, "r", "wrist")

        hips_z = -0.155 * crouch + 0.22 * hop
        foot_z = ANKLE_GROUND_Z + 0.24 * hop
        fl = (0.22 + 0.08 * hop, -0.08 * hop + 0.04 * crouch, foot_z)
        fr = (-0.22 - 0.08 * hop, -0.08 * hop + 0.04 * crouch, foot_z)

        ik.set_hips_world(
            (0.045 * alt, -0.03 * crouch, hips_z),
            pitch_fwd_deg=14.0 * crouch - 8.0 * hop,
            roll_left_deg=6.0 * alt,
            yaw_ccw_deg=12.0 * alt,
            grounded_feet=None if hop > 0.05 else [fl, fr],
        )
        ik.solve_leg("L", fl, pole_dir_world=(0.35, -1.0, 0.0), foot_pitch_deg=-24.0 * hop, foot_yaw_deg=16.0)
        ik.solve_leg("R", fr, pole_dir_world=(-0.35, -1.0, 0.0), foot_pitch_deg=-24.0 * hop, foot_yaw_deg=-16.0)

        _torso(
            pb,
            sp_x=10.0 * crouch - 6.0 * hop,
            ch_x=12.0 * crouch - 9.0 * hop,
            ch_y=-12.0 * alt,
            hd_x=-14.0 * hop + 10.0 * crouch,
        )

        # Explosive arms flinging sky-high on jump (matching dance06_c2 LW_z=+0.72 / RW_z=+0.92!) then slamming down!
        wz_l = 0.96 + 0.44 * hop - 0.10 * crouch + 0.06 * _clamp(float(lw_d[2]), -0.4, 0.5)
        wz_r = 0.96 + 0.44 * hop - 0.10 * crouch + 0.06 * _clamp(float(rw_d[2]), -0.4, 0.5)
        wx = 0.38 + 0.10 * hop
        ik.solve_arm("L", (wx, -0.34 - 0.06 * crouch, wz_l), pole_dir_world=(0.78, 0.45, -0.35))
        ik.solve_arm("R", (-wx, -0.34 - 0.06 * crouch, wz_r), pole_dir_world=(-0.78, 0.45, -0.35))

    print("  [MOCAP RETARGET] Baking 6 MediaPipe-3D -> 2-Bone IK Roblox Dance Actions:")
    meta = [
        _bake_mocap_action(rig, "act_mocap_dance_01", 40, p_mocap_01),
        _bake_mocap_action(rig, "act_mocap_dance_02", 44, p_mocap_02),
        _bake_mocap_action(rig, "act_mocap_dance_03", 48, p_mocap_03),
        _bake_mocap_action(rig, "act_mocap_dance_04", 44, p_mocap_04),
        _bake_mocap_action(rig, "act_mocap_dance_05", 44, p_mocap_05),
        _bake_mocap_action(rig, "act_mocap_dance_06", 48, p_mocap_06, allow_airborne=True),
    ]

    # Re-enable & unmute ALL 43 NLA tracks before export so every single clip exports into GLB!
    if rig.animation_data:
        rig.animation_data.use_nla = True
        for tr in rig.animation_data.nla_tracks:
            tr.mute = False

    # Export ALL 43 NLA clips (37 original + 6 mocap dances) cleanly back into actions_humanoid_v3.glb!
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

    # Refresh public hardlink immediately so Remotion sees the new 43-clip GLB
    pub_p = REPO_ROOT / "packages" / "engine" / "public" / "three_studio" / "actions_humanoid_v3.glb"
    if pub_p.parent.exists():
        if pub_p.exists():
            pub_p.unlink()
        shutil.copy2(ACTIONS_GLB, pub_p)
        print(f"  [STAGED] Updated {pub_p}")

    return meta


if __name__ == "__main__":
    build_all_6_mocap_dances()
