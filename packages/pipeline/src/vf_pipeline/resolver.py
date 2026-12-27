from __future__ import annotations

import copy
import math
import re
from typing import Any

from rich.console import Console

from .models import (
    BgmSegment,
    EpisodeManifest,
    ResolvedEvent,
    ResolvedScene,
    ResolvedTimeline,
    TriggerAnchor,
    WordTimestamp,
)

console = Console()


_NUM_MAP = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10",
}


def _norm(s: str) -> str:
    clean = re.sub(r"[^a-z0-9']+", "", s.lower())
    return _NUM_MAP.get(clean, clean)


def find_trigger_time(anchor: TriggerAnchor, words: list[WordTimestamp]) -> float:
    """Resolve a TriggerAnchor phrase against Whisper word timestamps."""
    target_tokens = [_norm(t) for t in anchor.phrase.split() if _norm(t)]
    if not target_tokens or not words:
        return max(0.0, anchor.offsetSec)

    word_norms = [_norm(w.word) for w in words]
    n = len(target_tokens)
    matches: list[float] = []

    for i in range(0, len(word_norms) - n + 1):
        if word_norms[i : i + n] == target_tokens:
            matches.append(words[i].start)

    # Relaxed substring fallback if exact token sequence wasn't matched (e.g., hyphenated numbers)
    if not matches:
        joined_target = "".join(target_tokens)
        for i in range(len(word_norms)):
            window = "".join(word_norms[i : i + n + 1])
            if joined_target in window:
                matches.append(words[i].start)

    if not matches:
        console.print(
            f"[yellow]Warning:[/yellow] Trigger phrase '{anchor.phrase}' not found in transcript; defaulting to 0.0s"
        )
        return max(0.0, anchor.offsetSec)

    idx = min(anchor.occurrence - 1, len(matches) - 1)
    return max(0.0, matches[idx] + anchor.offsetSec)


def _resolve_nested_props(props: dict[str, Any], words: list[WordTimestamp], scene_start_sec: float, fps: int) -> dict[str, Any]:
    """Resolve optional nested trigger fields (e.g., beats[], cues[], transitionToTrigger) into localFrame."""
    out = copy.deepcopy(props)

    if "transitionTrigger" in out and isinstance(out["transitionTrigger"], dict):
        anchor = TriggerAnchor.model_validate(out["transitionTrigger"])
        t = find_trigger_time(anchor, words)
        out["transitionLocalFrame"] = max(0, int(round((t - scene_start_sec) * fps)))

    if "switchFlipTrigger" in out and isinstance(out["switchFlipTrigger"], dict):
        anchor = TriggerAnchor.model_validate(out["switchFlipTrigger"])
        t = find_trigger_time(anchor, words)
        out["switchFlipLocalFrame"] = max(0, int(round((t - scene_start_sec) * fps)))

    if "beats" in out and isinstance(out["beats"], list):
        for beat in out["beats"]:
            if isinstance(beat, dict) and "startTrigger" in beat and beat["startTrigger"]:
                anchor = TriggerAnchor.model_validate(beat["startTrigger"])
                t = find_trigger_time(anchor, words)
                beat["localStartFrame"] = max(0, int(round((t - scene_start_sec) * fps)))

    if "actionCues" in out and isinstance(out["actionCues"], list):
        for cue in out["actionCues"]:
            if isinstance(cue, dict) and "trigger" in cue and cue["trigger"]:
                anchor = TriggerAnchor.model_validate(cue["trigger"])
                t = find_trigger_time(anchor, words)
                cue["localFrame"] = max(0, int(round((t - scene_start_sec) * fps)))

    return out


def resolve_episode_timeline(
    manifest: EpisodeManifest,
    words: list[WordTimestamp],
    duration_sec: float,
    audio_public_src: str,
) -> tuple[ResolvedTimeline, list[tuple[BgmSegment, float, float]]]:
    fps = manifest.fps
    total_frames = int(math.ceil(duration_sec * fps))

    # 1. Resolve scene start times
    scene_starts: list[tuple[float, int]] = []
    for i, sc in enumerate(manifest.scenes):
        if sc.startSec is not None:
            t = sc.startSec
        elif sc.startTrigger is not None:
            t = find_trigger_time(sc.startTrigger, words)
        else:
            t = 0.0 if i == 0 else scene_starts[-1][0] + 5.0
        scene_starts.append((t, i))

    # Enforce monotonic start frames starting at 0
    resolved_scenes: list[ResolvedScene] = []
    for idx, (t_start, orig_i) in enumerate(scene_starts):
        sc = manifest.scenes[orig_i]
        sf = 0 if idx == 0 else max(resolved_scenes[-1].startFrame + 15, int(round(t_start * fps)))
        resolved_scenes.append(
            ResolvedScene(
                id=sc.id,
                archetype=sc.archetype,
                startFrame=sf,
                endFrame=total_frames,  # backfilled below
                durationInFrames=max(1, total_frames - sf),
                transitionIn=sc.transitionIn,
                props=_resolve_nested_props(sc.props, words, sf / float(fps), fps),
            )
        )

    for idx in range(len(resolved_scenes) - 1):
        nxt_start = resolved_scenes[idx + 1].startFrame
        resolved_scenes[idx].endFrame = nxt_start
        resolved_scenes[idx].durationInFrames = max(1, nxt_start - resolved_scenes[idx].startFrame)

    if resolved_scenes:
        last = resolved_scenes[-1]
        last.endFrame = total_frames
        last.durationInFrames = max(1, total_frames - last.startFrame)

    # 2. Resolve SFX events
    resolved_events: list[ResolvedEvent] = []
    for cue in manifest.sfxCues:
        if cue.atSec is not None:
            t = cue.atSec
        elif cue.trigger is not None:
            t = find_trigger_time(cue.trigger, words)
        else:
            t = 0.0
        t = max(0.0, min(duration_sec - 0.05, t))
        resolved_events.append(
            ResolvedEvent(
                id=cue.id,
                sound=cue.sound,
                frame=int(round(t * fps)),
                timeSec=round(t, 3),
                gainDb=cue.gainDb,
                distance=cue.distance,
                durationSec=cue.durationSec,
            )
        )
    resolved_events.sort(key=lambda e: e.frame)

    # 3. Resolve BGM mood segments
    bgm_starts: list[tuple[BgmSegment, float]] = []
    for idx, seg in enumerate(manifest.bgmSegments):
        if seg.startSec is not None:
            t = seg.startSec
        elif seg.startTrigger is not None:
            t = find_trigger_time(seg.startTrigger, words)
        else:
            t = 0.0
        bgm_starts.append((seg, max(0.0, t)))

    bgm_resolved: list[tuple[BgmSegment, float, float]] = []
    for idx, (seg, st) in enumerate(bgm_starts):
        en = bgm_starts[idx + 1][1] if idx + 1 < len(bgm_starts) else duration_sec
        if en > st:
            bgm_resolved.append((seg, st, en))

    timeline = ResolvedTimeline(
        episodeId=manifest.id,
        title=manifest.title,
        channelHandle=manifest.channelHandle,
        theme=manifest.theme,
        mascotSkin=manifest.mascotSkin,
        fps=fps,
        width=manifest.width,
        height=manifest.height,
        durationSec=round(duration_sec, 3),
        durationInFrames=total_frames,
        audioSrc=audio_public_src,
        words=words,
        scenes=resolved_scenes,
        events=resolved_events,
    )
    return timeline, bgm_resolved
