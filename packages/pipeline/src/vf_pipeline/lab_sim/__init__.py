from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any, Callable, Literal

import numpy as np
import soundfile as sf
from pedalboard import Compressor, Distortion, HighpassFilter, Limiter, LowpassFilter, Pedalboard, Reverb
from pydantic import BaseModel, Field

SR = 48000


class LabSpec(BaseModel):
    id: str
    category: Literal["lab-sim"] = "lab-sim"
    experiment: str
    title: str
    hookBanner: str
    accentColor: str = "#E5284B"
    accentGlow: str = "#E5284B"
    channelHandle: str = "@longme179"
    fps: int = 60
    width: int = 1080
    height: int = 1920
    durationSec: float = 66.0
    targetLufs: float = -11.0
    targetLra: float = 6.5
    thumbnailSec: float = 45.2
    params: dict[str, Any] = Field(default_factory=dict)


def master_lab_audio(
    stereo_raw: np.ndarray,
    build_dir: Path,
    target_lufs: float = -11.0,
    target_lra: float = 6.5,
    sr: int = SR,
) -> tuple[Path, Path]:
    """Analog warmth bus + Two-Pass EBU R128 dynamic musical mastering (-11.0 LUFS)."""
    build_dir.mkdir(parents=True, exist_ok=True)
    audio = np.asarray(stereo_raw, dtype=np.float32)
    if audio.ndim == 1:
        audio = np.stack([audio, audio], axis=1)

    # Analog tape/console finishing chain (preserving wide quiet-to-climax dynamic contrast)
    board = Pedalboard([
        HighpassFilter(cutoff_frequency_hz=32.0),
        Distortion(drive_db=1.6),
        Compressor(threshold_db=-14.0, ratio=2.1, attack_ms=18.0, release_ms=160.0),
        LowpassFilter(cutoff_frequency_hz=15500.0),
        Limiter(threshold_db=-1.0, release_ms=80.0),
    ])
    processed = board(audio.T, sr).T.astype(np.float32)

    # Normalize pre-loudnorm peak softly to -1.5 dBFS
    peak = float(np.max(np.abs(processed)) + 1e-9)
    if peak > 0.85:
        processed = processed * (0.85 / peak)

    pre_wav = build_dir / "lab_premaster.wav"
    master_wav = build_dir / "master_audio.wav"
    master_mp3 = build_dir / "master_audio.mp3"
    sf.write(str(pre_wav), processed, sr, subtype="PCM_24")

    # Pass 1: EBU R128 measurement
    pass1 = subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner",
            "-i", str(pre_wav),
            "-af", f"loudnorm=I={target_lufs}:TP=-0.5:LRA={target_lra}:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stderr

    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", pass1, re.S)
    if m:
        stats = json.loads(m.group(0))
        ln_filter = (
            f"loudnorm=I={target_lufs}:TP=-0.5:LRA={target_lra}:"
            f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
            f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
            f"offset={stats['target_offset']}:linear=true"
        )
    else:
        ln_filter = f"loudnorm=I={target_lufs}:TP=-0.5:LRA={target_lra}"

    # Pass 2: Transparent linear loudness mastering
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(pre_wav),
            "-af", ln_filter,
            "-ar", str(sr), "-ac", "2", "-c:a", "pcm_s24le",
            str(master_wav),
        ],
        check=True,
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(master_wav),
            "-codec:a", "libmp3lame", "-b:a", "256k",
            str(master_mp3),
        ],
        check=True,
    )
    return master_wav, master_mp3


def run_lab_experiment(spec: LabSpec, build_dir: Path) -> dict[str, Any]:
    from .polyrhythm_chords import build_polyrhythm_chords
    from .siren_acoustics import build_siren_acoustics

    registry: dict[str, Callable[[LabSpec, Path], dict[str, Any]]] = {
        "siren-acoustics": build_siren_acoustics,
        "polyrhythm-chords": build_polyrhythm_chords,
    }
    if spec.experiment not in registry:
        raise ValueError(f"Unknown lab-sim experiment '{spec.experiment}'. Available: {sorted(registry.keys())}")
    return registry[spec.experiment](spec, build_dir)
