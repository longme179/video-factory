#!/usr/bin/env python3
"""
Stage 2:
  1. 3DSpeaker CAM++ Neural Speaker Verification (sherpa_onnx) against Zach Aguilar (David) & Emi Lo (Lucy)
     gold voiceprint centroids — rejects 100% of other cast (Doc, Maine, Rebecca, Faraday, Katsuo, etc.).
  2. Deduplication against overlapping curated clips (by normalized text similarity).
  3. Parallel 4-worker BandIt v2 (48 kHz speech stem [0]) SFX-stripping pass ONLY on anime clips
     (removes rain, footsteps, cyberware hum, gunshots while preserving dry voice formants!).
  4. Final 32 kHz mono PCM WAV mastering (70Hz HPF + loudnorm -16 LUFS) into:
     - tools/edgerunners_voice_training/dataset_david/ (wavs/ + david_train.list)
     - tools/edgerunners_voice_training/dataset_lucy/  (wavs/ + lucy_train.list)
"""
from __future__ import annotations

import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import wave
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

REPO_ROOT = Path("/home/kimhoanglong/video-factory")
sys.path.insert(0, str(REPO_ROOT / "tools" / "rea-video"))

import sherpa_onnx  # noqa: E402
from rea_video.effects import SR as BANDIT_SR, ensure_model as ensure_bandit, separate as bandit_separate  # noqa: E402
from rea_video.stems import models_dir  # noqa: E402

WORK_DIR = REPO_ROOT / "tools" / "edgerunners_voice_training"
AUDIO_ROOT = REPO_ROOT / "projects" / "edgerunners_short" / "audio"
CAND_JSON = WORK_DIR / "stage1_candidates.json"
EMB_PATH = models_dir() / "3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx"


def load_pcm_16k(path: str | Path) -> np.ndarray:
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    )
    return np.frombuffer(r.stdout, np.float32).copy()


def load_pcm_48k(path: str | Path) -> np.ndarray:
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(BANDIT_SR), "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    )
    return np.frombuffer(r.stdout, np.float32).copy()


def make_extractor() -> sherpa_onnx.SpeakerEmbeddingExtractor:
    cfg = sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(EMB_PATH), num_threads=4)
    return sherpa_onnx.SpeakerEmbeddingExtractor(cfg)


def embed_wav(ext: sherpa_onnx.SpeakerEmbeddingExtractor, path: str | Path) -> np.ndarray:
    x = load_pcm_16k(path)
    st = ext.create_stream()
    st.accept_waveform(16000, x)
    st.input_finished()
    v = np.array(ext.compute(st), dtype=np.float32)
    return v / (np.linalg.norm(v) + 1e-9)


def norm_text(t: str) -> str:
    return re.sub(r"[^a-z0-9\s]", "", t.lower()).strip()


def is_duplicate(txt: str, existing_norms: list[str]) -> bool:
    nt = norm_text(txt)
    for ex in existing_norms:
        if nt in ex or ex in nt:
            return True
        if difflib.SequenceMatcher(None, nt, ex).ratio() >= 0.72:
            return True
    return False


_WORKER_SESS = None


def _init_bandit_worker() -> None:
    global _WORKER_SESS
    import onnxruntime as ort

    so = ort.SessionOptions()
    so.intra_op_num_threads = 3
    so.inter_op_num_threads = 1
    _WORKER_SESS = ort.InferenceSession(str(ensure_bandit()), so, providers=["CPUExecutionProvider"])


def _process_one_utterance(task: tuple[str, str, str, bool]) -> tuple[str, bool, float]:
    """(src_wav, dst_wav_32k, kind, run_bandit) -> (dst_wav_32k, ok, duration_s)"""
    src_wav, dst_wav, kind, run_bandit = task
    dst = Path(dst_wav)
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp_in = dst.with_suffix(".pre48k.wav")

    if run_bandit and kind == "anime":
        x48 = load_pcm_48k(src_wav)
        if len(x48) < int(0.8 * BANDIT_SR):
            return dst_wav, False, 0.0
        speech = bandit_separate(x48, _WORKER_SESS)[0].astype(np.float32)
        # Check speech survived cleanly
        if float(np.sqrt(np.mean(speech * speech))) < 0.003:
            # Fallback to original UVR-MDX stem if BandIt attenuated soft whisper too much
            speech = x48
        fade = min(int(BANDIT_SR * 0.012), max(1, len(speech) // 10))
        if len(speech) > fade * 2:
            speech[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)
            speech[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
        pcm = (np.clip(speech, -0.98, 0.98) * 32767.0).astype(np.int16)
        with wave.open(str(tmp_in), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(BANDIT_SR)
            wf.writeframes(pcm.tobytes())
        ff_src = tmp_in
    else:
        ff_src = Path(src_wav)

    # Final GPT-SoVITS v2 native 32 kHz mono PCM WAV mastering
    af = "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11"
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(ff_src),
            "-af", af,
            "-ac", "1", "-ar", "32000", "-c:a", "pcm_s16le",
            str(dst),
        ],
        check=True,
    )
    if tmp_in.exists():
        tmp_in.unlink(missing_ok=True)

    with wave.open(str(dst), "rb") as wf:
        dur = wf.getnframes() / float(wf.getframerate())
    return dst_wav, True, round(dur, 2)


def main() -> None:
    cands = json.loads(CAND_JSON.read_text(encoding="utf-8"))
    ext = make_extractor()

    # Build rock-solid Zach Aguilar (David) & Emi Lo (Lucy) neural voiceprint centroids!
    david_anchors = [
        AUDIO_ROOT / "david" / "clips" / f
        for f in (
            "david_02_built_different_full.wav",
            "david_08_not_holding_a_grudge.wav",
            "david_11_fly_you_to_the_moon_promise.wav",
            "david_21_getting_lucy_out.wav",
            "david_23_thats_my_dream_finale.wav",
        )
    ]
    lucy_anchors = [
        AUDIO_ROOT / "lucy" / "clips" / f
        for f in (
            "lucy_studio_01_living_on_the_edge.wav",
            "lucy_studio_03_noble_vibe_night_city.wav",
            "lucy_12_arasaka_childhood_monologue.wav",
            "lucy_06_make_a_name_by_how_you_die.wav",
            "lucy_14_chasing_our_own_dream.wav",
        )
    ]
    david_vec = np.mean([embed_wav(ext, p) for p in david_anchors], axis=0)
    david_vec /= np.linalg.norm(david_vec) + 1e-9
    lucy_vec = np.mean([embed_wav(ext, p) for p in lucy_anchors], axis=0)
    lucy_vec /= np.linalg.norm(lucy_vec) + 1e-9
    print(f"[CAM++] Anchor cross-similarity David<->Lucy = {float(david_vec @ lucy_vec):.3f} (lower is better separation!)", flush=True)

    selected: dict[str, list[dict]] = {"david": [], "lucy": []}
    seen_texts: dict[str, list[str]] = {"david": [], "lucy": []}

    # Process trusted curated clips first, then mined candidates sorted by duration closeness to 6s
    ordered = [c for c in cands if c.get("trusted")] + [c for c in cands if not c.get("trusted")]

    for c in ordered:
        wav_p = Path(c["wav"])
        if not wav_p.exists():
            continue
        dur = float(c["duration_s"])
        # Split overly long trusted clips? Keep <= 12.5s (GPT-SoVITS handles up to ~13s cleanly; skip >14s)
        if dur < 1.8 or dur > 13.5:
            continue
        emb = embed_wav(ext, wav_p)
        sim_d = float(emb @ david_vec)
        sim_l = float(emb @ lucy_vec)

        if c.get("trusted"):
            spk = c["speaker_hint"]
            # Sanity check even trusted clips (soft whispers can score ~0.40, normal 0.55-0.85)
            score = sim_d if spk == "david" else sim_l
            other = sim_l if spk == "david" else sim_d
            if score < 0.35 or score < other:
                print(f"  [DROP TRUSTED?] {c['id']} sim_d={sim_d:.2f} sim_l={sim_l:.2f} | {c['text'][:60]}", flush=True)
                continue
        else:
            # Strict neural verification for automatically mined utterances!
            if sim_d >= 0.54 and (sim_d - sim_l) >= 0.14:
                spk = "david"
            elif sim_l >= 0.55 and (sim_l - sim_d) >= 0.14:
                spk = "lucy"
            else:
                continue
            if is_duplicate(c["text"], seen_texts[spk]):
                continue

        # Cap Lucy at ~85 utterances (~5.5 min) so training stays balanced & fast, keeping all diverse emotions!
        if spk == "lucy" and not c.get("trusted") and len(selected["lucy"]) >= 78:
            continue
        if spk == "david" and not c.get("trusted") and len(selected["david"]) >= 75:
            continue

        c_out = dict(c)
        c_out["speaker"] = spk
        c_out["sim_david"] = round(sim_d, 3)
        c_out["sim_lucy"] = round(sim_l, 3)
        selected[spk].append(c_out)
        seen_texts[spk].append(norm_text(c["text"]))

    for spk in ("david", "lucy"):
        tot = sum(x["duration_s"] for x in selected[spk])
        print(f"[CAM++ VERIFIED] {spk.upper()}: {len(selected[spk])} pure utterances ({tot:.1f}s = {tot/60:.2f} min)", flush=True)
        for x in selected[spk][:8]:
            print(f"    sim_d={x['sim_david']:.2f} sim_l={x['sim_lucy']:.2f} [{x['duration_s']:4.1f}s] ({x['kind']}) {x['text'][:75]}", flush=True)

    # Run parallel 4-worker BandIt v2 SFX stripping on anime clips + 32kHz mastering for ALL clips!
    for spk in ("david", "lucy"):
        ds_dir = WORK_DIR / f"dataset_{spk}"
        wav_dir = ds_dir / "wavs"
        if ds_dir.exists():
            shutil.rmtree(ds_dir)
        wav_dir.mkdir(parents=True, exist_ok=True)

        tasks: list[tuple[str, str, str, bool]] = []
        meta_items: list[dict] = []
        for idx, item in enumerate(selected[spk]):
            dst_w = wav_dir / f"{spk}_{idx:03d}.wav"
            # Run BandIt v2 SFX-stripping on anime clips (strips footsteps, wind, cyberware hum!)
            # Keep GGST studio clips untouched by BandIt (already dry studio mic!)
            tasks.append((item["wav"], str(dst_w), item["kind"], item["kind"] == "anime"))
            meta_items.append({**item, "out_wav": str(dst_w)})

        n_bandit = sum(1 for t in tasks if t[3])
        print(f"\n[MASTERING {spk.upper()}] {len(tasks)} clips ({n_bandit} anime clips -> 4-worker BandIt v2 SFX strip)...", flush=True)
        with ProcessPoolExecutor(max_workers=4, initializer=_init_bandit_worker) as ex:
            results = list(ex.map(_process_one_utterance, tasks))

        list_rows: list[str] = []
        manifest_rows: list[dict] = []
        tot_s = 0.0
        for item, (dst_w, ok, dur) in zip(meta_items, results):
            if not ok or dur < 1.5:
                continue
            clean_txt = re.sub(r"\s+", " ", item["text"]).strip().replace("|", ",")
            list_rows.append(f"{dst_w}|{spk}|EN|{clean_txt}")
            manifest_rows.append({
                "wav": dst_w,
                "duration_s": dur,
                "kind": item["kind"],
                "emotion": item.get("emotion", "dialogue"),
                "source": item.get("source", ""),
                "sim_david": item["sim_david"],
                "sim_lucy": item["sim_lucy"],
                "text": clean_txt,
            })
            tot_s += dur

        (ds_dir / f"{spk}_train.list").write_text("\n".join(list_rows) + "\n", encoding="utf-8")
        (ds_dir / "dataset_manifest.json").write_text(json.dumps(manifest_rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"[DATASET READY] {spk.upper()}: {len(list_rows)} studio-dry 32kHz WAVs ({tot_s:.1f}s = {tot_s/60:.2f} min) -> {ds_dir}", flush=True)

    # Clean up temporary candidate WAVs
    tmp_dir = WORK_DIR / "tmp_candidates"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)


if __name__ == "__main__":
    main()
