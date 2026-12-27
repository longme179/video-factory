"""
Hybrid Animation Library & Blender 5.2 NLA Mixer (`motion_mixer.py` -> `assets/campus_studio/actions_lib.blend`).

Combines BOTH tracks specified in `docs/MOTION_CAMERA_VFX_BIBLE.md` & `docs/MOTION_PATTERNS.json`:
  - **Track A (Real Human Mocap):** Automatic BVH (`retarget_bvh_mocap`) & Mixamo FBX (`retarget_mixamo_fbx`)
    retargeting onto our standardized 19-bone Campus Studio Armature!
  - **Track B (Snappy Hand-Crafted Bezier Actions @ 24fps):** 16 reusable Actions built with genuine
    4-6f anticipation, 3-5f impact snap, 3-4f overshoot/settle, and 6-12f silhouette holds:
      Humanoid (12): `idle_breathe`, `walk_natural`, `sprint_urgent`, `stop_skid`, `shock_recoil`,
                     `point_accuse`, `slap_swat`, `dodge_duck`, `throw_overhand`, `victory_groove`,
                     `smug_lean`, `sit_desk`
      Campus Cat (4): `cat_trot`, `cat_pounce_leap`, `cat_beg_paw`, `cat_panic_paws`
  - **Blender 5.2 NLA Mixer (`queue_nla_action` / `load_action_from_lib`):** Seamlessly blends any sequence
    of Mocap + Snappy Actions on a character rig with configurable `blend_in`, `blend_out`, `scale`, & `repeat`!
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(REPO_ROOT / "packages" / "pipeline" / "src"))

import bpy
from mathutils import Vector

from vf_pipeline.campus_studio.characters import build_campus_cat, build_humanoid_cast
from vf_pipeline.campus_studio.motion_lib import (
    _set_loc,
    _set_rot,
    _smooth_action_curves,
    apply_cat_trot_and_hop,
    apply_double_take_shock,
    apply_viral_groove_dance,
    apply_walk_cycle,
    retarget_mixamo_fbx,
)

ACTIONS_BLEND = REPO_ROOT / "assets" / "campus_studio" / "actions_lib.blend"
ACTIONS_MANIFEST = REPO_ROOT / "assets" / "campus_studio" / "actions_manifest.json"
MOCAP_DIR = REPO_ROOT / "assets" / "campus_studio" / "mocap"

# CMU / Generic BVH -> 19-Bone Campus Studio Armature Mapping (case-insensitive matching!)
BVH_BONE_ALIASES: dict[str, tuple[str, ...]] = {
    "Hips": ("hips", "hip", "pelvis", "root"),
    "Spine": ("spine", "lowerback", "spine1", "abdomen"),
    "Chest": ("spine1", "spine2", "chest", "thorax", "upperback"),
    "Neck": ("neck", "neck1", "lowerneck", "upperneck"),
    "Head": ("head",),
    "Shoulder.L": ("leftshoulder", "lcollar", "lshoulder"),
    "UpperArm.L": ("leftarm", "leftupperarm", "lhumerus", "lshldr"),
    "Forearm.L": ("leftforearm", "lradius", "lforearm"),
    "Hand.L": ("lefthand", "lhand", "lwrist"),
    "Shoulder.R": ("rightshoulder", "rcollar", "rshoulder"),
    "UpperArm.R": ("rightarm", "rightupperarm", "rhumerus", "rshldr"),
    "Forearm.R": ("rightforearm", "rradius", "rforearm"),
    "Hand.R": ("righthand", "rhand", "rwrist"),
    "Thigh.L": ("leftupleg", "lfemur", "lthigh"),
    "Shin.L": ("leftleg", "ltibia", "lshin"),
    "Foot.L": ("leftfoot", "lfoot"),
    "Thigh.R": ("rightupleg", "rfemur", "rthigh"),
    "Shin.R": ("rightleg", "rtibia", "rshin"),
    "Foot.R": ("rightfoot", "rfoot"),
}


def _reset_pose(rig: bpy.types.Object) -> None:
    for b in rig.pose.bones:
        b.location = Vector((0.0, 0.0, 0.0))
        b.rotation_euler = (0.0, 0.0, 0.0)


def _new_action_on(rig: bpy.types.Object, action_name: str) -> bpy.types.Action:
    """Create a fresh Blender 5.2 Action bound cleanly to `rig` with Fake User enabled so it persists in `.blend`."""
    old = bpy.data.actions.get(action_name)
    if old is not None:
        bpy.data.actions.remove(old, do_unlink=True)
    act = bpy.data.actions.new(name=action_name)
    act.use_fake_user = True
    if rig.animation_data is None:
        rig.animation_data_create()
    rig.animation_data.action = act
    _reset_pose(rig)
    return act


def _finalize_action(rig: bpy.types.Object, act: bpy.types.Action, interp: str = "BEZIER") -> bpy.types.Action:
    _smooth_action_curves(rig, interp=interp)
    act.use_fake_user = True
    return act


# ---------------------------------------------------------------------------
# Snappy Hand-Crafted Bezier Action Authors (@ 24fps, Bible Timing Spec!)
# ---------------------------------------------------------------------------
def author_idle_breathe(rig: bpy.types.Object) -> bpy.types.Action:
    act = _new_action_on(rig, "act_idle_breathe")
    pb = rig.pose.bones
    for f, s in ((1, 0.0), (24, 1.0), (48, 0.0)):
        _set_loc(pb["Hips"], (0.010 * s, 0.0, 0.012 * s), f)
        _set_rot(pb["Chest"], -2.2 * s, 0.0, 2.0 * s, f)
        _set_rot(pb["Head"], 1.5 * s, 2.0 * s, 0.0, f + 2)
        _set_rot(pb["UpperArm.L"], -6.0 - 2.0 * s, 0.0, 9.0, f)
        _set_rot(pb["Forearm.L"], -18.0, 0.0, 0.0, f)
        _set_rot(pb["UpperArm.R"], -6.0 - 2.0 * s, 0.0, -9.0, f)
        _set_rot(pb["Forearm.R"], -18.0, 0.0, 0.0, f)
    return _finalize_action(rig, act)


def author_stop_skid(rig: bpy.types.Object) -> bpy.types.Action:
    """Urgent run brake skid: 4f anticipation lean back -> 4f sharp plant -> 4f elastic recovery settle."""
    act = _new_action_on(rig, "act_stop_skid")
    pb = rig.pose.bones
    # f1: running forward entry
    _set_loc(pb["Hips"], (0, 0, -0.02), 1)
    _set_rot(pb["Hips"], 14, 0, -8, 1)
    _set_rot(pb["Chest"], 12, 0, 8, 1)
    _set_rot(pb["Thigh.L"], -28, 0, 0, 1)
    _set_rot(pb["Thigh.R"], 24, 0, 0, 1)
    _set_rot(pb["UpperArm.L"], 24, 0, 16, 1)
    _set_rot(pb["UpperArm.R"], -24, 0, -16, 1)
    # f5: hard brake plant (leaning back, heels digging!)
    _set_loc(pb["Hips"], (0, 0.08, -0.14), 5)
    _set_rot(pb["Hips"], -18, 0, -16, 5)
    _set_rot(pb["Chest"], -16, 0, 10, 5)
    _set_rot(pb["Head"], 12, 0, 6, 6)
    _set_rot(pb["Thigh.L"], -44, 0, 8, 5)
    _set_rot(pb["Shin.L"], 48, 0, 0, 5)
    _set_rot(pb["Thigh.R"], 18, 0, -8, 5)
    _set_rot(pb["Shin.R"], 44, 0, 0, 5)
    _set_rot(pb["UpperArm.L"], -42, 0, 48, 5)
    _set_rot(pb["UpperArm.R"], -38, 0, -48, 5)
    # f10: overshoot dip -> f16: standing alert settle
    _set_loc(pb["Hips"], (0, 0.04, -0.04), 10)
    _set_loc(pb["Hips"], (0, 0.0, 0.0), 16)
    _set_rot(pb["Hips"], 0, 0, 0, 16)
    _set_rot(pb["Chest"], 0, 0, 0, 16)
    _set_rot(pb["Head"], 0, 0, 0, 17)
    _set_rot(pb["Thigh.L"], 0, 0, 0, 16)
    _set_rot(pb["Shin.L"], 0, 0, 0, 16)
    _set_rot(pb["Thigh.R"], 0, 0, 0, 16)
    _set_rot(pb["Shin.R"], 0, 0, 0, 16)
    _set_rot(pb["UpperArm.L"], -8, 0, 12, 16)
    _set_rot(pb["UpperArm.R"], -8, 0, -12, 16)
    return _finalize_action(rig, act)


def author_point_accuse(rig: bpy.types.Object) -> bpy.types.Action:
    """Dramatic Phoenix-Wright / Anime accusation: 4f pull-back -> 3f snappy thrust -> 10f silhouette hold!"""
    act = _new_action_on(rig, "act_point_accuse")
    pb = rig.pose.bones
    # f1: neutral
    _set_loc(pb["Hips"], (0, 0, 0), 1)
    _set_rot(pb["Chest"], 0, 0, 0, 1)
    _set_rot(pb["UpperArm.R"], -8, 0, -10, 1)
    _set_rot(pb["Forearm.R"], -20, 0, 0, 1)
    # f5: 4f anticipation wind-up
    _set_loc(pb["Hips"], (0.04, 0.04, -0.05), 5)
    _set_rot(pb["Chest"], -6, 0, -18, 5)
    _set_rot(pb["UpperArm.R"], 18, 0, -24, 5)
    _set_rot(pb["Forearm.R"], -78, 0, 0, 5)
    # f8: 3f SNAP THRUST (overshoot!)
    _set_loc(pb["Hips"], (-0.05, -0.06, -0.03), 8)
    _set_rot(pb["Chest"], 12, 0, 18, 8)
    _set_rot(pb["Head"], -8, 0, -12, 9)
    _set_rot(pb["UpperArm.R"], -78, 0, -22, 8)
    _set_rot(pb["Forearm.R"], -6, 0, 0, 8)
    _set_rot(pb["UpperArm.L"], 18, 0, 28, 8)
    _set_rot(pb["Forearm.L"], -36, 0, 0, 8)
    # f11..f22: settle & dramatic readability hold
    for f in (11, 22):
        _set_loc(pb["Hips"], (-0.03, -0.04, -0.02), f)
        _set_rot(pb["Chest"], 8, 0, 14, f)
        _set_rot(pb["UpperArm.R"], -70, 0, -24, f)
        _set_rot(pb["Forearm.R"], -10, 0, 0, f)
    return _finalize_action(rig, act)


def author_slap_swat(rig: bpy.types.Object) -> bpy.types.Action:
    """mref02 01.25s glasses-slap timing: 5f wind-up -> 4f impact snap -> 4f follow-through -> 8f smug hold!"""
    act = _new_action_on(rig, "act_slap_swat")
    pb = rig.pose.bones
    _set_rot(pb["Chest"], 0, 0, 0, 1)
    _set_rot(pb["UpperArm.R"], -10, 0, -12, 1)
    # f6: 5f anticipation coil back
    _set_loc(pb["Hips"], (0.04, 0.03, -0.04), 6)
    _set_rot(pb["Chest"], -6, 0, -26, 6)
    _set_rot(pb["UpperArm.R"], -28, 0, -68, 6)
    _set_rot(pb["Forearm.R"], -46, 0, 0, 6)
    # f10: 4f IMPACT SNAP across front!
    _set_loc(pb["Hips"], (-0.05, -0.06, -0.02), 10)
    _set_rot(pb["Chest"], 10, 0, 28, 10)
    _set_rot(pb["Head"], -4, 0, -16, 11)
    _set_rot(pb["UpperArm.R"], -66, 0, 14, 10)
    _set_rot(pb["Forearm.R"], -14, 0, 0, 10)
    # f14..f22: elastic follow-through & hold
    for f in (14, 22):
        _set_loc(pb["Hips"], (-0.03, -0.04, 0.0), f)
        _set_rot(pb["Chest"], 6, 0, 20, f)
        _set_rot(pb["UpperArm.R"], -44, 0, 8, f)
        _set_rot(pb["Forearm.R"], -28, 0, 0, f)
    return _finalize_action(rig, act)


def author_dodge_duck(rig: bpy.types.Object) -> bpy.types.Action:
    """Fast evasion duck/slide: 3f snap drop -> 8f crouched dodge -> 6f spring back up!"""
    act = _new_action_on(rig, "act_dodge_duck")
    pb = rig.pose.bones
    _set_loc(pb["Hips"], (0, 0, 0), 1)
    _set_rot(pb["Thigh.L"], 0, 0, 0, 1)
    _set_rot(pb["Shin.L"], 0, 0, 0, 1)
    _set_rot(pb["Thigh.R"], 0, 0, 0, 1)
    _set_rot(pb["Shin.R"], 0, 0, 0, 1)
    for f in (4, 12):
        _set_loc(pb["Hips"], (-0.06, 0.02, -0.22), f)
        _set_rot(pb["Hips"], 14, 6, -16, f)
        _set_rot(pb["Chest"], 18, -4, 12, f)
        _set_rot(pb["Thigh.L"], -54, 0, 10, f)
        _set_rot(pb["Shin.L"], 82, 0, 0, f)
        _set_rot(pb["Thigh.R"], -44, 0, -10, f)
        _set_rot(pb["Shin.R"], 74, 0, 0, f)
        _set_rot(pb["UpperArm.L"], -28, 0, 46, f)
        _set_rot(pb["UpperArm.R"], -28, 0, -46, f)
    _set_loc(pb["Hips"], (0, 0, 0.02), 17)
    _set_loc(pb["Hips"], (0, 0, 0.0), 20)
    _set_rot(pb["Hips"], 0, 0, 0, 20)
    _set_rot(pb["Chest"], 0, 0, 0, 20)
    _set_rot(pb["Thigh.L"], 0, 0, 0, 20)
    _set_rot(pb["Shin.L"], 0, 0, 0, 20)
    _set_rot(pb["Thigh.R"], 0, 0, 0, 20)
    _set_rot(pb["Shin.R"], 0, 0, 0, 20)
    return _finalize_action(rig, act)


def author_throw_overhand(rig: bpy.types.Object) -> bpy.types.Action:
    """Athletic overhand prop throw: 6f coil back -> 3f whip release -> 5f follow-through!"""
    act = _new_action_on(rig, "act_throw_overhand")
    pb = rig.pose.bones
    _set_loc(pb["Hips"], (0, 0, 0), 1)
    # f7: deep anticipation coil
    _set_loc(pb["Hips"], (0.05, 0.05, -0.06), 7)
    _set_rot(pb["Chest"], -14, 0, -28, 7)
    _set_rot(pb["UpperArm.R"], 48, 0, -56, 7)
    _set_rot(pb["Forearm.R"], -72, 0, 0, 7)
    _set_rot(pb["UpperArm.L"], -48, 0, 22, 7)
    # f10: 3f explosive whip release!
    _set_loc(pb["Hips"], (-0.06, -0.08, -0.02), 10)
    _set_rot(pb["Chest"], 18, 0, 26, 10)
    _set_rot(pb["UpperArm.R"], -88, 0, -18, 10)
    _set_rot(pb["Forearm.R"], -10, 0, 0, 10)
    _set_rot(pb["UpperArm.L"], 24, 0, 34, 10)
    # f15: follow-through & settle
    _set_loc(pb["Hips"], (-0.02, -0.04, 0.0), 15)
    _set_rot(pb["Chest"], 8, 0, 14, 15)
    _set_rot(pb["UpperArm.R"], -36, 0, -12, 15)
    _set_rot(pb["Forearm.R"], -24, 0, 0, 15)
    return _finalize_action(rig, act)


def author_smug_lean(rig: bpy.types.Object) -> bpy.types.Action:
    act = _new_action_on(rig, "act_smug_lean")
    pb = rig.pose.bones
    for f, s in ((1, 0.0), (18, 1.0), (36, 0.0)):
        _set_loc(pb["Hips"], (0.045 + 0.008 * s, 0.02, -0.02), f)
        _set_rot(pb["Hips"], -4, -6, 10, f)
        _set_rot(pb["Chest"], -6, 6, -8, f)
        _set_rot(pb["Head"], 4, -6 * s, 4, f + 2)
        _set_rot(pb["UpperArm.L"], -14, 0, 24, f)
        _set_rot(pb["Forearm.L"], -44, 0, 0, f)
        _set_rot(pb["UpperArm.R"], -18, 0, -22, f)
        _set_rot(pb["Forearm.R"], -48, 0, 0, f)
    return _finalize_action(rig, act)


def author_sit_desk(rig: bpy.types.Object) -> bpy.types.Action:
    """Classroom desk seated idle + writing arm motion (inspired by mref03/mref04!)."""
    act = _new_action_on(rig, "act_sit_desk")
    pb = rig.pose.bones
    for f, w in ((1, 0.0), (12, 1.0), (24, 0.0)):
        _set_loc(pb["Hips"], (0, 0, -0.26), f)
        _set_rot(pb["Chest"], 12, 0, 0, f)
        _set_rot(pb["Thigh.L"], -84, 0, 6, f)
        _set_rot(pb["Shin.L"], 84, 0, 0, f)
        _set_rot(pb["Thigh.R"], -84, 0, -6, f)
        _set_rot(pb["Shin.R"], 84, 0, 0, f)
        _set_rot(pb["UpperArm.L"], -36, 0, 18, f)
        _set_rot(pb["Forearm.L"], -48, 0, 0, f)
        _set_rot(pb["UpperArm.R"], -42 - 6 * w, 0, -16 + 4 * w, f)
        _set_rot(pb["Forearm.R"], -52 + 8 * w, 0, 0, f)
    return _finalize_action(rig, act)


def author_cat_actions(cat_rig: bpy.types.Object) -> list[str]:
    names = []
    # 1. cat_trot
    act = _new_action_on(cat_rig, "act_cat_trot")
    apply_cat_trot_and_hop(cat_rig, 1, 24)
    act.use_fake_user = True
    names.append(act.name)

    # 2. cat_pounce_leap
    act = _new_action_on(cat_rig, "act_cat_pounce_leap")
    apply_cat_trot_and_hop(cat_rig, 1, 28, hop_frame=10)
    act.use_fake_user = True
    names.append(act.name)

    # 3. cat_beg_paw
    act = _new_action_on(cat_rig, "act_cat_beg_paw")
    pb = cat_rig.pose.bones
    for f, p in ((1, -1.0), (8, 1.0), (16, -1.0), (24, 1.0)):
        _set_loc(pb["Pelvis"], (0, 0, -0.03), f)
        _set_rot(pb["Pelvis"], -22, 0, 0, f)
        _set_rot(pb["Chest"], -16, 0, 4 * p, f)
        _set_rot(pb["Head"], -12, 6 * p, 0, f + 1)
        _set_rot(pb["LegFL"], -52 + 22 * p, 0, 8, f)
        _set_rot(pb["LegFR"], -18, 0, 0, f)
        _set_rot(pb["Tail1"], -8, 0, 20 * p, f)
        _set_rot(pb["Tail2"], -6, 0, 24 * p, f + 2)
    _finalize_action(cat_rig, act)
    names.append(act.name)

    # 4. cat_panic_paws
    act = _new_action_on(cat_rig, "act_cat_panic_paws")
    pb = cat_rig.pose.bones
    for f, p in ((1, 0.0), (5, 1.0), (9, 0.0), (13, 1.0), (17, 0.0)):
        _set_loc(pb["Pelvis"], (0, 0, 0.09 * p), f)
        _set_rot(pb["Pelvis"], -26, 0, 0, f)
        _set_rot(pb["Chest"], -24, 0, 6 * (1 if p > 0.5 else -1), f)
        _set_rot(pb["LegFL"], -66 + 16 * p, 0, 16, f)
        _set_rot(pb["LegFR"], -66 - 16 * p, 0, -16, f)
        _set_rot(pb["Tail1"], 30, 0, 22 * (1 if p > 0.5 else -1), f)
    _finalize_action(cat_rig, act)
    names.append(act.name)
    return names


# ---------------------------------------------------------------------------
# Track A: Automatic BVH Mocap Retargeter (CMU / Open BVH -> 19-Bone Armature!)
# ---------------------------------------------------------------------------
def retarget_bvh_mocap(
    target_rig: bpy.types.Object,
    bvh_path: Path,
    action_name: str,
    *,
    max_frames: int = 96,
    target_fps: int = 24,
) -> bpy.types.Action:
    """Import an open BVH motion-capture file, map bones automatically, and bake a clean 24fps Blender Action!"""
    before = set(bpy.data.objects)
    bpy.ops.import_anim.bvh(filepath=str(bvh_path), global_scale=0.056, update_scene_fps=False, update_scene_duration=False)
    imported = [o for o in bpy.data.objects if o not in before]
    src_rig = next((o for o in imported if o.type == "ARMATURE"), None)
    if src_rig is None:
        raise RuntimeError(f"No armature found in BVH: {bvh_path}")

    # Normalize source bone names for robust matching across CMU / Mixamo / SFU BVH conventions
    src_lookup = {b.name.lower().replace("mixamorig:", "").replace("_", "").replace(" ", ""): b.name for b in src_rig.pose.bones}
    mapped = 0
    for dst_b, aliases in BVH_BONE_ALIASES.items():
        if dst_b not in target_rig.pose.bones:
            continue
        src_match = None
        for al in aliases:
            if al in src_lookup:
                src_match = src_lookup[al]
                break
        if src_match:
            c = target_rig.pose.bones[dst_b].constraints.new("COPY_ROTATION")
            c.target = src_rig
            c.subtarget = src_match
            c.target_space = "LOCAL"
            c.owner_space = "LOCAL"
            c.influence = 0.85 if "Arm" in dst_b or "Thigh" in dst_b else 0.70
            mapped += 1

    # Determine valid frame span from source action
    f_start, f_end = 1, max_frames
    if src_rig.animation_data and src_rig.animation_data.action:
        rng = src_rig.animation_data.action.frame_range
        f_start = max(1, int(rng[0]))
        f_end = min(f_start + max_frames - 1, max(f_start + 8, int(rng[1])))

    bpy.context.view_layer.objects.active = target_rig
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.select_all(action="SELECT")
    bpy.ops.nla.bake(
        frame_start=f_start,
        frame_end=f_end,
        only_selected=True,
        visual_keying=True,
        clear_constraints=True,
        bake_types={"POSE"},
    )
    bpy.ops.object.mode_set(mode="OBJECT")

    act = target_rig.animation_data.action
    act.name = action_name
    act.use_fake_user = True
    _smooth_action_curves(target_rig, "BEZIER")

    for o in imported:
        bpy.data.objects.remove(o, do_unlink=True)
    print(f"  [MOCAP BVH] {bvh_path.name} -> '{action_name}' ({mapped} bones mapped, {f_end - f_start + 1}f)")
    return act


# ---------------------------------------------------------------------------
# Blender 5.2 NLA Track Mixer (Seamless Multi-Action Blending!)
# ---------------------------------------------------------------------------
def load_action_from_lib(action_name: str, blend_path: Path = ACTIONS_BLEND) -> bpy.types.Action:
    """Append a reusable Action from `actions_lib.blend` into the current Blender session (cached)."""
    existing = bpy.data.actions.get(action_name)
    if existing is not None:
        return existing
    if not blend_path.exists():
        raise FileNotFoundError(f"Action library not built yet: {blend_path}")
    with bpy.data.libraries.load(str(blend_path), link=False) as (data_from, data_to):
        if action_name not in data_from.actions:
            raise KeyError(f"Action '{action_name}' not found in {blend_path}. Available: {sorted(data_from.actions)}")
        data_to.actions = [action_name]
    act = bpy.data.actions[action_name]
    act.use_fake_user = True
    return act


def queue_nla_action(
    rig: bpy.types.Object,
    action: str | bpy.types.Action,
    start_frame: int,
    *,
    end_frame: int | None = None,
    repeat: float = 1.0,
    scale: float = 1.0,
    blend_in: int = 4,
    blend_out: int = 4,
    track_name: str = "StudioMotion",
    blend_type: str = "REPLACE",
) -> bpy.types.NlaStrip:
    """
    Push any Mocap or Snappy Bezier Action onto `rig`'s NLA stack with automatic
    collision-free layering so overlapping cross-fades (`blend_in`) NEVER raise NLA space errors!
    """
    act = load_action_from_lib(action) if isinstance(action, str) else action
    if rig.animation_data is None:
        rig.animation_data_create()
    rig.animation_data.action = None
    rig.animation_data.use_nla = True

    rng = act.frame_range
    act_len = max(1.0, (rng[1] - rng[0]) * float(scale) * float(repeat))
    req_start = float(start_frame)
    req_end = float(end_frame) if end_frame is not None else (req_start + act_len)

    # Pick first track under `track_name*` that has free space for [req_start, req_end], else create next layer!
    chosen_track = None
    for tr in rig.animation_data.nla_tracks:
        if tr.name == track_name or tr.name.startswith(f"{track_name}_L"):
            overlaps = any(not (s.frame_end <= req_start or s.frame_start >= req_end) for s in tr.strips)
            if not overlaps:
                chosen_track = tr
                break
    if chosen_track is None:
        existing_n = sum(1 for tr in rig.animation_data.nla_tracks if tr.name == track_name or tr.name.startswith(f"{track_name}_L"))
        chosen_track = rig.animation_data.nla_tracks.new()
        chosen_track.name = track_name if existing_n == 0 else f"{track_name}_L{existing_n + 1}"

    strip = chosen_track.strips.new(name=f"{act.name}_{start_frame}", start=int(start_frame), action=act)
    strip.repeat = float(repeat)
    strip.scale = float(scale)
    if end_frame is not None and end_frame > start_frame:
        strip.action_frame_end = min(strip.action_frame_end, strip.action_frame_start + (end_frame - start_frame) / max(0.01, float(scale)))
        strip.frame_end = float(end_frame)
    strip.blend_in = float(blend_in)
    strip.blend_out = float(blend_out)
    strip.blend_type = blend_type
    strip.extrapolation = "HOLD_FORWARD" if blend_type == "REPLACE" else "NOTHING"
    return strip


# ---------------------------------------------------------------------------
# Build Reusable `assets/campus_studio/actions_lib.blend` + Manifest!
# ---------------------------------------------------------------------------
def build_actions_library() -> dict[str, Any]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 24

    hero = build_humanoid_cast("leo", name="RefHumanoid", location=(0, 0, 0), scene=scene, use_4layer_face=False)
    cat = build_campus_cat(name="RefCat", location=(2.0, 0, 0), scene=scene)
    rig = hero["rig"]
    cat_rig = cat["rig"]

    manifest: dict[str, Any] = {"blend": str(ACTIONS_BLEND), "fps": 24, "humanoid_snappy": [], "humanoid_mocap": [], "cat": []}

    # 1. Author 12 Snappy Bezier Humanoid Actions
    act = _new_action_on(rig, "act_walk_natural")
    apply_walk_cycle(rig, 1, 25, stride_frames=24, energy=1.0)
    act.use_fake_user = True
    manifest["humanoid_snappy"].append({"name": act.name, "frames": 24})

    act = _new_action_on(rig, "act_sprint_urgent")
    apply_walk_cycle(rig, 1, 17, stride_frames=16, energy=1.45)
    act.use_fake_user = True
    manifest["humanoid_snappy"].append({"name": act.name, "frames": 16})

    act = _new_action_on(rig, "act_shock_recoil")
    apply_double_take_shock(rig, 1, 6, 24)
    act.use_fake_user = True
    manifest["humanoid_snappy"].append({"name": act.name, "frames": 24})

    act = _new_action_on(rig, "act_victory_groove")
    apply_viral_groove_dance(rig, 1, 48, beat_frames=12)
    act.use_fake_user = True
    manifest["humanoid_snappy"].append({"name": act.name, "frames": 48})

    for fn in (
        author_idle_breathe,
        author_stop_skid,
        author_point_accuse,
        author_slap_swat,
        author_dodge_duck,
        author_throw_overhand,
        author_smug_lean,
        author_sit_desk,
    ):
        a = fn(rig)
        rng = a.frame_range
        manifest["humanoid_snappy"].append({"name": a.name, "frames": int(rng[1] - rng[0] + 1)})

    # 2. Author 4 Articulated Cat Actions
    for cn in author_cat_actions(cat_rig):
        a = bpy.data.actions[cn]
        rng = a.frame_range
        manifest["cat"].append({"name": cn, "frames": int(rng[1] - rng[0] + 1)})

    # 3. Retarget ALL Real BVH & Mixamo FBX Mocap Clips present in `assets/campus_studio/mocap/`!
    if MOCAP_DIR.exists():
        for bvh in sorted(MOCAP_DIR.glob("*.bvh")):
            try:
                _reset_pose(rig)
                aname = f"mocap_{bvh.stem}"
                a = retarget_bvh_mocap(rig, bvh, aname, max_frames=96)
                rng = a.frame_range
                manifest["humanoid_mocap"].append({"name": aname, "source": bvh.name, "frames": int(rng[1] - rng[0] + 1)})
            except Exception as exc:
                print(f"  [WARN] Skipped BVH {bvh.name}: {exc}")
        for fbx in sorted(MOCAP_DIR.glob("*.fbx")):
            try:
                _reset_pose(rig)
                aname = f"mocap_{fbx.stem}"
                retarget_mixamo_fbx(rig, fbx, 1, 96)
                a = rig.animation_data.action
                a.name = aname
                a.use_fake_user = True
                rng = a.frame_range
                manifest["humanoid_mocap"].append({"name": aname, "source": fbx.name, "frames": int(rng[1] - rng[0] + 1)})
            except Exception as exc:
                print(f"  [WARN] Skipped FBX {fbx.name}: {exc}")

    # Detach active actions cleanly before saving library
    rig.animation_data.action = None
    cat_rig.animation_data.action = None
    ACTIONS_BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(ACTIONS_BLEND))
    ACTIONS_MANIFEST.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    total = len(manifest["humanoid_snappy"]) + len(manifest["humanoid_mocap"]) + len(manifest["cat"])
    print(f"Saved reusable Action Library ({total} actions) -> {ACTIONS_BLEND}")
    return manifest


if __name__ == "__main__":
    build_actions_library()
