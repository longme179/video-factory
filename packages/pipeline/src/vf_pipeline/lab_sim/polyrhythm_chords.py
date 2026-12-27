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
    smoothstep,
    synth_cinematic_sub_drone,
)

_smoothstep = smoothstep

# 8-Ring Celestial Polyrhythm Orrery — Exact Just Intonation A-Minor on a shared 22.0 Hz clock!
# 10*22=220(A3), 12*22=264(C4), 15*22=330(E4), 16*22=352(F4), 18*22=396(G4), 20*22=440(A4), 24*22=528(C5), 30*22=660(E5)
ORRERY_BASE_HZ = 22.0

ORRERY_RINGS = [
    {"id": 0, "holes": 10, "note": "A3", "color": "#F6B84E", "pan": -0.42},
    {"id": 1, "holes": 12, "note": "C4", "color": "#F25C78", "pan": -0.22},
    {"id": 2, "holes": 15, "note": "E4", "color": "#38D9F5", "pan":  0.16},
    {"id": 3, "holes": 16, "note": "F4", "color": "#C084FC", "pan":  0.38},
    {"id": 4, "holes": 18, "note": "G4", "color": "#34D399", "pan": -0.34},
    {"id": 5, "holes": 20, "note": "A4", "color": "#60A5FA", "pan": -0.10},
    {"id": 6, "holes": 24, "note": "C5", "color": "#FCD34D", "pan":  0.20},
    {"id": 7, "holes": 30, "note": "E5", "color": "#E0F2FE", "pan":  0.36},
]


def _synth_orbital_pulse_to_pitch(
    t: np.ndarray,
    freq_hz: np.ndarray,
    amp: np.ndarray,
    timbre_hz: float = 440.0,
    sr: int = SR,
    rng_seed: int = 7,
) -> np.ndarray:
    """
    Audio Lab V2 Layer 1 (Polyrhythm Edition):
    Zero-seam phase-locked transformation from crisp resonant marimba/glass-celesta orbital strikes (<20 Hz)
    -> warm humming buzz bridge (14–34 Hz) -> lush bowed-string / glass-harp harmonic tone (30–660 Hz)!
    """
    n = len(t)
    dt = 1.0 / sr
    f = np.maximum(0.0, freq_hz)
    phi = np.cumsum(f) * dt
    w = 2.0 * np.pi * phi

    # --- 1A. Resonant Crystalline Marimba / Glass-Chime Strikes (audible when f < 28 Hz) ---
    crossings = np.flatnonzero(np.floor(phi[1:]) > np.floor(phi[:-1])) + 1
    strike_sig = np.zeros(n, dtype=np.float32)

    # Pre-synthesize a warm, tactile acoustic marimba + glass-bell strike kernel (distinct pitch per ring!)
    k_len = int(0.24 * sr)
    kt = np.arange(k_len, dtype=np.float64) / sr
    atk = 1.0 - np.exp(-kt * 420.0)
    # Warm wooden fundamental + crystalline glassy 2nd/3rd overtone + gentle low chest body
    wood = np.sin(2.0 * np.pi * timbre_hz * kt) * np.exp(-kt * 16.5) * 0.85
    glass = np.sin(2.0 * np.pi * (timbre_hz * 2.0) * kt) * np.exp(-kt * 26.0) * 0.34
    spark = np.sin(2.0 * np.pi * (timbre_hz * 3.0) * kt) * np.exp(-kt * 48.0) * 0.14
    body = np.sin(2.0 * np.pi * (timbre_hz * 0.5) * kt) * np.exp(-kt * 24.0) * 0.35
    strike_kernel = ((wood + glass + spark + body) * atk).astype(np.float32)

    for idx in crossings:
        f_here = float(f[idx])
        if f_here > 34.0 or float(amp[idx]) < 1e-4:
            continue
        w_hit = float(np.clip(1.0 - (f_here - 14.0) / 20.0, 0.0, 1.0)) ** 1.15
        if w_hit <= 0.0:
            continue
        end = min(n, idx + k_len)
        seg = end - idx
        # Prevent overlap clipping as beats densify approaching 20 Hz
        density = 1.0 / (1.0 + 0.095 * max(0.0, f_here - 3.0))
        strike_sig[idx:end] += strike_kernel[:seg] * (w_hit * density * float(amp[idx]) * 0.92)

    # --- 1B. Continuous Buzz-to-Hum Bridge (12–65 Hz) — zero dip when rhythm melts into pitch! ---
    bridge_env = smoothstep(10.0, 18.0, f) * (1.0 - 0.60 * smoothstep(55.0, 140.0, f))
    lobe = np.maximum(0.0, np.cos(w)) ** 3
    bridge_raw = 0.55 * (lobe - 0.25) + 0.65 * np.sin(w) + 0.38 * np.sin(2.0 * w + 0.2) + 0.20 * np.sin(3.0 * w + 0.5)
    sos_br = butter(2, 460.0, btype="lowpass", fs=sr, output="sos")
    bridge_sig = sosfilt(sos_br, bridge_raw).astype(np.float32) * bridge_env * amp * 0.62

    # --- 1C. Lush Cosmic Glass-Harp / Bowed-String Harmonic Tone (blooms seamlessly past 18 Hz) ---
    tone_blend = smoothstep(16.0, 32.0, f)
    # Rich stereo-warm micro-chorus + delicate organic vibrato (Hans Zimmer / Interstellar sheen)
    vib = 0.0035 * np.sin(2.0 * np.pi * 4.5 * t + rng_seed * 0.7)
    w_up = w * 1.0018 + 0.25 * np.sin(2.0 * np.pi * 0.35 * t)
    w_dn = w * 0.9983 + 0.25 * np.cos(2.0 * np.pi * 0.29 * t)
    hi_tame = np.clip(1.0 - (f - 280.0) / 600.0, 0.30, 1.0)
    tone_raw = (
        1.00 * np.sin(w + vib)
        + 0.36 * np.sin(w_up)
        + 0.34 * np.sin(w_dn)
        + (0.40 * hi_tame) * np.sin(2.0 * w + 0.3)
        + (0.18 * hi_tame) * np.sin(3.0 * w + 0.8)
        + (0.07 * hi_tame) * np.sin(4.0 * w + 1.2)
    ) * 0.44

    tone_sig = tone_raw.astype(np.float32) * tone_blend * amp
    combined = (strike_sig + bridge_sig + tone_sig).astype(np.float32)
    sos_lp = butter(2, 3400.0, btype="lowpass", fs=sr, output="sos")
    return sosfilt(sos_lp, combined).astype(np.float32)


def _compose_interstellar_orrery_score(start_sec: float = 34.0, end_sec: float = 60.0) -> list[dict[str, Any]]:
    """
    Original Cosmic Interstellar-style Polyrhythm Symphony (120 BPM, 13 bars = 26.0s).
    Rings: 0=A3, 1=C4, 2=E4, 3=F4, 4=G4, 5=A4, 6=C5, 7=E5 (Just Intonation A minor).
    Progression: Am -> Fmaj7 -> C -> G -> Am -> Fmaj7 -> C/G -> Am (epic soaring cosmic resolution!).
    """
    beat = 0.5  # 120 BPM (1 bar = 2.0s)
    notes: list[dict[str, Any]] = []

    def add(b_start: float, b_dur: float, ring_idx: int, vel: float = 0.85, pluck: bool = False) -> None:
        t0 = start_sec + b_start * beat
        t1 = min(end_sec, start_sec + (b_start + b_dur) * beat)
        if t1 > t0 + 0.02:
            notes.append({
                "startSec": round(t0, 4),
                "endSec": round(t1, 4),
                "rotorIdx": ring_idx,
                "vel": round(vel, 3),
                "pluck": pluck,
                "color": ORRERY_RINGS[ring_idx]["color"],
            })

    # === Bars 1–4 (beats 0..16, 34s–42s): Hypnotic Interstellar Glass-Arpeggio + Blooming Pads ===
    # Am (0,2,5,7) -> Fmaj7 (0,1,2,3,5) -> C (1,2,4,6) -> G (4,6,2,5)
    arp_bars = [
        # Bar 1: Am
        ([0, 2, 5, 2, 7, 5, 2, 5], [0, 1]),
        # Bar 2: Fmaj7
        ([3, 0, 5, 2, 6, 5, 2, 0], [3, 0]),
        # Bar 3: C major
        ([1, 2, 4, 6, 7, 6, 4, 2], [1, 2]),
        # Bar 4: G6 / Em7 lift
        ([4, 2, 5, 4, 7, 5, 4, 2], [4, 2]),
    ]
    for bar_i, (pattern, pads) in enumerate(arp_bars):
        b0 = bar_i * 4.0
        for p_idx in pads:
            add(b0, 3.9, p_idx, 0.56, pluck=False)
        for step_i, r_idx in enumerate(pattern):
            add(b0 + step_i * 0.5, 0.48, r_idx, 0.84 if step_i % 2 == 0 else 0.70, pluck=True)

    # === Bars 5–8 (beats 16..32, 42s–50s): Soaring Cosmic Melody + Driving Orbital Pulses ===
    melody = [
        # Bar 5 (Am): E5 -> C5 -> A4 -> C5
        (16.0, 1.5, 7, 0.96), (17.5, 0.5, 6, 0.88), (18.0, 1.5, 5, 0.92), (19.5, 0.5, 6, 0.88),
        # Bar 6 (Fmaj7): E5 -> C5 -> A4
        (20.0, 2.0, 7, 0.98), (22.0, 1.0, 6, 0.90), (23.0, 1.0, 5, 0.88),
        # Bar 7 (C): G4 -> A4 -> C5 -> E5
        (24.0, 1.0, 4, 0.90), (25.0, 1.0, 5, 0.92), (26.0, 1.0, 6, 0.95), (27.0, 1.0, 7, 0.98),
        # Bar 8 (G -> E): E5 -> C5 -> G4 -> E4
        (28.0, 1.5, 7, 0.96), (29.5, 0.5, 6, 0.90), (30.0, 2.0, 4, 0.94),
    ]
    for bs, bd, r_idx, vel in melody:
        add(bs, bd * 0.96, r_idx, vel, pluck=True)

    # Underlying lush string-organ chords (Bars 5–8)
    pads_b = [
        (16.0, 3.9, [0, 1, 2]),
        (20.0, 3.9, [0, 1, 3]),
        (24.0, 3.9, [1, 2, 4]),
        (28.0, 3.9, [2, 4, 5]),
    ]
    for bs, bd, chord in pads_b:
        for r_idx in chord:
            add(bs, bd, r_idx, 0.64, pluck=False)

    # Fast crystalline 8th-note orbital shimmer throughout Bars 5–8
    shimmer_b = [2, 5, 2, 6, 3, 5, 3, 6, 4, 6, 4, 7, 4, 5, 4, 7]
    for i, r_idx in enumerate(shimmer_b):
        add(16.0 + i * 1.0, 0.45, r_idx, 0.64, pluck=True)

    # === Bars 9–12 (beats 32..48, 50s–58s): Full Interstellar Organ-String Cosmic Climax ===
    climax = [
        # Bar 9: Massive Am (A3, C4, E4, A4, E5)
        (32.0, 2.0, [0, 1, 2, 5, 7], 0.98),
        (34.0, 1.0, [0, 1, 2, 6], 0.92),
        (35.0, 1.0, [0, 1, 2, 5, 7], 0.96),
        # Bar 10: Massive Fmaj7 (A3, C4, E4, F4, A4, C5)
        (36.0, 2.0, [0, 1, 3, 5, 6], 1.00),
        (38.0, 1.0, [0, 2, 3, 7], 0.94),
        (39.0, 1.0, [0, 1, 3, 6], 0.92),
        # Bar 11: Radiant C major (C4, E4, G4, C5, E5)
        (40.0, 2.0, [1, 2, 4, 6, 7], 1.00),
        (42.0, 1.0, [1, 2, 4, 5, 6], 0.92),
        (43.0, 1.0, [1, 2, 4, 7], 0.96),
        # Bar 12: Soaring G6 -> Am resolution swell
        (44.0, 2.0, [2, 4, 5, 6, 7], 0.98),
        (46.0, 2.0, [0, 1, 2, 5, 7], 1.00),
    ]
    for bs, bd, chord, vel in climax:
        for r_idx in chord:
            add(bs, bd * 0.95, r_idx, vel * (0.94 if r_idx >= 5 else 0.78), pluck=False)

    # Shimmering crystalline 8th-note polyrhythm crown on top of climax
    crown = [5, 7, 6, 7, 5, 6, 7, 6, 4, 6, 7, 6, 5, 7, 6, 7]
    for i, r_idx in enumerate(crown):
        add(32.0 + i * 1.0, 0.44, r_idx, 0.78, pluck=True)

    # === Bar 13 (beats 48..52, 58s–60s): Grand Cosmic Resolution into Loop Chord (A3 + E4 + A4) ===
    for r_idx, vel in [(0, 0.90), (2, 0.90), (5, 0.92), (7, 0.75)]:
        add(48.0, 3.9, r_idx, vel, pluck=False)

    return notes


def build_polyrhythm_chords(spec: LabSpec, build_dir: Path) -> dict[str, Any]:
    """
    Single-Source-of-Truth Physics + Audio Lab V2 DSP Engine for:
    'Why Does a Rhythm Turn Into a Chord?' (64.0s @ 60fps, 48kHz stereo).
    """
    duration = float(spec.durationSec)
    fps = int(spec.fps)
    n_frames = int(round(duration * fps))
    n_samples = int(round(duration * SR))
    t = np.arange(n_samples, dtype=np.float64) / SR
    rng = np.random.default_rng(2026)

    # =========================================================================
    # 1. DEFINE CONTINUOUS FREQUENCY & AMPLITUDE CURVES FOR 3 PRIMARY RINGS
    #    Ring A (inner), Ring B (middle / 3rd), Ring C (outer / 5th)
    # =========================================================================
    fA = np.zeros(n_samples, dtype=np.float64)
    aA = np.zeros(n_samples, dtype=np.float64)
    fB = np.zeros(n_samples, dtype=np.float64)
    aB = np.zeros(n_samples, dtype=np.float64)
    fC = np.zeros(n_samples, dtype=np.float64)
    aC = np.zeros(n_samples, dtype=np.float64)

    # --- Act 1 (0.0s – 6.0s): COLD OPEN — Lush 3:2 + Octave Cosmic Chord UNZIPS 100x Slower into Beats! ---
    m1 = t < 6.0
    t1 = t[m1]
    # Holds radiant A3 (220 Hz) + E4 (330 Hz) + A4 (440 Hz) for 2.2s, then slows down 100x to 2.0 / 3.0 Hz!
    base1 = np.exp(np.interp(t1, [0.0, 2.0, 3.2, 4.4, 5.4, 6.0], np.log([110.0, 110.0, 24.0, 5.5, 1.0, 0.75])))
    fA[m1] = base1 * 2.0  # 220 Hz -> 1.5 Hz
    fC[m1] = base1 * 3.0  # 330 Hz -> 2.25 Hz
    fB[m1] = base1 * 4.0  # 440 Hz octave halo (fades out cleanly as it slows)
    aA[m1] = _smoothstep(0.05, 0.45, t1) * (0.64 - 0.16 * _smoothstep(2.5, 5.2, t1)) * (1.0 - _smoothstep(5.78, 5.99, t1))
    aC[m1] = _smoothstep(0.05, 0.45, t1) * (0.60 - 0.16 * _smoothstep(2.5, 5.2, t1)) * (1.0 - _smoothstep(5.78, 5.99, t1))
    aB[m1] = _smoothstep(0.10, 0.55, t1) * (1.0 - _smoothstep(2.2, 3.6, t1)) * 0.42

    # --- Act 2 (6.0s – 24.0s): Slow-Mo 3:2 Polyrhythm -> Speed Up 100x -> Perfect Fifth (220 & 330 Hz) ---
    m2 = (t >= 6.0) & (t < 24.0)
    t2 = t[m2]
    # Base clock r(t): holds slow 0.65 Hz (1.3 vs 1.95 beats/s) so viewer clearly hears 3:2 polyrhythm,
    # then accelerates exponentially crossing 20 beats/s at 15.6s -> locks at 110.0 Hz (220 & 330 Hz) at 20.8s!
    base2 = np.exp(
        np.interp(
            t2,
            [6.0, 9.5, 11.8, 13.6, 15.6, 17.5, 19.4, 20.8, 24.0],
            np.log([0.65, 0.72, 1.25, 3.4, 9.2, 26.0, 74.0, 110.0, 110.0]),
        )
    )
    fA[m2] = base2 * 2.0  # 1.3 -> 220 Hz (A3)
    fC[m2] = base2 * 3.0  # 1.95 -> 330 Hz (E4)
    # Cinematic dynamic contrast: slow beats sit ~4 dB calmer, swelling powerfully past 20 Hz into the Fifth!
    env2 = _smoothstep(6.05, 6.45, t2) * (0.48 + 0.24 * _smoothstep(15.0, 20.8, t2))
    aA[m2] = env2
    aC[m2] = env2 * 0.94

    # --- Act 3 (24.0s – 34.0s): Major 4:5:6 (220:275:330) -> Shift ONE Ratio -> Minor 10:12:15 (220:264:330)! ---
    m3 = (t >= 24.0) & (t < 34.0)
    t3 = t[m3]
    # Smooth micro-glide on the middle ring at 28.8s: 275 Hz (C#4, Major 3rd) -> 264 Hz (C4, Minor 3rd)!
    mid_3_freq = 275.0 - 11.0 * _smoothstep(28.75, 29.18, t3)
    fA[m3] = 220.0
    fB[m3] = mid_3_freq
    fC[m3] = 330.0
    fade3_out = 1.0 - _smoothstep(33.65, 33.98, t3)
    aA[m3] = 0.62 * fade3_out
    aB[m3] = _smoothstep(24.15, 24.85, t3) * 0.62 * fade3_out
    aC[m3] = 0.58 * fade3_out

    # --- Act 5 (60.0s – 64.0s): Seamless Loop Back to 0:00 Radiant 3:2 + Octave A-Chord! ---
    m5 = t >= 60.0
    t5 = t[m5]
    fA[m5] = 220.0
    fC[m5] = 330.0
    fB[m5] = 440.0
    aA[m5] = _smoothstep(60.0, 60.45, t5) * 0.64
    aC[m5] = _smoothstep(60.0, 60.45, t5) * 0.60
    aB[m5] = _smoothstep(60.2, 60.8, t5) * 0.42

    # LAYER 1: Synthesize all 3 rings via Zero-Seam Orbital Pulse-to-Pitch Oscillator
    # Distinct resonant marimba/glass pitches when slow: Ring A (Warm A3 220Hz wood), Ring C (Bright E4 330Hz crystal)
    sigA = _synth_orbital_pulse_to_pitch(t, fA, aA, timbre_hz=220.0, sr=SR, rng_seed=11)
    sigB = _synth_orbital_pulse_to_pitch(t, fB, aB, timbre_hz=275.0, sr=SR, rng_seed=22)
    sigC = _synth_orbital_pulse_to_pitch(t, fC, aC, timbre_hz=330.0, sr=SR, rng_seed=33)

    # Clean stereo spread across the rings
    left = sigA * 0.78 + sigB * 0.62 + sigC * 0.48
    right = sigA * 0.48 + sigB * 0.68 + sigC * 0.78

    # LAYER 2: Dark Cosmic Sub-Bass Foundation (43–65 Hz) across Acts 1, 2, 3, 5!
    sub_segments = [
        # Act 1 (0–6s): Warm A1 (55 Hz) cosmic floor beneath unzipping chord
        (0.0,  6.1,  55.00, 0.42, 0.0),
        # Act 2 Slow-mo (6–16s): Subtle deep observatory room sub-bed (drops quieter for clean polyrhythm contrast)
        (6.0,  16.0, 55.00, 0.22, 0.0),
        # Act 2 Pitch Fusion (15.5–24s): Swells richly into A1 (55 Hz) supporting the Perfect Fifth!
        (15.5, 24.2, 55.00, 0.38, 0.0),
        # Act 3 Major 4:5:6 (24–29s): Warm steady A1 (55 Hz)
        (24.0, 29.0, 55.00, 0.40, 0.0),
        # Act 3 Minor 10:12:15 (28.8–34s): Deep brooding pulsing A1 (55 Hz) -> F1 (43.65 Hz) swell into Act 4 drop!
        (28.8, 31.6, 55.00, 0.42, 1.0),
        (31.3, 33.95, 43.65, 0.48, 1.5),
        # Act 5 Seamless Loop (60–64s): Matches 0:00 A1 (55 Hz) exact level!
        (59.9, 64.0, 55.00, 0.42, 0.0),
    ]
    sub_bed = synth_cinematic_sub_drone(t, sub_segments, sr=SR)
    left += sub_bed[:, 0]
    right += sub_bed[:, 1]

    # =========================================================================
    # 2. ACT 4 (34.0s – 60.0s): 8-RING CELESTIAL INTERSTELLAR ORRERY SYMPHONY
    # =========================================================================
    symphony_notes = _compose_interstellar_orrery_score(start_sec=34.0, end_sec=60.0)
    m4 = (t >= 34.0) & (t < 60.2)
    t4 = t[m4]
    n4 = len(t4)

    orr_L = np.zeros(n4, dtype=np.float32)
    orr_R = np.zeros(n4, dtype=np.float32)
    ring_envelopes_frame = np.zeros((8, n_frames), dtype=np.float32)

    for r_cfg in ORRERY_RINGS:
        r_idx = r_cfg["id"]
        holes = r_cfg["holes"]
        freq = holes * ORRERY_BASE_HZ
        pan = float(r_cfg["pan"])

        env = np.zeros(n4, dtype=np.float32)
        pluck_sig = np.zeros(n4, dtype=np.float32)

        # Pre-build crystalline celesta/glass-harp pluck kernel for arpeggio notes
        pk_len = int(0.32 * SR)
        pt = np.arange(pk_len, dtype=np.float64) / SR
        pk_atk = 1.0 - np.exp(-pt * 360.0)
        pluck_k = (
            (np.sin(2.0 * np.pi * freq * pt) * 0.72 + np.sin(2.0 * np.pi * (freq * 2.0) * pt) * 0.28)
            * np.exp(-pt * 11.0)
            * pk_atk
        ).astype(np.float32)

        for ev in symphony_notes:
            if ev["rotorIdx"] != r_idx:
                continue
            i0 = max(0, int((ev["startSec"] - 34.0) * SR))
            i1 = min(n4, int((ev["endSec"] - 34.0) * SR))
            if i1 <= i0:
                continue
            seg_len = i1 - i0
            atk = min(seg_len, int((0.025 if ev.get("pluck") else 0.085) * SR))
            rel = min(seg_len, int(0.14 * SR))
            loc = np.ones(seg_len, dtype=np.float32) * float(ev["vel"])
            if atk > 1:
                loc[:atk] *= np.linspace(0.0, 1.0, atk, dtype=np.float32) ** 1.3
            if rel > 1:
                loc[-rel:] *= np.linspace(1.0, 0.0, rel, dtype=np.float32) ** 1.5
            env[i0:i1] = np.maximum(env[i0:i1], loc)

            if ev.get("pluck"):
                p_end = min(n4, i0 + pk_len)
                pluck_sig[i0:p_end] += pluck_k[: p_end - i0] * (float(ev["vel"]) * 0.28)

        # Sample exact 60fps ring energy for 0.000ms visual sync
        for f_i in range(n_frames):
            ts = f_i / fps
            if 34.0 <= ts < 60.0:
                s_idx = min(n4 - 1, max(0, int((ts - 34.0) * SR)))
                ring_envelopes_frame[r_idx, f_i] = float(env[s_idx])

        # Lush Interstellar bowed-string / glass-organ voice (triple detuned sine + silky harmonics)
        w = 2.0 * np.pi * freq * t4
        w_up = 2.0 * np.pi * (freq * 1.0022) * t4
        w_dn = 2.0 * np.pi * (freq * 0.9979) * t4
        vib = 0.0040 * np.sin(2.0 * np.pi * 4.7 * t4 + r_idx * 0.9)
        hi_d = 1.0 if freq < 340.0 else (0.64 if freq < 500.0 else 0.40)

        voice = (
            1.00 * np.sin(w + vib)
            + 0.44 * np.sin(w_up)
            + 0.40 * np.sin(w_dn)
            + (0.42 * hi_d) * np.sin(2.0 * w + 0.35)
            + (0.18 * hi_d) * np.sin(3.0 * w + 0.9)
            + (0.07 * hi_d) * np.sin(4.0 * w + 1.4)
        ) * 0.20 * env + pluck_sig

        # Dramatic Interstellar crescendo across Bars 1 -> 12
        swell = (0.76 + 0.34 * smoothstep(35.0, 53.0, t4)).astype(np.float32)
        orr_L += voice.astype(np.float32) * swell * (0.68 - 0.34 * pan)
        orr_R += voice.astype(np.float32) * swell * (0.68 + 0.34 * pan)

    # Deep Interstellar Cosmic Sub-Bass Organ Pedal (A1=55, F1=43.65, C2=65.41, G1=49.00)
    sub4_schedule = [
        (34.0, 36.0, 55.00, 0.42),   # Am
        (36.0, 38.0, 43.65, 0.44),   # F
        (38.0, 40.0, 65.41, 0.42),   # C
        (40.0, 42.0, 49.00, 0.44),   # G
        (42.0, 44.0, 55.00, 0.48),   # Am
        (44.0, 46.0, 43.65, 0.50),   # F
        (46.0, 48.0, 65.41, 0.48),   # C
        (48.0, 50.0, 49.00, 0.50),   # G
        (50.0, 52.0, 55.00, 0.58),   # Am climax
        (52.0, 54.0, 43.65, 0.60),   # F climax
        (54.0, 56.0, 65.41, 0.58),   # C climax
        (56.0, 57.0, 49.00, 0.56),   # G swell
        (57.0, 60.0, 55.00, 0.52),   # Am resolution
    ]
    sub4 = np.zeros(n4, dtype=np.float32)
    for ts0, ts1, f_s, gain in sub4_schedule:
        i0 = max(0, int((ts0 - 34.0) * SR))
        i1 = min(n4, int((ts1 - 34.0) * SR))
        if i1 <= i0:
            continue
        st = np.arange(i1 - i0, dtype=np.float64) / SR
        fade = np.ones(i1 - i0, dtype=np.float64)
        fl = min(len(fade) // 4, int(0.14 * SR))
        if fl > 1:
            fade[:fl] = np.linspace(0.0, 1.0, fl)
            fade[-fl:] = np.linspace(1.0, 0.0, fl)
        drive = 0.85 + 0.15 * np.sin(2.0 * np.pi * 2.0 * st)
        wave = np.sin(2.0 * np.pi * f_s * st) + 0.40 * np.sin(4.0 * np.pi * f_s * st) + 0.12 * np.sin(6.0 * np.pi * f_s * st)
        sub4[i0:i1] += (wave * gain * fade * drive).astype(np.float32)

    # Subtle booming cinematic downbeat pulse during Melody & Climax (42s–58s)
    for hit_t in [42.0, 44.0, 46.0, 48.0, 50.0, 51.0, 52.0, 53.0, 54.0, 55.0, 56.0, 57.0, 58.0]:
        i0 = int((hit_t - 34.0) * SR)
        hlen = min(n4 - i0, int(0.45 * SR))
        if 0 <= i0 and hlen > 10:
            ht = np.arange(hlen, dtype=np.float64) / SR
            hg = 0.26 if hit_t < 50.0 else 0.36
            hp = 2.0 * np.pi * (44.0 * ht + 50.0 * (1.0 - np.exp(-ht * 15.0)) / 15.0)
            sub4[i0 : i0 + hlen] += (np.sin(hp) * np.exp(-ht * 8.0) * hg).astype(np.float32)

    orr_stereo = np.stack([orr_L + sub4 * 0.70, orr_R + sub4 * 0.70], axis=1)
    # Massive lush cosmic cathedral hall reverb (silky high roll-off, zero harsh buzz)
    orr_fx = Pedalboard([
        LowpassFilter(cutoff_frequency_hz=3200.0),
        PeakFilter(cutoff_frequency_hz=460.0, gain_db=1.8, q=0.8),
        Reverb(room_size=0.90, damping=0.44, wet_level=0.45, dry_level=0.76, width=0.98),
    ])
    orr_wet = orr_fx(orr_stereo.T, SR).T.astype(np.float32)
    left[m4] += orr_wet[:, 0]
    right[m4] += orr_wet[:, 1]

    # =========================================================================
    # 3. LAYER 3 FOLEY & MILESTONE IMPACTS + OBSERVATORY COSMIC SPACE
    # =========================================================================
    # Subtle warm cosmic observatory air bed
    air_raw = rng.normal(0.0, 1.0, n_samples).astype(np.float32)
    sos_air = butter(2, [110.0, 620.0], btype="bandpass", fs=SR, output="sos")
    obs_air = sosfilt(sos_air, air_raw).astype(np.float32) * 0.045
    left += obs_air
    right += np.roll(obs_air, 1100)

    raw_mix = np.stack([left, right], axis=1).astype(np.float32)

    # Tactile milestone & transition glue
    add_breaker_thunk(raw_mix, t0=0.03, gain=0.42, sr=SR, seed=201)          # Subtle crisp ignition
    add_tape_brake_drop(raw_mix, t0=2.15, gain=0.48, sr=SR, seed=202)        # 100x unzip slowdown brake
    add_milestone_shimmer_hit(raw_mix, t0=20.75, gain=0.66, sr=SR, seed=203) # Perfect Fifth 220+330 Hz bloom!
    add_shutter_slam(raw_mix, t0=24.05, gain=0.52, sr=SR, seed=204)          # 4:5:6 Major ring reveal
    add_shutter_slam(raw_mix, t0=28.82, gain=0.62, sr=SR, seed=205)          # 10:12:15 Minor ratio flip!
    add_shutter_slam(raw_mix, t0=33.85, gain=0.74, sr=SR, seed=206)          # Grand 8-ring Orrery Symphony drop!
    add_milestone_shimmer_hit(raw_mix, t0=60.05, gain=0.46, sr=SR, seed=207) # Seamless loop chord shimmer

    # Lush cosmic space reverb on Acts 1, 2, 3, 5 (leaving Act 4's cathedral reverb clean)
    space_fx = Pedalboard([
        HighpassFilter(cutoff_frequency_hz=28.0),
        LowpassFilter(cutoff_frequency_hz=11000.0),
        Reverb(room_size=0.80, damping=0.48, wet_level=0.34, dry_level=0.80, width=0.94),
    ])
    wet_mix = space_fx(raw_mix.T, SR).T.astype(np.float32)
    wet_ratio = np.where((t >= 34.0) & (t < 60.0), 0.10, np.where((t >= 6.0) & (t < 15.0), 0.45, 0.85)).astype(np.float32)[:, None]
    final_stereo = raw_mix * (1.0 - wet_ratio) + wet_mix * wet_ratio

    # Master via Two-Pass EBU R128 (-11.0 LUFS dynamic musical master)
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
        {"startSec": 0.3,  "endSec": 5.7,  "lines": ["THIS CHORD IS ACTUALLY", "JUST A RHYTHM."]},
        {"startSec": 6.1,  "endSec": 8.5,  "lines": ["TWO ORBITAL RINGS.", "RATIO 3 : 2."]},
        {"startSec": 8.6,  "endSec": 11.8, "lines": ["EVERY 12 O'CLOCK CROSSING", "= ONE BEAT."]},
        {"startSec": 11.9, "endSec": 14.8, "lines": ["NOW SPEED IT UP", "100 TIMES..."]},
        {"startSec": 14.9, "endSec": 17.6, "lines": ["PAST 20 BEATS", "A SECOND..."]},
        {"startSec": 17.7, "endSec": 20.5, "lines": ["...RHYTHM MELTS", "INTO HARMONY."]},
        {"startSec": 20.6, "endSec": 23.9, "lines": ["220 HZ & 330 HZ.", "A PERFECT FIFTH."]},
        {"startSec": 24.1, "endSec": 26.4, "lines": ["ADD A THIRD RING:", "4 : 5 : 6"]},
        {"startSec": 26.5, "endSec": 28.7, "lines": ["A PURE MAJOR CHORD.", "BRIGHT & RADIANT."]},
        {"startSec": 28.9, "endSec": 31.3, "lines": ["SHIFT ONE RATIO:", "10 : 12 : 15"]},
        {"startSec": 31.4, "endSec": 33.9, "lines": ["THE MINOR CHORD.", "PURE COSMIC AWE."]},
        {"startSec": 34.2, "endSec": 37.6, "lines": ["EVERY CHORD IN MUSIC", "IS A FAST POLYRHYTHM."]},
        {"startSec": 37.8, "endSec": 41.8, "lines": ["8 ORBITAL RINGS.", "ONE SHARED CLOCK."]},
        {"startSec": 42.0, "endSec": 47.0, "lines": ["HARMONY IS JUST", "RHYTHM IN FAST-FORWARD."]},
        {"startSec": 47.2, "endSec": 53.5, "lines": ["THE COSMIC ORRERY."]},
        {"startSec": 53.8, "endSec": 59.8, "lines": ["NOW LISTEN AGAIN..."]},
        {"startSec": 60.2, "endSec": 63.7, "lines": ["THIS CHORD IS ACTUALLY", "JUST A RHYTHM."]},
    ]

    # Exact cumulative orbital phases (turns) for Ring A, Ring B, Ring C -> 0.000ms spark alignment!
    phiA = np.cumsum(fA) / SR
    phiB = np.cumsum(fB) / SR
    phiC = np.cumsum(fC) / SR

    def _spark_from_phi(phi_val: float, hz_val: float) -> float:
        if hz_val > 26.0:
            return min(1.0, hz_val / 220.0) * 0.90
        frac = phi_val % 1.0
        # Bright immediate spark right after crossing 0.0 (12 o'clock), decaying smoothly
        if frac < 0.28:
            return float(math.exp(-frac * 14.0))
        return 0.0

    frames_telemetry: list[dict[str, Any]] = []
    log_min, log_max = math.log(1.0), math.log(720.0)

    for f_i in range(n_frames):
        ts = f_i / fps
        s_idx = min(n_samples - 1, int(ts * SR))
        hzA = float(fA[s_idx])
        hzB = float(fB[s_idx])
        hzC = float(fC[s_idx])
        amp_val = float(max(aA[s_idx], aB[s_idx], aC[s_idx]))

        angA = float((phiA[s_idx] * 360.0) % 360.0)
        angB = float((phiB[s_idx] * 360.0) % 360.0)
        angC = float((phiC[s_idx] * 360.0) % 360.0)
        spA = _spark_from_phi(float(phiA[s_idx]), hzA)
        spB = _spark_from_phi(float(phiB[s_idx]), hzB)
        spC = _spark_from_phi(float(phiC[s_idx]), hzC)

        if ts < 6.0:
            phase = "chord-unzip"
            cam = "LAB-02 · SYNC"
            mode = "hz" if hzC >= 20.0 else "puffs"
            led_val = f"{int(round(hzC))}" if hzC >= 20.0 else f"{hzC:.1f}"
            led_unit = "HZ" if hzC >= 20.0 else "BEATS/S"
            led_color = "#38D9F5" if hzC >= 20.0 else "#F6B84E"
            formula_top = "3 : 2"
            sub_line = f"{hzA:.1f} HZ  :  {hzC:.1f} HZ" if hzC < 20 else f"{int(round(hzA))} HZ  :  {int(round(hzC))} HZ  (FIFTH)"
            spec_bars = [0.0] * 8
            hz_curve = max(1.0, hzC)
        elif ts < 24.0:
            phase = "poly-3-2"
            cam = "LAB-02 · 3:2"
            if hzC < 20.0:
                mode = "puffs"
                led_val = f"{hzC:.1f}"
                led_unit = "BEATS/S"
                led_color = "#F6B84E"
                sub_line = f"RING 2: {hzA:.1f}/S  ·  RING 3: {hzC:.1f}/S"
            else:
                mode = "hz"
                led_val = f"{int(round(hzC))}"
                led_unit = "HZ"
                led_color = "#38D9F5" if hzC > 180 else "#60A5FA"
                sub_line = f"A3 {int(round(hzA))} HZ  +  E4 {int(round(hzC))} HZ"
            formula_top = "f₂ / f₁ = 3 / 2"
            spec_bars = [0.0] * 8
            hz_curve = max(1.0, hzC)
        elif ts < 34.0:
            phase = "major-to-minor"
            is_minor = ts >= 28.85
            cam = "LAB-02 · MINOR" if is_minor else "LAB-02 · MAJOR"
            mode = "hz"
            led_val = f"{int(round(hzB))}"
            led_unit = "HZ"
            led_color = "#F25C78" if is_minor else "#34D399"
            formula_top = "10 : 12 : 15" if is_minor else "4 : 5 : 6"
            sub_line = "A3 220 · C4 264 · E4 330 (MINOR)" if is_minor else "A3 220 · C#4 275 · E4 330 (MAJOR)"
            spec_bars = [0.0] * 8
            hz_curve = hzB
        elif ts < 60.0:
            phase = "organ-8rotor"
            cam = "LAB-02 · ORRERY"
            mode = "organ"
            spec_bars = [round(float(ring_envelopes_frame[r, f_i]), 3) for r in range(8)]
            top_r = max(range(8), key=lambda r: (spec_bars[r], r))
            if spec_bars[top_r] > 0.05:
                rc = ORRERY_RINGS[top_r]
                dom_hz = int(round(rc["holes"] * ORRERY_BASE_HZ))
                led_val = f"{dom_hz}"
                led_color = rc["color"]
                sub_line = f"RING {rc['holes']} × 22 HZ  =  {rc['note']}"
            else:
                led_val = "220"
                led_color = "#F6B84E"
                sub_line = "8 ORBITAL RINGS × 22.0 HZ"
            led_unit = "HZ"
            formula_top = "f = n · f₀"
            hz_curve = float(led_val)
        else:
            phase = "loop-rejoin"
            cam = "LAB-02 · SYNC"
            mode = "hz"
            led_val = "330"
            led_unit = "HZ"
            led_color = "#38D9F5"
            formula_top = "3 : 2"
            sub_line = "220 HZ  :  330 HZ  (FIFTH)"
            spec_bars = [0.0] * 8
            hz_curve = 330.0

        curve_y = float(np.clip((math.log(max(1.0, hz_curve)) - log_min) / (log_max - log_min), 0.0, 1.0))

        frames_telemetry.append({
            "p": phase,
            "c": cam,
            "m": mode,
            "v": led_val,
            "u": led_unit,
            "col": led_color,
            "f": formula_top,
            "s": sub_line,
            "a": round(angA, 1),
            "a2": round(angB, 1),
            "a3": round(angC, 1),
            "pf": round(spA, 3),
            "pf2": round(spB, 3),
            "pf3": round(spC, 3),
            "amp": round(amp_val, 3),
            "cy": round(curve_y, 4),
            "r2": round(float(aB[s_idx]), 3),
            "sp": spec_bars,
        })

    timeline = {
        "episodeId": spec.id,
        "category": "lab-sim",
        "experiment": spec.experiment,
        "title": spec.title,
        "hookBanner": spec.hookBanner,
        "accentColor": spec.accentColor,
        "accentGlow": spec.accentGlow,
        "channelHandle": spec.channelHandle,
        "fps": fps,
        "width": spec.width,
        "height": spec.height,
        "durationSec": duration,
        "durationInFrames": n_frames,
        "audioSrc": "active_lab/master_audio.mp3",
        "thresholdNormY": round((math.log(20.0) - log_min) / (log_max - log_min), 4),
        "thresholdUpperLabel": "CHORD",
        "thresholdLowerLabel": "BEAT",
        "scopeHeader": "BEATS/S",
        "organHeader": "COSMIC ORRERY // PIANO ROLL",
        "organSubHeader": "8 RINGS",
        "legendTop": "n = RATIO",
        "legendBottom": "f₀ = CLOCK",
        "organStartSec": 34.0,
        "organEndSec": 60.0,
        "organRotors": ORRERY_RINGS,
        "organNotes": symphony_notes,
        "captions": captions,
        "frames": frames_telemetry,
    }
    return timeline
