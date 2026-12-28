#!/usr/bin/env python3
"""
VF Studio V3.5 — Episode 05 ("Ở Ngôi Trường Này — 400 Cây Bút Bi Xanh")
62-Shot Ultra-Dynamic Camera Choreography adapted from @rotoichoi's 121-shot viral DNA
onto 100% real HCMUE-in-3D landmarks (Block A Grand Stairs, Sân M, Baobab Tree, Lecture Hall).

Signature Visual Craft:
  - 100% live moving cameras on EVERY shot (whip push-ins, 0.45s smash-cut stacks, orbital arcs,
    62mm OTS dialogue shot-reverse-shots, punch-zooms, soaring aerial establishing & finale!)
  - True 3D Dual-Palette Emotional Contrast (Warm Vivid Memories vs Cold Monochrome `world_desaturate: true`)
  - Full Lighting V3.5 (`aura_cinema_v35` preset: N8AO, 4K Adaptive Shadows, God-Rays, Block A Practicals, Mie Sky)
  - Reworked 2-Bone Arm IK Farewell `act_dap_up` + Warm Golden Light-Bending Shockwave synced to millisecond!
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[5]
EP_DIR = REPO_ROOT / "episodes" / "ep05_400_blue_pens"
BUILD_DIR = EP_DIR / "build"
MANIFEST_PATH = BUILD_DIR / "audio_manifest.json"
OUT_TIMELINE = BUILD_DIR / "three_timeline.json"
PUB_AUDIO_DIR = REPO_ROOT / "packages" / "engine" / "public" / "three_studio"

# Verified HCMUE-in-3D Landmark Coordinates (raycasted on hcmue_campus_3d.blend)
BA_X, BA_Y, BA_Z = 76.5, 5.6, 0.03      # HCMUE Block A Grand Courtyard & Red-Carpet Stairs (cameras Y >= 1.25m!)
IH_X, IH_Y, IH_Z = 100.0, 4.9, 0.03     # Iconic "I ❤️ HCMUE" Monument Front Yard (1.6m clear in front of parked sedan at Y=6.53!)
LB_X, LB_Y, LB_Z = 82.5, 80.8, 0.45     # Iconic Block B Ground-Floor Self-Study Zone (StudyTable_13 + Pepsi + Burgundy Elevators!)
SM_X, SM_Y, SM_Z = 25.5, 220.0, 0.025   # Sân M Outdoor Basketball Court
BB_X, BB_Y, BB_Z = 47.0, 118.0, 0.0     # Baobab Tree Courtyard near Library G

BLOCK_A_LIGHTS = [
    {"start_bl": [71.2, 6.8, 3.65], "end_bl": [81.8, 6.8, 3.65], "count": 11, "sag": 0.42, "colors": ["#ffd078", "#ffae52", "#fff0c4"]},
    {"start_bl": [72.0, 4.6, 3.45], "end_bl": [81.0, 4.6, 3.45], "count": 9, "sag": 0.35, "colors": ["#ffbe66", "#ffe49e", "#ff9e48"]},
]
BLOCK_B_LIGHTS = [
    {"start_bl": [76.5, 80.8, 3.72], "end_bl": [87.5, 80.8, 3.72], "count": 9, "sag": 0.22, "colors": ["#ffe0a0", "#ffbe66", "#fff4d6"]},
    {"start_bl": [76.5, 76.2, 3.72], "end_bl": [87.5, 76.2, 3.72], "count": 9, "sag": 0.22, "colors": ["#ffd078", "#fff0c4", "#ffae52"]},
]


def _pen_held(hand: str = "R") -> dict[str, Any]:
    return {"glb": "blue_pen_single", "hand": hand, "offset": [0.0, 0.05, 0.02], "rot_deg": [28, 12, -18], "scale": 1.0}


def _jacket_held() -> dict[str, Any]:
    return {"glb": "varsity_jacket_folded", "hand": "R", "offset": [-0.08, 0.14, -0.02], "rot_deg": [14, -8, 12], "scale": 0.88}


def _split_window(t0: float, t1: float, weights: list[float]) -> list[tuple[float, float]]:
    tot = sum(weights)
    dur = max(0.2, t1 - t0)
    out = []
    cur = t0
    for i, w in enumerate(weights):
        nxt = t1 if i == len(weights) - 1 else cur + dur * (w / tot)
        out.append((round(cur, 3), round(nxt, 3)))
        cur = nxt
    return out


def build_ep05_timeline() -> dict[str, Any]:
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Run audio_ep05.py first! Missing: {MANIFEST_PATH}")

    audio = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    cues: list[dict[str, Any]] = audio["cues"]
    cmap = {c["id"]: c for c in cues}
    anchors = audio["anchors"]
    total_s = float(audio["duration_s"])
    fps = int(audio.get("fps", 30))

    # Hardlink/copy master audio into Remotion public/
    PUB_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    dst_aud = PUB_AUDIO_DIR / "ep05_mix_master.wav"
    if dst_aud.exists() or dst_aud.is_symlink():
        dst_aud.unlink()
    try:
        os.link(Path(audio["mix_master"]), dst_aud)
    except OSError:
        shutil.copy2(Path(audio["mix_master"]), dst_aud)

    def c_start(cid: str) -> float:
        return round(float(cmap[cid]["start"]), 3)

    def c_end(cid: str) -> float:
        return round(float(cmap[cid]["end"]), 3)

    shots: list[dict[str, Any]] = []

    def add_shot(s: dict[str, Any]) -> None:
        if s["end_s"] - s["start_s"] >= 0.12:
            shots.append(s)

    # =========================================================================
    # ACT 1: WORLD RULE — SOARING AERIAL DIVE + HERO ORBIT + PEN SPARKLE!
    # =========================================================================
    t_act2 = c_start("c04_ex1a") - 0.06
    t_r2 = round(c_start("c02_rule2") - 0.05, 3)
    t_r3 = round(c_start("c03_rule3") - 0.05, 3)

    # S01a-b: Fast Aerial Dive into HCMUE Block A -> Low Hero Whip-Orbit!
    s01_wins = _split_window(0.0, t_r2, [1.25, 1.0])
    add_shot({
        "id": "S01a_Aerial_HCMUE_Dive",
        "start_s": s01_wins[0][0],
        "end_s": s01_wins[0][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "top_badge": "400 BÚT BI XANH • HCMUE",
        "focus_bl": [BA_X, BA_Y, 1.5],
        "camera": {
            "mode": "aerial_dive",
            "loc_bl": [62.0, -9.5, 13.5],
            "end_loc_bl": [73.5, 1.85, 3.6],
            "target_bl": [BA_X, BA_Y + 2.2, 2.2],
            "end_target_bl": [BA_X, BA_Y, 1.45],
            "lens_mm": 24,
            "fstop": 3.2,
        },
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X, BA_Y, BA_Z], "rot_z_deg": 0, "action": "act_idle_breathe", "party_hat": "knit_beanie", "look_at_bl": [74.5, 1.5, 1.8], "face": {"brow": "neutral", "lid": "open", "mouth": "closed", "speaking_role": "leo"}},
        ],
    })
    add_shot({
        "id": "S01b_IHeartHCMUE_Hero_WhipOrbit",
        "start_s": s01_wins[1][0],
        "end_s": s01_wins[1][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "top_badge": "400 BÚT BI XANH • HCMUE",
        "focus_bl": [IH_X, IH_Y + 0.4, 1.50],
        "camera": {
            "mode": "custom",
            "loc_bl": [IH_X - 2.3, 1.65, 1.72],
            "end_loc_bl": [IH_X + 1.0, 1.95, 1.82],
            "target_bl": [IH_X, IH_Y + 1.8, 1.52],
            "end_target_bl": [IH_X, IH_Y + 1.6, 1.58],
            "lens_mm": 28,
            "fstop": 2.6,
        },
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [IH_X - 0.55, IH_Y, IH_Z], "rot_z_deg": 0, "action": "act_talk_animated", "party_hat": "knit_beanie", "look_at_bl": [IH_X, 1.8, 1.75], "face": {"brow": "neutral", "lid": "open", "mouth": "closed", "speaking_role": "leo"}},
        ],
    })

    # S02: Tight Push-In Close-Up — Leo closes eyes to pick a day
    add_shot({
        "id": "S02_CloseEyes_CU",
        "start_s": t_r2,
        "end_s": t_r3,
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "focus_bl": [BA_X, BA_Y, 1.48],
        "camera": {
            "mode": "custom",
            "loc_bl": [BA_X - 0.45, 2.55, 1.54],
            "end_loc_bl": [BA_X + 0.15, 3.25, 1.50],
            "target_bl": [BA_X, BA_Y, 1.48],
            "end_target_bl": [BA_X, BA_Y, 1.50],
            "lens_mm": 48,
            "punch_lens_mm": 60,
            "fstop": 2.0,
        },
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X, BA_Y, BA_Z], "rot_z_deg": 0, "action": "act_idle_breathe", "party_hat": "knit_beanie", "look_at_bl": [BA_X, 2.5, 1.5], "face": {"brow": "sad", "lid": "closed_blink", "mouth": "closed", "speaking_role": "leo"}},
        ],
    })

    # S03a-b: Eyes Snap Open -> Whip-Cut to Glowing Blue Pen Sparkle Insert!
    s03_wins = _split_window(t_r3, t_act2, [1.0, 1.15])
    add_shot({
        "id": "S03a_OpenEyes_Snap",
        "start_s": s03_wins[0][0],
        "end_s": s03_wins[0][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "focus_bl": [BA_X, BA_Y, 1.48],
        "camera": {
            "mode": "custom",
            "loc_bl": [BA_X + 0.65, 2.75, 1.44],
            "end_loc_bl": [BA_X - 0.25, 3.15, 1.50],
            "target_bl": [BA_X, BA_Y, 1.46],
            "end_target_bl": [BA_X, BA_Y, 1.48],
            "lens_mm": 46,
            "punch_lens_mm": 54,
            "fstop": 2.1,
        },
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X, BA_Y, BA_Z], "rot_z_deg": 0, "action": "act_talk_animated", "party_hat": "knit_beanie", "held_prop": _pen_held("R"), "look_at_bl": [BA_X, 2.8, 1.48], "face": {"brow": "happy", "lid": "open", "mouth": "smile", "speaking_role": "leo"}},
        ],
    })
    add_shot({
        "id": "S03b_BluePen_Sparkle_Macro",
        "start_s": s03_wins[1][0],
        "end_s": s03_wins[1][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "focus_bl": [BA_X - 0.22, BA_Y - 0.2, 1.22],
        "camera": {
            "mode": "custom",
            "loc_bl": [BA_X - 0.95, 3.35, 1.18],
            "end_loc_bl": [BA_X - 0.35, 3.85, 1.26],
            "target_bl": [BA_X - 0.22, BA_Y - 0.18, 1.20],
            "end_target_bl": [BA_X - 0.18, BA_Y - 0.15, 1.24],
            "lens_mm": 52,
            "punch_lens_mm": 64,
            "fstop": 2.0,
        },
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X, BA_Y, BA_Z], "rot_z_deg": -14, "action": "act_point_accuse", "party_hat": "knit_beanie", "held_prop": _pen_held("R"), "look_at_bl": [BA_X - 0.4, 3.5, 1.22], "face": {"brow": "happy", "lid": "open", "mouth": "smile", "speaking_role": "leo"}},
        ],
        "vfx": [
            {"id": "spk_rule", "kind": "spark_burst", "pos_bl": [BA_X - 0.25, BA_Y - 0.25, 1.22], "start_s": round(s03_wins[1][0] + 0.08, 3), "duration_s": 0.90, "scale": 1.0, "color": "#48e2ff"},
        ],
    })

    # =========================================================================
    # ACT 2: 3 HILARIOUS RAPID-CUT RULE DEMOS (EXACT @ROTOICHOI 0.45s SMASH-CUTS!)
    # =========================================================================
    t_ex2 = c_start("c06_ex2a") - 0.05
    t_ex3 = c_start("c08_ex3a") - 0.05
    t_act3 = c_start("c10_leo1") - 0.06

    # 6 Rapid Smash-Cut Escalations stacking "10 ĐIỂM" exams in Lecture Hall!
    ex1_wins = _split_window(t_act2, t_ex2, [1.5, 0.75, 0.75, 0.75, 0.85, 1.35])
    exam_coords_all = [
        [-2.25, 2.55, 0.82], [-1.85, 2.55, 0.82], [-2.65, 2.55, 0.82],
        [-1.85, 2.55, 0.98], [-2.65, 2.55, 0.98], [-1.52, 2.55, 0.82],
        [-2.98, 2.55, 0.82], [-1.85, 2.55, 1.14], [-2.65, 2.55, 1.14],
    ]
    exam_counts = [1, 2, 4, 6, 8, 9]
    exam_lenses = [30, 34, 38, 42, 46, 36]
    exam_cam_x = [-1.45, -2.95, -1.65, -2.85, -1.85, -2.25]
    for idx, ((w0, w1), cnt, lmm, cx_cam) in enumerate(zip(ex1_wins, exam_counts, exam_lenses, exam_cam_x)):
        ex_props = [
            {"id": f"ex_{idx}_{j}", "glb": "exam_stack_10", "pos_bl": exam_coords_all[j], "rot_deg": [0, 0, (j * 17) % 28 - 14], "scale": 0.58}
            for j in range(cnt)
        ]
        add_shot({
            "id": f"S04_{idx+1}_Exam10_SmashCut",
            "start_s": w0,
            "end_s": w1,
            "zone_glb": "stage_lecture_hall_v3",
            "mood": "filmic_daylight",
            "focus_bl": [-2.25, 2.35, 1.25],
            "camera": {
                "mode": "custom",
                "loc_bl": [cx_cam, 4.35 - idx * 0.14, 1.48 + (idx % 2) * 0.16],
                "end_loc_bl": [cx_cam + (0.28 if idx % 2 == 0 else -0.28), 3.95 - idx * 0.12, 1.54],
                "target_bl": [-2.25, 2.35, 1.20 + idx * 0.05],
                "end_target_bl": [-2.25, 2.35, 1.28 + idx * 0.05],
                "lens_mm": lmm,
                "fstop": 2.6,
                "shake_amp": 0.007 if idx >= 2 else 0.0,
            },
            "props": ex_props,
            "actors": [
                {"id": "freshman", "preset": "marcus", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 180, "action": "act_victory_groove" if idx >= 3 else "act_party_hop", "action_speed": 1.35, "party_hat": "party_hat_blue", "look_at_bl": [cx_cam, 4.2, 1.5], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
            ],
            "vfx": (
                [{"id": f"spk_ex{idx}", "kind": "spark_burst", "pos_bl": [-2.25, 2.55, 1.25 + idx * 0.08], "start_s": w0, "duration_s": 0.45, "scale": 0.9, "color": "#ffd447"}]
                if idx >= 1 else []
            ),
        })

    # Rule Demo #2 (3 snappy cuts on Sân M: Linda + Basketball + Confused Milo!)
    ex2_wins = _split_window(t_ex2, t_ex3, [1.2, 1.0, 1.3])
    add_shot({
        "id": "S05a_Linda_SanM_Wide",
        "start_s": ex2_wins[0][0],
        "end_s": ex2_wins[0][1],
        "zone_glb": "campus_full",
        "mood": "filmic_daylight",
        "focus_bl": [SM_X, SM_Y, 1.2],
        "camera": {
            "mode": "custom",
            "loc_bl": [SM_X - 3.6, SM_Y - 4.8, 1.65],
            "end_loc_bl": [SM_X - 1.8, SM_Y - 3.4, 1.45],
            "target_bl": [SM_X, SM_Y, 1.25],
            "end_target_bl": [SM_X, SM_Y, 1.25],
            "lens_mm": 30,
            "fstop": 2.8,
        },
        "props": [
            {
                "id": "bball_linda",
                "glb": "basketball",
                "pos_bl": [SM_X - 0.35, SM_Y - 0.35, SM_Z + 0.132],
                "sync": {
                    "mode": "dribble",
                    "actor_id": "linda",
                    "hand": "R",
                    "floor_z": SM_Z,
                    "ball_radius": 0.132,
                    "bounces_per_clip": 2,
                },
            }
        ],
        "actors": [
            {"id": "linda", "preset": "maya", "pos_bl": [SM_X, SM_Y, SM_Z], "rot_z_deg": -20, "action": "act_dribble_ball", "look_at_bl": [SM_X - 2.0, SM_Y - 4.0, 1.4], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
            {"id": "milo_sm", "preset": "milo", "pos_bl": [SM_X + 0.95, SM_Y - 0.45, SM_Z], "rot_z_deg": 18, "action": "cat_boss_loaf", "keep_color": True},
        ],
    })
    add_shot({
        "id": "S05b_Linda_Milo_SnapOrbit",
        "start_s": ex2_wins[1][0],
        "end_s": ex2_wins[1][1],
        "zone_glb": "campus_full",
        "mood": "filmic_daylight",
        "focus_bl": [SM_X + 0.4, SM_Y - 0.2, 1.05],
        "camera": {
            "mode": "custom",
            "loc_bl": [SM_X + 2.4, SM_Y - 2.8, 1.15],
            "end_loc_bl": [SM_X + 1.1, SM_Y - 2.4, 1.05],
            "target_bl": [SM_X + 0.35, SM_Y - 0.25, 0.95],
            "end_target_bl": [SM_X + 0.55, SM_Y - 0.35, 0.72],
            "lens_mm": 38,
            "fstop": 2.4,
        },
        "props": [{"id": "bball_l2", "glb": "basketball", "pos_bl": [SM_X - 0.25, SM_Y - 0.25, SM_Z + 0.132]}],
        "actors": [
            {"id": "linda", "preset": "maya", "pos_bl": [SM_X, SM_Y, SM_Z], "rot_z_deg": 15, "action": "act_party_hop", "look_at_bl": [SM_X + 0.95, SM_Y - 0.45, 0.45], "face": {"brow": "happy", "lid": "open", "mouth": "smile"}},
            {"id": "milo_sm", "preset": "milo", "pos_bl": [SM_X + 0.85, SM_Y - 0.45, SM_Z], "rot_z_deg": -10, "action": "cat_beg_paw", "action_speed": 1.35, "keep_color": True},
        ],
    })
    add_shot({
        "id": "S05c_Milo_Confused_CU",
        "start_s": ex2_wins[2][0],
        "end_s": ex2_wins[2][1],
        "zone_glb": "campus_full",
        "mood": "filmic_daylight",
        "focus_bl": [SM_X + 0.85, SM_Y - 0.45, 0.42],
        "camera": {
            "mode": "custom",
            "loc_bl": [SM_X + 0.55, SM_Y - 2.05, 0.58],
            "end_loc_bl": [SM_X + 1.15, SM_Y - 1.75, 0.52],
            "target_bl": [SM_X + 0.85, SM_Y - 0.45, 0.38],
            "end_target_bl": [SM_X + 0.85, SM_Y - 0.45, 0.42],
            "lens_mm": 46,
            "punch_lens_mm": 56,
            "fstop": 2.1,
        },
        "props": [{"id": "bball_l3", "glb": "basketball", "pos_bl": [SM_X + 0.25, SM_Y - 0.35, SM_Z + 0.132]}],
        "actors": [
            {"id": "milo_sm", "preset": "milo", "pos_bl": [SM_X + 0.85, SM_Y - 0.45, SM_Z], "rot_z_deg": -6, "action": "cat_beg_paw", "action_speed": 1.45, "keep_color": True},
        ],
        "vfx": [
            {"id": "q_milo", "kind": "question", "pos_bl": [SM_X + 0.85, SM_Y - 0.45, 0.92], "start_s": ex2_wins[2][0] + 0.1, "duration_s": 1.1, "scale": 0.95},
        ],
    })

    # Rule Demo #3 (3 snappy cuts on Block A Plaza: Victor + Gold Crown + Confetti!)
    ex3_wins = _split_window(t_ex3, t_act3, [1.1, 1.2, 1.3])
    add_shot({
        "id": "S06a_Victor_Gala_LowRise",
        "start_s": ex3_wins[0][0],
        "end_s": ex3_wins[0][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "enable_confetti": True,
        "focus_bl": [BA_X, BA_Y, 1.35],
        "camera": {
            "mode": "custom",
            "loc_bl": [BA_X - 2.1, 2.05, 0.85],
            "end_loc_bl": [BA_X - 1.1, 2.45, 1.35],
            "target_bl": [BA_X, BA_Y, 1.35],
            "end_target_bl": [BA_X, BA_Y, 1.55],
            "lens_mm": 30,
            "fstop": 2.6,
        },
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "victor", "preset": "chef_sam", "pos_bl": [BA_X, BA_Y, 0.0], "rot_z_deg": 0, "action": "act_dance_disco_point", "party_hat": "gold_crown", "look_at_bl": [BA_X - 1.2, 2.2, 1.4], "face": {"brow": "smug", "lid": "half_smug", "mouth": "smirk", "fx": "gold_glow", "fx_strength": 0.65}},
        ],
    })
    add_shot({
        "id": "S06b_Victor_Crown_Whip",
        "start_s": ex3_wins[1][0],
        "end_s": ex3_wins[1][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "enable_confetti": True,
        "focus_bl": [BA_X, BA_Y, 1.48],
        "camera": {
            "mode": "custom",
            "loc_bl": [BA_X + 1.85, 2.65, 1.42],
            "end_loc_bl": [BA_X + 0.55, 2.95, 1.56],
            "target_bl": [BA_X, BA_Y, 1.48],
            "end_target_bl": [BA_X, BA_Y, 1.56],
            "lens_mm": 42,
            "fstop": 2.2,
        },
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "victor", "preset": "chef_sam", "pos_bl": [BA_X, BA_Y, 0.0], "rot_z_deg": -12, "action": "act_victory_groove", "party_hat": "gold_crown", "look_at_bl": [BA_X + 0.8, 2.8, 1.5], "face": {"brow": "smug", "lid": "happy_crescent", "mouth": "smile"}},
        ],
        "vfx": [
            {"id": "spk_vic", "kind": "spark_burst", "pos_bl": [BA_X, BA_Y, 1.85], "start_s": ex3_wins[1][0], "duration_s": 0.75, "scale": 1.15, "color": "#ffd447"},
        ],
    })
    add_shot({
        "id": "S06c_Victor_Smug_Punch",
        "start_s": ex3_wins[2][0],
        "end_s": ex3_wins[2][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "enable_confetti": True,
        "focus_bl": [BA_X, BA_Y, 1.48],
        "camera": {
            "mode": "custom",
            "loc_bl": [BA_X - 0.35, 3.15, 1.52],
            "end_loc_bl": [BA_X + 0.25, 3.45, 1.50],
            "target_bl": [BA_X, BA_Y, 1.50],
            "end_target_bl": [BA_X, BA_Y, 1.52],
            "lens_mm": 50,
            "punch_lens_mm": 60,
            "fstop": 2.0,
        },
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "victor", "preset": "chef_sam", "pos_bl": [BA_X, BA_Y, 0.0], "rot_z_deg": 6, "action": "act_smug_lean", "party_hat": "gold_crown", "look_at_bl": [BA_X, 3.3, 1.5], "face": {"brow": "smug", "lid": "half_smug", "mouth": "smirk"}},
        ],
    })

    # =========================================================================
    # ACT 3: LEO'S WARM GOLDEN MEMORIES WITH KEVIN (14 DYNAMIC MOVING SHOTS!)
    # =========================================================================
    t_mem1 = c_start("c12_mem1") - 0.05
    t_mem2 = c_start("c13_mem2") - 0.05
    t_mem3 = c_start("c14_mem3") - 0.05
    t_joke = c_start("c15_joke1") - 0.05
    t_pen = c_start("c17_pen1") - 0.05
    t_act4 = c_start("c19_mono1") - 0.06

    # S07a-b: ICONIC HCMUE BLOCK B GROUND-FLOOR SELF-STUDY HALL (SẢNH B — Thang máy sọc đỏ + Máy Pepsi + Bàn tự học!)
    leo_intro_wins = _split_window(t_act3, t_mem1, [1.1, 1.2])
    add_shot({
        "id": "S07a_Leo_BlockB_SelfStudy_Walk",
        "start_s": leo_intro_wins[0][0],
        "end_s": leo_intro_wins[0][1],
        "zone_glb": "campus_full",
        "mood": "filmic_dusk",
        "focus_bl": [79.8, 78.6, LB_Z + 1.35],
        "camera": {
            "mode": "custom",
            "loc_bl": [84.4, 75.8, LB_Z + 1.48],
            "end_loc_bl": [83.2, 76.8, LB_Z + 1.42],
            "target_bl": [78.6, 80.2, LB_Z + 1.35],
            "end_target_bl": [79.8, 79.4, LB_Z + 1.38],
            "lens_mm": 30,
            "fstop": 2.6,
        },
        "string_lights": BLOCK_B_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [78.4, 78.6, LB_Z], "end_pos_bl": [80.6, 78.6, LB_Z], "rot_z_deg": 90, "action": "act_pocket_cool_walk", "party_hat": "knit_beanie", "look_at_bl": [82.5, 78.8, LB_Z + 1.4], "face": {"brow": "neutral", "lid": "open", "mouth": "closed", "speaking_role": "leo"}},
        ],
    })
    add_shot({
        "id": "S07b_Leo_Kevin_BlockB_StudyMeet",
        "start_s": leo_intro_wins[1][0],
        "end_s": leo_intro_wins[1][1],
        "zone_glb": "campus_full",
        "mood": "filmic_dusk",
        "focus_bl": [80.2, 78.8, LB_Z + 1.42],
        "camera": {
            "mode": "custom",
            "loc_bl": [84.2, 76.2, LB_Z + 1.42],
            "end_loc_bl": [83.2, 77.2, LB_Z + 1.46],
            "target_bl": [79.5, 79.8, LB_Z + 1.38],
            "end_target_bl": [79.8, 79.4, LB_Z + 1.42],
            "lens_mm": 32,
            "fstop": 2.4,
        },
        "string_lights": BLOCK_B_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [79.6, 78.8, LB_Z], "rot_z_deg": 78, "action": "act_talk_animated", "party_hat": "knit_beanie", "look_at_bl": [80.9, 79.0, LB_Z + 1.48], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [80.9, 79.0, LB_Z], "rot_z_deg": -78, "action": "act_victory_groove", "held_prop": _pen_held("R"), "look_at_bl": [79.6, 78.8, LB_Z + 1.48], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
        ],
    })

    # S08a-b: Memory 1 — Sân M Basketball 30-0 (fast dynamic sports tracking!)
    m1_wins = _split_window(t_mem1, t_mem2, [1.1, 1.1])
    add_shot({
        "id": "S08a_Mem_SanM_Dribble",
        "start_s": m1_wins[0][0],
        "end_s": m1_wins[0][1],
        "zone_glb": "campus_full",
        "mood": "filmic_dusk",
        "focus_bl": [SM_X, SM_Y, 1.25],
        "camera": {
            "mode": "custom",
            "loc_bl": [SM_X - 3.2, SM_Y - 3.8, 1.12],
            "end_loc_bl": [SM_X - 1.2, SM_Y - 2.9, 1.32],
            "target_bl": [SM_X + 0.4, SM_Y, 1.25],
            "end_target_bl": [SM_X + 0.2, SM_Y + 0.4, 1.35],
            "lens_mm": 32,
            "fstop": 2.6,
        },
        "props": [
            {
                "id": "bball_k",
                "glb": "basketball",
                "pos_bl": [SM_X + 0.15, SM_Y - 0.35, SM_Z + 0.132],
                "sync": {
                    "mode": "dribble",
                    "actor_id": "kevin",
                    "hand": "R",
                    "floor_z": SM_Z,
                    "ball_radius": 0.132,
                    "bounces_per_clip": 2,
                },
            }
        ],
        "actors": [
            {"id": "kevin", "preset": "marcus", "pos_bl": [SM_X + 0.55, SM_Y, SM_Z], "rot_z_deg": -45, "action": "act_dribble_ball", "action_speed": 1.25, "look_at_bl": [SM_X - 0.9, SM_Y + 0.5, 1.4], "face": {"brow": "smug", "lid": "open", "mouth": "smile"}},
            {"id": "leo", "preset": "leo", "pos_bl": [SM_X - 0.95, SM_Y + 0.5, SM_Z], "rot_z_deg": 75, "action": "act_sprint_urgent", "party_hat": "knit_beanie", "look_at_bl": [SM_X + 0.55, SM_Y, 1.4], "face": {"brow": "worried", "lid": "open", "mouth": "O"}},
        ],
    })
    add_shot({
        "id": "S08b_Mem_SanM_30_0_Shot",
        "start_s": m1_wins[1][0],
        "end_s": m1_wins[1][1],
        "zone_glb": "campus_full",
        "mood": "filmic_dusk",
        "focus_bl": [SM_X, SM_Y, 1.4],
        "camera": {
            "mode": "custom",
            "loc_bl": [SM_X + 2.8, SM_Y - 3.2, 0.95],
            "end_loc_bl": [SM_X + 1.8, SM_Y - 2.6, 1.55],
            "target_bl": [SM_X, SM_Y, 1.35],
            "end_target_bl": [SM_X, SM_Y + 0.8, 2.25],
            "lens_mm": 30,
            "fstop": 2.8,
            "shake_amp": 0.012,
        },
        "props": [
            {
                "id": "bball_arc",
                "glb": "basketball",
                "pos_bl": [SM_X + 0.4, SM_Y, 1.65],
                "end_pos_bl": [SM_X, SM_Y + 4.5, 3.1],
                "sync": {
                    "mode": "throw_release",
                    "actor_id": "kevin",
                    "hand": "R",
                    "release_s": 0.48,
                    "target_bl": [SM_X, SM_Y + 4.5, 3.1],
                    "arc_height": 1.35,
                    "ball_radius": 0.132,
                },
            }
        ],
        "actors": [
            {"id": "kevin", "preset": "marcus", "pos_bl": [SM_X + 0.45, SM_Y, SM_Z], "rot_z_deg": 170, "action": "act_throw_overhand", "action_loop": False, "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
            {"id": "leo", "preset": "leo", "pos_bl": [SM_X - 0.9, SM_Y - 0.3, SM_Z], "rot_z_deg": 120, "action": "act_facepalm_sigh", "party_hat": "knit_beanie", "face": {"brow": "sad", "lid": "half_tired", "mouth": "frown"}},
        ],
    })

    # S09a-b: Memory 2 — Baobab Tree Sunset Study Bench (sweeping orbital arc!)
    m2_wins = _split_window(t_mem2, t_mem3, [1.1, 1.1])
    add_shot({
        "id": "S09a_Mem_Baobab_Orbit",
        "start_s": m2_wins[0][0],
        "end_s": m2_wins[0][1],
        "zone_glb": "campus_full",
        "mood": "filmic_dusk",
        "focus_bl": [BB_X, BB_Y, 1.15],
        "camera": {
            "mode": "custom",
            "loc_bl": [BB_X - 3.2, BB_Y - 3.6, 1.45],
            "end_loc_bl": [BB_X - 1.2, BB_Y - 3.2, 1.28],
            "target_bl": [BB_X, BB_Y, 1.15],
            "end_target_bl": [BB_X, BB_Y, 1.18],
            "lens_mm": 34,
            "fstop": 2.4,
        },
        "props": [
            {"id": "bb_bench", "glb": "wooden_bench", "pos_bl": [BB_X, BB_Y, 0.0], "rot_deg": [0, 0, 0]},
            {"id": "bb_book", "glb": "linguistics_textbook", "pos_bl": [BB_X, BB_Y - 0.15, 0.50], "rot_deg": [90, 0, 12]},
        ],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BB_X - 0.45, BB_Y - 0.08, 0.0], "rot_z_deg": 24, "action": "act_sit_bench", "party_hat": "knit_beanie", "look_at_bl": [BB_X + 0.45, BB_Y - 0.08, 1.15], "face": {"brow": "happy", "lid": "open", "mouth": "smile"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BB_X + 0.45, BB_Y - 0.08, 0.0], "rot_z_deg": -24, "action": "act_sit_bench", "held_prop": _pen_held("R"), "look_at_bl": [BB_X - 0.45, BB_Y - 0.08, 1.15], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
        ],
    })
    add_shot({
        "id": "S09b_Mem_BlockB_SelfStudyTable",
        "start_s": m2_wins[1][0],
        "end_s": m2_wins[1][1],
        "zone_glb": "campus_full",
        "mood": "filmic_dusk",
        "focus_bl": [LB_X, LB_Y, LB_Z + 1.15],
        "camera": {
            "mode": "custom",
            "loc_bl": [85.6, 78.2, LB_Z + 1.45],
            "end_loc_bl": [84.6, 78.9, LB_Z + 1.38],
            "target_bl": [LB_X - 0.3, LB_Y + 0.2, LB_Z + 1.12],
            "end_target_bl": [LB_X - 0.2, LB_Y + 0.3, LB_Z + 1.15],
            "lens_mm": 32,
            "fstop": 2.4,
        },
        "string_lights": BLOCK_B_LIGHTS,
        "props": [
            {"id": "sb_pen1", "glb": "blue_pen_single", "pos_bl": [LB_X + 0.18, LB_Y - 0.08, 1.19], "rot_deg": [90, 0, 35], "scale": 1.35},
        ],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [LB_X - 0.42, LB_Y + 0.80, LB_Z], "rot_z_deg": 18, "action": "act_sit_bench", "party_hat": "knit_beanie", "look_at_bl": [LB_X + 0.42, LB_Y + 0.80, LB_Z + 1.15], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [LB_X + 0.42, LB_Y + 0.80, LB_Z], "rot_z_deg": -18, "action": "act_sit_bench", "held_prop": _pen_held("R"), "look_at_bl": [LB_X - 0.42, LB_Y + 0.80, LB_Z + 1.15], "face": {"brow": "happy", "lid": "open", "mouth": "smile"}},
        ],
    })

    # S10a-b: Memory 3 — Block A Red Stairs 2 AM under Warm Glowing Fairy Lights!
    m3_wins = _split_window(t_mem3, t_joke, [1.2, 1.1])
    add_shot({
        "id": "S10a_BlockA_2AM_Establish",
        "start_s": m3_wins[0][0],
        "end_s": m3_wins[0][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "focus_bl": [BA_X, BA_Y + 0.4, 1.35],
        "camera": {
            "mode": "custom",
            "loc_bl": [BA_X - 2.6, 1.65, 1.05],
            "end_loc_bl": [BA_X - 1.2, 2.35, 1.32],
            "target_bl": [BA_X, BA_Y + 0.4, 1.35],
            "end_target_bl": [BA_X, BA_Y + 0.4, 1.38],
            "lens_mm": 30,
            "fstop": 2.4,
        },
        "string_lights": BLOCK_A_LIGHTS,
        "props": [{"id": "ba_bench", "glb": "wooden_bench", "pos_bl": [BA_X, BA_Y + 0.4, 0.0]}],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X - 0.48, BA_Y + 0.32, 0.0], "rot_z_deg": 24, "action": "act_sit_bench", "party_hat": "knit_beanie", "look_at_bl": [BA_X + 0.48, BA_Y + 0.32, 1.18], "face": {"brow": "happy", "lid": "open", "mouth": "smile"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BA_X + 0.48, BA_Y + 0.32, 0.0], "rot_z_deg": -24, "action": "act_sit_bench", "held_prop": _pen_held("R"), "look_at_bl": [BA_X - 0.48, BA_Y + 0.32, 1.18], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
        ],
    })
    add_shot({
        "id": "S10b_BlockA_2AM_WarmSweep",
        "start_s": m3_wins[1][0],
        "end_s": m3_wins[1][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "focus_bl": [BA_X, BA_Y + 0.3, 1.25],
        "camera": {
            "mode": "custom",
            "loc_bl": [BA_X + 1.85, 2.65, 1.35],
            "end_loc_bl": [BA_X + 0.75, 2.95, 1.22],
            "target_bl": [BA_X, BA_Y + 0.3, 1.22],
            "end_target_bl": [BA_X, BA_Y + 0.3, 1.25],
            "lens_mm": 40,
            "fstop": 2.1,
        },
        "string_lights": BLOCK_A_LIGHTS,
        "props": [{"id": "ba_bench2", "glb": "wooden_bench", "pos_bl": [BA_X, BA_Y + 0.4, 0.0]}],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X - 0.48, BA_Y + 0.32, 0.0], "rot_z_deg": 28, "action": "act_sit_bench", "party_hat": "knit_beanie", "look_at_bl": [BA_X + 0.48, BA_Y + 0.32, 1.18], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BA_X + 0.48, BA_Y + 0.32, 0.0], "rot_z_deg": -28, "action": "act_sit_bench", "held_prop": _pen_held("R"), "look_at_bl": [BA_X - 0.48, BA_Y + 0.32, 1.18], "face": {"brow": "happy", "lid": "open", "mouth": "smile"}},
        ],
    })

    # S11a-b: Kevin tells the "Cây bút hết mực!" Joke at HCMUE Block B Self-Study Zone (Sảnh B + Pepsi + Burgundy Elevators!)
    add_shot({
        "id": "S11a_Joke_Setup_BlockB_OTS",
        "start_s": t_joke,
        "end_s": round(c_start("c16_joke2") - 0.05, 3),
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "focus_bl": [79.5, 78.8, LB_Z + 1.44],
        "camera": {"mode": "ots", "speaker_id": "leo", "listener_id": "kevin", "cam_side": -1, "lens_mm": 46, "fstop": 2.2},
        "string_lights": BLOCK_B_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [79.5, 78.8, LB_Z], "rot_z_deg": 86, "action": "act_smug_lean", "party_hat": "knit_beanie", "look_at_bl": [80.8, 78.8, LB_Z + 1.48], "face": {"brow": "happy", "lid": "half_smug", "mouth": "smirk"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [80.8, 78.8, LB_Z], "rot_z_deg": -86, "action": "act_talk_animated", "held_prop": _pen_held("R"), "look_at_bl": [79.5, 78.8, LB_Z + 1.48], "face": {"brow": "happy", "lid": "open", "mouth": "smile"}},
        ],
    })
    add_shot({
        "id": "S11b_Joke_Kevin_BlockB_CU",
        "start_s": round(c_start("c16_joke2") - 0.05, 3),
        "end_s": t_pen,
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "focus_bl": [80.8, 78.8, LB_Z + 1.48],
        "camera": {"mode": "closeup", "speaker_id": "kevin", "listener_id": "leo", "cam_side": -1, "lens_mm": 54, "punch_lens_mm": 62, "fstop": 2.0},
        "string_lights": BLOCK_B_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [79.5, 78.8, LB_Z], "rot_z_deg": 86, "action": "act_idle_breathe", "party_hat": "knit_beanie", "look_at_bl": [80.8, 78.8, LB_Z + 1.48], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [80.8, 78.8, LB_Z], "rot_z_deg": -86, "action": "act_talk_animated", "held_prop": _pen_held("R"), "look_at_bl": [79.5, 78.8, LB_Z + 1.48], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "A", "speaking_role": "kevin"}},
        ],
    })

    # S12a-b: Macro Hero Insert on Blue Pen in Sảnh B -> Snap-Cut to Cold Wakeup holding Blue Pen!
    add_shot({
        "id": "S12a_Kevin_BluePen_BlockB_Insert",
        "start_s": t_pen,
        "end_s": round(c_start("c18_pen2") - 0.05, 3),
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "focus_bl": [80.5, 78.8, LB_Z + 1.18],
        "camera": {
            "mode": "custom",
            "loc_bl": [82.6, 77.2, LB_Z + 1.28],
            "end_loc_bl": [82.1, 77.7, LB_Z + 1.22],
            "target_bl": [80.5, 78.9, LB_Z + 1.18],
            "end_target_bl": [80.5, 78.9, LB_Z + 1.16],
            "lens_mm": 48,
            "punch_lens_mm": 60,
            "fstop": 2.0,
        },
        "string_lights": BLOCK_B_LIGHTS,
        "actors": [
            {"id": "kevin", "preset": "marcus", "pos_bl": [80.7, 78.9, LB_Z], "rot_z_deg": 42, "action": "act_point_accuse", "held_prop": _pen_held("R"), "look_at_bl": [82.4, 77.4, LB_Z + 1.25], "face": {"brow": "happy", "lid": "open", "mouth": "smile"}},
        ],
    })
    add_shot({
        "id": "S12b_Leo_Wakeup_BluePen_Mono",
        "start_s": round(c_start("c18_pen2") - 0.05, 3),
        "end_s": t_act4,
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_dark_academia",
        "world_desaturate": True,
        "focus_bl": [-2.25, 2.02, 1.35],
        "camera": {
            "mode": "custom",
            "loc_bl": [-1.25, 4.05, 1.48],
            "end_loc_bl": [-1.65, 3.55, 1.32],
            "target_bl": [-2.25, 2.02, 1.32],
            "end_target_bl": [-2.25, 2.02, 1.18],
            "lens_mm": 44,
            "fstop": 2.1,
        },
        "props": [{"id": "pen_desk1", "glb": "blue_pen_single", "pos_bl": [-2.25, 2.55, 0.85], "rot_deg": [90, 0, 32], "scale": 1.45}],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 180, "action": "act_idle_breathe", "keep_color": True, "party_hat": "knit_beanie", "held_prop": _pen_held("R"), "look_at_bl": [-2.25, 2.55, 0.85], "face": {"brow": "sad", "lid": "half_tired", "mouth": "frown", "speaking_role": "leo"}},
        ],
    })

    # =========================================================================
    # ACT 4: COLD MONOCHROME OBSESSION & 10 -> 50 -> 400 BLUE PENS SMASH-CUTS!
    # =========================================================================
    t_loop = c_start("c23_loop") - 0.05
    t_pile = c_start("c24_pile1") - 0.05
    t_pile2 = c_start("c25_pile2") - 0.04
    t_act5 = c_start("c26_tw1") - 0.05

    # S13a-c: Empty chair beside Leo -> Slow lonely walk past row -> Closing eyes again
    mono_wins = _split_window(t_act4, t_loop, [1.2, 1.2, 1.3, 0.9])
    add_shot({
        "id": "S13a_EmptyChair_Mono_Wide",
        "start_s": mono_wins[0][0],
        "end_s": mono_wins[0][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_dark_academia",
        "world_desaturate": True,
        "focus_bl": [-1.55, 2.25, 1.10],
        "camera": {
            "mode": "custom",
            "loc_bl": [0.45, 4.45, 1.68],
            "end_loc_bl": [-0.35, 3.85, 1.42],
            "target_bl": [-1.55, 2.15, 1.05],
            "end_target_bl": [-1.20, 2.15, 1.00],
            "lens_mm": 34,
            "fstop": 2.4,
        },
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 180, "action": "act_idle_breathe", "keep_color": False, "party_hat": "knit_beanie", "look_at_bl": [-1.15, 2.02, 1.0], "face": {"brow": "sad", "lid": "half_tired", "mouth": "frown"}},
        ],
    })
    add_shot({
        "id": "S13b_EmptyChair_CU",
        "start_s": mono_wins[1][0],
        "end_s": mono_wins[1][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_dark_academia",
        "world_desaturate": True,
        "focus_bl": [-1.15, 2.15, 1.05],
        "camera": {
            "mode": "custom",
            "loc_bl": [-0.25, 3.65, 1.38],
            "end_loc_bl": [-0.85, 3.35, 1.25],
            "target_bl": [-1.15, 2.15, 0.95],
            "end_target_bl": [-1.15, 2.15, 0.92],
            "lens_mm": 44,
            "fstop": 2.1,
        },
        "props": [{"id": "lone_pen_empty", "glb": "blue_pen_single", "pos_bl": [-1.15, 2.55, 0.85], "rot_deg": [90, 0, 22], "scale": 1.3}],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 160, "action": "act_idle_breathe", "keep_color": False, "party_hat": "knit_beanie", "look_at_bl": [-1.15, 2.15, 0.95], "face": {"brow": "sad", "lid": "half_tired", "mouth": "frown"}},
        ],
    })
    add_shot({
        "id": "S13c_Leo_WalkPast_BlockB_Mono",
        "start_s": mono_wins[2][0],
        "end_s": mono_wins[2][1],
        "zone_glb": "campus_full",
        "mood": "filmic_dark_academia",
        "world_desaturate": True,
        "focus_bl": [81.2, 79.4, LB_Z + 1.35],
        "camera": {
            "mode": "custom",
            "loc_bl": [85.6, 76.8, LB_Z + 1.48],
            "end_loc_bl": [84.4, 77.6, LB_Z + 1.42],
            "target_bl": [79.6, 80.2, LB_Z + 1.32],
            "end_target_bl": [81.2, 79.0, LB_Z + 1.35],
            "lens_mm": 32,
            "fstop": 2.4,
        },
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [78.8, 78.8, LB_Z], "end_pos_bl": [81.8, 78.4, LB_Z], "rot_z_deg": 90, "action": "act_pocket_cool_walk", "keep_color": False, "party_hat": "knit_beanie", "look_at_bl": [84.5, 77.8, LB_Z + 1.1], "face": {"brow": "sad", "lid": "half_tired", "mouth": "frown"}},
        ],
    })
    add_shot({
        "id": "S13d_Leo_CloseEyes_BlockB_CU",
        "start_s": mono_wins[3][0],
        "end_s": mono_wins[3][1],
        "zone_glb": "campus_full",
        "mood": "filmic_dark_academia",
        "world_desaturate": True,
        "focus_bl": [81.8, 78.4, LB_Z + 1.48],
        "camera": {
            "mode": "custom",
            "loc_bl": [83.6, 77.4, LB_Z + 1.50],
            "end_loc_bl": [83.2, 77.8, LB_Z + 1.48],
            "target_bl": [81.8, 78.4, LB_Z + 1.48],
            "end_target_bl": [81.8, 78.4, LB_Z + 1.50],
            "lens_mm": 50,
            "punch_lens_mm": 62,
            "fstop": 2.0,
        },
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [81.8, 78.4, LB_Z], "rot_z_deg": 62, "action": "act_idle_breathe", "keep_color": False, "party_hat": "knit_beanie", "look_at_bl": [83.5, 77.5, LB_Z + 1.5], "face": {"brow": "sad", "lid": "closed_blink", "mouth": "closed"}},
        ],
    })

    # S14a-c: 3 Rapid Vivid Memory Loop Whip-Cuts (Sân M -> Baobab -> Block A 2AM!)
    loop_wins = _split_window(t_loop, t_pile, [1.0, 1.0, 1.2])
    add_shot({
        "id": "S14a_Loop_SanM_Flash",
        "start_s": loop_wins[0][0],
        "end_s": loop_wins[0][1],
        "zone_glb": "campus_full",
        "mood": "filmic_dusk",
        "focus_bl": [SM_X, SM_Y, 1.3],
        "camera": {"mode": "custom", "loc_bl": [SM_X - 2.6, SM_Y - 3.2, 1.25], "end_loc_bl": [SM_X - 0.8, SM_Y - 2.6, 1.35], "target_bl": [SM_X, SM_Y, 1.3], "end_target_bl": [SM_X, SM_Y, 1.35], "lens_mm": 34, "fstop": 2.4, "shake_amp": 0.01},
        "props": [
            {
                "id": "bball_flash",
                "glb": "basketball",
                "pos_bl": [SM_X + 0.2, SM_Y - 0.35, SM_Z + 0.132],
                "sync": {
                    "mode": "dribble",
                    "actor_id": "kevin",
                    "hand": "R",
                    "floor_z": SM_Z,
                    "ball_radius": 0.132,
                    "bounces_per_clip": 2,
                },
            }
        ],
        "actors": [
            {"id": "kevin", "preset": "marcus", "pos_bl": [SM_X + 0.5, SM_Y, SM_Z], "rot_z_deg": -55, "action": "act_dribble_ball", "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
            {"id": "leo", "preset": "leo", "pos_bl": [SM_X - 0.8, SM_Y + 0.2, SM_Z], "rot_z_deg": 70, "action": "act_party_hop", "party_hat": "knit_beanie", "face": {"brow": "happy", "lid": "open", "mouth": "smile"}},
        ],
    })
    add_shot({
        "id": "S14b_Loop_Baobab_Flash",
        "start_s": loop_wins[1][0],
        "end_s": loop_wins[1][1],
        "zone_glb": "campus_full",
        "mood": "filmic_dusk",
        "focus_bl": [BB_X, BB_Y, 1.15],
        "camera": {"mode": "custom", "loc_bl": [BB_X + 2.2, BB_Y - 2.8, 1.35], "end_loc_bl": [BB_X + 0.6, BB_Y - 2.3, 1.25], "target_bl": [BB_X, BB_Y, 1.15], "end_target_bl": [BB_X, BB_Y, 1.18], "lens_mm": 38, "fstop": 2.2, "shake_amp": 0.008},
        "props": [{"id": "bb_b_l", "glb": "wooden_bench", "pos_bl": [BB_X, BB_Y, 0.0]}],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BB_X - 0.45, BB_Y - 0.08, 0.0], "rot_z_deg": 24, "action": "act_sit_bench", "party_hat": "knit_beanie", "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BB_X + 0.45, BB_Y - 0.08, 0.0], "rot_z_deg": -24, "action": "act_sit_bench", "held_prop": _pen_held("R"), "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
        ],
    })
    add_shot({
        "id": "S14c_Loop_BlockA_Flash",
        "start_s": loop_wins[2][0],
        "end_s": loop_wins[2][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "focus_bl": [BA_X, BA_Y + 0.3, 1.25],
        "camera": {"mode": "custom", "loc_bl": [BA_X - 1.8, 2.45, 1.35], "end_loc_bl": [BA_X - 0.4, 2.85, 1.28], "target_bl": [BA_X, BA_Y + 0.3, 1.22], "end_target_bl": [BA_X, BA_Y + 0.3, 1.25], "lens_mm": 38, "fstop": 2.2, "shake_amp": 0.008},
        "string_lights": BLOCK_A_LIGHTS,
        "props": [{"id": "ba_b_l", "glb": "wooden_bench", "pos_bl": [BA_X, BA_Y + 0.4, 0.0]}],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X - 0.48, BA_Y + 0.32, 0.0], "rot_z_deg": 28, "action": "act_sit_bench", "party_hat": "knit_beanie", "face": {"brow": "happy", "lid": "open", "mouth": "smile"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BA_X + 0.48, BA_Y + 0.32, 0.0], "rot_z_deg": -28, "action": "act_sit_bench", "held_prop": _pen_held("R"), "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
        ],
    })

    # S15a1-2: MONOCHROME DESK OBSESSION -> EXHAUSTED CU -> 10 -> 50 -> 400 BLUE PENS SMASH-CUTS!!
    s15a_wins = _split_window(t_pile, t_pile2, [1.1, 1.0])
    add_shot({
        "id": "S15a1_Desk_Obsession_Mono",
        "start_s": s15a_wins[0][0],
        "end_s": s15a_wins[0][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_dark_academia",
        "world_desaturate": True,
        "focus_bl": [-2.25, 2.45, 1.15],
        "camera": {"mode": "custom", "loc_bl": [-0.85, 4.15, 1.55], "end_loc_bl": [-1.45, 3.65, 1.38], "target_bl": [-2.25, 2.45, 1.05], "end_target_bl": [-2.25, 2.45, 0.96], "lens_mm": 38, "fstop": 2.2},
        "props": [{"id": "pile10_a", "glb": "blue_pen_pile_10", "pos_bl": [-2.25, 2.55, 0.82], "scale": 1.35}],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 180, "action": "act_facepalm_sigh", "keep_color": False, "party_hat": "knit_beanie", "face": {"brow": "sad", "lid": "half_tired", "mouth": "frown"}},
        ],
    })
    add_shot({
        "id": "S15a2_Leo_Obsessed_CU",
        "start_s": s15a_wins[1][0],
        "end_s": s15a_wins[1][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_dark_academia",
        "world_desaturate": True,
        "focus_bl": [-2.25, 2.02, 1.46],
        "camera": {"mode": "custom", "loc_bl": [-2.75, 3.35, 1.50], "end_loc_bl": [-2.15, 3.05, 1.48], "target_bl": [-2.25, 2.02, 1.45], "end_target_bl": [-2.25, 2.02, 1.48], "lens_mm": 50, "punch_lens_mm": 58, "fstop": 2.0},
        "props": [{"id": "pile10_a2", "glb": "blue_pen_pile_10", "pos_bl": [-2.25, 2.55, 0.82], "scale": 1.35}],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 180, "action": "act_idle_breathe", "keep_color": False, "party_hat": "knit_beanie", "held_prop": _pen_held("R"), "look_at_bl": [-2.25, 3.2, 1.46], "face": {"brow": "sad", "lid": "half_tired", "mouth": "frown", "speaking_role": "leo"}},
        ],
    })

    pile_wins = _split_window(t_pile2, t_act5, [0.95, 1.05, 1.85])
    # 10 pens!
    add_shot({
        "id": "S15b_Pile_10_Pens",
        "start_s": pile_wins[0][0],
        "end_s": pile_wins[0][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_dark_academia",
        "world_desaturate": True,
        "focus_bl": [-2.25, 2.55, 0.90],
        "camera": {"mode": "custom", "loc_bl": [-1.55, 3.55, 1.35], "end_loc_bl": [-1.85, 3.35, 1.25], "target_bl": [-2.25, 2.55, 0.88], "end_target_bl": [-2.25, 2.55, 0.88], "lens_mm": 44, "punch_lens_mm": 52, "fstop": 2.1, "shake_amp": 0.008},
        "props": [{"id": "pile10_b", "glb": "blue_pen_pile_10", "pos_bl": [-2.25, 2.55, 0.82], "scale": 1.55}],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 180, "action": "act_idle_breathe", "keep_color": False, "party_hat": "knit_beanie", "look_at_bl": [-2.25, 2.55, 0.85], "face": {"brow": "sad", "lid": "open", "mouth": "closed"}},
        ],
    })
    # 50 pens!
    add_shot({
        "id": "S15c_Pile_50_Pens",
        "start_s": pile_wins[1][0],
        "end_s": pile_wins[1][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_dark_academia",
        "world_desaturate": True,
        "focus_bl": [-2.25, 2.55, 0.96],
        "camera": {"mode": "custom", "loc_bl": [-2.95, 3.65, 1.42], "end_loc_bl": [-2.55, 3.35, 1.30], "target_bl": [-2.25, 2.55, 0.92], "end_target_bl": [-2.25, 2.55, 0.95], "lens_mm": 38, "punch_lens_mm": 48, "fstop": 2.2, "shake_amp": 0.014},
        "props": [{"id": "pile50", "glb": "blue_pen_pile_50", "pos_bl": [-2.25, 2.55, 0.82], "scale": 1.45}],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 180, "action": "act_idle_breathe", "keep_color": False, "party_hat": "knit_beanie", "look_at_bl": [-2.25, 2.55, 0.90], "face": {"brow": "worried", "lid": "open", "mouth": "O"}},
        ],
    })
    # 400 BLUE PENS MOUND OVERFLOWING DESK & FLOOR!!
    add_shot({
        "id": "S15d_Pile_400_Pens_Shock",
        "start_s": pile_wins[2][0],
        "end_s": pile_wins[2][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_eclipse",
        "world_desaturate": True,
        "focus_bl": [-2.05, 2.45, 1.05],
        "camera": {"mode": "custom", "loc_bl": [-0.55, 4.45, 1.62], "end_loc_bl": [-1.35, 4.95, 2.15], "target_bl": [-2.15, 2.50, 0.98], "end_target_bl": [-2.05, 2.40, 0.95], "lens_mm": 30, "fstop": 2.6, "shake_amp": 0.022},
        "props": [
            {"id": "pile400_desk", "glb": "blue_pen_pile_400", "pos_bl": [-2.15, 2.55, 0.82], "scale": 0.95},
            {"id": "pile400_floor", "glb": "blue_pen_pile_400", "pos_bl": [-1.85, 2.95, 0.0], "rot_deg": [0, 0, 45], "scale": 1.15},
        ],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 180, "action": "act_shock_recoil", "action_loop": False, "keep_color": True, "party_hat": "knit_beanie", "held_prop": _pen_held("R"), "look_at_bl": [-2.05, 2.55, 1.0], "face": {"brow": "shock", "lid": "open", "mouth": "O", "pupil": "tiny"}},
        ],
        "vfx": [
            {"id": "sil_400", "kind": "impact_silhouette", "start_s": pile_wins[2][0], "duration_s": 0.10, "color": "#48e2ff"},
            {"id": "arc_400", "kind": "slash_arc", "pos_bl": [-2.15, 2.55, 1.15], "start_s": pile_wins[2][0] + 0.04, "duration_s": 1.25, "scale": 1.25, "color": "#3898ff", "secondary_color": "#ffffff"},
        ],
    })

    # =========================================================================
    # ACT 5: THE GUT-PUNCH TWIST & FINAL FAREWELL DAP-UP (25 RAPID EMOTIONAL SHOTS!)
    # =========================================================================
    t_tw2 = c_start("c27_tw2") - 0.04
    t_tw3 = c_start("c28_tw3") - 0.04
    t_tw4 = c_start("c29_tw4") - 0.04
    t_tw5 = c_start("c30_tw5") - 0.04
    t_rev1 = c_start("c31_rev1") - 0.04
    t_rev2 = c_start("c32_rev2") - 0.04
    t_rev3 = c_start("c33_rev3") - 0.04
    t_bye1 = c_start("c34_bye1") - 0.04
    t_bye2 = c_start("c35_bye2") - 0.04
    t_bye3 = c_start("c36_bye3") - 0.04
    t_act6 = c_start("c37_end1") - 0.02
    t_dap = float(anchors["t_dap_farewell"])

    # S16a1-2: Back on Block A 2 AM — Whip-establish -> Tight push as Kevin stops laughing!
    s16a_wins = _split_window(t_act5, t_tw2, [1.25, 1.0])
    add_shot({
        "id": "S16a1_Twist_BlockA_Return",
        "start_s": s16a_wins[0][0],
        "end_s": s16a_wins[0][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "focus_bl": [BA_X, BA_Y + 0.25, 1.38],
        "camera": {"mode": "custom", "loc_bl": [BA_X - 2.1, 2.25, 1.35], "end_loc_bl": [BA_X - 0.9, 2.75, 1.42], "target_bl": [BA_X, BA_Y + 0.25, 1.38], "end_target_bl": [BA_X + 0.35, BA_Y + 0.25, 1.42], "lens_mm": 36, "fstop": 2.2},
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X - 0.65, BA_Y + 0.2, BA_Z], "rot_z_deg": 86, "action": "act_talk_animated", "party_hat": "knit_beanie", "look_at_bl": [BA_X + 0.65, BA_Y + 0.2, 1.48], "face": {"brow": "happy", "lid": "open", "mouth": "smile"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BA_X + 0.65, BA_Y + 0.2, BA_Z], "rot_z_deg": -86, "action": "act_idle_breathe", "held_prop": _pen_held("R"), "look_at_bl": [BA_X - 0.65, BA_Y + 0.2, 1.48], "face": {"brow": "sad", "lid": "open", "mouth": "closed"}},
        ],
    })
    add_shot({
        "id": "S16a2_Kevin_StopsLaughing_Push",
        "start_s": s16a_wins[1][0],
        "end_s": s16a_wins[1][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "focus_bl": [BA_X + 0.65, BA_Y + 0.2, 1.48],
        "camera": {"mode": "ots", "speaker_id": "kevin", "listener_id": "leo", "cam_side": -1, "lens_mm": 50, "punch_lens_mm": 60, "fstop": 2.0},
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X - 0.65, BA_Y + 0.2, BA_Z], "rot_z_deg": 86, "action": "act_idle_breathe", "party_hat": "knit_beanie", "look_at_bl": [BA_X + 0.65, BA_Y + 0.2, 1.48], "face": {"brow": "worried", "lid": "open", "mouth": "closed"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BA_X + 0.65, BA_Y + 0.2, BA_Z], "rot_z_deg": -86, "action": "act_idle_breathe", "held_prop": _pen_held("R"), "look_at_bl": [BA_X - 0.65, BA_Y + 0.2, 1.48], "face": {"brow": "sad", "lid": "open", "mouth": "frown"}},
        ],
    })

    # S16b: KEVIN CLOSE-UP ("Mày lại quay về nữa rồi.") — Tight 62mm!
    add_shot({
        "id": "S16b_Kevin_YouCameBack_CU",
        "start_s": t_tw2,
        "end_s": t_tw3,
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "focus_bl": [BA_X + 0.65, BA_Y + 0.2, 1.48],
        "camera": {"mode": "closeup", "speaker_id": "kevin", "listener_id": "leo", "cam_side": -1, "lens_mm": 58, "punch_lens_mm": 68, "fstop": 2.0},
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X - 0.65, BA_Y + 0.2, BA_Z], "rot_z_deg": 86, "action": "act_idle_breathe", "party_hat": "knit_beanie", "look_at_bl": [BA_X + 0.65, BA_Y + 0.2, 1.48], "face": {"brow": "shock", "lid": "open", "mouth": "closed"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BA_X + 0.65, BA_Y + 0.2, BA_Z], "rot_z_deg": -86, "action": "act_idle_breathe", "held_prop": _pen_held("R"), "look_at_bl": [BA_X - 0.65, BA_Y + 0.2, 1.48], "face": {"brow": "sad", "lid": "open", "mouth": "frown", "speaking_role": "kevin"}},
        ],
    })

    # S16c: LEO FROZEN SHOCK CLOSE-UP!
    add_shot({
        "id": "S16c_Leo_FrozenShock_CU",
        "start_s": t_tw3,
        "end_s": t_tw4,
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "focus_bl": [BA_X - 0.65, BA_Y + 0.2, 1.48],
        "camera": {"mode": "closeup", "speaker_id": "leo", "listener_id": "kevin", "cam_side": -1, "lens_mm": 56, "punch_lens_mm": 66, "fstop": 2.0, "shake_amp": 0.008},
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X - 0.65, BA_Y + 0.2, BA_Z], "rot_z_deg": 86, "action": "act_shock_recoil", "action_loop": False, "party_hat": "knit_beanie", "look_at_bl": [BA_X + 0.65, BA_Y + 0.2, 1.48], "face": {"brow": "shock", "lid": "open", "mouth": "O", "pupil": "tiny", "fx": "sweat", "fx_strength": 0.85}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BA_X + 0.65, BA_Y + 0.2, BA_Z], "rot_z_deg": -86, "action": "act_idle_breathe", "held_prop": _pen_held("R"), "look_at_bl": [BA_X - 0.65, BA_Y + 0.2, 1.48], "face": {"brow": "sad", "lid": "open", "mouth": "frown"}},
        ],
    })

    # S16d: KEVIN OTS ("Sao mày cứ quay lại mãi thế?")
    add_shot({
        "id": "S16d_Kevin_WhyKeepReturning_OTS",
        "start_s": t_tw4,
        "end_s": t_tw5,
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "focus_bl": [BA_X + 0.65, BA_Y + 0.2, 1.48],
        "camera": {"mode": "ots", "speaker_id": "kevin", "listener_id": "leo", "cam_side": -1, "lens_mm": 52, "fstop": 2.1},
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X - 0.65, BA_Y + 0.2, BA_Z], "rot_z_deg": 86, "action": "act_idle_breathe", "party_hat": "knit_beanie", "look_at_bl": [BA_X + 0.65, BA_Y + 0.2, 1.48], "face": {"brow": "sad", "lid": "open", "mouth": "frown"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BA_X + 0.65, BA_Y + 0.2, BA_Z], "rot_z_deg": -86, "action": "act_talk_animated", "held_prop": _pen_held("R"), "look_at_bl": [BA_X - 0.65, BA_Y + 0.2, 1.48], "face": {"brow": "sad", "lid": "open", "mouth": "frown", "speaking_role": "kevin"}},
        ],
    })

    # S16e1-3: LEO CHOKED UP -> KEVIN SILENT REACTION -> LEO PUNCH-IN!
    s16e_wins = _split_window(t_tw5, t_rev1, [1.1, 0.85, 1.15])
    add_shot({
        "id": "S16e1_Leo_BringYouBack_CU",
        "start_s": s16e_wins[0][0],
        "end_s": s16e_wins[0][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "focus_bl": [BA_X - 0.65, BA_Y + 0.2, 1.48],
        "camera": {"mode": "closeup", "speaker_id": "leo", "listener_id": "kevin", "cam_side": -1, "lens_mm": 54, "punch_lens_mm": 62, "fstop": 2.0},
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X - 0.65, BA_Y + 0.2, BA_Z], "rot_z_deg": 86, "action": "act_talk_animated", "party_hat": "knit_beanie", "look_at_bl": [BA_X + 0.65, BA_Y + 0.2, 1.48], "face": {"brow": "sad", "lid": "open", "mouth": "frown", "speaking_role": "leo"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BA_X + 0.65, BA_Y + 0.2, BA_Z], "rot_z_deg": -86, "action": "act_idle_breathe", "held_prop": _pen_held("R"), "look_at_bl": [BA_X - 0.65, BA_Y + 0.2, 1.48], "face": {"brow": "sad", "lid": "open", "mouth": "closed"}},
        ],
    })
    add_shot({
        "id": "S16e2_Kevin_SilentHurt_OTS",
        "start_s": s16e_wins[1][0],
        "end_s": s16e_wins[1][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "focus_bl": [BA_X + 0.65, BA_Y + 0.2, 1.48],
        "camera": {"mode": "ots", "speaker_id": "kevin", "listener_id": "leo", "cam_side": -1, "lens_mm": 56, "fstop": 2.0},
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X - 0.65, BA_Y + 0.2, BA_Z], "rot_z_deg": 86, "action": "act_talk_animated", "party_hat": "knit_beanie", "look_at_bl": [BA_X + 0.65, BA_Y + 0.2, 1.48], "face": {"brow": "sad", "lid": "open", "mouth": "frown", "speaking_role": "leo"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BA_X + 0.65, BA_Y + 0.2, BA_Z], "rot_z_deg": -86, "action": "act_idle_breathe", "held_prop": _pen_held("R"), "look_at_bl": [BA_X - 0.65, BA_Y + 0.2, 1.48], "face": {"brow": "sad", "lid": "half_tired", "mouth": "frown"}},
        ],
    })
    add_shot({
        "id": "S16e3_Leo_Determined_Punch",
        "start_s": s16e_wins[2][0],
        "end_s": s16e_wins[2][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "focus_bl": [BA_X - 0.65, BA_Y + 0.2, 1.48],
        "camera": {"mode": "closeup", "speaker_id": "leo", "listener_id": "kevin", "cam_side": -1, "lens_mm": 60, "punch_lens_mm": 68, "fstop": 2.0},
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X - 0.65, BA_Y + 0.2, BA_Z], "rot_z_deg": 86, "action": "act_talk_animated", "party_hat": "knit_beanie", "look_at_bl": [BA_X + 0.65, BA_Y + 0.2, 1.48], "face": {"brow": "sad", "lid": "open", "mouth": "frown", "speaking_role": "leo"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BA_X + 0.65, BA_Y + 0.2, BA_Z], "rot_z_deg": -86, "action": "act_idle_breathe", "held_prop": _pen_held("R"), "look_at_bl": [BA_X - 0.65, BA_Y + 0.2, 1.48], "face": {"brow": "sad", "lid": "open", "mouth": "closed"}},
        ],
    })

    # S17a1-b2: THE REVEAL MONTAGE — 4 Rapid Heartbreaking Cuts (Grip Hand -> Tight Clasp -> Snap Wake -> Only Pen Left!)
    rev1_wins = _split_window(t_rev1, t_rev2, [1.0, 0.9, 0.95, 1.1])
    add_shot({
        "id": "S17a1_Reveal_GripHand_Profile",
        "start_s": rev1_wins[0][0],
        "end_s": rev1_wins[0][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "enable_falling_stars": True,
        "star_color": "#ffd478",
        "focus_bl": [BA_X, BA_Y + 0.2, 1.25],
        "camera": {"mode": "custom", "loc_bl": [BA_X - 0.35, 2.25, 1.22], "end_loc_bl": [BA_X + 0.25, 2.85, 1.26], "target_bl": [BA_X, BA_Y + 0.2, 1.22], "end_target_bl": [BA_X, BA_Y + 0.2, 1.25], "lens_mm": 38, "fstop": 2.2},
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X - 0.56, BA_Y + 0.24, BA_Z], "rot_z_deg": 90, "action": "act_point_accuse", "party_hat": "knit_beanie", "look_at_bl": [BA_X + 0.56, BA_Y + 0.2, 1.45], "face": {"brow": "sad", "lid": "closed_blink", "mouth": "frown"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BA_X + 0.56, BA_Y + 0.16, BA_Z], "rot_z_deg": -90, "action": "act_idle_breathe", "held_prop": _pen_held("R"), "look_at_bl": [BA_X - 0.56, BA_Y + 0.2, 1.45], "face": {"brow": "sad", "lid": "open", "mouth": "frown"}},
        ],
    })
    add_shot({
        "id": "S17a2_Reveal_HandsClasp_Tight",
        "start_s": rev1_wins[1][0],
        "end_s": rev1_wins[1][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "enable_falling_stars": True,
        "star_color": "#ffd478",
        "focus_bl": [BA_X, BA_Y + 0.2, 1.18],
        "camera": {"mode": "custom", "loc_bl": [BA_X + 0.35, 3.35, 1.20], "end_loc_bl": [BA_X - 0.25, 3.85, 1.18], "target_bl": [BA_X, BA_Y + 0.2, 1.18], "end_target_bl": [BA_X, BA_Y + 0.2, 1.18], "lens_mm": 54, "punch_lens_mm": 64, "fstop": 2.0, "shake_amp": 0.008},
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X - 0.54, BA_Y + 0.24, BA_Z], "rot_z_deg": 90, "action": "act_point_accuse", "party_hat": "knit_beanie", "look_at_bl": [BA_X + 0.54, BA_Y + 0.2, 1.45], "face": {"brow": "sad", "lid": "closed_blink", "mouth": "frown"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BA_X + 0.54, BA_Y + 0.16, BA_Z], "rot_z_deg": -90, "action": "act_point_accuse", "held_prop": _pen_held("R"), "look_at_bl": [BA_X - 0.54, BA_Y + 0.2, 1.45], "face": {"brow": "sad", "lid": "open", "mouth": "frown"}},
        ],
    })
    add_shot({
        "id": "S17b1_Reveal_SnapWake_Mono",
        "start_s": rev1_wins[2][0],
        "end_s": rev1_wins[2][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_eclipse",
        "world_desaturate": True,
        "focus_bl": [-2.25, 2.02, 1.48],
        "camera": {"mode": "custom", "loc_bl": [-2.65, 3.25, 1.50], "end_loc_bl": [-2.05, 3.05, 1.48], "target_bl": [-2.25, 2.02, 1.46], "end_target_bl": [-2.25, 2.02, 1.48], "lens_mm": 52, "punch_lens_mm": 62, "fstop": 2.0, "shake_amp": 0.010},
        "props": [{"id": "p400_rev0", "glb": "blue_pen_pile_400", "pos_bl": [-2.15, 2.55, 0.82], "scale": 0.95}],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 180, "action": "act_shock_recoil", "action_loop": False, "keep_color": True, "party_hat": "knit_beanie", "held_prop": _pen_held("R"), "look_at_bl": [-2.25, 3.0, 1.45], "face": {"brow": "shock", "lid": "open", "mouth": "O", "pupil": "tiny"}},
        ],
    })
    add_shot({
        "id": "S17b2_Reveal_OnlyPenLeft_Macro",
        "start_s": rev1_wins[3][0],
        "end_s": rev1_wins[3][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_eclipse",
        "world_desaturate": True,
        "focus_bl": [-2.25, 2.40, 1.15],
        "camera": {"mode": "custom", "loc_bl": [-1.35, 3.75, 1.32], "end_loc_bl": [-1.75, 3.35, 1.18], "target_bl": [-2.25, 2.40, 1.12], "end_target_bl": [-2.25, 2.48, 1.02], "lens_mm": 48, "punch_lens_mm": 56, "fstop": 2.0},
        "props": [{"id": "p400_rev1", "glb": "blue_pen_pile_400", "pos_bl": [-2.15, 2.55, 0.82], "scale": 0.95}],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 180, "action": "act_idle_breathe", "keep_color": True, "party_hat": "knit_beanie", "held_prop": _pen_held("R"), "look_at_bl": [-2.25, 2.55, 0.9], "face": {"brow": "sad", "lid": "half_tired", "mouth": "frown"}},
        ],
    })

    # S17c1-2: GUT-PUNCH 400 BLUE PENS = 400 TRIES! (High Crane -> Low Shock Push!)
    rev2_wins = _split_window(t_rev2, t_rev3, [1.15, 1.0])
    add_shot({
        "id": "S17c1_400Pens_Crane_Wide",
        "start_s": rev2_wins[0][0],
        "end_s": rev2_wins[0][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_eclipse",
        "world_desaturate": True,
        "enable_falling_stars": True,
        "star_color": "#58b8ff",
        "focus_bl": [-2.0, 2.55, 0.95],
        "camera": {"mode": "custom", "loc_bl": [-0.35, 4.45, 2.35], "end_loc_bl": [-1.25, 4.15, 1.65], "target_bl": [-2.05, 2.55, 0.92], "end_target_bl": [-2.15, 2.55, 0.95], "lens_mm": 30, "fstop": 2.4, "shake_amp": 0.012},
        "props": [
            {"id": "p400_c1", "glb": "blue_pen_pile_400", "pos_bl": [-2.15, 2.55, 0.82], "scale": 1.05},
            {"id": "p400_c2", "glb": "blue_pen_pile_400", "pos_bl": [-1.65, 3.05, 0.0], "rot_deg": [0, 0, 75], "scale": 1.2},
        ],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 180, "action": "act_facepalm_sigh", "keep_color": True, "party_hat": "knit_beanie", "face": {"brow": "sad", "lid": "closed_blink", "mouth": "frown"}},
        ],
    })
    add_shot({
        "id": "S17c2_400Pens_Leo_Breakdown",
        "start_s": rev2_wins[1][0],
        "end_s": rev2_wins[1][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_eclipse",
        "world_desaturate": True,
        "enable_falling_stars": True,
        "star_color": "#58b8ff",
        "focus_bl": [-2.25, 2.02, 1.35],
        "camera": {"mode": "custom", "loc_bl": [-2.95, 3.55, 1.15], "end_loc_bl": [-2.35, 3.15, 1.35], "target_bl": [-2.25, 2.02, 1.35], "end_target_bl": [-2.25, 2.02, 1.42], "lens_mm": 44, "punch_lens_mm": 54, "fstop": 2.0, "shake_amp": 0.010},
        "props": [
            {"id": "p400_c3", "glb": "blue_pen_pile_400", "pos_bl": [-2.15, 2.55, 0.82], "scale": 1.05},
        ],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 180, "action": "act_facepalm_sigh", "keep_color": True, "party_hat": "knit_beanie", "face": {"brow": "sad", "lid": "closed_blink", "mouth": "frown"}},
        ],
    })

    # S17d1-3: 6 Months Ago — 3 Stark Monochrome Beats (Empty Hall -> Folded Varsity Jacket -> Lone Blue Pen!)
    rev3_wins = _split_window(t_rev3, t_bye1, [1.1, 1.0, 1.1])
    add_shot({
        "id": "S17d1_SixMonthsAgo_WideHall",
        "start_s": rev3_wins[0][0],
        "end_s": rev3_wins[0][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_eclipse",
        "world_desaturate": True,
        "enable_falling_stars": True,
        "star_color": "#8cb8ff",
        "focus_bl": [-1.15, 2.25, 1.05],
        "camera": {"mode": "custom", "loc_bl": [1.55, 4.95, 1.95], "end_loc_bl": [0.35, 4.15, 1.55], "target_bl": [-1.15, 2.15, 1.05], "end_target_bl": [-1.15, 2.15, 0.98], "lens_mm": 30, "fstop": 2.6},
        "props": [
            {"id": "k_empty_pen1", "glb": "blue_pen_single", "pos_bl": [-1.15, 2.55, 0.84], "rot_deg": [90, 0, -18], "scale": 1.35},
            {"id": "k_empty_jacket1", "glb": "varsity_jacket_folded", "pos_bl": [-1.15, 2.05, 0.52], "rot_deg": [0, 0, 14], "scale": 0.95},
        ],
        "actors": [],
    })
    add_shot({
        "id": "S17d2_EmptySeat_VarsityJacket",
        "start_s": rev3_wins[1][0],
        "end_s": rev3_wins[1][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_eclipse",
        "world_desaturate": True,
        "enable_falling_stars": True,
        "star_color": "#8cb8ff",
        "focus_bl": [-1.15, 2.05, 0.65],
        "camera": {"mode": "custom", "loc_bl": [-0.35, 3.25, 1.05], "end_loc_bl": [-0.75, 2.85, 0.90], "target_bl": [-1.15, 2.05, 0.62], "end_target_bl": [-1.15, 2.05, 0.60], "lens_mm": 44, "punch_lens_mm": 52, "fstop": 2.1},
        "props": [
            {"id": "k_empty_jacket2", "glb": "varsity_jacket_folded", "pos_bl": [-1.15, 2.05, 0.52], "rot_deg": [0, 0, 14], "scale": 0.95},
        ],
        "actors": [],
    })
    add_shot({
        "id": "S17d3_EmptyDesk_LoneBluePen",
        "start_s": rev3_wins[2][0],
        "end_s": rev3_wins[2][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_eclipse",
        "world_desaturate": True,
        "enable_falling_stars": True,
        "star_color": "#8cb8ff",
        "focus_bl": [-1.15, 2.55, 0.86],
        "camera": {"mode": "custom", "loc_bl": [-1.75, 3.45, 1.18], "end_loc_bl": [-1.25, 3.25, 1.08], "target_bl": [-1.15, 2.55, 0.85], "end_target_bl": [-1.15, 2.55, 0.85], "lens_mm": 52, "punch_lens_mm": 64, "fstop": 2.0},
        "props": [
            {"id": "k_empty_pen3", "glb": "blue_pen_single", "pos_bl": [-1.15, 2.55, 0.84], "rot_deg": [90, 0, -18], "scale": 1.45},
            {"id": "k_empty_jacket3", "glb": "varsity_jacket_folded", "pos_bl": [-1.15, 2.05, 0.52], "rot_deg": [0, 0, 14], "scale": 0.95},
        ],
        "actors": [],
    })

    # S18a1-3: KEVIN GENTLE GOODBYE (3 Alternating Reaction Shots!)
    bye1_wins = _split_window(t_bye1, t_bye2, [1.1, 0.9, 1.15])
    add_shot({
        "id": "S18a1_Kevin_GentleOTS",
        "start_s": bye1_wins[0][0],
        "end_s": bye1_wins[0][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "enable_falling_stars": True,
        "star_color": "#ffdf88",
        "focus_bl": [BA_X + 0.52, BA_Y + 0.16, 1.48],
        "camera": {"mode": "ots", "speaker_id": "kevin", "listener_id": "leo", "cam_side": -1, "lens_mm": 50, "fstop": 2.1},
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X - 0.52, BA_Y + 0.24, BA_Z], "rot_z_deg": 90, "action": "act_idle_breathe", "party_hat": "knit_beanie", "look_at_bl": [BA_X + 0.52, BA_Y + 0.16, 1.48], "face": {"brow": "sad", "lid": "open", "mouth": "frown"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BA_X + 0.52, BA_Y + 0.16, BA_Z], "rot_z_deg": -90, "action": "act_talk_animated", "look_at_bl": [BA_X - 0.52, BA_Y + 0.24, 1.48], "face": {"brow": "sad", "lid": "open", "mouth": "frown", "speaking_role": "kevin"}},
        ],
    })
    add_shot({
        "id": "S18a2_Leo_TearingUp_Reaction",
        "start_s": bye1_wins[1][0],
        "end_s": bye1_wins[1][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "enable_falling_stars": True,
        "star_color": "#ffdf88",
        "focus_bl": [BA_X - 0.52, BA_Y + 0.24, 1.48],
        "camera": {"mode": "closeup", "speaker_id": "leo", "listener_id": "kevin", "cam_side": -1, "lens_mm": 58, "punch_lens_mm": 66, "fstop": 2.0},
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X - 0.52, BA_Y + 0.24, BA_Z], "rot_z_deg": 90, "action": "act_idle_breathe", "party_hat": "knit_beanie", "look_at_bl": [BA_X + 0.52, BA_Y + 0.16, 1.48], "face": {"brow": "sad", "lid": "half_tired", "mouth": "frown"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BA_X + 0.52, BA_Y + 0.16, BA_Z], "rot_z_deg": -90, "action": "act_talk_animated", "look_at_bl": [BA_X - 0.52, BA_Y + 0.24, 1.48], "face": {"brow": "sad", "lid": "happy_crescent", "mouth": "smile", "speaking_role": "kevin"}},
        ],
    })
    add_shot({
        "id": "S18a3_Kevin_SayGoodbye_Smile",
        "start_s": bye1_wins[2][0],
        "end_s": bye1_wins[2][1],
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "enable_falling_stars": True,
        "star_color": "#ffdf88",
        "focus_bl": [BA_X + 0.52, BA_Y + 0.16, 1.48],
        "camera": {"mode": "closeup", "speaker_id": "kevin", "listener_id": "leo", "cam_side": -1, "lens_mm": 56, "punch_lens_mm": 64, "fstop": 2.0},
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X - 0.52, BA_Y + 0.24, BA_Z], "rot_z_deg": 90, "action": "act_idle_breathe", "party_hat": "knit_beanie", "look_at_bl": [BA_X + 0.52, BA_Y + 0.16, 1.48], "face": {"brow": "sad", "lid": "open", "mouth": "frown"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BA_X + 0.52, BA_Y + 0.16, BA_Z], "rot_z_deg": -90, "action": "act_talk_animated", "look_at_bl": [BA_X - 0.52, BA_Y + 0.24, 1.48], "face": {"brow": "sad", "lid": "happy_crescent", "mouth": "smile", "speaking_role": "kevin", "fx": "gold_glow", "fx_strength": 0.45}},
        ],
    })

    # S18b: LEO WHISPERS CALLBACK JOKE ("Đố mày... cây bút nào hay bỏ cuộc nhất?")
    add_shot({
        "id": "S18b_Leo_CallbackJoke_CU",
        "start_s": t_bye2,
        "end_s": t_bye3,
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "enable_falling_stars": True,
        "star_color": "#ffdf88",
        "focus_bl": [BA_X - 0.52, BA_Y + 0.24, 1.48],
        "camera": {"mode": "closeup", "speaker_id": "leo", "listener_id": "kevin", "cam_side": -1, "lens_mm": 56, "punch_lens_mm": 64, "fstop": 2.0},
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X - 0.52, BA_Y + 0.24, BA_Z], "rot_z_deg": 90, "action": "act_idle_breathe", "party_hat": "knit_beanie", "look_at_bl": [BA_X + 0.52, BA_Y + 0.16, 1.48], "face": {"brow": "sad", "lid": "half_smug", "mouth": "smirk", "speaking_role": "leo"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BA_X + 0.52, BA_Y + 0.16, BA_Z], "rot_z_deg": -90, "action": "act_idle_breathe", "look_at_bl": [BA_X - 0.52, BA_Y + 0.24, 1.48], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
        ],
    })

    # S18c1 + S18c2: 🔥 EMOTIONAL CLIMAX — KEVIN LAUGHS ("Cây bút hết mực!") -> MILLISECOND-EXACT FINAL DAP-UP!
    # `act_dap_up` palm slap lands at `u = 0.46 * 1.6s = 0.736s` into the shot -> start S18c2 at EXACTLY `t_dap - 0.736`!
    t_dap_shot_start = round(max(t_bye3 + 0.35, t_dap - 0.736), 3)
    add_shot({
        "id": "S18c1_Kevin_Punchline_Smile",
        "start_s": t_bye3,
        "end_s": t_dap_shot_start,
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "enable_falling_stars": True,
        "star_color": "#ffe078",
        "focus_bl": [BA_X + 0.52, BA_Y + 0.16, 1.48],
        "camera": {"mode": "closeup", "speaker_id": "kevin", "listener_id": "leo", "cam_side": -1, "lens_mm": 54, "punch_lens_mm": 64, "fstop": 2.0},
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X - 0.52, BA_Y + 0.24, BA_Z], "rot_z_deg": 90, "action": "act_idle_breathe", "party_hat": "knit_beanie", "look_at_bl": [BA_X + 0.52, BA_Y + 0.16, 1.48], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BA_X + 0.52, BA_Y + 0.16, BA_Z], "rot_z_deg": -90, "action": "act_talk_animated", "look_at_bl": [BA_X - 0.52, BA_Y + 0.24, 1.48], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile", "speaking_role": "kevin", "fx": "gold_glow", "fx_strength": 0.75}},
        ],
    })
    add_shot({
        "id": "S18c2_Farewell_DapUp_GoldenLightBend",
        "start_s": t_dap_shot_start,
        "end_s": t_act6,
        "zone_glb": "campus_full",
        "mood": "filmic_twilight",
        "enable_falling_stars": True,
        "star_color": "#ffe078",
        "focus_bl": [BA_X, BA_Y + 0.2, 1.22],
        "camera": {
            "mode": "custom",
            "loc_bl": [BA_X - 0.45, 1.95, 1.20],
            "end_loc_bl": [BA_X + 0.45, 2.35, 1.32],
            "target_bl": [BA_X, BA_Y + 0.2, 1.18],
            "end_target_bl": [BA_X, BA_Y + 0.2, 1.24],
            "lens_mm": 38,
            "punch_lens_mm": 46,
            "fstop": 2.2,
            "shake_amp": 0.016,
        },
        "string_lights": BLOCK_A_LIGHTS,
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X - 0.52, BA_Y + 0.24, BA_Z], "rot_z_deg": 90, "action": "act_dap_up", "action_loop": False, "phase_offset_s": 0.0, "party_hat": "knit_beanie", "look_at_bl": [BA_X + 0.52, BA_Y + 0.16, 1.48], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
            {"id": "kevin", "preset": "marcus", "pos_bl": [BA_X + 0.52, BA_Y + 0.16, BA_Z], "rot_z_deg": -90, "action": "act_dap_up", "action_loop": False, "phase_offset_s": 0.0, "look_at_bl": [BA_X - 0.52, BA_Y + 0.24, 1.48], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile", "fx": "gold_glow", "fx_strength": 0.90}},
        ],
        "vfx": [
            {"id": "arc_bye", "kind": "slash_arc", "pos_bl": [BA_X, BA_Y + 0.2, 1.18], "start_s": round(t_dap, 3), "duration_s": 1.45, "scale": 1.32, "color": "#ffd447", "secondary_color": "#48e2ff"},
            {"id": "spk_bye", "kind": "spark_burst", "pos_bl": [BA_X, BA_Y + 0.2, 1.18], "start_s": round(t_dap, 3), "duration_s": 1.15, "scale": 1.25, "color": "#ffdf78"},
            {"id": "flsh_bye", "kind": "impact_flash", "start_s": round(t_dap, 3), "duration_s": 0.35, "color": "#fff4cc"},
        ],
    })

    # =========================================================================
    # ACT 6: SUNLIT MORNING HEALING FINALE (11 FULL-COLOR DYNAMIC CUTS!)
    # =========================================================================
    t_end2 = c_start("c38_end2") - 0.05
    t_end3 = c_start("c39_end3") - 0.05
    t_end4 = c_start("c40_end4") - 0.05

    # S19a1-2: Leo wakes up in warm sunlit lecture hall -> Golden color sweeps back!
    e1_wins = _split_window(t_act6, t_end2, [1.0, 1.2])
    add_shot({
        "id": "S19a1_Sunlit_EyesOpen_CU",
        "start_s": e1_wins[0][0],
        "end_s": e1_wins[0][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_daylight",
        "focus_bl": [-2.25, 2.02, 1.48],
        "camera": {"mode": "custom", "loc_bl": [-1.85, 3.25, 1.50], "end_loc_bl": [-2.25, 3.05, 1.48], "target_bl": [-2.25, 2.02, 1.46], "end_target_bl": [-2.25, 2.02, 1.48], "lens_mm": 50, "fstop": 2.0},
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 180, "action": "act_idle_breathe", "party_hat": "knit_beanie", "look_at_bl": [-2.25, 3.1, 1.48], "face": {"brow": "shock", "lid": "open", "mouth": "O", "speaking_role": "leo"}},
        ],
    })
    add_shot({
        "id": "S19a2_Sunlit_Hall_ColorRestored",
        "start_s": e1_wins[1][0],
        "end_s": e1_wins[1][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_daylight",
        "focus_bl": [-2.25, 2.02, 1.35],
        "camera": {"mode": "custom", "loc_bl": [-0.75, 4.15, 1.65], "end_loc_bl": [-1.45, 3.65, 1.42], "target_bl": [-2.25, 2.15, 1.25], "end_target_bl": [-2.25, 2.15, 1.28], "lens_mm": 34, "fstop": 2.4},
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 180, "action": "act_talk_animated", "party_hat": "knit_beanie", "look_at_bl": [-2.25, 2.55, 1.0], "face": {"brow": "happy", "lid": "open", "mouth": "smile", "speaking_role": "leo"}},
        ],
    })

    # S19b1-2: Macro on Kevin's Folded Varsity Jacket -> Warm push-in on Leo hugging it!
    e2_wins = _split_window(t_end2, t_end3, [1.0, 1.15])
    add_shot({
        "id": "S19b1_VarsityJacket_Desk_Macro",
        "start_s": e2_wins[0][0],
        "end_s": e2_wins[0][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_daylight",
        "focus_bl": [-2.25, 2.55, 0.90],
        "camera": {"mode": "custom", "loc_bl": [-1.65, 3.55, 1.25], "end_loc_bl": [-2.05, 3.30, 1.15], "target_bl": [-2.25, 2.55, 0.88], "end_target_bl": [-2.25, 2.55, 0.90], "lens_mm": 50, "punch_lens_mm": 58, "fstop": 2.0},
        "props": [{"id": "jkt_desk1", "glb": "varsity_jacket_folded", "pos_bl": [-2.25, 2.55, 0.83], "rot_deg": [0, 0, -14], "scale": 1.15}],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 180, "action": "act_idle_breathe", "party_hat": "knit_beanie", "look_at_bl": [-2.25, 2.55, 0.9], "face": {"brow": "sad", "lid": "happy_crescent", "mouth": "smile"}},
        ],
    })
    add_shot({
        "id": "S19b2_Leo_HoldingJacket_Smile",
        "start_s": e2_wins[1][0],
        "end_s": e2_wins[1][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_daylight",
        "focus_bl": [-2.25, 2.15, 1.32],
        "camera": {"mode": "custom", "loc_bl": [-2.85, 3.55, 1.44], "end_loc_bl": [-2.25, 3.25, 1.38], "target_bl": [-2.25, 2.15, 1.30], "end_target_bl": [-2.25, 2.15, 1.38], "lens_mm": 46, "fstop": 2.1},
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [-2.25, 2.02, 0.0], "rot_z_deg": 180, "action": "act_idle_breathe", "party_hat": "knit_beanie", "held_prop": _jacket_held(), "look_at_bl": [-2.25, 3.2, 1.4], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile", "speaking_role": "leo"}},
        ],
    })

    # S19c1-3: Placing 400 blue pens neatly on Kevin's seat -> Keeping 1 single blue pen -> Final warm look!
    e3_wins = _split_window(t_end3, t_end4, [1.1, 1.0, 1.0])
    add_shot({
        "id": "S19c1_Place400Pens_Wide",
        "start_s": e3_wins[0][0],
        "end_s": e3_wins[0][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_daylight",
        "focus_bl": [-1.45, 2.45, 1.12],
        "camera": {"mode": "custom", "loc_bl": [0.35, 4.35, 1.65], "end_loc_bl": [-0.55, 3.95, 1.48], "target_bl": [-1.45, 2.45, 1.05], "end_target_bl": [-1.35, 2.45, 1.08], "lens_mm": 34, "fstop": 2.4},
        "props": [{"id": "p400_neat1", "glb": "blue_pen_pile_400", "pos_bl": [-1.15, 2.55, 0.82], "scale": 0.90}],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [-2.15, 2.02, 0.0], "rot_z_deg": 145, "action": "act_smug_lean", "party_hat": "knit_beanie", "held_prop": _pen_held("R"), "look_at_bl": [-1.15, 2.55, 1.0], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
        ],
    })
    add_shot({
        "id": "S19c2_KeepOneBluePen_Macro",
        "start_s": e3_wins[1][0],
        "end_s": e3_wins[1][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_daylight",
        "focus_bl": [-1.95, 2.25, 1.20],
        "camera": {"mode": "custom", "loc_bl": [-1.25, 3.35, 1.28], "end_loc_bl": [-1.55, 3.15, 1.22], "target_bl": [-2.05, 2.15, 1.22], "end_target_bl": [-2.05, 2.15, 1.26], "lens_mm": 50, "punch_lens_mm": 58, "fstop": 2.0},
        "props": [{"id": "p400_neat2", "glb": "blue_pen_pile_400", "pos_bl": [-1.15, 2.55, 0.82], "scale": 0.90}],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [-2.15, 2.02, 0.0], "rot_z_deg": 160, "action": "act_point_accuse", "party_hat": "knit_beanie", "held_prop": _pen_held("R"), "look_at_bl": [-1.15, 2.55, 1.0], "face": {"brow": "happy", "lid": "open", "mouth": "smile"}},
        ],
    })
    add_shot({
        "id": "S19c3_Leo_FinalLookBack",
        "start_s": e3_wins[2][0],
        "end_s": e3_wins[2][1],
        "zone_glb": "stage_lecture_hall_v3",
        "mood": "filmic_daylight",
        "focus_bl": [-2.15, 2.02, 1.46],
        "camera": {"mode": "custom", "loc_bl": [-2.65, 3.35, 1.50], "end_loc_bl": [-2.15, 3.15, 1.48], "target_bl": [-2.15, 2.02, 1.46], "end_target_bl": [-2.15, 2.02, 1.48], "lens_mm": 52, "fstop": 2.0},
        "props": [{"id": "p400_neat3", "glb": "blue_pen_pile_400", "pos_bl": [-1.15, 2.55, 0.82], "scale": 0.90}],
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [-2.15, 2.02, 0.0], "rot_z_deg": 170, "action": "act_idle_breathe", "party_hat": "knit_beanie", "held_prop": _pen_held("R"), "look_at_bl": [-1.15, 2.55, 1.1], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile", "speaking_role": "leo"}},
        ],
    })

    # S20a1-3 + S20b: GRAND SUNLIT GRADUATION WALK PAST "I ❤️ HCMUE" & BLOCK A WITH MILO + SOARING AERIAL PULL-BACK!
    end4_wins = _split_window(t_end4, total_s, [1.05, 1.0, 0.95, 1.55])
    add_shot({
        "id": "S20a1_Sunlit_Walk_IHeartHCMUE",
        "start_s": end4_wins[0][0],
        "end_s": end4_wins[0][1],
        "zone_glb": "campus_full",
        "mood": "filmic_daylight",
        "focus_bl": [IH_X, IH_Y + 0.4, 1.48],
        "camera": {
            "mode": "custom",
            "loc_bl": [IH_X - 1.6, 2.45, 1.62],
            "end_loc_bl": [IH_X + 0.2, 2.25, 1.72],
            "target_bl": [IH_X, IH_Y + 2.2, 1.48],
            "end_target_bl": [IH_X, IH_Y + 1.8, 1.52],
            "lens_mm": 26,
            "fstop": 2.8,
        },
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [IH_X - 0.45, IH_Y + 0.6, IH_Z], "end_pos_bl": [IH_X - 0.45, IH_Y - 0.4, IH_Z], "rot_z_deg": 0, "action": "act_pocket_cool_walk", "party_hat": "knit_beanie", "held_prop": _pen_held("R"), "look_at_bl": [IH_X, 1.5, 1.5], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
            {"id": "milo_end", "preset": "milo", "pos_bl": [IH_X + 0.55, IH_Y + 0.45, IH_Z], "end_pos_bl": [IH_X + 0.55, IH_Y - 0.55, IH_Z], "rot_z_deg": 0, "action": "cat_trot", "party_hat": "party_hat_mini_gold"},
        ],
    })
    add_shot({
        "id": "S20a2_Sunlit_Walk_BlockA_SideTrack",
        "start_s": end4_wins[1][0],
        "end_s": end4_wins[1][1],
        "zone_glb": "campus_full",
        "mood": "filmic_daylight",
        "focus_bl": [BA_X, 4.6, 1.32],
        "camera": {
            "mode": "custom",
            "loc_bl": [BA_X + 2.6, 3.8, 1.30],
            "end_loc_bl": [BA_X + 2.2, 2.2, 1.35],
            "target_bl": [BA_X + 0.2, 5.4, 1.28],
            "end_target_bl": [BA_X + 0.2, 4.0, 1.32],
            "lens_mm": 36,
            "fstop": 2.4,
        },
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X, 5.4, BA_Z], "end_pos_bl": [BA_X, 3.8, BA_Z], "rot_z_deg": 0, "action": "act_pocket_cool_walk", "party_hat": "knit_beanie", "held_prop": _pen_held("R"), "look_at_bl": [BA_X, 0.5, 1.5], "face": {"brow": "happy", "lid": "open", "mouth": "smile"}},
            {"id": "milo_end", "preset": "milo", "pos_bl": [BA_X + 0.85, 5.2, BA_Z], "end_pos_bl": [BA_X + 0.85, 3.6, BA_Z], "rot_z_deg": 0, "action": "cat_trot", "party_hat": "party_hat_mini_gold"},
        ],
    })
    add_shot({
        "id": "S20a3_Leo_Milo_SmileCU",
        "start_s": end4_wins[2][0],
        "end_s": end4_wins[2][1],
        "zone_glb": "campus_full",
        "mood": "filmic_daylight",
        "focus_bl": [BA_X, 3.6, 1.46],
        "camera": {
            "mode": "custom",
            "loc_bl": [BA_X - 0.55, 1.55, 1.48],
            "end_loc_bl": [BA_X + 0.25, 1.45, 1.50],
            "target_bl": [BA_X, 3.8, 1.46],
            "end_target_bl": [BA_X, 3.2, 1.48],
            "lens_mm": 48,
            "punch_lens_mm": 56,
            "fstop": 2.0,
        },
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X, 3.8, BA_Z], "end_pos_bl": [BA_X, 3.0, BA_Z], "rot_z_deg": 0, "action": "act_pocket_cool_walk", "party_hat": "knit_beanie", "held_prop": _pen_held("R"), "look_at_bl": [BA_X, 1.2, 1.5], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile", "speaking_role": "leo"}},
            {"id": "milo_end", "preset": "milo", "pos_bl": [BA_X + 0.85, 3.6, BA_Z], "end_pos_bl": [BA_X + 0.85, 2.8, BA_Z], "rot_z_deg": 0, "action": "cat_trot", "party_hat": "party_hat_mini_gold"},
        ],
    })
    add_shot({
        "id": "S20b_Finale_Aerial_HCMUE_Soar",
        "start_s": end4_wins[3][0],
        "end_s": end4_wins[3][1],
        "zone_glb": "campus_full",
        "mood": "filmic_daylight",
        "focus_bl": [BA_X, 2.8, 1.35],
        "camera": {
            "mode": "aerial_dive",
            "loc_bl": [BA_X + 0.4, 1.35, 1.55],
            "end_loc_bl": [62.0, -14.0, 18.5],
            "target_bl": [BA_X, 3.0, 1.35],
            "end_target_bl": [BA_X, 6.5, 2.2],
            "lens_mm": 28,
            "fstop": 3.5,
        },
        "actors": [
            {"id": "leo", "preset": "leo", "pos_bl": [BA_X, 3.0, BA_Z], "end_pos_bl": [BA_X, 1.8, BA_Z], "rot_z_deg": 0, "action": "act_pocket_cool_walk", "party_hat": "knit_beanie", "held_prop": _pen_held("R"), "look_at_bl": [BA_X, -2.0, 1.6], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
            {"id": "milo_end", "preset": "milo", "pos_bl": [BA_X + 0.85, 2.8, BA_Z], "end_pos_bl": [BA_X + 0.85, 1.6, BA_Z], "rot_z_deg": 0, "action": "cat_trot", "party_hat": "party_hat_mini_gold"},
        ],
    })

    timeline = {
        "episode_id": "ep05_400_blue_pens",
        "title": "Ở Ngôi Trường Này — 400 Cây Bút Bi Xanh (HCMUE-in-3D)",
        "preset": "cinema_v4_tactile",
        "fps": fps,
        "duration_s": total_s,
        "total_frames": int(round(total_s * fps)),
        "width": 1080,
        "height": 1920,
        "audioSrc": "three_studio/ep05_mix_master.wav",
        "channelHandle": "@longme179",
        "showWatermark": True,
        "enableN8AO": True,
        "enableDOF": True,
        "cues": cues,
        "visemes": audio["visemes"],
        "shots": shots,
    }
    OUT_TIMELINE.write_text(json.dumps(timeline, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[EP05 TIMELINE DONE] {len(shots)} ultra-dynamic moving shots | {total_s:.2f}s ({timeline['total_frames']}f @ {fps}fps) -> {OUT_TIMELINE}")
    return timeline


if __name__ == "__main__":
    build_ep05_timeline()
