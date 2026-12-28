#!/usr/bin/env python3
"""
VF Studio V3.5 — Episode 05 ("Ở Ngôi Trường Này — 400 Cây Bút Bi Xanh") Audio Pipeline
  - Synthesizes all Narrator/Leo cues via fine-tuned `RoToiChoi_VN` (VieNeu-TTS v3 Turbo LoRA 48kHz)
  - Synthesizes Kevin's emotional dialogue via VieNeu-TTS built-in `Hải Đăng` (48kHz)
  - Stitches cues with precision beat pauses, mixes F-major emotional BGM + real WAV SFX (Voice Priority!)
  - Masters to TikTok broadcast target (-11.5 LUFS, True Peak <= -1.0 dBFS)
  - Extracts 30fps Vietnamese lip-sync visemes -> `episodes/ep05_400_blue_pens/build/audio_manifest.json`
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path("/home/kimhoanglong/video-factory")
sys.path.insert(0, str(REPO_ROOT / "packages" / "pipeline" / "src"))

from vf_pipeline.three_forge.audio_visemes import extract_timeline_visemes

EP_DIR = REPO_ROOT / "episodes" / "ep05_400_blue_pens"
BUILD_DIR = EP_DIR / "build"
CUES_DIR = BUILD_DIR / "cues"
BUILD_DIR.mkdir(parents=True, exist_ok=True)
CUES_DIR.mkdir(parents=True, exist_ok=True)

MERGED_LORA = REPO_ROOT / "tools" / "VieNeu-TTS" / "finetune" / "output" / "rotoichoi_vn_v1" / "merged"
BGM_SRC = REPO_ROOT / "analysis" / "rotoichoi" / "rea_out" / "stems" / "music.wav"
SFX_DIR = REPO_ROOT / "assets" / "sfx_library"
SR = 48000
FPS = 30

# (id, role, speaker, voice_kind, style, pause_after_s, text_tts, caption_text)
# Note: 100% VERBATIM captions matching every spoken word (`*WORD*` highlights key words in gold)!
SCRIPT: list[tuple[str, str, str, str, str, float, str, str]] = [
    # --- ACT 1: WORLD RULE (0:00 - 0:08) ---
    ("c01_rule1", "leo", "Leo", "lora", "hook", 0.16,
     "Ở ngôi trường này, bạn có thể quay về bất kỳ ngày đi học nào tại Đại học Sư phạm.",
     "Ở ngôi trường này, bạn có thể quay về *bất kỳ ngày đi học nào* tại *Đại học Sư phạm.*"),
    ("c02_rule2", "leo", "Leo", "lora", "calm", 0.16,
     "Chỉ cần nhắm mắt lại và chọn một ngày.",
     "Chỉ cần nhắm mắt lại và *chọn một ngày.*"),
    ("c03_rule3", "leo", "Leo", "lora", "hype", 0.28,
     "Lúc mở mắt ra, bất cứ thứ gì đang cầm trên tay cũng sẽ theo bạn trở về.",
     "Lúc mở mắt ra, bất cứ thứ gì *đang cầm trên tay* cũng sẽ theo bạn trở về."),

    # --- ACT 2: 3 HILARIOUS RAPID-CUT RULE DEMOS (0:08 - 0:26) ---
    ("c04_ex1a", "leo", "Leo", "lora", "calm", 0.14,
     "Có cậu sinh viên năm nhất ngày nào cũng quay lại đúng hôm được mười điểm Ngôn ngữ học suốt một năm trời.",
     "Có cậu sinh viên năm nhất ngày nào cũng quay lại đúng hôm được *10 điểm Ngôn ngữ học* suốt một năm trời."),
    ("c05_ex1b", "leo", "Leo", "lora", "punch", 0.24,
     "Giờ ngăn tủ của cậu có tận bốn trăm tờ bài thi mười điểm.",
     "Giờ ngăn tủ của cậu có tận *400 tờ bài thi 10 điểm!*"),
    ("c06_ex2a", "leo", "Leo", "lora", "calm", 0.12,
     "Linda thì tìm về buổi chiều nắng đẹp nhất ở sân bóng rổ Sân M.",
     "Linda thì tìm về buổi chiều nắng đẹp nhất ở *sân bóng rổ Sân M.*"),
    ("c07_ex2b", "leo", "Leo", "lora", "punch", 0.32,
     "Rồi mang về một quả bóng rổ cùng chú mèo cam Milo ngơ ngác chẳng hiểu chuyện gì.",
     "Rồi mang về một quả bóng rổ cùng chú *mèo cam Milo* ngơ ngác chẳng hiểu chuyện gì!"),
    ("c08_ex3a", "leo", "Leo", "lora", "calm", 0.12,
     "Còn Victor thì quay lại đêm gala trước sảnh Block A.",
     "Còn Victor thì quay lại đêm gala trước *sảnh Block A.*"),
    ("c09_ex3b", "leo", "Leo", "lora", "punch", 0.36,
     "Anh ấy rinh hẳn chiếc vương miện vàng về nhà, mặc dù hồi đó đội anh ấy rớt từ vòng gửi xe.",
     "Anh ấy rinh hẳn chiếc *vương miện vàng* về nhà, mặc dù hồi đó đội anh ấy rớt từ vòng gửi xe!"),

    # --- ACT 3: LEO'S WARM MEMORIES WITH KEVIN (0:26 - 0:58) ---
    ("c10_leo1", "leo", "Leo", "lora", "calm", 0.18,
     "Leo thì chẳng bao giờ chọn ngày thi mười điểm hay lễ hội.",
     "Leo thì chẳng bao giờ chọn ngày thi *10 điểm* hay lễ hội."),
    ("c11_leo2", "leo", "Leo", "lora", "warm", 0.22,
     "Cậu chỉ toàn chọn những ngày có cậu bạn thân nhất là Kevin.",
     "Cậu chỉ toàn chọn những ngày có cậu bạn thân nhất là *Kevin.*"),
    ("c12_mem1", "leo", "Leo", "lora", "warm", 0.18,
     "Đó là buổi chiều ở Sân M khi Kevin thắng trắng cậu ba mươi không trong trận bóng rổ.",
     "Đó là buổi chiều ở *Sân M* khi Kevin thắng trắng cậu *30–0* trong trận bóng rổ."),
    ("c13_mem2", "leo", "Leo", "lora", "warm", 0.18,
     "Là buổi ôn thi sát giờ dưới tán cây Baobab, hai đứa chia nhau nửa ổ bánh mì căn tin Block B.",
     "Là buổi ôn thi sát giờ dưới tán *cây Baobab*, hai đứa chia nhau nửa ổ bánh mì *căn tin Block B.*"),
    ("c14_mem3", "leo", "Leo", "lora", "warm", 0.22,
     "Là đêm trực hội trại ngồi trên bậc thang đỏ Block A lúc hai giờ sáng, dưới ánh đèn vàng ấm.",
     "Là đêm trực hội trại ngồi trên bậc thang đỏ *Block A* lúc *2 giờ sáng*, dưới ánh đèn vàng ấm."),
    ("c15_joke1", "leo", "Leo", "lora", "calm", 0.16,
     "Lần nào Kevin cũng kể đi kể lại đúng một câu đùa nhạt thếch.",
     "Lần nào Kevin cũng kể đi kể lại đúng một câu đùa nhạt thếch."),
    ("c16_joke2", "kevin", "Kevin", "kevin", "warm", 0.24,
     "Đố mày, cây bút nào hay bỏ cuộc nhất? Là cây bút hết mực đó!",
     "“Đố mày, cây bút nào hay bỏ cuộc nhất? Là *cây bút hết mực* đó!”"),
    ("c17_pen1", "leo", "Leo", "lora", "calm", 0.14,
     "Kevin đi đâu cũng xoay trên tay đúng một cây bút bi xanh có nắp gãy.",
     "Kevin đi đâu cũng xoay trên tay đúng một *cây bút bi xanh* có nắp gãy."),
    ("c18_pen2", "leo", "Leo", "lora", "whisper", 0.34,
     "Và lần nào mở mắt ra, Leo cũng thấy trên tay mình đang cầm cây bút bi xanh ấy.",
     "Và lần nào mở mắt ra, Leo cũng thấy trên tay mình đang cầm *cây bút bi xanh* ấy."),

    # --- ACT 4: COLD MONOCHROME PRESENT & 400 BLUE PENS (0:58 - 1:24) ---
    ("c19_mono1", "leo", "Leo", "lora", "calm", 0.18,
     "Ở giảng đường, chiếc ghế bên cạnh Leo lúc nào cũng bỏ trống.",
     "Ở giảng đường, chiếc ghế bên cạnh Leo lúc nào cũng *bỏ trống.*"),
    ("c20_mono2", "leo", "Leo", "lora", "calm", 0.20,
     "Đã lâu lắm rồi, cậu không còn được nghe tiếng bạn cười.",
     "Đã lâu lắm rồi, cậu không còn được nghe tiếng *bạn cười.*"),
    ("c21_mono3", "leo", "Leo", "lora", "calm", 0.18,
     "Sáng nào Leo cũng bước ngang qua dãy ghế ấy, chưa một lần ngồi xuống.",
     "Sáng nào Leo cũng bước ngang qua dãy ghế ấy, chưa một lần ngồi xuống."),
    ("c22_mono4", "leo", "Leo", "lora", "whisper", 0.22,
     "Thay vào đó, cậu chỉ nhắm mắt lại.",
     "Thay vào đó, cậu chỉ *nhắm mắt lại.*"),
    ("c23_loop", "leo", "Leo", "lora", "calm", 0.18,
     "Hết sân bóng rổ Sân M, đến gốc cây Baobab, rồi lại bậc thang Block A hai giờ sáng, lặp đi lặp lại mãi.",
     "Hết sân bóng rổ *Sân M*, đến gốc *cây Baobab*, rồi lại bậc thang *Block A* 2 giờ sáng, *lặp đi lặp lại mãi.*"),
    ("c24_pile1", "leo", "Leo", "lora", "calm", 0.14,
     "Leo bỏ ăn trưa ở căn tin. Ngăn bàn của cậu dần chất đầy những cây bút bi xanh.",
     "Leo bỏ ăn trưa ở căn tin. Ngăn bàn của cậu dần chất đầy những *cây bút bi xanh.*"),
    ("c25_pile2", "leo", "Leo", "lora", "shout", 0.28,
     "Từ mười cây, lên năm mươi cây, rồi bốn trăm cây. Cây nào nắp cũng gãy y hệt nhau.",
     "Từ *10 cây*, lên *50 cây*, rồi *400 cây!* Cây nào nắp cũng gãy y hệt nhau."),

    # --- ACT 5: THE GUT-PUNCH TWIST & FAREWELL DAP-UP (1:24 - 2:10) ---
    ("c26_tw1", "leo", "Leo", "lora", "calm", 0.18,
     "Vẫn là bậc thang đỏ Block A lúc hai giờ sáng. Kevin đang cười khúc khích, thì bỗng khựng lại và nhìn thẳng vào Leo.",
     "Vẫn là bậc thang đỏ *Block A* lúc 2 giờ sáng. Kevin đang cười khúc khích, thì bỗng *khựng lại* và nhìn thẳng vào Leo."),
    ("c27_tw2", "kevin", "Kevin", "kevin", "whisper", 0.42,
     "Mày lại quay về nữa rồi.",
     "“Mày lại *quay về* nữa rồi.”"),
    ("c28_tw3", "leo", "Leo", "lora", "calm", 0.18,
     "Leo chết lặng. Chuyện này chưa từng xảy ra trước đây.",
     "Leo chết lặng. Chuyện này *chưa từng xảy ra* trước đây."),
    ("c29_tw4", "kevin", "Kevin", "kevin", "calm", 0.22,
     "Sao mày cứ quay lại mãi thế?",
     "“Sao mày cứ quay lại mãi thế?”"),
    ("c30_tw5", "leo", "Leo", "lora", "whisper", 0.20,
     "Giọng Leo nghẹn đi. Tao biết mày không có thật. Nhưng chắc chắn sẽ có lần tao đưa được mày về lại giảng đường.",
     "Giọng Leo nghẹn đi: “Tao biết mày không có thật. Nhưng chắc chắn sẽ có lần tao *đưa được mày về* lại giảng đường.”"),
    ("c31_rev1", "leo", "Leo", "lora", "calm", 0.18,
     "Bởi lẽ người ta có thể mang về bất cứ thứ gì đang giữ trong tay. Thế nên lần nào ngay trước khoảnh khắc mở mắt, Leo cũng nắm chặt tay Kevin hết sức có thể.",
     "Bởi lẽ người ta có thể mang về bất cứ thứ gì đang giữ trong tay. Thế nên lần nào ngay trước khoảnh khắc mở mắt, Leo cũng *nắm chặt tay Kevin* hết sức có thể."),
    ("c32_rev2", "leo", "Leo", "lora", "shout", 0.34,
     "Bốn trăm cây bút bi xanh, là bốn trăm lần cậu cố đưa bạn mình trở về.",
     "*400 cây bút bi xanh*, là *400 lần* cậu cố đưa bạn mình trở về!"),
    ("c33_rev3", "leo", "Leo", "lora", "whisper", 0.36,
     "Sáu tháng trước, ngay trước kỳ bảo vệ tốt nghiệp, cơn bạo bệnh ập tới, và một đêm nọ, Kevin đã không thức dậy nữa.",
     "6 tháng trước, ngay trước kỳ bảo vệ tốt nghiệp, cơn bạo bệnh ập tới, và một đêm nọ, *Kevin đã không thức dậy nữa.*"),
    ("c34_bye1", "kevin", "Kevin", "kevin", "calm", 0.22,
     "Mày không đưa tao về được đâu, Leo à. Đừng quay lại đây nữa. Chỉ cần chào tạm biệt tao thật đàng hoàng thôi.",
     "“Mày không đưa tao về được đâu, Leo à. Đừng quay lại đây nữa. Chỉ cần *chào tạm biệt tao thật đàng hoàng* thôi.”"),
    ("c35_bye2", "leo", "Leo", "lora", "whisper", 0.18,
     "Đố mày, cây bút nào hay bỏ cuộc nhất?",
     "“Đố mày, cây bút nào hay bỏ cuộc nhất?”"),
    ("c36_bye3", "kevin", "Kevin", "kevin", "warm", 0.65,
     "Là cây bút hết mực. Tạm biệt mày nha, Leo.",
     "“Là cây bút hết mực. *Tạm biệt mày nha, Leo.*”"),

    # --- ACT 6: HEALING FINALE (2:10 - 2:28) ---
    ("c37_end1", "leo", "Leo", "lora", "calm", 0.18,
     "Rồi Leo mở mắt ra trong giảng đường đầy nắng sớm. Lần này cậu không còn cầm cây bút bi xanh nữa.",
     "Rồi Leo mở mắt ra trong giảng đường đầy nắng sớm. Lần này cậu không còn cầm *cây bút bi xanh* nữa."),
    ("c38_end2", "leo", "Leo", "lora", "warm", 0.22,
     "Cậu đang ôm chiếc áo khoác đỏ đen của Kevin. Hơi ấm vẫn còn vương lại.",
     "Cậu đang ôm *chiếc áo khoác đỏ đen* của Kevin. Hơi ấm vẫn còn vương lại."),
    ("c39_end3", "leo", "Leo", "lora", "calm", 0.20,
     "Lần đầu tiên sau sáu tháng, Leo đặt ngay ngắn bốn trăm cây bút bi xanh lên chiếc ghế trống, rồi giữ lại đúng một cây.",
     "Lần đầu tiên sau 6 tháng, Leo đặt ngay ngắn *400 cây bút bi xanh* lên chiếc ghế trống, rồi giữ lại đúng 1 cây."),
    ("c40_end4", "leo", "Leo", "lora", "warm", 0.55,
     "Leo không bao giờ quay về quá khứ thêm lần nào nữa. Nhưng buổi sáng tốt nghiệp hôm ấy, cậu bước qua cổng Block A với chiếc áo khoác ấy trên vai, và cây bút bi xanh nơi túi áo.",
     "Leo không bao giờ quay về quá khứ thêm lần nào nữa. Nhưng buổi sáng tốt nghiệp hôm ấy, cậu bước qua *cổng Block A* với chiếc áo khoác ấy trên vai, và *cây bút bi xanh* nơi túi áo."),
]


def trim_and_norm(src: Path, dst: Path) -> float:
    """Trim dead silence cleanly & normalize individual cue to -15 LUFS @ 48kHz mono."""
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(src),
            "-af",
            "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.04,"
            "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.06,areverse,"
            "highpass=f=70,loudnorm=I=-15.5:TP=-1.5:LRA=9",
            "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le",
            str(dst),
        ],
        check=True,
    )
    with wave.open(str(dst), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def read_mono(p: Path) -> np.ndarray:
    with wave.open(str(p), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        arr = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    if ch == 2:
        arr = arr.reshape(-1, 2).mean(axis=1)
    if sr != SR:
        import soxr
        arr = soxr.resample(arr, sr, SR).astype(np.float32)
    return arr


def write_stereo(p: Path, stereo: np.ndarray) -> None:
    pcm = (np.clip(stereo, -0.98, 0.98) * 32767.0).astype(np.int16)
    with wave.open(str(p), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def main() -> None:
    from vieneu import Vieneu

    # 1. Synthesize all LoRA (Leo / Narrator) cues in a single warm GPU session!
    print("[EP05 AUDIO] Loading RoToiChoi_VN LoRA model on RTX 4050...", flush=True)
    tts_lora = Vieneu(mode="v3turbo", backbone_repo=str(MERGED_LORA), backbone_device="cuda")
    for cid, role, spk, vkind, style, pause_s, text_tts, cap in SCRIPT:
        if vkind != "lora":
            continue
        raw_p = CUES_DIR / f"{cid}_raw.wav"
        clean_p = CUES_DIR / f"{cid}.wav"
        if not clean_p.exists():
            temp = 0.78 if style in ("whisper", "calm") else 0.86
            audio = tts_lora.infer(text=text_tts, voice="RoToiChoi_VN", temperature=temp)
            tts_lora.save(audio, str(raw_p))
            dur = trim_and_norm(raw_p, clean_p)
            print(f"  [LORA] {cid:10s} ({dur:.2f}s) | {text_tts[:52]}...", flush=True)
    del tts_lora

    # 2. Synthesize Kevin's dialogue cues via VieNeu-TTS built-in `Hải Đăng`!
    print("[EP05 AUDIO] Loading VieNeu-TTS base (Hải Đăng) for Kevin dialogue...", flush=True)
    tts_base = Vieneu(mode="v3turbo", backbone_device="cuda")
    for cid, role, spk, vkind, style, pause_s, text_tts, cap in SCRIPT:
        if vkind != "kevin":
            continue
        raw_p = CUES_DIR / f"{cid}_raw.wav"
        clean_p = CUES_DIR / f"{cid}.wav"
        if not clean_p.exists():
            audio = tts_base.infer(text=text_tts, voice="Hải Đăng", temperature=0.80)
            tts_base.save(audio, str(raw_p))
            dur = trim_and_norm(raw_p, clean_p)
            print(f"  [KEVN] {cid:10s} ({dur:.2f}s) | {text_tts[:52]}...", flush=True)
    del tts_base

    # 3. Assemble Master VO Track + Exact Cue Timestamps!
    cues_out: list[dict[str, Any]] = []
    vo_chunks: list[np.ndarray] = []
    lead_in = 0.25
    vo_chunks.append(np.zeros(int(lead_in * SR), dtype=np.float32))
    cursor = lead_in

    for cid, role, spk, vkind, style, pause_s, text_tts, cap in SCRIPT:
        clean_p = CUES_DIR / f"{cid}.wav"
        sig = read_mono(clean_p)
        dur = len(sig) / float(SR)
        st = round(cursor, 3)
        en = round(cursor + dur, 3)
        cues_out.append({
            "id": cid,
            "role": role,
            "speaker": spk,
            "engine": "vieneu_v3turbo_lora" if vkind == "lora" else "vieneu_v3turbo_haidang",
            "style": style,
            "text": cap,
            "tts_text": text_tts,
            "start": st,
            "end": en,
        })
        vo_chunks.append(sig)
        vo_chunks.append(np.zeros(int(pause_s * SR), dtype=np.float32))
        cursor += dur + pause_s

    # Add 1.6s sunlit ending tail for Milo meow & visual fade
    tail_s = 1.6
    vo_chunks.append(np.zeros(int(tail_s * SR), dtype=np.float32))
    total_s = round(cursor + tail_s, 3)
    vo_mono = np.concatenate(vo_chunks)
    n_samples = len(vo_mono)

    vo_wav = BUILD_DIR / "vo_master.wav"
    write_stereo(vo_wav, np.stack([vo_mono, vo_mono], axis=1))

    cmap = {c["id"]: c for c in cues_out}

    # 4. Mix Emotional F-Major BGM (with dynamic ducking + twist silence drop!) + Precision SFX (Voice Priority!)
    bgm_raw = read_mono(BGM_SRC)
    # Loop/trim BGM cleanly to exact episode length
    if len(bgm_raw) < n_samples:
        reps = (n_samples // len(bgm_raw)) + 1
        bgm_raw = np.tile(bgm_raw, reps)
    bgm = bgm_raw[:n_samples].copy()

    # Smooth BGM envelope: light bed under VO (0.20), drops near-silent (0.04) when Kevin stops smiling (c27..c28),
    # swells emotionally (0.28) during the final Dap-Up goodbye & sunlit Block A ending!
    t_arr = np.arange(n_samples, dtype=np.float32) / float(SR)
    env = np.full(n_samples, 0.21, dtype=np.float32)
    # Twist breath drop around c27 ("Mày lại quay về nữa rồi.")
    t_freeze_s = cmap["c27_tw2"]["start"] - 0.15
    t_freeze_e = cmap["c29_tw4"]["start"]
    mask_freeze = (t_arr >= t_freeze_s) & (t_arr <= t_freeze_e)
    env[mask_freeze] = 0.045
    # Emotional swell from farewell Dap-Up through finale
    t_swell = cmap["c36_bye3"]["end"]
    env[t_arr >= t_swell] = 0.30
    # Smooth fade-in (0.8s) & fade-out (1.6s)
    fi_n = int(0.8 * SR)
    fo_n = int(1.6 * SR)
    env[:fi_n] *= np.linspace(0.0, 1.0, fi_n, dtype=np.float32)
    env[-fo_n:] *= np.linspace(1.0, 0.0, fo_n, dtype=np.float32)
    # Smooth envelope transitions with 0.35s box blur
    k_win = int(0.35 * SR)
    env = np.convolve(env, np.ones(k_win, dtype=np.float32) / k_win, mode="same")
    mix_mono = vo_mono * 1.0 + bgm * env

    # Place crisp, authentic WAV SFX STRICTLY in cue pauses (end + 0.04s -> 100% Voice Priority!)
    sfx_events: list[dict[str, Any]] = [
        {"file": "ui_chime_ding/ding_soft_bell_01.wav", "start": round(cmap["c03_rule3"]["end"] + 0.04, 3), "gain": 0.42},
        {"file": "ui_chime_ding/bell_ding_01.wav", "start": round(cmap["c05_ex1b"]["end"] + 0.04, 3), "gain": 0.45},
        {"file": "cat_real/cat_milo_viral_01.wav", "start": round(cmap["c07_ex2b"]["end"] + 0.04, 3), "gain": 0.58},
        {"file": "ui_chime_ding/sparkle_magic_01.wav", "start": round(cmap["c09_ex3b"]["end"] + 0.04, 3), "gain": 0.42},
        {"file": "ui_chime_ding/ding_soft_bell_01.wav", "start": round(cmap["c18_pen2"]["end"] + 0.05, 3), "gain": 0.38},
        {"file": "riser_boom/sub_drop_short_01.wav", "start": round(cmap["c25_pile2"]["end"] + 0.04, 3), "gain": 0.50},
        {"file": "riser_boom/dramatic_hit_boom_01.wav", "start": round(cmap["c32_rev2"]["end"] + 0.04, 3), "gain": 0.52},
        # Warm farewell Dap-Up palm slap + soft chime right after Kevin's goodbye!
        {"file": "impact_slap/slap_crisp_01.wav", "start": round(cmap["c36_bye3"]["end"] + 0.14, 3), "gain": 0.62},
        {"file": "ui_chime_ding/sparkle_magic_02.wav", "start": round(cmap["c36_bye3"]["end"] + 0.16, 3), "gain": 0.45},
        # Happy Milo cameo meow on sunlit graduation walk!
        {"file": "cat_real/cat_milo_viral_01.wav", "start": round(cmap["c40_end4"]["end"] + 0.15, 3), "gain": 0.65},
    ]

    for ev in sfx_events:
        sp = SFX_DIR / ev["file"]
        if not sp.exists():
            continue
        s_arr = read_mono(sp) * float(ev["gain"])
        idx0 = int(ev["start"] * SR)
        idx1 = min(n_samples, idx0 + len(s_arr))
        if idx0 < n_samples:
            mix_mono[idx0:idx1] += s_arr[: idx1 - idx0]

    raw_mix = BUILD_DIR / "mix_raw.wav"
    master_mix = BUILD_DIR / "ep05_mix_master.wav"
    write_stereo(raw_mix, np.stack([mix_mono, mix_mono], axis=1))

    # Broadcast Loudness Master (-11.5 LUFS, True Peak <= -1.0 dBFS)
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(raw_mix),
            "-af", "loudnorm=I=-11.5:TP=-1.0:LRA=8",
            "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
            str(master_mix),
        ],
        check=True,
    )

    # 5. Extract 30fps Vietnamese Lip-Sync Visemes from VO track!
    visemes = extract_timeline_visemes({"cues": cues_out}, wav_path=vo_wav, fps=FPS)

    anchors = {
        "t_dap_farewell": round(cmap["c36_bye3"]["end"] + 0.14, 3),
        "t_twist_freeze": round(cmap["c27_tw2"]["start"], 3),
        "t_pile_400": round(cmap["c25_pile2"]["start"], 3),
    }

    manifest = {
        "episode_id": "ep05_400_blue_pens",
        "fps": FPS,
        "duration_s": total_s,
        "mix_master": str(master_mix),
        "vo_master": str(vo_wav),
        "anchors": anchors,
        "cues": cues_out,
        "sfx": sfx_events,
        "visemes": visemes,
    }
    man_p = BUILD_DIR / "audio_manifest.json"
    man_p.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[EP05 AUDIO DONE] {len(cues_out)} Vietnamese cues | {total_s:.2f}s | master -> {master_mix}")


if __name__ == "__main__":
    main()
