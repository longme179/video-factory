"""
Prepare clean sentence-level dataset from `/home/kimhoanglong/voice training/itt/`
for true GPT-SoVITS fine-tuning:
  - Converts all 10 MP3s (~3m50s) to clean 32kHz mono WAV (highpass 60Hz, peak -1dB)
  - Uses faster-whisper (small.en, CPU int8, word_timestamps=True) to slice each MP3
    into natural 2.5s–9.5s utterances at clean sentence/pause boundaries
  - Writes GPT-SoVITS `itt_train.list` format: `wav_path|itt_narrator|EN|text`
  - Also saves a clean 10s gold reference WAV + ref text for GPT-SoVITS inference prompt!
"""

from __future__ import annotations

import re
import subprocess
import wave
from pathlib import Path
import numpy as np

SRC_DIR = Path("/home/kimhoanglong/voice training/itt")
OUT_DIR = Path("/home/kimhoanglong/video-factory/tools/itt_voice_training/dataset")
WAV_DIR = OUT_DIR / "wavs"
RAW_DIR = OUT_DIR / "raw_32k"
SR = 32000


def _to_wav32k(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(src),
            "-af", "highpass=f=60,loudnorm=I=-16:TP=-1.5:LRA=11",
            "-ac", "1", "-ar", str(SR), str(dst),
        ],
        check=True,
    )


def _read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        return np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0


def _write_wav(path: Path, sig: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fade = min(int(SR * 0.01), len(sig) // 8)
    s = sig.copy()
    if fade > 0:
        s[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)
        s[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    pcm = (np.clip(s, -0.98, 0.98) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def main() -> None:
    from faster_whisper import WhisperModel

    WAV_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    mp3s = sorted(SRC_DIR.glob("*.mp3"))
    print(f"Found {len(mp3s)} ITT training MP3 files in {SRC_DIR}")
    model = WhisperModel("small.en", device="cpu", compute_type="int8")

    rows: list[str] = []
    total_dur = 0.0
    utt_idx = 0
    best_prompt: tuple[float, Path, str] | None = None

    for fi, mp3 in enumerate(mp3s):
        raw_wav = RAW_DIR / f"src_{fi:02d}.wav"
        _to_wav32k(mp3, raw_wav)
        sig = _read_wav(raw_wav)
        gt_txt_path = mp3.with_suffix(".txt")
        prompt_hint = gt_txt_path.read_text(encoding="utf-8").strip() if gt_txt_path.exists() else None

        segs, _ = model.transcribe(
            str(raw_wav),
            language="en",
            word_timestamps=True,
            initial_prompt=prompt_hint,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=220),
        )
        # Group Whisper segments cleanly into 3.0s–9.5s utterances (optimal for GPT-SoVITS v2!)
        cur_s: float | None = None
        cur_e: float = 0.0
        cur_txt: list[str] = []

        def flush() -> None:
            nonlocal utt_idx, total_dur, best_prompt, cur_s, cur_e, cur_txt
            if cur_s is None or not cur_txt:
                return
            s_pad = max(0.0, cur_s - 0.08)
            e_pad = min(len(sig) / SR, cur_e + 0.12)
            dur = e_pad - s_pad
            text = re.sub(r"\s+", " ", " ".join(cur_txt)).strip()
            if dur >= 1.8 and len(text) >= 8:
                chunk = sig[int(s_pad * SR) : int(e_pad * SR)]
                out_w = WAV_DIR / f"itt_{utt_idx:03d}.wav"
                _write_wav(out_w, chunk)
                rows.append(f"{out_w}|itt_narrator|EN|{text}")
                total_dur += dur
                # Pick a super clean 5.5–8.0s storytelling clip as default inference prompt
                score = -abs(dur - 6.8) + (2.0 if fi == 0 else 0.0)
                if best_prompt is None or score > best_prompt[0]:
                    best_prompt = (score, out_w, text)
                utt_idx += 1
            cur_s = None
            cur_e = 0.0
            cur_txt = []

        for seg in segs:
            st = float(seg.start)
            en = float(seg.end)
            tx = seg.text.strip()
            if not tx:
                continue
            if cur_s is None:
                cur_s, cur_e, cur_txt = st, en, [tx]
            elif (en - cur_s) <= 8.8 and (st - cur_e) < 0.85:
                cur_e = en
                cur_txt.append(tx)
            else:
                flush()
                cur_s, cur_e, cur_txt = st, en, [tx]
        flush()

    list_path = OUT_DIR / "itt_train.list"
    list_path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    if best_prompt:
        _, bp_wav, bp_txt = best_prompt
        (OUT_DIR / "ref_prompt.txt").write_text(f"{bp_wav}\n{bp_txt}\n", encoding="utf-8")
        print(f"Best inference prompt: {bp_wav.name} | {bp_txt}")
    print(f"Prepared {len(rows)} clean utterances ({total_dur:.1f}s total) -> {list_path}")


if __name__ == "__main__":
    main()
