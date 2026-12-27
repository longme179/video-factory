from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
from pedalboard import HighpassFilter, LowpassFilter, Pedalboard, PeakFilter, Reverb
from scipy.signal import butter, sosfilt

from . import LabSpec, SR, master_lab_audio
from .dsp_kit import (
    add_breaker_thunk,
    add_milestone_shimmer_hit,
    add_shutter_slam,
    add_tape_brake_drop,
    apply_distant_valley_space,
    smoothstep,
    synth_cinematic_sub_drone,
    synth_continuous_turbine_osc,
)

# 1950 Yamaha Music Siren — 8 rotors on a single 29.366 turns/s shaft (Just Intonation D minor)
ORGAN_SHAFT_RPS = 29.3665  # 10 * 29.3665 = 293.665 Hz (D4)

ORGAN_ROTORS = [
    {"id": 0, "holes": 10, "note": "D4",  "color": "#E8A849", "pan": -0.42},
    {"id": 1, "holes": 12, "note": "F4",  "color": "#E2534B", "pan": -0.18},
    {"id": 2, "holes": 15, "note": "A4",  "color": "#F0D17B", "pan":  0.14},
    {"id": 3, "holes": 16, "note": "Bb4", "color": "#D46E9A", "pan":  0.40},
    {"id": 4, "holes": 18, "note": "C5",  "color": "#5CC08C", "pan": -0.35},
    {"id": 5, "holes": 20, "note": "D5",  "color": "#4EB8DD", "pan": -0.10},
    {"id": 6, "holes": 24, "note": "F5",  "color": "#8E7CEB", "pan":  0.18},
    {"id": 7, "holes": 30, "note": "A5",  "color": "#E5EDF5", "pan":  0.38},
]


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    return smoothstep(edge0, edge1, x)


def _compose_organ_score(start_sec: float = 32.0, end_sec: float = 62.0) -> list[dict[str, Any]]:
    """
    Original D-minor cinematic Siren Organ composition (120 BPM, 15 bars = 30.0s).
    Rotors: 0=D4, 1=F4, 2=A4, 3=Bb4, 4=C5, 5=D5, 6=F5, 7=A5.
    Builds from the 10:12:15 minor chord -> hypnotic arpeggio -> soaring minor melody -> cathedral organ climax!
    """
    beat = 0.5  # 120 BPM (1 bar = 2.0s)
    notes: list[dict[str, Any]] = []

    def add(b_start: float, b_dur: float, rotor_idx: int, vel: float = 0.85) -> None:
        t0 = start_sec + b_start * beat
        t1 = min(end_sec, start_sec + (b_start + b_dur) * beat)
        if t1 > t0 + 0.02:
            notes.append({
                "startSec": round(t0, 4),
                "endSec": round(t1, 4),
                "rotorIdx": rotor_idx,
                "vel": round(vel, 3),
                "color": ORGAN_ROTORS[rotor_idx]["color"],
            })

    # === Bars 1–2 (beats 0..8, 32s–36s): Reveal 10:12:15 Minor Chord bloom ===
    add(0.0, 8.0, 0, 0.82)   # 10 (D4)
    add(1.5, 6.5, 1, 0.80)   # 12 (F4)
    add(3.0, 5.0, 2, 0.84)   # 15 (A4)
    add(4.5, 3.5, 5, 0.78)   # 20 (D5)
    add(6.0, 2.0, 6, 0.70)   # 24 (F5)

    # === Bars 3–6 (beats 8..24, 36s–44s): Hypnotic Interstellar-style spinning arpeggio ===
    # Chord progression: Dm -> Bb -> F(A4/C5/F5) -> C/A
    arp_bars = [
        # Bar 3: Dm (D4, A4, D5, F5)
        ([0, 2, 5, 6, 5, 2, 5, 7], [0, 1]),
        # Bar 4: Bbmaj7 (D4, F4, Bb4, D5, F5)
        ([3, 1, 5, 6, 5, 3, 5, 6], [1, 3]),
        # Bar 5: C6/Am (C5, A4, F4, A4, C5, D5, F5, A5)
        ([4, 2, 4, 6, 4, 2, 5, 4], [2, 4]),
        # Bar 6: Dm -> A tension
        ([0, 2, 5, 7, 6, 5, 2, 1], [0, 2]),
    ]
    for bar_i, (pattern, pads) in enumerate(arp_bars):
        b0 = 8.0 + bar_i * 4.0
        for p_idx in pads:
            add(b0, 3.9, p_idx, 0.52)
        for step_i, r_idx in enumerate(pattern):
            add(b0 + step_i * 0.5, 0.46, r_idx, 0.84 if step_i % 2 == 0 else 0.70)

    # === Bars 7–10 (beats 24..40, 44s–52s): Soaring Haunting Top Melody + Pulsing Organ ===
    # Melody voices on top (rotors 5, 6, 7 = D5, F5, A5 & 4 = C5, 3 = Bb4)
    melody_a = [
        # Bar 7 (Dm)
        (24.0, 1.5, 7, 0.96), (25.5, 0.5, 6, 0.88), (26.0, 1.5, 5, 0.92), (27.5, 0.5, 6, 0.86),
        # Bar 8 (Bb)
        (28.0, 2.0, 6, 0.96), (30.0, 1.0, 5, 0.90), (31.0, 1.0, 3, 0.88),
        # Bar 9 (C -> F)
        (32.0, 1.5, 4, 0.92), (33.5, 0.5, 5, 0.90), (34.0, 2.0, 6, 0.96),
        # Bar 10 (A -> Dm)
        (36.0, 1.5, 7, 0.98), (37.5, 0.5, 6, 0.90), (38.0, 2.0, 5, 0.94),
    ]
    for bs, bd, r_idx, vel in melody_a:
        add(bs, bd * 0.96, r_idx, vel)

    # Accompanying rhythmic chord pulses in Bars 7–10
    pulse_chords_a = [
        (24.0, [0, 1, 2]), (26.0, [0, 2, 5]),
        (28.0, [0, 1, 3]), (30.0, [1, 3, 5]),
        (32.0, [1, 2, 4]), (34.0, [1, 2, 4]),
        (36.0, [0, 2, 4]), (38.0, [0, 1, 2]),
    ]
    for bs, chord in pulse_chords_a:
        for r_idx in chord:
            add(bs, 1.85, r_idx, 0.62)

    # === Bars 11–14 (beats 40..56, 52s–60s): Full Cathedral Siren Organ Climax ===
    climax_chords = [
        # Bar 11: Massive Dm (D4, F4, A4, D5, A5)
        (40.0, 2.0, [0, 1, 2, 5, 7], 0.96),
        (42.0, 1.0, [0, 2, 5, 6], 0.90),
        (43.0, 1.0, [0, 2, 5, 7], 0.95),
        # Bar 12: Massive Bb (D4, F4, Bb4, D5, F5)
        (44.0, 2.0, [0, 1, 3, 5, 6], 0.98),
        (46.0, 1.0, [1, 3, 5, 7], 0.92),
        (47.0, 1.0, [1, 3, 5, 6], 0.90),
        # Bar 13: Dramatic C -> F swell (F4, A4, C5, F5, A5)
        (48.0, 2.0, [1, 2, 4, 6, 7], 0.98),
        (50.0, 1.0, [2, 4, 5, 6], 0.92),
        (51.0, 1.0, [1, 2, 4, 7], 0.96),
        # Bar 14: Epic soaring return Dm (D4, F4, A4, D5, F5, A5)
        (52.0, 2.0, [0, 1, 2, 5, 7], 1.00),
        (54.0, 1.0, [0, 2, 4, 6], 0.94),
        (55.0, 1.0, [0, 1, 2, 5, 6], 0.96),
    ]
    for bs, bd, chord, vel in climax_chords:
        for r_idx in chord:
            add(bs, bd * 0.94, r_idx, vel * (0.95 if r_idx >= 5 else 0.78))

    # Driving 8th-note upper pulse shimmer during climax
    shimmer = [5, 7, 6, 7, 5, 6, 5, 7, 6, 7, 5, 6, 7, 6, 5, 7]
    for i, r_idx in enumerate(shimmer):
        add(40.0 + i * 1.0, 0.45, r_idx, 0.72)

    # === Bar 15 (beats 56..60, 60s–62s): Final Grand D-Minor Hold ===
    for r_idx, vel in [(0, 0.92), (1, 0.88), (2, 0.92), (5, 0.96), (7, 0.90)]:
        add(56.0, 3.9, r_idx, vel)

    return notes


def build_siren_acoustics(spec: LabSpec, build_dir: Path) -> dict[str, Any]:
    """
    Single-Source-of-Truth Physics + DSP Engine for:
    'Why Do Sirens Sound So Scary?' (66.0s @ 60fps, 48kHz stereo).
    """
    duration = float(spec.durationSec)
    fps = int(spec.fps)
    n_frames = int(round(duration * fps))
    n_samples = int(round(duration * SR))
    t = np.arange(n_samples, dtype=np.float64) / SR
    rng = np.random.default_rng(179)

    # =========================================================================
    # 1. DEFINE CONTINUOUS FREQUENCY & AMPLITUDE CURVES FOR ALL 5 ACTS
    # =========================================================================
    # Primary rotor (10 holes) frequency trajectory across Acts 1, 2, 3, 5
    f10 = np.zeros(n_samples, dtype=np.float64)
    a10 = np.zeros(n_samples, dtype=np.float64)
    # Second rotor (12 holes) for Act 1 dual-tone hook & Act 3 minor third
    f12 = np.zeros(n_samples, dtype=np.float64)
    a12 = np.zeros(n_samples, dtype=np.float64)

    # --- Act 1 (0.0s – 6.0s): Exterior Night Tornado Siren Wail (Cinematic Hook) ---
    m1 = t < 6.0
    t1 = t[m1]
    # Swells dramatically out of the breaker thunk: 42 -> 587 Hz -> eerie dip 355 Hz -> 587 Hz
    f1_curve = np.interp(
        t1,
        [0.0, 0.45, 1.55, 2.85, 3.55, 4.45, 5.55, 6.0],
        [38.0, 88.0, 420.0, 587.3, 560.0, 355.0, 587.3, 587.3],
    )
    f10[m1] = f1_curve
    a10[m1] = _smoothstep(0.22, 0.95, t1) * (1.0 - _smoothstep(5.70, 5.98, t1)) * 0.62
    f12[m1] = f1_curve * 1.2  # 12/10 = 6/5 dual-tone horn
    a12[m1] = _smoothstep(1.45, 2.35, t1) * (1.0 - _smoothstep(5.70, 5.98, t1)) * 0.48

    # --- Act 2 (6.0s – 23.0s): Slow-Mo Single 10-Hole Rotor Acceleration ---
    # Cinematic dynamic contrast: quiet suspenseful turbine puffs (0.46) rising to powerful 587 Hz (0.76)!
    m2 = (t >= 6.0) & (t < 23.0)
    t2 = t[m2]
    f2_knots_t = [6.0, 7.6, 9.6, 11.6, 13.8, 15.6, 17.6, 19.8, 20.3, 23.0]
    f2_knots_v = [1.2, 2.4, 5.4, 11.8, 20.5, 68.0, 235.0, 565.0, 587.33, 587.33]
    f10[m2] = np.exp(np.interp(t2, f2_knots_t, np.log(f2_knots_v)))
    # Drop ~4.5 dB quieter during 6–15s slow-mo puffs, then bloom powerfully past 20 Hz!
    a10[m2] = _smoothstep(6.15, 6.65, t2) * (0.44 + 0.30 * _smoothstep(14.5, 20.3, t2))

    # --- Act 3 (23.0s – 32.0s): Dual-Rotor Minor Third (10 + 12 holes on same shaft) ---
    m3 = (t >= 23.0) & (t < 32.0)
    t3 = t[m3]
    wail_mod = 1.0 - 0.030 * np.sin(2.0 * np.pi * 0.42 * np.maximum(0.0, t3 - 27.4)) * _smoothstep(27.4, 28.2, t3)
    f10[m3] = 587.33 * wail_mod
    a10[m3] = 0.60 * (1.0 - _smoothstep(31.65, 31.98, t3))
    f12[m3] = 587.33 * 1.2 * wail_mod  # 704.8 Hz = Exact 6/5 Minor Third
    a12[m3] = _smoothstep(24.5, 25.35, t3) * 0.56 * (1.0 - _smoothstep(31.65, 31.98, t3))

    # --- Act 5 (62.0s – 66.0s): Exterior Power Lost Spin-Down Loop ---
    m5 = t >= 62.0
    t5 = t[m5]
    f5_curve = np.exp(np.interp(t5, [62.0, 62.8, 63.9, 64.8, 65.55, 66.0], np.log([587.3, 390.0, 120.0, 26.0, 6.0, 1.5])))
    f10[m5] = f5_curve
    a10[m5] = 0.64 * (1.0 - _smoothstep(65.35, 65.98, t5))
    f12[m5] = f5_curve * 1.2
    a12[m5] = 0.42 * (1.0 - _smoothstep(63.8, 64.9, t5))

    # LAYER 1: Synthesize Rotor 10 & Rotor 12 via Zero-Seam Continuous Turbine Oscillator
    sig10 = synth_continuous_turbine_osc(t, f10, a10, sr=SR, rng_seed=10, horn_bright=0.72)
    sig12 = synth_continuous_turbine_osc(t, f12, a12, sr=SR, rng_seed=12, horn_bright=0.66)

    pan10 = np.where(m3, -0.32, -0.08)
    pan12 = np.where(m3,  0.32,  0.10)

    left = sig10 * (0.72 - 0.25 * pan10) + sig12 * (0.72 - 0.25 * pan12)
    right = sig10 * (0.72 + 0.25 * pan10) + sig12 * (0.72 + 0.25 * pan12)

    # LAYER 2: Dark Cinematic Sub-Bass Foundation (36–74 Hz) across ALL 0:00–0:32 & 1:02–1:06!
    # Mirrors hnpOKv6GPvw's 25–75% sub-bass floor so high siren tones feel colossal & terrifying, never thin!
    sub_drone_segments = [
        # Act 1 (0–6s): Deep D1 (36.7 Hz) brooding night fog foundation
        (0.0,  6.1,  36.71, 0.48, 0.0),
        # Act 2 Slow-mo (6–16s): Quiet cavernous lab sub-bed (drops softer for suspenseful dynamic contrast)
        (6.0,  16.2, 36.71, 0.26, 0.0),
        # Act 2 Pitch Ascent (16–23s): Swelling D2 (73.4 Hz) + D1 (36.7 Hz) supporting the 587 Hz climb!
        (15.8, 23.2, 36.71, 0.36, 0.0),
        (18.5, 23.5, 73.42, 0.24, 0.0),
        # Act 3 Minor Third Dread (23–32s): Shifts ominously from D1 (36.7) -> pulsing tension G#1/A1 (53.5 Hz)
        (23.0, 27.6, 36.71, 0.38, 0.8),
        (27.0, 31.9, 53.50, 0.44, 1.35),
        # Act 5 Power Lost (62–66s): Dying D1 sub tail
        (61.9, 65.8, 36.71, 0.34, 0.0),
    ]
    sub_drone = synth_cinematic_sub_drone(t, sub_drone_segments, sr=SR)
    left += sub_drone[:, 0]
    right += sub_drone[:, 1]

    # Subtle eerie dark-pad halo under Act 3 Minor Third (25.0–31.8s) — cinematic dread anticipation before 0:32 drop!
    m3_pad = (t >= 24.8) & (t < 31.9)
    t3p = t[m3_pad] - 24.8
    pad_env = _smoothstep(0.0, 1.2, t3p) * (1.0 - _smoothstep(6.5, 7.1, t3p))
    # Dark low-passed D3 (146.8 Hz) + F3 (176.2 Hz) minor-third mist
    pad_L = (np.sin(2.0 * np.pi * 146.83 * t3p) * 0.55 + np.sin(2.0 * np.pi * 176.20 * t3p + 0.4) * 0.45) * pad_env * 0.14
    pad_R = (np.sin(2.0 * np.pi * 147.25 * t3p + 0.7) * 0.55 + np.sin(2.0 * np.pi * 175.75 * t3p + 1.1) * 0.45) * pad_env * 0.14
    left[m3_pad] += pad_L.astype(np.float32)
    right[m3_pad] += pad_R.astype(np.float32)

    # =========================================================================
    # 2. ACT 4 (32.0s – 62.0s): 1950 YAMAHA 8-ROTOR SIREN ORGAN SYMPHONY
    # =========================================================================
    organ_notes = _compose_organ_score(start_sec=32.0, end_sec=62.0)
    m4 = (t >= 32.0) & (t < 62.2)
    t4 = t[m4]
    n4 = len(t4)

    organ_L = np.zeros(n4, dtype=np.float32)
    organ_R = np.zeros(n4, dtype=np.float32)
    rotor_envelopes_frame = np.zeros((8, n_frames), dtype=np.float32)

    # Pre-build mechanical shutter clack impulse
    clack_len = int(0.018 * SR)
    ct = np.arange(clack_len, dtype=np.float32) / SR
    shutter_clack = (np.sin(2.0 * np.pi * 1450.0 * ct) * np.exp(-ct * 260.0) * 0.08).astype(np.float32)

    for r_cfg in ORGAN_ROTORS:
        r_idx = r_cfg["id"]
        holes = r_cfg["holes"]
        freq = holes * ORGAN_SHAFT_RPS
        pan = float(r_cfg["pan"])

        # Build continuous shutter opening envelope for this rotor
        env = np.zeros(n4, dtype=np.float32)
        for ev in organ_notes:
            if ev["rotorIdx"] != r_idx:
                continue
            i0 = max(0, int((ev["startSec"] - 32.0) * SR))
            i1 = min(n4, int((ev["endSec"] - 32.0) * SR))
            if i1 <= i0:
                continue
            seg_len = i1 - i0
            atk = min(seg_len, int(0.032 * SR))
            rel = min(seg_len, int(0.115 * SR))
            local_env = np.ones(seg_len, dtype=np.float32) * float(ev["vel"])
            if atk > 1:
                local_env[:atk] *= np.linspace(0.0, 1.0, atk, dtype=np.float32) ** 1.3
            if rel > 1:
                local_env[-rel:] *= np.linspace(1.0, 0.0, rel, dtype=np.float32) ** 1.5
            env[i0:i1] = np.maximum(env[i0:i1], local_env)

            # Add subtle tactile mechanical shutter snap on note attack
            c_end = min(n4, i0 + clack_len)
            organ_L[i0:c_end] += shutter_clack[: c_end - i0] * (0.5 - 0.3 * pan)
            organ_R[i0:c_end] += shutter_clack[: c_end - i0] * (0.5 + 0.3 * pan)

        # Sample rotor envelope at 60fps for 0.000ms-drift visual glow
        for f_i in range(n_frames):
            ts = f_i / fps
            if 32.0 <= ts < 62.0:
                s_idx = min(n4 - 1, max(0, int((ts - 32.0) * SR)))
                rotor_envelopes_frame[r_idx, f_i] = float(env[s_idx])

        # Synthesize lush, cathedral-grade brass/pipe siren-rotor tone
        # Twin slightly detuned harmonic pairs + gentle breathy air-column warmth
        w = 2.0 * np.pi * freq * t4
        w_up = 2.0 * np.pi * (freq * 1.0024) * t4
        w_dn = 2.0 * np.pi * (freq * 0.9978) * t4
        vib = 0.0042 * np.sin(2.0 * np.pi * 4.6 * t4 + r_idx * 0.8)
        hi_damp = 1.0 if freq < 420.0 else (0.62 if freq < 650.0 else 0.36)
        voice = (
            1.00 * np.sin(w + vib)
            + 0.42 * np.sin(w_up)
            + 0.38 * np.sin(w_dn)
            + (0.44 * hi_damp) * np.sin(2.0 * w + 0.35)
            + (0.20 * hi_damp) * np.sin(3.0 * w + 0.85)
            + (0.08 * hi_damp) * np.sin(4.0 * w + 1.3)
        ) * 0.21 * env

        # Smooth dramatic crescendo across Act 4 (32s -> 54s builds into massive climax)
        act4_swell = (0.76 + 0.34 * _smoothstep(34.0, 54.0, t4)).astype(np.float32)
        organ_L += voice.astype(np.float32) * act4_swell * (0.68 - 0.34 * pan)
        organ_R += voice.astype(np.float32) * act4_swell * (0.68 + 0.34 * pan)

    # Rich cinematic sub-bass organ pedal + deep pulsing heartbeat underneath Act 4
    sub_schedule = [
        (32.0, 36.0, 73.42, 0.36),   # D2
        (36.0, 38.0, 73.42, 0.42),   # D2
        (38.0, 40.0, 58.27, 0.44),   # Bb1
        (40.0, 42.0, 65.41, 0.42),   # C2
        (42.0, 44.0, 73.42, 0.46),   # D2
        (44.0, 46.0, 73.42, 0.50),   # D2 melody entry
        (46.0, 48.0, 58.27, 0.52),   # Bb1
        (48.0, 50.0, 65.41, 0.50),   # C2
        (50.0, 52.0, 55.00, 0.52),   # A1
        (52.0, 54.0, 73.42, 0.58),   # D2 climax
        (54.0, 56.0, 58.27, 0.60),   # Bb1 climax
        (56.0, 58.0, 65.41, 0.58),   # C2 climax
        (58.0, 62.0, 73.42, 0.56),   # D2 grand resolution
    ]
    sub_pedal = np.zeros(n4, dtype=np.float32)
    for ts0, ts1, f_sub, gain in sub_schedule:
        i0 = max(0, int((ts0 - 32.0) * SR))
        i1 = min(n4, int((ts1 - 32.0) * SR))
        if i1 <= i0:
            continue
        seg_t = np.arange(i1 - i0, dtype=np.float64) / SR
        fade = np.ones(i1 - i0, dtype=np.float64)
        fl = min(len(fade) // 4, int(0.14 * SR))
        if fl > 1:
            fade[:fl] = np.linspace(0.0, 1.0, fl)
            fade[-fl:] = np.linspace(1.0, 0.0, fl)
        # Subtle 8th-note cello/organ bow pulse after 36s for Interstellar drive!
        drive = 0.84 + 0.16 * np.sin(2.0 * np.pi * 2.0 * seg_t) if ts0 >= 36.0 else 1.0
        sub_wave = (
            np.sin(2.0 * np.pi * f_sub * seg_t)
            + 0.42 * np.sin(4.0 * np.pi * f_sub * seg_t)
            + 0.14 * np.sin(6.0 * np.pi * f_sub * seg_t)
        )
        sub_pedal[i0:i1] += (sub_wave * gain * fade * drive).astype(np.float32)

    # Subtle cinematic deep taiko/timpani pulse on bar downbeats during Bars 7-15 (44s-60s)
    for hit_t in [44.0, 46.0, 48.0, 50.0, 52.0, 53.0, 54.0, 55.0, 56.0, 57.0, 58.0, 59.0, 60.0]:
        i0 = int((hit_t - 32.0) * SR)
        hlen = min(n4 - i0, int(0.42 * SR))
        if 0 <= i0 and hlen > 10:
            ht = np.arange(hlen, dtype=np.float64) / SR
            h_gain = 0.28 if hit_t < 52.0 else 0.38
            h_phase = 2.0 * np.pi * (46.0 * ht + 52.0 * (1.0 - np.exp(-ht * 16.0)) / 16.0)
            drum = (np.sin(h_phase) * np.exp(-ht * 8.5) * h_gain).astype(np.float32)
            sub_pedal[i0:i0 + hlen] += drum

    organ_stereo = np.stack([organ_L + sub_pedal * 0.72, organ_R + sub_pedal * 0.72], axis=1)
    # Warm analog low-pass + massive cathedral hall reverb (zero harsh square-wave bite!)
    organ_fx = Pedalboard([
        LowpassFilter(cutoff_frequency_hz=2650.0),
        PeakFilter(cutoff_frequency_hz=420.0, gain_db=2.0, q=0.8),
        Reverb(room_size=0.88, damping=0.48, wet_level=0.44, dry_level=0.76, width=0.96),
    ])
    organ_wet = organ_fx(organ_stereo.T, SR).T.astype(np.float32)

    left[m4] += organ_wet[:, 0]
    right[m4] += organ_wet[:, 1]

    # =========================================================================
    # 3. LAYER 3 FOLEY & MILESTONE IMPACTS + ATMOSPHERIC VALLEY SPACE
    # =========================================================================
    # Distant foggy night wind bed (audible in exterior Act 1 & Act 5 + very subtle lab room hum)
    wind_raw = rng.normal(0.0, 1.0, n_samples).astype(np.float32)
    sos_night = butter(2, [80.0, 440.0], btype="bandpass", fs=SR, output="sos")
    night_wind = sosfilt(sos_night, wind_raw).astype(np.float32) * (0.14 + 0.06 * np.sin(2.0 * np.pi * 0.17 * t))
    ext_mask = ((t < 6.0) | (t >= 62.0)).astype(np.float32)
    lab_hum = (0.014 * np.sin(2.0 * np.pi * 60.0 * t) + 0.008 * np.sin(2.0 * np.pi * 120.0 * t)).astype(np.float32) * (1.0 - ext_mask)
    left += night_wind * (0.58 * ext_mask + 0.09) + lab_hum
    right += np.roll(night_wind, 950) * (0.58 * ext_mask + 0.09) + lab_hum

    raw_mix = np.stack([left, right], axis=1).astype(np.float32)

    # Tactile industrial foley & milestone impacts (mirrors hnpOKv6GPvw's cinematic storytelling glue!)
    add_breaker_thunk(raw_mix, t0=0.04, gain=0.72, sr=SR, seed=101)         # Opening power-on breaker thunk
    add_tape_brake_drop(raw_mix, t0=5.82, gain=0.62, sr=SR, seed=102)       # Smooth brake deceleration into slow-mo lab
    add_milestone_shimmer_hit(raw_mix, t0=20.22, gain=0.62, sr=SR, seed=103) # 587 Hz High D peak shimmer + sub-hit
    add_shutter_slam(raw_mix, t0=24.45, gain=0.62, sr=SR, seed=104)         # 12-hole rotor shutter slam reveal
    add_shutter_slam(raw_mix, t0=31.78, gain=0.76, sr=SR, seed=105)         # Heavy pre-organ climax drop impact
    add_breaker_thunk(raw_mix, t0=62.02, gain=0.58, sr=SR, seed=106)        # Power-lost exterior cut

    # Apply lush dark canyon/valley space heavier on exterior & Act 3, cleaner in close-up lab, light on Act 4
    wet_ratio = np.where(
        (t < 6.0) | (t >= 62.0),
        0.95,
        np.where((t >= 32.0) & (t < 62.0), 0.14, np.where(t >= 20.0, 0.72, 0.42)),
    )
    final_stereo = apply_distant_valley_space(raw_mix, wet_ratio, sr=SR)

    # Master to -11.0 LUFS dynamic musical target
    master_lab_audio(
        stereo_raw=final_stereo,
        build_dir=build_dir,
        target_lufs=spec.targetLufs,
        target_lra=spec.targetLra,
        sr=SR,
    )

    # =========================================================================
    # 4. EXPORT 60FPS DETERMINISTIC TELEMETRY TIMELINE (0.000ms AV DRIFT)
    # =========================================================================
    captions = [
        {"startSec": 0.4,  "endSec": 5.7,  "lines": ["IT'S JUST A FAN", "WITH HOLES."]},
        {"startSec": 6.0,  "endSec": 8.0,  "lines": ["LET'S SLOW IT DOWN."]},
        {"startSec": 8.1,  "endSec": 11.2, "lines": ["EVERY TIME THE HOLES", "LINE UP: ONE PUFF."]},
        {"startSec": 11.3, "endSec": 13.5, "lines": ["MORE SPEED.", "MORE PUFFS."]},
        {"startSec": 13.6, "endSec": 15.9, "lines": ["PAST 20 PUFFS", "A SECOND..."]},
        {"startSec": 16.0, "endSec": 18.0, "lines": ["...YOUR EAR HEARS", "A NOTE."]},
        {"startSec": 18.1, "endSec": 20.5, "lines": ["FASTER = HIGHER."]},
        {"startSec": 20.6, "endSec": 22.9, "lines": ["3524 RPM × 10 HOLES", "= 587 HZ. A HIGH D."]},
        {"startSec": 23.2, "endSec": 25.9, "lines": ["THE OTHER ROTOR", "HAS 12 HOLES."]},
        {"startSec": 26.0, "endSec": 28.4, "lines": ["12 / 10 = 6 / 5"]},
        {"startSec": 28.5, "endSec": 31.8, "lines": ["THE MINOR THIRD.", "THE SOUND OF DREAD."]},
        {"startSec": 32.2, "endSec": 35.2, "lines": ["1950: YAMAHA BUILT A", "SIREN THAT PLAYS SONGS."]},
        {"startSec": 35.4, "endSec": 38.8, "lines": ["10 : 12 : 15", "= A MINOR CHORD."]},
        {"startSec": 39.0, "endSec": 43.4, "lines": ["OPEN A SHUTTER =", "PLAY A NOTE."]},
        {"startSec": 43.7, "endSec": 49.4, "lines": ["EVERY NOTE =", "HOLES × SPEED."]},
        {"startSec": 49.7, "endSec": 56.8, "lines": ["THE SIREN ORGAN."]},
        {"startSec": 57.1, "endSec": 62.1, "lines": ["NOW YOU KNOW", "WHAT YOU'RE HEARING."]},
        {"startSec": 62.5, "endSec": 65.7, "lines": ["IT'S JUST A FAN", "WITH HOLES."]},
    ]

    # Cumulative shaft angle for primary rotor (in degrees) for exact visual spinning
    rps10 = f10 / 10.0
    shaft_turns = np.cumsum(rps10) / SR

    frames_telemetry: list[dict[str, Any]] = []
    for f_i in range(n_frames):
        ts = f_i / fps
        s_idx = min(n_samples - 1, int(ts * SR))
        hz = float(f10[s_idx])
        amp_val = float(max(a10[s_idx], a12[s_idx]))
        turns_s = hz / 10.0
        angle_deg = float((shaft_turns[s_idx] * 360.0) % 360.0)

        # Puff flash when 10-hole rotor aligns with stator (visual sync at low speeds!)
        puff_phase = (shaft_turns[s_idx] * 10.0) % 1.0
        puff_flash = float(math.exp(-((min(puff_phase, 1.0 - puff_phase) * 14.0) ** 2))) if hz < 28.0 else float(min(1.0, hz / 400.0) * 0.85)

        if ts < 6.0:
            phase = "exterior-wail"
            cam = "LAB-01 · EXT"
            mode = "hz"
            led_val = f"{int(round(hz))}"
            led_unit = "HZ"
            led_color = "#F4A236"
            formula_top = "f = n · r"
            sub_line = f"10 HOLES × {turns_s:.1f} TURNS/S"
            spec_bars = [0.0] * 8
        elif ts < 23.0:
            phase = "single-rotor"
            cam = "LAB-07 · ROTOR"
            if hz < 20.0:
                mode = "puffs"
                led_val = f"{hz:.1f}"
                led_unit = "PUFFS/S"
                led_color = "#F4A236"
            else:
                mode = "hz"
                led_val = f"{int(round(hz))}"
                led_unit = "HZ"
                led_color = "#FFB84D" if hz > 250 else "#F4A236"
            formula_top = "f = n · r"
            sub_line = f"10 HOLES × {turns_s:.2f} TURNS/S" if turns_s < 10 else f"10 HOLES × {turns_s:.1f} TURNS/S"
            spec_bars = [0.0] * 8
        elif ts < 32.0:
            phase = "dual-rotor"
            cam = "LAB-07 · DUAL"
            mode = "hz"
            led_val = f"{int(round(hz))}"
            led_unit = "HZ"
            led_color = "#FF6B57" if ts >= 25.0 else "#F4A236"
            formula_top = "12 / 10 = 6 / 5" if ts >= 26.0 else "f = n · r"
            sub_line = f"10 + 12 HOLES × {turns_s:.1f} TURNS/S"
            spec_bars = [0.0] * 8
        elif ts < 62.0:
            phase = "organ-8rotor"
            cam = "LAB-08 · ORGAN"
            mode = "organ"
            spec_bars = [round(float(rotor_envelopes_frame[r, f_i]), 3) for r in range(8)]
            # Dominant active rotor drives LED readout color & frequency!
            top_r = max(range(8), key=lambda r: (spec_bars[r], r))
            if spec_bars[top_r] > 0.05:
                r_cfg = ORGAN_ROTORS[top_r]
                dom_hz = int(round(r_cfg["holes"] * ORGAN_SHAFT_RPS))
                led_val = f"{dom_hz}"
                led_color = r_cfg["color"]
                sub_line = f"{r_cfg['holes']} HOLES × {ORGAN_SHAFT_RPS:.1f} = {r_cfg['note']}"
            else:
                led_val = "294"
                led_color = "#E8A849"
                sub_line = f"8 ROTORS × {ORGAN_SHAFT_RPS:.1f} TURNS/S"
            led_unit = "HZ"
            formula_top = "f = n · r"
        else:
            phase = "exterior-spindown"
            cam = "LAB-01 · EXT"
            mode = "hz" if hz >= 20.0 else "puffs"
            led_val = f"{int(round(hz))}" if hz >= 20.0 else f"{hz:.1f}"
            led_unit = "HZ" if hz >= 20.0 else "PUFFS/S"
            led_color = "#E2534B"
            formula_top = "f = n · r"
            sub_line = f"10 HOLES × {turns_s:.1f} TURNS/S"
            spec_bars = [0.0] * 8

        # Log-scaled normalized curve Y (0..1) so 20 Hz sits cleanly at y = 0.34 (NOTE / BEAT threshold!)
        log_min, log_max = math.log(1.0), math.log(900.0)
        hz_for_curve = max(1.0, hz) if phase != "organ-8rotor" else float(led_val)
        curve_y = float(np.clip((math.log(hz_for_curve) - log_min) / (log_max - log_min), 0.0, 1.0))

        frames_telemetry.append({
            "p": phase,
            "c": cam,
            "m": mode,
            "v": led_val,
            "u": led_unit,
            "col": led_color,
            "f": formula_top,
            "s": sub_line,
            "a": round(angle_deg, 1),
            "pf": round(puff_flash, 3),
            "amp": round(amp_val, 3),
            "cy": round(curve_y, 4),
            "r2": round(float(a12[s_idx]), 3),
            "sp": spec_bars,
        })

    timeline = {
        "episodeId": spec.id,
        "category": "lab-sim",
        "experiment": spec.experiment,
        "title": spec.title,
        "hookBanner": spec.hookBanner,
        "channelHandle": spec.channelHandle,
        "fps": fps,
        "width": spec.width,
        "height": spec.height,
        "durationSec": duration,
        "durationInFrames": n_frames,
        "audioSrc": "active_lab/master_audio.mp3",
        "thresholdNormY": round((math.log(20.0) - math.log(1.0)) / (math.log(900.0) - math.log(1.0)), 4),
        "organStartSec": 32.0,
        "organEndSec": 62.0,
        "organRotors": ORGAN_ROTORS,
        "organNotes": organ_notes,
        "captions": captions,
        "frames": frames_telemetry,
    }
    return timeline
