"""
VF Studio V3.4 (Aura Cinema) Declarative Timeline Builder for Episode 04:
"In This School, The Aura Stone Measures Every Student... Mine Broke It"
(`school04_campus_aura`, 16 dynamic shots @ 30fps, 1080x1920).

Signature Features:
  - 100% Uncut HCMUE Campus (`campus_full.glb`) — wide aerial establishing + 52m overhead explosion!
  - True 3D Selective-Color Monochrome Time-Freeze (`world_desaturate: true`, ONLY Leo + Milo vivid!)
  - Crimson Red + Obsidian Black Signature Aura (`crimson_glow` eyes, void `aura_pillar`, 95m `aura_shockwave` domes, falling crimson stars in `filmic_eclipse` sky!)
  - 2-4 frame Anime Impact Silhouette Flash (`impact_silhouette`) + Dual-Hierarchy captions (`whisper` / `shout` / `*KEYWORD*`)
  - 5.6-second pure-visual Overhead Full-Campus Explosion synced to INTERWORLD - METAMORPHOSIS Phonk Drop!
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[5]
EP_DIR = REPO_ROOT / "episodes" / "school04_campus_aura"
BUILD_DIR = EP_DIR / "build"
MANIFEST_PATH = BUILD_DIR / "audio_manifest.json"
OUT_TIMELINE = BUILD_DIR / "three_timeline.json"
PUB_AUDIO_DIR = REPO_ROOT / "packages" / "engine" / "public" / "three_studio"

# Center of HCMUE Block A Courtyard Plaza directly in front of the grand red-carpet stairs!
OB_X, OB_Y = 76.5, 6.2


def _crowd_plaza(frozen: bool = False, shock: bool = False, bow: bool = False) -> list[dict[str, Any]]:
    act = "act_bow_kneel" if bow else ("act_shock_recoil" if shock else "act_idle_breathe")
    spd = 0.0 if frozen else 1.0
    ph = 0.35 if frozen else 0.0
    face_shock = {"brow": "shock", "lid": "open", "mouth": "O", "pupil": "tiny", "fx": "sweat", "fx_strength": 0.9}
    face_idle = {"brow": "happy", "lid": "open", "mouth": "smile"}
    f = face_shock if (shock or bow) else face_idle
    loop_flag = not (shock or bow)
    return [
        {"id": "cr_l1", "preset": "marcus", "pos_bl": [73.4, 5.6, 0.0], "rot_z_deg": -72, "action": act, "action_loop": loop_flag, "action_speed": spd, "phase_offset_s": ph + 0.1, "look_at_bl": [OB_X, OB_Y, 1.5], "face": f},
        {"id": "cr_r1", "preset": "maya", "pos_bl": [79.6, 5.6, 0.0], "rot_z_deg": 72, "action": act, "action_loop": loop_flag, "action_speed": spd, "phase_offset_s": ph + 0.3, "look_at_bl": [OB_X, OB_Y, 1.5], "face": f},
        {"id": "cr_l2", "preset": "maya", "pos_bl": [73.8, 3.8, 0.0], "rot_z_deg": -48, "action": act, "action_loop": loop_flag, "action_speed": spd, "phase_offset_s": ph + 0.5, "look_at_bl": [OB_X, OB_Y, 1.5], "face": f},
        {"id": "cr_r2", "preset": "chef_sam", "pos_bl": [79.2, 3.8, 0.0], "rot_z_deg": 48, "action": act, "action_loop": loop_flag, "action_speed": spd, "phase_offset_s": ph + 0.7, "look_at_bl": [OB_X, OB_Y, 1.5], "face": f},
        {"id": "cr_b1", "preset": "marcus", "pos_bl": [74.6, 8.2, 0.0], "rot_z_deg": -20, "action": act, "action_loop": loop_flag, "action_speed": spd, "phase_offset_s": ph + 0.2, "look_at_bl": [OB_X, OB_Y, 1.5], "face": f},
        {"id": "cr_b2", "preset": "maya", "pos_bl": [78.4, 8.2, 0.0], "rot_z_deg": 20, "action": act, "action_loop": loop_flag, "action_speed": spd, "phase_offset_s": ph + 0.4, "look_at_bl": [OB_X, OB_Y, 1.5], "face": f},
    ]


def build_ep04_timeline() -> dict[str, Any]:
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Run audio_school04.py first! Missing: {MANIFEST_PATH}")

    audio = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    cues: list[dict[str, Any]] = audio["cues"]
    cmap = {c["id"]: c for c in cues}
    anchors = audio["anchors"]
    total_s = float(audio["duration_s"])
    fps = int(audio.get("fps", 30))

    PUB_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(Path(audio["mix_master"]), PUB_AUDIO_DIR / "school04_mix_master.wav")

    # Exact audio-anchored shot boundaries (0.000ms drift!)
    t_s01_end = cmap["c02_kevin_green"]["start"] - 0.08
    t_s02_end = cmap["c03_linda_sparks"]["start"] - 0.08
    t_s03_end = cmap["c04_victor_gold"]["start"] - 0.08
    t_s04_end = cmap["c05_prof_strongest"]["start"] - 0.06
    t_s05_end = cmap["c07_my_turn"]["start"] - 0.08
    t_s06_end = cmap["c08_crowd_laugh"]["start"] - 0.06
    t_s07a_end = cmap["c10_leo_whisper"]["start"] - 0.06
    t_s07b_end = cmap["c11_walked_away"]["start"] - 0.06
    t_s08_end = anchors["t_crack_impact"] - 0.04
    t_s09_end = cmap["c14_color_drained"]["start"] - 0.06
    t_s10_end = anchors["t_overhead_drop"]
    t_s11_end = cmap["c15_noon_black"]["start"] - 0.05
    t_s12_end = cmap["c16_cold_liner"]["start"] - 0.06
    t_s13_end = cmap["c17_milo_boss"]["start"] - 0.06
    t_s14_end = cmap["c18_prof_shock"]["start"] - 0.06
    t_s15a_end = cmap["c19_portal_twist"]["start"] - 0.06
    t_s15b_end = cmap["c20_huss_end"]["start"] - 0.06

    ob_intact = {"id": "obelisk", "glb": "aura_obelisk_intact", "pos_bl": [OB_X, OB_Y, 0.0]}
    ob_cracked = {"id": "obelisk_crk", "glb": "aura_obelisk_cracked", "pos_bl": [OB_X, OB_Y, 0.0]}

    shots: list[dict[str, Any]] = [
        # S01: WIDE FULL-CAMPUS AERIAL ESTABLISHING DIVE -> HCMUE Block A Plaza & Aura Stone!
        {
            "id": "S01_FullCampus_Aerial_Hook",
            "start_s": 0.0,
            "end_s": round(t_s01_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "top_badge": "MY AURA BROKE THE STONE",
            "focus_bl": [OB_X, OB_Y, 1.8],
            "camera": {
                "mode": "aerial_dive",
                "loc_bl": [48.0, -24.0, 26.0],
                "end_loc_bl": [73.5, -1.6, 3.4],
                "target_bl": [OB_X, OB_Y + 2.0, 2.0],
                "end_target_bl": [OB_X, OB_Y, 1.5],
                "lens_mm": 24,
                "fstop": 3.5,
            },
            "props": [ob_intact],
            "actors": [
                {"id": "leo", "preset": "leo", "pos_bl": [74.6, 2.4, 0.0], "rot_z_deg": -155, "action": "act_idle_breathe", "party_hat": "knit_beanie", "look_at_bl": [OB_X, OB_Y, 1.6], "face": {"brow": "deadpan", "lid": "half_smug", "mouth": "closed", "speaking_role": "leo"}},
                {"id": "prof", "preset": "mr_cole", "pos_bl": [78.4, 6.4, 0.0], "rot_z_deg": 45, "action": "act_lecture_strict", "look_at_bl": [OB_X, 3.0, 1.5], "face": {"brow": "neutral", "lid": "open", "mouth": "closed"}},
                *_crowd_plaza(False, False),
            ],
        },

        # S02: Beat 1 — Kevin touches Aura Stone -> EMERALD GREEN AURA PILLAR!
        {
            "id": "S02_Kevin_Green_Aura",
            "start_s": round(t_s01_end, 3),
            "end_s": round(t_s02_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [OB_X, OB_Y - 0.6, 1.6],
            "camera": {
                "mode": "custom",
                "loc_bl": [74.8, 0.8, 1.55],
                "end_loc_bl": [75.2, 1.4, 1.65],
                "target_bl": [OB_X, OB_Y - 0.4, 1.6],
                "end_target_bl": [OB_X, OB_Y - 0.4, 1.9],
                "lens_mm": 30,
                "fstop": 2.8,
            },
            "props": [ob_intact],
            "actors": [
                {"id": "kevin", "preset": "marcus", "pos_bl": [OB_X, OB_Y - 1.15, 0.0], "rot_z_deg": 180, "action": "act_point_accuse", "action_speed": 0.9, "look_at_bl": [OB_X, OB_Y, 1.5], "face": {"brow": "happy", "lid": "happy_crescent", "mouth": "smile"}},
                {"id": "prof", "preset": "mr_cole", "pos_bl": [78.4, 6.4, 0.0], "rot_z_deg": 55, "action": "act_idle_breathe", "look_at_bl": [OB_X, OB_Y - 1.0, 1.5], "face": {"brow": "neutral", "lid": "open", "mouth": "closed"}},
                *_crowd_plaza(False, False),
            ],
            "vfx": [
                {"id": "grn_beam", "kind": "aura_pillar", "pos_bl": [OB_X, OB_Y - 0.4, 0.0], "start_s": round(t_s01_end + 0.5, 3), "duration_s": 4.2, "scale": 0.85, "color": "#4df578"},
                {"id": "grn_arc", "kind": "slash_arc", "pos_bl": [OB_X, OB_Y - 0.5, 1.4], "start_s": round(t_s01_end + 0.52, 3), "duration_s": 0.95, "scale": 0.95, "color": "#4df578", "secondary_color": "#48e2ff"},
                {"id": "grn_spk", "kind": "spark_burst", "pos_bl": [OB_X, OB_Y - 0.5, 1.4], "start_s": round(t_s01_end + 0.55, 3), "duration_s": 0.65, "scale": 1.0, "color": "#4df578"},
            ],
        },

        # S03: Beat 2 — Linda touches Aura Stone -> ELECTRIC PINK-CYAN SPARKS!
        {
            "id": "S03_Linda_Sparks_Aura",
            "start_s": round(t_s02_end, 3),
            "end_s": round(t_s03_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [OB_X, OB_Y - 0.6, 1.6],
            "camera": {
                "mode": "custom",
                "loc_bl": [78.4, 1.0, 1.55],
                "end_loc_bl": [77.8, 1.6, 1.7],
                "target_bl": [OB_X, OB_Y - 0.4, 1.6],
                "end_target_bl": [OB_X, OB_Y - 0.4, 1.95],
                "lens_mm": 30,
                "fstop": 2.8,
            },
            "props": [ob_intact],
            "actors": [
                {"id": "linda", "preset": "maya", "pos_bl": [OB_X, OB_Y - 1.15, 0.0], "rot_z_deg": 180, "action": "act_point_accuse", "action_speed": 1.0, "look_at_bl": [OB_X, OB_Y, 1.5], "face": {"brow": "happy", "lid": "open", "mouth": "smile"}},
                {"id": "prof", "preset": "mr_cole", "pos_bl": [78.4, 6.4, 0.0], "rot_z_deg": 55, "action": "act_talk_animated", "look_at_bl": [OB_X, OB_Y - 1.0, 1.5], "face": {"brow": "happy", "lid": "open", "mouth": "smile"}},
                *_crowd_plaza(False, False),
            ],
            "vfx": [
                {"id": "pnk_beam", "kind": "aura_pillar", "pos_bl": [OB_X, OB_Y - 0.4, 0.0], "start_s": round(t_s02_end + 0.4, 3), "duration_s": 4.2, "scale": 1.0, "color": "#ff5cc8"},
                {"id": "pnk_arc", "kind": "slash_arc", "pos_bl": [OB_X, OB_Y - 0.6, 1.5], "start_s": round(t_s02_end + 0.5, 3), "duration_s": 1.15, "scale": 1.35, "color": "#48e2ff", "secondary_color": "#ff5cc8"},
                {"id": "pnk_spk", "kind": "spark_burst", "pos_bl": [OB_X, OB_Y - 0.5, 1.5], "start_s": round(t_s02_end + 0.5, 3), "duration_s": 0.75, "scale": 1.25, "color": "#ff5cc8"},
            ],
        },

        # S04: Beat 3 — Victor (Gold Crown!) unleashes COLOSSAL GOLDEN AURA TALLER THAN BLOCK A!
        {
            "id": "S04_Victor_Giant_Gold_Aura",
            "start_s": round(t_s03_end, 3),
            "end_s": round(t_s04_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [OB_X, OB_Y, 2.2],
            "camera": {
                "mode": "custom",
                "loc_bl": [76.5, 1.45, 0.92],
                "end_loc_bl": [76.5, 1.25, 1.18],
                "target_bl": [OB_X, OB_Y, 2.2],
                "end_target_bl": [OB_X, OB_Y, 6.4],
                "lens_mm": 22,
                "fstop": 3.0,
                "shake_amp": 0.018,
            },
            "props": [ob_intact],
            "actors": [
                {"id": "victor", "preset": "chef_sam", "pos_bl": [OB_X, OB_Y - 1.25, 0.0], "rot_z_deg": 180, "action": "act_victory_groove", "party_hat": "gold_crown", "face": {"brow": "smug", "lid": "half_smug", "mouth": "smirk", "fx": "gold_glow", "fx_strength": 0.75}},
                {"id": "prof", "preset": "mr_cole", "pos_bl": [78.6, 6.4, 0.0], "rot_z_deg": 40, "action": "act_shock_recoil", "action_loop": False, "look_at_bl": [OB_X, OB_Y, 4.5], "face": {"brow": "shock", "lid": "open", "mouth": "O"}},
                *_crowd_plaza(False, True),
            ],
            "vfx": [
                {"id": "gld_beam", "kind": "aura_pillar", "pos_bl": [OB_X, OB_Y - 0.2, 0.0], "start_s": round(t_s03_end + 0.3, 3), "duration_s": 5.5, "scale": 1.65, "color": "#ffd447"},
                {"id": "gld_arc", "kind": "slash_arc", "pos_bl": [OB_X, OB_Y - 0.2, 1.8], "start_s": round(t_s03_end + 0.34, 3), "duration_s": 1.35, "scale": 1.55, "color": "#ffd447", "secondary_color": "#fff4b0"},
                {"id": "gld_flsh", "kind": "impact_flash", "start_s": round(t_s03_end + 0.35, 3), "duration_s": 0.25, "color": "#FFE066"},
                {"id": "gld_spk", "kind": "spark_burst", "pos_bl": [OB_X, OB_Y - 0.2, 1.8], "start_s": round(t_s03_end + 0.35, 3), "duration_s": 0.85, "scale": 1.5, "color": "#ffd447"},
            ],
        },

        # S05: Prof Cole shouts "STRONGEST AURA IN 100 SEMESTERS!" + Victor smugly bows twice
        {
            "id": "S05_Prof_Proclaims_Victor_Bows",
            "start_s": round(t_s04_end, 3),
            "end_s": round(t_s05_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [77.6, 5.4, 1.45],
            "camera": {
                "mode": "custom",
                "loc_bl": [75.8, 1.8, 1.55],
                "end_loc_bl": [76.4, 2.2, 1.52],
                "target_bl": [77.4, 5.6, 1.48],
                "end_target_bl": [77.2, 5.4, 1.45],
                "lens_mm": 38,
                "fstop": 2.4,
            },
            "props": [ob_intact],
            "actors": [
                {"id": "victor", "preset": "chef_sam", "pos_bl": [OB_X - 0.3, OB_Y - 1.4, 0.0], "rot_z_deg": 12, "action": "act_smug_lean", "party_hat": "gold_crown", "look_at_bl": [76.2, 1.8, 1.5], "face": {"brow": "smug", "lid": "half_smug", "mouth": "smirk"}},
                {"id": "prof", "preset": "mr_cole", "pos_bl": [78.3, 6.0, 0.0], "rot_z_deg": 24, "action": "act_point_accuse", "look_at_bl": [76.2, 1.8, 1.5], "face": {"brow": "happy", "lid": "open", "mouth": "A", "speaking_role": "professor"}},
            ],
            "vfx": [
                {"id": "gld_beam2", "kind": "aura_pillar", "pos_bl": [OB_X, OB_Y, 0.0], "start_s": round(t_s04_end, 3), "duration_s": round(t_s05_end - t_s04_end, 3), "scale": 1.35, "color": "#ffd447"},
            ],
        },

        # S06: Leo walks calmly up to Aura Stone -> touches it -> NOTHING HAPPENS ("0.0 AURA?!")
        {
            "id": "S06_Leo_WalksUp_ZeroAura",
            "start_s": round(t_s05_end, 3),
            "end_s": round(t_s06_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [OB_X, 4.6, 1.4],
            "camera": {
                "mode": "custom",
                "loc_bl": [74.2, 1.2, 1.55],
                "end_loc_bl": [74.8, 2.4, 1.48],
                "target_bl": [OB_X, 5.2, 1.35],
                "end_target_bl": [OB_X, 5.6, 1.45],
                "lens_mm": 34,
                "fstop": 2.6,
            },
            "props": [ob_intact],
            "actors": [
                {"id": "leo", "preset": "leo", "pos_bl": [OB_X, 2.6, 0.0], "end_pos_bl": [OB_X, OB_Y - 1.15, 0.0], "rot_z_deg": 180, "action": "act_walk_natural", "party_hat": "knit_beanie", "look_at_bl": [OB_X, OB_Y, 1.45], "face": {"brow": "deadpan", "lid": "half_smug", "mouth": "closed", "speaking_role": "leo"}},
                {"id": "victor", "preset": "chef_sam", "pos_bl": [78.4, 5.2, 0.0], "rot_z_deg": 65, "action": "act_smug_lean", "party_hat": "gold_crown", "look_at_bl": [OB_X, 5.0, 1.4], "face": {"brow": "smug", "lid": "half_smug", "mouth": "smirk"}},
                *_crowd_plaza(False, False),
            ],
            "vfx": [
                {"id": "zero_pop", "kind": "aura_zero", "pos_bl": [OB_X, OB_Y - 0.5, 2.45], "start_s": round(cmap["c07_my_turn"]["end"] - 0.35, 3), "duration_s": 1.6, "scale": 1.05, "color": "#ff4a58"},
            ],
        },

        # S07a: Whole Campus Laughs + Victor yells "SHOW US YOUR AURA, KID!" (180-deg OTS!)
        {
            "id": "S07a_Victor_Laugh_Taunt_OTS",
            "start_s": round(t_s06_end, 3),
            "end_s": round(t_s07a_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_daylight",
            "focus_bl": [78.2, 5.0, 1.48],
            "camera": {
                "mode": "ots",
                "speaker_id": "victor",
                "listener_id": "leo",
                "cam_side": -1,
                "lens_mm": 50,
                "fstop": 2.1,
            },
            "props": [ob_intact],
            "actors": [
                {"id": "leo", "preset": "leo", "pos_bl": [76.2, 4.9, 0.0], "rot_z_deg": 86, "action": "act_idle_breathe", "party_hat": "knit_beanie", "look_at_bl": [78.2, 5.0, 1.48], "face": {"brow": "deadpan", "lid": "half_smug", "mouth": "closed"}},
                {"id": "victor", "preset": "chef_sam", "pos_bl": [78.2, 5.0, 0.0], "rot_z_deg": -86, "action": "act_point_accuse", "action_speed": 1.15, "party_hat": "gold_crown", "look_at_bl": [76.2, 4.9, 1.48], "face": {"brow": "smug", "lid": "open", "mouth": "A", "speaking_role": "victor"}},
                *_crowd_plaza(False, False),
            ],
        },

        # S07b: Reverse Close-Up on Deadpan Leo (64mm f/2.0) — Quiet Serif Whisper: "You don't want to see it."
        {
            "id": "S07b_Leo_Whisper_CU",
            "start_s": round(t_s07a_end, 3),
            "end_s": round(t_s07b_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_twilight",
            "focus_bl": [76.2, 4.9, 1.48],
            "camera": {
                "mode": "closeup",
                "speaker_id": "leo",
                "listener_id": "victor",
                "cam_side": -1,
                "lens_mm": 64,
                "fstop": 2.0,
            },
            "props": [ob_intact],
            "actors": [
                {"id": "leo", "preset": "leo", "pos_bl": [76.2, 4.9, 0.0], "rot_z_deg": 86, "action": "act_smug_lean", "party_hat": "knit_beanie", "look_at_bl": [78.2, 5.0, 1.48], "face": {"brow": "deadpan", "lid": "half_smug", "mouth": "smirk", "speaking_role": "leo"}},
                {"id": "victor", "preset": "chef_sam", "pos_bl": [78.2, 5.0, 0.0], "rot_z_deg": -86, "action": "act_idle_breathe", "party_hat": "gold_crown", "look_at_bl": [76.2, 4.9, 1.48], "face": {"brow": "smug", "lid": "open", "mouth": "smile"}},
            ],
        },

        # S08: Leo shrugs & walks calmly away -> TOTAL DEAD SILENCE ("Then every sound on campus stopped.")
        {
            "id": "S08_WalkAway_DeadSilence",
            "start_s": round(t_s07b_end, 3),
            "end_s": round(t_s08_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_twilight",
            "focus_bl": [OB_X, 3.6, 1.4],
            "camera": {
                "mode": "custom",
                "loc_bl": [74.6, 1.45, 1.58],
                "end_loc_bl": [74.3, 1.25, 1.50],
                "target_bl": [OB_X, 4.8, 1.45],
                "end_target_bl": [OB_X, 4.2, 1.48],
                "lens_mm": 28,
                "fstop": 2.6,
            },
            "props": [ob_intact],
            "actors": [
                {"id": "leo", "preset": "leo", "pos_bl": [OB_X, 4.8, 0.0], "end_pos_bl": [OB_X, 2.2, 0.0], "rot_z_deg": 0, "action": "act_pocket_cool_walk", "party_hat": "knit_beanie", "look_at_bl": [OB_X, -2.0, 1.4], "face": {"brow": "deadpan", "lid": "half_smug", "mouth": "closed", "speaking_role": "leo"}},
                {"id": "victor", "preset": "chef_sam", "pos_bl": [78.4, 5.4, 0.0], "rot_z_deg": 25, "action": "act_idle_breathe", "party_hat": "gold_crown", "look_at_bl": [OB_X, 3.0, 1.4], "face": {"brow": "worried", "lid": "open", "mouth": "closed"}},
                *_crowd_plaza(False, False),
            ],
        },

        # S09: OBELISK CRACKS STRAIGHT IN TWO! -> 3-Frame Anime Impact Silhouette Flash!
        {
            "id": "S09_Obelisk_Crack_ImpactSilhouette",
            "start_s": round(t_s08_end, 3),
            "end_s": round(t_s09_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_dark_academia",
            "focus_bl": [OB_X, OB_Y, 1.85],
            "camera": {
                "mode": "custom",
                "loc_bl": [OB_X, 1.8, 1.55],
                "end_loc_bl": [OB_X, 2.4, 1.72],
                "target_bl": [OB_X, OB_Y, 1.75],
                "end_target_bl": [OB_X, OB_Y, 1.95],
                "lens_mm": 34,
                "punch_lens_mm": 44,
                "fstop": 2.6,
                "shake_amp": 0.042,
            },
            "props": [ob_cracked],
            "actors": [
                {"id": "victor", "preset": "chef_sam", "pos_bl": [78.6, 5.8, 0.0], "rot_z_deg": 55, "action": "act_shock_recoil", "action_loop": False, "party_hat": "gold_crown", "look_at_bl": [OB_X, OB_Y, 1.8], "face": {"brow": "shock", "lid": "open", "mouth": "O", "pupil": "tiny", "fx": "sweat", "fx_strength": 1.0}},
                *_crowd_plaza(False, True),
            ],
            "vfx": [
                {"id": "sil_crack", "kind": "impact_silhouette", "start_s": anchors["t_crack_impact"], "duration_s": 0.14, "color": "#ff3858"},
                {"id": "spk_crack", "kind": "spark_burst", "pos_bl": [OB_X, OB_Y, 1.9], "start_s": anchors["t_crack_impact"], "duration_s": 0.85, "scale": 1.6, "color": "#ff1e3c"},
                {"id": "arc_crack", "kind": "slash_arc", "pos_bl": [OB_X, OB_Y, 1.8], "start_s": anchors["t_crack_impact"] + 0.04, "duration_s": 1.35, "scale": 1.65, "color": "#ff1e3c", "secondary_color": "#ffd447"},
            ],
        },

        # S10: TRUE 3D SELECTIVE-COLOR TIME-FREEZE — World turns B&W, ONLY Leo vivid + CRIMSON-BLACK EYES!
        {
            "id": "S10_SelectiveColor_CrimsonEyes_CU",
            "start_s": round(t_s09_end, 3),
            "end_s": round(t_s10_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_eclipse",
            "world_desaturate": True,
            "enable_falling_stars": True,
            "star_color": "#ff2a48",
            "focus_bl": [OB_X, 2.2, 1.48],
            "camera": {
                "mode": "custom",
                "loc_bl": [75.9, 1.25, 1.50],
                "end_loc_bl": [76.2, 1.35, 1.48],
                "target_bl": [OB_X, 2.8, 1.48],
                "end_target_bl": [OB_X, 2.8, 1.50],
                "lens_mm": 44,
                "fstop": 2.0,
            },
            "props": [ob_cracked],
            "actors": [
                {"id": "leo", "preset": "leo", "pos_bl": [OB_X, 2.8, 0.0], "rot_z_deg": -10, "action": "act_smug_lean", "keep_color": True, "party_hat": "knit_beanie", "look_at_bl": [76.0, 1.2, 1.5], "face": {"brow": "deadpan", "lid": "open", "mouth": "smirk", "fx": "crimson_glow", "fx_strength": 1.0, "speaking_role": "leo"}},
                {"id": "victor_frz", "preset": "chef_sam", "pos_bl": [78.4, 5.4, 0.0], "rot_z_deg": 35, "action": "act_shock_recoil", "action_loop": False, "action_speed": 0.0, "phase_offset_s": 0.45, "party_hat": "gold_crown", "face": {"brow": "shock", "lid": "open", "mouth": "O", "pupil": "tiny"}},
                *_crowd_plaza(True, True),
            ],
        },

        # S11: 🔥 SHOWSTOPPER — OVERHEAD FULL-CAMPUS CRIMSON-BLACK AURA EXPLOSION! (Z=8m -> 74m + PHONK DROP!)
        {
            "id": "S11_Overhead_FullCampus_Aura_Explosion",
            "start_s": round(t_s10_end, 3),
            "end_s": round(t_s11_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_eclipse",
            "world_desaturate": True,
            "enable_falling_stars": True,
            "star_color": "#ff2a48",
            "fog_density": 0.0065,
            "focus_bl": [OB_X, OB_Y, 1.5],
            "camera": {
                "mode": "aerial_dive",
                "loc_bl": [OB_X, 1.8, 8.0],
                "end_loc_bl": [42.0, -34.0, 74.0],
                "target_bl": [OB_X, OB_Y, 1.2],
                "end_target_bl": [68.0, 18.0, 2.0],
                "lens_mm": 22,
                "fstop": 4.0,
                "shake_amp": 0.032,
            },
            "props": [ob_cracked],
            "actors": [
                {"id": "leo", "preset": "leo", "pos_bl": [OB_X, 2.8, 0.0], "rot_z_deg": 0, "action": "act_aura_charge", "keep_color": True, "party_hat": "knit_beanie", "face": {"brow": "angry", "lid": "open", "mouth": "smirk", "fx": "crimson_glow", "fx_strength": 1.0}},
                {"id": "victor_frz", "preset": "chef_sam", "pos_bl": [78.8, 5.4, 0.0], "rot_z_deg": 35, "action": "act_shock_recoil", "action_loop": False, "action_speed": 0.0, "phase_offset_s": 0.45, "party_hat": "gold_crown", "face": {"brow": "shock", "lid": "open", "mouth": "O", "pupil": "tiny"}},
                *_crowd_plaza(True, True),
            ],
            "vfx": [
                # 3-frame Anime Impact Silhouette right on the Phonk Bass Drop!
                {"id": "sil_drop", "kind": "impact_silhouette", "start_s": round(t_s10_end, 3), "duration_s": 0.14, "color": "#ff2a48"},
                {"id": "flsh_drop", "kind": "impact_flash", "start_s": round(t_s10_end + 0.12, 3), "duration_s": 0.35, "color": "#ff1e3c"},
                # Colossal Crimson-Gold Light-Bending Shockwave & Razor Plasma Crescents on Drop!
                {"id": "arc_drop", "kind": "slash_arc", "pos_bl": [OB_X, OB_Y, 2.2], "start_s": round(t_s10_end + 0.05, 3), "duration_s": 1.85, "scale": 3.2, "color": "#ff1e3c", "secondary_color": "#ffdf5c"},
                # Colossal Crimson-Black Void Sky Pillar soaring 44m past the drone!
                {"id": "void_pillar", "kind": "aura_pillar", "pos_bl": [OB_X, OB_Y, 0.0], "start_s": round(t_s10_end, 3), "duration_s": round(t_s11_end - t_s10_end + 0.2, 3), "scale": 2.35, "color": "#ff1e3c", "secondary_color": "#050106"},
                # Primary & Secondary 120m Expanding Full-Campus Shockwave Domes covering ALL HCMUE blocks!
                {"id": "sw_wave1", "kind": "aura_shockwave", "pos_bl": [OB_X, OB_Y, 0.0], "start_s": round(t_s10_end + 0.05, 3), "duration_s": 3.5, "scale": 1.65, "color": "#ff1e3c", "secondary_color": "#080108"},
                {"id": "sw_wave2", "kind": "aura_shockwave", "pos_bl": [OB_X, OB_Y, 0.0], "start_s": round(t_s10_end + 1.80, 3), "duration_s": 3.5, "scale": 1.45, "color": "#ff3858", "secondary_color": "#050106"},
                {"id": "spd_drop", "kind": "speedlines", "start_s": round(t_s10_end + 0.12, 3), "duration_s": 0.95},
            ],
        },

        # S12: Eclipse Campus Courtyard Ground Sweep — Crimson Falling Stars & Frozen Crowd (INSIDE PLAZA!)
        {
            "id": "S12_Eclipse_Courtyard_CrimsonSky",
            "start_s": round(t_s11_end, 3),
            "end_s": round(t_s12_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_eclipse",
            "world_desaturate": True,
            "enable_falling_stars": True,
            "star_color": "#ff2a48",
            "focus_bl": [OB_X, 3.0, 1.4],
            "camera": {
                "mode": "custom",
                "loc_bl": [74.1, 1.35, 1.42],
                "end_loc_bl": [78.6, 1.45, 1.48],
                "target_bl": [OB_X, 3.8, 1.5],
                "end_target_bl": [OB_X, 3.8, 1.55],
                "lens_mm": 26,
                "fstop": 2.8,
            },
            "props": [ob_cracked],
            "actors": [
                {"id": "leo", "preset": "leo", "pos_bl": [OB_X, 2.8, 0.0], "rot_z_deg": 0, "action": "act_aura_charge", "keep_color": True, "party_hat": "knit_beanie", "look_at_bl": [OB_X, -2.0, 1.4], "face": {"brow": "deadpan", "lid": "open", "mouth": "smirk", "fx": "crimson_glow", "fx_strength": 1.0, "speaking_role": "leo"}},
                {"id": "victor_frz", "preset": "chef_sam", "pos_bl": [78.6, 5.4, 0.0], "rot_z_deg": 35, "action": "act_bow_kneel", "action_loop": False, "party_hat": "gold_crown", "face": {"brow": "shock", "lid": "open", "mouth": "O", "pupil": "tiny"}},
                *_crowd_plaza(False, False, bow=True),
            ],
            "vfx": [
                {"id": "void_pillar2", "kind": "aura_pillar", "pos_bl": [OB_X, OB_Y, 0.0], "start_s": round(t_s11_end, 3), "duration_s": round(t_s12_end - t_s11_end, 3), "scale": 1.35, "color": "#ff1e3c", "secondary_color": "#050106"},
            ],
        },

        # S13: Cold One-Liner Close-Up ("Your aura shows off. *Mine* doesn't have to.")
        {
            "id": "S13_Cold_OneLiner_CU",
            "start_s": round(t_s12_end, 3),
            "end_s": round(t_s13_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_eclipse",
            "world_desaturate": True,
            "enable_falling_stars": True,
            "star_color": "#ff2a48",
            "focus_bl": [OB_X, 2.8, 1.48],
            "camera": {
                "mode": "custom",
                "loc_bl": [77.1, 0.75, 1.52],
                "end_loc_bl": [76.9, 1.05, 1.50],
                "target_bl": [OB_X, 2.8, 1.48],
                "end_target_bl": [OB_X, 2.8, 1.50],
                "lens_mm": 58,
                "fstop": 2.0,
            },
            "props": [ob_cracked],
            "actors": [
                {"id": "leo", "preset": "leo", "pos_bl": [OB_X, 2.8, 0.0], "rot_z_deg": 12, "action": "act_smug_lean", "keep_color": True, "party_hat": "knit_beanie", "look_at_bl": [77.0, 0.8, 1.52], "face": {"brow": "deadpan", "lid": "half_smug", "mouth": "smirk", "fx": "crimson_glow", "fx_strength": 1.0, "speaking_role": "leo"}},
            ],
            "vfx": [
                {"id": "void_pillar3", "kind": "aura_pillar", "pos_bl": [OB_X, OB_Y, 0.0], "start_s": round(t_s12_end, 3), "duration_s": round(t_s13_end - t_s12_end, 3), "scale": 1.25, "color": "#ff1e3c", "secondary_color": "#050106"},
            ],
        },

        # S14: MILO BOSS CAT CAMEO! Perched majestically on the shattered obelisk plinth in full color!
        {
            "id": "S14_Milo_Boss_Obelisk_Cameo",
            "start_s": round(t_s13_end, 3),
            "end_s": round(t_s14_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_eclipse",
            "world_desaturate": True,
            "enable_falling_stars": True,
            "star_color": "#ff2a48",
            "focus_bl": [OB_X, OB_Y - 0.55, 0.95],
            "camera": {
                "mode": "custom",
                "loc_bl": [OB_X - 0.4, 3.0, 1.25],
                "end_loc_bl": [OB_X + 0.3, 3.6, 1.15],
                "target_bl": [OB_X, OB_Y - 0.5, 0.95],
                "end_target_bl": [OB_X, OB_Y - 0.5, 0.90],
                "lens_mm": 40,
                "fstop": 2.4,
            },
            "props": [ob_cracked],
            "actors": [
                {"id": "milo", "preset": "milo", "pos_bl": [OB_X, OB_Y - 0.58, 0.44], "rot_z_deg": 0, "action": "cat_boss_loaf", "action_speed": 1.0, "keep_color": True, "party_hat": "party_hat_mini_gold"},
            ],
            "vfx": [
                {"id": "void_milo", "kind": "aura_pillar", "pos_bl": [OB_X, OB_Y, 0.0], "start_s": round(t_s13_end, 3), "duration_s": round(t_s14_end - t_s13_end, 3), "scale": 1.2, "color": "#ff1e3c", "secondary_color": "#050106"},
                {"id": "spk_milo", "kind": "spark_burst", "pos_bl": [OB_X, OB_Y - 0.5, 0.85], "start_s": round(t_s13_end + 0.35, 3), "duration_s": 0.75, "scale": 1.1, "color": "#ff2a48"},
            ],
        },

        # S15a: 180-deg OTS — Professor Cole trembling: "HOW IS YOUR AURA STRONGER THAN THE DEAN?!"
        {
            "id": "S15a_Prof_Shocked_OTS",
            "start_s": round(t_s14_end, 3),
            "end_s": round(t_s15a_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_dusk",
            "focus_bl": [78.0, 3.2, 1.48],
            "camera": {
                "mode": "ots",
                "speaker_id": "prof",
                "listener_id": "leo",
                "cam_side": -1,
                "lens_mm": 52,
                "fstop": 2.1,
            },
            "props": [ob_cracked],
            "actors": [
                {"id": "leo", "preset": "leo", "pos_bl": [76.2, 3.0, 0.0], "rot_z_deg": 84, "action": "act_smug_lean", "party_hat": "knit_beanie", "look_at_bl": [78.0, 3.2, 1.48], "face": {"brow": "smug", "lid": "half_smug", "mouth": "smirk"}},
                {"id": "prof", "preset": "mr_cole", "pos_bl": [78.0, 3.2, 0.0], "rot_z_deg": -84, "action": "act_shock_recoil", "action_loop": False, "look_at_bl": [76.2, 3.0, 1.48], "face": {"brow": "shock", "lid": "open", "mouth": "O", "pupil": "tiny", "fx": "sweat", "fx_strength": 1.0, "speaking_role": "professor"}},
            ],
        },

        # S15b: Reverse Close-Up — Leo drops Option A Portal-Crash Twist!
        {
            "id": "S15b_Leo_Portal_Twist_CU",
            "start_s": round(t_s15a_end, 3),
            "end_s": round(t_s15b_end, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_dusk",
            "focus_bl": [76.2, 3.0, 1.48],
            "camera": {
                "mode": "closeup",
                "speaker_id": "leo",
                "listener_id": "prof",
                "cam_side": -1,
                "lens_mm": 62,
                "fstop": 2.0,
            },
            "props": [ob_cracked],
            "actors": [
                {"id": "leo", "preset": "leo", "pos_bl": [76.2, 3.0, 0.0], "rot_z_deg": 84, "action": "act_talk_animated", "party_hat": "knit_beanie", "look_at_bl": [78.0, 3.2, 1.48], "face": {"brow": "smug", "lid": "half_smug", "mouth": "smirk", "fx": "crimson_glow", "fx_strength": 0.65, "speaking_role": "leo"}},
                {"id": "prof", "preset": "mr_cole", "pos_bl": [78.0, 3.2, 0.0], "rot_z_deg": -84, "action": "act_idle_breathe", "look_at_bl": [76.2, 3.0, 1.48], "face": {"brow": "shock", "lid": "open", "mouth": "O"}},
            ],
        },

        # S16: FINALE — Leo + Milo HUSS! HUSS! HUSS! in front of Crimson-Black Aura Pillar & Shook Campus!
        {
            "id": "S16_Finale_Leo_Milo_HUSS",
            "start_s": round(t_s15b_end, 3),
            "end_s": round(total_s, 3),
            "zone_glb": "campus_full",
            "mood": "filmic_eclipse",
            "enable_falling_stars": True,
            "star_color": "#ff2a48",
            "focus_bl": [OB_X, 3.4, 1.35],
            "camera": {
                "mode": "custom",
                "loc_bl": [OB_X, 1.28, 1.18],
                "end_loc_bl": [OB_X, 1.55, 1.30],
                "target_bl": [OB_X, 3.8, 1.35],
                "end_target_bl": [OB_X, 3.8, 1.45],
                "lens_mm": 26,
                "fstop": 2.6,
                "shake_amp": 0.025,
            },
            "props": [ob_cracked],
            "actors": [
                {"id": "leo", "preset": "leo", "pos_bl": [OB_X - 0.25, 3.8, 0.0], "rot_z_deg": 0, "action": "act_dance_disco_point", "action_speed": 1.35, "keep_color": True, "party_hat": "knit_beanie", "look_at_bl": [OB_X, 1.2, 1.25], "face": {"brow": "smug", "lid": "half_smug", "mouth": "smirk", "fx": "crimson_glow", "fx_strength": 1.0}},
                {"id": "milo", "preset": "milo", "pos_bl": [OB_X + 0.65, 3.7, 0.0], "rot_z_deg": -15, "action": "cat_beg_paw", "action_speed": 1.45, "keep_color": True, "party_hat": "party_hat_mini_gold"},
                {"id": "victor_end", "preset": "chef_sam", "pos_bl": [78.6, 5.4, 0.0], "rot_z_deg": 35, "action": "act_bow_kneel", "action_loop": False, "party_hat": "gold_crown", "face": {"brow": "shock", "lid": "open", "mouth": "O", "pupil": "tiny", "fx": "sweat", "fx_strength": 1.0}},
                *_crowd_plaza(False, False, bow=True),
            ],
            "vfx": [
                {"id": "void_end", "kind": "aura_pillar", "pos_bl": [OB_X, OB_Y, 0.0], "start_s": round(t_s15b_end, 3), "duration_s": round(total_s - t_s15b_end, 3), "scale": 1.65, "color": "#ff1e3c", "secondary_color": "#050106"},
                {"id": "arc_end", "kind": "slash_arc", "pos_bl": [OB_X, 3.8, 1.35], "start_s": cmap["c20_huss_end"]["start"], "duration_s": 1.35, "scale": 1.45, "color": "#ff1e3c", "secondary_color": "#ffd447"},
                {"id": "huss_end", "kind": "huss", "pos_bl": [OB_X, 3.8, 2.25], "start_s": cmap["c20_huss_end"]["start"], "duration_s": 1.25, "scale": 1.15},
                {"id": "spk_end", "kind": "spark_burst", "pos_bl": [OB_X, 3.8, 1.5], "start_s": cmap["c20_huss_end"]["start"], "duration_s": 0.70, "scale": 1.35, "color": "#ff2a48"},
                {"id": "flsh_end", "kind": "impact_flash", "start_s": cmap["c20_huss_end"]["start"], "duration_s": 0.24, "color": "#ff3858"},
                {"id": "spd_end", "kind": "speedlines", "start_s": cmap["c20_huss_end"]["start"], "duration_s": 1.25},
            ],
        },
    ]

    timeline = {
        "episode_id": "school04_campus_aura",
        "title": "In This School, The Aura Stone Measures Every Student... Mine Broke It",
        "fps": fps,
        "duration_s": total_s,
        "total_frames": int(round(total_s * fps)),
        "width": 1080,
        "height": 1920,
        "audioSrc": "three_studio/school04_mix_master.wav",
        "channelHandle": "@longme179",
        "showWatermark": True,
        "enableN8AO": True,
        "enableDOF": True,
        # Hide captions cleanly during the 5.6s pure-visual Overhead Full-Campus Explosion!
        "silent_caption_windows": [[round(t_s10_end, 3), round(t_s11_end, 3)]],
        "cues": cues,
        "visemes": audio["visemes"],
        "shots": shots,
    }
    OUT_TIMELINE.write_text(json.dumps(timeline, indent=2), encoding="utf-8")
    print(f"[Ep04 Timeline DONE] {len(shots)} shots, {total_s:.2f}s ({timeline['total_frames']}f @ {fps}fps) -> {OUT_TIMELINE}")
    return timeline


if __name__ == "__main__":
    build_ep04_timeline()
