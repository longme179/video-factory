from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

from ..align import align_voice_words
from ..models import WordTimestamp
from ..tts import create_tts_provider
from . import WealthSpec
from .wealth_dsp import build_wealth_hybrid_master

# Surgical ~118-word British documentary script with deliberate ASMR breathing windows for the Swiss Money Machine!
SCRIPT_FIN001 = """Put ten thousand dollars in cash, and thirty years later, more than half of it quietly vanishes.
[PAUSE:3.2]
The number on your bank statement never changes. It still reads ten thousand.
[PAUSE:2.4]
Watch the first ten years. Both vaults look almost identical. That quiet illusion is why most people never move their money.
[PAUSE:3.6]
By year twenty, three point two percent inflation has silently burned nearly half your purchasing power away.
[PAUSE:2.8]
Meanwhile, on the right, your interest begins earning interest of its own.
[PAUSE:5.2]
After thirty years, your cash buys just three thousand eight hundred eighty seven dollars.
[PAUSE:0.9]
The turbine? Over one hundred thousand dollars — thirty nine thousand in real purchasing power. Ten times the wealth, from a single decision.
"""


def _find_phrase_time(words: list[WordTimestamp], phrase: str, default_sec: float) -> float:
    tokens = [w.strip(".,!?;:\"'—-").lower() for w in phrase.split() if w.strip()]
    if not tokens:
        return default_sec
    norm_words = [w.word.strip(".,!?;:\"'—-").lower() for w in words]
    for i in range(len(norm_words) - len(tokens) + 1):
        if norm_words[i : i + len(tokens)] == tokens:
            return float(words[i].start)
    return default_sec


def build_inflation_vs_compound(
    spec: WealthSpec,
    repo_root: Path,
    build_dir: Path,
    skip_tts: bool = False,
) -> dict[str, Any]:
    """
    Category 3 Pilot #1: 'Why Saving $10,000 Quietly Destroys Half Your Money'
    Exact math: $10,000 over 30 years @ 3.2% inflation vs 8.0% compounding.
      - Cash Real Value:     $10,000 / 1.032^30 = $3,887  (-61.1%)
      - Compound Nominal:    $10,000 * 1.08^30  = $100,627
      - Compound Real Value: $100,627 / 1.032^30 = $39,113 (10.06x real wealth gap!)
    """
    build_dir.mkdir(parents=True, exist_ok=True)
    voice_wav = build_dir / "voice.wav"
    words_json = build_dir / "words.json"

    if not skip_tts or not voice_wav.exists() or not words_json.exists():
        tts = create_tts_provider(spec.tts.provider, repo_root=repo_root)
        duration_sec = tts.render_script(
            script_text=SCRIPT_FIN001,
            out_wav=voice_wav,
            voice=spec.tts.voice,
            speed=spec.tts.speed,
            intro_lead_sec=1.1,
            outro_tail_sec=3.6,
        )
        words = align_voice_words(voice_wav, SCRIPT_FIN001)
        words_json.write_text(json.dumps([w.model_dump() for w in words], indent=2), encoding="utf-8")
    else:
        duration_sec = float(sf.info(str(voice_wav)).duration)
        words = [WordTimestamp.model_validate(x) for x in json.loads(words_json.read_text(encoding="utf-8"))]

    # Guarantee safely > 62.5s for TikTok Creator Rewards eligibility!
    duration_sec = max(duration_sec, 65.0)
    fps = int(spec.fps)
    n_frames = int(round(duration_sec * fps))

    principal = float(spec.params.get("principal", 10000.0))
    total_years = int(spec.params.get("years", 30))
    inf_rate = float(spec.params.get("inflationRate", 0.032))
    comp_rate = float(spec.params.get("compoundRate", 0.08))

    # Anchor simulation years directly to spoken narrative beats (0.000ms Audio-First sync!)
    t_start_sim = _find_phrase_time(words, "the number on", 6.5) - 1.4
    t_y10 = _find_phrase_time(words, "first ten years", 18.0) + 1.2
    t_y20 = _find_phrase_time(words, "year twenty", 32.0) + 0.6
    t_y22_hockey = _find_phrase_time(words, "interest of its own", 43.0) + 0.4
    t_y30 = _find_phrase_time(words, "after thirty years", 51.0) - 0.3
    t_cta = _find_phrase_time(words, "ten times", duration_sec - 9.0) + 1.2

    # Ensure strictly monotonic anchor knots
    t_start_sim = max(3.5, t_start_sim)
    t_y10 = max(t_start_sim + 8.0, t_y10)
    t_y20 = max(t_y10 + 10.0, t_y20)
    t_y22_hockey = max(t_y20 + 5.0, min(t_y30 - 3.5, t_y22_hockey))
    t_y30 = max(t_y22_hockey + 4.0, min(duration_sec - 10.5, t_y30))
    t_cta = max(t_y30 + 5.5, min(duration_sec - 5.5, t_cta))

    year_knots_t = [0.0, t_start_sim, t_y10, t_y20, t_y22_hockey, t_y30, duration_sec]
    year_knots_y = [0.0, 0.0, 10.0, 20.0, 22.0, float(total_years), float(total_years)]

    # Generate synchronized coin drop & cascade events (for BOTH Audio Sonification AND Remotion 2D Physics!)
    coin_events: list[dict[str, Any]] = []
    # 1. Cold open (0.25s – 3.4s): 48 minted principal tokens pour cleanly into BOTH vaults
    for k in range(48):
        ts = 0.25 + k * 0.062
        chamber = "L" if k % 2 == 0 else "R"
        coin_events.append({
            "tSec": round(ts, 4),
            "chamber": chamber,
            "kind": "principal",
            "prog": round(k / 48.0, 3),
            "seed": 100 + k,
        })

    # 2. Years 1 -> 30: Split-flap clack every integer year + spawning emerald interest coins & left ash embers!
    flap_times: list[float] = []
    prev_yr = 0
    for f_i in range(n_frames):
        ts = f_i / fps
        yr_f = float(np.interp(ts, year_knots_t, year_knots_y))
        yr_int = int(math.floor(yr_f))
        if yr_int > prev_yr and yr_int <= total_years:
            flap_times.append(round(ts, 4))
            prog = yr_int / float(total_years)
            # Left chamber inflation ash erosion pulse
            coin_events.append({
                "tSec": round(ts + 0.06, 4),
                "chamber": "L",
                "kind": "ash",
                "prog": round(prog, 3),
                "seed": 300 + yr_int,
            })
            # Right chamber emerald compound interest coins (scales exponentially from 1 coin/yr -> 7 coins/yr!)
            n_spawn = max(1, int(round(1.0 + 6.0 * (prog ** 2.1))))
            for s in range(n_spawn):
                coin_events.append({
                    "tSec": round(ts + 0.04 + s * 0.075, 4),
                    "chamber": "R",
                    "kind": "interest",
                    "prog": round(min(1.0, prog + s * 0.02), 3),
                    "seed": 1000 + yr_int * 20 + s,
                })
            prev_yr = yr_int

    coin_events.sort(key=lambda e: e["tSec"])

    milestone_times = {
        "simStart": t_start_sim,
        "year10": t_y10,
        "year20": t_y20,
        "hockey": t_y22_hockey,
        "year30": t_y30,
        "cta": t_cta,
    }

    # Build Hybrid Audio Master (-10.5 LUFS)
    build_wealth_hybrid_master(
        voice_wav=voice_wav,
        duration_sec=duration_sec,
        coin_events=coin_events,
        flap_times=flap_times,
        milestone_times=milestone_times,
        build_dir=build_dir,
        target_lufs=spec.targetLufs,
        target_lra=spec.targetLra,
    )

    # Export 60fps deterministic telemetry frames
    frames_telemetry: list[dict[str, Any]] = []
    gear_angle = 0.0
    for f_i in range(n_frames):
        ts = f_i / fps
        yr_f = float(np.interp(ts, year_knots_t, year_knots_y))
        cash_nom = principal
        cash_real = principal / ((1.0 + inf_rate) ** yr_f)
        comp_nom = principal * ((1.0 + comp_rate) ** yr_f)
        comp_real = comp_nom / ((1.0 + inf_rate) ** yr_f)
        ratio_x = comp_real / max(1.0, cash_real)

        # Swiss turbine gear accelerates proportionally to annual interest velocity!
        annual_gain_rate = (comp_nom * comp_rate) / principal
        gear_deg_per_frame = 0.65 + annual_gain_rate * 4.2 if ts >= t_start_sim else 0.4
        gear_angle = (gear_angle + gear_deg_per_frame) % 360.0

        # Left inflation furnace glow intensity (0 -> 1)
        furnace = float(np.clip((yr_f - 2.0) / 24.0, 0.0, 1.0))

        if ts < t_start_sim:
            phase = "deposit"
        elif ts < t_y20:
            phase = "illusion"
        elif ts < t_y30:
            phase = "hockey-stick"
        elif ts < t_cta:
            phase = "verdict"
        else:
            phase = "cta"

        frames_telemetry.append({
            "p": phase,
            "y": round(yr_f, 2),
            "cn": round(cash_nom),
            "cr": round(cash_real),
            "kn": round(comp_nom),
            "kr": round(comp_real),
            "rx": round(ratio_x, 2),
            "ga": round(gear_angle, 1),
            "fh": round(furnace, 3),
        })

    # Pre-compute annual chart curve points (years 0..30) for crisp vector SVG path
    annual_curve = [
        {
            "year": yr,
            "cashReal": round(principal / ((1.0 + inf_rate) ** yr)),
            "compNom": round(principal * ((1.0 + comp_rate) ** yr)),
            "compReal": round((principal * ((1.0 + comp_rate) ** yr)) / ((1.0 + inf_rate) ** yr)),
        }
        for yr in range(total_years + 1)
    ]

    return {
        "episodeId": spec.id,
        "category": "wealth-machine",
        "experiment": spec.experiment,
        "title": spec.title,
        "hookHeader": spec.hookHeader,
        "ctaLabel": spec.ctaLabel,
        "channelHandle": spec.channelHandle,
        "fps": fps,
        "width": spec.width,
        "height": spec.height,
        "durationSec": round(duration_sec, 3),
        "durationInFrames": n_frames,
        "audioSrc": "active_wealth/master_audio.mp3",
        "principal": principal,
        "totalYears": total_years,
        "inflationRate": inf_rate,
        "compoundRate": comp_rate,
        "milestones": {k: round(v, 3) for k, v in milestone_times.items()},
        "words": [w.model_dump() for w in words],
        "coinEvents": coin_events,
        "annualCurve": annual_curve,
        "frames": frames_telemetry,
    }
