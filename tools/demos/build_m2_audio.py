"""
Milestone 2 Audio + Lip-Sync Viseme Generator for the 10s Dialogue Directing & 4-Layer Facial Rig Demo.
  - Leo (Protagonist): Fine-tuned GPT-SoVITS v2 (with fixed heteronym "swap lives" -> /laɪvz/!)
  - Marcus (Rival):    Kokoro `am_fenrir`
Extracts exact frame-by-frame audio lip-sync visemes via `facial_rig.extract_audio_visemes()`!
"""

from __future__ import annotations

import json
import subprocess
import sys
import wave
from pathlib import Path
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "packages" / "pipeline" / "src"))

from vf_pipeline.campus_studio.facial_rig import extract_audio_visemes
from vf_pipeline.voice.itt_engine import synth_itt_line

OUT_DIR = REPO_ROOT / "demo_outputs" / "m2_showcase"
KOKORO_ONNX = REPO_ROOT / "models" / "kokoro" / "kokoro-v1.0.onnx"
KOKORO_VOICES = REPO_ROOT / "models" / "kokoro" / "voices-v1.0.bin"
SR = 48000
FPS = 24


def _load_mono48(path: Path) -> np.ndarray:
    tmp = path.with_suffix(".tmp48.wav")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(path), "-ac", "1", "-ar", str(SR), str(tmp)], check=True)
    with wave.open(str(tmp), "rb") as wf:
        d = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    tmp.unlink(missing_ok=True)
    return d


def _trim(sig: np.ndarray, thresh: float = 0.004, pad_ms: float = 160.0) -> np.ndarray:
    idx = np.where(np.abs(sig) > thresh)[0]
    if len(idx) == 0:
        return sig
    pad = int(SR * pad_ms / 1000.0)
    return sig[max(0, int(idx[0]) - pad) : min(len(sig), int(idx[-1]) + pad)]


def _save_stereo48(path: Path, stereo: np.ndarray) -> None:
    pcm = (np.clip(stereo, -0.98, 0.98) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    vo_dir = OUT_DIR / "vo"
    vo_dir.mkdir(parents=True, exist_ok=True)

    import kokoro_onnx

    kokoro = kokoro_onnx.Kokoro(str(KOKORO_ONNX), str(KOKORO_VOICES))

    # 1. Line 1: Leo (GPT-SoVITS v2 with heteronym fix — directly proves "swap lives" sounds clean!)
    l1_wav = vo_dir / "leo_01.wav"
    l1_txt = "Wait—did you really think you could swap lives with me and walk away?"
    print("[M2 VO] Synthesizing Leo Line 1 via GPT-SoVITS v2...", flush=True)
    info1 = synth_itt_line(l1_txt, l1_wav, style="hype", speed=1.02)
    print("  Line 1 QA:", info1)

    # 2. Line 2: Marcus (Kokoro am_fenrir)
    l2_wav = vo_dir / "marcus_02.wav"
    l2_txt = "Relax, Leo. One step closer, and your whole scholarship is mine."
    print("[M2 VO] Synthesizing Marcus Line 2 via Kokoro am_fenrir...", flush=True)
    s2, sr2 = kokoro.create(l2_txt, voice="am_fenrir", speed=1.05, lang="en-us")
    raw2 = vo_dir / "_marcus_raw.wav"
    with wave.open(str(raw2), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(int(sr2))
        wf.writeframes((np.clip(s2, -0.98, 0.98) * 32767.0).astype(np.int16).tobytes())
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw2),
         "-af", "highpass=f=85,treble=g=2.2,loudnorm=I=-14:TP=-1.5:LRA=9", "-ac", "1", "-ar", str(SR), str(l2_wav)],
        check=True,
    )
    raw2.unlink(missing_ok=True)

    # 3. Line 3: Leo (GPT-SoVITS v2 punchline)
    l3_wav = vo_dir / "leo_03.wav"
    l3_txt = "Wrong. Look down at who's standing behind your shadow."
    print("[M2 VO] Synthesizing Leo Line 3 via GPT-SoVITS v2...", flush=True)
    info3 = synth_itt_line(l3_txt, l3_wav, style="punchline", speed=1.00)
    print("  Line 3 QA:", info3)

    # Arrange crisp Shot/Reverse-Shot dialogue timeline (~11.5s)
    c1 = _trim(_load_mono48(l1_wav))
    c2 = _trim(_load_mono48(l2_wav))
    c3 = _trim(_load_mono48(l3_wav))

    t = 0.45
    cues = []
    visemes_leo: dict[str, str] = {}
    visemes_marcus: dict[str, str] = {}

    def _add(cid, role, style, text, wav_p, sig, gap_after):
        nonlocal t
        s = t
        d = len(sig) / SR
        e = s + d
        cues.append({
            "id": cid, "role": role, "style": style, "text": text,
            "start": round(s, 3), "end": round(e, 3),
            "start_frame": int(round(s * FPS)), "end_frame": int(round(e * FPS)),
        })
        # Extract real per-frame lip-sync visemes locked to exact timeline frames!
        vm = extract_audio_visemes(wav_p, fps=FPS, start_offset_s=s)
        target_map = visemes_leo if role == "minh" else visemes_marcus
        for fi, v in vm.items():
            target_map[str(fi)] = v
        t = e + gap_after
        return s, e

    s1, e1 = _add("leo_01", "minh", "hype", l1_txt, l1_wav, c1, gap_after=0.35)
    s2, e2 = _add("marcus_02", "khai", "taunt", l2_txt, l2_wav, c2, gap_after=0.40)
    s3, e3 = _add("leo_03", "minh", "punch", l3_txt, l3_wav, c3, gap_after=1.65)  # 1.65s silent shock reaction beat!

    total_dur = round(t, 3)
    total_frames = int(round(total_dur * FPS))

    mix = np.zeros((int(round(total_dur * SR)) + SR // 4, 2), dtype=np.float32)
    for sig, st in ((c1, s1), (c2, s2), (c3, s3)):
        i0 = int(round(st * SR))
        n = min(len(sig), len(mix) - i0)
        mix[i0 : i0 + n, 0] += sig[:n] * 0.92
        mix[i0 : i0 + n, 1] += sig[:n] * 0.92

    mix = mix[: int(round(total_dur * SR))]
    raw_mix = OUT_DIR / "_mix_raw.wav"
    master = OUT_DIR / "mix_m2.wav"
    _save_stereo48(raw_mix, mix)
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw_mix),
         "-af", "loudnorm=I=-12.0:TP=-1.0:LRA=10", "-ac", "2", "-ar", str(SR), str(master)],
        check=True,
    )
    raw_mix.unlink(missing_ok=True)

    tl = {
        "episode_id": "m2_dialogue_demo",
        "title": "M2: SHOT/REVERSE-SHOT + 4-LAYER FACE + FILMIC GRADE",
        "fps": FPS,
        "duration_s": total_dur,
        "total_frames": total_frames,
        "markers": {
            "line1_start": round(s1, 3), "line1_end": round(e1, 3),
            "line2_start": round(s2, 3), "line2_end": round(e2, 3),
            "line3_start": round(s3, 3), "line3_end": round(e3, 3),
            "shock_reaction": round(e3 + 0.25, 3),
        },
        "silent_caption_windows": [[round(e3 + 0.15, 3), round(total_dur, 3)]],
        "cues": cues,
        "visemes": {"leo": visemes_leo, "marcus": visemes_marcus},
    }
    (OUT_DIR / "m2_timeline.json").write_text(json.dumps(tl, indent=2), encoding="utf-8")
    print(f"Saved M2 audio ({total_dur:.2f}s / {total_frames}f) & lip-sync visemes -> {OUT_DIR}")


if __name__ == "__main__":
    main()
