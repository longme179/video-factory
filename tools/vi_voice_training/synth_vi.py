#!/usr/bin/env python3
"""
VF Studio V3.5 — Vietnamese Voice Synthesis CLI (`RoToiChoi_VN` VieNeu-TTS v3 Turbo LoRA).
Synthesizes crisp 48kHz Vietnamese narration using our fine-tuned LoRA model (or base zero-shot clone).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path("/home/kimhoanglong/video-factory")
MERGED_DIR = REPO_ROOT / "tools" / "VieNeu-TTS" / "finetune" / "output" / "rotoichoi_vn_v1" / "merged"
REF_WAV = REPO_ROOT / "models" / "rotoichoi_vieneu_lora" / "ref_gold.wav"
REF_TXT = REPO_ROOT / "models" / "rotoichoi_vieneu_lora" / "ref_gold.txt"


def main() -> int:
    ap = argparse.ArgumentParser(description="Synthesize Vietnamese speech with RoToiChoi_VN (VieNeu-TTS v3 Turbo LoRA)")
    ap.add_argument("out_wav", type=Path, help="Output WAV path (48kHz)")
    ap.add_argument("text", help="Vietnamese text to synthesize")
    ap.add_argument("--mode", choices=["lora", "zeroshot"], default="lora", help="Use LoRA fine-tuned model (default) or base zero-shot")
    ap.add_argument("--voice", default="RoToiChoi_VN", help="Enrolled voice name in voices_v3_turbo.json")
    ap.add_argument("--temperature", type=float, default=0.85, help="Sampling temperature (default 0.85)")
    args = ap.parse_args()

    from vieneu import Vieneu

    args.out_wav.parent.mkdir(parents=True, exist_ok=True)
    if args.mode == "lora":
        if not MERGED_DIR.exists():
            raise SystemExit(f"Merged LoRA model not found at {MERGED_DIR}. Run merge_lora.py first!")
        tts = Vieneu(mode="v3turbo", backbone_repo=str(MERGED_DIR), backbone_device="cuda")
        audio = tts.infer(text=args.text, voice=args.voice, temperature=args.temperature)
    else:
        tts = Vieneu(mode="v3turbo", backbone_device="cuda")
        ref_t = REF_TXT.read_text(encoding="utf-8").strip() if REF_TXT.exists() else ""
        audio = tts.infer(text=args.text, ref_audio=str(REF_WAV), ref_text=ref_t, temperature=args.temperature)

    tts.save(audio, str(args.out_wav))
    print(f"[vi-speak OK] mode={args.mode} -> {args.out_wav}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
