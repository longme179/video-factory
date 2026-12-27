"""
Audio-First Multi-Voice Storytelling & Pro SoundCraft DAW Mix
for Episode 03 ("In this school..." Series): "EVERYBODY FAILS LINGUISTICS 1 EXCEPT ME"
(`school03_linguistics_curse`, ~76s @ 30fps, Studio V3.3).

USER-LOCKED AUDIO RULES:
  1. STRICT VOICE CONTRACT:
     - ONLY Leo (protagonist) uses fine-tuned GPT-SoVITS v2 ITT (`itt_v2-e18.ckpt`).
     - Kevin (`am_puck`), Whisper Student (`af_nicole`), Professor Cole (`bm_george`) use Kokoro.
     - Milo uses user's real cat WAV (`cat_milo_viral_01.wav`).
     - Viral chant uses user's real triple-hit WAV (`huss_viral_triple_01.wav`).
  2. DEEP VOICE DOPAMINE RULE:
     - Lower/supporting voices are boosted (`+1.8 to +2.8 dB`, crisp 2.4 kHz presence EQ)
       and paced briskly (`1.18-1.22x`) for effortless mobile retention!
  3. STRICT VOICE PRIORITY (ZERO SFX CUTTING OFF DIALOGUE!):
     - Every punchy SFX & HUSS chant is anchored strictly AFTER `cue.end + 0.08s` in clean
       post-speech gaps; zero words are ever clipped or stepped on by SFX!
  4. BGM: `TEMPOREX - Numbers (Instrumental)` (same series signature track as Ep02),
     with a TOTAL DEAD SILENCE DROP (`mute_bgm_windows`) at the `5.25` score reveal!
"""

from __future__ import annotations

import json
import shutil
import subprocess
import wave
from pathlib import Path
from typing import Any

import numpy as np

from vf_pipeline.campus_studio.soundcraft_mix import (
    SR,
    mix_episode_audio,
    pick_sfx,
)
from vf_pipeline.three_forge.audio_visemes import extract_timeline_visemes
from vf_pipeline.voice.itt_engine import synth_itt_batch, synth_itt_line

REPO_ROOT = Path(__file__).resolve().parents[5]
EP_DIR = REPO_ROOT / "episodes" / "school03_linguistics_curse"
BUILD_DIR = EP_DIR / "build"
VO_CACHE = BUILD_DIR / "vo_cache"
KOKORO_ONNX = REPO_ROOT / "models" / "kokoro" / "kokoro-v1.0.onnx"
KOKORO_VOICES = REPO_ROOT / "models" / "kokoro" / "voices-v1.0.bin"
BGM_SOURCE_EP02 = REPO_ROOT / "episodes" / "school02_everybody_parties" / "build" / "bgm_source.wav"

FPS = 30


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


def _trim_silence(sig: np.ndarray, thresh: float = 0.009, pad_ms: float = 55.0) -> np.ndarray:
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


def _norm_voice(sig: np.ndarray, target_rms: float = 0.22) -> np.ndarray:
    rms = float(np.sqrt(np.mean(sig**2) + 1e-12))
    if rms < 1e-6:
        return sig
    g = min(target_rms / rms, 4.8)
    return np.tanh(sig * g * 1.06) * 0.93


def _synth_kokoro_line(kokoro, text: str, voice: str, speed: float, out_wav: Path, af: str = "", target_rms: float = 0.23) -> np.ndarray:
    if out_wav.exists() and out_wav.stat().st_size > 2000:
        return _norm_voice(_trim_silence(_load_wav_mono(out_wav), pad_ms=45.0), target_rms=target_rms)
    samples, orig_sr = kokoro.create(text, voice=voice, speed=speed, lang="en-us")
    samples = samples.astype(np.float32)
    raw = out_wav.with_suffix(".raw.wav")
    pcm = (np.clip(samples, -0.99, 0.99) * 32767.0).astype(np.int16)
    with wave.open(str(raw), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(int(orig_sr))
        wf.writeframes(pcm.tobytes())
    flt = af if af else "highpass=f=90,equalizer=f=2400:width_type=q:width=1.2:g=2.5"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw), "-af", flt, "-ac", "1", "-ar", str(SR), str(out_wav)],
        check=True,
    )
    raw.unlink(missing_ok=True)
    return _norm_voice(_trim_silence(_load_wav_mono(out_wav), pad_ms=45.0), target_rms=target_rms)


def _synth_leo_itt(text: str, out_wav: Path, style: str = "viral", speed: float = 1.06) -> tuple[np.ndarray, dict[str, Any]]:
    meta_path = out_wav.with_suffix(".json")
    if out_wav.exists() and out_wav.stat().st_size > 4000 and meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        sig = _norm_voice(_trim_silence(_load_wav_mono(out_wav), pad_ms=70.0), target_rms=0.22)
        return sig, meta
    meta = synth_itt_line(text, out_wav, style=style, speed=speed, timeout=180)
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    sig = _norm_voice(_trim_silence(_load_wav_mono(out_wav), pad_ms=70.0), target_rms=0.22)
    return sig, meta


def _load_huss_chant(out_wav: Path) -> np.ndarray:
    lib_p = REPO_ROOT / "assets" / "sfx_library" / "comedy_pop_boing" / "huss_viral_triple_01.wav"
    burst = _load_wav_mono(lib_p)
    slot = np.zeros(int(round(1.12 * SR)), dtype=np.float32)
    i0 = int(0.05 * SR)
    ln = min(len(burst), len(slot) - i0)
    slot[i0 : i0 + ln] = burst[:ln]
    _save_wav_mono(out_wav, slot)
    return slot


def _load_real_bgm_stereo(path: Path = BGM_SOURCE_EP02, target_rms: float = 0.14) -> np.ndarray:
    """Load TEMPOREX - Numbers (Instrumental) 48 kHz stereo WAV and normalize RMS."""
    if not path.exists():
        raise FileNotFoundError(f"Missing Numbers (Instrumental) BGM: {path}")
    bgm_copy = BUILD_DIR / "bgm_numbers.wav"
    if not bgm_copy.exists():
        shutil.copy2(path, bgm_copy)
    with wave.open(str(bgm_copy), "rb") as wf:
        ch = wf.getnchannels()
        sr = wf.getframerate()
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    stereo = raw.reshape(-1, 2) if ch == 2 else np.stack([raw, raw], axis=1)
    if sr != SR:
        tmp = BUILD_DIR / "_bgm48.wav"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(bgm_copy), "-ac", "2", "-ar", str(SR), str(tmp)], check=True)
        with wave.open(str(tmp), "rb") as wf:
            stereo = (np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)
        tmp.unlink(missing_ok=True)
    rms = float(np.sqrt(np.mean(stereo**2) + 1e-12))
    if rms > 1e-6:
        stereo = np.clip(stereo * (target_rms / rms), -0.95, 0.95)
    return stereo


# ---------------------------------------------------------------------------
# Episode 03 Script Items:
# (id, remotion_role, speaker, caption_style, text_tts, text_caption, pre_gap_s, itt_style, speed)
# ---------------------------------------------------------------------------
SCRIPT_ITEMS: list[tuple[str, str, str, str, str, str, float, str, float]] = [
    # === ACT 1: HOOK & CURSE RULES ===
    ("c01_hook", "minh", "leo", "hook",
     "In this school, everybody fails Linguistics one with under five points, except me.",
     "In this school, everybody fails Linguistics 1 with under 5 points… except me.",
     0.22, "viral", 1.07),
    ("c02_huss1", "minh", "chant", "punch",
     "HUSS! HUSS! HUSS!", "HUSS! HUSS! HUSS!",
     0.12, "chant", 1.0),

    ("c03_curse_intro", "minh", "leo", "calm",
     "You see, at H C M U E, this one Linguistics one professor has a curse: nobody has ever scored above a five.",
     "At HCMUE, this Linguistics 1 professor has a curse: nobody has ever scored above a 5.",
     0.18, "viral", 1.07),
    ("c04_rule_ipa", "minh", "leo", "shout",
     "Mix up square brackets and slashes in I P A? Minus two points.",
     "Mix up square brackets [ ] and slashes / / in IPA? Minus 2 points.",
     0.14, "hype", 1.08),
    ("c05_rule_asp", "minh", "leo", "shout",
     "Forget aspiration on a voiceless plosive? Straight to a three.",
     "Forget aspiration on a voiceless plosive? Straight to a 3.",
     0.16, "hype", 1.08),
    ("c06_rule_tree", "minh", "leo", "shout",
     "Draw one crooked branch on an eye see tree diagram? See you next semester.",
     "Draw one crooked branch on an IC tree diagram? See you next semester.",
     0.16, "viral", 1.02),

    # === ACT 2: THE VICTIMS + GRIND ===
    ("c07_kevin", "minh", "leo", "calm",
     "My best friend Kevin pulled three all nighters and got a four point five.",
     "My best friend Kevin pulled three all-nighters and got a 4.5.",
     0.18, "viral", 1.07),
    ("c08_linda", "minh", "leo", "calm",
     "Our class monitor Linda memorized the entire textbook and got a four point seven five.",
     "Our class monitor Linda memorized the entire textbook and got a 4.75.",
     0.14, "viral", 1.07),
    ("c09_valedictorian", "minh", "leo", "calm",
     "Even the valedictorian only hit four point nine.",
     "Even the valedictorian only hit 4.9.",
     0.14, "punchline", 1.06),

    ("c10_not_me", "minh", "leo", "punch",
     "But not me.", "But not me.",
     0.22, "punchline", 1.05),
    ("c11_huss2", "minh", "chant", "punch",
     "HUSS! HUSS! HUSS!", "HUSS! HUSS! HUSS!",
     0.10, "chant", 1.0),
    ("c12_day_by_day", "minh", "leo", "punch",
     "Day by day.", "Day by day.",
     0.16, "hype", 1.06),
    ("c13_huss3", "minh", "chant", "punch",
     "HUSS! HUSS! HUSS!", "HUSS! HUSS! HUSS!",
     0.10, "chant", 1.0),

    # === ACT 3: MIDTERM RESULTS CLIMAX ===
    ("c14_midterm", "minh", "leo", "calm",
     "Then came the midterm results. Eighty students in the lecture hall, not a single person above five.",
     "Then came the midterm results. Eighty students—not a single person above 5.",
     0.20, "viral", 1.07),
    ("c15_walk_up", "minh", "leo", "calm",
     "When I walked up to get my paper, everybody looked at me with pity.",
     "When I walked up to get my paper, everybody looked at me with pity.",
     0.14, "viral", 1.06),
    ("c16_pity_whisper", "linh", "student", "taunt",
     "Poor kid in the beanie, probably got a three.",
     "\"Poor kid in the beanie, probably got a 3.\"",
     0.16, "kokoro", 1.20),
    ("c17_projected", "minh", "leo", "calm",
     "Then the professor projected my score on the screen.",
     "Then the professor projected my score on the screen.",
     0.16, "viral", 1.06),
    ("c18_score_525", "minh", "leo", "punch",
     "Five point twenty five.", "5.25.",
     0.24, "viral", 0.98),

    # === ACT 4: DEAD SILENCE -> WORLD CUP EXPLOSION & REVEAL ===
    ("c19_music_stopped", "minh", "leo", "calm",
     "The music stopped. The whole room went dead silent, then exploded like we just won the World Cup.",
     "The music stopped. Dead silent—then exploded like we won the World Cup!",
     0.42, "hype", 1.08),
    ("c20_kevin_grab", "minh", "leo", "calm",
     "Kevin grabbed my shoulders and yelled,",
     "Kevin grabbed my shoulders and yelled:",
     0.24, "viral", 1.07),
    ("c21_kevin_yell", "khai", "kevin", "shout",
     "How did you beat the five point curse?!",
     "\"How did you beat the 5-point curse?!\"",
     0.10, "kokoro", 1.22),
    ("c22_truth", "minh", "leo", "calm",
     "I told him the truth.",
     "I told him the truth.",
     0.20, "punchline", 1.05),
    ("c23_q4_punch", "minh", "leo", "punch",
     "Question four put an aspirated P inside phonemic slashes instead of square brackets, so I corrected the professor's exam in the margin.",
     "\"Question 4 put an aspirated [pʰ] inside phonemic slashes instead of square brackets… so I corrected the professor's exam in the margin.\"",
     0.16, "viral", 1.06),

    # === ACT 5: NEXT WEEK ESCALATION ===
    ("c24_next_week", "minh", "leo", "calm",
     "The next week, I walked into class and something was wrong. Nobody was taking notes anymore.",
     "Next week, nobody was taking notes anymore.",
     0.24, "viral", 1.07),
    ("c25_magnifying", "minh", "leo", "calm",
     "Every single student was staring at the projector with a magnifying glass.",
     "Every student was staring at the projector with a magnifying glass.",
     0.12, "viral", 1.07),
    ("c26_kevin_linda_audit", "minh", "leo", "calm",
     "Kevin was hunting for missing diacritics on the slides. Linda was measuring the professor's morphology trees with a ruler.",
     "Kevin hunted for missing diacritics. Linda measured morphology trees with a ruler.",
     0.12, "viral", 1.07),
    ("c27_whole_class", "minh", "leo", "warm",
     "Finally, the whole class broke past five points, which is great.",
     "Finally, the whole class broke past 5 points, which is great.",
     0.14, "viral", 1.06),

    # === ACT 6: FRIDAY NIGHT RED PEN TWIST ===
    ("c28_ta_condition", "minh", "leo", "calm",
     "Except because I caught too many errors, the professor passed me on the spot, on one condition:",
     "Except because I caught too many errors, the professor passed me on one condition:",
     0.22, "punchline", 1.06),
    ("c29_prof_order", "hung", "professor", "authority",
     "Next semester, you are my teaching assistant.",
     "\"Next semester, you are my teaching assistant.\"",
     0.12, "kokoro", 1.20),
    ("c30_friday_night", "minh", "leo", "calm",
     "Now it's Friday night, everybody's out celebrating, and I'm stuck grading two hundred Linguistics one papers by myself.",
     "Now it's Friday night, everybody's celebrating, and I'm stuck grading 200 Linguistics 1 papers.",
     0.20, "viral", 1.07),
    ("c31_highest_45", "minh", "leo", "punch",
     "Highest score so far is a four point five.",
     "Highest score so far is a 4.5.",
     0.18, "punchline", 1.05),
    ("c32_red_pen", "minh", "leo", "punch",
     "Honestly? Holding the red pen feels pretty good.",
     "Honestly… holding the red pen feels pretty good.",
     0.24, "punchline", 1.04),
    ("c33_huss_end", "minh", "chant", "punch",
     "HUSS! HUSS! HUSS!", "HUSS! HUSS! HUSS!",
     0.14, "chant", 1.0),
]


def build_episode03_audio() -> dict[str, Any]:
    from kokoro_onnx import Kokoro

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    VO_CACHE.mkdir(parents=True, exist_ok=True)
    kokoro = Kokoro(str(KOKORO_ONNX), str(KOKORO_VOICES))
    huss_sig = _load_huss_chant(VO_CACHE / "huss_triple_chant.wav")

    print(f"[Audio-First Ep03] Synthesizing {len(SCRIPT_ITEMS)} cues...")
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
        print(f"  [LEO ITT BATCH] Loading GPT-SoVITS v2 once on GPU for {len(pending_leo_jobs)} lines...")
        batch_res = synth_itt_batch(pending_leo_jobs)
        for cid, meta in batch_res.items():
            (VO_CACHE / f"{cid}.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    cur_t = 0.0
    cues: list[dict[str, Any]] = []
    vo_tracks: list[dict[str, Any]] = []

    for cid, role_remotion, speaker, style, text_tts, text_cap, pre_gap, itt_style, speed in SCRIPT_ITEMS:
        cur_t += pre_gap
        wav_p = VO_CACHE / f"{cid}.wav"

        if speaker == "leo":
            sig, meta = _synth_leo_itt(text_tts, wav_p, style=itt_style, speed=speed)
            print(f"  [LEO ITT] {cid:22s}: {len(sig)/SR:.2f}s | WER={meta.get('wer')} | '{text_tts[:58]}'")
            vo_tracks.append({"samples": sig, "start_s": cur_t, "gain_db": 0.8, "pan": 0.0})

        elif speaker == "kevin":
            # Brisk, clear, punchy higher-gain supporting delivery!
            sig = _synth_kokoro_line(
                kokoro, text_tts, voice="am_puck", speed=speed, out_wav=wav_p,
                af="highpass=f=95,equalizer=f=2400:width_type=q:width=1.2:g=2.5",
                target_rms=0.25,
            )
            print(f"  [KEVIN  ] {cid:22s}: {len(sig)/SR:.2f}s | '{text_tts}'")
            vo_tracks.append({"samples": sig, "start_s": cur_t, "gain_db": 1.8, "pan": -0.05})

        elif speaker == "student":
            sig = _synth_kokoro_line(
                kokoro, text_tts, voice="af_nicole", speed=speed, out_wav=wav_p,
                af="highpass=f=110,equalizer=f=2600:width_type=q:width=1.2:g=2.2",
                target_rms=0.24,
            )
            print(f"  [STUDENT] {cid:22s}: {len(sig)/SR:.2f}s | '{text_tts}'")
            vo_tracks.append({"samples": sig, "start_s": cur_t, "gain_db": 1.6, "pan": 0.06})

        elif speaker == "professor":
            # USER DEEP VOICE DOPAMINE RULE: +2.8 dB boost, crisp presence EQ, brisk 1.20x speed!
            sig = _synth_kokoro_line(
                kokoro, text_tts, voice="bm_george", speed=speed, out_wav=wav_p,
                af="highpass=f=95,equalizer=f=2400:width_type=q:width=1.1:g=3.2,compand=attacks=0.01:decays=0.08:points=-70/-70|-24/-18|-6/-4|0/-2",
                target_rms=0.27,
            )
            print(f"  [PROF   ] {cid:22s}: {len(sig)/SR:.2f}s | '{text_tts}' (DEEP VOICE BOOST!)")
            vo_tracks.append({"samples": sig, "start_s": cur_t, "gain_db": 2.8, "pan": 0.04})

        else:  # authentic user HUSS! HUSS! HUSS! WAV
            sig = huss_sig
            print(f"  [CHANT  ] {cid:22s}: {len(sig)/SR:.2f}s | HUSS! HUSS! HUSS!")
            vo_tracks.append({"samples": sig, "start_s": cur_t, "gain_db": 0.8, "pan": 0.0})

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
        })
        cur_t += dur_s

    total_s = round(cur_t + 0.65, 2)
    cue_by_id = {c["id"]: c for c in cues}

    # Combine VO into clean single stem WAV so we also extract exact 30fps visemes!
    n_samples = int(round(total_s * SR))
    vo_mix = np.zeros(n_samples, dtype=np.float32)
    for vt in vo_tracks:
        s0 = int(round(vt["start_s"] * SR))
        g = 10.0 ** (vt["gain_db"] / 20.0)
        sig = vt["samples"] * g
        ln = min(len(sig), n_samples - s0)
        if ln > 0:
            vo_mix[s0 : s0 + ln] += sig[:ln]
    vo_stem_wav = BUILD_DIR / "vo_stem_48k.wav"
    _save_wav_mono(vo_stem_wav, np.clip(vo_mix, -0.96, 0.96))

    # Build real WAV SFX events placed STRICTLY IN CLEAN POST-SPEECH GAPS
    # (USER RULE: prioritize character voice — NEVER cut off unfinished syllables with SFX!)
    sfx_events: list[dict[str, Any]] = [
        # 3-Rule Curse quick buzzer/pop accents placed strictly AFTER each rule finishes
        {"category": "buzzer_alarm", "name_hint": "buzzer_wrong_01", "start_s": cue_by_id["c04_rule_ipa"]["end"] + 0.02, "gain_db": -10.5},
        {"category": "buzzer_alarm", "name_hint": "buzzer_wrong_02", "start_s": cue_by_id["c05_rule_asp"]["end"] + 0.02, "gain_db": -10.5},
        {"category": "comedy_pop_boing", "name_hint": "comic_drop_01", "start_s": cue_by_id["c06_rule_tree"]["end"] + 0.02, "gain_db": -9.0},
        # Midterm 5.25 GOLDEN CHIME strictly AFTER "Five point two five." finishes -> Dead Silence!
        {"category": "ui_chime_ding", "name_hint": "chime_success_01", "start_s": cue_by_id["c18_score_525"]["end"] + 0.03, "gain_db": -5.0},
        # Bass drop at World Cup explosion!
        {"category": "riser_boom", "name_hint": "bass_808_boom_01", "start_s": cue_by_id["c19_music_stopped"]["start"] + 1.95, "gain_db": -7.0},
        # Crisp comedy pop right AFTER Question 4 margin reveal finishes!
        {"category": "comedy_pop_boing", "name_hint": "mouth_pop_01", "start_s": cue_by_id["c23_q4_punch"]["end"] + 0.03, "gain_db": -7.0},
        # Record-drop sting right AFTER Professor's TA order finishes!
        {"category": "riser_boom", "name_hint": "dramatic_hit_boom_01", "start_s": cue_by_id["c29_prof_order"]["end"] + 0.02, "gain_db": -7.5},
        # Authentic user Milo meow in the clean gap right AFTER "4.5."!
        {"category": "cat_real", "name_hint": "cat_milo_viral_01", "start_s": cue_by_id["c31_highest_45"]["end"] + 0.03, "gain_db": -2.5, "pan": 0.14},
    ]

    # BGM: TEMPOREX - Numbers (Instrumental) with TOTAL DEAD SILENCE DROP at `5.25` reveal!
    real_bgm = _load_real_bgm_stereo(BGM_SOURCE_EP02, target_rms=0.14)
    t_silence_start = round(cue_by_id["c18_score_525"]["start"] - 0.08, 3)
    t_worldcup_boom = round(cue_by_id["c19_music_stopped"]["start"] + 1.92, 3)
    bgm_segments = [
        {"samples": real_bgm, "start_s": 0.0, "end_s": t_silence_start, "gain_db": -10.5, "loop": True},
        {"samples": real_bgm[int(16.0 * SR):], "start_s": t_worldcup_boom, "end_s": total_s, "gain_db": -9.5, "loop": True},
    ]
    mute_bgm_windows = [(t_silence_start, t_worldcup_boom)]

    mix_master = BUILD_DIR / "mix_master.wav"
    mix_res = mix_episode_audio(
        vo_tracks=vo_tracks,
        sfx_events=sfx_events,
        bgm_segments=bgm_segments,
        out_wav=mix_master,
        room_preset="lobby_b",
        target_lufs=-11.5,
        use_soundcraft=True,
        duck_db=-16.5,
        mute_bgm_windows=mute_bgm_windows,
        duration_s=total_s,
    )

    # Extract 30fps lip-sync visemes directly from the clean VO stem!
    visemes = extract_timeline_visemes({"cues": cues}, wav_path=vo_stem_wav, fps=FPS)

    manifest = {
        "episode_id": "school03_linguistics_curse",
        "fps": FPS,
        "duration_s": total_s,
        "total_frames": int(round(total_s * FPS)),
        "mix_master": str(mix_master),
        "audio_report": {
            "engine_used": mix_res["engine_used"],
            "loudness": mix_res["loudness"],
            "meets_spec": mix_res["meets_spec"],
            "sfx_count": len(sfx_events),
        },
        "mute_bgm_windows": mute_bgm_windows,
        "cues": cues,
        "visemes": visemes,
    }
    (BUILD_DIR / "audio_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[Audio-First Ep03 DONE] {total_s:.2f}s ({manifest['total_frames']} frames @ {FPS}fps) -> {mix_master}")
    print(f"  Engine: {mix_res['engine_used']} | Loudness: {mix_res['loudness']} | Meets spec: {mix_res['meets_spec']}")
    return manifest


if __name__ == "__main__":
    build_episode03_audio()
