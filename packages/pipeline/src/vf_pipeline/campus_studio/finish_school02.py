"""
Post-Render Finishing Pipeline for Episode 02 ("EVERYBODY PARTIES EXCEPT ME"):
  1. Upscale 720x1280 JPEG Q95 Filmic EEVEE frames -> crisp 1080x1920 @ 24fps MP4
     with `ffmpeg_filmic_grade_filter()` (Golden Standard cinema S-curve + soft vignette!)
  2. Stage footage + SoundCraft master audio + Montserrat-900 font into `packages/engine/public/active_campus/`
  3. Write `packages/engine/src/active-campus-timeline.json`
  4. Render native 1080x1920 Montserrat-900 Captions + @longme179 watermark in Remotion (`CampusStoryVideo`)
  5. Export hero thumbnail + 20-frame final QA contact sheet!
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw

from vf_pipeline.campus_studio.color_grading import ffmpeg_filmic_grade_filter

REPO_ROOT = Path(__file__).resolve().parents[5]
EP_DIR = REPO_ROOT / "episodes" / "school02_everybody_parties"
BUILD_DIR = EP_DIR / "build"
FRAMES_DIR = BUILD_DIR / "frames"
ENGINE_DIR = REPO_ROOT / "packages" / "engine"
PUBLIC_CAMPUS = ENGINE_DIR / "public" / "active_campus"
FINAL_MP4 = EP_DIR / "school02_everybody_parties_FINAL_1080x1920_24fps.mp4"
ARTIFACT_DIR = Path("/home/kimhoanglong/.gemini/antigravity/brain/b0ff2c25-1932-45cd-994e-4d27145fe35b")


def main() -> None:
    tl = json.loads((BUILD_DIR / "timeline.json").read_text(encoding="utf-8"))
    fps = int(tl["fps"])
    total_frames = int(tl["total_frames"])

    jpgs = sorted(FRAMES_DIR.glob("frame_*.jpg"))
    if len(jpgs) < total_frames - 2:
        raise RuntimeError(f"Expected ~{total_frames} rendered frames in {FRAMES_DIR}, found {len(jpgs)}")
    print(f"[1/5] Encoding {len(jpgs)} frames -> crisp 1080x1920 @ {fps}fps (Lanczos + Golden Standard Filmic S-Curve)...")

    footage_mp4 = BUILD_DIR / "footage_1080p.mp4"
    vf_chain = f"scale=1080:1920:flags=lanczos,unsharp=5:5:0.38:3:3:0.0,{ffmpeg_filmic_grade_filter()}"
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "warning", "-y",
            "-framerate", str(fps),
            "-i", str(FRAMES_DIR / "frame_%05d.jpg"),
            "-vf", vf_chain,
            "-c:v", "libx264", "-preset", "medium", "-crf", "16",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(footage_mp4),
        ],
        check=True,
    )

    print("[2/5] Staging footage, SoundCraft master audio & Montserrat-900 font into Remotion...")
    PUBLIC_CAMPUS.mkdir(parents=True, exist_ok=True)
    shutil.copy2(footage_mp4, PUBLIC_CAMPUS / "footage_1080p.mp4")
    shutil.copy2(BUILD_DIR / "mix_master.wav", PUBLIC_CAMPUS / "mix_master.wav")

    font_src = REPO_ROOT / "tools" / "roblox_native" / "town-story-engine" / "assets" / "fonts" / "Montserrat-900.ttf"
    if font_src.exists():
        shutil.copy2(font_src, PUBLIC_CAMPUS / "Montserrat-900.ttf")

    print("[3/5] Writing active-campus-timeline.json...")
    remotion_tl = dict(tl)
    remotion_tl.pop("visemes", None)
    remotion_tl.update({
        "width": 1080,
        "height": 1920,
        "videoSrc": "active_campus/footage_1080p.mp4",
        "audioSrc": "active_campus/mix_master.wav",
        "fontSrc": "active_campus/Montserrat-900.ttf",
        "channelHandle": "@longme179",
        "showWatermark": True,
    })
    (ENGINE_DIR / "src" / "active-campus-timeline.json").write_text(json.dumps(remotion_tl, indent=2), encoding="utf-8")

    print("[4/5] Rendering native 1080x1920 Remotion CampusStoryVideo (Montserrat-900 captions + @longme179)...")
    subprocess.run(
        [
            "npx", "remotion", "render", "CampusStoryVideo", str(FINAL_MP4),
            "--codec=h264", "--crf=17", "--audio-bitrate=192k", "--concurrency=4",
        ],
        cwd=str(ENGINE_DIR),
        check=True,
    )

    print("[5/5] Extracting hero thumbnail & 20-frame final QA contact sheet...")
    qa_dir = BUILD_DIR / "final_qa"
    qa_dir.mkdir(parents=True, exist_ok=True)
    dur = float(tl["duration_s"])
    # Hero thumbnail right at the iconic Leo + Milo Disco Finale!
    thumb_t = min(dur - 0.6, float(tl["markers"]["huss_5"]) + 0.15)
    thumb_p = EP_DIR / "school02_thumbnail.png"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{thumb_t:.2f}", "-i", str(FINAL_MP4), "-vframes", "1", str(thumb_p)],
        check=True,
    )

    sample_ts = [round(0.8 + i * (dur - 1.6) / 19.0, 2) for i in range(20)]
    tiles = []
    for idx, ts in enumerate(sample_ts):
        tp = qa_dir / f"qa_{idx:02d}_{ts:05.2f}s.jpg"
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{ts:.2f}", "-i", str(FINAL_MP4), "-vframes", "1", "-q:v", "3", str(tp)],
            check=True,
        )
        tiles.append((ts, tp))

    cols, rows = 5, 4
    tw, th = 270, 480
    sheet = Image.new("RGB", (cols * tw, rows * th), (14, 16, 22))
    d = ImageDraw.Draw(sheet)
    for idx, (ts, tp) in enumerate(tiles):
        im = Image.open(tp).resize((tw, th), Image.Resampling.LANCZOS)
        x, y = (idx % cols) * tw, (idx // cols) * th
        sheet.paste(im, (x, y))
        d.rectangle([x, y, x + 115, y + 28], fill=(10, 12, 18))
        d.text((x + 8, y + 6), f"{ts:05.2f}s", fill=(255, 238, 120))
    qa_sheet = EP_DIR / "school02_final_qa_sheet.jpg"
    sheet.save(qa_sheet, "JPEG", quality=92)
    if ARTIFACT_DIR.exists():
        sheet.save(ARTIFACT_DIR / "school02_final_qa_sheet.jpg", "JPEG", quality=92)
        shutil.copy2(thumb_p, ARTIFACT_DIR / "school02_thumbnail.png")

    size_mb = FINAL_MP4.stat().st_size / (1024 * 1024)
    print(f"DONE! Final Episode 02 MP4: {FINAL_MP4} ({size_mb:.1f} MB) | QA Sheet: {qa_sheet}")


if __name__ == "__main__":
    main()
