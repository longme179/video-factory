from __future__ import annotations

from pathlib import Path

import httpx
import numpy as np
from rich.console import Console

from .base import TtsProvider

console = Console()

MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
VOICES_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"


def _download_if_missing(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 1024 * 1024:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    console.print(f"[cyan]Downloading Kokoro model asset:[/cyan] {dest.name}...")
    tmp = dest.with_suffix(dest.suffix + ".part")
    with httpx.stream("GET", url, follow_redirects=True, timeout=300.0) as resp:
        resp.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in resp.iter_bytes(chunk_size=1024 * 256):
                f.write(chunk)
    tmp.replace(dest)
    console.print(f"[green]Cached:[/green] {dest}")


class KokoroTtsProvider(TtsProvider):
    """Local $0 Kokoro-82M ONNX provider (supports British voices like bm_george, bm_daniel)."""

    def __init__(self, models_dir: Path) -> None:
        self.models_dir = models_dir / "kokoro"
        self.model_path = self.models_dir / "kokoro-v1.0.onnx"
        self.voices_path = self.models_dir / "voices-v1.0.bin"
        self._kokoro = None

    def _ensure_loaded(self):
        if self._kokoro is None:
            _download_if_missing(MODEL_URL, self.model_path)
            _download_if_missing(VOICES_URL, self.voices_path)
            from kokoro_onnx import Kokoro

            self._kokoro = Kokoro(str(self.model_path), str(self.voices_path))
        return self._kokoro

    def synthesize_chunk(
        self, text: str, voice: str = "bm_george", speed: float = 0.95, tone: str = "curious"
    ) -> tuple[np.ndarray, int]:
        kokoro = self._ensure_loaded()
        lang = "en-gb" if voice.startswith(("bm_", "bf_")) else "en-us"
        samples, sample_rate = kokoro.create(text, voice=voice, speed=speed, lang=lang)
        return np.asarray(samples, dtype=np.float32), int(sample_rate)
