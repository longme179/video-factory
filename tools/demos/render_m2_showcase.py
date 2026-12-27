"""
Milestone 2 Verification Showcase Renderer inside `HCMUE-in-3D` (Sảnh B):
  1. Renders side-by-side Color Grade A/B (`M2_Color_Grade_AB_Comparison.jpg`):
       OLD washed-out Log-like setup vs NEW Filmic High-Contrast + Fast GI AO + 4:1 Key:Fill!
  2. Renders full ~11s (`~265 frames @ 24fps`) Dialogue Directing & 4-Layer Facial Rig Demo:
       - Characters stand face-to-face along 180° line (NEVER staring awkwardly at camera!)
       - Real Neck+Head+Eye Look-At gaze tracking (`aim_character_gaze`)
       - Real 4-Layer Facial Rig (audio lip-sync visemes, natural blinking, eye darts, brow snaps, sweat drop!)
       - True Shot/Reverse-Shot OTS (52mm f/2.4 DOF) + Expressive Close-Ups (70mm f/2.2 DOF)!
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "packages" / "pipeline" / "src"))

import bpy
from mathutils import Vector

from vf_pipeline.campus_studio.characters import aim_character_gaze, build_humanoid_cast
from vf_pipeline.campus_studio.color_grading import (
    apply_filmic_eevee_settings,
    apply_filmic_lighting,
)
from vf_pipeline.campus_studio.directing import (
    apply_shot,
    compute_dialogue_staging,
    shot_closeup,
    shot_ots,
    shot_profile_90,
)
from vf_pipeline.campus_studio.facial_rig import natural_blink_lid, update_4layer_face
from vf_pipeline.campus_studio.stages import (
    add_stage_fill_lights,
    apply_lighting_mood,
    cull_distant_zones,
    ground_z_at,
    load_campus_world,
)

OUT_DIR = REPO_ROOT / "demo_outputs" / "m2_showcase"
FRAMES_DIR = OUT_DIR / "frames"


def _pose_conversational(rig, t: float, speaking: bool, stance: str = "calm") -> None:
    """Subtle organic breathing, weight shift, and open gesturing (Head/Neck driven cleanly by Look-At!)."""
    pb = rig.pose.bones
    for b in pb:
        if b.name not in ("Neck", "Head"):
            b.location = Vector((0, 0, 0))
            b.rotation_euler = (0, 0, 0)
    br = math.sin(t * 2.5)
    g = math.sin(t * 5.2) if speaking else 0.0

    pb["Hips"].location = Vector((0.012 * br, 0, 0.008 * br))
    pb["Chest"].rotation_euler = (math.radians(-1.5 * br), 0, math.radians(3.0 * br))

    if stance == "shock_recoil":
        pb["Hips"].location = Vector((0.0, 0.05, 0.02))
        pb["Chest"].rotation_euler = (math.radians(-10.0), 0, 0)
        pb["UpperArm.L"].rotation_euler = (math.radians(-38), 0, math.radians(40))
        pb["Forearm.L"].rotation_euler = (math.radians(-32), 0, 0)
        pb["UpperArm.R"].rotation_euler = (math.radians(-38), 0, math.radians(-40))
        pb["Forearm.R"].rotation_euler = (math.radians(-32), 0, 0)
    elif stance == "smug":
        pb["UpperArm.L"].rotation_euler = (math.radians(-14), 0, math.radians(16))
        pb["Forearm.L"].rotation_euler = (math.radians(-36), 0, 0)
        pb["UpperArm.R"].rotation_euler = (math.radians(-26 - 12 * g), 0, math.radians(-20))
        pb["Forearm.R"].rotation_euler = (math.radians(-32 + 10 * g), 0, 0)
    else:
        pb["UpperArm.L"].rotation_euler = (math.radians(-8 - 10 * max(0.0, g)), 0, math.radians(12))
        pb["Forearm.L"].rotation_euler = (math.radians(-22 - 14 * max(0.0, g)), 0, 0)
        pb["UpperArm.R"].rotation_euler = (math.radians(-12 - 14 * max(0.0, -g)), 0, math.radians(-12))
        pb["Forearm.R"].rotation_euler = (math.radians(-26 - 12 * max(0.0, -g)), 0, 0)


def main() -> None:
    tl = json.loads((OUT_DIR / "m2_timeline.json").read_text(encoding="utf-8"))
    fps = int(tl["fps"])
    total_frames = int(tl["total_frames"])
    m = tl["markers"]
    vis_leo = tl["visemes"]["leo"]
    vis_marcus = tl["visemes"]["marcus"]

    # 1. Load HCMUE-in-3D World at Sảnh B (`S03_LOBBY_B`)
    scene = load_campus_world("daylight_ghibli", width=720, height=1280, fps=fps, samples=16, fast_mode=True)
    cull_distant_zones("S03_LOBBY_B")
    z0 = ground_z_at(scene, 74.3, 79.4, max_z=4.0, fallback_z=0.45)

    # Create Cinema Camera
    cd = bpy.data.cameras.new("M2Cam")
    cd.clip_start = 0.06
    cd.clip_end = 500.0
    cam = bpy.data.objects.new("M2Cam", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    # Stage Leo & Marcus face-to-face along the 180° line (cam_side=-1 -> South open Lobby B courtyard, elevators/Pepsi behind!)
    staging = compute_dialogue_staging(center_xy=(74.3, 79.4), floor_z=z0, axis_deg=0.0, spacing_m=1.65, cam_side=-1, open_cheat_deg=14.0)
    pos_leo = staging["actor_a"]["loc"]
    pos_marcus = staging["actor_b"]["loc"]

    leo = build_humanoid_cast("leo", name="Leo", location=pos_leo, rotation_z_deg=staging["actor_a"]["rot_z_deg"], scene=scene, use_4layer_face=True)
    marcus = build_humanoid_cast("marcus", name="Marcus", location=pos_marcus, rotation_z_deg=staging["actor_b"]["rot_z_deg"], scene=scene, use_4layer_face=True)

    head_leo = (pos_leo[0], pos_leo[1], pos_leo[2] + leo["head_z_offset"])
    head_marcus = (pos_marcus[0], pos_marcus[1], pos_marcus[2] + marcus["head_z_offset"])

    # Set natural partner-facing gaze & pose for the A/B Color Grade comparison shot!
    _pose_conversational(leo["rig"], 1.0, speaking=True, stance="calm")
    _pose_conversational(marcus["rig"], 1.0, speaking=False, stance="smug")
    lx, ly = aim_character_gaze(leo, head_marcus, head_weight=0.90)
    mx, my = aim_character_gaze(marcus, head_leo, head_weight=0.90)
    update_4layer_face(leo["face"], eye_palette="teal", look_x=lx, look_y=ly, lid="open", brow="worried", mouth="A", fx="blush", fx_strength=0.35)
    update_4layer_face(marcus["face"], eye_palette="cobalt", look_x=mx, look_y=my, lid="half_smug", brow="smug", mouth="smirk", fx="blush", fx_strength=0.0)

    # Frame clean 90° profile two-shot for A/B Color Comparison (South side of Sảnh B!)
    ab_shot = shot_profile_90(pos_leo, pos_marcus, cam_side=-1, lens_mm=44.0, fstop=2.8, u=0.3)
    apply_shot(cam, ab_shot)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 95

    # --- A: Render OLD Washed-Out Log-like Setup (exact old Episode 01 settings!) ---
    if hasattr(scene.render, "use_compositing"):
        scene.render.use_compositing = False
    if hasattr(scene.eevee, "use_fast_gi"):
        scene.eevee.use_fast_gi = False
    apply_lighting_mood(scene, "daylight_ghibli")
    old_lights = add_stage_fill_lights(scene, (74.3, 79.4, z0), "daylight_ghibli")
    scene.render.filepath = str(OUT_DIR / "ab_before_old_log.jpg")
    bpy.ops.render.render(write_still=True)
    for lo in old_lights:
        if lo.name in bpy.data.objects:
            bpy.data.objects.remove(lo, do_unlink=True)

    # --- B: Switch to NEW Filmic High-Contrast V2 Setup (Fast GI AO + 4:1 Key:Fill + AgX High Contrast + FilmicGradeComp!) ---
    apply_filmic_eevee_settings(scene, width=720, height=1280, fps=fps, samples=16, bloom=True)
    apply_filmic_lighting(scene, (74.3, 79.4, z0), mood="filmic_daylight")
    scene.render.filepath = str(OUT_DIR / "ab_after_filmic_raw.jpg")
    bpy.ops.render.render(write_still=True)
    print("Rendered Color Grade A/B comparison frames!", flush=True)

    # =========================================================================
    # 2. Render Full 10.5s Dialogue Directing + 4-Layer Facial Rig Demo (`frames/`)
    # =========================================================================
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    for fi in range(total_frames):
        t_sec = fi / float(fps)
        f_key = str(fi)
        leo_speaking = m["line1_start"] <= t_sec <= m["line1_end"] or m["line3_start"] <= t_sec <= m["line3_end"]
        marcus_speaking = m["line2_start"] <= t_sec <= m["line2_end"]
        is_shock_beat = t_sec >= m["shock_reaction"]

        # Smooth organic body poses (NEVER touching Neck/Head so Look-At owns gaze!)
        _pose_conversational(leo["rig"], t_sec, speaking=leo_speaking, stance="calm")
        _pose_conversational(marcus["rig"], t_sec, speaking=marcus_speaking, stance="shock_recoil" if is_shock_beat else "smug")

        # Dynamic 3D Look-At Gaze!
        if t_sec >= m["line3_start"] + 0.55 and t_sec < m["shock_reaction"]:
            # Leo glances knowingly down toward Marcus's shadow!
            leo_target = (pos_marcus[0] - 0.15, pos_marcus[1] - 0.20, z0 + 0.15)
        else:
            leo_target = head_marcus

        if is_shock_beat:
            # Marcus whips his head & eyes DOWN at the floor in pure shock!
            marcus_target = (pos_marcus[0] - 0.35, pos_marcus[1] - 0.15, z0 + 0.10)
        else:
            marcus_target = head_leo

        lx, ly = aim_character_gaze(leo, leo_target, head_weight=0.88)
        mx, my = aim_character_gaze(marcus, marcus_target, head_weight=0.85 if not is_shock_beat else 0.95)

        # 4-Layer Facial Rig: Real Audio Lip-Sync Visemes + Natural Blink + Emotional Brows + Anime Sweat Drop!
        leo_mouth = vis_leo.get(f_key, "smirk" if t_sec >= m["line3_start"] else "closed")
        leo_brow = "smug" if t_sec >= m["line3_start"] else ("angry" if t_sec >= m["line1_start"] + 1.4 else "worried")
        leo_lid = natural_blink_lid(fi, seed_offset=12, base_lid="open")
        leo_glow = 2.8 if (m["line3_start"] <= t_sec <= m["line3_end"]) else 0.0
        update_4layer_face(
            leo["face"],
            eye_palette="teal",
            look_x=lx, look_y=ly,
            lid=leo_lid, brow=leo_brow, mouth=leo_mouth,
            fx="blush", fx_strength=0.28, eye_glow=leo_glow,
        )

        if is_shock_beat:
            # Instant 1-frame comedy shock pop (tiny panicked pupils + raised shock brows + shock_O + cyan sweat drop!)
            update_4layer_face(
                marcus["face"],
                eye_palette="cobalt", pupil_variant="tiny",
                look_x=mx, look_y=my - 0.45,
                lid="open", brow="shock", mouth="shock_O",
                fx="sweat", fx_strength=1.0,
            )
        else:
            marcus_mouth = vis_marcus.get(f_key, "smirk")
            marcus_lid = natural_blink_lid(fi, seed_offset=48, base_lid="half_smug")
            update_4layer_face(
                marcus["face"],
                eye_palette="cobalt", pupil_variant="normal",
                look_x=mx, look_y=my,
                lid=marcus_lid, brow="smug", mouth=marcus_mouth,
                fx="blush", fx_strength=0.0,
            )

        # True 180° Shot / Reverse-Shot Directing (focuses strictly on active speaker with shallow DOF!)
        if t_sec < 1.35:
            # Shot 1: 90° Confrontation Establisher (both facing each other!)
            u = t_sec / 1.35
            apply_shot(cam, shot_profile_90(pos_leo, pos_marcus, cam_side=-1, lens_mm=44.0, fstop=2.8, u=u))
        elif t_sec < m["line2_start"] - 0.10:
            # Shot 2: OTS on LEO speaking (blurred Marcus shoulder foreground, razor-sharp Leo!)
            u = (t_sec - 1.35) / max(0.1, (m["line2_start"] - 0.10) - 1.35)
            apply_shot(cam, shot_ots(pos_leo, pos_marcus, cam_side=-1, lens_mm=52.0, fstop=2.4, u=u))
        elif t_sec < m["line2_start"] + 1.80:
            # Shot 3A: Reverse OTS on MARCUS replying (same 180° side!)
            u = (t_sec - (m["line2_start"] - 0.10)) / 1.90
            apply_shot(cam, shot_ots(pos_marcus, pos_leo, cam_side=-1, lens_mm=52.0, fstop=2.4, u=u))
        elif t_sec < m["line3_start"] - 0.10:
            # Shot 3B: Punch-In 70mm Close-Up on MARCUS smirking!
            u = (t_sec - (m["line2_start"] + 1.80)) / max(0.1, (m["line3_start"] - 0.10) - (m["line2_start"] + 1.80))
            apply_shot(cam, shot_closeup(pos_marcus, pos_leo, cam_side=-1, lens_mm=70.0, fstop=2.2, u=u))
        elif t_sec < m["shock_reaction"]:
            # Shot 4: Tight 70mm Close-Up on LEO's smug twist + glowing teal eyes + downward glance!
            u = (t_sec - (m["line3_start"] - 0.10)) / max(0.1, m["shock_reaction"] - (m["line3_start"] - 0.10))
            apply_shot(cam, shot_closeup(pos_leo, pos_marcus, cam_side=-1, lens_mm=70.0, fstop=2.2, u=u))
        else:
            # Shot 5: Instant Shock Reaction Close-Up on MARCUS looking down + anime sweat drop!
            u = (t_sec - m["shock_reaction"]) / max(0.1, (total_frames / float(fps)) - m["shock_reaction"])
            apply_shot(cam, shot_closeup(pos_marcus, pos_leo, cam_side=-1, lens_mm=68.0, fstop=2.2, u=u), roll_deg=-3.5 * min(1.0, u * 3.0))

        scene.render.filepath = str(FRAMES_DIR / f"frame_{fi:04d}.jpg")
        bpy.ops.render.render(write_still=True)
        if fi == 0 or fi % 60 == 0 or fi == total_frames - 1:
            rate = (time.time() - t0) / (fi + 1)
            print(f"  [M2 DEMO] frame {fi:3d}/{total_frames-1} | {rate:.3f}s/f", flush=True)

    print(f"DONE rendering {total_frames} M2 Demo frames in {(time.time() - t0):.1f}s!")


if __name__ == "__main__":
    main()
