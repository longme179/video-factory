from __future__ import annotations

"""
Measured Viral Voice Presets for "IN THIS TOWN" & Roblox Shorts
(distilled from laSenu/roblox-in-this-town viral_patterns.md, roblox-reels-skill, and town-story-engine).

Measured viral hit baseline (Nov–Dec 2026):
  - Lively high-pitched storyteller: 3.5–4.7 words/sec, max pause <= 0.22–0.8s, median pitch 170–213 Hz.
  - Classic deadpan eerie narrator:  ~3.0–3.4 words/sec, crisp British/flat baritone ~105–120 Hz.
"""

from dataclasses import dataclass
import numpy as np
from pedalboard import (
    Compressor,
    Distortion,
    HighpassFilter,
    Limiter,
    PeakFilter,
    Pedalboard,
    PitchShift,
)


@dataclass(frozen=True)
class RobloxVoicePreset:
    name: str
    provider: str
    voice: str
    speed: float
    pitch_semitones: float
    target_pitch_hz: str
    target_wps: str
    highpass_hz: float
    presence_hz: float
    presence_db: float
    warmth_hz: float
    warmth_db: float
    description: str


ROBLOX_VOICE_PRESETS: dict[str, RobloxVoicePreset] = {
    # Authentic viral "In this town..." high-pitched energetic young-male storyteller (~168-182 Hz, ~4.0 WPS)
    "viral_high_male": RobloxVoicePreset(
        name="viral_high_male",
        provider="kokoro",
        voice="am_puck",
        speed=1.20,
        pitch_semitones=5.2,
        target_pitch_hz="168-185 Hz",
        target_wps="3.8-4.4 wps",
        highpass_hz=115.0,
        presence_hz=3600.0,
        presence_db=2.6,
        warmth_hz=270.0,
        warmth_db=1.0,
        description="Authentic viral high-pitched lively young-male 'In this town...' Roblox storyteller (calibrated near laSenu 170-213 Hz target without chipmunk artifacts).",
    ),
    # Crisp energetic bright female storyteller from roblox-reels-skill (~195-213 Hz, ~4.1 WPS)
    "viral_high_female": RobloxVoicePreset(
        name="viral_high_female",
        provider="kokoro",
        voice="af_heart",
        speed=1.25,
        pitch_semitones=0.6,
        target_pitch_hz="195-213 Hz",
        target_wps="3.9-4.5 wps",
        highpass_hz=115.0,
        presence_hz=3800.0,
        presence_db=2.4,
        warmth_hz=280.0,
        warmth_db=1.0,
        description="Bright high-energy viral storyteller matching roblox-reels-skill (Kokoro af_heart @ 1.25x).",
    ),
    # Fast high-pitched comedic chaos voice (~210 Hz, ultra-snappy ~4.4 WPS for meme/slapstick shorts)
    "viral_hyper_comic": RobloxVoicePreset(
        name="viral_hyper_comic",
        provider="kokoro",
        voice="am_puck",
        speed=1.28,
        pitch_semitones=4.2,
        target_pitch_hz="205-225 Hz",
        target_wps="4.2-4.7 wps",
        highpass_hz=125.0,
        presence_hz=4000.0,
        presence_db=3.0,
        warmth_hz=290.0,
        warmth_db=0.8,
        description="High-pitched snappy comedic chaos narrator for absurdist Roblox Shorts.",
    ),
    # Classic deadpan horror narrator (used in Episode 01 "The Fifth Step" & Episode 02)
    "deadpan_british": RobloxVoicePreset(
        name="deadpan_british",
        provider="kokoro",
        voice="bm_george",
        speed=1.08,
        pitch_semitones=-0.55,
        target_pitch_hz="105-120 Hz",
        target_wps="3.0-3.5 wps",
        highpass_hz=78.0,
        presence_hz=3100.0,
        presence_db=1.9,
        warmth_hz=180.0,
        warmth_db=2.1,
        description="Calm, matter-of-fact British deadpan narrator for eerie/horror rule-worlds.",
    ),
}


def process_roblox_voice(mono: np.ndarray, sr: int = 48000, preset_name: str = "viral_high_male") -> np.ndarray:
    """Apply measured pitch shift, punchy mobile presence EQ, and broadcast compression for Roblox Shorts."""
    p = ROBLOX_VOICE_PRESETS.get(preset_name, ROBLOX_VOICE_PRESETS["viral_high_male"])
    chain = [
        HighpassFilter(cutoff_frequency_hz=p.highpass_hz),
    ]
    if abs(p.pitch_semitones) > 0.01:
        chain.append(PitchShift(semitones=p.pitch_semitones))
    chain.extend([
        PeakFilter(cutoff_frequency_hz=p.warmth_hz, gain_db=p.warmth_db, q=0.9),
        PeakFilter(cutoff_frequency_hz=p.presence_hz, gain_db=p.presence_db, q=1.1),
        Compressor(threshold_db=-20.0, ratio=3.4, attack_ms=5.0, release_ms=85.0),
        Distortion(drive_db=1.2),
        Compressor(threshold_db=-11.0, ratio=2.6, attack_ms=3.5, release_ms=55.0),
        Limiter(threshold_db=-1.0, release_ms=50.0),
    ])
    board = Pedalboard(chain)
    out = board(mono[None, :], sr)[0].astype(np.float32)
    active = out[np.abs(out) > 0.015]
    if len(active) > 500:
        rms = float(np.sqrt(np.mean(active ** 2)) + 1e-9)
        out *= min(3.2, (10.0 ** (-14.0 / 20.0)) / rms)
    return out
