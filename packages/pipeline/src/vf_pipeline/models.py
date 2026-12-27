from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field


class TriggerAnchor(BaseModel):
    phrase: str
    occurrence: int = Field(default=1, ge=1)
    offsetSec: float = 0.0


class WordTimestamp(BaseModel):
    word: str
    start: float
    end: float
    confidence: float | None = None


class AudioCue(BaseModel):
    id: str
    sound: str
    trigger: TriggerAnchor | None = None
    atSec: float | None = None
    gainDb: float = 0.0
    distance: float = Field(default=0.0, ge=0.0, le=1.0)
    durationSec: float | None = None


class BgmSegment(BaseModel):
    id: str
    mood: Literal[
        "abyss-drone",
        "curious-pulse",
        "cold-war-tension",
        "silence",
        "dread-heartbeat",
        "climax-alarm",
        "false-relief",
        "dissonant-outro",
        "bitwonder-hook",
        "bitwonder-workshop",
        "bitwonder-dread",
        "bitwonder-arp-climb",
        "bitwonder-chord-drop",
        "bitwonder-outro",
        "platform-hook",
        "platform-rules",
        "platform-arrival",
        "platform-tension",
        "platform-reveal-drop",
        "platform-loop-outro",
        "dark-felt-piano",
        "dark-rules-pulse",
        "dark-cello-dread",
        "dark-twist-chord",
        "dark-loop-outro",
    ]
    startTrigger: TriggerAnchor | None = None
    startSec: float | None = None
    gainDb: float = -14.0
    fadeInSec: float = 0.6
    fadeOutSec: float = 0.6


class SceneDefinition(BaseModel):
    id: str
    archetype: Literal[
        "parallax-exterior",
        "dossier-card",
        "tactical-geo-map",
        "archive-flashback",
        "cutaway-stage",
        "action-insert",
        "editorial-lab",
        "subway-platform",
    ]
    startSec: float | None = None
    startTrigger: TriggerAnchor | None = None
    transitionIn: Literal["cut", "black-flash", "crossfade", "dip-to-black"] = "cut"
    props: dict[str, Any] = Field(default_factory=dict)


class TtsConfig(BaseModel):
    provider: Literal["kokoro", "qwen3", "voicestudio", "elevenlabs"] = "voicestudio"
    voice: str = "default"
    speed: float = 1.0
    modelId: str | None = None


class EpisodeManifest(BaseModel):
    id: str
    title: str
    subtitle: str | None = None
    channelHandle: str = "@longme179"
    theme: Literal[
        "dark-science",
        "folklore-horror",
        "historical-archive",
        "true-crime",
        "warm-editorial",
    ]
    mascotSkin: Literal[
        "deep-sea-researcher",
        "folklore-traveler",
        "arctic-expedition",
        "detective-archivist",
        "lab-engineer",
    ]
    fps: int = 60
    width: int = 1080
    height: int = 1920
    bpm: float = 114.0
    audioEngine: Literal["dsp", "midi-studio"] = "dsp"
    introLeadSec: float = 2.6
    outroTailSec: float = 3.0
    tts: TtsConfig = Field(default_factory=TtsConfig)
    scenes: list[SceneDefinition]
    bgmSegments: list[BgmSegment] = Field(default_factory=list)
    sfxCues: list[AudioCue] = Field(default_factory=list)


class ResolvedScene(BaseModel):
    id: str
    archetype: str
    startFrame: int
    endFrame: int
    durationInFrames: int
    transitionIn: str
    props: dict[str, Any]


class ResolvedEvent(BaseModel):
    id: str
    sound: str
    frame: int
    timeSec: float
    gainDb: float
    distance: float
    durationSec: float | None = None


class ResolvedTimeline(BaseModel):
    episodeId: str
    title: str
    channelHandle: str
    theme: str
    mascotSkin: str
    fps: int
    width: int
    height: int
    durationSec: float
    durationInFrames: int
    audioSrc: str
    words: list[WordTimestamp]
    scenes: list[ResolvedScene]
    events: list[ResolvedEvent]
