"""
VF Studio V7.1 — Episode 06: "IN THIS SCHOOL, DANCING IS ILLEGAL" (HCMUE Noir Remake v2)
Exact 22-shot beat-locked 9:16 (1080x1920 @ 30fps) remake of @dudeplayaofficial (17.133s, 154.3 BPM):
  - 100% UNTOUCHED bit-exact original soundtrack (`original_soundtrack.wav` / `-c:a copy`)
  - 17 UNIQUE dances across all 17 dance cuts (#05..#21) — ZERO repeated dances!
    Includes user's exact TikTok Drill (`act_mocap_drill_dont_dance`), NY Drill Sturdy,
    UK Drill Body, Jabbawockeez, Griddy, Jubi Slide, Russian Kazotsky Kick, Hakari,
    Orange Justice, Woo Walk, + 6 original mocap dances + Disco Point!
  - True TikTok Velocity-Edit Beat-Chops (`beat_chop: True`) synced to all 34 real
    audio beat-hit timestamps: hard keyframe-jump + ease-out velocity curve + micro
    telephoto punch-zoom & alternating Dutch-tilt bounce on EVERY beat hit!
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
    speed: float = 1.65,
    phase: float = 0.0,
    scale: float = 1.0,
    look_at: list[float] | None = None,
    brow: str = "smug",
    mouth: str = "smile",
    end_pos: list[float] | None = None,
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
    if end_pos is not None:
        a["end_pos_bl"] = end_pos
    return a


def build_timeline() -> dict[str, Any]:
    cues = [
        {
            "id": "c01_in_this_school",
            "role": "leo",
            "speaker": "Narrator",
            "style": "noir_center",
            "text": "IN THIS *SCHOOL*",
            "start": 0.00,
            "end": 0.72,
        },
        {
            "id": "c02_dancing_illegal",
            "role": "leo",
            "speaker": "Narrator",
            "style": "noir_center",
            "text": "DANCING IS ILLEGAL",
            "start": 0.74,
            "end": 1.78,
        },
        {
            "id": "c03_catches_you",
            "role": "leo",
            "speaker": "Narrator",
            "style": "noir_center",
            "text": "AND IF HE CATCHES YOU DANCING",
            "start": 1.82,
            "end": 3.34,
        },
        {
            "id": "c04_the_principal",
            "role": "leo",
            "speaker": "Narrator",
            "style": "noir_center",
            "text": "YOU GO TO *THE PRINCIPAL*",
            "start": 3.38,
            "end": 4.40,
        },
        {
            "id": "c05_yes_drop",
            "role": "leo",
            "speaker": "Narrator",
            "style": "stamp",
            "text": "YES!",
            "start": 4.42,
            "end": 4.86,
        },
    ]

    # Giant Mr. Cole on front edge of Đỉnh Nóc Tòa A (Y=21.8, Z=27.35, scale=9.5 -> ~16m tall!)
    def giant_cole(
        action: str,
        speed: float = 1.85,
        phase: float = 0.0,
        look: list[float] | None = None,
        brow: str = "angry",
        mouth: str = "frown",
    ) -> dict[str, Any]:
        return _actor(
            "giant_principal",
            "mr_cole",
            [76.5, 21.8, 27.35],
            0.0,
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
            "whip_zoom_punch": 0.24,
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 2.2, 6.8],
                "end_loc_bl": [76.5, 9.8, 5.2],
                "target_bl": [76.5, 20.5, 9.5],
                "end_target_bl": [76.5, 20.5, 10.2],
                "lens_mm": 24,
                "punch_lens_mm": 38,
                "fstop": 4.0,
                "shake_amp": 0.004,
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
            "whip_zoom_punch": 0.14,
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
            "whip_zoom_punch": 0.16,
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 2.2, 6.5],
                "end_loc_bl": [76.5, 6.2, 11.5],
                "target_bl": [76.5, 21.8, 35.5],
                "end_target_bl": [76.5, 21.8, 38.8],
                "lens_mm": 22,
                "punch_lens_mm": 34,
                "fstop": 4.0,
                "shake_amp": 0.005,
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
            "whip_zoom_punch": 0.18,
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 3.6, 2.6],
                "end_loc_bl": [76.5, 7.2, 3.6],
                "target_bl": [76.5, 17.6, 7.0],
                "end_target_bl": [76.5, 17.6, 7.6],
                "lens_mm": 24,
                "punch_lens_mm": 34,
                "fstop": 3.5,
                "shake_amp": 0.006,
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
        # BEAT DROP CYCLE 1 (4.417 - 10.633s) — 9 UNIQUE DANCES + BEAT-CHOPS!
        # =====================================================================
        # #05 (4.417 - 5.000s): DANCE 1 — User's exact TikTok DRILL (`act_mocap_drill_dont_dance`) + YES!
        {
            "id": "s05_drop_yes_drill_dont_dance",
            "start_s": 4.417,
            "end_s": 5.000,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 21.8, 36.5],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.34,
            "beat_chop": True,
            "beat_chop_step_u": 0.41,
            "beat_cam_punch": 0.18,
            "beat_cam_tilt_deg": 3.2,
            "bottom_tag": "DANCING IS ILLEGAL",
            "camera": {
                "mode": "custom",
                "loc_bl": [66.0, 4.2, 22.0],
                "end_loc_bl": [69.5, 7.6, 26.5],
                "target_bl": [76.5, 21.8, 36.0],
                "end_target_bl": [76.5, 21.8, 36.5],
                "lens_mm": 24,
                "fstop": 4.0,
                "shake_amp": 0.012,
            },
            "actors": [
                giant_cole("act_mocap_drill_dont_dance", speed=2.0, phase=0.25, brow="smug", mouth="smile"),
            ],
            "vfx": [
                {"id": "drop_flash_05", "kind": "impact_flash", "start_s": 4.417, "duration_s": 0.24, "color": "#FFFFFF"},
                {"id": "drop_speed_05", "kind": "speedlines", "start_s": 4.417, "duration_s": 0.42},
            ],
        },
        # #06 (5.000 - 5.483s): DANCE 2 — Giant Power Fist-Pump (`act_mocap_dance_01`) over Block A!
        {
            "id": "s06_giant_fist_pump",
            "start_s": 5.000,
            "end_s": 5.483,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 21.8, 35.5],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.26,
            "beat_chop": True,
            "beat_chop_step_u": 0.37,
            "beat_cam_punch": 0.16,
            "beat_cam_tilt_deg": 2.8,
            "bottom_tag": "DANCING IS ILLEGAL",
            "camera": {
                "mode": "custom",
                "loc_bl": [92.0, 3.2, 4.2],
                "end_loc_bl": [88.5, 5.0, 6.2],
                "target_bl": [76.5, 21.8, 35.5],
                "end_target_bl": [76.5, 21.8, 36.5],
                "lens_mm": 22,
                "fstop": 4.0,
                "shake_amp": 0.010,
            },
            "actors": [
                giant_cole("act_mocap_dance_01", speed=1.9, phase=0.15, brow="smug", mouth="smile"),
            ],
            "props": [
                {"id": "sign_curb_06", "glb": "dancing_illegal_curb_sign", "pos_bl": [87.0, 7.6, 0.03], "rot_deg": [0, 0, 22], "scale": 1.1},
            ],
        },
        # #07 (5.483 - 6.183s): DANCE 3 — NY DRILL GETTING STURDY (`act_mocap_drill_sturdy_ny`) in Sảnh B!
        {
            "id": "s07_sanhb_leo_sturdy_ny",
            "start_s": 5.483,
            "end_s": 6.183,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [77.2, 78.2, 1.15],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.28,
            "beat_chop": True,
            "beat_chop_step_u": 0.39,
            "beat_cam_punch": 0.16,
            "beat_cam_tilt_deg": 2.8,
            "camera": {
                "mode": "custom",
                "loc_bl": [79.5, 73.6, 1.48],
                "end_loc_bl": [78.8, 74.6, 1.42],
                "target_bl": [76.8, 78.8, 1.20],
                "end_target_bl": [77.0, 78.4, 1.18],
                "lens_mm": 28,
                "fstop": 3.2,
                "shake_amp": 0.009,
            },
            "actors": [
                _actor("leo_sb1", "leo", [77.2, 78.2, 0.45], 16.0, "act_mocap_drill_sturdy_ny", speed=1.95, phase=0.1, brow="happy", mouth="smile"),
                _actor("bg_sb1", "sv_club_polo", [73.4, 79.4, 0.45], -18.0, "act_mocap_drill_sturdy_ny", speed=1.95, phase=0.45, brow="happy", mouth="smile"),
            ],
        },
        # #08 (6.183 - 6.733s): DANCE 4 — ICONIC GRIDDY (`act_mocap_viral_griddy`) Push-In Sảnh B!
        {
            "id": "s08_sanhb_leo_griddy",
            "start_s": 6.183,
            "end_s": 6.733,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [77.2, 78.2, 1.18],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.26,
            "beat_chop": True,
            "beat_chop_step_u": 0.38,
            "beat_cam_punch": 0.17,
            "beat_cam_tilt_deg": 3.0,
            "camera": {
                "mode": "custom",
                "loc_bl": [78.4, 75.2, 1.28],
                "end_loc_bl": [77.9, 76.0, 1.32],
                "target_bl": [77.2, 78.2, 1.16],
                "end_target_bl": [77.2, 78.2, 1.22],
                "lens_mm": 34,
                "punch_lens_mm": 44,
                "fstop": 2.8,
                "shake_amp": 0.010,
            },
            "actors": [
                _actor("leo_sb2", "leo", [77.2, 78.2, 0.45], 16.0, "act_mocap_viral_griddy", speed=1.95, phase=0.15, brow="smug", mouth="smile"),
                _actor("bg_sb2", "sv_club_polo", [73.4, 79.4, 0.45], -18.0, "act_mocap_viral_griddy", speed=1.95, phase=0.55, brow="happy", mouth="smile"),
            ],
        },
        # #09 (6.733 - 7.500s): DANCE 5 — RUSSIAN KAZOTSKY SQUAT KICK (`act_mocap_viral_kazotsky`) on Block A Red Stairs!
        {
            "id": "s09_stairs_guard_kazotsky",
            "start_s": 6.733,
            "end_s": 7.500,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 16.0, 4.0],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.28,
            "beat_chop": True,
            "beat_chop_step_u": 0.43,
            "beat_cam_punch": 0.17,
            "beat_cam_tilt_deg": 3.0,
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 11.4, 2.45],
                "end_loc_bl": [76.5, 10.2, 2.25],
                "target_bl": [76.5, 16.0, 3.95],
                "end_target_bl": [76.5, 16.0, 4.05],
                "lens_mm": 26,
                "fstop": 3.5,
                "shake_amp": 0.011,
            },
            "actors": [
                _actor("guard_d3", "guard_bac", [76.5, 16.0, 3.06], 0.0, "act_mocap_viral_kazotsky", speed=2.05, phase=0.2, brow="smug", mouth="smirk"),
            ],
            "props": [
                {"id": "sign_principal_09", "glb": "principal_sign", "pos_bl": [76.5, 17.6, 10.6], "rot_deg": [0, 0, 0], "scale": 1.35},
            ],
        },
        # #10 (7.500 - 8.167s): DANCE 6 — VIRAL ROBLOX HAKARI (`act_mocap_viral_hakari`) on Đỉnh Nóc Tòa A!
        {
            "id": "s10_rooftop_a_hakari",
            "start_s": 7.500,
            "end_s": 8.167,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.2, 24.8, 28.4],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.28,
            "beat_chop": True,
            "beat_chop_step_u": 0.37,
            "beat_cam_punch": 0.16,
            "beat_cam_tilt_deg": 2.8,
            "camera": {
                "mode": "custom",
                "loc_bl": [74.0, 20.6, 28.25],
                "end_loc_bl": [74.8, 21.4, 28.40],
                "target_bl": [76.2, 24.8, 28.45],
                "end_target_bl": [76.2, 24.8, 28.45],
                "lens_mm": 22,
                "fstop": 4.0,
                "shake_amp": 0.009,
            },
            "actors": [
                _actor("maya_r1", "maya", [75.0, 24.8, 27.33], -18.0, "act_mocap_viral_hakari", speed=1.95, phase=0.1, brow="happy", mouth="smile"),
                _actor("chef_r1", "chef_sam", [77.2, 24.4, 27.33], -26.0, "act_mocap_viral_hakari", speed=1.95, phase=0.45, brow="happy", mouth="smile"),
            ],
        },
        # #11 (8.167 - 8.617s): DANCE 7 — ICONIC ORANGE JUSTICE (`act_mocap_viral_orange_justice`) Reverse Rooftop A!
        {
            "id": "s11_rooftop_a_orange_justice",
            "start_s": 8.167,
            "end_s": 8.617,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.2, 24.8, 28.4],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.28,
            "beat_chop": True,
            "beat_chop_step_u": 0.42,
            "beat_cam_punch": 0.17,
            "beat_cam_tilt_deg": 3.0,
            "camera": {
                "mode": "custom",
                "loc_bl": [78.6, 20.8, 28.75],
                "end_loc_bl": [77.9, 21.5, 28.60],
                "target_bl": [76.0, 24.6, 28.4],
                "end_target_bl": [76.0, 24.6, 28.4],
                "lens_mm": 22,
                "fstop": 4.0,
                "shake_amp": 0.010,
            },
            "actors": [
                _actor("maya_r2", "maya", [75.0, 24.8, 27.33], 22.0, "act_mocap_viral_orange_justice", speed=2.0, phase=0.2, brow="happy", mouth="smile"),
                _actor("chef_r2", "chef_sam", [77.2, 24.4, 27.33], 14.0, "act_mocap_viral_orange_justice", speed=2.0, phase=0.55, brow="happy", mouth="smile"),
            ],
        },
        # #12 (8.617 - 9.867s): DANCE 8 — UK DRILL BODY (`act_mocap_drill_uk_body`, 100% vis=0.95) on Đỉnh Tháp Kính Tòa C!
        {
            "id": "s12_rooftop_c_uk_drill_body",
            "start_s": 8.617,
            "end_s": 9.867,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [130.2, 54.0, 40.5],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.28,
            "beat_chop": True,
            "beat_chop_step_u": 0.37,
            "beat_cam_punch": 0.16,
            "beat_cam_tilt_deg": 2.8,
            "camera": {
                "mode": "custom",
                "loc_bl": [130.2, 49.0, 40.25],
                "end_loc_bl": [130.2, 50.4, 40.65],
                "target_bl": [130.2, 54.0, 40.55],
                "end_target_bl": [130.2, 54.0, 40.55],
                "lens_mm": 26,
                "fstop": 4.0,
                "shake_amp": 0.010,
            },
            "actors": [
                _actor("marcus_rc", "marcus", [129.1, 54.0, 39.5], -8.0, "act_mocap_drill_uk_body", speed=1.95, phase=0.1, brow="smug", mouth="smile"),
                _actor("leo_rc", "leo", [131.3, 54.0, 39.5], 8.0, "act_mocap_drill_uk_body", speed=1.95, phase=0.45, brow="happy", mouth="smile"),
            ],
        },
        # #13 (9.867 - 10.633s): DANCE 9 — SLICKBACK / JUBI SLIDE (`act_mocap_viral_jubi_slide`, 100%) at "I ❤️ HCMUE"!
        {
            "id": "s13_ilovehcmue_jubi_slide",
            "start_s": 9.867,
            "end_s": 10.633,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [100.0, 5.4, 1.4],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.30,
            "beat_chop": True,
            "beat_chop_step_u": 0.41,
            "beat_cam_punch": 0.17,
            "beat_cam_tilt_deg": 3.0,
            "camera": {
                "mode": "custom",
                "loc_bl": [100.0, 2.25, 1.05],
                "end_loc_bl": [100.0, 2.55, 1.20],
                "target_bl": [100.0, 6.2, 1.65],
                "end_target_bl": [100.0, 6.2, 1.75],
                "lens_mm": 18,
                "fstop": 4.0,
                "shake_amp": 0.012,
            },
            "actors": [
                _actor("pe_m_13", "sv_pe_male", [98.7, 5.4, 0.02], -8.0, "act_mocap_viral_jubi_slide", speed=2.0, phase=0.05, brow="happy", mouth="smile"),
                _actor("pe_f_13", "sv_pe_female", [100.0, 5.5, 0.02], 0.0, "act_mocap_viral_jubi_slide", speed=2.0, phase=0.30, brow="happy", mouth="smile"),
                _actor("thth_13", "thth_student", [101.3, 5.4, 0.02], 8.0, "act_mocap_viral_jubi_slide", speed=2.0, phase=0.55, brow="happy", mouth="smile"),
            ],
        },

        # =====================================================================
        # BEAT DROP CYCLE 2 (10.633 - 16.917s) — 8 MORE UNIQUE DANCES + BEAT-CHOPS!
        # =====================================================================
        # #14 (10.633 - 11.283s): DANCE 10 — JABBAWOCKEEZ DRILL (`act_mocap_drill_jabbawockeez`) Giant Mr. Cole!
        {
            "id": "s14_c2_giant_jabbawockeez",
            "start_s": 10.633,
            "end_s": 11.283,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 21.8, 36.0],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.34,
            "beat_chop": True,
            "beat_chop_step_u": 0.39,
            "beat_cam_punch": 0.18,
            "beat_cam_tilt_deg": 3.2,
            "camera": {
                "mode": "custom",
                "loc_bl": [95.0, 5.2, 6.2],
                "end_loc_bl": [90.5, 8.8, 10.5],
                "target_bl": [76.5, 21.8, 35.5],
                "end_target_bl": [76.5, 21.8, 36.5],
                "lens_mm": 24,
                "fstop": 4.0,
                "shake_amp": 0.012,
            },
            "actors": [
                giant_cole("act_mocap_drill_jabbawockeez", speed=1.95, phase=0.2, brow="smug", mouth="smile"),
            ],
            "vfx": [
                {"id": "c2_flash_14", "kind": "impact_flash", "start_s": 10.633, "duration_s": 0.18, "color": "#FFFFFF"},
            ],
        },
        # #15 (11.283 - 11.750s): DANCE 11 — HEAVY CHEST-POP & SHOULDER DROP (`act_mocap_dance_03`) Hero Close-Up!
        {
            "id": "s15_c2_giant_chest_pop",
            "start_s": 11.283,
            "end_s": 11.750,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 21.8, 38.0],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.28,
            "beat_chop": True,
            "beat_chop_step_u": 0.44,
            "beat_cam_punch": 0.18,
            "beat_cam_tilt_deg": 3.2,
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 6.2, 33.0],
                "end_loc_bl": [76.5, 7.8, 34.5],
                "target_bl": [76.5, 21.8, 37.5],
                "end_target_bl": [76.5, 21.8, 38.0],
                "lens_mm": 28,
                "fstop": 4.0,
                "shake_amp": 0.012,
            },
            "actors": [
                giant_cole("act_mocap_dance_03", speed=2.0, phase=0.1, brow="smug", mouth="smile"),
            ],
            "vfx": [
                {"id": "c2_speed_15", "kind": "speedlines", "start_s": 11.283, "duration_s": 0.45},
            ],
        },
        # #16 (11.750 - 12.233s): DANCE 12 — NY DRILL WOO WALK (`act_mocap_drill_woo_walk`) Trio in Sảnh B!
        {
            "id": "s16_c2_sanhb_woo_walk",
            "start_s": 11.750,
            "end_s": 12.233,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.2, 78.4, 1.15],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.28,
            "beat_chop": True,
            "beat_chop_step_u": 0.38,
            "beat_cam_punch": 0.16,
            "beat_cam_tilt_deg": 2.8,
            "camera": {
                "mode": "custom",
                "loc_bl": [79.8, 72.8, 1.45],
                "end_loc_bl": [79.0, 73.8, 1.40],
                "target_bl": [76.0, 78.8, 1.20],
                "end_target_bl": [76.2, 78.6, 1.20],
                "lens_mm": 24,
                "fstop": 3.5,
                "shake_amp": 0.010,
            },
            "actors": [
                _actor("leo_16", "leo", [76.6, 78.2, 0.45], 18.0, "act_mocap_drill_woo_walk", speed=1.95, phase=0.1, brow="smug", mouth="smile"),
                _actor("maya_16", "maya", [74.6, 78.8, 0.45], 8.0, "act_mocap_drill_woo_walk", speed=1.95, phase=0.35, brow="happy", mouth="smile"),
                _actor("marcus_16", "marcus", [78.4, 79.0, 0.45], 26.0, "act_mocap_drill_woo_walk", speed=1.95, phase=0.60, brow="smug", mouth="smile"),
            ],
        },
        # #17 (12.233 - 13.000s): DANCE 13 — CROSS-STEP SHUFFLE (`act_mocap_dance_02`) Tight Push-In Sảnh B!
        {
            "id": "s17_c2_sanhb_shuffle",
            "start_s": 12.233,
            "end_s": 13.000,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.6, 78.2, 1.20],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.24,
            "beat_chop": True,
            "beat_chop_step_u": 0.41,
            "beat_cam_punch": 0.16,
            "beat_cam_tilt_deg": 2.8,
            "camera": {
                "mode": "custom",
                "loc_bl": [77.8, 74.8, 1.25],
                "end_loc_bl": [77.1, 75.8, 1.30],
                "target_bl": [76.5, 78.4, 1.18],
                "end_target_bl": [76.5, 78.4, 1.22],
                "lens_mm": 32,
                "punch_lens_mm": 44,
                "fstop": 3.2,
                "shake_amp": 0.010,
            },
            "actors": [
                _actor("leo_17", "leo", [76.6, 78.2, 0.45], 18.0, "act_mocap_dance_02", speed=1.95, phase=0.2, brow="happy", mouth="smile"),
                _actor("maya_17", "maya", [74.6, 78.8, 0.45], 8.0, "act_mocap_dance_02", speed=1.95, phase=0.5, brow="happy", mouth="smile"),
                _actor("marcus_17", "marcus", [78.4, 79.0, 0.45], 26.0, "act_mocap_dance_02", speed=1.95, phase=0.8, brow="smug", mouth="smile"),
            ],
        },
        # #18 (13.000 - 13.767s): DANCE 14 — SATURDAY DISCO POINT (`act_dance_disco_point`) Staff on Block A Stairs!
        {
            "id": "s18_c2_stairs_disco_point",
            "start_s": 13.000,
            "end_s": 13.767,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 16.0, 4.0],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.28,
            "beat_chop": True,
            "beat_chop_step_u": 0.37,
            "beat_cam_punch": 0.17,
            "beat_cam_tilt_deg": 3.0,
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 10.6, 2.30],
                "end_loc_bl": [76.5, 9.4, 2.15],
                "target_bl": [76.5, 16.0, 4.10],
                "end_target_bl": [76.5, 16.0, 4.20],
                "lens_mm": 24,
                "fstop": 3.5,
                "shake_amp": 0.011,
            },
            "actors": [
                _actor("guard_18", "guard_bac", [76.5, 16.0, 3.06], 0.0, "act_dance_disco_point", speed=1.95, phase=0.1, brow="smug", mouth="smirk"),
                _actor("lan_18", "lecturer_ms_lan", [74.4, 16.0, 3.06], -10.0, "act_dance_disco_point", speed=1.95, phase=0.35, brow="happy", mouth="smile"),
                _actor("co_18", "canteen_co", [78.6, 16.0, 3.06], 10.0, "act_dance_disco_point", speed=1.95, phase=0.60, brow="happy", mouth="smile"),
            ],
            "props": [
                {"id": "sign_principal_18", "glb": "principal_sign", "pos_bl": [76.5, 17.6, 10.6], "rot_deg": [0, 0, 0], "scale": 1.35},
            ],
        },
        # #19 (13.767 - 14.883s): DANCE 15 — HIGH SIDE-KICK BOUNCE (`act_mocap_dance_04`) under Hero Baobab 1993!
        {
            "id": "s19_c2_baobab_side_kick",
            "start_s": 13.767,
            "end_s": 14.883,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [50.0, 114.2, 1.35],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.28,
            "beat_chop": True,
            "beat_chop_step_u": 0.39,
            "beat_cam_punch": 0.16,
            "beat_cam_tilt_deg": 2.8,
            "camera": {
                "mode": "custom",
                "loc_bl": [50.0, 108.8, 1.30],
                "end_loc_bl": [50.0, 110.2, 1.48],
                "target_bl": [50.0, 115.0, 1.75],
                "end_target_bl": [50.0, 115.0, 1.95],
                "lens_mm": 24,
                "fstop": 4.0,
                "shake_amp": 0.010,
            },
            "actors": [
                _actor("maya_19", "maya", [50.0, 114.2, 0.02], 0.0, "act_mocap_dance_04", speed=1.95, phase=0.1, brow="happy", mouth="smile"),
                _actor("sv1_19", "sv_pastel_female", [48.1, 114.8, 0.02], -12.0, "act_mocap_dance_04", speed=1.95, phase=0.40, brow="happy", mouth="smile"),
                _actor("sv2_19", "sv_shirt_male", [51.9, 114.8, 0.02], 12.0, "act_mocap_dance_04", speed=1.95, phase=0.70, brow="happy", mouth="smile"),
            ],
        },
        # #20 (14.883 - 16.133s): DANCE 16 — RUNNING-MAN DOUBLE-CLAP (`act_mocap_dance_05`) Squad on Sân M Blue Court!
        {
            "id": "s20_c2_sanm_running_man",
            "start_s": 14.883,
            "end_s": 16.133,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [25.5, 206.0, 1.15],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.28,
            "beat_chop": True,
            "beat_chop_step_u": 0.37,
            "beat_cam_punch": 0.16,
            "beat_cam_tilt_deg": 2.8,
            "camera": {
                "mode": "custom",
                "loc_bl": [24.2, 200.4, 1.35],
                "end_loc_bl": [26.8, 201.6, 1.50],
                "target_bl": [25.5, 206.0, 1.15],
                "end_target_bl": [25.5, 206.0, 1.18],
                "lens_mm": 26,
                "fstop": 4.0,
                "shake_amp": 0.010,
            },
            "actors": [
                _actor("marcus_20", "marcus", [25.5, 205.6, 0.025], 0.0, "act_mocap_dance_05", speed=1.95, phase=0.1, brow="smug", mouth="smile"),
                _actor("leo_20", "leo", [23.6, 206.2, 0.025], -10.0, "act_mocap_dance_05", speed=1.95, phase=0.35, brow="happy", mouth="smile"),
                _actor("chef_20", "chef_sam", [27.4, 206.2, 0.025], 10.0, "act_mocap_dance_05", speed=1.95, phase=0.60, brow="happy", mouth="smile"),
                _actor("maya_20", "maya", [25.5, 207.8, 0.025], 0.0, "act_mocap_dance_05", speed=1.95, phase=0.85, brow="happy", mouth="smile"),
            ],
        },
        # #21 (16.133 - 16.917s): DANCE 17 — GRAND FINALE EXPLOSIVE JUMP-SLAM (`act_mocap_dance_06`) + Giant Drill Boss!
        {
            "id": "s21_c2_grand_finale_jump_slam",
            "start_s": 16.133,
            "end_s": 16.917,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 14.0, 10.5],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.32,
            "beat_chop": True,
            "beat_chop_step_u": 0.43,
            "beat_cam_punch": 0.20,
            "beat_cam_tilt_deg": 3.5,
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 2.0, 2.4],
                "end_loc_bl": [76.5, 3.2, 3.4],
                "target_bl": [76.5, 16.5, 11.2],
                "end_target_bl": [76.5, 16.5, 12.6],
                "lens_mm": 17,
                "fstop": 4.0,
                "shake_amp": 0.012,
            },
            "actors": [
                giant_cole("act_mocap_dance_06", speed=2.05, phase=0.25, brow="happy", mouth="smile"),
                _actor("leo_21", "leo", [76.5, 12.2, 1.58], 0.0, "act_mocap_drill_dont_dance", speed=2.05, phase=0.1, brow="happy", mouth="smile"),
                _actor("maya_21", "maya", [74.6, 12.2, 1.58], -8.0, "act_mocap_viral_hakari", speed=2.05, phase=0.25, brow="happy", mouth="smile"),
                _actor("marcus_21", "marcus", [78.4, 12.2, 1.58], 8.0, "act_mocap_drill_sturdy_ny", speed=2.05, phase=0.40, brow="smug", mouth="smile"),
                _actor("guard_21", "guard_bac", [72.8, 12.2, 1.58], -14.0, "act_mocap_viral_kazotsky", speed=2.05, phase=0.55, brow="happy", mouth="smile"),
                _actor("pe_21", "sv_pe_male", [80.2, 12.2, 1.58], 14.0, "act_mocap_viral_orange_justice", speed=2.05, phase=0.70, brow="happy", mouth="smile"),
            ],
            "props": [
                {"id": "sign_nodance_21", "glb": "no_dancing_sign", "pos_bl": [71.4, 7.2, 0.03], "rot_deg": [0, 0, 14], "scale": 1.05},
                {"id": "sign_principal_21", "glb": "principal_sign", "pos_bl": [76.5, 17.6, 10.6], "rot_deg": [0, 0, 0], "scale": 1.35},
            ],
            "vfx": [
                {"id": "fin_speed_21", "kind": "speedlines", "start_s": 16.133, "duration_s": 0.78},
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
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 3.0, 2.0],
                "target_bl": [76.5, 16.0, 8.0],
                "lens_mm": 24,
            },
            "actors": [],
        },
    ]

    return {
        "episode_id": "school06_no_dancing",
        "title": "IN THIS SCHOOL, DANCING IS ILLEGAL (HCMUE Noir Remake v2 — 17 Dances + Beat-Chops)",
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
    print(f"[TIMELINE V2 READY] {out_p} ({len(tl['shots'])} shots, {len(tl['beat_times_s'])} beat-chops, {tl['total_frames']}f @ {FPS}fps)")


if __name__ == "__main__":
    main()
