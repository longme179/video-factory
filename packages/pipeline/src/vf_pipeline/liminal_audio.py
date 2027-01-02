"""
VF Studio V4.1 — Autonomous Liminal, Dreamcore, Analog Horror & TikTok Audio Engine
(`packages/pipeline/src/vf_pipeline/liminal_audio.py`).

100% Free / Local / Zero-Copyright-Risk 48 kHz Stereo Audio Synthesis & Mixing:
  - Procedural / Physical Liminal SFX & Beds:
      * `fluorescent_hum_60hz`   (Backrooms 60/120/240Hz ballast buzz)
      * `sub_dread_drone`        (55Hz subterranean tension pad)
      * `eas_same_alert`         (Authentic FCC SAME FSK header + 853+960Hz dual-tone)
      * `ios_ping`               (Crisp iOS notification ding for POV Rules Horror)
      * `phone_ring_vibrate`     (Smartphone buzz + ringtone pulse)
      * `water_drip_cavern`      (Poolrooms reverberant water drips)
      * `wet_footsteps_pool`     (Ceramic-to-water wading steps)
      * `glitch_scream_burst`    (Bitcrushed analog scream for 9s seamless loops)
      * `dreamcore_pad`          (Slowed 7th-chord nostalgic ambient synth in 5s cathedral reverb)
      * `glass_thud_crack`       (4th-wall palm thud + brittle glass fracture)
  - Offline Multi-Engine Voices (Auto-timed Audio-First!):
      * `vi_lora`      -> `tools/bin/vi-speak` (RoToiChoi_VN 48kHz LoRA)
      * `vi_builtin`   -> VieNeu-TTS built-in speakers
      * `en_kokoro`    -> Offline Kokoro-82M ONNX (`models/kokoro/`)
      * `sam_robot`    -> `espeak-ng` + 8kHz bitcrush (1982 Mandela Catalogue entity voice)
      * `wav_file`     -> Existing WAV asset (e.g. `assets/sfx_library/...`)
  - Acoustic Character Filters (`filter_fx`):
      `clean`, `phone_call`, `radio_vhs`, `hazmat_mask`, `reversed_whisper`, `pitch_down`, `paulstretch_pad`
  - Room Reverb + EBU R128 Loudness Mastering matching genre LUFS targets
    (Dreamcore/Poolrooms: -20 LUFS; Analog/Rules: -12 LUFS; True Peak <= -1.0 dBFS).
"""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np
from scipy.signal import butter, filtfilt

SR = 48000
REPO_ROOT = Path(__file__).resolve().parents[4]
VI_SPEAK = REPO_ROOT / "tools" / "bin" / "vi-speak"
KOKORO_DIR = REPO_ROOT / "models" / "kokoro"
SFX_ROOT = REPO_ROOT / "assets" / "sfx_library"


def _db_to_lin(db: float) -> float:
    return float(10.0 ** (db / 20.0))


def _lowpass(sig: np.ndarray, cutoff: float, order: int = 4) -> np.ndarray:
    nyq = 0.5 * SR
    b, a = butter(order, max(0.001, min(0.98, cutoff / nyq)), btype="low")
    return filtfilt(b, a, sig, axis=0).astype(np.float32)


def _highpass(sig: np.ndarray, cutoff: float, order: int = 3) -> np.ndarray:
    nyq = 0.5 * SR
    b, a = butter(order, max(0.001, min(0.98, cutoff / nyq)), btype="high")
    return filtfilt(b, a, sig, axis=0).astype(np.float32)


def _bandpass(sig: np.ndarray, lo: float, hi: float, order: int = 3) -> np.ndarray:
    nyq = 0.5 * SR
    b, a = butter(order, [max(0.001, lo / nyq), min(0.98, hi / nyq)], btype="band")
    return filtfilt(b, a, sig, axis=0).astype(np.float32)


def _to_stereo(sig: np.ndarray) -> np.ndarray:
    if sig.ndim == 1:
        return np.stack([sig, sig], axis=1).astype(np.float32)
    return sig.astype(np.float32)


def _stereo_reverb(sig: np.ndarray, decay_s: float = 2.4, wet: float = 0.45, lp_hz: float = 4800.0) -> np.ndarray:
    """Multi-tap Schroeder/early+late stereo diffusion reverb (clean, zero metallic ringing)."""
    st = _to_stereo(sig)
    extra = int(max(0.4, decay_s * 1.15) * SR)
    base = np.pad(st, ((0, extra), (0, 0)))
    wet_src = _lowpass(base, lp_hz)
    out = base * (1.0 - 0.35 * wet)
    # Prime-spaced stereo delay taps
    taps_l = [0.037, 0.071, 0.113, 0.179, 0.263, 0.389, 0.547, 0.751, 1.019, 1.373]
    taps_r = [0.043, 0.083, 0.131, 0.197, 0.293, 0.419, 0.593, 0.809, 1.093, 1.451]
    for dl, dr in zip(taps_l, taps_r):
        if dl > decay_s * 1.2:
            break
        g_l = math.exp(-3.0 * dl / max(0.25, decay_s)) * 0.42 * wet
        g_r = math.exp(-3.0 * dr / max(0.25, decay_s)) * 0.42 * wet
        il = int(dl * SR)
        ir = int(dr * SR)
        if il < len(wet_src):
            out[il:, 0] += wet_src[:-il, 0] * g_l
            out[il:, 1] += wet_src[:-il, 0] * (g_l * 0.35)
        if ir < len(wet_src):
            out[ir:, 1] += wet_src[:-ir, 1] * g_r
            out[ir:, 0] += wet_src[:-ir, 1] * (g_r * 0.35)
    return out.astype(np.float32)


def paulstretch(mono: np.ndarray, stretch: float = 8.0, window_s: float = 0.25) -> np.ndarray:
    """Pure NumPy PaulXStretch algorithm — turns any snippet into a lush Dreamcore ambient drone."""
    if mono.ndim == 2:
        mono = mono.mean(axis=1)
    win_size = max(1024, int(window_s * SR))
    if win_size % 2 == 1:
        win_size += 1
    half = win_size // 2
    n_in = len(mono)
    if n_in < win_size:
        mono = np.pad(mono, (0, win_size - n_in))
        n_in = len(mono)
    window = np.power(1.0 - np.power(np.linspace(-1.0, 1.0, win_size, dtype=np.float32), 2.0), 1.25)
    step_in = max(1.0, half / max(1.0, stretch))
    n_out = int(n_in * stretch) + win_size
    out = np.zeros(n_out, dtype=np.float32)
    rng = np.random.default_rng(179)
    pos_in = 0.0
    pos_out = 0
    while int(pos_in) + win_size <= n_in and pos_out + win_size <= n_out:
        seg = mono[int(pos_in) : int(pos_in) + win_size] * window
        spec = np.fft.rfft(seg)
        amp = np.abs(spec)
        rand_phase = np.exp(1j * rng.uniform(0.0, 2.0 * np.pi, len(spec)))
        res = np.fft.irfft(amp * rand_phase, n=win_size).astype(np.float32) * window
        out[pos_out : pos_out + win_size] += res
        pos_in += step_in
        pos_out += half
    peak = float(np.max(np.abs(out))) + 1e-6
    return (out[:pos_out] / peak * 0.72).astype(np.float32)


def synthesize_liminal_sfx(kind: str, duration_s: float = 3.0, seed: int = 42) -> np.ndarray:
    """Generate 48kHz stereo liminal/analog/dreamcore SFX and ambient beds."""
    rng = np.random.default_rng(seed)
    n = max(64, int(round(duration_s * SR)))
    t = np.linspace(0.0, duration_s, n, endpoint=False, dtype=np.float32)

    if kind == "fluorescent_hum_60hz":
        # Authentic Backrooms Level 0 buzzing fluorescent ballast (60/120/180/240Hz + subtle flicker)
        flicker = 1.0 + 0.04 * np.sin(2 * np.pi * 0.7 * t) + 0.02 * np.sin(2 * np.pi * 5.3 * t)
        hum = (
            0.35 * np.sin(2 * np.pi * 60.0 * t)
            + 0.45 * np.sin(2 * np.pi * 120.0 * t + 0.3)
            + 0.16 * np.sin(2 * np.pi * 180.0 * t + 0.7)
            + 0.12 * np.sin(2 * np.pi * 240.0 * t + 1.1)
            + 0.06 * np.sin(2 * np.pi * 360.0 * t)
        ) * flicker
        air = _bandpass(rng.standard_normal(n).astype(np.float32), 180.0, 2200.0) * 0.06
        sig = _lowpass(hum + air, 2600.0) * 0.48
        return _to_stereo(sig)

    if kind == "sub_dread_drone":
        # Deep 55Hz subterranean dread bed with slow dissonant beating (55Hz + 55.6Hz + 82.4Hz)
        env = np.minimum(1.0, t / min(1.5, duration_s * 0.25)) * np.minimum(
            1.0, (duration_s - t) / min(1.5, duration_s * 0.25)
        )
        l_ch = (
            0.55 * np.sin(2 * np.pi * 55.0 * t)
            + 0.25 * np.sin(2 * np.pi * 55.55 * t + 0.4)
            + 0.15 * np.sin(2 * np.pi * 82.41 * t)
            + 0.08 * np.sin(2 * np.pi * 116.54 * t)
        )
        r_ch = (
            0.55 * np.sin(2 * np.pi * 55.0 * t + 0.3)
            + 0.25 * np.sin(2 * np.pi * 54.48 * t + 1.1)
            + 0.15 * np.sin(2 * np.pi * 82.0 * t)
            + 0.08 * np.sin(2 * np.pi * 115.8 * t)
        )
        rumble = _lowpass(rng.standard_normal(n).astype(np.float32), 140.0) * 0.22
        st = np.stack([(l_ch + rumble) * env, (r_ch + rumble) * env], axis=1)
        return _lowpass(st, 320.0) * 0.65

    if kind == "eas_same_alert":
        # Authentic Local 58 style EAS: 3x SAME FSK modem bursts + 853Hz & 960Hz dual attention tone
        dur = max(4.5, duration_s)
        m = int(round(dur * SR))
        out = np.zeros(m, dtype=np.float32)
        # 3 FSK header bursts (each 0.55s with 0.35s gap)
        bit_hz = 520.83
        samples_per_bit = max(8, int(round(SR / bit_hz)))
        for b_idx in range(3):
            s0 = int((0.15 + b_idx * 0.90) * SR)
            b_len = int(0.55 * SR)
            if s0 + b_len >= m:
                break
            n_bits = b_len // samples_per_bit + 1
            bits = rng.integers(0, 2, size=n_bits)
            freqs = np.repeat(np.where(bits == 1, 2083.3, 1562.5), samples_per_bit)[:b_len]
            phase = 2.0 * np.pi * np.cumsum(freqs) / SR
            out[s0 : s0 + b_len] = np.sin(phase).astype(np.float32) * 0.62
        # Dual-tone 853 Hz + 960 Hz attention screech
        att0 = int(2.95 * SR)
        if att0 < m:
            tt = np.linspace(0.0, (m - att0) / SR, m - att0, endpoint=False, dtype=np.float32)
            out[att0:] = (0.42 * np.sin(2 * np.pi * 853.0 * tt) + 0.42 * np.sin(2 * np.pi * 960.0 * tt)).astype(
                np.float32
            )
        return _to_stereo(_bandpass(out, 300.0, 3400.0) * 0.78)

    if kind == "ios_ping":
        # Crisp modern smartphone notification chime (two harmonic glassy tones: B5 -> E6)
        dur = min(1.4, max(0.7, duration_s))
        m = int(round(dur * SR))
        tt = np.linspace(0.0, dur, m, endpoint=False, dtype=np.float32)
        t1 = np.exp(-tt * 7.2) * (1.0 - np.exp(-tt * 420.0))
        s1 = (0.65 * np.sin(2 * np.pi * 987.77 * tt) + 0.25 * np.sin(2 * np.pi * 1975.53 * tt)) * t1
        d2 = int(0.095 * SR)
        s2 = np.zeros_like(s1)
        if d2 < m:
            tt2 = tt[: m - d2]
            e2 = np.exp(-tt2 * 5.8) * (1.0 - np.exp(-tt2 * 420.0))
            s2[d2:] = (0.72 * np.sin(2 * np.pi * 1318.51 * tt2) + 0.22 * np.sin(2 * np.pi * 2637.02 * tt2)) * e2
        return _stereo_reverb((s1 + s2) * 0.78, decay_s=0.65, wet=0.22, lp_hz=6800.0)

    if kind == "phone_ring_vibrate":
        # Low smartphone desk vibration buzz + subtle muted ringtone pulse
        vib_env = (np.sin(2 * np.pi * 1.15 * t) > 0.15).astype(np.float32)
        vib = (0.55 * np.sin(2 * np.pi * 138.0 * t) + 0.35 * np.sin(2 * np.pi * 276.0 * t)) * vib_env
        ring = (
            0.22 * np.sin(2 * np.pi * 880.0 * t) * (np.sin(2 * np.pi * 6.0 * t) > 0).astype(np.float32)
        ) * vib_env
        return _to_stereo(_bandpass(vib + ring, 90.0, 2400.0) * 0.65)

    if kind == "water_drip_cavern":
        # Sparse cavernous Poolrooms water drips (rising pitch-chirp droplets inside 3.4s wet tile hall)
        out = np.zeros(n, dtype=np.float32)
        cursor = 0.25
        while cursor < duration_s - 0.3:
            s0 = int(cursor * SR)
            d_len = int(0.085 * SR)
            if s0 + d_len >= n:
                break
            td = np.linspace(0.0, 0.085, d_len, endpoint=False, dtype=np.float32)
            f0 = float(rng.uniform(760.0, 1380.0))
            freq = f0 * (1.0 + 0.65 * (td / 0.085))
            phase = 2.0 * np.pi * np.cumsum(freq) / SR
            env = np.exp(-td * 42.0) * (1.0 - np.exp(-td * 500.0))
            out[s0 : s0 + d_len] += (np.sin(phase) * env * float(rng.uniform(0.45, 0.95))).astype(np.float32)
            cursor += float(rng.uniform(0.75, 1.95))
        return _stereo_reverb(out, decay_s=3.4, wet=0.68, lp_hz=3600.0)

    if kind == "wet_footsteps_pool":
        # Echoing wet ceramic/shallow-water footsteps every ~0.58s
        out = np.zeros(n, dtype=np.float32)
        step_s = 0.58
        idx = 0
        while idx * step_s < duration_s - 0.25:
            s0 = int((idx * step_s + rng.uniform(-0.02, 0.02)) * SR)
            if s0 < 0:
                s0 = 0
            d_len = int(0.18 * SR)
            if s0 + d_len >= n:
                break
            td = np.linspace(0.0, 0.18, d_len, endpoint=False, dtype=np.float32)
            thud = np.sin(2 * np.pi * (115.0 * np.exp(-td * 22.0) + 48.0) * td) * np.exp(-td * 26.0) * 0.65
            splash = _bandpass(rng.standard_normal(d_len).astype(np.float32), 650.0, 3200.0) * np.exp(-td * 16.0) * 0.55
            out[s0 : s0 + d_len] += (thud + splash).astype(np.float32)
            idx += 1
        return _stereo_reverb(out, decay_s=2.8, wet=0.58, lp_hz=4200.0)

    if kind == "glitch_scream_burst":
        # Analog horror bitcrushed shriek/static burst for tt09 seamless loop bookends
        dur = min(1.5, max(0.35, duration_s))
        m = int(round(dur * SR))
        tt = np.linspace(0.0, dur, m, endpoint=False, dtype=np.float32)
        noise = rng.standard_normal(m).astype(np.float32)
        shriek = (
            np.sign(np.sin(2 * np.pi * (420.0 + 180.0 * np.sin(2 * np.pi * 17.0 * tt)) * tt)) * 0.48
            + np.sign(np.sin(2 * np.pi * 1140.0 * tt)) * 0.25
            + _bandpass(noise, 300.0, 3600.0) * 0.55
        )
        # Hard bitcrush quantization
        crushed = np.round(np.clip(shriek * 2.2, -1.0, 1.0) * 6.0) / 6.0
        env = np.minimum(1.0, tt / 0.02) * np.minimum(1.0, (dur - tt) / 0.03)
        return _to_stereo(_lowpass(crushed * env, 3500.0) * 0.82)

    if kind == "dreamcore_pad":
        # Warm, nostalgic slowed Dreamcore 7th-chord ambient pad (Fmaj7 -> Em7 -> Dm7 -> Cmaj7)
        chords = [
            [174.61, 220.00, 261.63, 329.63],  # Fmaj7
            [164.81, 196.00, 246.94, 293.66],  # Em7
            [146.83, 174.61, 220.00, 261.63],  # Dm7
            [130.81, 164.81, 196.00, 246.94],  # Cmaj7
        ]
        bar_s = max(2.8, duration_s / max(1, min(8, round(duration_s / 3.6))))
        l_acc = np.zeros(n, dtype=np.float32)
        r_acc = np.zeros(n, dtype=np.float32)
        for ci, freqs in enumerate(chords * (int(duration_s / (bar_s * 4)) + 2)):
            s0 = int(ci * bar_s * SR)
            if s0 >= n:
                break
            seg_n = min(n - s0, int((bar_s + 0.6) * SR))
            tt = np.linspace(0.0, seg_n / SR, seg_n, endpoint=False, dtype=np.float32)
            env = np.sin(np.pi * np.clip(tt / max(0.2, seg_n / SR), 0.0, 1.0)) ** 0.85
            # Slight tape wow/detune
            wow = 1.0 + 0.0028 * np.sin(2 * np.pi * 0.42 * tt + ci)
            for f in freqs:
                ph_l = 2 * np.pi * np.cumsum(f * 0.997 * wow) / SR
                ph_r = 2 * np.pi * np.cumsum(f * 1.003 * wow) / SR
                wl = (0.62 * np.sin(ph_l) + 0.24 * np.sin(ph_l * 2.0) + 0.08 * np.sin(ph_l * 3.0)) * env
                wr = (0.62 * np.sin(ph_r + 0.4) + 0.24 * np.sin(ph_r * 2.0) + 0.08 * np.sin(ph_r * 3.0)) * env
                l_acc[s0 : s0 + seg_n] += wl / (len(freqs) * 1.35)
                r_acc[s0 : s0 + seg_n] += wr / (len(freqs) * 1.35)
        st = np.stack([l_acc, r_acc], axis=1)
        st = _lowpass(st, 2100.0)
        return _stereo_reverb(st, decay_s=4.2, wet=0.65, lp_hz=2400.0)[:n] * 0.72

    if kind == "glass_thud_crack":
        # Doctor Nowhere TOE1: heavy palm thud on thick glass + crisp brittle splintering ticks
        dur = min(1.5, max(0.55, duration_s))
        m = int(round(dur * SR))
        tt = np.linspace(0.0, dur, m, endpoint=False, dtype=np.float32)
        thud = np.sin(2 * np.pi * (125.0 * np.exp(-tt * 19.0) + 42.0) * tt) * np.exp(-tt * 16.0) * 0.92
        cracks = np.zeros(m, dtype=np.float32)
        for off in [0.015, 0.055, 0.11, 0.19]:
            i0 = int(off * SR)
            cl = int(0.04 * SR)
            if i0 + cl < m:
                tc = np.linspace(0.0, 0.04, cl, endpoint=False, dtype=np.float32)
                cracks[i0 : i0 + cl] += (
                    _bandpass(rng.standard_normal(cl).astype(np.float32), 1800.0, 5600.0) * np.exp(-tc * 95.0) * 0.65
                )
        return _stereo_reverb((thud + cracks).astype(np.float32), decay_s=0.75, wet=0.25, lp_hz=4500.0)

    # Default fallback: soft vinyl/tape room tone
    pink = _lowpass(rng.standard_normal(n).astype(np.float32), 1800.0) * 0.05
    return _to_stereo(pink)


def apply_voice_filter(wav_in: Path, wav_out: Path, filter_fx: str = "clean") -> Path:
    """Apply character-accurate analog/telephone/hazmat/uncanny EQ & modulation via FFmpeg."""
    wav_out.parent.mkdir(parents=True, exist_ok=True)
    if filter_fx == "clean":
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(wav_in),
             "-ar", str(SR), "-ac", "2", str(wav_out)],
            check=True,
        )
        return wav_out

    if filter_fx == "paulstretch_pad":
        raw = subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(wav_in),
             "-ar", str(SR), "-ac", "1", "-f", "f32le", "-"],
            capture_output=True, check=True,
        ).stdout
        mono = np.frombuffer(raw, dtype=np.float32)
        stretched = _stereo_reverb(paulstretch(mono, stretch=8.0), decay_s=4.5, wet=0.65, lp_hz=2400.0)
        _save_wav(wav_out, stretched)
        return wav_out

    af_map = {
        "phone_call": "highpass=f=360,lowpass=f=2950,compand=attacks=0.01:decays=0.1:points=-80/-80|-30/-16|0/-3,acrusher=bits=12:mode=log:mix=0.12",
        "radio_vhs": "highpass=f=280,lowpass=f=2600,vibrato=f=1.6:d=0.07,acrusher=bits=11:mode=log:mix=0.22,aecho=0.85:0.75:38:0.18",
        "hazmat_mask": "highpass=f=160,lowpass=f=2150,aecho=0.85:0.8:22:0.16",
        "reversed_whisper": "areverse,highpass=f=240,lowpass=f=1350,aecho=0.8:0.82:65|130:0.35|0.22",
        "pitch_down": f"asetrate={int(SR * 0.74)},aresample={SR},lowpass=f=1850,aecho=0.85:0.82:45:0.25",
        "sam_bitcrush": "aresample=9000,aresample=48000,highpass=f=220,lowpass=f=3100,acrusher=bits=8:mode=log:mix=0.45",
    }
    af = af_map.get(filter_fx, "anull")
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(wav_in),
         "-af", af, "-ar", str(SR), "-ac", "2", str(wav_out)],
        check=True,
    )
    return wav_out


def synthesize_voice_line(
    out_wav: Path,
    text: str,
    engine: str = "vi_lora",
    voice: str | None = None,
    speed: float = 1.08,
    filter_fx: str = "clean",
) -> float:
    """Synthesize a single voice line offline and return its exact duration in seconds."""
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    raw_wav = out_wav.with_name(f"{out_wav.stem}_raw.wav")

    if engine == "wav_file" and voice:
        src = Path(voice)
        if not src.is_absolute():
            src = REPO_ROOT / voice
        raw_wav = src
    elif engine == "sam_robot":
        # 1982 SAM / Mandela Catalogue robotic formant voice via espeak-ng + 8-bit bitcrush
        es_voice = voice or "en-us"
        es_speed = str(int(round(135 * speed)))
        subprocess.run(
            ["espeak-ng", "-v", es_voice, "-s", es_speed, "-p", "32", "-w", str(raw_wav), text],
            check=True,
        )
        if filter_fx == "clean":
            filter_fx = "sam_bitcrush"
    elif engine == "en_kokoro":
        from kokoro_onnx import Kokoro
        import soundfile as sf

        model_p = KOKORO_DIR / "kokoro-v1.0.onnx"
        voices_p = KOKORO_DIR / "voices-v1.0.bin"
        kok = Kokoro(str(model_p), str(voices_p))
        samples, srate = kok.create(text, voice=voice or "bm_george", speed=speed, lang="en-us")
        sf.write(str(raw_wav), samples, srate)
    elif engine in ("vi_lora", "vi_builtin"):
        cmd = [str(VI_SPEAK), str(raw_wav), text]
        if engine == "vi_builtin" and voice:
            cmd += ["--mode", "zeroshot", "--voice", voice]
        else:
            cmd += ["--mode", "lora"]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not raw_wav.exists():
            # Clean fallback to espeak-ng vi if GPU/VieNeu is busy or unavailable
            subprocess.run(["espeak-ng", "-v", "vi", "-s", "150", "-w", str(raw_wav), text], check=True)
    else:
        subprocess.run(["espeak-ng", "-v", voice or "en", "-s", "150", "-w", str(raw_wav), text], check=True)

    apply_voice_filter(raw_wav, out_wav, filter_fx=filter_fx)
    if raw_wav != out_wav and raw_wav.name.endswith("_raw.wav") and raw_wav.exists():
        raw_wav.unlink(missing_ok=True)
    return probe_duration_s(out_wav)


def probe_duration_s(path: Path) -> float:
    p = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(p.stdout.strip())


def _load_stereo_48k(path: Path) -> np.ndarray:
    raw = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(path),
         "-ar", str(SR), "-ac", "2", "-f", "f32le", "-"],
        capture_output=True, check=True,
    ).stdout
    if not raw:
        return np.zeros((0, 2), dtype=np.float32)
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()


def _save_wav(path: Path, stereo: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(stereo, -0.999, 0.999) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def _add_into(buf: np.ndarray, sig: np.ndarray, start_s: float, gain_db: float = 0.0) -> None:
    st = _to_stereo(sig)
    i0 = int(round(start_s * SR))
    s0 = 0
    if i0 < 0:
        s0 = -i0
        i0 = 0
    if i0 >= len(buf) or s0 >= len(st):
        return
    n = min(len(buf) - i0, len(st) - s0)
    if n <= 0:
        return
    buf[i0 : i0 + n] += st[s0 : s0 + n] * _db_to_lin(gain_db)


def build_liminal_audio_mix(
    audio_plan: dict[str, Any],
    out_master_wav: Path,
    work_dir: Path,
) -> dict[str, Any]:
    """
    Build a complete mastered 48kHz stereo soundtrack from a declarative `audio_plan` dict.
    Returns resolved cue timestamps (`cues`) + exact total duration (`duration_s`).
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    target_lufs = float(audio_plan.get("target_lufs", -13.0))
    true_peak = float(audio_plan.get("true_peak_dbfs", -1.2))
    room_reverb = str(audio_plan.get("room_reverb", "none"))
    loop_seamless = bool(audio_plan.get("loop_seamless", False))

    # 1. Synthesize & auto-time every dialogue cue (Audio-First!)
    resolved_cues: list[dict[str, Any]] = []
    voice_clips: list[tuple[Path, float, float, str]] = []  # (wav, start_s, gain_db, role)
    cursor_s = float(audio_plan.get("intro_lead_s", 0.35))

    for idx, line in enumerate(audio_plan.get("voice_lines", [])):
        cid = line.get("id") or f"c{idx + 1:02d}"
        wav_p = work_dir / f"vo_{cid}.wav"
        dur = synthesize_voice_line(
            out_wav=wav_p,
            text=str(line.get("tts_text") or line["text"]),
            engine=str(line.get("engine", "vi_lora")),
            voice=line.get("voice"),
            speed=float(line.get("speed", 1.08)),
            filter_fx=str(line.get("filter_fx", "clean")),
        )
        start_s = float(line["start_s"]) if "start_s" in line and line["start_s"] is not None else cursor_s
        end_s = start_s + dur
        cursor_s = end_s + float(line.get("pause_after_s", 0.45))
        resolved_cues.append(
            {
                "id": cid,
                "role": line.get("role", "leo"),
                "speaker": line.get("speaker", "Narrator"),
                "style": line.get("style", "calm"),
                "position": line.get("position"),
                "text": str(line["text"]),
                "start": round(start_s, 3),
                "end": round(end_s, 3),
            }
        )
        voice_clips.append((wav_p, start_s, float(line.get("gain_db", 0.0)), str(line.get("role", "leo"))))

    min_dur = float(audio_plan.get("duration_s", 0.0))
    total_dur = max(min_dur, cursor_s + float(audio_plan.get("outro_tail_s", 0.8)))
    n_samples = int(round(total_dur * SR))

    vo_bus = np.zeros((n_samples, 2), dtype=np.float32)
    bed_bus = np.zeros((n_samples, 2), dtype=np.float32)
    sfx_bus = np.zeros((n_samples, 2), dtype=np.float32)

    for wav_p, st_s, g_db, _ in voice_clips:
        _add_into(vo_bus, _load_stereo_48k(wav_p), st_s, g_db)

    # 2. Ambient beds & music
    for bed in audio_plan.get("beds", []):
        kind = str(bed.get("kind", "fluorescent_hum_60hz"))
        b_start = float(bed.get("start_s", 0.0))
        b_dur = float(bed.get("duration_s", max(0.5, total_dur - b_start)))
        g_db = float(bed.get("gain_db", -14.0))
        if kind == "wav_file" and bed.get("file"):
            p = Path(bed["file"])
            if not p.is_absolute():
                p = REPO_ROOT / p
            sig = _load_stereo_48k(p)
            if len(sig) > 0:
                reps = int(math.ceil(int(b_dur * SR) / len(sig)))
                sig = np.tile(sig, (reps, 1))[: int(b_dur * SR)]
        else:
            sig = synthesize_liminal_sfx(kind, duration_s=b_dur, seed=int(bed.get("seed", 42)))
        _add_into(bed_bus, sig, b_start, g_db)

    # 3. Discrete SFX cues (support relative anchoring after a voice cue id!)
    cue_map = {c["id"]: c for c in resolved_cues}
    for idx, sfx in enumerate(audio_plan.get("sfx", [])):
        if "after_cue" in sfx and sfx["after_cue"] in cue_map:
            t_s = cue_map[sfx["after_cue"]]["end"] + float(sfx.get("offset_s", 0.05))
        elif "at_cue_start" in sfx and sfx["at_cue_start"] in cue_map:
            t_s = cue_map[sfx["at_cue_start"]]["start"] + float(sfx.get("offset_s", 0.0))
        else:
            t_s = float(sfx.get("start_s", 0.0))
        kind = str(sfx.get("kind", "ios_ping"))
        g_db = float(sfx.get("gain_db", -2.0))
        if kind == "wav_file" and sfx.get("file"):
            p = Path(sfx["file"])
            if not p.is_absolute():
                p = (SFX_ROOT / p) if (SFX_ROOT / p).exists() else (REPO_ROOT / p)
            sig = _load_stereo_48k(p)
        else:
            sig = synthesize_liminal_sfx(kind, duration_s=float(sfx.get("duration_s", 1.2)), seed=100 + idx)
        _add_into(sfx_bus, sig, t_s, g_db)

    # 4. Mute / Dead-Silence Windows (Local 58 & Mandela weaponized silence!)
    for win in audio_plan.get("mute_bed_windows", []):
        w0 = max(0, int(round(float(win[0]) * SR)))
        w1 = min(n_samples, int(round(float(win[1]) * SR)))
        if w1 > w0:
            bed_bus[w0:w1] *= 0.02

    # 5. Gentle sidechain ducking on bed when VO is speaking
    if voice_clips:
        hop = int(SR * 0.02)
        nh = max(1, n_samples // hop)
        rms = np.array([np.sqrt(np.mean(vo_bus[i * hop : (i + 1) * hop] ** 2) + 1e-12) for i in range(nh)])
        duck = np.where(rms > 0.012, _db_to_lin(-10.5), 1.0).astype(np.float32)
        # Smooth duck envelope
        for i in range(1, len(duck)):
            duck[i] = 0.72 * duck[i - 1] + 0.28 * duck[i]
        env_full = np.repeat(duck, hop)
        if len(env_full) < n_samples:
            env_full = np.pad(env_full, (0, n_samples - len(env_full)), mode="edge")
        bed_bus *= env_full[:n_samples, None]

    # 6. Optional stage acoustic reverb on VO + SFX
    if room_reverb == "poolrooms_natatorium":
        vo_bus = _stereo_reverb(vo_bus, decay_s=3.2, wet=0.52, lp_hz=4800.0)[:n_samples]
        sfx_bus = _stereo_reverb(sfx_bus, decay_s=3.2, wet=0.45, lp_hz=4800.0)[:n_samples]
    elif room_reverb == "backrooms_corridor":
        vo_bus = _stereo_reverb(vo_bus, decay_s=1.8, wet=0.34, lp_hz=3600.0)[:n_samples]
    elif room_reverb == "vhs_tv_speaker":
        vo_bus = _bandpass(vo_bus, 280.0, 2800.0)

    mix = vo_bus + bed_bus + sfx_bus

    # Optional seamless audio crossfade loop
    if loop_seamless and n_samples > int(0.4 * SR):
        xf = int(0.15 * SR)
        ramp = np.linspace(0.0, 1.0, xf, dtype=np.float32)[:, None]
        mix[:xf] = mix[:xf] * ramp + mix[-xf:] * (1.0 - ramp)

    raw_mix_wav = work_dir / "mix_pre_master.wav"
    _save_wav(raw_mix_wav, mix)

    # 7. EBU R128 2-pass loudness mastering via FFmpeg loudnorm (keeps dynamics natural)
    out_master_wav.parent.mkdir(parents=True, exist_ok=True)
    lra_target = float(audio_plan.get("target_lra", 12.0))
    af = f"loudnorm=I={target_lufs:.1f}:TP={true_peak:.1f}:LRA={lra_target:.1f}"
    if audio_plan.get("vhs_master_lowpass_hz"):
        af = f"lowpass=f={int(audio_plan['vhs_master_lowpass_hz'])}," + af
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw_mix_wav),
         "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out_master_wav)],
        check=True,
    )

    return {
        "master_wav": str(out_master_wav),
        "duration_s": round(total_dur, 3),
        "cues": resolved_cues,
    }
