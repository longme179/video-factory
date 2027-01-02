"""
SoundCraft CLI Multitrack Mixing, Real Studio SFX Library & EBU R128 Mastering Engine
(`packages/pipeline/src/vf_pipeline/campus_studio/soundcraft_mix.py`).

Implements Section 6 of `docs/MOTION_CAMERA_VFX_BIBLE.md` & `docs/MOTION_PATTERNS.json`:
  - Curated 100% real studio WAV SFX library (`assets/sfx_library/manifest.json`) — ZERO synthetic beeps.
  - Frame-exact SFX offset sync (`-30ms..0ms`), smooth sidechain VO ducking (`-15 dB`),
    and hard comedy audio-cut windows (`mute_bgm_windows`) for `ref06`-style dead-silence gags.
  - Native headless multitrack mixing & stage-acoustic reverb via `tools/bin/soundcraft-cli`
    (with deterministic studio DSP fallback if SoundCraft is unavailable or disabled).
  - Transparent EBU R128 loudness calibration (`-11.5 LUFS`, `LRA >= 7.0 LU`, `True Peak <= -1.0 dBFS`)
    preserving dynamic range without brickwall pumping.
"""

from __future__ import annotations

import json
import math
import re
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np

SR = 48000
REPO_ROOT = Path(__file__).resolve().parents[5]
SFX_LIB_ROOT = REPO_ROOT / "assets" / "sfx_library"
SFX_MANIFEST_PATH = SFX_LIB_ROOT / "manifest.json"
SOUNDCRAFT_CLI = REPO_ROOT / "tools" / "bin" / "soundcraft-cli"

_MANIFEST_CACHE: dict[str, Any] | None = None

# Stage-matched acoustic reverb presets for SoundCraft `room_reverb` + fallback FFmpeg DSP
ROOM_PRESETS: dict[str, dict[str, Any]] = {
    "dry_office": {
        "mix": 6.0,
        "decay": 0.35,
        "size": 22.0,
        "pre_delay": 4.0,
        "damping": 5200.0,
        "low_cut": 160.0,
        "fallback_aecho": "aecho=0.88:0.85:18:0.10",
    },
    "lobby_b": {
        "mix": 14.0,
        "decay": 0.85,
        "size": 48.0,
        "pre_delay": 10.0,
        "damping": 6500.0,
        "low_cut": 140.0,
        "fallback_aecho": "aecho=0.86:0.84:32|58:0.18|0.10",
    },
    "indoor_gym": {
        "mix": 26.0,
        "decay": 1.65,
        "size": 82.0,
        "pre_delay": 18.0,
        "damping": 5800.0,
        "low_cut": 130.0,
        "fallback_aecho": "aecho=0.84:0.82:48|96|155:0.26|0.16|0.09",
    },
    "outdoor_campus": {
        "mix": 5.0,
        "decay": 0.40,
        "size": 30.0,
        "pre_delay": 12.0,
        "damping": 4200.0,
        "low_cut": 180.0,
        "fallback_aecho": "aecho=0.90:0.88:24:0.06",
    },
    "canteen": {
        "mix": 12.0,
        "decay": 0.72,
        "size": 44.0,
        "pre_delay": 8.0,
        "damping": 5600.0,
        "low_cut": 150.0,
        "fallback_aecho": "aecho=0.87:0.85:28|52:0.15|0.08",
    },
    "dark_academia": {
        "mix": 18.0,
        "decay": 1.15,
        "size": 60.0,
        "pre_delay": 14.0,
        "damping": 4800.0,
        "low_cut": 140.0,
        "fallback_aecho": "aecho=0.85:0.83:38|76:0.22|0.12",
    },
    "poolrooms_natatorium": {
        "mix": 52.0,
        "decay": 3.20,
        "size": 95.0,
        "pre_delay": 24.0,
        "damping": 5400.0,
        "low_cut": 120.0,
        "fallback_aecho": "aecho=0.82:0.86:55|115|210|340:0.38|0.28|0.18|0.11",
    },
    "backrooms_corridor": {
        "mix": 32.0,
        "decay": 1.85,
        "size": 76.0,
        "pre_delay": 16.0,
        "damping": 3800.0,
        "low_cut": 130.0,
        "fallback_aecho": "aecho=0.84:0.82:42|88|145:0.28|0.18|0.10",
    },
    "vhs_tv_speaker": {
        "mix": 10.0,
        "decay": 0.45,
        "size": 24.0,
        "pre_delay": 6.0,
        "damping": 2800.0,
        "low_cut": 280.0,
        "fallback_aecho": "highpass=f=280,lowpass=f=2800,aecho=0.88:0.82:22:0.12",
    },
}


# ---------------------------------------------------------------------------
# 1. Real Studio SFX Library Lookup (`assets/sfx_library/manifest.json`)
# ---------------------------------------------------------------------------
def load_sfx_manifest(reload: bool = False) -> dict[str, Any]:
    global _MANIFEST_CACHE
    if _MANIFEST_CACHE is None or reload:
        if not SFX_MANIFEST_PATH.exists():
            raise FileNotFoundError(f"SFX manifest not found: {SFX_MANIFEST_PATH}")
        _MANIFEST_CACHE = json.loads(SFX_MANIFEST_PATH.read_text())
    return _MANIFEST_CACHE


def list_sfx(category: str | None = None, tag: str | None = None) -> list[dict[str, Any]]:
    """List curated studio WAV items from `assets/sfx_library/manifest.json`."""
    manifest = load_sfx_manifest()
    items: list[dict[str, Any]] = manifest.get("items", [])
    if category is not None:
        cat_l = category.lower()
        items = [it for it in items if it["category"].lower() == cat_l]
    if tag is not None:
        tag_l = tag.lower()
        items = [
            it
            for it in items
            if any(tag_l in t.lower() for t in it.get("tags", [])) or tag_l in it["id"].lower()
        ]
    return items


def pick_sfx(category: str, name_hint: str | None = None, seed: int = 0) -> Path:
    """
    Deterministically pick a real 48 kHz studio WAV from `assets/sfx_library/`.
    Matches `name_hint` against file id / tags first, then falls back cleanly within `category`.
    """
    candidates = list_sfx(category=category)
    if not candidates:
        raise ValueError(f"No SFX entries found in category '{category}'")

    if name_hint:
        hint_l = name_hint.lower()
        hint_matches = [
            it
            for it in candidates
            if hint_l in Path(it["file"]).stem.lower()
            or any(hint_l in t.lower() for t in it.get("tags", []))
        ]
        if hint_matches:
            candidates = hint_matches

    chosen = candidates[abs(int(seed)) % len(candidates)]
    path = SFX_LIB_ROOT / chosen["file"]
    if not path.exists():
        raise FileNotFoundError(f"Manifest SFX file missing on disk: {path}")
    return path


# ---------------------------------------------------------------------------
# 2. 48 kHz Stereo PCM I/O & Signal Helpers
# ---------------------------------------------------------------------------
def _db_to_lin(db: float) -> float:
    return float(10.0 ** (db / 20.0))


def _load_audio_stereo_48k(path: str | Path, pitch_semitones: float = 0.0) -> np.ndarray:
    """Load any audio file as float32 `(N, 2)` stereo @ 48 kHz with optional pitch shift."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Audio file not found: {p}")

    # Fast native WAV read when already 48 kHz 16-bit PCM & no pitch shift
    if p.suffix.lower() == ".wav" and abs(pitch_semitones) < 1e-3:
        try:
            with wave.open(str(p), "rb") as wf:
                if wf.getframerate() == SR and wf.getsampwidth() == 2 and wf.getnchannels() in (1, 2):
                    raw = wf.readframes(wf.getnframes())
                    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
                    if wf.getnchannels() == 1:
                        return np.stack([arr, arr], axis=1)
                    return arr.reshape(-1, 2)
        except Exception:
            pass

    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(p)]
    if abs(pitch_semitones) >= 1e-3:
        ratio = 2.0 ** (pitch_semitones / 12.0)
        cmd += ["-af", f"asetrate={int(round(SR * ratio))},aresample={SR}"]
    cmd += ["-ar", str(SR), "-ac", "2", "-f", "f32le", "pipe:1"]
    res = subprocess.run(cmd, capture_output=True, check=True)
    arr = np.frombuffer(res.stdout, dtype=np.float32)
    if arr.size == 0:
        return np.zeros((0, 2), dtype=np.float32)
    return arr.reshape(-1, 2).copy()


def _save_wav_stereo_16bit(path: Path, stereo: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(stereo, -0.999, 0.999)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def _mix_into(buf: np.ndarray, sig: np.ndarray, start_s: float, gain_db: float = 0.0, pan: float = 0.0) -> None:
    """Add stereo `sig` into `buf` at `start_s` with constant-power pan (`-1..+1`) & dB gain."""
    if sig.size == 0:
        return
    if sig.ndim == 1:
        sig = np.stack([sig, sig], axis=1)
    i0 = int(round(start_s * SR))
    s0 = 0
    if i0 < 0:
        s0 = -i0
        i0 = 0
    if i0 >= len(buf) or s0 >= len(sig):
        return
    n = min(len(sig) - s0, len(buf) - i0)
    if n <= 0:
        return

    gain = _db_to_lin(gain_db)
    pan_c = max(-1.0, min(1.0, float(pan)))
    # Constant-power pan law centered at 0 -> (1.0, 1.0)
    ang = (pan_c + 1.0) * (math.pi * 0.25)
    g_l = gain * math.cos(ang) * math.sqrt(2.0)
    g_r = gain * math.sin(ang) * math.sqrt(2.0)

    chunk = sig[s0 : s0 + n]
    buf[i0 : i0 + n, 0] += chunk[:, 0] * g_l
    buf[i0 : i0 + n, 1] += chunk[:, 1] * g_r


def _compute_sidechain_duck_curve(
    vo_stereo: np.ndarray,
    duck_db: float = -15.0,
    thresh_dbfs: float = -34.0,
    attack_ms: float = 35.0,
    release_ms: float = 180.0,
) -> np.ndarray:
    """Compute a smooth per-sample linear gain envelope ducking BGM by `duck_db` whenever VO speaks."""
    n = len(vo_stereo)
    if n == 0:
        return np.ones(0, dtype=np.float32)

    mono_abs = 0.5 * (np.abs(vo_stereo[:, 0]) + np.abs(vo_stereo[:, 1]))
    # Compute RMS in 10ms frames for ultra-fast, artifact-free sidechain detection
    hop = max(1, int(SR * 0.010))
    n_frames = (n + hop - 1) // hop
    padded = np.zeros(n_frames * hop, dtype=np.float32)
    padded[:n] = mono_abs
    frame_rms = np.sqrt(np.mean(padded.reshape(n_frames, hop) ** 2, axis=1) + 1e-12)

    thresh_lin = _db_to_lin(thresh_dbfs)
    duck_lin = _db_to_lin(duck_db)
    atk_coeff = math.exp(-10.0 / max(attack_ms, 5.0))
    rel_coeff = math.exp(-10.0 / max(release_ms, 20.0))

    env = np.ones(n_frames, dtype=np.float32)
    cur = 1.0
    for i in range(n_frames):
        target = duck_lin if frame_rms[i] > thresh_lin else 1.0
        coeff = atk_coeff if target < cur else rel_coeff
        cur = coeff * cur + (1.0 - coeff) * target
        env[i] = cur

    x_frames = np.arange(n_frames, dtype=np.float32) * hop
    x_samples = np.arange(n, dtype=np.float32)
    return np.interp(x_samples, x_frames, env).astype(np.float32)


def _apply_mute_windows(
    stereo: np.ndarray,
    mute_windows: list[tuple[float, float]] | None,
    fade_ms: float = 8.0,
) -> None:
    """Hard-cut BGM to true silence during comedy buzzer/drop windows with click-free 8ms fades."""
    if not mute_windows or len(stereo) == 0:
        return
    n = len(stereo)
    fade_n = max(1, int(SR * fade_ms / 1000.0))
    for t0, t1 in mute_windows:
        i0 = max(0, min(n, int(round(float(t0) * SR))))
        i1 = max(0, min(n, int(round(float(t1) * SR))))
        if i1 <= i0:
            continue
        f_in = min(fade_n, (i1 - i0) // 2)
        if f_in > 0:
            ramp_down = np.linspace(1.0, 0.0, f_in, dtype=np.float32)[:, None]
            ramp_up = np.linspace(0.0, 1.0, f_in, dtype=np.float32)[:, None]
            stereo[i0 : i0 + f_in] *= ramp_down
            stereo[i0 + f_in : i1 - f_in] = 0.0
            stereo[i1 - f_in : i1] *= ramp_up
        else:
            stereo[i0:i1] = 0.0


# ---------------------------------------------------------------------------
# 3. Loudness Metering & SoundCraft DAW Engine
# ---------------------------------------------------------------------------
def measure_loudness(wav_path: str | Path) -> dict[str, float]:
    """Measure EBU R128 integrated loudness (LUFS), loudness range (LRA), and True Peak (dBFS)."""
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(wav_path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    txt = res.stderr.split("Summary:")[-1]
    out: dict[str, float] = {}
    m_i = re.search(r"I:\s+([-\d.]+)\s+LUFS", txt)
    m_lra = re.search(r"LRA:\s+([-\d.]+)\s+LU", txt)
    m_tp = re.search(r"Peak:\s+([-\d.]+)\s+dBFS", txt)
    if m_i:
        out["I_lufs"] = float(m_i.group(1))
    if m_lra:
        out["LRA_lu"] = float(m_lra.group(1))
    if m_tp:
        out["true_peak_dbfs"] = float(m_tp.group(1))
    return out


def soundcraft_available() -> bool:
    return SOUNDCRAFT_CLI.exists() and SOUNDCRAFT_CLI.is_file()


def _mix_with_soundcraft_cli(
    vo_wav: Path,
    sfx_wav: Path,
    bgm_wav: Path,
    raw_bounce_wav: Path,
    duration_s: float,
    room_cfg: dict[str, Any],
) -> dict[str, Any]:
    """Execute headless multitrack SoundCraft CLI script with stage reverb & broadcast dynamics."""
    vo_rev_params = {
        "mix": float(room_cfg["mix"]),
        "decay": float(room_cfg["decay"]),
        "size": float(room_cfg["size"]),
        "pre_delay": float(room_cfg["pre_delay"]),
        "damping": float(room_cfg["damping"]),
        "low_cut": float(room_cfg["low_cut"]),
    }
    sfx_rev_params = dict(vo_rev_params)
    sfx_rev_params["mix"] = round(vo_rev_params["mix"] * 0.65, 2)

    lines = [
        'track.new {"name":"VO","format":"stereo","kind":"audio"}',
        'track.new {"name":"SFX","format":"stereo","kind":"audio"}',
        'track.new {"name":"BGM","format":"stereo","kind":"audio"}',
        f'file.import_audio {json.dumps({"path": str(vo_wav), "track": "VO", "at": 0, "new_tracks": False})}',
        f'file.import_audio {json.dumps({"path": str(sfx_wav), "track": "SFX", "at": 0, "new_tracks": False})}',
        f'file.import_audio {json.dumps({"path": str(bgm_wav), "track": "BGM", "at": 0, "new_tracks": False})}',
        # Studio vocal chain: gentle dynamics glue + stage-matched acoustic room reverb
        'mix.insert {"track":"VO","slot":0,"plugin":"compressor","params":{"threshold":-18.0,"ratio":2.8,"attack":8.0,"release":90.0,"knee":6.0,"makeup":1.5}}',
        f'mix.insert {json.dumps({"track": "VO", "slot": 1, "plugin": "room_reverb", "params": vo_rev_params})}',
        # Subtle acoustic placement on SFX so foley sits inside the same space
        f'mix.insert {json.dumps({"track": "SFX", "slot": 0, "plugin": "room_reverb", "params": sfx_rev_params})}',
    ]

    with tempfile.NamedTemporaryFile("w", suffix=".scraft.txt", delete=False) as tf:
        tf.write("\n".join(lines) + "\n")
        script_path = Path(tf.name)

    try:
        res = subprocess.run(
            [
                str(SOUNDCRAFT_CLI),
                "script",
                str(script_path),
                "--start",
                "0",
                "--end",
                f"{duration_s:.3f}",
                "--bounce",
                str(raw_bounce_wav),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
    finally:
        script_path.unlink(missing_ok=True)

    bounce_meta: dict[str, Any] = {}
    for line in reversed(res.stdout.strip().splitlines()):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                bounce_meta = json.loads(line)
                break
            except Exception:
                pass
    return bounce_meta


def _mix_with_fallback_dsp(
    vo_wav: Path,
    sfx_wav: Path,
    bgm_wav: Path,
    raw_bounce_wav: Path,
    room_cfg: dict[str, Any],
) -> dict[str, Any]:
    """Deterministic FFmpeg studio DSP fallback (gentle vocal comp + stage echo + clean stereo sum)."""
    echo = room_cfg.get("fallback_aecho", "aecho=0.88:0.85:24:0.10")
    fc = (
        f"[0:a]acompressor=threshold=-18dB:ratio=2.8:attack=8:release=90:makeup=1.5dB,{echo}[vo];"
        f"[1:a]{echo}[sfx];"
        f"[2:a]anull[bgm];"
        f"[vo][sfx][bgm]amix=inputs=3:normalize=0:duration=longest[out]"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(vo_wav),
            "-i",
            str(sfx_wav),
            "-i",
            str(bgm_wav),
            "-filter_complex",
            fc,
            "-map",
            "[out]",
            "-ar",
            str(SR),
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(raw_bounce_wav),
        ],
        check=True,
    )
    return {"engine": "ffmpeg_fallback_dsp"}


def _master_to_lufs_and_peak(
    in_wav: Path,
    out_wav: Path,
    target_lufs: float = -11.5,
    max_true_peak_dbfs: float = -1.0,
) -> dict[str, float]:
    """
    Transparently calibrate integrated loudness to `target_lufs` via linear gain trim
    (preserving dynamic range / LRA!) + clean true-peak safety limiter at `max_true_peak_dbfs`.
    """
    pre = measure_loudness(in_wav)
    cur_lufs = pre.get("I_lufs", -24.0)
    # Guard against near-silent signals
    if not math.isfinite(cur_lufs) or cur_lufs < -60.0:
        gain_db = 0.0
    else:
        gain_db = max(-18.0, min(22.0, float(target_lufs) - cur_lufs))

    tp_lin = _db_to_lin(max_true_peak_dbfs - 0.15)  # 4x-oversampled true-peak brickwall safety ceiling
    af = (
        f"highpass=f=28,volume={gain_db:.2f}dB,"
        f"aresample={SR * 4},alimiter=limit={tp_lin:.5f}:level=false:attack=1.5:release=45,aresample={SR}"
    )
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(in_wav),
            "-af",
            af,
            "-ar",
            str(SR),
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(out_wav),
        ],
        check=True,
    )
    return measure_loudness(out_wav)


# ---------------------------------------------------------------------------
# 4. Main Reusable Episode Audio Mixing Entrypoint
# ---------------------------------------------------------------------------
def mix_episode_audio(
    vo_tracks: list[dict[str, Any]],
    sfx_events: list[dict[str, Any]],
    bgm_segments: list[dict[str, Any]],
    out_wav: str | Path,
    *,
    room_preset: str = "lobby_b",
    target_lufs: float = -11.5,
    use_soundcraft: bool = True,
    duck_db: float = -15.0,
    mute_bgm_windows: list[tuple[float, float]] | None = None,
    duration_s: float | None = None,
) -> dict[str, Any]:
    """
    Mix VO tracks, real studio SFX events, and sidechain-ducked BGM into a mastered 48 kHz WAV.

    Args:
      vo_tracks: list of dicts `{path | samples, start_s, gain_db?, pan?}`
      sfx_events: list of dicts `{path | (category, name_hint?, seed?), start_s, offset_ms?, gain_db?, pan?, pitch_semitones?}`
                  (`offset_ms` defaults to `0.0`; pass `-30.0` for whoosh/swell anticipation lead!)
      bgm_segments: list of dicts `{path | samples, start_s, end_s?, gain_db?, loop?}`
      out_wav: destination mastered 48 kHz 16-bit stereo WAV path
      room_preset: one of `dry_office`, `lobby_b`, `indoor_gym`, `outdoor_campus`, `canteen`, `dark_academia`
      target_lufs: target integrated loudness (default `-11.5` LUFS)
      use_soundcraft: route multitrack mix + plugins through native `tools/bin/soundcraft-cli` when available
      duck_db: BGM sidechain duck depth while VO speaks (default `-15.0` dB)
      mute_bgm_windows: list of `(start_s, end_s)` hard comedy audio-cut windows where BGM drops to true silence
      duration_s: explicit output duration (otherwise inferred from latest VO/SFX/BGM end + 0.35s tail)
    """
    if room_preset not in ROOM_PRESETS:
        raise ValueError(f"Unknown room_preset '{room_preset}'. Expected one of: {sorted(ROOM_PRESETS)}")
    room_cfg = ROOM_PRESETS[room_preset]
    out_path = Path(out_wav)

    # Pre-load signals to measure exact timeline length
    loaded_vo: list[tuple[np.ndarray, dict[str, Any]]] = []
    loaded_sfx: list[tuple[np.ndarray, dict[str, Any], str]] = []
    loaded_bgm: list[tuple[np.ndarray, dict[str, Any]]] = []
    max_end = 0.0

    for item in vo_tracks:
        sig = np.asarray(item["samples"], dtype=np.float32) if "samples" in item else _load_audio_stereo_48k(item["path"])
        if sig.ndim == 1:
            sig = np.stack([sig, sig], axis=1)
        st = float(item.get("start_s", 0.0))
        max_end = max(max_end, st + len(sig) / SR)
        loaded_vo.append((sig, item))

    for idx, ev in enumerate(sfx_events):
        if "path" in ev and ev["path"] is not None:
            sfx_p = Path(ev["path"])
        else:
            sfx_p = pick_sfx(ev["category"], name_hint=ev.get("name_hint"), seed=int(ev.get("seed", idx)))
        pitch_st = float(ev.get("pitch_semitones", 0.0))
        sig = _load_audio_stereo_48k(sfx_p, pitch_semitones=pitch_st)
        st = float(ev.get("start_s", 0.0)) + float(ev.get("offset_ms", 0.0)) / 1000.0
        max_end = max(max_end, max(0.0, st) + len(sig) / SR)
        loaded_sfx.append((sig, ev, str(sfx_p)))

    for seg in bgm_segments:
        sig = np.asarray(seg["samples"], dtype=np.float32) if "samples" in seg else _load_audio_stereo_48k(seg["path"])
        if sig.ndim == 1:
            sig = np.stack([sig, sig], axis=1)
        st = float(seg.get("start_s", 0.0))
        seg_end = float(seg["end_s"]) if seg.get("end_s") is not None else (st + len(sig) / SR)
        max_end = max(max_end, seg_end)
        loaded_bgm.append((sig, seg))

    total_s = float(duration_s) if duration_s is not None else max(0.5, max_end + 0.35)
    n_samples = int(round(total_s * SR))

    vo_buf = np.zeros((n_samples, 2), dtype=np.float32)
    sfx_buf = np.zeros((n_samples, 2), dtype=np.float32)
    bgm_buf = np.zeros((n_samples, 2), dtype=np.float32)

    for sig, item in loaded_vo:
        _mix_into(
            vo_buf,
            sig,
            start_s=float(item.get("start_s", 0.0)),
            gain_db=float(item.get("gain_db", 0.0)),
            pan=float(item.get("pan", 0.0)),
        )

    for sig, ev, _ in loaded_sfx:
        st = float(ev.get("start_s", 0.0)) + float(ev.get("offset_ms", 0.0)) / 1000.0
        _mix_into(
            sfx_buf,
            sig,
            start_s=st,
            gain_db=float(ev.get("gain_db", -4.0)),
            pan=float(ev.get("pan", 0.0)),
        )

    for sig, seg in loaded_bgm:
        st = float(seg.get("start_s", 0.0))
        seg_end = float(seg["end_s"]) if seg.get("end_s") is not None else total_s
        need_n = max(0, int(round((seg_end - st) * SR)))
        if need_n <= 0 or len(sig) == 0:
            continue
        if seg.get("loop", True) and len(sig) < need_n:
            reps = (need_n + len(sig) - 1) // len(sig)
            tiled = np.tile(sig, (reps, 1))[:need_n].copy()
        else:
            tiled = sig[:need_n].copy()
        # Smooth 40ms edge fades on BGM segments
        fade_n = min(int(0.04 * SR), len(tiled) // 4)
        if fade_n > 1:
            tiled[:fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)[:, None]
            tiled[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)[:, None]
        _mix_into(bgm_buf, tiled, start_s=st, gain_db=float(seg.get("gain_db", -12.0)), pan=0.0)

    # Apply smooth sidechain VO ducking + hard comedy silence windows to BGM
    if loaded_vo and loaded_bgm:
        duck_env = _compute_sidechain_duck_curve(vo_buf, duck_db=duck_db)
        bgm_buf *= duck_env[:, None]
    _apply_mute_windows(bgm_buf, mute_bgm_windows)

    with tempfile.TemporaryDirectory(prefix="soundcraft_mix_") as td:
        td_p = Path(td)
        vo_wav = td_p / "stem_vo.wav"
        sfx_wav = td_p / "stem_sfx.wav"
        bgm_wav = td_p / "stem_bgm.wav"
        raw_bounce = td_p / "raw_bounce.wav"

        _save_wav_stereo_16bit(vo_wav, vo_buf)
        _save_wav_stereo_16bit(sfx_wav, sfx_buf)
        _save_wav_stereo_16bit(bgm_wav, bgm_buf)

        engine_used = "ffmpeg_fallback_dsp"
        engine_meta: dict[str, Any] = {}
        if use_soundcraft and soundcraft_available():
            try:
                engine_meta = _mix_with_soundcraft_cli(vo_wav, sfx_wav, bgm_wav, raw_bounce, total_s, room_cfg)
                engine_used = "soundcraft_cli"
            except Exception as exc:
                engine_meta = {"soundcraft_error": str(exc)}
                _mix_with_fallback_dsp(vo_wav, sfx_wav, bgm_wav, raw_bounce, room_cfg)
                engine_used = "ffmpeg_fallback_dsp"
        else:
            engine_meta = _mix_with_fallback_dsp(vo_wav, sfx_wav, bgm_wav, raw_bounce, room_cfg)

        loudness = _master_to_lufs_and_peak(raw_bounce, out_path, target_lufs=target_lufs, max_true_peak_dbfs=-1.0)

    return {
        "out_wav": str(out_path),
        "duration_s": round(total_s, 3),
        "sample_rate": SR,
        "channels": 2,
        "room_preset": room_preset,
        "engine_used": engine_used,
        "soundcraft_meta": engine_meta,
        "sfx_used": [p for _, _, p in loaded_sfx],
        "loudness": loudness,
        "meets_spec": {
            "lufs_near_target": abs(loudness.get("I_lufs", -99.0) - target_lufs) <= 1.5,
            "true_peak_safe": loudness.get("true_peak_dbfs", 0.0) <= -0.95,
        },
    }
