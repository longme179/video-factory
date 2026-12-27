"""
Reusable Pipeline Bridge for the Fine-Tuned ITT GPT-SoVITS v2 Voice Model
with Automatic Whisper WER Quality Gate (`models/itt_gptsovits/`).

Usage inside `packages/pipeline`:
    from vf_pipeline.voice.itt_engine import synth_itt_line
    info = synth_itt_line("In this school, ...", Path("/tmp/line.wav"), style="viral")
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[5]
GSV_PYTHON = REPO_ROOT / "tools" / "GPT-SoVITS" / ".venv" / "bin" / "python"
SYNTH_SCRIPT = REPO_ROOT / "tools" / "itt_voice_training" / "synth_itt_v2.py"


def synth_itt_line(
    text: str,
    out_wav: Path,
    style: str = "viral",
    speed: float = 1.02,
    timeout: int = 120,
) -> dict:
    """Synthesize one ITT narrator line via fine-tuned GPT-SoVITS v2 + Whisper WER auto-retry."""
    out_wav = Path(out_wav)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    res = subprocess.run(
        [
            str(GSV_PYTHON),
            str(SYNTH_SCRIPT),
            "--text", text,
            "--style", style,
            "--speed", str(speed),
            "--output", str(out_wav),
        ],
        capture_output=True,
        text=True,
        timeout=timeout,
        check=True,
    )
    # Parse final JSON line from stdout
    for line in reversed(res.stdout.splitlines()):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            return json.loads(line)
    return {"output": str(out_wav), "style": style}
