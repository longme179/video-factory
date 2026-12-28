#!/usr/bin/env python3
"""
VF Studio — Cyberpunk: Edgerunners (David Martinez & Lucy) Fast Studio Audio Isolation Pipeline.

Stage 1: UVR-MDX-NET-Inst_HQ_3.onnx (strips BGM to -42 dB, ~10x faster than BandIt on CPU)
Stage 2: RTX 4050 CUDA faster-whisper (word-level timestamps) + F0/SNR analysis -> candidate clips
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
import soxr

REPO_ROOT = Path("/home/kimhoanglong/video-factory")
sys.path.insert(0, str(REPO_ROOT / "tools" / "rea-video"))

from rea_video.stems import (  # noqa: E402
    SR as MDX_SR,
    load_stereo,
    separate as mdx_separate,
)

OUT_SR = 48000
AUDIO_ROOT = REPO_ROOT / "projects" / "edgerunners_short" / "audio"
RAW_DIR = AUDIO_ROOT / "raw"
STEM_DIR = AUDIO_ROOT / "stems_vocals"
CAND_DIR = AUDIO_ROOT / "candidates"


def save_wav_mono(sig: np.ndarray, sr: int, path: Path, normalize: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    x = sig.astype(np.float32).copy()
    fade = min(int(sr * 0.012), max(1, len(x) // 10))
    if len(x) > fade * 2:
        x[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)
        x[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    tmp = path.with_suffix(".tmp.wav") if normalize else path
    pcm = (np.clip(x, -0.98, 0.98) * 32767.0).astype(np.int16)
    with wave.open(str(tmp), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    if normalize:
        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-i", str(tmp),
                "-af", "highpass=f=70,loudnorm=I=-16:TP=-1.0:LRA=11",
                "-ac", "1", "-ar", str(OUT_SR), "-c:a", "pcm_s16le",
                str(path),
            ],
            check=True,
        )
        tmp.unlink(missing_ok=True)


def estimate_f0_hz(sig: np.ndarray, sr: int) -> float:
    s16 = soxr.resample(sig, sr, 16000).astype(np.float32)
    win, hop = 512, 256
    f0s: list[float] = []
    min_lag, max_lag = int(16000 / 380), int(16000 / 75)
    for i in range(0, max(0, len(s16) - win), hop):
        frame = s16[i : i + win]
        if float(np.sqrt(np.mean(frame * frame))) < 0.02:
            continue
        frame = frame - float(np.mean(frame))
        ac = np.correlate(frame, frame, mode="full")[win - 1 :]
        if ac[0] <= 1e-8:
            continue
        ac = ac / ac[0]
        seg = ac[min_lag : min(max_lag, len(ac))]
        if len(seg) == 0:
            continue
        pk = int(np.argmax(seg))
        if seg[pk] >= 0.38:
            f0s.append(16000.0 / float(pk + min_lag))
    return round(float(np.median(f0s)), 1) if f0s else 0.0


def run_mdx_separation() -> dict[str, Path]:
    STEM_DIR.mkdir(parents=True, exist_ok=True)
    stems: dict[str, Path] = {}
    for raw_wav in sorted(RAW_DIR.glob("*.wav")):
        tag = raw_wav.stem
        out_voc = STEM_DIR / f"{tag}_vocals48k.wav"
        if out_voc.exists() and out_voc.stat().st_size > 50_000:
            print(f"  [CACHED] {out_voc.name}", flush=True)
            stems[tag] = out_voc
            continue
        mix = load_stereo(raw_wav)
        if mix is None or mix.shape[1] < MDX_SR:
            continue
        # Cap GGST 8.5m compilation to first 180s (~3 min of pure solo Lucy lines)
        if "ggst_victory" in tag and mix.shape[1] > 180 * MDX_SR:
            mix = mix[:, : 180 * MDX_SR]
        dur = mix.shape[1] / MDX_SR
        print(f"  [MDX] {tag} ({dur:.1f}s)...", flush=True)
        voc, _ = mdx_separate(mix, batch=2)
        voc_mono = np.mean(voc, axis=0).astype(np.float32)
        voc_48k = soxr.resample(voc_mono, MDX_SR, OUT_SR).astype(np.float32)
        save_wav_mono(voc_48k, OUT_SR, out_voc, normalize=False)
        stems[tag] = out_voc
        rms_db = round(float(20 * np.log10(np.sqrt(np.mean(voc_48k * voc_48k)) + 1e-9)), 1)
        print(f"  [OK] {out_voc.name} (rms={rms_db} dB)", flush=True)
    return stems


def read_wav_mono(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as wf:
        sr = wf.getframerate()
        data = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return data, sr


def transcribe_and_slice(stems: dict[str, Path]) -> list[dict]:
    from faster_whisper import WhisperModel

    CAND_DIR.mkdir(parents=True, exist_ok=True)
    print("[WHISPER] Loading faster-whisper...", flush=True)
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    model = None
    for dev, ctype in [("cuda", "float16"), ("cpu", "int8")]:
        try:
            m = WhisperModel("small", device=dev, compute_type=ctype)
            # Smoke-test 0.5s silence to ensure cublas/cuDNN loads cleanly
            list(m.transcribe(np.zeros(8000, dtype=np.float32), language="en")[0])
            model = m
            print(f"[WHISPER] Ready on {dev} ({ctype})", flush=True)
            break
        except Exception as e:
            print(f"[WHISPER] {dev}/{ctype} unavailable ({e}), trying fallback...", flush=True)
    if model is None:
        os.environ.pop("HF_HUB_OFFLINE", None)
        os.environ.pop("TRANSFORMERS_OFFLINE", None)
        model = WhisperModel("small", device="cpu", compute_type="int8")

    all_items: list[dict] = []
    for tag, stem_path in sorted(stems.items()):
        sig, sr = read_wav_mono(stem_path)
        sig16 = soxr.resample(sig, sr, 16000).astype(np.float32)
        segs, _ = model.transcribe(
            sig16,
            language="en",
            beam_size=5,
            word_timestamps=True,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=260, speech_pad_ms=110),
            condition_on_previous_text=False,
        )
        idx = 0
        for seg in segs:
            txt = re.sub(r"\s+", " ", seg.text).strip()
            lp = float(getattr(seg, "avg_logprob", -0.5))
            nsp = float(getattr(seg, "no_speech_prob", 0.0))
            if not txt or len(txt.split()) < 2 or nsp > 0.65 or lp < -1.15:
                continue
            st = max(0.0, float(seg.start) - 0.10)
            en = min(len(sig) / sr, float(seg.end) + 0.14)
            dur = en - st
            if dur < 1.0 or dur > 18.0:
                continue
            chunk = sig[int(st * sr) : int(en * sr)]
            rms = float(np.sqrt(np.mean(chunk * chunk))) if len(chunk) > 0 else 0.0
            if rms < 0.012:
                continue
            f0 = estimate_f0_hz(chunk, sr)
            fname = f"{tag}_{idx:03d}.wav"
            out_wav = CAND_DIR / fname
            save_wav_mono(chunk, sr, out_wav, normalize=True)
            all_items.append(
                {
                    "id": f"{tag}_{idx:03d}",
                    "source": tag,
                    "file": str(out_wav),
                    "start_s": round(st, 2),
                    "end_s": round(en, 2),
                    "duration_s": round(dur, 2),
                    "f0_hz": f0,
                    "rms": round(rms, 4),
                    "logprob": round(lp, 3),
                    "text": txt,
                }
            )
            idx += 1
        print(f"  [TRANSCRIBED] {tag} -> {idx} candidate lines", flush=True)

    cand_json = AUDIO_ROOT / "candidates_index.json"
    cand_json.write_text(json.dumps(all_items, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[DONE] {len(all_items)} total candidate lines -> {cand_json}", flush=True)
    return all_items


if __name__ == "__main__":
    stems = run_mdx_separation()
    transcribe_and_slice(stems)
