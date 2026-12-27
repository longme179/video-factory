from __future__ import annotations

"""
Audio-First Synthesis & Bright Underdog Comedy Sound Design for
"IN THIS TOWN" — Episode 02: "THE ONE-DOLLAR TAG" (~35s).

Strictly adheres to Handover Locks:
  - Same deadpan British narrator (Kokoro bm_george @ 1.08x, -0.55st) for series continuity
  - Brisk inter-sentence gaps (<150ms)
  - Word-synced sound design across all 7 beats:
      Shot 1: Sunny town ambience + crisp arcade/synth price-tag pulse chime
      Shot 2A: Coin drop clink on "five hundred"
      Shot 2B: Cartoon whoosh + bouncy landing thud on "backflips" + muffled kid giggles
      Shot 3: Crowd snicker / comedic muted brass puff + sputtering fluorescent buzz on "one dollar"
      Shot 4A/B/C: Lawnmower rev -> Brick clack -> Tiny dog yaps + 3 crisp "ka-ching!" chimes
      Shot 5: Ascending coin/counter chimes ("ding, ding, DING!") peaking in arcade level-up at $500
      Shot 6: Heavy City Hall double doors booming open + dramatic low drum hit + crisp cash-brick THWACK on "slapped"
      Shot 7: Calm sunny lawnmower hum + loud relaxed lemonade straw slurp + slot-machine ticker into
              massive triumphant "DING-DING-DING!" on "ten million" -> hold 0.65s on grin -> hard cut!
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
from .ep02_textures import generate_ep02_textures

SR = 48000

# Exact handover master script (103 words) segmented for snappy <150ms pacing & exact cut sync
EP02_SEGMENTS: list[dict[str, Any]] = [
    {
        "id": "s1",
        "text": "In this town, a glowing price tag floats over your head—pay it, and you control that person for five minutes.",
        "pauseAfter": 0.12,
    },
    {
        "id": "s2a",
        "text": "The mayor costs five hundred bucks.",
        "pauseAfter": 0.11,
    },
    {
        "id": "s2b",
        "text": "The barber costs two, so kids keep paying him to do backflips.",
        "pauseAfter": 0.13,
    },
    {
        "id": "s3",
        "text": "Everyone laughs at my tag because it's been stuck at one dollar.",
        "pauseAfter": 0.13,
    },
    {
        "id": "s4a",
        "text": "All year I've been mowing lawns,",
        "pauseAfter": 0.08,
    },
    {
        "id": "s4b",
        "text": "hauling bricks,",
        "pauseAfter": 0.08,
    },
    {
        "id": "s4c",
        "text": "and walking dogs for pocket change.",
        "pauseAfter": 0.13,
    },
    {
        "id": "s5",
        "text": "Nobody noticed I wasn't spending a dime—I was stacking up to five hundred.",
        "pauseAfter": 0.14,
    },
    {
        "id": "s6",
        "text": "This morning I walked into City Hall and slapped the cash on the mayor's desk.",
        "pauseAfter": 0.18,
    },
    {
        "id": "s7a",
        "text": "Now he's mowing my lawn—",
        "pauseAfter": 0.14,
    },
    {
        "id": "s7b",
        "text": "and my new price tag says ten million.",
        "pauseAfter": 0.0,
    },
]


def _trim_silence(wav: np.ndarray, sr: int, thresh_db: float = -35.0, pad_pre_ms: float = 14.0, pad_post_ms: float = 22.0) -> np.ndarray:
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
        HighpassFilter(cutoff_frequency_hz=78.0),
        PitchShift(semitones=-0.55),
        PeakFilter(cutoff_frequency_hz=185.0, gain_db=2.0, q=0.9),
        PeakFilter(cutoff_frequency_hz=3200.0, gain_db=2.0, q=1.1),
        Compressor(threshold_db=-20.0, ratio=3.2, attack_ms=6.0, release_ms=90.0),
        Distortion(drive_db=1.2),
        Compressor(threshold_db=-11.5, ratio=2.4, attack_ms=4.0, release_ms=60.0),
        Limiter(threshold_db=-1.0, release_ms=55.0),
    ])
    out = board(mono[None, :], SR)[0].astype(np.float32)
    active = out[np.abs(out) > 0.015]
    if len(active) > 500:
        rms = float(np.sqrt(np.mean(active ** 2)) + 1e-9)
        out *= min(3.2, (10.0 ** (-14.0 / 20.0)) / rms)
    return out


def _find_word_time(words: list[WordTimestamp], phrase: str, occurrence: int = 1, default_sec: float = 0.0) -> float:
    _num = {
        "one": "1", "two": "2", "five": "5", "ten": "10",
        "hundred": "100", "million": "1000000", "500": "500",
    }

    def norm(tok: str) -> str:
        t = re.sub(r"[^a-z0-9]", "", tok.lower())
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
    # Substring fallback
    compact = "".join(target)
    for w in words:
        if compact and compact in norm(w.word):
            return float(w.start)
    return default_sec


# =============================================================================
# BRIGHT COMEDY / ARCADE / FOLEY SFX GENERATORS
# =============================================================================

def _add_arcade_chime(stereo: np.ndarray, t0: float, freqs: list[float], step: float = 0.065, gain: float = 0.42) -> None:
    """Crisp bright synth/arcade arpeggio chime."""
    n = stereo.shape[0]
    for idx, f in enumerate(freqs):
        i0 = max(0, int((t0 + idx * step) * SR))
        ln = min(n - i0, int(0.32 * SR))
        if ln <= 16:
            continue
        t = np.arange(ln, dtype=np.float64) / SR
        atk = 1.0 - np.exp(-t * 320.0)
        dec = np.exp(-t * 10.5)
        sig = (
            0.70 * np.sin(2.0 * np.pi * f * t)
            + 0.25 * np.sin(2.0 * np.pi * 2.0 * f * t)
            + 0.10 * np.sin(2.0 * np.pi * 3.0 * f * t)
        ) * atk * dec * gain
        s32 = sig.astype(np.float32)
        pan_l = 0.85 if idx % 2 == 0 else 1.10
        pan_r = 1.10 if idx % 2 == 0 else 0.85
        stereo[i0 : i0 + ln, 0] += s32 * pan_l
        stereo[i0 : i0 + ln, 1] += s32 * pan_r


def _add_coin_clink(stereo: np.ndarray, t0: float, pitch_mult: float = 1.0, gain: float = 0.48) -> None:
    """Crisp silver/brass coin clink with sparkling metallic overtones."""
    n = stereo.shape[0]
    i0 = max(0, int(t0 * SR))
    ln = min(n - i0, int(0.38 * SR))
    if ln <= 16:
        return
    t = np.arange(ln, dtype=np.float64) / SR
    atk = 1.0 - np.exp(-t * 480.0)
    f0 = 1980.0 * pitch_mult
    sig = (
        0.65 * np.sin(2.0 * np.pi * f0 * t) * np.exp(-t * 14.0)
        + 0.55 * np.sin(2.0 * np.pi * f0 * 1.498 * t + 0.3) * np.exp(-t * 11.0)
        + 0.32 * np.sin(2.0 * np.pi * f0 * 2.38 * t + 0.8) * np.exp(-t * 20.0)
    ) * atk * gain
    s32 = sig.astype(np.float32)
    stereo[i0 : i0 + ln, 0] += s32
    stereo[i0 : i0 + ln, 1] += np.roll(s32, 9)


def _add_kaching(stereo: np.ndarray, t0: float, pitch_mult: float = 1.0, gain: float = 0.44) -> None:
    """Crisp two-stage cash register 'ka-ching!' chime."""
    n = stereo.shape[0]
    # Stage 1: mechanical drawer 'ka' click
    i0 = max(0, int(t0 * SR))
    ln1 = min(n - i0, int(0.055 * SR))
    if ln1 > 16:
        rng = np.random.default_rng(int(t0 * 1000))
        t1 = np.arange(ln1, dtype=np.float64) / SR
        raw = rng.normal(0.0, 1.0, ln1).astype(np.float32)
        sos = butter(2, [1400.0, 6200.0], btype="bandpass", fs=SR, output="sos")
        ka = sosfilt(sos, raw).astype(np.float32) * np.exp(-t1 * 65.0).astype(np.float32) * gain * 0.75
        stereo[i0 : i0 + ln1, 0] += ka
        stereo[i0 : i0 + ln1, 1] += ka
    # Stage 2: bright bell 'ching!'
    _add_coin_clink(stereo, t0 + 0.045, pitch_mult=pitch_mult * 1.18, gain=gain)


def _add_backflip_whoosh_and_boing(stereo: np.ndarray, t0: float, gain: float = 0.52) -> None:
    """Comical cartoon spinning whoosh + bouncy flat-footed landing thud."""
    n = stereo.shape[0]
    # 1. Cartoon spin whoosh (0.42s)
    i0 = max(0, int(t0 * SR))
    ln = min(n - i0, int(0.42 * SR))
    if ln > 32:
        rng = np.random.default_rng(202)
        t = np.arange(ln, dtype=np.float64) / SR
        u = t / 0.42
        # Rising-falling pitched whistle-whoosh
        f_w = 260.0 + 540.0 * np.sin(u * np.pi)
        phi = np.cumsum(f_w) / SR
        env = np.sin(u * np.pi) ** 1.2
        whistle = np.sin(2.0 * np.pi * phi) * env * 0.36
        raw = rng.normal(0.0, 1.0, ln).astype(np.float32)
        sos = butter(2, [450.0, 2600.0], btype="bandpass", fs=SR, output="sos")
        air = sosfilt(sos, raw).astype(np.float64) * env * 0.42
        sig = ((whistle + air) * gain).astype(np.float32)
        stereo[i0 : i0 + ln, 0] += sig * (1.2 - 0.4 * u).astype(np.float32)
        stereo[i0 : i0 + ln, 1] += sig * (0.8 + 0.4 * u).astype(np.float32)

    # 2. Bouncy landing thud at t0 + 0.40s
    i1 = max(0, int((t0 + 0.40) * SR))
    ln2 = min(n - i1, int(0.24 * SR))
    if ln2 > 16:
        t2 = np.arange(ln2, dtype=np.float64) / SR
        # Pitch bounce up then settle (cartoony rubber landing)
        f_b = 105.0 + 75.0 * np.exp(-t2 * 16.0) + 42.0 * np.sin(2.0 * np.pi * 18.0 * t2) * np.exp(-t2 * 14.0)
        phi2 = np.cumsum(f_b) / SR
        thud = (np.sin(2.0 * np.pi * phi2) * np.exp(-t2 * 16.0) * gain * 0.95).astype(np.float32)
        stereo[i1 : i1 + ln2, 0] += thud
        stereo[i1 : i1 + ln2, 1] += thud


def _add_kid_giggles(stereo: np.ndarray, t0: float, gain: float = 0.24) -> None:
    """Playful light formant-burst muffled kid giggles right after barber backflip."""
    n = stereo.shape[0]
    for k, (dt, base_f) in enumerate([(0.0, 560.0), (0.12, 620.0), (0.24, 590.0), (0.37, 650.0)]):
        i0 = max(0, int((t0 + dt) * SR))
        ln = min(n - i0, int(0.095 * SR))
        if ln <= 16:
            continue
        t = np.arange(ln, dtype=np.float64) / SR
        u = t / 0.095
        env = np.sin(u * np.pi) ** 1.4
        f = base_f * (1.0 + 0.14 * np.sin(u * np.pi))
        phi = np.cumsum(f) / SR
        sig = (0.65 * np.sin(2.0 * np.pi * phi) + 0.35 * np.sin(4.0 * np.pi * phi)) * env * gain
        s32 = sig.astype(np.float32)
        stereo[i0 : i0 + ln, 0] += s32 * (1.05 if k % 2 == 0 else 0.72)
        stereo[i0 : i0 + ln, 1] += s32 * (0.72 if k % 2 == 0 else 1.05)


def _add_sad_brass_and_buzz(stereo: np.ndarray, t_laugh: float, t_dollar: float, gain: float = 0.34) -> None:
    """Muted comedic sad brass descending 'wah-wah' + sputtering fluorescent buzz on dull $1 tag."""
    n = stereo.shape[0]
    # 1. Dry comedic brass puff ('wah-waaah')
    for idx, (dt, dur, f0, f1) in enumerate([(0.0, 0.24, 311.1, 293.7), (0.26, 0.42, 277.2, 233.1)]):
        i0 = max(0, int((t_laugh + dt) * SR))
        ln = min(n - i0, int(dur * SR))
        if ln <= 16:
            continue
        t = np.arange(ln, dtype=np.float64) / SR
        u = t / dur
        f = f0 + (f1 - f0) * (u ** 1.3)
        phi = np.cumsum(f) / SR
        env = np.minimum(1.0, t / 0.025) * np.exp(-u * 1.4)
        brass = (
            0.55 * np.sin(2.0 * np.pi * phi)
            + 0.35 * np.sin(4.0 * np.pi * phi)
            + 0.20 * np.sin(6.0 * np.pi * phi)
        ) * env * gain
        sos = butter(2, [240.0, 1450.0], btype="bandpass", fs=SR, output="sos")
        b32 = sosfilt(sos, brass.astype(np.float32)).astype(np.float32)
        stereo[i0 : i0 + ln, 0] += b32
        stereo[i0 : i0 + ln, 1] += np.roll(b32, 12)

    # 2. Sputtering dying fluorescent bulb buzz on "one dollar"
    i0 = max(0, int(t_dollar * SR))
    ln = min(n - i0, int(0.85 * SR))
    if ln > 32:
        rng = np.random.default_rng(101)
        t = np.arange(ln, dtype=np.float64) / SR
        # Stuttering gate (sputter-sputter-off-sputter)
        gate = ((np.sin(2.0 * np.pi * 11.5 * t) > -0.15) & (np.sin(2.0 * np.pi * 4.2 * t + 0.5) > -0.4)).astype(np.float64)
        buzz = (0.5 * np.sin(2 * np.pi * 120 * t) + 0.4 * np.sin(2 * np.pi * 240 * t) + 0.3 * np.sin(2 * np.pi * 360 * t))
        crackle = rng.normal(0.0, 0.35, ln) * (rng.random(ln) > 0.94)
        sig = ((buzz * 0.16 + crackle * 0.22) * gate * np.minimum(1.0, (0.85 - t) / 0.15)).astype(np.float32)
        stereo[i0 : i0 + ln, 0] += sig
        stereo[i0 : i0 + ln, 1] += sig


def _add_lawnmower_motor(stereo: np.ndarray, t0: float, dur: float, rev: bool = True, gain: float = 0.22) -> None:
    """2-stroke push lawnmower engine rev (Shot 4A) or calm sunny hum (Shot 7)."""
    n = stereo.shape[0]
    i0 = max(0, int(t0 * SR))
    ln = min(n - i0, int(dur * SR))
    if ln <= 32:
        return
    t = np.arange(ln, dtype=np.float64) / SR
    u = t / max(1e-6, dur)
    f_eng = (44.0 + 28.0 * np.sin(u * np.pi)) if rev else (42.0 + 3.0 * np.sin(2 * np.pi * 0.8 * t))
    phi = np.cumsum(f_eng) / SR
    raw = (
        0.55 * np.sin(2 * np.pi * phi)
        + 0.45 * np.sin(4 * np.pi * phi)
        + 0.30 * np.sin(6 * np.pi * phi)
        + 0.20 * np.sin(8 * np.pi * phi)
    )
    sos = butter(2, [75.0, 720.0], btype="bandpass", fs=SR, output="sos")
    eng = sosfilt(sos, raw.astype(np.float32)).astype(np.float32)
    env = np.minimum(1.0, t / 0.10) * np.minimum(1.0, (dur - t) / 0.12)
    sig = eng * env.astype(np.float32) * gain
    stereo[i0 : i0 + ln, 0] += sig
    stereo[i0 : i0 + ln, 1] += np.roll(sig, 18)


def _add_brick_clacks(stereo: np.ndarray, t0: float, gain: float = 0.46) -> None:
    """Solid dry terracotta brick stack clacks."""
    n = stereo.shape[0]
    for k, dt in enumerate([0.0, 0.26, 0.54]):
        i0 = max(0, int((t0 + dt) * SR))
        ln = min(n - i0, int(0.11 * SR))
        if ln <= 16:
            continue
        rng = np.random.default_rng(400 + k)
        t = np.arange(ln, dtype=np.float64) / SR
        raw = rng.normal(0.0, 1.0, ln).astype(np.float32)
        sos = butter(2, [650.0, 2900.0], btype="bandpass", fs=SR, output="sos")
        clack = sosfilt(sos, raw).astype(np.float64) * np.exp(-t * 58.0)
        tone = np.sin(2.0 * np.pi * (460.0 + k * 45.0) * t) * np.exp(-t * 48.0) * 0.45
        sig = ((clack * 0.85 + tone) * gain).astype(np.float32)
        stereo[i0 : i0 + ln, 0] += sig
        stereo[i0 : i0 + ln, 1] += np.roll(sig, 6)


def _add_tiny_dog_yaps(stereo: np.ndarray, t0: float, gain: float = 0.36) -> None:
    """Chaotic cluster of high-pitched tiny blocky dog yaps!"""
    n = stereo.shape[0]
    yaps = [(0.0, 920.0, 0.4), (0.14, 1180.0, 1.1), (0.27, 860.0, 0.7), (0.43, 1280.0, 0.3), (0.58, 1020.0, 1.0)]
    for idx, (dt, f0, pan) in enumerate(yaps):
        i0 = max(0, int((t0 + dt) * SR))
        ln = min(n - i0, int(0.085 * SR))
        if ln <= 16:
            continue
        t = np.arange(ln, dtype=np.float64) / SR
        u = t / 0.085
        f = f0 * (1.28 - 0.42 * (u ** 1.1))
        phi = np.cumsum(f) / SR
        env = np.sin(u * np.pi) ** 1.1
        bark = (0.65 * np.sin(2 * np.pi * phi) + 0.35 * np.sin(4 * np.pi * phi) + 0.15 * np.sin(6 * np.pi * phi)) * env * gain
        s32 = bark.astype(np.float32)
        stereo[i0 : i0 + ln, 0] += s32 * (1.3 - 0.5 * pan)
        stereo[i0 : i0 + ln, 1] += s32 * (0.5 + 0.5 * pan)


def _add_door_boom_and_drum(stereo: np.ndarray, t0: float, gain: float = 0.72) -> None:
    """Heavy City Hall mahogany double doors booming open + dramatic low timpani hit."""
    n = stereo.shape[0]
    i0 = max(0, int(t0 * SR))
    ln = min(n - i0, int(0.95 * SR))
    if ln <= 32:
        return
    rng = np.random.default_rng(600)
    t = np.arange(ln, dtype=np.float64) / SR
    f_drum = 52.0 + 68.0 * np.exp(-t * 18.0)
    phi = np.cumsum(f_drum) / SR
    boom = np.sin(2.0 * np.pi * phi) * np.exp(-t * 3.8) * (1.0 - np.exp(-t * 200.0)) * 0.95
    raw = rng.normal(0.0, 1.0, ln).astype(np.float32)
    sos = butter(2, [90.0, 520.0], btype="bandpass", fs=SR, output="sos")
    wood = sosfilt(sos, raw).astype(np.float64) * np.exp(-t * 14.0) * 0.55
    sig = ((boom + wood) * gain).astype(np.float32)
    stereo[i0 : i0 + ln, 0] += sig
    stereo[i0 : i0 + ln, 1] += np.roll(sig, 16)


def _add_cash_brick_thwack(stereo: np.ndarray, t0: float, gain: float = 0.92) -> None:
    """Loud, razor-crisp thick paper-brick THWACK slamming onto mahogany desk!"""
    n = stereo.shape[0]
    i0 = max(0, int(t0 * SR))
    ln = min(n - i0, int(0.32 * SR))
    if ln <= 32:
        return
    rng = np.random.default_rng(606)
    t = np.arange(ln, dtype=np.float64) / SR
    # 1. Heavy desk wood thud (68 Hz punch)
    thud = np.sin(2.0 * np.pi * (68.0 * t + 90.0 * (1.0 - np.exp(-t * 55.0)) / 55.0)) * np.exp(-t * 16.0) * 0.95
    # 2. Razor-crisp paper stack slap transient (800 - 5400 Hz)
    raw = rng.normal(0.0, 1.0, ln).astype(np.float32)
    sos = butter(2, [750.0, 5600.0], btype="bandpass", fs=SR, output="sos")
    slap = sosfilt(sos, raw).astype(np.float64) * np.exp(-t * 62.0) * 1.15
    sig = ((thud + slap) * gain).astype(np.float32)
    stereo[i0 : i0 + ln, 0] += sig
    stereo[i0 : i0 + ln, 1] += np.roll(sig, 5)


def _add_straw_slurp(stereo: np.ndarray, t0: float, gain: float = 0.46) -> None:
    """Comical loud relaxed lemonade straw slurp!"""
    n = stereo.shape[0]
    i0 = max(0, int(t0 * SR))
    ln = min(n - i0, int(0.46 * SR))
    if ln <= 32:
        return
    rng = np.random.default_rng(707)
    t = np.arange(ln, dtype=np.float64) / SR
    u = t / 0.46
    # Rising bubbling suction noise modulated at 26-44 Hz
    raw = rng.normal(0.0, 1.0, ln).astype(np.float32)
    sos = butter(2, [950.0, 4200.0], btype="bandpass", fs=SR, output="sos")
    suck = sosfilt(sos, raw).astype(np.float64)
    bubble = 0.55 + 0.45 * np.sin(2.0 * np.pi * (24.0 + 34.0 * u) * t)
    env = np.sin(u * np.pi) ** 0.75
    chirp = np.sin(2.0 * np.pi * np.cumsum(420.0 + 1350.0 * (u ** 1.8)) / SR) * 0.22
    sig = ((suck * bubble * 0.85 + chirp) * env * gain).astype(np.float32)
    stereo[i0 : i0 + ln, 0] += sig
    stereo[i0 : i0 + ln, 1] += np.roll(sig, 10)


def _add_slot_jackpot_ding(stereo: np.ndarray, t_tick_start: float, t_ten_million: float, gain: float = 0.65) -> None:
    """Rapid ascending slot-machine ticker bursting into massive triumphant DING-DING-DING! on 'ten million'."""
    # Rapid ticker clicks leading into t_ten_million
    cur = t_tick_start
    step = 0.055
    idx = 0
    while cur < t_ten_million - 0.04:
        _add_coin_clink(stereo, cur, pitch_mult=0.85 + idx * 0.06, gain=0.22)
        cur += step
        idx += 1

    # Massive triumphant jackpot DING-DING-DING! (C6 - E6 - G6 - C7 major chord fanfare!)
    _add_arcade_chime(stereo, t_ten_million - 0.02, [1046.5, 1318.5, 1568.0, 2093.0], step=0.055, gain=gain * 0.72)
    _add_coin_clink(stereo, t_ten_million + 0.04, pitch_mult=1.25, gain=gain * 0.62)
    _add_coin_clink(stereo, t_ten_million + 0.18, pitch_mult=1.42, gain=gain * 0.65)
    _add_coin_clink(stereo, t_ten_million + 0.34, pitch_mult=1.60, gain=gain * 0.72)


def _build_upbeat_underdog_bed(n_samples: int, t_s6: float, t_slap: float, t_s7: float, t_10m: float) -> np.ndarray:
    """
    Subtle, quirky, bright marimba/plucked-bass underdog groove (~116 BPM) that stays gently tucked
    under the deadpan narrator, drops dramatically during City Hall approach/slap, and blooms bright in Shot 7!
    """
    bed = np.zeros((n_samples, 2), dtype=np.float32)
    beat_sec = 60.0 / 116.0
    # Playful C-major / A-minor sneaky-clever walking pattern
    bass_notes = [130.81, 164.81, 196.00, 164.81, 146.83, 174.61, 220.00, 196.00]
    marimba_notes = [523.25, 659.25, 783.99, 659.25, 587.33, 698.46, 880.00, 783.99]

    dur = n_samples / SR
    step_i = 0
    while step_i * (beat_sec * 0.5) < dur:
        t0 = step_i * (beat_sec * 0.5)
        # Drop groove right as narrator enters City Hall for dramatic contrast before slap!
        if t_s6 <= t0 < t_s7 - 0.05:
            step_i += 1
            continue
        i0 = int(t0 * SR)
        # Bass pluck on quarter beats
        if step_i % 2 == 0:
            fb = bass_notes[(step_i // 2) % len(bass_notes)]
            ln = min(n_samples - i0, int(0.24 * SR))
            if ln > 16:
                t = np.arange(ln, dtype=np.float64) / SR
                b = (np.sin(2 * np.pi * fb * t) + 0.25 * np.sin(4 * np.pi * fb * t)) * np.exp(-t * 11.0) * 0.065
                bed[i0 : i0 + ln, 0] += b.astype(np.float32)
                bed[i0 : i0 + ln, 1] += b.astype(np.float32)
        # Light wood-marimba offbeat pluck
        if step_i % 2 == 1 or t0 >= t_s7:
            fm = marimba_notes[step_i % len(marimba_notes)]
            ln = min(n_samples - i0, int(0.16 * SR))
            if ln > 16:
                t = np.arange(ln, dtype=np.float64) / SR
                m = (np.sin(2 * np.pi * fm * t) + 0.18 * np.sin(8 * np.pi * fm * t) * np.exp(-t * 30.0)) * np.exp(-t * 16.0) * 0.042
                m32 = m.astype(np.float32)
                bed[i0 : i0 + ln, 0] += m32 * (1.15 if step_i % 4 == 1 else 0.85)
                bed[i0 : i0 + ln, 1] += m32 * (0.85 if step_i % 4 == 1 else 1.15)
        step_i += 1

    # Bright triumphant warm synth chord swell right on "ten million"
    i_jm = max(0, int(t_10m * SR))
    ln_jm = min(n_samples - i_jm, int(1.2 * SR))
    if ln_jm > 32:
        t = np.arange(ln_jm, dtype=np.float64) / SR
        env = np.minimum(1.0, t / 0.04) * np.exp(-t * 1.4)
        chord = (
            np.sin(2 * np.pi * 261.63 * t)
            + np.sin(2 * np.pi * 329.63 * t)
            + np.sin(2 * np.pi * 392.00 * t)
            + 0.7 * np.sin(2 * np.pi * 523.25 * t)
        ) * env * 0.055
        c32 = chord.astype(np.float32)
        bed[i_jm : i_jm + ln_jm, 0] += c32
        bed[i_jm : i_jm + ln_jm, 1] += np.roll(c32, 24)
    return bed


def build_ep02_one_dollar_tag_audio(
    spec: Blocky3DSpec,
    repo_root: Path,
    build_dir: Path,
    skip_tts: bool = False,
) -> dict[str, Any]:
    build_dir.mkdir(parents=True, exist_ok=True)
    voice_wav = build_dir / "voice.wav"
    words_json = build_dir / "words.json"
    seg_meta_json = build_dir / "seg_meta.json"

    if not skip_tts or not voice_wav.exists() or not words_json.exists() or not seg_meta_json.exists():
        tts = create_tts_provider(spec.tts.provider, repo_root=repo_root)
        chunks: list[np.ndarray] = []
        seg_meta: dict[str, dict[str, float]] = {}

        # Short 0.12s bright sunny breath before first word
        lead = np.zeros(int(0.12 * SR), dtype=np.float32)
        chunks.append(lead)
        cursor = len(lead) / SR

        tmp_wav = build_dir / "_tmp_seg.wav"
        for seg in EP02_SEGMENTS:
            tts.render_script(
                script_text=normalize_for_tts(seg["text"]),
                out_wav=tmp_wav,
                voice=spec.tts.voice,
                speed=spec.tts.speed,
                intro_lead_sec=0.0,
                outro_tail_sec=0.0,
            )
            raw, orig_sr = sf.read(str(tmp_wav), dtype="float32")
            if raw.ndim == 2:
                raw = np.mean(raw, axis=1)
            raw48 = _resample_48k(raw, orig_sr)
            trimmed = _trim_silence(raw48, SR, thresh_db=-35.0, pad_pre_ms=14.0, pad_post_ms=22.0)

            seg_start = cursor
            seg_end = cursor + len(trimmed) / SR
            seg_meta[seg["id"]] = {"start": round(seg_start, 4), "end": round(seg_end, 4)}
            chunks.append(trimmed)
            cursor = seg_end

            p_after = float(seg["pauseAfter"])
            if p_after > 0:
                gap = np.zeros(int(round(p_after * SR)), dtype=np.float32)
                chunks.append(gap)
                cursor += len(gap) / SR

        if tmp_wav.exists():
            tmp_wav.unlink()

        # Punchline Freeze Hold: hold victorious grin & $10,000,000 glowing tag for 0.65s, then hard cut!
        punchline_end_sec = cursor
        hold_samples = int(round(0.65 * SR))
        chunks.append(np.zeros(hold_samples, dtype=np.float32))

        full_arr = np.concatenate(chunks).astype(np.float32)
        sf.write(str(voice_wav), full_arr, SR, subtype="PCM_24")

        full_script = " ".join(s["text"] for s in EP02_SEGMENTS)
        words = align_voice_words(voice_wav, full_script)
        words_json.write_text(json.dumps([w.model_dump() for w in words], indent=2), encoding="utf-8")
        seg_meta["punchline_hold"] = {"start": round(punchline_end_sec, 4), "end": round(len(full_arr) / SR, 4)}
        seg_meta_json.write_text(json.dumps(seg_meta, indent=2), encoding="utf-8")
    else:
        full_arr, _ = sf.read(str(voice_wav), dtype="float32")
        words = [WordTimestamp.model_validate(x) for x in json.loads(words_json.read_text(encoding="utf-8"))]
        seg_meta = json.loads(seg_meta_json.read_text(encoding="utf-8"))

    n_samples = len(full_arr)
    duration_sec = n_samples / SR
    fps = int(spec.fps)
    n_frames = int(round(duration_sec * fps))

    # =========================================================================
    # RESOLVE EXACT WORD-SYNCED SHOT BOUNDARIES & BEAT TRIGGERS
    # =========================================================================
    t_tag_pulse = _find_word_time(words, "glowing price tag", 1, seg_meta["s1"]["start"] + 0.85)
    t_s2a = seg_meta["s2a"]["start"]
    t_five_hundred_1 = _find_word_time(words, "five hundred", 1, t_s2a + 0.75)
    t_s2b = seg_meta["s2b"]["start"]
    t_backflips = _find_word_time(words, "backflips", 1, seg_meta["s2b"]["end"] - 0.65)
    t_s3 = seg_meta["s3"]["start"]
    t_one_dollar = _find_word_time(words, "one dollar", 1, seg_meta["s3"]["end"] - 0.65)

    # Shot 4A / 4B / 4C rapid 3-shot grind montage locked strictly to mowing / hauling / walking!
    t_s4a = seg_meta["s4a"]["start"]
    t_s4b = seg_meta["s4b"]["start"]
    t_s4c = seg_meta["s4c"]["start"]

    # Shot 5: Mason Jar stacking to $500
    t_s5 = seg_meta["s5"]["start"]
    t_five_hundred_2 = _find_word_time(words, "five hundred", 2, seg_meta["s5"]["end"] - 0.55)

    # Shot 6A (City Hall doors boom open) -> Shot 6B (Slap cash brick on mayor's desk!)
    t_s6 = seg_meta["s6"]["start"]
    t_city_hall = _find_word_time(words, "city hall", 1, t_s6 + 0.9)
    t_slapped = _find_word_time(words, "slapped", 1, t_city_hall + 0.75)
    # Cut from grand City Hall doors into OTS desk slam ~0.55s before "slapped" so slam reads crisply!
    t_s6b = max(t_city_hall + 0.35, t_slapped - 0.52)

    # Shot 7: Sunny lawn reversal -> pan to narrator -> $10,000,000 jackpot explosion!
    t_s7 = seg_meta["s7a"]["start"]
    t_new_tag = _find_word_time(words, "new price tag", 1, seg_meta["s7b"]["start"] + 0.25)
    t_ten_million = _find_word_time(words, "ten million", 1, seg_meta["s7b"]["end"] - 0.62)

    ordered_shots: list[dict[str, Any]] = [
        {"id": "shot1_main_street",     "startSec": 0.0,               "endSec": round(t_s2a, 4)},
        {"id": "shot2a_mayor_500",      "startSec": round(t_s2a, 4),   "endSec": round(t_s2b, 4)},
        {"id": "shot2b_barber_2",       "startSec": round(t_s2b, 4),   "endSec": round(t_s3, 4)},
        {"id": "shot3_stuck_1",         "startSec": round(t_s3, 4),    "endSec": round(t_s4a, 4)},
        {"id": "shot4a_mowing",         "startSec": round(t_s4a, 4),   "endSec": round(t_s4b, 4)},
        {"id": "shot4b_bricks",         "startSec": round(t_s4b, 4),   "endSec": round(t_s4c, 4)},
        {"id": "shot4c_dogs",           "startSec": round(t_s4c, 4),   "endSec": round(t_s5, 4)},
        {"id": "shot5_mason_jar",       "startSec": round(t_s5, 4),    "endSec": round(t_s6, 4)},
        {"id": "shot6a_city_hall_doors","startSec": round(t_s6, 4),    "endSec": round(t_s6b, 4)},
        {"id": "shot6b_desk_slam",      "startSec": round(t_s6b, 4),   "endSec": round(t_s7, 4)},
        {"id": "shot7_ten_million",     "startSec": round(t_s7, 4),    "endSec": round(duration_sec, 4)},
    ]

    # =========================================================================
    # PROCESS VOICE + SYNTHESIZE SUNNY AMBIENCE, UNDERDOG GROOVE & ALL SFX CUES
    # =========================================================================
    narr_proc = _process_deadpan_voice(full_arr)
    rng = np.random.default_rng(10000000)

    # Subtle bright sunny town air bed (light warm breeze + tiny cheerful morning bird chirps)
    amb = np.zeros((n_samples, 2), dtype=np.float32)
    air_raw = rng.normal(0.0, 1.0, n_samples).astype(np.float32)
    sos_air = butter(2, [350.0, 2200.0], btype="bandpass", fs=SR, output="sos")
    breeze = sosfilt(sos_air, air_raw).astype(np.float32) * 0.030
    amb[:, 0] = breeze
    amb[:, 1] = np.roll(breeze, 640)

    # Distant cheerful morning bird chirps in sunny outdoor shots (1 & 7)
    for bt in [0.45, 2.15, t_s7 + 0.35]:
        i0 = max(0, int(bt * SR))
        ln = min(n_samples - i0, int(0.14 * SR))
        if ln > 16:
            tb = np.arange(ln, dtype=np.float64) / SR
            u = tb / 0.14
            fb = 3100.0 + 950.0 * np.sin(u * np.pi * 2.0)
            chirp = (np.sin(2 * np.pi * np.cumsum(fb) / SR) * np.sin(u * np.pi) * 0.055).astype(np.float32)
            amb[i0 : i0 + ln, 0] += chirp * 0.6
            amb[i0 : i0 + ln, 1] += chirp * 1.1

    # Subtle quirky underdog marimba/bass groove bed
    groove = _build_upbeat_underdog_bed(n_samples, t_s6, t_slapped, t_s7, t_ten_million)

    # Point SFX Bus
    sfx = np.zeros((n_samples, 2), dtype=np.float32)

    # Shot 1: Crisp synth/arcade chime synced to floating price tags pulsing brighter
    _add_arcade_chime(sfx, t_tag_pulse, [587.33, 880.0, 1174.66], step=0.06, gain=0.40)

    # Shot 2A: Crisp coin drop clink on "five hundred"
    _add_coin_clink(sfx, t_five_hundred_1, pitch_mult=1.05, gain=0.48)

    # Shot 2B: Cartoon whoosh + bouncy landing thud on "backflips" + muffled kid giggles
    _add_backflip_whoosh_and_boing(sfx, max(t_s2b + 0.8, t_backflips - 0.38), gain=0.52)
    _add_kid_giggles(sfx, max(t_s2b + 1.1, t_backflips - 0.05), gain=0.22)

    # Shot 3: Muted sad comedic brass puff + sputtering fluorescent buzz over dull $1 tag
    _add_sad_brass_and_buzz(sfx, t_s3 + 0.25, t_one_dollar - 0.10, gain=0.36)

    # Shot 4A / 4B / 4C: Rapid beat-synced grind montage + 3 ascending ka-ching chimes!
    _add_lawnmower_motor(sfx, t_s4a, max(0.7, t_s4b - t_s4a), rev=True, gain=0.28)
    _add_kaching(sfx, t_s4b - 0.22, pitch_mult=0.95, gain=0.42)

    _add_brick_clacks(sfx, t_s4b + 0.06, gain=0.46)
    _add_kaching(sfx, t_s4c - 0.20, pitch_mult=1.08, gain=0.44)

    _add_tiny_dog_yaps(sfx, t_s4c + 0.12, gain=0.38)
    _add_kaching(sfx, t_s5 - 0.24, pitch_mult=1.22, gain=0.48)

    # Shot 5: Ascending pitched coin/counter chimes ($498 -> $499 -> $500 level-up!)
    t_498 = max(t_s5 + 0.55, t_five_hundred_2 - 0.92)
    t_499 = max(t_s5 + 1.00, t_five_hundred_2 - 0.46)
    _add_coin_clink(sfx, t_498, pitch_mult=0.95, gain=0.42)
    _add_coin_clink(sfx, t_499, pitch_mult=1.12, gain=0.46)
    _add_arcade_chime(sfx, t_five_hundred_2 - 0.02, [659.25, 880.0, 1174.66, 1567.98], step=0.055, gain=0.52)

    # Shot 6: Heavy City Hall double doors booming open + dramatic drum + crisp cash-brick THWACK on "slapped"
    _add_door_boom_and_drum(sfx, t_s6 + 0.08, gain=0.72)
    _add_cash_brick_thwack(sfx, t_slapped, gain=0.95)

    # Shot 7: Calm sunny lawnmower hum + loud relaxed straw slurp + slot-machine ticker into DING-DING-DING!
    _add_lawnmower_motor(sfx, t_s7, max(1.2, t_new_tag - t_s7 + 0.2), rev=False, gain=0.16)
    _add_straw_slurp(sfx, max(t_s7 + 0.72, seg_meta["s7a"]["end"] - 0.12), gain=0.48)
    _add_slot_jackpot_ding(sfx, max(t_new_tag + 0.08, t_ten_million - 0.55), t_ten_million, gain=0.66)

    # Crisp subtle room glue on SFX
    sfx_fx = Pedalboard([
        HighpassFilter(cutoff_frequency_hz=34.0),
        Reverb(room_size=0.30, damping=0.65, wet_level=0.14, dry_level=0.92, width=0.80),
        Clipping(threshold_db=-3.0),
        Limiter(threshold_db=-1.8, release_ms=42.0),
    ])
    sfx_wet = sfx_fx(sfx.T, SR).T.astype(np.float32)

    mix_L = narr_proc * 0.94 + groove[:, 0] * 0.85 + amb[:, 0] * 0.70 + sfx_wet[:, 0] * 0.86
    mix_R = narr_proc * 0.94 + groove[:, 1] * 0.85 + amb[:, 1] * 0.70 + sfx_wet[:, 1] * 0.86
    stereo_raw = np.stack([mix_L, mix_R], axis=1).astype(np.float32)

    # Crisp 8ms anti-click hard-cut end
    edge = min(int(0.008 * SR), n_samples)
    stereo_raw[-edge:] *= np.linspace(1.0, 0.0, edge, dtype=np.float32)[:, None]

    pre_wav = build_dir / "blocky3d_premaster.wav"
    master_wav = build_dir / "master_audio.wav"
    master_mp3 = build_dir / "master_audio.mp3"
    sf.write(str(pre_wav), stereo_raw, SR, subtype="PCM_24")

    # Two-pass EBU R128 mastering (-10.0 LUFS)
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

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(master_wav),
            "-codec:a", "libmp3lame", "-b:a", "256k",
            str(master_mp3),
        ],
        check=True,
    )

    textures = generate_ep02_textures(build_dir / "textures")

    shots_framed: list[dict[str, Any]] = []
    for sh in ordered_shots:
        sf_i = int(round(sh["startSec"] * fps))
        ef_i = int(round(sh["endSec"] * fps))
        shots_framed.append({
            **sh,
            "startFrame": sf_i,
            "endFrame": max(sf_i + 1, ef_i),
        })
    for i in range(len(shots_framed) - 1):
        shots_framed[i]["endFrame"] = shots_framed[i + 1]["startFrame"]
    shots_framed[-1]["endFrame"] = n_frames

    beats = {
        "t_tag_pulse": round(t_tag_pulse, 4),
        "t_five_hundred_1": round(t_five_hundred_1, 4),
        "t_backflips": round(t_backflips, 4),
        "t_one_dollar": round(t_one_dollar, 4),
        "t_498": round(t_498, 4),
        "t_499": round(t_499, 4),
        "t_five_hundred_2": round(t_five_hundred_2, 4),
        "t_city_hall": round(t_city_hall, 4),
        "t_slapped": round(t_slapped, 4),
        "t_new_tag": round(t_new_tag, 4),
        "t_ten_million": round(t_ten_million, 4),
        "t_ten_million_frame": int(round(t_ten_million * fps)),
        "smash_cut_black": False,
        "smash_cut_frame": n_frames + 10,
        "vignetteStrength": 0.14,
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
        "videoSrc": "active_blocky3d/ep02_3d_base.mp4",
        "captionTheme": spec.captionTheme.model_dump(),
        "textures": textures,
        "beats": beats,
        "shots": shots_framed,
        "words": [w.model_dump() for w in words],
    }
