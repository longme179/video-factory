from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

import httpx
import numpy as np
import soundfile as sf
from rich.console import Console

from .base import TtsProvider
from .qwen_provider import Qwen3TtsProvider

console = Console()


def voicestudio_is_running(base_url: str | None = None) -> bool:
    url = (base_url or os.getenv("VOICESTUDIO_BASE_URL", "http://127.0.0.1:3900/elevenlabs")).rstrip("/")
    try:
        resp = httpx.get(f"{url}/v1/voices", timeout=1.5)
        return resp.status_code < 500
    except Exception:
        return False


def generate_voicestudio_sfx(
    prompt: str,
    duration_sec: float = 2.5,
    base_url: str | None = None,
) -> np.ndarray | None:
    """
    Generate bespoke local AI Foley / SFX via VoiceStudio's ElevenLabs-compatible
    POST /v1/sound-generation endpoint. Returns stereo float32 (44.1kHz) or None if unavailable.
    """
    url = (base_url or os.getenv("VOICESTUDIO_BASE_URL", "http://127.0.0.1:3900/elevenlabs")).rstrip("/")
    headers = {"Content-Type": "application/json"}
    api_key = os.getenv("VOICESTUDIO_API_KEY", "").strip()
    if api_key:
        headers["xi-api-key"] = api_key
    try:
        resp = httpx.post(
            f"{url}/v1/sound-generation",
            headers=headers,
            json={"text": prompt, "duration_seconds": duration_sec},
            timeout=60.0,
        )
        if resp.status_code != 200 or not resp.content:
            return None
        with tempfile.TemporaryDirectory() as td:
            in_file = Path(td) / "sfx.bin"
            wav_file = Path(td) / "sfx.wav"
            in_file.write_bytes(resp.content)
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(in_file), "-ac", "2", "-ar", "44100", str(wav_file),
                ],
                check=True,
            )
            audio, _sr = sf.read(str(wav_file), dtype="float32")
            if audio.ndim == 1:
                audio = np.stack([audio, audio], axis=1)
            return audio.astype(np.float32)
    except Exception:
        return None


class VoiceStudioTtsProvider(TtsProvider):
    """
    Local ElevenLabs-compatible adapter for debpalash/VoiceStudio (http://127.0.0.1:3900/elevenlabs).
    Supports Apache-2.0/MIT commercial-safe local engines configured in VoiceStudio's Model Manager
    (e.g., CosyVoice 3, Qwen3-TTS, Kokoro, PocketTTS) + automatic fallback to local Qwen3-TTS GPU
    if the VoiceStudio server is not currently started.
    """

    def __init__(self, repo_root: Path, base_url: str | None = None, model_id: str | None = None) -> None:
        self.repo_root = repo_root
        self.base_url = (base_url or os.getenv("VOICESTUDIO_BASE_URL", "http://127.0.0.1:3900/elevenlabs")).rstrip("/")
        self.api_key = os.getenv("VOICESTUDIO_API_KEY", "").strip()
        self.model_id = model_id or os.getenv("VOICESTUDIO_MODEL_ID", "eleven_multilingual_v2")
        self._fallback: Qwen3TtsProvider | None = None
        self._checked = False
        self._online = False

    def _check_server(self) -> bool:
        if not self._checked:
            self._checked = True
            self._online = voicestudio_is_running(self.base_url)
            if self._online:
                console.print(f"[green]Connected to local VoiceStudio API:[/green] {self.base_url}")
            else:
                console.print(
                    f"[yellow]VoiceStudio server not running at {self.base_url} — "
                    "falling back smoothly to local Qwen3-TTS (RTX 4050 CUDA, Apache-2.0). "
                    "Run `tools/voicestudio/VoiceStudio` anytime to route directly through VoiceStudio UI.[/yellow]"
                )
        return self._online

    def synthesize_chunk(
        self, text: str, voice: str = "InThisTown_Viral", speed: float = 1.04, tone: str = "curious"
    ) -> tuple[np.ndarray, int]:
        vs_bin = self.repo_root / "tools" / "voicestudio" / "VoiceStudio"
        voice_name = os.getenv("VOICESTUDIO_VOICE_ID") or voice or "InThisTown_Viral"
        if vs_bin.exists():
            try:
                with tempfile.TemporaryDirectory() as td:
                    raw_wav = Path(td) / "vs_out.wav"
                    norm_wav = Path(td) / "vs_48k.wav"
                    subprocess.run(
                        [
                            str(vs_bin),
                            "speak",
                            "--voice",
                            voice_name,
                            "--language",
                            "English",
                            "--speed",
                            f"{max(0.7, min(1.3, speed)):.2f}",
                            "--overwrite",
                            "-o",
                            str(raw_wav),
                            text,
                        ],
                        check=True,
                        capture_output=True,
                        text=True,
                        timeout=180,
                    )
                    subprocess.run(
                        [
                            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                            "-i", str(raw_wav), "-ac", "1", "-ar", "48000", str(norm_wav),
                        ],
                        check=True,
                    )
                    audio, sr = sf.read(str(norm_wav), dtype="float32")
                    return np.asarray(audio, dtype=np.float32), int(sr)
            except Exception as exc:
                console.print(f"[yellow]VoiceStudio CLI speak failed ({exc}); trying HTTP API...[/yellow]")

        if not self._check_server():
            if self._fallback is None:
                self._fallback = Qwen3TtsProvider(models_dir=self.repo_root / "models")
            return self._fallback.synthesize_chunk(text=text, voice="Ryan", speed=speed, tone=tone)

        voice_id = voice_name
        headers = {"Content-Type": "application/json", "Accept": "audio/wav"}
        if self.api_key:
            headers["xi-api-key"] = self.api_key

        payload = {
            "text": text,
            "model_id": self.model_id,
            "voice_settings": {"speed": max(0.7, min(1.3, speed))},
        }
        resp = httpx.post(
            f"{self.base_url}/v1/text-to-speech/{voice_id}?output_format=wav_44100",
            headers=headers,
            json=payload,
            timeout=120.0,
        )
        resp.raise_for_status()

        with tempfile.TemporaryDirectory() as td:
            raw_path = Path(td) / "chunk.bin"
            wav_path = Path(td) / "chunk.wav"
            raw_path.write_bytes(resp.content)
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(raw_path), "-ac", "1", "-ar", "44100", str(wav_path),
                ],
                check=True,
            )
            audio, sr = sf.read(str(wav_path), dtype="float32")
            return np.asarray(audio, dtype=np.float32), int(sr)
