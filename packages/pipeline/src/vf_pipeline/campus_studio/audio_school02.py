"""
Audio-First Multi-Voice Storytelling & Pro SoundCraft DAW Mix
for Episode 02 ("In this school..." Series): "EVERYBODY PARTIES EXCEPT ME"
(`school02_everybody_parties`, ~75s @ 24fps, Studio V2 Golden Standard).

STRICT VOICE CONTRACT:
  - Leo (ONLY character on fine-tuned GPT-SoVITS v2 ITT voice!):
      `vf_pipeline.voice.itt_engine.synth_itt_line()` with Whisper WER <= 0.05 gate
  - Marcus (Cocky Rival):         Kokoro `am_fenrir`
  - "HUSS! HUSS! HUSS!" Chant:    Kokoro `am_puck` stylized gym chant + Real WAV stomp/dribble
  - Milo (Campus Cat):            Real Studio WAV feline meows (`assets/sfx_library/cat_real/`)

AUDIO ENGINE (Studio V2):
  - 100% Real 48 kHz Studio WAV SFX via `soundcraft_mix.pick_sfx()` (ZERO NumPy SFX beeps!)
  - Native `storytold/soundcraft` CLI multitrack mix + `-15 dB` VO ducking + `mute_bgm_windows`
  - EBU R128 broadcast mastering: `-11.5 LUFS`, `LRA >= 7.0 LU`, `True Peak <= -1.0 dBFS`
"""

from __future__ import annotations

import json
import math
import subprocess
import wave
from pathlib import Path
from typing import Any

import numpy as np

from vf_pipeline.campus_studio.facial_rig import extract_audio_visemes
from vf_pipeline.campus_studio.soundcraft_mix import (
    SR,
    mix_episode_audio,
    pick_sfx,
)
from vf_pipeline.voice.itt_engine import synth_itt_batch, synth_itt_line

REPO_ROOT = Path(__file__).resolve().parents[5]
EP_DIR = REPO_ROOT / "episodes" / "school02_everybody_parties"
BUILD_DIR = EP_DIR / "build"
VO_CACHE = BUILD_DIR / "vo_cache"
KOKORO_ONNX = REPO_ROOT / "models" / "kokoro" / "kokoro-v1.0.onnx"
KOKORO_VOICES = REPO_ROOT / "models" / "kokoro" / "voices-v1.0.bin"

FPS = 24


def _load_wav_mono(path: Path) -> np.ndarray:
    tmp = path.with_suffix(".tmp48.wav")
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(path), "-ac", "1", "-ar", str(SR), str(tmp)],
        check=True,
    )
    with wave.open(str(tmp), "rb") as wf:
        data = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    tmp.unlink(missing_ok=True)
    return data


def _save_wav_mono(path: Path, sig: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(sig, -0.99, 0.99) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def _trim_silence(sig: np.ndarray, thresh: float = 0.010, pad_ms: float = 45.0) -> np.ndarray:
    idx = np.where(np.abs(sig) > thresh)[0]
    if len(idx) == 0:
        return sig
    pad = int(SR * pad_ms / 1000.0)
    s = max(0, int(idx[0]) - pad)
    e = min(len(sig), int(idx[-1]) + pad)
    out = sig[s:e].copy()
    fade = min(int(SR * 0.010), len(out) // 4)
    if fade > 0:
        out[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)
        out[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    return out


def _norm_voice(sig: np.ndarray, target_rms: float = 0.21) -> np.ndarray:
    rms = float(np.sqrt(np.mean(sig**2) + 1e-12))
    if rms < 1e-6:
        return sig
    g = min(target_rms / rms, 4.5)
    return np.tanh(sig * g * 1.08) * 0.92


def _synth_kokoro_line(kokoro, text: str, voice: str, speed: float, out_wav: Path, af: str = "") -> np.ndarray:
    if out_wav.exists() and out_wav.stat().st_size > 2000:
        return _norm_voice(_trim_silence(_load_wav_mono(out_wav), pad_ms=35.0))
    samples, orig_sr = kokoro.create(text, voice=voice, speed=speed, lang="en-us")
    samples = samples.astype(np.float32)
    raw = out_wav.with_suffix(".raw.wav")
    pcm = (np.clip(samples, -0.99, 0.99) * 32767.0).astype(np.int16)
    with wave.open(str(raw), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(int(orig_sr))
        wf.writeframes(pcm.tobytes())
    flt = af if af else "highpass=f=85"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw), "-af", flt, "-ac", "1", "-ar", str(SR), str(out_wav)],
        check=True,
    )
    raw.unlink(missing_ok=True)
    return _norm_voice(_trim_silence(_load_wav_mono(out_wav), pad_ms=35.0))


def _synth_leo_itt(text: str, out_wav: Path, style: str = "viral", speed: float = 1.04) -> tuple[np.ndarray, dict[str, Any]]:
    meta_path = out_wav.with_suffix(".json")
    if out_wav.exists() and out_wav.stat().st_size > 4000 and meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        sig = _norm_voice(_trim_silence(_load_wav_mono(out_wav), pad_ms=65.0))
        return sig, meta
    meta = synth_itt_line(text, out_wav, style=style, speed=speed, timeout=180)
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    sig = _norm_voice(_trim_silence(_load_wav_mono(out_wav), pad_ms=65.0))
    return sig, meta


def _build_huss_triple_chant(kokoro, out_wav: Path) -> np.ndarray:
    """Use the authentic viral 3-hit 'HUSS! HUSS! HUSS!' channel asset fitted cleanly to the 1.12s slot."""
    if out_wav.exists() and out_wav.stat().st_size > 4000:
        return _load_wav_mono(out_wav)
    lib_p = REPO_ROOT / "assets" / "sfx_library" / "comedy_pop_boing" / "huss_viral_triple_01.wav"
    if lib_p.exists():
        burst = _load_wav_mono(lib_p)
        slot = np.zeros(int(round(1.12 * SR)), dtype=np.float32)
        i0 = int(0.06 * SR)
        ln = min(len(burst), len(slot) - i0)
        slot[i0 : i0 + ln] = burst[:ln]
        _save_wav_mono(out_wav, slot)
        return slot
    raise FileNotFoundError(f"Missing authentic HUSS asset: {lib_p}")


# ---------------------------------------------------------------------------
# User-Selected Real BGM Track: TEMPOREX - Numbers (Instrumental)
# ---------------------------------------------------------------------------
BGM_SOURCE_WAV = BUILD_DIR / "bgm_source.wav"


def _load_real_bgm_stereo(path: Path = BGM_SOURCE_WAV, target_rms: float = 0.14) -> np.ndarray:
    """Load user's real 48 kHz stereo BGM WAV, trim any leading dead air, and normalize RMS."""
    if not path.exists():
        raise FileNotFoundError(f"Missing real BGM track: {path}")
    with wave.open(str(path), "rb") as wf:
        ch = wf.getnchannels()
        sr = wf.getframerate()
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    if ch == 2:
        stereo = raw.reshape(-1, 2)
    else:
        stereo = np.stack([raw, raw], axis=1)
    if sr != SR:
        raise RuntimeError(f"Expected {SR} Hz BGM, got {sr} Hz")
    # Trim any leading near-silence so the groove starts crisply at 0.00s
    mono_env = np.max(np.abs(stereo), axis=1)
    idx = np.where(mono_env > 0.008)[0]
    if len(idx) > 0 and idx[0] > int(0.05 * SR):
        stereo = stereo[int(idx[0]) :]
    rms = float(np.sqrt(np.mean(stereo**2) + 1e-12))
    if rms > 1e-5:
        stereo = np.clip(stereo * (target_rms / rms), -0.95, 0.95)
    return stereo.astype(np.float32)


# ---------------------------------------------------------------------------
# Episode 02 Script Definition (Outdoor Basketball Court S09_SAN_M + Milo!)
# ---------------------------------------------------------------------------
# Each item: (id, role_remotion, speaker, style, text_tts, text_caption, pre_gap_s, itt_style, speed)
SCRIPT_ITEMS: list[tuple[str, str, str, str, str, str, float, str, float]] = [
    # === ACT 1: HOOK & AERIAL DIVE ===
    ("c01_hook", "minh", "leo", "hook",
     "In this school, everybody parties, except me.",
     "In this school, everybody parties... except me.",
     0.35, "viral", 1.03),
    ("c02_huss1", "minh", "chant", "punch",
     "HUSS! HUSS! HUSS!",
     "HUSS! HUSS! HUSS!",
     0.12, "chant", 1.0),

    # === ACT 2: THE PARTY-OBSESSED CAMPUS ===
    ("c03_every_night", "minh", "leo", "calm",
     "You see, every single night, there's a party somewhere on campus.",
     "Every single night, there's a party somewhere on campus.",
     0.22, "viral", 1.05),
    ("c04_kebab_disco", "minh", "leo", "calm",
     "Kebab parties at the canteen. Disco parties in Lobby B.",
     "Kebab parties at the canteen. Disco parties in Lobby B.",
     0.14, "viral", 1.05),
    ("c05_milo_bday", "minh", "leo", "warm",
     "Even a birthday party for the campus cat, Milo.",
     "Even a birthday party for the campus cat, Milo.",
     0.16, "viral", 1.04),
    ("c06_nobody", "minh", "leo", "calm",
     "Nobody here practices anything. Why would they? There's always another party.",
     "Nobody here practices anything. Why would they? Always another party.",
     0.36, "viral", 1.06),

    # === ACT 3: CONTRAST & DAY-NIGHT GRIND ===
    ("c07_maya", "minh", "leo", "calm",
     "My best friend Maya goes to every party.",
     "My best friend Maya goes to every party.",
     0.18, "viral", 1.05),
    ("c08_marcus", "minh", "leo", "calm",
     "My rival Marcus goes to every party.",
     "My rival Marcus goes to every party.",
     0.14, "viral", 1.05),
    ("c09_cole", "minh", "leo", "warm",
     "Even our principal, Mister Cole, goes dancing on Tuesdays.",
     "Even our principal, Mr. Cole, goes dancing on Tuesdays.",
     0.16, "viral", 1.04),
    ("c10_not_me", "minh", "leo", "hype",
     "But not me.",
     "But not me.",
     0.18, "hype", 1.02),
    ("c11_huss2", "minh", "chant", "punch",
     "HUSS! HUSS! HUSS!",
     "HUSS! HUSS! HUSS!",
     0.10, "chant", 1.0),
    ("c12_day_night", "minh", "leo", "hype",
     "Day after day. Night after night.",
     "Day after day. Night after night.",
     0.22, "hype", 1.02),

    # === ACT 4: CLIMAX — OUTDOOR CAMPUS PARTY BASKETBALL GAME (S09_SAN_M) ===
    ("c13_cup_intro", "minh", "leo", "calm",
     "Then came the biggest party of the year: the Campus Party Basketball Game.",
     "Then came the biggest party of the year: Campus Party Basketball.",
     0.42, "viral", 1.05),
    ("c14_party_hats", "minh", "leo", "calm",
     "Everybody showed up in party hats. When I stepped onto the court, Marcus started laughing.",
     "Everybody wore party hats. When I stepped on court, Marcus laughed.",
     0.14, "viral", 1.06),
    ("c15_marcus_taunt", "khai", "marcus", "taunt",
     "Hey! Who's the nerd with no party hat?",
     "Hey! Who's the nerd with no party hat?",
     0.14, "kokoro", 1.08),
    ("c16_got_ball", "minh", "leo", "hype",
     "Then I got the ball.",
     "Then I got the ball.",
     0.24, "hype", 1.02),
    ("c17_huss3", "minh", "chant", "punch",
     "HUSS! HUSS! HUSS!",
     "HUSS! HUSS! HUSS!",
     0.10, "chant", 1.0),
    ("c18_fifty_pts", "minh", "leo", "hype",
     "Fifty points. All by myself.",
     "50 points. All by myself.",
     0.20, "hype", 1.02),
    # <<< HARD RECORD SCRATCH + 1.35s DEAD SILENCE DROP HERE >>>
    ("c19_music_stopped", "minh", "leo", "calm",
     "The music stopped. The whole court went silent.",
     "The music stopped. The whole court went silent.",
     1.35, "viral", 1.00),
    ("c20_marcus_walk", "minh", "leo", "calm",
     "Marcus walked straight up to me and asked...",
     "Marcus walked straight up to me and asked...",
     0.16, "viral", 1.03),
    ("c21_marcus_ask", "khai", "marcus", "shout",
     "Bro... when did you get so good?",
     "Bro... when did you get so good?",
     0.16, "kokoro", 1.02),
    ("c22_truth", "minh", "leo", "calm",
     "I told him the truth.",
     "I told him the truth.",
     0.22, "punchline", 1.00),
    ("c23_punch_party", "minh", "leo", "punch",
     "While you were out partying.",
     "While you were out partying.",
     0.16, "punchline", 0.98),

    # === ACT 5: UNEXPECTED FALLOUT — THE WHOLE SCHOOL GRINDS ===
    ("c24_next_night", "minh", "leo", "calm",
     "The next night, I walked across campus, and something felt wrong.",
     "The next night, I walked across campus... something felt wrong.",
     0.58, "viral", 1.02),
    ("c25_no_music", "minh", "leo", "calm",
     "No music. No party lights. Nothing.",
     "No music. No party lights. Nothing.",
     0.18, "viral", 1.00),
    ("c26_windows", "minh", "leo", "hype",
     "Then I heard it echoing from every single window.",
     "Then I heard it echoing from every single window.",
     0.22, "hype", 1.04),
    ("c27_huss4", "minh", "chant", "punch",
     "HUSS! HUSS! HUSS!",
     "HUSS! HUSS! HUSS!",
     0.10, "chant", 1.0),
    ("c28_maya_guitar", "minh", "leo", "calm",
     "Maya was practicing electric guitar.",
     "Maya was practicing electric guitar.",
     0.18, "viral", 1.05),
    ("c29_marcus_karate", "minh", "leo", "calm",
     "Marcus was training karate on a heavy bag.",
     "Marcus was training karate on a heavy bag.",
     0.16, "viral", 1.05),
    ("c30_cole_pushups", "minh", "leo", "warm",
     "Even Mister Cole was doing push-ups in his office.",
     "Even Mr. Cole was doing push-ups in his office.",
     0.16, "viral", 1.04),
    ("c31_grinding", "minh", "leo", "warm",
     "Nobody goes to parties anymore. The whole school is grinding. Which is great...",
     "Nobody parties anymore. The whole school is grinding. Which is great...",
     0.20, "viral", 1.04),

    # === ACT 6: PLOT TWIST & LOOPABLE MILO DISCO FINALE ===
    ("c32_friday_free", "minh", "leo", "calm",
     "Except now I'm the only one free on a Friday night.",
     "Except now I'm the only one free on a Friday night.",
     0.38, "punchline", 1.01),
    ("c33_threw_party", "minh", "leo", "warm",
     "So I threw my own party.",
     "So I threw my own party.",
     0.65, "viral", 1.02),
    ("c34_only_guest", "minh", "leo", "warm",
     "The only guest was Milo, the campus cat.",
     "The only guest was Milo, the campus cat.",
     0.18, "viral", 1.03),
    ("c35_best_dancer", "minh", "leo", "punch",
     "Honestly? Best dancer in school.",
     "Honestly? Best dancer in school.",
     0.65, "punchline", 1.02),
    ("c36_huss5", "minh", "chant", "punch",
     "HUSS! HUSS! HUSS!",
     "HUSS! HUSS! HUSS!",
     0.14, "chant", 1.0),
]


def build_episode02_audio() -> dict[str, Any]:
    from kokoro_onnx import Kokoro

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    VO_CACHE.mkdir(parents=True, exist_ok=True)
    kokoro = Kokoro(str(KOKORO_ONNX), str(KOKORO_VOICES))

    huss_wav = VO_CACHE / "huss_triple_chant.wav"
    huss_sig = _build_huss_triple_chant(kokoro, huss_wav)

    print(f"[Audio-First Ep02] Synthesizing {len(SCRIPT_ITEMS)} cues (Leo=GPT-SoVITS v2 ITT, Marcus=Kokoro am_fenrir)...")

    # Pre-synthesize all uncached Leo ITT lines in ONE GPU load!
    pending_leo_jobs = []
    for cid, _rr, speaker, _st, text_tts, _tc, _pg, itt_style, speed in SCRIPT_ITEMS:
        if speaker == "leo":
            wav_p = VO_CACHE / f"{cid}.wav"
            meta_p = wav_p.with_suffix(".json")
            if not (wav_p.exists() and wav_p.stat().st_size > 4000 and meta_p.exists()):
                pending_leo_jobs.append({
                    "id": cid,
                    "text": text_tts,
                    "style": itt_style,
                    "speed": speed,
                    "output": str(wav_p),
                })
    if pending_leo_jobs:
        print(f"  [LEO ITT BATCH] Loading GPT-SoVITS v2 once for {len(pending_leo_jobs)} lines...")
        batch_res = synth_itt_batch(pending_leo_jobs)
        for cid, meta in batch_res.items():
            (VO_CACHE / f"{cid}.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    cur_t = 0.0
    cues: list[dict[str, Any]] = []
    vo_tracks: list[dict[str, Any]] = []
    visemes_by_role: dict[str, dict[str, str]] = {"leo": {}, "marcus": {}}
    wer_report: list[dict[str, Any]] = []

    for cid, role_remotion, speaker, style, text_tts, text_cap, pre_gap, itt_style, speed in SCRIPT_ITEMS:
        cur_t += pre_gap
        wav_p = VO_CACHE / f"{cid}.wav"

        if speaker == "leo":
            sig, meta = _synth_leo_itt(text_tts, wav_p, style=itt_style, speed=speed)
            wer = meta.get("wer", None)
            wer_report.append({"id": cid, "wer": wer, "heard": meta.get("heard", ""), "text": text_tts})
            print(f"  [LEO ITT] {cid}: {len(sig)/SR:.2f}s | WER={wer} | '{text_tts}'")
            # Extract real audio visemes for Leo's 4-layer facial rig!
            tmp_trim = VO_CACHE / f"_{cid}_trimmed.wav"
            _save_wav_mono(tmp_trim, sig)
            vmap = extract_audio_visemes(tmp_trim, fps=FPS, start_offset_s=cur_t)
            for f_idx, vis in vmap.items():
                visemes_by_role["leo"][str(f_idx)] = vis
            tmp_trim.unlink(missing_ok=True)
            vo_tracks.append({"samples": sig, "start_s": cur_t, "gain_db": 0.5, "pan": 0.0})

        elif speaker == "marcus":
            sig = _synth_kokoro_line(
                kokoro, text_tts, voice="am_fenrir", speed=speed, out_wav=wav_p,
                af="highpass=f=90,equalizer=f=1800:width_type=q:width=1.3:g=2.0",
            )
            print(f"  [MARCUS ] {cid}: {len(sig)/SR:.2f}s | '{text_tts}'")
            tmp_trim = VO_CACHE / f"_{cid}_trimmed.wav"
            _save_wav_mono(tmp_trim, sig)
            vmap = extract_audio_visemes(tmp_trim, fps=FPS, start_offset_s=cur_t)
            for f_idx, vis in vmap.items():
                visemes_by_role["marcus"][str(f_idx)] = vis
            tmp_trim.unlink(missing_ok=True)
            vo_tracks.append({"samples": sig, "start_s": cur_t, "gain_db": 0.2, "pan": -0.06})

        else:  # chant ("HUSS! HUSS! HUSS!")
            sig = huss_sig
            print(f"  [CHANT  ] {cid}: {len(sig)/SR:.2f}s | HUSS! HUSS! HUSS!")
            vo_tracks.append({"samples": sig, "start_s": cur_t, "gain_db": 1.2, "pan": 0.0})

        dur_s = len(sig) / SR
        cues.append({
            "id": cid,
            "role": role_remotion,
            "speaker": speaker,
            "style": style,
            "text": text_cap,
            "text_tts": text_tts,
            "start": round(cur_t, 3),
            "end": round(cur_t + dur_s, 3),
            "start_frame": int(round(cur_t * FPS)),
            "end_frame": int(round((cur_t + dur_s) * FPS)),
        })
        cur_t += dur_s

    total_s = round(cur_t + 1.55, 3)  # Let Milo + Leo groove cleanly out to the loop!
    total_frames = int(math.ceil(total_s * FPS))
    cue_map = {c["id"]: c for c in cues}

    # Exact Story Markers (Audio-First — 0.000ms drift!)
    markers = {
        "act1_start": 0.0,
        "huss_1": cue_map["c02_huss1"]["start"],
        "act2_start": cue_map["c03_every_night"]["start"] - 0.12,
        "milo_bday": cue_map["c05_milo_bday"]["start"],
        "act3_start": cue_map["c07_maya"]["start"] - 0.10,
        "huss_2": cue_map["c11_huss2"]["start"],
        "grind_montage_start": cue_map["c11_huss2"]["start"],
        "grind_montage_end": cue_map["c13_cup_intro"]["start"] - 0.15,
        "act4_start": cue_map["c13_cup_intro"]["start"] - 0.15,
        "marcus_taunt": cue_map["c15_marcus_taunt"]["start"],
        "huss_3": cue_map["c17_huss3"]["start"],
        "score_50": cue_map["c18_fifty_pts"]["end"] + 0.02,
        "dj_freeze_start": cue_map["c18_fifty_pts"]["end"] + 0.04,
        "dj_freeze_end": cue_map["c19_music_stopped"]["start"] - 0.05,
        "dialogue_start": cue_map["c20_marcus_walk"]["start"],
        "punch_party": cue_map["c23_punch_party"]["start"],
        "act5_start": cue_map["c24_next_night"]["start"] - 0.25,
        "huss_4": cue_map["c27_huss4"]["start"],
        "maya_guitar": cue_map["c28_maya_guitar"]["start"],
        "marcus_karate": cue_map["c29_marcus_karate"]["start"],
        "cole_pushups": cue_map["c30_cole_pushups"]["start"],
        "act6_start": cue_map["c32_friday_free"]["start"] - 0.18,
        "lights_on": cue_map["c33_threw_party"]["start"] - 0.28,
        "milo_reveal": cue_map["c34_only_guest"]["start"],
        "milo_meow": cue_map["c34_only_guest"]["end"] + 0.08,
        "huss_5": cue_map["c36_huss5"]["start"],
    }

    # Silent caption windows during pure comedy SFX beats (DJ freeze & lonely pause)
    silent_caption_windows = [
        [round(markers["dj_freeze_start"], 3), round(markers["dj_freeze_end"], 3)],
        [round(cue_map["c32_friday_free"]["end"] + 0.05, 3), round(cue_map["c33_threw_party"]["start"] - 0.08, 3)],
    ]

    # -----------------------------------------------------------------------
    # Real 48 kHz Studio WAV SFX Timeline (ZERO NumPy SFX Beeps!)
    # -----------------------------------------------------------------------
    sfx_events: list[dict[str, Any]] = []

    def _add_huss_sfx(t0: float, gain_db: float = -3.5) -> None:
        """Keep the authentic viral 'HUSS! HUSS! HUSS!' 100% crisp and uncluttered (no extra whoosh)."""
        return None

    # Act 1: Aerial dive ambience -> clean direct cut from "except me." into "HUSS! HUSS! HUSS!" (zero whoosh!)
    sfx_events.append({"category": "ambience", "name_hint": "amb_outdoor_park_01", "start_s": 0.0, "gain_db": -24.0})
    _add_huss_sfx(markers["huss_1"], gain_db=-3.0)

    # Act 2: Party cuts + Milo birthday meow!
    sfx_events.append({"category": "comedy_pop_boing", "name_hint": "pop_in_01", "start_s": cue_map["c04_kebab_disco"]["start"], "gain_db": -7.0})
    sfx_events.append({"category": "ui_chime_ding", "name_hint": "sparkle_magic_01", "start_s": cue_map["c05_milo_bday"]["start"] + 0.15, "gain_db": -8.0})
    sfx_events.append({"category": "cat_real", "name_hint": "cat_milo_viral_01", "start_s": cue_map["c05_milo_bday"]["end"] + 0.02, "gain_db": -1.5})

    # Act 3: Maya / Marcus / Principal Mr. Cole comedy pops + Grind Montage!
    sfx_events.append({"category": "whoosh", "name_hint": "whoosh_fast_01", "start_s": cue_map["c07_maya"]["start"], "offset_ms": -35.0, "gain_db": -7.5})
    sfx_events.append({"category": "comedy_pop_boing", "name_hint": "boing_spring_01", "start_s": cue_map["c08_marcus"]["start"] + 0.25, "gain_db": -8.5})
    sfx_events.append({"category": "comedy_pop_boing", "name_hint": "plop_comic_01", "start_s": cue_map["c09_cole"]["start"] + 0.35, "gain_db": -6.5})
    sfx_events.append({"category": "riser_boom", "name_hint": "sub_drop_short_01", "start_s": cue_map["c10_not_me"]["start"], "gain_db": -5.5})
    _add_huss_sfx(markers["huss_2"], gain_db=-2.5)
    # Day/Night whip-pan cuts + sneaker squeaks during grind montage
    sfx_events.append({"category": "foley_steps", "name_hint": "sneaker_squeak_01", "start_s": cue_map["c12_day_night"]["start"] - 0.10, "gain_db": -8.0})
    sfx_events.append({"category": "whoosh", "name_hint": "whoosh_fast_03", "start_s": cue_map["c12_day_night"]["start"] + 0.85, "offset_ms": -30.0, "gain_db": -5.5})
    sfx_events.append({"category": "ui_chime_ding", "name_hint": "ui_confirm_01", "start_s": cue_map["c12_day_night"]["end"] - 0.15, "gain_db": -6.5})

    # Act 4: Outdoor Campus Party Basketball Game + 50-Point Takeover + HARD RECORD SCRATCH!
    sfx_events.append({"category": "whoosh", "name_hint": "whoosh_transition_01", "start_s": markers["act4_start"], "offset_ms": -30.0, "gain_db": -6.0})
    sfx_events.append({"category": "foley_steps", "name_hint": "step_concrete_01", "start_s": cue_map["c14_party_hats"]["start"] + 0.60, "gain_db": -7.5})
    sfx_events.append({"category": "foley_steps", "name_hint": "step_concrete_02", "start_s": cue_map["c14_party_hats"]["start"] + 0.95, "gain_db": -7.5})
    sfx_events.append({"category": "whoosh", "name_hint": "whoosh_quick_01", "start_s": cue_map["c16_got_ball"]["start"], "offset_ms": -30.0, "gain_db": -5.5})
    _add_huss_sfx(markers["huss_3"], gain_db=-2.0)
    # Scoreboard tick 0 -> 18 -> 50 ascending chimes + impact boom!
    sfx_events.append({"category": "ui_chime_ding", "name_hint": "ui_levelup_01", "start_s": cue_map["c18_fifty_pts"]["start"], "gain_db": -5.0, "pitch_semitones": 0.0})
    sfx_events.append({"category": "ui_chime_ding", "name_hint": "ui_levelup_01", "start_s": cue_map["c18_fifty_pts"]["start"] + 0.48, "gain_db": -4.5, "pitch_semitones": 3.0})
    sfx_events.append({"category": "ui_chime_ding", "name_hint": "chime_success_01", "start_s": markers["score_50"] - 0.15, "gain_db": -3.5})
    # ICONIC DJ FREEZE: Real record scratch + hard silence!
    sfx_events.append({"category": "comedy_pop_boing", "name_hint": "record_scratch_01", "start_s": markers["dj_freeze_start"], "offset_ms": 0.0, "gain_db": 0.5})
    sfx_events.append({"category": "buzzer_alarm", "name_hint": "error_tone_01", "start_s": markers["dj_freeze_start"] + 0.16, "gain_db": -8.5})
    # Punchline bass hit ("While you were out partying.")
    sfx_events.append({"category": "riser_boom", "name_hint": "bass_808_boom_01", "start_s": cue_map["c23_punch_party"]["end"] - 0.08, "gain_db": -5.0})

    # Act 5: Eerie quiet night walk + Tower G Windows HUSS #4 + Grind reveals!
    sfx_events.append({"category": "ambience", "name_hint": "amb_night_dark_01", "start_s": markers["act5_start"], "gain_db": -16.0})
    sfx_events.append({"category": "foley_steps", "name_hint": "step_concrete_01", "start_s": cue_map["c24_next_night"]["start"] + 0.35, "gain_db": -9.0})
    sfx_events.append({"category": "foley_steps", "name_hint": "step_concrete_02", "start_s": cue_map["c24_next_night"]["start"] + 0.90, "gain_db": -9.0})
    sfx_events.append({"category": "comedy_pop_boing", "name_hint": "comic_question_01", "start_s": cue_map["c26_windows"]["start"] - 0.06, "gain_db": -6.5})
    _add_huss_sfx(markers["huss_4"], gain_db=-3.0)
    # Maya guitar / Marcus punching bag / Mr. Cole pushups Foley
    sfx_events.append({"category": "whoosh", "name_hint": "whoosh_fast_01", "start_s": markers["maya_guitar"], "offset_ms": -30.0, "gain_db": -7.0})
    sfx_events.append({"category": "ui_chime_ding", "name_hint": "chime_bright_01", "start_s": markers["maya_guitar"] + 0.25, "gain_db": -9.0})
    sfx_events.append({"category": "impact_slap", "name_hint": "punch_heavy_01", "start_s": markers["marcus_karate"] + 0.35, "gain_db": -4.0})
    sfx_events.append({"category": "impact_slap", "name_hint": "slap_crisp_01", "start_s": markers["marcus_karate"] + 0.85, "gain_db": -4.5})
    sfx_events.append({"category": "comedy_pop_boing", "name_hint": "boing_spring_02", "start_s": markers["cole_pushups"] + 0.45, "gain_db": -7.5})

    # Act 6: Friday night lonely bench -> Breaker lights ON -> Milo MEOW + Disco Finale + HUSS #5!
    sfx_events.append({"category": "ambience", "name_hint": "amb_night_dark_01", "start_s": markers["act6_start"], "gain_db": -17.0})
    sfx_events.append({"category": "foley_props", "name_hint": "breaker_switch_01", "start_s": markers["lights_on"], "offset_ms": 0.0, "gain_db": -1.5})
    sfx_events.append({"category": "ui_chime_ding", "name_hint": "sparkle_magic_02", "start_s": markers["lights_on"] + 0.14, "gain_db": -6.0})
    sfx_events.append({"category": "cat_real", "name_hint": "cat_milo_viral_01", "start_s": markers["milo_meow"], "gain_db": -0.8})
    sfx_events.append({"category": "cat_real", "name_hint": "cat_milo_viral_01", "start_s": cue_map["c35_best_dancer"]["end"] + 0.08, "gain_db": -2.5, "pitch_semitones": 1.2})
    _add_huss_sfx(markers["huss_5"], gain_db=-2.5)

    # -----------------------------------------------------------------------
    # User Real BGM Track (`TEMPOREX - Numbers Instrumental`) + Hard Silence Drops!
    # -----------------------------------------------------------------------
    real_bgm = _load_real_bgm_stereo(BGM_SOURCE_WAV, target_rms=0.14)
    bgm_segments = [
        # Acts 1–4 up to DJ Record Scratch (natural continuous groove -> HARD CHOP!)
        {
            "samples": real_bgm,
            "start_s": 0.0,
            "end_s": markers["dj_freeze_start"] + 0.02,
            "gain_db": -9.5,
            "loop": True,
        },
        # Subtle re-entry once Tower G lit windows reveal Maya / Marcus / Mr. Cole grinding
        {
            "samples": real_bgm[int(24.0 * SR) :],
            "start_s": markers["huss_4"],
            "end_s": cue_map["c32_friday_free"]["start"] - 0.12,
            "gain_db": -12.5,
            "loop": True,
        },
        # Joyful Drop Back In when string lights SNAP ON for Leo & Milo's finale dance!
        {
            "samples": real_bgm[int(0.0 * SR) :],
            "start_s": markers["lights_on"] + 0.12,
            "end_s": total_s,
            "gain_db": -7.5,
            "loop": True,
        },
    ]

    mute_bgm_windows = [
        # Hard dead silence from DJ record scratch through Marcus confrontation & empty night walk!
        (markers["dj_freeze_start"], markers["huss_4"] - 0.05),
        # Lonely Friday night pause before string lights snap on
        (cue_map["c32_friday_free"]["start"] - 0.10, markers["lights_on"] + 0.10),
    ]

    master_wav = BUILD_DIR / "mix_master.wav"
    print(f"[SoundCraft Mix] Mixing {len(vo_tracks)} VO + {len(sfx_events)} real Studio WAV SFX + {len(bgm_segments)} BGM beds...")
    mix_res = mix_episode_audio(
        vo_tracks=vo_tracks,
        sfx_events=sfx_events,
        bgm_segments=bgm_segments,
        out_wav=master_wav,
        room_preset="outdoor_campus",
        target_lufs=-11.5,
        use_soundcraft=True,
        duck_db=-15.0,
        mute_bgm_windows=mute_bgm_windows,
        duration_s=total_s,
    )

    timeline = {
        "episode_id": "school02_everybody_parties",
        "title": "In This School, Everybody Parties Except Me",
        "series": "In This School... (HCMUE-in-3D Studio V2)",
        "fps": FPS,
        "duration_s": total_s,
        "total_frames": total_frames,
        "markers": {k: round(float(v), 3) for k, v in markers.items()},
        "silent_caption_windows": silent_caption_windows,
        "cues": cues,
        "visemes": visemes_by_role,
        "audio_report": {
            "engine_used": mix_res["engine_used"],
            "loudness": mix_res["loudness"],
            "meets_spec": mix_res["meets_spec"],
            "sfx_count": len(sfx_events),
            "leo_wer_checks": wer_report,
        },
    }
    tl_path = BUILD_DIR / "timeline.json"
    tl_path.write_text(json.dumps(timeline, indent=2), encoding="utf-8")
    print(
        f"\n[DONE Ep02 Audio] {master_wav} ({total_s:.2f}s / {total_frames}f @ {FPS}fps)\n"
        f"  Engine: {mix_res['engine_used']} | Loudness: {mix_res['loudness']} | Meets spec: {mix_res['meets_spec']}"
    )
    return timeline


if __name__ == "__main__":
    build_episode02_audio()
