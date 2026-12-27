from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Literal

from pydantic import BaseModel, Field


class WealthTtsConfig(BaseModel):
    provider: str = "kokoro"
    voice: str = "bm_george"
    speed: float = 0.96


class WealthSpec(BaseModel):
    id: str
    category: Literal["wealth-machine"] = "wealth-machine"
    experiment: str
    title: str
    hookHeader: str = "$10,000 · 30 YEARS"
    ctaLabel: str = "RUN YOUR OWN NUMBERS · LINK IN BIO"
    channelHandle: str = "@longme179"
    fps: int = 60
    width: int = 1080
    height: int = 1920
    targetLufs: float = -10.5
    targetLra: float = 5.5
    thumbnailSec: float = 54.5
    tts: WealthTtsConfig = Field(default_factory=WealthTtsConfig)
    params: dict[str, Any] = Field(default_factory=dict)


def run_wealth_experiment(spec: WealthSpec, repo_root: Path, build_dir: Path, skip_tts: bool = False) -> dict[str, Any]:
    from .fin001_inflation_vs_compound import build_inflation_vs_compound

    registry: dict[str, Callable[[WealthSpec, Path, Path, bool], dict[str, Any]]] = {
        "inflation-vs-compound": build_inflation_vs_compound,
    }
    if spec.experiment not in registry:
        raise ValueError(f"Unknown wealth experiment '{spec.experiment}'. Available: {sorted(registry.keys())}")
    return registry[spec.experiment](spec, repo_root, build_dir, skip_tts)
