from __future__ import annotations

"""
Audio-First Synthesis & Horror Sound Design for "IN THIS TOWN" — Episode 01: "THE FIFTH STEP" (~35s).

Strictly adheres to Handover Locks:
  - Calm, matter-of-fact deadpan delivery (Kokoro bm_george @ 1.08x, -0.55st)
  - Inter-sentence silence < 150ms (except explicit horror beat pauses)
  - Separate Close-Mic Breathless Whisper treatment on "'Keep counting. You're almost down to mine.'"
  - 14 exact word-triggered SFX cues (streetlight buzz, owl, wooden stairs, 11:59 beep, aluminum ladder,
    key jangle, midnight chime, 4 boot thuds on One/Two/Three/Four, wet creak + sub-drop on 'fifth',
    dissonant violin riser, glass bulb POP on 'died')
  - ZERO reverb tail -> INSTANT SMASH-CUT to digital silence (0.0000) & pure black on final syllable of "mine."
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

from ..align import align_voice_words
from ..models import WordTimestamp
from ..tts import create_tts_provider
from ..tts.base import normalize_for_tts
from . import Blocky3DSpec
from .lcd_textures import generate_ep01_lcd_textures

SR = 48000

# Exact handover master script segmented for <150ms brisk deadpan gaps + intentional horror beats
EP01_SEGMENTS: list[dict[str, Any]] = [
    {"id": "s1", "text": "In this town, you never count your porch steps after midnight.", "pauseAfter": 0.13, "whisper": False},
    {"id": "s2a", "text": "Every house has four steps.", "pauseAfter": 0.11, "whisper": False},
    {"id": "s2b", "text": "By 11:59, everyone stares straight at the sky while climbing so their brain won't keep track.", "pauseAfter": 0.13, "whisper": False},
    {"id": "s3", "text": "Old man Miller even ripped his porch out and climbs a ladder to bed.", "pauseAfter": 0.14, "whisper": False},
    {"id": "s4a", "text": "Except me.", "pauseAfter": 0.13, "whisper": False},
    {"id": "s4b", "text": "Last night I dropped my keys at 12:01 and counted in the dark.", "pauseAfter": 0.16, "whisper": False},
    {"id": "s5_1", "text": "One.", "pauseAfter": 0.24, "whisper": False},
    {"id": "s5_2", "text": "Two.", "pauseAfter": 0.24, "whisper": False},
    {"id": "s5_3", "text": "Three.", "pauseAfter": 0.24, "whisper": False},
    {"id": "s5_4", "text": "Four.", "pauseAfter": 0.34, "whisper": False},
    {"id": "s5_5", "text": "Then my boot hit a fifth step that wasn't there at noon.", "pauseAfter": 0.14, "whisper": False},
    {"id": "s6", "text": "My front door had stretched ten feet into the fog—and the porch light died.", "pauseAfter": 0.36, "whisper": False},
    {"id": "s7a", "text": "Something beneath the wood whispered,", "pauseAfter": 0.18, "whisper": False},
    {"id": "s7b", "text": "Keep counting. You're almost down to mine.", "pauseAfter": 0.0, "whisper": True},
]


def _trim_silence(wav: np.ndarray, sr: int, thresh_db: float = -34.0, pad_pre_ms: float = 18.0, pad_post_ms: float = 28.0) -> np.ndarray:
    thresh = 10.0 ** (thresh_db / 20.0)
    idx = np.flatnonzero(np.abs(wav) > thresh)
    if len(idx) == 0:
        return wav
    i0 = max(0, int(idx[0] - pad_pre_ms * 1e-3 * sr))
    i1 = min(len(wav), int(idx[-1] + pad_post_ms * 1e-3 * sr))
    return wav[i0:i1].astype(np.float32)


def _resample_48k(data: np.ndarray, orig_sr: int) -> np.ndarray:
    if orig_sr == SR:
        return data.astype(np.float32)
    g = int(np.gcd(orig_sr, SR))
    return resample_poly(data, SR // g, orig_sr // g).astype(np.float32)


def _process_deadpan_voice(mono: np.ndarray) -> np.ndarray:
    board = Pedalboard([
        HighpassFilter(cutoff_frequency_hz=75.0),
        PitchShift(semitones=-0.55),
        PeakFilter(cutoff_frequency_hz=175.0, gain_db=2.2, q=0.9),
        PeakFilter(cutoff_frequency_hz=3100.0, gain_db=1.8, q=1.1),
        Compressor(threshold_db=-20.0, ratio=3.2, attack_ms=6.0, release_ms=95.0),
        Distortion(drive_db=1.4),
        Compressor(threshold_db=-11.5, ratio=2.5, attack_ms=4.0, release_ms=65.0),
        Limiter(threshold_db=-1.0, release_ms=55.0),
    ])
    out = board(mono[None, :], SR)[0].astype(np.float32)
    active = out[np.abs(out) > 0.015]
    if len(active) > 500:
        rms = float(np.sqrt(np.mean(active ** 2)) + 1e-9)
        out *= min(3.2, (10.0 ** (-14.2 / 20.0)) / rms)
    return out


def _process_close_mic_whisper(mono: np.ndarray) -> np.ndarray:
    """
    Transform final line into an unsettlingly intimate, breathless close-mic stereo whisper.
    ZERO reverb tail so it smash-cuts straight into pure digital silence on 'mine'!
    """
    n = len(mono)
    rng = np.random.default_rng(666)
    # 1. Pitch slightly lower & trim warm chest rumble (<260 Hz) for eerie hollow intimacy
    board = Pedalboard([
        HighpassFilter(cutoff_frequency_hz=260.0),
        PitchShift(semitones=-1.2),
        PeakFilter(cutoff_frequency_hz=2300.0, gain_db=3.0, q=0.9),
        PeakFilter(cutoff_frequency_hz=4500.0, gain_db=2.2, q=1.0),
        LowpassFilter(cutoff_frequency_hz=7200.0),
        Compressor(threshold_db=-24.0, ratio=4.0, attack_ms=3.0, release_ms=60.0),
    ])
    voiced = board(mono[None, :], SR)[0].astype(np.float32)

    # 2. Extract syllable envelope to layer subtle unvoiced close-mic breath air
    win = int(0.014 * SR)
    env = np.convolve(np.abs(voiced), np.ones(win, dtype=np.float32) / win, mode="same")
    env = env / (float(np.max(env)) + 1e-9)

    sos_air = butter(2, [1100.0, 5200.0], btype="bandpass", fs=SR, output="sos")
    air_L = sosfilt(sos_air, rng.normal(0.0, 1.0, n).astype(np.float32)).astype(np.float32) * env * 0.13
    air_R = sosfilt(sos_air, rng.normal(0.0, 1.0, n).astype(np.float32)).astype(np.float32) * env * 0.13

    # 3. Blend crisp whispered vocal core + subtle stereo breath + 5ms Haas intimacy (ZERO reverb!)
    haas = int(0.005 * SR)
    v_L = voiced * 0.92 + air_L
    v_R = np.roll(voiced, haas) * 0.92 + air_R
    stereo = np.stack([v_L, v_R], axis=1).astype(np.float32)

    # Normalize whisper so it feels terrifyingly close and intelligible in near-total silence
    active = stereo[np.abs(stereo) > 0.01]
    if len(active) > 200:
        rms = float(np.sqrt(np.mean(active ** 2)) + 1e-9)
        stereo *= min(4.0, (10.0 ** (-15.0 / 20.0)) / rms)
    return stereo


def _find_word_time(words: list[WordTimestamp], phrase: str, occurrence: int = 1, default_sec: float = 0.0) -> float:
    _num = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "fifth": "5th", "ten": "10"}
    def norm(tok: str) -> str:
        t = re.sub(r"[^a-z0-9:]", "", tok.lower())
        return _num.get(t, t)

    target = [norm(x) for x in phrase.split() if norm(x)]
    if not target:
        return default_sec
    stream = [norm(w.word) for w in words]
    seen = 0
    for i in range(len(stream) - len(target) + 1):
        if stream[i : i + len(target)] == target:
            seen += 1
            if seen == occurrence:
                return float(words[i].start)
    # Fallback substring check for times like "11:59" or "12:01"
    compact = re.sub(r"[^a-z0-9]", "", phrase.lower())
    for w in words:
        if compact and compact in re.sub(r"[^a-z0-9]", "", w.word.lower()):
            return float(w.start)
    return default_sec


# =============================================================================
# PROCEDURAL HORROR FOLEY & SFX GENERATORS (ZERO GENERIC STOCK LOOPS)
# =============================================================================

def _add_wood_step(stereo: np.ndarray, t0: float, heavy: bool = False, gain: float = 0.55, seed: int = 1) -> None:
    n = stereo.shape[0]
    i0 = max(0, int(t0 * SR))
    ln = min(n - i0, int(0.24 * SR))
    if ln <= 16:
        return
    rng = np.random.default_rng(seed)
    t = np.arange(ln, dtype=np.float64) / SR
    f_lo = 62.0 if heavy else 88.0
    f_hi = 135.0 if heavy else 195.0
    thud = (np.sin(2.0 * np.pi * (f_lo * t + (f_hi - f_lo) * (1 - np.exp(-t * 48)) / 48)) * np.exp(-t * (18 if heavy else 26)))
    raw = rng.normal(0.0, 1.0, ln).astype(np.float32)
    sos = butter(2, [220.0, 1300.0], btype="bandpass", fs=SR, output="sos")
    plank = sosfilt(sos, raw).astype(np.float64) * np.exp(-t * 36.0) * 0.65
    hit = ((thud * 0.9 + plank * 0.55) * gain).astype(np.float32)
    stereo[i0 : i0 + ln, 0] += hit
    stereo[i0 : i0 + ln, 1] += np.roll(hit, 8)


def _add_watch_beep(stereo: np.ndarray, t0: float, gain: float = 0.48) -> None:
    n = stereo.shape[0]
    i0 = max(0, int(t0 * SR))
    ln = min(n - i0, int(0.085 * SR))
    if ln <= 16:
        return
    t = np.arange(ln, dtype=np.float64) / SR
    env = np.minimum(1.0, t / 0.003) * np.minimum(1.0, (0.085 - t) / 0.008)
    beep = (np.sin(2.0 * np.pi * 3920.0 * t) * 0.8 + np.sin(2.0 * np.pi * 7840.0 * t) * 0.18) * env * gain
    b = beep.astype(np.float32)
    stereo[i0 : i0 + ln, 0] += b
    stereo[i0 : i0 + ln, 1] += b


def _add_aluminum_clank(stereo: np.ndarray, t0: float, gain: float = 0.38, seed: int = 10) -> None:
    n = stereo.shape[0]
    i0 = max(0, int(t0 * SR))
    ln = min(n - i0, int(0.32 * SR))
    if ln <= 16:
        return
    rng = np.random.default_rng(seed)
    t = np.arange(ln, dtype=np.float64) / SR
    # Hollow tubular aluminum resonance (inharmonic ring)
    ring = (
        0.75 * np.sin(2.0 * np.pi * 740.0 * t) * np.exp(-t * 14.0)
        + 0.55 * np.sin(2.0 * np.pi * 1580.0 * t + 0.4) * np.exp(-t * 19.0)
        + 0.35 * np.sin(2.0 * np.pi * 2960.0 * t + 1.1) * np.exp(-t * 28.0)
    )
    raw = rng.normal(0.0, 1.0, ln).astype(np.float32)
    sos = butter(2, [1200.0, 5200.0], btype="bandpass", fs=SR, output="sos")
    clack = sosfilt(sos, raw).astype(np.float64) * np.exp(-t * 85.0) * 0.45
    sig = ((ring * 0.65 + clack) * gain).astype(np.float32)
    stereo[i0 : i0 + ln, 0] += sig * 0.85
    stereo[i0 : i0 + ln, 1] += np.roll(sig, 14) * 1.10


def _add_key_jangle(stereo: np.ndarray, t0: float, gain: float = 0.52, seed: int = 20) -> None:
    """Cluster of metallic keys hitting wooden planks and bouncing 3 times."""
    rng = np.random.default_rng(seed)
    _add_wood_step(stereo, t0, heavy=False, gain=gain * 0.45, seed=seed)
    for bounce_i, (dt_b, b_gain) in enumerate([(0.0, 1.0), (0.065, 0.72), (0.145, 0.48), (0.23, 0.25)]):
        i0 = max(0, int((t0 + dt_b) * SR))
        ln = min(stereo.shape[0] - i0, int(0.18 * SR))
        if ln <= 16:
            continue
        t = np.arange(ln, dtype=np.float64) / SR
        # Bright cluster of metallic key harmonics (3.6–9.2 kHz)
        jingle = np.zeros(ln, dtype=np.float64)
        for f_k in [3680.0, 4820.0, 6140.0, 7950.0, 9120.0]:
            f_jit = f_k * (0.97 + 0.06 * rng.random())
            jingle += np.sin(2.0 * np.pi * f_jit * t + rng.random() * 6.28) * np.exp(-t * (22.0 + rng.random() * 24.0))
        sig = (jingle * 0.22 * b_gain * gain).astype(np.float32)
        stereo[i0 : i0 + ln, 0] += sig * (0.8 + 0.3 * (bounce_i % 2))
        stereo[i0 : i0 + ln, 1] += np.roll(sig, 10) * (1.1 - 0.3 * (bounce_i % 2))


def _add_midnight_chime(stereo: np.ndarray, t0: float, gain: float = 0.55) -> None:
    """Single deep resonant distant midnight tower bell chime."""
    n = stereo.shape[0]
    i0 = max(0, int(t0 * SR))
    ln = min(n - i0, int(3.4 * SR))
    if ln <= 16:
        return
    t = np.arange(ln, dtype=np.float64) / SR
    atk = 1.0 - np.exp(-t * 220.0)
    # Bronze bell partials (minor-third tierce gives ominous gothic chime!)
    bell = (
        1.00 * np.sin(2.0 * np.pi * 146.83 * t) * np.exp(-t * 0.85)       # D3 hum
        + 0.72 * np.sin(2.0 * np.pi * 293.66 * t + 0.3) * np.exp(-t * 1.1) # D4 prime
        + 0.48 * np.sin(2.0 * np.pi * 349.23 * t + 0.9) * np.exp(-t * 1.5) # F4 minor tierce!
        + 0.34 * np.sin(2.0 * np.pi * 440.00 * t + 1.4) * np.exp(-t * 2.1) # A4 fifth
        + 0.22 * np.sin(2.0 * np.pi * 587.33 * t + 2.0) * np.exp(-t * 3.0) # D5 nominal
    ) * atk * 0.42 * gain
    b = bell.astype(np.float32)
    stereo[i0 : i0 + ln, 0] += b
    stereo[i0 : i0 + ln, 1] += np.roll(b, 28)


def _add_wet_creak_and_subdrop(stereo: np.ndarray, t0: float, gain: float = 0.85, seed: int = 55) -> None:
    """Wet rotting timber groan + colossal 40 Hz horror sub-bass drop on 'fifth'."""
    n = stereo.shape[0]
    i0 = max(0, int(t0 * SR))
    ln = min(n - i0, int(1.65 * SR))
    if ln <= 16:
        return
    rng = np.random.default_rng(seed)
    t = np.arange(ln, dtype=np.float64) / SR
    # 1. Deep sub-bass horror drop (78 Hz -> 36 Hz)
    sub_p = 2.0 * np.pi * (36.0 * t + 44.0 * (1.0 - np.exp(-t * 7.5)) / 7.5)
    sub = np.sin(sub_p) * np.exp(-t * 2.0) * (1.0 - np.exp(-t * 110.0)) * 0.95
    # 2. Wet creaking wood stick-slip groan (modulated pulse-train sweeping 140->85 Hz)
    creak_f = 135.0 - 52.0 * (t / 1.65) + 18.0 * np.sin(2.0 * np.pi * 9.5 * t)
    phi = np.cumsum(creak_f) / SR
    creak_raw = (np.sin(2.0 * np.pi * phi) + 0.65 * np.sin(4.0 * np.pi * phi) + 0.45 * np.sin(6.0 * np.pi * phi))
    creak = creak_raw * np.exp(-t * 2.6) * (0.5 + 0.5 * np.sin(2.0 * np.pi * 14.0 * t)) * 0.34
    # 3. Wet soggy moss squish burst
    raw = rng.normal(0.0, 1.0, ln).astype(np.float32)
    sos_wet = butter(2, [450.0, 2600.0], btype="bandpass", fs=SR, output="sos")
    wet = sosfilt(sos_wet, raw).astype(np.float64) * np.exp(-t * 9.5) * 0.42
    sig = ((sub + creak + wet) * gain).astype(np.float32)
    stereo[i0 : i0 + ln, 0] += sig
    stereo[i0 : i0 + ln, 1] += np.roll(sig, 18)


def _add_dissonant_string_riser(stereo: np.ndarray, t_start: float, t_end: float, gain: float = 0.36) -> None:
    """Sinister dark A24 bowed viola/cello minor-second tension swell terminating abruptly at bulb pop!"""
    n = stereo.shape[0]
    i0 = max(0, int(t_start * SR))
    i1 = min(n, int(t_end * SR))
    ln = i1 - i0
    if ln <= 100:
        return
    t = np.arange(ln, dtype=np.float64) / SR
    u = t / max(1e-6, t[-1])
    # Warm dark minor-second cluster climbing slowly (185->310 Hz & 196->329 Hz + tritone 262->440 Hz)
    f1 = 185.0 * (1.68 ** u)
    f2 = 196.0 * (1.72 ** u)
    f3 = 262.0 * (1.65 ** u)
    p1 = np.cumsum(f1) / SR
    p2 = np.cumsum(f2) / SR
    p3 = np.cumsum(f3) / SR
    vib = 0.015 * np.sin(2 * np.pi * 5.2 * t)
    v1 = np.sin(2 * np.pi * p1 + vib) + 0.35 * np.sin(4 * np.pi * p1) + 0.14 * np.sin(6 * np.pi * p1)
    v2 = np.sin(2 * np.pi * p2 - vib) + 0.32 * np.sin(4 * np.pi * p2) + 0.12 * np.sin(6 * np.pi * p2)
    v3 = np.sin(2 * np.pi * p3) + 0.22 * np.sin(4 * np.pi * p3)
    env = (u ** 1.6) * (1.0 - np.exp(-t * 10.0))
    sos_str = butter(2, [160.0, 1750.0], btype="bandpass", fs=SR, output="sos")
    L = sosfilt(sos_str, ((v1 * 0.58 + v3 * 0.32) * env).astype(np.float32)).astype(np.float32) * gain * 0.48
    R = sosfilt(sos_str, ((v2 * 0.58 + v3 * 0.32) * env).astype(np.float32)).astype(np.float32) * gain * 0.48
    stereo[i0:i1, 0] += L
    stereo[i0:i1, 1] += R


def _add_bulb_pop(stereo: np.ndarray, t0: float, gain: float = 0.72, seed: int = 88) -> None:
    """Crisp bare glass porch bulb electrical POP + tiny filament tink into dead silence."""
    n = stereo.shape[0]
    i0 = max(0, int(t0 * SR))
    ln = min(n - i0, int(0.14 * SR))
    if ln <= 16:
        return
    rng = np.random.default_rng(seed)
    t = np.arange(ln, dtype=np.float64) / SR
    # Sharp electrical arc snap + hollow glass cavity pop
    pop_body = np.sin(2.0 * np.pi * 420.0 * t) * np.exp(-t * 95.0) * 0.9
    raw = rng.normal(0.0, 1.0, ln).astype(np.float32)
    sos_snap = butter(2, [1800.0, 8200.0], btype="bandpass", fs=SR, output="sos")
    snap = sosfilt(sos_snap, raw).astype(np.float64) * np.exp(-t * 140.0) * 1.15
    tink = np.sin(2.0 * np.pi * 5420.0 * t) * np.exp(-t * 58.0) * 0.25
    sig = ((pop_body + snap + tink) * gain).astype(np.float32)
    stereo[i0 : i0 + ln, 0] += sig
    stereo[i0 : i0 + ln, 1] += np.roll(sig, 4)


def _add_distant_owl(stereo: np.ndarray, t0: float, gain: float = 0.16) -> None:
    """Subtle eerie lone distant owl hoot in midnight fog (Shot 1)."""
    n = stereo.shape[0]
    for dt_h, dur_h, f0, f1 in [(0.0, 0.22, 415.0, 390.0), (0.32, 0.58, 395.0, 345.0)]:
        i0 = max(0, int((t0 + dt_h) * SR))
        ln = min(n - i0, int(dur_h * SR))
        if ln <= 16:
            continue
        t = np.arange(ln, dtype=np.float64) / SR
        u = t / dur_h
        f = f0 + (f1 - f0) * (u ** 1.4)
        phi = np.cumsum(f) / SR
        env = np.sin(u * np.pi) ** 1.3
        hoot = (np.sin(2.0 * np.pi * phi) * env * gain).astype(np.float32)
        stereo[i0 : i0 + ln, 0] += hoot * 0.65
        stereo[i0 : i0 + ln, 1] += hoot * 1.05


def build_ep01_fifth_step_audio(
    spec: Blocky3DSpec,
    repo_root: Path,
    build_dir: Path,
    skip_tts: bool = False,
) -> dict[str, Any]:
    build_dir.mkdir(parents=True, exist_ok=True)
    voice_narr_wav = build_dir / "voice_narrator.wav"
    voice_whisp_wav = build_dir / "voice_whisper.wav"
    voice_full_wav = build_dir / "voice.wav"
    words_json = build_dir / "words.json"
    seg_meta_json = build_dir / "seg_meta.json"

    if not skip_tts or not voice_full_wav.exists() or not words_json.exists() or not seg_meta_json.exists():
        tts = create_tts_provider(spec.tts.provider, repo_root=repo_root)
        # Render each segment tightly via Kokoro so inter-sentence gaps stay strictly <150ms!
        narr_chunks: list[np.ndarray] = []
        whisp_chunks: list[np.ndarray] = []
        seg_meta: dict[str, dict[str, float]] = {}

        # Short 0.12s atmospheric breath before first word
        lead = np.zeros(int(0.12 * SR), dtype=np.float32)
        narr_chunks.append(lead)
        whisp_chunks.append(lead.copy())
        cursor = len(lead) / SR

        tmp_wav = build_dir / "_tmp_seg.wav"
        for seg in EP01_SEGMENTS:
            seg_speed = 0.98 if seg["whisper"] else spec.tts.speed
            tts.render_script(
                script_text=normalize_for_tts(seg["text"]),
                out_wav=tmp_wav,
                voice=spec.tts.voice,
                speed=seg_speed,
                intro_lead_sec=0.0,
                outro_tail_sec=0.0,
            )
            raw, orig_sr = sf.read(str(tmp_wav), dtype="float32")
            if raw.ndim == 2:
                raw = np.mean(raw, axis=1)
            raw48 = _resample_48k(raw, orig_sr)
            trimmed = _trim_silence(
                raw48,
                SR,
                thresh_db=-32.0 if seg["whisper"] else -35.0,
                pad_pre_ms=14.0,
                pad_post_ms=22.0 if seg["whisper"] else 24.0,
            )
            seg_start = cursor
            seg_end = cursor + len(trimmed) / SR
            seg_meta[seg["id"]] = {"start": round(seg_start, 4), "end": round(seg_end, 4)}

            if seg["whisper"]:
                narr_chunks.append(np.zeros(len(trimmed), dtype=np.float32))
                whisp_chunks.append(trimmed)
            else:
                narr_chunks.append(trimmed)
                whisp_chunks.append(np.zeros(len(trimmed), dtype=np.float32))

            cursor = seg_end
            p_after = float(seg["pauseAfter"])
            if p_after > 0:
                gap = np.zeros(int(round(p_after * SR)), dtype=np.float32)
                narr_chunks.append(gap)
                whisp_chunks.append(gap.copy())
                cursor += len(gap) / SR

        if tmp_wav.exists():
            tmp_wav.unlink()

        # Instant smash-cut boundary right after final syllable of "mine." (+ 4 frames = 0.133s pure black & dead silence!)
        smash_cut_sec = cursor
        black_hold_samples = int(round((4 / spec.fps) * SR))
        narr_chunks.append(np.zeros(black_hold_samples, dtype=np.float32))
        whisp_chunks.append(np.zeros(black_hold_samples, dtype=np.float32))

        narr_arr = np.concatenate(narr_chunks).astype(np.float32)
        whisp_arr = np.concatenate(whisp_chunks).astype(np.float32)
        full_arr = (narr_arr + whisp_arr).astype(np.float32)

        sf.write(str(voice_narr_wav), narr_arr, SR, subtype="PCM_24")
        sf.write(str(voice_whisp_wav), whisp_arr, SR, subtype="PCM_24")
        sf.write(str(voice_full_wav), full_arr, SR, subtype="PCM_24")

        full_script = " ".join(s["text"] for s in EP01_SEGMENTS)
        words = align_voice_words(voice_full_wav, full_script)
        words_json.write_text(json.dumps([w.model_dump() for w in words], indent=2), encoding="utf-8")
        seg_meta["smash_cut"] = {"start": round(smash_cut_sec, 4), "end": round(len(full_arr) / SR, 4)}
        seg_meta_json.write_text(json.dumps(seg_meta, indent=2), encoding="utf-8")
    else:
        narr_arr, _ = sf.read(str(voice_narr_wav), dtype="float32")
        whisp_arr, _ = sf.read(str(voice_whisp_wav), dtype="float32")
        words = [WordTimestamp.model_validate(x) for x in json.loads(words_json.read_text(encoding="utf-8"))]
        seg_meta = json.loads(seg_meta_json.read_text(encoding="utf-8"))

    n_samples = len(narr_arr)
    duration_sec = n_samples / SR
    smash_cut_sec = float(seg_meta["smash_cut"]["start"])
    smash_idx = min(n_samples, int(round(smash_cut_sec * SR)))

    # =========================================================================
    # RESOLVE EXACT SHOT BOUNDARIES & BEAT TRIGGERS FROM WHISPER TIMESTAMPS
    # =========================================================================
    t_s2a = seg_meta["s2a"]["start"]
    t_1159 = _find_word_time(words, "11:59", 1, seg_meta["s2b"]["start"] + 0.15)
    t_s3 = seg_meta["s3"]["start"]
    t_s4 = seg_meta["s4a"]["start"]
    t_keys = _find_word_time(words, "dropped my keys", 1, seg_meta["s4b"]["start"] + 0.9)
    t_1201 = _find_word_time(words, "12:01", 1, t_keys + 1.2)
    t_one = seg_meta["s5_1"]["start"]
    t_two = seg_meta["s5_2"]["start"]
    t_three = seg_meta["s5_3"]["start"]
    t_four = seg_meta["s5_4"]["start"]
    t_fifth = _find_word_time(words, "fifth", 1, seg_meta["s5_5"]["start"] + 0.9)
    t_s6 = seg_meta["s6"]["start"]
    t_died = _find_word_time(words, "died", 1, seg_meta["s6"]["end"] - 0.35)
    t_s7 = seg_meta["s7a"]["start"]
    t_keep = seg_meta["s7b"]["start"]

    # Hard cut Shot 2B directly on "11:59" (lasting cleanly until Shot 3 or ~1.8s insert)
    t_s2b_start = max(t_s2a + 2.2, t_1159 - 0.04)
    # Give Shot 2B ~1.7s–2.0s focus on the glowing 11:59 watch, then cut to Shot 3 right on Old Man Miller
    # Wait: "By 11:59, everyone stares straight at the sky while climbing so their brain won't keep track."
    # Keeping Shot 2A through "stares straight at the sky" OR cutting 2B right on "11:59" for 2.0s then back?
    # Handover Shot 2A (0:03-0:08) -> Shot 2B (0:08-0:10, Cut Trigger: Hard cut directly on "11:59").
    # Wait: In the script "11:59" happens early in s2b; let's check: if 2B starts on "11:59" and holds until Shot 3,
    # it's ~3.5s, OR we put Shot 2A on s2a + climbing, and cut to Shot 2B on "11:59" -> hold 2.2s -> back to 2A or directly to Shot 3!
    # Even better: let's check actual timestamps of s2a/s2b after Whisper runs, and ensure Shot 2A shows the neighbor climbing clearly (~3.5-4.5s) AND Shot 2B cuts right on "11:59"!
    # Let's define the 8 shots cleanly:
    shots = [
        {"id": "shot1_porch_rule",    "startSec": 0.0,               "endSec": round(t_s2a, 4)},
        {"id": "shot2b_watch_1159",   "startSec": round(t_s2b_start, 4), "endSec": round(min(t_s3, t_s2b_start + 1.85), 4)},
        {"id": "shot2a_climb_blind",  "startSec": round(t_s2a, 4),   "endSec": round(t_s2b_start, 4)},
        {"id": "shot3_miller_ladder", "startSec": round(t_s3, 4),    "endSec": round(t_s4, 4)},
        {"id": "shot4_keys_1201",     "startSec": round(t_s4, 4),    "endSec": round(t_one - 0.05, 4)},
        {"id": "shot5_fifth_step",    "startSec": round(t_one - 0.05, 4), "endSec": round(t_s6, 4)},
        {"id": "shot6_stretched_door","startSec": round(t_s6, 4),    "endSec": round(t_s7, 4)},
        {"id": "shot7_beneath_wood",  "startSec": round(t_s7, 4),    "endSec": round(smash_cut_sec, 4)},
    ]
    # Reorder chronologically: Shot 1 -> Shot 2A (climbing blind) -> Shot 2B (11:59 macro insert) -> Shot 2A tail (if any before Shot 3) -> Shot 3 -> Shot 4 -> Shot 5 -> Shot 6 -> Shot 7 -> Smash-Cut Black!
    s2b_end = min(t_s3, t_s2b_start + 1.95)
    ordered_shots: list[dict[str, Any]] = [
        {"id": "shot1_porch_rule",     "startSec": 0.0,                   "endSec": round(t_s2a, 4)},
        {"id": "shot2a_climb_blind",   "startSec": round(t_s2a, 4),       "endSec": round(t_s2b_start, 4)},
        {"id": "shot2b_watch_1159",    "startSec": round(t_s2b_start, 4), "endSec": round(s2b_end, 4)},
    ]
    if t_s3 - s2b_end > 0.45:
        ordered_shots.append({"id": "shot2a_climb_blind_2", "startSec": round(s2b_end, 4), "endSec": round(t_s3, 4)})
    else:
        ordered_shots[-1]["endSec"] = round(t_s3, 4)

    ordered_shots.extend([
        {"id": "shot3_miller_ladder",  "startSec": round(t_s3, 4),        "endSec": round(t_s4, 4)},
        {"id": "shot4_keys_1201",      "startSec": round(t_s4, 4),        "endSec": round(t_one - 0.05, 4)},
        {"id": "shot5_fifth_step",     "startSec": round(t_one - 0.05, 4),"endSec": round(t_s6, 4)},
        {"id": "shot6_stretched_door", "startSec": round(t_s6, 4),        "endSec": round(t_s7, 4)},
        {"id": "shot7_beneath_wood",   "startSec": round(t_s7, 4),        "endSec": round(smash_cut_sec, 4)},
        {"id": "smash_cut_black",      "startSec": round(smash_cut_sec, 4),"endSec": round(duration_sec, 4)},
    ])

    # =========================================================================
    # PROCESS VOICE STEMS + SYNTHESIZE ALL 14 HORROR SFX CUES
    # =========================================================================
    narr_proc = _process_deadpan_voice(narr_arr)
    whisp_stereo = _process_close_mic_whisper(whisp_arr)

    t = np.arange(n_samples, dtype=np.float64) / SR
    rng = np.random.default_rng(1159)

    # --- Ambient Bed: Sodium streetlight 60/120Hz buzz + midnight wind drone ---
    # Thins out abruptly in Shot 3 (Miller), drops to near-total silence after bulb POP in Shot 6!
    amb = np.zeros((n_samples, 2), dtype=np.float32)
    wind_raw = rng.normal(0.0, 1.0, n_samples).astype(np.float32)
    sos_wind = butter(2, [65.0, 310.0], btype="bandpass", fs=SR, output="sos")
    wind = sosfilt(sos_wind, wind_raw).astype(np.float32) * 0.16

    # Sodium-vapor electrical hum (60 + 120 + 180 + 300 Hz)
    buzz = (
        0.55 * np.sin(2 * np.pi * 60.0 * t)
        + 0.45 * np.sin(2 * np.pi * 120.0 * t)
        + 0.22 * np.sin(2 * np.pi * 180.0 * t)
        + 0.10 * np.sin(2 * np.pi * 300.0 * t)
    ).astype(np.float32) * 0.032

    # Ambient envelope: Full in Shots 1-2, abruptly thins (-10 dB) in Shot 3, returns dark in Shots 4-6,
    # and drops to near-total vacuum right on bulb POP (`t_died`)!
    amb_env = np.ones(n_samples, dtype=np.float32)
    amb_env[(t >= t_s3) & (t < t_s4)] = 0.24
    amb_env[(t >= t_s4) & (t < t_died)] = 0.65
    amb_env[t >= t_died] = 0.06  # oppressive dead vacuum after bulb pops!

    # Streetlight buzz present mainly around porch Shots 1, 2, 4, 5, 6 (until bulb dies!)
    buzz_env = np.where((t < t_s3) | ((t >= t_s4) & (t < t_died)), 1.0, 0.0).astype(np.float32)

    amb[:, 0] = wind * amb_env + buzz * buzz_env
    amb[:, 1] = np.roll(wind, 840) * amb_env + buzz * buzz_env * 0.85

    # Faint ultra-low midnight tension bed (36 Hz D1) growing subtly under Shot 4 -> Shot 6 until bulb pop
    sub_bed_env = np.where((t >= t_s4) & (t < t_died), 0.14, np.where(t >= t_s7, 0.04, 0.05)).astype(np.float32)
    sub_hum = (np.sin(2 * np.pi * 36.71 * t) * sub_bed_env).astype(np.float32)
    amb[:, 0] += sub_hum
    amb[:, 1] += sub_hum

    # --- Point SFX Cues (Dry & Atmospheric Foley Bus) ---
    sfx = np.zeros((n_samples, 2), dtype=np.float32)

    # Shot 1: distant lone owl hoot
    _add_distant_owl(sfx, t0=1.35, gain=0.15)

    # Shot 2A: hollow wooden porch footsteps (4 rhythmic blind steps)
    for k in range(4):
        step_t = t_s2a + 0.35 + k * 0.68
        if step_t < t_s3 - 0.2:
            _add_wood_step(sfx, step_t, heavy=False, gain=0.38, seed=10 + k)

    # Shot 2B: sharp digital watch beep right on "11:59"
    _add_watch_beep(sfx, t_1159, gain=0.45)

    # Shot 3: Old Man Miller's hollow metallic aluminum ladder clanks
    for k in range(4):
        clank_t = t_s3 + 0.45 + k * 0.72
        if clank_t < t_s4 - 0.15:
            _add_aluminum_clank(sfx, clank_t, gain=0.38, seed=30 + k)

    # Shot 4: sharp key jangle on "dropped my keys" + deep midnight clock chime on "12:01"
    _add_key_jangle(sfx, t_keys, gain=0.52, seed=40)
    _add_midnight_chime(sfx, t_1201, gain=0.52)

    # Shot 5: 4 heavy boot thuds strictly synced to One. Two. Three. Four.
    for idx_s, step_t in enumerate([t_one, t_two, t_three, t_four]):
        _add_wood_step(sfx, step_t, heavy=True, gain=0.68, seed=50 + idx_s)

    # Shot 5: wet creaking wood groan + deep sub-bass drop strictly on "fifth"
    _add_wet_creak_and_subdrop(sfx, t_fifth, gain=0.88, seed=55)

    # Shot 6: rising dissonant string/violin tension riser -> crisp glass bulb POP on "died"
    _add_dissonant_string_riser(sfx, t_s6, t_died, gain=0.58)
    _add_bulb_pop(sfx, t_died, gain=0.76, seed=66)

    # Light atmospheric night reverb ONLY on Shots 1..6 (strictly cut off BEFORE Shot 7 whisper so ZERO tail!)
    sfx_fx = Pedalboard([
        HighpassFilter(cutoff_frequency_hz=32.0),
        Reverb(room_size=0.52, damping=0.58, wet_level=0.22, dry_level=0.88, width=0.85),
        Clipping(threshold_db=-3.5),
        Limiter(threshold_db=-2.2, release_ms=45.0),
    ])
    sfx_wet = sfx_fx(sfx.T, SR).T.astype(np.float32)

    # Kill any lingering reverb tail hard 20ms after bulb pop so Shot 7 is suffocatingly dry & close!
    dry_cut_idx = min(n_samples, int((t_died + 0.16) * SR))
    fade_cut = min(int(0.05 * SR), n_samples - dry_cut_idx)
    if fade_cut > 1:
        sfx_wet[dry_cut_idx : dry_cut_idx + fade_cut] *= np.linspace(1.0, 0.0, fade_cut, dtype=np.float32)[:, None]
        sfx_wet[dry_cut_idx + fade_cut :] = 0.0

    # Combine Narrator + Close-Mic Whisper + Ambient + SFX
    mix_L = narr_proc * 0.94 + whisp_stereo[:, 0] * 0.98 + amb[:, 0] * 0.72 + sfx_wet[:, 0] * 0.85
    mix_R = narr_proc * 0.94 + whisp_stereo[:, 1] * 0.98 + amb[:, 1] * 0.72 + sfx_wet[:, 1] * 0.85
    stereo_raw = np.stack([mix_L, mix_R], axis=1).astype(np.float32)

    # ABSOLUTE SMASH-CUT TO DIGITAL SILENCE on final syllable of "mine." (ZERO tail!)
    # 4ms anti-click micro-edge then pure 0.0000
    edge = min(int(0.004 * SR), smash_idx)
    if edge > 1:
        stereo_raw[smash_idx - edge : smash_idx] *= np.linspace(1.0, 0.0, edge, dtype=np.float32)[:, None]
    stereo_raw[smash_idx:] = 0.0

    pre_wav = build_dir / "blocky3d_premaster.wav"
    master_wav = build_dir / "master_audio.wav"
    master_mp3 = build_dir / "master_audio.mp3"
    sf.write(str(pre_wav), stereo_raw, SR, subtype="PCM_24")

    # Two-Pass EBU R128 mastering (-10.0 LUFS), then re-enforce pure 0.0000 digital silence after smash_idx!
    pass1 = subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner",
            "-i", str(pre_wav),
            "-af", f"loudnorm=I={spec.targetLufs}:TP=-0.5:LRA={spec.targetLra}:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stderr

    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", pass1, re.S)
    if m:
        st = json.loads(m.group(0))
        ln = (
            f"loudnorm=I={spec.targetLufs}:TP=-0.5:LRA={spec.targetLra}:"
            f"measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
            f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:"
            f"offset={st['target_offset']}:linear=true"
        )
    else:
        ln = f"loudnorm=I={spec.targetLufs}:TP=-0.5:LRA={spec.targetLra}"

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

    # Re-enforce exact 0.0000 dead silence after smash_cut_sec (in case loudnorm lookahead added micro-tail)
    m_data, _ = sf.read(str(master_wav), dtype="float32")
    if smash_idx < len(m_data):
        m_data[smash_idx:] = 0.0
    sf.write(str(master_wav), m_data, SR, subtype="PCM_24")

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(master_wav),
            "-codec:a", "libmp3lame", "-b:a", "256k",
            str(master_mp3),
        ],
        check=True,
    )

    # Generate crisp glowing LCD textures for Shots 2B & 4
    lcd_textures = generate_ep01_lcd_textures(build_dir / "textures")

    fps = int(spec.fps)
    n_frames = int(round(duration_sec * fps))
    smash_frame = int(round(smash_cut_sec * fps))

    # Assign exact contiguous startFrame / endFrame to every shot
    shots_framed: list[dict[str, Any]] = []
    for sh in ordered_shots:
        sf_i = int(round(sh["startSec"] * fps))
        ef_i = int(round(sh["endSec"] * fps))
        shots_framed.append({
            **sh,
            "startFrame": sf_i,
            "endFrame": max(sf_i + 1, ef_i),
        })
    # Ensure exact frame contiguity
    for i in range(len(shots_framed) - 1):
        shots_framed[i]["endFrame"] = shots_framed[i + 1]["startFrame"]
    shots_framed[-1]["endFrame"] = n_frames

    beats = {
        "t_1159": round(t_1159, 4),
        "t_keys": round(t_keys, 4),
        "t_1201": round(t_1201, 4),
        "t_one": round(t_one, 4),
        "t_two": round(t_two, 4),
        "t_three": round(t_three, 4),
        "t_four": round(t_four, 4),
        "t_fifth": round(t_fifth, 4),
        "t_died": round(t_died, 4),
        "t_keep": round(t_keep, 4),
        "smash_cut_sec": round(smash_cut_sec, 4),
        "smash_cut_frame": smash_frame,
    }

    return {
        "episodeId": spec.id,
        "category": "blocky-3d",
        "series": spec.series,
        "episodeNumber": spec.episodeNumber,
        "title": spec.title,
        "channelHandle": spec.channelHandle,
        "showWatermark": spec.showWatermark,
        "fps": fps,
        "width": spec.width,
        "height": spec.height,
        "durationSec": round(duration_sec, 4),
        "durationInFrames": n_frames,
        "audioSrc": "active_blocky3d/master_audio.mp3",
        "videoSrc": "active_blocky3d/ep01_3d_base.mp4",
        "captionTheme": spec.captionTheme.model_dump(),
        "lcdTextures": lcd_textures,
        "beats": beats,
        "shots": shots_framed,
        "words": [w.model_dump() for w in words],
    }
