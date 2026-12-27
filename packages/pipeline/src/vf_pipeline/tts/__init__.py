from __future__ import annotations

import os
from pathlib import Path

from .base import TtsProvider
from .elevenlabs_provider import ElevenLabsTtsProvider
from .kokoro_provider import KokoroTtsProvider
from .qwen_provider import Qwen3TtsProvider
from .voicestudio_provider import VoiceStudioTtsProvider


def create_tts_provider(provider_name: str, repo_root: Path) -> TtsProvider:
    override = os.getenv("VF_TTS_PROVIDER")
    chosen = (override or provider_name or "voicestudio").strip().lower()
    if chosen == "elevenlabs":
        return ElevenLabsTtsProvider()
    if chosen == "voicestudio":
        return VoiceStudioTtsProvider(repo_root=repo_root)
    if chosen == "qwen3":
        return Qwen3TtsProvider(models_dir=repo_root / "models")
    return KokoroTtsProvider(models_dir=repo_root / "models")
