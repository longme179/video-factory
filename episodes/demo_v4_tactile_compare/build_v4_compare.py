#!/usr/bin/env python3
"""
VF Studio V4.0 — 12-Second 4-Zone Before (V3.6) vs After (V4.0 Tactile Toy-Cinema) Showcase Builder
4 iconic 3.0s shots (360f @ 30fps):
  1. 0.0-3.0s: HCMUE Block B Self-Study Hall (Sảnh B marble tiles, LED panels, study clutter, bulletin board, Pepsi, stucco walls)
  2. 3.0-6.0s: I ❤️ HCMUE Front Yard & Block A (Saigon asphalt grit, terracotta planters, stucco walls, Leo + Milo)
  3. 6.0-9.0s: HCMUE Lecture Hall V3 (woodgrain desks, dusty chalkboard, chalk tray, wall clock, beams, 400 blue pens)
  4. 9.0-12.0s: Hero Close-Up Trio (Leo fleece/beanie/straps/glasses + Kevin varsity/snaps/denim + Milo tabby fur)
"""
from __future__ import annotations

import json
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
OUT_TL = OUT_DIR / "timeline.json"

LB_X, LB_Y, LB_Z = 82.5, 80.8, 0.45
IH_X, IH_Y, IH_Z = 100.0, 4.9, 0.03

BLOCK_B_LIGHTS = [
    {"start_bl": [76.5, 80.8, 3.72], "end_bl": [87.5, 80.8, 3.72], "count": 9, "sag": 0.22, "colors": ["#ffe0a0", "#ffbe66", "#fff4d6"]},
]


def main() -> None:
    shots = [
        # 1. Sảnh B Self-Study Hall (terrazzo tiles, stucco walls, LED ceiling panels, study clutter, bulletin board)
        {
            "id": "Z1_SanhB_SelfStudy",
            "start_s": 0.0,
            "end_s": 3.0,
            "zone_glb": "campus_full",
            "mood": "filmic_dusk",
            "top_badge": "1/4 • SẢNH B TỰ HỌC HCMUE",
            "focus_bl": [LB_X, LB_Y, LB_Z + 1.20],
            "camera": {
                "mode": "custom",
                "loc_bl": [85.8, 77.8, LB_Z + 1.65],
                "end_loc_bl": [84.2, 78.6, LB_Z + 1.48],
                "target_bl": [LB_X - 0.8, LB_Y + 0.6, LB_Z + 1.25],
                "end_target_bl": [LB_X - 0.5, LB_Y + 0.4, LB_Z + 1.18],
                "lens_mm": 28,
                "fstop": 2.8,
            },
            "string_lights": BLOCK_B_LIGHTS,
            "actors": [
                {"id": "leo", "preset": "leo", "pos_bl": [LB_X - 0.42, LB_Y + 0.80, LB_Z], "rot_z_deg": 18, "action": "act_sit_bench", "party_hat": "knit_beanie", "look_at_bl": [LB_X + 0.42, LB_Y + 0.80, LB_Z + 1.15], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
                {"id": "kevin", "preset": "marcus", "pos_bl": [LB_X + 0.42, LB_Y + 0.80, LB_Z], "rot_z_deg": -18, "action": "act_sit_bench", "look_at_bl": [LB_X - 0.42, LB_Y + 0.80, LB_Z + 1.15], "face": {"brow": "happy", "lid": "open", "mouth": "smile"}},
            ],
        },
        # 2. I ❤️ HCMUE Front Yard + Planters + Asphalt Grit
        {
            "id": "Z2_IHeartHCMUE_Yard",
            "start_s": 3.0,
            "end_s": 6.0,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "top_badge": "2/4 • SÂN TRƯỚC I ❤️ HCMUE",
            "focus_bl": [IH_X, IH_Y + 0.5, 1.45],
            "camera": {
                "mode": "custom",
                "loc_bl": [IH_X - 2.0, 2.35, 1.55],
                "end_loc_bl": [IH_X + 0.8, 2.25, 1.65],
                "target_bl": [IH_X, IH_Y + 2.2, 1.42],
                "end_target_bl": [IH_X, IH_Y + 1.8, 1.48],
                "lens_mm": 26,
                "fstop": 2.8,
            },
            "actors": [
                {"id": "leo", "preset": "leo", "pos_bl": [IH_X - 0.45, IH_Y + 0.4, IH_Z], "end_pos_bl": [IH_X - 0.45, IH_Y - 0.6, IH_Z], "rot_z_deg": 0, "action": "act_pocket_cool_walk", "party_hat": "knit_beanie", "look_at_bl": [IH_X, 1.5, 1.5], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
                {"id": "milo", "preset": "milo", "pos_bl": [IH_X + 0.55, IH_Y + 0.3, IH_Z], "end_pos_bl": [IH_X + 0.55, IH_Y - 0.7, IH_Z], "rot_z_deg": 0, "action": "cat_trot", "party_hat": "party_hat_mini_gold"},
            ],
        },
        # 3. Lecture Hall V3 (woodgrain desks, dusty chalkboard, chalk tray, wall clock, beams, 400 blue pens)
        {
            "id": "Z3_LectureHall_V4",
            "start_s": 6.0,
            "end_s": 9.0,
            "zone_glb": "stage_lecture_hall_v3",
            "mood": "filmic_daylight",
            "top_badge": "3/4 • GIẢNG ĐƯỜNG V4 PBR",
            "focus_bl": [0.2, 5.2, 1.65],
            "camera": {
                "mode": "custom",
                "loc_bl": [-2.8, 0.8, 1.75],
                "end_loc_bl": [-1.2, 1.6, 1.95],
                "target_bl": [0.8, 6.8, 2.15],
                "end_target_bl": [1.4, 6.8, 2.25],
                "lens_mm": 26,
                "fstop": 3.0,
            },
            "props": [
                {"id": "pens400", "glb": "blue_pen_pile_400", "pos_bl": [-2.15, 2.55, 0.82], "scale": 0.85},
                {"id": "book_lh", "glb": "linguistics_textbook", "pos_bl": [-1.45, 2.55, 0.82], "rot_deg": [0, 0, 18]},
            ],
            "actors": [
                {"id": "leo", "preset": "leo", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 160, "action": "act_idle_breathe", "party_hat": "knit_beanie", "look_at_bl": [0.5, 6.8, 2.1], "face": {"brow": "happy", "lid": "open", "mouth": "smile"}},
            ],
        },
        # 4. Hero Close-Up Trio: Fleece, Ribbed Beanie, Backpack Straps, Varsity Snaps, Sneaker Laces & Milo Fur!
        {
            "id": "Z4_Cast_MicroDetail_CU",
            "start_s": 9.0,
            "end_s": 12.0,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "top_badge": "4/4 • VẢI, LEN, LÔNG & CHI TIẾT R15",
            "focus_bl": [79.8, 78.6, LB_Z + 1.15],
            "camera": {
                "mode": "custom",
                "loc_bl": [80.35, 75.85, LB_Z + 1.28],
                "end_loc_bl": [79.55, 76.15, LB_Z + 1.18],
                "target_bl": [79.92, 78.7, LB_Z + 1.14],
                "end_target_bl": [79.92, 78.7, LB_Z + 1.04],
                "lens_mm": 38,
                "fstop": 2.2,
            },
            "actors": [
                {"id": "leo", "preset": "leo", "pos_bl": [79.45, 78.7, LB_Z], "rot_z_deg": 18, "action": "act_idle_breathe", "party_hat": "knit_beanie", "look_at_bl": [80.1, 76.5, LB_Z + 1.3], "face": {"brow": "happy", "lid": "open", "mouth": "smile"}},
                {"id": "kevin", "preset": "marcus", "pos_bl": [80.35, 78.7, LB_Z], "rot_z_deg": -18, "action": "act_idle_breathe", "look_at_bl": [80.1, 76.5, LB_Z + 1.3], "face": {"brow": "happy", "lid": "open", "mouth": "smile"}},
                {"id": "milo", "preset": "milo", "pos_bl": [79.92, 78.25, LB_Z], "rot_z_deg": 0, "action": "cat_beg_paw", "party_hat": "party_hat_mini_gold"},
            ],
        },
    ]

    tl = {
        "episode_id": "demo_v4_tactile_compare",
        "title": "VF Studio V3.6 vs V4.0 Tactile Toy-Cinema Showcase",
        "preset": "cinema_v4_tactile",
        "fps": 30,
        "duration_s": 12.0,
        "total_frames": 360,
        "width": 1080,
        "height": 1920,
        "channelHandle": "@longme179",
        "showWatermark": True,
        "enableN8AO": True,
        "enableDOF": True,
        "cues": [],
        "visemes": {},
        "shots": shots,
    }
    OUT_TL.write_text(json.dumps(tl, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[V4 COMPARE TIMELINE] 4 zones | 12.0s (360f) -> {OUT_TL}")


if __name__ == "__main__":
    main()
