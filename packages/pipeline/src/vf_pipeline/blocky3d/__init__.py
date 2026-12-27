from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Literal

from pydantic import BaseModel, Field


class Blocky3DTtsConfig(BaseModel):
    provider: str = "kokoro"
    voice: str = "bm_george"
    speed: float = 1.08


class Blocky3DCaptionTheme(BaseModel):
    primaryColor: str = "#FFFFFF"
    ruleAccentColor: str = "#7CFF9B"
    twistAccentColor: str = "#FF3B47"
    ruleWords: list[str] = Field(default_factory=list)
    twistWords: list[str] = Field(default_factory=list)


class Blocky3DSpec(BaseModel):
    id: str
    category: Literal["blocky-3d"] = "blocky-3d"
    series: str = "IN THIS TOWN"
    episodeNumber: int = 1
    title: str
    channelHandle: str = "@longme179"
    showWatermark: bool = True
    fps: int = 30
    width: int = 1080
    height: int = 1920
    targetLufs: float = -10.0
    targetLra: float = 6.5
    tts: Blocky3DTtsConfig = Field(default_factory=Blocky3DTtsConfig)
    captionTheme: Blocky3DCaptionTheme = Field(default_factory=Blocky3DCaptionTheme)


def run_blocky3d_audio(
    spec: Blocky3DSpec,
    repo_root: Path,
    build_dir: Path,
    skip_tts: bool = False,
) -> dict[str, Any]:
    from .audio_ep01 import build_ep01_fifth_step_audio
    from .audio_ep02 import build_ep02_one_dollar_tag_audio
    from .audio_ep03 import build_ep03_hundred_words_audio

    registry: dict[int, Callable[[Blocky3DSpec, Path, Path, bool], dict[str, Any]]] = {
        1: build_ep01_fifth_step_audio,
        2: build_ep02_one_dollar_tag_audio,
        3: build_ep03_hundred_words_audio,
    }
    if spec.episodeNumber not in registry:
        raise ValueError(f"Unsupported blocky-3d episodeNumber={spec.episodeNumber}")
    return registry[spec.episodeNumber](spec, repo_root, build_dir, skip_tts)
