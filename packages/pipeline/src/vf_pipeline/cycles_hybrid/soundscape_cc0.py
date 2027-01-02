"""100% real community-recorded Public Domain / CC0 Foley soundscape mixer for the
42-second unhurried Midnight Sảnh B -> Underground Poolrooms descent.

Design philosophy (Quiet Liminal / A24 Cinema — NO loudnorm pumping, NO room-tone bed):
- Pure dead silence between events in midnight Sảnh B — zero background room-tone bed.
- EVERY SINGLE FOOTSTEP is an individual crisp studio USC CC0 recording sliced cleanly
  with `-ss` before `-i` + `asetpts=PTS-STARTPTS` (normalized per step) and locked 1:1 to
  `STEP_EVENTS_42S` (~ -20 to -16 dBFS peaks, intimate and grounded, never stompy).
- At 20.80s, ONE unmistakable metallic drop (`metal_bucket_drop.wav`, low-passed to sound
  downstairs in `xuống nhà xe` with concrete stairwell tail) breaks the hush (~ -7 dBFS peak),
  followed by 3.5+ seconds of chilling stillness (0 footsteps, zero compressor pumping).
- Descending into the Poolrooms (31.5-42.0s), crystalline echoing water drips from a real
  abandoned building (`abandoned_building_drips_pd.wav`) float over a whisper-soft still-water
  shimmer (~ -42 dBFS) — serene, hollow, and eerie instead of roaring surf.
"""

from __future__ import annotations

import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np

from .pacing_42s import CLATTER_TIME_S, DURATION_42S, STEP_EVENTS_42S

VF_ROOT = Path(__file__).resolve().parents[5]
SFX_DIR = VF_ROOT / "assets" / "audio" / "community_cc0"

# Verified crisp isolated single-step peak timestamps inside the studio USC CC0 recordings
TILE_HIT_TIMES = [1.570, 2.430, 3.250, 4.040, 4.800, 5.570, 6.310, 7.050]
STAIR_HIT_TIMES = [1.500, 2.480, 5.740, 6.780, 7.800, 9.880]


def _wav_peak_linear(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        raw = w.readframes(w.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    return float(np.max(np.abs(arr))) if arr.size else 0.0


def _extract_single_steps(cache_dir: Path) -> tuple[list[Path], list[Path]]:
    """Slice crisp individual real CC0 single footsteps (with -ss BEFORE -i + PTS reset)
    and normalize each step to a consistent natural peak (-14 dBFS = 0.20 linear)."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    tile_src = SFX_DIR / "footsteps_hard_tile.wav"
    stair_src = SFX_DIR / "footsteps_stairs.wav"
    tile_clips: list[Path] = []
    stair_clips: list[Path] = []
    target_peak = 0.20  # -14 dBFS per normalized studio step

    def _slice_one(src: Path, t_pk: float, dur: float, dst: Path, lp_hz: int) -> None:
        if dst.exists() and _wav_peak_linear(dst) > 0.05:
            return
        st = max(0.0, t_pk - 0.065)
        tmp = dst.with_name(dst.stem + "_raw.wav")
        fade_out_st = max(0.08, dur - 0.14)
        subprocess.run([
            "ffmpeg", "-y", "-v", "error",
            "-ss", f"{st:.3f}", "-t", f"{dur:.3f}", "-i", str(src),
            "-af", f"asetpts=PTS-STARTPTS,highpass=f=85,lowpass=f={lp_hz},"
                   f"afade=t=in:st=0:d=0.012,afade=t=out:st={fade_out_st:.3f}:d=0.14",
            "-ar", "48000", "-ac", "2", str(tmp),
        ], check=True)
        pk = _wav_peak_linear(tmp)
        if pk < 1e-4:
            raise RuntimeError(f"Sliced footstep {dst.name} from {src.name}@{t_pk}s was silent!")
        gain = min(8.0, target_peak / pk)
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-i", str(tmp),
            "-af", f"volume={gain:.4f}",
            "-ar", "48000", "-ac", "2", str(dst),
        ], check=True)
        tmp.unlink(missing_ok=True)

    for i, t_pk in enumerate(TILE_HIT_TIMES):
        dst = cache_dir / f"tile_step_{i:02d}.wav"
        _slice_one(tile_src, t_pk, 0.42, dst, lp_hz=4600)
        tile_clips.append(dst)

    for i, t_pk in enumerate(STAIR_HIT_TIMES):
        dst = cache_dir / f"stair_step_{i:02d}.wav"
        _slice_one(stair_src, t_pk, 0.48, dst, lp_hz=4000)
        stair_clips.append(dst)

    return tile_clips, stair_clips


def build_sanhb_poolrooms_cc0_mix(
    out_wav: Path,
    duration_s: float = DURATION_42S,
    start_s: float = 0.0,
    end_s: float | None = None,
) -> Path:
    """Build the quiet, spacious, 1:1 synced 42s real Public Domain / CC0 liminal soundscape."""
    out_wav = Path(out_wav)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    full_mix = out_wav.with_name(out_wav.stem + "_full42s.wav")

    # Remove legacy silent step cache if present and build verified v2 single-step slices
    legacy_cache = SFX_DIR / "single_steps_cache"
    if legacy_cache.exists():
        shutil.rmtree(legacy_cache, ignore_errors=True)
    tile_clips, stair_clips = _extract_single_steps(SFX_DIR / "single_steps_cache_v2")

    # Pass 1: Build exact 1:1 synced footstep stems (pure silence between steps — zero hallway bed)
    steps_tile_wav = out_wav.with_name(out_wav.stem + "_steps_tile.wav")
    steps_stairs_wav = out_wav.with_name(out_wav.stem + "_steps_stairs.wav")
    steps_terrace_wav = out_wav.with_name(out_wav.stem + "_steps_terrace.wav")

    def _render_step_stem(surface_filter: str, reverb_fx: str, dst_wav: Path) -> None:
        events = [(i, t_s, g) for i, (t_s, surf, g) in enumerate(STEP_EVENTS_42S) if surf == surface_filter]
        if not events:
            subprocess.run([
                "ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                "-i", f"anullsrc=r=48000:cl=stereo:d={duration_s:.3f}",
                str(dst_wav),
            ], check=True)
            return
        cmd = ["ffmpeg", "-y", "-v", "error"]
        f_parts = []
        tags = []
        clips = stair_clips if surface_filter == "stairs" else tile_clips
        for k, (ev_idx, t_s, gain) in enumerate(events):
            clip = clips[ev_idx % len(clips)]
            cmd += ["-i", str(clip)]
            # Offset by -65ms so the foot impact peak lands dead-on t_s!
            delay_ms = max(0, int(round((t_s - 0.065) * 1000.0)))
            f_parts.append(f"[{k}:a]volume={gain:.3f},adelay={delay_ms}|{delay_ms}[s{k}]")
            tags.append(f"[s{k}]")
        f_parts.append(
            "".join(tags) + f"amix=inputs={len(events)}:duration=longest:dropout_transition=0:normalize=0,"
            f"{reverb_fx},apad=whole_dur={duration_s:.3f},atrim=0:{duration_s:.3f}[out]"
        )
        cmd += ["-filter_complex", ";".join(f_parts), "-map", "[out]", "-ar", "48000", "-ac", "2", str(dst_wav)]
        subprocess.run(cmd, check=True)

    # Intimate, grounded, natural reflections (peaks ~ -20..-16 dBFS, NEVER loud stomping!)
    _render_step_stem("tile",    "lowpass=f=4200,aecho=0.90:0.74:36|84:0.22|0.10,volume=0.58", steps_tile_wav)
    _render_step_stem("stairs",  "lowpass=f=3600,aecho=0.88:0.80:54|122|220:0.32|0.19|0.09,volume=0.64", steps_stairs_wav)
    _render_step_stem("terrace", "lowpass=f=4000,aecho=0.86:0.84:78|172|320:0.36|0.22|0.11,volume=0.44", steps_terrace_wav)

    # Pass 2: Combine all stems cleanly in linear headroom — ZERO hallway bed, ZERO loudnorm pumping!
    clatter_ms = int(round(CLATTER_TIME_S * 1000.0))
    base_inputs = [
        SFX_DIR / "metal_bucket_drop.wav",              # 0: Real metallic drop echoing up from `xuống nhà xe`
        SFX_DIR / "abandoned_building_drips_pd.wav",    # 1: Real cavernous water drips in abandoned building
        SFX_DIR / "water_gentle_movement.wav",          # 2: Ultra-soft smoothed still-water shimmer
        steps_tile_wav,                                 # 3: Synced Sảnh B tile footsteps
        steps_stairs_wav,                               # 4: Synced concrete stairwell footsteps
        steps_terrace_wav,                              # 5: Synced Poolrooms mosaic terrace footsteps
    ]

    filter_complex = (
        # Pure digital zero-silence clock anchor from 0.000s..42.000s (keeps amix PTS locked to t=0!)
        f"anullsrc=r=48000:cl=stereo:d={duration_s:.3f}[anchor];"
        # 0: Single unmistakable distant metallic clatter from downstairs at 20.80s (peaks ~ -7 dBFS!)
        f"[0:a]atrim=start=16.72:duration=3.80,asetpts=PTS-STARTPTS,"
        f"highpass=f=170,lowpass=f=2250,"
        f"aecho=0.88:0.86:92|210|390|630:0.40|0.26|0.15|0.07,volume=1.75,"
        f"afade=t=in:st=0:d=0.015,afade=t=out:st=2.70:d=1.10,"
        f"adelay={clatter_ms}|{clatter_ms}[drop_metal];"
        # 1: Real cavernous abandoned-building water drips emerging gently from 31.2s -> 42.0s
        f"[1:a]atrim=start=0.00:duration=11.00,asetpts=PTS-STARTPTS,"
        f"highpass=f=110,lowpass=f=6400,"
        f"aecho=0.90:0.86:95|210|390:0.28|0.16|0.08,volume=1.08,"
        f"afade=t=in:st=0:d=3.6,afade=t=out:st=10.10:d=0.90,"
        f"adelay=31200|31200[pool_drips];"
        # 2: Whisper-soft still-water silky shimmer (NO surf, NO splashing — tucked ~ -36 dBFS!)
        f"[2:a]atrim=start=12.30:duration=9.60,asetpts=PTS-STARTPTS,"
        f"highpass=f=140,lowpass=f=1250,"
        f"aecho=0.88:0.86:85|190|340:0.30|0.18|0.09,volume=0.18,"
        f"afade=t=in:st=0:d=3.2,afade=t=out:st=8.70:d=0.90,"
        f"adelay=32500|32500[pool_shimmer];"
        # Pure linear sum + +5.5 dB clean linear master trim + transparent safety peak limiter (ZERO loudnorm pumping!)
        "[anchor][drop_metal][pool_drips][pool_shimmer][3:a][4:a][5:a]"
        "amix=inputs=7:duration=longest:dropout_transition=0:normalize=0,"
        f"atrim=0:{duration_s:.3f},asetpts=PTS-STARTPTS,"
        "volume=1.88,"
        f"afade=t=out:st={duration_s - 0.75:.3f}:d=0.75,"
        "alimiter=level=disabled:limit=0.88:attack=5:release=50[out]"
    )

    cmd = ["ffmpeg", "-y", "-v", "error"]
    for p in base_inputs:
        cmd += ["-i", str(p)]
    cmd += ["-filter_complex", filter_complex, "-map", "[out]", "-ar", "48000", "-ac", "2", str(full_mix)]
    subprocess.run(cmd, check=True)

    if start_s > 0.0 or (end_s is not None and end_s < duration_s):
        e_s = duration_s if end_s is None else end_s
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-i", str(full_mix),
            "-ss", f"{start_s:.3f}", "-to", f"{e_s:.3f}",
            "-ar", "48000", "-ac", "2", str(out_wav),
        ], check=True)
    else:
        if out_wav.exists():
            out_wav.unlink()
        full_mix.rename(out_wav)
    return out_wav
