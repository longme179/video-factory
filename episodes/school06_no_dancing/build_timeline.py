"""
VF Studio V8.2 — Episode 06: "IN THIS SCHOOL, DANCING IS ILLEGAL" (HCMUE Noir-Plus v8 — SOLO + 60fps!)
Exact 22-shot beat-locked 9:16 (1080x1920 @ 60fps) remake of @dudeplayaofficial (17.133s, 154.3 BPM):
  - 100% UNTOUCHED bit-exact original soundtrack (`-c:a copy`)
  - SOLO DANCERS ONLY on EVERY cut (#05..#20) -> 100% spotlight focus on 1 character per cut;
    FULL SQUAD REUNION exclusively on Grand Finale (#21)!
  - Upgraded Realistic HCMUE Botanical Trees (41 instanced Poly Haven CC0 trees, Royal Palms & Hero Baobab 1993!)
  - Noir-Plus Silver-Halide Cinema Grade (`noir_plus: True`) + Theatrical Overhead Spotlight Pools
    (`noir_spotlight: True`) in Sảnh B indoor dance cuts (#07, #08, #16, #17) inspired by @dudeplayaofficial `7720253799666945300`!
  - Full V1 hype whip-zoom cuts (`whip_zoom_punch`), optical `punch_lens_mm`, controlled `handheld_energy`
    bass-drift, damped impact shake, `impact_flash` & `speedlines` + 10 fast continuous handcrafted
    Roblox R15 dances (`1.95-2.40x`, ZERO time-jump) rendered at native 60fps!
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
FPS = 60
DURATION_S = 17.133
TOTAL_FRAMES = int(round(DURATION_S * FPS))  # 1028 frames @ 60fps!

# Exact 154.3 BPM double-time sync:
# Each `act_r15_*` clip has 8 keyframes spaced 0.500s apart (4.000s total).
# At speed = 2.572x (exact 2 * 154.3 / 120), every 2nd keyframe lands on the exact kick/snare beat (0.3888s)!
BPM = 154.3
BEAT_DROP_S = 4.410
BPM_DOUBLE_SPEED = round(2.0 * (BPM / 120.0), 4)  # 2.5717x -> exact musical lock!


def _beat_phase(shot_start_s: float, phrase_idx: int = 0, speed: float = BPM_DOUBLE_SPEED) -> float:
    """
    Compute exact `phase_offset_s` so the 4.000s (0.500s/keyframe) dance lands RIGHT ON
    the 154.3 BPM kick/snare grid (`BEAT_DROP_S + k * 60/BPM`)!
    `phrase_idx` shifts by whole keyframe steps (0..7 -> 0.0..3.5s) for Phrase 1/2 variety.
    """
    # Note: R15Actor evaluates `evalT = ((shotTimeS + phaseOff) * speed) % 4.0`.
    # We want `(shot_start_s - BEAT_DROP_S)` elapsed music time to match `phase_offset_s`!
    elapsed_since_drop = max(0.0, shot_start_s - BEAT_DROP_S)
    phrase_s = (phrase_idx * 0.500) / max(0.1, speed)
    return round((elapsed_since_drop + phrase_s) % (4.0 / speed), 4)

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
    speed: float = 2.25,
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
        speed: float = 2.00,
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
        # INTRO SETUP (0.000 - 4.417s) — DRAMATIC 0.0s GIANT SILHOUETTE HOOK!
        # =====================================================================
        # #01 (0.000 - 0.733s): Instant 0.0s scroll-stopper — Whip-zoom up Block A & looming Giant Principal!
        {
            "id": "s01_in_this_school",
            "start_s": 0.000,
            "end_s": 0.733,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 20.5, 18.0],
            "crowdPreset": "busy_morning",
            "whip_zoom_punch": 0.32,
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 2.0, 4.2],
                "end_loc_bl": [76.5, 8.8, 6.4],
                "target_bl": [76.5, 21.8, 17.5],
                "end_target_bl": [76.5, 21.8, 24.5],
                "lens_mm": 19,
                "punch_lens_mm": 32,
                "fstop": 4.0,
                "shake_amp": 0.006,
                "handheld_energy": 0.012,
            },
            "actors": [
                giant_cole("act_smug_lean", speed=0.5, look=[76.5, 4.0, 2.0]),
            ],
            "props": [
                {"id": "sign_nodance_01", "glb": "no_dancing_sign", "pos_bl": [72.6, 6.2, 0.03], "rot_deg": [0, 0, 8], "scale": 1.05},
                {"id": "sign_principal_01", "glb": "principal_sign", "pos_bl": [76.5, 17.6, 10.6], "rot_deg": [0, 0, 0], "scale": 1.35},
            ],
        },
        # #02 (0.733 - 1.800s): Crisp Close-Up on 3D 🚫 No Dancing Street Sign ("DANCING IS ILLEGAL")
        {
            "id": "s02_no_dancing_sign",
            "start_s": 0.733,
            "end_s": 1.800,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [72.6, 6.2, 2.08],
            "crowdPreset": "quiet_evening",
            "whip_zoom_punch": 0.16,
            "camera": {
                "mode": "custom",
                "loc_bl": [72.4, 3.65, 1.98],
                "end_loc_bl": [72.55, 4.25, 2.06],
                "target_bl": [72.6, 6.15, 2.08],
                "end_target_bl": [72.6, 6.15, 2.10],
                "lens_mm": 44,
                "punch_lens_mm": 52,
                "fstop": 2.0,
                "handheld_energy": 0.006,
            },
            "actors": [giant_cole("act_smug_lean", speed=0.5)],
            "props": [
                {"id": "sign_nodance_02", "glb": "no_dancing_sign", "pos_bl": [72.6, 6.2, 0.03], "rot_deg": [0, 0, 0], "scale": 1.05},
                {"id": "sign_curb_02", "glb": "dancing_illegal_curb_sign", "pos_bl": [75.8, 6.6, 0.03], "rot_deg": [0, 0, -10], "scale": 1.0},
            ],
        },
        # #03 (1.800 - 3.367s): Dramatic Low-Angle Tilt-Up onto Giant Principal on Block A Rooftop
        {
            "id": "s03_giant_principal_rooftop",
            "start_s": 1.800,
            "end_s": 3.367,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 21.8, 36.5],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.18,
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 2.2, 6.5],
                "end_loc_bl": [76.5, 6.2, 11.5],
                "target_bl": [76.5, 21.8, 35.5],
                "end_target_bl": [76.5, 21.8, 38.8],
                "lens_mm": 22,
                "punch_lens_mm": 36,
                "fstop": 4.0,
                "shake_amp": 0.006,
                "handheld_energy": 0.010,
            },
            "actors": [
                giant_cole("act_lecture_strict", speed=0.85, look=[76.5, 4.0, 6.0], brow="angry", mouth="frown"),
            ],
            "props": [
                {"id": "sign_principal_03", "glb": "principal_sign", "pos_bl": [76.5, 17.6, 10.6], "rot_deg": [0, 0, 0], "scale": 1.35},
            ],
        },
        # #04 (3.367 - 4.417s): Dramatic Zoom onto Block A Grand Portico & "THE PRINCIPAL" Plaque
        {
            "id": "s04_the_principal_office",
            "start_s": 3.367,
            "end_s": 4.417,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 17.6, 8.2],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.20,
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 3.6, 2.6],
                "end_loc_bl": [76.5, 7.2, 3.6],
                "target_bl": [76.5, 17.6, 7.0],
                "end_target_bl": [76.5, 17.6, 7.6],
                "lens_mm": 24,
                "punch_lens_mm": 36,
                "fstop": 3.5,
                "shake_amp": 0.006,
                "handheld_energy": 0.008,
            },
            "actors": [
                _actor("guard_warn", "guard_bac", [76.5, 12.2, 1.58], 0.0, "act_point_accuse", speed=1.0, look_at=[76.5, 6.0, 3.5], brow="angry", mouth="frown"),
            ],
            "props": [
                {"id": "sign_principal_04", "glb": "principal_sign", "pos_bl": [76.5, 17.6, 10.6], "rot_deg": [0, 0, 0], "scale": 1.35},
            ],
        },

        # =====================================================================
        # BEAT DROP CYCLE 1 (4.417 - 10.633s) — 100% SOLO DANCERS + NOIR-PLUS SPOTLIGHT!
        # =====================================================================
        # #05 (4.417 - 5.000s): DROP FLASH + "YES!" + SOLO GIANT MR. COLE BOSS STOMP!
        {
            "id": "s05_drop_yes_solo_giant_boss",
            "start_s": 4.417,
            "end_s": 5.000,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 21.8, 36.5],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.36,
            "bottom_tag": "DANCING IS ILLEGAL",
            "camera": {
                "mode": "custom",
                "loc_bl": [66.0, 4.2, 22.0],
                "end_loc_bl": [69.8, 8.2, 26.5],
                "target_bl": [76.5, 21.8, 36.2],
                "end_target_bl": [76.5, 21.8, 36.6],
                "lens_mm": 24,
                "punch_lens_mm": 30,
                "fstop": 4.0,
                "shake_amp": 0.012,
                "handheld_energy": 0.022,
            },
            "actors": [
                giant_cole("act_r15_01_boss_stomp", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(4.417, 0), brow="smug", mouth="smile"),
            ],
            "vfx": [
                {"id": "drop_flash_05", "kind": "impact_flash", "start_s": 4.417, "duration_s": 0.24, "color": "#FFFFFF"},
                {"id": "drop_speed_05", "kind": "speedlines", "start_s": 4.417, "duration_s": 0.42},
            ],
        },
        # #06 (5.000 - 5.483s): JUMP-CUT LOW ANGLE SOLO GIANT MR. COLE ROBOT POP!
        {
            "id": "s06_solo_giant_robot_pop",
            "start_s": 5.000,
            "end_s": 5.483,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 21.8, 35.5],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.28,
            "bottom_tag": "DANCING IS ILLEGAL",
            "camera": {
                "mode": "custom",
                "loc_bl": [92.5, 3.2, 4.0],
                "end_loc_bl": [88.2, 5.2, 6.4],
                "target_bl": [76.5, 21.8, 35.5],
                "end_target_bl": [76.5, 21.8, 36.5],
                "lens_mm": 22,
                "punch_lens_mm": 27,
                "fstop": 4.0,
                "shake_amp": 0.010,
                "handheld_energy": 0.018,
            },
            "actors": [
                giant_cole("act_r15_09_robot_pop", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(5.000, 0), brow="smug", mouth="smile"),
            ],
            "props": [
                {"id": "sign_curb_06", "glb": "dancing_illegal_curb_sign", "pos_bl": [87.0, 7.6, 0.03], "rot_deg": [0, 0, 22], "scale": 1.1},
            ],
        },
        # #07 (5.483 - 6.183s): SOLO LEO — NOIR-PLUS OVERHEAD SPOTLIGHT POOL IN SẢNH B!
        {
            "id": "s07_sanhb_solo_leo_spotlight",
            "start_s": 5.483,
            "end_s": 6.183,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [77.2, 78.2, 1.15],
            "crowdPreset": "off",
            "noir_spotlight": True,
            "whip_zoom_punch": 0.28,
            "camera": {
                "mode": "custom",
                "loc_bl": [79.0, 73.6, 1.44],
                "end_loc_bl": [78.3, 74.8, 1.38],
                "target_bl": [77.2, 78.2, 1.18],
                "end_target_bl": [77.2, 78.2, 1.16],
                "lens_mm": 28,
                "punch_lens_mm": 34,
                "fstop": 3.2,
                "shake_amp": 0.009,
                "handheld_energy": 0.015,
            },
            "actors": [
                _actor("leo_sb1", "leo", [77.2, 78.2, 0.45], 16.0, "act_r15_04_clinic_groove", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(5.483, 0), brow="happy", mouth="smile"),
            ],
        },
        # #08 (6.183 - 6.733s): SOLO LEO — JUMP-CUT TIGHT PUSH-IN UNDER SẢNH B SPOTLIGHT!
        {
            "id": "s08_sanhb_solo_leo_griddy",
            "start_s": 6.183,
            "end_s": 6.733,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [77.2, 78.2, 1.18],
            "crowdPreset": "off",
            "noir_spotlight": True,
            "whip_zoom_punch": 0.28,
            "camera": {
                "mode": "custom",
                "loc_bl": [78.3, 75.1, 1.28],
                "end_loc_bl": [77.8, 75.9, 1.32],
                "target_bl": [77.2, 78.2, 1.16],
                "end_target_bl": [77.2, 78.2, 1.22],
                "lens_mm": 36,
                "punch_lens_mm": 48,
                "fstop": 2.8,
                "shake_amp": 0.011,
                "handheld_energy": 0.016,
            },
            "actors": [
                _actor("leo_sb2", "leo", [77.2, 78.2, 0.45], 20.0, "act_r15_08_griddy_glide", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(6.183, 0), brow="smug", mouth="smile"),
            ],
        },
        # #09 (6.733 - 7.500s — 0:07!!): SOLO GUARD BÁC DRILL IN COURTYARD + NEW REALISTIC TREES + 10-STORY BLOCK C!
        {
            "id": "s09_courtyard_block_c_solo_drill",
            "start_s": 6.733,
            "end_s": 7.500,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [86.4, 55.0, 1.35],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.32,
            "camera": {
                "mode": "custom",
                "loc_bl": [82.6, 55.1, 0.98],
                "end_loc_bl": [80.8, 55.1, 1.22],
                "target_bl": [86.8, 55.0, 1.95],
                "end_target_bl": [87.2, 55.0, 2.40],
                "lens_mm": 23,
                "punch_lens_mm": 18,
                "fstop": 4.0,
                "shake_amp": 0.011,
                "handheld_energy": 0.018,
            },
            "actors": [
                _actor("guard_07_drill", "guard_bac", [86.4, 55.0, 0.02], -65.0, "act_r15_02_drill_zdrop", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(6.733, 0), brow="smug", mouth="smirk"),
            ],
        },
        # #10 (7.500 - 8.167s): SOLO MAYA — ROOFTOP BOUNCE ON ĐỈNH NÓC TÒA A!
        {
            "id": "s10_rooftop_a_solo_maya",
            "start_s": 7.500,
            "end_s": 8.167,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.2, 24.8, 28.4],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.30,
            "camera": {
                "mode": "custom",
                "loc_bl": [74.4, 20.8, 28.18],
                "end_loc_bl": [75.3, 21.8, 28.40],
                "target_bl": [76.2, 24.8, 28.42],
                "end_target_bl": [76.2, 24.8, 28.46],
                "lens_mm": 24,
                "punch_lens_mm": 30,
                "fstop": 4.0,
                "shake_amp": 0.010,
                "handheld_energy": 0.016,
            },
            "actors": [
                _actor("maya_r1", "maya", [76.2, 24.8, 27.33], -18.0, "act_r15_06_rooftop_bounce", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(7.500, 0), brow="happy", mouth="smile"),
            ],
        },
        # #11 (8.167 - 8.617s): SOLO CHEF SAM — AIRBORNE STAR-JUMP REVERSE ANGLE ĐỈNH NÓC TÒA A!
        {
            "id": "s11_rooftop_a_solo_chef",
            "start_s": 8.167,
            "end_s": 8.617,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.2, 24.8, 28.45],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.28,
            "camera": {
                "mode": "custom",
                "loc_bl": [78.8, 21.4, 28.88],
                "end_loc_bl": [77.8, 22.3, 28.60],
                "target_bl": [76.2, 24.8, 28.42],
                "end_target_bl": [76.2, 24.8, 28.50],
                "lens_mm": 24,
                "punch_lens_mm": 31,
                "fstop": 4.0,
                "shake_amp": 0.010,
                "handheld_energy": 0.018,
            },
            "actors": [
                _actor("chef_r2", "chef_sam", [76.2, 24.8, 27.33], 22.0, "act_r15_10_celebration_hop", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(8.167, 1), brow="happy", mouth="smile"),
            ],
        },
        # #12 (8.617 - 9.867s): SOLO MARCUS — HOODIE DROP ON ĐỈNH THÁP KÍNH TÒA C (1.25s Kinetic Pan!)
        {
            "id": "s12_rooftop_c_solo_marcus",
            "start_s": 8.617,
            "end_s": 9.867,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [130.2, 54.0, 40.5],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.30,
            "camera": {
                "mode": "custom",
                "loc_bl": [128.8, 49.4, 40.15],
                "end_loc_bl": [131.6, 50.8, 40.72],
                "target_bl": [130.2, 54.0, 40.52],
                "end_target_bl": [130.2, 54.0, 40.58],
                "lens_mm": 26,
                "punch_lens_mm": 34,
                "fstop": 4.0,
                "shake_amp": 0.011,
                "handheld_energy": 0.018,
            },
            "actors": [
                _actor("marcus_rc", "marcus", [130.2, 54.0, 39.5], 0.0, "act_r15_07_hoodie_drop", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(8.617, 0), brow="smug", mouth="smile"),
            ],
        },
        # #13 (9.867 - 10.633s): SOLO PE STUDENT — SMOOTH SHUFFLE AT "I ❤️ HCMUE" + NEW ROYAL PALMS!
        {
            "id": "s13_ilovehcmue_solo_pe",
            "start_s": 9.867,
            "end_s": 10.633,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [100.0, 5.4, 1.35],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.32,
            "camera": {
                "mode": "custom",
                "loc_bl": [100.0, 2.25, 0.98],
                "end_loc_bl": [100.0, 2.80, 1.25],
                "target_bl": [100.0, 5.8, 1.48],
                "end_target_bl": [100.0, 5.8, 1.62],
                "lens_mm": 20,
                "punch_lens_mm": 26,
                "fstop": 4.0,
                "shake_amp": 0.012,
                "handheld_energy": 0.018,
            },
            "actors": [
                _actor("pe_m_13", "sv_pe_male", [100.0, 5.4, 0.02], 0.0, "act_r15_03_smooth_shuffle", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(9.867, 0), brow="happy", mouth="smile"),
            ],
        },

        # =====================================================================
        # BEAT DROP CYCLE 2 (10.633 - 16.917s) — SOLO SPOTLIGHT ESCALATION -> GRAND FINALE SQUAD!
        # =====================================================================
        # #14 (10.633 - 11.283s): CYCLE 2 DROP — FLASH + SOLO GIANT MR. COLE EAST-SIDE EPIC!
        {
            "id": "s14_c2_solo_giant_boss_p2",
            "start_s": 10.633,
            "end_s": 11.283,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 21.8, 36.0],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.36,
            "camera": {
                "mode": "custom",
                "loc_bl": [95.5, 5.0, 6.0],
                "end_loc_bl": [89.8, 9.4, 11.2],
                "target_bl": [76.5, 21.8, 35.5],
                "end_target_bl": [76.5, 21.8, 36.5],
                "lens_mm": 24,
                "punch_lens_mm": 30,
                "fstop": 4.0,
                "shake_amp": 0.012,
                "handheld_energy": 0.022,
            },
            "actors": [
                giant_cole("act_r15_01_boss_stomp", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(10.633, 4), brow="smug", mouth="smile"),
            ],
            "vfx": [
                {"id": "c2_flash_14", "kind": "impact_flash", "start_s": 10.633, "duration_s": 0.20, "color": "#FFFFFF"},
            ],
        },
        # #15 (11.283 - 11.750s): JUMP-CUT HERO CLOSE-UP SOLO GIANT MR. COLE + SPEEDLINES!
        {
            "id": "s15_c2_solo_giant_swagger",
            "start_s": 11.283,
            "end_s": 11.750,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 21.8, 38.0],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.32,
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 6.2, 32.8],
                "end_loc_bl": [76.5, 8.4, 34.8],
                "target_bl": [76.5, 21.8, 37.5],
                "end_target_bl": [76.5, 21.8, 38.2],
                "lens_mm": 28,
                "punch_lens_mm": 38,
                "fstop": 4.0,
                "shake_amp": 0.012,
                "handheld_energy": 0.020,
            },
            "actors": [
                giant_cole("act_r15_05_elevator_swagger", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(11.283, 2), brow="smug", mouth="smile"),
            ],
            "vfx": [
                {"id": "c2_speed_15", "kind": "speedlines", "start_s": 11.283, "duration_s": 0.45},
            ],
        },
        # #16 (11.750 - 12.233s): SOLO MAYA — DRILL PHRASE 2 IN NOIR-PLUS SPOTLIGHT SẢNH B!
        {
            "id": "s16_c2_sanhb_solo_maya_spotlight",
            "start_s": 11.750,
            "end_s": 12.233,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.6, 78.2, 1.15],
            "crowdPreset": "off",
            "noir_spotlight": True,
            "whip_zoom_punch": 0.30,
            "camera": {
                "mode": "custom",
                "loc_bl": [78.8, 73.4, 1.42],
                "end_loc_bl": [78.0, 74.6, 1.36],
                "target_bl": [76.6, 78.2, 1.18],
                "end_target_bl": [76.6, 78.2, 1.18],
                "lens_mm": 28,
                "punch_lens_mm": 34,
                "fstop": 3.5,
                "shake_amp": 0.011,
                "handheld_energy": 0.016,
            },
            "actors": [
                _actor("maya_16", "maya", [76.6, 78.2, 0.45], 24.0, "act_r15_02_drill_zdrop", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(11.750, 4), brow="happy", mouth="smile"),
            ],
        },
        # #17 (12.233 - 13.000s): SOLO LEO — TIGHT JUMP-CUT PUSH-IN UNDER SẢNH B SPOTLIGHT!
        {
            "id": "s17_c2_sanhb_solo_leo_spotlight_p2",
            "start_s": 12.233,
            "end_s": 13.000,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.6, 78.2, 1.20],
            "crowdPreset": "off",
            "noir_spotlight": True,
            "whip_zoom_punch": 0.28,
            "camera": {
                "mode": "custom",
                "loc_bl": [77.7, 74.9, 1.25],
                "end_loc_bl": [77.1, 75.8, 1.30],
                "target_bl": [76.6, 78.2, 1.18],
                "end_target_bl": [76.6, 78.2, 1.22],
                "lens_mm": 34,
                "punch_lens_mm": 48,
                "fstop": 3.2,
                "shake_amp": 0.011,
                "handheld_energy": 0.016,
            },
            "actors": [
                _actor("leo_17", "leo", [76.6, 78.2, 0.45], 16.0, "act_r15_04_clinic_groove", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(12.233, 4), brow="happy", mouth="smile"),
            ],
        },
        # #18 (13.000 - 13.767s): SOLO LECTURER MS. LAN — COOL SWAGGER ON BLOCK A RED GRAND STAIRS!
        {
            "id": "s18_c2_stairs_solo_lan",
            "start_s": 13.000,
            "end_s": 13.767,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 16.0, 4.0],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.30,
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 11.4, 2.38],
                "end_loc_bl": [76.5, 9.4, 2.12],
                "target_bl": [76.5, 16.0, 4.05],
                "end_target_bl": [76.5, 16.0, 4.25],
                "lens_mm": 28,
                "punch_lens_mm": 22,
                "fstop": 3.5,
                "shake_amp": 0.011,
                "handheld_energy": 0.016,
            },
            "actors": [
                _actor("lan_18", "lecturer_ms_lan", [76.5, 16.0, 3.06], 0.0, "act_r15_05_elevator_swagger", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(13.000, 0), brow="smug", mouth="smile"),
            ],
            "props": [
                {"id": "sign_principal_18", "glb": "principal_sign", "pos_bl": [76.5, 17.6, 10.6], "rot_deg": [0, 0, 0], "scale": 1.35},
            ],
        },
        # #19 (13.767 - 14.883s): SOLO MAYA — JOYOUS OVERHEAD SWAY UNDER NEW REALISTIC HERO BAOBAB 1993!
        {
            "id": "s19_c2_baobab_solo_maya",
            "start_s": 13.767,
            "end_s": 14.883,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [50.0, 114.2, 1.35],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.30,
            "camera": {
                "mode": "custom",
                "loc_bl": [49.2, 108.6, 1.20],
                "end_loc_bl": [50.8, 110.6, 1.52],
                "target_bl": [50.0, 114.8, 1.85],
                "end_target_bl": [50.0, 115.2, 2.15],
                "lens_mm": 22,
                "punch_lens_mm": 30,
                "fstop": 4.0,
                "shake_amp": 0.011,
                "handheld_energy": 0.016,
            },
            "actors": [
                _actor("maya_19", "maya", [50.0, 114.2, 0.02], 0.0, "act_r15_06_rooftop_bounce", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(13.767, 4), brow="happy", mouth="smile"),
            ],
        },
        # #20 (14.883 - 16.133s): SOLO MARCUS — GRIDDY GLIDE WITH DYNAMIC TRUCKING ARC ON SÂN M!
        {
            "id": "s20_c2_sanm_solo_marcus",
            "start_s": 14.883,
            "end_s": 16.133,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [25.5, 205.6, 1.15],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.30,
            "camera": {
                "mode": "custom",
                "loc_bl": [23.0, 200.6, 1.22],
                "end_loc_bl": [28.0, 202.2, 1.52],
                "target_bl": [25.5, 205.6, 1.15],
                "end_target_bl": [25.5, 205.6, 1.22],
                "lens_mm": 26,
                "punch_lens_mm": 35,
                "fstop": 4.0,
                "shake_amp": 0.011,
                "handheld_energy": 0.018,
            },
            "actors": [
                _actor("marcus_20", "marcus", [25.5, 205.6, 0.025], 0.0, "act_r15_08_griddy_glide", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(14.883, 0), brow="smug", mouth="smile"),
            ],
        },
        # #21 (16.133 - 16.917s): GRAND FINALE — THE ONLY FULL-SQUAD SCENE! GIANT PRINCIPAL + 5 HERO DANCERS!
        {
            "id": "s21_c2_grand_finale_squad",
            "start_s": 16.133,
            "end_s": 16.917,
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [76.5, 14.0, 10.5],
            "crowdPreset": "off",
            "whip_zoom_punch": 0.34,
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 2.0, 2.4],
                "end_loc_bl": [76.5, 3.6, 3.6],
                "target_bl": [76.5, 16.5, 11.2],
                "end_target_bl": [76.5, 16.5, 12.8],
                "lens_mm": 17,
                "punch_lens_mm": 23,
                "fstop": 4.0,
                "shake_amp": 0.012,
                "handheld_energy": 0.022,
            },
            "actors": [
                giant_cole("act_r15_01_boss_stomp", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(16.133, 4), brow="happy", mouth="smile"),
                _actor("leo_21", "leo", [76.5, 12.2, 1.58], -32.0, "act_r15_02_drill_zdrop", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(16.133, 0), brow="happy", mouth="smile"),
                _actor("maya_21", "maya", [74.6, 12.2, 1.58], -8.0, "act_r15_10_celebration_hop", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(16.133, 1), brow="happy", mouth="smile"),
                _actor("marcus_21", "marcus", [78.4, 12.2, 1.58], 8.0, "act_r15_09_robot_pop", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(16.133, 0), brow="smug", mouth="smile"),
                _actor("guard_21", "guard_bac", [72.8, 12.2, 1.58], -14.0, "act_r15_03_smooth_shuffle", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(16.133, 2), brow="happy", mouth="smile"),
                _actor("pe_21", "sv_pe_male", [80.2, 12.2, 1.58], 14.0, "act_r15_08_griddy_glide", speed=BPM_DOUBLE_SPEED, phase=_beat_phase(16.133, 2), brow="happy", mouth="smile"),
            ],
            "props": [
                {"id": "sign_nodance_21", "glb": "no_dancing_sign", "pos_bl": [71.4, 7.2, 0.03], "rot_deg": [0, 0, 14], "scale": 1.05},
                {"id": "sign_principal_21", "glb": "principal_sign", "pos_bl": [76.5, 17.6, 10.6], "rot_deg": [0, 0, 0], "scale": 1.35},
            ],
            "vfx": [
                {"id": "fin_flash_21", "kind": "impact_flash", "start_s": 16.133, "duration_s": 0.14, "color": "#FFFFFF"},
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
            "camera": {"mode": "custom", "loc_bl": [76.5, 3.0, 2.0], "target_bl": [76.5, 16.0, 8.0], "lens_mm": 24},
            "actors": [],
        },
    ]

    return {
        "episode_id": "school06_no_dancing",
        "title": "IN THIS SCHOOL, DANCING IS ILLEGAL (HCMUE Noir-Plus v8 — Solo Dancers, Realistic Trees, Spotlight & 60fps)",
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
            "noir_plus": True,
            "noir_contrast": 1.48,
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
    print(f"[TIMELINE V8 READY] {out_p} ({len(tl['shots'])} shots, SOLO cuts + Noir-Plus Spotlight + 60fps, {tl['total_frames']}f @ {FPS}fps)")


if __name__ == "__main__":
    main()
