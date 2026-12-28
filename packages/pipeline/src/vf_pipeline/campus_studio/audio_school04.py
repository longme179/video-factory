"""
VF Studio V3.4 (Aura Cinema) — Audio-First Multi-Voice & SoundCraft DAW Mix
for Episode 04: "IN THIS SCHOOL, THE AURA STONE MEASURES EVERY STUDENT... MINE BROKE IT"
(`school04_campus_aura`, ~82s @ 30fps).

USER-LOCKED EPISODE 04 SPECS:
  - Twist (Option A): "I didn't train in the mountains. I just registered for all my classes before the school portal crashed."
  - BGM: Act 1 mysterious Aura score (`@idlemerchantrng` stem) -> HARD DEAD SILENCE at freeze ->
    `INTERWORLD - METAMORPHOSIS (Slowed + Reverb)` MASSIVE PHONK BASS DROP synced to the
    Overhead Full-Campus Crimson-Black Aura Explosion!
  - Leo's Signature Aura: Crimson Red + Obsidian Black (`#ff1e3c` / `#060108`).
  - Voice Contract: ONLY Leo uses GPT-SoVITS v2 ITT (`itt_v2-e18.ckpt`); supporting cast use
    brisk presence-boosted Kokoro (`1.20x`, `+2.4..+2.8 dB`); authentic user WAVs for `HUSS!` & Milo.
"""

from __future__ import annotations

import json
import subprocess
import wave
from pathlib import Path
from typing import Any

import numpy as np

from vf_pipeline.campus_studio.soundcraft_mix import SR, mix_episode_audio
from vf_pipeline.three_forge.audio_visemes import extract_timeline_visemes
from vf_pipeline.voice.itt_engine import synth_itt_batch, synth_itt_line

REPO_ROOT = Path(__file__).resolve().parents[5]
EP_DIR = REPO_ROOT / "episodes" / "school04_campus_aura"
BUILD_DIR = EP_DIR / "build"
VO_CACHE = BUILD_DIR / "vo_cache"
KOKORO_ONNX = REPO_ROOT / "models" / "kokoro" / "kokoro-v1.0.onnx"
KOKORO_VOICES = REPO_ROOT / "models" / "kokoro" / "voices-v1.0.bin"
BGM_ACT1 = BUILD_DIR / "bgm_ep04.wav"
BGM_PHONK = BUILD_DIR / "bgm_phonk.wav"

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


def _load_stereo_norm(path: Path, target_rms: float = 0.16) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        ch = wf.getnchannels()
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    stereo = raw.reshape(-1, 2) if ch == 2 else np.stack([raw, raw], axis=1)
    rms = float(np.sqrt(np.mean(stereo**2) + 1e-12))
    if rms > 1e-6:
        stereo = np.clip(stereo * (target_rms / rms), -0.95, 0.95)
    return stereo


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


def _synth_kokoro_line(kokoro, text: str, voice: str, speed: float, out_wav: Path, af: str = "", target_rms: float = 0.25) -> np.ndarray:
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
    flt = af if af else "highpass=f=90,equalizer=f=2400:width_type=q:width=1.2:g=2.8"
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


# ---------------------------------------------------------------------------
# Episode 04 Script Items (VF Studio V3.4 — Aura Cinema):
# (id, remotion_role, speaker, caption_style, text_tts, text_caption, pre_gap_s, itt_style, speed)
# ---------------------------------------------------------------------------
SCRIPT_ITEMS: list[tuple[str, str, str, str, str, str, float, str, float]] = [
    # === ACT 1: FULL-CAMPUS AERIAL HOOK & 3-BEAT AURA ESCALATION ===
    ("c01_hook", "leo", "leo", "hook",
     "In this school, the Aura Stone measures every student's true power. Mine broke it.",
     "In this school, the *Aura Stone* measures every student's power. Mine broke it.",
     0.25, "viral", 1.07),
    ("c02_kevin_green", "leo", "leo", "calm",
     "That morning, my best friend Kevin went first and glowed green like a two A M iced coffee.",
     "Kevin went first—and glowed *GREEN* like a 2 AM iced coffee.",
     0.22, "viral", 1.08),
    ("c03_linda_sparks", "leo", "leo", "calm",
     "Our class monitor Linda touched it and threw bright sparks across the whole courtyard.",
     "Class monitor Linda threw bright sparks across the whole courtyard.",
     0.18, "viral", 1.08),
    ("c04_victor_gold", "leo", "leo", "calm",
     "Then the honor student Victor stepped up, and a massive golden aura blazed taller than Block A.",
     "Then honor student Victor stepped up—his *GOLD* aura blazed taller than Block A!",
     0.18, "hype", 1.08),
    ("c05_prof_strongest", "professor", "professor", "shout",
     "Strongest aura in a hundred semesters!",
     "STRONGEST AURA IN 100 SEMESTERS!",
     0.12, "kokoro", 1.20),
    ("c06_victor_bow", "leo", "leo", "calm",
     "Victor bowed to the crowd, not once, but twice.",
     "Victor bowed to the crowd. Twice.",
     0.18, "viral", 1.00),

    # === ACT 2: DEADPAN LEO -> 0.0 -> LAUGHTER -> WHISPER ===
    ("c07_my_turn", "leo", "leo", "calm",
     "Then it was my turn. I walked up slowly, put one hand on the Aura Stone, and nothing happened.",
     "Then it was my turn. I touched the stone… and *nothing* happened.",
     0.24, "viral", 1.06),
    ("c08_crowd_laugh", "leo", "leo", "calm",
     "Zero point zero. The whole campus laughed, and Victor laughed loudest.",
     "0.0. The whole campus laughed—and Victor laughed loudest.",
     0.18, "viral", 1.06),
    ("c09_victor_taunt", "kevin", "victor", "shout",
     "Show us your aura, kid!",
     "SHOW US YOUR AURA, KID!",
     0.12, "kokoro", 1.22),
    ("c10_leo_whisper", "leo", "leo", "whisper",
     "You don't want to see it.",
     "You don't want to see it.",
     0.24, "punchline", 0.98),
    ("c11_walked_away", "leo", "leo", "calm",
     "I shrugged, and walked away.",
     "I shrugged… and walked away.",
     0.22, "punchline", 1.02),

    # === ACT 3: DEAD SILENCE -> OBELISK CRACK -> MONOCHROME FREEZE -> OVERHEAD CRIMSON-BLACK EXPLOSION! ===
    ("c12_sound_stopped", "leo", "leo", "whisper",
     "Then every sound on campus stopped.",
     "Then every sound on campus stopped.",
     0.45, "punchline", 0.98),
    ("c13_stone_cracked", "leo", "leo", "calm",
     "Behind me, the giant stone split right down the middle.",
     "Behind me, the *Aura Stone* cracked straight in two.",
     0.72, "viral", 1.02),
    ("c14_color_drained", "leo", "leo", "calm",
     "All the color drained out of the school. Only I kept my color. My eyes burned crimson red.",
     "All color drained out of the school. Only *I* kept my color—my eyes burned *CRIMSON*.",
     0.35, "viral", 1.06),
    # 5.6-SECOND PURE-VISUAL OVERHEAD FULL-CAMPUS CRIMSON-BLACK AURA EXPLOSION + PHONK BASS DROP!
    # (`pre_gap = 5.65s` leaves the entire overhead aerial explosion uninterrupted by narration!)
    ("c15_noon_black", "leo", "leo", "whisper",
     "The whole school went dark beneath a crimson sky.",
     "The whole school went dark beneath a *crimson* sky.",
     5.65, "punchline", 1.02),
    ("c16_cold_liner", "leo", "leo", "whisper",
     "Your aura shows off, while mine does not have to.",
     "Your aura shows off. *Mine* doesn't have to.",
     0.45, "viral", 0.98),

    # === ACT 4: MILO SILVER/CRIMSON BOSS CAMEO + OPTION A PORTAL CRASH TWIST ===
    ("c17_milo_boss", "leo", "leo", "calm",
     "Even Milo the campus cat jumped on top of the shattered stone, and his eyes glowed red just like mine.",
     "Even *Milo* jumped on the shattered stone—his eyes glowing red like mine.",
     0.42, "viral", 1.06),
    ("c18_prof_shock", "professor", "professor", "shout",
     "Wait! How is your aura stronger than the Dean?!",
     "HOW IS YOUR AURA STRONGER THAN THE DEAN?!",
     0.18, "kokoro", 1.22),
    ("c19_portal_twist", "leo", "leo", "punch",
     "I didn't train in the mountains. I just registered for all my classes before the school portal crashed.",
     "\"I didn't train in the mountains. I just registered for classes *before the school portal crashed*.\"",
     0.22, "viral", 1.05),
    ("c20_huss_end", "leo", "chant", "shout",
     "HUSS! HUSS! HUSS!", "HUSS! HUSS! HUSS!",
     0.20, "chant", 1.0),
]


def build_episode04_audio() -> dict[str, Any]:
    from kokoro_onnx import Kokoro

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    VO_CACHE.mkdir(parents=True, exist_ok=True)
    kokoro = Kokoro(str(KOKORO_ONNX), str(KOKORO_VOICES))
    huss_sig = _load_huss_chant(VO_CACHE / "huss_triple_chant.wav")

    print(f"[Audio-First Ep04] Synthesizing {len(SCRIPT_ITEMS)} cues...")
    pending_leo = []
    for cid, _rr, speaker, _st, text_tts, _tc, _pg, itt_style, speed in SCRIPT_ITEMS:
        if speaker == "leo":
            wav_p = VO_CACHE / f"{cid}.wav"
            meta_p = wav_p.with_suffix(".json")
            if not (wav_p.exists() and wav_p.stat().st_size > 4000 and meta_p.exists()):
                pending_leo.append({
                    "id": cid,
                    "text": text_tts.replace("*", ""),
                    "style": itt_style,
                    "speed": speed,
                    "output": str(wav_p),
                })

    if pending_leo:
        print(f"  [LEO ITT BATCH] Loading GPT-SoVITS v2 once on GPU for {len(pending_leo)} lines...")
        batch_res = synth_itt_batch(pending_leo)
        for cid, meta in batch_res.items():
            (VO_CACHE / f"{cid}.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    cur_t = 0.0
    cues: list[dict[str, Any]] = []
    vo_tracks: list[dict[str, Any]] = []

    for cid, role_remotion, speaker, style, text_tts, text_cap, pre_gap, itt_style, speed in SCRIPT_ITEMS:
        cur_t += pre_gap
        wav_p = VO_CACHE / f"{cid}.wav"

        if speaker == "leo":
            # Clean TTS string (strip any stray markdown asterisks before synthesis)
            tts_clean = text_tts.replace("*", "")
            sig, meta = _synth_leo_itt(tts_clean, wav_p, style=itt_style, speed=speed)
            print(f"  [LEO ITT] {cid:20s}: {len(sig)/SR:.2f}s | WER={meta.get('wer')} | '{tts_clean[:56]}'")
            vo_tracks.append({"samples": sig, "start_s": cur_t, "gain_db": 0.9, "pan": 0.0})

        elif speaker == "victor":
            sig = _synth_kokoro_line(
                kokoro, text_tts, voice="am_michael", speed=speed, out_wav=wav_p,
                af="highpass=f=95,equalizer=f=2400:width_type=q:width=1.2:g=2.8",
                target_rms=0.26,
            )
            print(f"  [VICTOR ] {cid:20s}: {len(sig)/SR:.2f}s | '{text_tts}' (DEEP VOICE BOOST!)")
            vo_tracks.append({"samples": sig, "start_s": cur_t, "gain_db": 2.4, "pan": -0.05})

        elif speaker == "professor":
            sig = _synth_kokoro_line(
                kokoro, text_tts, voice="bm_george", speed=speed, out_wav=wav_p,
                af="highpass=f=95,equalizer=f=2400:width_type=q:width=1.1:g=3.2,compand=attacks=0.01:decays=0.08:points=-70/-70|-24/-18|-6/-4|0/-2",
                target_rms=0.27,
            )
            print(f"  [PROF   ] {cid:20s}: {len(sig)/SR:.2f}s | '{text_tts}' (DEEP VOICE BOOST!)")
            vo_tracks.append({"samples": sig, "start_s": cur_t, "gain_db": 2.8, "pan": 0.04})

        else:
            sig = huss_sig
            print(f"  [CHANT  ] {cid:20s}: {len(sig)/SR:.2f}s | HUSS! HUSS! HUSS!")
            vo_tracks.append({"samples": sig, "start_s": cur_t, "gain_db": 1.0, "pan": 0.0})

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

    total_s = round(cur_t + 0.80, 2)
    cmap = {c["id"]: c for c in cues}

    # Combine VO into clean mono stem for 30fps lip-sync viseme extraction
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

    # Key cinema anchors
    t_silence_start = round(cmap["c12_sound_stopped"]["start"] - 0.12, 3)
    t_crack_impact = round(cmap["c12_sound_stopped"]["end"] + 0.18, 3)
    t_overhead_drop = round(cmap["c14_color_drained"]["end"] + 0.25, 3)
    t_milo_meow = round(cmap["c17_milo_boss"]["end"] + 0.03, 3)

    # Real 48 kHz studio WAV SFX — strictly in clean post-speech gaps (Voice Priority Law!)
    sfx_events: list[dict[str, Any]] = [
        # 3-beat aura reveals
        {"category": "ui_chime_ding", "name_hint": "sparkle_magic_01", "start_s": cmap["c02_kevin_green"]["end"] + 0.02, "gain_db": -8.0},
        {"category": "ui_chime_ding", "name_hint": "sparkle_magic_02", "start_s": cmap["c03_linda_sparks"]["end"] + 0.02, "gain_db": -7.5},
        {"category": "riser_boom", "name_hint": "dramatic_hit_boom_01", "start_s": cmap["c04_victor_gold"]["end"] + 0.02, "gain_db": -7.0},
        # 0.0 Aura awkward fail buzz right after "nothing happened"
        {"category": "buzzer_alarm", "name_hint": "error_tone_01", "start_s": cmap["c07_my_turn"]["end"] + 0.02, "gain_db": -8.5},
        # OBELISK CRACK + SUB-BASS IMPACT during dead silence!
        {"category": "impact_slap", "name_hint": "glass_crunch_01", "start_s": t_crack_impact, "gain_db": -4.0},
        {"category": "riser_boom", "name_hint": "sub_drop_medium_01", "start_s": t_crack_impact + 0.04, "gain_db": -3.5},
        # OVERHEAD FULL-CAMPUS CRIMSON-BLACK AURA EXPLOSION! (Double cinematic boom + 808 right on Phonk Drop!)
        {"category": "riser_boom", "name_hint": "cinematic_boom_01", "start_s": t_overhead_drop, "gain_db": -2.5},
        {"category": "riser_boom", "name_hint": "bass_808_boom_01", "start_s": t_overhead_drop + 0.08, "gain_db": -3.0},
        # Authentic user Milo meow right after Milo jumps onto cracked obelisk!
        {"category": "cat_real", "name_hint": "cat_milo_viral_01", "start_s": t_milo_meow, "gain_db": -2.5, "pan": 0.12},
        # Crowd collapse thud right after portal crash twist finishes!
        {"category": "impact_slap", "name_hint": "bodyfall_thud_01", "start_s": cmap["c19_portal_twist"]["end"] + 0.03, "gain_db": -5.5},
    ]

    # TWO-ACT BGM ARCHITECTURE:
    #   Act 1 (0 -> t_silence_start): @idlemerchantrng atmospheric aura score (`bgm_ep04.wav`)
    #   Dead Silence (t_silence_start -> t_overhead_drop): 0 dB total silence for freeze & obelisk crack!
    #   Act 2 (t_overhead_drop -> end): INTERWORLD - METAMORPHOSIS (Slowed + Reverb) SLAMMING IN
    #                                   at exact 12.6s Phonk Bass Drop!
    bgm_act1 = _load_stereo_norm(BGM_ACT1, target_rms=0.14)
    bgm_phonk = _load_stereo_norm(BGM_PHONK, target_rms=0.19)
    # Jump straight into the 12.6s monster Phonk bass drop at `t_overhead_drop`!
    phonk_drop_slice = bgm_phonk[int(12.6 * SR):]

    bgm_segments = [
        {"samples": bgm_act1[int(4.0 * SR):], "start_s": 0.0, "end_s": t_silence_start, "gain_db": -10.5, "loop": True},
        {"samples": phonk_drop_slice, "start_s": t_overhead_drop, "end_s": total_s, "gain_db": -6.8, "loop": True},
    ]
    mute_bgm_windows = [(t_silence_start, t_overhead_drop)]

    mix_master = BUILD_DIR / "mix_master.wav"
    mix_res = mix_episode_audio(
        vo_tracks=vo_tracks,
        sfx_events=sfx_events,
        bgm_segments=bgm_segments,
        out_wav=mix_master,
        room_preset="outdoor_campus",
        target_lufs=-11.5,
        use_soundcraft=True,
        duck_db=-15.5,
        mute_bgm_windows=mute_bgm_windows,
        duration_s=total_s,
    )

    visemes = extract_timeline_visemes({"cues": cues}, wav_path=vo_stem_wav, fps=FPS)
    manifest = {
        "episode_id": "school04_campus_aura",
        "fps": FPS,
        "duration_s": total_s,
        "total_frames": int(round(total_s * FPS)),
        "mix_master": str(mix_master),
        "vo_stem": str(vo_stem_wav),
        "bgm_sources": {
            "act1": "@idlemerchantrng Aura Movie Stem",
            "act2_drop": "INTERWORLD - METAMORPHOSIS (Slowed + Reverb) [https://www.youtube.com/watch?v=Kii1mdfiX3Y] @ 12.6s bass drop",
        },
        "anchors": {
            "t_silence_start": t_silence_start,
            "t_crack_impact": t_crack_impact,
            "t_overhead_drop": t_overhead_drop,
            "t_milo_meow": t_milo_meow,
        },
        "loudness": mix_res,
        "cues": cues,
        "visemes": visemes,
    }
    out_json = BUILD_DIR / "audio_manifest.json"
    out_json.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[Audio-First Ep04 DONE] {total_s:.2f}s ({manifest['total_frames']}f @ {FPS}fps) -> {out_json}")
    print(f"  Anchors: silence={t_silence_start}s | crack={t_crack_impact}s | PHONK DROP={t_overhead_drop}s | milo={t_milo_meow}s")
    print(f"  Loudness: {mix_res}")
    return manifest


if __name__ == "__main__":
    build_episode04_audio()
