from __future__ import annotations

import math
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from rich.console import Console
from scipy.signal import butter, filtfilt, lfilter

from .models import BgmSegment, ResolvedEvent

console = Console()
SR = 44100


def _db_to_lin(db: float) -> float:
    return 10.0 ** (db / 20.0)


def _lowpass(sig: np.ndarray, cutoff: float, order: int = 4) -> np.ndarray:
    nyq = 0.5 * SR
    norm = max(0.001, min(0.99, cutoff / nyq))
    b, a = butter(order, norm, btype="low")
    return filtfilt(b, a, sig).astype(np.float32)


def _bandpass(sig: np.ndarray, lo: float, hi: float, order: int = 3) -> np.ndarray:
    nyq = 0.5 * SR
    b, a = butter(order, [max(0.001, lo / nyq), min(0.99, hi / nyq)], btype="band")
    return filtfilt(b, a, sig).astype(np.float32)


def _pink_noise(n: int, rng: np.random.Generator) -> np.ndarray:
    white = rng.standard_normal(n).astype(np.float32)
    b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
    a = [1.0, -2.494956002, 2.017265875, -0.522189400]
    pink = lfilter(b, a, white).astype(np.float32)
    peak = float(np.max(np.abs(pink))) + 1e-6
    return pink / peak


def _warm_saw_pad(t: np.ndarray, freqs: list[float], cutoff: float = 650.0) -> tuple[np.ndarray, np.ndarray]:
    """Detuned multi-oscillator cinematic string/brass pad (far richer than pure sine waves)."""
    acc_l = np.zeros_like(t, dtype=np.float32)
    acc_r = np.zeros_like(t, dtype=np.float32)
    for f in freqs:
        for det_l, det_r, ph in [(0.996, 1.004, 0.1), (1.000, 0.998, 1.3), (1.005, 0.995, 2.4)]:
            # Band-limited rich saw-like harmonic sum (harmonics 1..5)
            wave_l = (
                0.55 * np.sin(2 * np.pi * f * det_l * t + ph)
                + 0.25 * np.sin(2 * np.pi * f * 2 * det_l * t + ph)
                + 0.12 * np.sin(2 * np.pi * f * 3 * det_l * t + ph)
                + 0.06 * np.sin(2 * np.pi * f * 4 * det_l * t)
            )
            wave_r = (
                0.55 * np.sin(2 * np.pi * f * det_r * t + ph + 0.5)
                + 0.25 * np.sin(2 * np.pi * f * 2 * det_r * t + ph + 0.3)
                + 0.12 * np.sin(2 * np.pi * f * 3 * det_r * t + ph)
                + 0.06 * np.sin(2 * np.pi * f * 4 * det_r * t)
            )
            acc_l += wave_l
            acc_r += wave_r
    norm = max(1.0, len(freqs) * 3.0)
    return _lowpass(acc_l / norm, cutoff), _lowpass(acc_r / norm, cutoff)


def _plucked_note(freq: float, dur_sec: float, rng: np.random.Generator, brightness: float = 0.496) -> np.ndarray:
    """Karplus-Strong physical-modeling acoustic string pluck (guitar / harp / pizzicato timbre)."""
    n = max(64, int(dur_sec * SR))
    period = max(8, int(round(SR / max(30.0, freq))))
    buf = rng.uniform(-1.0, 1.0, period).astype(np.float32)
    # Soften initial pick transient
    buf = np.convolve(buf, [0.25, 0.5, 0.25], mode="same").astype(np.float32)
    out = np.zeros(n, dtype=np.float32)
    out[:period] = buf
    for i in range(period, n):
        out[i] = brightness * (out[i - period] + out[i - period + 1])
    fade = min(int(0.04 * SR), n // 3)
    if fade > 1:
        out[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    return out


def _add_stereo_reverb(sig: np.ndarray, distance: float = 0.35) -> np.ndarray:
    """Lush underwater / cavern multi-tap stereo reverb modulated by distance (0=dry, 1=far)."""
    wet = 0.20 + 0.65 * distance
    taps_l = [(0.053, 0.44), (0.117, 0.35), (0.203, 0.26), (0.337, 0.19), (0.511, 0.12)]
    taps_r = [(0.067, 0.42), (0.131, 0.33), (0.227, 0.24), (0.371, 0.17), (0.547, 0.11)]
    extra = int(0.85 * SR)
    base = np.pad(sig, (0, extra))
    if distance > 0.15:
        cutoff = 4600.0 * (1.0 - 0.70 * distance)
        base = _lowpass(base, cutoff=max(480.0, cutoff))

    out_l = base * (1.0 - 0.32 * distance)
    out_r = base * (1.0 - 0.32 * distance)
    for delay_s, decay in taps_l:
        d = int(delay_s * SR)
        if d < len(base):
            out_l[d:] += base[:-d] * (decay * wet)
    for delay_s, decay in taps_r:
        d = int(delay_s * SR)
        if d < len(base):
            out_r[d:] += base[:-d] * (decay * wet)
    return np.stack([out_l, out_r], axis=1).astype(np.float32)


def synthesize_sfx(sound: str, distance: float = 0.0, duration_sec: float | None = None) -> np.ndarray:
    """Cinema-grade procedural stereo Foley & SFX engine."""
    rng = np.random.default_rng(abs(hash(sound)) % (2**32))

    if sound == "sonar_ping":
        dur = duration_sec or 2.2
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        env = np.exp(-t * 2.9) * (1.0 - np.exp(-t * 240.0))
        freq = 1340.0 - 16.0 * np.exp(-t * 8.0)
        mono = (
            0.70 * np.sin(2 * np.pi * freq * t)
            + 0.22 * np.sin(2 * np.pi * freq * 2.002 * t) * np.exp(-t * 4.5)
            + 0.12 * np.sin(2 * np.pi * 670.0 * t)
        ) * env
        return _add_stereo_reverb(mono.astype(np.float32), distance=max(0.28, distance)) * 0.92

    if sound == "bloop_groan":
        dur = duration_sec or 3.4
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        u = t / dur
        freq = 36.0 + 82.0 * (u**1.42) * np.exp(-((u - 0.72) ** 2) * 3.1)
        phase = 2.0 * np.pi * np.cumsum(freq) / SR
        env = (
            np.maximum(0.0, np.sin(np.pi * np.clip(u * 1.12, 0.0, 1.0))) ** 1.5
            * np.exp(-np.maximum(0.0, u - 0.65) * 4.2)
        )
        body = (
            0.65 * np.sin(phase)
            + 0.30 * np.sin(phase * 2.01 + 0.4)
            + 0.16 * np.sin(phase * 3.03)
            + 0.22 * _bandpass(_pink_noise(len(t), rng), 45.0, 210.0)
        ) * env
        body = _lowpass(body, 290.0 + (1.0 - distance) * 200.0)
        return _add_stereo_reverb(body.astype(np.float32), distance=max(0.4, distance)) * 1.35

    if sound == "volcano_rumble":
        dur = duration_sec or 2.6
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 0.9
        noise = _pink_noise(len(t), rng)
        sub = _lowpass(noise, 130.0) * 1.1 + np.sin(2 * np.pi * 42.0 * t) * 0.4
        boil = _bandpass(noise, 320.0, 1200.0) * (0.5 + 0.5 * np.sin(2 * np.pi * 14.0 * t)) * 0.35
        return _add_stereo_reverb(((sub + boil) * env).astype(np.float32), distance=0.35) * 0.95

    if sound == "warship_sonar":
        dur = duration_sec or 1.9
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        env = np.exp(-t * 3.6) * (1.0 - np.exp(-t * 220.0))
        mono = (np.sin(2 * np.pi * 980.0 * t) * 0.65 + np.sin(2 * np.pi * 1470.0 * t) * 0.35) * env
        return _add_stereo_reverb(mono.astype(np.float32), distance=0.32) * 0.85

    if sound == "switch_slam":
        dur = duration_sec or 0.9
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        # Mechanical latch click + heavy palm thud + electric relay snap
        thud = np.sin(2 * np.pi * (140.0 * np.exp(-t * 14.0) + 45.0) * t) * np.exp(-t * 18.0) * 0.9
        snap = _bandpass(rng.standard_normal(len(t)).astype(np.float32), 1400.0, 4800.0) * np.exp(-t * 48.0) * 0.85
        return _add_stereo_reverb((thud + snap).astype(np.float32), distance=0.12) * 1.1

    if sound == "thruster_roar":
        dur = duration_sec or 4.2
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        env = (1.0 - np.exp(-t * 3.5)) * np.exp(-np.maximum(0.0, t - (dur - 1.1)) * 2.2)
        noise = _pink_noise(len(t), rng)
        jet = _bandpass(noise, 90.0, 950.0) * 0.85
        turbine = np.sin(2 * np.pi * (95.0 + 65.0 * (t / dur)) * t) * 0.35
        bubbles = _bandpass(noise, 1100.0, 3400.0) * (0.5 + 0.5 * np.sin(2 * np.pi * 19.0 * t)) * 0.25
        return _add_stereo_reverb(((jet + turbine + bubbles) * env).astype(np.float32), distance=0.25) * 0.92

    if sound == "printer_zip":
        dur = duration_sec or 1.6
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        # Rhythmic thermal/dot-matrix printout bursts
        gate = ((t % 0.38) < 0.28).astype(np.float32)
        buzz = np.tanh(2.0 * np.sin(2 * np.pi * 420.0 * t) * np.sin(2 * np.pi * 28.0 * t)) * 0.35
        paper = _bandpass(rng.standard_normal(len(t)).astype(np.float32), 1800.0, 5200.0) * 0.28
        return _add_stereo_reverb(((buzz + paper) * gate).astype(np.float32), distance=0.15) * 0.85

    if sound == "mug_clatter":
        dur = duration_sec or 1.1
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        hit1 = (np.sin(2 * np.pi * 1120.0 * t) + 0.6 * np.sin(2 * np.pi * 2480.0 * t)) * np.exp(-t * 22.0)
        t2 = np.maximum(0.0, t - 0.18)
        hit2 = (t >= 0.18) * (np.sin(2 * np.pi * 1350.0 * t2) + 0.5 * np.sin(2 * np.pi * 2900.0 * t2)) * np.exp(-t2 * 28.0) * 0.6
        return _add_stereo_reverb((hit1 + hit2).astype(np.float32), distance=0.18) * 0.85

    if sound == "glass_crack":
        dur = duration_sec or 0.9
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        burst = _bandpass(rng.standard_normal(len(t)).astype(np.float32), 2200.0, 7500.0)
        env = np.exp(-t * 36.0) + 0.55 * (t >= 0.12) * np.exp(-np.maximum(0.0, t - 0.12) * 42.0)
        ping = np.sin(2 * np.pi * 3600.0 * t) * np.exp(-t * 40.0) * 0.45
        return _add_stereo_reverb((burst * env + ping).astype(np.float32), distance=0.15) * 1.0

    if sound == "hull_creak":
        dur = duration_sec or 2.0
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        f_mod = 112.0 + 42.0 * np.sin(2 * np.pi * 1.7 * t) + 14.0 * np.sin(2 * np.pi * 7.3 * t)
        phase = 2.0 * np.pi * np.cumsum(f_mod) / SR
        raw = np.tanh(2.5 * np.sin(phase)) * 0.55 + 0.5 * _bandpass(_pink_noise(len(t), rng), 180.0, 700.0)
        env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.2 * (0.65 + 0.35 * np.sin(2 * np.pi * 10.5 * t))
        mono = _bandpass(raw * env, 85.0, 820.0)
        return _add_stereo_reverb(mono.astype(np.float32), distance=max(0.2, distance)) * 1.05

    if sound == "impact_boom":
        dur = duration_sec or 2.0
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        freq = 98.0 * np.exp(-t * 3.8) + 28.0
        phase = 2.0 * np.pi * np.cumsum(freq) / SR
        sub = np.sin(phase) * np.exp(-t * 2.2)
        crack = _lowpass(rng.standard_normal(len(t)).astype(np.float32), 1800.0) * np.exp(-t * 26.0) * 0.7
        mono = np.tanh((sub * 1.05 + crack) * 1.45)
        return _add_stereo_reverb(mono.astype(np.float32), distance=0.32) * 1.15

    if sound == "ice_crack":
        dur = duration_sec or 2.6
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        noise = _pink_noise(len(t), rng)
        snap = _bandpass(noise, 800.0, 3800.0) * np.exp(-t * 12.0) * 0.9
        rumble = _lowpass(noise, 150.0) * np.exp(-t * 1.4) * 1.0
        sub = np.sin(2 * np.pi * (68.0 * np.exp(-t * 2.0) + 26.0) * t) * np.exp(-t * 1.8) * 0.75
        return _add_stereo_reverb((snap + rumble + sub).astype(np.float32), distance=max(0.35, distance)) * 1.1

    if sound == "alarm_beep":
        dur = duration_sec or 1.6
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        pulse = ((t % 0.40) < 0.15).astype(np.float32)
        pulse = _lowpass(pulse, 50.0)
        tone = np.sin(2 * np.pi * 880.0 * t) * 0.65 + np.sin(2 * np.pi * 1175.0 * t) * 0.28
        mono = _lowpass(tone * pulse, 2400.0) * 0.68
        return _add_stereo_reverb(mono.astype(np.float32), distance=0.22)

    if sound == "pressure_click":
        dur = duration_sec or 0.45
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        click = (np.sin(2 * np.pi * 1950.0 * t) + 0.6 * np.sin(2 * np.pi * 3300.0 * t)) * np.exp(-t * 50.0)
        return _add_stereo_reverb(click.astype(np.float32), distance=0.12) * 0.85

    if sound == "power_down":
        dur = duration_sec or 1.5
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        freq = 540.0 * np.exp(-t * 3.1) + 42.0
        phase = 2.0 * np.pi * np.cumsum(freq) / SR
        whine = np.sin(phase) * np.exp(-t * 1.8) * 0.55
        clunk = np.sin(2 * np.pi * 110.0 * t) * np.exp(-t * 22.0) * 0.95
        return _add_stereo_reverb((whine + clunk).astype(np.float32), distance=0.18)

    if sound == "whoosh_reveal":
        dur = duration_sec or 0.8
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.8
        mono = _bandpass(_pink_noise(len(t), rng), 220.0, 1600.0) * env * 0.72
        return np.stack([mono, mono], axis=1).astype(np.float32)

    if sound == "static_burst":
        dur = duration_sec or 0.65
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.2
        mono = _bandpass(rng.standard_normal(len(t)).astype(np.float32), 600.0, 4400.0) * env * 0.45
        return np.stack([mono, mono], axis=1).astype(np.float32)

    dur = duration_sec or 1.2
    t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
    mono = np.sin(2 * np.pi * (80.0 + 160.0 * (t / dur) ** 2) * t) * (t / dur) ** 1.5 * 0.5
    return _add_stereo_reverb(mono.astype(np.float32), distance=0.28)


def synthesize_bgm_mood(mood: str, dur_sec: float, n_samples: int | None = None) -> np.ndarray:
    """Rich multi-instrument cinematic BGM synthesizer (Karplus-Strong plucks, chorused strings, percussion, ocean bed)."""
    n = n_samples if n_samples is not None else max(1, int(round(dur_sec * SR)))
    t = np.linspace(0, n / float(SR), n, endpoint=False, dtype=np.float32)
    rng = np.random.default_rng(abs(hash(mood)) % (2**32))

    if mood == "silence":
        return np.zeros((n, 2), dtype=np.float32)

    if mood == "abyss-drone":
        # Deep cinematic orchestral cello/sub-bass drone + dark ocean current roar + slow sub pulse
        pad_l, pad_r = _warm_saw_pad(t, [41.2, 61.74, 82.41, 123.47], cutoff=340.0)
        swell = 0.72 + 0.28 * np.sin(2 * np.pi * 0.14 * t)
        ocean = _lowpass(_pink_noise(n, rng), 260.0) * 0.34
        pulse_t = t % 2.0
        sub_hit = np.sin(2 * np.pi * 41.2 * t) * np.exp(-pulse_t * 3.5) * 0.38
        return np.stack([pad_l * swell + ocean + sub_hit, pad_r * swell + ocean + sub_hit], axis=1).astype(np.float32) * 0.95

    if mood == "curious-pulse":
        # Kurzgesagt / DreadLore documentary mood: Karplus-Strong acoustic arpeggio + warm string chord progression (Dm -> Bb -> F -> A)
        chords = [
            [73.42, 146.83, 174.61, 220.0],   # Dm
            [58.27, 116.54, 174.61, 233.08],  # Bb
            [87.31, 130.81, 174.61, 261.63],  # F
            [55.00, 110.00, 164.81, 220.0],   # Am
        ]
        arp_seq = [293.66, 349.23, 440.0, 349.23, 293.66, 220.0, 261.63, 329.63]
        pad_l, pad_r = _warm_saw_pad(t, chords[0], cutoff=540.0)
        pluck_l = np.zeros(n, dtype=np.float32)
        pluck_r = np.zeros(n, dtype=np.float32)
        step_sec = 0.32
        step_n = int(step_sec * SR)
        for i in range(0, n, step_n):
            note_f = arp_seq[(i // step_n) % len(arp_seq)]
            note = _plucked_note(note_f, 0.95, rng, brightness=0.495)
            end = min(n, i + len(note))
            pan = 0.35 + 0.3 * ((i // step_n) % 2)
            pluck_l[i:end] += note[: end - i] * (1.0 - pan) * 0.55
            pluck_r[i:end] += note[: end - i] * pan * 0.55
        # Soft ticking bass pulse on quarter notes
        beat_t = t % 0.64
        bass = np.sin(2 * np.pi * 73.42 * t) * np.exp(-beat_t * 5.0) * 0.32
        return np.stack([pad_l * 0.65 + pluck_l + bass, pad_r * 0.65 + pluck_r + bass], axis=1).astype(np.float32) * 0.95

    if mood == "cold-war-tension":
        # Ominous plucked low bass + eerie tritone string swell + rhythmic sonar clock
        pad_l, pad_r = _warm_saw_pad(t, [55.0, 82.41, 116.54, 155.56], cutoff=420.0)
        pluck = np.zeros(n, dtype=np.float32)
        notes = [110.0, 110.0, 130.81, 116.54]
        step_n = int(0.85 * SR)
        for i in range(0, n, step_n):
            note = _plucked_note(notes[(i // step_n) % len(notes)], 0.9, rng, brightness=0.492)
            end = min(n, i + len(note))
            pluck[i:end] += note[: end - i] * 0.45
        tick_t = t % 0.85
        tick = np.sin(2 * np.pi * 1720.0 * tick_t) * np.exp(-tick_t * 60.0) * 0.14
        return np.stack([pad_l * 0.72 + pluck + tick, pad_r * 0.72 + pluck + tick * 0.8], axis=1).astype(np.float32) * 0.95

    if mood == "dread-heartbeat":
        # Heavy cinematic double-thump heartbeat + dissonant dark strings
        period = 0.84
        lt = t % period
        beat1 = np.sin(2 * np.pi * (58.0 * np.exp(-lt * 8.0) + 32.0) * lt) * np.exp(-lt * 10.0)
        lt2 = np.maximum(0.0, lt - 0.23)
        beat2 = (lt >= 0.23) * np.sin(2 * np.pi * (48.0 * np.exp(-lt2 * 9.0) + 28.0) * lt2) * np.exp(-lt2 * 12.0) * 0.76
        heart = (beat1 + beat2) * 0.92
        pad_l, pad_r = _warm_saw_pad(t, [36.71, 73.42, 155.56, 164.81], cutoff=380.0)
        return np.stack([heart + pad_l * 0.58, heart + pad_r * 0.58], axis=1).astype(np.float32) * 0.98

    if mood == "climax-alarm":
        # Urgent cinematic action drums (132 BPM driving pulse + low brass swell + sub rumble)
        beat_t = t % 0.454
        taiko = np.tanh(1.9 * np.sin(2 * np.pi * (75.0 * np.exp(-beat_t * 9.0) + 38.0) * beat_t)) * np.exp(-beat_t * 7.5) * 0.78
        snare_t = (t + 0.227) % 0.454
        metallic = _bandpass(_pink_noise(n, rng), 900.0, 2800.0) * np.exp(-snare_t * 28.0) * 0.30
        pad_l, pad_r = _warm_saw_pad(t, [49.0, 73.42, 98.0, 146.83], cutoff=480.0)
        return np.stack([taiko + metallic + pad_l * 0.6, taiko + metallic * 0.9 + pad_r * 0.6], axis=1).astype(np.float32) * 1.0

    if mood == "false-relief":
        # Bright, warm morning acoustic chords (Cmaj7) + gentle shimmering ocean breeze
        pad_l, pad_r = _warm_saw_pad(t, [130.81, 196.0, 246.94, 329.63], cutoff=950.0)
        pluck_l = np.zeros(n, dtype=np.float32)
        pluck_r = np.zeros(n, dtype=np.float32)
        notes = [261.63, 329.63, 392.0, 493.88, 392.0, 329.63]
        step_n = int(0.42 * SR)
        for i in range(0, n, step_n):
            note = _plucked_note(notes[(i // step_n) % len(notes)], 1.2, rng, brightness=0.497)
            end = min(n, i + len(note))
            pluck_l[i:end] += note[: end - i] * 0.42
            pluck_r[i:end] += note[: end - i] * 0.38
        waves = _bandpass(_pink_noise(n, rng), 140.0, 900.0) * (0.14 + 0.10 * np.sin(2 * np.pi * 0.18 * t))
        return np.stack([pad_l * 0.55 + pluck_l + waves, pad_r * 0.55 + pluck_r + waves], axis=1).astype(np.float32) * 0.95

    # dissonant-outro: warm chord decaying into haunting minor-2nd tension & cold metallic chime
    u = t / max(0.1, n / float(SR))
    pad_l, pad_r = _warm_saw_pad(t, [41.2, 82.41, 116.54, 123.47], cutoff=360.0)
    chime = np.sin(2 * np.pi * 987.77 * t) * np.exp(-t * 0.9) * 0.16
    ocean = _lowpass(_pink_noise(n, rng), 210.0) * 0.25 * (1.0 - 0.5 * u)
    return np.stack([pad_l * 0.7 + chime + ocean, pad_r * 0.7 + chime * 0.85 + ocean], axis=1).astype(np.float32) * 0.95


def build_master_audio(
    voice_wav: Path,
    duration_sec: float,
    bgm_resolved: list[tuple[BgmSegment, float, float]],
    sfx_events: list[ResolvedEvent],
    assets_audio_dir: Path,
    build_dir: Path,
) -> tuple[Path, Path]:
    """Synthesize BGM & SFX stems, mix 4-stem with audible cinematic balance + sidechain ducking, master to -13 LUFS."""
    total_samples = int(math.ceil(duration_sec * SR))
    bgm_buf = np.zeros((total_samples, 2), dtype=np.float32)
    sfx_buf = np.zeros((total_samples, 2), dtype=np.float32)

    for seg, start_s, end_s in bgm_resolved:
        s_idx = max(0, int(start_s * SR))
        e_idx = min(total_samples, int(end_s * SR))
        if e_idx <= s_idx:
            continue
        seg_dur = (e_idx - s_idx) / float(SR)
        custom_bgm = assets_audio_dir / "bgm" / f"{seg.mood}.wav"
        if custom_bgm.exists():
            raw, _sr = sf.read(str(custom_bgm), dtype="float32")
            if raw.ndim == 1:
                raw = np.stack([raw, raw], axis=1)
            reps = math.ceil((e_idx - s_idx) / max(1, len(raw)))
            clip = np.tile(raw, (reps, 1))[: e_idx - s_idx]
        else:
            clip = synthesize_bgm_mood(seg.mood, seg_dur, n_samples=e_idx - s_idx)

        fi = min(int(seg.fadeInSec * SR), len(clip) // 2)
        fo = min(int(seg.fadeOutSec * SR), len(clip) // 2)
        if fi > 1:
            clip[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
        if fo > 1:
            clip[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]

        n_write = min(e_idx - s_idx, len(clip))
        bgm_buf[s_idx : s_idx + n_write] += clip[:n_write] * _db_to_lin(seg.gainDb)

    for ev in sfx_events:
        s_idx = max(0, int(ev.timeSec * SR))
        if s_idx >= total_samples:
            continue
        custom_sfx = assets_audio_dir / "sfx" / f"{ev.sound}.wav"
        if custom_sfx.exists():
            clip, _sr = sf.read(str(custom_sfx), dtype="float32")
            if clip.ndim == 1:
                clip = np.stack([clip, clip], axis=1)
        else:
            clip = synthesize_sfx(ev.sound, distance=ev.distance, duration_sec=ev.durationSec)

        end_idx = min(total_samples, s_idx + len(clip))
        clip_len = end_idx - s_idx
        if clip_len > 0:
            sfx_buf[s_idx:end_idx] += clip[:clip_len] * _db_to_lin(ev.gainDb)

    bgm_wav = build_dir / "bgm_stem.wav"
    sfx_wav = build_dir / "sfx_stem.wav"
    sf.write(str(bgm_wav), np.clip(bgm_buf, -0.98, 0.98), SR, subtype="PCM_16")
    sf.write(str(sfx_wav), np.clip(sfx_buf, -0.98, 0.98), SR, subtype="PCM_16")

    master_wav = build_dir / "master_audio.wav"
    master_mp3 = build_dir / "master_audio.mp3"

    # Cinematic balance: warm VO + gentle musical ducking (ratio 2.4 so score stays clearly audible!) + punchy SFX
    filter_complex = (
        "[0:a]aformat=channel_layouts=stereo,highpass=f=75,equalizer=f=175:t=q:w=1.2:g=2.2,"
        "equalizer=f=3600:t=q:w=1.4:g=2.4,acompressor=threshold=-16dB:ratio=2.4:attack=15:release=140,"
        "volume=0.92,asplit=2[vo_main][vo_sc];"
        "[1:a]volume=1.55[bgm_boost];"
        "[bgm_boost][vo_sc]sidechaincompress=threshold=0.055:ratio=2.3:attack=50:release=380:makeup=1[bgm_ducked];"
        "[2:a]volume=1.25[sfx_punch];"
        "[vo_main][bgm_ducked][sfx_punch]amix=inputs=3:duration=first:dropout_transition=0:normalize=0,"
        "loudnorm=I=-13.0:TP=-1.0:LRA=7.0[out]"
    )

    console.print("[cyan]Mastering 4-stem cinematic audio via FFmpeg (rich score + punchy Foley + -13 LUFS)...[/cyan]")
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(voice_wav),
            "-i",
            str(bgm_wav),
            "-i",
            str(sfx_wav),
            "-filter_complex",
            filter_complex,
            "-map",
            "[out]",
            "-ar",
            str(SR),
            "-ac",
            "2",
            str(master_wav),
        ],
        check=True,
    )

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(master_wav),
            "-c:a",
            "libmp3lame",
            "-b:a",
            "192k",
            str(master_mp3),
        ],
        check=True,
    )
    console.print(f"[green]Master audio ready:[/green] {master_wav.name} & {master_mp3.name}")
    return master_wav, master_mp3
