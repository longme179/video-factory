"""
Audio-First Multi-Voice Sitcom & Stop-Start Sound Design Engine
for "4TB OF 3AM THOUGHTS" (`cloud01_3am_boba`, 45s @ 24fps).

Cast:
  - Narrator:    VoiceStudio cloned `InThisTown_Viral` (3.5s Hook + 1.5s Seamless Loop-Out)
  - Mochi:       Kokoro `am_puck` (youthful bright +2.2st pitch-lift)
  - Chief Patch: Kokoro `am_fenrir` (deep panicked IT Boss -1.6st + punch compression)
  - Server-Bot:  Kokoro `af_sky` (metallic ring-mod + crisp CRT filter)

Score & Foley:
  - Act 0 (0:00-0:04):  Dreamy pastel Rhodes/kalimba chord groove + boba plop
  - Act 1 (0:04-0:08):  HARD MUSIC MUTE -> realistic boba slurp + sci-fi glitch zap + Mochi line
  - Act 2 (0:08-0:20):  3AM Magenta Alert + Zero-G shimmer + Chief Patch & 404 Bot panic
  - Act 3 (0:20-0:32):  12s PURE ACTION (zero dialogue) -> 136 BPM pastel-arcade parkour synth + countdown ticks + whooshes
  - Act 4 (0:32-0:37.5): Electric arcs + plug strain -> *SCHLUCK-POP!* -> 2.00s TRUE DIGITAL SILENCE (blackout!) -> *CLICK!* + warm OS startup chime
  - Act 5 (0:37.5-0:45): Peaceful pastel groove returns + relief + twist + seamless loop-out ("And that's why...")
"""

from __future__ import annotations

import json
import math
import subprocess
import wave
from pathlib import Path
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[5]
OUT_DIR = REPO_ROOT / "episodes" / "cloud01_3am_boba" / "build"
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


def _trim_silence(sig: np.ndarray, thresh: float = 0.012, pad_ms: float = 25.0) -> np.ndarray:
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


def _synth_voicestudio(text: str, out_wav: Path, voice: str = "InThisTown_Viral") -> np.ndarray | None:
    try:
        res = subprocess.run(
            [str(VOICESTUDIO_BIN), "speak", "--voice", voice, "--seed", "42", "--output", str(out_wav), text],
            capture_output=True,
            text=True,
            timeout=45,
        )
        if res.returncode == 0 and out_wav.exists() and out_wav.stat().st_size > 2000:
            sig = _load_wav_mono(out_wav)
            return _trim_silence(sig)
    except Exception as exc:
        print(f"[warn] VoiceStudio unavailable for '{text[:25]}': {exc}")
    return None


def _synth_kokoro(kokoro, text: str, voice: str, speed: float, tmp_dir: Path, tag: str, af: str = "") -> np.ndarray:
    samples, orig_sr = kokoro.create(text, voice=voice, speed=speed, lang="en-us")
    samples = samples.astype(np.float32)
    # Resample to 48kHz via ffmpeg + optional pitch/robot FX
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


def _norm_peak(sig: np.ndarray, target_rms: float = 0.22) -> np.ndarray:
    rms = float(np.sqrt(np.mean(sig**2) + 1e-12))
    if rms < 1e-6:
        return sig
    g = min(target_rms / rms, 4.0)
    return np.tanh(sig * g * 1.15) * 0.90


def _mix_in(buf: np.ndarray, sig: np.ndarray, start_s: float, gain: float = 1.0, pan: float = 0.0) -> None:
    """Mix mono or stereo signal into stereo buffer at start_s with pan (-1 left .. +1 right)."""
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
# Procedural Cinematic Foley & Music Generators (Zero Copyright, 48kHz)
# ---------------------------------------------------------------------------
def synth_pastel_chords(dur_s: float, seed: int = 1) -> np.ndarray:
    """Dreamy Pixar-Soul pastel Rhodes + kalimba sparkle groove (Fmaj9 -> Em7 -> Dm9 -> Cmaj9)."""
    n = int(dur_s * SR)
    out = np.zeros((n, 2), dtype=np.float32)
    chords = [
        [174.61, 220.00, 261.63, 329.63, 392.00],  # Fmaj9
        [164.81, 196.00, 246.94, 293.66, 392.00],  # Em7
        [146.83, 174.61, 220.00, 261.63, 329.63],  # Dm9
        [130.81, 164.81, 196.00, 246.94, 293.66],  # Cmaj9
    ]
    bar_s = 1.6
    t_all = np.arange(n, dtype=np.float32) / SR
    for bi in range(int(math.ceil(dur_s / bar_s))):
        chord = chords[bi % len(chords)]
        i0 = int(bi * bar_s * SR)
        i1 = min(n, int((bi + 1) * bar_s * SR))
        ln = i1 - i0
        if ln <= 0:
            break
        t = np.arange(ln, dtype=np.float32) / SR
        env = np.minimum(t / 0.04, 1.0) * np.exp(-t * 1.15)
        pad = np.zeros(ln, dtype=np.float32)
        for idx, f in enumerate(chord):
            pad += (np.sin(2 * math.pi * f * t) + 0.25 * np.sin(2 * math.pi * 2 * f * t) * np.exp(-t * 4.0)) * (0.14 if idx < 3 else 0.09)
        out[i0:i1, 0] += pad * env * 0.95
        out[i0:i1, 1] += pad * env * 1.05
        # Cute kalimba sparkle plucks on 8th notes
        for step in range(4):
            f = chord[(step + bi) % len(chord)] * 2.0
            si = i0 + int(step * 0.4 * SR)
            sl = min(int(0.38 * SR), n - si)
            if sl <= 0:
                continue
            ts = np.arange(sl, dtype=np.float32) / SR
            pluck = (np.sin(2 * math.pi * f * ts) + 0.35 * np.sin(2 * math.pi * 3.0 * f * ts) * np.exp(-ts * 18.0)) * np.exp(-ts * 7.5) * 0.14
            pan = -0.35 if step % 2 == 0 else 0.35
            out[si : si + sl, 0] += pluck * (0.7 - pan * 0.3)
            out[si : si + sl, 1] += pluck * (0.7 + pan * 0.3)
    # Soft fade out at ends
    fade = min(int(0.15 * SR), n // 4)
    out[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)[:, None]
    out[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)[:, None]
    return out


def synth_parkour_synthwave(dur_s: float) -> np.ndarray:
    """High-energy 136 BPM pastel-arcade parkour synth groove + accelerating countdown tick-tock!"""
    n = int(dur_s * SR)
    out = np.zeros((n, 2), dtype=np.float32)
    bpm = 136.0
    beat = 60.0 / bpm
    sixteenth = beat / 4.0
    arp_notes = [261.63, 329.63, 392.00, 523.25, 493.88, 392.00, 329.63, 392.00,
                 293.66, 349.23, 440.00, 587.33, 523.25, 440.00, 349.23, 440.00]
    bass_notes = [130.81, 130.81, 146.83, 164.81, 174.61, 174.61, 196.00, 220.00]

    # Kick + snare + crisp hat + bouncy chiptune-pastel arp + bass
    n_beats = int(dur_s / beat) + 1
    for b in range(n_beats):
        t0 = b * beat
        i0 = int(t0 * SR)
        # Punchy kick on every beat
        kl = min(int(0.16 * SR), n - i0)
        if kl > 0:
            tk = np.arange(kl, dtype=np.float32) / SR
            freq = 145.0 * np.exp(-tk * 28.0) + 46.0
            phase = 2 * math.pi * np.cumsum(freq) / SR
            kick = np.sin(phase) * np.exp(-tk * 16.0) * 0.42
            out[i0 : i0 + kl, 0] += kick
            out[i0 : i0 + kl, 1] += kick
        # Snare clap on offbeats (1, 3, 5...)
        if b % 2 == 1:
            sl = min(int(0.14 * SR), n - i0)
            if sl > 0:
                ts = np.arange(sl, dtype=np.float32) / SR
                rng = np.random.default_rng(100 + b)
                noise = rng.standard_normal(sl).astype(np.float32)
                snare = (noise * 0.22 + np.sin(2 * math.pi * 210.0 * ts) * 0.16) * np.exp(-ts * 22.0)
                out[i0 : i0 + sl, 0] += snare
                out[i0 : i0 + sl, 1] += snare
        # Countdown metallic TICK-TOCK on every beat (intensifying in final 4s!)
        tl = min(int(0.06 * SR), n - i0)
        if tl > 0:
            tt = np.arange(tl, dtype=np.float32) / SR
            f_tick = 1580.0 if b % 2 == 0 else 1180.0
            boost = 1.6 if t0 > dur_s - 4.0 else 1.0
            tick = np.sin(2 * math.pi * f_tick * tt) * np.exp(-tt * 65.0) * 0.14 * boost
            out[i0 : i0 + tl, 0] += tick
            out[i0 : i0 + tl, 1] += tick

    # Bouncy 16th-note bright synth arpeggio
    n_16 = int(dur_s / sixteenth)
    for s in range(n_16):
        i0 = int(s * sixteenth * SR)
        al = min(int(sixteenth * 1.15 * SR), n - i0)
        if al <= 0:
            break
        ta = np.arange(al, dtype=np.float32) / SR
        f = arp_notes[s % len(arp_notes)] * (1.0 if s < n_16 // 2 else 1.122)  # key lift halfway for hype!
        wave_a = (np.sin(2 * math.pi * f * ta) + 0.35 * np.tanh(2.5 * np.sin(2 * math.pi * f * ta))) * np.exp(-ta * 14.0) * 0.11
        pan = -0.45 if s % 2 == 0 else 0.45
        out[i0 : i0 + al, 0] += wave_a * (0.75 - pan * 0.3)
        out[i0 : i0 + al, 1] += wave_a * (0.75 + pan * 0.3)
        if s % 4 == 0:
            bf = bass_notes[(s // 4) % len(bass_notes)]
            bl = min(int(beat * 0.9 * SR), n - i0)
            tb = np.arange(bl, dtype=np.float32) / SR
            bass = np.tanh(2.0 * np.sin(2 * math.pi * bf * tb)) * np.exp(-tb * 5.0) * 0.18
            out[i0 : i0 + bl, 0] += bass
            out[i0 : i0 + bl, 1] += bass

    fade = min(int(0.08 * SR), n // 6)
    out[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)[:, None]
    out[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)[:, None]
    return out


def synth_boba_plop() -> np.ndarray:
    """Cute resonant water-drop bubble plop when the 4TB pearl drops into Mochi's cup."""
    n = int(0.18 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    f = 280.0 + 980.0 * (1.0 - np.exp(-t * 28.0))
    sig = np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t * 22.0) * 0.55
    return sig


def synth_boba_slurp() -> np.ndarray:
    """Comedic wet straw SLURP + pop when Mochi sucks up the giant glowing pearl!"""
    n = int(0.62 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(7)
    noise = rng.standard_normal(n).astype(np.float32)
    # Band-sweeping bubbly slurp resonance
    f = 420.0 + 1350.0 * (t / 0.62) ** 1.6 + 180.0 * np.sin(2 * math.pi * 24.0 * t)
    tone = np.sin(2 * math.pi * np.cumsum(f) / SR)
    env = np.minimum(t / 0.08, 1.0) * np.exp(-np.maximum(0, t - 0.42) * 18.0)
    slurp = (tone * 0.35 + noise * 0.18 * np.abs(np.sin(2 * math.pi * 22.0 * t))) * env
    # Final throat/straw POP at 0.50s
    p0 = int(0.48 * SR)
    pl = n - p0
    tp = np.arange(pl, dtype=np.float32) / SR
    slurp[p0:] += np.sin(2 * math.pi * (920.0 - 450.0 * tp) * tp) * np.exp(-tp * 38.0) * 0.55
    return slurp


def synth_glitch_zap() -> np.ndarray:
    """Crisp digital reality-glitch zap + descending error chord."""
    n = int(0.55 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    f = np.where((t * 40).astype(int) % 2 == 0, 1320.0, 620.0) * np.exp(-t * 1.4)
    sig = np.tanh(3.0 * np.sin(2 * math.pi * np.cumsum(f) / SR)) * np.exp(-t * 5.2) * 0.38
    return sig


def synth_alert_bed(dur_s: float) -> np.ndarray:
    """Tasteful pulsing pastel-sci-fi alarm + anti-gravity crystalline shimmer."""
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR
    out = np.zeros((n, 2), dtype=np.float32)
    # Soft rhythmic two-tone sci-fi alert pulse every 0.85s
    pulse = np.maximum(0.0, np.sin(2 * math.pi * (t / 0.85))) ** 3
    klax = (np.sin(2 * math.pi * 440.0 * t) * 0.55 + np.sin(2 * math.pi * 554.37 * t) * 0.45) * pulse * 0.11
    # Zero-G shimmering pad
    shim_l = np.sin(2 * math.pi * 220.0 * t + 1.5 * np.sin(2 * math.pi * 1.2 * t)) * 0.08
    shim_r = np.sin(2 * math.pi * 329.63 * t + 1.5 * np.sin(2 * math.pi * 1.5 * t)) * 0.08
    out[:, 0] = klax + shim_l
    out[:, 1] = klax + shim_r
    fade = min(int(0.2 * SR), n // 4)
    out[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)[:, None]
    out[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)[:, None]
    return out


def synth_electric_strain(dur_s: float) -> np.ndarray:
    """Rising electric arc hum + crackle as Mochi strains to pull the giant red Earth plug!"""
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(42)
    f = 95.0 + 260.0 * (t / dur_s) ** 2.0
    hum = np.tanh(2.5 * np.sin(2 * math.pi * np.cumsum(f) / SR)) * (0.12 + 0.18 * (t / dur_s))
    sparks = (rng.random(n) > 0.992).astype(np.float32) * rng.standard_normal(n).astype(np.float32) * 0.65
    return (hum + sparks).astype(np.float32)


def synth_giant_plug_pop() -> np.ndarray:
    """Massive comedic rubbery SCHLUCK-POP + sudden power-down sweep right before 2s dead silence!"""
    n = int(0.32 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    # Hollow cork/plug POP + quick power-down drop
    f_pop = 190.0 + 420.0 * np.exp(-t * 45.0)
    pop = np.sin(2 * math.pi * np.cumsum(f_pop) / SR) * np.exp(-t * 16.0) * 0.85
    f_down = 620.0 * np.exp(-t * 14.0)
    down = np.sin(2 * math.pi * np.cumsum(f_down) / SR) * np.exp(-t * 10.0) * 0.45
    sig = pop + down
    sig[-int(0.03 * SR) :] *= np.linspace(1.0, 0.0, int(0.03 * SR), dtype=np.float32)
    return sig


def synth_plug_click_and_startup_chime() -> np.ndarray:
    """Crisp mechanical plug CLICK followed 0.18s later by a lush iconic pastel OS startup chime (Cadd9)!"""
    n = int(2.2 * SR)
    out = np.zeros((n, 2), dtype=np.float32)
    # 0.00s: crisp mechanical CLICK
    cl = int(0.045 * SR)
    tc = np.arange(cl, dtype=np.float32) / SR
    click = (np.sin(2 * math.pi * 880.0 * tc) + np.sin(2 * math.pi * 2200.0 * tc) * 0.5) * np.exp(-tc * 95.0) * 0.55
    out[:cl, 0] += click
    out[:cl, 1] += click
    # 0.16s: shimmering lush OS reboot startup chord (C4 - G4 - D5 - E5 - B5)
    notes = [(0.16, 261.63), (0.22, 392.00), (0.28, 587.33), (0.35, 659.25), (0.42, 987.77)]
    for start_t, freq in notes:
        i0 = int(start_t * SR)
        ln = n - i0
        tn = np.arange(ln, dtype=np.float32) / SR
        env = np.minimum(tn / 0.025, 1.0) * np.exp(-tn * 1.85)
        bell = (np.sin(2 * math.pi * freq * tn) + 0.30 * np.sin(2 * math.pi * 2 * freq * tn) * np.exp(-tn * 5.0)) * env * 0.20
        out[i0:, 0] += bell * 0.96
        out[i0:, 1] += bell * 1.04
    return out


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    vo_dir = OUT_DIR / "vo_lines"
    vo_dir.mkdir(parents=True, exist_ok=True)

    import kokoro_onnx

    kokoro = kokoro_onnx.Kokoro(str(KOKORO_ONNX), str(KOKORO_VOICES))

    # ------------------------------------------------------------------
    # 1. Synthesize every sitcom voice line (Audio-First exact durations!)
    # ------------------------------------------------------------------
    script_defs = [
        ("narr_hook", "narrator", "Up at the Cloud Tech Academy running Earth, rule one is simple: never touch the 3 AM server.", "hook"),
        ("mochi_spicy", "mochi", "Uh... why is this boba spicy?", "calm"),
        ("boss_who", "boss", "Who drank four terabytes of humanity's three AM thoughts?!", "shout"),
        ("bot_404", "bot", "Error four oh four! Gravity lost!", "glitch"),
        ("boss_reboot", "boss", "Thirty seconds to planet crash! Reboot it!", "shout"),
        ("mochi_onit", "mochi", "On it!", "hype"),
        ("mochi_pop", "mochi", "Come on... POP!", "shout"),
        ("boss_phew", "boss", "Phew. Nobody on Earth even noticed.", "calm"),
        ("mochi_twist", "mochi", "Cool... wait, is that another one?", "calm"),
        ("narr_loop", "narrator", "And that's why...", "loop"),
    ]

    vo_clips: dict[str, np.ndarray] = {}
    for cid, role, text, style in script_defs:
        wav_path = vo_dir / f"{cid}.wav"
        if role == "narrator":
            sig = _synth_voicestudio(text, wav_path, voice="InThisTown_Viral")
            if sig is None:
                # High-quality fallback if VoiceStudio daemon isn't running
                sig = _synth_kokoro(
                    kokoro,
                    text,
                    voice="am_puck",
                    speed=1.12,
                    tmp_dir=vo_dir,
                    tag=cid,
                    af="asetrate=24000*1.12,aresample=48000,highpass=f=90",
                )
            else:
                sig = _ffmpeg_fx(sig, "highpass=f=85,acompressor=threshold=-18dB:ratio=3", vo_dir, cid)
        elif role == "mochi":
            spd = 1.06 if style == "calm" else 1.15
            sig = _synth_kokoro(
                kokoro,
                text,
                voice="am_puck",
                speed=spd,
                tmp_dir=vo_dir,
                tag=cid,
                af="asetrate=24000*1.14,aresample=48000,atempo=0.92,highpass=f=110",
            )
        elif role == "boss":
            spd = 1.18 if style == "shout" else 0.98
            af = (
                "asetrate=24000*0.91,aresample=48000,atempo=1.08,highpass=f=75,acompressor=threshold=-20dB:ratio=4.5,treble=g=3"
                if style == "shout"
                else "asetrate=24000*0.92,aresample=48000,atempo=1.06,highpass=f=75"
            )
            sig = _synth_kokoro(kokoro, text, voice="am_fenrir", speed=spd, tmp_dir=vo_dir, tag=cid, af=af)
        else:  # Server-Bot metallic CRT robot voice
            raw_b = _synth_kokoro(
                kokoro,
                text,
                voice="af_sky",
                speed=1.14,
                tmp_dir=vo_dir,
                tag=cid,
                af="highpass=f=320,lowpass=f=3800,aecho=0.8:0.7:14:0.45",
            )
            tb = np.arange(len(raw_b), dtype=np.float32) / SR
            sig = raw_b * (0.68 + 0.32 * np.sin(2 * math.pi * 240.0 * tb))

        sig = _norm_peak(sig, target_rms=0.25 if style == "shout" else 0.21)
        vo_clips[cid] = sig
        print(f"  [VO] {cid:14s} ({role:8s}): {len(sig)/SR:4.2f}s | {text}")

    # ------------------------------------------------------------------
    # 2. Arrange exact Audio-First Timeline (~45.0s with 11.5s parkour + 2.0s DEAD SILENCE!)
    # ------------------------------------------------------------------
    cues: list[dict] = []
    t = 0.20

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

    # Act 0: Hook (0.20s -> ~4.8s)
    hook_s, hook_e = place_vo(
        "narr_hook",
        "narrator",
        "Up at the Cloud Tech Academy running Earth, rule one is simple: never touch the 3AM server.",
        "hook",
        gap_after=0.35,
    )
    plop_t = hook_e - 0.35  # 3AM boba pearl drops into cup right on "3AM server"!

    # Act 1: Fatal Boba Slurp (Hard Music Mute!)
    slurp_t = t
    t += 0.72  # room for crisp SLURP + GLITCH ZAP
    zap_t = slurp_t + 0.56
    spicy_s, spicy_e = place_vo("mochi_spicy", "mochi", "Uh... why is this boba spicy?", "calm", gap_after=0.30)

    # Act 2: Zero-G Chaos & Panic
    chaos_start = t
    who_s, who_e = place_vo("boss_who", "boss", "WHO DRANK 4TB OF HUMANITY'S 3AM THOUGHTS?!", "shout", gap_after=0.18)
    bot_s, bot_e = place_vo("bot_404", "bot", "ERROR 404! GRAVITY LOST!", "glitch", gap_after=0.22)
    reb_s, reb_e = place_vo("boss_reboot", "boss", "30 SECONDS TO PLANET CRASH! REBOOT IT!", "shout", gap_after=0.15)
    onit_s, onit_e = place_vo("mochi_onit", "mochi", "On it!", "hype", gap_after=0.20)

    # Act 3: 10.5s PURE ACTION PARKOUR DASH (Zero Dialogue — 136 BPM synth + ticks + whooshes!)
    parkour_start = t
    parkour_dur = 10.50
    t += parkour_dur

    # Act 4: Giant Red Earth Plug Strain -> *POP!* -> 2.00s TRUE DEAD SILENCE BLACKOUT! -> *CLICK + STARTUP CHIME!*
    plug_start = t
    t += 1.45  # electric strain buildup
    pop_vo_s, pop_vo_e = place_vo("mochi_pop", "mochi", "Come on... POP!", "shout", gap_after=0.05)
    pop_sfx_t = pop_vo_e - 0.14
    blackout_start = pop_sfx_t + 0.28
    blackout_dur = 2.00
    blackout_end = blackout_start + blackout_dur
    reboot_chime_t = blackout_end
    t = reboot_chime_t + 1.45

    # Act 5: Peaceful Reboot, Twist & Seamless Loop-Out!
    phew_s, phew_e = place_vo("boss_phew", "boss", "Phew. Nobody on Earth even noticed.", "calm", gap_after=0.30)
    twist_s, twist_e = place_vo("mochi_twist", "mochi", "Cool... wait, is that another one?", "calm", gap_after=0.32)
    loop_plop_t = twist_e + 0.08
    loop_s, loop_e = place_vo("narr_loop", "narrator", "And that's why...", "loop", gap_after=0.12)

    total_dur = round(t, 3)
    total_frames = int(round(total_dur * FPS))
    print(f"\nTotal Audio-First Duration: {total_dur:.2f}s ({total_frames} frames @ {FPS}fps)")
    print(f"  Parkour Action: {parkour_start:.2f}s -> {plug_start:.2f}s ({parkour_dur:.2f}s zero-dialogue)")
    print(f"  BLACKOUT DEAD SILENCE: {blackout_start:.2f}s -> {blackout_end:.2f}s ({blackout_dur:.2f}s)")

    # ------------------------------------------------------------------
    # 3. Mix Master Stereo Track (48 kHz)
    # ------------------------------------------------------------------
    mix = np.zeros((int(math.ceil(total_dur * SR)) + SR // 4, 2), dtype=np.float32)

    # Music beds (with strict Stop-Start cuts!)
    _mix_in(mix, synth_pastel_chords(slurp_t - 0.12), 0.0, gain=0.44)
    _mix_in(mix, synth_alert_bed(parkour_start - chaos_start), chaos_start, gain=0.58)
    _mix_in(mix, synth_parkour_synthwave(parkour_dur), parkour_start, gain=0.72)
    _mix_in(mix, synth_pastel_chords(total_dur - (reboot_chime_t + 1.0)), reboot_chime_t + 1.0, gain=0.40)

    # Foley & CC0 SFX hits
    _mix_in(mix, synth_boba_plop(), plop_t, gain=0.85, pan=0.15)
    _mix_in(mix, synth_boba_slurp(), slurp_t, gain=0.95, pan=0.0)
    _mix_in(mix, synth_glitch_zap(), zap_t, gain=0.90, pan=0.0)

    # Layer real CC0 SFX whooshes & hops from town-story-engine during parkour & chaos!
    whooshes = [_load_wav_mono(SFX_DIR / f"whoosh_{i}.wav") for i in range(3) if (SFX_DIR / f"whoosh_{i}.wav").exists()]
    pops = [_load_wav_mono(SFX_DIR / f"ui_pop_{i}.wav") for i in range(4) if (SFX_DIR / f"ui_pop_{i}.wav").exists()]
    if whooshes:
        _mix_in(mix, _norm_peak(whooshes[0], 0.25), chaos_start, gain=0.85)
        for idx, wt in enumerate(np.linspace(parkour_start + 0.35, plug_start - 0.6, 8)):
            _mix_in(mix, _norm_peak(whooshes[idx % len(whooshes)], 0.24), float(wt), gain=0.72, pan=-0.35 if idx % 2 == 0 else 0.35)
    if pops:
        _mix_in(mix, _norm_peak(pops[0], 0.22), bot_s - 0.08, gain=0.65)
        _mix_in(mix, _norm_peak(pops[1], 0.22), reb_s - 0.06, gain=0.65)

    # Act 4 Climax: Electric strain + giant plug POP + 2.00s TRUE DIGITAL SILENCE + Startup Chime!
    _mix_in(mix, synth_electric_strain(pop_sfx_t - plug_start), plug_start, gain=0.78)
    _mix_in(mix, synth_giant_plug_pop(), pop_sfx_t, gain=1.0)
    _mix_in(mix, synth_plug_click_and_startup_chime(), reboot_chime_t, gain=0.95)
    _mix_in(mix, synth_boba_plop(), loop_plop_t, gain=0.90, pan=0.1)

    # Mix in all VO lines cleanly on top (with mild music ducking underneath!)
    for cue in cues:
        cid = cue["id"]
        i0 = int(cue["start"] * SR)
        i1 = min(len(mix), i0 + len(vo_clips[cid]))
        # Smooth duck of background music during speech
        if cue["start"] < blackout_start or cue["start"] > blackout_end:
            mix[i0:i1] *= 0.42
        _mix_in(mix, vo_clips[cid], cue["start"], gain=1.18 if cue["style"] == "shout" else 1.05)

    # ENFORCE 100% TRUE DIGITAL DEAD SILENCE during the 2.00s Earth Blackout!
    b0 = int(blackout_start * SR)
    b1 = int(blackout_end * SR)
    fade_n = int(0.015 * SR)
    mix[max(0, b0 - fade_n) : b0] *= np.linspace(1.0, 0.0, min(fade_n, b0), dtype=np.float32)[:, None]
    mix[b0:b1] = 0.0

    # Trim to exact total_dur & normalize via ffmpeg loudnorm to -10.5 LUFS (then re-zero blackout!)
    mix = mix[: int(round(total_dur * SR))]
    raw_mix = OUT_DIR / "mix_raw.wav"
    master_wav = OUT_DIR / "mix_master.wav"
    _save_wav_stereo(raw_mix, mix)
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw_mix),
            "-af", "loudnorm=I=-10.8:TP=-1.0:LRA=11",
            "-ac", "2", "-ar", str(SR), str(master_wav),
        ],
        check=True,
    )
    # Re-enforce pure digital zero during blackout after loudnorm (so zero dither hiss!)
    with wave.open(str(master_wav), "rb") as wf:
        final_pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).reshape(-1, 2).copy()
    final_pcm[b0 : min(b1, len(final_pcm))] = 0
    with wave.open(str(master_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(final_pcm.tobytes())
    raw_mix.unlink(missing_ok=True)

    # Save exact frame-locked timeline.json for Blender & Remotion!
    timeline = {
        "episode_id": "cloud01_3am_boba",
        "title": "4TB OF 3AM THOUGHTS",
        "fps": FPS,
        "duration_s": total_dur,
        "total_frames": total_frames,
        "markers": {
            "hook_start": round(hook_s, 3),
            "hook_end": round(hook_e, 3),
            "pearl_plop": round(plop_t, 3),
            "slurp_start": round(slurp_t, 3),
            "glitch_zap": round(zap_t, 3),
            "chaos_start": round(chaos_start, 3),
            "parkour_start": round(parkour_start, 3),
            "plug_start": round(plug_start, 3),
            "plug_pop": round(pop_sfx_t, 3),
            "blackout_start": round(blackout_start, 3),
            "blackout_end": round(blackout_end, 3),
            "reboot_chime": round(reboot_chime_t, 3),
            "twist_start": round(twist_s, 3),
            "loop_plop": round(loop_plop_t, 3),
            "loop_start": round(loop_s, 3),
        },
        "cues": cues,
    }
    (OUT_DIR / "timeline.json").write_text(json.dumps(timeline, indent=2))
    print(f"Saved master audio: {master_wav} & timeline: {OUT_DIR / 'timeline.json'}")


if __name__ == "__main__":
    main()
