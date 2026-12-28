#!/usr/bin/env python3
"""
High-Yield CUDA Dataset Builder for @rotoichoi Vietnamese VieNeu-TTS v3 Turbo LoRA:
  - Uses cached UVR-MDX-Net dry vocal stems from all 3 voice refs (+ optional 4th REA ref of same speaker)
  - Transcribes in Vietnamese on RTX 4050 CUDA (`faster-whisper small`, float16, word_timestamps=True)
  - Splits cleanly at word-level pauses & punctuation into 3.2s-10.8s utterances (high yield, zero dropped long sentences!)
  - Outputs `tools/vi_voice_training/dataset/metadata.csv` + `raw_audio/*.wav` + `ref_gold.wav`
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
import soxr

REPO_ROOT = Path("/home/kimhoanglong/video-factory")
sys.path.insert(0, str(REPO_ROOT / "tools" / "rea-video"))

SRC_DIR = REPO_ROOT / "analysis" / "rotoichoi" / "voice_refs"
REA_VOCAL = REPO_ROOT / "analysis" / "rotoichoi" / "rea_out" / "stems" / "vocals.wav"
WORK_DIR = REPO_ROOT / "tools" / "vi_voice_training"
STEM_DIR = WORK_DIR / "stems"
DS_DIR = WORK_DIR / "dataset"
RAW_AUDIO_DIR = DS_DIR / "raw_audio"
SR = 24000


def condition_to_24k_mono(src: Path, dst: Path) -> Path:
    if dst.exists() and dst.stat().st_size > 100_000:
        return dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(src),
            "-af", "highpass=f=75,afftdn=nf=-26,loudnorm=I=-16:TP=-1.5:LRA=11",
            "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le",
            str(dst),
        ],
        check=True,
    )
    return dst


def read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        return np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0


def write_wav(path: Path, sig: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    s = sig.copy()
    fade = min(int(SR * 0.012), len(s) // 8)
    if fade > 0:
        s[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)
        s[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    pcm = (np.clip(s, -0.98, 0.98) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def clean_vi_text(txt: str) -> str:
    txt = re.sub(r"\s+", " ", txt).strip()
    txt = txt.replace("|", ",")
    return txt


def is_hallucination(txt: str) -> bool:
    words = txt.lower().split()
    if len(words) < 4:
        return True
    uniq_ratio = len(set(words)) / max(1, len(words))
    if len(words) >= 8 and uniq_ratio < 0.35:
        return True
    bad = ("subscribe", "đăng ký kênh", "cảm ơn các bạn đã theo dõi", "thank you")
    low = txt.lower()
    return any(b in low for b in bad)


def main() -> None:
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    from faster_whisper import WhisperModel

    # Fresh clean raw_audio dir
    if RAW_AUDIO_DIR.exists():
        shutil.rmtree(RAW_AUDIO_DIR)
    RAW_AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    vocal_wavs = sorted(STEM_DIR.glob("*_vocals24k.wav"))
    if REA_VOCAL.exists():
        rea_24k = condition_to_24k_mono(REA_VOCAL, STEM_DIR / "v4_7708228388753853697_vocals24k.wav")
        if rea_24k not in vocal_wavs:
            vocal_wavs.append(rea_24k)

    print(f"[DATASET] Processing {len(vocal_wavs)} isolated @rotoichoi vocal tracks on CUDA...", flush=True)
    model = WhisperModel("small", device="cuda", compute_type="float16")

    rows: list[str] = []
    utt_idx = 0
    total_dur = 0.0
    best_ref: tuple[float, Path, str] | None = None

    for wpath in vocal_wavs:
        sig = read_wav(wpath)
        sig16 = soxr.resample(sig, SR, 16000).astype(np.float32)
        segs, _ = model.transcribe(
            sig16,
            language="vi",
            beam_size=5,
            word_timestamps=True,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=200, speech_pad_ms=90),
            condition_on_previous_text=True,
        )

        # Flatten all reliable word tokens for clean 3.2s-10.5s sentence/pause splitting!
        words_all: list[tuple[float, float, str, float]] = []
        for seg in segs:
            lp = float(getattr(seg, "avg_logprob", -0.5))
            nsp = float(getattr(seg, "no_speech_prob", 0.0))
            if nsp > 0.65 or lp < -1.15:
                continue
            if seg.words:
                for w in seg.words:
                    wt = w.word.strip()
                    if wt:
                        words_all.append((float(w.start), float(w.end), wt, lp))
            else:
                tx = clean_vi_text(seg.text)
                if tx:
                    words_all.append((float(seg.start), float(seg.end), tx, lp))

        # Group words into crisp 3.2s - 10.5s utterances!
        buf: list[tuple[float, float, str, float]] = []

        def flush() -> None:
            nonlocal utt_idx, total_dur, best_ref, buf
            if not buf:
                return
            st = max(0.0, buf[0][0] - 0.06)
            en = min(len(sig) / SR, buf[-1][1] + 0.10)
            dur = en - st
            txt = clean_vi_text(" ".join(x[2] for x in buf))
            mean_lp = float(np.mean([x[3] for x in buf]))
            chunk = sig[int(st * SR) : int(en * SR)]
            rms = float(np.sqrt(np.mean(chunk * chunk))) if len(chunk) > 0 else 0.0

            if 2.6 <= dur <= 12.5 and rms >= 0.015 and mean_lp >= -0.95 and not is_hallucination(txt):
                fname = f"rotoi_{utt_idx:03d}.wav"
                out_p = RAW_AUDIO_DIR / fname
                write_wav(out_p, chunk)
                rows.append(f"{fname}|{txt}")
                total_dur += dur
                score = -abs(dur - 6.5) * 0.4 + mean_lp * 4.5 + min(rms, 0.14) * 8.0
                if best_ref is None or score > best_ref[0]:
                    best_ref = (score, out_p, txt)
                utt_idx += 1
            buf = []

        for idx, item in enumerate(words_all):
            st, en, wt, lp = item
            if not buf:
                buf.append(item)
                continue
            gap = st - buf[-1][1]
            cur_dur = en - buf[0][0]
            prev_word = buf[-1][2]
            prev_end_punct = prev_word.endswith((".", "!", "?", "…"))
            prev_comma = prev_word.endswith((",", ";", ":"))

            if gap >= 0.55 and (buf[-1][1] - buf[0][0]) >= 2.8:
                flush()
                buf.append(item)
            elif prev_end_punct and (buf[-1][1] - buf[0][0]) >= 4.2:
                flush()
                buf.append(item)
            elif prev_comma and cur_dur >= 7.8:
                flush()
                buf.append(item)
            elif cur_dur >= 9.6 and gap >= 0.10:
                flush()
                buf.append(item)
            elif cur_dur >= 11.2:
                flush()
                buf.append(item)
            else:
                buf.append(item)
        flush()
        print(f"  [OK] {wpath.name} -> cumulative {len(rows)} utterances ({total_dur:.1f}s)", flush=True)

    meta_p = DS_DIR / "metadata.csv"
    meta_p.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"[DATASET READY] {len(rows)} clean Vietnamese utterances | {total_dur:.1f}s ({total_dur/60:.2f} min) -> {meta_p}")
    if best_ref:
        ref_wav = WORK_DIR / "ref_gold.wav"
        ref_txt = WORK_DIR / "ref_gold.txt"
        shutil.copy2(best_ref[1], ref_wav)
        ref_txt.write_text(best_ref[2], encoding="utf-8")
        print(f"[GOLD REF] {ref_wav.name} (from {best_ref[1].name}): {best_ref[2]}")


if __name__ == "__main__":
    main()
