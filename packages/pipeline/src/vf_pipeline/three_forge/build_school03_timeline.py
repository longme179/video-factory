"""
Studio V3.3 Declarative Timeline Builder for Episode 03:
"In This School, Everybody Fails Linguistics 1... Except Me"
(`school03_linguistics_curse`, 17 dynamic scenes @ 30fps, 1080x1920).

Reads `episodes/school03_linguistics_curse/build/audio_manifest.json` (produced by
`audio_school03.py`), stages `mix_master.wav` into Remotion `public/three_studio/`,
and writes `episodes/school03_linguistics_curse/build/three_timeline.json`.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[5]
EP_DIR = REPO_ROOT / "episodes" / "school03_linguistics_curse"
BUILD_DIR = EP_DIR / "build"
MANIFEST_PATH = BUILD_DIR / "audio_manifest.json"
OUT_TIMELINE = BUILD_DIR / "three_timeline.json"
PUB_AUDIO_DIR = REPO_ROOT / "packages" / "engine" / "public" / "three_studio"


def _slide(png: str) -> dict[str, Any]:
    # Sized cleanly for 9:16 vertical portrait framing so 100% of text reads with zero edge cropping!
    return {"png": png, "pos_bl": [0.0, 7.04, 2.75], "size": [3.15, 1.78], "rot_z_deg": 0}


def build_ep03_timeline() -> dict[str, Any]:
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Run audio_school03.py first! Missing: {MANIFEST_PATH}")

    audio = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    cues: list[dict[str, Any]] = audio["cues"]
    cmap = {c["id"]: c for c in cues}
    total_s = float(audio["duration_s"])
    fps = int(audio.get("fps", 30))

    # Stage episode audio into Remotion public/three_studio/ (zero-copy hardlink/copy)
    PUB_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    audio_dst = PUB_AUDIO_DIR / "school03_mix_master.wav"
    shutil.copy2(Path(audio["mix_master"]), audio_dst)

    # Key timing anchors directly from audio cues (0.000ms drift!)
    t_s01_end = cmap["c03_curse_intro"]["start"] - 0.08
    t_s02_end = cmap["c05_rule_asp"]["start"] - 0.06
    t_s03_end = cmap["c07_kevin"]["start"] - 0.08
    t_s04_end = cmap["c08_linda"]["start"] - 0.06
    t_s05_end = cmap["c10_not_me"]["start"] - 0.08
    t_s06_end = cmap["c14_midterm"]["start"] - 0.08
    t_s07_end = cmap["c16_pity_whisper"]["start"] - 0.06
    t_s08_end = cmap["c17_projected"]["start"] - 0.06
    t_s09_end = cmap["c19_music_stopped"]["start"] + 1.88
    t_s10_end = cmap["c20_kevin_grab"]["start"] - 0.06
    t_s11_end = cmap["c22_truth"]["start"] - 0.06
    t_s12_end = cmap["c23_q4_punch"]["start"] + 1.85
    t_s13_end = cmap["c24_next_week"]["start"] - 0.08
    t_s14_end = cmap["c28_ta_condition"]["start"] - 0.08
    t_s15_end = cmap["c30_friday_night"]["start"] - 0.06
    t_s16_end = cmap["c30_friday_night"]["start"] + 2.75

    # Helper for seated lecture-hall background crowd
    def _seated_crowd(held_mag: bool = False) -> list[dict[str, Any]]:
        held = {"glb": "magnifying_glass", "hand": "R", "offset": [0.06, 0.02, 0.0], "rot_deg": [0, 0, -25], "scale": 1.15} if held_mag else None
        act = "act_talk_animated" if held_mag else "act_sit_bench"
        return [
            {"id": "st_l2", "preset": "chef_sam", "pos_bl": [-3.85, 0.05, 0.0], "rot_z_deg": 180, "action": act, "phase_offset_s": 0.2, "held_prop": held, "face": {"brow": "worried", "lid": "open", "mouth": "frown"}},
            {"id": "st_r2", "preset": "marcus", "pos_bl": [3.85, 0.05, 0.0], "rot_z_deg": 180, "action": act, "phase_offset_s": 0.6, "held_prop": held, "face": {"brow": "worried", "lid": "open", "mouth": "closed"}},
            {"id": "st_l3", "preset": "maya", "pos_bl": [-2.35, -1.95, 0.0], "rot_z_deg": 180, "action": act, "phase_offset_s": 1.0, "held_prop": held, "face": {"brow": "sad", "lid": "half_tired", "mouth": "frown"}},
            {"id": "st_r3", "preset": "chef_sam", "pos_bl": [2.35, -1.95, 0.0], "rot_z_deg": 180, "action": act, "phase_offset_s": 1.4, "held_prop": held, "face": {"brow": "worried", "lid": "open", "mouth": "closed"}},
        ]

    shots: list[dict[str, Any]] = [
        # S01: Iconic HCMUE Block A Aerial Twilight Hook ("In this school..." + HUSS!)
        {
            "id": "S01_BlockA_Hook_Aerial",
            "start_s": 0.0,
            "end_s": round(t_s01_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_twilight",
            "focus_bl": [76.5, 7.6, 1.4],
            "camera": {
                "mode": "aerial_dive",
                "loc_bl": [64.5, -5.8, 13.8],
                "end_loc_bl": [74.4, 2.2, 2.3],
                "target_bl": [76.5, 9.5, 2.0],
                "end_target_bl": [76.5, 7.4, 1.35],
                "lens_mm": 28,
                "fstop": 3.2,
            },
            "actors": [
                {
                    "id": "leo", "preset": "leo", "pos_bl": [76.5, 8.6, 0.0], "end_pos_bl": [76.5, 6.8, 0.0],
                    "rot_z_deg": 0, "action": "act_walk_natural", "action_speed": 1.15,
                    "party_hat": "knit_beanie",
                    "held_prop": {"glb": "linguistics_textbook", "hand": "L", "offset": [0.06, -0.02, 0.0], "rot_deg": [0, 85, 0], "scale": 0.95},
                    "look_at_bl": [74.4, 2.2, 1.8],
                    "face": {"brow": "smug", "lid": "half_smug", "mouth": "smirk", "speaking_role": "leo"},
                },
                {
                    "id": "kevin_bg", "preset": "marcus", "pos_bl": [74.2, 7.3, 0.0], "rot_z_deg": -25,
                    "action": "act_shock_recoil", "action_loop": False,
                    "face": {"brow": "shock", "lid": "open", "mouth": "O", "fx": "sweat", "fx_strength": 0.85},
                },
                {
                    "id": "linda_bg", "preset": "maya", "pos_bl": [78.8, 7.5, 0.0], "rot_z_deg": 25,
                    "action": "act_shock_recoil", "action_loop": False,
                    "face": {"brow": "worried", "lid": "open", "mouth": "frown", "fx": "sweat", "fx_strength": 0.8},
                },
            ],
            "vfx": [
                {"id": "huss1_a", "kind": "huss", "pos_bl": [76.5, 6.9, 2.25], "start_s": cmap["c02_huss1"]["start"], "duration_s": 0.95, "scale": 1.05},
                {"id": "spk_h1", "kind": "spark_burst", "pos_bl": [76.5, 6.8, 1.5], "start_s": cmap["c02_huss1"]["start"], "duration_s": 0.55, "scale": 1.1, "color": "#ffdf5c"},
                {"id": "spd_h1", "kind": "speedlines", "start_s": cmap["c02_huss1"]["start"], "duration_s": 0.95},
            ],
        },

        # S02: Lecture Hall — Professor Cole & IPA Brackets vs Slashes Curse (-2 PTS!)
        {
            "id": "S02_Prof_IPA_Curse",
            "start_s": round(t_s01_end, 3),
            "end_s": round(t_s02_end, 3),
            "zone_glb": "stage_lecture_hall_v3",
            "mood": "filmic_twilight",
            "focus_bl": [-0.2, 6.2, 2.2],
            "screen_slide": _slide("slide_curse_ipa.png"),
            "camera": {
                "mode": "custom",
                "loc_bl": [-0.15, -0.35, 1.95],
                "end_loc_bl": [-0.15, 0.35, 2.02],
                "target_bl": [-0.15, 6.8, 2.15],
                "end_target_bl": [-0.15, 6.8, 2.20],
                "lens_mm": 28,
                "fstop": 2.8,
            },
            "actors": [
                {
                    "id": "prof", "preset": "mr_cole", "pos_bl": [-1.25, 5.15, 0.22], "rot_z_deg": 12,
                    "action": "act_point_accuse", "action_speed": 1.15,
                    "held_prop": {"glb": "ruler_prop", "hand": "R", "offset": [0.08, 0.04, 0.0], "rot_deg": [0, 0, -25], "scale": 1.05},
                    "look_at_bl": [-0.15, 0.0, 1.95],
                    "face": {"brow": "angry", "lid": "open", "mouth": "frown"},
                },
            ],
            "vfx": [
                {"id": "m2_pop", "kind": "minus2", "pos_bl": [0.65, 5.5, 1.65], "start_s": cmap["c04_rule_ipa"]["start"] + 1.2, "duration_s": 1.4, "scale": 1.05},
                {"id": "spk_m2", "kind": "spark_burst", "pos_bl": [0.5, 5.5, 1.7], "start_s": cmap["c04_rule_ipa"]["end"] - 0.2, "duration_s": 0.45, "scale": 0.95, "color": "#ff4a58"},
            ],
        },

        # S03: Lecture Hall — Aspiration & Crooked IC Tree Diagram (3.0 FAIL!)
        {
            "id": "S03_Prof_ICTree_Curse",
            "start_s": round(t_s02_end, 3),
            "end_s": round(t_s03_end, 3),
            "zone_glb": "stage_lecture_hall_v3",
            "mood": "filmic_twilight",
            "focus_bl": [0.0, 6.5, 2.2],
            "screen_slide": _slide("slide_ic_tree.png"),
            "camera": {
                "mode": "custom",
                "loc_bl": [0.15, 0.15, 2.05],
                "end_loc_bl": [0.05, 0.85, 2.15],
                "target_bl": [0.0, 6.9, 2.22],
                "end_target_bl": [0.0, 6.9, 2.25],
                "lens_mm": 28,
                "fstop": 2.8,
                "shake_amp": 0.015,
            },
            "actors": [
                {
                    "id": "prof", "preset": "mr_cole", "pos_bl": [-1.25, 5.20, 0.22], "rot_z_deg": 18,
                    "action": "act_lecture_strict", "action_speed": 1.05,
                    "held_prop": {"glb": "red_grading_pen", "hand": "R", "offset": [0.05, 0.02, 0.0], "rot_deg": [0, 0, -25], "scale": 1.45},
                    "look_at_bl": [0.1, 0.5, 2.0],
                    "face": {"brow": "angry", "lid": "half_smug", "mouth": "frown"},
                },
            ],
            "vfx": [
                {"id": "f3_pop", "kind": "fail_3", "pos_bl": [0.72, 5.5, 1.65], "start_s": cmap["c05_rule_asp"]["start"] + 1.1, "duration_s": 1.4, "scale": 1.05},
                {"id": "arc_red", "kind": "slash_arc", "pos_bl": [0.0, 5.4, 1.85], "start_s": cmap["c06_rule_tree"]["start"] + 0.5, "duration_s": 0.9, "scale": 1.1, "color": "#ff4252"},
            ],
        },

        # S04: Victim #1 — Kevin (3 all-nighters, 4.5! Clean medium portrait above captions!)
        {
            "id": "S04_Victim_Kevin_45",
            "start_s": round(t_s03_end, 3),
            "end_s": round(t_s04_end, 3),
            "zone_glb": "stage_lecture_hall_v3",
            "mood": "filmic_twilight",
            "focus_bl": [-2.25, 2.02, 1.18],
            "screen_slide": _slide("slide_midterm_fail.png"),
            "camera": {
                "mode": "custom",
                "loc_bl": [-1.25, 4.15, 1.42],
                "end_loc_bl": [-1.42, 3.85, 1.38],
                "target_bl": [-2.25, 2.02, 1.02],
                "end_target_bl": [-2.25, 2.02, 1.02],
                "lens_mm": 38,
                "fstop": 2.2,
            },
            "actors": [
                {
                    "id": "kevin", "preset": "marcus", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 162,
                    "action": "act_sit_bench", "action_speed": 1.0,
                    "look_at_bl": [-1.35, 4.0, 1.4],
                    "face": {"brow": "sad", "lid": "half_tired", "mouth": "frown", "fx": "sweat", "fx_strength": 0.95},
                },
            ],
            "props": [
                {"id": "k_book", "glb": "linguistics_textbook", "pos_bl": [-2.25, 2.55, 0.82], "rot_deg": [0, 0, 12]},
                {"id": "k_papers", "glb": "exam_paper_stack", "pos_bl": [-2.75, 2.55, 0.82], "scale": 0.55},
            ],
        },

        # S05: Victim #2 — Linda (memorized textbook, 4.75 & Valedictorian 4.9!)
        {
            "id": "S05_Victim_Linda_475",
            "start_s": round(t_s04_end, 3),
            "end_s": round(t_s05_end, 3),
            "zone_glb": "stage_lecture_hall_v3",
            "mood": "filmic_twilight",
            "focus_bl": [2.25, 2.02, 1.18],
            "screen_slide": _slide("slide_midterm_fail.png"),
            "camera": {
                "mode": "custom",
                "loc_bl": [1.15, 4.25, 1.44],
                "end_loc_bl": [1.38, 3.92, 1.40],
                "target_bl": [2.45, 2.02, 1.04],
                "end_target_bl": [2.45, 2.02, 1.04],
                "lens_mm": 36,
                "fstop": 2.2,
            },
            "actors": [
                {
                    "id": "linda", "preset": "maya", "pos_bl": [2.25, 2.02, 0.0], "rot_z_deg": -160,
                    "action": "act_sit_bench", "action_speed": 1.0,
                    "held_prop": {"glb": "linguistics_textbook", "hand": "L", "offset": [0.06, 0.02, 0.0], "rot_deg": [0, 80, 0], "scale": 1.05},
                    "look_at_bl": [1.25, 4.1, 1.42],
                    "face": {"brow": "shock", "lid": "open", "mouth": "O", "pupil": "tiny", "fx": "sweat", "fx_strength": 0.9},
                },
                {
                    "id": "valed", "preset": "chef_sam", "pos_bl": [3.55, 2.02, 0.0], "rot_z_deg": -175,
                    "action": "act_sit_bench",
                    "face": {"brow": "sad", "lid": "half_tired", "mouth": "frown"},
                },
            ],
            "props": [
                {"id": "l_book", "glb": "linguistics_textbook", "pos_bl": [2.25, 2.56, 0.82], "rot_deg": [0, 0, -14]},
            ],
        },

        # S06: "But not me. HUSS! Day by day. HUSS!" — Dusk Campus Grind Montage!
        {
            "id": "S06_Leo_Grind_HUSS",
            "start_s": round(t_s05_end, 3),
            "end_s": round(t_s06_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_dusk",
            "focus_bl": [76.5, 7.2, 1.2],
            "camera": {
                "mode": "custom",
                "loc_bl": [75.3, 4.1, 0.92],
                "end_loc_bl": [76.1, 4.5, 1.15],
                "target_bl": [76.5, 7.2, 1.25],
                "end_target_bl": [76.5, 7.2, 1.28],
                "lens_mm": 32,
                "fstop": 2.6,
                "shake_amp": 0.025,
            },
            "actors": [
                {
                    "id": "leo", "preset": "leo", "pos_bl": [76.5, 7.2, 0.0], "rot_z_deg": 10,
                    "action": "act_slap_swat", "action_speed": 1.35,
                    "party_hat": "knit_beanie",
                    "held_prop": {"glb": "red_grading_pen", "hand": "R", "offset": [0.06, 0.03, 0.0], "rot_deg": [0, 0, -25], "scale": 1.35},
                    "look_at_bl": [75.6, 4.3, 1.05],
                    "face": {"brow": "angry", "lid": "open", "mouth": "smirk", "speaking_role": "leo"},
                },
            ],
            "props": [
                {"id": "grind_table", "glb": "round_table", "pos_bl": [77.5, 7.3, 0.0]},
                {"id": "grind_book", "glb": "linguistics_textbook", "pos_bl": [77.5, 7.3, 0.81], "scale": 1.2},
            ],
            "vfx": [
                {"id": "huss2_b", "kind": "huss", "pos_bl": [75.8, 7.2, 2.08], "start_s": cmap["c11_huss2"]["start"], "duration_s": 0.95, "scale": 1.02},
                {"id": "spk_h2", "kind": "spark_burst", "pos_bl": [76.5, 7.0, 1.35], "start_s": cmap["c11_huss2"]["start"], "duration_s": 0.50, "scale": 1.05, "color": "#ffdf5c"},
                {"id": "arc_h2", "kind": "slash_arc", "pos_bl": [76.5, 7.2, 1.15], "start_s": cmap["c11_huss2"]["start"], "duration_s": 0.90, "scale": 1.05, "color": "#48e2ff"},
                {"id": "spd_h2", "kind": "speedlines", "start_s": cmap["c11_huss2"]["start"], "duration_s": 0.95},
                {"id": "huss3_b", "kind": "huss", "pos_bl": [77.1, 7.2, 2.15], "start_s": cmap["c13_huss3"]["start"], "duration_s": 1.00, "scale": 1.08},
                {"id": "spk_h3", "kind": "spark_burst", "pos_bl": [76.5, 7.0, 1.45], "start_s": cmap["c13_huss3"]["start"], "duration_s": 0.55, "scale": 1.15, "color": "#48e2ff"},
                {"id": "spd_h3", "kind": "speedlines", "start_s": cmap["c13_huss3"]["start"], "duration_s": 1.00},
            ],
        },

        # S07: Midterm Results — 80-Student Lecture Hall, Leo Walks Up Center Red Aisle!
        {
            "id": "S07_Midterm_WalkUp_Aisle",
            "start_s": round(t_s06_end, 3),
            "end_s": round(t_s07_end, 3),
            "zone_glb": "stage_lecture_hall_v3",
            "mood": "filmic_dark_academia",
            "focus_bl": [0.0, 2.2, 1.4],
            "screen_slide": _slide("slide_midterm_fail.png"),
            "camera": {
                "mode": "custom",
                "loc_bl": [0.0, -3.5, 2.1],
                "end_loc_bl": [0.0, -1.6, 1.75],
                "target_bl": [0.0, 4.5, 1.85],
                "end_target_bl": [0.0, 5.2, 1.95],
                "lens_mm": 30,
                "fstop": 2.8,
            },
            "actors": [
                {
                    "id": "leo", "preset": "leo", "pos_bl": [0.0, -0.5, 0.0], "end_pos_bl": [0.0, 3.2, 0.0],
                    "rot_z_deg": 180, "action": "act_walk_natural", "action_speed": 1.05,
                    "party_hat": "knit_beanie",
                    "look_at_bl": [0.0, 7.0, 2.5],
                    "face": {"brow": "neutral", "lid": "open", "mouth": "closed"},
                },
                {
                    "id": "prof", "preset": "mr_cole", "pos_bl": [-1.85, 5.15, 0.22], "rot_z_deg": 15,
                    "action": "act_idle_breathe",
                    "look_at_bl": [0.0, 2.0, 1.4],
                    "face": {"brow": "deadpan", "lid": "half_smug", "mouth": "closed"},
                },
                {"id": "kevin_r1", "preset": "marcus", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 155, "action": "act_sit_bench", "look_at_bl": [0.0, 2.0, 1.4], "face": {"brow": "worried", "lid": "open", "mouth": "frown"}},
                {"id": "linda_r1", "preset": "maya", "pos_bl": [2.25, 2.02, 0.0], "rot_z_deg": -155, "action": "act_sit_bench", "look_at_bl": [0.0, 2.0, 1.4], "face": {"brow": "worried", "lid": "open", "mouth": "frown"}},
                *_seated_crowd(False),
            ],
        },

        # S08: Pity Whisper OTS ("Poor kid in the beanie, probably got a 3.")
        {
            "id": "S08_Pity_Whisper_OTS",
            "start_s": round(t_s07_end, 3),
            "end_s": round(t_s08_end, 3),
            "zone_glb": "stage_lecture_hall_v3",
            "mood": "filmic_twilight",
            "focus_bl": [2.25, 2.02, 1.18],
            "screen_slide": _slide("slide_midterm_fail.png"),
            "camera": {
                "mode": "custom",
                "loc_bl": [1.10, 4.10, 1.42],
                "end_loc_bl": [1.28, 3.85, 1.38],
                "target_bl": [2.25, 2.02, 1.02],
                "end_target_bl": [2.25, 2.02, 1.02],
                "lens_mm": 40,
                "fstop": 2.2,
            },
            "actors": [
                {
                    "id": "student", "preset": "maya", "pos_bl": [2.25, 2.02, 0.0], "rot_z_deg": -155,
                    "action": "act_sit_bench",
                    "look_at_bl": [0.0, 3.2, 1.45],
                    "face": {"brow": "sad", "lid": "half_tired", "mouth": "frown", "speaking_role": "student"},
                },
                {
                    "id": "leo_bg", "preset": "leo", "pos_bl": [0.0, 3.3, 0.0], "rot_z_deg": 180,
                    "action": "act_idle_breathe", "party_hat": "knit_beanie",
                    "face": {"brow": "neutral", "lid": "open", "mouth": "closed"},
                },
            ],
        },

        # S09: GIANT GOLDEN 5.25 REVEAL -> TOTAL DEAD SILENCE! (Full slide + Professor + Leo visible!)
        {
            "id": "S09_Score_525_DeadSilence",
            "start_s": round(t_s08_end, 3),
            "end_s": round(t_s09_end, 3),
            "zone_glb": "stage_lecture_hall_v3",
            "mood": "filmic_dark_academia",
            "focus_bl": [0.0, 6.8, 2.55],
            "screen_slide": _slide("slide_score_525.png"),
            "camera": {
                "mode": "custom",
                "loc_bl": [0.0, 0.1, 1.95],
                "end_loc_bl": [0.0, 1.4, 2.15],
                "target_bl": [0.0, 7.04, 2.38],
                "end_target_bl": [0.0, 7.04, 2.52],
                "lens_mm": 28,
                "punch_lens_mm": 32,
                "fstop": 2.8,
            },
            "actors": [
                {
                    "id": "prof", "preset": "mr_cole", "pos_bl": [-1.35, 5.15, 0.22], "rot_z_deg": 28,
                    "action": "act_shock_recoil", "action_loop": False,
                    "look_at_bl": [0.0, 7.04, 2.75],
                    "face": {"brow": "shock", "lid": "open", "mouth": "O", "pupil": "tiny", "fx": "sweat", "fx_strength": 0.95},
                },
                {
                    "id": "leo", "preset": "leo", "pos_bl": [0.85, 4.45, 0.0], "rot_z_deg": -18,
                    "action": "act_smug_lean", "party_hat": "knit_beanie",
                    "look_at_bl": [0.0, 1.0, 1.8],
                    "face": {"brow": "smug", "lid": "half_smug", "mouth": "smirk", "speaking_role": "leo"},
                },
            ],
            "vfx": [
                {"id": "flash_525", "kind": "impact_flash", "start_s": cmap["c18_score_525"]["start"], "duration_s": 0.28, "color": "#FFE066"},
                {"id": "b_525", "kind": "score_525", "pos_bl": [0.0, 5.6, 1.80], "start_s": cmap["c18_score_525"]["start"], "duration_s": 1.45, "scale": 1.05},
            ],
        },

        # S10: WORLD CUP CELEBRATION EXPLOSION! (5 Diverse IK Dances + Confetti + Disco!)
        {
            "id": "S10_WorldCup_Explosion",
            "start_s": round(t_s09_end, 3),
            "end_s": round(t_s10_end, 3),
            "zone_glb": "stage_lecture_hall_v3",
            "mood": "filmic_twilight",
            "enable_confetti": True,
            "focus_bl": [0.0, 2.8, 1.3],
            "disco_pos_bl": [0.0, 2.8, 4.2],
            "screen_slide": _slide("slide_score_525.png"),
            "camera": {
                "mode": "custom",
                "loc_bl": [0.0, -2.0, 1.85],
                "end_loc_bl": [0.4, -1.2, 1.65],
                "target_bl": [0.0, 3.2, 1.45],
                "end_target_bl": [0.0, 3.2, 1.55],
                "lens_mm": 28,
                "fstop": 2.8,
                "shake_amp": 0.032,
            },
            "actors": [
                {"id": "leo", "preset": "leo", "pos_bl": [0.0, 3.4, 0.0], "rot_z_deg": 0, "action": "act_dance_disco_point", "action_speed": 1.3, "party_hat": "knit_beanie", "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
                {"id": "kevin", "preset": "marcus", "pos_bl": [-1.25, 2.9, 0.0], "rot_z_deg": -18, "action": "act_dance_hype_jump", "action_speed": 1.25, "phase_offset_s": 0.15, "face": {"brow": "happy", "lid": "open", "mouth": "A"}},
                {"id": "linda", "preset": "maya", "pos_bl": [1.25, 2.9, 0.0], "rot_z_deg": 18, "action": "act_dance_shuffle_step", "action_speed": 1.2, "phase_offset_s": 0.35, "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
                {"id": "st_wc1", "preset": "chef_sam", "pos_bl": [-2.2, 1.4, 0.0], "rot_z_deg": -10, "action": "act_dance_twist_groove", "action_speed": 1.2, "phase_offset_s": 0.55, "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
                {"id": "st_wc2", "preset": "marcus", "pos_bl": [2.2, 1.4, 0.0], "rot_z_deg": 10, "action": "act_dance_wave_sway", "action_speed": 1.2, "phase_offset_s": 0.75, "face": {"brow": "happy", "lid": "open", "mouth": "smile"}},
            ],
            "vfx": [
                {"id": "flash_wc", "kind": "impact_flash", "start_s": round(t_s09_end, 3), "duration_s": 0.30, "color": "#FFE066"},
                {"id": "spk_wc", "kind": "spark_burst", "pos_bl": [0.0, 3.0, 1.8], "start_s": round(t_s09_end + 0.05, 3), "duration_s": 0.75, "scale": 1.4, "color": "#ffe066"},
            ],
        },

        # S11: 180-Deg OTS Kevin ("How did you beat the 5-point curse?!")
        {
            "id": "S11_Kevin_Grabs_OTS",
            "start_s": round(t_s10_end, 3),
            "end_s": round(t_s11_end, 3),
            "zone_glb": "stage_lecture_hall_v3",
            "mood": "filmic_dusk",
            "focus_bl": [0.75, 3.5, 1.48],
            "screen_slide": _slide("slide_score_525.png"),
            "camera": {
                "mode": "ots",
                "speaker_id": "kevin",
                "listener_id": "leo",
                "cam_side": -1,
                "lens_mm": 52,
                "fstop": 2.1,
            },
            "actors": [
                {"id": "leo", "preset": "leo", "pos_bl": [-0.85, 3.3, 0.0], "rot_z_deg": 82, "action": "act_smug_lean", "party_hat": "knit_beanie", "look_at_bl": [0.75, 3.5, 1.48], "face": {"brow": "smug", "lid": "half_smug", "mouth": "smirk"}},
                {"id": "kevin", "preset": "marcus", "pos_bl": [0.75, 3.5, 0.0], "rot_z_deg": -82, "action": "act_talk_animated", "action_speed": 1.3, "look_at_bl": [-0.85, 3.3, 1.48], "face": {"brow": "shock", "lid": "open", "mouth": "O", "pupil": "tiny", "fx": "sweat", "fx_strength": 0.85, "speaking_role": "kevin"}},
            ],
        },

        # S12: 180-Deg Reverse Close-Up Leo ("I told him the truth. Question 4...")
        {
            "id": "S12_Leo_Truth_ReverseCU",
            "start_s": round(t_s11_end, 3),
            "end_s": round(t_s12_end, 3),
            "zone_glb": "stage_lecture_hall_v3",
            "mood": "filmic_dusk",
            "focus_bl": [-0.85, 3.3, 1.48],
            "screen_slide": _slide("slide_question4_margin.png"),
            "camera": {
                "mode": "closeup",
                "speaker_id": "leo",
                "listener_id": "kevin",
                "cam_side": -1,
                "lens_mm": 64,
                "fstop": 2.0,
            },
            "actors": [
                {
                    "id": "leo", "preset": "leo", "pos_bl": [-0.85, 3.3, 0.0], "rot_z_deg": 82,
                    "action": "act_talk_animated", "party_hat": "knit_beanie",
                    "held_prop": {"glb": "red_grading_pen", "hand": "R", "offset": [0.06, 0.02, 0.0], "rot_deg": [0, 0, -25], "scale": 1.3},
                    "look_at_bl": [0.75, 3.5, 1.48],
                    "face": {"brow": "smug", "lid": "half_smug", "mouth": "smirk", "speaking_role": "leo"},
                },
                {"id": "kevin", "preset": "marcus", "pos_bl": [0.75, 3.5, 0.0], "rot_z_deg": -82, "action": "act_idle_breathe", "look_at_bl": [-0.85, 3.3, 1.48], "face": {"brow": "shock", "lid": "open", "mouth": "O"}},
            ],
        },

        # S13: Question 4 Margin Correction Reveal Slide (100% legible in 9:16 + Leo pointing!)
        {
            "id": "S13_Q4_Margin_Slide",
            "start_s": round(t_s12_end, 3),
            "end_s": round(t_s13_end, 3),
            "zone_glb": "stage_lecture_hall_v3",
            "mood": "filmic_dusk",
            "focus_bl": [0.0, 6.8, 2.45],
            "screen_slide": _slide("slide_question4_margin.png"),
            "camera": {
                "mode": "custom",
                "loc_bl": [0.05, 0.15, 2.12],
                "end_loc_bl": [0.0, 0.95, 2.22],
                "target_bl": [0.0, 7.04, 2.38],
                "end_target_bl": [0.0, 7.04, 2.42],
                "lens_mm": 28,
                "fstop": 2.8,
            },
            "actors": [
                {
                    "id": "leo", "preset": "leo", "pos_bl": [-1.25, 4.95, 0.22], "rot_z_deg": 18,
                    "action": "act_point_accuse", "party_hat": "knit_beanie",
                    "held_prop": {"glb": "red_grading_pen", "hand": "R", "offset": [0.06, 0.02, 0.0], "rot_deg": [0, 0, -25], "scale": 1.45},
                    "look_at_bl": [0.0, 0.6, 2.1],
                    "face": {"brow": "smug", "lid": "half_smug", "mouth": "smirk", "speaking_role": "leo"},
                },
            ],
            "vfx": [
                {"id": "spk_q4", "kind": "spark_burst", "pos_bl": [0.55, 5.8, 2.3], "start_s": cmap["c23_q4_punch"]["end"] - 0.35, "duration_s": 0.50, "scale": 1.0, "color": "#48e2ff"},
            ],
        },

        # S14: Next Week Comedy Escalation — Magnifying Glasses & Linda's Ruler Auditing the Prof!
        {
            "id": "S14_NextWeek_Magnifying_Audit",
            "start_s": round(t_s13_end, 3),
            "end_s": round(t_s14_end, 3),
            "zone_glb": "stage_lecture_hall_v3",
            "mood": "filmic_daylight",
            "focus_bl": [0.0, 4.2, 1.7],
            "screen_slide": _slide("slide_lecture_errors.png"),
            "camera": {
                "mode": "custom",
                "loc_bl": [-0.85, -0.55, 1.95],
                "end_loc_bl": [0.85, 0.45, 1.85],
                "target_bl": [0.0, 5.2, 1.85],
                "end_target_bl": [0.0, 5.2, 1.90],
                "lens_mm": 28,
                "fstop": 2.8,
            },
            "actors": [
                {
                    "id": "prof", "preset": "mr_cole", "pos_bl": [-1.35, 5.25, 0.22], "rot_z_deg": 14,
                    "action": "act_shock_recoil", "action_loop": False,
                    "look_at_bl": [0.5, 3.2, 1.4],
                    "face": {"brow": "shock", "lid": "open", "mouth": "O", "pupil": "tiny", "fx": "sweat", "fx_strength": 1.0},
                },
                {
                    "id": "kevin_aud", "preset": "marcus", "pos_bl": [-0.75, 3.25, 0.0], "rot_z_deg": 135,
                    "action": "act_talk_animated", "action_speed": 1.25,
                    "held_prop": {"glb": "magnifying_glass", "hand": "R", "offset": [0.07, 0.03, 0.0], "rot_deg": [0, 0, -25], "scale": 1.65},
                    "look_at_bl": [0.0, 7.04, 2.75],
                    "face": {"brow": "angry", "lid": "open", "mouth": "smirk"},
                },
                {
                    "id": "linda_aud", "preset": "maya", "pos_bl": [0.95, 3.55, 0.0], "rot_z_deg": -135,
                    "action": "act_point_accuse", "action_speed": 1.15,
                    "held_prop": {"glb": "ruler_prop", "hand": "R", "offset": [0.08, 0.02, 0.0], "rot_deg": [0, 0, -20], "scale": 1.45},
                    "look_at_bl": [0.0, 7.04, 2.75],
                    "face": {"brow": "angry", "lid": "open", "mouth": "closed"},
                },
                *_seated_crowd(True),
            ],
        },

        # S15: Professor Cole's Condition ("Next semester, you are my teaching assistant.")
        {
            "id": "S15_Prof_TA_Condition",
            "start_s": round(t_s14_end, 3),
            "end_s": round(t_s15_end, 3),
            "zone_glb": "stage_lecture_hall_v3",
            "mood": "filmic_dusk",
            "focus_bl": [-0.85, 4.85, 1.7],
            "screen_slide": _slide("slide_lecture_errors.png"),
            "camera": {
                "mode": "ots",
                "speaker_id": "prof",
                "listener_id": "leo",
                "cam_side": -1,
                "lens_mm": 52,
                "fstop": 2.1,
            },
            "actors": [
                {
                    "id": "prof", "preset": "mr_cole", "pos_bl": [-0.85, 4.85, 0.22], "rot_z_deg": 82,
                    "action": "act_point_accuse", "action_speed": 1.0,
                    "look_at_bl": [0.85, 4.85, 1.7],
                    "face": {"brow": "smug", "lid": "half_smug", "mouth": "smirk", "speaking_role": "professor"},
                },
                {
                    "id": "leo", "preset": "leo", "pos_bl": [0.85, 4.85, 0.22], "rot_z_deg": -82,
                    "action": "act_shock_recoil", "action_loop": False, "party_hat": "knit_beanie",
                    "look_at_bl": [-0.85, 4.85, 1.7],
                    "face": {"brow": "shock", "lid": "open", "mouth": "O", "pupil": "tiny", "fx": "sweat", "fx_strength": 0.9},
                },
            ],
        },

        # S16: Friday Night Contrast — Everybody Celebrating at HCMUE Block A Party!
        {
            "id": "S16_Friday_BlockA_Party",
            "start_s": round(t_s15_end, 3),
            "end_s": round(t_s16_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_twilight",
            "enable_confetti": True,
            "focus_bl": [76.5, 7.2, 1.3],
            "disco_pos_bl": [76.5, 7.2, 3.6],
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 2.2, 1.75],
                "end_loc_bl": [76.8, 3.0, 1.65],
                "target_bl": [76.5, 7.2, 1.35],
                "end_target_bl": [76.5, 7.2, 1.35],
                "lens_mm": 30,
                "fstop": 2.8,
            },
            "string_lights": [
                {"start_bl": [70.0, 6.8, 3.8], "end_bl": [83.0, 6.8, 3.8], "count": 11, "sag": 0.45},
            ],
            "balloons": [
                {"pos_bl": [73.8, 7.4, 2.2], "color": "#ff5c8a", "bob_phase": 0.3},
                {"pos_bl": [76.5, 8.2, 2.6], "color": "#48dcff", "bob_phase": 1.6},
                {"pos_bl": [79.2, 7.4, 2.2], "color": "#ffd447", "bob_phase": 2.9},
            ],
            "actors": [
                {"id": "kevin_p", "preset": "marcus", "pos_bl": [75.1, 7.2, 0.0], "rot_z_deg": -15, "action": "act_dance_disco_point", "action_speed": 1.25, "party_hat": "party_hat_blue", "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
                {"id": "linda_p", "preset": "maya", "pos_bl": [77.9, 7.2, 0.0], "rot_z_deg": 15, "action": "act_dance_hype_jump", "action_speed": 1.2, "phase_offset_s": 0.3, "party_hat": "party_hat_orange", "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
                {"id": "st_p", "preset": "chef_sam", "pos_bl": [76.5, 8.2, 0.0], "rot_z_deg": 0, "action": "act_dance_twist_groove", "action_speed": 1.25, "phase_offset_s": 0.6, "party_hat": "party_hat_blue", "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
            ],
        },

        # S17: KILLER FRIDAY-NIGHT TWIST — Leo Alone Grading 200 Papers with Red Pen + FULL MILO Cameo!
        {
            "id": "S17_Friday_RedPen_Twist_Milo",
            "start_s": round(t_s16_end, 3),
            "end_s": round(total_s, 3),
            "zone_glb": "stage_lecture_hall_v3",
            "mood": "filmic_dusk",
            "focus_bl": [3.85, 5.65, 1.45],
            "camera": {
                "mode": "custom",
                "loc_bl": [3.78, 2.35, 1.68],
                "end_loc_bl": [3.84, 2.95, 1.62],
                "target_bl": [3.85, 5.65, 1.32],
                "end_target_bl": [3.85, 5.65, 1.35],
                "lens_mm": 32,
                "fstop": 2.4,
            },
            "string_lights": [
                {"start_bl": [2.8, 4.9, 2.55], "end_bl": [4.9, 4.9, 2.55], "count": 5, "sag": 0.15, "colors": ["#ffd88c", "#ffba68"]},
            ],
            "actors": [
                {
                    "id": "leo", "preset": "leo", "pos_bl": [3.78, 6.08, 0.22], "rot_z_deg": 0,
                    "action": "act_talk_animated", "action_speed": 1.05,
                    "party_hat": "knit_beanie",
                    "held_prop": {"glb": "red_grading_pen", "hand": "R", "offset": [0.06, 0.03, 0.0], "rot_deg": [0, 0, -20], "scale": 1.75},
                    "look_at_bl": [3.8, 2.6, 1.65],
                    "face": {"brow": "smug", "lid": "half_smug", "mouth": "smirk", "fx": "blush", "fx_strength": 0.28, "speaking_role": "leo"},
                },
                {
                    "id": "milo", "preset": "milo", "pos_bl": [4.26, 5.26, 1.02], "rot_z_deg": -24,
                    "action": "cat_beg_paw", "action_speed": 1.35,
                    "party_hat": "party_hat_mini_gold",
                },
            ],
            "props": [
                {"id": "stack_1", "glb": "exam_paper_stack", "pos_bl": [3.28, 5.34, 1.02], "scale": 1.12},
                {"id": "stack_2", "glb": "exam_paper_stack", "pos_bl": [3.58, 5.18, 1.02], "rot_deg": [0, 0, 22], "scale": 0.85},
                {"id": "book_desk", "glb": "linguistics_textbook", "pos_bl": [3.95, 5.22, 1.02], "rot_deg": [0, 0, -14]},
            ],
            "vfx": [
                {"id": "huss_end", "kind": "huss", "pos_bl": [3.85, 5.5, 2.22], "start_s": cmap["c33_huss_end"]["start"], "duration_s": 1.15, "scale": 1.02},
                {"id": "spk_end", "kind": "spark_burst", "pos_bl": [3.85, 5.4, 1.65], "start_s": cmap["c33_huss_end"]["start"], "duration_s": 0.60, "scale": 1.15, "color": "#ffdf5c"},
                {"id": "flash_end", "kind": "impact_flash", "start_s": cmap["c33_huss_end"]["start"], "duration_s": 0.22, "color": "#FFE066"},
            ],
        },
    ]

    timeline = {
        "episode_id": "school03_linguistics_curse",
        "title": "In This School, Everybody Fails Linguistics 1... Except Me",
        "fps": fps,
        "duration_s": total_s,
        "total_frames": int(round(total_s * fps)),
        "width": 1080,
        "height": 1920,
        "audioSrc": "three_studio/school03_mix_master.wav",
        "channelHandle": "@longme179",
        "showWatermark": True,
        "enableN8AO": False,
        "enableDOF": True,
        "cues": cues,
        "visemes": audio["visemes"],
        "shots": shots,
    }
    OUT_TIMELINE.write_text(json.dumps(timeline, indent=2), encoding="utf-8")
    print(f"[Ep03 Timeline DONE] {len(shots)} shots, {total_s:.2f}s ({timeline['total_frames']}f @ {fps}fps) -> {OUT_TIMELINE}")
    return timeline


if __name__ == "__main__":
    build_ep03_timeline()
