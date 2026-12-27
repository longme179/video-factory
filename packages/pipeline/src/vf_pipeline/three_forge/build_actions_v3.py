"""
Studio V3.1 Asset Forge — Milestone 2b (Upgraded Expressive Dance & Leg Library):
Author & export 30fps Zero-Clipping Full-Body Animation Libraries for True T-Pose R15 Cast:
  - `assets/three_studio/actions_humanoid_v3.glb` (18 Studio V3.1 R15 actions @ 30fps,
    including 7 distinct high-energy dances with full leg/knee/foot/hip movement!)
  - `assets/three_studio/actions_cat_v3.glb` (4 Milo cat actions @ 30fps)

Verified T-Pose R15 Bone Axes (`build_r15_cast.py`):
  - UpperArm.L (+X) / UpperArm.R (-X):
      rx = -68 deg lowers arm cleanly DOWN to side (0 = T-pose, +45 = raised cheering!)
      rz = swings arm forward (-rz on L, +rz on R) or back (+rz on L, -rz on R)
  - Forearm.L / R:
      rz = bends elbow forward (-rz on L, +rz on R)
  - Thigh.L / R (-Z down):
      rx = +rx swings leg forward, -rx swings leg back
      ry = lateral abduction/splay (+ry swings L out, -ry swings R out)
  - Shin.L / R:
      rx = -rx bends knee naturally backward
  - Foot.L / R:
      rx = +rx points toe up (dorsiflex), -rx points toe down (plantarflex)
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import bpy
from mathutils import Vector

from vf_pipeline.three_forge.build_r15_cast import build_r15_character, build_r15_milo

REPO_ROOT = Path(__file__).resolve().parents[5]
OUT_DIR = REPO_ROOT / "assets" / "three_studio"
FPS = 30


def _reset(rig: bpy.types.Object) -> None:
    for pb in rig.pose.bones:
        pb.location = Vector((0.0, 0.0, 0.0))
        pb.rotation_euler = (0.0, 0.0, 0.0)


def _rot(pb, name: str, rx: float, ry: float, rz: float) -> None:
    if name in pb:
        pb[name].rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))


def _loc(pb, name: str, x: float, y: float, z: float) -> None:
    if name in pb:
        pb[name].location = Vector((x, y, z))


def _key_all(rig: bpy.types.Object, frame: int) -> None:
    for pb in rig.pose.bones:
        pb.keyframe_insert("rotation_euler", frame=frame)
        if pb.name in ("Root", "Hips", "Pelvis"):
            pb.keyframe_insert("location", frame=frame)


def _new_nla_action(rig: bpy.types.Object, name: str, n_frames: int, pose_fn) -> bpy.types.Action:
    if rig.animation_data is None:
        rig.animation_data_create()
    act = bpy.data.actions.new(name=name)
    act.use_fake_user = True
    rig.animation_data.action = act
    for f in range(0, n_frames + 1):
        u = f / float(n_frames)
        _reset(rig)
        pose_fn(rig.pose.bones, u)
        _key_all(rig, f)
    tr = rig.animation_data.nla_tracks.new()
    tr.name = name
    tr.strips.new(name=name, start=0, action=act)
    rig.animation_data.action = None
    return act


def build_humanoid_actions_glb() -> dict[str, Any]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS
    hero = build_r15_character("leo")
    rig = hero["rig"]

    def _arms(
        pb,
        l_rx=-68.0,
        r_rx=-68.0,
        l_rz=-8.0,
        r_rz=8.0,
        l_el=-16.0,
        r_el=16.0,
        l_sh=0.0,
        r_sh=0.0,
    ):
        _rot(pb, "Shoulder.L", 0.0, l_sh, 0.0)
        _rot(pb, "Shoulder.R", 0.0, r_sh, 0.0)
        _rot(pb, "UpperArm.L", l_rx, 0.0, l_rz)
        _rot(pb, "Forearm.L", 0.0, 0.0, l_el)
        _rot(pb, "UpperArm.R", r_rx, 0.0, r_rz)
        _rot(pb, "Forearm.R", 0.0, 0.0, r_el)

    def _legs(
        pb,
        lt_x=0.0,
        lt_y=0.0,
        lt_z=0.0,
        ls_x=0.0,
        lf_x=0.0,
        rt_x=0.0,
        rt_y=0.0,
        rt_z=0.0,
        rs_x=0.0,
        rf_x=0.0,
    ):
        _rot(pb, "Thigh.L", lt_x, lt_y, lt_z)
        _rot(pb, "Shin.L", ls_x, 0.0, 0.0)
        _rot(pb, "Foot.L", lf_x, 0.0, 0.0)
        _rot(pb, "Thigh.R", rt_x, rt_y, rt_z)
        _rot(pb, "Shin.R", rs_x, 0.0, 0.0)
        _rot(pb, "Foot.R", rf_x, 0.0, 0.0)

    clips_meta: list[dict[str, Any]] = []

    def add_clip(name: str, frames: int, fn):
        _new_nla_action(rig, name, frames, fn)
        clips_meta.append({"name": name, "frames": frames, "duration_s": round(frames / float(FPS), 3)})

    # 1. Idle Breathe with gentle weight shift (60f = 2.0s)
    def p_idle(pb, u):
        s = math.sin(2.0 * math.pi * u)
        _loc(pb, "Hips", 0.018 * s, 0.0, 0.012 * abs(s))
        _rot(pb, "Hips", 0.0, 2.5 * s, 3.0 * s)
        _rot(pb, "Chest", -1.8 * s, -2.5 * s, -2.5 * s)
        _legs(pb, lt_x=4.0 + 3.0 * s, ls_x=-8.0 - 4.0 * max(0.0, s), rt_x=4.0 - 3.0 * s, rs_x=-8.0 - 4.0 * max(0.0, -s))
        _arms(pb, -68.0 + 3.0 * s, -68.0 - 3.0 * s, -10.0, 10.0, -18.0, 18.0)

    # 2. Natural Campus Walk (30f = 1.0s)
    def p_walk(pb, u):
        ph = 2.0 * math.pi * u
        s, c = math.sin(ph), math.cos(ph)
        bob = abs(c)
        _loc(pb, "Hips", 0.028 * s, 0.0, -0.042 * (1.0 - bob))
        _rot(pb, "Hips", 5.0, 4.0 * s, -10.0 * s)
        _rot(pb, "Chest", 4.0, -4.0 * s, 12.0 * s)
        _legs(
            pb,
            lt_x=34.0 * s,
            ls_x=-max(4.0, 48.0 * max(0.0, -c) + 8.0),
            lf_x=14.0 * max(0.0, s) - 12.0 * max(0.0, -s),
            rt_x=-34.0 * s,
            rs_x=-max(4.0, 48.0 * max(0.0, c) + 8.0),
            rf_x=14.0 * max(0.0, -s) - 12.0 * max(0.0, s),
        )
        _arms(pb, -66.0, -66.0, 32.0 * s, 32.0 * s, -24.0 - 16.0 * max(0.0, -s), 24.0 + 16.0 * max(0.0, s))

    # 3. Urgent Sprint (20f = 0.67s)
    def p_sprint(pb, u):
        ph = 2.0 * math.pi * u
        s, c = math.sin(ph), math.cos(ph)
        bob = abs(c)
        _loc(pb, "Hips", 0.032 * s, 0.0, -0.065 * (1.0 - bob))
        _rot(pb, "Hips", 16.0, 5.0 * s, -14.0 * s)
        _rot(pb, "Chest", 12.0, -5.0 * s, 16.0 * s)
        _legs(
            pb,
            lt_x=52.0 * s,
            ls_x=-max(8.0, 72.0 * max(0.0, -c) + 12.0),
            lf_x=-18.0 * max(0.0, -s),
            rt_x=-52.0 * s,
            rs_x=-max(8.0, 72.0 * max(0.0, c) + 12.0),
            rf_x=-18.0 * max(0.0, s),
        )
        _arms(pb, -56.0, -56.0, 52.0 * s, 52.0 * s, -74.0, 74.0)

    # 4. Victory Party Groove (48f = 1.6s — alternating kick-steps, knee bounce & overhead pump!)
    def p_groove(pb, u):
        ph = 2.0 * math.pi * u
        sw = math.sin(ph)
        b = abs(math.sin(ph * 2.0))
        l_lift = max(0.0, sw)
        r_lift = max(0.0, -sw)
        _loc(pb, "Hips", 0.095 * sw, 0.0, -0.085 * (1.0 - b) + 0.045 * b)
        _rot(pb, "Hips", 6.0, 9.0 * sw, 18.0 * sw)
        _rot(pb, "Spine", 4.0, -5.0 * sw, -8.0 * sw)
        _rot(pb, "Chest", 5.0, -8.0 * sw, -14.0 * sw)
        _rot(pb, "Head", -5.0 + 7.0 * (1.0 - b), 6.0 * sw, 8.0 * sw)
        _legs(
            pb,
            lt_x=42.0 * l_lift + 18.0 * (1.0 - b),
            lt_y=12.0 * l_lift + 5.0,
            lt_z=10.0 * sw,
            ls_x=-58.0 * l_lift - 28.0 * (1.0 - b),
            lf_x=22.0 * l_lift,
            rt_x=42.0 * r_lift + 18.0 * (1.0 - b),
            rt_y=-12.0 * r_lift - 5.0,
            rt_z=10.0 * sw,
            rs_x=-58.0 * r_lift - 28.0 * (1.0 - b),
            rf_x=22.0 * r_lift,
        )
        _arms(
            pb,
            18.0 + 34.0 * l_lift - 18.0 * r_lift,
            18.0 + 34.0 * r_lift - 18.0 * l_lift,
            -22.0 + 18.0 * sw,
            22.0 + 18.0 * sw,
            -38.0 - 20.0 * r_lift,
            38.0 + 20.0 * l_lift,
            l_sh=8.0 * l_lift,
            r_sh=-8.0 * r_lift,
        )

    # 5. Party Hop Bounce (30f = 1.0s — alternating energetic kick-hops!)
    def p_hop(pb, u):
        ph = 2.0 * math.pi * u
        hop = abs(math.sin(ph))
        sw = math.sin(ph)
        _loc(pb, "Hips", 0.075 * sw, 0.0, 0.20 * hop - 0.07)
        _rot(pb, "Hips", 6.0 * (1.0 - hop), 8.0 * sw, 12.0 * sw)
        _rot(pb, "Chest", 5.0, -8.0 * sw, -12.0 * sw)
        _rot(pb, "Head", -6.0 * hop, 5.0 * sw, 0.0)
        _legs(
            pb,
            lt_x=46.0 * max(0.0, sw) + 22.0 * (1.0 - hop),
            lt_y=12.0,
            ls_x=-68.0 * max(0.0, sw) - 34.0 * (1.0 - hop),
            lf_x=-18.0 * hop,
            rt_x=46.0 * max(0.0, -sw) + 22.0 * (1.0 - hop),
            rt_y=-12.0,
            rs_x=-68.0 * max(0.0, -sw) - 34.0 * (1.0 - hop),
            rf_x=-18.0 * hop,
        )
        _arms(pb, 24.0 + 34.0 * hop, 24.0 + 34.0 * hop, -20.0, 20.0, -28.0, 28.0)

    # 6. NEW: Classic Disco Point Dance (48f = 1.6s — Saturday Night Fever diagonal finger-point + hip pop + leg lunge!)
    def p_disco_point(pb, u):
        ph = 2.0 * math.pi * u
        sw = math.sin(ph)
        beat = math.sin(ph * 2.0)
        dip = 0.5 * (1.0 - beat)
        l_up = max(0.0, sw)
        r_up = max(0.0, -sw)
        _loc(pb, "Hips", 0.115 * sw, 0.0, -0.09 * dip)
        _rot(pb, "Hips", 5.0, 12.0 * sw, -16.0 * sw)
        _rot(pb, "Spine", 0.0, -8.0 * sw, 10.0 * sw)
        _rot(pb, "Chest", -4.0, -10.0 * sw, 18.0 * sw)
        _rot(pb, "Head", -8.0 * abs(sw), 10.0 * sw, -10.0 * sw)
        # Wide disco lunge + alternating toe-tap kick!
        _legs(
            pb,
            lt_x=38.0 * dip + 14.0 * l_up,
            lt_y=18.0 + 10.0 * l_up,
            lt_z=14.0 * sw,
            ls_x=-52.0 * dip - 18.0 * l_up,
            lf_x=16.0 * l_up,
            rt_x=38.0 * dip + 14.0 * r_up,
            rt_y=-18.0 - 10.0 * r_up,
            rt_z=14.0 * sw,
            rs_x=-52.0 * dip - 18.0 * r_up,
            rf_x=16.0 * r_up,
        )
        # One arm shooting high skyward while other pops dramatically down at hip (always with natural elbow bend!)
        l_arm_rx = 54.0 * l_up - 48.0 * r_up - 14.0 * dip
        r_arm_rx = 54.0 * r_up - 48.0 * l_up - 14.0 * dip
        _arms(
            pb,
            l_arm_rx,
            r_arm_rx,
            -26.0 * l_up - 18.0,
            26.0 * r_up + 18.0,
            -22.0 * l_up - 64.0 * r_up - 24.0 * dip,
            22.0 * r_up + 64.0 * l_up + 24.0 * dip,
            l_sh=12.0 * l_up,
            r_sh=-12.0 * r_up,
        )

    # 7. NEW: High-Energy Shuffle Step / Running-Man (36f = 1.2s — big knee drives & crisp footwork!)
    def p_shuffle_step(pb, u):
        ph = 2.0 * math.pi * u
        s, c = math.sin(ph), math.cos(ph)
        bounce = abs(math.sin(ph * 2.0))
        _loc(pb, "Hips", 0.08 * c, 0.0, 0.065 * bounce - 0.06)
        _rot(pb, "Hips", 8.0, 8.0 * s, -22.0 * s)
        _rot(pb, "Chest", 8.0, -8.0 * s, 24.0 * s)
        _rot(pb, "Head", 5.0 * bounce, -6.0 * s, -8.0 * s)
        _legs(
            pb,
            lt_x=54.0 * max(0.0, s) - 24.0 * max(0.0, -s),
            lt_y=10.0,
            ls_x=-76.0 * max(0.0, s) - 18.0 * max(0.0, -s),
            lf_x=24.0 * max(0.0, s) - 20.0 * max(0.0, -s),
            rt_x=54.0 * max(0.0, -s) - 24.0 * max(0.0, s),
            rt_y=-10.0,
            rs_x=-76.0 * max(0.0, -s) - 18.0 * max(0.0, s),
            rf_x=24.0 * max(0.0, -s) - 20.0 * max(0.0, s),
        )
        _arms(
            pb,
            -32.0 + 26.0 * s,
            -32.0 - 26.0 * s,
            -36.0 * s - 12.0,
            -36.0 * s + 12.0,
            -68.0,
            68.0,
        )

    # 8. NEW: Concert Hype Jump (30f = 1.0s — crouch anticipation -> explosive tucked-knee jump!)
    def p_hype_jump(pb, u):
        if u < 0.28:
            k = math.sin((u / 0.28) * math.pi * 0.5)
            _loc(pb, "Hips", 0.0, 0.0, -0.16 * k)
            _rot(pb, "Hips", 14.0 * k, 0.0, 0.0)
            _rot(pb, "Chest", 12.0 * k, 0.0, 0.0)
            _legs(pb, lt_x=44.0 * k, lt_y=8.0, ls_x=-74.0 * k, lf_x=18.0 * k, rt_x=44.0 * k, rt_y=-8.0, rs_x=-74.0 * k, rf_x=18.0 * k)
            _arms(pb, -46.0 * (1.0 - 0.3 * k), -46.0 * (1.0 - 0.3 * k), 24.0 * k, -24.0 * k, -52.0 * k, 52.0 * k)
        else:
            ju = (u - 0.28) / 0.72
            arc = math.sin(ju * math.pi)
            _loc(pb, "Hips", 0.03 * math.sin(ju * math.pi * 2.0), 0.0, 0.28 * arc - 0.04 * (1.0 - arc))
            _rot(pb, "Hips", -8.0 * arc, 6.0 * math.sin(ju * math.pi), 0.0)
            _rot(pb, "Chest", -8.0 * arc, 0.0, 0.0)
            _legs(
                pb,
                lt_x=52.0 * arc + 14.0 * (1.0 - arc),
                lt_y=12.0,
                ls_x=-82.0 * arc - 24.0 * (1.0 - arc),
                lf_x=-26.0 * arc,
                rt_x=34.0 * arc + 14.0 * (1.0 - arc),
                rt_y=-12.0,
                rs_x=-62.0 * arc - 24.0 * (1.0 - arc),
                rf_x=-26.0 * arc,
            )
            _arms(pb, -30.0 + 92.0 * arc, -30.0 + 92.0 * arc, -18.0, 18.0, -24.0, 24.0)

    # 9. NEW: Rhythmic Twist Groove & Clap (40f = 1.33s — planted feet, swiveling knees & bouncy rhythm!)
    def p_twist_groove(pb, u):
        ph = 2.0 * math.pi * u
        sw = math.sin(ph)
        b = abs(math.sin(ph * 2.0))
        _loc(pb, "Hips", 0.065 * sw, 0.0, -0.085 * (1.0 - b) - 0.04)
        _rot(pb, "Hips", 6.0, 6.0 * sw, 26.0 * sw)
        _rot(pb, "Spine", 4.0, -4.0 * sw, -14.0 * sw)
        _rot(pb, "Chest", 4.0, -6.0 * sw, -18.0 * sw)
        _rot(pb, "Head", 5.0 * (1.0 - b), 8.0 * sw, 10.0 * sw)
        _legs(
            pb,
            lt_x=16.0 + 10.0 * (1.0 - b) + 12.0 * max(0.0, sw),
            lt_y=10.0,
            lt_z=-20.0 * sw,
            ls_x=-30.0 - 16.0 * (1.0 - b) - 18.0 * max(0.0, sw),
            lf_x=12.0,
            rt_x=16.0 + 10.0 * (1.0 - b) + 12.0 * max(0.0, -sw),
            rt_y=-10.0,
            rt_z=-20.0 * sw,
            rs_x=-30.0 - 16.0 * (1.0 - b) - 18.0 * max(0.0, -sw),
            rf_x=12.0,
        )
        # Bouncy wide groove elbows (strictly clear of torso!)
        _arms(pb, -28.0 + 18.0 * b, -28.0 + 18.0 * b, -34.0 - 12.0 * sw, 34.0 - 12.0 * sw, -58.0 - 14.0 * b, 58.0 + 14.0 * b)

    # 10. NEW: Smooth Wave Sway Side-Lunge (48f = 1.6s — wide rhythmic side lunges & sweeping arms!)
    def p_wave_sway(pb, u):
        ph = 2.0 * math.pi * u
        sw = math.sin(ph)
        l_bend = max(0.0, sw)
        r_bend = max(0.0, -sw)
        _loc(pb, "Hips", 0.13 * sw, 0.0, -0.10 * abs(sw))
        _rot(pb, "Hips", 4.0, 10.0 * sw, 12.0 * sw)
        _rot(pb, "Chest", 4.0, -14.0 * sw, -10.0 * sw)
        _rot(pb, "Head", 4.0 * abs(sw), 12.0 * sw, 0.0)
        _legs(
            pb,
            lt_x=36.0 * l_bend + 8.0,
            lt_y=20.0,
            ls_x=-56.0 * l_bend - 10.0,
            lf_x=14.0 * l_bend,
            rt_x=36.0 * r_bend + 8.0,
            rt_y=-20.0,
            rs_x=-56.0 * r_bend - 10.0,
            rf_x=14.0 * r_bend,
        )
        _arms(
            pb,
            12.0 + 28.0 * math.sin(ph - 0.5),
            12.0 - 28.0 * math.sin(ph - 0.5),
            -22.0,
            22.0,
            -26.0 - 20.0 * math.cos(ph),
            26.0 + 20.0 * math.cos(ph),
        )

    # 11. NEW: Expressive Dialogue Talking Gestures (48f = 1.6s — lively speaking hand/weight shift!)
    def p_talk_animated(pb, u):
        ph = 2.0 * math.pi * u
        s = math.sin(ph)
        g = math.sin(ph * 2.0)
        _loc(pb, "Hips", 0.032 * s, 0.0, -0.018 * (1.0 - abs(s)))
        _rot(pb, "Hips", 2.0, 4.0 * s, -6.0 * s)
        _rot(pb, "Chest", 5.0 + 3.0 * g, -4.0 * s, 8.0 * s)
        _rot(pb, "Head", 4.0 * g, 3.0 * s, 0.0)
        _legs(pb, lt_x=8.0 + 6.0 * max(0.0, s), lt_y=5.0, ls_x=-14.0 * max(0.0, s) - 6.0, rt_x=8.0 + 6.0 * max(0.0, -s), rt_y=-5.0, rs_x=-14.0 * max(0.0, -s) - 6.0)
        _arms(pb, -44.0 + 14.0 * g, -42.0 - 12.0 * g, -32.0 - 10.0 * s, 36.0 - 10.0 * s, -52.0, 56.0)

    # 12. Snappy Point Accuse / Taunt (30f = 1.0s)
    def p_point(pb, u):
        if u < 0.18:
            k = u / 0.18
            _loc(pb, "Hips", -0.04 * k, 0.0, -0.04 * k)
            _rot(pb, "Chest", 0.0, 0.0, 12.0 * k)
            _legs(pb, lt_x=16.0 * k, ls_x=-24.0 * k, rt_x=-10.0 * k, rs_x=-14.0 * k)
            _arms(pb, -68.0, -56.0 + 20.0 * k, -10.0, -14.0 * k, -18.0, 38.0 * k)
        else:
            pulse = math.sin((u - 0.18) * 14.0) * 4.0
            _loc(pb, "Hips", 0.04, 0.0, -0.05)
            _rot(pb, "Hips", 6.0, 0.0, -8.0)
            _rot(pb, "Chest", 10.0, 0.0, -16.0)
            _legs(pb, lt_x=24.0, lt_y=6.0, ls_x=-34.0, rt_x=-14.0, rt_y=-6.0, rs_x=-16.0)
            _arms(pb, -64.0, -10.0 + pulse, -14.0, 74.0, -24.0, 8.0)

    # 13. Upgraded Snappy Shock Recoil with staggered step-back (30f = 1.0s)
    def p_shock(pb, u):
        k = min(1.0, u / 0.22)
        sh = math.sin(u * 42.0) * 3.0 * k
        _loc(pb, "Hips", 0.0, 0.10 * k, -0.06 * k)
        _rot(pb, "Hips", -8.0 * k, 0.0, 6.0 * k)
        _rot(pb, "Chest", -14.0 * k, sh, -6.0 * k)
        _legs(pb, lt_x=26.0 * k, lt_y=10.0 * k, ls_x=-42.0 * k, lf_x=14.0 * k, rt_x=-16.0 * k, rt_y=-10.0 * k, rs_x=-26.0 * k)
        _arms(pb, -68.0 + 90.0 * k, -68.0 + 90.0 * k, -28.0 * k, 28.0 * k, -38.0 * k, 38.0 * k)

    # 14. Upgraded Smug Confident Contrapposto Lean (60f = 2.0s)
    def p_smug(pb, u):
        s = math.sin(2.0 * math.pi * u)
        _loc(pb, "Hips", 0.055 + 0.012 * s, 0.0, -0.03 + 0.012 * s)
        _rot(pb, "Hips", -3.0, 7.0, -12.0)
        _rot(pb, "Chest", 3.0, -7.0, 14.0)
        _legs(pb, lt_x=16.0, lt_y=9.0, ls_x=-24.0, lf_x=10.0, rt_x=-4.0, rt_y=-5.0, rs_x=-6.0)
        _arms(pb, -54.0, -54.0, -22.0, 22.0, -56.0, 56.0)

    # 15. Upgraded Athletic Crossover Basketball Dribble (30f = 1.0s)
    def p_dribble(pb, u):
        ph = 2.0 * math.pi * u
        b = abs(math.sin(ph))
        sw = math.sin(ph)
        cr = 1.0 - b
        _loc(pb, "Hips", 0.065 * sw, 0.0, -0.17 - 0.06 * cr)
        _rot(pb, "Hips", 16.0 + 6.0 * cr, 5.0 * sw, -14.0 + 6.0 * sw)
        _rot(pb, "Chest", 10.0, -5.0 * sw, 12.0 - 6.0 * sw)
        _legs(
            pb,
            lt_x=44.0 + 10.0 * cr,
            lt_y=14.0,
            ls_x=-58.0 - 12.0 * cr,
            lf_x=16.0,
            rt_x=24.0 + 10.0 * cr,
            rt_y=-14.0,
            rs_x=-48.0 - 12.0 * cr,
            rf_x=12.0,
        )
        _arms(pb, -46.0, -48.0 + 28.0 * b, -34.0, 42.0, -56.0, 30.0 + 36.0 * b)

    # 16. Overhand Jump Shot / Throw (24f = 0.8s)
    def p_throw(pb, u):
        if u < 0.35:
            k = u / 0.35
            _loc(pb, "Hips", 0.0, 0.0, -0.12 * k)
            _legs(pb, lt_x=34.0 * k, ls_x=-52.0 * k, rt_x=34.0 * k, rs_x=-52.0 * k)
            _arms(pb, -40.0 + 50.0 * k, -40.0 + 50.0 * k, -35.0 * k, 35.0 * k, -55.0 * k, 55.0 * k)
        else:
            k = min(1.0, (u - 0.35) / 0.35)
            jump = math.sin(math.pi * min(1.0, (u - 0.35) / 0.65))
            _loc(pb, "Hips", 0.0, 0.0, 0.36 * jump)
            _legs(pb, lt_x=16.0 * jump, ls_x=-28.0 * jump, lf_x=-20.0 * jump, rt_x=-10.0 * jump, rs_x=-20.0 * jump, rf_x=-20.0 * jump)
            _arms(pb, 58.0 * k, 64.0 * k, -42.0 * k, 42.0 * k, -10.0, 10.0)

    # 17. Karate Heavy-Bag Strike (24f = 0.8s)
    def p_strike(pb, u):
        hit = math.sin(2.0 * math.pi * u)
        _loc(pb, "Hips", 0.04 * hit, 0.0, -0.09)
        _rot(pb, "Hips", 10.0, 0.0, -18.0 * hit)
        _rot(pb, "Chest", 10.0, 0.0, 24.0 * hit)
        _legs(pb, lt_x=28.0, lt_y=12.0, ls_x=-40.0, rt_x=-16.0, rt_y=-12.0, rs_x=-24.0)
        _arms(pb, -20.0, -20.0, -48.0 - 28.0 * max(0.0, -hit), 48.0 + 28.0 * max(0.0, hit), -56.0 + 44.0 * max(0.0, -hit), 56.0 - 44.0 * max(0.0, hit))

    # 18. Lonely Sit on Bench (48f = 1.6s)
    def p_sit(pb, u):
        s = math.sin(2.0 * math.pi * u)
        _loc(pb, "Hips", 0.0, 0.0, -0.34)
        _rot(pb, "Spine", 10.0 + 2.0 * s, 0.0, 0.0)
        _rot(pb, "Chest", 10.0, 0.0, 0.0)
        _legs(pb, lt_x=86.0, lt_y=5.0, ls_x=-88.0 + 5.0 * s, rt_x=86.0, rt_y=-5.0, rs_x=-88.0 - 5.0 * s)
        _arms(pb, -62.0, -62.0, -24.0, 24.0, -42.0, 42.0)

    add_clip("act_idle_breathe", 60, p_idle)
    add_clip("act_walk_natural", 30, p_walk)
    add_clip("act_sprint_urgent", 20, p_sprint)
    add_clip("act_victory_groove", 48, p_groove)
    add_clip("act_party_hop", 30, p_hop)
    add_clip("act_dance_disco_point", 48, p_disco_point)
    add_clip("act_dance_shuffle_step", 36, p_shuffle_step)
    add_clip("act_dance_hype_jump", 30, p_hype_jump)
    add_clip("act_dance_twist_groove", 40, p_twist_groove)
    add_clip("act_dance_wave_sway", 48, p_wave_sway)
    add_clip("act_talk_animated", 48, p_talk_animated)
    add_clip("act_point_accuse", 30, p_point)
    add_clip("act_shock_recoil", 30, p_shock)
    add_clip("act_smug_lean", 60, p_smug)
    add_clip("act_dribble_ball", 30, p_dribble)
    add_clip("act_throw_overhand", 24, p_throw)
    add_clip("act_slap_swat", 24, p_strike)
    add_clip("act_sit_bench", 48, p_sit)

    for obj in list(bpy.data.objects):
        if obj.type == "MESH":
            bpy.data.objects.remove(obj, do_unlink=True)

    out_p = OUT_DIR / "actions_humanoid_v3.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(out_p),
        export_format="GLB",
        export_yup=True,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_frame_step=1,
    )
    kb = round(out_p.stat().st_size / 1024.0, 1)
    print(f"  [ACTIONS HUMANOID] {out_p.name}: {len(clips_meta)} clips @ {FPS}fps -> {kb:.1f} KB", flush=True)
    return {"file": out_p.name, "fps": FPS, "size_kb": kb, "clips": clips_meta}


def build_cat_actions_glb() -> dict[str, Any]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS
    milo = build_r15_milo()
    rig = milo["rig"]
    clips_meta: list[dict[str, Any]] = []

    def add_clip(name: str, frames: int, fn):
        _new_nla_action(rig, name, frames, fn)
        clips_meta.append({"name": name, "frames": frames, "duration_s": round(frames / float(FPS), 3)})

    def c_idle(pb, u):
        s = math.sin(2.0 * math.pi * u)
        _rot(pb, "Tail1", 8.0 * s, 0.0, 14.0 * s)
        _rot(pb, "Tail2", 6.0 * s, 0.0, 18.0 * s)
        _rot(pb, "Head", 3.0 * s, 0.0, 5.0 * s)

    def c_trot(pb, u):
        ph = 2.0 * math.pi * u
        s = math.sin(ph)
        _loc(pb, "Pelvis", 0.0, 0.0, 0.025 * abs(s))
        _rot(pb, "LegFL", 28.0 * s, 0.0, 0.0)
        _rot(pb, "LegBR", 28.0 * s, 0.0, 0.0)
        _rot(pb, "LegFR", -28.0 * s, 0.0, 0.0)
        _rot(pb, "LegBL", -28.0 * s, 0.0, 0.0)
        _rot(pb, "Tail1", 10.0, 0.0, 22.0 * s)

    def c_beg_paw(pb, u):
        ph = 2.0 * math.pi * u
        s = math.sin(ph)
        b = math.sin(ph * 2.0)
        # Positive X on Pelvis/Chest rears Milo UP proudly on his hind legs!
        _loc(pb, "Pelvis", 0.0, 0.0, 0.07 + 0.032 * abs(b))
        _rot(pb, "Pelvis", 34.0, 0.0, 10.0 * s)
        _rot(pb, "Chest", 14.0, 0.0, -8.0 * s)
        _rot(pb, "Head", -28.0, 0.0, 14.0 * s)
        _rot(pb, "LegFL", -46.0 + 30.0 * b, 0.0, 16.0)
        _rot(pb, "LegFR", -46.0 - 30.0 * b, 0.0, -16.0)
        _rot(pb, "Tail1", 18.0, 0.0, 32.0 * s)

    def c_pounce(pb, u):
        ph = 2.0 * math.pi * u
        hop = abs(math.sin(ph))
        _loc(pb, "Pelvis", 0.0, 0.0, 0.22 * hop)
        _rot(pb, "Pelvis", 18.0 * hop, 0.0, 0.0)
        _rot(pb, "LegFL", -42.0 * hop, 0.0, 0.0)
        _rot(pb, "LegFR", -42.0 * hop, 0.0, 0.0)
        _rot(pb, "LegBL", 36.0 * hop, 0.0, 0.0)
        _rot(pb, "LegBR", 36.0 * hop, 0.0, 0.0)
        _rot(pb, "Tail1", 25.0, 0.0, 20.0 * math.sin(ph * 2.0))

    add_clip("cat_idle", 48, c_idle)
    add_clip("cat_trot", 24, c_trot)
    add_clip("cat_beg_paw", 36, c_beg_paw)
    add_clip("cat_pounce", 24, c_pounce)

    for obj in list(bpy.data.objects):
        if obj.type == "MESH":
            bpy.data.objects.remove(obj, do_unlink=True)

    out_p = OUT_DIR / "actions_cat_v3.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(out_p),
        export_format="GLB",
        export_yup=True,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_frame_step=1,
    )
    kb = round(out_p.stat().st_size / 1024.0, 1)
    print(f"  [ACTIONS CAT     ] {out_p.name}: {len(clips_meta)} clips @ {FPS}fps -> {kb:.1f} KB", flush=True)
    return {"file": out_p.name, "fps": FPS, "size_kb": kb, "clips": clips_meta}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    h = build_humanoid_actions_glb()
    c = build_cat_actions_glb()
    (OUT_DIR / "actions_v3_manifest.json").write_text(
        json.dumps({"fps": FPS, "humanoid": h, "cat": c}, indent=2),
        encoding="utf-8",
    )
    print("[M2b DONE] Exported Studio V3.1 30fps Expressive Animation GLBs!")


if __name__ == "__main__":
    main()
