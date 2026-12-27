from __future__ import annotations

"""
Hybrid Minimalist Authority + Tactile Data-Sonification DSP Engine for Category 3 (`wealth-machine`).

Combines:
  1. Calm British authority narrator (Kokoro bm_george, -0.8 semitone + dual-stage broadcast warmth)
  2. Swiss Watchmaker Mechanical Foley (4 Hz escapement tick, Solari split-flap clacks, heavy vault lock)
  3. Pentatonic Metallic Coin Cascades (pitches climb organically as compound interest accelerates!)
  4. Inflation Furnace Low-End Ember Hiss (left-panned tactile erosion texture)
  5. Dark Minimalist Felt Piano + Bowed Cello Swell (ducked cleanly beneath voice, blooming in ASMR pauses!)
  6. Two-Pass EBU R128 Mastering (-10.5 LUFS, LRA 5.5 LU, TP -0.5 dB)
"""

import json
import re
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from pedalboard import (
    Clipping,
    Compressor,
    Distortion,
    HighpassFilter,
    Limiter,
    LowpassFilter,
    PeakFilter,
    Pedalboard,
    PitchShift,
    Reverb,
)
from scipy.signal import butter, resample_poly, sosfilt

from ..lab_sim.dsp_kit import add_breaker_thunk, add_milestone_shimmer_hit, add_shutter_slam, smoothstep

SR = 48000

# D-major / B-minor warm luxury pentatonic coin chime scale (Hz)
COIN_SCALE_HZ = [
    587.33,   # D5
    659.25,   # E5
    739.99,   # F#5
    880.00,   # A5
    987.77,   # B5
    1174.66,  # D6
    1318.51,  # E6
    1479.98,  # F#6
    1760.00,  # A6
    1975.53,  # B6
    2349.32,  # D7
]


def _load_voice_48k(voice_wav: Path, target_samples: int) -> np.ndarray:
    data, sr = sf.read(str(voice_wav), dtype="float32")
    if data.ndim == 2:
        data = np.mean(data, axis=1)
    if sr != SR:
        g = int(np.gcd(sr, SR))
        data = resample_poly(data, SR // g, sr // g).astype(np.float32)
    out = np.zeros(target_samples, dtype=np.float32)
    n = min(len(data), target_samples)
    out[:n] = data[:n]
    return out


def _process_luxury_narrator(voice_mono: np.ndarray) -> np.ndarray:
    """Broadcast-grade warm British documentary chain (bm_george -0.8st, zero harshness)."""
    board = Pedalboard([
        HighpassFilter(cutoff_frequency_hz=72.0),
        PitchShift(semitones=-0.75),
        PeakFilter(cutoff_frequency_hz=175.0, gain_db=2.2, q=0.9),
        PeakFilter(cutoff_frequency_hz=3100.0, gain_db=1.6, q=1.1),
        Compressor(threshold_db=-20.0, ratio=3.0, attack_ms=8.0, release_ms=110.0),
        Distortion(drive_db=1.5),
        Compressor(threshold_db=-12.0, ratio=2.4, attack_ms=4.0, release_ms=70.0),
        Limiter(threshold_db=-1.0, release_ms=60.0),
    ])
    processed = board(voice_mono[None, :], SR)[0].astype(np.float32)
    # Normalize narrator active RMS solidly to -14.5 dBFS so it commands authority over the ASMR bed
    active = processed[np.abs(processed) > 0.015]
    if len(active) > 1000:
        cur_rms = float(np.sqrt(np.mean(active ** 2)) + 1e-9)
        target_rms = 10.0 ** (-14.5 / 20.0)
        processed *= min(3.0, target_rms / cur_rms)
    return processed


def _make_coin_clink(freq_hz: float, duration_sec: float = 0.24, bright: float = 1.0, rng_seed: int = 1) -> np.ndarray:
    """Realistic minted brass/gold coin metallic chime + delicate micro-strike transient."""
    n = int(duration_sec * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(rng_seed)
    atk = 1.0 - np.exp(-t * 900.0)
    # Inharmonic metallic coin partials (1.0, 2.32, 3.85 — authentic minted metal ring, not pure sine!)
    ring = (
        1.00 * np.sin(2.0 * np.pi * freq_hz * t) * np.exp(-t * 14.0)
        + (0.48 * bright) * np.sin(2.0 * np.pi * (freq_hz * 2.31) * t + 0.4) * np.exp(-t * 24.0)
        + (0.22 * bright) * np.sin(2.0 * np.pi * (freq_hz * 3.84) * t + 1.1) * np.exp(-t * 42.0)
    )
    # Crisp 4ms brass contact ping
    ping = rng.normal(0.0, 1.0, n).astype(np.float32)
    sos_p = butter(2, [2800.0, 7200.0], btype="bandpass", fs=SR, output="sos")
    ping_f = sosfilt(sos_p, ping).astype(np.float64) * np.exp(-t * 240.0) * 0.28
    return ((ring * 0.65 + ping_f) * atk).astype(np.float32)


def _add_split_flap_clack(stereo: np.ndarray, t0: float, gain: float = 0.26, seed: int = 1) -> None:
    """Crisp Solari airport/watchmaker mechanical split-flap card clack."""
    n = stereo.shape[0]
    i0 = max(0, int(t0 * SR))
    length = min(n - i0, int(0.048 * SR))
    if length <= 16:
        return
    rng = np.random.default_rng(seed)
    t = np.arange(length, dtype=np.float64) / SR
    noise = rng.normal(0.0, 1.0, length).astype(np.float32)
    sos = butter(2, [950.0, 4800.0], btype="bandpass", fs=SR, output="sos")
    flap = sosfilt(sos, noise).astype(np.float64) * np.exp(-t * 155.0)
    body = np.sin(2.0 * np.pi * 340.0 * t) * np.exp(-t * 110.0) * 0.45
    sig = ((flap * 0.85 + body) * gain).astype(np.float32)
    stereo[i0 : i0 + length, 0] += sig
    stereo[i0 : i0 + length, 1] += np.roll(sig, 6)


def _synth_swiss_watch_bed(n_samples: int, active_mask: np.ndarray) -> np.ndarray:
    """Delicate 4 Hz Swiss mechanical watch escapement tick (tactile luxury ASMR bed)."""
    rng = np.random.default_rng(1790)
    out = np.zeros((n_samples, 2), dtype=np.float32)
    # Build two micro-ticks ("tick" slightly brighter than "tock")
    k_len = int(0.022 * SR)
    kt = np.arange(k_len, dtype=np.float64) / SR
    sos_t = butter(2, [2400.0, 6200.0], btype="bandpass", fs=SR, output="sos")
    raw1 = sosfilt(sos_t, rng.normal(0.0, 1.0, k_len).astype(np.float32)).astype(np.float64)
    tick = (raw1 * np.exp(-kt * 290.0) * 0.7 + np.sin(2.0 * np.pi * 4100.0 * kt) * np.exp(-kt * 360.0) * 0.25).astype(np.float32)
    tock = (raw1 * np.exp(-kt * 260.0) * 0.55 + np.sin(2.0 * np.pi * 3300.0 * kt) * np.exp(-kt * 340.0) * 0.22).astype(np.float32)

    step = int(0.25 * SR)  # 4 ticks/second = classic Swiss 28,800 vph rhythm feel
    for k, i0 in enumerate(range(int(0.5 * SR), n_samples - k_len, step)):
        g = float(active_mask[i0]) * 0.14
        if g <= 1e-4:
            continue
        kern = tick if k % 2 == 0 else tock
        out[i0 : i0 + k_len, 0] += kern * g * (0.92 if k % 2 == 0 else 1.08)
        out[i0 : i0 + k_len, 1] += kern * g * (1.08 if k % 2 == 0 else 0.92)
    return out


def _synth_luxury_score(n_samples: int, duration_sec: float, swell_curve: np.ndarray) -> np.ndarray:
    """
    Minimalist Luxury Documentary Score (Dark Felt Piano + Warm Bowed Cello + Deep D1 Sub-Pad).
    Starts whisper-quiet & moody, then blooms into awe-inspiring warmth as Years 20->30 hit the hockey-stick!
    """
    t = np.arange(n_samples, dtype=np.float64) / SR
    L = np.zeros(n_samples, dtype=np.float32)
    R = np.zeros(n_samples, dtype=np.float32)

    # Chord progression in D-major / B-minor luxury documentary style (each bar = 4.0s, subtle & spacious)
    # Bm -> Gmaj7 -> Dmaj9 -> Aadd9 (emotional, intelligent, timeless!)
    chords = [
        (61.74, [123.47, 146.83, 220.00, 293.66]),   # Bm7
        (49.00, [98.00,  146.83, 185.00, 246.94]),   # Gmaj7
        (73.42, [146.83, 185.00, 220.00, 277.18]),   # Dmaj9
        (55.00, [110.00, 164.81, 220.00, 246.94]),   # Aadd9
    ]

    bar_sec = 4.0
    n_bars = int(np.ceil(duration_sec / bar_sec))
    for b in range(n_bars):
        t0 = b * bar_sec
        t1 = min(duration_sec, (b + 1) * bar_sec)
        i0 = int(t0 * SR)
        i1 = int(t1 * SR)
        if i1 <= i0:
            continue
        seg_t = np.arange(i1 - i0, dtype=np.float64) / SR
        bass_f, notes = chords[b % len(chords)]

        # Smooth cello bow envelope
        env = np.ones(i1 - i0, dtype=np.float64)
        fl = min(len(env) // 3, int(0.65 * SR))
        if fl > 1:
            env[:fl] = np.linspace(0.0, 1.0, fl) ** 1.4
            env[-fl:] = np.linspace(1.0, 0.0, fl) ** 1.4

        # Deep warm contrabass / cello foundation
        cello = (
            1.00 * np.sin(2.0 * np.pi * bass_f * seg_t)
            + 0.42 * np.sin(2.0 * np.pi * (bass_f * 2.002) * seg_t + 0.3)
            + 0.16 * np.sin(2.0 * np.pi * (bass_f * 3.0) * seg_t + 0.8)
        ) * 0.24 * env

        pad_L = cello.copy()
        pad_R = cello.copy()
        for idx, nf in enumerate(notes):
            vib = 0.0025 * np.sin(2.0 * np.pi * 4.2 * seg_t + idx)
            voice = (
                np.sin(2.0 * np.pi * nf * seg_t + vib) * 0.65
                + np.sin(2.0 * np.pi * (nf * 2.0) * seg_t) * 0.14
            ) * 0.11 * env
            pan = -0.35 + (idx / max(1, len(notes) - 1)) * 0.70
            pad_L += voice * (0.65 - 0.3 * pan)
            pad_R += voice * (0.65 + 0.3 * pan)

            # Soft felt-piano arpeggio note staggered every 0.9s inside the bar
            p_start = int(min(i1 - i0 - 1, (0.15 + idx * 0.88) * SR))
            p_len = min(i1 - i0 - p_start, int(2.6 * SR))
            if p_len > 100:
                pt = np.arange(p_len, dtype=np.float64) / SR
                p_atk = 1.0 - np.exp(-pt * 180.0)
                felt = (
                    np.sin(2.0 * np.pi * (nf * 2.0) * pt) * 0.85
                    + np.sin(2.0 * np.pi * (nf * 4.0) * pt) * 0.15 * np.exp(-pt * 4.5)
                ) * np.exp(-pt * 1.45) * p_atk * 0.14
                pad_L[p_start : p_start + p_len] += felt * (0.6 - 0.25 * pan)
                pad_R[p_start : p_start + p_len] += felt * (0.6 + 0.25 * pan)

        L[i0:i1] += pad_L.astype(np.float32)
        R[i0:i1] += pad_R.astype(np.float32)

    score = np.stack([L, R], axis=1) * swell_curve[:, None].astype(np.float32)
    fx = Pedalboard([
        LowpassFilter(cutoff_frequency_hz=1850.0),
        Reverb(room_size=0.82, damping=0.55, wet_level=0.44, dry_level=0.72, width=0.92),
    ])
    return fx(score.T, SR).T.astype(np.float32)


def build_wealth_hybrid_master(
    voice_wav: Path,
    duration_sec: float,
    coin_events: list[dict[str, Any]],
    flap_times: list[float],
    milestone_times: dict[str, float],
    build_dir: Path,
    target_lufs: float = -10.5,
    target_lra: float = 5.5,
) -> tuple[Path, Path]:
    """Mix narrator + tactile Swiss coin/flap sonification + luxury felt-piano/cello bed -> Two-Pass -10.5 LUFS."""
    n_samples = int(round(duration_sec * SR))
    t = np.arange(n_samples, dtype=np.float64) / SR
    rng = np.random.default_rng(777)

    # 1. Process Narrator Voice
    voice_raw = _load_voice_48k(voice_wav, n_samples)
    voice_clean = _process_luxury_narrator(voice_raw)

    # Compute smooth voice activity envelope for intelligent sidechain ducking (BGM & ASMR bloom during pauses!)
    win = int(0.18 * SR)
    v_abs = np.abs(voice_clean)
    kernel = np.ones(win, dtype=np.float32) / win
    v_env = np.convolve(v_abs, kernel, mode="same")
    # Smooth sidechain duck factor: 1.0 during ASMR pauses -> 0.42 while narrator speaks
    duck = 1.0 - 0.58 * np.clip(v_env / 0.055, 0.0, 1.0)

    # 2. Tactile Physics SFX Bus (Coins + Split-Flap + Swiss Escapement + Inflation Furnace + Milestones)
    sfx = np.zeros((n_samples, 2), dtype=np.float32)

    # Subtle Swiss watch escapement running across simulation years (1s -> end-3s)
    watch_mask = smoothstep(1.0, 2.5, t) * (1.0 - smoothstep(duration_sec - 4.0, duration_sec - 1.5, t))
    sfx += _synth_swiss_watch_bed(n_samples, watch_mask)

    # Inflation furnace low-end warm ember rumble (panned slightly left, growing across Years 10 -> 30)
    furnace_start = milestone_times.get("year10", duration_sec * 0.30)
    furnace_end = milestone_times.get("year30", duration_sec * 0.82)
    f_raw = rng.normal(0.0, 1.0, n_samples).astype(np.float32)
    sos_ember = butter(2, [55.0, 260.0], btype="bandpass", fs=SR, output="sos")
    ember = sosfilt(sos_ember, f_raw).astype(np.float32)
    ember_env = smoothstep(furnace_start, furnace_start + 5.0, t) * (1.0 - smoothstep(furnace_end + 1.0, furnace_end + 3.5, t)) * 0.16
    sfx[:, 0] += ember * ember_env * 1.15
    sfx[:, 1] += np.roll(ember, 480) * ember_env * 0.55

    # Solari Split-Flap mechanical clacks on each year increment
    for idx, ft in enumerate(flap_times):
        _add_split_flap_clack(sfx, ft, gain=0.22, seed=500 + idx)

    # Tactile Minted Coin Cascades (pitches climb pentatonic scale as compound wealth grows!)
    # Cache kernels by scale index for speed
    coin_cache: dict[tuple[int, int], np.ndarray] = {}
    for idx, ev in enumerate(coin_events):
        ts = float(ev["tSec"])
        i0 = int(ts * SR)
        if i0 < 0 or i0 >= n_samples - 200:
            continue
        chamber = ev["chamber"]
        kind = ev["kind"]
        # Progress 0..1 determines musical pitch climbing the warm luxury pentatonic scale!
        prog = float(ev.get("prog", 0.0))
        if kind == "ash":
            # Muffled dull low-pitched erosion thud on left inflation chamber
            s_idx = 0
            freq = 165.0 + (idx % 3) * 18.0
            gain = 0.08
            bright = 0.25
        elif kind == "interest":
            s_idx = min(len(COIN_SCALE_HZ) - 1, int(prog * len(COIN_SCALE_HZ)))
            freq = COIN_SCALE_HZ[s_idx]
            gain = 0.13 + 0.06 * prog
            bright = 1.0
        else:
            # Principal coin drop (Act 1 cold open cascade)
            s_idx = idx % 5
            freq = COIN_SCALE_HZ[s_idx]
            gain = 0.12
            bright = 0.85

        key = (int(freq), 1 if bright > 0.5 else 0)
        if key not in coin_cache:
            coin_cache[key] = _make_coin_clink(freq, duration_sec=0.22, bright=bright, rng_seed=idx + 1)
        kern = coin_cache[key]
        end = min(n_samples, i0 + len(kern))
        seg = end - i0
        pan = -0.38 if chamber == "L" else 0.38
        sfx[i0:end, 0] += kern[:seg] * gain * (0.68 - 0.30 * pan)
        sfx[i0:end, 1] += kern[:seg] * gain * (0.68 + 0.30 * pan)

    # Heavy tactile Swiss vault impacts on major story milestones
    add_breaker_thunk(sfx, t0=0.05, gain=0.45, sr=SR, seed=901)
    if "year10" in milestone_times:
        add_shutter_slam(sfx, t0=milestone_times["year10"], gain=0.35, sr=SR, seed=902)
    if "year20" in milestone_times:
        add_shutter_slam(sfx, t0=milestone_times["year20"], gain=0.42, sr=SR, seed=903)
    if "year30" in milestone_times:
        add_milestone_shimmer_hit(sfx, t0=milestone_times["year30"], gain=0.58, sr=SR, seed=904)
    add_breaker_thunk(sfx, t0=max(1.0, duration_sec - 1.2), gain=0.36, sr=SR, seed=905)

    # Soft-clip & give subtle vault acoustic room sheen to SFX bus (so crisp coins never duck narrator!)
    sfx_fx = Pedalboard([
        HighpassFilter(cutoff_frequency_hz=35.0),
        Reverb(room_size=0.48, damping=0.55, wet_level=0.24, dry_level=0.86, width=0.88),
        Clipping(threshold_db=-4.0),
        Limiter(threshold_db=-2.8, release_ms=45.0),
    ])
    sfx_polished = sfx_fx(sfx.T, SR).T.astype(np.float32)

    # 3. Minimalist Luxury Score (Felt Piano + Bowed Cello) swelling gracefully into Years 20->30 climax
    y10 = milestone_times.get("year10", duration_sec * 0.30)
    y30 = milestone_times.get("year30", duration_sec * 0.80)
    score_swell = (0.36 + 0.56 * smoothstep(y10, y30, t)) * (1.0 - 0.40 * smoothstep(duration_sec - 3.5, duration_sec, t))
    score_stereo = _synth_luxury_score(n_samples, duration_sec, score_swell)

    # 4. Intelligent Mix: Voice center-front + Ducking on BGM & subtle ducking on SFX so ASMR pauses bloom!
    sfx_duck = 0.65 + 0.35 * duck
    bgm_duck = 0.45 + 0.55 * duck
    mix_L = voice_clean * 0.92 + sfx_polished[:, 0] * sfx_duck * 0.78 + score_stereo[:, 0] * bgm_duck * 0.64
    mix_R = voice_clean * 0.92 + sfx_polished[:, 1] * sfx_duck * 0.78 + score_stereo[:, 1] * bgm_duck * 0.64
    raw_master = np.stack([mix_L, mix_R], axis=1).astype(np.float32)

    # Gentle console glue
    glue = Pedalboard([
        HighpassFilter(cutoff_frequency_hz=30.0),
        Compressor(threshold_db=-13.0, ratio=2.0, attack_ms=15.0, release_ms=140.0),
        Limiter(threshold_db=-1.0, release_ms=70.0),
    ])
    glued = glue(raw_master.T, SR).T.astype(np.float32)

    build_dir.mkdir(parents=True, exist_ok=True)
    pre_wav = build_dir / "wealth_premaster.wav"
    master_wav = build_dir / "master_audio.wav"
    master_mp3 = build_dir / "master_audio.mp3"
    sf.write(str(pre_wav), glued, SR, subtype="PCM_24")

    # Two-Pass EBU R128 mastering (-10.5 LUFS TikTok CRP + Luxury Dynamic Clarity)
    pass1 = subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner",
            "-i", str(pre_wav),
            "-af", f"loudnorm=I={target_lufs}:TP=-0.5:LRA={target_lra}:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stderr

    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", pass1, re.S)
    if m:
        stats = json.loads(m.group(0))
        ln = (
            f"loudnorm=I={target_lufs}:TP=-0.5:LRA={target_lra}:"
            f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
            f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
            f"offset={stats['target_offset']}:linear=true"
        )
    else:
        ln = f"loudnorm=I={target_lufs}:TP=-0.5:LRA={target_lra}"

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(pre_wav),
            "-af", ln,
            "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le",
            str(master_wav),
        ],
        check=True,
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(master_wav),
            "-codec:a", "libmp3lame", "-b:a", "256k",
            str(master_mp3),
        ],
        check=True,
    )
    return master_wav, master_mp3
