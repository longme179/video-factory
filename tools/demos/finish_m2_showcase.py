"""
Post-Render Finishing for Milestone 2 Showcase:
  1. Applies `ffmpeg_filmic_grade_filter()` to the AFTER A/B frame and builds `M2_Color_Grade_AB_Comparison.jpg`
  2. Encodes + Lanczos upscales + Filmic-grades the 10s Dialogue Demo footage -> Remotion bold Montserrat captions
  3. Extracts 12-frame M2 QA contact sheet & copies key preview images to artifact directory!
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "packages" / "pipeline" / "src"))

FILMIC_GRADE_VF = "curves=m='0/0 0.18/0.145 0.5/0.51 0.82/0.86 1/1',eq=saturation=1.06:contrast=1.04,vignette=PI/6"

OUT_DIR = REPO_ROOT / "demo_outputs" / "m2_showcase"
FRAMES_DIR = OUT_DIR / "frames"
ENGINE_DIR = REPO_ROOT / "packages" / "engine"
PUBLIC_CAMPUS = ENGINE_DIR / "public" / "active_campus"
FINAL_MP4 = OUT_DIR / "M2_Dialogue_Directing_FaceRig_Demo_1080x1920_24fps.mp4"
ARTIFACT_DIR = Path("/home/kimhoanglong/.gemini/antigravity/brain/b0ff2c25-1932-45cd-994e-4d27145fe35b")


def _font(sz: int):
    p = REPO_ROOT / "tools" / "roblox_native" / "town-story-engine" / "assets" / "fonts" / "Montserrat-900.ttf"
    return ImageFont.truetype(str(p), sz) if p.exists() else ImageFont.load_default()


def main() -> None:
    tl = json.loads((OUT_DIR / "m2_timeline.json").read_text(encoding="utf-8"))
    fps = int(tl["fps"])
    grade_vf = FILMIC_GRADE_VF

    # 1. Build Crisp Side-by-Side Color Grade A/B Comparison Sheet!
    ab_before = OUT_DIR / "ab_before_old_log.jpg"
    ab_after_raw = OUT_DIR / "ab_after_filmic_raw.jpg"
    ab_after_graded = OUT_DIR / "ab_after_filmic_graded.jpg"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(ab_after_raw), "-vf", grade_vf, "-q:v", "2", str(ab_after_graded)],
        check=True,
    )
    im_a = Image.open(ab_before).resize((720, 1280), Image.Resampling.LANCZOS)
    im_b = Image.open(ab_after_graded).resize((720, 1280), Image.Resampling.LANCZOS)
    comp = Image.new("RGB", (1456, 1280), (14, 16, 22))
    comp.paste(im_a, (0, 0))
    comp.paste(im_b, (736, 0))
    d = ImageDraw.Draw(comp)
    d.rectangle([0, 0, 720, 74], fill=(140, 32, 42))
    d.text((360, 37), "BEFORE: OLD WASHED-OUT LOG", fill=(255, 245, 245), font=_font(32), anchor="mm")
    d.rectangle([736, 0, 1456, 74], fill=(24, 118, 86))
    d.text((1096, 37), "AFTER: FILMIC HIGH-CONTRAST + AO", fill=(245, 255, 250), font=_font(30), anchor="mm")
    ab_out = OUT_DIR / "M2_Color_Grade_AB_Comparison.jpg"
    comp.save(ab_out, "JPEG", quality=94)

    # 2. Encode & Upscale 10s Dialogue Footage with Filmic Post-Grade!
    footage = OUT_DIR / "footage_m2_1080p.mp4"
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "warning", "-y",
            "-framerate", str(fps),
            "-i", str(FRAMES_DIR / "frame_%04d.jpg"),
            "-vf", f"scale=1080:1920:flags=lanczos,unsharp=5:5:0.42:3:3:0.0,{grade_vf}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "16",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(footage),
        ],
        check=True,
    )

    # 3. Stage & Render Bold Montserrat Captions in Remotion (`CampusStoryVideo`)
    PUBLIC_CAMPUS.mkdir(parents=True, exist_ok=True)
    shutil.copy2(footage, PUBLIC_CAMPUS / "footage_1080p.mp4")
    shutil.copy2(OUT_DIR / "mix_m2.wav", PUBLIC_CAMPUS / "mix_master.wav")
    font_src = REPO_ROOT / "tools" / "roblox_native" / "town-story-engine" / "assets" / "fonts" / "Montserrat-900.ttf"
    if font_src.exists():
        shutil.copy2(font_src, PUBLIC_CAMPUS / "Montserrat-900.ttf")

    remotion_tl = {
        "episode_id": tl["episode_id"],
        "title": tl["title"],
        "fps": fps,
        "duration_s": tl["duration_s"],
        "total_frames": tl["total_frames"],
        "width": 1080,
        "height": 1920,
        "videoSrc": "active_campus/footage_1080p.mp4",
        "audioSrc": "active_campus/mix_master.wav",
        "fontSrc": "active_campus/Montserrat-900.ttf",
        "channelHandle": "@longme179",
        "showWatermark": True,
        "markers": tl["markers"],
        "silent_caption_windows": tl["silent_caption_windows"],
        "cues": tl["cues"],
    }
    (ENGINE_DIR / "src" / "active-campus-timeline.json").write_text(json.dumps(remotion_tl, indent=2), encoding="utf-8")

    subprocess.run(
        ["npx", "remotion", "render", "CampusStoryVideo", str(FINAL_MP4), "--codec=h264", "--crf=17", "--audio-bitrate=192k", "--concurrency=4"],
        cwd=str(ENGINE_DIR),
        check=True,
    )

    # 4. Build 12-frame M2 Dialogue QA Contact Sheet!
    qa_dir = OUT_DIR / "qa"
    qa_dir.mkdir(parents=True, exist_ok=True)
    dur = float(tl["duration_s"])
    ts_list = [round(0.4 + i * (dur - 0.8) / 11.0, 2) for i in range(12)]
    cols, rows = 4, 3
    tw, th = 320, 568
    sheet = Image.new("RGB", (cols * tw, rows * th), (14, 16, 22))
    ds = ImageDraw.Draw(sheet)
    for idx, ts in enumerate(ts_list):
        tp = qa_dir / f"m2_{idx:02d}.jpg"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{ts:.2f}", "-i", str(FINAL_MP4), "-vframes", "1", "-q:v", "3", str(tp)], check=True)
        im = Image.open(tp).resize((tw, th), Image.Resampling.LANCZOS)
        x, y = (idx % cols) * tw, (idx // cols) * th
        sheet.paste(im, (x, y))
        ds.rectangle([x, y, x + 110, y + 28], fill=(10, 12, 18))
        ds.text((x + 8, y + 6), f"{ts:05.2f}s", fill=(255, 240, 120))
    qa_sheet = OUT_DIR / "M2_Dialogue_QA_Sheet.jpg"
    sheet.save(qa_sheet, "JPEG", quality=92)

    if ARTIFACT_DIR.exists():
        shutil.copy2(ab_out, ARTIFACT_DIR / ab_out.name)
        shutil.copy2(qa_sheet, ARTIFACT_DIR / qa_sheet.name)

    # Clean staged footage & raw frames
    shutil.rmtree(FRAMES_DIR, ignore_errors=True)
    shutil.rmtree(qa_dir, ignore_errors=True)
    footage.unlink(missing_ok=True)
    (PUBLIC_CAMPUS / "footage_1080p.mp4").unlink(missing_ok=True)

    print(f"DONE M2 SHOWCASE!\n  Color A/B: {ab_out}\n  Demo MP4:  {FINAL_MP4}\n  QA Sheet:  {qa_sheet}")


if __name__ == "__main__":
    main()
