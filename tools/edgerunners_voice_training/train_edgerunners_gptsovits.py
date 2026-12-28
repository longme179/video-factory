#!/usr/bin/env python3
"""
End-to-End Automated GPT-SoVITS v2 Fine-Tuning Pipeline for Cyberpunk: Edgerunners
(David Martinez & Lucy) on RTX 4050 6GB VRAM.

Usage:
  tools/GPT-SoVITS/.venv/bin/python tools/edgerunners_voice_training/train_edgerunners_gptsovits.py --char david
  tools/GPT-SoVITS/.venv/bin/python tools/edgerunners_voice_training/train_edgerunners_gptsovits.py --char lucy
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import time
from pathlib import Path
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
GSV_DIR = REPO_ROOT / "tools" / "GPT-SoVITS"
PYTHON = GSV_DIR / ".venv" / "bin" / "python"
WORK_ROOT = REPO_ROOT / "tools" / "edgerunners_voice_training"

PRETRAINED = GSV_DIR / "GPT_SoVITS" / "pretrained_models"
BERT_DIR = PRETRAINED / "chinese-roberta-wwm-ext-large"
HUBERT_DIR = PRETRAINED / "chinese-hubert-base"
S2G = PRETRAINED / "gsv-v2final-pretrained" / "s2G2333k.pth"
S2D = PRETRAINED / "gsv-v2final-pretrained" / "s2D2333k.pth"
S1 = PRETRAINED / "gsv-v2final-pretrained" / "s1bert25hz-5kh-longer-epoch=12-step=369668.ckpt"


def run_step(name: str, cmd: list[str], extra_env: dict[str, str]) -> None:
    print(f"\n=== [{name}] ===", flush=True)
    t0 = time.time()
    env = os.environ.copy()
    env.update(extra_env)
    env["PYTHONPATH"] = f"{GSV_DIR}:{GSV_DIR / 'GPT_SoVITS'}"
    subprocess.run(cmd, cwd=str(GSV_DIR), env=env, check=True)
    print(f"=== [{name}] DONE in {time.time() - t0:.1f}s ===", flush=True)


def train_character(char: str, s2_epochs: int = 12, s1_epochs: int = 15) -> None:
    exp_name = f"{char}_v2"
    dataset_dir = WORK_ROOT / f"dataset_{char}"
    exp_dir = WORK_ROOT / "exp" / exp_name
    weights_root = REPO_ROOT / "models" / "edgerunners_voices" / char
    sovits_out = weights_root / "SoVITS_weights_v2"
    gpt_out = weights_root / "GPT_weights_v2"

    # Clean old experiment dir for a fresh deterministic run
    if exp_dir.exists():
        shutil.rmtree(exp_dir)
    exp_dir.mkdir(parents=True, exist_ok=True)
    (exp_dir / "logs_s2_v2").mkdir(parents=True, exist_ok=True)
    (exp_dir / "logs_s1_v2").mkdir(parents=True, exist_ok=True)
    sovits_out.mkdir(parents=True, exist_ok=True)
    gpt_out.mkdir(parents=True, exist_ok=True)

    train_list = dataset_dir / f"{char}_train.list"
    if not train_list.exists():
        raise FileNotFoundError(f"Missing dataset list: {train_list}")

    base_env = {
        "inp_text": str(train_list),
        "inp_wav_dir": str(dataset_dir / "wavs"),
        "exp_name": exp_name,
        "opt_dir": str(exp_dir),
        "bert_pretrained_dir": str(BERT_DIR),
        "cnhubert_base_dir": str(HUBERT_DIR),
        "pretrained_s2G": str(S2G),
        "s2config_path": str(GSV_DIR / "GPT_SoVITS" / "configs" / "s2.json"),
        "i_part": "0",
        "all_parts": "1",
        "_CUDA_VISIBLE_DEVICES": "0",
        "is_half": "True",
        "version": "v2",
        "hz": "25hz",
    }

    # 1A: Text phoneme + BERT feature extraction
    run_step(f"{char.upper()} 1A: Phonemes & BERT", [str(PYTHON), "-s", "GPT_SoVITS/prepare_datasets/1-get-text.py"], base_env)
    part_txt = exp_dir / "2-name2text-0.txt"
    merged_txt = exp_dir / "2-name2text.txt"
    merged_txt.write_text(part_txt.read_text(encoding="utf-8"), encoding="utf-8")
    n_txt = len([l for l in merged_txt.read_text(encoding="utf-8").splitlines() if l.strip()])
    print(f"  [{char.upper()}] Merged {n_txt} phoneme rows -> {merged_txt}", flush=True)

    # 1B: HuBERT & 32kHz WAV extraction
    run_step(f"{char.upper()} 1B: HuBERT & 32kHz WAVs", [str(PYTHON), "-s", "GPT_SoVITS/prepare_datasets/2-get-hubert-wav32k.py"], base_env)

    # 1C: Semantic token extraction
    run_step(f"{char.upper()} 1C: Semantic Tokens", [str(PYTHON), "-s", "GPT_SoVITS/prepare_datasets/3-get-semantic.py"], base_env)
    part_sem = exp_dir / "6-name2semantic-0.tsv"
    merged_sem = exp_dir / "6-name2semantic.tsv"
    lines = ["item_name\tsemantic_audio"] + [l for l in part_sem.read_text(encoding="utf-8").splitlines() if l.strip()]
    merged_sem.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"  [{char.upper()}] Merged {len(lines)-1} semantic rows -> {merged_sem}", flush=True)

    # 2: SoVITS v2 Fine-Tuning
    s2_cfg = json.loads((GSV_DIR / "GPT_SoVITS" / "configs" / "s2.json").read_text(encoding="utf-8"))
    s2_cfg["train"].update({
        "batch_size": 4,
        "epochs": s2_epochs,
        "fp16_run": True,
        "text_low_lr_rate": 0.4,
        "pretrained_s2G": str(S2G),
        "pretrained_s2D": str(S2D),
        "if_save_latest": True,
        "if_save_every_weights": True,
        "save_every_epoch": 6,
        "gpu_numbers": "0",
        "grad_ckpt": False,
        "lora_rank": 32,
    })
    s2_cfg["model"]["version"] = "v2"
    s2_cfg["data"]["exp_dir"] = str(exp_dir)
    s2_cfg["s2_ckpt_dir"] = str(exp_dir)
    s2_cfg["save_weight_dir"] = str(sovits_out)
    s2_cfg["name"] = exp_name
    s2_cfg["version"] = "v2"
    s2_path = exp_dir / "tmp_s2.json"
    s2_path.write_text(json.dumps(s2_cfg, indent=2), encoding="utf-8")

    run_step(f"{char.upper()} 2: SoVITS v2 Fine-Tuning ({s2_epochs} epochs)", [str(PYTHON), "-s", "GPT_SoVITS/s2_train.py", "--config", str(s2_path)], base_env)

    # 3: GPT (Stage 1) Fine-Tuning
    s1_cfg = yaml.safe_load((GSV_DIR / "GPT_SoVITS" / "configs" / "s1longer-v2.yaml").read_text(encoding="utf-8"))
    s1_cfg["train"].update({
        "batch_size": 4,
        "epochs": s1_epochs,
        "precision": "16-mixed",
        "save_every_n_epoch": 5,
        "if_save_every_weights": True,
        "if_save_latest": True,
        "if_dpo": False,
        "half_weights_save_dir": str(gpt_out),
        "exp_name": exp_name,
    })
    s1_cfg["data"]["num_workers"] = 2
    s1_cfg["pretrained_s1"] = str(S1)
    s1_cfg["train_semantic_path"] = str(merged_sem)
    s1_cfg["train_phoneme_path"] = str(merged_txt)
    s1_cfg["output_dir"] = str(exp_dir / "logs_s1_v2")
    s1_path = exp_dir / "tmp_s1.yaml"
    s1_path.write_text(yaml.safe_dump(s1_cfg, sort_keys=False), encoding="utf-8")

    run_step(f"{char.upper()} 3: GPT v2 Fine-Tuning ({s1_epochs} epochs)", [str(PYTHON), "-s", "GPT_SoVITS/s1_train.py", "--config_file", str(s1_path)], base_env)

    print(f"\n=== [{char.upper()}] ALL TRAINING COMPLETE! ===", flush=True)
    print("SoVITS weights:", sorted(str(p) for p in sovits_out.glob("*.pth")), flush=True)
    print("GPT weights:   ", sorted(str(p) for p in gpt_out.glob("*.ckpt")), flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--char", choices=["david", "lucy", "both"], required=True)
    ap.add_argument("--s2-epochs", type=int, default=12)
    ap.add_argument("--s1-epochs", type=int, default=15)
    args = ap.parse_args()
    targets = ["david", "lucy"] if args.char == "both" else [args.char]
    for ch in targets:
        train_character(ch, s2_epochs=args.s2_epochs, s1_epochs=args.s1_epochs)


if __name__ == "__main__":
    main()
