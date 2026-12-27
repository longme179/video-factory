from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

import httpx
import numpy as np
import soundfile as sf

from .base import TtsProvider


class ElevenLabsTtsProvider(TtsProvider):
    """Commercial-grade ElevenLabs API adapter (opt-in via VF_TTS_PROVIDER=elevenlabs)."""

    def __init__(self, api_key: str | None = None, model_id: str | None = None) -> None:
        self.api_key = api_key or os.getenv("ELEVENLABS_API_KEY", "")
        self.model_id = model_id or os.getenv("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2")
        if not self.api_key:
            raise RuntimeError(
                "ELEVENLABS_API_KEY is not set. Add it to .env or switch provider to 'kokoro'."
            )

    def synthesize_chunk(
        self, text: str, voice: str, speed: float = 0.95, tone: str = "curious"
    ) -> tuple[np.ndarray, int]:
        voice_id = os.getenv("ELEVENLABS_VOICE_ID", voice)
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        headers = {
            "xi-api-key": self.api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        }
        payload = {
            "text": text,
            "model_id": self.model_id,
            "voice_settings": {
                "stability": 0.42,
                "similarity_boost": 0.78,
                "style": 0.35,
                "use_speaker_boost": True,
                "speed": max(0.7, min(1.2, speed)),
            },
        }
        resp = httpx.post(url, headers=headers, json=payload, timeout=120.0)
        resp.raise_for_status()

        with tempfile.TemporaryDirectory() as td:
            mp3_path = Path(td) / "chunk.mp3"
            wav_path = Path(td) / "chunk.wav"
            mp3_path.write_bytes(resp.content)
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(mp3_path),
                    "-ac",
                    "1",
                    "-ar",
                    "44100",
                    str(wav_path),
                ],
                check=True,
            )
            audio, sr = sf.read(str(wav_path), dtype="float32")
            return audio, int(sr)
