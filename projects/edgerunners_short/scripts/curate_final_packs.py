#!/usr/bin/env python3
"""
Curate verified, millisecond-cut, broadcast-mastered 48 kHz WAV audio libraries
for David Martinez (Zach Aguilar) and Lucy (Emi Lo) from Cyberpunk: Edgerunners.

Outputs:
  projects/edgerunners_short/audio/
    ├── david/clips/*.wav              (23 verified David clips, 48kHz PCM, -16 LUFS)
    ├── david/voice_clone_ref/         (Gold ~8-10s studio reference WAV + txt)
    ├── lucy/clips/*.wav               (24 verified Lucy clips: 16 Anime + 8 GGST Studio)
    ├── lucy/voice_clone_ref/          (Gold ~8-10s studio reference WAV + txt)
    ├── duets/                         (4 iconic full scenes: dry vocals + original mix)
    ├── manifest.json                  (machine-readable index)
    └── CATALOG.md                     (human-readable catalog with transcripts & emotions)
"""
from __future__ import annotations

import json
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np

REPO_ROOT = Path("/home/kimhoanglong/video-factory")
AUDIO_ROOT = REPO_ROOT / "projects" / "edgerunners_short" / "audio"
RAW_DIR = AUDIO_ROOT / "raw"
STEM_DIR = AUDIO_ROOT / "stems_vocals"

SR = 48000

# Each spec: (filename, source_stem_prefix, [(start_s, end_s), ...], emotion, scene_label, transcript)
DAVID_SPECS: list[tuple[str, str, list[tuple[float, float]], str, str, str]] = [
    (
        "david_01_never_losing_it.wav",
        "david_built_different_0sxXyLJe2N8",
        [(0.00, 2.35)],
        "confident",
        "Ep 7 — Built Different",
        "I'm never gonna end up losing it like he did.",
    ),
    (
        "david_02_built_different_full.wav",
        "david_built_different_0sxXyLJe2N8",
        [(12.80, 22.00)],
        "iconic / confident",
        "Ep 7 — Built Different",
        "I don't know, tough to say. It just feels right. Like, it's always been a part of me. I'm built different.",
    ),
    (
        "david_03_built_different_punch.wav",
        "david_built_different_0sxXyLJe2N8",
        [(20.55, 22.00)],
        "hook / signature",
        "Ep 7 — Built Different",
        "I'm built different.",
    ),
    (
        "david_04_feel_the_sun.wav",
        "duet_moon_bd_cAZQQxl-N60",
        [(14.95, 19.70)],
        "joyful / amazed",
        "Ep 2 — Moon BD",
        "Whoa! Check out this resolution! I can feel the fucking sun!",
    ),
    (
        "david_05_totally_preem.wav",
        "duet_moon_bd_cAZQQxl-N60",
        [(32.25, 34.80)],
        "playful / excited",
        "Ep 2 — Moon BD",
        "No way! This is totally preem!",
    ),
    (
        "david_06_so_why_me.wav",
        "duet_moon_bd_cAZQQxl-N60",
        [(144.50, 148.30)],
        "shy / tender",
        "Ep 2 — Moon BD",
        "Uh, so, like, why me?",
    ),
    (
        "david_07_i_think_so_too.wav",
        "duet_moon_bd_cAZQQxl-N60",
        [(161.20, 162.65)],
        "warm / romantic",
        "Ep 2 — Moon BD",
        "I think so too.",
    ),
    (
        "david_08_not_holding_a_grudge.wav",
        "duet_moon_promise_V5OVEnoFLK0",
        [(57.95, 66.35)],
        "earnest / casual",
        "Ep 4 — Rooftop Moon Promise",
        "Okay, so maybe I was angry. But it ain't like I'm holding a grudge. Wouldn't have jumped that raging psycho if I was.",
    ),
    (
        "david_09_maine_thinks_i_got_what_it_takes.wav",
        "duet_moon_promise_V5OVEnoFLK0",
        [(79.10, 83.65)],
        "determined",
        "Ep 4 — Rooftop Moon Promise",
        "We back to the 'you're no merc' thing? Maine thinks I got what it takes.",
    ),
    (
        "david_10_nowhere_else_to_go.wav",
        "duet_moon_promise_V5OVEnoFLK0",
        [(104.45, 112.05)],
        "passionate / intense",
        "Ep 4 — Rooftop Moon Promise",
        "What's that even mean? How am I any different from you? I got nowhere else to go. This is it. We're exactly the same.",
    ),
    (
        "david_11_fly_you_to_the_moon_promise.wav",
        "duet_moon_promise_V5OVEnoFLK0",
        [(117.80, 123.60)],
        "iconic / romantic",
        "Ep 4 — Rooftop Moon Promise",
        "I'm gonna take you there myself. Fly you to the moon. That's a promise.",
    ),
    (
        "david_12_i_wont.wav",
        "duet_moon_promise_V5OVEnoFLK0",
        [(154.00, 155.45)],
        "soft / solemn",
        "Ep 4 — Rooftop Moon Promise",
        "I won't.",
    ),
    (
        "david_13_turn_back_the_clock.wav",
        "duet_lucy_david_ep2_pf-FzrhE2s0",
        [(0.00, 3.15)],
        "wistful / quiet",
        "Ep 8 — Apartment Distance",
        "You and me again. Turn back the clock.",
    ),
    (
        "david_14_because_you_dont_trust_me.wav",
        "duet_lucy_david_ep2_pf-FzrhE2s0",
        [(18.45, 20.30)],
        "hurt / quiet",
        "Ep 8 — Apartment Distance",
        "Because you don't trust me.",
    ),
    (
        "david_15_go_our_separate_ways.wav",
        "duet_lucy_david_ep2_pf-FzrhE2s0",
        [(27.90, 31.95)],
        "heartbroken",
        "Ep 8 — Apartment Distance",
        "Maybe we should, you know, go our separate ways.",
    ),
    (
        "david_16_stronger_meds.wav",
        "david_ripperdoc_zzRbm8Irtnk",
        [(47.25, 49.70)],
        "desperate / angry",
        "Ep 8 — Ripperdoc Clinic",
        "Just give me fucking stronger meds, then!",
    ),
    (
        "david_17_take_my_money.wav",
        "david_ripperdoc_zzRbm8Irtnk",
        [(58.65, 63.70)],
        "angry / gritty",
        "Ep 8 — Ripperdoc Clinic",
        "Listen, didn't come here for your gonk jokes. Just take my fucking money.",
    ),
    (
        "david_18_sorry_doc.wav",
        "david_ripperdoc_zzRbm8Irtnk",
        [(88.25, 91.65)],
        "remorseful / soft",
        "Ep 8 — Ripperdoc Clinic",
        "I'm sorry, Doc. You didn't deserve that.",
    ),
    (
        "david_19_use_it_or_die.wav",
        "david_cyberskeleton_iTiZgp4rmWc",
        [(0.05, 5.15)],
        "heroic / resolved",
        "Ep 9 — CyberSkeleton",
        "I use it or we're all gonna die. Don't see any other options.",
    ),
    (
        "david_20_lucy_gonna_save_her.wav",
        "david_cyberskeleton_iTiZgp4rmWc",
        [(65.85, 67.70)],
        "focused / tender",
        "Ep 9 — CyberSkeleton",
        "Lucy... gonna go save her.",
    ),
    (
        "david_21_getting_lucy_out.wav",
        "david_cyberskeleton_iTiZgp4rmWc",
        [(137.85, 146.70)],
        "heroic / speech",
        "Ep 9 — CyberSkeleton",
        "Faraday's gonna regret playing us like gonks, and we're getting Lucy out of there. Maine said everyone gets a fair shake. It's the only way I operate, too.",
    ),
    (
        "david_22_protect_you_from_this_city.wav",
        "duet_last_moments_7XgLjxxP2C4",
        [(77.70, 89.55)],
        "tragic / emotional",
        "Ep 10 — Last Moments",
        "It's the only way I could protect you from this damn city. Just too many I couldn't save before. My mom, Maine, and the others in our crew. Couldn't let that happen, not to you too.",
    ),
    (
        "david_23_thats_my_dream_finale.wav",
        "duet_last_moments_7XgLjxxP2C4",
        [(99.55, 113.90)],
        "iconic / tragic finale",
        "Ep 10 — Last Moments",
        "I ain't worth it, Lucy. Besides, I got nothing left. But you still have a dream to stick around for. I need you to see it through. That's my dream. Honestly, nothing else ever really mattered.",
    ),
]

LUCY_SPECS: list[tuple[str, str, list[tuple[float, float]], str, str, str]] = [
    (
        "lucy_01_personal_link_sun.wav",
        "duet_moon_bd_cAZQQxl-N60",
        [(19.85, 26.85)],
        "warm / playful",
        "Ep 2 — Moon BD",
        "That's through your personal link. It's what allows you to feel the heat of the sun. Of course, you'd be fried crispy if I gave you the actual temp.",
    ),
    (
        "lucy_02_first_time_shown_anyone.wav",
        "duet_moon_bd_cAZQQxl-N60",
        [(138.50, 141.00)],
        "intimate / soft",
        "Ep 2 — Moon BD",
        "First time I've shown anyone this.",
    ),
    (
        "lucy_03_just_felt_right_good_team.wav",
        "duet_moon_bd_cAZQQxl-N60",
        [(149.25, 159.75)],
        "warm / romantic",
        "Ep 2 — Moon BD",
        "I don't know, I guess it just felt right. Got this feeling... I think you and I'd make a pretty good team.",
    ),
    (
        "lucy_04_jumps_into_the_fire.wav",
        "duet_moon_promise_V5OVEnoFLK0",
        [(68.05, 77.80)],
        "tender / knowing",
        "Ep 4 — Rooftop Moon Promise",
        "No, you would've. You're the guy who jumps into the fire to rescue someone. Even when you know you're gonna get burned. Just that type.",
    ),
    (
        "lucy_05_good_edgerunner.wav",
        "duet_moon_promise_V5OVEnoFLK0",
        [(85.00, 91.65)],
        "gentle / reassuring",
        "Ep 4 — Rooftop Moon Promise",
        "It's not that. I know you'll make a good edgerunner. Already are, I think.",
    ),
    (
        "lucy_06_make_a_name_by_how_you_die.wav",
        "duet_moon_promise_V5OVEnoFLK0",
        [(93.60, 104.25)],
        "iconic / philosophical",
        "Ep 4 — Rooftop Moon Promise",
        "You don't make a name for yourself as a cyberpunk by how you live. You make a name by how you die. It's not the life or the end you deserve.",
    ),
    (
        "lucy_07_worlds_apart.wav",
        "duet_moon_promise_V5OVEnoFLK0",
        [(111.95, 113.65)],
        "melancholic",
        "Ep 4 — Rooftop Moon Promise",
        "You and I are worlds apart.",
    ),
    (
        "lucy_08_dont_want_you_to_die.wav",
        "duet_moon_promise_V5OVEnoFLK0",
        [(133.55, 135.75)],
        "iconic / vulnerable",
        "Ep 4 — Rooftop Moon Promise",
        "I don't want you to die on me.",
    ),
    (
        "lucy_09_need_a_little_more_time.wav",
        "duet_lucy_david_ep2_pf-FzrhE2s0",
        [(6.15, 9.30)],
        "guarded / soft",
        "Ep 8 — Apartment Distance",
        "Can't quite do that yet. Need just a little more time.",
    ),
    (
        "lucy_10_not_what_i_want.wav",
        "duet_lucy_david_ep2_pf-FzrhE2s0",
        [(32.15, 34.45)],
        "pleading / emotional",
        "Ep 8 — Apartment Distance",
        "No, wait! That's not what I want!",
    ),
    (
        "lucy_11_sorry_david_wait_for_me.wav",
        "duet_lucy_david_ep2_pf-FzrhE2s0",
        [(40.70, 44.10), (51.85, 55.45)],
        "heartbreaking / soft",
        "Ep 8 — Apartment Distance",
        "I'm sorry, David, but I just, I gotta go. We'll talk when I get home. Please, wait for me.",
    ),
    (
        "lucy_12_arasaka_childhood_monologue.wav",
        "lucy_arasaka_story_lRc6wgJHZXQ",
        [(2.95, 17.30)],
        "cinematic narration / calm",
        "Ep 7 — Arasaka Story",
        "I was born in another country, raised in an Arasaka facility. There were 13 of us, kids who passed a proficiency test, were tagged to become Netrunners. Kids who wouldn't be missed anywhere else.",
    ),
    (
        "lucy_13_dream_we_never_questioned.wav",
        "lucy_arasaka_story_lRc6wgJHZXQ",
        [(21.80, 34.10)],
        "cinematic narration / poignant",
        "Ep 7 — Arasaka Story",
        "That dream got us through the toughest days, the toughest training. It's the dream we were given. A dream we never questioned. One day, training was done.",
    ),
    (
        "lucy_14_chasing_our_own_dream.wav",
        "lucy_arasaka_story_lRc6wgJHZXQ",
        [(127.65, 136.50)],
        "iconic / cinematic narration",
        "Ep 7 — Arasaka Story",
        "We were chasing someone else's dream, throwing down our lives to do it. So we realized, if we're goners, why not die chasing our own dream?",
    ),
    (
        "lucy_15_never_looked_back.wav",
        "lucy_arasaka_story_lRc6wgJHZXQ",
        [(153.50, 160.20)],
        "haunting / quiet",
        "Ep 7 — Arasaka Story",
        "I ran and ran, heard shots, my friends' screams, but I never looked back.",
    ),
    (
        "lucy_16_all_i_ever_wanted_was_for_you_to_live.wav",
        "duet_last_moments_7XgLjxxP2C4",
        [(69.00, 77.20), (91.70, 99.00)],
        "iconic / tragic finale",
        "Ep 10 — Last Moments",
        "And I knew you would die if you did. I didn't want any of this. Didn't want to watch you die. You never had to save me. All I ever wanted was for you... was for you to live.",
    ),
    # Ultra-clean studio voice lines from Guilty Gear Strive (official Emi Lo recording — ideal for Voice Cloning!)
    (
        "lucy_studio_01_living_on_the_edge.wav",
        "lucy_ggst_victory_ph096d31zZ4",
        [(18.90, 29.10)],
        "studio-clean / calm",
        "GGST Official (Emi Lo)",
        "Looks like you've been living on the edge. Takes a lot of guts to hold onto hope like you have. You'd survive longer than most in Night City.",
    ),
    (
        "lucy_studio_02_sandevistan_tier.wav",
        "lucy_ggst_victory_ph096d31zZ4",
        [(59.45, 61.95), (67.05, 69.70)],
        "studio-clean / impressed",
        "GGST Official (Emi Lo)",
        "My optics could barely keep up. I mean, shit, that was Sandevistan tier.",
    ),
    (
        "lucy_studio_03_noble_vibe_night_city.wav",
        "lucy_ggst_victory_ph096d31zZ4",
        [(168.80, 173.40)],
        "studio-clean / cool",
        "GGST Official (Emi Lo)",
        "Got a real noble vibe, you know? Rare trait in Night City.",
    ),
    (
        "lucy_studio_04_hopeless_romantic.wav",
        "lucy_ggst_victory_ph096d31zZ4",
        [(52.90, 58.75)],
        "studio-clean / teasing",
        "GGST Official (Emi Lo)",
        "And you're a hopeless romantic. You're a total mess, choom.",
    ),
    (
        "lucy_studio_05_no_chrome.wav",
        "lucy_ggst_victory_ph096d31zZ4",
        [(63.20, 66.65)],
        "studio-clean / dry",
        "GGST Official (Emi Lo)",
        "Speed like that with no chrome? Give me a break.",
    ),
    (
        "lucy_studio_06_not_cyberware.wav",
        "lucy_ggst_victory_ph096d31zZ4",
        [(75.35, 85.40)],
        "studio-clean / thoughtful",
        "GGST Official (Emi Lo)",
        "Not cyberware, but also not not. Yeah, I guess it's not really so different.",
    ),
    (
        "lucy_studio_07_cardio_royalty.wav",
        "lucy_ggst_victory_ph096d31zZ4",
        [(11.90, 19.00)],
        "studio-clean / wry",
        "GGST Official (Emi Lo)",
        "Well, at least I got some cardio in. Gotta say, not what I'd expect of royalty.",
    ),
    (
        "lucy_studio_08_overwritten_by_emotions.wav",
        "lucy_ggst_victory_ph096d31zZ4",
        [(152.20, 156.20)],
        "studio-clean / cool",
        "GGST Official (Emi Lo)",
        "Overwritten by emotions. Care to explain?",
    ),
]

DUET_SCENES = [
    ("scene01_ep2_moon_bd", "duet_moon_bd_cAZQQxl-N60", "Ep 2 — Moon Braindance Scene"),
    ("scene02_ep4_moon_promise", "duet_moon_promise_V5OVEnoFLK0", "Ep 4 — Rooftop 'Fly You To The Moon' Promise"),
    ("scene03_ep8_separate_ways", "duet_lucy_david_ep2_pf-FzrhE2s0", "Ep 8 — Apartment 'Wait For Me'"),
    ("scene04_ep10_last_moments", "duet_last_moments_7XgLjxxP2C4", "Ep 10 — David & Lucy's Last Moments"),
]


def read_wav_mono(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        assert wf.getframerate() == SR, f"Unexpected SR {wf.getframerate()} for {path}"
        return np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0


def export_mastered_clip(src_wav: Path, spans: list[tuple[float, float]], dst_wav: Path) -> float:
    sig = read_wav_mono(src_wav)
    parts: list[np.ndarray] = []
    gap = np.zeros(int(SR * 0.22), dtype=np.float32)
    for i, (t0, t1) in enumerate(spans):
        a = max(0, int(t0 * SR))
        b = min(len(sig), int(t1 * SR))
        chunk = sig[a:b].copy()
        fade = min(int(SR * 0.015), max(1, len(chunk) // 10))
        if len(chunk) > fade * 2:
            chunk[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)
            chunk[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
        if i > 0:
            parts.append(gap)
        parts.append(chunk)
    merged = np.concatenate(parts) if parts else np.zeros(SR, dtype=np.float32)

    dst_wav.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst_wav.with_suffix(".rawtmp.wav")
    pcm = (np.clip(merged, -0.98, 0.98) * 32767.0).astype(np.int16)
    with wave.open(str(tmp), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    # Studio conditioning: 70Hz highpass, gentle spectral denoise (-28dB floor), broadcast -16 LUFS loudnorm
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(tmp),
            "-af", "highpass=f=70,afftdn=nf=-28,loudnorm=I=-16:TP=-1.0:LRA=11",
            "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le",
            str(dst_wav),
        ],
        check=True,
    )
    tmp.unlink(missing_ok=True)
    return round(len(merged) / SR, 2)


def build_pack() -> None:
    david_dir = AUDIO_ROOT / "david" / "clips"
    lucy_dir = AUDIO_ROOT / "lucy" / "clips"
    duets_dir = AUDIO_ROOT / "duets"
    for d in [david_dir, lucy_dir, duets_dir, AUDIO_ROOT / "david" / "voice_clone_ref", AUDIO_ROOT / "lucy" / "voice_clone_ref"]:
        d.mkdir(parents=True, exist_ok=True)

    manifest: dict = {
        "project": "Cyberpunk: Edgerunners Cinematic Short — Voice Audio Pack",
        "format": "48 kHz, 16-bit PCM WAV, Mono (clips) / Stereo (original mixes), -16 LUFS broadcast mastered",
        "isolation_engine": "UVR-MDX-NET-Inst_HQ_3.onnx + 70Hz HPF + afftdn -28dB + EBU R128 loudnorm",
        "david": {"voice_actor": "Zach Aguilar (EN)", "clips": [], "voice_clone_ref": {}},
        "lucy": {"voice_actor": "Emi Lo (EN)", "clips": [], "voice_clone_ref": {}},
        "duets": [],
    }

    # Export David clips
    for fname, src_prefix, spans, emotion, scene, text in DAVID_SPECS:
        src = STEM_DIR / f"{src_prefix}_vocals48k.wav"
        dst = david_dir / fname
        dur = export_mastered_clip(src, spans, dst)
        manifest["david"]["clips"].append({
            "file": str(dst.relative_to(AUDIO_ROOT)),
            "abs_path": str(dst),
            "duration_s": dur,
            "emotion": emotion,
            "scene": scene,
            "text": text,
        })

    # Export Lucy clips
    for fname, src_prefix, spans, emotion, scene, text in LUCY_SPECS:
        src = STEM_DIR / f"{src_prefix}_vocals48k.wav"
        dst = lucy_dir / fname
        dur = export_mastered_clip(src, spans, dst)
        manifest["lucy"]["clips"].append({
            "file": str(dst.relative_to(AUDIO_ROOT)),
            "abs_path": str(dst),
            "duration_s": dur,
            "emotion": emotion,
            "scene": scene,
            "text": text,
        })

    # Gold Voice-Clone Reference WAVs (~8-10s cleanest solo speech per character)
    david_ref_wav = AUDIO_ROOT / "david" / "voice_clone_ref" / "david_gold_ref_48k.wav"
    david_ref_txt = AUDIO_ROOT / "david" / "voice_clone_ref" / "david_gold_ref.txt"
    shutil.copy2(david_dir / "david_02_built_different_full.wav", david_ref_wav)
    david_ref_text = "I don't know, tough to say. It just feels right. Like, it's always been a part of me. I'm built different."
    david_ref_txt.write_text(david_ref_text + "\n", encoding="utf-8")
    manifest["david"]["voice_clone_ref"] = {
        "wav": str(david_ref_wav),
        "txt": str(david_ref_txt),
        "text": david_ref_text,
        "duration_s": 9.2,
    }

    lucy_ref_wav = AUDIO_ROOT / "lucy" / "voice_clone_ref" / "lucy_gold_ref_48k.wav"
    lucy_ref_txt = AUDIO_ROOT / "lucy" / "voice_clone_ref" / "lucy_gold_ref.txt"
    shutil.copy2(lucy_dir / "lucy_studio_01_living_on_the_edge.wav", lucy_ref_wav)
    lucy_ref_text = "Looks like you've been living on the edge. Takes a lot of guts to hold onto hope like you have. You'd survive longer than most in Night City."
    lucy_ref_txt.write_text(lucy_ref_text + "\n", encoding="utf-8")
    manifest["lucy"]["voice_clone_ref"] = {
        "wav": str(lucy_ref_wav),
        "txt": str(lucy_ref_txt),
        "text": lucy_ref_text,
        "duration_s": 10.2,
    }

    # Export Full Iconic Duet Scenes (both dry vocals & original stereo mix)
    for out_name, src_prefix, title in DUET_SCENES:
        dry_src = STEM_DIR / f"{src_prefix}_vocals48k.wav"
        raw_src = RAW_DIR / f"{src_prefix}.wav"
        dry_dst = duets_dir / f"{out_name}_dry_vocals_48k.wav"
        raw_dst = duets_dir / f"{out_name}_original_mix_48k.wav"
        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-i", str(dry_src),
                "-af", "highpass=f=70,loudnorm=I=-16:TP=-1.0:LRA=11",
                "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le",
                str(dry_dst),
            ],
            check=True,
        )
        shutil.copy2(raw_src, raw_dst)
        manifest["duets"].append({
            "title": title,
            "dry_vocals": str(dry_dst),
            "original_mix": str(raw_dst),
        })

    # Clean up temporary intermediate candidates directory
    cand_dir = AUDIO_ROOT / "candidates"
    if cand_dir.exists():
        shutil.rmtree(cand_dir)
    (AUDIO_ROOT / "candidates_index.json").unlink(missing_ok=True)

    # Write manifest.json
    manifest_p = AUDIO_ROOT / "manifest.json"
    manifest_p.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Write clean human-readable CATALOG.md
    lines = [
        "# Cyberpunk: Edgerunners — David Martinez & Lucy High-Quality Audio Catalog",
        "",
        "- **Format:** 48 kHz, 16-bit PCM WAV, Broadcast-Mastered (`-16 LUFS`, `-1.0 dBTP`), UVR-MDX-Net dry vocal isolation + 70 Hz HPF + gentle spectral denoise.",
        f"- **David Martinez (Zach Aguilar — EN):** {len(manifest['david']['clips'])} verified clips ({sum(c['duration_s'] for c in manifest['david']['clips']):.1f}s total)",
        f"- **Lucy / Lucyna Kushinada (Emi Lo — EN):** {len(manifest['lucy']['clips'])} verified clips ({sum(c['duration_s'] for c in manifest['lucy']['clips']):.1f}s total — 16 Anime Dialogue + 8 GGST Official Studio Game Lines)",
        f"- **Full Iconic Duet Scenes:** {len(manifest['duets'])} scenes (both `dry_vocals_48k.wav` and `original_mix_48k.wav`)",
        "",
        "## David Martinez (`david/clips/`)",
        "",
        "| File | Dur | Emotion / Vibe | Scene | Transcript |",
        "| :--- | ---: | :--- | :--- | :--- |",
    ]
    for c in manifest["david"]["clips"]:
        lines.append(f"| `{Path(c['file']).name}` | {c['duration_s']:.1f}s | {c['emotion']} | {c['scene']} | \"{c['text']}\" |")

    lines += [
        "",
        "## Lucy (`lucy/clips/`)",
        "",
        "| File | Dur | Emotion / Vibe | Scene | Transcript |",
        "| :--- | ---: | :--- | :--- | :--- |",
    ]
    for c in manifest["lucy"]["clips"]:
        lines.append(f"| `{Path(c['file']).name}` | {c['duration_s']:.1f}s | {c['emotion']} | {c['scene']} | \"{c['text']}\" |")

    lines += [
        "",
        "## Voice-Cloning Gold References",
        f"- **David Gold Ref (9.2s):** `{david_ref_wav}`",
        f"- **Lucy Gold Ref (10.2s):** `{lucy_ref_wav}`",
        "",
        "## Full Iconic Duet Scenes (`duets/`)",
    ]
    for d in manifest["duets"]:
        lines.append(f"- **{d['title']}**: `{Path(d['dry_vocals']).name}` / `{Path(d['original_mix']).name}`")

    (AUDIO_ROOT / "CATALOG.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[SUCCESS] David: {len(manifest['david']['clips'])} clips ({sum(c['duration_s'] for c in manifest['david']['clips']):.1f}s) | Lucy: {len(manifest['lucy']['clips'])} clips ({sum(c['duration_s'] for c in manifest['lucy']['clips']):.1f}s) | Duets: {len(manifest['duets'])}")


if __name__ == "__main__":
    build_pack()
