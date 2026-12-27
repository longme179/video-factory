from __future__ import annotations

"""
Audio-First Mastering & Thriller-Comedy Sound Design for
"IN THIS TOWN" — Episode 03: "100 WORDS A DAY" (~95–105s, >60s CRP-ready).

Uses the user's crisp pre-recorded viral VO (`episodes/itt03_hundred_words/audio/vo_raw.wav`)
when present (falling back to VoiceStudio `InThisTown_Viral` if absent), tightens dead gaps
while preserving key dramatic beats, runs 1:1 Whisper forced alignment, and layers bespoke
heist-comedy SFX & dynamic underscore mastered to -10.0 LUFS.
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
    HighpassFilter,
    Limiter,
    PeakFilter,
    Pedalboard,
    Reverb,
)
from scipy.signal import butter, resample_poly, sosfilt

from ..align import align_voice_words
from ..models import WordTimestamp
from ..tts import create_tts_provider
from ..tts.base import normalize_for_tts
from . import Blocky3DSpec
from .ep03_textures import generate_ep03_textures

SR = 48000


def _resample_48k(data: np.ndarray, orig_sr: int) -> np.ndarray:
    if orig_sr == SR:
        return data.astype(np.float32)
    g = int(np.gcd(orig_sr, SR))
    return resample_poly(data, SR // g, orig_sr // g).astype(np.float32)


def _find_word_time(words: list[WordTimestamp], phrase: str, occurrence: int = 1, default_sec: float = 0.0) -> float:
    _num = {
        "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
        "ten": "10", "twelve": "12", "fifty": "50", "hundred": "100",
        "thousand": "1000", "eleven": "11",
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
    # Fallback substring
    compact = "".join(target)
    for w in words:
        if compact and compact in norm(w.word):
            return float(w.start)
    return default_sec


def _polish_uploaded_vo(mono: np.ndarray) -> np.ndarray:
    """Gentle broadcast polish on user's viral Adam VO (preserves natural high pitch 100%)."""
    board = Pedalboard([
        HighpassFilter(cutoff_frequency_hz=85.0),
        PeakFilter(cutoff_frequency_hz=240.0, gain_db=1.2, q=0.9),
        PeakFilter(cutoff_frequency_hz=3500.0, gain_db=1.4, q=1.1),
        Compressor(threshold_db=-19.0, ratio=2.8, attack_ms=5.0, release_ms=80.0),
        Limiter(threshold_db=-1.0, release_ms=50.0),
    ])
    out = board(mono[None, :], SR)[0].astype(np.float32)
    active = out[np.abs(out) > 0.015]
    if len(active) > 500:
        rms = float(np.sqrt(np.mean(active ** 2)) + 1e-9)
        out *= min(3.2, (10.0 ** (-14.0 / 20.0)) / rms)
    return out


# =============================================================================
# BESPOKE HEIST / COMEDY / THRILLER SFX GENERATORS
# =============================================================================

def _add_chime_arp(stereo: np.ndarray, t0: float, freqs: list[float], step: float = 0.055, gain: float = 0.42) -> None:
    n = stereo.shape[0]
    for idx, f in enumerate(freqs):
        i0 = max(0, int((t0 + idx * step) * SR))
        ln = min(n - i0, int(0.38 * SR))
        if ln <= 16:
            continue
        t = np.arange(ln, dtype=np.float64) / SR
        atk = 1.0 - np.exp(-t * 360.0)
        dec = np.exp(-t * 9.5)
        s = (0.72 * np.sin(2 * np.pi * f * t) + 0.22 * np.sin(4 * np.pi * f * t) + 0.08 * np.sin(6 * np.pi * f * t)) * atk * dec * gain
        s32 = s.astype(np.float32)
        stereo[i0 : i0 + ln, 0] += s32 * (0.85 if idx % 2 == 0 else 1.12)
        stereo[i0 : i0 + ln, 1] += s32 * (1.12 if idx % 2 == 0 else 0.85)


def _add_stone_freeze(stereo: np.ndarray, t0: float, big: bool = True, gain: float = 0.82) -> None:
    """Heavy stone-crack + concrete lock-solid sub impact (Shot 2 & Shot 10 'Zero.')."""
    n = stereo.shape[0]
    i0 = max(0, int(t0 * SR))
    ln = min(n - i0, int((0.95 if big else 0.48) * SR))
    if ln <= 32:
        return
    rng = np.random.default_rng(int(t0 * 100) + 7)
    t = np.arange(ln, dtype=np.float64) / SR
    # Deep stone sub drop
    f_sub = 44.0 + 95.0 * np.exp(-t * 22.0)
    sub = np.sin(2 * np.pi * np.cumsum(f_sub) / SR) * np.exp(-t * (4.2 if big else 8.0)) * (1.0 - np.exp(-t * 240.0))
    # Crisp granite/stone crack crunch
    raw = rng.normal(0.0, 1.0, ln).astype(np.float32)
    sos = butter(2, [420.0, 3800.0], btype="bandpass", fs=SR, output="sos")
    crack = sosfilt(sos, raw).astype(np.float64) * np.exp(-t * 28.0) * 0.95
    # High crystalline freeze lock ping
    ice = np.sin(2 * np.pi * 2480.0 * t) * np.exp(-t * 24.0) * 0.22
    sig = ((sub * 0.92 + crack * 0.72 + ice) * gain).astype(np.float32)
    stereo[i0 : i0 + ln, 0] += sig
    stereo[i0 : i0 + ln, 1] += np.roll(sig, 11)


def _add_vault_alarm(stereo: np.ndarray, t0: float, count: int = 3, gain: float = 0.34) -> None:
    """Urgent rhythmic bank vault klaxon pulses."""
    n = stereo.shape[0]
    for k in range(count):
        i0 = max(0, int((t0 + k * 0.62) * SR))
        ln = min(n - i0, int(0.40 * SR))
        if ln <= 32:
            continue
        t = np.arange(ln, dtype=np.float64) / SR
        u = t / 0.40
        f = 740.0 + 360.0 * np.sin(u * np.pi)
        phi = np.cumsum(f) / SR
        env = np.minimum(1.0, t / 0.02) * np.minimum(1.0, (0.40 - t) / 0.04)
        klax = (0.65 * np.sin(2 * np.pi * phi) + 0.30 * np.sin(4 * np.pi * phi)) * env * gain
        k32 = klax.astype(np.float32)
        stereo[i0 : i0 + ln, 0] += k32
        stereo[i0 : i0 + ln, 1] += np.roll(k32, 16)


def _add_heavy_door_lock(stereo: np.ndarray, t0: float, gain: float = 0.65) -> None:
    """Heavy bank lobby door slam + metallic deadbolt clack."""
    n = stereo.shape[0]
    i0 = max(0, int(t0 * SR))
    ln = min(n - i0, int(0.35 * SR))
    if ln <= 32:
        return
    rng = np.random.default_rng(505)
    t = np.arange(ln, dtype=np.float64) / SR
    boom = np.sin(2 * np.pi * (58.0 * t + 85.0 * (1 - np.exp(-t * 40)) / 40)) * np.exp(-t * 14.0)
    raw = rng.normal(0.0, 1.0, ln).astype(np.float32)
    sos = butter(2, [900.0, 4800.0], btype="bandpass", fs=SR, output="sos")
    bolt = sosfilt(sos, raw).astype(np.float64) * np.exp(-np.abs(t - 0.12) * 90.0) * 0.8
    sig = ((boom * 0.85 + bolt) * gain).astype(np.float32)
    stereo[i0 : i0 + ln, 0] += sig
    stereo[i0 : i0 + ln, 1] += np.roll(sig, 8)


def _add_cardboard_snap(stereo: np.ndarray, t0: float, gain: float = 0.45) -> None:
    n = stereo.shape[0]
    i0 = max(0, int(t0 * SR))
    ln = min(n - i0, int(0.14 * SR))
    if ln <= 16:
        return
    rng = np.random.default_rng(303)
    t = np.arange(ln, dtype=np.float64) / SR
    raw = rng.normal(0.0, 1.0, ln).astype(np.float32)
    sos = butter(2, [380.0, 2600.0], btype="bandpass", fs=SR, output="sos")
    snap = sosfilt(sos, raw).astype(np.float32) * np.exp(-t * 36.0).astype(np.float32) * gain
    stereo[i0 : i0 + ln, 0] += snap
    stereo[i0 : i0 + ln, 1] += np.roll(snap, 6)


def _add_red_alert_beep(stereo: np.ndarray, t0: float, freq: float = 1480.0, gain: float = 0.42) -> None:
    n = stereo.shape[0]
    i0 = max(0, int(t0 * SR))
    ln = min(n - i0, int(0.10 * SR))
    if ln <= 16:
        return
    t = np.arange(ln, dtype=np.float64) / SR
    env = np.minimum(1.0, t / 0.004) * np.minimum(1.0, (0.10 - t) / 0.012)
    b = (np.sin(2 * np.pi * freq * t) * 0.8 + np.sin(2 * np.pi * freq * 2 * t) * 0.2) * env * gain
    b32 = b.astype(np.float32)
    stereo[i0 : i0 + ln, 0] += b32
    stereo[i0 : i0 + ln, 1] += b32


def _add_cash_drop_marble(stereo: np.ndarray, t0: float, gain: float = 0.78) -> None:
    """Heavy cash brick slapping onto marble floor + crisp fluttering bills."""
    n = stereo.shape[0]
    i0 = max(0, int(t0 * SR))
    ln = min(n - i0, int(0.42 * SR))
    if ln <= 32:
        return
    rng = np.random.default_rng(1111)
    t = np.arange(ln, dtype=np.float64) / SR
    thud = np.sin(2 * np.pi * (82.0 * t + 95.0 * (1 - np.exp(-t * 50)) / 50)) * np.exp(-t * 18.0) * 0.85
    raw = rng.normal(0.0, 1.0, ln).astype(np.float32)
    sos = butter(2, [1100.0, 6400.0], btype="bandpass", fs=SR, output="sos")
    paper = sosfilt(sos, raw).astype(np.float64) * (np.exp(-t * 55.0) * 1.0 + np.exp(-t * 11.0) * 0.35)
    sig = ((thud + paper) * gain).astype(np.float32)
    stereo[i0 : i0 + ln, 0] += sig
    stereo[i0 : i0 + ln, 1] += np.roll(sig, 7)


def _add_midnight_bell(stereo: np.ndarray, t0: float, gain: float = 0.62) -> None:
    """Deep iconic resonant midnight tower bell chime."""
    n = stereo.shape[0]
    i0 = max(0, int(t0 * SR))
    ln = min(n - i0, int(2.6 * SR))
    if ln <= 32:
        return
    t = np.arange(ln, dtype=np.float64) / SR
    atk = 1.0 - np.exp(-t * 240.0)
    bell = (
        1.00 * np.sin(2 * np.pi * 196.00 * t) * np.exp(-t * 0.9)
        + 0.70 * np.sin(2 * np.pi * 392.00 * t + 0.3) * np.exp(-t * 1.2)
        + 0.45 * np.sin(2 * np.pi * 493.88 * t + 0.8) * np.exp(-t * 1.6)
        + 0.30 * np.sin(2 * np.pi * 587.33 * t + 1.3) * np.exp(-t * 2.2)
    ) * atk * 0.45 * gain
    b32 = bell.astype(np.float32)
    stereo[i0 : i0 + ln, 0] += b32
    stereo[i0 : i0 + ln, 1] += np.roll(b32, 26)


def _build_dynamic_heist_bed(
    n_samples: int,
    t_alarm: float,
    t_zero: float,
    t_dead_silent: float,
    t_midnight: float,
) -> np.ndarray:
    """
    Dynamic 3-act procedural soundtrack tucked 12 dB under voice:
      - Act 1 (0 .. t_alarm): Quirky plucked marimba/bass town groove (114 BPM)
      - Act 2 (t_alarm .. t_zero): Tense stealthy heist bass pulse (minor key!)
      - Dead Silence Window (t_dead_silent .. t_midnight): ZERO music for razor-sharp punchline tension!
      - Act 3 (t_midnight .. end): Bright triumphant major resolution groove!
    """
    bed = np.zeros((n_samples, 2), dtype=np.float32)
    dur = n_samples / SR
    beat = 60.0 / 114.0
    step_sec = beat * 0.5

    town_bass = [130.81, 164.81, 196.00, 164.81, 146.83, 174.61, 220.00, 196.00]
    town_mar = [523.25, 659.25, 783.99, 659.25, 587.33, 698.46, 880.00, 783.99]
    heist_bass = [110.00, 110.00, 130.81, 123.47, 98.00, 98.00, 116.54, 110.00]

    step_i = 0
    while step_i * step_sec < dur:
        t0 = step_i * step_sec
        # Drop music COMPLETELY during dead-silence punchline window!
        if t_dead_silent - 0.1 <= t0 < t_midnight - 0.05:
            step_i += 1
            continue
        i0 = int(t0 * SR)
        if t_alarm <= t0 < t_zero + 0.1:
            # Tense heist minor bass + subtle high tick
            fb = heist_bass[step_i % len(heist_bass)]
            ln = min(n_samples - i0, int(0.22 * SR))
            if ln > 16:
                t = np.arange(ln, dtype=np.float64) / SR
                b = (np.sin(2 * np.pi * fb * t) + 0.35 * np.sin(4 * np.pi * fb * t)) * np.exp(-t * 13.0) * 0.058
                bed[i0 : i0 + ln, 0] += b.astype(np.float32)
                bed[i0 : i0 + ln, 1] += b.astype(np.float32)
        else:
            # Quirky bright town groove (Act 1 & Act 3 finale!)
            if step_i % 2 == 0:
                fb = town_bass[(step_i // 2) % len(town_bass)]
                ln = min(n_samples - i0, int(0.24 * SR))
                if ln > 16:
                    t = np.arange(ln, dtype=np.float64) / SR
                    b = (np.sin(2 * np.pi * fb * t) + 0.22 * np.sin(4 * np.pi * fb * t)) * np.exp(-t * 11.0) * 0.056
                    bed[i0 : i0 + ln, 0] += b.astype(np.float32)
                    bed[i0 : i0 + ln, 1] += b.astype(np.float32)
            if step_i % 2 == 1 or t0 >= t_midnight:
                fm = town_mar[step_i % len(town_mar)]
                ln = min(n_samples - i0, int(0.15 * SR))
                if ln > 16:
                    t = np.arange(ln, dtype=np.float64) / SR
                    m = (np.sin(2 * np.pi * fm * t) + 0.16 * np.sin(8 * np.pi * fm * t) * np.exp(-t * 30.0)) * np.exp(-t * 17.0) * 0.038
                    m32 = m.astype(np.float32)
                    bed[i0 : i0 + ln, 0] += m32 * (1.12 if step_i % 4 == 1 else 0.88)
                    bed[i0 : i0 + ln, 1] += m32 * (0.88 if step_i % 4 == 1 else 1.12)
        step_i += 1
    return bed


def build_ep03_hundred_words_audio(
    spec: Blocky3DSpec,
    repo_root: Path,
    build_dir: Path,
    skip_tts: bool = False,
) -> dict[str, Any]:
    ep_dir = build_dir.parent
    build_dir.mkdir(parents=True, exist_ok=True)
    voice_wav = build_dir / "voice.wav"
    words_json = build_dir / "words.json"
    script_path = ep_dir / "script.txt"
    script_text = script_path.read_text(encoding="utf-8").strip()

    raw_user_vo = ep_dir / "audio" / "vo_raw.wav"

    if not skip_tts or not voice_wav.exists() or not words_json.exists():
        if raw_user_vo.exists():
            # Tighten overly long inter-clip pauses (>0.32s -> 0.20s) while keeping user's exact viral Adam voice!
            tight_wav = build_dir / "_vo_tight.wav"
            subprocess.run(
                [
                    "ffmpeg", "-y", "-v", "error",
                    "-i", str(raw_user_vo),
                    "-af", "silenceremove=stop_periods=-1:stop_duration=0.34:stop_threshold=-42dB:stop_silence=0.22",
                    "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s24le",
                    str(tight_wav),
                ],
                check=True,
            )
            arr, _ = sf.read(str(tight_wav), dtype="float32")
            # Add tiny 0.12s lead + 0.55s crisp victory hold at end
            arr = np.concatenate([
                np.zeros(int(0.12 * SR), dtype=np.float32),
                arr.astype(np.float32),
                np.zeros(int(0.55 * SR), dtype=np.float32),
            ])
            sf.write(str(voice_wav), arr, SR, subtype="PCM_24")
            tight_wav.unlink(missing_ok=True)
        else:
            tts = create_tts_provider(spec.tts.provider, repo_root=repo_root)
            tts.render_script(
                script_text=normalize_for_tts(script_text),
                out_wav=voice_wav,
                voice=spec.tts.voice,
                speed=spec.tts.speed,
                intro_lead_sec=0.12,
                outro_tail_sec=0.55,
            )

        words = align_voice_words(voice_wav, script_text)
        words_json.write_text(json.dumps([w.model_dump() for w in words], indent=2), encoding="utf-8")
    else:
        words = [WordTimestamp.model_validate(x) for x in json.loads(words_json.read_text(encoding="utf-8"))]

    full_arr, orig_sr = sf.read(str(voice_wav), dtype="float32")
    if full_arr.ndim == 2:
        full_arr = np.mean(full_arr, axis=1)
    full_arr = _resample_48k(full_arr, orig_sr)

    n_samples = len(full_arr)
    duration_sec = n_samples / SR
    fps = int(spec.fps)
    n_frames = int(round(duration_sec * fps))

    # =========================================================================
    # RESOLVE ALL 13 CINEMATIC SHOT BOUNDARIES & BEAT TRIGGERS FROM WHISPER
    # =========================================================================
    t_reset100   = _find_word_time(words, "one hundred", 1, 3.0)
    t_s02        = _find_word_time(words, "hit zero", 1, 7.2)
    t_s03        = _find_word_time(words, "most people", 1, 11.8)
    t_s04        = _find_word_time(words, "except my boss", 1, 22.0)
    t_400        = _find_word_time(words, "four hundred", 1, t_s04 + 5.5)
    t_s05        = _find_word_time(words, "last friday", 1, 30.0)
    t_alarm      = _find_word_time(words, "vault alarm", 1, t_s05 + 1.5)
    t_locked     = _find_word_time(words, "locked the front", 1, t_s05 + 5.2)
    t_s06        = _find_word_time(words, "i only had three", 1, 39.0)
    t_s07        = _find_word_time(words, "vance immediately", 1, 43.0)
    t_s08        = _find_word_time(words, "then mia", 1, 56.0)
    t_receipt    = _find_word_time(words, "printed receipt", 1, t_s08 + 3.2)
    t_s09        = _find_word_time(words, "every single eye", 1, 66.0)
    t_flash_two  = _find_word_time(words, "flashing red", 1, t_s09 + 4.0)
    t_s10        = _find_word_time(words, "vances jaw", 1, _find_word_time(words, "jaw dropped", 1, 72.0) - 0.5)
    t_thats_fake = _find_word_time(words, "thats fake", 1, t_s10 + 2.8)
    t_zero       = _find_word_time(words, "zero", 2, t_thats_fake + 1.1)
    t_s11        = _find_word_time(words, "his body froze", 1, t_zero + 0.7)
    t_cash_hit   = _find_word_time(words, "marble floor", 1, t_s11 + 5.5)
    t_dead_sil   = _find_word_time(words, "dead silent", 1, t_cash_hit + 1.2)
    t_s12        = _find_word_time(words, "i checked my watch", 1, t_dead_sil + 1.2)
    t_nice       = _find_word_time(words, "nice try", 1, t_s12 + 6.5)
    t_try        = _find_word_time(words, "try", 1, t_nice + 0.35)
    t_boss_end   = _find_word_time(words, "boss", 2, t_try + 0.35)
    t_s13        = _find_word_time(words, "i froze for", 1, t_boss_end + 0.6)
    t_midnight   = _find_word_time(words, "clock struck midnight", 1, t_s13 + 2.1)

    ordered_shots: list[dict[str, Any]] = [
        {"id": "shot01_midnight_reset",   "startSec": 0.0,               "endSec": round(t_s02, 4)},
        {"id": "shot02_frozen_statue",    "startSec": round(t_s02, 4),   "endSec": round(t_s03, 4)},
        {"id": "shot03_mia_signs",        "startSec": round(t_s03, 4),   "endSec": round(t_s04, 4)},
        {"id": "shot04_boss_vance_400",   "startSec": round(t_s04, 4),   "endSec": round(t_s05, 4)},
        {"id": "shot05_vault_alarm",      "startSec": round(t_s05, 4),   "endSec": round(t_s06, 4)},
        {"id": "shot06_narrator_three",   "startSec": round(t_s06, 4),   "endSec": round(t_s07, 4)},
        {"id": "shot07_vance_accuses",    "startSec": round(t_s07, 4),   "endSec": round(t_s08, 4)},
        {"id": "shot08_mia_receipt",      "startSec": round(t_s08, 4),   "endSec": round(t_s09, 4)},
        {"id": "shot09_flashing_two",     "startSec": round(t_s09, 4),   "endSec": round(t_s10, 4)},
        {"id": "shot10_thats_fake_zero",  "startSec": round(t_s10, 4),   "endSec": round(t_s11, 4)},
        {"id": "shot11_cash_drops",       "startSec": round(t_s11, 4),   "endSec": round(t_s12, 4)},
        {"id": "shot12_nice_try_boss",    "startSec": round(t_s12, 4),   "endSec": round(t_s13, 4)},
        {"id": "shot13_midnight_win",     "startSec": round(t_s13, 4),   "endSec": round(duration_sec, 4)},
    ]

    # Enforce strict monotonic timestamps in case Whisper drifts slightly
    for i in range(len(ordered_shots) - 1):
        if ordered_shots[i + 1]["startSec"] <= ordered_shots[i]["startSec"] + 1.0:
            ordered_shots[i + 1]["startSec"] = round(ordered_shots[i]["startSec"] + 2.0, 4)
        ordered_shots[i]["endSec"] = ordered_shots[i + 1]["startSec"]

    # =========================================================================
    # PROCESS VOICE + SYNTHESIZE DYNAMIC SOUNDTRACK & WORD-SYNCED SFX
    # =========================================================================
    vo_proc = _polish_uploaded_vo(full_arr)
    bed = _build_dynamic_heist_bed(n_samples, t_alarm, t_zero, t_dead_sil, t_midnight)
    sfx = np.zeros((n_samples, 2), dtype=np.float32)

    # Shot 1: Midnight 100 reset sparkle chime
    _add_chime_arp(sfx, t_reset100, [523.25, 659.25, 783.99, 1046.5], step=0.055, gain=0.40)
    # Shot 2: Stone freeze lock!
    _add_stone_freeze(sfx, t_s02 + 0.55, big=False, gain=0.68)
    # Shot 3: Mia cardboard sign snap
    _add_cardboard_snap(sfx, t_s03 + 2.2, gain=0.42)
    # Shot 4: Vance gold 400 arrogant chime
    _add_chime_arp(sfx, t_400, [440.0, 554.37, 659.25, 880.0], step=0.06, gain=0.42)
    # Shot 5: Vault alarm klaxon + sheriff door lock BOOM!
    _add_vault_alarm(sfx, t_alarm, count=3, gain=0.32)
    _add_heavy_door_lock(sfx, t_locked, gain=0.68)
    # Shot 8: Mia flips Pawn Shop Receipt!
    _add_cardboard_snap(sfx, t_s08 + 1.4, gain=0.52)
    _add_chime_arp(sfx, t_receipt, [392.0, 466.16, 587.33], step=0.07, gain=0.35)
    # Shot 9: Flashing red 2 alert beeps!
    _add_red_alert_beep(sfx, t_flash_two, freq=1420.0, gain=0.42)
    _add_red_alert_beep(sfx, t_flash_two + 0.24, freq=1420.0, gain=0.42)
    # Shot 10: "That's fake!" -> 2->1->0 -> MASSIVE CONCRETE FREEZE BOOM on "Zero."!
    _add_red_alert_beep(sfx, t_thats_fake, freq=1680.0, gain=0.38)
    _add_red_alert_beep(sfx, t_thats_fake + 0.34, freq=1860.0, gain=0.42)
    _add_stone_freeze(sfx, t_zero, big=True, gain=0.88)
    # Shot 11: Thick vault cash brick SLAPS onto marble floor!
    _add_cash_drop_marble(sfx, t_cash_hit - 0.15, gain=0.80)
    # Shot 12: Watch 11:59 crisp beep + 3 countdown ticks on "Nice", "try", "boss" + crisp freeze click!
    _add_red_alert_beep(sfx, t_s12 + 1.15, freq=3650.0, gain=0.32)
    _add_red_alert_beep(sfx, t_nice, freq=1100.0, gain=0.30)
    _add_red_alert_beep(sfx, t_try, freq=1240.0, gain=0.32)
    _add_red_alert_beep(sfx, t_boss_end, freq=1420.0, gain=0.36)
    _add_stone_freeze(sfx, t_s13 + 0.12, big=False, gain=0.52)
    # Shot 13: MIDNIGHT BELL + BLAZING 100 RESET FANFARE!
    _add_midnight_bell(sfx, t_midnight, gain=0.64)
    _add_chime_arp(sfx, t_midnight + 0.35, [523.25, 659.25, 783.99, 1046.5, 1318.5], step=0.055, gain=0.50)

    sfx_fx = Pedalboard([
        HighpassFilter(cutoff_frequency_hz=32.0),
        Reverb(room_size=0.34, damping=0.60, wet_level=0.16, dry_level=0.90, width=0.82),
        Clipping(threshold_db=-3.0),
        Limiter(threshold_db=-1.8, release_ms=42.0),
    ])
    sfx_wet = sfx_fx(sfx.T, SR).T.astype(np.float32)

    mix_L = vo_proc * 0.96 + bed[:, 0] * 0.85 + sfx_wet[:, 0] * 0.86
    mix_R = vo_proc * 0.96 + bed[:, 1] * 0.85 + sfx_wet[:, 1] * 0.86
    stereo_raw = np.stack([mix_L, mix_R], axis=1).astype(np.float32)

    edge = min(int(0.010 * SR), n_samples)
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
            "-i", str(pre_wav), "-af", ln,
            "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(master_wav),
        ],
        check=True,
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(master_wav), "-codec:a", "libmp3lame", "-b:a", "256k", str(master_mp3),
        ],
        check=True,
    )

    textures = generate_ep03_textures(build_dir / "textures")

    shots_framed: list[dict[str, Any]] = []
    for sh in ordered_shots:
        sf_i = int(round(sh["startSec"] * fps))
        ef_i = int(round(sh["endSec"] * fps))
        shots_framed.append({**sh, "startFrame": sf_i, "endFrame": max(sf_i + 1, ef_i)})
    for i in range(len(shots_framed) - 1):
        shots_framed[i]["endFrame"] = shots_framed[i + 1]["startFrame"]
    shots_framed[-1]["endFrame"] = n_frames

    beats = {
        "t_reset100": round(t_reset100, 4),
        "t_400": round(t_400, 4),
        "t_alarm": round(t_alarm, 4),
        "t_locked": round(t_locked, 4),
        "t_receipt": round(t_receipt, 4),
        "t_flash_two": round(t_flash_two, 4),
        "t_thats_fake": round(t_thats_fake, 4),
        "t_zero": round(t_zero, 4),
        "t_zero_frame": int(round(t_zero * fps)),
        "t_cash_hit": round(t_cash_hit, 4),
        "t_dead_sil": round(t_dead_sil, 4),
        "t_nice": round(t_nice, 4),
        "t_try": round(t_try, 4),
        "t_boss_end": round(t_boss_end, 4),
        "t_midnight": round(t_midnight, 4),
        "t_midnight_frame": int(round(t_midnight * fps)),
        "smash_cut_black": False,
        "smash_cut_frame": n_frames + 10,
        "vignetteStrength": 0.18,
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
        "videoSrc": "active_blocky3d/ep03_3d_base.mp4",
        "captionTheme": spec.captionTheme.model_dump(),
        "textures": textures,
        "beats": beats,
        "shots": shots_framed,
        "words": [w.model_dump() for w in words],
    }
