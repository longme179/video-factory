#!/usr/bin/env python3
"""
VF Studio V4.0 — HCMUE Environmental Set-Dressing 3D Asset Forge
Builds lightweight, Draco-compressed lived-in campus micro-props (`assets/three_studio/props/sd_*.glb`)
strictly adhering to the Blender 5.2 Bevel Rule (`geom=verts+edges, offset_type="OFFSET", profile=0.5, recalc_face_normals`):
  1. `sd_sanhb_ceiling_lamps.glb`   — Sleek recessed white-framed LED light panels for Sảnh B ceiling (Z=4.14m)
  2. `sd_study_clutter_pack.glb`    — Open notebook, cà phê sữa đá cup + straw, metal thermos, campus backpack on floor
  3. `sd_hcmue_bulletin_board.glb`  — HCMUE Club/Event cork noticeboard with colorful flyers/posters
  4. `sd_baobab_fallen_leaves.glb`  — Stylized golden-amber fallen leaves scattered around Baobab Tree roots/bench
  5. `sd_frontyard_planter_pot.glb` — Stylized terracotta campus planter with lush rounded bush & pathway rim
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import bpy

from vf_pipeline.three_forge.build_r15_cast import (
    make_bevel_box,
    make_cyl_part,
    make_pbr_mat,
    make_sphere_part,
    make_torus_part,
)

REPO_ROOT = Path(__file__).resolve().parents[5]
PROPS_OUT = REPO_ROOT / "assets" / "three_studio" / "props"


def _make_emissive_mat(name: str, rgb: tuple[float, float, float], strength: float = 3.2) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.25
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = strength
    return mat


def _export_glb(out_path: Path) -> float:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )
    return out_path.stat().st_size / 1024.0


def build_sanhb_ceiling_lamps() -> float:
    """Sleek twin-bar white-framed LED ceiling luminaire (origin at ceiling contact Z=0, hanging -0.05m)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_frame = make_pbr_mat("SD_LampFrame", (0.76, 0.76, 0.78), rough=0.35, metal=0.25)
    m_led = _make_emissive_mat("SD_LampLED", (1.0, 0.94, 0.82), strength=3.0)
    make_bevel_box("Lamp_Housing", (1.28, 0.34, 0.055), m_frame, loc=(0.0, 0.0, -0.028), bevel=0.010)
    for dy in (-0.075, 0.075):
        make_bevel_box(f"Lamp_Tube_{dy}", (1.16, 0.085, 0.024), m_led, loc=(0.0, dy, -0.058), bevel=0.008)
    return _export_glb(PROPS_OUT / "sd_sanhb_ceiling_lamps.glb")


def build_study_clutter_pack() -> float:
    """Lived-in student study cluster resting at Z=0.0 (tabletop origin): open notebook, iced coffee, thermos + floor backpack!"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_paper = make_pbr_mat("SD_Paper", (0.78, 0.77, 0.72), rough=0.82)
    m_cover = make_pbr_mat("SD_NotebookCover", (0.16, 0.42, 0.68), rough=0.52)
    m_ink = make_pbr_mat("SD_BlueInk", (0.14, 0.34, 0.76), rough=0.60)
    m_coffee = make_pbr_mat("SD_CaPheSuaDa", (0.48, 0.28, 0.14), rough=0.26, coat=0.65)
    m_cup = make_pbr_mat("SD_CupRim", (0.76, 0.76, 0.78), rough=0.22, coat=0.7)
    m_straw = make_pbr_mat("SD_StrawGreen", (0.14, 0.68, 0.36), rough=0.32)
    m_thermos = make_pbr_mat("SD_ThermosMint", (0.28, 0.62, 0.58), rough=0.28, metal=0.65)
    m_chrome = make_pbr_mat("SD_Chrome", (0.76, 0.78, 0.80), rough=0.18, metal=0.88)
    m_pack = make_pbr_mat("SD_BackpackNavy", (0.16, 0.22, 0.38), rough=0.68)
    m_pack_acc = make_pbr_mat("SD_BackpackTan", (0.64, 0.46, 0.26), rough=0.62)

    # 1. Open Spiral Notebook (left of table center)
    make_bevel_box("NB_Cover", (0.34, 0.24, 0.008), m_cover, loc=(-0.22, -0.04, 0.004), rot_deg=(0, 0, 12), bevel=0.002)
    for sx in (-0.08, 0.08):
        make_bevel_box(f"NB_Page_{sx}", (0.15, 0.22, 0.012), m_paper, loc=(-0.22 + sx * 0.98, -0.04 + sx * 0.20, 0.012), rot_deg=(0, 0, 12), bevel=0.002)
    for li in range(4):
        make_bevel_box(f"NB_Line_{li}", (0.11, 0.006, 0.003), m_ink, loc=(-0.29, -0.10 + li * 0.04, 0.019), rot_deg=(0, 0, 12), bevel=0.001)

    # 2. Iconic Vietnamese Cà Phê Sữa Đá Plastic Cup + Straw (front right)
    make_cyl_part("Coffee_Body", 0.032, 0.044, 0.135, m_coffee, loc=(0.36, -0.12, 0.068), segs=20)
    make_torus_part("Coffee_LidRim", 0.045, 0.006, m_cup, loc=(0.36, -0.12, 0.138))
    make_sphere_part("Coffee_DomeLid", (0.044, 0.044, 0.026), m_cup, loc=(0.36, -0.12, 0.145), segs=18, rings=10)
    make_cyl_part("Coffee_Straw", 0.0045, 0.0045, 0.11, m_straw, loc=(0.37, -0.11, 0.195), rot_deg=(12, -10, 0))

    # 3. Insulated Metal Thermos Bottle (back left)
    make_cyl_part("Thermos_Body", 0.038, 0.038, 0.20, m_thermos, loc=(-0.54, 0.12, 0.10), segs=20)
    make_cyl_part("Thermos_Cap", 0.034, 0.032, 0.042, m_chrome, loc=(-0.54, 0.12, 0.215), segs=20)

    # 4. Student Canvas Backpack resting on the marble floor next to the table leg (Z = -0.73m below tabletop!)
    make_bevel_box("FloorPack_Body", (0.30, 0.16, 0.38), m_pack, loc=(0.76, -0.22, -0.54), rot_deg=(8, 0, -24), bevel=0.042)
    make_bevel_box("FloorPack_Pocket", (0.23, 0.06, 0.15), m_pack_acc, loc=(0.72, -0.31, -0.60), rot_deg=(8, 0, -24), bevel=0.018)
    make_torus_part("FloorPack_Handle", 0.045, 0.010, m_pack_acc, loc=(0.78, -0.19, -0.33), rot_deg=(90, 0, -24))
    return _export_glb(PROPS_OUT / "sd_study_clutter_pack.glb")


def build_hcmue_bulletin_board() -> float:
    """Authentic HCMUE Club & Event Cork Noticeboard with colorful flyers (origin at center back, faces -Y)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_frame = make_pbr_mat("SD_BoardWood", (0.36, 0.22, 0.12), rough=0.52)
    m_cork = make_pbr_mat("SD_Cork", (0.58, 0.42, 0.24), rough=0.86)
    m_header = make_pbr_mat("SD_HCMUERed", (0.68, 0.12, 0.14), rough=0.45)
    m_pin = make_pbr_mat("SD_PinGold", (0.86, 0.70, 0.18), rough=0.22, metal=0.85)
    flyer_cols = [
        (0.78, 0.77, 0.72),
        (0.78, 0.68, 0.24),
        (0.24, 0.56, 0.78),
        (0.76, 0.34, 0.30),
        (0.32, 0.68, 0.46),
    ]
    f_mats = [make_pbr_mat(f"SD_Flyer_{i}", c, rough=0.72) for i, c in enumerate(flyer_cols)]

    make_bevel_box("BB_Frame", (1.42, 0.07, 0.96), m_frame, loc=(0.0, 0.0, 0.0), bevel=0.014)
    make_bevel_box("BB_Cork", (1.30, 0.03, 0.84), m_cork, loc=(0.0, -0.03, 0.0), bevel=0.004)
    make_bevel_box("BB_HeaderBar", (1.26, 0.025, 0.11), m_header, loc=(0.0, -0.048, 0.34), bevel=0.005)

    # 8 neatly pinned student club posters / event notices!
    spots = [
        (-0.46, 0.10, 0.26, 0.32, 3.0, 0),
        (-0.14, 0.12, 0.24, 0.28, -4.0, 2),
        (0.18, 0.08, 0.28, 0.34, 2.0, 1),
        (0.48, 0.11, 0.22, 0.28, -3.0, 3),
        (-0.42, -0.22, 0.28, 0.22, -2.5, 4),
        (-0.08, -0.20, 0.26, 0.24, 4.5, 0),
        (0.26, -0.24, 0.22, 0.20, -5.0, 2),
        (0.50, -0.20, 0.18, 0.24, 3.5, 1),
    ]
    for idx, (fx, fz, fw, fh, rot_y, mi) in enumerate(spots):
        make_bevel_box(f"BB_Flyer_{idx}", (fw, 0.010, fh), f_mats[mi], loc=(fx, -0.052, fz), rot_deg=(0, rot_y, 0), bevel=0.002)
        make_sphere_part(f"BB_Pin_{idx}", (0.014, 0.014, 0.014), m_pin, loc=(fx, -0.060, fz + fh * 0.42))
    return _export_glb(PROPS_OUT / "sd_hcmue_bulletin_board.glb")


def build_baobab_fallen_leaves() -> float:
    """Cluster of 42 stylized golden-amber & olive fallen leaves scattered cleanly at Z=0.012m."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_gold = make_pbr_mat("SD_LeafGold", (0.76, 0.54, 0.14), rough=0.66)
    m_amber = make_pbr_mat("SD_LeafAmber", (0.68, 0.34, 0.12), rough=0.70)
    m_olive = make_pbr_mat("SD_LeafOlive", (0.36, 0.52, 0.18), rough=0.64)
    mats = [m_gold, m_amber, m_olive]

    rng = random.Random(1993)
    for i in range(42):
        ang = rng.uniform(0, math.tau)
        rad = rng.uniform(0.35, 3.2)
        lx = math.cos(ang) * rad
        ly = math.sin(ang) * rad
        sc = rng.uniform(0.065, 0.125)
        yaw = rng.uniform(0, 360)
        pitch = rng.uniform(-10, 10)
        make_sphere_part(
            f"Leaf_{i}",
            (sc, sc * 0.55, 0.008),
            mats[i % 3],
            loc=(lx, ly, 0.012),
            rot_deg=(pitch, 0, yaw),
            segs=10,
            rings=6,
        )
    return _export_glb(PROPS_OUT / "sd_baobab_fallen_leaves.glb")


def build_frontyard_planter_pot() -> float:
    """Stylized Saigon terracotta ceramic planter with lush multi-lobe ornamental bush (origin Z=0)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_pot = make_pbr_mat("SD_TerracottaPot", (0.66, 0.30, 0.18), rough=0.72)
    m_soil = make_pbr_mat("SD_Soil", (0.18, 0.12, 0.08), rough=0.92)
    m_leaf1 = make_pbr_mat("SD_BushDark", (0.16, 0.42, 0.20), rough=0.64)
    m_leaf2 = make_pbr_mat("SD_BushBright", (0.26, 0.56, 0.24), rough=0.60)
    m_flw = make_pbr_mat("SD_BougainPink", (0.78, 0.22, 0.46), rough=0.52)

    make_cyl_part("Pot_Base", 0.20, 0.28, 0.42, m_pot, loc=(0, 0, 0.21), segs=20)
    make_torus_part("Pot_Rim", 0.285, 0.032, m_pot, loc=(0, 0, 0.42))
    make_cyl_part("Pot_Soil", 0.25, 0.25, 0.04, m_soil, loc=(0, 0, 0.40), segs=18)

    lobes = [
        (0.0, 0.0, 0.66, 0.26, m_leaf1),
        (-0.15, -0.10, 0.58, 0.19, m_leaf2),
        (0.16, -0.08, 0.60, 0.20, m_leaf2),
        (0.04, 0.15, 0.62, 0.21, m_leaf1),
        (0.0, -0.02, 0.80, 0.18, m_leaf2),
    ]
    for i, (bx, by, bz, br, mat) in enumerate(lobes):
        make_sphere_part(f"Bush_Lobe_{i}", (br, br, br * 0.92), mat, loc=(bx, by, bz), segs=16, rings=10)
    for fi, (fx, fy, fz) in enumerate([(-0.18, -0.18, 0.66), (0.18, -0.16, 0.68), (0.02, -0.19, 0.80), (-0.08, 0.14, 0.74)]):
        make_sphere_part(f"Flower_{fi}", (0.045, 0.045, 0.038), m_flw, loc=(fx, fy, fz), segs=10, rings=8)
    return _export_glb(PROPS_OUT / "sd_frontyard_planter_pot.glb")


def main() -> None:
    res = {
        "sd_sanhb_ceiling_lamps": build_sanhb_ceiling_lamps(),
        "sd_study_clutter_pack": build_study_clutter_pack(),
        "sd_hcmue_bulletin_board": build_hcmue_bulletin_board(),
        "sd_baobab_fallen_leaves": build_baobab_fallen_leaves(),
        "sd_frontyard_planter_pot": build_frontyard_planter_pot(),
    }
    for k, kb in res.items():
        print(f"  [SET-DRESS GLB] {k}.glb -> {kb:.1f} KB", flush=True)
    print(f"[SET-DRESS V4 DONE] {len(res)} lived-in HCMUE props exported to {PROPS_OUT}", flush=True)


if __name__ == "__main__":
    main()
