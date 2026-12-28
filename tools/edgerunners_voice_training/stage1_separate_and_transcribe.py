#!/usr/bin/env python3
"""
Stage 1: Isolate vocals (UVR-MDX-Net) for the 6 new David EN scenes + second half of GGST Lucy (180s-480s),
then transcribe ALL unmined stems on RTX 4050 CUDA faster-whisper into candidate utterances for CAM++ verification.
"""
from __future__ import annotations

import json
import os
import re
import sys
import wave
from pathlib import Path

import numpy as np
import soxr

REPO_ROOT = Path("/home/kimhoanglong/video-factory")
sys.path.insert(0, str(REPO_ROOT / "tools" / "rea-video"))

from rea_video.stems import SR as MDX_SR, load_stereo, separate as mdx_separate  # noqa: E402

AUDIO_ROOT = REPO_ROOT / "projects" / "edgerunners_short" / "audio"
RAW_DIR = AUDIO_ROOT / "raw"
STEM_DIR = AUDIO_ROOT / "stems_vocals"
WORK_DIR = REPO_ROOT / "tools" / "edgerunners_voice_training"
CAND_WAV_DIR = WORK_DIR / "tmp_candidates"
OUT_SR = 48000


def save_wav_mono(sig: np.ndarray, sr: int, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(sig, -0.98, 0.98) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def read_wav_mono(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as wf:
        sr = wf.getframerate()
        x = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return x, sr


def separate_new_sources() -> list[tuple[str, Path, str]]:
    """Returns list of (tag, stem_wav_path, kind) where kind in {'anime', 'studio'}."""
    STEM_DIR.mkdir(parents=True, exist_ok=True)
    results: list[tuple[str, Path, str]] = []

    # 1. Process all raw files not yet in stems_vocals
    for raw_wav in sorted(RAW_DIR.glob("*.wav")):
        tag = raw_wav.stem
        out_voc = STEM_DIR / f"{tag}_vocals48k.wav"
        kind = "studio" if "ggst_victory" in tag else "anime"
        if not (out_voc.exists() and out_voc.stat().st_size > 50_000):
            mix = load_stereo(raw_wav)
            if mix is None or mix.shape[1] < MDX_SR:
                continue
            print(f"  [MDX] {tag} ({mix.shape[1]/MDX_SR:.1f}s)...", flush=True)
            voc, _ = mdx_separate(mix, batch=2)
            voc_48k = soxr.resample(np.mean(voc, axis=0).astype(np.float32), MDX_SR, OUT_SR).astype(np.float32)
            save_wav_mono(voc_48k, OUT_SR, out_voc)
            print(f"  [OK] {out_voc.name}", flush=True)
        else:
            print(f"  [CACHED] {out_voc.name}", flush=True)
        results.append((tag, out_voc, kind))

    # 2. Also process the second chunk of lucy_ggst_victory (180s -> 460s = +4.6 min of pure studio Emi Lo!)
    ggst_raw = RAW_DIR / "lucy_ggst_victory_ph096d31zZ4.wav"
    ggst_part2 = STEM_DIR / "lucy_ggst_victory_part2_vocals48k.wav"
    if ggst_raw.exists() and not (ggst_part2.exists() and ggst_part2.stat().st_size > 50_000):
        mix = load_stereo(ggst_raw)
        if mix is not None and mix.shape[1] > 200 * MDX_SR:
            seg = mix[:, 180 * MDX_SR : min(mix.shape[1], 460 * MDX_SR)]
            print(f"  [MDX] lucy_ggst_victory_part2 ({seg.shape[1]/MDX_SR:.1f}s)...", flush=True)
            voc, _ = mdx_separate(seg, batch=2)
            voc_48k = soxr.resample(np.mean(voc, axis=0).astype(np.float32), MDX_SR, OUT_SR).astype(np.float32)
            save_wav_mono(voc_48k, OUT_SR, ggst_part2)
            print(f"  [OK] {ggst_part2.name}", flush=True)
    if ggst_part2.exists():
        results.append(("lucy_ggst_victory_part2", ggst_part2, "studio"))
    return results


def is_junk_text(txt: str) -> bool:
    low = txt.lower()
    bad_phrases = (
        "subscribe", "thank you for watching", "thanks for watching",
        "so get away", "another way to feel", "let yourself go",
        "turn away", "point of view", "stay at your house",
        "i want the stop guys", "in between your lines", "miss you all the time",
        "when you love me", "i was a monkey", "hey little stranger",
    )
    if any(b in low for b in bad_phrases):
        return True
    words = [w for w in re.sub(r"[^a-z0-9'\s]", " ", low).split() if w]
    if len(words) < 3:
        return True
    if len(words) >= 8 and len(set(words)) / len(words) < 0.40:
        return True
    return False


def transcribe_all(stems: list[tuple[str, Path, str]]) -> None:
    from faster_whisper import WhisperModel

    CAND_WAV_DIR.mkdir(parents=True, exist_ok=True)
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    model = WhisperModel("small", device="cuda", compute_type="float16")
    print("[WHISPER] Ready on CUDA float16", flush=True)

    # First: include our 47 already hand-verified David & Lucy clips as GOLD priority candidates!
    candidates: list[dict] = []
    manifest = json.loads((AUDIO_ROOT / "manifest.json").read_text(encoding="utf-8"))
    for spk in ("david", "lucy"):
        for c in manifest[spk]["clips"]:
            p = Path(c["abs_path"])
            if not p.exists():
                continue
            dur = float(c["duration_s"])
            if 1.8 <= dur <= 14.0:
                candidates.append({
                    "id": f"curated_{spk}_{p.stem}",
                    "speaker_hint": spk,
                    "trusted": True,
                    "kind": "studio" if "studio_" in p.name else "anime",
                    "source": c["scene"],
                    "emotion": c["emotion"],
                    "wav": str(p),
                    "duration_s": dur,
                    "text": c["text"],
                })

    # Second: mine extra utterances from the 6 NEW David stems + full Lucy Arasaka + GGST part1 & part2!
    mine_tags = {
        "david_ambulance_YCNMCu7MtIU",
        "david_install_sandy_k6RIZD5iwdA",
        "david_first_doc_bGW430OZO00",
        "david_maine_ep3_gcqQNSzXbEE",
        "david_rebecca__ZsgNFyPEAs",
        "david_tothetop_fFs-Au_nRdw",
        "lucy_arasaka_story_lRc6wgJHZXQ",
        "lucy_ggst_victory_ph096d31zZ4",
        "lucy_ggst_victory_part2",
        "david_cyberskeleton_iTiZgp4rmWc",
        "david_nightmare_SdGfCar7zJ4",
    }

    uid = 0
    for tag, stem_path, kind in stems:
        if tag not in mine_tags:
            continue
        sig, sr = read_wav_mono(stem_path)
        rms_full = float(np.sqrt(np.mean(sig * sig)) + 1e-9)
        gain = min(18.0, 0.14 / rms_full)
        sig_boost = np.clip(sig * gain, -0.98, 0.98)
        s16 = soxr.resample(sig_boost, sr, 16000).astype(np.float32)

        segs, info = model.transcribe(
            s16,
            language="en",
            beam_size=5,
            word_timestamps=True,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=260, speech_pad_ms=100),
            condition_on_previous_text=False,
        )
        if info.language != "en" and info.language_probability > 0.70:
            print(f"  [SKIP NON-EN] {tag} (lang={info.language} {info.language_probability:.2f})", flush=True)
            continue

        # Merge adjacent short segments into crisp 2.6s-9.5s utterances cleanly on pauses
        raw_segs = [s for s in segs if float(getattr(s, "no_speech_prob", 0.0)) < 0.60 and float(getattr(s, "avg_logprob", -0.5)) > -0.85]
        grouped: list[tuple[float, float, str]] = []
        cur_s: float | None = None
        cur_e: float = 0.0
        cur_t: list[str] = []

        def flush() -> None:
            nonlocal cur_s, cur_e, cur_t
            if cur_s is not None and cur_t:
                grouped.append((cur_s, cur_e, re.sub(r"\s+", " ", " ".join(cur_t)).strip()))
            cur_s, cur_e, cur_t = None, 0.0, []

        for s in raw_segs:
            st, en, tx = float(s.start), float(s.end), s.text.strip()
            if not tx:
                continue
            if cur_s is None:
                cur_s, cur_e, cur_t = st, en, [tx]
            elif (en - cur_s) <= 8.8 and (st - cur_e) < 0.75:
                cur_e = en
                cur_t.append(tx)
            else:
                flush()
                cur_s, cur_e, cur_t = st, en, [tx]
        flush()

        kept = 0
        for st, en, tx in grouped:
            st_p = max(0.0, st - 0.10)
            en_p = min(len(sig) / sr, en + 0.14)
            dur = en_p - st_p
            if not (2.2 <= dur <= 10.5) or is_junk_text(tx):
                continue
            chunk = sig[int(st_p * sr) : int(en_p * sr)]
            # Re-check local RMS on unboosted signal (avoid pure noise floor)
            if float(np.sqrt(np.mean(chunk * chunk))) < 0.004:
                continue
            out_w = CAND_WAV_DIR / f"cand_{uid:04d}_{tag}.wav"
            save_wav_mono(chunk, sr, out_w)
            candidates.append({
                "id": f"cand_{uid:04d}",
                "speaker_hint": "lucy" if tag.startswith("lucy_") else "unknown",
                "trusted": False,
                "kind": kind,
                "source": tag,
                "emotion": "studio" if kind == "studio" else "dialogue",
                "wav": str(out_w),
                "duration_s": round(dur, 2),
                "text": tx,
            })
            uid += 1
            kept += 1
        print(f"  [MINED] {tag} ({kind}) -> {kept} utterances", flush=True)

    out_json = WORK_DIR / "stage1_candidates.json"
    out_json.write_text(json.dumps(candidates, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[STAGE 1 DONE] {len(candidates)} total candidates -> {out_json}", flush=True)


if __name__ == "__main__":
    stems = separate_new_sources()
    transcribe_all(stems)
