"""
VF Studio V8.0 — Episode 06: "IN THIS SCHOOL, DANCING IS ILLEGAL" (HCMUE Noir Remake v4)
Exact 22-shot beat-locked 9:16 (1080x1920 @ 30fps) remake of @dudeplayaofficial (17.133s, 154.3 BPM):
  - 100% UNTOUCHED bit-exact original soundtrack (`-c:a copy`)
  - 12 TRUE 1:1 DIRECT 3D MOCAP DANCES (ZERO procedural sine waves!):
      * All 6 original clean 5.5-6.0s fluid dances directly mocapped from `https://vt.tiktok.com/ZStM2uxg7/`:
        `act_real_01_giant_robot`, `act_real_02_mailman`, `act_real_03_doctor`,
        `act_real_04_cop_elevator`, `act_real_05_grandma`, `act_real_06_purple_kid`
      * User's exact TikTok Drill (`https://vt.tiktok.com/ZStMRcmoB/`, 100% tracked) -> `act_real_07_drill_tiktok`
      * 5 real-human 85-100%-tracked viral/Drill mocaps -> `act_real_08_uk_drill_body`,
        `act_real_09_griddy`, `act_real_10_jubi_slide`, `act_real_11_jabbawockeez`, `act_real_12_kazotsky_kick`
  - Natural 1.10-1.25x fluid dance speed + PURE SMALL BEAT TIME-JUMP (`beat_chop_jump_s: 0.14..0.18s`):
    When each kick/snare hits, smoothly skips +0.15s forward in the 4-6s dance loop (ZERO camera shake,
    ZERO beat zoom-punch, ZERO stiffness — pure organic bouncy rhythm!)
  - Shot #09 (0:07) in HCMUE Main Courtyard with 10-story Curved Glass Tower Block C behind!
  - Only 2 caption changes: TOWN -> SCHOOL, PRISON -> THE PRINCIPAL.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
EP_DIR = REPO_ROOT / "episodes" / "school06_no_dancing"
SRC_AUDIO = REPO_ROOT / "analysis" / "tiktok_ZSt6EeqEp" / "original_soundtrack.wav"
PUB_AUDIO = REPO_ROOT / "packages" / "engine" / "public" / "three_studio" / "ep06_original_soundtrack.wav"
FPS = 30
DURATION_S = 17.133
TOTAL_FRAMES = int(round(DURATION_S * FPS))  # 514 frames

# Exact 34 audio-detected kick/snare beat hits from `original_soundtrack.wav` (~154.3 BPM)
EXACT_BEAT_TIMES_S = [
    4.41, 4.78, 5.17, 5.56, 5.91, 6.23, 6.65, 7.00, 7.38, 7.78,
    8.10, 8.40, 8.94, 9.26, 9.56, 9.89, 10.19, 10.47, 10.91, 11.33,
    11.75, 12.07, 12.39, 12.88, 13.38, 13.79, 14.07, 14.46, 14.78,
    15.20, 15.52, 15.94, 16.28, 16.67,
]


def _actor(
    aid: str,
    preset: str,
    pos: list[float],
    rot: float,
    action: str,
    speed: float = 1.18,
    phase: float = 0.0,
    scale: float = 1.0,
    look_at: list[float] | None = None,
    brow: str = "smug",
    mouth: str = "smile",
) -> dict[str, Any]:
    a: dict[str, Any] = {
        "id": aid,
        "preset": preset,
        "pos_bl": pos,
        "rot_z_deg": rot,
        "action": action,
        "action_speed": speed,
        "action_loop": True,
        "phase_offset_s": phase,
        "face": {"brow": brow, "lid": "open", "mouth": mouth},
    }
    if scale != 1.0:
        a["scale"] = scale
    if look_at is not None:
        a["look_at_bl"] = look_at
    return a


def build_timeline() -> dict[str, Any]:
    cues = [
        {"id": "c01_in_this_school", "role": "leo", "speaker": "Narrator", "style": "noir_center", "text": "IN THIS *SCHOOL*", "start": 0.00, "end": 0.72},
        {"id": "c02_dancing_illegal", "role": "leo", "speaker": "Narrator", "style": "noir_center", "text": "DANCING IS ILLEGAL", "start": 0.74, "end": 1.78},
        {"id": "c03_catches_you", "role": "leo", "speaker": "Narrator", "style": "noir_center", "text": "AND IF HE CATCHES YOU DANCING", "start": 1.82, "end": 3.34},
        {"id": "c04_the_principal", "role": "leo", "speaker": "Narrator", "style": "noir_center", "text": "YOU GO TO *THE PRINCIPAL*", "start": 3.38, "end": 4.40},
        {"id": "c05_yes_drop", "role": "leo", "speaker": "Narrator", "style": "stamp", "text": "YES!", "start": 4.42, "end": 4.86},
    ]

    def giant_cole(
        action: str,
        speed: float = 1.15,
        phase: float = 0.0,
        rot: float = 0.0,
        look: list[float] | None = None,
        brow: str = "angry",
        mouth: str = "frown",
    ) -> dict[str, Any]:
        return _actor(
            "giant_principal",
            "mr_cole",
            [76.5, 21.8, 27.35],
            rot,
            action,
            speed=speed,
            phase=phase,
            scale=9.5,
            look_at=look,
            brow=brow,
            mouth=mouth,
        )

    shots: list[dict[str, Any]] = [
        # =====================================================================
        # INTRO SETUP (0.000 - 4.417s, 4 Narrative Noir Cuts)
        # =====================================================================
        {
            "id": "s01_in_this_school",
            "start_s": 0.000,
            "end_s": 0.733,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 16.0, 7.5],
            "crowdPreset": "busy_morning",
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 2.2, 6.8],
                "end_loc_bl": [76.5, 9.8, 5.2],
                "target_bl": [76.5, 20.5, 9.5],
                "end_target_bl": [76.5, 20.5, 10.2],
                "lens_mm": 24,
                "punch_lens_mm": 38,
                "fstop": 4.0,
            },
            "actors": [
                giant_cole("act_smug_lean", speed=0.5, look=[76.5, 4.0, 2.0]),
                _actor("leo_intro", "leo", [74.2, 7.6, 0.03], 12.0, "act_idle_breathe", speed=1.0, brow="worried", mouth="closed"),
                _actor("maya_intro", "maya", [79.0, 7.8, 0.03], -15.0, "act_idle_breathe", speed=1.0, brow="worried", mouth="closed"),
            ],
            "props": [
                {"id": "sign_nodance_01", "glb": "no_dancing_sign", "pos_bl": [72.6, 6.2, 0.03], "rot_deg": [0, 0, 8], "scale": 1.05},
                {"id": "sign_principal_01", "glb": "principal_sign", "pos_bl": [76.5, 17.6, 10.6], "rot_deg": [0, 0, 0], "scale": 1.35},
            ],
        },
        {
            "id": "s02_no_dancing_sign",
            "start_s": 0.733,
            "end_s": 1.800,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [72.6, 6.2, 2.08],
            "crowdPreset": "quiet_evening",
            "camera": {
                "mode": "custom",
                "loc_bl": [72.4, 3.65, 1.98],
                "end_loc_bl": [72.55, 4.25, 2.06],
                "target_bl": [72.6, 6.15, 2.08],
                "end_target_bl": [72.6, 6.15, 2.10],
                "lens_mm": 44,
                "punch_lens_mm": 52,
                "fstop": 2.0,
            },
            "actors": [giant_cole("act_smug_lean", speed=0.5)],
            "props": [
                {"id": "sign_nodance_02", "glb": "no_dancing_sign", "pos_bl": [72.6, 6.2, 0.03], "rot_deg": [0, 0, 0], "scale": 1.05},
                {"id": "sign_curb_02", "glb": "dancing_illegal_curb_sign", "pos_bl": [75.8, 6.6, 0.03], "rot_deg": [0, 0, -10], "scale": 1.0},
            ],
        },
        {
            "id": "s03_giant_principal_rooftop",
            "start_s": 1.800,
            "end_s": 3.367,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 21.8, 36.5],
            "crowdPreset": "off",
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 2.2, 6.5],
                "end_loc_bl": [76.5, 6.2, 11.5],
                "target_bl": [76.5, 21.8, 35.5],
                "end_target_bl": [76.5, 21.8, 38.8],
                "lens_mm": 22,
                "punch_lens_mm": 34,
                "fstop": 4.0,
            },
            "actors": [
                giant_cole("act_lecture_strict", speed=0.85, look=[76.5, 4.0, 6.0], brow="angry", mouth="frown"),
            ],
            "props": [
                {"id": "sign_principal_03", "glb": "principal_sign", "pos_bl": [76.5, 17.6, 10.6], "rot_deg": [0, 0, 0], "scale": 1.35},
            ],
        },
        {
            "id": "s04_the_principal_office",
            "start_s": 3.367,
            "end_s": 4.417,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 17.6, 8.2],
            "crowdPreset": "off",
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 3.6, 2.6],
                "end_loc_bl": [76.5, 7.2, 3.6],
                "target_bl": [76.5, 17.6, 7.0],
                "end_target_bl": [76.5, 17.6, 7.6],
                "lens_mm": 24,
                "punch_lens_mm": 34,
                "fstop": 3.5,
            },
            "actors": [
                _actor("guard_warn", "guard_bac", [73.4, 12.2, 1.58], -12.0, "act_point_accuse", speed=1.0, look_at=[76.5, 6.0, 3.5], brow="angry", mouth="frown"),
                _actor("guard_warn2", "mr_cole", [79.6, 12.2, 1.58], 12.0, "act_smug_lean", speed=0.9, look_at=[76.5, 6.0, 3.5], brow="angry", mouth="frown"),
            ],
            "props": [
                {"id": "sign_principal_04", "glb": "principal_sign", "pos_bl": [76.5, 17.6, 10.6], "rot_deg": [0, 0, 0], "scale": 1.35},
            ],
        },

        # =====================================================================
        # BEAT DROP CYCLE 1 (4.417 - 10.633s) — 100% TRUE DIRECT 3D MOCAP!
        # Natural 1.15-1.25x speed + gentle +0.15s beat time-jump (zero snap/shake!)
        # =====================================================================
        # #05 (4.417 - 5.000s): Giant Mr. Cole — Original ZStM2uxg7 Giant Robot Dance (`act_real_01_giant_robot`) + YES!
        {
            "id": "s05_drop_yes_real_giant_robot",
            "start_s": 4.417,
            "end_s": 5.000,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 21.8, 36.5],
            "crowdPreset": "off",
            "beat_chop": True,
            "beat_chop_jump_s": 0.16,
            "bottom_tag": "DANCING IS ILLEGAL",
            "camera": {
                "mode": "custom",
                "loc_bl": [68.0, 4.2, 23.0],
                "end_loc_bl": [70.0, 6.8, 25.5],
                "target_bl": [76.5, 21.8, 36.2],
                "end_target_bl": [76.5, 21.8, 36.5],
                "lens_mm": 24,
                "fstop": 4.0,
            },
            "actors": [
                giant_cole("act_real_01_giant_robot", speed=1.20, phase=0.8, brow="smug", mouth="smile"),
            ],
            "vfx": [
                {"id": "drop_flash_05", "kind": "impact_flash", "start_s": 4.417, "duration_s": 0.20, "color": "#FFFFFF"},
                {"id": "drop_speed_05", "kind": "speedlines", "start_s": 4.417, "duration_s": 0.36},
            ],
        },
        # #06 (5.000 - 5.483s): Giant Mr. Cole — Jabbawockeez Direct Mocap (`act_real_11_jabbawockeez`) over Block A!
        {
            "id": "s06_giant_real_jabbawockeez",
            "start_s": 5.000,
            "end_s": 5.483,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 21.8, 35.5],
            "crowdPreset": "off",
            "beat_chop": True,
            "beat_chop_jump_s": 0.15,
            "bottom_tag": "DANCING IS ILLEGAL",
            "camera": {
                "mode": "custom",
                "loc_bl": [92.0, 3.2, 4.2],
                "end_loc_bl": [89.0, 4.8, 5.8],
                "target_bl": [76.5, 21.8, 35.5],
                "end_target_bl": [76.5, 21.8, 36.5],
                "lens_mm": 22,
                "fstop": 4.0,
            },
            "actors": [
                giant_cole("act_real_11_jabbawockeez", speed=1.20, phase=0.3, brow="smug", mouth="smile"),
            ],
            "props": [
                {"id": "sign_curb_06", "glb": "dancing_illegal_curb_sign", "pos_bl": [87.0, 7.6, 0.03], "rot_deg": [0, 0, 22], "scale": 1.1},
            ],
        },
        # #07 (5.483 - 6.183s): LEO — Original ZStM2uxg7 Doctor Fluid Groove (`act_real_03_doctor`) in Sảnh B!
        {
            "id": "s07_sanhb_leo_real_doctor",
            "start_s": 5.483,
            "end_s": 6.183,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [77.2, 78.2, 1.15],
            "crowdPreset": "off",
            "beat_chop": True,
            "beat_chop_jump_s": 0.16,
            "camera": {
                "mode": "custom",
                "loc_bl": [79.5, 73.6, 1.48],
                "end_loc_bl": [78.8, 74.6, 1.42],
                "target_bl": [76.8, 78.8, 1.20],
                "end_target_bl": [77.0, 78.4, 1.18],
                "lens_mm": 28,
                "fstop": 3.2,
            },
            "actors": [
                _actor("leo_sb1", "leo", [77.2, 78.2, 0.45], 18.0, "act_real_03_doctor", speed=1.22, phase=0.9, brow="happy", mouth="smile"),
                _actor("bg_sb1", "sv_club_polo", [73.4, 79.4, 0.45], -18.0, "act_real_03_doctor", speed=1.22, phase=2.1, brow="happy", mouth="smile"),
            ],
        },
        # #08 (6.183 - 6.733s): LEO — Real Human Griddy Direct Mocap (`act_real_09_griddy`, 100%) in Sảnh B!
        {
            "id": "s08_sanhb_leo_real_griddy",
            "start_s": 6.183,
            "end_s": 6.733,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [77.2, 78.2, 1.18],
            "crowdPreset": "off",
            "beat_chop": True,
            "beat_chop_jump_s": 0.15,
            "camera": {
                "mode": "custom",
                "loc_bl": [78.5, 74.8, 1.25],
                "end_loc_bl": [78.0, 75.6, 1.28],
                "target_bl": [77.2, 78.2, 1.16],
                "end_target_bl": [77.2, 78.2, 1.20],
                "lens_mm": 32,
                "fstop": 2.8,
            },
            "actors": [
                _actor("leo_sb2", "leo", [77.2, 78.2, 0.45], 22.0, "act_real_09_griddy", speed=1.20, phase=0.5, brow="smug", mouth="smile"),
                _actor("bg_sb2", "sv_club_polo", [73.4, 79.4, 0.45], -18.0, "act_real_09_griddy", speed=1.20, phase=1.4, brow="happy", mouth="smile"),
            ],
        },
        # #09 (6.733 - 7.500s — 0:07!!): HCMUE MAIN COURTYARD + 10-STORY TOWER BLOCK C BACKGROUND!
        #     USER'S EXACT 100%-TRACKED DIRECT MOCAP DRILL (`act_real_07_drill_tiktok`, https://vt.tiktok.com/ZStMRcmoB/)!
        {
            "id": "s09_courtyard_block_c_real_drill",
            "start_s": 6.733,
            "end_s": 7.500,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [86.2, 55.0, 1.4],
            "crowdPreset": "off",
            "beat_chop": True,
            "beat_chop_jump_s": 0.16,
            "camera": {
                "mode": "custom",
                "loc_bl": [81.6, 55.2, 1.05],
                "end_loc_bl": [82.2, 55.2, 1.15],
                "target_bl": [87.5, 55.0, 2.15],
                "end_target_bl": [87.5, 55.0, 2.30],
                "lens_mm": 21,
                "fstop": 4.0,
            },
            "actors": [
                _actor("leo_07_drill", "leo", [85.8, 55.7, 0.02], -52.0, "act_real_07_drill_tiktok", speed=1.25, phase=0.2, brow="smug", mouth="smirk"),
                _actor("guard_07_drill", "guard_bac", [87.2, 54.0, 0.02], -56.0, "act_real_07_drill_tiktok", speed=1.25, phase=1.0, brow="smug", mouth="smile"),
            ],
        },
        # #10 (7.500 - 8.167s): MAYA & CHEF SAM — Original ZStM2uxg7 Grandma Groove (`act_real_05_grandma`) on Đỉnh Nóc Tòa A!
        {
            "id": "s10_rooftop_a_real_grandma",
            "start_s": 7.500,
            "end_s": 8.167,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.2, 24.8, 28.4],
            "crowdPreset": "off",
            "beat_chop": True,
            "beat_chop_jump_s": 0.16,
            "camera": {
                "mode": "custom",
                "loc_bl": [74.0, 20.6, 28.25],
                "end_loc_bl": [74.6, 21.2, 28.35],
                "target_bl": [76.2, 24.8, 28.45],
                "end_target_bl": [76.2, 24.8, 28.45],
                "lens_mm": 22,
                "fstop": 4.0,
            },
            "actors": [
                _actor("maya_r1", "maya", [75.0, 24.8, 27.33], -18.0, "act_real_05_grandma", speed=1.22, phase=0.8, brow="happy", mouth="smile"),
                _actor("chef_r1", "chef_sam", [77.2, 24.4, 27.33], -26.0, "act_real_05_grandma", speed=1.22, phase=2.2, brow="happy", mouth="smile"),
            ],
        },
        # #11 (8.167 - 8.617s): MAYA & CHEF SAM — Real Human UK Drill Body (`act_real_08_uk_drill_body`, 100% vis=0.95) Reverse Rooftop A!
        {
            "id": "s11_rooftop_a_real_uk_drill",
            "start_s": 8.167,
            "end_s": 8.617,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.2, 24.8, 28.4],
            "crowdPreset": "off",
            "beat_chop": True,
            "beat_chop_jump_s": 0.15,
            "camera": {
                "mode": "custom",
                "loc_bl": [78.6, 20.8, 28.75],
                "end_loc_bl": [78.0, 21.4, 28.60],
                "target_bl": [76.0, 24.6, 28.4],
                "end_target_bl": [76.0, 24.6, 28.4],
                "lens_mm": 22,
                "fstop": 4.0,
            },
            "actors": [
                _actor("maya_r2", "maya", [75.0, 24.8, 27.33], 22.0, "act_real_08_uk_drill_body", speed=1.22, phase=0.4, brow="happy", mouth="smile"),
                _actor("chef_r2", "chef_sam", [77.2, 24.4, 27.33], 14.0, "act_real_08_uk_drill_body", speed=1.22, phase=1.3, brow="happy", mouth="smile"),
            ],
        },
        # #12 (8.617 - 9.867s): MARCUS & LEO — Original ZStM2uxg7 Purple Kid Hip-Hop (`act_real_06_purple_kid`, 86.3% tracked!) on Đỉnh Tháp Kính Tòa C!
        {
            "id": "s12_rooftop_c_real_purple_kid",
            "start_s": 8.617,
            "end_s": 9.867,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [130.2, 54.0, 40.5],
            "crowdPreset": "off",
            "beat_chop": True,
            "beat_chop_jump_s": 0.18,
            "camera": {
                "mode": "custom",
                "loc_bl": [130.2, 49.0, 40.25],
                "end_loc_bl": [130.2, 50.2, 40.55],
                "target_bl": [130.2, 54.0, 40.55],
                "end_target_bl": [130.2, 54.0, 40.55],
                "lens_mm": 25,
                "fstop": 4.0,
            },
            "actors": [
                _actor("marcus_rc", "marcus", [129.0, 54.0, 39.5], -10.0, "act_real_06_purple_kid", speed=1.20, phase=0.6, brow="smug", mouth="smile"),
                _actor("leo_rc", "leo", [131.4, 54.0, 39.5], 10.0, "act_real_06_purple_kid", speed=1.20, phase=1.9, brow="happy", mouth="smile"),
            ],
        },
        # #13 (9.867 - 10.633s): PE SQUAD — Original ZStM2uxg7 Mailman Glide (`act_real_02_mailman`) at "I ❤️ HCMUE"!
        {
            "id": "s13_ilovehcmue_real_mailman",
            "start_s": 9.867,
            "end_s": 10.633,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [100.0, 5.4, 1.4],
            "crowdPreset": "off",
            "beat_chop": True,
            "beat_chop_jump_s": 0.16,
            "camera": {
                "mode": "custom",
                "loc_bl": [100.0, 2.25, 1.05],
                "end_loc_bl": [100.0, 2.55, 1.20],
                "target_bl": [100.0, 6.2, 1.65],
                "end_target_bl": [100.0, 6.2, 1.75],
                "lens_mm": 18,
                "fstop": 4.0,
            },
            "actors": [
                _actor("pe_m_13", "sv_pe_male", [98.7, 5.4, 0.02], -8.0, "act_real_02_mailman", speed=1.20, phase=0.5, brow="happy", mouth="smile"),
                _actor("pe_f_13", "sv_pe_female", [100.0, 5.5, 0.02], 0.0, "act_real_02_mailman", speed=1.20, phase=1.6, brow="happy", mouth="smile"),
                _actor("thth_13", "thth_student", [101.3, 5.4, 0.02], 8.0, "act_real_02_mailman", speed=1.20, phase=2.7, brow="happy", mouth="smile"),
            ],
        },

        # =====================================================================
        # BEAT DROP CYCLE 2 (10.633 - 16.917s) — DIFFERENT PHRASES & FLUID MOCAPS!
        # =====================================================================
        # #14 (10.633 - 11.283s): Giant Mr. Cole — Original ZStM2uxg7 Giant Robot Phrase 2 (`act_real_01_giant_robot`)!
        {
            "id": "s14_c2_giant_robot_p2",
            "start_s": 10.633,
            "end_s": 11.283,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 21.8, 36.0],
            "crowdPreset": "off",
            "beat_chop": True,
            "beat_chop_jump_s": 0.16,
            "camera": {
                "mode": "custom",
                "loc_bl": [95.0, 5.2, 6.2],
                "end_loc_bl": [90.5, 8.8, 10.5],
                "target_bl": [76.5, 21.8, 35.5],
                "end_target_bl": [76.5, 21.8, 36.5],
                "lens_mm": 24,
                "fstop": 4.0,
            },
            "actors": [
                giant_cole("act_real_01_giant_robot", speed=1.20, phase=2.8, brow="smug", mouth="smile"),
            ],
            "vfx": [
                {"id": "c2_flash_14", "kind": "impact_flash", "start_s": 10.633, "duration_s": 0.16, "color": "#FFFFFF"},
            ],
        },
        # #15 (11.283 - 11.750s): Giant Mr. Cole — Real Human Jubi Slide (`act_real_10_jubi_slide`, 100%) Close-Up!
        {
            "id": "s15_c2_giant_real_jubi",
            "start_s": 11.283,
            "end_s": 11.750,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 21.8, 38.0],
            "crowdPreset": "off",
            "beat_chop": True,
            "beat_chop_jump_s": 0.15,
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 6.2, 33.0],
                "end_loc_bl": [76.5, 7.6, 34.2],
                "target_bl": [76.5, 21.8, 37.5],
                "end_target_bl": [76.5, 21.8, 38.0],
                "lens_mm": 28,
                "fstop": 4.0,
            },
            "actors": [
                giant_cole("act_real_10_jubi_slide", speed=1.20, phase=0.7, brow="smug", mouth="smile"),
            ],
        },
        # #16 (11.750 - 12.233s): TRIO — User's Direct TikTok Drill (`act_real_07_drill_tiktok`) in Sảnh B!
        {
            "id": "s16_c2_sanhb_real_drill",
            "start_s": 11.750,
            "end_s": 12.233,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.2, 78.4, 1.15],
            "crowdPreset": "off",
            "beat_chop": True,
            "beat_chop_jump_s": 0.15,
            "camera": {
                "mode": "custom",
                "loc_bl": [79.8, 72.8, 1.45],
                "end_loc_bl": [79.0, 73.8, 1.40],
                "target_bl": [76.0, 78.8, 1.20],
                "end_target_bl": [76.2, 78.6, 1.20],
                "lens_mm": 24,
                "fstop": 3.5,
            },
            "actors": [
                _actor("leo_16", "leo", [76.6, 78.2, 0.45], 38.0, "act_real_07_drill_tiktok", speed=1.22, phase=0.6, brow="smug", mouth="smile"),
                _actor("maya_16", "maya", [74.6, 78.8, 0.45], 24.0, "act_real_07_drill_tiktok", speed=1.22, phase=1.4, brow="happy", mouth="smile"),
                _actor("marcus_16", "marcus", [78.4, 79.0, 0.45], 45.0, "act_real_07_drill_tiktok", speed=1.22, phase=2.2, brow="smug", mouth="smile"),
            ],
        },
        # #17 (12.233 - 13.000s): TRIO — Original ZStM2uxg7 Doctor Phrase 2 (`act_real_03_doctor`) Tight Sảnh B!
        {
            "id": "s17_c2_sanhb_real_doctor_p2",
            "start_s": 12.233,
            "end_s": 13.000,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.6, 78.2, 1.20],
            "crowdPreset": "off",
            "beat_chop": True,
            "beat_chop_jump_s": 0.16,
            "camera": {
                "mode": "custom",
                "loc_bl": [77.8, 74.8, 1.25],
                "end_loc_bl": [77.2, 75.6, 1.28],
                "target_bl": [76.5, 78.4, 1.18],
                "end_target_bl": [76.5, 78.4, 1.22],
                "lens_mm": 30,
                "fstop": 3.2,
            },
            "actors": [
                _actor("leo_17", "leo", [76.6, 78.2, 0.45], 18.0, "act_real_03_doctor", speed=1.22, phase=3.1, brow="happy", mouth="smile"),
                _actor("maya_17", "maya", [74.6, 78.8, 0.45], 8.0, "act_real_03_doctor", speed=1.22, phase=4.0, brow="happy", mouth="smile"),
                _actor("marcus_17", "marcus", [78.4, 79.0, 0.45], 26.0, "act_real_03_doctor", speed=1.22, phase=4.9, brow="smug", mouth="smile"),
            ],
        },
        # #18 (13.000 - 13.767s): STAFF SQUAD — Original ZStM2uxg7 Cop Elevator Groove (`act_real_04_cop_elevator`) on Block A Red Stairs!
        {
            "id": "s18_c2_stairs_real_cop",
            "start_s": 13.000,
            "end_s": 13.767,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 16.0, 4.0],
            "crowdPreset": "off",
            "beat_chop": True,
            "beat_chop_jump_s": 0.16,
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 10.6, 2.30],
                "end_loc_bl": [76.5, 9.6, 2.20],
                "target_bl": [76.5, 16.0, 4.05],
                "end_target_bl": [76.5, 16.0, 4.15],
                "lens_mm": 24,
                "fstop": 3.5,
            },
            "actors": [
                _actor("guard_18", "guard_bac", [76.5, 16.0, 3.06], 0.0, "act_real_04_cop_elevator", speed=1.22, phase=1.0, brow="smug", mouth="smirk"),
                _actor("lan_18", "lecturer_ms_lan", [74.4, 16.0, 3.06], -10.0, "act_real_04_cop_elevator", speed=1.22, phase=2.2, brow="happy", mouth="smile"),
                _actor("co_18", "canteen_co", [78.6, 16.0, 3.06], 10.0, "act_real_04_cop_elevator", speed=1.22, phase=3.4, brow="happy", mouth="smile"),
            ],
            "props": [
                {"id": "sign_principal_18", "glb": "principal_sign", "pos_bl": [76.5, 17.6, 10.6], "rot_deg": [0, 0, 0], "scale": 1.35},
            ],
        },
        # #19 (13.767 - 14.883s): MAYA + STUDENTS — Real Human Kazotsky Kick (`act_real_12_kazotsky_kick`, 84.7%) under Hero Baobab 1993!
        {
            "id": "s19_c2_baobab_real_kazotsky",
            "start_s": 13.767,
            "end_s": 14.883,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [50.0, 114.2, 1.35],
            "crowdPreset": "off",
            "beat_chop": True,
            "beat_chop_jump_s": 0.16,
            "camera": {
                "mode": "custom",
                "loc_bl": [50.0, 108.8, 1.30],
                "end_loc_bl": [50.0, 110.0, 1.45],
                "target_bl": [50.0, 115.0, 1.75],
                "end_target_bl": [50.0, 115.0, 1.90],
                "lens_mm": 24,
                "fstop": 4.0,
            },
            "actors": [
                _actor("maya_19", "maya", [50.0, 114.2, 0.02], 0.0, "act_real_12_kazotsky_kick", speed=1.20, phase=0.4, brow="happy", mouth="smile"),
                _actor("sv1_19", "sv_pastel_female", [48.1, 114.8, 0.02], -12.0, "act_real_12_kazotsky_kick", speed=1.20, phase=1.2, brow="happy", mouth="smile"),
                _actor("sv2_19", "sv_shirt_male", [51.9, 114.8, 0.02], 12.0, "act_real_12_kazotsky_kick", speed=1.20, phase=2.0, brow="happy", mouth="smile"),
            ],
        },
        # #20 (14.883 - 16.133s): FULL SQUAD — Original ZStM2uxg7 Purple Kid Phrase 2 (`act_real_06_purple_kid`) on Sân M Blue Court!
        {
            "id": "s20_c2_sanm_real_purple_kid_p2",
            "start_s": 14.883,
            "end_s": 16.133,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [25.5, 206.0, 1.15],
            "crowdPreset": "off",
            "beat_chop": True,
            "beat_chop_jump_s": 0.18,
            "camera": {
                "mode": "custom",
                "loc_bl": [24.2, 200.4, 1.35],
                "end_loc_bl": [26.6, 201.4, 1.48],
                "target_bl": [25.5, 206.0, 1.15],
                "end_target_bl": [25.5, 206.0, 1.18],
                "lens_mm": 26,
                "fstop": 4.0,
            },
            "actors": [
                _actor("marcus_20", "marcus", [25.5, 205.6, 0.025], 0.0, "act_real_06_purple_kid", speed=1.22, phase=2.5, brow="smug", mouth="smile"),
                _actor("leo_20", "leo", [23.6, 206.2, 0.025], -10.0, "act_real_06_purple_kid", speed=1.22, phase=3.4, brow="happy", mouth="smile"),
                _actor("chef_20", "chef_sam", [27.4, 206.2, 0.025], 10.0, "act_real_06_purple_kid", speed=1.22, phase=4.3, brow="happy", mouth="smile"),
                _actor("maya_20", "maya", [25.5, 207.8, 0.025], 0.0, "act_real_06_purple_kid", speed=1.22, phase=5.2, brow="happy", mouth="smile"),
            ],
        },
        # #21 (16.133 - 16.917s): GRAND FINALE — GIANT PRINCIPAL + 5 DIFFERENT TRUE MOCAP DANCES ON BLOCK A STAIRS!
        {
            "id": "s21_c2_grand_finale",
            "start_s": 16.133,
            "end_s": 16.917,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 14.0, 10.5],
            "crowdPreset": "off",
            "beat_chop": True,
            "beat_chop_jump_s": 0.16,
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 2.0, 2.4],
                "end_loc_bl": [76.5, 3.0, 3.2],
                "target_bl": [76.5, 16.5, 11.2],
                "end_target_bl": [76.5, 16.5, 12.2],
                "lens_mm": 17,
                "fstop": 4.0,
            },
            "actors": [
                giant_cole("act_real_01_giant_robot", speed=1.25, phase=1.4, brow="happy", mouth="smile"),
                _actor("leo_21", "leo", [76.5, 12.2, 1.58], -38.0, "act_real_07_drill_tiktok", speed=1.25, phase=0.2, brow="happy", mouth="smile"),
                _actor("maya_21", "maya", [74.6, 12.2, 1.58], -8.0, "act_real_05_grandma", speed=1.25, phase=1.2, brow="happy", mouth="smile"),
                _actor("marcus_21", "marcus", [78.4, 12.2, 1.58], 8.0, "act_real_08_uk_drill_body", speed=1.25, phase=0.5, brow="smug", mouth="smile"),
                _actor("guard_21", "guard_bac", [72.8, 12.2, 1.58], -14.0, "act_real_02_mailman", speed=1.25, phase=1.8, brow="happy", mouth="smile"),
                _actor("pe_21", "sv_pe_male", [80.2, 12.2, 1.58], 14.0, "act_real_10_jubi_slide", speed=1.25, phase=0.9, brow="happy", mouth="smile"),
            ],
            "props": [
                {"id": "sign_nodance_21", "glb": "no_dancing_sign", "pos_bl": [71.4, 7.2, 0.03], "rot_deg": [0, 0, 14], "scale": 1.05},
                {"id": "sign_principal_21", "glb": "principal_sign", "pos_bl": [76.5, 17.6, 10.6], "rot_deg": [0, 0, 0], "scale": 1.35},
            ],
        },
        # #22 (16.917 - 17.133s): Hard cut to solid black matching original ending!
        {
            "id": "s22_blackout_outro",
            "start_s": 16.917,
            "end_s": DURATION_S,
            "zone_glb": "campus_full",
            "mood": "filmic_eclipse",
            "focus_bl": [76.5, 16.0, 8.0],
            "crowdPreset": "off",
            "blackout": True,
            "camera": {"mode": "custom", "loc_bl": [76.5, 3.0, 2.0], "target_bl": [76.5, 16.0, 8.0], "lens_mm": 24},
            "actors": [],
        },
    ]

    return {
        "episode_id": "school06_no_dancing",
        "title": "IN THIS SCHOOL, DANCING IS ILLEGAL (HCMUE Noir v4 — 12 True 1:1 Direct Mocap Dances + Smooth Beat Time-Jump)",
        "preset": "cinema_v4_tactile",
        "renderProfile": {
            "enableN8AO": True,
            "enableDOF": True,
            "enableGodRays": True,
            "enableBlockAPracticals": True,
            "enableGroundSheen": True,
            "enableMieClouds": True,
            "enableLightBending": True,
            "enablePBRTextures": True,
            "enableSetDressing": True,
            "pbrNormalStrength": 1.0,
            "shadowMapSize": 2048,
            "aoRadius": 1.45,
            "aoIntensity": 2.75,
            "filmGrain": 0.08,
            "noir_bw": True,
            "noir_contrast": 1.44,
            "caption_mode": "noir_center_pop",
            "crowdPreset": "off",
            "showCityContext": True,
        },
        "fps": FPS,
        "duration_s": DURATION_S,
        "total_frames": TOTAL_FRAMES,
        "width": 1080,
        "height": 1920,
        "audioSrc": "three_studio/ep06_original_soundtrack.wav",
        "beat_times_s": EXACT_BEAT_TIMES_S,
        "channelHandle": "@longme179",
        "showWatermark": True,
        "cues": cues,
        "shots": shots,
    }


def main() -> None:
    EP_DIR.mkdir(parents=True, exist_ok=True)
    (EP_DIR / "audio").mkdir(parents=True, exist_ok=True)
    if not SRC_AUDIO.exists():
        raise FileNotFoundError(f"Missing untouched original soundtrack: {SRC_AUDIO}")
    shutil.copy2(SRC_AUDIO, EP_DIR / "audio" / "original_soundtrack.wav")
    PUB_AUDIO.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SRC_AUDIO, PUB_AUDIO)

    tl = build_timeline()
    out_p = EP_DIR / "timeline.json"
    out_p.write_text(json.dumps(tl, indent=2, ensure_ascii=False), encoding="utf-8")
    active_p = REPO_ROOT / "packages" / "engine" / "src" / "active-three-timeline.json"
    active_p.write_text(json.dumps(tl, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[TIMELINE V4 READY] {out_p} ({len(tl['shots'])} shots, 12 TRUE direct-mocap clips, {tl['total_frames']}f @ {FPS}fps)")


if __name__ == "__main__":
    main()
