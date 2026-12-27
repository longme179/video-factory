"""
Studio V3 Asset Forge — Milestone 2b:
Author & export 30fps Zero-Clipping Animation Libraries for our True T-Pose R15 Cast:
  - `assets/three_studio/actions_humanoid_v3.glb` (12 Studio V3 R15 actions @ 30fps)
  - `assets/three_studio/actions_cat_v3.glb` (4 Milo cat actions @ 30fps)

Verified T-Pose R15 Bone Axes (`build_r15_cast.py`):
  - UpperArm.L (+X) / UpperArm.R (-X):
      rx = -68 deg lowers arm cleanly DOWN to side (0 = T-pose, +45 = raised cheering!)
      rz = swings arm forward (-rz on L, +rz on R) or back (+rz on L, -rz on R)
  - Forearm.L / R:
      rz = bends elbow forward (-rz on L, +rz on R)
  - Thigh.L / R (-Z down):
      rx = +rx swings leg forward, -rx swings leg back
  - Shin.L / R:
      rx = -rx bends knee naturally backward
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
    # Push onto its own NLA track so glTF exporter writes ALL named AnimationClips cleanly!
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

    # Helper for relaxed T-Pose -> natural side-arm baseline
    def _arms_relaxed(pb, l_rx=-68.0, r_rx=-68.0, l_rz=-8.0, r_rz=8.0, l_el=-16.0, r_el=16.0):
        _rot(pb, "UpperArm.L", l_rx, 0.0, l_rz)
        _rot(pb, "Forearm.L", 0.0, 0.0, l_el)
        _rot(pb, "UpperArm.R", r_rx, 0.0, r_rz)
        _rot(pb, "Forearm.R", 0.0, 0.0, r_el)

    clips_meta: list[dict[str, Any]] = []

    def add_clip(name: str, frames: int, fn):
        _new_nla_action(rig, name, frames, fn)
        clips_meta.append({"name": name, "frames": frames, "duration_s": round(frames / float(FPS), 3)})

    # 1. Idle Breathe (60f = 2.0s smooth loop)
    def p_idle(pb, u):
        s = math.sin(2.0 * math.pi * u)
        _loc(pb, "Hips", 0.010 * s, 0.0, 0.012 * s)
        _rot(pb, "Chest", -1.8 * s, 0.0, 2.0 * s)
        _arms_relaxed(pb, -68.0 + 3.0 * s, -68.0 + 3.0 * s, -8.0, 8.0, -18.0, 18.0)

    # 2. Natural Campus Walk (30f = 1.0s smooth loop)
    def p_walk(pb, u):
        ph = 2.0 * math.pi * u
        s, c = math.sin(ph), math.cos(ph)
        bob = abs(c)
        _loc(pb, "Hips", 0.022 * s, 0.0, -0.036 * (1.0 - bob))
        _rot(pb, "Hips", 4.5, 3.0 * s, -8.0 * s)
        _rot(pb, "Chest", 3.5, -3.0 * s, 10.0 * s)
        _rot(pb, "Thigh.L", 30.0 * s, 0.0, 0.0)
        _rot(pb, "Shin.L", -max(4.0, 42.0 * max(0.0, -c) + 8.0), 0.0, 0.0)
        _rot(pb, "Thigh.R", -30.0 * s, 0.0, 0.0)
        _rot(pb, "Shin.R", -max(4.0, 42.0 * max(0.0, c) + 8.0), 0.0, 0.0)
        # Opposite arm swing cleanly clear of torso!
        _arms_relaxed(pb, -66.0, -66.0, 28.0 * s, 28.0 * s, -22.0 - 14.0 * max(0.0, -s), 22.0 + 14.0 * max(0.0, s))

    # 3. Urgent Sprint (20f = 0.67s loop)
    def p_sprint(pb, u):
        ph = 2.0 * math.pi * u
        s, c = math.sin(ph), math.cos(ph)
        bob = abs(c)
        _loc(pb, "Hips", 0.028 * s, 0.0, -0.055 * (1.0 - bob))
        _rot(pb, "Hips", 14.0, 4.0 * s, -12.0 * s)
        _rot(pb, "Chest", 10.0, -4.0 * s, 14.0 * s)
        _rot(pb, "Thigh.L", 46.0 * s, 0.0, 0.0)
        _rot(pb, "Shin.L", -max(8.0, 62.0 * max(0.0, -c) + 12.0), 0.0, 0.0)
        _rot(pb, "Thigh.R", -46.0 * s, 0.0, 0.0)
        _rot(pb, "Shin.R", -max(8.0, 62.0 * max(0.0, c) + 12.0), 0.0, 0.0)
        _arms_relaxed(pb, -60.0, -60.0, 48.0 * s, 48.0 * s, -68.0, 68.0)

    # 4. Victory Party Groove Dance (48f = 1.6s @ 125 BPM loop — ZERO arm clipping!)
    def p_groove(pb, u):
        ph = 2.0 * math.pi * u
        b = math.sin(ph * 2.0)
        sw = math.sin(ph)
        _loc(pb, "Hips", 0.055 * sw, 0.0, -0.055 * (1.0 - abs(b)))
        _rot(pb, "Hips", 4.0, 6.0 * sw, 14.0 * sw)
        _rot(pb, "Chest", 4.0, -6.0 * sw, -12.0 * sw)
        _rot(pb, "Thigh.L", 16.0 * (1.0 - abs(b)), 0.0, 6.0)
        _rot(pb, "Shin.L", -28.0 * (1.0 - abs(b)), 0.0, 0.0)
        _rot(pb, "Thigh.R", 16.0 * (1.0 - abs(b)), 0.0, -6.0)
        _rot(pb, "Shin.R", -28.0 * (1.0 - abs(b)), 0.0, 0.0)
        # Wide celebratory pumping arms!
        _arms_relaxed(pb, 22.0 + 20.0 * b, 22.0 - 20.0 * b, -18.0, 18.0, -34.0, 34.0)

    # 5. Party Hop Bounce (30f = 1.0s loop)
    def p_hop(pb, u):
        ph = 2.0 * math.pi * u
        hop = abs(math.sin(ph))
        sw = math.cos(ph * 0.5)
        _loc(pb, "Hips", 0.035 * sw, 0.0, 0.16 * hop - 0.04)
        _rot(pb, "Chest", 4.0, -5.0 * sw, -8.0 * sw)
        _rot(pb, "Thigh.L", 28.0 * hop, 0.0, 6.0)
        _rot(pb, "Shin.L", -44.0 * hop, 0.0, 0.0)
        _rot(pb, "Thigh.R", 28.0 * hop, 0.0, -6.0)
        _rot(pb, "Shin.R", -44.0 * hop, 0.0, 0.0)
        _arms_relaxed(pb, 28.0 + 26.0 * hop, 28.0 + 26.0 * hop, -16.0, 16.0, -24.0, 24.0)

    # 6. Snappy Point Accuse / Taunt (30f = 1.0s)
    def p_point(pb, u):
        # 5f anticipation -> 4f snappy jab -> hold with energetic pulse
        if u < 0.18:
            k = u / 0.18
            _rot(pb, "Chest", 0.0, 0.0, 10.0 * k)
            _arms_relaxed(pb, -68.0, -60.0 + 20.0 * k, -8.0, -14.0 * k, -16.0, 35.0 * k)
        else:
            pulse = math.sin((u - 0.18) * 14.0) * 4.0
            _rot(pb, "Chest", 8.0, 0.0, -14.0)
            # Right arm extended forward pointing straight at rival!
            _arms_relaxed(pb, -66.0, -12.0 + pulse, -10.0, 74.0, -22.0, 8.0)

    # 7. Snappy Shock Recoil (30f = 1.0s)
    def p_shock(pb, u):
        k = min(1.0, u / 0.22)
        sh = math.sin(u * 42.0) * 2.5 * k
        _loc(pb, "Hips", 0.0, 0.06 * k, 0.03 * k)
        _rot(pb, "Chest", -10.0 * k, sh, 0.0)
        _arms_relaxed(pb, -68.0 + 82.0 * k, -68.0 + 82.0 * k, -26.0 * k, 26.0 * k, -42.0 * k, 42.0 * k)

    # 8. Smug Confident Lean (60f = 2.0s loop)
    def p_smug(pb, u):
        s = math.sin(2.0 * math.pi * u)
        _loc(pb, "Hips", 0.04, 0.0, -0.02 + 0.01 * s)
        _rot(pb, "Hips", -3.0, 4.0, -10.0)
        _rot(pb, "Chest", 2.0, -5.0, 12.0)
        _arms_relaxed(pb, -58.0, -58.0, -18.0, 18.0, -52.0, 52.0)

    # 9. Basketball Dribble (30f = 1.0s loop)
    def p_dribble(pb, u):
        ph = 2.0 * math.pi * u
        b = abs(math.sin(ph))
        cr = 1.0 - b
        _loc(pb, "Hips", 0.025 * math.sin(ph), 0.0, -0.14 - 0.05 * cr)
        _rot(pb, "Hips", 14.0 + 5.0 * cr, 0.0, -10.0)
        _rot(pb, "Chest", 8.0, 0.0, 8.0)
        _rot(pb, "Thigh.L", 34.0 + 8.0 * cr, 0.0, 6.0)
        _rot(pb, "Shin.L", -46.0 - 10.0 * cr, 0.0, 0.0)
        _rot(pb, "Thigh.R", 26.0 + 8.0 * cr, 0.0, -6.0)
        _rot(pb, "Shin.R", -42.0 - 10.0 * cr, 0.0, 0.0)
        _arms_relaxed(pb, -52.0, -50.0 + 24.0 * b, -28.0, 38.0, -48.0, 32.0 + 30.0 * b)

    # 10. Overhand Jump Shot / Throw (24f = 0.8s)
    def p_throw(pb, u):
        if u < 0.35:
            k = u / 0.35
            _loc(pb, "Hips", 0.0, 0.0, -0.10 * k)
            _rot(pb, "Thigh.L", 28.0 * k, 0.0, 0.0)
            _rot(pb, "Shin.L", -42.0 * k, 0.0, 0.0)
            _rot(pb, "Thigh.R", 28.0 * k, 0.0, 0.0)
            _rot(pb, "Shin.R", -42.0 * k, 0.0, 0.0)
            _arms_relaxed(pb, -40.0 + 50.0 * k, -40.0 + 50.0 * k, -35.0 * k, 35.0 * k, -55.0 * k, 55.0 * k)
        else:
            k = min(1.0, (u - 0.35) / 0.35)
            jump = math.sin(math.pi * min(1.0, (u - 0.35) / 0.65))
            _loc(pb, "Hips", 0.0, 0.0, 0.34 * jump)
            _arms_relaxed(pb, 58.0 * k, 64.0 * k, -42.0 * k, 42.0 * k, -10.0, 10.0)

    # 11. Karate Heavy-Bag Strike (24f = 0.8s loop)
    def p_strike(pb, u):
        hit = math.sin(2.0 * math.pi * u)
        _rot(pb, "Hips", 8.0, 0.0, -16.0 * hit)
        _rot(pb, "Chest", 8.0, 0.0, 22.0 * hit)
        _arms_relaxed(pb, -20.0, -20.0, -48.0 - 28.0 * max(0.0, -hit), 48.0 + 28.0 * max(0.0, hit), -56.0 + 44.0 * max(0.0, -hit), 56.0 - 44.0 * max(0.0, hit))

    # 12. Lonely Sit on Bench (48f = 1.6s loop)
    def p_sit(pb, u):
        s = math.sin(2.0 * math.pi * u)
        _loc(pb, "Hips", 0.0, 0.0, -0.34)
        _rot(pb, "Spine", 10.0 + 2.0 * s, 0.0, 0.0)
        _rot(pb, "Chest", 10.0, 0.0, 0.0)
        _rot(pb, "Thigh.L", 86.0, 0.0, 5.0)
        _rot(pb, "Shin.L", -88.0, 0.0, 0.0)
        _rot(pb, "Thigh.R", 86.0, 0.0, -5.0)
        _rot(pb, "Shin.R", -88.0, 0.0, 0.0)
        _arms_relaxed(pb, -62.0, -62.0, -24.0, 24.0, -42.0, 42.0)

    add_clip("act_idle_breathe", 60, p_idle)
    add_clip("act_walk_natural", 30, p_walk)
    add_clip("act_sprint_urgent", 20, p_sprint)
    add_clip("act_victory_groove", 48, p_groove)
    add_clip("act_party_hop", 30, p_hop)
    add_clip("act_point_accuse", 30, p_point)
    add_clip("act_shock_recoil", 30, p_shock)
    add_clip("act_smug_lean", 60, p_smug)
    add_clip("act_dribble_ball", 30, p_dribble)
    add_clip("act_throw_overhand", 24, p_throw)
    add_clip("act_slap_swat", 24, p_strike)
    add_clip("act_sit_bench", 48, p_sit)

    # Remove mesh geometry so actions_humanoid_v3.glb stays ultra-tiny (pure skeleton + animations!)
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
        _loc(pb, "Pelvis", 0.0, 0.0, 0.07 + 0.025 * abs(b))
        _rot(pb, "Pelvis", 32.0, 0.0, 8.0 * s)
        _rot(pb, "Chest", 14.0, 0.0, -6.0 * s)
        _rot(pb, "Head", -26.0, 0.0, 12.0 * s)
        _rot(pb, "LegFL", -42.0 + 26.0 * b, 0.0, 14.0)
        _rot(pb, "LegFR", -42.0 - 26.0 * b, 0.0, -14.0)
        _rot(pb, "Tail1", 16.0, 0.0, 26.0 * s)

    def c_pounce(pb, u):
        ph = 2.0 * math.pi * u
        hop = abs(math.sin(ph))
        _loc(pb, "Pelvis", 0.0, 0.0, 0.22 * hop)
        _rot(pb, "Pelvis", -16.0 * hop, 0.0, 0.0)
        _rot(pb, "LegFL", -42.0 * hop, 0.0, 0.0)
        _rot(pb, "LegFR", -42.0 * hop, 0.0, 0.0)
        _rot(pb, "LegBL", 36.0 * hop, 0.0, 0.0)
        _rot(pb, "LegBR", 36.0 * hop, 0.0, 0.0)
        _rot(pb, "Tail1", 12.0, 0.0, 22.0 * math.sin(ph))

    add_clip("cat_idle_breathe", 48, c_idle)
    add_clip("cat_trot", 24, c_trot)
    add_clip("cat_beg_paw", 30, c_beg_paw)
    add_clip("cat_pounce_leap", 30, c_pounce)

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
    manifest = {"fps": FPS, "humanoid": h, "cat": c}
    (OUT_DIR / "actions_v3_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("[M2b DONE] Exported Studio V3 30fps Animation GLBs!")


if __name__ == "__main__":
    main()
