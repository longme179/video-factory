"""
Cinematography & 180-Degree Shot/Reverse-Shot Directing Engine for HCMUE Campus Studio V2.

Implements Section 1 of `docs/MOTION_CAMERA_VFX_BIBLE.md` & `docs/MOTION_PATTERNS.json`:
  - Partner-first dialogue staging along a true 180° axis (characters face each other with a
    subtle 15° open shoulder cheat — NEVER double-staring at the camera!).
  - Mathematically invariant 180° camera-side normal so calling `shot_ots(A, B, cam_side=+1)`
    followed by `shot_ots(B, A, cam_side=+1)` NEVER crosses the 180° line!
  - Real Blender Thin-Lens DOF (`use_dof = True`) focused millimeter-exact on the active speaker's
    face (`focus_pt`) with continuous gentle dolly life (`0.15–0.30 m/s` via `u in [0, 1]`).
"""

from __future__ import annotations

import math
from typing import Any

import bpy
from mathutils import Vector

DEFAULT_EYE_HEIGHT_M = 1.42  # Eye level above floor_z for 1.64m stylized anime cast
PORTRAIT_SENSOR_H_MM = 36.0  # Blender AUTO sensor_fit uses 36mm on longest edge (height in 9:16)
PORTRAIT_SENSOR_W_MM = 20.25  # 36 * (9 / 16)

ShotSpec = tuple[
    tuple[float, float, float],  # cam_loc
    tuple[float, float, float],  # cam_target
    float,                       # lens_mm
    float,                       # fstop
    tuple[float, float, float],  # focus_pt
]


def _clamp01(u: float) -> float:
    return max(0.0, min(1.0, float(u)))


def _face_toward_deg(src_xy: tuple[float, float], dst_xy: tuple[float, float]) -> float:
    """
    Return Blender Z-rotation (degrees) so a character whose local front is `-Y`
    faces directly from `src_xy` toward `dst_xy`.
    """
    dx = dst_xy[0] - src_xy[0]
    dy = dst_xy[1] - src_xy[1]
    return math.degrees(math.atan2(dx, -dy))


def _canonical_side_normal(
    pos_a: tuple[float, float, float],
    pos_b: tuple[float, float, float],
    cam_side: int = 1,
) -> Vector:
    """
    Return an order-invariant unit normal perpendicular to the A–B dialogue line in XY.
    Swapping `(pos_a, pos_b)` produces the EXACT SAME normal so `cam_side=+1` always keeps
    Shot and Reverse-Shot strictly on the same side of the 180° line!
    """
    dx = pos_b[0] - pos_a[0]
    dy = pos_b[1] - pos_a[1]
    # Canonicalize direction to the (+X, or X==0 & +Y) half-plane
    if dx < -1e-6 or (abs(dx) <= 1e-6 and dy < 0.0):
        dx, dy = -dx, -dy
    axis = Vector((dx, dy, 0.0))
    if axis.length < 1e-6:
        axis = Vector((1.0, 0.0, 0.0))
    else:
        axis.normalize()
    sign = 1.0 if cam_side >= 0 else -1.0
    return Vector((-axis.y * sign, axis.x * sign, 0.0))


def _to_eye(pos: tuple[float, float, float], eye_height: float = DEFAULT_EYE_HEIGHT_M) -> Vector:
    return Vector((float(pos[0]), float(pos[1]), float(pos[2]) + eye_height))


def _v3(v: Vector) -> tuple[float, float, float]:
    return (round(float(v.x), 4), round(float(v.y), 4), round(float(v.z), 4))


def compute_dialogue_staging(
    center_xy: tuple[float, float],
    floor_z: float,
    axis_deg: float = 0.0,
    spacing_m: float = 1.55,
    cam_side: int = 1,
    open_cheat_deg: float = 15.0,
) -> dict[str, Any]:
    """
    Stage two characters face-to-face along the 180° dialogue axis with a natural slight
    `open_cheat_deg` (15°) shoulder opening toward the camera side so OTS & Close-Ups read
    cleanly without either character ever staring dead-on at the camera.

    Returns world locations, Z facing rotations, eye positions, and axis metadata for both actors.
    """
    rad = math.radians(axis_deg)
    axis = Vector((math.cos(rad), math.sin(rad), 0.0)).normalized()
    cx, cy = float(center_xy[0]), float(center_xy[1])
    half = spacing_m * 0.5

    loc_a = (cx - axis.x * half, cy - axis.y * half, float(floor_z))
    loc_b = (cx + axis.x * half, cy + axis.y * half, float(floor_z))

    side_n = _canonical_side_normal(loc_a, loc_b, cam_side=cam_side)

    # Pure face-to-face angles, then open shoulders slightly toward camera side (+-15 deg)
    base_a = _face_toward_deg((loc_a[0], loc_a[1]), (loc_b[0], loc_b[1]))
    base_b = _face_toward_deg((loc_b[0], loc_b[1]), (loc_a[0], loc_a[1]))

    def _cheat_toward(loc_xy: tuple[float, float], base_deg: float, partner_xy: tuple[float, float]) -> float:
        to_partner = Vector((partner_xy[0] - loc_xy[0], partner_xy[1] - loc_xy[1], 0.0)).normalized()
        # Positive Z rotation turns vector counter-clockwise: check sign of cross(to_partner, side_n).z
        cross_z = to_partner.x * side_n.y - to_partner.y * side_n.x
        turn_sign = 1.0 if cross_z >= 0.0 else -1.0
        return round(base_deg + turn_sign * open_cheat_deg, 2)

    rot_a = _cheat_toward((loc_a[0], loc_a[1]), base_a, (loc_b[0], loc_b[1]))
    rot_b = _cheat_toward((loc_b[0], loc_b[1]), base_b, (loc_a[0], loc_a[1]))

    return {
        "actor_a": {
            "loc": tuple(round(v, 4) for v in loc_a),
            "rot_z_deg": rot_a,
            "eye_pos": _v3(_to_eye(loc_a)),
        },
        "actor_b": {
            "loc": tuple(round(v, 4) for v in loc_b),
            "rot_z_deg": rot_b,
            "eye_pos": _v3(_to_eye(loc_b)),
        },
        "center": (round(cx, 4), round(cy, 4), round(float(floor_z), 4)),
        "axis_deg": float(axis_deg),
        "spacing_m": float(spacing_m),
        "cam_side": 1 if cam_side >= 0 else -1,
        "cam_side_normal_xy": (round(side_n.x, 4), round(side_n.y, 4)),
    }


def aim_camera_at(
    cam: bpy.types.Object,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    lens_mm: float,
    fstop: float | None = 2.4,
    focus_pt: tuple[float, float, float] | None = None,
    roll_deg: float = 0.0,
) -> bpy.types.Object:
    """
    Position and aim a Blender camera with REAL Thin-Lens Depth of Field (`use_dof = True`)
    focused millimeter-exact on `focus_pt` (typically the active speaker's face).
    """
    cam_pos = Vector(loc)
    tgt_pos = Vector(target)
    cam.location = cam_pos

    direction = tgt_pos - cam_pos
    if direction.length < 1e-6:
        direction = Vector((0.0, 1.0, 0.0))
    rot_euler = direction.to_track_quat("-Z", "Y").to_euler()
    if abs(roll_deg) > 1e-4:
        rot_euler.rotate_axis("Z", math.radians(roll_deg))
    cam.rotation_euler = rot_euler
    cam.data.lens = float(lens_mm)

    if fstop is not None and fstop > 0.0:
        f_pt = Vector(focus_pt) if focus_pt is not None else tgt_pos
        cam.data.dof.use_dof = True
        cam.data.dof.focus_distance = max(0.15, float((f_pt - cam_pos).length))
        cam.data.dof.aperture_fstop = float(fstop)
        if hasattr(cam.data.dof, "aperture_blades"):
            cam.data.dof.aperture_blades = 7
    else:
        cam.data.dof.use_dof = False

    return cam


def apply_shot(
    cam: bpy.types.Object,
    shot: ShotSpec,
    roll_deg: float = 0.0,
) -> bpy.types.Object:
    """Convenience helper to apply any `(cam_loc, cam_target, lens_mm, fstop, focus_pt)` shot tuple."""
    cam_loc, cam_target, lens_mm, fstop, focus_pt = shot
    return aim_camera_at(
        cam,
        loc=cam_loc,
        target=cam_target,
        lens_mm=lens_mm,
        fstop=fstop,
        focus_pt=focus_pt,
        roll_deg=roll_deg,
    )


def shot_ots(
    speaker_pos: tuple[float, float, float],
    listener_pos: tuple[float, float, float],
    cam_side: int = 1,
    lens_mm: float = 52.0,
    fstop: float = 2.4,
    u: float = 0.0,
    eye_height: float = DEFAULT_EYE_HEIGHT_M,
) -> ShotSpec:
    """
    True Over-The-Shoulder (OTS) shot obeying the 180° line.
    Places the camera just behind/beside `listener`'s shoulder on `cam_side`, looking cleanly
    at `speaker`'s face with gentle forward dolly push (`0.24m` across `u in [0, 1]`).
    """
    u_c = _clamp01(u)
    spk_eye = _to_eye(speaker_pos, eye_height)
    lst_eye = _to_eye(listener_pos, eye_height)

    line_xy = Vector((spk_eye.x - lst_eye.x, spk_eye.y - lst_eye.y, 0.0))
    if line_xy.length < 1e-4:
        line_xy = Vector((1.0, 0.0, 0.0))
    to_spk = line_xy.normalized()
    side_n = _canonical_side_normal(speaker_pos, listener_pos, cam_side=cam_side)

    # Behind listener by 1.05m + offset onto cam_side by 0.56m so listener shoulder frames foreground edge
    base_loc = lst_eye - to_spk * 1.05 + side_n * 0.56 + Vector((0.0, 0.0, 0.04))
    # Subtle rule-of-thirds lead room toward listener side
    cam_target = spk_eye - to_spk * 0.08 + Vector((0.0, 0.0, -0.05))
    view_dir = (cam_target - base_loc).normalized()

    # Gentle cinematic push-in (~0.24m total across shot)
    cam_loc = base_loc + view_dir * (0.24 * u_c)
    return (_v3(cam_loc), _v3(cam_target), float(lens_mm), float(fstop), _v3(spk_eye))


def shot_closeup(
    subject_pos: tuple[float, float, float],
    partner_pos: tuple[float, float, float],
    cam_side: int = 1,
    lens_mm: float = 70.0,
    fstop: float = 2.2,
    u: float = 0.0,
    eye_height: float = DEFAULT_EYE_HEIGHT_M,
) -> ShotSpec:
    """
    Tight expressive Close-Up (`70mm`, `f/2.2`) on `subject`'s 3/4 face looking across frame
    toward `partner`, staying strictly on `cam_side` of the 180° line.
    """
    u_c = _clamp01(u)
    sub_eye = _to_eye(subject_pos, eye_height)
    prt_eye = _to_eye(partner_pos, eye_height)

    to_partner = Vector((prt_eye.x - sub_eye.x, prt_eye.y - sub_eye.y, 0.0))
    if to_partner.length < 1e-4:
        to_partner = Vector((1.0, 0.0, 0.0))
    to_partner.normalize()
    side_n = _canonical_side_normal(subject_pos, partner_pos, cam_side=cam_side)

    # 32 deg off the subject->partner line onto cam_side: crisp 3/4 portrait without blocking partner
    angle_rad = math.radians(32.0)
    cam_dir = (to_partner * math.cos(angle_rad) + side_n * math.sin(angle_rad)).normalized()
    dist = 1.92 - 0.20 * u_c  # Gentle 0.20m dolly push-in

    cam_loc = sub_eye + cam_dir * dist + Vector((0.0, 0.0, -0.02))
    # Slight nose-room offset toward partner direction
    cam_target = sub_eye + to_partner * 0.06 + Vector((0.0, 0.0, -0.06))
    return (_v3(cam_loc), _v3(cam_target), float(lens_mm), float(fstop), _v3(sub_eye))


def shot_profile_90(
    pos_a: tuple[float, float, float],
    pos_b: tuple[float, float, float],
    cam_side: int = 1,
    lens_mm: float = 45.0,
    fstop: float = 2.8,
    u: float = 0.0,
    eye_height: float = DEFAULT_EYE_HEIGHT_M,
) -> ShotSpec:
    """
    `mref02`-style 90° side-profile confrontation two-shot framing both actors cleanly
    face-to-face with automatic distance scaling for 9:16 portrait width.
    """
    u_c = _clamp01(u)
    a_eye = _to_eye(pos_a, eye_height)
    b_eye = _to_eye(pos_b, eye_height)
    mid = (a_eye + b_eye) * 0.5
    spacing = (a_eye - b_eye).xy.length
    side_n = _canonical_side_normal(pos_a, pos_b, cam_side=cam_side)

    # Fit both bodies + margin comfortably inside 9:16 portrait horizontal FOV
    needed_w = max(2.25, spacing + 0.95)
    base_dist = (needed_w * lens_mm) / PORTRAIT_SENSOR_W_MM
    dist = base_dist - 0.28 * u_c  # Gentle 0.28m push-in

    cam_loc = mid + side_n * dist + Vector((0.0, 0.0, -0.10))
    cam_target = mid + Vector((0.0, 0.0, -0.22))  # Mid-chest/head framing showing full gestures
    return (_v3(cam_loc), _v3(cam_target), float(lens_mm), float(fstop), _v3(mid))


def shot_establishing_wide(
    pos_a: tuple[float, float, float],
    pos_b: tuple[float, float, float],
    cam_side: int = 1,
    lens_mm: float = 28.0,
    fstop: float = 4.0,
    u: float = 0.0,
    eye_height: float = DEFAULT_EYE_HEIGHT_M,
) -> ShotSpec:
    """
    Brief `1.0–2.0s` spatial establishing wide (`28mm`, `f/4.0`) showing both actors and
    campus architectural context with a subtle forward-lateral drift.
    """
    u_c = _clamp01(u)
    a_eye = _to_eye(pos_a, eye_height)
    b_eye = _to_eye(pos_b, eye_height)
    mid = (a_eye + b_eye) * 0.5
    spacing = (a_eye - b_eye).xy.length

    axis = Vector((b_eye.x - a_eye.x, b_eye.y - a_eye.y, 0.0))
    if axis.length < 1e-4:
        axis = Vector((1.0, 0.0, 0.0))
    else:
        axis.normalize()
    side_n = _canonical_side_normal(pos_a, pos_b, cam_side=cam_side)

    # Slight 22 deg diagonal angle for architectural depth + elevated camera
    diag = (side_n * math.cos(math.radians(22.0)) - axis * math.sin(math.radians(22.0))).normalized()
    needed_w = max(3.60, spacing + 2.30)
    base_dist = (needed_w * lens_mm) / PORTRAIT_SENSOR_W_MM

    cam_loc = mid + diag * (base_dist - 0.35 * u_c) + axis * (0.22 * u_c) + Vector((0.0, 0.0, 0.45))
    cam_target = mid + Vector((0.0, 0.0, -0.15))
    return (_v3(cam_loc), _v3(cam_target), float(lens_mm), float(fstop), _v3(mid))


def shot_prop_insert(
    prop_pos: tuple[float, float, float],
    approach_dir_xy: tuple[float, float],
    dist_m: float = 1.05,
    lens_mm: float = 75.0,
    fstop: float = 2.0,
    u: float = 0.0,
) -> ShotSpec:
    """
    `mref05`-style `0.6–1.5s` macro visual-proof insert (`75mm`, `f/2.0`) approaching `prop_pos`
    along `approach_dir_xy` with crisp shallow DOF and subtle `0.14m` push-in.
    """
    u_c = _clamp01(u)
    tgt = Vector(prop_pos)
    appr = Vector((float(approach_dir_xy[0]), float(approach_dir_xy[1]), 0.0))
    if appr.length < 1e-6:
        appr = Vector((0.0, -1.0, 0.0))
    else:
        appr.normalize()

    d_cur = max(0.35, float(dist_m) - 0.14 * u_c)
    cam_loc = tgt + appr * d_cur + Vector((0.0, 0.0, 0.14))
    return (_v3(cam_loc), _v3(tgt), float(lens_mm), float(fstop), _v3(tgt))
