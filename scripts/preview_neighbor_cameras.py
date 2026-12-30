#!/usr/bin/env python3
"""Render live Remotion ThreeCampusStudio (RTX ANGLE-EGL) visual previews for every preset in
config/presets/neighbor_school_cameras.json and stitch an annotated QA contact sheet.

Usage:
  packages/pipeline/.venv/bin/python scripts/preview_neighbor_cameras.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[1]
PRESET_PATH = REPO_ROOT / "config" / "presets" / "neighbor_school_cameras.json"
OUT_DIR = REPO_ROOT / "output" / "previews" / "neighbor_cameras"
SEQ_DIR = OUT_DIR / "seq"
ENGINE_DIR = REPO_ROOT / "packages" / "engine"
ACTIVE_TL = ENGINE_DIR / "src" / "active-three-timeline.json"

FONT_CANDIDATES = [
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/gnu-free/FreeSansBold.ttf",
    "/usr/share/fonts/liberation-sans-fonts/LiberationSans-Bold.ttf",
    "/usr/share/fonts/noto/NotoSans-Bold.ttf",
]


def _pick_font(size: int) -> ImageFont.FreeTypeFont:
    for p in FONT_CANDIDATES:
        if Path(p).is_file():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def main() -> None:
    cfg = json.loads(PRESET_PATH.read_text(encoding="utf-8"))
    presets: dict = cfg["presets"]
    items = list(presets.items())

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if SEQ_DIR.exists():
        shutil.rmtree(SEQ_DIR)
    SEQ_DIR.mkdir(parents=True, exist_ok=True)

    # 2 frames per shot @ 30fps -> sample frame = idx * 2 + 1 (clean mid-shot frame, 30 frames total!)
    fps = 30
    shots = []
    for idx, (pid, p) in enumerate(items):
        t0 = (idx * 2) / fps
        t1 = ((idx + 1) * 2) / fps
        cam = dict(p["camera"])
        # Use start pose for crisp preview frame
        cam["end_loc_bl"] = cam["loc_bl"]
        cam["end_target_bl"] = cam["target_bl"]
        cam["shake_amp"] = 0.0
        shots.append({
            "id": pid,
            "start_s": t0,
            "end_s": t1,
            "zone_glb": p.get("zone_glb", "campus_full"),
            "mood": p.get("mood", "filmic_daylight"),
            "fog_density": p.get("fog_density", 0.0005),
            "focus_bl": p["focus_bl"],
            "crowdPreset": "off",
            "showCityContext": p.get("showCityContext", True),
            "camera": cam,
            "actors": [],
            "props": [],
        })

    tl = {
        "episode_id": "neighbor_camera_catalog",
        "title": "HCMUE Library G + Neighboring Schools Camera Catalog",
        "preset": "cinema_v4_tactile",
        "renderProfile": {
            "enableN8AO": True,
            "enableDOF": False,
            "enableGodRays": False,
            "enableBlockAPracticals": False,
            "enableGroundSheen": False,
            "enableMieClouds": True,
            "enableLightBending": False,
            "enablePBRTextures": True,
            "enableSetDressing": True,
            "pbrNormalStrength": 0.78,
            "shadowMapSize": 2048,
            "aoRadius": 1.0,
            "aoIntensity": 1.5,
            "filmGrain": 0.0,
            "noir_bw": False,
            "noir_plus": False,
            "crowdPreset": "off",
            "showCityContext": True,
        },
        "fps": fps,
        "duration_s": (len(items) * 2) / fps,
        "total_frames": len(items) * 2,
        "width": 1080,
        "height": 1920,
        "audioSrc": "",
        "channelHandle": "@longme179",
        "showWatermark": False,
        "cues": [],
        "shots": shots,
    }

    tl_path = OUT_DIR / "neighbor_cameras_timeline.json"
    tl_path.write_text(json.dumps(tl, indent=2, ensure_ascii=False), encoding="utf-8")

    # Backup active timeline so we restore it cleanly after preview!
    backup_tl = ACTIVE_TL.read_text(encoding="utf-8") if ACTIVE_TL.is_file() else None
    try:
        shutil.copyfile(tl_path, ACTIVE_TL)
        env = os.environ.copy()
        env.update({
            "__NV_PRIME_RENDER_OFFLOAD": "1",
            "__GLX_VENDOR_LIBRARY_NAME": "nvidia",
            "__EGL_VENDOR_LIBRARY_FILENAMES": "/usr/share/glvnd/egl_vendor.d/10_nvidia.json",
        })
        subprocess.run(
            [
                "npx", "remotion", "render", "src/index.ts", "ThreeCampusStudio",
                str(SEQ_DIR),
                "--sequence",
                "--image-format=png",
                f"--frames=0-{len(items) * 2 - 1}",
                "--gl=angle-egl",
                "--concurrency=4",
                "--log=error",
            ],
            cwd=str(ENGINE_DIR),
            env=env,
            check=True,
        )
    finally:
        if backup_tl is not None:
            ACTIVE_TL.write_text(backup_tl, encoding="utf-8")

    # Collect frame idx*2 (start of each preset) & save named PNGs + 5x3 annotated contact sheet!
    seq_files = sorted(SEQ_DIR.glob("*.png"))
    print(f"Rendered {len(seq_files)} sequence frames in {SEQ_DIR}")

    cols, rows = 5, 3
    tw, th = 360, 640
    pad_x, pad_y, hdr = 14, 48, 56
    sheet_w = cols * tw + (cols + 1) * pad_x
    sheet_h = rows * (th + pad_y) + hdr + pad_x
    sheet = Image.new("RGB", (sheet_w, sheet_h), (15, 19, 26))
    draw = ImageDraw.Draw(sheet)
    font_title = _pick_font(26)
    font_id = _pick_font(15)
    font_sub = _pick_font(13)
    draw.text(
        (pad_x, 14),
        "VF Studio V4.0 (Three.js RTX ANGLE-EGL) — 15 Góc Máy Thư Viện G & Các Trường Lân Cận (SGU / HCMUS / LHP)",
        font=font_title,
        fill=(255, 232, 145),
    )

    for idx, (pid, p) in enumerate(items):
        frame_idx = idx * 2 + 1
        src = seq_files[frame_idx] if frame_idx < len(seq_files) else seq_files[-1]
        named = OUT_DIR / f"{idx + 1:02d}_{pid}.png"
        shutil.copy2(src, named)

        c = idx % cols
        r = idx // cols
        x0 = pad_x + c * (tw + pad_x)
        y0 = hdr + r * (th + pad_y)
        im = Image.open(named).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(im, (x0, y0))
        draw.rectangle([x0, y0 + th, x0 + tw, y0 + th + pad_y - 6], fill=(24, 30, 42))
        draw.text((x0 + 6, y0 + th + 4), f"{idx + 1:02d}. {pid}", font=font_id, fill=(130, 215, 255))
        lbl = p["label"]
        if len(lbl) > 42:
            lbl = lbl[:41] + "…"
        draw.text((x0 + 6, y0 + th + 23), lbl, font=font_sub, fill=(235, 240, 248))

    sheet_out = OUT_DIR / "neighbor_school_cameras_sheet.jpg"
    sheet.save(sheet_out, format="JPEG", quality=92, optimize=True)
    print(f"WROTE_CONTACT_SHEET: {sheet_out}")


if __name__ == "__main__":
    main()
