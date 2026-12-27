from __future__ import annotations

from pathlib import Path

import numpy as np
from rich.console import Console

from .base import TONE_INSTRUCTIONS, TtsProvider

console = Console()


class Qwen3TtsProvider(TtsProvider):
    """
    Expressive local GPU TTS powered by Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice (~2-3GB VRAM on RTX 4050 6GB).
    Supports per-segment [TONE:...] emotional direction instructions!
    """

    def __init__(self, models_dir: Path) -> None:
        self.models_dir = models_dir / "qwen3-tts"
        self._model = None

    def _ensure_loaded(self):
        if self._model is None:
            import torch
            from qwen_tts import Qwen3TTSModel

            device = "cuda:0" if torch.cuda.is_available() else "cpu"
            dtype = torch.bfloat16 if device.startswith("cuda") else torch.float32
            console.print(
                f"[cyan]Loading Qwen3-TTS-12Hz-0.6B-CustomVoice on {device} ({dtype})...[/cyan]"
            )
            self._model = Qwen3TTSModel.from_pretrained(
                "Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice",
                device_map=device,
                dtype=dtype,
            )
        return self._model

    def synthesize_chunk(
        self, text: str, voice: str = "Ryan", speed: float = 1.0, tone: str = "curious"
    ) -> tuple[np.ndarray, int]:
        model = self._ensure_loaded()
        speaker = voice if voice in {"Ryan", "Aiden", "Vivian", "Serena", "Uncle_Fu", "Dylan", "Eric", "Ono_Anna", "Sohee"} else "Ryan"
        instruct = TONE_INSTRUCTIONS.get(tone, TONE_INSTRUCTIONS["curious"])

        wavs, sr = model.generate_custom_voice(
            text=text,
            language="English",
            speaker=speaker,
            instruct=instruct,
        )
        audio = np.asarray(wavs[0], dtype=np.float32)
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        return audio, int(sr)
