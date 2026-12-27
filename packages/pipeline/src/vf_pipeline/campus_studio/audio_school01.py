"""
Audio-First Multi-Voice Storytelling & Dynamic Sound Design Engine
for Episode 01 ("In this school..." Series): "THE SHADOW SWAP" (`school01_shadow_swap`, ~95s @ 24fps).

STRICT VOICE CONTRACT:
  - Minh (ONLY character on cloned VoiceStudio model!):
      `InThisTown_Viral` (hook / normal) · `InThisTown_Hype` (chase / climax) · `InThisTown_Punchline` (twist / karma)
  - Thầy Hưng (Strict Professor): Kokoro `am_michael`
  - Linh (Best Friend):           Kokoro `af_bella`
  - Khải (Rival / Cheater):       Kokoro `am_fenrir`
  - Chú Năm (Kebab Vendor):       Kokoro `bm_george`
  - Bé Mướp (Campus Cat):         Synthesized realistic feline meow/chirp SFX (ZERO human voice!)

ALGORITHMIC AUDIO TARGETS (from 50M-view Viral DB):
  - Speech density: <= 3.1 wps (~260 words / ~94s)
  - Dynamic range:  LRA >= 7.0 LU via 4 explicit Silence / Music / Visual-Comedy Drops!
"""

from __future__ import annotations

import json
import math
import re
import subprocess
import wave
from pathlib import Path
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[5]
OUT_DIR = REPO_ROOT / "episodes" / "school01_shadow_swap" / "build"
SFX_DIR = REPO_ROOT / "tools" / "roblox_native" / "town-story-engine" / "assets" / "sfx"
VOICESTUDIO_BIN = REPO_ROOT / "tools" / "voicestudio" / "VoiceStudio"
KOKORO_ONNX = REPO_ROOT / "models" / "kokoro" / "kokoro-v1.0.onnx"
KOKORO_VOICES = REPO_ROOT / "models" / "kokoro" / "voices-v1.0.bin"

SR = 48000
FPS = 24


def _load_wav_mono(path: Path) -> np.ndarray:
    tmp = path.with_suffix(".tmp48.wav")
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(path), "-ac", "1", "-ar", str(SR), str(tmp)],
        check=True,
    )
    with wave.open(str(tmp), "rb") as wf:
        data = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    tmp.unlink(missing_ok=True)
    return data


def _save_wav_stereo(path: Path, stereo: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(stereo, -0.99, 0.99)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def _trim_silence(sig: np.ndarray, thresh: float = 0.011, pad_ms: float = 28.0) -> np.ndarray:
    idx = np.where(np.abs(sig) > thresh)[0]
    if len(idx) == 0:
        return sig
    pad = int(SR * pad_ms / 1000.0)
    s = max(0, int(idx[0]) - pad)
    e = min(len(sig), int(idx[-1]) + pad)
    out = sig[s:e].copy()
    fade = min(int(SR * 0.012), len(out) // 4)
    if fade > 0:
        out[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)
        out[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    return out


def _ffmpeg_fx(sig: np.ndarray, af: str, tmp_dir: Path, tag: str) -> np.ndarray:
    raw = tmp_dir / f"_{tag}_in.wav"
    out = tmp_dir / f"_{tag}_out.wav"
    pcm = (np.clip(sig, -0.99, 0.99) * 32767.0).astype(np.int16)
    with wave.open(str(raw), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw), "-af", af, "-ac", "1", "-ar", str(SR), str(out)],
        check=True,
    )
    res = _load_wav_mono(out)
    raw.unlink(missing_ok=True)
    out.unlink(missing_ok=True)
    return res


def _synth_voicestudio_strict(text: str, out_wav: Path, voice: str = "InThisTown_Viral", seed: int = 42) -> np.ndarray:
    """STRICT VoiceStudio synthesis for Minh ONLY. Reuses cached wav if present; raises if VoiceStudio fails."""
    if out_wav.exists() and out_wav.stat().st_size > 2000:
        return _trim_silence(_load_wav_mono(out_wav))
    res = subprocess.run(
        [str(VOICESTUDIO_BIN), "speak", "--voice", voice, "--seed", str(seed), "--output", str(out_wav), text],
        capture_output=True,
        text=True,
        timeout=90,
    )
    if res.returncode != 0 or not out_wav.exists() or out_wav.stat().st_size < 2000:
        raise RuntimeError(
            f"VoiceStudio FAILED for voice={voice} on '{text[:40]}': rc={res.returncode}\n"
            f"stdout={res.stdout}\nstderr={res.stderr}"
        )
    sig = _load_wav_mono(out_wav)
    return _trim_silence(sig)


def _synth_kokoro(kokoro, text: str, voice: str, speed: float, tmp_dir: Path, tag: str, af: str = "") -> np.ndarray:
    samples, orig_sr = kokoro.create(text, voice=voice, speed=speed, lang="en-us")
    samples = samples.astype(np.float32)
    raw = tmp_dir / f"_{tag}_k.wav"
    pcm = (np.clip(samples, -0.99, 0.99) * 32767.0).astype(np.int16)
    with wave.open(str(raw), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(int(orig_sr))
        wf.writeframes(pcm.tobytes())
    flt = af if af else "highpass=f=85"
    out = tmp_dir / f"_{tag}_k48.wav"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw), "-af", flt, "-ac", "1", "-ar", str(SR), str(out)],
        check=True,
    )
    sig = _load_wav_mono(out)
    raw.unlink(missing_ok=True)
    out.unlink(missing_ok=True)
    return _trim_silence(sig)


def _norm_peak(sig: np.ndarray, target_rms: float = 0.21) -> np.ndarray:
    rms = float(np.sqrt(np.mean(sig**2) + 1e-12))
    if rms < 1e-6:
        return sig
    g = min(target_rms / rms, 4.0)
    return np.tanh(sig * g * 1.12) * 0.90


def _mix_in(buf: np.ndarray, sig: np.ndarray, start_s: float, gain: float = 1.0, pan: float = 0.0) -> None:
    i0 = int(round(start_s * SR))
    if i0 >= len(buf) or i0 + len(sig) <= 0:
        return
    src_s = max(0, -i0)
    dst_s = max(0, i0)
    n = min(len(sig) - src_s, len(buf) - dst_s)
    if n <= 0:
        return
    if sig.ndim == 2:
        buf[dst_s : dst_s + n] += sig[src_s : src_s + n] * gain
    else:
        angle = (pan + 1.0) * math.pi * 0.25
        gl = math.cos(angle) * gain
        gr = math.sin(angle) * gain
        chunk = sig[src_s : src_s + n]
        buf[dst_s : dst_s + n, 0] += chunk * gl
        buf[dst_s : dst_s + n, 1] += chunk * gr


# ---------------------------------------------------------------------------
# Procedural Score & Cinematic Foley (48 kHz, Zero Copyright, High LRA!)
# ---------------------------------------------------------------------------
def synth_campus_mystery_bed(dur_s: float) -> np.ndarray:
    """Curious Ghibli-meets-mystery marimba + warm plucked cello bed for Act 1 opening."""
    n = int(dur_s * SR)
    out = np.zeros((n, 2), dtype=np.float32)
    notes = [293.66, 349.23, 440.00, 392.00, 329.63, 392.00, 440.00, 523.25]  # Dm9 curiosity
    step_s = 0.42
    for idx in range(int(dur_s / step_s) + 1):
        i0 = int(idx * step_s * SR)
        ln = min(int(0.40 * SR), n - i0)
        if ln <= 0:
            break
        t = np.arange(ln, dtype=np.float32) / SR
        f = notes[idx % len(notes)]
        pluck = (np.sin(2 * math.pi * f * t) + 0.30 * np.sin(2 * math.pi * 2 * f * t) * np.exp(-t * 14.0)) * np.exp(-t * 6.5) * 0.16
        pan = -0.35 if idx % 2 == 0 else 0.35
        out[i0 : i0 + ln, 0] += pluck * (0.75 - pan * 0.25)
        out[i0 : i0 + ln, 1] += pluck * (0.75 + pan * 0.25)
        if idx % 4 == 0:
            bl = min(int(1.6 * SR), n - i0)
            tb = np.arange(bl, dtype=np.float32) / SR
            bf = 146.83 if (idx // 4) % 2 == 0 else 130.81
            cello = np.sin(2 * math.pi * bf * tb) * np.minimum(tb / 0.12, 1.0) * np.exp(-tb * 1.1) * 0.13
            out[i0 : i0 + bl, 0] += cello
            out[i0 : i0 + bl, 1] += cello
    fade = min(int(0.12 * SR), n // 4)
    out[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)[:, None]
    out[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)[:, None]
    return out


def synth_chase_pulse(dur_s: float, bpm: float = 128.0) -> np.ndarray:
    """Tight stealth-chase percussion + plucked bass ostinato (leaves huge headroom for voice!)."""
    n = int(dur_s * SR)
    out = np.zeros((n, 2), dtype=np.float32)
    beat = 60.0 / bpm
    bass_seq = [146.83, 146.83, 174.61, 164.81, 130.81, 130.81, 164.81, 146.83]
    hi_seq = [587.33, 440.00, 523.25, 440.00, 659.25, 523.25, 587.33, 440.00]
    for b in range(int(dur_s / beat) + 1):
        i0 = int(b * beat * SR)
        # Soft punchy tom/kick
        kl = min(int(0.14 * SR), n - i0)
        if kl > 0:
            tk = np.arange(kl, dtype=np.float32) / SR
            freq = 135.0 * np.exp(-tk * 26.0) + 48.0
            kick = np.sin(2 * math.pi * np.cumsum(freq) / SR) * np.exp(-tk * 15.0) * 0.28
            out[i0 : i0 + kl, 0] += kick
            out[i0 : i0 + kl, 1] += kick
        # Tight plucked upright bass
        bl = min(int(beat * 0.85 * SR), n - i0)
        if bl > 0:
            tb = np.arange(bl, dtype=np.float32) / SR
            bf = bass_seq[b % len(bass_seq)]
            bass = np.tanh(1.8 * np.sin(2 * math.pi * bf * tb)) * np.exp(-tb * 7.5) * 0.16
            out[i0 : i0 + bl, 0] += bass
            out[i0 : i0 + bl, 1] += bass
        # Syncopated woodblock/marimba tick on off-8th
        off = i0 + int(beat * 0.5 * SR)
        ol = min(int(0.16 * SR), n - off)
        if ol > 0:
            to = np.arange(ol, dtype=np.float32) / SR
            hf = hi_seq[b % len(hi_seq)]
            tick = np.sin(2 * math.pi * hf * to) * np.exp(-to * 24.0) * 0.11
            pan = -0.4 if b % 2 == 0 else 0.4
            out[off : off + ol, 0] += tick * (0.75 - pan * 0.25)
            out[off : off + ol, 1] += tick * (0.75 + pan * 0.25)
    fade = min(int(0.18 * SR), n // 5)
    out[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)[:, None]
    out[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)[:, None]
    return out


def synth_karma_pizzicato(dur_s: float) -> np.ndarray:
    """Bright playful Ghibli/Pixar pizzicato + Rhodes karma victory groove for Act 4!"""
    n = int(dur_s * SR)
    out = np.zeros((n, 2), dtype=np.float32)
    chords = [
        [261.63, 329.63, 392.00, 493.88],  # Cmaj7
        [220.00, 261.63, 329.63, 392.00],  # Am7
        [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        [196.00, 246.94, 293.66, 392.00],  # G6
    ]
    beat = 0.36
    for idx in range(int(dur_s / beat) + 1):
        i0 = int(idx * beat * SR)
        ln = min(int(0.32 * SR), n - i0)
        if ln <= 0:
            break
        t = np.arange(ln, dtype=np.float32) / SR
        chord = chords[(idx // 4) % len(chords)]
        f = chord[idx % len(chord)] * (2.0 if idx % 2 == 1 else 1.0)
        pizz = (np.sin(2 * math.pi * f * t) + 0.4 * np.sin(2 * math.pi * 2 * f * t) * np.exp(-t * 18.0)) * np.exp(-t * 11.0) * 0.22
        pan = -0.35 if idx % 2 == 0 else 0.35
        out[i0 : i0 + ln, 0] += pizz * (0.75 - pan * 0.25)
        out[i0 : i0 + ln, 1] += pizz * (0.75 + pan * 0.25)
        if idx % 4 == 0:
            pl = min(int(1.4 * SR), n - i0)
            tp = np.arange(pl, dtype=np.float32) / SR
            pad = sum(np.sin(2 * math.pi * cf * tp) for cf in chord) * 0.045 * np.minimum(tp / 0.04, 1.0) * np.exp(-tp * 1.4)
            out[i0 : i0 + pl, 0] += pad
            out[i0 : i0 + pl, 1] += pad
    fade = min(int(0.18 * SR), n // 5)
    out[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)[:, None]
    out[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)[:, None]
    return out


def synth_expelled_sting() -> np.ndarray:
    """Dramatic low brass/sub drop + crimson alarm sting when Khai's shadow turns red!"""
    n = int(2.2 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    f_sub = 98.0 * np.exp(-t * 1.8) + 36.0
    sub = np.sin(2 * math.pi * np.cumsum(f_sub) / SR) * np.minimum(t / 0.015, 1.0) * np.exp(-t * 1.35) * 0.72
    # Two sharp danger alarm pings
    alarm = np.zeros(n, dtype=np.float32)
    for st in (0.04, 0.42):
        i0 = int(st * SR)
        ln = min(int(0.32 * SR), n - i0)
        ta = np.arange(ln, dtype=np.float32) / SR
        alarm[i0 : i0 + ln] += (np.sin(2 * math.pi * 880.0 * ta) + 0.5 * np.sin(2 * math.pi * 932.3 * ta)) * np.exp(-ta * 10.0) * 0.28
    # Sneaker floor screech at 1.05s
    s0 = int(1.05 * SR)
    sl = min(int(0.38 * SR), n - s0)
    ts = np.arange(sl, dtype=np.float32) / SR
    screech = np.sin(2 * math.pi * np.cumsum(2650.0 - 950.0 * (ts / 0.38)) / SR) * np.exp(-ts * 7.5) * 0.24
    alarm[s0 : s0 + sl] += screech
    return (sub + alarm).astype(np.float32)


def synth_breaker_clank_and_dark_suspense(dur_s: float = 3.5) -> np.ndarray:
    """Heavy industrial Gym breaker CLANK -> near-silent echoing footsteps + clock ticks!"""
    n = int(dur_s * SR)
    out = np.zeros((n, 2), dtype=np.float32)
    rng = np.random.default_rng(19)
    # 0.00s: heavy metallic breaker slam + power-down hum
    cl = int(0.35 * SR)
    tc = np.arange(cl, dtype=np.float32) / SR
    clank = (
        rng.standard_normal(cl).astype(np.float32) * np.exp(-tc * 38.0) * 0.55
        + np.sin(2 * math.pi * 165.0 * tc) * np.exp(-tc * 16.0) * 0.65
        + np.sin(2 * math.pi * np.cumsum(380.0 * np.exp(-tc * 8.0)) / SR) * np.exp(-tc * 9.0) * 0.30
    )
    out[:cl, 0] += clank
    out[:cl, 1] += clank
    # 0.65s..3.2s: quiet echoing gym footsteps + crisp clock tick-tocks (huge dynamic contrast!)
    for idx, ft in enumerate((0.85, 1.55, 2.25, 2.90)):
        i0 = int(ft * SR)
        ln = min(int(0.22 * SR), n - i0)
        if ln > 0:
            tf = np.arange(ln, dtype=np.float32) / SR
            step = (np.sin(2 * math.pi * 92.0 * tf) * 0.065 + rng.standard_normal(ln).astype(np.float32) * 0.015) * np.exp(-tf * 26.0)
            pan = -0.35 if idx % 2 == 0 else 0.35
            out[i0 : i0 + ln, 0] += step * (0.7 - pan * 0.3)
            out[i0 : i0 + ln, 1] += step * (0.7 + pan * 0.3)
    for k, tt0 in enumerate((1.0, 2.0, 3.0)):
        i0 = int(tt0 * SR)
        ln = min(int(0.05 * SR), n - i0)
        if ln > 0:
            tt = np.arange(ln, dtype=np.float32) / SR
            f = 1650.0 if k % 2 == 0 else 1280.0
            tick = np.sin(2 * math.pi * f * tt) * np.exp(-tt * 75.0) * 0.048
            out[i0 : i0 + ln, 0] += tick
            out[i0 : i0 + ln, 1] += tick
    return out


def synth_cat_meow(mood: str = "curious") -> np.ndarray:
    """Expressive stylized cat meow ('curious', 'pounce', or 'pathetic' for Khai-in-cat karma!)."""
    dur = 0.48 if mood == "curious" else (0.42 if mood == "pounce" else 0.85)
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    u = t / dur
    if mood == "curious":
        f0 = 560.0 + 360.0 * np.sin(math.pi * u) + 120.0 * u  # rising "Mrrrow?"
    elif mood == "pounce":
        f0 = 720.0 + 280.0 * np.sin(math.pi * (u ** 0.7))  # excited "Myaa!"
    else:
        # Pathetic descending "Meee-oooow..." for arrogant Khai trapped in cat body!
        f0 = 640.0 + 180.0 * np.sin(math.pi * np.minimum(u * 1.4, 1.0)) - 290.0 * (u ** 1.6)
    phase = 2 * math.pi * np.cumsum(f0) / SR
    # Harmonic-rich nasal feline timbre (fundamental + 2nd + 3rd formants)
    raw = (
        0.52 * np.sin(phase)
        + 0.34 * np.sin(2.0 * phase + 0.3)
        + 0.22 * np.sin(3.0 * phase + 0.6)
        + 0.12 * np.sin(4.0 * phase)
    )
    env = np.minimum(t / 0.055, 1.0) * np.exp(-np.maximum(0.0, u - 0.55) * 5.2)
    return (raw * env * 0.55).astype(np.float32)


def synth_spotlight_and_swap_flash(dur_s: float = 5.5) -> np.ndarray:
    """Act 3 Climax Payoff (5.5s, ZERO VO): Spotlight THUNK -> Slow-mo Whoosh -> Meow -> Golden Swap Explosion!"""
    n = int(dur_s * SR)
    out = np.zeros((n, 2), dtype=np.float32)
    rng = np.random.default_rng(77)

    # 0.00s: Heavy stage spotlight THUNK!
    ln0 = int(0.24 * SR)
    t0 = np.arange(ln0, dtype=np.float32) / SR
    thunk = (np.sin(2 * math.pi * 115.0 * t0) * 0.65 + rng.standard_normal(ln0).astype(np.float32) * 0.25 * np.exp(-t0 * 35.0)) * np.exp(-t0 * 14.0)
    out[:ln0, 0] += thunk
    out[:ln0, 1] += thunk

    # 0.55s: Slow-mo air whoosh as Kebab arcs through the spotlight + Bé Mướp leaps!
    w0 = int(0.55 * SR)
    wl = int(1.65 * SR)
    tw = np.arange(wl, dtype=np.float32) / SR
    wu = tw / 1.65
    whoosh_noise = rng.standard_normal(wl).astype(np.float32)
    # Smooth simple moving average lowpass sweep
    k_win = 18
    whoosh = np.convolve(whoosh_noise, np.ones(k_win, dtype=np.float32) / k_win, mode="same") * np.sin(math.pi * wu) ** 1.5 * 0.38
    whoosh += np.sin(2 * math.pi * np.cumsum(180.0 + 420.0 * wu) / SR) * np.sin(math.pi * wu) * 0.18
    out[w0 : w0 + wl, 0] += whoosh * 0.9
    out[w0 : w0 + wl, 1] += whoosh * 1.1

    # 1.25s: Bé Mướp excited pounce MEOW!
    _mix_in(out, synth_cat_meow("pounce"), 1.25, gain=0.95, pan=0.15)

    # 2.35s: SHADOW TOUCH -> MASSIVE GOLDEN SWAP FLASH EXPLOSION + SHIMMERING CHORD!
    e0 = int(2.35 * SR)
    el = n - e0
    te = np.arange(el, dtype=np.float32) / SR
    f_drop = 140.0 * np.exp(-te * 3.5) + 44.0
    boom = np.sin(2 * math.pi * np.cumsum(f_drop) / SR) * np.minimum(te / 0.012, 1.0) * np.exp(-te * 1.6) * 0.85
    # Magical golden swap chord (Dmaj9 shimmer sweeping stereo!)
    chord = [293.66, 440.00, 554.37, 659.25, 880.00, 1108.73]
    shimmer_l = np.zeros(el, dtype=np.float32)
    shimmer_r = np.zeros(el, dtype=np.float32)
    for idx, cf in enumerate(chord):
        mod = 1.0 + 0.012 * np.sin(2 * math.pi * (3.5 + idx * 0.7) * te)
        voice = np.sin(2 * math.pi * cf * mod * te) * np.minimum(te / 0.03, 1.0) * np.exp(-te * (1.2 + idx * 0.12)) * 0.14
        if idx % 2 == 0:
            shimmer_l += voice * 1.15
            shimmer_r += voice * 0.85
        else:
            shimmer_l += voice * 0.85
            shimmer_r += voice * 1.15
    out[e0:, 0] += boom + shimmer_l
    out[e0:, 1] += boom + shimmer_r
    return out


def synth_shade_chime() -> np.ndarray:
    """Cool refreshing sanctuary chime when Minh dives into Baobab shade and his shadow vanishes."""
    n = int(0.85 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    sig = (
        np.sin(2 * math.pi * 587.33 * t) * 0.35
        + np.sin(2 * math.pi * 880.00 * t) * 0.25
        + np.sin(2 * math.pi * 1174.66 * t) * 0.18
    ) * np.minimum(t / 0.015, 1.0) * np.exp(-t * 4.2)
    return sig.astype(np.float32)


def synth_aplus_fanfare() -> np.ndarray:
    """Sparkling 'A+' certificate stamp + bright harmonic ping!"""
    n = int(1.1 * SR)
    out = np.zeros((n, 2), dtype=np.float32)
    for idx, (st, f) in enumerate(((0.0, 523.25), (0.09, 659.25), (0.18, 783.99), (0.28, 1046.50))):
        i0 = int(st * SR)
        ln = n - i0
        t = np.arange(ln, dtype=np.float32) / SR
        bell = (np.sin(2 * math.pi * f * t) + 0.25 * np.sin(2 * math.pi * 2 * f * t)) * np.exp(-t * 4.5) * 0.22
        out[i0:, 0] += bell
        out[i0:, 1] += bell
    return out


def measure_loudness(wav_path: Path) -> dict[str, float]:
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(wav_path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    txt = res.stderr.split("Summary:")[-1]
    out: dict[str, float] = {}
    m_i = re.search(r"I:\s+([-\d.]+)\s+LUFS", txt)
    m_lra = re.search(r"LRA:\s+([-\d.]+)\s+LU", txt)
    m_tp = re.search(r"Peak:\s+([-\d.]+)\s+dBFS", txt)
    if m_i:
        out["I_lufs"] = float(m_i.group(1))
    if m_lra:
        out["LRA_lu"] = float(m_lra.group(1))
    if m_tp:
        out["true_peak_dbfs"] = float(m_tp.group(1))
    return out


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    vo_dir = OUT_DIR / "vo_lines"
    vo_dir.mkdir(parents=True, exist_ok=True)

    import kokoro_onnx

    kokoro = kokoro_onnx.Kokoro(str(KOKORO_ONNX), str(KOKORO_VOICES))

    # ------------------------------------------------------------------
    # 1. Script Lines (Strict Voice Contract: ONLY Minh uses VoiceStudio!)
    #    Separate `tts_text` (clean phonetic English) vs `display_text` (captions)
    # ------------------------------------------------------------------
    script_defs = [
        # ACT 1: Rule + 0:05.5 Crisis
        (
            "minh_01_hook", "minh", "InThisTown_Viral", "hook",
            "In this school, if your shadow touches someone else's, you swap lives for the entire year.",
            "In this school, if your shadow touches someone else's, you swap lives for the entire year.",
        ),
        (
            "hung_02_expel", "hung", "am_michael", "authority",
            "Caught cheating on finals, Marcus. Your expulsion locks in at noon.",
            "Caught cheating on finals, Marcus. Your expulsion locks in at noon.",
        ),
        (
            "minh_03_target", "minh", "InThisTown_Viral", "calm",
            "And five seconds later, the richest bully on campus looked straight at my clean scholarship record.",
            "And five seconds later, the richest bully on campus looked straight at my clean scholarship record.",
        ),
        # -> DROP 1 (2.4s): Crimson alarm + sneaker screech lunge!
        (
            "linh_04_warn", "linh", "af_bella", "shout",
            "Leo! Watch your shadow! Run!",
            "Leo! Watch your shadow! Run!",
        ),
        (
            "khai_05_chase", "khai", "am_fenrir", "taunt",
            "Why run? I just need one little touch before twelve, and my expulsion becomes yours!",
            "Why run? I just need one little touch before twelve, and my expulsion becomes yours!",
        ),
        # ACT 2: Baobab Shade + Kebab Loophole Setup
        (
            "minh_06_baobab", "minh", "InThisTown_Hype", "hype",
            "He was faster than me. So I dove straight under the giant Baobab tree, because in full shade, nobody has a shadow.",
            "He was faster than me. So I dove under the giant Baobab tree—in full shade, nobody has a shadow.",
        ),
        (
            "minh_07_clue", "minh", "InThisTown_Viral", "calm",
            "That bought me thirty seconds. Just enough to remember the exact wording on the front gate.",
            "That bought me thirty seconds. Just enough to remember the exact wording on the front gate.",
        ),
        (
            "chunam_08_kebab", "chu_nam", "bm_george", "warm",
            "One spicy kebab, Leo! Careful, little Milo has been staring at it all morning.",
            "One spicy kebab, Leo! Careful—little Milo has been staring at it all morning.",
        ),
        (
            "minh_09_weapon", "minh", "InThisTown_Hype", "hype",
            "Perfect. Sorry, buddy. You're about to become my secret weapon.",
            "Perfect. Sorry, buddy—you're about to become my secret weapon.",
        ),
        (
            "khai_10_corner", "khai", "am_fenrir", "taunt",
            "Dead end, genius! Two minutes till noon, and nowhere left to hide!",
            "Dead end, genius! Two minutes till noon, and nowhere left to hide!",
        ),
        # ACT 3: Dark Gym Climax + Spotlight Cat Swap
        (
            "minh_11_breaker", "minh", "InThisTown_Hype", "hype",
            "I lured him right into the indoor gym. He thought he trapped me, until I slammed the main breaker.",
            "I lured him into the indoor gym. He thought he trapped me... until I slammed the main breaker.",
        ),
        # -> DROP 2 (3.5s): DARK GYM SUSPENSE (ZERO VO, ZERO CAPTIONS!)
        (
            "minh_12_loophole", "minh", "InThisTown_Punchline", "punch",
            "The rule says any two living shadows. It never once said both of them had to be human.",
            "The rule says any two living shadows. It never once said both had to be human.",
        ),
        # -> DROP 3 (5.5s): SPOTLIGHT + KEBAB TOSS + BE MUOP LEAP SWAP FLASH (ZERO VO, ZERO CAPTIONS!)
        (
            "minh_13_paws", "minh", "InThisTown_Punchline", "punch",
            "Right at eleven fifty-nine, the campus cat caught dinner, and Marcus caught four paws and a tail.",
            "At 11:59, the campus cat caught dinner... and Marcus caught four paws and a tail.",
        ),
        # ACT 4: Karma Epilogue
        (
            "hung_14_aplus", "hung", "am_michael", "warm",
            "Remarkable turnaround, Marcus. Quiet, polite, never cheats. Straight A plus!",
            "Remarkable turnaround, Marcus. Quiet, polite, never cheats. Straight A+!",
        ),
        (
            "minh_15_real_khai", "minh", "InThisTown_Punchline", "calm",
            "As for the real Marcus? He technically avoided expulsion.",
            "As for the real Marcus? He technically avoided expulsion...",
        ),
        # -> DROP 4 (5.2s): VISUAL COMEDY PAYOFF (Marcus-cat begging Chef Sam under Canteen C red umbrella, ZERO VO!)
        (
            "minh_16_ending", "minh", "InThisTown_Punchline", "punch",
            "He just has to spend the whole year begging Chef Sam for kebab scraps.",
            "...he just has to spend the whole year begging Chef Sam for kebab scraps.",
        ),
    ]

    vo_clips: dict[str, np.ndarray] = {}
    total_words = 0
    for cid, role, voice_name, style, tts_text, display_text in script_defs:
        total_words += len(display_text.split())
        wav_path = vo_dir / f"{cid}.wav"
        if role == "minh":
            sig = _synth_voicestudio_strict(tts_text, wav_path, voice=voice_name, seed=42)
            sig = _ffmpeg_fx(sig, "highpass=f=85,acompressor=threshold=-17dB:ratio=2.8:makeup=1.5", vo_dir, cid)
        elif role == "hung":
            sig = _synth_kokoro(
                kokoro, tts_text, voice="am_michael", speed=0.96, tmp_dir=vo_dir, tag=cid,
                af="asetrate=24000*0.95,aresample=48000,atempo=1.04,highpass=f=75,bass=g=2.5",
            )
        elif role == "linh":
            sig = _synth_kokoro(
                kokoro, tts_text, voice="af_bella", speed=1.14, tmp_dir=vo_dir, tag=cid,
                af="asetrate=24000*1.05,aresample=48000,atempo=0.96,highpass=f=110,treble=g=1.5",
            )
        elif role == "khai":
            sig = _synth_kokoro(
                kokoro, tts_text, voice="am_fenrir", speed=1.08, tmp_dir=vo_dir, tag=cid,
                af="asetrate=24000*1.02,aresample=48000,atempo=0.99,highpass=f=85,treble=g=2.5,acompressor=threshold=-18dB:ratio=3.2",
            )
        elif role == "chu_nam":
            sig = _synth_kokoro(
                kokoro, tts_text, voice="bm_george", speed=1.00, tmp_dir=vo_dir, tag=cid,
                af="asetrate=24000*0.96,aresample=48000,atempo=1.03,highpass=f=80,bass=g=2.0",
            )
        else:
            raise ValueError(f"Unknown role: {role}")

        target_rms = 0.24 if style in ("shout", "taunt", "hype") else 0.20
        sig = _norm_peak(sig, target_rms=target_rms)
        vo_clips[cid] = sig
        print(f"  [VO] {cid:18s} ({role:7s} / {voice_name:20s}): {len(sig)/SR:5.2f}s | {display_text[:52]}")

    # ------------------------------------------------------------------
    # 2. Arrange Exact Audio-First Timeline (~90-98s, 4 High-LRA Drops!)
    # ------------------------------------------------------------------
    cues: list[dict] = []
    t = 0.25

    def place_vo(cid: str, role: str, display_text: str, style: str, gap_after: float) -> tuple[float, float]:
        nonlocal t
        s = t
        d = len(vo_clips[cid]) / SR
        e = s + d
        cues.append({
            "id": cid,
            "role": role,
            "text": display_text,
            "style": style,
            "start": round(s, 3),
            "end": round(e, 3),
            "start_frame": int(round(s * FPS)),
            "end_frame": int(round(e * FPS)),
        })
        t = e + gap_after
        return s, e

    # Lookup map
    meta = {x[0]: (x[1], x[3], x[5]) for x in script_defs}

    # ACT 1
    hook_s, hook_e = place_vo("minh_01_hook", "minh", meta["minh_01_hook"][2], "hook", gap_after=0.35)
    expel_s, expel_e = place_vo("hung_02_expel", "hung", meta["hung_02_expel"][2], "authority", gap_after=0.30)
    target_s, target_e = place_vo("minh_03_target", "minh", meta["minh_03_target"][2], "calm", gap_after=0.15)

    # DROP 1 (2.4s): Crimson Alarm & Lunge (ZERO VO!)
    drop1_s = t
    drop1_e = t + 2.40
    t = drop1_e

    warn_s, warn_e = place_vo("linh_04_warn", "linh", meta["linh_04_warn"][2], "shout", gap_after=0.25)
    chase_s, chase_e = place_vo("khai_05_chase", "khai", meta["khai_05_chase"][2], "taunt", gap_after=0.35)

    # ACT 2: Baobab + Canteen Kebab + Lobby A Corner
    baobab_s, baobab_e = place_vo("minh_06_baobab", "minh", meta["minh_06_baobab"][2], "hype", gap_after=0.45)
    shade_chime_t = baobab_s + 2.15
    clue_s, clue_e = place_vo("minh_07_clue", "minh", meta["minh_07_clue"][2], "calm", gap_after=0.45)
    kebab_s, kebab_e = place_vo("chunam_08_kebab", "chu_nam", meta["chunam_08_kebab"][2], "warm", gap_after=0.65)
    cat_curious_t = kebab_e + 0.08
    weapon_s, weapon_e = place_vo("minh_09_weapon", "minh", meta["minh_09_weapon"][2], "hype", gap_after=0.40)
    corner_s, corner_e = place_vo("khai_10_corner", "khai", meta["khai_10_corner"][2], "taunt", gap_after=0.45)

    # ACT 3: Dark Gym Breaker -> DROP 2 (3.5s) -> Loophole Reveal -> DROP 3 (5.5s Spotlight Cat Swap!)
    breaker_s, breaker_e = place_vo("minh_11_breaker", "minh", meta["minh_11_breaker"][2], "hype", gap_after=0.12)
    drop2_s = t
    drop2_e = t + 3.50
    t = drop2_e

    loophole_s, loophole_e = place_vo("minh_12_loophole", "minh", meta["minh_12_loophole"][2], "punch", gap_after=0.18)
    drop3_s = t
    swap_flash_t = drop3_s + 2.35
    drop3_e = t + 5.50
    t = drop3_e

    paws_s, paws_e = place_vo("minh_13_paws", "minh", meta["minh_13_paws"][2], "punch", gap_after=0.70)

    # ACT 4: Karma Epilogue -> DROP 4 (5.2s Visual Comedy) -> Final Punchline
    aplus_s, aplus_e = place_vo("hung_14_aplus", "hung", meta["hung_14_aplus"][2], "warm", gap_after=0.75)
    aplus_fanfare_t = aplus_e - 0.55
    realkhai_s, realkhai_e = place_vo("minh_15_real_khai", "minh", meta["minh_15_real_khai"][2], "calm", gap_after=0.25)

    drop4_s = t
    pathetic_meow_t = drop4_s + 1.55
    drop4_e = t + 5.20
    t = drop4_e

    ending_s, ending_e = place_vo("minh_16_ending", "minh", meta["minh_16_ending"][2], "punch", gap_after=1.10)

    total_dur = round(t, 3)
    total_frames = int(round(total_dur * FPS))
    wps = total_words / total_dur

    print(f"\n=== TIMELINE SUMMARY ===")
    print(f"Duration: {total_dur:.2f}s ({total_frames} frames @ {FPS}fps) | Words: {total_words} ({wps:.2f} wps)")
    print(f"  Act 1 (Gate + Lobby B):  0.00s -> {baobab_s:.2f}s (Crisis @ {expel_s:.2f}s, Drop 1 @ {drop1_s:.2f}-{drop1_e:.2f}s)")
    print(f"  Act 2 (Baobab/Canteen/A): {baobab_s:.2f}s -> {breaker_s:.2f}s")
    print(f"  Act 3 (Dark Gym Climax):  {breaker_s:.2f}s -> {aplus_s:.2f}s (Dark Silence {drop2_s:.2f}-{drop2_e:.2f}s | Swap Payoff {drop3_s:.2f}-{drop3_e:.2f}s)")
    print(f"  Act 4 (Karma Epilogue):   {aplus_s:.2f}s -> {total_dur:.2f}s (Comedy Drop 4 {drop4_s:.2f}-{drop4_e:.2f}s)")

    # ------------------------------------------------------------------
    # 3. Mix Master Stereo Track (48 kHz) with Real Dynamic Contrast
    # ------------------------------------------------------------------
    mix = np.zeros((int(math.ceil(total_dur * SR)) + SR // 2, 2), dtype=np.float32)

    # Music Beds (stopped hard at Drop 1, Drop 2, Drop 3; generous dynamic breathing -> LRA >= 7.0 LU!)
    _mix_in(mix, synth_campus_mystery_bed(expel_s - 0.05), 0.0, gain=0.28)
    _mix_in(mix, synth_chase_pulse(kebab_s - warn_s - 0.15, bpm=132.0), warn_s, gain=0.40)
    _mix_in(mix, synth_campus_mystery_bed(corner_s - kebab_s), kebab_s, gain=0.22)
    _mix_in(mix, synth_chase_pulse(drop2_s - corner_s - 0.05, bpm=136.0), corner_s, gain=0.44)
    _mix_in(mix, synth_karma_pizzicato(total_dur - aplus_s), aplus_s, gain=0.58)

    # SFX & Comedy Beats
    _mix_in(mix, synth_expelled_sting(), drop1_s, gain=1.08, pan=0.0)
    _mix_in(mix, synth_shade_chime(), shade_chime_t, gain=0.72, pan=0.0)
    _mix_in(mix, synth_cat_meow("curious"), cat_curious_t, gain=0.88, pan=0.25)
    _mix_in(mix, synth_breaker_clank_and_dark_suspense(drop2_e - drop2_s), drop2_s, gain=0.92)
    _mix_in(mix, synth_spotlight_and_swap_flash(drop3_e - drop3_s), drop3_s, gain=1.25)
    _mix_in(mix, synth_aplus_fanfare(), aplus_fanfare_t, gain=0.88)
    _mix_in(mix, synth_cat_meow("pathetic"), pathetic_meow_t, gain=0.98, pan=-0.10)
    _mix_in(mix, synth_cat_meow("pathetic"), drop4_s + 3.45, gain=0.86, pan=0.15)

    # Layer subtle CC0 whooshes from existing repo assets on major scene cuts!
    whooshes = [_load_wav_mono(SFX_DIR / f"whoosh_{i}.wav") for i in range(3) if (SFX_DIR / f"whoosh_{i}.wav").exists()]
    if whooshes:
        for idx, wt in enumerate((expel_s - 0.12, baobab_s - 0.12, kebab_s - 0.12, corner_s - 0.12, aplus_s - 0.12)):
            _mix_in(mix, _norm_peak(whooshes[idx % len(whooshes)], 0.18), max(0.0, wt), gain=0.65)

    # Duck music cleanly underneath spoken cues (keep dynamic breathing between calm, intense & comedy!)
    for cue in cues:
        cid = cue["id"]
        i0 = int(cue["start"] * SR)
        i1 = min(len(mix), i0 + len(vo_clips[cid]))
        mix[i0:i1] *= 0.25
        gain = 1.32 if cue["style"] in ("shout", "taunt", "hype") else (0.72 if cue["style"] == "calm" else 1.00)
        _mix_in(mix, vo_clips[cid], cue["start"], gain=gain)

    # Trim & LINEAR Loudness Calibration to -11.5 LUFS + transparent non-auto-gain peak limiter (LRA >= 7.0 LU!)
    mix = mix[: int(round(total_dur * SR))]
    raw_mix = OUT_DIR / "mix_raw.wav"
    master_wav = OUT_DIR / "mix_master.wav"
    _save_wav_stereo(raw_mix, mix)
    pre_stats = measure_loudness(raw_mix)
    gain_db = -11.5 - pre_stats.get("I_lufs", -16.0)
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw_mix),
            "-af", f"volume={gain_db:.2f}dB,alimiter=limit=0.82:level=disabled:attack=2:release=50",
            "-ac", "2", "-ar", str(SR), str(master_wav),
        ],
        check=True,
    )
    raw_mix.unlink(missing_ok=True)

    stats = measure_loudness(master_wav)
    print(f"=== MASTER AUDIO STATS ===")
    print(f"  Integrated Loudness: {stats.get('I_lufs')} LUFS | LRA: {stats.get('LRA_lu')} LU | Peak: {stats.get('true_peak_dbfs')} dBFS")

    # Save frame-locked timeline.json for Blender & Remotion!
    timeline = {
        "episode_id": "school01_shadow_swap",
        "title": "THE SHADOW SWAP",
        "series": "In this school...",
        "fps": FPS,
        "duration_s": total_dur,
        "total_frames": total_frames,
        "word_count": total_words,
        "wps": round(wps, 2),
        "loudness": stats,
        "markers": {
            "hook_start": round(hook_s, 3),
            "hook_end": round(hook_e, 3),
            "expel_start": round(expel_s, 3),
            "target_start": round(target_s, 3),
            "drop1_start": round(drop1_s, 3),
            "drop1_end": round(drop1_e, 3),
            "warn_start": round(warn_s, 3),
            "chase_start": round(chase_s, 3),
            "baobab_start": round(baobab_s, 3),
            "shade_chime": round(shade_chime_t, 3),
            "clue_start": round(clue_s, 3),
            "kebab_start": round(kebab_s, 3),
            "cat_curious": round(cat_curious_t, 3),
            "weapon_start": round(weapon_s, 3),
            "corner_start": round(corner_s, 3),
            "breaker_start": round(breaker_s, 3),
            "drop2_start": round(drop2_s, 3),
            "drop2_end": round(drop2_e, 3),
            "loophole_start": round(loophole_s, 3),
            "drop3_start": round(drop3_s, 3),
            "swap_flash": round(swap_flash_t, 3),
            "drop3_end": round(drop3_e, 3),
            "paws_start": round(paws_s, 3),
            "aplus_start": round(aplus_s, 3),
            "aplus_fanfare": round(aplus_fanfare_t, 3),
            "realkhai_start": round(realkhai_s, 3),
            "drop4_start": round(drop4_s, 3),
            "pathetic_meow": round(pathetic_meow_t, 3),
            "drop4_end": round(drop4_e, 3),
            "ending_start": round(ending_s, 3),
        },
        "silent_caption_windows": [
            [round(drop1_s, 3), round(drop1_e, 3)],
            [round(drop2_s, 3), round(drop2_e, 3)],
            [round(drop3_s, 3), round(drop3_e, 3)],
            [round(drop4_s, 3), round(drop4_e, 3)],
        ],
        "cues": cues,
    }
    (OUT_DIR / "timeline.json").write_text(json.dumps(timeline, indent=2))
    print(f"Saved: {master_wav} & {OUT_DIR / 'timeline.json'}")


if __name__ == "__main__":
    main()
