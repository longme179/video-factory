"""
Production ITT Voice Inference Engine (`GPT-SoVITS v2` Fine-Tuned on all 10 ITT clips)
with Automatic Whisper WER Quality Gate & Multi-Seed Auto-Retry!

Usage:
  # Generate the Milestone 1 A/B Voice Verification Demo:
  tools/GPT-SoVITS/.venv/bin/python tools/itt_voice_training/synth_itt_v2.py --demo

  # Synthesize any line cleanly from CLI (callable from packages/pipeline!):
  tools/GPT-SoVITS/.venv/bin/python tools/itt_voice_training/synth_itt_v2.py \
      --text "In this school, nobody ever breaks rule number one." \
      --style viral --output /tmp/out.wav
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

WEIGHTS_ROOT = REPO_ROOT / "models" / "itt_gptsovits"
PROMPTS_DIR = WEIGHTS_ROOT / "prompts"
DATASET_WAVS = REPO_ROOT / "tools" / "itt_voice_training" / "dataset" / "wavs"
GPT_CKPT = WEIGHTS_ROOT / "GPT_weights_v2" / "itt_v2-e18.ckpt"
SOVITS_PTH = WEIGHTS_ROOT / "SoVITS_weights_v2" / "itt_v2_e12_s216.pth"

PROMPT_DEFS = {
    "viral": (
        "itt_000.wav",
        "In this town, every morning at midnight, a glowing counter resets over your head to 100, and that's every single word you're allowed to speak until tomorrow.",
    ),
    "hype": (
        "itt_028.wav",
        "Wait—did you actually see that happen, or am I imagining things? No way! That prototype just solved a puzzle that stumped six experts for three whole weeks!",
    ),
    "punchline": (
        "itt_013.wav",
        "Nice try, boss. I froze for exactly one second. Then the clock struck midnight, my counter flashed back to 100, and the sheriff walked Vance straight out the door.",
    ),
}
AUX_PROMPTS = ["itt_015.wav", "itt_024.wav"]


# English heteronym pronunciation hints for g2p_en (fixes "swap lives" -> /laɪvz/, "dove" -> /doʊv/, etc.)
HETERONYM_FIXES = [
    (r"\bswap lives\b", "swap lyves"),
    (r"\blives for\b", "lyves for"),
    (r"\bour lives\b", "our lyves"),
    (r"\btheir lives\b", "their lyves"),
    (r"\byour lives\b", "your lyves"),
    (r"\bI dove\b", "I doave"),
    (r"\bhe dove\b", "he doave"),
    (r"\bshe dove\b", "she doave"),
    (r"\bBaobab\b", "bay-oh-bab"),
    (r"\bbaobab\b", "bay-oh-bab"),
]


def normalize_for_g2p(text: str) -> str:
    out = text
    for pat, rep in HETERONYM_FIXES:
        out = re.sub(pat, rep, out, flags=re.IGNORECASE)
    return out


def ensure_self_contained_prompts() -> None:
    PROMPTS_DIR.mkdir(parents=True, exist_ok=True)
    for fname in [v[0] for v in PROMPT_DEFS.values()] + AUX_PROMPTS:
        dst = PROMPTS_DIR / fname
        src = DATASET_WAVS / fname
        if not dst.exists() and src.exists():
            shutil.copy2(src, dst)


def _norm_words(txt: str) -> list[str]:
    clean = re.sub(r"[^a-z0-9'\s]", " ", txt.lower())
    return [w for w in clean.split() if w]


def compute_wer_via_pipeline_whisper(wav_path: Path, target_text: str) -> tuple[float, str]:
    """Run CPU faster-whisper from packages/pipeline/.venv to verify zero garbled/dropped words!"""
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
    sm = difflib.SequenceMatcher(None, ref_w, hyp_w)
    wer = round(1.0 - sm.ratio(), 3)
    return wer, hyp


def _save_pcm16(path: Path, sr: int, audio: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if audio.dtype != np.int16:
        peak = float(np.max(np.abs(audio))) + 1e-9
        scaled = audio / max(1.0, peak / 0.95)
        pcm = (np.clip(scaled, -0.99, 0.99) * 32767.0).astype(np.int16)
    else:
        pcm = audio
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(int(sr))
        wf.writeframes(pcm.tobytes())


class ITTVoiceV2:
    def __init__(self) -> None:
        ensure_self_contained_prompts()
        os.chdir(str(GSV_DIR))
        from TTS_infer_pack.TTS import TTS, TTS_Config

        cfg = TTS_Config({
            "custom": {
                "device": "cuda",
                "is_half": True,
                "version": "v2",
                "t2s_weights_path": str(GPT_CKPT),
                "vits_weights_path": str(SOVITS_PTH),
                "cnhuhbert_base_path": str(GSV_DIR / "GPT_SoVITS" / "pretrained_models" / "chinese-hubert-base"),
                "bert_base_path": str(GSV_DIR / "GPT_SoVITS" / "pretrained_models" / "chinese-roberta-wwm-ext-large"),
            }
        })
        self.tts = TTS(cfg)

    def synthesize_verified(
        self,
        text: str,
        out_wav: Path,
        style: str = "viral",
        speed: float = 1.02,
        max_retries: int = 6,
        wer_threshold: float = 0.05,
    ) -> dict:
        ref_fname, ref_txt = PROMPT_DEFS.get(style, PROMPT_DEFS["viral"])
        ref_path = str(PROMPTS_DIR / ref_fname)
        aux_paths = [str(PROMPTS_DIR / f) for f in AUX_PROMPTS if (PROMPTS_DIR / f).exists()]

        best: tuple[float, Path, str, int] | None = None
        tmp_candidates: list[Path] = []
        for attempt in range(max_retries):
            seed = 42 + attempt * 137
            cand = out_wav.with_name(f"{out_wav.stem}_try{attempt}.wav")
            tmp_candidates.append(cand)
            tts_input_text = normalize_for_g2p(text)
            inputs = {
                "text": tts_input_text,
                "text_lang": "en",
                "ref_audio_path": ref_path,
                "aux_ref_audio_paths": aux_paths,
                "prompt_text": ref_txt,
                "prompt_lang": "en",
                "top_k": 8,
                "top_p": 0.85,
                "temperature": 0.60 if attempt == 0 else 0.72,
                "text_split_method": "cut0",
                "batch_size": 1,
                "speed_factor": speed,
                "seed": seed,
                "parallel_infer": False,
                "fragment_interval": 0.3,
                "repetition_penalty": 1.35,
            }
            sr_out = 32000
            chunks = []
            for sr, chunk in self.tts.run(inputs):
                sr_out = sr
                chunks.append(chunk)
            audio = np.concatenate(chunks) if len(chunks) > 1 else chunks[0]
            _save_pcm16(cand, sr_out, audio)

            wer, hyp = compute_wer_via_pipeline_whisper(cand, text)
            dur = len(audio) / float(sr_out)
            print(f"    [try {attempt+1}/{max_retries} seed={seed}] dur={dur:.2f}s WER={wer:.3f} | heard: {hyp}", flush=True)
            if best is None or wer < best[0]:
                best = (wer, cand, hyp, seed)
            if wer <= wer_threshold:
                break

        assert best is not None
        best_wer, best_path, best_hyp, best_seed = best
        # Resample cleanly to 48kHz broadcast WAV with gentle presence polish
        out_wav.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-i", str(best_path),
                "-af", "highpass=f=75,loudnorm=I=-14:TP=-1.5:LRA=9",
                "-ac", "1", "-ar", "48000", str(out_wav),
            ],
            check=True,
        )
        for p in tmp_candidates:
            p.unlink(missing_ok=True)
        return {"output": str(out_wav), "wer": best_wer, "heard": best_hyp, "seed": best_seed, "style": style}


def run_demo() -> None:
    demo_dir = REPO_ROOT / "demo_outputs" / "m1_itt_voice_demo"
    demo_dir.mkdir(parents=True, exist_ok=True)
    art_dir = Path("/home/kimhoanglong/.gemini/antigravity/brain/b0ff2c25-1932-45cd-994e-4d27145fe35b")

    engine = ITTVoiceV2()
    test_lines = [
        ("01_hook", "viral", "In this school, if your shadow touches someone else's, you swap lives for the entire year."),
        ("02_chase", "hype", "He was faster than me! So I dove straight under the giant bay-oh-bab tree, because in full shade, nobody has a shadow."),
        ("03_twist", "punchline", "The rule says any two living shadows. It never once said both of them had to be human."),
        ("04_karma", "punchline", "At eleven fifty-nine, the campus cat caught dinner, and Marcus caught four paws and a tail."),
    ]
    report = []
    line_wavs = []
    for tag, style, text in test_lines:
        print(f"\n[DEMO LINE {tag} ({style})]: {text}", flush=True)
        w = demo_dir / f"new_gptsovits_{tag}.wav"
        info = engine.synthesize_verified(text, w, style=style)
        report.append({"tag": tag, "text": text, **info})
        line_wavs.append(w)

    # Concatenate all 4 new lines cleanly with 0.45s natural pauses into ONE playable demo WAV!
    concat_inputs = []
    filter_parts = []
    for i, w in enumerate(line_wavs):
        concat_inputs.extend(["-i", str(w)])
        filter_parts.append(f"[{i}:a]apad=pad_dur=0.45[a{i}]")
    filt = ";".join(filter_parts) + ";" + "".join(f"[a{i}]" for i in range(len(line_wavs))) + f"concat=n={len(line_wavs)}:v=0:a=1[out]"
    merged_new = demo_dir / "NEW_ITT_GPTSoVITS_v2_demo.wav"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *concat_inputs, "-filter_complex", filt, "-map", "[out]", "-ar", "48000", str(merged_new)],
        check=True,
    )

    # Stitch the EXACT SAME 4 lines from our old Episode 01 VoiceStudio OmniVoice takes for true A/B comparison!
    old_dir = REPO_ROOT / "episodes" / "school01_shadow_swap" / "build" / "vo_lines"
    old_files = [old_dir / f for f in ("minh_01_hook.wav", "minh_06_baobab.wav", "minh_12_loophole.wav", "minh_13_paws.wav")]
    merged_old = demo_dir / "OLD_ITT_VoiceStudio_OmniVoice_demo.wav"
    if all(p.exists() for p in old_files):
        ci2, fp2 = [], []
        for i, w in enumerate(old_files):
            ci2.extend(["-i", str(w)])
            fp2.append(f"[{i}:a]aresample=48000,apad=pad_dur=0.45[a{i}]")
        f2 = ";".join(fp2) + ";" + "".join(f"[a{i}]" for i in range(len(old_files))) + f"concat=n={len(old_files)}:v=0:a=1[out]"
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *ci2, "-filter_complex", f2, "-map", "[out]", "-ar", "48000", str(merged_old)],
            check=True,
        )

    if art_dir.exists():
        shutil.copy2(merged_new, art_dir / merged_new.name)
        if merged_old.exists():
            shutil.copy2(merged_old, art_dir / merged_old.name)

    (demo_dir / "qa_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\n=== DEMO READY ===")
    print("NEW GPT-SoVITS v2 Demo:", merged_new)
    if merged_old.exists():
        print("OLD VoiceStudio Demo:  ", merged_old)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--batch", type=str, default="")
    ap.add_argument("--batch-out", type=str, default="")
    ap.add_argument("--text", type=str, default="")
    ap.add_argument("--style", type=str, default="viral")
    ap.add_argument("--output", type=str, default="")
    ap.add_argument("--speed", type=float, default=1.02)
    args = ap.parse_args()
    if args.demo:
        run_demo()
    elif args.batch:
        jobs = json.loads(Path(args.batch).read_text(encoding="utf-8"))
        eng = ITTVoiceV2()
        results = {}
        for job in jobs:
            jid = job["id"]
            out_p = Path(job["output"])
            print(f"\n[ITT BATCH {jid} ({job.get('style', 'viral')})]: {job['text']}", flush=True)
            res = eng.synthesize_verified(
                job["text"],
                out_p,
                style=job.get("style", "viral"),
                speed=float(job.get("speed", 1.02)),
            )
            results[jid] = res
        if args.batch_out:
            Path(args.batch_out).write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(json.dumps({"count": len(results), "batch_out": args.batch_out}))
    elif args.text and args.output:
        eng = ITTVoiceV2()
        res = eng.synthesize_verified(args.text, Path(args.output), style=args.style, speed=args.speed)
        print(json.dumps(res))
    else:
        ap.error("Provide --demo, --batch, or both --text and --output")


if __name__ == "__main__":
    main()
