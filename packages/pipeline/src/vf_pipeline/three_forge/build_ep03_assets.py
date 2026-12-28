"""
Studio V3.3 Asset Forge — Episode 03 Reusable Assets ("Linguistics 1 Curse"):
1. Builds reusable `assets/three_studio/stages/stage_lecture_hall_v3.glb`
   (HCMUE Tiered 80-Seat Lecture Hall + Podium + Giant Projector Screen + Warm Friday-Night Desk Lamp Corner)
2. Builds 6 reusable Draco Props GLBs (`assets/three_studio/props/`):
   - `knit_beanie.glb`
   - `red_grading_pen.glb`
   - `exam_paper_stack.glb`
   - `magnifying_glass.glb`
   - `ruler_prop.glb`
   - `linguistics_textbook.glb`
3. Generates 6 crisp 1280x720 Projector Slide PNGs (`assets/three_studio/slides/`)
   & 3 bold Comic VFX Popup PNGs (`assets/campus_studio/vfx_sprites/`).
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

try:
    import bmesh
    import bpy
    from vf_pipeline.three_forge.build_r15_cast import (
        _create_mesh_obj,
        make_bevel_box,
        make_cyl_part,
        make_pbr_mat,
        make_sphere_part,
        make_torus_part,
    )
    HAS_BPY = True
except ImportError:
    HAS_BPY = False

try:
    from PIL import Image, ImageDraw, ImageFont
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

REPO_ROOT = Path(__file__).resolve().parents[5]
STAGES_OUT = REPO_ROOT / "assets" / "three_studio" / "stages"
PROPS_OUT = REPO_ROOT / "assets" / "three_studio" / "props"
SLIDES_OUT = REPO_ROOT / "assets" / "three_studio" / "slides"
VFX_OUT = REPO_ROOT / "assets" / "campus_studio" / "vfx_sprites"


def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf",
        "/usr/share/fonts/google-noto/NotoSans-Bold.ttf",
        "/usr/share/fonts/liberation-sans/LiberationSans-Bold.ttf",
    ]
    for c in candidates:
        if Path(c).exists():
            return ImageFont.truetype(c, size=size)
    return ImageFont.load_default()


def _export_scene_glb(out_path: Path, draco: bool = True) -> float:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    kwargs: dict[str, Any] = {
        "filepath": str(out_path),
        "export_format": "GLB",
        "use_selection": True,
        "export_yup": True,
        "export_apply": True,
        "export_texcoords": True,
        "export_normals": True,
        "export_materials": "EXPORT",
        "export_lights": False,
        "export_cameras": False,
        "export_animations": False,
    }
    if draco:
        kwargs.update({
            "export_draco_mesh_compression_enable": True,
            "export_draco_mesh_compression_level": 6,
            "export_draco_position_quantization": 14,
            "export_draco_normal_quantization": 10,
            "export_draco_texcoord_quantization": 12,
        })
    bpy.ops.export_scene.gltf(**kwargs)
    return round(out_path.stat().st_size / 1024.0, 1)


def _make_emissive_mat(name: str, rgb: tuple[float, float, float], strength: float = 2.4) -> bpy.types.Material:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.25
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = strength
    return m


# ---------------------------------------------------------------------------
# 1. Reusable HCMUE Lecture Hall 3D Stage (`stage_lecture_hall_v3.glb`)
# ---------------------------------------------------------------------------
def build_lecture_hall_stage() -> float:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    m_floor = make_pbr_mat("LH_Floor", (0.28, 0.25, 0.23), rough=0.68)
    m_aisle = make_pbr_mat("LH_AisleCarpet", (0.42, 0.14, 0.14), rough=0.82)
    m_wall = make_pbr_mat("LH_WallCream", (0.64, 0.59, 0.50), rough=0.75)
    m_wainscot = make_pbr_mat("LH_WoodPanel", (0.34, 0.21, 0.13), rough=0.56)
    m_desk = make_pbr_mat("LH_DeskWood", (0.48, 0.31, 0.18), rough=0.50)
    m_metal = make_pbr_mat("LH_DarkMetal", (0.12, 0.13, 0.16), rough=0.38, metal=0.65)
    m_board = make_pbr_mat("LH_GreenBoard", (0.09, 0.24, 0.16), rough=0.72)
    m_frame = make_pbr_mat("LH_GoldTrim", (0.62, 0.48, 0.22), rough=0.32, metal=0.55)
    m_ceil = make_pbr_mat("LH_Ceiling", (0.52, 0.52, 0.54), rough=0.82)
    m_glass = make_pbr_mat("LH_DuskWindow", (0.11, 0.16, 0.29), rough=0.14, metal=0.2, coat=0.6)
    m_lamp_glow = _make_emissive_mat("LH_LampGlow", (1.0, 0.88, 0.62), strength=3.4)
    m_banker = make_pbr_mat("LH_BankerShade", (0.10, 0.42, 0.24), rough=0.28, coat=0.5)

    # Main floor & central red runner aisle (Z=0.000 flat walkable!)
    make_bevel_box("Ground_LH_Floor", (13.6, 16.0, 0.20), m_floor, loc=(0.0, 0.5, -0.10), bevel=0.0)
    make_bevel_box("Ground_LH_Aisle", (1.85, 13.5, 0.014), m_aisle, loc=(0.0, 0.2, 0.007), bevel=0.0)

    # Front raised lecturer stage dais (Y = +4.2 .. +7.4, Z = 0.00 .. 0.22)
    make_bevel_box("LH_StageDais", (12.8, 3.2, 0.22), m_wainscot, loc=(0.0, 5.8, 0.11), bevel=0.02)

    # Back Wall (behind podium, Y = +7.4), Left/Right Walls (X = +-6.6), Rear Wall (Y = -7.2), Ceiling (Z = 5.4)
    make_bevel_box("LH_FrontWall", (13.6, 0.30, 5.6), m_wall, loc=(0.0, 7.45, 2.7), bevel=0.0)
    make_bevel_box("LH_FrontWainscot", (13.2, 0.12, 1.35), m_wainscot, loc=(0.0, 7.26, 0.68), bevel=0.01)
    make_bevel_box("LH_RearWall", (13.6, 0.30, 5.6), m_wall, loc=(0.0, -7.25, 2.7), bevel=0.0)
    make_bevel_box("LH_Ceiling", (13.6, 16.0, 0.24), m_ceil, loc=(0.0, 0.5, 5.52), bevel=0.0)

    for sx in (-1.0, 1.0):
        make_bevel_box(f"LH_SideWall_{sx}", (0.30, 15.2, 5.6), m_wall, loc=(sx * 6.65, 0.1, 2.7), bevel=0.0)
        make_bevel_box(f"LH_SideWainscot_{sx}", (0.12, 14.8, 1.3), m_wainscot, loc=(sx * 6.46, 0.1, 0.65), bevel=0.01)
        # Tall dusk windows along side walls
        for wy in (-3.2, 0.4, 3.8):
            make_bevel_box(f"LH_WinFrame_{sx}_{wy}", (0.16, 2.2, 2.5), m_metal, loc=(sx * 6.44, wy, 3.05), bevel=0.02)
            make_bevel_box(f"LH_WinGlass_{sx}_{wy}", (0.10, 1.98, 2.28), m_glass, loc=(sx * 6.42, wy, 3.05), bevel=0.0)
        # Acoustic wall pillars
        for py in (-5.0, -1.4, 2.2, 5.6):
            make_bevel_box(f"LH_Pillar_{sx}_{py}", (0.34, 0.34, 5.4), m_wainscot, loc=(sx * 6.38, py, 2.7), bevel=0.02)

    # Wide Green Chalkboard + Giant Central Projector Screen Housing at (0, +7.20, 2.75)
    make_bevel_box("LH_Chalkboard", (8.6, 0.08, 2.15), m_board, loc=(0.0, 7.22, 2.45), bevel=0.015)
    make_bevel_box("LH_BoardFrameTop", (8.72, 0.12, 0.10), m_frame, loc=(0.0, 7.20, 3.55), bevel=0.01)
    make_bevel_box("LH_BoardFrameBot", (8.72, 0.18, 0.10), m_frame, loc=(0.0, 7.18, 1.35), bevel=0.01)
    # V4.0 Tactile Classroom Details: Chalk Sticks, Wooden Board Eraser & Round Wall Clock!
    m_chalk_w = make_pbr_mat("LH_ChalkWhite", (0.78, 0.78, 0.76), rough=0.92)
    m_chalk_y = make_pbr_mat("LH_ChalkYellow", (0.78, 0.72, 0.28), rough=0.92)
    make_bevel_box("LH_BoardEraser", (0.18, 0.07, 0.055), m_wainscot, loc=(-1.35, 7.12, 1.43), bevel=0.008)
    make_cyl_part("LH_ChalkStick1", 0.009, 0.009, 0.10, m_chalk_w, loc=(-0.95, 7.12, 1.415), rot_deg=(0, 90, 12))
    make_cyl_part("LH_ChalkStick2", 0.009, 0.009, 0.08, m_chalk_y, loc=(-0.78, 7.12, 1.415), rot_deg=(0, 90, -18))
    # Round Classroom Wall Clock above right side of chalkboard!
    make_cyl_part("LH_ClockRim", 0.34, 0.34, 0.08, m_frame, loc=(3.65, 7.26, 4.35), rot_deg=(90, 0, 0), segs=28)
    make_cyl_part("LH_ClockFace", 0.30, 0.30, 0.09, m_chalk_w, loc=(3.65, 7.25, 4.35), rot_deg=(90, 0, 0), segs=28)
    make_bevel_box("LH_ClockHandH", (0.024, 0.02, 0.16), m_metal, loc=(3.65, 7.19, 4.41), rot_deg=(0, 28, 0), bevel=0.004)
    make_bevel_box("LH_ClockHandM", (0.018, 0.02, 0.22), m_metal, loc=(3.72, 7.19, 4.37), rot_deg=(0, -68, 0), bevel=0.003)
    # Ceiling Structural Beam Ribs for authentic auditorium architectural depth!
    for by in (-4.4, -0.6, 3.2):
        make_bevel_box(f"LH_CeilBeam_{by}", (13.2, 0.28, 0.22), m_wainscot, loc=(0.0, by, 5.30), bevel=0.015)
    # Projector screen cassette & backing frame (screen slide mounts at Y = 7.04, Z = 2.78!)
    make_bevel_box("LH_ScreenCase", (4.55, 0.18, 0.16), m_metal, loc=(0.0, 7.10, 4.10), bevel=0.02)
    make_bevel_box("LH_ScreenFrame", (4.36, 0.06, 2.48), m_metal, loc=(0.0, 7.12, 2.78), bevel=0.01)

    # Lecturer Wooden Podium (left of screen at X = -2.35, Y = 5.15, Z = 0.22)
    make_bevel_box("LH_PodiumBase", (0.96, 0.68, 1.08), m_desk, loc=(-2.35, 5.15, 0.76), bevel=0.025)
    make_bevel_box("LH_PodiumTop", (1.06, 0.78, 0.08), m_wainscot, loc=(-2.35, 5.12, 1.32), rot_deg=(12, 0, 0), bevel=0.015)
    make_cyl_part("LH_PodiumMic", 0.012, 0.012, 0.34, m_metal, loc=(-2.08, 5.05, 1.48), rot_deg=(28, 0, 0))

    # Ceiling Projector + Warm Overhead Linear Light Fixtures
    make_cyl_part("LH_ProjPole", 0.04, 0.04, 0.75, m_metal, loc=(0.0, 2.2, 5.05))
    make_bevel_box("LH_ProjectorBody", (0.48, 0.42, 0.18), m_metal, loc=(0.0, 2.2, 4.65), bevel=0.025)
    make_cyl_part("LH_ProjLens", 0.06, 0.06, 0.08, m_lamp_glow, loc=(0.0, 2.44, 4.65), rot_deg=(90, 0, 0))
    for lx in (-2.8, 2.8):
        for ly in (-2.0, 1.6, 4.8):
            make_bevel_box(f"LH_CeilLamp_{lx}_{ly}", (1.55, 0.26, 0.06), m_lamp_glow, loc=(lx, ly, 5.36), bevel=0.01)

    # 4 Rows of Student Lecture Desks (split cleanly across Left X=-3.25 and Right X=+3.25, open center aisle!)
    row_ys = [2.6, 0.6, -1.4, -3.4]
    for r_idx, ry in enumerate(row_ys):
        for side_x in (-3.35, 3.35):
            # Continuous long desk tabletop + privacy front modesty panel + steel legs
            make_bevel_box(f"LH_DeskTop_{r_idx}_{side_x}", (4.35, 0.62, 0.07), m_desk, loc=(side_x, ry, 0.78), bevel=0.015)
            make_bevel_box(f"LH_DeskFront_{r_idx}_{side_x}", (4.25, 0.05, 0.48), m_wainscot, loc=(side_x, ry + 0.27, 0.52), bevel=0.01)
            for lx_off in (-1.95, 0.0, 1.95):
                make_bevel_box(f"LH_DeskLeg_{r_idx}_{side_x}_{lx_off}", (0.06, 0.52, 0.76), m_metal, loc=(side_x + lx_off, ry, 0.38), bevel=0.008)
            # Wooden student bench behind desk
            make_bevel_box(f"LH_BenchSeat_{r_idx}_{side_x}", (4.25, 0.38, 0.06), m_desk, loc=(side_x, ry - 0.58, 0.46), bevel=0.012)
            make_bevel_box(f"LH_BenchBack_{r_idx}_{side_x}", (4.25, 0.05, 0.36), m_desk, loc=(side_x, ry - 0.78, 0.72), rot_deg=(-8, 0, 0), bevel=0.012)
            for lx_off in (-1.9, 1.9):
                make_bevel_box(f"LH_BenchLeg_{r_idx}_{side_x}_{lx_off}", (0.05, 0.34, 0.46), m_metal, loc=(side_x + lx_off, ry - 0.58, 0.23), bevel=0.006)

    # Dedicated Friday-Night Grading Corner Desk (X = +3.9, Y = 5.4, Z = 0.22 on stage right)
    # with iconic green-shade Banker's Desk Lamp for the final twist!
    make_bevel_box("LH_TADeskTop", (1.65, 0.92, 0.08), m_desk, loc=(3.85, 5.45, 0.98), bevel=0.018)
    for dx in (-0.72, 0.72):
        for dy in (-0.36, 0.36):
            make_bevel_box(f"LH_TADeskLeg_{dx}_{dy}", (0.07, 0.07, 0.76), m_metal, loc=(3.85 + dx, 5.45 + dy, 0.60), bevel=0.01)
    # Banker's Lamp on corner of TA desk
    make_cyl_part("LH_BankerBase", 0.11, 0.13, 0.04, m_frame, loc=(4.42, 5.72, 1.04))
    make_cyl_part("LH_BankerStem", 0.018, 0.022, 0.34, m_frame, loc=(4.42, 5.72, 1.22))
    make_bevel_box("LH_BankerShade", (0.28, 0.18, 0.11), m_banker, loc=(4.36, 5.66, 1.40), rot_deg=(-18, 0, 28), bevel=0.03)
    make_sphere_part("LH_BankerBulb", (0.048, 0.048, 0.048), m_lamp_glow, loc=(4.35, 5.65, 1.35))

    kb = _export_scene_glb(STAGES_OUT / "stage_lecture_hall_v3.glb", draco=True)
    print(f"  [STAGE GLB] stage_lecture_hall_v3.glb -> {kb:.1f} KB", flush=True)
    return kb


# ---------------------------------------------------------------------------
# 2. 6 Reusable Ep03 Linguistics Props GLBs (`assets/three_studio/props/`)
# ---------------------------------------------------------------------------
def build_ep03_props() -> dict[str, float]:
    out: dict[str, float] = {}

    # 1. Knit Beanie V4.1 (smooth sculpted 24-rib knit dome + rolled ribbed cuff + pom-pom — ZERO spiky sticks!)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_knit = make_pbr_mat("Beanie_Knit", (0.64, 0.16, 0.20), rough=0.86)
    m_cuff = make_pbr_mat("Beanie_Cuff", (0.50, 0.12, 0.16), rough=0.88)
    m_pom = make_pbr_mat("Beanie_Pom", (0.76, 0.72, 0.66), rough=0.90)

    # Smooth high-res ribbed knit dome (origin at brim center!)
    bm_dome = bmesh.new()
    bmesh.ops.create_uvsphere(bm_dome, u_segments=64, v_segments=24, radius=1.0)
    for v in bm_dome.verts:
        # Tuck bottom hemisphere gently inward so the dome sits flush inside the cuff without drooping below brim
        z_raw = v.co.z
        theta = math.atan2(v.co.y, v.co.x)
        rib = 1.0 + 0.022 * math.sin(24.0 * theta) * max(0.0, 1.0 - abs(z_raw) ** 2.0)
        if z_raw < -0.15:
            z_clamped = -0.15 + (z_raw + 0.15) * 0.18
            rad_taper = 0.90
        else:
            z_clamped = z_raw
            rad_taper = 1.0
        v.co.x = v.co.x * 0.194 * rib * rad_taper
        v.co.y = v.co.y * 0.186 * rib * rad_taper + 0.012
        v.co.z = z_clamped * 0.148 + 0.036
    bmesh.ops.recalc_face_normals(bm_dome, faces=bm_dome.faces)
    _create_mesh_obj("Beanie_Dome", bm_dome, m_knit)

    # Smooth sculpted ribbed folded cuff torus wrapping the brim cleanly (zero vertical spikes!)
    brim_obj = make_torus_part("Beanie_Brim", 0.190, 0.032, m_cuff, loc=(0.0, 0.012, 0.004), rot_deg=(6, 0, 0), maj_s=64, min_s=14)
    for v in brim_obj.data.vertices:
        theta = math.atan2(v.co.y, v.co.x)
        rib = 1.0 + 0.024 * math.sin(24.0 * theta)
        v.co.x *= rib
        v.co.y *= rib * 0.96
    brim_obj.data.update()

    # Soft wool pom-pom sitting snugly atop the dome apex
    make_sphere_part("Beanie_PomPom", (0.044, 0.044, 0.044), m_pom, loc=(0.0, 0.026, 0.198), segs=20, rings=14)
    out["knit_beanie"] = _export_scene_glb(PROPS_OUT / "knit_beanie.glb")

    # 2. Iconic Red Grading Pen (origin at grip center for Hand attachment!)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_red = make_pbr_mat("Pen_Red", (0.76, 0.09, 0.10), rough=0.22, coat=0.7)
    m_chrome = make_pbr_mat("Pen_Chrome", (0.75, 0.76, 0.78), rough=0.18, metal=0.88)
    m_nib = make_pbr_mat("Pen_Nib", (0.12, 0.12, 0.14), rough=0.35, metal=0.7)
    make_cyl_part("Pen_Barrel", 0.015, 0.016, 0.24, m_red, loc=(0.0, 0.0, 0.0))
    make_cyl_part("Pen_TipCone", 0.015, 0.004, 0.045, m_chrome, loc=(0.0, 0.0, -0.142))
    make_sphere_part("Pen_TipBall", (0.005, 0.005, 0.005), m_nib, loc=(0.0, 0.0, -0.166))
    make_cyl_part("Pen_Clicker", 0.011, 0.011, 0.035, m_chrome, loc=(0.0, 0.0, 0.135))
    make_bevel_box("Pen_Clip", (0.008, 0.016, 0.08), m_chrome, loc=(0.0, -0.020, 0.075), bevel=0.002)
    out["red_grading_pen"] = _export_scene_glb(PROPS_OUT / "red_grading_pen.glb")

    # 3. Towering Stack of 200 Linguistics 1 Exam Papers + Top Graded Sheet!
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_paper = make_pbr_mat("Paper_White", (0.77, 0.76, 0.72), rough=0.82)
    m_paper2 = make_pbr_mat("Paper_Cream", (0.72, 0.70, 0.64), rough=0.84)
    m_ink_red = make_pbr_mat("Paper_RedInk", (0.76, 0.08, 0.10), rough=0.45)
    m_ink_blk = make_pbr_mat("Paper_BlkInk", (0.14, 0.15, 0.18), rough=0.65)
    # 7 slightly rotated sub-stacks = massive 42cm tall pile of 200 exams!
    for i in range(7):
        ang = math.sin(i * 1.9) * 11.0
        ox = math.cos(i * 2.1) * 0.015
        oy = math.sin(i * 1.4) * 0.015
        make_bevel_box(
            f"Paper_Block_{i}",
            (0.28, 0.36, 0.058),
            m_paper if i % 2 == 0 else m_paper2,
            loc=(ox, oy, 0.029 + i * 0.056),
            rot_deg=(0, 0, ang),
            bevel=0.004,
        )
    # Red circle & bold "4.5" marks sculpted cleanly on top sheet so it reads even from wide angles!
    top_z = 0.029 + 6 * 0.056 + 0.032
    make_torus_part("Paper_RedCircle", 0.058, 0.007, m_ink_red, loc=(0.05, -0.06, top_z))
    for li, ly in enumerate((-0.11, -0.07, -0.02, 0.03, 0.08)):
        make_bevel_box(f"Paper_TextLine_{li}", (0.16, 0.012, 0.004), m_ink_blk, loc=(-0.03, ly, top_z), bevel=0.001)
    out["exam_paper_stack"] = _export_scene_glb(PROPS_OUT / "exam_paper_stack.glb")

    # 4. Oversized Comedy Magnifying Glass (origin at handle grip!)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_handle = make_pbr_mat("Mag_Wood", (0.28, 0.16, 0.10), rough=0.48)
    m_brass = make_pbr_mat("Mag_Brass", (0.74, 0.56, 0.16), rough=0.22, metal=0.88)
    m_lens = make_pbr_mat("Mag_Glass", (0.58, 0.76, 0.78), rough=0.06, metal=0.1, coat=0.95)
    make_cyl_part("Mag_Handle", 0.022, 0.026, 0.22, m_handle, loc=(0.0, 0.0, 0.0))
    make_cyl_part("Mag_Collar", 0.028, 0.026, 0.04, m_brass, loc=(0.0, 0.0, 0.12))
    make_torus_part("Mag_Rim", 0.145, 0.020, m_brass, loc=(0.0, 0.0, 0.285), rot_deg=(90, 0, 0))
    make_cyl_part("Mag_Lens", 0.138, 0.138, 0.016, m_lens, loc=(0.0, 0.0, 0.285), rot_deg=(90, 0, 0))
    out["magnifying_glass"] = _export_scene_glb(PROPS_OUT / "magnifying_glass.glb")

    # 5. Long Wooden Classroom Ruler (origin at bottom grip!)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_ruler = make_pbr_mat("Ruler_Wood", (0.76, 0.60, 0.22), rough=0.42)
    m_tick = make_pbr_mat("Ruler_Tick", (0.10, 0.10, 0.12), rough=0.50)
    make_bevel_box("Ruler_Body", (0.062, 0.014, 0.56), m_ruler, loc=(0.0, 0.0, 0.22), bevel=0.004)
    for ti in range(10):
        make_bevel_box(f"Ruler_Tick_{ti}", (0.026, 0.017, 0.006), m_tick, loc=(-0.018, 0.0, -0.02 + ti * 0.052), bevel=0.001)
    out["ruler_prop"] = _export_scene_glb(PROPS_OUT / "ruler_prop.glb")

    # 6. Thick Hardcover "LINGUISTICS 1" Textbook
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_cover = make_pbr_mat("Book_Navy", (0.12, 0.20, 0.42), rough=0.46)
    m_pages = make_pbr_mat("Book_Pages", (0.76, 0.74, 0.68), rough=0.80)
    m_gold = make_pbr_mat("Book_Gold", (0.76, 0.60, 0.18), rough=0.25, metal=0.75)
    make_bevel_box("Book_Pages", (0.24, 0.32, 0.068), m_pages, loc=(0.006, 0.0, 0.04), bevel=0.005)
    make_bevel_box("Book_CoverTop", (0.26, 0.34, 0.012), m_cover, loc=(0.0, 0.0, 0.078), bevel=0.004)
    make_bevel_box("Book_CoverBot", (0.26, 0.34, 0.012), m_cover, loc=(0.0, 0.0, 0.004), bevel=0.004)
    make_bevel_box("Book_Spine", (0.018, 0.34, 0.084), m_cover, loc=(-0.128, 0.0, 0.041), bevel=0.005)
    make_bevel_box("Book_TitleStrip", (0.16, 0.06, 0.006), m_gold, loc=(0.01, -0.05, 0.085), bevel=0.001)
    out["linguistics_textbook"] = _export_scene_glb(PROPS_OUT / "linguistics_textbook.glb")

    for k, kb in out.items():
        print(f"  [PROP  GLB] {k}.glb -> {kb:.1f} KB", flush=True)
    return out


# ---------------------------------------------------------------------------
# 3. 6 Crisp 1280x720 Projector Slides & 3 Bold Comic Popups
# ---------------------------------------------------------------------------
def build_slides_and_vfx() -> None:
    SLIDES_OUT.mkdir(parents=True, exist_ok=True)
    VFX_OUT.mkdir(parents=True, exist_ok=True)
    W, H = 1280, 720
    f_xl = _load_font(124, True)
    f_lg = _load_font(68, True)
    f_md = _load_font(44, True)
    f_sm = _load_font(32, False)

    def _base_slide(header: str, accent=(220, 62, 62)) -> tuple[Image.Image, ImageDraw.ImageDraw]:
        im = Image.new("RGB", (W, H), (244, 240, 232))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, W, 108], fill=(22, 30, 48))
        d.rectangle([0, 108, W, 118], fill=accent)
        d.text((48, 28), header, font=f_md, fill=(250, 248, 240))
        d.text((W - 260, 36), "HCMUE • LING 101", font=f_sm, fill=(170, 195, 230))
        return im, d

    # Slide 1: IPA Curse ([pʰ] vs /p/ = -2 POINTS!)
    im, d = _base_slide("PHONETICS vs PHONOLOGY — EXAM RULES", (215, 42, 48))
    d.rounded_rectangle([70, 165, 580, 470], radius=24, fill=(255, 255, 255), outline=(45, 70, 110), width=6)
    d.text((140, 195), "PHONETIC", font=f_md, fill=(45, 70, 110))
    d.text((165, 275), "[ pʰ ]", font=f_xl, fill=(20, 35, 65))
    d.rounded_rectangle([700, 165, 1210, 470], radius=24, fill=(255, 255, 255), outline=(45, 70, 110), width=6)
    d.text((775, 195), "PHONEMIC", font=f_md, fill=(45, 70, 110))
    d.text((825, 275), "/ p /", font=f_xl, fill=(20, 35, 65))
    d.text((612, 295), "≠", font=f_xl, fill=(220, 38, 42))
    d.rounded_rectangle([140, 525, 1140, 655], radius=20, fill=(215, 38, 46))
    d.text((225, 558), "MIX THEM UP?  -2 POINTS!  NO EXCEPTIONS", font=f_md, fill=(255, 255, 255))
    im.save(SLIDES_OUT / "slide_curse_ipa.png")

    # Slide 2: Crooked IC Tree Diagram -> SEE YOU NEXT SEMESTER!
    im, d = _base_slide("SYNTAX — IMMEDIATE CONSTITUENT (IC) TREE", (215, 42, 48))
    # Clean tree on left + 1 hilariously crooked red branch on right
    d.text((610, 155), "S", font=f_lg, fill=(22, 30, 48))
    d.line([(632, 232), (380, 340)], fill=(22, 30, 48), width=8)
    d.line([(632, 232), (910, 340)], fill=(22, 30, 48), width=8)
    d.text((345, 348), "NP", font=f_md, fill=(22, 30, 48))
    d.text((875, 348), "VP", font=f_md, fill=(22, 30, 48))
    d.line([(380, 405), (270, 515)], fill=(22, 30, 48), width=7)
    d.line([(380, 405), (490, 515)], fill=(22, 30, 48), width=7)
    # Crooked wiggly red branch!
    d.line([(910, 405), (840, 455), (960, 485), (890, 535)], fill=(225, 35, 42), width=10)
    d.rounded_rectangle([240, 548, 1040, 668], radius=22, fill=(220, 32, 40), outline=(120, 12, 18), width=6)
    d.text((305, 578), "CROOKED BRANCH = RETAKE!", font=f_lg, fill=(255, 240, 120))
    im.save(SLIDES_OUT / "slide_ic_tree.png")

    # Slide 3: Midterm Results — 80 Students ALL UNDER 5.0
    im, d = _base_slide("MIDTERM RESULTS — 80 STUDENTS", (215, 42, 48))
    rows = [
        ("Valedictorian", "4.90", "FAIL"),
        ("Linda (Monitor)", "4.75", "FAIL"),
        ("Kevin", "4.50", "FAIL"),
        ("Student #42", "3.25", "FAIL"),
        ("Class Average (80)", "3.85", "CURSED"),
    ]
    for i, (nm, sc, st) in enumerate(rows):
        y = 152 + i * 98
        bg = (255, 238, 238) if i % 2 == 0 else (248, 224, 224)
        d.rounded_rectangle([70, y, 1210, y + 82], radius=14, fill=bg, outline=(210, 140, 140), width=3)
        d.text((105, y + 18), nm, font=f_md, fill=(28, 32, 44))
        d.text((740, y + 14), sc, font=f_lg, fill=(205, 28, 34))
        d.rounded_rectangle([960, y + 14, 1175, y + 68], radius=12, fill=(205, 28, 34))
        d.text((1005, y + 20), st, font=f_sm, fill=(255, 255, 255))
    im.save(SLIDES_OUT / "slide_midterm_fail.png")

    # Slide 4: GIANT GOLDEN 5.25 SCORE REVEAL!!
    im = Image.new("RGB", (W, H), (14, 20, 38))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([42, 42, W - 42, H - 42], radius=34, fill=(20, 28, 54), outline=(255, 214, 72), width=10)
    d.text((290, 96), "MIDTERM SCORE REVEAL", font=f_md, fill=(140, 215, 255))
    d.text((435, 170), "LEO (BEANIE)", font=f_lg, fill=(255, 255, 255))
    f_huge = _load_font(230, True)
    d.text((370, 265), "5.25", font=f_huge, fill=(255, 224, 76))
    d.rounded_rectangle([260, 555, 1020, 642], radius=22, fill=(38, 196, 116))
    d.text((345, 574), "THE 5-POINT CURSE IS BROKEN!", font=f_md, fill=(10, 24, 18))
    im.save(SLIDES_OUT / "slide_score_525.png")

    # Slide 5: Question 4 Margin Correction (/[pʰ]/ -> [pʰ]!)
    im, d = _base_slide("QUESTION 4 — PROFESSOR'S EXAM TYPO", (34, 165, 112))
    d.text((90, 165), "Q4. Identify the phoneme in 'pin':", font=f_md, fill=(24, 30, 44))
    d.rounded_rectangle([95, 255, 545, 430], radius=20, fill=(255, 232, 232), outline=(215, 40, 45), width=6)
    d.text((165, 275), "/ [pʰ] /", font=f_xl, fill=(40, 40, 48))
    # Big red strikethrough X!
    d.line([(125, 280), (515, 408)], fill=(225, 28, 36), width=14)
    d.line([(125, 408), (515, 280)], fill=(225, 28, 36), width=14)
    # Arrow -> Green/Red Margin Correction!
    d.text((575, 285), "→", font=f_xl, fill=(225, 28, 36))
    d.rounded_rectangle([700, 255, 1190, 430], radius=20, fill=(232, 255, 240), outline=(26, 168, 96), width=6)
    d.text((795, 275), "[ pʰ ]", font=f_xl, fill=(16, 118, 66))
    d.rounded_rectangle([95, 490, 1190, 645], radius=20, fill=(255, 246, 200), outline=(215, 40, 45), width=5)
    d.text((145, 518), "LEO'S MARGIN NOTE:", font=f_sm, fill=(210, 32, 38))
    d.text((145, 566), "\"Aspirated [pʰ] is an ALLOPHONE -> square brackets!\"", font=f_md, fill=(24, 30, 44))
    im.save(SLIDES_OUT / "slide_question4_margin.png")

    # Slide 6: Audited Slides Covered in Red Error Circles!
    im, d = _base_slide("CHAPTER 4 — MORPHOLOGY TREES (AUDITED!)", (230, 152, 28))
    d.text((110, 180), "un + lock + able  ->  / ʌnˈlɒkəbl /", font=f_md, fill=(24, 30, 44))
    d.text((110, 300), "Tree Node:  [V [Adj un-] [V lock]]", font=f_md, fill=(24, 30, 44))
    d.text((110, 430), "Allophone rule:  /t/ -> /tʰ/  (TYPO!)", font=f_md, fill=(24, 30, 44))
    # Red magnifying circles & flags stamped all over the professor's slide!
    for cx, cy, r in [(860, 205, 68), (520, 325, 76), (760, 455, 82)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(230, 30, 38), width=10)
        d.text((cx + r - 12, cy - r - 18), "ERROR!", font=f_sm, fill=(230, 30, 38))
    d.rounded_rectangle([140, 555, 1140, 650], radius=18, fill=(26, 168, 96))
    d.text((255, 578), "CLASS SCORE: EVERYONE PASSED > 5.0!", font=f_md, fill=(255, 255, 255))
    im.save(SLIDES_OUT / "slide_lecture_errors.png")

    # 3 Bold Comic VFX Popups (transparent RGBA matching huss.png style!)
    def _make_comic_badge(filename: str, text: str, bg_col, text_col, outline_col=(18, 16, 26)):
        bw, bh = 640, 300
        im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        # Starburst polygon
        pts = []
        n = 14
        cx, cy = bw / 2, bh / 2
        for i in range(n * 2):
            ang = (i / (n * 2)) * 2 * math.pi
            rx = (bw * 0.46) if i % 2 == 0 else (bw * 0.34)
            ry = (bh * 0.45) if i % 2 == 0 else (bh * 0.31)
            pts.append((cx + math.cos(ang) * rx, cy + math.sin(ang) * ry))
        d.polygon(pts, fill=bg_col, outline=outline_col)
        # Thick outline stroke
        for i in range(len(pts)):
            d.line([pts[i], pts[(i + 1) % len(pts)]], fill=outline_col, width=10)
        f_b = _load_font(84, True)
        bbox = d.textbbox((0, 0), text, font=f_b)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        tx, ty = cx - tw / 2, cy - th / 2 - 8
        for ox in (-5, 0, 5):
            for oy in (-5, 0, 5):
                d.text((tx + ox, ty + oy), text, font=f_b, fill=outline_col)
        d.text((tx, ty), text, font=f_b, fill=text_col)
        im.save(VFX_OUT / filename)

    _make_comic_badge("minus2.png", "-2 PTS!", (255, 218, 56, 255), (225, 28, 36, 255))
    _make_comic_badge("fail_3.png", "3.0 FAIL!", (230, 44, 52, 255), (255, 244, 130, 255))
    _make_comic_badge("score_525.png", "5.25!!", (255, 224, 72, 255), (18, 128, 72, 255))
    print(f"  [SLIDES & VFX] Generated 6 slides -> {SLIDES_OUT} + 3 comic badges -> {VFX_OUT}", flush=True)


def main() -> None:
    if HAS_BPY:
        print("[Ep03 Forge] Building Reusable HCMUE Lecture Hall Stage & 6 Props GLBs...")
        build_lecture_hall_stage()
        build_ep03_props()
    if HAS_PIL:
        print("[Ep03 Forge] Generating 6 Projector Slides & 3 Comic Badges...")
        build_slides_and_vfx()
    print("[Ep03 Forge DONE] Ready!")


if __name__ == "__main__":
    main()
