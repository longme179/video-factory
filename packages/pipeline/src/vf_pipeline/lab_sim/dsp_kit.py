from __future__ import annotations

"""
Reusable 3-Layer Cinematic Physics Audio DSP Kit (Audio Lab V2) for Category 2 (`lab-sim`).

Every Category 2 experiment composes from 3 cohesive layers:
  Layer 1 — Zero-Seam Continuous Physics Oscillator (turbine/pulse -> harmonic pitch + air-absorption filter)
  Layer 2 — Dark Cinematic Sub-Bass & Atmospheric Drone (36–80 Hz foundation + tension heartbeat pulse)
  Layer 3 — Tactile Industrial Foley & Milestone Impacts (breaker thunk, tape brake, shimmer hit, shutter slam)
"""

import numpy as np
from pedalboard import HighpassFilter, LowpassFilter, Pedalboard, PeakFilter, Reverb
from scipy.signal import butter, sosfilt


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(1e-6, edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def synth_continuous_turbine_osc(
    t: np.ndarray,
    freq_hz: np.ndarray,
    amp: np.ndarray,
    sr: int = 48000,
    rng_seed: int = 42,
    horn_bright: float = 0.72,
) -> np.ndarray:
    """
    Layer 1: Zero-seam physical air-chopper / siren oscillator.
    - Below 20 Hz: deep, weighty, hollow pneumatic turbine puffs (Centroid ~190–280 Hz, ZERO wooden snare clicks!)
    - 14–32 Hz: continuous turbine growl ('brrrrrr') seamlessly locked to cumulative phase phi(t) = ∫f(t)dt
    - Past 20 Hz -> 900 Hz: dark, velvet, distant exponential-horn siren timbre (air-absorbed upper mids)
    """
    n = len(t)
    dt = 1.0 / sr
    rng = np.random.default_rng(rng_seed)
    f = np.maximum(0.0, freq_hz)
    phi = np.cumsum(f) * dt
    w = 2.0 * np.pi * phi

    # --- 1A. Smooth Physical Turbine Pressure Lobes (continuous waveform, zero separate click splice!) ---
    # Exponent narrows pulses gently at very low RPM so each puff feels round & heavy (~25–45ms wide)
    cos_p = np.maximum(0.0, np.cos(w))
    lobe_slow = cos_p ** 10
    lobe_mid = cos_p ** 4
    mid_blend = smoothstep(4.0, 18.0, f)
    pressure_lobe = lobe_slow * (1.0 - mid_blend) + lobe_mid * mid_blend

    # Hollow stator cavity low-end body resonance (42–220 Hz) excited by each air puff
    # Trigger a soft, deep sub-cavity thump (82 Hz -> 42 Hz, ZERO >400 Hz click!) on integer crossings when f < 26 Hz
    crossings = np.flatnonzero(np.floor(phi[1:]) > np.floor(phi[:-1])) + 1
    cavity_sig = np.zeros(n, dtype=np.float32)
    k_len = int(0.145 * sr)
    kt = np.arange(k_len, dtype=np.float64) / sr
    # Deep resonant air-column thump (smooth 8ms attack so zero harsh click!)
    atk_env = 1.0 - np.exp(-kt * 165.0)
    thump_phase = 2.0 * np.pi * (44.0 * kt + 48.0 * (1.0 - np.exp(-kt * 26.0)) / 26.0)
    deep_thump = np.sin(thump_phase) * np.exp(-kt * 19.0) * atk_env * 0.95
    # Second hollow tube body overtone (175 Hz -> 115 Hz — audible even on mobile phone speakers!)
    body_phase = 2.0 * np.pi * (115.0 * kt + 65.0 * (1.0 - np.exp(-kt * 32.0)) / 32.0)
    hollow_body = np.sin(body_phase) * np.exp(-kt * 26.0) * atk_env * 0.58
    # Soft warm compressed-air chuff (200–1050 Hz — clear tactile air puff on phone speakers, zero harsh click!)
    air_raw = rng.normal(0.0, 1.0, k_len).astype(np.float32)
    sos_dark_air = butter(2, [200.0, 1050.0], btype="bandpass", fs=sr, output="sos")
    dark_air = sosfilt(sos_dark_air, air_raw).astype(np.float64) * np.exp(-kt * 24.0) * atk_env * 0.85
    puff_kernel = (deep_thump + hollow_body + dark_air).astype(np.float32)

    for idx in crossings:
        f_here = float(f[idx])
        if f_here > 30.0 or float(amp[idx]) < 1e-4:
            continue
        # Smooth roll-off above 15 Hz so cavity thumps hand off effortlessly to continuous turbine rumble
        w_puff = float(np.clip(1.0 - (f_here - 12.0) / 18.0, 0.0, 1.0)) ** 1.2
        if w_puff <= 0.0:
            continue
        end = min(n, idx + k_len)
        seg = end - idx
        # Scale down slightly as pulses overlap (>8 Hz) to preserve headroom
        density_comp = 1.0 / (1.0 + 0.065 * max(0.0, f_here - 4.0))
        cavity_sig[idx:end] += puff_kernel[:seg] * (w_puff * density_comp * float(amp[idx]) * 0.92)

    # --- 1B. Continuous Turbine Growl Bridge (10–65 Hz) — eliminates the 14–16s dip completely! ---
    # Band-limited continuous pulse-train harmonics (warm low-passed saw-lobe feel)
    growl_env = smoothstep(8.0, 15.5, f) * (1.0 - 0.55 * smoothstep(45.0, 120.0, f))
    growl_wave = (
        0.62 * (pressure_lobe - np.mean(pressure_lobe[: min(n, sr)]))
        + 0.58 * np.sin(w)
        + 0.42 * np.sin(2.0 * w + 0.2)
        + 0.28 * np.sin(3.0 * w + 0.5)
        + 0.16 * np.sin(4.0 * w + 0.9)
    )
    sos_growl_lp = butter(2, 340.0, btype="lowpass", fs=sr, output="sos")
    growl_sig = sosfilt(sos_growl_lp, growl_wave).astype(np.float32) * growl_env * amp * 0.68

    # --- 1C. Velvety Distant Exponential-Horn Siren Wave (blooms seamlessly from 16 Hz -> 900 Hz) ---
    horn_blend = smoothstep(16.0, 34.0, f)
    # Organic motor air flutter & twin-port micro-chorus (adds colossal analog width, zero sterile synth!)
    flutter = 1.0 + 0.028 * np.sin(2.0 * np.pi * 5.2 * t) + 0.018 * np.sin(2.0 * np.pi * 9.3 * t)
    w_chorus = w * 1.0016 + 0.35 * np.sin(2.0 * np.pi * 0.45 * t)

    # Dark horn harmonic balance (roll off upper harmonics so centroid stays velvety ~600 Hz!)
    hi_tame = np.clip(1.0 - (f - 280.0) / 700.0, 0.25, 1.0)
    horn_raw = (
        1.00 * np.sin(w)
        + 0.32 * np.sin(w_chorus)
        + (0.44 * horn_bright * hi_tame) * np.sin(2.0 * w + 0.22)
        + (0.20 * horn_bright * hi_tame) * np.sin(3.0 * w + 0.65)
        + (0.08 * horn_bright * hi_tame) * np.sin(4.0 * w + 1.15)
    ) * 0.46 * flutter

    # Subtle continuous rushing wind inside the horn throat
    throat_raw = rng.normal(0.0, 1.0, n).astype(np.float32)
    sos_throat = butter(2, [320.0, 1350.0], btype="bandpass", fs=sr, output="sos")
    throat_air = sosfilt(sos_throat, throat_raw).astype(np.float32) * 0.045 * np.clip(f / 380.0, 0.0, 1.0)

    horn_sig = (horn_raw + throat_air) * horn_blend * amp

    # Combine all 3 phase-locked regimes + apply atmospheric distance air-absorption roll-off (>2.35 kHz)
    combined = (cavity_sig + growl_sig + horn_sig).astype(np.float32)
    sos_air_abs = butter(2, 2350.0, btype="lowpass", fs=sr, output="sos")
    return sosfilt(sos_air_abs, combined).astype(np.float32)


def synth_cinematic_sub_drone(
    t: np.ndarray,
    segments: list[tuple[float, float, float, float, float]],
    sr: int = 48000,
) -> np.ndarray:
    """
    Layer 2: Dark Cinematic Sub-Bass & Atmospheric Drone (36–80 Hz foundation).
    Each segment: (t_start, t_end, root_hz, gain, pulse_hz).
    - Adds analog stereo detuned sub warmth (D1 36.7 Hz / D2 73.4 Hz / G#1 53 Hz)
    - If pulse_hz > 0, adds a brooding slow heartbeat swell for pre-drop tension!
    """
    n = len(t)
    out_L = np.zeros(n, dtype=np.float32)
    out_R = np.zeros(n, dtype=np.float32)

    for ts0, ts1, f_root, gain, pulse_hz in segments:
        i0 = max(0, int(ts0 * sr))
        i1 = min(n, int(ts1 * sr))
        if i1 <= i0:
            continue
        seg_t = np.arange(i1 - i0, dtype=np.float64) / sr
        env = np.ones(i1 - i0, dtype=np.float64)
        fade_in = min(len(env) // 3, int(0.45 * sr))
        fade_out = min(len(env) // 3, int(0.45 * sr))
        if fade_in > 1:
            env[:fade_in] = np.linspace(0.0, 1.0, fade_in) ** 1.3
        if fade_out > 1:
            env[-fade_out:] = np.linspace(1.0, 0.0, fade_out) ** 1.3

        # Slow analog breathing + optional ominous heartbeat pulse
        breath = 0.88 + 0.12 * np.sin(2.0 * np.pi * 0.28 * seg_t)
        if pulse_hz > 0.0:
            pulse = 0.68 + 0.32 * (0.5 + 0.5 * np.sin(2.0 * np.pi * pulse_hz * seg_t - np.pi / 2)) ** 1.8
            breath = breath * pulse

        # Deep sub fundamental + warm 2nd harmonic + gentle stereo detuned low pad
        sub_L = (
            1.00 * np.sin(2.0 * np.pi * f_root * seg_t)
            + 0.42 * np.sin(2.0 * np.pi * (f_root * 2.002) * seg_t + 0.3)
            + 0.14 * np.sin(2.0 * np.pi * (f_root * 2.997) * seg_t + 0.9)
        )
        sub_R = (
            1.00 * np.sin(2.0 * np.pi * (f_root * 1.003) * seg_t + 0.5)
            + 0.42 * np.sin(2.0 * np.pi * (f_root * 1.998) * seg_t + 0.8)
            + 0.14 * np.sin(2.0 * np.pi * (f_root * 3.004) * seg_t + 1.4)
        )
        out_L[i0:i1] += (sub_L * env * breath * gain).astype(np.float32)
        out_R[i0:i1] += (sub_R * env * breath * gain).astype(np.float32)

    return np.stack([out_L, out_R], axis=1)


def add_breaker_thunk(stereo: np.ndarray, t0: float, gain: float = 0.75, sr: int = 48000, seed: int = 1) -> None:
    """Layer 3 Foley: Heavy industrial steel relay / power-breaker THUNK + 36 Hz transformer drop."""
    n = stereo.shape[0]
    i0 = max(0, int(t0 * sr))
    length = min(n - i0, int(0.85 * sr))
    if length <= 16:
        return
    rng = np.random.default_rng(seed)
    t = np.arange(length, dtype=np.float64) / sr

    # Heavy mechanical metallic switch clack (two micro-impacts 28ms apart: latch + lock)
    clack_noise = rng.normal(0.0, 1.0, length).astype(np.float32)
    sos_metal = butter(2, [320.0, 2200.0], btype="bandpass", fs=sr, output="sos")
    metal = sosfilt(sos_metal, clack_noise).astype(np.float64)
    latch = metal * (np.exp(-t * 65.0) * 0.7 + np.exp(-np.maximum(0.0, t - 0.032) * 55.0) * (t >= 0.032) * 0.9)

    # Resonant steel cabinet clang (185 Hz & 420 Hz)
    clang = (np.sin(2.0 * np.pi * 185.0 * t) * 0.45 + np.sin(2.0 * np.pi * 420.0 * t) * 0.22) * np.exp(-t * 28.0)

    # Colossal transformer sub-boom (86 Hz -> 36 Hz)
    boom_phase = 2.0 * np.pi * (36.0 * t + 52.0 * (1.0 - np.exp(-t * 11.0)) / 11.0)
    boom = np.sin(boom_phase) * np.exp(-t * 4.2) * 1.05

    hit = ((latch * 0.55 + clang * 0.45 + boom) * gain).astype(np.float32)
    stereo[i0 : i0 + length, 0] += hit
    stereo[i0 : i0 + length, 1] += np.roll(hit, 14)


def add_tape_brake_drop(stereo: np.ndarray, t0: float, gain: float = 0.62, sr: int = 48000, seed: int = 2) -> None:
    """Layer 3 Foley: Smooth pitch-dropping pneumatic/tape-brake whoosh + quiet room latch."""
    n = stereo.shape[0]
    i0 = max(0, int(t0 * sr))
    length = min(n - i0, int(0.95 * sr))
    if length <= 16:
        return
    rng = np.random.default_rng(seed)
    t = np.arange(length, dtype=np.float64) / sr

    # Pitch-dropping motor brake sweep (260 Hz -> 42 Hz)
    f_drop = 42.0 + 218.0 * np.exp(-t * 5.2)
    phi = np.cumsum(f_drop) / sr
    sweep = np.sin(2.0 * np.pi * phi) * np.exp(-t * 3.8) * (1.0 - np.exp(-t * 60.0))

    # Dark air-brake exhale whoosh
    raw = rng.normal(0.0, 1.0, length).astype(np.float32)
    sos_whoosh = butter(2, [180.0, 1100.0], btype="bandpass", fs=sr, output="sos")
    whoosh = sosfilt(sos_whoosh, raw).astype(np.float64) * np.exp(-t * 5.5) * 0.65

    fx = ((sweep * 0.72 + whoosh * 0.65) * gain).astype(np.float32)
    stereo[i0 : i0 + length, 0] += fx * 0.95
    stereo[i0 : i0 + length, 1] += np.roll(fx, 32) * 1.05


def add_milestone_shimmer_hit(stereo: np.ndarray, t0: float, gain: float = 0.58, sr: int = 48000, seed: int = 3) -> None:
    """Layer 3 Foley: Deep cinematic sub-impact + airy metallic high-frequency shimmer (marks key physics milestones)."""
    n = stereo.shape[0]
    i0 = max(0, int(t0 * sr))
    length = min(n - i0, int(1.35 * sr))
    if length <= 16:
        return
    rng = np.random.default_rng(seed)
    t = np.arange(length, dtype=np.float64) / sr

    # Deep sub-punch (74 Hz -> 37 Hz)
    sub_p = 2.0 * np.pi * (37.0 * t + 38.0 * (1.0 - np.exp(-t * 14.0)) / 14.0)
    sub = np.sin(sub_p) * np.exp(-t * 3.2) * (1.0 - np.exp(-t * 90.0))

    # Silky high-frequency air/metallic shimmer (2.4–6.5 kHz) — gives crisp cinematic sheen
    raw = rng.normal(0.0, 1.0, length).astype(np.float32)
    sos_shim = butter(2, [2400.0, 6500.0], btype="bandpass", fs=sr, output="sos")
    shim_L = sosfilt(sos_shim, raw).astype(np.float64) * np.exp(-t * 2.8) * (1.0 - np.exp(-t * 25.0)) * 0.34
    raw_r = rng.normal(0.0, 1.0, length).astype(np.float32)
    shim_R = sosfilt(sos_shim, raw_r).astype(np.float64) * np.exp(-t * 2.8) * (1.0 - np.exp(-t * 25.0)) * 0.34

    # Subtle glassy octave harmonic glint (D6 = 1174.6 Hz)
    glint = np.sin(2.0 * np.pi * 1174.66 * t) * np.exp(-t * 4.5) * 0.14

    stereo[i0 : i0 + length, 0] += ((sub * 0.85 + shim_L + glint) * gain).astype(np.float32)
    stereo[i0 : i0 + length, 1] += ((sub * 0.85 + shim_R + glint) * gain).astype(np.float32)


def add_shutter_slam(stereo: np.ndarray, t0: float, gain: float = 0.65, sr: int = 48000, seed: int = 4) -> None:
    """Layer 3 Foley: Heavy pneumatic steel shutter slam + dark air-pressure rush (transitions & reveals)."""
    n = stereo.shape[0]
    i0 = max(0, int(t0 * sr))
    length = min(n - i0, int(0.80 * sr))
    if length <= 16:
        return
    rng = np.random.default_rng(seed)
    t = np.arange(length, dtype=np.float64) / sr

    # Heavy pneumatic thump
    p = 2.0 * np.pi * (42.0 * t + 70.0 * (1.0 - np.exp(-t * 16.0)) / 16.0)
    thump = np.sin(p) * np.exp(-t * 5.8)

    # Metallic housing knock
    raw = rng.normal(0.0, 1.0, length).astype(np.float32)
    sos_k = butter(2, [240.0, 1650.0], btype="bandpass", fs=sr, output="sos")
    knock = sosfilt(sos_k, raw).astype(np.float64) * np.exp(-t * 36.0) * 0.62

    hit = ((thump * 0.88 + knock * 0.55) * gain).astype(np.float32)
    stereo[i0 : i0 + length, 0] += hit
    stereo[i0 : i0 + length, 1] += np.roll(hit, 22)


def apply_distant_valley_space(
    stereo: np.ndarray,
    wet_mask: np.ndarray,
    sr: int = 48000,
) -> np.ndarray:
    """Atmospheric valley/canyon space & warm analog midrange sculpting for distant sirens."""
    fx = Pedalboard([
        HighpassFilter(cutoff_frequency_hz=28.0),
        PeakFilter(cutoff_frequency_hz=580.0, gain_db=2.2, q=0.85),
        LowpassFilter(cutoff_frequency_hz=9500.0),
        Reverb(room_size=0.82, damping=0.56, wet_level=0.38, dry_level=0.78, width=0.92),
    ])
    wet = fx(stereo.T, sr).T.astype(np.float32)
    m = wet_mask.astype(np.float32)[:, None]
    return stereo * (1.0 - m) + wet * m
