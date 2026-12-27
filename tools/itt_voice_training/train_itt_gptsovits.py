"""
End-to-End Automated GPT-SoVITS v2 Fine-Tuning Pipeline for ITT Narrator Voice
on RTX 4050 6GB VRAM using all 10 recordings (~3m47s, 34 clean utterances).

Saves final reusable fine-tuned checkpoints to:
  - `models/itt_gptsovits/SoVITS_weights_v2/itt_v2_*.pth`
  - `models/itt_gptsovits/GPT_weights_v2/itt_v2_*.ckpt`
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
GSV_DIR = REPO_ROOT / "tools" / "GPT-SoVITS"
PYTHON = GSV_DIR / ".venv" / "bin" / "python"
DATASET_DIR = REPO_ROOT / "tools" / "itt_voice_training" / "dataset"
EXP_NAME = "itt_v2"
EXP_DIR = REPO_ROOT / "tools" / "itt_voice_training" / "exp" / EXP_NAME
WEIGHTS_ROOT = REPO_ROOT / "models" / "itt_gptsovits"
SOVITS_OUT = WEIGHTS_ROOT / "SoVITS_weights_v2"
GPT_OUT = WEIGHTS_ROOT / "GPT_weights_v2"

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


def main() -> None:
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    (EXP_DIR / "logs_s2_v2").mkdir(parents=True, exist_ok=True)
    (EXP_DIR / "logs_s1_v2").mkdir(parents=True, exist_ok=True)
    SOVITS_OUT.mkdir(parents=True, exist_ok=True)
    GPT_OUT.mkdir(parents=True, exist_ok=True)

    base_env = {
        "inp_text": str(DATASET_DIR / "itt_train.list"),
        "inp_wav_dir": str(DATASET_DIR / "wavs"),
        "exp_name": EXP_NAME,
        "opt_dir": str(EXP_DIR),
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
    run_step("1A: Phonemes & BERT", [str(PYTHON), "-s", "GPT_SoVITS/prepare_datasets/1-get-text.py"], base_env)
    part_txt = EXP_DIR / "2-name2text-0.txt"
    merged_txt = EXP_DIR / "2-name2text.txt"
    merged_txt.write_text(part_txt.read_text(encoding="utf-8"), encoding="utf-8")
    n_txt = len([l for l in merged_txt.read_text(encoding="utf-8").splitlines() if l.strip()])
    print(f"  Merged {n_txt} phoneme rows -> {merged_txt}")

    # 1B: HuBERT & 32kHz WAV extraction
    run_step("1B: HuBERT & 32kHz WAVs", [str(PYTHON), "-s", "GPT_SoVITS/prepare_datasets/2-get-hubert-wav32k.py"], base_env)

    # 1C: Semantic token extraction
    run_step("1C: Semantic Tokens", [str(PYTHON), "-s", "GPT_SoVITS/prepare_datasets/3-get-semantic.py"], base_env)
    part_sem = EXP_DIR / "6-name2semantic-0.tsv"
    merged_sem = EXP_DIR / "6-name2semantic.tsv"
    lines = ["item_name\tsemantic_audio"] + [l for l in part_sem.read_text(encoding="utf-8").splitlines() if l.strip()]
    merged_sem.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"  Merged {len(lines)-1} semantic rows -> {merged_sem}")

    # 2: SoVITS v2 Fine-Tuning (12 epochs, batch_size=4, fp16 — fits comfortably in 6GB VRAM!)
    s2_cfg = json.loads((GSV_DIR / "GPT_SoVITS" / "configs" / "s2.json").read_text(encoding="utf-8"))
    s2_cfg["train"].update({
        "batch_size": 4,
        "epochs": 12,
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
    s2_cfg["data"]["exp_dir"] = str(EXP_DIR)
    s2_cfg["s2_ckpt_dir"] = str(EXP_DIR)
    s2_cfg["save_weight_dir"] = str(SOVITS_OUT)
    s2_cfg["name"] = EXP_NAME
    s2_cfg["version"] = "v2"
    s2_path = EXP_DIR / "tmp_s2.json"
    s2_path.write_text(json.dumps(s2_cfg, indent=2), encoding="utf-8")

    run_step("2: SoVITS v2 Fine-Tuning (12 epochs)", [str(PYTHON), "-s", "GPT_SoVITS/s2_train.py", "--config", str(s2_path)], base_env)

    # 3: GPT (Stage 1) Fine-Tuning (18 epochs, batch_size=4, fp16-mixed)
    s1_cfg = yaml.safe_load((GSV_DIR / "GPT_SoVITS" / "configs" / "s1longer-v2.yaml").read_text(encoding="utf-8"))
    s1_cfg["train"].update({
        "batch_size": 4,
        "epochs": 18,
        "precision": "16-mixed",
        "save_every_n_epoch": 9,
        "if_save_every_weights": True,
        "if_save_latest": True,
        "if_dpo": False,
        "half_weights_save_dir": str(GPT_OUT),
        "exp_name": EXP_NAME,
    })
    s1_cfg["data"]["num_workers"] = 2
    s1_cfg["pretrained_s1"] = str(S1)
    s1_cfg["train_semantic_path"] = str(merged_sem)
    s1_cfg["train_phoneme_path"] = str(merged_txt)
    s1_cfg["output_dir"] = str(EXP_DIR / "logs_s1_v2")
    s1_path = EXP_DIR / "tmp_s1.yaml"
    s1_path.write_text(yaml.safe_dump(s1_cfg, sort_keys=False), encoding="utf-8")

    run_step("3: GPT v2 Fine-Tuning (18 epochs)", [str(PYTHON), "-s", "GPT_SoVITS/s1_train.py", "--config_file", str(s1_path)], base_env)

    print("\n=== ALL TRAINING COMPLETE! ===")
    print("SoVITS weights:", sorted(str(p) for p in SOVITS_OUT.glob("*.pth")))
    print("GPT weights:", sorted(str(p) for p in GPT_OUT.glob("*.ckpt")))


if __name__ == "__main__":
    main()
