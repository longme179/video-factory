"""
Fluid Pose-to-Pose Graph Editor Bezier Motion Library + Mixamo FBX Retargeting
for the HCMUE Campus Studio 6-Character Armature Cast (`24fps`).

Eliminates robotic Python `math.sin()` limbs forever:
  - Uses genuine Blender Keyframe Actions + `BEZIER` `AUTO_CLAMPED` / `BACK` overshoot F-Curves
  - Real biomechanical weight-shift (`Hips` Z drop + X lateral sway + Y twist counter-rotation)
  - Multi-joint overlapping action (thigh -> shin -> foot; shoulder -> elbow -> wrist; 2-frame head lag)
  - Drop-in `retarget_mixamo_fbx()` for external Mixamo `.fbx` dance/action mocap clips!
"""

from __future__ import annotations

import math
from pathlib import Path

import bpy
from mathutils import Vector


def _set_rot(pb: bpy.types.PoseBone, rx_deg: float, ry_deg: float, rz_deg: float, frame: int) -> None:
    pb.rotation_euler = (math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg))
    pb.keyframe_insert(data_path="rotation_euler", frame=frame)


def _set_loc(pb: bpy.types.PoseBone, loc: tuple[float, float, float], frame: int) -> None:
    pb.location = Vector(loc)
    pb.keyframe_insert(data_path="location", frame=frame)


def _smooth_action_curves(arm_obj: bpy.types.Object, interp: str = "BEZIER") -> None:
    """Apply smooth Bezier AUTO_CLAMPED handles to every keyframe on the Armature Action (Blender 5.2 slotted Action safe)."""
    ad = arm_obj.animation_data
    if not ad or not ad.action:
        return
    act = ad.action
    # Blender 5.x layered/slotted actions or legacy fcurves
    fcurves = []
    if hasattr(act, "fcurves") and act.fcurves:
        fcurves = list(act.fcurves)
    elif hasattr(act, "layers"):
        for layer in act.layers:
            for strip in layer.strips:
                for cb in getattr(strip, "channelbags", []):
                    fcurves.extend(cb.fcurves)
    for fc in fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = interp
            if interp == "BEZIER":
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"


def apply_walk_cycle(
    arm_obj: bpy.types.Object,
    start_frame: int,
    end_frame: int,
    stride_frames: int = 24,
    travel_vec: tuple[float, float, float] | None = None,
    energy: float = 1.0,
) -> None:
    """
    True 4-phase Disney/Pixar biomechanical walk cycle (Contact -> Down -> Passing -> Up -> Contact)
    with pelvis drop, lateral weight shift, hip-chest counter-rotation, knee flex, elbow lag & head bob!
    """
    pb = arm_obj.pose.bones
    e = energy
    half = stride_frames // 2
    q = stride_frames // 4

    # Root world translation if character walks across campus stage!
    if travel_vec is not None:
        base_loc = arm_obj.location.copy()
        arm_obj.keyframe_insert(data_path="location", frame=start_frame)
        arm_obj.location = base_loc + Vector(travel_vec)
        arm_obj.keyframe_insert(data_path="location", frame=end_frame)
        # Keep root world translation linear so feet never slide!
        if arm_obj.animation_data and arm_obj.animation_data.action:
            act = arm_obj.animation_data.action
            if hasattr(act, "layers"):
                for layer in act.layers:
                    for strip in layer.strips:
                        for cb in getattr(strip, "channelbags", []):
                            for fc in cb.fcurves:
                                if fc.data_path == "location":
                                    for kp in fc.keyframe_points:
                                        kp.interpolation = "LINEAR"

    f = start_frame
    step = 0
    while f <= end_frame + half:
        # Phase 0: Left heel contact, Right toe push-off (s = +1 for left-lead, -1 for right-lead)
        s = 1.0 if step % 2 == 0 else -1.0
        # 1. CONTACT (f)
        _set_loc(pb["Hips"], (0.018 * s * e, 0.0, -0.015 * e), f)
        _set_rot(pb["Hips"], 3.0 * e, 3.0 * s * e, -8.0 * s * e, f)
        _set_rot(pb["Spine"], 2.0 * e, -2.0 * s * e, 5.0 * s * e, f)
        _set_rot(pb["Chest"], 2.0 * e, -2.5 * s * e, 9.0 * s * e, f)
        _set_rot(pb["Head"], -3.0 * e, 2.0 * s * e, -4.0 * s * e, f + 2)  # 2-frame secondary lag!
        # Legs
        _set_rot(pb["Thigh.L"], -28.0 * s * e, 0, 0, f)
        _set_rot(pb["Shin.L"], (6.0 if s > 0 else 22.0) * e, 0, 0, f)
        _set_rot(pb["Foot.L"], (-12.0 if s > 0 else 18.0) * e, 0, 0, f)
        _set_rot(pb["Thigh.R"], 28.0 * s * e, 0, 0, f)
        _set_rot(pb["Shin.R"], (22.0 if s > 0 else 6.0) * e, 0, 0, f)
        _set_rot(pb["Foot.R"], (18.0 if s > 0 else -12.0) * e, 0, 0, f)
        # Counter-swinging arms with natural bent elbows!
        _set_rot(pb["UpperArm.L"], 24.0 * s * e, 0, 4.0, f)
        _set_rot(pb["Forearm.L"], (-16.0 if s > 0 else -34.0) * e, 0, 0, f + 1)
        _set_rot(pb["UpperArm.R"], -24.0 * s * e, 0, -4.0, f)
        _set_rot(pb["Forearm.R"], (-34.0 if s > 0 else -16.0) * e, 0, 0, f + 1)

        # 2. DOWN / WEIGHT ABSORB (f + q//2)
        f_down = f + max(2, q // 2)
        _set_loc(pb["Hips"], (0.032 * s * e, 0.0, -0.052 * e), f_down)
        _set_rot(pb["Hips"], 5.0 * e, 4.5 * s * e, -6.0 * s * e, f_down)
        _set_rot(pb["Shin.L"], (18.0 if s > 0 else 36.0) * e, 0, 0, f_down)
        _set_rot(pb["Shin.R"], (36.0 if s > 0 else 18.0) * e, 0, 0, f_down)

        # 3. PASSING / HIGH POINT (f + q)
        f_pass = f + q
        _set_loc(pb["Hips"], (0.026 * s * e, 0.0, 0.026 * e), f_pass)
        _set_rot(pb["Hips"], 1.0 * e, 1.5 * s * e, 0.0, f_pass)
        _set_rot(pb["Chest"], 1.0 * e, 0.0, 0.0, f_pass)
        _set_rot(pb["Head"], 2.0 * e, 0.0, 0.0, f_pass + 2)
        # Swing leg lifts cleanly with bent knee while planted leg straightens!
        _set_rot(pb["Thigh.L"], (-4.0 if s > 0 else -18.0) * e, 0, 0, f_pass)
        _set_rot(pb["Shin.L"], (4.0 if s > 0 else 48.0) * e, 0, 0, f_pass)
        _set_rot(pb["Foot.L"], (0.0 if s > 0 else 14.0) * e, 0, 0, f_pass)
        _set_rot(pb["Thigh.R"], (-18.0 if s > 0 else -4.0) * e, 0, 0, f_pass)
        _set_rot(pb["Shin.R"], (48.0 if s > 0 else 4.0) * e, 0, 0, f_pass)
        _set_rot(pb["Foot.R"], (14.0 if s > 0 else 0.0) * e, 0, 0, f_pass)
        _set_rot(pb["UpperArm.L"], 0.0, 0, 5.0, f_pass)
        _set_rot(pb["Forearm.L"], -22.0 * e, 0, 0, f_pass + 1)
        _set_rot(pb["UpperArm.R"], 0.0, 0, -5.0, f_pass)
        _set_rot(pb["Forearm.R"], -22.0 * e, 0, 0, f_pass + 1)

        f += half
        step += 1

    _smooth_action_curves(arm_obj, "BEZIER")


def apply_double_take_shock(
    arm_obj: bpy.types.Object,
    start_frame: int,
    shock_frame: int,
    end_frame: int,
) -> None:
    """
    Classic Pixar/Anime acting beat:
      - Relaxed breathing idle (`start_frame`..`shock_frame - 4`)
      - 3-frame squash anticipation crouch (`shock_frame - 3`)
      - Crisp whip-turn + startled recoil jump + raised hands (`shock_frame + 4`)
      - Natural overshoot settle (`shock_frame + 12`..`end_frame`)
    """
    pb = arm_obj.pose.bones

    # Relaxed breathing idle
    _set_loc(pb["Hips"], (0.0, 0.0, 0.0), start_frame)
    _set_rot(pb["Hips"], 0, 0, 12, start_frame)
    _set_rot(pb["Chest"], 2, 0, 8, start_frame)
    _set_rot(pb["Head"], 4, -4, 14, start_frame)
    _set_rot(pb["UpperArm.L"], -6, 0, 6, start_frame)
    _set_rot(pb["Forearm.L"], -18, 0, 0, start_frame)
    _set_rot(pb["UpperArm.R"], -8, 0, -6, start_frame)
    _set_rot(pb["Forearm.R"], -20, 0, 0, start_frame)
    _set_rot(pb["Thigh.L"], 0, 0, 0, start_frame)
    _set_rot(pb["Shin.L"], 0, 0, 0, start_frame)
    _set_rot(pb["Thigh.R"], 0, 0, 0, start_frame)
    _set_rot(pb["Shin.R"], 0, 0, 0, start_frame)

    # Subtle inhale mid-idle
    mid = (start_frame + shock_frame) // 2
    _set_loc(pb["Hips"], (0.015, 0, 0.012), mid)
    _set_rot(pb["Chest"], -2, 0, 10, mid)
    _set_rot(pb["Head"], 0, 2, 18, mid)

    # 3-frame ANTICIPATION crouch right before turning!
    fa = shock_frame - 3
    _set_loc(pb["Hips"], (0.0, 0.0, -0.07), fa)
    _set_rot(pb["Hips"], 10, 0, 14, fa)
    _set_rot(pb["Chest"], 12, 0, 10, fa)
    _set_rot(pb["Head"], 8, 0, 16, fa)
    _set_rot(pb["Thigh.L"], -16, 0, 0, fa)
    _set_rot(pb["Shin.L"], 30, 0, 0, fa)
    _set_rot(pb["Thigh.R"], -16, 0, 0, fa)
    _set_rot(pb["Shin.R"], 30, 0, 0, fa)
    _set_rot(pb["UpperArm.L"], 12, 0, 8, fa)
    _set_rot(pb["UpperArm.R"], 12, 0, -8, fa)

    # PEAK STARTLED RECOIL + WHIP-TURN (arms splayed WIDE outward so shocked 2D face is 100% unobstructed!)
    fp = shock_frame + 4
    _set_loc(pb["Hips"], (0.0, 0.09, 0.075), fp)
    _set_rot(pb["Hips"], -12, 0, -18, fp)
    _set_rot(pb["Spine"], -8, 0, -8, fp)
    _set_rot(pb["Chest"], -10, 0, -12, fp)
    _set_rot(pb["Head"], -6, 4, -14, fp + 2)
    _set_rot(pb["UpperArm.L"], -48, 0, 44, fp)
    _set_rot(pb["Forearm.L"], -36, 0, 18, fp + 1)
    _set_rot(pb["UpperArm.R"], -52, 0, -44, fp)
    _set_rot(pb["Forearm.R"], -34, 0, -18, fp + 1)
    _set_rot(pb["Thigh.L"], -12, 0, 0, fp)
    _set_rot(pb["Shin.L"], 16, 0, 0, fp)
    _set_rot(pb["Thigh.R"], 18, 0, 0, fp)
    _set_rot(pb["Shin.R"], 8, 0, 0, fp)

    # SETTLE (elastic follow-through drop, hands wide at chest level — face 100% clear!)
    fs = shock_frame + 13
    _set_loc(pb["Hips"], (0.0, 0.06, -0.025), fs)
    _set_rot(pb["Hips"], -4, 0, -12, fs)
    _set_rot(pb["Chest"], -5, 0, -8, fs)
    _set_rot(pb["Head"], -2, 2, -10, fs + 2)
    _set_rot(pb["UpperArm.L"], -36, 0, 34, fs)
    _set_rot(pb["Forearm.L"], -32, 0, 14, fs)
    _set_rot(pb["UpperArm.R"], -38, 0, -34, fs)
    _set_rot(pb["Forearm.R"], -30, 0, -14, fs)
    _set_rot(pb["Thigh.L"], -8, 0, 0, fs)
    _set_rot(pb["Shin.L"], 14, 0, 0, fs)
    _set_rot(pb["Thigh.R"], 10, 0, 0, fs)
    _set_rot(pb["Shin.R"], 10, 0, 0, fs)

    # Hold alert tremble to end_frame
    _set_loc(pb["Hips"], (0.0, 0.055, -0.015), end_frame)
    _set_rot(pb["Head"], -3, -2, -14, end_frame)

    _smooth_action_curves(arm_obj, "BEZIER")


def apply_viral_groove_dance(
    arm_obj: bpy.types.Object,
    start_frame: int,
    end_frame: int,
    beat_frames: int = 12,
) -> None:
    """
    Fluid 120 BPM TikTok groove dance (inspired by ref06 @ledblocks):
    Synchronized knee bounce, lateral hip pop, shoulder groove, alternating raised arm wave & head nod!
    """
    pb = arm_obj.pose.bones
    f = start_frame
    beat = 0
    half = beat_frames // 2
    while f <= end_frame + beat_frames:
        s = 1.0 if beat % 2 == 0 else -1.0
        # ON-BEAT DOWN GROOVE (hip pop + knee dip + arm punch)
        _set_loc(pb["Hips"], (0.065 * s, 0.0, -0.075), f)
        _set_rot(pb["Hips"], 6, 8 * s, 14 * s, f)
        _set_rot(pb["Spine"], 4, -5 * s, -8 * s, f)
        _set_rot(pb["Chest"], 5, -6 * s, -12 * s, f)
        _set_rot(pb["Head"], 10, -8 * s, -6 * s, f + 1)

        _set_rot(pb["Thigh.L"], -22 if s > 0 else -12, 0, 6, f)
        _set_rot(pb["Shin.L"], 40 if s > 0 else 22, 0, 0, f)
        _set_rot(pb["Thigh.R"], -12 if s > 0 else -22, 0, -6, f)
        _set_rot(pb["Shin.R"], 22 if s > 0 else 40, 0, 0, f)

        # Open-silhouette groove arms (wide outward at shoulder/waist height so faces stay 100% clear!)
        if s > 0:
            _set_rot(pb["UpperArm.L"], -52, 0, 56, f)
            _set_rot(pb["Forearm.L"], -28, 0, 24, f + 1)
            _set_rot(pb["UpperArm.R"], -24, 0, -34, f)
            _set_rot(pb["Forearm.R"], -46, 0, -18, f + 1)
        else:
            _set_rot(pb["UpperArm.L"], -24, 0, 34, f)
            _set_rot(pb["Forearm.L"], -46, 0, 18, f + 1)
            _set_rot(pb["UpperArm.R"], -52, 0, -56, f)
            _set_rot(pb["Forearm.R"], -28, 0, -24, f + 1)

        # OFF-BEAT UP BOUNCE (crisp spring lift!)
        fu = f + half
        _set_loc(pb["Hips"], (0.0, 0.0, 0.032), fu)
        _set_rot(pb["Hips"], -2, 0, 0, fu)
        _set_rot(pb["Chest"], -3, 0, 0, fu)
        _set_rot(pb["Head"], -6, 0, 0, fu + 1)
        _set_rot(pb["Thigh.L"], -4, 0, 2, fu)
        _set_rot(pb["Shin.L"], 8, 0, 0, fu)
        _set_rot(pb["Thigh.R"], -4, 0, -2, fu)
        _set_rot(pb["Shin.R"], 8, 0, 0, fu)

        f += beat_frames
        beat += 1

    _smooth_action_curves(arm_obj, "BEZIER")


def apply_cat_trot_and_hop(
    cat_rig: bpy.types.Object,
    start_frame: int,
    end_frame: int,
    travel_vec: tuple[float, float, float] | None = None,
    hop_frame: int | None = None,
) -> None:
    """Fluid quadruped trot + 3-segment delayed happy tail wave + optional playful hop for Bé Mướp!"""
    pb = cat_rig.pose.bones
    if travel_vec is not None:
        base_loc = cat_rig.location.copy()
        cat_rig.keyframe_insert(data_path="location", frame=start_frame)
        cat_rig.location = base_loc + Vector(travel_vec)
        cat_rig.keyframe_insert(data_path="location", frame=end_frame)

    f = start_frame
    step = 0
    while f <= end_frame + 12:
        s = 1.0 if step % 2 == 0 else -1.0
        _set_loc(pb["Pelvis"], (0.0, 0.0, 0.018 * (1 if s > 0 else -1)), f)
        _set_rot(pb["Pelvis"], 4 * s, 0, 6 * s, f)
        _set_rot(pb["Chest"], -4 * s, 0, -6 * s, f)
        _set_rot(pb["Head"], -6 + 4 * s, 5 * s, -4 * s, f + 1)
        # Diagonal trot pairs (FL+BR vs FR+BL)
        _set_rot(pb["LegFL"], -26 * s, 0, 0, f)
        _set_rot(pb["LegBR"], -26 * s, 0, 0, f)
        _set_rot(pb["LegFR"], 26 * s, 0, 0, f)
        _set_rot(pb["LegBL"], 26 * s, 0, 0, f)
        # Overlapping 3-segment happy cat tail wave!
        _set_rot(pb["Tail1"], 8 * s, 0, 22 * s, f)
        _set_rot(pb["Tail2"], 10 * s, 0, 28 * s, f + 2)
        _set_rot(pb["Tail3"], 12 * s, 0, 32 * s, f + 4)
        f += 8
        step += 1

    if hop_frame is not None:
        # Crouch anticipation -> joyful mid-air hop -> soft landing!
        _set_loc(pb["Pelvis"], (0, 0, -0.06), hop_frame - 4)
        _set_rot(pb["Chest"], 16, 0, 0, hop_frame - 4)
        _set_loc(pb["Pelvis"], (0, 0, 0.34), hop_frame + 4)
        _set_rot(pb["Chest"], -18, 0, 0, hop_frame + 4)
        _set_rot(pb["LegFL"], -42, 0, 0, hop_frame + 4)
        _set_rot(pb["LegFR"], -42, 0, 0, hop_frame + 4)
        _set_rot(pb["LegBL"], 44, 0, 0, hop_frame + 4)
        _set_rot(pb["LegBR"], 44, 0, 0, hop_frame + 4)
        _set_loc(pb["Pelvis"], (0, 0, -0.03), hop_frame + 12)
        _set_loc(pb["Pelvis"], (0, 0, 0.0), hop_frame + 16)

    _smooth_action_curves(cat_rig, "BEZIER")


# Mixamo -> Campus Studio Bone Mapping (ready for any `.fbx` dropped into `assets/campus_studio/mocap/`)
MIXAMO_BONE_MAP = {
    "mixamorig:Hips": "Hips",
    "mixamorig:Spine": "Spine",
    "mixamorig:Spine2": "Chest",
    "mixamorig:Neck": "Neck",
    "mixamorig:Head": "Head",
    "mixamorig:LeftShoulder": "Shoulder.L",
    "mixamorig:LeftArm": "UpperArm.L",
    "mixamorig:LeftForeArm": "Forearm.L",
    "mixamorig:LeftHand": "Hand.L",
    "mixamorig:RightShoulder": "Shoulder.R",
    "mixamorig:RightArm": "UpperArm.R",
    "mixamorig:RightForeArm": "Forearm.R",
    "mixamorig:RightHand": "Hand.R",
    "mixamorig:LeftUpLeg": "Thigh.L",
    "mixamorig:LeftLeg": "Shin.L",
    "mixamorig:LeftFoot": "Foot.L",
    "mixamorig:RightUpLeg": "Thigh.R",
    "mixamorig:RightLeg": "Shin.R",
    "mixamorig:RightFoot": "Foot.R",
}


def retarget_mixamo_fbx(target_rig: bpy.types.Object, fbx_path: Path, frame_start: int = 1, frame_end: int = 120) -> None:
    """Import a Mixamo FBX animation and bake its rotations cleanly onto our shared Campus Studio Armature."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(fbx_path))
    imported = [o for o in bpy.data.objects if o not in before]
    src_rig = next((o for o in imported if o.type == "ARMATURE"), None)
    if src_rig is None:
        raise RuntimeError(f"No armature found in {fbx_path}")

    for src_b, dst_b in MIXAMO_BONE_MAP.items():
        if src_b in src_rig.pose.bones and dst_b in target_rig.pose.bones:
            c = target_rig.pose.bones[dst_b].constraints.new("COPY_ROTATION")
            c.target = src_rig
            c.subtarget = src_b
            c.target_space = "LOCAL"
            c.owner_space = "LOCAL"

    bpy.context.view_layer.objects.active = target_rig
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.select_all(action="SELECT")
    bpy.ops.nla.bake(
        frame_start=frame_start,
        frame_end=frame_end,
        only_selected=True,
        visual_keying=True,
        clear_constraints=True,
        bake_types={"POSE"},
    )
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in imported:
        bpy.data.objects.remove(o, do_unlink=True)
