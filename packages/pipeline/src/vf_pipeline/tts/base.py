from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf

PAUSE_RE = re.compile(r"\[PAUSE:([0-9]+(?:\.[0-9]+)?)\]", re.IGNORECASE)
TONE_RE = re.compile(r"\[TONE:([a-zA-Z0-9_\-]+)\]", re.IGNORECASE)
YEAR_RE = re.compile(r"\b(19[0-9]{2}|20[0-2][0-9])\b")

TONE_INSTRUCTIONS: dict[str, str] = {
    "curious": "Speak in a crisp, engaging, curious British documentary storyteller tone.",
    "eerie": "Speak slightly slower with quiet, growing suspense and subtle unease.",
    "whisper": "Speak in a hushed, tense, intimate low voice with suspenseful pauses.",
    "revelation": "Speak with bright, clear, excited scientific realization and energy.",
    "playful_eerie": "Speak with a calm, knowing, subtly chilling delivery.",
}


@dataclass
class ScriptSegment:
    kind: str  # "speech" | "pause"
    text: str = ""
    pause_sec: float = 0.0
    tone: str = "curious"


def strip_markup(script_text: str) -> str:
    return TONE_RE.sub("", PAUSE_RE.sub(" ", script_text))


def parse_script_segments(script_text: str) -> list[ScriptSegment]:
    """Parse script.txt into ordered speech chunks (with optional [TONE:...]) and explicit [PAUSE:X.X] silences."""
    segments: list[ScriptSegment] = []
    current_tone = "curious"
    pos = 0

    def _emit_text(chunk_str: str) -> None:
        nonlocal current_tone
        # Split by [TONE:...] inside chunk
        t_pos = 0
        for tm in TONE_RE.finditer(chunk_str):
            sub = chunk_str[t_pos : tm.start()].strip()
            if sub:
                paras = [p for p in re.split(r"\n\s*\n", sub) if p.strip()]
                for pi, para in enumerate(paras):
                    clean = " ".join(para.split()).strip()
                    if clean:
                        segments.append(ScriptSegment(kind="speech", text=clean, tone=current_tone))
                        if pi < len(paras) - 1:
                            segments.append(ScriptSegment(kind="pause", pause_sec=0.22))
            current_tone = tm.group(1).lower()
            t_pos = tm.end()
        rem = chunk_str[t_pos:].strip()
        if rem:
            paras = [p for p in re.split(r"\n\s*\n", rem) if p.strip()]
            for pi, para in enumerate(paras):
                clean = " ".join(para.split()).strip()
                if clean:
                    segments.append(ScriptSegment(kind="speech", text=clean, tone=current_tone))
                    if pi < len(paras) - 1:
                        segments.append(ScriptSegment(kind="pause", pause_sec=0.22))

    for match in PAUSE_RE.finditer(script_text):
        _emit_text(script_text[pos : match.start()])
        segments.append(ScriptSegment(kind="pause", pause_sec=float(match.group(1))))
        pos = match.end()

    _emit_text(script_text[pos:])

    if segments and segments[-1].kind == "pause" and segments[-1].pause_sec == 0.22:
        segments.pop()
    return segments


YEAR_RE = re.compile(r"\b(19[0-9]{2}|20[0-2][0-9])\b")

_ONES = ["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
_TEENS = ["ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]


def _two_digit(n: int) -> str:
    if n < 10:
        return f"oh {_ONES[n]}" if n > 0 else "hundred"
    if n < 20:
        return _TEENS[n - 10]
    t, o = divmod(n, 10)
    return f"{_TENS[t]}-{_ONES[o]}" if o else _TENS[t]


def normalize_for_tts(text: str) -> str:
    """Make Kokoro pronounce 4-digit years naturally (1997 -> nineteen ninety-seven, 2005 -> two thousand five)."""
    def _rep_year(m: re.Match[str]) -> str:
        y = int(m.group(1))
        if 2000 <= y <= 2009:
            return "two thousand" if y == 2000 else f"two thousand {_ONES[y - 2000]}"
        hi, lo = divmod(y, 100)
        hi_s = _two_digit(hi)
        if lo == 0:
            return f"{hi_s} hundred"
        return f"{hi_s} {_two_digit(lo)}"

    out = YEAR_RE.sub(_rep_year, text)
    out = out.replace("DSV-7", "D S V seven").replace("DSV-Seven", "D S V seven")
    out = out.replace("NOAA", "Noah").replace("SOSUS", "Soh-sus")
    return out


class TtsProvider(ABC):
    @abstractmethod
    def synthesize_chunk(
        self, text: str, voice: str, speed: float, tone: str = "curious"
    ) -> tuple[np.ndarray, int]:
        """Return mono float32 audio array and sample rate."""

    def render_script(
        self,
        script_text: str,
        out_wav: Path,
        voice: str,
        speed: float = 0.95,
        intro_lead_sec: float = 2.6,
        outro_tail_sec: float = 3.0,
        target_sr: int = 44100,
    ) -> float:
        """Synthesize full narration with intro lead, explicit pauses, and outro tail."""
        from scipy.signal import resample_poly
        from math import gcd

        segments = parse_script_segments(script_text)
        pieces: list[np.ndarray] = []

        if intro_lead_sec > 0:
            pieces.append(np.zeros(int(intro_lead_sec * target_sr), dtype=np.float32))

        for seg in segments:
            if seg.kind == "pause":
                pieces.append(np.zeros(int(seg.pause_sec * target_sr), dtype=np.float32))
            else:
                audio, sr = self.synthesize_chunk(
                    normalize_for_tts(seg.text), voice=voice, speed=speed, tone=seg.tone
                )
                audio = np.asarray(audio, dtype=np.float32)
                if audio.ndim > 1:
                    audio = audio.mean(axis=1)
                if sr != target_sr:
                    g = gcd(sr, target_sr)
                    audio = resample_poly(audio, target_sr // g, sr // g).astype(np.float32)
                # Gentle 8ms edge fade to guarantee zero clicks
                fade_n = min(int(0.008 * target_sr), len(audio) // 4)
                if fade_n > 1:
                    ramp = np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
                    audio[:fade_n] *= ramp
                    audio[-fade_n:] *= ramp[::-1]
                pieces.append(audio)

        if outro_tail_sec > 0:
            pieces.append(np.zeros(int(outro_tail_sec * target_sr), dtype=np.float32))

        full = np.concatenate(pieces) if pieces else np.zeros(target_sr, dtype=np.float32)
        # Peak normalize cleanly to -1.5 dBFS before mastering
        peak = float(np.max(np.abs(full))) if len(full) else 0.0
        if peak > 1e-6:
            full = full * (0.84 / peak)

        out_wav.parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(out_wav), full, target_sr, subtype="PCM_16")
        return len(full) / float(target_sr)
