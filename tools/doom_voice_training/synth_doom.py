#!/usr/bin/env python3
"""
VF Studio — Production Multi-Style Voice Engine for Doctor Doom (Avengers: Doomsday)
Fine-Tuned GPT-SoVITS v2 with Sub-Bass Cinema Mastering (45 Hz HPF), Whisper WER Gate & Multi-Seed Retry.

Usage:
  tools/bin/doom-speak --emotion commanding --text "Your world was built on borrowed time." --output out.wav
  tools/bin/doom-speak --demo
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
GSV_DIR = REPO_ROOT / "tools" / "GPT-SoVITS"
sys.path.insert(0, str(GSV_DIR))
sys.path.insert(0, str(GSV_DIR / "GPT_SoVITS"))

MODEL_ROOT = REPO_ROOT / "models" / "doom_voices"
PROMPTS_DIR = MODEL_ROOT / "prompts"
DATASET_WAVS = REPO_ROOT / "tools" / "doom_voice_training" / "dataset" / "wavs"

# All prompts strictly inside GPT-SoVITS 3.0s-9.5s sweet spot
PROMPT_DEFS = {
    "commanding": (
        "doom_01.wav",
        "Before this day is done, you shall be faced with an unthinkable decision.",
    ),
    "ominous": (
        "doom_00.wav",
        "Something's coming. Something we may not be able to deter.",
    ),
    "menacing": (
        "doom_08.wav",
        "You call yourselves heroes? Avengers, Fantastic Four, X-Men?",
    ),
    "dark": (
        "doom_06.wav",
        "Scarlet Witch, awaken. Your power will be mine.",
    ),
    "verdict": (
        "doom_09.wav",
        "You shall all kneel before Doom.",
    ),
}
AUX_PROMPTS = ["doom_00.wav", "doom_01.wav", "doom_08.wav"]

G2P_FIXES = [
    (r"\bLatveria\b", "Lat veeria"),
    (r"\bmultiverse\b", "multi verse"),
    (r"\bstolen lives\b", "stolen lyves"),
    (r"\bour lives\b", "our lyves"),
    (r"\btheir lives\b", "their lyves"),
    (r"\byour lives\b", "your lyves"),
]


def normalize_for_g2p(text: str) -> str:
    out = text
    for pat, rep in G2P_FIXES:
        out = re.sub(pat, rep, out, flags=re.IGNORECASE)
    return out


def ensure_portable_prompts() -> None:
    PROMPTS_DIR.mkdir(parents=True, exist_ok=True)
    needed = {v[0] for v in PROMPT_DEFS.values()} | set(AUX_PROMPTS)
    for fname in needed:
        dst = PROMPTS_DIR / fname
        src = DATASET_WAVS / fname
        if not dst.exists() and src.exists():
            shutil.copy2(src, dst)


def _latest_weight(folder: Path, ext: str) -> Path:
    files = sorted(folder.glob(f"*{ext}"), key=lambda p: p.stat().st_mtime)
    if not files:
        raise FileNotFoundError(f"No {ext} weights in {folder}")
    return files[-1]


def _norm_words(txt: str) -> list[str]:
    return [w for w in re.sub(r"[^a-z0-9'\s]", " ", txt.lower()).split() if w]


def compute_wer_whisper(wav_path: Path, target_text: str) -> tuple[float, str]:
    py = REPO_ROOT / "packages" / "pipeline" / ".venv" / "bin" / "python"
    code = (
        "import sys; from faster_whisper import WhisperModel; "
        "m = WhisperModel('tiny.en', device='cpu', compute_type='int8'); "
        "segs, _ = m.transcribe(sys.argv[1], language='en'); "
        "print(' '.join(s.text.strip() for s in segs))"
    )
    res = subprocess.run([str(py), "-c", code, str(wav_path)], capture_output=True, text=True, check=True)
    hyp = res.stdout.strip()
    ref_w = _norm_words(target_text)
    hyp_w = _norm_words(hyp)
    if not ref_w:
        return 0.0, hyp
    return round(1.0 - difflib.SequenceMatcher(None, ref_w, hyp_w).ratio(), 3), hyp


def _save_pcm16(path: Path, sr: int, audio: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if audio.dtype != np.int16:
        peak = float(np.max(np.abs(audio))) + 1e-9
        pcm = (np.clip(audio / max(1.0, peak / 0.95), -0.99, 0.99) * 32767.0).astype(np.int16)
    else:
        pcm = audio
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(int(sr)); wf.writeframes(pcm.tobytes())


class DoomVoiceV2:
    def __init__(self) -> None:
        ensure_portable_prompts()
        gpt_ckpt = _latest_weight(MODEL_ROOT / "GPT_weights_v2", ".ckpt")
        sovits_pth = _latest_weight(MODEL_ROOT / "SoVITS_weights_v2", ".pth")
        print(f"[LOAD DOOM] GPT={gpt_ckpt.name} | SoVITS={sovits_pth.name}", flush=True)
        os.chdir(str(GSV_DIR))
        from TTS_infer_pack.TTS import TTS, TTS_Config

        cfg = TTS_Config({
            "custom": {
                "device": "cuda",
                "is_half": True,
                "version": "v2",
                "t2s_weights_path": str(gpt_ckpt),
                "vits_weights_path": str(sovits_pth),
                "cnhuhbert_base_path": str(GSV_DIR / "GPT_SoVITS" / "pretrained_models" / "chinese-hubert-base"),
                "bert_base_path": str(GSV_DIR / "GPT_SoVITS" / "pretrained_models" / "chinese-roberta-wwm-ext-large"),
            }
        })
        self.tts = TTS(cfg)

    def synthesize(
        self,
        text: str,
        out_wav: Path,
        emotion: str = "commanding",
        speed: float = 0.96,
        max_retries: int = 5,
        wer_threshold: float = 0.08,
        verify_wer: bool = True,
    ) -> dict:
        emo = emotion if emotion in PROMPT_DEFS else "commanding"
        ref_fname, ref_txt = PROMPT_DEFS[emo]
        ref_path = str(PROMPTS_DIR / ref_fname)
        aux_paths = [str(PROMPTS_DIR / f) for f in AUX_PROMPTS if (PROMPTS_DIR / f).exists()]

        best: tuple[float, Path, str, int] | None = None
        tmp_cands: list[Path] = []
        attempts = max_retries if verify_wer else 1

        for attempt in range(attempts):
            seed = 77 + attempt * 191
            cand = out_wav.with_name(f"{out_wav.stem}_try{attempt}.wav")
            tmp_cands.append(cand)
            inputs = {
                "text": normalize_for_g2p(text),
                "text_lang": "en",
                "ref_audio_path": ref_path,
                "aux_ref_audio_paths": aux_paths,
                "prompt_text": ref_txt,
                "prompt_lang": "en",
                "top_k": 8,
                "top_p": 0.85,
                "temperature": 0.62 if attempt == 0 else 0.74,
                "text_split_method": "cut0",
                "batch_size": 1,
                "speed_factor": speed,
                "seed": seed,
                "parallel_infer": False,
                "fragment_interval": 0.30,
                "repetition_penalty": 1.35,
            }
            sr_out = 32000
            chunks = []
            for sr, chunk in self.tts.run(inputs):
                sr_out = sr
                chunks.append(chunk)
            audio = np.concatenate(chunks) if len(chunks) > 1 else chunks[0]
            _save_pcm16(cand, sr_out, audio)
            dur = len(audio) / float(sr_out)

            if verify_wer:
                wer, hyp = compute_wer_whisper(cand, text)
                max_dur = max(11.0, len(text.split()) * 0.80)
                if dur > max_dur:
                    wer = min(2.0, round(wer + 0.85, 3))
                print(f"    [doom:{emo} try {attempt+1}/{attempts}] dur={dur:.2f}s WER={wer:.3f} | {hyp}", flush=True)
            else:
                wer, hyp = 0.0, text

            if best is None or wer < best[0]:
                best = (wer, cand, hyp, seed)
            if wer <= wer_threshold:
                break

        assert best is not None
        best_wer, best_path, best_hyp, best_seed = best
        out_wav.parent.mkdir(parents=True, exist_ok=True)
        # Keep 45 Hz sub-bass chest authority for Doctor Doom!
        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-i", str(best_path),
                "-af", "highpass=f=45,loudnorm=I=-14:TP=-1.5:LRA=9",
                "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le",
                str(out_wav),
            ],
            check=True,
        )
        for p in tmp_cands:
            p.unlink(missing_ok=True)
        return {"character": "doom", "emotion": emo, "output": str(out_wav), "wer": best_wer, "heard": best_hyp, "seed": best_seed}


def run_demo() -> None:
    demo_dir = REPO_ROOT / "projects" / "doom_voice" / "audio" / "cloned_demos"
    demo_dir.mkdir(parents=True, exist_ok=True)
    eng = DoomVoiceV2()
    lines = [
        ("01_commanding", "commanding", "Every empire falls to arrogance. Tonight, I bring order to a broken multiverse."),
        ("02_ominous", "ominous", "You built your neon towers on borrowed time. And now, the debt comes due."),
        ("03_menacing", "menacing", "Run as fast as your chrome allows, boy. Speed cannot save you from destiny."),
        ("04_dark", "dark", "Look upon the sky, and remember who spared your city. Bow before Doom."),
    ]
    report, wavs = [], []
    for tag, emo, text in lines:
        print(f"\n[DEMO DOOM {tag} ({emo})]: {text}", flush=True)
        w = demo_dir / f"doom_clone_{tag}.wav"
        res = eng.synthesize(text, w, emotion=emo, speed=0.96)
        report.append({"tag": tag, "text": text, **res})
        wavs.append(w)

    ci, fp = [], []
    for i, w in enumerate(wavs):
        ci.extend(["-i", str(w)])
        fp.append(f"[{i}:a]apad=pad_dur=0.60[a{i}]")
    filt = ";".join(fp) + ";" + "".join(f"[a{i}]" for i in range(len(wavs))) + f"concat=n={len(wavs)}:v=0:a=1[out]"
    merged = demo_dir / "DEMO_DOOM_MULTI_STYLE_48k.wav"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *ci, "-filter_complex", filt, "-map", "[out]", "-ar", "48000", "-c:a", "pcm_s16le", str(merged)],
        check=True,
    )
    (demo_dir / "demo_qa_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("\n=== DOOM DEMO READY ===", merged, flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="VF Studio — Doctor Doom GPT-SoVITS v2 CLI")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--emotion", default="commanding", choices=list(PROMPT_DEFS.keys()))
    ap.add_argument("--text", default="")
    ap.add_argument("--output", default="")
    ap.add_argument("--speed", type=float, default=0.96)
    ap.add_argument("--no-verify", action="store_true")
    args = ap.parse_args()
    if args.demo:
        run_demo()
    elif args.text and args.output:
        out_abs = Path(args.output).resolve()
        eng = DoomVoiceV2()
        res = eng.synthesize(args.text, out_abs, emotion=args.emotion, speed=args.speed, verify_wer=not args.no_verify)
        print(json.dumps(res, indent=2))
    else:
        ap.error("Provide --demo or --text + --output")


if __name__ == "__main__":
    main()
