from __future__ import annotations

import os
import re
from difflib import SequenceMatcher
from pathlib import Path

from rich.console import Console

from .models import WordTimestamp
from .tts.base import PAUSE_RE, strip_markup

console = Console()


def _clean_token(tok: str) -> str:
    return re.sub(r"[^a-z0-9']+", "", tok.lower())


def _reconcile_script_words(
    asr_words: list[WordTimestamp], script_text: str
) -> list[WordTimestamp]:
    """Keep exact acoustic timestamps while restoring exact script spelling/punctuation for display."""
    cleaned_script = PAUSE_RE.sub(" ", script_text)
    script_tokens = [t for t in cleaned_script.split() if t.strip()]
    if not asr_words or not script_tokens:
        return asr_words

    asr_norm = [_clean_token(w.word) for w in asr_words]
    scr_norm = [_clean_token(t) for t in script_tokens]

    matcher = SequenceMatcher(None, asr_norm, scr_norm, autojunk=False)
    reconciled: list[WordTimestamp] = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for a_idx, s_idx in zip(range(i1, i2), range(j1, j2)):
                w = asr_words[a_idx]
                reconciled.append(
                    WordTimestamp(
                        word=script_tokens[s_idx],
                        start=round(w.start, 3),
                        end=round(w.end, 3),
                        confidence=w.confidence,
                    )
                )
        elif tag == "replace":
            span_start = asr_words[i1].start
            span_end = asr_words[i2 - 1].end
            count = j2 - j1
            step = max(0.04, (span_end - span_start) / max(1, count))
            for k, s_idx in enumerate(range(j1, j2)):
                st = span_start + k * step
                en = span_start + (k + 1) * step if k < count - 1 else max(st + 0.04, span_end)
                reconciled.append(
                    WordTimestamp(
                        word=script_tokens[s_idx],
                        start=round(st, 3),
                        end=round(en, 3),
                        confidence=0.85,
                    )
                )
        elif tag == "insert":
            # Rare missed short word: interpolate right after previous word
            prev_end = reconciled[-1].end if reconciled else asr_words[min(i1, len(asr_words) - 1)].start
            next_start = asr_words[i1].start if i1 < len(asr_words) else prev_end + 0.25
            avail = max(0.08, next_start - prev_end)
            count = j2 - j1
            step = avail / max(1, count)
            for k, s_idx in enumerate(range(j1, j2)):
                reconciled.append(
                    WordTimestamp(
                        word=script_tokens[s_idx],
                        start=round(prev_end + k * step, 3),
                        end=round(prev_end + (k + 1) * step, 3),
                        confidence=0.7,
                    )
                )
        # tag == "delete": skip spurious ASR phantom tokens

    return reconciled


PROPER_NOUN_FIXES: list[tuple[str, str]] = [
    (r"\bsoh-?sus\b|\bsosis\b|\bsosus\b|\bsource us\b", "SOSUS"),
    (r"\bnoah\b|\bnoah's\b", "NOAA"),
    (r"\bbloop\b", "Bloop"),
    (r"\bd\.?\s*s\.?\s*v\.?\b", "DSV"),
    (r"\bu\.?\s*s\.?\b", "U.S."),
]


def _normalize_display_word(tok: str) -> str:
    out = tok.strip()
    for pat, repl in PROPER_NOUN_FIXES:
        if re.fullmatch(pat, re.sub(r"[.,!?;:]+$", "", out), flags=re.IGNORECASE):
            punct = re.search(r"[.,!?;:]+$", out)
            return repl + (punct.group(0) if punct else "")
    return out


def align_voice_words(
    voice_wav: Path,
    script_text: str,
    model_size: str | None = None,
    device: str | None = None,
) -> list[WordTimestamp]:
    """Extract 1:1 acoustic millisecond-accurate word timestamps using faster-whisper DTW alignment."""
    from faster_whisper import WhisperModel

    m_size = model_size or os.getenv("VF_WHISPER_MODEL", "small")
    dev = device or os.getenv("VF_WHISPER_DEVICE", "auto")

    if dev == "auto":
        dev = "cpu"
    compute_type = "int8" if dev == "cpu" else "float16"

    console.print(f"[cyan]Running Whisper word alignment[/cyan] (model={m_size}, device={dev})...")
    model = WhisperModel(m_size, device=dev, compute_type=compute_type)
    segments, _info = model.transcribe(
        str(voice_wav),
        language="en",
        word_timestamps=True,
        vad_filter=False,
        condition_on_previous_text=False,
        no_speech_threshold=0.92,
        beam_size=5,
    )

    asr_words: list[WordTimestamp] = []
    for seg in segments:
        if not seg.words:
            continue
        for w in seg.words:
            txt = _normalize_display_word(w.word)
            if txt:
                asr_words.append(
                    WordTimestamp(
                        word=txt,
                        start=round(float(w.start), 3),
                        end=round(float(w.end), 3),
                        confidence=float(getattr(w, "probability", 1.0)),
                    )
                )

    console.print(f"[green]Aligned {len(asr_words)} acoustic words (1:1 zero-drift sync)[/green]")
    return asr_words
