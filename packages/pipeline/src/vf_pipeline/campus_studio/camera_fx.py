"""
Snappy Camera FX & Procedural Dynamics Layer for HCMUE Campus Studio V2 (`camera_fx.py`).

Layers cleanly on top of `directing.py` Shot/Reverse-Shot camera keyframes (zero dead static cameras!):
  - `apply_whip_pan`            — Ultra-fast 3-5 frame directional whip-pan transition (`mref02`/`mref03`)
  - `apply_punch_zoom`          — 2-frame snappy lens punch-in + elastic settle on shocking reveals!
  - `apply_impact_shake`        — Exponentially damped high-frequency camera trauma shake on slaps/stomps/booms!
  - `apply_handheld_micro_drift`— Organic breathing/handheld sway (`±0.35°`) so held shots feel alive!
"""

from __future__ import annotations

import math
import random
import bpy
from mathutils import Vector


def apply_whip_pan(
    cam: bpy.types.Object,
    start_frame: int,
    *,
    duration_frames: int = 4,
    angle_deg: float = 42.0,
    direction: int = 1,
) -> None:
    """Keyframe an explosive ease-in whip-pan blur swing right into a cut boundary."""
    base_rot = cam.rotation_euler.copy()
    cam.keyframe_insert("rotation_euler", frame=start_frame)
    for i in range(1, duration_frames + 1):
        u = i / float(duration_frames)
        # Accelerating cubic whip curve!
        swing = math.radians(angle_deg * direction * (u ** 2.6))
        cam.rotation_euler = (base_rot.x, base_rot.y, base_rot.z + swing)
        cam.keyframe_insert("rotation_euler", frame=start_frame + i)
    cam.rotation_euler = base_rot


def apply_punch_zoom(
    cam: bpy.types.Object,
    base_lens_mm: float,
    punch_lens_mm: float,
    hit_frame: int,
    *,
    in_frames: int = 2,
    overshoot_ratio: float = 1.08,
    settle_frames: int = 5,
) -> None:
    """2-frame snappy focal-length punch-in with subtle overshoot settle right on a comedic/shocking beat!"""
    cd = cam.data
    cd.lens = float(base_lens_mm)
    cd.keyframe_insert("lens", frame=hit_frame - in_frames)

    peak = base_lens_mm + (punch_lens_mm - base_lens_mm) * overshoot_ratio
    cd.lens = float(peak)
    cd.keyframe_insert("lens", frame=hit_frame)

    cd.lens = float(punch_lens_mm)
    cd.keyframe_insert("lens", frame=hit_frame + settle_frames)


def apply_impact_shake(
    cam: bpy.types.Object,
    hit_frame: int,
    *,
    duration_frames: int = 8,
    amplitude_m: float = 0.055,
    roll_deg: float = 2.8,
    seed: int = 7,
) -> None:
    """Exponentially decaying high-frequency impact trauma shake synced 0ms to slaps, slams, or swaps!"""
    rng = random.Random(seed)
    base_loc = cam.location.copy()
    base_rot = cam.rotation_euler.copy()

    cam.keyframe_insert("location", frame=hit_frame - 1)
    cam.keyframe_insert("rotation_euler", frame=hit_frame - 1)

    for i in range(duration_frames + 1):
        decay = math.exp(-i * 0.42) * (1.0 - i / float(duration_frames + 1))
        dx = rng.uniform(-1.0, 1.0) * amplitude_m * decay
        dy = rng.uniform(-0.5, 0.5) * amplitude_m * decay
        dz = rng.uniform(-1.0, 1.0) * amplitude_m * decay
        roll = math.radians(rng.uniform(-1.0, 1.0) * roll_deg * decay)
        cam.location = base_loc + Vector((dx, dy, dz))
        cam.rotation_euler = (base_rot.x, base_rot.y + roll, base_rot.z)
        cam.keyframe_insert("location", frame=hit_frame + i)
        cam.keyframe_insert("rotation_euler", frame=hit_frame + i)

    cam.location = base_loc
    cam.rotation_euler = base_rot
    cam.keyframe_insert("location", frame=hit_frame + duration_frames + 1)
    cam.keyframe_insert("rotation_euler", frame=hit_frame + duration_frames + 1)


def apply_handheld_micro_drift(
    cam: bpy.types.Object,
    start_frame: int,
    end_frame: int,
    *,
    amp_deg: float = 0.35,
    step_frames: int = 4,
    seed: int = 19,
) -> None:
    """Layer subtle organic camera-operator breathing onto any held shot (eliminates lifeless static tripods!)."""
    base_rot = cam.rotation_euler.copy()
    for f in range(start_frame, end_frame + 1, step_frames):
        t = (f - start_frame) / 24.0
        rx = math.radians(amp_deg * 0.7 * math.sin(t * 1.9 + seed))
        ry = math.radians(amp_deg * 0.4 * math.cos(t * 1.3 + seed * 0.5))
        rz = math.radians(amp_deg * 0.9 * math.sin(t * 1.1 + seed * 1.7))
        cam.rotation_euler = (base_rot.x + rx, base_rot.y + ry, base_rot.z + rz)
        cam.keyframe_insert("rotation_euler", frame=f)
    cam.rotation_euler = base_rot
