"""
Episode 02 ("In this school..." Series): "EVERYBODY PARTIES EXCEPT ME"
(`school02_everybody_parties`, ~81.4s / 1955 frames @ 24fps)

100% STUDIO V2 GOLDEN STANDARD IMPLEMENTATION (`docs/GOLDEN_STANDARD_STUDIO_V2.md`):
  - Color Grading (`color_grading.py`): AgX High Contrast + Blender 5.2 Fast GI AO
    + 3.5:1-5:1 Filmic Lighting + FilmicGradeComp compositor (ZERO flat Log!)
  - 4-Layer Facial Rig (`facial_rig.py`): 39 RGBA layers, audio-driven visemes,
    automatic natural blinking, anime sweat/blush, & UV-tracking eye pupils
  - Natural Look-At (`characters.py:aim_character_gaze`): Neck 35% + Head 65% + Eyes
    tracking scene partners/hoop/Milo/windows (NEVER double-staring at camera!)
  - 180-deg Cinematography (`directing.py`): Partner-first staging, order-invariant
    shot_profile_90 / shot_ots / shot_closeup / shot_prop_insert with Thin-Lens DOF
  - Hybrid Animation (`motion_mixer.py` + `actions_lib.blend`): Direct Blender 5.2
    slotted-action sampling of 6 real CMU BVH Mocap clips + 12 Snappy Bezier Actions
    + 4 Cat Actions + Episode 02 custom basketball/guitar/push-up choreography!
  - Stylized VFX & Camera FX (`vfx_lib.py` + `camera_fx.py`): "HUSS!" popups,
    3D slash arcs, dust & gold particle bursts, impact flash, speedlines, shake & whip-pan!
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import bpy
from mathutils import Vector

from vf_pipeline.campus_studio.characters import (
    aim_character_gaze,
    build_campus_cat,
    build_humanoid_cast,
    set_character_face,
)
from vf_pipeline.campus_studio.color_grading import (
    apply_filmic_eevee_settings,
    apply_filmic_lighting,
)
from vf_pipeline.campus_studio.directing import (
    aim_camera_at,
    apply_shot,
    compute_dialogue_staging,
    shot_closeup,
    shot_ots,
    shot_profile_90,
    shot_prop_insert,
)
from vf_pipeline.campus_studio.facial_rig import (
    natural_blink_lid,
    update_4layer_face,
)
from vf_pipeline.campus_studio.motion_mixer import load_action_from_lib
from vf_pipeline.campus_studio.props import build_kebab_skewer
from vf_pipeline.campus_studio.props_ep02 import (
    EP02_TEX_DIR,
    attach_prop_to_bone,
    build_banner_3d,
    build_basketball,
    build_birthday_cake,
    build_disco_rig,
    build_dj_deck,
    build_electric_guitar,
    build_exercise_mat,
    build_lit_window_grid,
    build_party_balloons,
    build_party_hat,
    build_punching_bag,
    build_round_party_table,
    build_scoreboard_3d,
    build_string_lights,
    build_wooden_bench,
)
from vf_pipeline.campus_studio.stages import (
    ground_z_at,
    load_campus_world,
)
from vf_pipeline.campus_studio.vfx_lib import (
    VFX_TEX_DIR,
    spawn_comic_popup,
    spawn_impact_flash,
    spawn_particle_burst,
    spawn_slash_arc_3d,
    spawn_speedlines_overlay,
)

REPO_ROOT = Path(__file__).resolve().parents[5]
EP_DIR = REPO_ROOT / "episodes" / "school02_everybody_parties"
BUILD_DIR = EP_DIR / "build"
FRAMES_DIR = BUILD_DIR / "frames"
SCOUT_DIR = BUILD_DIR / "scout"
ARTIFACT_DIR = Path("/home/kimhoanglong/.gemini/antigravity/brain/b0ff2c25-1932-45cd-994e-4d27145fe35b")


# ---------------------------------------------------------------------------
# Math & Camera Helpers
# ---------------------------------------------------------------------------
def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def smoothstep(x: float) -> float:
    u = clamp01(x)
    return u * u * (3.0 - 2.0 * u)


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * clamp01(u)


def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], u: float) -> tuple[float, float, float]:
    k = clamp01(u)
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k)


def face_toward_deg(src_xy: tuple[float, float], dst_xy: tuple[float, float]) -> float:
    dx = dst_xy[0] - src_xy[0]
    dy = dst_xy[1] - src_xy[1]
    return math.degrees(math.atan2(dx, -dy))


def set_tree_visible(obj: bpy.types.Object, visible: bool) -> None:
    obj.hide_render = not visible
    obj.hide_viewport = not visible
    for ch in obj.children_recursive:
        ch.hide_render = not visible
        ch.hide_viewport = not visible


# ---------------------------------------------------------------------------
# Deterministic Blender 5.2 Slotted-Action Sampler (`actions_lib.blend`)
# ---------------------------------------------------------------------------
_ACTION_CACHE: dict[str, tuple[float, float, list[tuple[str, str, int, Any]]]] = {}


def _get_compiled_action(action_name: str):
    if action_name in _ACTION_CACHE:
        return _ACTION_CACHE[action_name]
    act = load_action_from_lib(action_name)
    f0, f1 = float(act.frame_range[0]), float(act.frame_range[1])
    fcurves = []
    if hasattr(act, "layers") and len(act.layers) > 0:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    fcurves.extend(cb.fcurves)
    elif hasattr(act, "fcurves"):
        fcurves.extend(act.fcurves)

    compiled: list[tuple[str, str, int, Any]] = []
    for fc in fcurves:
        dp = fc.data_path
        if dp.startswith('pose.bones["'):
            rest = dp[12:]
            end_q = rest.find('"].')
            if end_q > 0:
                bname = rest[:end_q]
                prop = rest[end_q + 3 :]
                if prop in ("location", "rotation_euler"):
                    compiled.append((bname, prop, int(fc.array_index), fc))
    res = (f0, max(f0 + 1.0, f1), compiled)
    _ACTION_CACHE[action_name] = res
    return res


def reset_pose(rig: bpy.types.Object) -> None:
    for b in rig.pose.bones:
        b.location = Vector((0.0, 0.0, 0.0))
        b.rotation_euler = (0.0, 0.0, 0.0)


def sample_lib_action(
    rig: bpy.types.Object,
    action_name: str,
    local_time_s: float,
    *,
    fps: int = 24,
    speed: float = 1.0,
    loop: bool = True,
    keep_root_xy: bool = True,
) -> None:
    """Deterministically apply any real CMU BVH Mocap or Snappy Bezier Action from `actions_lib.blend`."""
    reset_pose(rig)
    f0, f1, compiled = _get_compiled_action(action_name)
    span = max(1.0, f1 - f0)
    raw_f = local_time_s * fps * speed
    eval_f = f0 + (raw_f % span) if loop else min(f1, f0 + max(0.0, raw_f))

    pb = rig.pose.bones
    for bname, prop, idx, fc in compiled:
        if bname not in pb:
            continue
        if keep_root_xy and prop == "location" and bname in ("Root", "Hips") and idx in (0, 1):
            continue
        val = float(fc.evaluate(eval_f))
        if prop == "location":
            pb[bname].location[idx] = val
        elif prop == "rotation_euler":
            pb[bname].rotation_euler[idx] = val

    # Anatomical Anti-Clipping Guard (Studio V2):
    # Prevent ANY action/mocap from ever folding UpperArms inward into the torso!
    # On downward-rest stylized arms: Left arm outward is +rz (>= +12 deg), Right arm outward is -rz (<= -12 deg).
    if "UpperArm.L" in pb:
        pb["UpperArm.L"].rotation_euler[2] = max(math.radians(14.0), pb["UpperArm.L"].rotation_euler[2])
    if "UpperArm.R" in pb:
        pb["UpperArm.R"].rotation_euler[2] = min(math.radians(-14.0), pb["UpperArm.R"].rotation_euler[2])


# ---------------------------------------------------------------------------
# Episode 02 Custom Action Overlays (Basketball Dribble, Guitar, Push-Ups)
# ---------------------------------------------------------------------------
def _pb_rot(pb, name: str, rx: float, ry: float, rz: float) -> None:
    if name in pb:
        pb[name].rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))


def _pb_loc(pb, name: str, x: float, y: float, z: float) -> None:
    if name in pb:
        pb[name].location = Vector((x, y, z))


def pose_basketball_dribble(rig: bpy.types.Object, t: float, bpm: float = 128.0) -> float:
    """Athletic low dribble stance synced to exact beat; returns normalized bounce height u in [0..1]."""
    reset_pose(rig)
    pb = rig.pose.bones
    beat_hz = bpm / 60.0
    ph = t * beat_hz * 2.0 * math.pi
    bounce = abs(math.sin(ph * 0.5))  # 0 at floor impact, 1 at hand peak
    crouch = 1.0 - bounce
    _pb_loc(pb, "Hips", 0.03 * math.sin(ph * 0.5), 0.0, -0.14 - 0.06 * crouch)
    _pb_rot(pb, "Hips", 16 + 6 * crouch, 0, -10)
    _pb_rot(pb, "Spine", 10, 0, 6)
    _pb_rot(pb, "Chest", 8, 0, 8)
    _pb_rot(pb, "Thigh.L", -34 - 8 * crouch, 0, 6)
    _pb_rot(pb, "Shin.L", 46 + 10 * crouch, 0, 0)
    _pb_rot(pb, "Thigh.R", -26 - 8 * crouch, 0, -6)
    _pb_rot(pb, "Shin.R", 42 + 10 * crouch, 0, 0)
    # Right hand pumping downward on dribble; left arm guarding
    _pb_rot(pb, "UpperArm.R", -22 - 22 * bounce, 0, -18)
    _pb_rot(pb, "Forearm.R", -32 - 36 * bounce, 0, 0)
    _pb_rot(pb, "UpperArm.L", -28, 0, 32)
    _pb_rot(pb, "Forearm.L", -52, 0, 12)
    return bounce


def pose_hold_basketball(rig: bpy.types.Object, t: float) -> None:
    """Confident stance holding basketball at right hip / chest."""
    sample_lib_action(rig, "act_idle_breathe", t, loop=True)
    pb = rig.pose.bones
    _pb_rot(pb, "UpperArm.R", -26, 0, -18)
    _pb_rot(pb, "Forearm.R", -62, 0, 16)
    _pb_rot(pb, "UpperArm.L", -14, 0, 14)
    _pb_rot(pb, "Forearm.L", -26, 0, 0)


def pose_guitar_jam(rig: bpy.types.Object, t: float) -> None:
    """Maya jamming intensely on her electric guitar!"""
    reset_pose(rig)
    pb = rig.pose.bones
    groov = math.sin(t * 7.8)
    strum = math.sin(t * 22.0)
    _pb_loc(pb, "Hips", 0.04 * groov, 0.0, -0.05 * (1.0 - abs(groov)))
    _pb_rot(pb, "Hips", 6, 4 * groov, -12 + 6 * groov)
    _pb_rot(pb, "Chest", 4, -5 * groov, 10)
    _pb_rot(pb, "Thigh.L", -14, 0, 8)
    _pb_rot(pb, "Shin.L", 18, 0, 0)
    _pb_rot(pb, "Thigh.R", -10, 0, -8)
    _pb_rot(pb, "Shin.R", 14, 0, 0)
    # Left hand on fretboard, right hand strumming fast!
    _pb_rot(pb, "UpperArm.L", -46, 0, 22)
    _pb_rot(pb, "Forearm.L", -58, 0, -18)
    _pb_rot(pb, "UpperArm.R", -34, 0, -24)
    _pb_rot(pb, "Forearm.R", -54 + 20 * strum, 0, 26)


def pose_pushups(rig: bpy.types.Object, t: float) -> None:
    """Principal Mr. Cole pumping intense belly-down push-ups centered cleanly on his pink mat!"""
    reset_pose(rig)
    pb = rig.pose.bones
    pump = 0.5 * (1.0 - math.cos(t * 7.5))  # 0 = chest down near mat, 1 = pushed high!
    # Negative X rotation pitches character front (-Y) DOWN toward floor (belly-down plank!)
    _pb_loc(pb, "Root", 0.0, -0.58, 0.24 + 0.16 * pump)
    _pb_rot(pb, "Root", -78.0 + 14.0 * pump, 0.0, 0.0)
    _pb_rot(pb, "Spine", 4.0, 0.0, 0.0)
    _pb_rot(pb, "Head", -32.0, 0.0, 0.0)  # Chin lifted looking forward while pushing!
    # Arms reaching down to mat (front -Y = negative UpperArm.X), elbows bending on descent
    _pb_rot(pb, "UpperArm.L", -84.0 - 10.0 * pump, 0.0, 26.0 - 14.0 * pump)
    _pb_rot(pb, "Forearm.L", -68.0 * (1.0 - pump) - 6.0, 0.0, 0.0)
    _pb_rot(pb, "UpperArm.R", -84.0 - 10.0 * pump, 0.0, -26.0 + 14.0 * pump)
    _pb_rot(pb, "Forearm.R", -68.0 * (1.0 - pump) - 6.0, 0.0, 0.0)
    _pb_rot(pb, "Thigh.L", -4.0, 0.0, 4.0)
    _pb_rot(pb, "Thigh.R", -4.0, 0.0, -4.0)


def pose_party_hop(rig: bpy.types.Object, t: float) -> None:
    """Energetic wide-arm party jump-bounce for Marcus (ZERO arm-to-torso clipping!)."""
    reset_pose(rig)
    pb = rig.pose.bones
    ph = t * 8.4
    hop = abs(math.sin(ph))
    sway = math.cos(ph * 0.5)
    _pb_loc(pb, "Hips", 0.04 * sway, 0.0, 0.16 * hop - 0.04)
    _pb_rot(pb, "Hips", -4 + 8 * hop, 6 * sway, 10 * sway)
    _pb_rot(pb, "Chest", 4, -5 * sway, -8 * sway)
    _pb_rot(pb, "UpperArm.L", -56 - 24 * hop, 0, 56)
    _pb_rot(pb, "Forearm.L", -28, 0, 14)
    _pb_rot(pb, "UpperArm.R", -56 - 24 * hop, 0, -56)
    _pb_rot(pb, "Forearm.R", -28, 0, -14)
    _pb_rot(pb, "Thigh.L", -28 * hop, 0, 8)
    _pb_rot(pb, "Shin.L", 44 * hop, 0, 0)
    _pb_rot(pb, "Thigh.R", -28 * hop, 0, -8)
    _pb_rot(pb, "Shin.R", 44 * hop, 0, 0)


def pose_sit_bench(rig: bpy.types.Object, t: float) -> None:
    """Lonely Friday-night bench slump pose for Leo."""
    sample_lib_action(rig, "act_sit_desk", t, loop=True)
    pb = rig.pose.bones
    _pb_loc(pb, "Hips", 0.0, 0.0, -0.34)
    _pb_rot(pb, "Spine", 12.0, 0.0, 0.0)
    _pb_rot(pb, "Chest", 10.0, 0.0, 0.0)
    _pb_rot(pb, "Thigh.L", -86.0, 0.0, 5.0)
    _pb_rot(pb, "Shin.L", 88.0, 0.0, 0.0)
    _pb_rot(pb, "Thigh.R", -86.0, 0.0, -5.0)
    _pb_rot(pb, "Shin.R", 88.0, 0.0, 0.0)
    _pb_rot(pb, "UpperArm.L", -26.0, 0.0, 12.0)
    _pb_rot(pb, "Forearm.L", -52.0, 0.0, 0.0)
    _pb_rot(pb, "UpperArm.R", -26.0, 0.0, -12.0)
    _pb_rot(pb, "Forearm.R", -52.0, 0.0, 0.0)


# ---------------------------------------------------------------------------
# Episode 02 Scene & Stage Builder
# ---------------------------------------------------------------------------
class School02Scene:
    def __init__(self, timeline: dict[str, Any], width: int = 720, height: int = 1280, samples: int = 16) -> None:
        self.tl = timeline
        self.fps = int(timeline["fps"])
        self.m = timeline["markers"]
        self.visemes = timeline.get("visemes", {})
        self.cues = timeline["cues"]
        self.cur_mood = ""
        self.cur_focus: tuple[float, float, float] | None = None

        self.scene = load_campus_world(
            mood="twilight_moody",
            width=width,
            height=height,
            fps=self.fps,
            samples=samples,
            fast_mode=True,
            hide_static_cat=True,
        )
        # Apply LOCKED Studio V2 Golden Standard Filmic EEVEE + Fast GI AO + FilmicGradeComp!
        apply_filmic_eevee_settings(
            self.scene,
            width=width,
            height=height,
            fps=self.fps,
            samples=samples,
            bloom=True,
        )
        self.scene.render.image_settings.file_format = "JPEG"
        self.scene.render.image_settings.quality = 95

        # Ensure camera exists
        cam_data = bpy.data.cameras.new("Ep02_HeroCam")
        self.cam = bpy.data.objects.new("Ep02_HeroCam", cam_data)
        self.scene.collection.objects.link(self.cam)
        self.scene.camera = self.cam
        cam_data.clip_start = 0.08
        cam_data.clip_end = 420.0

        # Build ALL Studio V2 4-Layer Facial Rig Cast + Milo + 3 Party Extras!
        self.cast: dict[str, dict[str, Any]] = {}
        self.eye_palettes = {
            "leo": "teal",
            "maya": "warm_brown",
            "marcus": "amber",
            "mr_cole": "steel",
            "chef_sam": "gold",
            "ex1": "cobalt",
            "ex2": "warm_brown",
            "ex3": "teal",
        }
        for key, preset, nm in (
            ("leo", "leo", "Leo"),
            ("maya", "maya", "Maya"),
            ("marcus", "marcus", "Marcus"),
            ("mr_cole", "mr_cole", "MrCole"),
            ("chef_sam", "chef_sam", "ChefSam"),
            ("ex1", "maya", "PartyStudent1"),
            ("ex2", "leo", "PartyStudent2"),
            ("ex3", "marcus", "PartyStudent3"),
        ):
            self.cast[key] = build_humanoid_cast(
                preset,
                name=nm,
                location=(0.0, 0.0, -50.0),
                scene=self.scene,
                use_4layer_face=True,
            )
        self.milo = build_campus_cat(name="Milo", location=(0.0, 0.0, -50.0), scene=self.scene)

        # Party Hats attached cleanly to heads (toggled per shot!)
        self.hats: dict[str, bpy.types.Object] = {}
        hat_colors = {
            "leo": ((0.14, 0.56, 0.88), (0.98, 0.82, 0.16)),
            "maya": ((0.88, 0.42, 0.12), (0.98, 0.88, 0.22)),
            "marcus": ((0.20, 0.44, 0.86), (0.95, 0.34, 0.42)),
            "mr_cole": ((0.16, 0.68, 0.38), (0.98, 0.84, 0.18)),
            "chef_sam": ((0.78, 0.18, 0.28), (0.98, 0.86, 0.20)),
            "ex1": ((0.78, 0.24, 0.66), (0.98, 0.86, 0.24)),
            "ex2": ((0.18, 0.72, 0.78), (0.98, 0.82, 0.18)),
            "ex3": ((0.86, 0.54, 0.14), (0.28, 0.86, 0.96)),
        }
        for key, (c1, c2) in hat_colors.items():
            h = build_party_hat(f"Hat_{key}", color_rgb=c1, stripe_rgb=c2, scale_factor=1.0, scene=self.scene)
            # Head bone +Y is world +Z (up), tail is right at crown of hair! Rotate -90 X so cone points STRAIGHT UP!
            attach_prop_to_bone(h, self.cast[key]["rig"], "Head", local_loc=(0.0, 0.015, 0.0), local_rot_deg=(-90.0, 0.0, 0.0))
            self.hats[key] = h

        # Mini gold party hat for Milo the Campus Cat — seated upright cleanly between Milo's ears!
        self.milo_hat = build_party_hat("Hat_MiloMini", color_rgb=(0.94, 0.74, 0.14), stripe_rgb=(0.92, 0.22, 0.34), scale_factor=0.46, scene=self.scene)
        attach_prop_to_bone(self.milo_hat, self.milo["rig"], "Head", local_loc=(0.0, 0.04, 0.04), local_rot_deg=(-58.0, 0.0, 0.0))

        # Ground Z lookups for all shooting stages!
        # 100% FLAT paved Grand Courtyard right in front of iconic Block A Red Stairs (Y=5..8.5, Z=0.0!)
        self.z_plaza = ground_z_at(self.scene, 76.5, 7.2, fallback_z=0.0)
        self.z_sanm = ground_z_at(self.scene, 25.5, 218.0, fallback_z=0.0)
        self.z_canteen = ground_z_at(self.scene, 130.5, 42.5, fallback_z=0.0)
        self.z_lobbyb = ground_z_at(self.scene, 74.2, 79.2, fallback_z=0.45)
        self.z_baobab = ground_z_at(self.scene, 47.0, 117.5, fallback_z=0.0)
        self.z_gym = ground_z_at(self.scene, 138.5, 123.5, fallback_z=0.47)
        self.z_lobbya = ground_z_at(self.scene, 76.5, 31.5, fallback_z=4.15)
        self.z_libg = ground_z_at(self.scene, 62.5, 111.8, fallback_z=0.0)

        # Real S09_SAN_M North Hoop Rim position verified from `hcmue_campus_3d.blend`!
        self.hoop_rim = Vector((25.5, 228.85, self.z_sanm + 3.05))

        # Build Reusable Props across Campus Stages
        self._build_all_props()
        self._build_vfx_instances()

    def _build_all_props(self) -> None:
        s = self.scene
        # Basketball (repositioned dynamically every frame!)
        self.ball = build_basketball("Prop_Basketball", location=(25.5, 220.0, self.z_sanm + 0.13), scene=s)

        # Open FLAT Block A Front Courtyard Party Decor (`Y=6..9`, Z=0.0, Red Stairs rising right behind!)
        self.plaza_lights_1 = build_string_lights("Plaza_Str1", (68.0, 6.2, self.z_plaza + 3.8), (85.0, 6.2, self.z_plaza + 3.8), count=13, scene=s)
        self.plaza_lights_2 = build_string_lights("Plaza_Str2", (68.0, 9.8, self.z_plaza + 4.2), (85.0, 9.8, self.z_plaza + 4.2), count=13, scene=s)
        self.plaza_balloons = build_party_balloons("Plaza_Balloons", center=(76.5, 7.6, self.z_plaza + 2.4), count=12, spread_m=5.2, seed=11, scene=s)

        # S04_CANTEEN Kebab Party Decor
        self.canteen_lights = build_string_lights("Canteen_Str", (125.0, 41.0, self.z_canteen + 3.6), (136.5, 41.0, self.z_canteen + 3.6), count=11, scene=s)
        self.canteen_balloons = build_party_balloons("Canteen_Balloons", center=(130.5, 42.5, self.z_canteen + 2.3), count=10, spread_m=3.8, seed=22, scene=s)
        self.kebab = build_kebab_skewer("Ep02_Kebab", scene=s)
        attach_prop_to_bone(self.kebab, self.cast["chef_sam"]["rig"], "Hand.R", local_loc=(0.0, 0.08, 0.0), local_rot_deg=(0.0, 0.0, 0.0))

        # S03_LOBBY_B Disco Party Decor
        self.lobbyb_lights = build_string_lights("LobbyB_Str", (70.0, 77.5, self.z_lobbyb + 3.3), (78.5, 81.0, self.z_lobbyb + 3.3), count=9, scene=s)
        self.lobbyb_disco = build_disco_rig("LobbyB_Disco", location=(74.2, 79.2, self.z_lobbyb + 3.1), scene=s)

        # S07_BAOBAB Milo Birthday Party Decor
        self.bday_table = build_round_party_table("Baobab_BdayTable", location=(47.2, 118.2, self.z_baobab), cloth_rgb=(0.14, 0.44, 0.76), scene=s)
        self.bday_cake = build_birthday_cake("Baobab_Cake", location=(47.52, 118.18, self.z_baobab + 0.81), scene=s)
        self.bday_lights = build_string_lights("Baobab_Str", (43.0, 118.2, self.z_baobab + 3.4), (51.5, 118.2, self.z_baobab + 3.4), count=9, scene=s)
        self.bday_balloons = build_party_balloons("Baobab_Balloons", center=(47.2, 118.2, self.z_baobab + 2.2), count=8, spread_m=2.6, seed=33, scene=s)

        # S09_SAN_M Outdoor Campus Party Cup Decor (Scoreboard, Banner, DJ Deck, String Lights!)
        self.scoreboard = build_scoreboard_3d("SanM_Scoreboard", location=(25.5, 229.6, self.z_sanm + 4.95), rot_z_deg=0.0, scene=s)
        self.banner = build_banner_3d("SanM_Banner", location=(25.5, 229.6, self.z_sanm + 6.45), rot_z_deg=0.0, scene=s)
        self.dj_deck = build_dj_deck("SanM_DJDeck", location=(19.2, 224.0, self.z_sanm), rot_z_deg=-25.0, scene=s)
        self.court_lights_1 = build_string_lights("SanM_Str1", (16.5, 224.5, self.z_sanm + 4.8), (34.5, 224.5, self.z_sanm + 4.8), count=13, scene=s)
        self.court_lights_2 = build_string_lights("SanM_Str2", (16.5, 217.5, self.z_sanm + 4.8), (34.5, 217.5, self.z_sanm + 4.8), count=13, scene=s)
        self.court_balloons = build_party_balloons("SanM_Balloons", center=(25.5, 225.5, self.z_sanm + 3.2), count=10, spread_m=7.5, seed=44, scene=s)

        # Act 5 Glowing Grinding Silhouette Windows mounted cleanly across Block A Grand South Facade (unobstructed!)
        self.tower_windows, _ = build_lit_window_grid(
            "TowerG_GrindWindows",
            origin=(76.5, 22.8, self.z_plaza + 4.2),
            rot_z_deg=0.0,
            cols=5,
            rows=4,
            dx=2.45,
            dz=2.75,
            scene=s,
        )

        # Act 5 Grind Vignette Props (Maya Guitar angled cleanly across FRONT of chest, Marcus Heavy Bag, Mr. Cole Mat)
        self.maya_mat = build_exercise_mat("Maya_YellowMat", location=(75.5, 31.5, self.z_lobbya + 0.015), color_rgb=(0.76, 0.64, 0.14), scene=s)
        self.guitar = build_electric_guitar("Maya_Guitar", location=(0, 0, 0), scene=s)
        # In Chest bone space, +Z is FRONT (-Y world), -Y is DOWN! Place guitar right across Maya's front chest!
        attach_prop_to_bone(self.guitar, self.cast["maya"]["rig"], "Chest", local_loc=(0.06, -0.18, 0.18), local_rot_deg=(-90.0, 0.0, 56.0))

        self.punch_bag = build_punching_bag("Marcus_HeavyBag", location=(138.5, 124.2, self.z_gym), scene=s)
        self.cole_mat = build_exercise_mat("Cole_PinkMat", location=(78.5, 31.5, self.z_lobbya + 0.015), rot_z_deg=65.0, color_rgb=(0.78, 0.34, 0.56), scene=s)

        # Act 6 Lonely Bench + Finale Disco Table & Disco Rig on S09_SAN_M!
        self.bench = build_wooden_bench("SanM_LonelyBench", location=(25.5, 222.5, self.z_sanm), rot_z_deg=0.0, scene=s)
        self.finale_table = build_round_party_table("SanM_FinaleTable", location=(26.6, 221.2, self.z_sanm), cloth_rgb=(0.68, 0.16, 0.42), scene=s)
        self.finale_lights = build_string_lights(
            "SanM_FinaleStr",
            (20.0, 221.2, self.z_sanm + 3.6),
            (31.0, 221.2, self.z_sanm + 3.6),
            count=11,
            colors=[(1.0, 0.94, 0.72), (1.0, 0.82, 0.32), (0.35, 0.90, 1.0), (1.0, 0.36, 0.68)],
            emit_strength=11.0,
            scene=s,
        )
        self.finale_disco = build_disco_rig("SanM_FinaleDisco", location=(25.9, 221.2, self.z_sanm + 3.25), scene=s)

        # Scattered dropped party hats for Act 5 silent night walk (on FLAT paved courtyard Y=6..8!)
        self.dropped_hats = []
        for idx, (hx, hy, rz) in enumerate(((74.6, 6.6, 25), (78.2, 8.0, -40), (76.2, 5.8, 110))):
            dh = build_party_hat(f"DroppedHat_{idx}", color_rgb=(0.18, 0.52, 0.82), stripe_rgb=(0.95, 0.78, 0.18), scene=s)
            dh.location = Vector((hx, hy, self.z_plaza + 0.08))
            dh.rotation_euler = (math.radians(82.0), 0.0, math.radians(rz))
            self.dropped_hats.append(dh)

        # Warm interior practical lamp for Act 5 vignette rooms (Maya / Mr. Cole)
        ld = bpy.data.lights.new("Ep02_WarmInteriorLamp", type="AREA")
        ld.energy = 320.0
        ld.color = (1.0, 0.82, 0.56)
        ld.size = 1.6
        self.warm_lamp = bpy.data.objects.new("Ep02_WarmInteriorLamp", ld)
        self.scene.collection.objects.link(self.warm_lamp)

        # Dedicated soft Hero Face Fill Light so twilight/night close-ups NEVER look backlit or muddy!
        fd = bpy.data.lights.new("Ep02_HeroFaceKey", type="AREA")
        fd.energy = 175.0
        fd.color = (0.98, 0.94, 0.90)
        fd.size = 1.5
        self.face_key = bpy.data.objects.new("Ep02_HeroFaceKey", fd)
        self.scene.collection.objects.link(self.face_key)

    def _build_vfx_instances(self) -> None:
        """Spawn reusable VFX objects whose visibility/transforms we place cleanly on exact impact frames!"""
        s = self.scene
        # 1. Floating "HUSS!" comic popup (3 beats per chant!)
        self.vfx_huss = spawn_comic_popup(s, (0, 0, -50), self.cam, kind="huss", width_m=0.82, start_frame=1, duration_frames=10, name="VFX_HUSS_Live")
        self.vfx_exclam = spawn_comic_popup(s, (0, 0, -50), self.cam, kind="exclamation", width_m=0.45, start_frame=1, duration_frames=10, name="VFX_Exclam_Live")
        self.vfx_question = spawn_comic_popup(s, (0, 0, -50), self.cam, kind="question", width_m=0.45, start_frame=1, duration_frames=10, name="VFX_Question_Live")
        # Clear baked keyframes on live popups so we animate them deterministically per frame!
        for o in (self.vfx_huss, self.vfx_exclam, self.vfx_question):
            o.animation_data_clear()
            set_tree_visible(o, False)

        # 2. Live Impact Flash & Speedlines attached to camera
        self.vfx_flash = spawn_impact_flash(s, self.cam, color_rgb=(1.0, 0.86, 0.38), start_frame=1, duration_frames=5, peak_strength=1.45, name="VFX_Flash_Live")
        self.vfx_flash.animation_data_clear()
        set_tree_visible(self.vfx_flash, False)

        self.vfx_speed = spawn_speedlines_overlay(s, self.cam, start_frame=1, duration_frames=12, name="VFX_Speed_Live")
        self.vfx_speed.animation_data_clear()
        set_tree_visible(self.vfx_speed, False)

        # 3. Live 3D Slash Arc for basketball swishes/crossovers
        self.vfx_slash = spawn_slash_arc_3d(s, (0, 0, -50), radius=1.05, width=0.22, color_rgb=(1.0, 0.72, 0.22), start_frame=1, lifetime_frames=6, name="VFX_Slash_Live")
        self.vfx_slash.animation_data_clear()
        set_tree_visible(self.vfx_slash, False)

        # 4. Pre-baked Particle Bursts at exact Episode 02 impact frames (50-pt swish gold burst + HUSS dust!)
        f_50 = int(round((self.m["score_50"] - 0.35) * self.fps))
        spawn_particle_burst(s, tuple(self.hoop_rim), style="gold_squares", count=18, radius_m=1.15, start_frame=f_50, lifetime_frames=14, seed=50, name="VFX_Swish50_Gold")
        for idx, mk in enumerate(("huss_1", "huss_2", "huss_3", "huss_5")):
            fh = int(round(self.m[mk] * self.fps))
            spawn_particle_burst(s, (25.5, 221.5, self.z_sanm + 0.08), style="dust_puffs", count=10, radius_m=0.75, start_frame=fh, lifetime_frames=9, seed=10 + idx, name=f"VFX_HussDust_{idx}")

    def _set_mood(self, mood: str, focus_pt: tuple[float, float, float]) -> None:
        need = (mood != self.cur_mood) or (
            self.cur_focus is None
            or (Vector(focus_pt) - Vector(self.cur_focus)).length > 14.0
        )
        if need:
            apply_filmic_lighting(self.scene, focus_pt=focus_pt, mood=mood)
            self.cur_mood = mood
            self.cur_focus = focus_pt

    def _set_scoreboard(self, score: int) -> None:
        scr = self.scoreboard["screen"]
        mat = self.scoreboard["mats"][score]
        if scr.data.materials:
            scr.data.materials[0] = mat
        else:
            scr.data.materials.append(mat)

    def _hide_all_stage_props(self) -> None:
        for o in (
            self.ball, self.plaza_lights_1, self.plaza_lights_2, self.plaza_balloons,
            self.canteen_lights, self.canteen_balloons, self.kebab,
            self.lobbyb_lights, self.lobbyb_disco,
            self.bday_table, self.bday_cake, self.bday_lights, self.bday_balloons,
            self.scoreboard["root"], self.banner, self.dj_deck,
            self.court_lights_1, self.court_lights_2, self.court_balloons,
            self.tower_windows, self.maya_mat, self.guitar, self.punch_bag, self.cole_mat,
            self.bench, self.finale_table, self.finale_lights, self.finale_disco,
            self.vfx_huss, self.vfx_exclam, self.vfx_question, self.vfx_flash, self.vfx_speed, self.vfx_slash,
            self.warm_lamp, self.face_key,
        ):
            set_tree_visible(o, False)
        for dh in self.dropped_hats:
            set_tree_visible(dh, False)
        for h in self.hats.values():
            set_tree_visible(h, False)
        set_tree_visible(self.milo_hat, False)
        # Park cast offstage until placed for current shot
        for c in self.cast.values():
            c["rig"].location = Vector((0.0, 0.0, -50.0))
        self.milo["rig"].location = Vector((0.0, 0.0, -50.0))

    def _place_actor(self, key: str, pos: tuple[float, float, float], rot_z_deg: float, hat: bool = False) -> None:
        rig = self.cast[key]["rig"]
        rig.location = Vector(pos)
        rig.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
        set_tree_visible(self.hats[key], hat)

    def _update_face(
        self,
        key: str,
        frame: int,
        *,
        brow: str = "neutral",
        base_lid: str = "open",
        default_mouth: str = "closed",
        pupil_variant: str = "normal",
        look_xy: tuple[float, float] = (0.0, 0.0),
        blush: bool = False,
        sweat: bool = False,
        speaking_role: str | None = None,
    ) -> None:
        seed_off = {"leo": 7, "maya": 23, "marcus": 41, "mr_cole": 59, "chef_sam": 73}.get(key, 13)
        lid = natural_blink_lid(frame, seed_offset=seed_off, base_lid=base_lid)
        mouth = default_mouth
        if speaking_role and str(frame) in self.visemes.get(speaking_role, {}):
            vis = self.visemes[speaking_role][str(frame)]
            if vis != "closed":
                mouth = vis
        fx_name = "sweat" if sweat else "blush"
        fx_str = 0.92 if sweat else (0.45 if blush else 0.0)
        update_4layer_face(
            self.cast[key]["face"],
            eye_palette=self.eye_palettes[key],
            pupil_variant=pupil_variant,
            look_x=look_xy[0],
            look_y=look_xy[1],
            lid=lid,
            brow=brow,
            mouth=mouth,
            fx=fx_name,
            fx_strength=fx_str,
        )

    def _drive_huss_popup(self, t: float, huss_t0: float, anchor: tuple[float, float, float]) -> tuple[bool, int]:
        """Animate crisp 3-beat 'HUSS!' comic popup synced 0ms to the 3x 0.31s hits."""
        dt = t - huss_t0
        if dt < -0.02 or dt > 1.05:
            return False, -1
        beat_idx = min(2, max(0, int(dt / 0.31)))
        local_dt = dt - beat_idx * 0.31
        if local_dt < 0.0 or local_dt > 0.27:
            return False, beat_idx
        u = local_dt / 0.27
        pop_s = 1.18 if u < 0.22 else (1.00 if u < 0.78 else max(0.08, (1.0 - u) / 0.22))
        offsets = [(-0.55, 0.0, 0.45), (0.58, 0.0, 0.62), (0.0, 0.0, 0.85)]
        ox, oy, oz = offsets[beat_idx]
        self.vfx_huss.location = Vector((anchor[0] + ox, anchor[1] + oy, anchor[2] + oz + 0.14 * u))
        self.vfx_huss.scale = (0.85 * pop_s, 0.425 * pop_s, 1.0)
        set_tree_visible(self.vfx_huss, True)
        return True, beat_idx

    def _light_hero_face(self, cam_loc: tuple[float, float, float], target_pt: tuple[float, float, float], energy: float = 85.0) -> None:
        """Aim subtle warm 3/4 face key from camera-front side preserving deep AgX hair & shadow contrast."""
        c = Vector(cam_loc)
        t = Vector(target_pt)
        d = (c - t)
        if d.length < 0.2:
            d = Vector((0.0, -1.0, 0.2))
        side = Vector((-d.y, d.x, 0.0)).normalized()
        pos = t + d.normalized() * 2.2 + side * 0.95 + Vector((0.0, 0.0, 0.55))
        self.face_key.location = pos
        self.face_key.rotation_euler = (t - pos).to_track_quat("-Z", "Y").to_euler()
        self.face_key.data.color = (1.0, 0.91, 0.80)
        self.face_key.data.energy = energy * 0.45
        set_tree_visible(self.face_key, True)

    def _apply_cam_shake(self, cam_loc: tuple[float, float, float], t: float, amp: float = 0.05) -> tuple[float, float, float]:
        return (
            cam_loc[0] + math.sin(t * 58.0) * amp,
            cam_loc[1] + math.cos(t * 47.0) * amp * 0.5,
            cam_loc[2] + math.sin(t * 71.0 + 1.2) * amp,
        )

    # -----------------------------------------------------------------------
    # Master Frame Director (All 26 Studio V2 Shots Driven by Exact Audio Markers!)
    # -----------------------------------------------------------------------
    def pose_frame(self, frame: int) -> str:
        t = frame / float(self.fps)
        m = self.m
        self.scene.frame_set(frame)
        self._hide_all_stage_props()

        # Quick time landmarks from `timeline.json`
        t_h1 = m["huss_1"]
        t_act2 = m["act2_start"]
        t_milo_bd = m["milo_bday"]
        t_act3 = m["act3_start"]
        t_h2 = m["huss_2"]
        t_act4 = m["act4_start"]
        t_taunt = m["marcus_taunt"]
        t_h3 = m["huss_3"]
        t_s50 = m["score_50"]
        t_dj = m["dj_freeze_start"]
        t_dlg = m["dialogue_start"]
        t_punch = m["punch_party"]
        t_act5 = m["act5_start"]
        t_h4 = m["huss_4"]
        t_maya_g = m["maya_guitar"]
        t_marc_k = m["marcus_karate"]
        t_cole_p = m["cole_pushups"]
        t_act6 = m["act6_start"]
        t_lights = m["lights_on"]
        t_milo_r = m["milo_reveal"]
        t_h5 = m["huss_5"]

        # ===================================================================
        # ACT 1: HOOK & HIGH-ANGLE AERIAL TWILIGHT CAMPUS DIVE (0.00 -> t_act2)
        # ===================================================================
        if t < 1.65:
            # S01: High-angle diagonal twilight aerial drone dive over FLAT Block A Courtyard Party (Red Stairs behind!)
            u = smoothstep(t / 1.65)
            self._set_mood("filmic_twilight", (76.5, 7.6, self.z_plaza + 1.5))
            for o in (self.plaza_lights_1, self.plaza_lights_2, self.plaza_balloons):
                set_tree_visible(o, True)
            party_spots = [
                ("maya", (74.5, 6.8, self.z_plaza), -18.0),
                ("marcus", (78.4, 6.9, self.z_plaza), 22.0),
                ("mr_cole", (76.5, 8.2, self.z_plaza), 0.0),
                ("ex1", (72.6, 7.9, self.z_plaza), -28.0),
                ("ex2", (80.3, 8.0, self.z_plaza), 28.0),
                ("ex3", (75.8, 5.7, self.z_plaza), 12.0),
            ]
            for idx, (k, pos, rz) in enumerate(party_spots):
                self._place_actor(k, pos, rz, hat=True)
                sample_lib_action(self.cast[k]["rig"], "act_victory_groove", t + idx * 0.35, speed=1.15)
                self._update_face(k, frame, brow="happy", base_lid="happy_crescent", default_mouth="smile")
            cam_loc = lerp3((63.0, -7.5, 16.5), (72.5, -1.2, 6.4), u)
            cam_tgt = lerp3((76.5, 11.0, 2.8), (76.5, 8.0, 1.5), u)
            aim_camera_at(self.cam, cam_loc, cam_tgt, lens_mm=26.0, fstop=3.2)
            return "S01_Aerial_Twilight_Dive"

        if t < t_h1:
            # S02: Hero MCU on Leo at quiet outdoor blue basketball court S09_SAN_M ("...except me.")
            u = clamp01((t - 1.65) / max(0.2, t_h1 - 1.65))
            self._set_mood("filmic_twilight", (25.5, 221.5, self.z_sanm + 1.4))
            leo_p = (25.5, 221.5, self.z_sanm)
            self._place_actor("leo", leo_p, 0.0, hat=False)
            pose_hold_basketball(self.cast["leo"]["rig"], t)
            self.ball.location = Vector((25.82, 221.25, self.z_sanm + 1.05))
            set_tree_visible(self.ball, True)
            cam_loc = lerp3((25.5, 219.25, self.z_sanm + 1.46), (25.5, 219.55, self.z_sanm + 1.48), u)
            cam_tgt = (25.5, 221.5, self.z_sanm + 1.48)
            self._light_hero_face(cam_loc, cam_tgt, energy=190.0)
            lxy = aim_character_gaze(self.cast["leo"], cam_loc)
            lid = "happy_crescent" if u > 0.62 else "half_smug"
            self._update_face("leo", frame, brow="smug", base_lid=lid, default_mouth="smirk", look_xy=lxy, speaking_role="leo")
            aim_camera_at(self.cam, cam_loc, cam_tgt, lens_mm=54.0, fstop=2.4, focus_pt=cam_tgt)
            return "S02_Leo_Court_Wink"

        if t < t_act2:
            # S03: Low-angle twilight hero dribble + 3x "HUSS! HUSS! HUSS!" + shake!
            u = clamp01((t - t_h1) / max(0.2, t_act2 - t_h1))
            self._set_mood("filmic_twilight", (25.5, 221.5, self.z_sanm + 1.2))
            leo_p = (25.5, 221.5, self.z_sanm)
            self._place_actor("leo", leo_p, 14.0, hat=False)
            bounce = pose_basketball_dribble(self.cast["leo"]["rig"], t - t_h1, bpm=193.0)
            self.ball.location = Vector((25.88, 221.12, self.z_sanm + 0.13 + 0.88 * bounce))
            self.ball.rotation_euler = (t * 8.0, 0.0, 0.0)
            set_tree_visible(self.ball, True)
            lxy = aim_character_gaze(self.cast["leo"], self.hoop_rim)
            self._update_face("leo", frame, brow="angry", base_lid="open", default_mouth="closed", look_xy=lxy)
            hit, _ = self._drive_huss_popup(t, t_h1, (25.5, 221.5, self.z_sanm + 1.65))
            base_cam = lerp3((24.2, 218.2, self.z_sanm + 0.58), (24.5, 218.6, self.z_sanm + 0.68), u)
            self._light_hero_face(base_cam, (25.5, 221.5, self.z_sanm + 1.3), energy=150.0)
            cam_loc = self._apply_cam_shake(base_cam, t, 0.055 if hit else 0.012)
            aim_camera_at(self.cam, cam_loc, (25.5, 221.5, self.z_sanm + 1.28), lens_mm=28.0, fstop=2.6, focus_pt=(25.5, 221.5, self.z_sanm + 1.1))
            return "S03_HUSS1_Solo_Dribble"

        # ===================================================================
        # ACT 2: PARTY-OBSESSED CAMPUS (Canteen Kebab, Lobby B Disco, Milo Bday!)
        # ===================================================================
        if t < 6.65:
            # S04: High bird's-eye glide across FLAT Block A Courtyard Party (all dancers facing front, zero stair clipping!)
            u = clamp01((t - t_act2) / max(0.2, 6.65 - t_act2))
            self._set_mood("filmic_twilight", (76.5, 7.6, self.z_plaza + 1.5))
            for o in (self.plaza_lights_1, self.plaza_lights_2, self.plaza_balloons):
                set_tree_visible(o, True)
            for idx, (k, pos, rz) in enumerate((
                ("maya", (74.2, 6.9, self.z_plaza), -20.0),
                ("marcus", (78.6, 6.8, self.z_plaza), 22.0),
                ("mr_cole", (76.5, 8.2, self.z_plaza), 0.0),
                ("ex1", (72.5, 7.8, self.z_plaza), -30.0),
                ("ex2", (80.5, 7.9, self.z_plaza), 30.0),
            )):
                self._place_actor(k, pos, rz, hat=True)
                sample_lib_action(self.cast[k]["rig"], "act_victory_groove", t + idx * 0.4, speed=1.18)
                self._update_face(k, frame, brow="happy", base_lid="happy_crescent", default_mouth="smile")
            cam_loc = lerp3((71.0, -0.8, 6.2), (81.5, -0.4, 5.8), u)
            aim_camera_at(self.cam, cam_loc, (76.5, 7.8, self.z_plaza + 1.4), lens_mm=26.0, fstop=3.2)
            return "S04_Campus_Party_Overview"

        if t < 8.20:
            # S05: Kebab Party at Canteen C (`S04_CANTEEN` unobstructed patio!)
            u = clamp01((t - 6.65) / max(0.2, 8.20 - 6.65))
            self._set_mood("filmic_twilight", (130.5, 42.5, self.z_canteen + 1.5))
            for o in (self.canteen_lights, self.canteen_balloons, self.kebab):
                set_tree_visible(o, True)
            self._place_actor("chef_sam", (130.5, 43.2, self.z_canteen), 0.0, hat=True)
            sample_lib_action(self.cast["chef_sam"]["rig"], "act_victory_groove", t, speed=1.15)
            self._update_face("chef_sam", frame, brow="happy", base_lid="happy_crescent", default_mouth="smile")
            for idx, (k, pos, rz) in enumerate((
                ("ex1", (128.4, 42.6, self.z_canteen), -25.0),
                ("ex2", (132.4, 42.4, self.z_canteen), 25.0),
                ("ex3", (129.6, 44.8, self.z_canteen), 10.0),
            )):
                self._place_actor(k, pos, rz, hat=True)
                sample_lib_action(self.cast[k]["rig"], "act_victory_groove", t + idx * 0.3, speed=1.22)
                self._update_face(k, frame, brow="happy", base_lid="open", default_mouth="smile")
            cam_loc = lerp3((128.8, 37.6, self.z_canteen + 1.75), (131.2, 37.9, self.z_canteen + 1.75), u)
            aim_camera_at(self.cam, cam_loc, (130.5, 43.0, self.z_canteen + 1.4), lens_mm=30.0, fstop=2.5, focus_pt=(130.5, 43.2, self.z_canteen + 1.4))
            return "S05_Canteen_Kebab_Party"

        if t < t_milo_bd:
            # S06: Disco Party in Lobby B (`S03_LOBBY_B` — crisp wide-arm act_victory_groove, ZERO arm clipping!)
            u = clamp01((t - 8.20) / max(0.2, t_milo_bd - 8.20))
            self._set_mood("filmic_dark_academia", (74.2, 79.2, self.z_lobbyb + 1.5))
            set_tree_visible(self.lobbyb_lights, True)
            set_tree_visible(self.lobbyb_disco, True)
            self.lobbyb_disco.rotation_euler = (0.0, 0.0, t * 2.8)
            for idx, (k, pos, rz) in enumerate((
                ("maya", (73.5, 79.4, self.z_lobbyb), 45.0),
                ("marcus", (75.2, 79.8, self.z_lobbyb), 12.0),
                ("ex1", (72.6, 80.8, self.z_lobbyb), 35.0),
                ("ex2", (76.0, 81.2, self.z_lobbyb), -15.0),
            )):
                self._place_actor(k, pos, rz, hat=True)
                sample_lib_action(self.cast[k]["rig"], "act_victory_groove", t + idx * 0.5, speed=1.25)
                self._update_face(k, frame, brow="happy", base_lid="happy_crescent", default_mouth="smile")
            cam_loc = lerp3((77.4, 75.8, self.z_lobbyb + 1.65), (76.6, 76.2, self.z_lobbyb + 1.72), u)
            aim_camera_at(self.cam, cam_loc, (74.3, 79.7, self.z_lobbyb + 1.35), lens_mm=28.0, fstop=2.4, focus_pt=(74.3, 79.6, self.z_lobbyb + 1.35))
            return "S06_LobbyB_Disco_Party"

        if t < 12.25:
            # S07: Milo the Campus Cat's Birthday Party under 1993 Baobab Tree (`S07_BAOBAB`)!
            u = clamp01((t - t_milo_bd) / max(0.2, 12.25 - t_milo_bd))
            self._set_mood("filmic_twilight", (47.2, 118.2, self.z_baobab + 1.2))
            for o in (self.bday_table, self.bday_cake, self.bday_lights, self.bday_balloons, self.milo_hat):
                set_tree_visible(o, True)
            # Milo sits proudly on the birthday table wearing his mini gold party hat!
            milo_pos = (46.98, 118.18, self.z_baobab + 0.81)
            self.milo["rig"].location = Vector(milo_pos)
            self.milo["rig"].rotation_euler = (0.0, 0.0, math.radians(-12.0))
            sample_lib_action(self.milo["rig"], "act_cat_beg_paw", t, speed=1.15)
            set_character_face(self.milo["face"], "cat_smug.png")
            # Principal Mr. Cole celebrating behind the table looking down at Milo!
            self._place_actor("mr_cole", (47.4, 119.35, self.z_baobab), 8.0, hat=True)
            sample_lib_action(self.cast["mr_cole"]["rig"], "act_victory_groove", t, speed=0.9)
            lxy = aim_character_gaze(self.cast["mr_cole"], (milo_pos[0], milo_pos[1], milo_pos[2] + 0.35))
            self._update_face("mr_cole", frame, brow="happy", base_lid="happy_crescent", default_mouth="smile", look_xy=lxy)

            if t < t_milo_bd + 1.15:
                # 2-shot reveal of cake + Milo + Mr. Cole
                cam_loc = lerp3((46.4, 115.2, self.z_baobab + 1.48), (46.7, 115.6, self.z_baobab + 1.42), u * 2.0)
                aim_camera_at(self.cam, cam_loc, (47.2, 118.3, self.z_baobab + 1.25), lens_mm=36.0, fstop=2.4, focus_pt=(47.1, 118.2, self.z_baobab + 1.15))
                return "S07a_Milo_Birthday_TwoShot"
            else:
                # Macro proof close-up centered cleanly on Milo (+ mini gold party hat!) & glowing cake candles!
                u2 = clamp01((t - (t_milo_bd + 1.15)) / 1.45)
                shot = shot_prop_insert((47.06, 118.18, self.z_baobab + 1.10), (-0.12, -1.0), dist_m=1.52, lens_mm=54.0, fstop=2.0, u=u2)
                apply_shot(self.cam, shot)
                return "S07b_Milo_Birthday_MacroCU"

        if t < t_act3:
            # S08: Leo standing bewildered on quiet S09_SAN_M court ("Nobody here practices anything...")
            u = clamp01((t - 12.25) / max(0.2, t_act3 - 12.25))
            self._set_mood("filmic_twilight", (25.5, 221.5, self.z_sanm + 1.4))
            leo_p = (25.5, 221.5, self.z_sanm)
            self._place_actor("leo", leo_p, -15.0, hat=False)
            pose_hold_basketball(self.cast["leo"]["rig"], t)
            self.ball.location = Vector((25.84, 221.30, self.z_sanm + 1.05))
            set_tree_visible(self.ball, True)
            # Leo turns head looking off toward the distant glowing campus party (NOT staring straight at camera!)
            gaze_pt = (31.0, 217.0, self.z_sanm + 1.65)
            lxy = aim_character_gaze(self.cast["leo"], gaze_pt)
            self._update_face("leo", frame, brow="worried" if u > 0.4 else "deadpan", base_lid="half_tired", default_mouth="frown", look_xy=lxy, sweat=(u > 0.35), speaking_role="leo")
            cam_loc = lerp3((24.6, 219.3, self.z_sanm + 1.48), (24.8, 219.6, self.z_sanm + 1.50), u)
            self._light_hero_face(cam_loc, (25.5, 221.5, self.z_sanm + 1.48), energy=190.0)
            aim_camera_at(self.cam, cam_loc, (25.5, 221.5, self.z_sanm + 1.45), lens_mm=62.0, fstop=2.2, focus_pt=(25.5, 221.5, self.z_sanm + 1.48))
            return "S08_Leo_Bewildered_Court"

        # ===================================================================
        # ACT 3: CONTRAST (MAYA / MARCUS / MR. COLE) & DAY-NIGHT GRIND MONTAGE!
        # ===================================================================
        if t < 18.02:
            # S09: Best friend Maya partying at Canteen C!
            u = clamp01((t - t_act3) / max(0.2, 18.02 - t_act3))
            self._set_mood("filmic_twilight", (130.5, 42.5, self.z_canteen + 1.4))
            for o in (self.canteen_lights, self.canteen_balloons):
                set_tree_visible(o, True)
            self._place_actor("maya", (130.5, 42.5, self.z_canteen), 10.0, hat=True)
            sample_lib_action(self.cast["maya"]["rig"], "act_victory_groove", t, speed=1.25)
            self._update_face("maya", frame, brow="happy", base_lid="happy_crescent", default_mouth="smile", blush=True)
            cam_loc = lerp3((129.6, 39.2, self.z_canteen + 1.45), (130.3, 39.5, self.z_canteen + 1.50), u)
            aim_camera_at(self.cam, cam_loc, (130.5, 42.5, self.z_canteen + 1.35), lens_mm=38.0, fstop=2.4, focus_pt=(130.5, 42.5, self.z_canteen + 1.4))
            return "S09_Maya_Partying"

        if t < 20.18:
            # S10: Rival Marcus partying & hopping in Lobby B!
            u = clamp01((t - 18.02) / max(0.2, 20.18 - 18.02))
            self._set_mood("filmic_dark_academia", (74.2, 79.2, self.z_lobbyb + 1.4))
            set_tree_visible(self.lobbyb_lights, True)
            set_tree_visible(self.lobbyb_disco, True)
            self.lobbyb_disco.rotation_euler = (0.0, 0.0, t * 3.4)
            self._place_actor("marcus", (74.2, 79.2, self.z_lobbyb), 25.0, hat=True)
            pose_party_hop(self.cast["marcus"]["rig"], t)
            self._update_face("marcus", frame, brow="smug", base_lid="half_smug", default_mouth="smirk")
            cam_loc = lerp3((75.8, 76.2, self.z_lobbyb + 1.35), (75.2, 76.6, self.z_lobbyb + 1.45), u)
            aim_camera_at(self.cam, cam_loc, (74.2, 79.2, self.z_lobbyb + 1.35), lens_mm=38.0, fstop=2.4, focus_pt=(74.2, 79.2, self.z_lobbyb + 1.4))
            return "S10_Marcus_Partying"

        if t < 22.92:
            # S11: Principal Mr. Cole dancing on Tuesdays on FLAT Block A Courtyard (Red Stairs behind!)
            u = clamp01((t - 20.18) / max(0.2, 22.92 - 20.18))
            self._set_mood("filmic_twilight", (76.5, 7.2, self.z_plaza + 1.4))
            for o in (self.plaza_lights_1, self.plaza_balloons):
                set_tree_visible(o, True)
            self._place_actor("mr_cole", (76.5, 7.2, self.z_plaza), -10.0, hat=True)
            sample_lib_action(self.cast["mr_cole"]["rig"], "act_victory_groove", t, speed=1.25)
            self._update_face("mr_cole", frame, brow="happy", base_lid="happy_crescent", default_mouth="smile", blush=True)
            cam_loc = lerp3((75.5, 3.6, self.z_plaza + 1.32), (76.9, 3.9, self.z_plaza + 1.42), u)
            self._light_hero_face(cam_loc, (76.5, 7.2, self.z_plaza + 1.4), energy=150.0)
            aim_camera_at(self.cam, cam_loc, (76.5, 7.2, self.z_plaza + 1.32), lens_mm=34.0, fstop=2.4, focus_pt=(76.5, 7.2, self.z_plaza + 1.4))
            return "S11_Principal_Cole_Dancing"

        if t < t_h2:
            # S12: "But not me." Fierce Punch-Zoom CU on Leo looking UP at the basketball hoop!
            u = clamp01((t - 22.92) / max(0.15, t_h2 - 22.92))
            self._set_mood("filmic_twilight", (25.5, 223.0, self.z_sanm + 1.4))
            self._place_actor("leo", (25.5, 223.0, self.z_sanm), 168.0, hat=False)  # facing North toward hoop!
            pose_hold_basketball(self.cast["leo"]["rig"], t)
            self.ball.location = Vector((25.25, 223.22, self.z_sanm + 1.12))
            set_tree_visible(self.ball, True)
            lxy = aim_character_gaze(self.cast["leo"], self.hoop_rim)
            self._update_face("leo", frame, brow="angry", base_lid="open", default_mouth="closed", look_xy=lxy, speaking_role="leo")
            # Punch zoom from 58mm -> 74mm!
            lens = lerp(58.0, 74.0, smoothstep(u))
            cam_loc = (24.45, 224.85, self.z_sanm + 1.42)
            aim_camera_at(self.cam, cam_loc, (25.5, 223.0, self.z_sanm + 1.48), lens_mm=lens, fstop=2.2, focus_pt=(25.5, 223.0, self.z_sanm + 1.48))
            return "S12_But_Not_Me_PunchCU"

        if t < t_act4:
            # S13: DAY-AND-NIGHT GRIND MONTAGE (3 rapid whip-pan cuts across Twilight -> Daylight -> Golden Dusk!)
            dt = t - t_h2
            if dt < 1.15:
                # 13a: Night Dribble + 3x "HUSS! HUSS! HUSS!" + 3D Slash Arc!
                u = clamp01(dt / 1.15)
                self._set_mood("filmic_twilight", (25.5, 222.5, self.z_sanm + 1.2))
                lx = lerp(24.2, 26.2, u)
                self._place_actor("leo", (lx, 222.5, self.z_sanm), 165.0, hat=False)
                bounce = pose_basketball_dribble(self.cast["leo"]["rig"], dt, bpm=193.0)
                self.ball.location = Vector((lx - 0.32, 222.85, self.z_sanm + 0.13 + 0.85 * bounce))
                set_tree_visible(self.ball, True)
                lxy = aim_character_gaze(self.cast["leo"], self.hoop_rim)
                self._update_face("leo", frame, brow="angry", base_lid="open", default_mouth="closed", look_xy=lxy)
                hit, _ = self._drive_huss_popup(t, t_h2, (lx, 222.5, self.z_sanm + 1.65))
                if 0.35 < u < 0.72:
                    self.vfx_slash.location = Vector((lx, 222.8, self.z_sanm + 1.05))
                    self.vfx_slash.rotation_euler = (math.radians(25), 0.0, math.radians(-40 + u * 90))
                    set_tree_visible(self.vfx_slash, True)
                cam_loc = self._apply_cam_shake(lerp3((23.6, 225.8, self.z_sanm + 0.72), (24.4, 225.4, self.z_sanm + 0.78), u), t, 0.05 if hit else 0.01)
                aim_camera_at(self.cam, cam_loc, (lx, 222.5, self.z_sanm + 1.28), lens_mm=30.0, fstop=2.4, focus_pt=(lx, 222.5, self.z_sanm + 1.2))
                return "S13a_Montage_Night_HUSS"
            elif dt < 2.22:
                # 13b: BRIGHT DAYLIGHT Jump-Shot Arc Straight Into North Hoop! ("Day after day.")
                u = clamp01((dt - 1.15) / 1.07)
                self._set_mood("filmic_daylight", (25.5, 225.5, self.z_sanm + 2.0))
                self._place_actor("leo", (25.5, 223.8, self.z_sanm + 0.42 * math.sin(math.pi * min(1.0, u * 1.4))), 180.0, hat=False)
                sample_lib_action(self.cast["leo"]["rig"], "act_throw_overhand", (dt - 1.15), speed=0.85, loop=False)
                lxy = aim_character_gaze(self.cast["leo"], self.hoop_rim)
                self._update_face("leo", frame, brow="happy", base_lid="open", default_mouth="smile", look_xy=lxy)
                # Parabolic basketball arc from Leo's hands -> swish right through `self.hoop_rim`!
                bp = Vector((25.5, 224.2, self.z_sanm + 1.95)).lerp(self.hoop_rim, min(1.0, u * 1.15))
                bp.z += 1.55 * math.sin(math.pi * min(1.0, u * 1.15))
                if u > 0.87:
                    bp.z -= (u - 0.87) * 4.5
                self.ball.location = bp
                set_tree_visible(self.ball, True)
                cam_loc = lerp3((23.8, 220.4, self.z_sanm + 1.35), (24.4, 221.2, self.z_sanm + 1.55), u)
                aim_camera_at(self.cam, cam_loc, (25.5, 226.8, self.z_sanm + 2.45), lens_mm=32.0, fstop=2.8, focus_pt=tuple(bp))
                return "S13b_Montage_Daylight_Swish"
            else:
                # 13c: GOLDEN DUSK Proud Grin Close-Up under the hoop! ("Night after night.")
                u = clamp01((dt - 2.22) / max(0.2, (t_act4 - t_h2) - 2.22))
                self._set_mood("filmic_dusk", (25.5, 226.5, self.z_sanm + 1.4))
                self._place_actor("leo", (25.5, 226.5, self.z_sanm), 0.0, hat=False)
                pose_hold_basketball(self.cast["leo"]["rig"], t)
                self.ball.location = Vector((25.84, 226.25, self.z_sanm + 1.05))
                set_tree_visible(self.ball, True)
                cam_loc = lerp3((25.2, 224.3, self.z_sanm + 1.35), (25.4, 224.6, self.z_sanm + 1.42), u)
                self._light_hero_face(cam_loc, (25.5, 226.5, self.z_sanm + 1.48), energy=200.0)
                lxy = aim_character_gaze(self.cast["leo"], cam_loc)
                self._update_face("leo", frame, brow="happy", base_lid="happy_crescent", default_mouth="smile", look_xy=lxy, speaking_role="leo")
                aim_camera_at(self.cam, cam_loc, (25.5, 226.5, self.z_sanm + 1.48), lens_mm=58.0, fstop=2.2, focus_pt=(25.5, 226.5, self.z_sanm + 1.48))
                return "S13c_Montage_Dusk_Grin"

        # ===================================================================
        # ACT 4: OUTDOOR CAMPUS PARTY BASKETBALL GAME (`S09_SAN_M`, 50 POINTS!)
        # ===================================================================
        if t < t_act5:
            # Mount full Outdoor Party Cup Set on `S09_SAN_M`!
            self._set_mood("filmic_dusk", (25.5, 223.5, self.z_sanm + 1.6))
            for o in (self.scoreboard["root"], self.banner, self.dj_deck, self.court_lights_1, self.court_lights_2, self.court_balloons):
                set_tree_visible(o, True)
            # Dynamic LED Scoreboard progression: 00 -> 18 -> 50!
            if t < t_h3 + 0.55:
                self._set_scoreboard(0)
            elif t < t_s50 - 0.65:
                self._set_scoreboard(18)
            else:
                self._set_scoreboard(50)

            # Chef Sam ALWAYS at his red DJ booth on the left sideline!
            dj_pos = (19.5, 224.75, self.z_sanm)
            self._place_actor("chef_sam", dj_pos, -25.0, hat=True)

            if t < 30.45:
                # S14: High Diagonal Overview of Outdoor Sân M "CAMPUS PARTY GAME"!
                u = clamp01((t - t_act4) / max(0.2, 30.45 - t_act4))
                sample_lib_action(self.cast["chef_sam"]["rig"], "act_victory_groove", t, speed=1.1)
                self._update_face("chef_sam", frame, brow="happy", base_lid="open", default_mouth="smile")
                for idx, (k, pos, rz) in enumerate((
                    ("marcus", (27.2, 222.0, self.z_sanm), 25.0),
                    ("maya", (22.6, 223.0, self.z_sanm), -30.0),
                    ("mr_cole", (30.5, 224.2, self.z_sanm), 40.0),
                    ("ex1", (24.0, 220.4, self.z_sanm), -15.0),
                    ("ex2", (28.8, 221.0, self.z_sanm), 20.0),
                    ("ex3", (30.2, 221.8, self.z_sanm), 55.0),
                )):
                    self._place_actor(k, pos, rz, hat=True)
                    sample_lib_action(self.cast[k]["rig"], "act_victory_groove", t + idx * 0.4, speed=1.15)
                    self._update_face(k, frame, brow="happy", base_lid="happy_crescent", default_mouth="smile")
                cam_loc = lerp3((17.8, 209.5, self.z_sanm + 8.5), (23.5, 211.8, self.z_sanm + 6.2), u)
                aim_camera_at(self.cam, cam_loc, (25.5, 225.5, self.z_sanm + 3.0), lens_mm=26.0, fstop=3.2)
                return "S14_Outdoor_PartyCup_Wide"

            if t < t_taunt:
                # S15: Leo walks calmly onto the party court with NO party hat!
                u = clamp01((t - 30.45) / max(0.2, t_taunt - 30.45))
                leo_y = lerp(217.5, 221.0, u)
                self._place_actor("leo", (25.0, leo_y, self.z_sanm), 180.0, hat=False)
                sample_lib_action(self.cast["leo"]["rig"], "act_walk_natural", t, speed=1.05)
                lxy = aim_character_gaze(self.cast["leo"], (26.6, 222.0, self.z_sanm + 1.5))
                self._update_face("leo", frame, brow="neutral", base_lid="open", default_mouth="closed", look_xy=lxy)
                # Marcus & party players looking over and snickering
                self._place_actor("marcus", (26.6, 222.0, self.z_sanm), face_toward_deg((26.6, 222.0), (25.0, leo_y)), hat=True)
                sample_lib_action(self.cast["marcus"]["rig"], "act_smug_lean", t, loop=True)
                self._update_face("marcus", frame, brow="smug", base_lid="half_smug", default_mouth="smirk")
                for idx, (k, pos) in enumerate((("ex1", (28.0, 223.2, self.z_sanm)), ("ex2", (22.6, 223.4, self.z_sanm)), ("maya", (29.2, 222.0, self.z_sanm)))):
                    self._place_actor(k, pos, face_toward_deg((pos[0], pos[1]), (25.0, leo_y)), hat=True)
                    sample_lib_action(self.cast[k]["rig"], "act_victory_groove", t + idx * 0.3, speed=0.85)
                    self._update_face(k, frame, brow="happy", base_lid="open", default_mouth="smile")
                cam_loc = lerp3((23.2, 223.8, self.z_sanm + 1.55), (23.5, 224.2, self.z_sanm + 1.58), u)
                aim_camera_at(self.cam, cam_loc, (25.2, leo_y, self.z_sanm + 1.38), lens_mm=40.0, fstop=2.4, focus_pt=(25.0, leo_y, self.z_sanm + 1.45))
                return "S15_Leo_Enters_PartyCourt"

            # Shared partner-first staging on Sân M court for S16–S17 (taunt) & S20 (confrontation)!
            stage = compute_dialogue_staging((25.5, 222.0), self.z_sanm, axis_deg=12.0, spacing_m=1.75, cam_side=-1)
            leo_dlg_p, leo_dlg_rz = stage["actor_a"]["loc"], stage["actor_a"]["rot_z_deg"]
            mar_dlg_p, mar_dlg_rz = stage["actor_b"]["loc"], stage["actor_b"]["rot_z_deg"]

            if t < t_h3 - 0.92:
                # S16: True 180° OTS on Marcus pointing & laughing ("Hey! Who's the nerd with no party hat?")
                u = clamp01((t - t_taunt) / max(0.2, (t_h3 - 0.92) - t_taunt))
                self._place_actor("leo", leo_dlg_p, leo_dlg_rz, hat=False)
                sample_lib_action(self.cast["leo"]["rig"], "act_idle_breathe", t)
                self._place_actor("marcus", mar_dlg_p, mar_dlg_rz, hat=True)
                sample_lib_action(self.cast["marcus"]["rig"], "act_point_accuse", t - t_taunt, speed=0.95, loop=True)
                lxy_m = aim_character_gaze(self.cast["marcus"], (leo_dlg_p[0], leo_dlg_p[1], leo_dlg_p[2] + 1.50))
                self._update_face("marcus", frame, brow="smug", base_lid="half_smug", default_mouth="smirk", look_xy=lxy_m, speaking_role="marcus")
                lxy_l = aim_character_gaze(self.cast["leo"], (mar_dlg_p[0], mar_dlg_p[1], mar_dlg_p[2] + 1.50))
                self._update_face("leo", frame, brow="deadpan", base_lid="open", default_mouth="closed", look_xy=lxy_l)
                shot = shot_ots(mar_dlg_p, leo_dlg_p, cam_side=-1, lens_mm=52.0, fstop=2.4, u=u)
                apply_shot(self.cam, shot)
                return "S16_Marcus_Taunt_OTS"

            if t < t_h3:
                # S17: Reverse 180° CU on Leo catching the ball ("Then I got the ball.")
                u = clamp01((t - (t_h3 - 0.92)) / 0.92)
                self._place_actor("leo", leo_dlg_p, leo_dlg_rz, hat=False)
                pose_hold_basketball(self.cast["leo"]["rig"], t)
                self.ball.location = Vector((leo_dlg_p[0] + 0.34, leo_dlg_p[1] + 0.14, leo_dlg_p[2] + 1.08))
                set_tree_visible(self.ball, True)
                self._place_actor("marcus", mar_dlg_p, mar_dlg_rz, hat=True)
                sample_lib_action(self.cast["marcus"]["rig"], "act_smug_lean", t)
                lxy_l = aim_character_gaze(self.cast["leo"], (mar_dlg_p[0], mar_dlg_p[1], mar_dlg_p[2] + 1.50))
                self._update_face("leo", frame, brow="angry", base_lid="open", default_mouth="closed", look_xy=lxy_l, speaking_role="leo")
                shot = shot_closeup(leo_dlg_p, mar_dlg_p, cam_side=-1, lens_mm=68.0, fstop=2.2, u=u)
                apply_shot(self.cam, shot)
                return "S17_Leo_GotBall_CU"

            if t < t_dj:
                # S18: 50-POINT TAKEOVER! ("HUSS! HUSS! HUSS! Fifty points. All by myself.")
                dt = t - t_h3
                if dt < 1.25:
                    # 18a: High-velocity drive + jump shot + 3x "HUSS!" + speedlines + slash arc!
                    u = clamp01(dt / 1.25)
                    ly = lerp(221.2, 224.2, u)
                    self._place_actor("leo", (25.5, ly, self.z_sanm + 0.45 * max(0.0, math.sin(math.pi * (u - 0.35) / 0.65))), 180.0, hat=False)
                    if u < 0.45:
                        sample_lib_action(self.cast["leo"]["rig"], "act_sprint_urgent", dt, speed=1.25)
                    else:
                        sample_lib_action(self.cast["leo"]["rig"], "act_throw_overhand", dt - 0.55, speed=1.1, loop=False)
                    lxy = aim_character_gaze(self.cast["leo"], self.hoop_rim)
                    self._update_face("leo", frame, brow="angry", base_lid="open", default_mouth="closed", look_xy=lxy)
                    # Ball arcs into rim
                    bp = Vector((25.5, ly + 0.3, self.z_sanm + 1.9)).lerp(self.hoop_rim, smoothstep((u - 0.42) / 0.58))
                    bp.z += 1.45 * math.sin(math.pi * clamp01((u - 0.42) / 0.58))
                    self.ball.location = bp
                    set_tree_visible(self.ball, True)
                    # Shocked defenders watching helplessly
                    for k, pos in (("marcus", (27.4, 223.2, self.z_sanm)), ("ex1", (23.6, 223.8, self.z_sanm))):
                        self._place_actor(k, pos, face_toward_deg((pos[0], pos[1]), (25.5, ly)), hat=True)
                        sample_lib_action(self.cast[k]["rig"], "act_dodge_duck", dt, speed=0.9)
                        self._update_face(k, frame, brow="shock", base_lid="open", default_mouth="shock_O")
                    hit, _ = self._drive_huss_popup(t, t_h3, (25.5, ly, self.z_sanm + 1.85))
                    set_tree_visible(self.vfx_speed, True)
                    self.vfx_speed.rotation_euler = (0.0, 0.0, math.radians((frame * 23) % 360))
                    if u > 0.50:
                        self.vfx_slash.location = Vector((25.5, 226.4, self.z_sanm + 2.85))
                        self.vfx_slash.rotation_euler = (math.radians(78), 0.0, math.radians(u * 120))
                        set_tree_visible(self.vfx_slash, True)
                    cam_loc = self._apply_cam_shake(lerp3((23.4, 218.2, self.z_sanm + 1.35), (24.2, 220.0, self.z_sanm + 1.62), u), t, 0.06 if hit else 0.02)
                    aim_camera_at(self.cam, cam_loc, (25.5, 226.5, self.z_sanm + 2.65), lens_mm=30.0, fstop=2.6)
                    return "S18a_Takeover_HUSS_Shot"
                else:
                    # 18b: Scoreboard hits 50 + Impact Flash + Leo Victory Celebration!
                    u = clamp01((dt - 1.25) / max(0.2, (t_dj - t_h3) - 1.25))
                    self._place_actor("leo", (25.5, 224.8, self.z_sanm), 0.0, hat=False)
                    sample_lib_action(self.cast["leo"]["rig"], "act_victory_groove", dt - 1.25, speed=1.15)
                    self._update_face("leo", frame, brow="happy", base_lid="happy_crescent", default_mouth="smile", speaking_role="leo")
                    if abs(t - (t_s50 - 0.35)) < 0.14:
                        set_tree_visible(self.vfx_flash, True)
                    cam_loc = lerp3((25.5, 219.6, self.z_sanm + 1.65), (25.5, 220.4, self.z_sanm + 1.85), u)
                    # Frame BOTH Leo celebrating AND the glowing LED Scoreboard `PARTY 00 - LEO 50` above him!
                    aim_camera_at(self.cam, cam_loc, (25.5, 227.5, self.z_sanm + 3.25), lens_mm=30.0, fstop=2.8, focus_pt=(25.5, 225.0, self.z_sanm + 1.8))
                    return "S18b_Score50_Celebration"

            if t < t_dlg:
                # S19: HARD RECORD SCRATCH! Chef Sam frozen upright above his red DJ booth -> Whole court silent!
                if t < t_dj + 1.75:
                    u = clamp01((t - t_dj) / 1.75)
                    # Upright shock freeze (hands thrown wide above turntables, never hidden behind speaker!)
                    reset_pose(self.cast["chef_sam"]["rig"])
                    pb = self.cast["chef_sam"]["rig"].pose.bones
                    _pb_loc(pb, "Hips", 0.0, 0.0, 0.04)
                    _pb_rot(pb, "Chest", -8.0, 0.0, 0.0)
                    _pb_rot(pb, "UpperArm.L", -52.0, 0.0, 48.0)
                    _pb_rot(pb, "Forearm.L", -36.0, 0.0, 12.0)
                    _pb_rot(pb, "UpperArm.R", -52.0, 0.0, -48.0)
                    _pb_rot(pb, "Forearm.R", -36.0, 0.0, -12.0)
                    lxy = aim_character_gaze(self.cast["chef_sam"], (25.5, 224.8, self.z_sanm + 1.5))
                    self._update_face("chef_sam", frame, brow="shock", base_lid="open", default_mouth="shock_O", pupil_variant="tiny", look_xy=lxy, sweat=True)
                    if u < 0.78:
                        self.vfx_exclam.location = Vector((dj_pos[0], dj_pos[1], self.z_sanm + 2.15))
                        pop = 1.15 if u < 0.15 else 1.0
                        self.vfx_exclam.scale = (0.48 * pop, 0.48 * pop, 1.0)
                        set_tree_visible(self.vfx_exclam, True)
                    lens = lerp(42.0, 62.0, smoothstep(min(1.0, u * 2.2)))  # Snappy Punch-Zoom!
                    cam_loc = (20.45, 222.0, self.z_sanm + 1.66)
                    self._light_hero_face(cam_loc, (dj_pos[0], dj_pos[1], self.z_sanm + 1.44), energy=190.0)
                    aim_camera_at(self.cam, cam_loc, (dj_pos[0], dj_pos[1], self.z_sanm + 1.38), lens_mm=lens, fstop=2.2, focus_pt=(dj_pos[0], dj_pos[1], self.z_sanm + 1.46))
                    return "S19a_DJ_ChefSam_ShockFreeze"
                else:
                    # Silent shocked spectators all staring at Leo!
                    u = clamp01((t - (t_dj + 1.75)) / max(0.2, t_dlg - (t_dj + 1.75)))
                    for k, pos in (
                        ("maya", (27.4, 223.8, self.z_sanm)),
                        ("mr_cole", (29.0, 224.4, self.z_sanm)),
                        ("ex1", (28.2, 222.4, self.z_sanm)),
                        ("ex2", (29.8, 223.0, self.z_sanm)),
                    ):
                        self._place_actor(k, pos, face_toward_deg((pos[0], pos[1]), (24.8, 222.0)), hat=True)
                        sample_lib_action(self.cast[k]["rig"], "act_idle_breathe", t, speed=0.25)
                        lxy = aim_character_gaze(self.cast[k], (24.8, 222.0, self.z_sanm + 1.5))
                        self._update_face(k, frame, brow="shock", base_lid="open", default_mouth="shock_O", pupil_variant="tiny", look_xy=lxy)
                    cam_loc = lerp3((24.6, 220.4, self.z_sanm + 1.55), (25.2, 220.8, self.z_sanm + 1.55), u)
                    aim_camera_at(self.cam, cam_loc, (28.3, 223.5, self.z_sanm + 1.48), lens_mm=44.0, fstop=2.6, focus_pt=(28.0, 223.4, self.z_sanm + 1.48))
                    return "S19b_Court_Dead_Silence"

            # S20: GOLDEN STANDARD 180° DIALOGUE (Marcus confronts Leo in front of PARTY 00 - LEO 50!)
            self._place_actor("leo", leo_dlg_p, leo_dlg_rz, hat=False)
            self._place_actor("marcus", mar_dlg_p, mar_dlg_rz, hat=True)
            if t < 45.65:
                # 20a: 90° Profile Confrontation Establisher (`shot_profile_90`)
                u = clamp01((t - t_dlg) / max(0.2, 45.65 - t_dlg))
                sample_lib_action(self.cast["leo"]["rig"], "act_idle_breathe", t)
                sample_lib_action(self.cast["marcus"]["rig"], "act_walk_natural" if u < 0.45 else "act_idle_breathe", t)
                lxy_l = aim_character_gaze(self.cast["leo"], (mar_dlg_p[0], mar_dlg_p[1], mar_dlg_p[2] + 1.50))
                lxy_m = aim_character_gaze(self.cast["marcus"], (leo_dlg_p[0], leo_dlg_p[1], leo_dlg_p[2] + 1.50))
                self._update_face("leo", frame, brow="smug", base_lid="half_smug", default_mouth="smirk", look_xy=lxy_l)
                self._update_face("marcus", frame, brow="worried", base_lid="open", default_mouth="frown", look_xy=lxy_m, sweat=True)
                shot = shot_profile_90(leo_dlg_p, mar_dlg_p, cam_side=-1, lens_mm=44.0, fstop=2.8, u=u)
                apply_shot(self.cam, shot)
                return "S20a_Dialogue_Profile90"
            elif t < 47.42:
                # 20b: True 180° OTS on Marcus ("Bro... when did you get so good?")
                u = clamp01((t - 45.65) / max(0.2, 47.42 - 45.65))
                sample_lib_action(self.cast["leo"]["rig"], "act_idle_breathe", t)
                sample_lib_action(self.cast["marcus"]["rig"], "act_idle_breathe", t)
                lxy_m = aim_character_gaze(self.cast["marcus"], (leo_dlg_p[0], leo_dlg_p[1], leo_dlg_p[2] + 1.50))
                self._update_face("marcus", frame, brow="shock", base_lid="open", default_mouth="shock_O", look_xy=lxy_m, sweat=True, speaking_role="marcus")
                lxy_l = aim_character_gaze(self.cast["leo"], (mar_dlg_p[0], mar_dlg_p[1], mar_dlg_p[2] + 1.50))
                self._update_face("leo", frame, brow="smug", base_lid="half_smug", default_mouth="smirk", look_xy=lxy_l)
                shot = shot_ots(mar_dlg_p, leo_dlg_p, cam_side=-1, lens_mm=52.0, fstop=2.4, u=u)
                apply_shot(self.cam, shot)
                return "S20b_Marcus_Asks_OTS"
            else:
                # 20c: Reverse 180° Close-Up on Leo ("I told him the truth. While you were out partying.") + Scoreboard 50 bokeh!
                u = clamp01((t - 47.42) / max(0.2, t_act5 - 47.42))
                sample_lib_action(self.cast["leo"]["rig"], "act_smug_lean", t)
                sample_lib_action(self.cast["marcus"]["rig"], "act_idle_breathe", t)
                lxy_l = aim_character_gaze(self.cast["leo"], (mar_dlg_p[0], mar_dlg_p[1], mar_dlg_p[2] + 1.50))
                wink = t > t_punch + 0.72
                self._update_face("leo", frame, brow="smug", base_lid="happy_crescent" if wink else "half_smug", default_mouth="smirk", look_xy=lxy_l, speaking_role="leo")
                shot = shot_closeup(leo_dlg_p, mar_dlg_p, cam_side=-1, lens_mm=68.0, fstop=2.2, u=u)
                apply_shot(self.cam, shot)
                return "S20c_Leo_Punchline_CU"

        # ===================================================================
        # ACT 5: UNEXPECTED FALLOUT — THE WHOLE SCHOOL GRINDS!
        # ===================================================================
        if t < 55.25:
            # S21: Eerie silent night walk across FLAT dark empty Block A Courtyard (dropped party hats!)
            u = clamp01((t - t_act5) / max(0.2, 55.25 - t_act5))
            self._set_mood("filmic_dark_academia", (76.5, 7.2, self.z_plaza + 1.4))
            for dh in self.dropped_hats:
                set_tree_visible(dh, True)
            lx = lerp(73.2, 77.6, u)
            leo_p = (lx, 7.2, self.z_plaza)
            self._place_actor("leo", leo_p, -90.0, hat=False)
            sample_lib_action(self.cast["leo"]["rig"], "act_walk_natural", t, speed=0.88)
            look_t = (lx + 3.0, 7.2 + 3.5 * math.sin(u * 4.5), self.z_plaza + 1.5)
            lxy = aim_character_gaze(self.cast["leo"], look_t)
            self._update_face("leo", frame, brow="worried", base_lid="open", default_mouth="frown", look_xy=lxy, speaking_role="leo")
            if u > 0.55:
                self.vfx_question.location = Vector((lx, 7.2, self.z_plaza + 2.22))
                self.vfx_question.scale = (0.45, 0.45, 1.0)
                set_tree_visible(self.vfx_question, True)
            if u < 0.62:
                cam_loc = (lx + 2.4, 4.0, self.z_plaza + 1.58)
                self._light_hero_face(cam_loc, (lx, 7.2, self.z_plaza + 1.4), energy=150.0)
                aim_camera_at(self.cam, cam_loc, (lx, 7.2, self.z_plaza + 1.32), lens_mm=34.0, fstop=2.4, focus_pt=(lx, 7.2, self.z_plaza + 1.4))
                return "S21a_EmptyCampus_NightWalk"
            else:
                cam_loc = (lx + 1.65, 5.65, self.z_plaza + 1.50)
                self._light_hero_face(cam_loc, (lx, 7.2, self.z_plaza + 1.48), energy=175.0)
                aim_camera_at(self.cam, cam_loc, (lx, 7.2, self.z_plaza + 1.48), lens_mm=62.0, fstop=2.2, focus_pt=(lx, 7.2, self.z_plaza + 1.48))
                return "S21b_Leo_Confused_CU"

        if t < t_maya_g:
            # S22: Glowing Campus Facade Silhouette Windows pulsing with "HUSS! HUSS! HUSS!" + Leo on FLAT courtyard!
            self._set_mood("filmic_dark_academia", (76.5, 10.0, self.z_plaza + 6.0))
            set_tree_visible(self.tower_windows, True)
            pulse = 1.0 + (0.07 * abs(math.sin((t - t_h4) * 10.2)) if t >= t_h4 else 0.0)
            self.tower_windows.scale = (pulse, 1.0, pulse)
            self._place_actor("leo", (76.5, 7.4, self.z_plaza), 180.0, hat=False)
            sample_lib_action(self.cast["leo"]["rig"], "act_shock_recoil", max(0.0, t - t_h4), loop=False)
            lxy = aim_character_gaze(self.cast["leo"], (76.5, 22.8, self.z_plaza + 10.0))
            self._update_face("leo", frame, brow="shock", base_lid="open", default_mouth="shock_O", pupil_variant="tiny", look_xy=lxy, speaking_role="leo")

            if t < t_h4 + 0.55:
                u = clamp01((t - 55.25) / max(0.2, (t_h4 + 0.55) - 55.25))
                hit, _ = self._drive_huss_popup(t, t_h4, (76.5, 21.5, self.z_plaza + 7.2))
                cam_loc = self._apply_cam_shake((76.5, -0.5, self.z_plaza + 2.0), t, 0.05 if hit else 0.01)
                self._light_hero_face(cam_loc, (76.5, 7.4, self.z_plaza + 1.5), energy=150.0)
                aim_camera_at(self.cam, cam_loc, (76.5, 22.8, lerp(4.8, 9.2, u)), lens_mm=28.0, fstop=2.8)
                return "S22a_TowerG_LitWindows_HUSS"
            else:
                u = clamp01((t - (t_h4 + 0.55)) / max(0.2, t_maya_g - (t_h4 + 0.55)))
                self._drive_huss_popup(t, t_h4, (76.5, 8.1, self.z_plaza + 2.1))
                cam_loc = lerp3((75.6, 9.4, self.z_plaza + 1.38), (75.8, 9.2, self.z_plaza + 1.44), u)
                self._light_hero_face(cam_loc, (76.5, 7.4, self.z_plaza + 1.50), energy=190.0)
                aim_camera_at(self.cam, cam_loc, (76.5, 7.4, self.z_plaza + 1.50), lens_mm=66.0, fstop=2.2, focus_pt=(76.5, 7.4, self.z_plaza + 1.50))
                return "S22b_Leo_Shocked_CU"

        if t < t_marc_k:
            # S23a: Maya practicing electric guitar on yellow mat!
            u = clamp01((t - t_maya_g) / max(0.2, t_marc_k - t_maya_g))
            self._set_mood("filmic_dark_academia", (75.5, 31.5, self.z_lobbya + 1.4))
            set_tree_visible(self.maya_mat, True)
            set_tree_visible(self.guitar, True)
            set_tree_visible(self.warm_lamp, True)
            self.warm_lamp.location = Vector((74.2, 29.5, self.z_lobbya + 2.8))
            self._place_actor("maya", (75.5, 31.5, self.z_lobbya + 0.03), 12.0, hat=False)
            pose_guitar_jam(self.cast["maya"]["rig"], t)
            lxy = aim_character_gaze(self.cast["maya"], (75.1, 30.8, self.z_lobbya + 1.0))
            self._update_face("maya", frame, brow="angry", base_lid="open", default_mouth="smile", look_xy=lxy, sweat=True)
            cam_loc = lerp3((74.6, 28.4, self.z_lobbya + 1.35), (75.2, 28.6, self.z_lobbya + 1.40), u)
            aim_camera_at(self.cam, cam_loc, (75.5, 31.5, self.z_lobbya + 1.25), lens_mm=42.0, fstop=2.2, focus_pt=(75.5, 31.5, self.z_lobbya + 1.35))
            return "S23a_Maya_ElectricGuitar"

        if t < t_cole_p:
            # S23b: Marcus training karate on crimson heavy punching bag in Gym (3/4 front-side angle!)
            u = clamp01((t - t_marc_k) / max(0.2, t_cole_p - t_marc_k))
            self._set_mood("filmic_dark_academia", (138.5, 123.5, self.z_gym + 1.4))
            set_tree_visible(self.punch_bag, True)
            set_tree_visible(self.warm_lamp, True)
            self.warm_lamp.location = Vector((137.0, 124.8, self.z_gym + 2.8))
            self._place_actor("marcus", (138.5, 123.52, self.z_gym), 180.0, hat=False)
            sample_lib_action(self.cast["marcus"]["rig"], "act_slap_swat", t - t_marc_k, speed=1.45, loop=True)
            swing = 16.0 * abs(math.sin((t - t_marc_k) * 4.8))
            self.punch_bag.rotation_euler = (math.radians(-swing), 0.0, 0.0)
            lxy = aim_character_gaze(self.cast["marcus"], (138.5, 124.2, self.z_gym + 1.45))
            self._update_face("marcus", frame, brow="angry", base_lid="open", default_mouth="frown", look_xy=lxy, sweat=True)
            cam_loc = lerp3((136.3, 125.0, self.z_gym + 1.46), (136.5, 124.8, self.z_gym + 1.48), u)
            self._light_hero_face(cam_loc, (138.5, 123.7, self.z_gym + 1.42), energy=140.0)
            aim_camera_at(self.cam, cam_loc, (138.5, 123.9, self.z_gym + 1.38), lens_mm=34.0, fstop=2.4, focus_pt=(138.5, 123.7, self.z_gym + 1.40))
            return "S23b_Marcus_KarateBag"

        if t < 65.85:
            # S23c: Principal Mr. Cole pumping intense belly-down push-ups centered on his pink mat!
            u = clamp01((t - t_cole_p) / max(0.2, 65.85 - t_cole_p))
            self._set_mood("filmic_dark_academia", (78.5, 31.5, self.z_lobbya + 1.0))
            set_tree_visible(self.cole_mat, True)
            set_tree_visible(self.warm_lamp, True)
            self.warm_lamp.location = Vector((77.0, 29.8, self.z_lobbya + 2.5))
            self._place_actor("mr_cole", (78.5, 31.5, self.z_lobbya + 0.03), 65.0, hat=False)
            pose_pushups(self.cast["mr_cole"]["rig"], t - t_cole_p)
            self._update_face("mr_cole", frame, brow="angry", base_lid="open", default_mouth="frown", sweat=True)
            cam_loc = lerp3((76.1, 29.2, self.z_lobbya + 0.88), (76.4, 29.5, self.z_lobbya + 0.84), u)
            self._light_hero_face(cam_loc, (78.8, 31.6, self.z_lobbya + 0.45), energy=150.0)
            aim_camera_at(self.cam, cam_loc, (78.85, 31.65, self.z_lobbya + 0.45), lens_mm=30.0, fstop=2.4, focus_pt=(78.8, 31.6, self.z_lobbya + 0.45))
            return "S23c_PrincipalCole_Pushups"

        if t < t_act6:
            # S24: Whole school grinding — Leo smiling proudly on quiet S09_SAN_M court!
            u = clamp01((t - 65.85) / max(0.2, t_act6 - 65.85))
            self._set_mood("filmic_twilight", (25.5, 221.5, self.z_sanm + 1.4))
            self._place_actor("leo", (25.5, 221.5, self.z_sanm), 10.0, hat=False)
            pose_hold_basketball(self.cast["leo"]["rig"], t)
            self.ball.location = Vector((25.84, 221.25, self.z_sanm + 1.05))
            set_tree_visible(self.ball, True)
            cam_loc = lerp3((25.2, 219.2, self.z_sanm + 1.46), (25.4, 219.5, self.z_sanm + 1.48), u)
            self._light_hero_face(cam_loc, (25.5, 221.5, self.z_sanm + 1.48), energy=190.0)
            lxy = aim_character_gaze(self.cast["leo"], cam_loc)
            self._update_face("leo", frame, brow="happy", base_lid="open", default_mouth="smile", look_xy=lxy, speaking_role="leo")
            aim_camera_at(self.cam, cam_loc, (25.5, 221.5, self.z_sanm + 1.48), lens_mm=58.0, fstop=2.2, focus_pt=(25.5, 221.5, self.z_sanm + 1.48))
            return "S24_Leo_Proud_Smile"

        # ===================================================================
        # ACT 6: PLOT TWIST & LOOPABLE MILO DISCO FINALE (`S09_SAN_M`)!
        # ===================================================================
        if t < t_lights:
            # S25: Lonely Friday Night — Leo sitting slumped alone on wooden bench in dark court!
            u = clamp01((t - t_act6) / max(0.2, t_lights - t_act6))
            self._set_mood("filmic_dark_academia", (25.5, 222.5, self.z_sanm + 1.1))
            set_tree_visible(self.bench, True)
            self._place_actor("leo", (25.5, 222.25, self.z_sanm), 0.0, hat=False)
            pose_sit_bench(self.cast["leo"]["rig"], t)
            # Looking down at his own shoes in defeat!
            lxy = aim_character_gaze(self.cast["leo"], (25.5, 221.0, self.z_sanm + 0.15))
            self._update_face("leo", frame, brow="sad", base_lid="half_tired", default_mouth="frown", look_xy=lxy, speaking_role="leo")
            cam_loc = lerp3((24.2, 219.2, self.z_sanm + 1.25), (23.8, 218.8, self.z_sanm + 1.25), u)
            aim_camera_at(self.cam, cam_loc, (25.5, 222.2, self.z_sanm + 0.98), lens_mm=44.0, fstop=2.4, focus_pt=(25.5, 222.2, self.z_sanm + 1.05))
            return "S25_FridayNight_LonelyBench"

        # S26: STRING LIGHTS SNAP ON + MILO DISCO PARTY FINALE!
        self._set_mood("filmic_dark_academia", (25.8, 221.2, self.z_sanm + 1.3))
        for o in (self.finale_table, self.finale_lights, self.finale_disco, self.milo_hat):
            set_tree_visible(o, True)
        self.finale_disco.rotation_euler = (0.0, 0.0, (t - t_lights) * 3.6)

        # Place Milo grooving on top of the round party table!
        milo_fin_p = (26.55, 221.2, self.z_sanm + 0.81)
        self.milo["rig"].location = Vector(milo_fin_p)
        self.milo["rig"].rotation_euler = (0.0, 0.0, math.radians(-18.0 + 14.0 * math.sin((t - t_lights) * 7.5)))
        if int((t - t_lights) * 1.4) % 2 == 0:
            sample_lib_action(self.milo["rig"], "act_cat_beg_paw", t - t_lights, speed=1.35)
        else:
            sample_lib_action(self.milo["rig"], "act_cat_pounce_leap", t - t_lights, speed=1.25)
        set_character_face(self.milo["face"], "cat_smug.png")

        if t < t_milo_r:
            # 26a: String lights SNAP ON! Leo jumps up wearing a bright party hat grinning!
            u = clamp01((t - t_lights) / max(0.2, t_milo_r - t_lights))
            self._place_actor("leo", (25.0, 221.2, self.z_sanm), -12.0, hat=True)
            sample_lib_action(self.cast["leo"]["rig"], "act_victory_groove", t - t_lights, speed=1.15)
            cam_loc = lerp3((24.6, 218.2, self.z_sanm + 1.45), (24.8, 218.5, self.z_sanm + 1.48), u)
            lxy = aim_character_gaze(self.cast["leo"], cam_loc)
            self._update_face("leo", frame, brow="happy", base_lid="happy_crescent", default_mouth="smile", look_xy=lxy, speaking_role="leo")
            if t - t_lights < 0.16:
                set_tree_visible(self.vfx_flash, True)
            aim_camera_at(self.cam, cam_loc, (25.0, 221.2, self.z_sanm + 1.45), lens_mm=44.0, fstop=2.4, focus_pt=(25.0, 221.2, self.z_sanm + 1.48))
            return "S26a_LightsSnapOn_LeoHat"

        if t < 76.75:
            # 26b: Macro Insert on Milo the Campus Cat jamming under spinning disco lights!
            u = clamp01((t - t_milo_r) / max(0.2, 76.75 - t_milo_r))
            self._place_actor("leo", (24.8, 221.3, self.z_sanm), -35.0, hat=True)
            sample_lib_action(self.cast["leo"]["rig"], "act_victory_groove", t, speed=1.2)
            shot = shot_prop_insert((milo_fin_p[0], milo_fin_p[1], milo_fin_p[2] + 0.28), (-0.18, -1.0), dist_m=1.42, lens_mm=62.0, fstop=2.0, u=u)
            apply_shot(self.cam, shot)
            return "S26b_Milo_Disco_MacroCU"

        # 26c: GRAND FINALE — Leo & Milo grooving together symmetrically under disco lights + final "HUSS! HUSS! HUSS!"!
        u = clamp01((t - 76.75) / max(0.2, self.tl["duration_s"] - 76.75))
        self._place_actor("leo", (25.15, 221.25, self.z_sanm), -10.0, hat=True)
        sample_lib_action(self.cast["leo"]["rig"], "act_victory_groove", t, speed=1.28)
        b_fin = abs(math.sin((t - 76.75) * 6.5))
        self.ball.location = Vector((24.65, 220.95, self.z_sanm + 0.13 + 0.72 * b_fin))
        set_tree_visible(self.ball, True)
        lxy = aim_character_gaze(self.cast["leo"], (milo_fin_p[0], milo_fin_p[1], milo_fin_p[2] + 0.35) if u < 0.45 else (25.85, 216.9, self.z_sanm + 1.45))
        self._update_face("leo", frame, brow="happy", base_lid="happy_crescent", default_mouth="smile", look_xy=lxy, speaking_role="leo")
        hit, _ = self._drive_huss_popup(t, t_h5, (25.85, 221.2, self.z_sanm + 1.78))
        base_cam = lerp3((25.85, 216.8, self.z_sanm + 1.38), (25.95, 217.2, self.z_sanm + 1.42), u)
        self._light_hero_face(base_cam, (25.85, 221.2, self.z_sanm + 1.30), energy=150.0)
        cam_loc = self._apply_cam_shake(base_cam, t, 0.045 if hit else 0.008)
        aim_camera_at(self.cam, cam_loc, (25.92, 221.2, self.z_sanm + 1.25), lens_mm=32.0, fstop=2.6, focus_pt=(25.9, 221.2, self.z_sanm + 1.25))
        return "S26c_GrandFinale_LeoAndMilo"


# ---------------------------------------------------------------------------
# Scout Contact Sheet (26 Hero Frames + LOS Check) & Full Chunked Render
# ---------------------------------------------------------------------------
def build_scout_sheet(eng: School02Scene) -> Path:
    import subprocess

    SCOUT_DIR.mkdir(parents=True, exist_ok=True)
    m = eng.m
    fps = eng.fps
    scout_times = [
        ("01_AerialDive", 0.55),
        ("02_LeoWink", 2.15),
        ("03_HUSS1", m["huss_1"] + 0.35),
        ("04_PlazaOver", 5.20),
        ("05_Canteen", 7.40),
        ("06_LobbyB", 8.95),
        ("07_MiloBday", m["milo_bday"] + 0.60),
        ("08_MiloCU", m["milo_bday"] + 1.55),
        ("09_LeoConf", 13.80),
        ("10_MayaParty", 16.80),
        ("11_MarcParty", 19.10),
        ("12_ColeDance", 21.40),
        ("13_ButNotMe", 23.35),
        ("14_GrindNite", m["huss_2"] + 0.35),
        ("15_GrindDay", m["huss_2"] + 1.65),
        ("16_GrindDusk", m["huss_2"] + 2.55),
        ("17_CourtWide", 28.50),
        ("18_LeoEnter", 32.30),
        ("19_MarcTaunt", m["marcus_taunt"] + 0.85),
        ("20_Takeover", m["huss_3"] + 0.65),
        ("21_Score50", m["score_50"] - 0.30),
        ("22_DJShock", m["dj_freeze_start"] + 0.55),
        ("23_DlgMarc", 46.40),
        ("24_DlgLeo50", 48.90),
        ("25_TowerG", m["huss_4"] + 0.25),
        ("26_MayaGtr", m["maya_guitar"] + 0.80),
        ("27_MarcBag", m["marcus_karate"] + 0.90),
        ("28_ColePush", m["cole_pushups"] + 0.90),
        ("29_Bench", m["act6_start"] + 1.20),
        ("30_Finale", m["huss_5"] + 0.35),
    ]
    # Fast scout resolution 360x640, 12 samples -> all 30 shots in ~15 seconds!
    eng.scene.render.resolution_x = 360
    eng.scene.render.resolution_y = 640
    eng.scene.eevee.taa_render_samples = 12

    tiles: list[tuple[str, Path]] = []
    for label, ts in scout_times:
        fr = max(1, min(int(eng.tl["total_frames"]) - 1, int(round(ts * fps))))
        shot_name = eng.pose_frame(fr)
        out_p = SCOUT_DIR / f"scout_{label}.jpg"
        eng.scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        tiles.append((f"{label} ({ts:.1f}s)", out_p))
        print(f"  [SCOUT] {label} @ {ts:.2f}s (f{fr}) -> {shot_name}", flush=True)

    sheet_p = EP_DIR / "school02_scout_sheet.jpg"
    manifest_p = SCOUT_DIR / "tiles.json"
    manifest_p.write_text(json.dumps([[lbl, str(p)] for lbl, p in tiles]), encoding="utf-8")
    stitch_code = (
        "import json, sys; from PIL import Image, ImageDraw\n"
        "tiles = json.load(open(sys.argv[1]))\n"
        "cols, rows, tw, th = 6, 5, 270, 480\n"
        "sheet = Image.new('RGB', (cols*tw, rows*th), (12, 14, 20))\n"
        "d = ImageDraw.Draw(sheet)\n"
        "for idx, (lbl, p) in enumerate(tiles):\n"
        "    im = Image.open(p).resize((tw, th), Image.Resampling.LANCZOS)\n"
        "    x, y = (idx % cols)*tw, (idx // cols)*th\n"
        "    sheet.paste(im, (x, y))\n"
        "    d.rectangle([x, y, x+220, y+28], fill=(10, 12, 18))\n"
        "    d.text((x+6, y+6), lbl, fill=(255, 236, 110))\n"
        "sheet.save(sys.argv[2], 'JPEG', quality=92)\n"
        "if len(sys.argv) > 3: sheet.save(sys.argv[3], 'JPEG', quality=92)\n"
    )
    py_venv = REPO_ROOT / "packages" / "pipeline" / ".venv" / "bin" / "python"
    cmd = [str(py_venv), "-c", stitch_code, str(manifest_p), str(sheet_p)]
    if ARTIFACT_DIR.exists():
        cmd.append(str(ARTIFACT_DIR / "school02_scout_sheet.jpg"))
    subprocess.run(cmd, check=True)
    print(f"SAVED 30-shot Scout Contact Sheet -> {sheet_p}", flush=True)
    return sheet_p


def render_range(eng: School02Scene, start_f: int, end_f: int) -> None:
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    rendered = 0
    for f in range(start_f, end_f + 1):
        out_p = FRAMES_DIR / f"frame_{f:05d}.jpg"
        if out_p.exists() and out_p.stat().st_size > 4000:
            continue
        eng.pose_frame(f)
        eng.scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        rendered += 1
        if rendered % 40 == 0 or f == end_f:
            el = time.time() - t0
            rate = rendered / max(0.01, el)
            rem = (end_f - f) / max(0.01, rate)
            print(f"  [RENDER] frame {f:05d}/{end_f:05d} | {rate:.2f} fps | chunk ETA {rem/60:.1f}m", flush=True)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["scout", "full"], default="scout")
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--end", type=int, default=0)
    args = ap.parse_args(argv)

    tl = json.loads((BUILD_DIR / "timeline.json").read_text(encoding="utf-8"))
    total_f = int(tl["total_frames"])
    eng = School02Scene(tl, width=720, height=1280, samples=16)

    if args.mode == "scout":
        build_scout_sheet(eng)
    else:
        e = args.end if args.end > 0 else total_f
        render_range(eng, max(1, args.start), min(total_f, e))


if __name__ == "__main__":
    main()
