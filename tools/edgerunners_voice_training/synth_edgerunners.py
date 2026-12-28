#!/usr/bin/env python3
"""
VF Studio — Production Multi-Emotion Voice Engine for Cyberpunk: Edgerunners
(Fine-Tuned GPT-SoVITS v2: David Martinez [Zach Aguilar] & Lucy [Emi Lo])
with Automatic Whisper WER Quality Gate, Multi-Reference Timbre Locking & Cyberpunk G2P Fixes.

Usage:
  tools/bin/edgerunners-speak --char david --emotion romantic \
      --text "Look up, Lucy. Night City can't reach us up here." --output out.wav

  tools/bin/edgerunners-speak --char lucy --emotion narration \
      --text "Everyone in Night City chases someone else's dream until there's nothing left." --output out.wav

  tools/bin/edgerunners-speak --demo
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

MODELS_ROOT = REPO_ROOT / "models" / "edgerunners_voices"
TRAIN_ROOT = REPO_ROOT / "tools" / "edgerunners_voice_training"

CHAR_CONFIG = {
    "david": {
        "display_name": "David Martinez (Zach Aguilar EN — GPT-SoVITS v2)",
        "default_emotion": "confident",
        "aux_prompts": ["david_001.wav", "david_005.wav", "david_100_aint_worth_it.wav"],
        "prompts": {
            "confident": (
                "david_001.wav",
                "I don't know, tough to say. It just feels right. Like, it's always been a part of me. I'm built different.",
            ),
            "casual": (
                "david_005.wav",
                "Okay, so maybe I was angry. But it ain't like I'm holding a grudge. Wouldn't have jumped that raging psycho if I was.",
            ),
            "romantic": (
                "david_026.wav",
                "You're right, Mom. I know I can. I'll do my best. You got my word. Arasaka, all the way to the top.",
            ),
            "intense": (
                "david_017.wav",
                "Faraday's gonna regret playing us like gonks, and we're getting Lucy out of there. Maine said everyone gets a fair shake. It's the only way I operate, too.",
            ),
            "tragic": (
                "david_100_aint_worth_it.wav",
                "I ain't worth it, Lucy. Besides, I got nothing left. But you still have a dream to stick around for. I need you to see it through.",
            ),
            "sad": (
                "david_011.wav",
                "Maybe we should, you know, go our separate ways.",
            ),
        },
    },
    "lucy": {
        "display_name": "Lucy / Lucyna Kushinada (Emi Lo EN — GPT-SoVITS v2)",
        "default_emotion": "calm",
        "aux_prompts": ["lucy_019.wav", "lucy_015.wav", "lucy_011.wav"],
        "prompts": {
            "calm": (
                "lucy_019.wav",
                "Well, at least I got some cardio in. Gotta say, not what I'd expect of royalty.",
            ),
            "cool": (
                "lucy_015.wav",
                "Got a real noble vibe, you know? Rare trait in Night City.",
            ),
            "narration": (
                "lucy_011.wav",
                "We were chasing someone else's dream, throwing down our lives to do it. So we realized, if we're goners, why not die chasing our own dream?",
            ),
            "romantic": (
                "lucy_003.wav",
                "No, you would've. You're the guy who jumps into the fire to rescue someone. Even when you know you're gonna get burned. Just that type.",
            ),
            "philosophical": (
                "lucy_004.wav",
                "It's not that. I know you'll make a good edgerunner. Already are, I think.",
            ),
            "tragic": (
                "lucy_108_finale_wanted_you_to_live.wav",
                "You never had to save me. All I ever wanted was for you... was for you to live.",
            ),
        },
    },
}

CYBERPUNK_G2P_FIXES = [
    (r"\bchoom\b", "chum"),
    (r"\bchoomba\b", "chum bah"),
    (r"\bSandevistan\b", "Sandeviston"),
    (r"\bMilitech\b", "Millitech"),
    (r"\bLucyna\b", "Luseena"),
    (r"\bEdgerunners\b", "edge runners"),
    (r"\bEdgerunner\b", "edge runner"),
    (r"\bNetrunners\b", "net runners"),
    (r"\bNetrunner\b", "net runner"),
    (r"\bCyberware\b", "cyber ware"),
    (r"\bCyberpsycho\b", "cyber psycho"),
    (r"\bour lives\b", "our lyves"),
    (r"\btheir lives\b", "their lyves"),
    (r"\byour lives\b", "your lyves"),
]


def normalize_for_g2p(text: str) -> str:
    out = text
    for pat, rep in CYBERPUNK_G2P_FIXES:
        out = re.sub(pat, rep, out, flags=re.IGNORECASE)
    return out


def _latest_weight(folder: Path, ext: str) -> Path:
    files = sorted(folder.glob(f"*{ext}"), key=lambda p: p.stat().st_mtime)
    if not files:
        raise FileNotFoundError(f"No {ext} weights found in {folder}")
    return files[-1]


def ensure_portable_prompts(char: str) -> Path:
    prompts_dir = MODELS_ROOT / char / "prompts"
    prompts_dir.mkdir(parents=True, exist_ok=True)
    src_wavs = TRAIN_ROOT / f"dataset_{char}" / "wavs"
    cfg = CHAR_CONFIG[char]
    needed = {v[0] for v in cfg["prompts"].values()} | set(cfg["aux_prompts"])
    for fname in needed:
        dst = prompts_dir / fname
        src = src_wavs / fname
        if not dst.exists() and src.exists():
            shutil.copy2(src, dst)
    return prompts_dir


def _norm_words(txt: str) -> list[str]:
    clean = re.sub(r"[^a-z0-9'\s]", " ", txt.lower())
    return [w for w in clean.split() if w]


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
    wer = round(1.0 - difflib.SequenceMatcher(None, ref_w, hyp_w).ratio(), 3)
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


class EdgerunnersVoiceV2:
    def __init__(self, char: str) -> None:
        self.char = char
        self.cfg = CHAR_CONFIG[char]
        self.prompts_dir = ensure_portable_prompts(char)
        gpt_ckpt = _latest_weight(MODELS_ROOT / char / "GPT_weights_v2", ".ckpt")
        sovits_pth = _latest_weight(MODELS_ROOT / char / "SoVITS_weights_v2", ".pth")
        print(f"[LOAD {char.upper()}] GPT={gpt_ckpt.name} | SoVITS={sovits_pth.name}", flush=True)

        os.chdir(str(GSV_DIR))
        from TTS_infer_pack.TTS import TTS, TTS_Config

        tcfg = TTS_Config({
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
        self.tts = TTS(tcfg)

    def synthesize(
        self,
        text: str,
        out_wav: Path,
        emotion: str = "",
        speed: float = 1.0,
        max_retries: int = 5,
        wer_threshold: float = 0.08,
        verify_wer: bool = True,
    ) -> dict:
        emo = emotion or self.cfg["default_emotion"]
        if emo not in self.cfg["prompts"]:
            emo = self.cfg["default_emotion"]
        ref_fname, ref_txt = self.cfg["prompts"][emo]
        ref_path = str(self.prompts_dir / ref_fname)
        aux_paths = [str(self.prompts_dir / f) for f in self.cfg["aux_prompts"] if (self.prompts_dir / f).exists()]

        best: tuple[float, Path, str, int] | None = None
        tmp_candidates: list[Path] = []
        attempts = max_retries if verify_wer else 1

        for attempt in range(attempts):
            seed = 101 + attempt * 173
            cand = out_wav.with_name(f"{out_wav.stem}_try{attempt}.wav")
            tmp_candidates.append(cand)
            inputs = {
                "text": normalize_for_g2p(text),
                "text_lang": "en",
                "ref_audio_path": ref_path,
                "aux_ref_audio_paths": aux_paths,
                "prompt_text": ref_txt,
                "prompt_lang": "en",
                "top_k": 8,
                "top_p": 0.86,
                "temperature": 0.62 if attempt == 0 else 0.74,
                "text_split_method": "cut0",
                "batch_size": 1,
                "speed_factor": speed,
                "seed": seed,
                "parallel_infer": False,
                "fragment_interval": 0.28,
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
                max_expected_dur = max(9.5, len(text.split()) * 0.62)
                if dur > max_expected_dur:
                    wer = min(2.0, round(wer + 0.85, 3))
                print(f"    [{self.char}:{emo} try {attempt+1}/{attempts}] dur={dur:.2f}s WER={wer:.3f} | {hyp}", flush=True)
            else:
                wer, hyp = 0.0, text

            if best is None or wer < best[0]:
                best = (wer, cand, hyp, seed)
            if wer <= wer_threshold:
                break

        assert best is not None
        best_wer, best_path, best_hyp, best_seed = best
        out_wav.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-i", str(best_path),
                "-af", "highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=9",
                "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le",
                str(out_wav),
            ],
            check=True,
        )
        for p in tmp_candidates:
            p.unlink(missing_ok=True)
        return {
            "character": self.char,
            "emotion": emo,
            "output": str(out_wav),
            "wer": best_wer,
            "heard": best_hyp,
            "seed": best_seed,
        }


def _concat_wavs(wavs: list[Path], out_path: Path, pad_s: float = 0.55) -> None:
    ci, fp = [], []
    for i, w in enumerate(wavs):
        ci.extend(["-i", str(w)])
        fp.append(f"[{i}:a]apad=pad_dur={pad_s:.2f}[a{i}]")
    filt = ";".join(fp) + ";" + "".join(f"[a{i}]" for i in range(len(wavs))) + f"concat=n={len(wavs)}:v=0:a=1[out]"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *ci, "-filter_complex", filt, "-map", "[out]", "-ar", "48000", "-c:a", "pcm_s16le", str(out_path)],
        check=True,
    )


def run_demo() -> None:
    demo_dir = REPO_ROOT / "projects" / "edgerunners_short" / "audio" / "cloned_demos"
    demo_dir.mkdir(parents=True, exist_ok=True)
    report: list[dict] = []

    # 1. David Multi-Emotion Unseen Script Showcase
    david_eng = EdgerunnersVoiceV2("david")
    david_lines = [
        ("01_confident", "confident", "Night City eats everyone alive, sooner or later. Not me. I'm gonna climb straight past the clouds and never look down."),
        ("02_romantic", "romantic", "Hey, Lucy. Forget the chrome, forget the megacorps. When the shuttle launches tonight, it's just you and me on the moon."),
        ("03_intense", "intense", "Back off! You think a wall of corporate chrome is gonna stop me? Let's fire up the Sandevistan and finish this!"),
        ("04_tragic", "tragic", "Don't cry for me, okay? You made it out of the dark. Keep running toward the sunlight, Lucy."),
    ]
    david_wavs = []
    for tag, emo, text in david_lines:
        print(f"\n[DEMO DAVID {tag} ({emo})]: {text}", flush=True)
        w = demo_dir / f"david_clone_{tag}.wav"
        res = david_eng.synthesize(text, w, emotion=emo, speed=1.0)
        report.append({"tag": f"david_{tag}", "text": text, **res})
        david_wavs.append(w)
    _concat_wavs(david_wavs, demo_dir / "DEMO_DAVID_MULTI_EMOTION_48k.wav")
    del david_eng

    # 2. Lucy Multi-Emotion Unseen Script Showcase
    lucy_eng = EdgerunnersVoiceV2("lucy")
    lucy_lines = [
        ("01_calm", "calm", "Look out over the skyline, David. Beneath all that neon, every single person is just trying to outrun a ghost."),
        ("02_cool", "cool", "Nice reflex, choom. A little reckless, sure, but I've seen worse ways to survive in Night City."),
        ("03_narration", "narration", "They told us the moon was just a postcard for dreamers. A cold white rock two hundred thousand miles away from reality."),
        ("04_tragic", "tragic", "I never asked you to burn yourself out for me, David. The moon doesn't mean anything if you're not standing beside me."),
    ]
    lucy_wavs = []
    for tag, emo, text in lucy_lines:
        print(f"\n[DEMO LUCY {tag} ({emo})]: {text}", flush=True)
        w = demo_dir / f"lucy_clone_{tag}.wav"
        res = lucy_eng.synthesize(text, w, emotion=emo, speed=1.0)
        report.append({"tag": f"lucy_{tag}", "text": text, **res})
        lucy_wavs.append(w)
    _concat_wavs(lucy_wavs, demo_dir / "DEMO_LUCY_MULTI_EMOTION_48k.wav")

    # 3. Unseen Two-Character Cinematic Dialogue Scene Demo (David + Lucy alternating!)
    duet_wavs = [david_wavs[1], lucy_wavs[3], david_wavs[3]]
    _concat_wavs(duet_wavs, demo_dir / "DEMO_DAVID_AND_LUCY_SCENE_48k.wav", pad_s=0.45)

    (demo_dir / "demo_qa_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("\n=== ALL CLONED VOICE DEMOS READY ===", flush=True)
    for f in ("DEMO_DAVID_MULTI_EMOTION_48k.wav", "DEMO_LUCY_MULTI_EMOTION_48k.wav", "DEMO_DAVID_AND_LUCY_SCENE_48k.wav"):
        print(" ->", demo_dir / f, flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="VF Studio — Cyberpunk: Edgerunners David & Lucy GPT-SoVITS v2 CLI")
    ap.add_argument("--demo", action="store_true", help="Generate multi-emotion showcase demos for both David & Lucy")
    ap.add_argument("--char", choices=["david", "lucy"], help="Character voice model")
    ap.add_argument("--emotion", type=str, default="", help="Emotion preset (David: confident/casual/romantic/intense/tragic/sad | Lucy: calm/cool/narration/romantic/philosophical/tragic)")
    ap.add_argument("--text", type=str, default="", help="English dialogue text to synthesize")
    ap.add_argument("--output", type=str, default="", help="Output 48kHz WAV path")
    ap.add_argument("--speed", type=float, default=1.0, help="Speech speed factor (default 1.0)")
    ap.add_argument("--no-verify", action="store_true", help="Skip Whisper WER retry loop for faster draft synthesis")
    ap.add_argument("--batch", type=str, default="", help="Batch JSON file: [{id, char, emotion, text, output, speed}]")
    args = ap.parse_args()

    if args.demo:
        run_demo()
    elif args.batch:
        jobs = json.loads(Path(args.batch).read_text(encoding="utf-8"))
        # Group by character so each model loads only once!
        by_char: dict[str, list[dict]] = {}
        for j in jobs:
            by_char.setdefault(j["char"], []).append(j)
        results = []
        for ch, cjobs in by_char.items():
            eng = EdgerunnersVoiceV2(ch)
            for j in cjobs:
                res = eng.synthesize(
                    j["text"],
                    Path(j["output"]),
                    emotion=j.get("emotion", ""),
                    speed=float(j.get("speed", 1.0)),
                    verify_wer=not args.no_verify,
                )
                results.append({"id": j.get("id", ""), **res})
            del eng
        print(json.dumps(results, indent=2))
    elif args.char and args.text and args.output:
        out_abs = Path(args.output).resolve()
        eng = EdgerunnersVoiceV2(args.char)
        res = eng.synthesize(
            args.text,
            out_abs,
            emotion=args.emotion,
            speed=args.speed,
            verify_wer=not args.no_verify,
        )
        print(json.dumps(res, indent=2))
    else:
        ap.error("Provide --demo, --batch, or --char + --text + --output")


if __name__ == "__main__":
    main()
