"""
Episode 01 ("In this school..." Series): "THE SHADOW SWAP" (`school01_shadow_swap`, ~87.4s @ 24fps)
Hybrid Turbo Fast-EEVEE 3D Cinematic Renderer inside reusable `HCMUE-in-3D` Campus World.

Round 2 Precision Fixes Applied:
  - Exact `face_toward_deg()` / `face_3q_deg()` helper (character front is `-Y` at rz=0 -> ZERO back-turned actors!)
  - Auto Line-of-Sight raycast check in `--scout` (ZERO brick pillars blocking any shot!)
  - Ultra-bold Montserrat-900 signage props (`TWO LIVING SHADOWS`, `EXPELLED 12:00 PM`, `A+`)
  - Noise-free Additive Spotlight Cone + Fresnel Rim-Only Swap Shockwave + Readable Dark-Gym Rim Suspense
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import bpy
from mathutils import Vector

from vf_pipeline.campus_studio.characters import (
    build_campus_cat,
    build_humanoid_cast,
    set_character_face,
)
from vf_pipeline.campus_studio.props import (
    PROPS_TEX_DIR,
    build_glowing_shadow_disc,
    build_gym_breaker_box,
    build_kebab_skewer,
    build_swap_flash_orb,
    build_textured_card,
    make_additive_beam_mat,
)
from vf_pipeline.campus_studio.stages import (
    add_stage_fill_lights,
    apply_lighting_mood,
    cull_distant_zones,
    ground_z_at,
    load_campus_world,
)

REPO_ROOT = Path(__file__).resolve().parents[5]
EP_DIR = REPO_ROOT / "episodes" / "school01_shadow_swap"
BUILD_DIR = EP_DIR / "build"
FRAMES_DIR = BUILD_DIR / "frames"
SCOUT_DIR = BUILD_DIR / "scout"


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def smoothstep(x: float) -> float:
    x = clamp01(x)
    return x * x * (3.0 - 2.0 * x)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * clamp01(t)


def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    u = clamp01(t)
    return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u)


def face_toward_deg(src_xy: tuple[float, float], dst_xy: tuple[float, float]) -> float:
    """Return exact Blender Z rotation (deg) so character's front (-Y at rz=0) points straight at dst_xy!"""
    dx = dst_xy[0] - src_xy[0]
    dy = dst_xy[1] - src_xy[1]
    return math.degrees(math.atan2(dx, -dy))


def face_3q_deg(src_xy: tuple[float, float], partner_xy: tuple[float, float], cam_xy: tuple[float, float], cam_w: float = 0.48) -> float:
    """Aim character 3/4 toward BOTH their scene partner AND the camera so faces are always expressive & readable!"""
    tx = partner_xy[0] * (1.0 - cam_w) + cam_xy[0] * cam_w
    ty = partner_xy[1] * (1.0 - cam_w) + cam_xy[1] * cam_w
    return face_toward_deg(src_xy, (tx, ty))


def orient_card_to_camera(card: bpy.types.Object, loc: tuple[float, float, float], cam_loc: tuple[float, float, float]) -> None:
    """Stand a 2D textured card upright facing directly toward the camera (upright, un-mirrored, 100% readable!)."""
    card.location = Vector(loc)
    rz = face_toward_deg((loc[0], loc[1]), (cam_loc[0], cam_loc[1]))
    card.rotation_euler = (math.radians(90.0), 0.0, math.radians(rz))


# ---------------------------------------------------------------------------
# Fluid Biomechanical Full-Body Pose Driver (Zero Face-Blocking!)
# ---------------------------------------------------------------------------
def _pb_rot(pb, name: str, rx: float, ry: float, rz: float) -> None:
    if name in pb:
        pb[name].rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))


def _pb_loc(pb, name: str, x: float, y: float, z: float) -> None:
    if name in pb:
        pb[name].location = Vector((x, y, z))


def reset_humanoid_pose(rig: bpy.types.Object) -> None:
    for b in rig.pose.bones:
        b.location = Vector((0.0, 0.0, 0.0))
        b.rotation_euler = (0.0, 0.0, 0.0)


def pose_humanoid(rig: bpy.types.Object, action: str, t: float, talk_amp: float = 0.0) -> None:
    reset_humanoid_pose(rig)
    pb = rig.pose.bones
    nod = math.sin(t * 14.0) * 6.5 * talk_amp
    breath = math.sin(t * 2.8)

    if action == "idle":
        _pb_loc(pb, "Hips", 0.012 * breath, 0, 0.010 * breath)
        _pb_rot(pb, "Chest", -1.5 * breath, 0, 2.5 * breath)
        _pb_rot(pb, "Head", 2.0 + nod, 3.0 * breath, 2.0 * math.sin(t * 1.4))
        _pb_rot(pb, "UpperArm.L", -6, 0, 10)
        _pb_rot(pb, "Forearm.L", -18, 0, 0)
        _pb_rot(pb, "UpperArm.R", -6, 0, -10)
        _pb_rot(pb, "Forearm.R", -18 - 10 * talk_amp, 0, 0)

    elif action in ("walk", "sprint"):
        spd = 12.5 if action == "sprint" else 6.8
        amp = 1.40 if action == "sprint" else 1.0
        ph = t * spd
        s = math.sin(ph)
        c = math.cos(ph)
        bob = abs(c)
        lean = 14.0 if action == "sprint" else 4.5
        _pb_loc(pb, "Hips", 0.024 * s * amp, 0, -0.040 * (1.0 - bob) * amp)
        _pb_rot(pb, "Hips", lean * 0.4, 3.8 * s * amp, -9.0 * s * amp)
        _pb_rot(pb, "Spine", lean * 0.35, -3.0 * s * amp, 5.5 * s * amp)
        _pb_rot(pb, "Chest", lean * 0.35, -3.5 * s * amp, 10.0 * s * amp)
        _pb_rot(pb, "Head", -lean * 0.5 + nod, 2.0 * s, -4.0 * s)
        _pb_rot(pb, "Thigh.L", -28.0 * s * amp, 0, 0)
        _pb_rot(pb, "Shin.L", max(4.0, 44.0 * max(0.0, -c) * amp + 12.0), 0, 0)
        _pb_rot(pb, "Foot.L", -10.0 * s, 0, 0)
        _pb_rot(pb, "Thigh.R", 28.0 * s * amp, 0, 0)
        _pb_rot(pb, "Shin.R", max(4.0, 44.0 * max(0.0, c) * amp + 12.0), 0, 0)
        _pb_rot(pb, "Foot.R", 10.0 * s, 0, 0)
        _pb_rot(pb, "UpperArm.L", 30.0 * s * amp, 0, 14.0)
        _pb_rot(pb, "Forearm.L", -34.0 - 14.0 * max(0.0, -s), 0, 0)
        _pb_rot(pb, "UpperArm.R", -30.0 * s * amp, 0, -14.0)
        _pb_rot(pb, "Forearm.R", -34.0 - 14.0 * max(0.0, s), 0, 0)

    elif action == "shock":
        shiver = math.sin(t * 28.0) * 2.5
        _pb_loc(pb, "Hips", 0.0, 0.05, 0.03 + 0.015 * abs(math.sin(t * 10.0)))
        _pb_rot(pb, "Hips", -10, 0, shiver)
        _pb_rot(pb, "Chest", -8, 0, -shiver)
        _pb_rot(pb, "Head", -4 + nod, shiver, 0)
        _pb_rot(pb, "UpperArm.L", -42, 0, 46)
        _pb_rot(pb, "Forearm.L", -30, 0, 18)
        _pb_rot(pb, "UpperArm.R", -42, 0, -46)
        _pb_rot(pb, "Forearm.R", -30, 0, -18)
        _pb_rot(pb, "Thigh.L", -12, 0, 4)
        _pb_rot(pb, "Shin.L", 22, 0, 0)
        _pb_rot(pb, "Thigh.R", 10, 0, -4)
        _pb_rot(pb, "Shin.R", 14, 0, 0)

    elif action == "smirk_lunge":
        _pb_loc(pb, "Hips", 0.0, -0.05, -0.06)
        _pb_rot(pb, "Hips", 14, 0, -12)
        _pb_rot(pb, "Chest", 12, 0, 14)
        _pb_rot(pb, "Head", -12 + nod, 0, -6)
        _pb_rot(pb, "Thigh.L", -32, 0, 4)
        _pb_rot(pb, "Shin.L", 34, 0, 0)
        _pb_rot(pb, "Thigh.R", 26, 0, -4)
        _pb_rot(pb, "Shin.R", 18, 0, 0)
        _pb_rot(pb, "UpperArm.R", -48, 0, -28)
        _pb_rot(pb, "Forearm.R", -16, 0, 0)
        _pb_rot(pb, "UpperArm.L", 26, 0, 28)
        _pb_rot(pb, "Forearm.L", -24, 0, 0)

    elif action == "point_warn":
        _pb_loc(pb, "Hips", -0.02, 0, -0.02)
        _pb_rot(pb, "Chest", 6, 0, -12)
        _pb_rot(pb, "Head", -3 + nod, 0, 10)
        _pb_rot(pb, "UpperArm.R", -58, 0, -34)
        _pb_rot(pb, "Forearm.R", -12, 0, 0)
        _pb_rot(pb, "UpperArm.L", -26, 0, 34)
        _pb_rot(pb, "Forearm.L", -32, 0, 0)

    elif action == "slide_dodge":
        _pb_loc(pb, "Hips", 0.0, 0.0, -0.14)
        _pb_rot(pb, "Hips", -10, 6, -16)
        _pb_rot(pb, "Chest", 10, -4, 14)
        _pb_rot(pb, "Head", -4 + nod, 0, 8)
        _pb_rot(pb, "Thigh.L", -44, 0, 8)
        _pb_rot(pb, "Shin.L", 64, 0, 0)
        _pb_rot(pb, "Thigh.R", 16, 0, -8)
        _pb_rot(pb, "Shin.R", 38, 0, 0)
        _pb_rot(pb, "UpperArm.L", -28, 0, 50)
        _pb_rot(pb, "UpperArm.R", -24, 0, -50)

    elif action in ("hold_prop_right", "hand_award", "chomp_kebab"):
        _pb_loc(pb, "Hips", 0.01 * breath, 0, 0.01 * breath)
        _pb_rot(pb, "Chest", 2, 0, -6)
        _pb_rot(pb, "Head", nod, 3.0 * breath, 4)
        if action == "chomp_kebab":
            _pb_rot(pb, "UpperArm.R", -44, 0, -30)
            _pb_rot(pb, "Forearm.R", -38, 0, -12)
        else:
            _pb_rot(pb, "UpperArm.R", -50, 0, -28)
            _pb_rot(pb, "Forearm.R", -20, 0, 0)
        _pb_rot(pb, "UpperArm.L", -10, 0, 16)
        _pb_rot(pb, "Forearm.L", -24, 0, 0)

    elif action == "pull_lever":
        _pb_loc(pb, "Hips", 0.0, 0.0, -0.05)
        _pb_rot(pb, "Chest", 8, 0, 12)
        _pb_rot(pb, "Head", -4 + nod, 0, -8)
        _pb_rot(pb, "UpperArm.R", -62, 0, -34)
        _pb_rot(pb, "Forearm.R", -16, 0, 0)
        _pb_rot(pb, "UpperArm.L", 12, 0, 26)
        _pb_rot(pb, "Forearm.L", -26, 0, 0)

    elif action == "celebrate":
        b = math.sin(t * 7.2)
        _pb_loc(pb, "Hips", 0.055 * b, 0, -0.055 * (1.0 - abs(b)))
        _pb_rot(pb, "Hips", 4, 6 * b, 12 * b)
        _pb_rot(pb, "Chest", 4, -5 * b, -10 * b)
        _pb_rot(pb, "Head", 6 * abs(b) + nod, -6 * b, 0)
        _pb_rot(pb, "UpperArm.L", -46 - 12 * max(0.0, b), 0, 54)
        _pb_rot(pb, "Forearm.L", -26, 0, 18)
        _pb_rot(pb, "UpperArm.R", -46 - 12 * max(0.0, -b), 0, -54)
        _pb_rot(pb, "Forearm.R", -26, 0, -18)
        _pb_rot(pb, "Thigh.L", -14 * (1.0 - abs(b)), 0, 5)
        _pb_rot(pb, "Shin.L", 28 * (1.0 - abs(b)), 0, 0)
        _pb_rot(pb, "Thigh.R", -14 * (1.0 - abs(b)), 0, -5)
        _pb_rot(pb, "Shin.R", 28 * (1.0 - abs(b)), 0, 0)


def pose_cat(cat_rig: bpy.types.Object, action: str, t: float) -> None:
    for b in cat_rig.pose.bones:
        b.location = Vector((0, 0, 0))
        b.rotation_euler = (0, 0, 0)
    pb = cat_rig.pose.bones
    sway = math.sin(t * 5.0)

    if action == "trot":
        s = math.sin(t * 11.0)
        _pb_loc(pb, "Pelvis", 0, 0, 0.02 * abs(s))
        _pb_rot(pb, "Pelvis", 4 * s, 0, 6 * s)
        _pb_rot(pb, "Chest", -4 * s, 0, -6 * s)
        _pb_rot(pb, "Head", -10, 4 * s, 0)
        _pb_rot(pb, "LegFL", -28 * s, 0, 0)
        _pb_rot(pb, "LegBR", -28 * s, 0, 0)
        _pb_rot(pb, "LegFR", 28 * s, 0, 0)
        _pb_rot(pb, "LegBL", 28 * s, 0, 0)
        _pb_rot(pb, "Tail1", 10, 0, 24 * s)
        _pb_rot(pb, "Tail2", 12, 0, 28 * math.sin(t * 11.0 - 0.5))
        _pb_rot(pb, "Tail3", 12, 0, 32 * math.sin(t * 11.0 - 1.0))

    elif action == "leap":
        _pb_rot(pb, "Pelvis", -16, 0, 0)
        _pb_rot(pb, "Chest", -22, 0, 0)
        _pb_rot(pb, "Head", -18, 0, 0)
        _pb_rot(pb, "LegFL", -56, 0, 0)
        _pb_rot(pb, "LegFR", -56, 0, 0)
        _pb_rot(pb, "LegBL", 58, 0, 0)
        _pb_rot(pb, "LegBR", 58, 0, 0)
        _pb_rot(pb, "Tail1", -18, 0, 12 * sway)
        _pb_rot(pb, "Tail2", -12, 0, 16 * sway)

    elif action == "panic_paws":
        hop = abs(math.sin(t * 12.0)) * 0.08
        _pb_loc(pb, "Pelvis", 0, 0, hop)
        _pb_rot(pb, "Pelvis", -24, 0, 0)
        _pb_rot(pb, "Chest", -22, 0, 5 * math.sin(t * 18.0))
        _pb_rot(pb, "Head", 18, 0, 8 * math.sin(t * 16.0))
        _pb_rot(pb, "LegFL", -62 + 12 * math.sin(t * 18.0), 0, 14)
        _pb_rot(pb, "LegFR", -62 - 12 * math.sin(t * 18.0), 0, -14)
        _pb_rot(pb, "Tail1", 28, 0, 18 * math.sin(t * 20.0))

    elif action == "beg_kebab":
        paw = math.sin(t * 6.5)
        _pb_loc(pb, "Pelvis", 0, 0, -0.03)
        _pb_rot(pb, "Pelvis", -20, 0, 0)
        _pb_rot(pb, "Chest", -16, 0, 4 * sway)
        _pb_rot(pb, "Head", -14, 6 * sway, 0)
        _pb_rot(pb, "LegFL", -54 + 18 * paw, 0, 8)
        _pb_rot(pb, "LegFR", -18, 0, 0)
        _pb_rot(pb, "Tail1", -8, 0, 18 * sway)
        _pb_rot(pb, "Tail2", -6, 0, 22 * sway)

    else:
        _pb_rot(pb, "Head", -6, 5 * sway, 0)
        _pb_rot(pb, "Tail1", 6, 0, 18 * sway)
        _pb_rot(pb, "Tail2", 8, 0, 24 * math.sin(t * 5.0 - 0.5))


def set_tree_visibility(root_obj: bpy.types.Object, visible: bool) -> None:
    hide = not visible
    root_obj.hide_render = hide
    root_obj.hide_viewport = hide
    for ch in root_obj.children_recursive:
        ch.hide_render = hide
        ch.hide_viewport = hide


def set_camera_look(
    cam: bpy.types.Object,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    lens_mm: float = 28.0,
    roll_deg: float = 0.0,
) -> None:
    cam.location = Vector(loc)
    direction = Vector(target) - cam.location
    rot = direction.to_track_quat("-Z", "Y").to_euler()
    if abs(roll_deg) > 0.01:
        rot.rotate_axis("Z", math.radians(roll_deg))
    cam.rotation_euler = rot
    cam.data.lens = float(lens_mm)
    cam.data.dof.use_dof = False


def set_shadow_disc(disc: dict, x: float, y: float, z: float, visible: bool, scale_y: float = 1.0, rot_z_deg: float = 0.0) -> None:
    root = disc["root"]
    set_tree_visibility(root, visible)
    if visible:
        root.location = Vector((x, y, z))
        root.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
        root.scale = (1.0, scale_y, 1.0)


def configure_hybrid_speed(scene: bpy.types.Scene, bloom_on: bool) -> None:
    if hasattr(scene.render, "use_compositing"):
        scene.render.use_compositing = bloom_on
    scene.eevee.taa_render_samples = 14 if bloom_on else 12
    if hasattr(scene.eevee, "use_gtao"):
        scene.eevee.use_gtao = False
    if hasattr(scene.eevee, "shadow_pool_size"):
        scene.eevee.shadow_pool_size = "128"


def check_los_clear(scene: bpy.types.Scene, cam_loc: Vector, tgt_loc: Vector) -> str:
    """Raycast between camera and target against static campus meshes to catch blocking pillars immediately!"""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    cast_col = bpy.data.collections.get("80_Campus_Cast")
    prev = cast_col.hide_viewport if cast_col else False
    if cast_col:
        cast_col.hide_viewport = True
    try:
        vec = tgt_loc - cam_loc
        dist = vec.length
        if dist < 0.2:
            return "CLEAR"
        hit, hit_loc, _, _, obj, _ = scene.ray_cast(depsgraph, cam_loc, vec.normalized(), distance=dist - 0.35)
        if hit and obj and not obj.hide_render:
            return f"BLOCKED({obj.name} @ {(hit_loc - cam_loc).length:.2f}m)"
    finally:
        if cast_col:
            cast_col.hide_viewport = prev
    return "CLEAR"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scout", action="store_true", help="Render 16 hero frames across all stages for instant QA")
    parser.add_argument("--start-frame", type=int, default=0)
    parser.add_argument("--end-frame", type=int, default=-1)
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing frames in start..end range")
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    args = parser.parse_args(argv)

    tl_path = BUILD_DIR / "timeline.json"
    tl = json.loads(tl_path.read_text())
    fps = int(tl["fps"])
    total_frames = int(tl["total_frames"])
    m = tl["markers"]
    cues = tl["cues"]

    t_boot = time.time()
    scene = load_campus_world("daylight_ghibli", width=720, height=1280, fps=fps, samples=12, fast_mode=True)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 95
    configure_hybrid_speed(scene, bloom_on=False)

    # Tame Gym hardwood floor specular glare so Area lights NEVER create blinding pink rectangles!
    for mat in bpy.data.materials:
        if any(k in mat.name.lower() for k in ("gym", "wood", "court")):
            if mat.node_tree:
                bsdf = mat.node_tree.nodes.get("Principled BSDF")
                if bsdf and "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                    bsdf.inputs["Roughness"].default_value = 0.56
                if bsdf and "Coat Weight" in bsdf.inputs:
                    bsdf.inputs["Coat Weight"].default_value = 0.08

    cam_data = bpy.data.cameras.new("Ep01Cam")
    cam_data.clip_start = 0.06
    cam_data.clip_end = 600.0
    cam = bpy.data.objects.new("Ep01Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    # Build 6-Character Shared-Armature Ensemble ONCE!
    cast = {
        "minh": build_humanoid_cast("minh", name="Minh", location=(0, 0, -50), scene=scene),
        "linh": build_humanoid_cast("linh", name="Linh", location=(0, 0, -50), scene=scene),
        "hung": build_humanoid_cast("thay_hung", name="Hung", location=(0, 0, -50), scene=scene),
        "khai": build_humanoid_cast("khai", name="Khai", location=(0, 0, -50), scene=scene),
        "chu_nam": build_humanoid_cast("chu_nam", name="ChuNam", location=(0, 0, -50), scene=scene),
        "cat": build_campus_cat(name="BeMuop", location=(0, 0, -50), scene=scene),
    }

    # Build Reusable Episode Props ONCE!
    shadows = {
        "minh": build_glowing_shadow_disc("Shadow_Minh", (0.12, 0.88, 1.0), radius_x=0.46, radius_y=0.90, emit_strength=5.2, scene=scene),
        "linh": build_glowing_shadow_disc("Shadow_Linh", (0.35, 0.96, 0.72), radius_x=0.42, radius_y=0.84, emit_strength=4.2, scene=scene),
        "khai_normal": build_glowing_shadow_disc("Shadow_KhaiNorm", (0.55, 0.62, 0.88), radius_x=0.46, radius_y=0.90, emit_strength=3.6, scene=scene),
        "khai_red": build_glowing_shadow_disc("Shadow_KhaiRed", (1.0, 0.14, 0.22), radius_x=0.52, radius_y=1.15, emit_strength=7.5, scene=scene),
        "cat_gold": build_glowing_shadow_disc("Shadow_CatGold", (1.0, 0.78, 0.14), radius_x=0.35, radius_y=0.58, emit_strength=7.5, scene=scene),
    }
    plaque = build_textured_card("Prop_GatePlaque", PROPS_TEX_DIR / "gate_rule_plaque.png", width=1.20, height=0.90, thickness=0.04, emit_strength=0.52, scene=scene)
    expel_slip = build_textured_card("Prop_ExpelledSlip", PROPS_TEX_DIR / "expelled_slip.png", width=0.56, height=0.74, thickness=0.010, emit_strength=0.55, scene=scene)
    aplus_cert = build_textured_card("Prop_APlusCert", PROPS_TEX_DIR / "aplus_cert.png", width=0.66, height=0.56, thickness=0.010, emit_strength=0.52, scene=scene)
    kebab = build_kebab_skewer("Prop_Kebab", scene=scene)
    breaker = build_gym_breaker_box("Prop_GymBreaker", location=(136.8, 125.6, 1.65), scene=scene)
    swap_orb = build_swap_flash_orb("Prop_SwapOrb", scene=scene)

    # Dedicated Gym Overhead Spotlight + Noise-Free Smooth Additive Beam Cone!
    gym_spot_data = bpy.data.lights.new("Gym_HeroSpotlight", type="SPOT")
    gym_spot_data.energy = 18000.0
    gym_spot_data.color = (1.0, 0.95, 0.80)
    gym_spot_data.spot_size = math.radians(40.0)
    gym_spot_data.spot_blend = 0.45
    gym_spot = bpy.data.objects.new("Gym_HeroSpotlight", gym_spot_data)
    gym_spot.location = Vector((138.8, 123.5, 8.2))
    gym_spot.rotation_euler = (0.0, 0.0, 0.0)
    scene.collection.objects.link(gym_spot)

    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=2.40, radius2=0.20, depth=7.8, location=(138.8, 123.5, 4.35))
    spot_cone = bpy.context.active_object
    spot_cone.name = "Gym_SpotCone"
    for p in spot_cone.data.polygons:
        p.use_smooth = True
    spot_cone.data.materials.append(make_additive_beam_mat("Gym_SpotConeMat", (1.0, 0.94, 0.74), strength=0.14, fresnel_power=2.2))
    spot_cone.visible_shadow = False

    # Pre-cache exact floor Z via raycast!
    stage_z = {}
    for sid, (sx, sy, fb) in (
        ("S01_GATE", (76.5, 6.2, 0.0)),
        ("S03_LOBBY_B", (74.2, 79.2, 0.45)),
        ("S07_BAOBAB", (49.5, 118.5, 0.0)),
        ("S04_CANTEEN", (130.5, 46.5, 0.16)),
        ("S02_LOBBY_A", (76.5, 31.5, 4.15)),
        ("S10_GYM", (138.5, 123.5, 0.47)),
    ):
        stage_z[sid] = ground_z_at(scene, sx, sy, max_z=fb + 4.0, fallback_z=fb)
    print(f"Booted campus + cast + props in {time.time() - t_boot:.2f}s | Stage Z: {stage_z}")

    active_state: dict = {"key": None}
    stage_lights: list[bpy.types.Object] = []

    def ensure_stage(stage_id: str, mood: str, focus_pt: tuple[float, float, float], bloom: bool = False, dark_gym_mode: str = "lit") -> None:
        nonlocal stage_lights
        key = (stage_id, mood, bloom, dark_gym_mode)
        if active_state["key"] == key:
            return
        active_state["key"] = key
        cull_distant_zones(stage_id)
        configure_hybrid_speed(scene, bloom_on=bloom)
        for lo in stage_lights:
            if lo.name in bpy.data.objects:
                bpy.data.objects.remove(lo, do_unlink=True)
        stage_lights = []

        apply_lighting_mood(scene, mood)
        if stage_id == "S10_GYM" and dark_gym_mode == "gym_warm_pre":
            # Warm indoor gym ceiling lighting BEFORE breaker slam — ZERO pink floor glare!
            scene.view_settings.exposure = 0.25
            for name, loc, en, col_rgb in (
                ("Gym_PreKey", (136.0, 121.0, 5.2), 900.0, (1.0, 0.94, 0.82)),
                ("Gym_PreFill", (141.0, 125.0, 5.0), 520.0, (0.82, 0.90, 1.0)),
            ):
                ld = bpy.data.lights.new(name, type="POINT")
                ld.energy = en
                ld.color = col_rgb
                ld.shadow_soft_size = 1.6
                lo = bpy.data.objects.new(name, ld)
                lo.location = Vector(loc)
                scene.collection.objects.link(lo)
                stage_lights.append(lo)

        elif stage_id == "S10_GYM" and dark_gym_mode == "pitch_dark":
            # Moody dark anime thriller suspense — characters + crimson shadow clearly outlined on mobile!
            scene.view_settings.exposure = -0.55
            for name, loc, en, col_rgb in (
                ("Gym_DarkRimBack", (139.5, 127.8, 3.6), 950.0, (0.34, 0.68, 1.0)),
                ("Gym_DarkFrontSoft", (136.2, 120.0, 2.6), 240.0, (0.38, 0.56, 0.92)),
            ):
                ld = bpy.data.lights.new(name, type="POINT")
                ld.energy = en
                ld.color = col_rgb
                ld.shadow_soft_size = 1.2
                lo = bpy.data.objects.new(name, ld)
                lo.location = Vector(loc)
                scene.collection.objects.link(lo)
                stage_lights.append(lo)

        elif stage_id == "S10_GYM" and dark_gym_mode == "spotlight":
            # Dark court + single blazing overhead spotlight + clean front readability fill!
            scene.view_settings.exposure = -0.25
            for name, loc, en, col_rgb in (
                ("Gym_SpotFill", (135.2, 119.8, 3.0), 380.0, (0.68, 0.78, 1.0)),
                ("Gym_SpotRim", (140.5, 127.5, 4.0), 620.0, (0.36, 0.74, 1.0)),
            ):
                ld = bpy.data.lights.new(name, type="POINT")
                ld.energy = en
                ld.color = col_rgb
                ld.shadow_soft_size = 1.4
                lo = bpy.data.objects.new(name, ld)
                lo.location = Vector(loc)
                scene.collection.objects.link(lo)
                stage_lights.append(lo)
        else:
            stage_lights = add_stage_fill_lights(scene, focus_pt, mood)

    def hide_all_actors_and_props() -> None:
        for ch in cast.values():
            set_tree_visibility(ch["rig"], False)
        for sh in shadows.values():
            set_tree_visibility(sh["root"], False)
        for obj in (plaque, expel_slip, aplus_cert, kebab, breaker["root"], swap_orb["root"], spot_cone):
            set_tree_visibility(obj, False)
        gym_spot.hide_render = True
        gym_spot.hide_viewport = True

    def place_char(key: str, loc: tuple[float, float, float], rot_z_deg: float, face: str | None = None, action: str = "idle", t_sec: float = 0.0, talk_amp: float = 0.0) -> None:
        ch = cast[key]
        rig = ch["rig"]
        set_tree_visibility(rig, True)
        rig.location = Vector(loc)
        rig.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
        if face:
            fname = face if face.endswith(".png") else f"{face}.png"
            set_character_face(ch["face"], fname)
        if key == "cat":
            pose_cat(rig, action, t_sec)
        else:
            pose_humanoid(rig, action, t_sec, talk_amp=talk_amp)

    def who_is_speaking(t_sec: float) -> str | None:
        for c in cues:
            if c["start"] <= t_sec <= c["end"]:
                return c["role"]
        return None

    # -----------------------------------------------------------------------
    # Master Frame Director (ALL actors facing 3/4 to camera via face_toward_deg!)
    # -----------------------------------------------------------------------
    def stage_frame(f_idx: int) -> tuple[str, tuple[float, float, float], tuple[float, float, float]]:
        t_sec = f_idx / float(fps)
        speaker = who_is_speaking(t_sec)
        hide_all_actors_and_props()

        # ===================================================================
        # SCENE 1: S00_AERIAL_INTRO — High-Angle Diagonal Twilight Campus Drone Sweep + Gate Rule Plaque!
        # ===================================================================
        if t_sec < m["expel_start"]:
            z0 = stage_z["S01_GATE"]
            u = clamp01(t_sec / max(0.1, m["expel_start"]))

            if u < 0.66:
                # Sweeping high-angle diagonal aerial shot over the twilight HCMUE campus
                # (NOT bright midday daylight, NOT pitch-dark midnight — atmospheric moody twilight!)
                ensure_stage("S00_AERIAL_INTRO", "twilight_moody", (76.5, 40.0, 6.0), bloom=False)
                cu = smoothstep(u / 0.66)
                cam_l = lerp3((32.0, -16.0, 31.0), (46.0, 2.0, 23.5), cu)
                cam_t = lerp3((78.0, 44.0, 6.5), (76.5, 36.0, 5.2), cu)
                # Place Leo & Maya walking far apart on the front plaza below with glowing shadows visible from above!
                mx, my = lerp(74.2, 75.0, cu), lerp(10.5, 8.2, cu)
                lx, ly = lerp(78.8, 78.2, cu), lerp(11.0, 8.8, cu)
                place_char("minh", (mx, my, z0), face_toward_deg((mx, my), (75.5, 2.0)), "minh_happy", "walk", t_sec, 1.0 if speaker == "minh" else 0.0)
                place_char("linh", (lx, ly, z0), face_toward_deg((lx, ly), (77.5, 2.0)), "linh_cheerful", "walk", t_sec + 0.4, 0.0)
                set_shadow_disc(shadows["minh"], mx - 0.15, my - 0.55, z0, True, scale_y=1.35, rot_z_deg=12.0)
                set_shadow_disc(shadows["linh"], lx + 0.18, ly - 0.55, z0, True, scale_y=1.35, rot_z_deg=-10.0)
                set_camera_look(cam, cam_l, cam_t, lens_mm=26.0)
                return "S00_AERIAL_TWILIGHT", cam_l, cam_t
            else:
                # Fair-play Rewatch Clue! Clean centered 9:16 push-in onto "TWO LIVING SHADOWS" in matching twilight mood!
                ensure_stage("S01_GATE", "twilight_moody", (78.35, 5.10, z0 + 1.48), bloom=False)
                cu = smoothstep((u - 0.66) / 0.34)
                cam_l = lerp3((78.35, 2.05, z0 + 1.48), (78.35, 2.45, z0 + 1.48), cu)
                cam_t = (78.35, 5.10, z0 + 1.48)
                set_tree_visibility(plaque, True)
                orient_card_to_camera(plaque, cam_t, cam_l)
                set_camera_look(cam, cam_l, cam_t, lens_mm=34.0)
                return "S01_GATE_PLAQUE", cam_l, cam_t

        # ===================================================================
        # SCENE 2: S03_LOBBY_B — Expulsion Crisis @ 0:04.8 + Drop 1 Lunge + Chase!
        # ===================================================================
        elif t_sec < m["baobab_start"]:
            z0 = stage_z["S03_LOBBY_B"]
            ensure_stage("S03_LOBBY_B", "daylight_ghibli", (74.3, 79.4, z0), bloom=False)

            if t_sec < m["target_start"]:
                # Shot 2A: Thầy Hưng & Khải BOTH 3/4 facing camera, holding bold "EXPELLED 12:00 PM" slip!
                u = clamp01((t_sec - m["expel_start"]) / max(0.1, m["target_start"] - m["expel_start"]))
                cam_l = lerp3((74.3, 74.2, z0 + 1.52), (74.3, 74.9, z0 + 1.44), u)
                cam_t = (74.3, 79.3, z0 + 1.05)
                hx, hy = 73.35, 79.45
                kx, ky = 75.25, 79.35
                place_char("hung", (hx, hy, z0), face_3q_deg((hx, hy), (kx, ky), (cam_l[0], cam_l[1]), 0.45), "hung_strict", "hand_award", t_sec, 1.0 if speaker == "hung" else 0.0)
                place_char("khai", (kx, ky, z0), face_3q_deg((kx, ky), (hx, hy), (cam_l[0], cam_l[1]), 0.48), "khai_shock" if u > 0.50 else "khai_deadpan", "shock" if u > 0.50 else "idle", t_sec)
                # Hold crisp EXPELLED 12:00 PM slip right in front between them, facing straight at camera!
                set_tree_visibility(expel_slip, True)
                orient_card_to_camera(expel_slip, (74.25, 78.65, z0 + 1.12), cam_l)
                if u > 0.42:
                    pulse = 1.0 + 0.14 * math.sin(t_sec * 18.0)
                    set_shadow_disc(shadows["khai_red"], kx, ky - 0.55, z0, True, scale_y=1.15 * pulse, rot_z_deg=14.0)
                else:
                    set_shadow_disc(shadows["khai_normal"], kx, ky - 0.55, z0, True, scale_y=0.95, rot_z_deg=14.0)
                set_camera_look(cam, cam_l, cam_t, lens_mm=28.0)
                return "S03_EXPEL", cam_l, cam_t

            elif t_sec < m["drop1_start"]:
                # Shot 2B: Khải smirking on right, Minh & Linh clearly visible on left — ALL 3/4 facing camera!
                u = clamp01((t_sec - m["target_start"]) / max(0.1, m["drop1_start"] - m["target_start"]))
                cam_l = lerp3((74.6, 74.2, z0 + 1.52), (74.5, 75.0, z0 + 1.44), u)
                cam_t = (74.3, 79.4, z0 + 1.05)
                kx, ky = 75.4, 78.4
                mx, my = 73.5, 79.9
                lx, ly = 72.5, 80.2
                place_char("khai", (kx, ky, z0), face_3q_deg((kx, ky), (mx, my), (cam_l[0], cam_l[1]), 0.52), "khai_smirk", "idle", t_sec)
                place_char("minh", (mx, my, z0), face_3q_deg((mx, my), (kx, ky), (cam_l[0], cam_l[1]), 0.55), "minh_happy", "idle", t_sec, 1.0 if speaker == "minh" else 0.0)
                place_char("linh", (lx, ly, z0), face_3q_deg((lx, ly), (kx, ky), (cam_l[0], cam_l[1]), 0.55), "linh_cheerful", "idle", t_sec)
                set_shadow_disc(shadows["khai_red"], kx - 0.30, ky - 0.45, z0, True, scale_y=1.22, rot_z_deg=-26.0)
                set_shadow_disc(shadows["minh"], mx, my - 0.50, z0, True, scale_y=0.95)
                set_camera_look(cam, cam_l, cam_t, lens_mm=27.0)
                return "S03_TARGET", cam_l, cam_t

            elif t_sec < m["drop1_end"]:
                # Shot 2C (DROP 1 — 2.4s ZERO VO!): WIDE dramatic lunge! BOTH Khải & shocked Minh 100% in frame!
                u = smoothstep((t_sec - m["drop1_start"]) / max(0.1, m["drop1_end"] - m["drop1_start"]))
                cam_l = lerp3((74.4, 74.2, z0 + 1.38), (74.4, 74.9, z0 + 1.24), u)
                cam_t = (74.3, 79.2, z0 + 0.85)
                kx, ky = lerp(75.8, 74.95, u), lerp(78.9, 79.1, u)
                mx, my = lerp(73.4, 73.15, u), 79.5
                place_char("khai", (kx, ky, z0), face_3q_deg((kx, ky), (mx, my), (cam_l[0], cam_l[1]), 0.40), "khai_smirk", "smirk_lunge", t_sec)
                place_char("minh", (mx, my, z0), face_3q_deg((mx, my), (kx, ky), (cam_l[0], cam_l[1]), 0.55), "minh_shock", "shock", t_sec)
                # Crimson shadow stretches aggressively toward Minh's Cyan shadow right across the center floor!
                set_shadow_disc(shadows["khai_red"], kx - 0.55, ky - 0.42, z0, True, scale_y=lerp(1.0, 1.48, u), rot_z_deg=-68.0)
                set_shadow_disc(shadows["minh"], mx, my - 0.45, z0, True, scale_y=0.92, rot_z_deg=15.0)
                set_camera_look(cam, cam_l, cam_t, lens_mm=25.0, roll_deg=lerp(0.0, -5.5, u))
                return "S03_DROP1_LUNGE", cam_l, cam_t

            elif t_sec < m["chase_start"]:
                # Shot 2D: Linh shouts "Minh! Watch your shadow! Run!" facing 3/4 camera!
                u = clamp01((t_sec - m["warn_start"]) / max(0.1, m["chase_start"] - m["warn_start"]))
                cam_l = (73.4, 75.2, z0 + 1.44)
                cam_t = (73.1, 79.4, z0 + 1.08)
                place_char("linh", (72.6, 79.4, z0), face_toward_deg((72.6, 79.4), (73.4, 75.2)), "linh_shock", "point_warn", t_sec, 1.0)
                mx, my = lerp(73.7, 73.1, u), lerp(79.6, 78.6, u)
                place_char("minh", (mx, my, z0), face_toward_deg((mx, my), (72.0, 75.5)), "minh_shock", "sprint", t_sec)
                set_shadow_disc(shadows["minh"], mx, my - 0.45, z0, True)
                set_camera_look(cam, cam_l, cam_t, lens_mm=30.0)
                return "S03_LINH_WARN", cam_l, cam_t

            else:
                # Shot 2E: Dynamic Sảnh B chase — running diagonally TOWARD front-left camera so faces are visible!
                u = clamp01((t_sec - m["chase_start"]) / max(0.1, m["baobab_start"] - m["chase_start"]))
                mx, my = lerp(74.8, 72.0, u), lerp(80.2, 77.6, u)
                kx, ky = lerp(76.4, 73.6, u), lerp(81.0, 78.5, u)
                cam_l = (mx - 1.2, my - 4.4, z0 + 1.42)
                cam_t = ((mx + kx) * 0.5, (my + ky) * 0.5, z0 + 1.02)
                place_char("minh", (mx, my, z0), face_toward_deg((mx, my), (70.0, 75.0)), "minh_shock", "sprint", t_sec)
                place_char("khai", (kx, ky, z0), face_toward_deg((kx, ky), (mx, my)), "khai_smirk", "sprint", t_sec + 0.2, 1.0 if speaker == "khai" else 0.0)
                set_shadow_disc(shadows["minh"], mx - 0.2, my - 0.4, z0, True, scale_y=1.0, rot_z_deg=35.0)
                set_shadow_disc(shadows["khai_red"], kx - 0.35, ky - 0.45, z0, True, scale_y=1.35, rot_z_deg=35.0)
                set_camera_look(cam, cam_l, cam_t, lens_mm=26.0)
                return "S03_CHASE", cam_l, cam_t

        # ===================================================================
        # SCENE 3: S07_BAOBAB — Diving into Full Baobab Shade + Gate Clue Flash!
        # ===================================================================
        elif t_sec < m["kebab_start"]:
            z0 = stage_z["S07_BAOBAB"]
            if m["clue_start"] + 1.95 <= t_sec <= m["clue_start"] + 2.75:
                zg = stage_z["S01_GATE"]
                ensure_stage("S01_GATE", "daylight_ghibli", (78.35, 5.10, zg), bloom=True)
                cam_l = (78.35, 2.35, zg + 1.48)
                cam_t = (78.35, 5.10, zg + 1.48)
                set_tree_visibility(plaque, True)
                orient_card_to_camera(plaque, cam_t, cam_l)
                set_camera_look(cam, cam_l, cam_t, lens_mm=36.0)
                return "S01_FLASHBACK_PLAQUE", cam_l, cam_t

            ensure_stage("S07_BAOBAB", "daylight_ghibli", (49.2, 118.2, z0), bloom=False)
            if t_sec < m["clue_start"]:
                u = clamp01((t_sec - m["baobab_start"]) / max(0.1, m["clue_start"] - m["baobab_start"]))
                cam_l = lerp3((47.8, 110.8, z0 + 1.72), (48.2, 111.8, z0 + 1.56), u)
                cam_t = (49.0, 118.2, z0 + 1.15)
                mx = lerp(48.6, 50.0, smoothstep(u * 1.35))
                my = lerp(117.4, 119.4, smoothstep(u * 1.35))
                kx = lerp(47.3, 48.2, smoothstep(u))
                ky = lerp(115.6, 116.8, smoothstep(u))
                in_shade = t_sec >= m["shade_chime"]
                place_char("minh", (mx, my, z0), face_3q_deg((mx, my), (kx, ky), (cam_l[0], cam_l[1]), 0.55), "minh_happy" if in_shade else "minh_shock", "slide_dodge" if u < 0.45 else "idle", t_sec, 1.0 if speaker == "minh" else 0.0)
                place_char("khai", (kx, ky, z0), face_3q_deg((kx, ky), (mx, my), (cam_l[0], cam_l[1]), 0.45), "khai_deadpan", "sprint" if u < 0.55 else "idle", t_sec)
                if not in_shade:
                    set_shadow_disc(shadows["minh"], mx, my - 0.45, z0, True, scale_y=lerp(1.0, 0.15, u * 1.8))
                set_shadow_disc(shadows["khai_red"], kx + 0.15, ky - 0.50, z0, True, scale_y=1.22, rot_z_deg=-15.0)
                set_camera_look(cam, cam_l, cam_t, lens_mm=25.0)
                return "S07_BAOBAB_SHADE", cam_l, cam_t
            else:
                u = clamp01((t_sec - m["clue_start"]) / max(0.1, m["kebab_start"] - m["clue_start"]))
                cam_l = lerp3((49.6, 116.5, z0 + 1.48), (49.8, 117.1, z0 + 1.42), u)
                cam_t = (50.0, 119.4, z0 + 1.26)
                place_char("minh", (50.0, 119.4, z0), face_toward_deg((50.0, 119.4), (cam_l[0], cam_l[1])), "minh_happy", "idle", t_sec, 1.0 if speaker == "minh" else 0.0)
                set_camera_look(cam, cam_l, cam_t, lens_mm=40.0)
                return "S07_LIGHTBULB", cam_l, cam_t

        # ===================================================================
        # SCENE 4: S04_CANTEEN — Chú Năm's Spicy Kebab + Bé Mướp (UNOBSTRUCTED PATIO!)
        # ===================================================================
        elif t_sec < m["corner_start"]:
            # Open sunny patio right in front of Canteen C red umbrellas & Kebab cart (ZERO pillars in front!)
            z0 = ground_z_at(scene, 130.8, 39.2, max_z=3.0, fallback_z=0.0)
            ensure_stage("S04_CANTEEN", "daylight_ghibli", (130.8, 39.2, z0), bloom=False)
            if t_sec < m["weapon_start"]:
                u = clamp01((t_sec - m["kebab_start"]) / max(0.1, m["weapon_start"] - m["kebab_start"]))
                cam_l = lerp3((130.6, 34.4, z0 + 1.38), (130.6, 35.2, z0 + 1.18), u)
                cam_t = (130.6, 39.2, z0 + 0.88)
                ux, uy = 131.55, 39.5
                mx, my = 129.75, 39.4
                cx = lerp(129.2, 130.45, smoothstep(u))
                cy = lerp(38.1, 38.45, smoothstep(u))
                place_char("chu_nam", (ux, uy, z0), face_3q_deg((ux, uy), (mx, my), (cam_l[0], cam_l[1]), 0.52), "chu_nam_warm", "hand_award", t_sec, 1.0 if speaker == "chu_nam" else 0.0)
                place_char("minh", (mx, my, z0), face_3q_deg((mx, my), (ux, uy), (cam_l[0], cam_l[1]), 0.52), "minh_happy", "hold_prop_right", t_sec)
                place_char("cat", (cx, cy, z0), face_3q_deg((cx, cy), (130.65, 39.2), (cam_l[0], cam_l[1]), 0.50), "cat_curious", "trot" if u < 0.78 else "idle", t_sec)
                set_shadow_disc(shadows["cat_gold"], cx, cy - 0.15, z0, True, scale_y=1.08, rot_z_deg=10.0)
                set_shadow_disc(shadows["minh"], mx, my - 0.45, z0, True, scale_y=0.92)
                # Hold Kebab right at hand level between Chú Năm & Minh!
                set_tree_visibility(kebab, True)
                kebab.location = Vector((lerp(131.05, 130.25, u), 39.05, z0 + 0.96))
                kebab.rotation_euler = (math.radians(16.0), math.radians(-22.0), 0.0)
                set_camera_look(cam, cam_l, cam_t, lens_mm=28.0)
                return "S04_KEBAB_CAT", cam_l, cam_t
            else:
                u = clamp01((t_sec - m["weapon_start"]) / max(0.1, m["corner_start"] - m["weapon_start"]))
                cam_l = (130.2, 33.8, z0 + 1.25)
                mx, my = lerp(129.8, 129.4, u), lerp(39.3, 38.2, u)
                cx, cy = lerp(130.5, 130.2, u), lerp(38.4, 37.6, u)
                kx, ky = lerp(132.4, 131.4, u), lerp(42.2, 40.6, u)
                cam_t = (130.3, 38.6, z0 + 0.92)
                place_char("minh", (mx, my, z0), face_toward_deg((mx, my), (cam_l[0], cam_l[1])), "minh_happy", "walk", t_sec, 1.0 if speaker == "minh" else 0.0)
                place_char("cat", (cx, cy, z0 + 0.15 * abs(math.sin(t_sec * 8.0))), face_toward_deg((cx, cy), (mx, my - 0.5)), "cat_smug", "trot", t_sec)
                place_char("khai", (kx, ky, z0), face_toward_deg((kx, ky), (mx, my)), "khai_smirk", "sprint", t_sec)
                set_shadow_disc(shadows["cat_gold"], cx, cy - 0.12, z0, True)
                set_shadow_disc(shadows["khai_red"], kx, ky - 0.50, z0, True, scale_y=1.30)
                set_tree_visibility(kebab, True)
                kebab.location = Vector((mx + 0.28, my - 0.30, z0 + 1.00 + 0.07 * math.sin(t_sec * 9.0)))
                kebab.rotation_euler = (math.radians(20.0), math.radians(-18.0), 0.0)
                set_camera_look(cam, cam_l, cam_t, lens_mm=26.0)
                return "S04_SECRET_WEAPON", cam_l, cam_t

        # ===================================================================
        # SCENE 5: S02_LOBBY_A — Golden-Dusk Corner Trap (ALREADY 10/10 PASS!)
        # ===================================================================
        elif t_sec < m["breaker_start"]:
            z0 = stage_z["S02_LOBBY_A"]
            ensure_stage("S02_LOBBY_A", "golden_dusk", (76.5, 31.5, z0), bloom=False)
            u = clamp01((t_sec - m["corner_start"]) / max(0.1, m["breaker_start"] - m["corner_start"]))
            cam_l = lerp3((72.2, 27.4, z0 + 1.65), (73.4, 28.6, z0 + 1.48), u)
            cam_t = (76.2, 31.4, z0 + 1.05)
            kx, ky = lerp(74.0, 75.5, u), lerp(30.4, 31.1, u)
            mx, my = lerp(76.8, 77.7, u), lerp(31.8, 32.3, u)
            place_char("khai", (kx, ky, z0), face_3q_deg((kx, ky), (mx, my), (cam_l[0], cam_l[1]), 0.42), "khai_smirk", "walk", t_sec, 1.0 if speaker == "khai" else 0.0)
            place_char("minh", (mx, my, z0), face_3q_deg((mx, my), (kx, ky), (cam_l[0], cam_l[1]), 0.45), "minh_happy", "hold_prop_right", t_sec)
            place_char("cat", (mx + 0.55, my - 0.35, z0), face_toward_deg((mx + 0.55, my - 0.35), (cam_l[0], cam_l[1])), "cat_curious", "trot", t_sec)
            set_shadow_disc(shadows["khai_red"], kx + 0.45, ky + 0.25, z0, True, scale_y=1.42, rot_z_deg=-62.0)
            set_shadow_disc(shadows["minh"], mx + 0.30, my + 0.15, z0, True, scale_y=0.95, rot_z_deg=-62.0)
            set_shadow_disc(shadows["cat_gold"], mx + 0.65, my - 0.25, z0, True, scale_y=0.85)
            set_tree_visibility(kebab, True)
            kebab.location = Vector((mx - 0.28, my - 0.20, z0 + 1.00))
            kebab.rotation_euler = (math.radians(18.0), math.radians(24.0), 0.0)
            set_camera_look(cam, cam_l, cam_t, lens_mm=26.0)
            return "S02_DUSK_CORNER", cam_l, cam_t

        # ===================================================================
        # SCENE 6: S10_GYM — CLIMAX! Breaker -> Dark Suspense -> Spotlight Cat Swap!
        # ===================================================================
        elif t_sec < m["aplus_start"]:
            z0 = stage_z["S10_GYM"]
            set_tree_visibility(breaker["root"], True)
            breaker["root"].location = Vector((136.8, 125.6, z0 + 1.25))
            breaker["root"].rotation_euler = (0.0, 0.0, math.radians(-20.0))

            if t_sec < m["drop2_start"]:
                # Shot 6A: Warm indoor Gym (ZERO pink glare!), Minh + Red Breaker Box + Bé Mướp + Khải ALL in frame!
                ensure_stage("S10_GYM", "midnight_neon", (138.2, 124.2, z0), bloom=True, dark_gym_mode="gym_warm_pre")
                u = clamp01((t_sec - m["breaker_start"]) / max(0.1, m["drop2_start"] - m["breaker_start"]))
                cam_l = lerp3((137.4, 119.5, z0 + 1.55), (137.2, 120.5, z0 + 1.48), u)
                cam_t = (138.1, 124.8, z0 + 1.12)
                lever_ang = lerp(-28.0, 56.0, smoothstep((u - 0.65) / 0.30))
                breaker["lever"].rotation_euler = (math.radians(lever_ang), 0.0, 0.0)
                place_char("minh", (137.35, 125.2, z0), face_3q_deg((137.35, 125.2), (136.8, 125.6), (cam_l[0], cam_l[1]), 0.65), "minh_happy", "pull_lever" if u > 0.55 else "sprint", t_sec, 1.0 if speaker == "minh" else 0.0)
                kx, ky = lerp(140.4, 139.2, u), lerp(124.0, 124.2, u)
                place_char("khai", (kx, ky, z0), face_3q_deg((kx, ky), (137.35, 125.2), (cam_l[0], cam_l[1]), 0.55), "khai_smirk", "walk", t_sec)
                place_char("cat", (138.1, 124.0, z0), face_toward_deg((138.1, 124.0), (cam_l[0], cam_l[1])), "cat_curious", "idle", t_sec)
                set_shadow_disc(shadows["khai_red"], kx - 0.25, ky - 0.45, z0, True, scale_y=1.22, rot_z_deg=25.0)
                set_shadow_disc(shadows["cat_gold"], 138.1, 123.9, z0, True, scale_y=0.95)
                set_camera_look(cam, cam_l, cam_t, lens_mm=24.0)
                return "S10_BREAKER_SLAM", cam_l, cam_t

            elif t_sec < m["drop2_end"]:
                # Shot 6B (DROP 2 — 3.5s DARK GYM SUSPENSE): Cool blue rimlight + visible pulsing Crimson shadow!
                ensure_stage("S10_GYM", "midnight_neon", (138.5, 123.5, z0), bloom=True, dark_gym_mode="pitch_dark")
                u = clamp01((t_sec - m["drop2_start"]) / max(0.1, m["drop2_end"] - m["drop2_start"]))
                breaker["lever"].rotation_euler = (math.radians(56.0), 0.0, 0.0)
                cam_l = lerp3((137.6, 119.8, z0 + 1.48), (138.0, 120.5, z0 + 1.40), u)
                kx, ky = lerp(139.2, 138.7, u), lerp(123.8, 123.5, u)
                cam_t = (kx - 0.2, ky, z0 + 1.05)
                place_char("khai", (kx, ky, z0), face_3q_deg((kx, ky), (137.2, 124.8), (cam_l[0], cam_l[1]), 0.62), "khai_deadpan", "walk", t_sec * 0.55)
                place_char("minh", (137.1, 125.0, z0), face_toward_deg((137.1, 125.0), (kx, ky)), "minh_happy", "idle", t_sec)
                # Faint pulsing Crimson danger shadow on dark hardwood so suspense is unmistakable on mobile!
                pulse = 0.85 + 0.12 * math.sin(t_sec * 6.0)
                set_shadow_disc(shadows["khai_red"], kx, ky - 0.45, z0, True, scale_y=1.05 * pulse, rot_z_deg=10.0)
                set_camera_look(cam, cam_l, cam_t, lens_mm=30.0)
                return "S10_DROP2_DARKNESS", cam_l, cam_t

            elif t_sec < m["drop3_start"]:
                # Shot 6C: SINGLE OVERHEAD SPOTLIGHT snaps ON! Khải facing 3/4 camera in shock!
                ensure_stage("S10_GYM", "midnight_neon", (138.8, 123.5, z0), bloom=True, dark_gym_mode="spotlight")
                u = clamp01((t_sec - m["loophole_start"]) / max(0.1, m["drop3_start"] - m["loophole_start"]))
                gym_spot.hide_render = False
                gym_spot.hide_viewport = False
                set_tree_visibility(spot_cone, True)
                cam_l = lerp3((137.4, 119.2, z0 + 1.65), (137.6, 119.9, z0 + 1.42), u)
                cam_t = (138.2, 123.8, z0 + 1.05)
                place_char("khai", (139.0, 123.6, z0), face_3q_deg((139.0, 123.6), (136.9, 124.8), (cam_l[0], cam_l[1]), 0.60), "khai_shock", "shock", t_sec)
                place_char("minh", (136.9, 124.8, z0), face_3q_deg((136.9, 124.8), (139.0, 123.6), (cam_l[0], cam_l[1]), 0.55), "minh_happy", "hold_prop_right", t_sec, 1.0 if speaker == "minh" else 0.0)
                place_char("cat", (137.5, 124.1, z0), face_3q_deg((137.5, 124.1), (139.0, 123.6), (cam_l[0], cam_l[1]), 0.45), "cat_smug", "idle", t_sec)
                set_shadow_disc(shadows["khai_red"], 138.75, 123.15, z0, True, scale_y=1.52, rot_z_deg=28.0)
                set_tree_visibility(kebab, True)
                kebab.location = Vector((137.25, 124.45, z0 + 1.15))
                kebab.rotation_euler = (math.radians(24.0), math.radians(-20.0), 0.0)
                set_camera_look(cam, cam_l, cam_t, lens_mm=25.0)
                return "S10_SPOTLIGHT_ON", cam_l, cam_t

            elif t_sec < m["drop3_end"]:
                # Shot 6D (DROP 3 — 5.5s SLOW-MO CAT LEAP & CRISP FRESNEL SWAP FLASH! ZERO VO, ZERO CAPTIONS!)
                ensure_stage("S10_GYM", "midnight_neon", (138.8, 123.5, z0), bloom=True, dark_gym_mode="spotlight")
                gym_spot.hide_render = False
                gym_spot.hide_viewport = False
                set_tree_visibility(spot_cone, True)
                dt = t_sec - m["drop3_start"]
                swap_dt = m["swap_flash"] - m["drop3_start"]

                if dt < swap_dt:
                    lu = smoothstep(dt / max(0.1, swap_dt))
                    cam_l = lerp3((137.6, 119.3, z0 + 1.40), (138.1, 119.8, z0 + 1.15), lu)
                    cx = lerp(137.4, 138.8, lu)
                    cy = lerp(124.0, 123.25, lu)
                    cz = z0 + 0.92 * math.sin(math.pi * lu)
                    cam_t = (cx + 0.2, cy, z0 + 0.65)
                    place_char("minh", (136.8, 124.8, z0), face_3q_deg((136.8, 124.8), (139.0, 123.6), (cam_l[0], cam_l[1]), 0.55), "minh_happy", "point_warn", t_sec)
                    # Khải faces 3/4 TOWARD CAMERA so we see her panicked `khai_shock` face!
                    place_char("khai", (139.1, 123.6, z0), face_3q_deg((139.1, 123.6), (cx, cy), (cam_l[0], cam_l[1]), 0.62), "khai_shock", "shock", t_sec)
                    set_shadow_disc(shadows["khai_red"], 138.8, 123.15, z0, True, scale_y=1.52, rot_z_deg=24.0)

                    kx_p = lerp(137.2, 139.5, lu)
                    ky_p = lerp(124.4, 122.9, lu)
                    kz_p = z0 + 1.12 + 1.05 * math.sin(math.pi * lu)
                    set_tree_visibility(kebab, True)
                    kebab.location = Vector((kx_p, ky_p, kz_p))
                    kebab.rotation_euler = (math.radians(dt * 260.0), math.radians(35.0), 0.0)

                    place_char("cat", (cx, cy, cz), face_toward_deg((cx, cy), (kx_p, ky_p)), "cat_smug", "leap", t_sec)
                    set_shadow_disc(shadows["cat_gold"], cx, cy - 0.10, z0 + 0.008, True, scale_y=1.22, rot_z_deg=-25.0)
                    set_camera_look(cam, cam_l, cam_t, lens_mm=26.0)
                    return "S10_DROP3_CAT_LEAP", cam_l, cam_t
                else:
                    # CRISP FRESNEL RIM-ONLY GOLDEN-CRIMSON SWAP SHOCKWAVE (actors stay 100% sharp inside!)
                    eu = clamp01((dt - swap_dt) / max(0.1, (m["drop3_end"] - m["swap_flash"])))
                    cam_l = lerp3((138.1, 119.8, z0 + 1.18), (137.4, 119.2, z0 + 1.50), eu)
                    cam_t = (138.8, 123.4, z0 + 0.85)
                    place_char("minh", (136.8, 124.8, z0), face_3q_deg((136.8, 124.8), (138.8, 123.4), (cam_l[0], cam_l[1]), 0.55), "minh_happy", "point_warn", t_sec)
                    place_char("khai", (139.1, 123.6, z0), face_3q_deg((139.1, 123.6), (138.4, 123.2), (cam_l[0], cam_l[1]), 0.65), "khai_shock", "shock", t_sec)
                    place_char("cat", (138.35, 123.15, z0), face_toward_deg((138.35, 123.15), (cam_l[0], cam_l[1])), "cat_panic", "panic_paws", t_sec)
                    set_shadow_disc(shadows["khai_red"], 138.9, 123.2, z0, True, scale_y=1.45, rot_z_deg=24.0)
                    set_shadow_disc(shadows["cat_gold"], 138.4, 123.1, z0 + 0.008, True, scale_y=1.25)

                    set_tree_visibility(swap_orb["root"], True)
                    swap_orb["root"].location = Vector((138.75, 123.35, z0))
                    s_orb = 0.45 + 1.95 * math.sin(math.pi * min(1.0, eu * 1.10))
                    swap_orb["orb"].scale = (s_orb, s_orb, s_orb * 0.88)
                    swap_orb["ring"].scale = (0.55 + 2.8 * eu, 0.55 + 2.8 * eu, 1.0)
                    set_camera_look(cam, cam_l, cam_t, lens_mm=25.0, roll_deg=3.5 * math.sin(eu * math.pi))
                    return "S10_DROP3_SWAP_FLASH", cam_l, cam_t

            else:
                # Shot 6E: Gym lights back on! Khải-in-Cat panics at paws; Cat-in-Khải happily chomps Kebab!
                ensure_stage("S10_GYM", "daylight_ghibli", (138.5, 123.5, z0), bloom=False)
                u = clamp01((t_sec - m["paws_start"]) / max(0.1, m["aplus_start"] - m["paws_start"]))
                cam_l = lerp3((138.3, 120.2, z0 + 1.15), (138.3, 121.0, z0 + 0.92), u)
                cam_t = (138.5, 123.6, z0 + 0.72)
                place_char("cat", (137.85, 123.3, z0), face_toward_deg((137.85, 123.3), (cam_l[0], cam_l[1])), "cat_panic", "panic_paws", t_sec)
                place_char("khai", (139.25, 124.0, z0), face_toward_deg((139.25, 124.0), (cam_l[0], cam_l[1])), "khai_smirk", "chomp_kebab", t_sec)
                set_tree_visibility(kebab, True)
                kebab.location = Vector((139.0, 123.55, z0 + 1.10))
                kebab.rotation_euler = (math.radians(30.0), math.radians(-14.0), 0.0)
                set_camera_look(cam, cam_l, cam_t, lens_mm=28.0)
                return "S10_PAWS_REVEAL", cam_l, cam_t

        # ===================================================================
        # SCENE 7A: S03_LOBBY_B — REBUILT ENDING PART 1: 2-Cut Model Student Marcus A+ Award!
        # ===================================================================
        elif t_sec < m["realkhai_start"]:
            z0 = stage_z["S03_LOBBY_B"]
            ensure_stage("S03_LOBBY_B", "daylight_ghibli", (74.3, 79.6, z0), bloom=False)
            dt = t_sec - m["aplus_start"]
            dur_7a = max(0.1, m["realkhai_start"] - m["aplus_start"])
            if dt < dur_7a * 0.66:
                # Cut 4A: Wide celebration — Mr. Cole awards A+, Cat-in-Marcus happily wiggles with Kebab, Leo & Maya cheer!
                u = clamp01(dt / max(0.1, dur_7a * 0.66))
                cam_l = lerp3((74.3, 73.7, z0 + 1.56), (74.3, 74.5, z0 + 1.46), u)
                cam_t = (74.3, 79.6, z0 + 1.12)
                place_char("hung", (73.20, 79.2, z0), face_3q_deg((73.20, 79.2), (75.25, 79.2), (cam_l[0], cam_l[1]), 0.50), "hung_proud", "hand_award", t_sec, 1.0 if speaker == "hung" else 0.0)
                place_char("khai", (75.25, 79.2, z0), face_3q_deg((75.25, 79.2), (73.20, 79.2), (cam_l[0], cam_l[1]), 0.58), "khai_smirk", "chomp_kebab", t_sec)
                place_char("minh", (72.20, 81.2, z0), face_toward_deg((72.20, 81.2), (cam_l[0], cam_l[1])), "minh_happy", "celebrate", t_sec)
                place_char("linh", (76.25, 81.1, z0), face_toward_deg((76.25, 81.1), (cam_l[0], cam_l[1])), "linh_cheerful", "celebrate", t_sec + 0.25)
                set_tree_visibility(aplus_cert, True)
                orient_card_to_camera(aplus_cert, (74.22, 78.65, z0 + 1.16 + 0.04 * math.sin(t_sec * 5.0)), cam_l)
                set_tree_visibility(kebab, True)
                kebab.location = Vector((75.02, 78.82, z0 + 1.14 + 0.04 * math.sin(t_sec * 8.0)))
                kebab.rotation_euler = (math.radians(28.0), math.radians(-16.0), 0.0)
                set_camera_look(cam, cam_l, cam_t, lens_mm=26.0)
                return "S03_APLUS_WIDE", cam_l, cam_t
            else:
                # Cut 4B: Snappy comedic Close-Up punch-in on Model Student Marcus beaming with A+ & Kebab (generous margins!)
                u = clamp01((dt - dur_7a * 0.66) / max(0.1, dur_7a * 0.34))
                cam_l = lerp3((74.85, 75.75, z0 + 1.38), (74.85, 76.25, z0 + 1.34), smoothstep(u))
                cam_t = (74.85, 79.15, z0 + 1.24)
                place_char("hung", (73.15, 79.2, z0), face_3q_deg((73.15, 79.2), (75.15, 79.2), (cam_l[0], cam_l[1]), 0.50), "hung_proud", "hand_award", t_sec, 1.0 if speaker == "hung" else 0.0)
                place_char("khai", (75.15, 79.2, z0), face_toward_deg((75.15, 79.2), (cam_l[0], cam_l[1])), "khai_smirk", "celebrate", t_sec)
                set_tree_visibility(aplus_cert, True)
                orient_card_to_camera(aplus_cert, (74.52, 78.70, z0 + 1.12), cam_l)
                set_tree_visibility(kebab, True)
                kebab.location = Vector((75.44, 78.88, z0 + 1.16))
                kebab.rotation_euler = (math.radians(24.0), math.radians(18.0), 0.0)
                set_camera_look(cam, cam_l, cam_t, lens_mm=28.0)
                return "S03_APLUS_CU", cam_l, cam_t

        # ===================================================================
        # SCENE 7B: S04_CANTEEN — REBUILT ENDING PART 2: 4-Cut Escalating Sitcom Karma!
        # ===================================================================
        else:
            z0 = ground_z_at(scene, 130.8, 39.2, max_z=3.0, fallback_z=0.0)
            ensure_stage("S04_CANTEEN", "daylight_ghibli", (130.8, 39.2, z0), bloom=False)
            ux, uy = 131.35, 39.35
            cx, cy = 130.05, 38.55

            if t_sec < m["drop4_start"]:
                # Cut 4C: Whip-cut reveal to sunny Canteen C — Chef Sam smiling, grumpy Marcus-cat sulking below!
                u = clamp01((t_sec - m["realkhai_start"]) / max(0.1, m["drop4_start"] - m["realkhai_start"]))
                cam_l = lerp3((130.5, 34.4, z0 + 1.34), (130.5, 35.1, z0 + 1.20), smoothstep(u))
                cam_t = (130.7, 39.0, z0 + 0.78)
                place_char("chu_nam", (ux, uy, z0), face_3q_deg((ux, uy), (cx, cy), (cam_l[0], cam_l[1]), 0.50), "chu_nam_warm", "hand_award", t_sec)
                place_char("cat", (cx, cy, z0), face_3q_deg((cx, cy), (ux, uy), (cam_l[0], cam_l[1]), 0.62), "cat_panic", "idle", t_sec)
                set_shadow_disc(shadows["cat_gold"], cx, cy - 0.14, z0, True, scale_y=0.95)
                set_tree_visibility(kebab, True)
                kebab.location = Vector((130.80, 38.90, z0 + 0.96))
                kebab.rotation_euler = (math.radians(40.0), math.radians(-20.0), 0.0)
                set_camera_look(cam, cam_l, cam_t, lens_mm=28.0)
                return "S04_END_REVEAL", cam_l, cam_t

            elif t_sec < m["drop4_start"] + 2.60:
                # Cut 4D: LOW CAT-EYE-LEVEL ANGLE! Marcus-cat desperately pawing at Chef Sam for kebab scraps!
                u = clamp01((t_sec - m["drop4_start"]) / 2.60)
                cam_l = lerp3((129.65, 36.25, z0 + 0.54), (129.85, 36.65, z0 + 0.48), smoothstep(u))
                cam_t = (130.35, 38.75, z0 + 0.52)
                place_char("chu_nam", (ux, uy, z0), face_3q_deg((ux, uy), (cx, cy), (cam_l[0], cam_l[1]), 0.48), "chu_nam_warm", "hand_award", t_sec)
                place_char("cat", (cx, cy, z0), face_3q_deg((cx, cy), (ux, uy), (cam_l[0], cam_l[1]), 0.58), "cat_panic", "beg_kebab", t_sec)
                set_shadow_disc(shadows["cat_gold"], cx, cy - 0.12, z0, True, scale_y=0.95)
                set_tree_visibility(kebab, True)
                kebab.location = Vector((130.65, 38.80, z0 + 0.84 + 0.05 * math.sin(t_sec * 6.0)))
                kebab.rotation_euler = (math.radians(52.0), math.radians(-22.0), 0.0)
                set_camera_look(cam, cam_l, cam_t, lens_mm=30.0)
                return "S04_END_CATEYE_BEG", cam_l, cam_t

            elif t_sec < m["drop4_end"]:
                # Cut 4E: WIDE ENSEMBLE COMEDY PAYOFF! Chef Sam tosses kebab -> Marcus-cat hops to catch it while Leo & Maya laugh!
                u = clamp01((t_sec - (m["drop4_start"] + 2.60)) / max(0.1, m["drop4_end"] - (m["drop4_start"] + 2.60)))
                cam_l = lerp3((130.6, 33.8, z0 + 1.38), (130.6, 34.4, z0 + 1.28), smoothstep(u))
                cam_t = (130.5, 39.2, z0 + 0.92)
                place_char("chu_nam", (ux + 0.25, uy, z0), face_3q_deg((ux + 0.25, uy), (cx, cy), (cam_l[0], cam_l[1]), 0.48), "chu_nam_warm", "hand_award", t_sec)
                # Leo & Maya laughing & pointing in the open sunny patio behind Marcus-cat!
                place_char("minh", (129.15, 40.35, z0), face_3q_deg((129.15, 40.35), (cx, cy), (cam_l[0], cam_l[1]), 0.58), "minh_happy", "point_warn", t_sec)
                place_char("linh", (130.25, 40.55, z0), face_toward_deg((130.25, 40.55), (cam_l[0], cam_l[1])), "linh_cheerful", "celebrate", t_sec)
                # Marcus-cat reluctantly hops up to catch the tossed kebab!
                hop_z = 0.28 * math.sin(math.pi * clamp01((u - 0.15) / 0.70))
                place_char("cat", (cx + 0.15 * u, cy, z0 + hop_z), face_3q_deg((cx, cy), (ux, uy), (cam_l[0], cam_l[1]), 0.56), "cat_panic", "leap" if hop_z > 0.10 else "beg_kebab", t_sec)
                set_shadow_disc(shadows["cat_gold"], cx + 0.15 * u, cy - 0.10, z0, True, scale_y=0.95)
                set_tree_visibility(kebab, True)
                kebab.location = Vector((lerp(131.0, cx + 0.28, u), lerp(39.0, cy + 0.05, u), z0 + 0.65 + 0.42 * math.sin(math.pi * u)))
                kebab.rotation_euler = (math.radians(u * 200.0), math.radians(-20.0), 0.0)
                set_camera_look(cam, cam_l, cam_t, lens_mm=26.0)
                return "S04_END_TRIO_LAUGH", cam_l, cam_t

            else:
                # Cut 4F: SITCOM FREEZE ZOOM-IN on defeated Marcus-cat + smiling Chef Sam cleanly in frame!
                u = clamp01((t_sec - m["ending_start"]) / max(0.1, (total_frames / float(fps)) - m["ending_start"]))
                cam_l = lerp3((129.85, 35.65, z0 + 0.88), (130.10, 36.45, z0 + 0.72), smoothstep(u))
                cam_t = lerp3((130.55, 38.80, z0 + 0.62), (130.48, 38.75, z0 + 0.56), smoothstep(u))
                place_char("chu_nam", (ux - 0.15, uy, z0), face_toward_deg((ux - 0.15, uy), (cam_l[0], cam_l[1])), "chu_nam_warm", "idle", t_sec)
                place_char("minh", (129.05, 40.35, z0), face_toward_deg((129.05, 40.35), (cam_l[0], cam_l[1])), "minh_happy", "celebrate", t_sec)
                place_char("cat", (cx, cy, z0), face_toward_deg((cx, cy), (cam_l[0], cam_l[1])), "cat_panic", "beg_kebab", t_sec)
                set_shadow_disc(shadows["cat_gold"], cx, cy - 0.12, z0, True, scale_y=0.95)
                set_tree_visibility(kebab, True)
                kebab.location = Vector((130.52, 38.58, z0 + 0.20))
                kebab.rotation_euler = (math.radians(82.0), 0.0, math.radians(24.0))
                set_camera_look(cam, cam_l, cam_t, lens_mm=27.0)
                return "S04_END_FREEZE_ZOOM", cam_l, cam_t

    # -----------------------------------------------------------------------
    # Execute Scout Mode (16 hero frames + LOS check!) OR Full Render Mode
    # -----------------------------------------------------------------------
    if args.scout:
        SCOUT_DIR.mkdir(parents=True, exist_ok=True)
        for old in SCOUT_DIR.glob("*.jpg"):
            old.unlink(missing_ok=True)
        scout_times = [
            ("01_gate_hero", 1.5),
            ("02_gate_plaque", m["expel_start"] - 0.6),
            ("03_sanhb_expel_marcus", m["expel_start"] + 2.6),
            ("04_sanhb_drop1_lunge", m["drop1_start"] + 1.8),
            ("05_baobab_shade", m["shade_chime"] + 0.8),
            ("06_canteen_kebab_milo", m["kebab_start"] + 2.4),
            ("07_sanha_dusk_corner", m["corner_start"] + 2.0),
            ("08_gym_breaker", m["breaker_start"] + 3.2),
            ("09_gym_drop2_dark", m["drop2_start"] + 1.8),
            ("10_gym_drop3_cat_leap", m["drop3_start"] + 1.35),
            ("11_gym_drop3_swap_flash", m["swap_flash"] + 0.55),
            ("12_end_aplus_wide", m["aplus_start"] + 1.5),
            ("13_end_aplus_cu", m["realkhai_start"] - 0.6),
            ("14_end_cateye_beg", m["drop4_start"] + 1.3),
            ("15_end_trio_laugh", m["drop4_start"] + 3.9),
            ("16_end_freeze_zoom", m["ending_start"] + 2.2),
        ]
        t0 = time.time()
        for label, ts in scout_times:
            fi = max(0, min(total_frames - 1, int(round(ts * fps))))
            tag, cl, ct = stage_frame(fi)
            los = check_los_clear(scene, Vector(cl), Vector(ct))
            out_p = SCOUT_DIR / f"{label}.jpg"
            scene.render.filepath = str(out_p)
            bpy.ops.render.render(write_still=True)
            print(f"  [SCOUT] {label:24s} (t={ts:5.2f}s / {tag:22s}) | LOS={los}")
        print(f"Rendered {len(scout_times)} Round-2 scout frames in {time.time() - t0:.2f}s -> {SCOUT_DIR}")
        return

    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    sf = max(0, args.start_frame)
    ef = total_frames - 1 if args.end_frame < 0 else min(total_frames - 1, args.end_frame)
    print(f"Rendering frames {sf}..{ef} ({ef - sf + 1} frames) @ 720x1280 JPEG Q95 -> {FRAMES_DIR}")
    t0 = time.time()
    rendered = 0
    for fi in range(sf, ef + 1):
        out_p = FRAMES_DIR / f"frame_{fi:05d}.jpg"
        if not args.overwrite and out_p.exists() and out_p.stat().st_size > 4000:
            continue
        stage_frame(fi)
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        rendered += 1
        if rendered == 1 or rendered % 120 == 0 or fi == ef:
            elapsed = time.time() - t0
            rate = elapsed / max(1, rendered)
            rem_min = rate * (ef - fi) / 60.0
            print(f"  [PROGRESS] frame {fi:4d}/{ef:4d} ({100.0*(fi-sf+1)/(ef-sf+1):5.1f}%) | {rate:.3f}s/f | ETA {rem_min:.1f} min", flush=True)
    print(f"DONE rendering {rendered} frames in {(time.time() - t0)/60.0:.2f} min!")


if __name__ == "__main__":
    main()
