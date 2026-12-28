#!/usr/bin/env python3
"""
VF Studio V3.5 — Episode 05 ("400 Cây Bút Bi Xanh") Custom 3D Prop Forge (Blender 5.2).
Strictly obeys V3.5 Watertight Bevel Rule (`geom=verts+edges`, `profile=0.5`, `recalc_face_normals`).

Exports into `assets/three_studio/props/`:
  - blue_pen_single.glb      (Iconic Vietnamese Thiên Long blue ballpoint pen with snapped clip!)
  - blue_pen_pile_10.glb     (10 blue pens clustered on desk)
  - blue_pen_pile_50.glb     (50 blue pens overflowing desk)
  - blue_pen_pile_400.glb    (400 blue pens dramatic mound across desk/floor!)
  - exam_stack_10.glb        (Tall stack of 10-point HCMUE exam papers with bold red-ink mark!)
  - varsity_jacket_folded.glb (Kevin's Red-and-Black Varsity Jacket neatly folded with warm sleeves!)
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[5]
OUT_DIR = REPO_ROOT / "assets" / "three_studio" / "props"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name: str, rgba: tuple[float, float, float, float], rough: float = 0.45, metal: float = 0.0, emit: tuple[float, float, float] | None = None, emit_str: float = 0.0) -> bpy.types.Material:
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit and emit_str > 0:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    return m


def make_bevel_box(name: str, size_xyz: tuple[float, float, float], mat: bpy.types.Material, loc=(0, 0, 0), rot_deg=(0, 0, 0), bevel: float = 0.015, segments: int = 2) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size_xyz
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    if bevel > 0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.verts) + list(bm.edges),
            offset=min(bevel, min(size_xyz) * 0.38),
            offset_type="OFFSET",
            segments=segments,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = Vector(loc)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _add_pen_to_bmesh(
    bm_barrel: bmesh.types.BMesh,
    bm_tip: bmesh.types.BMesh,
    bm_cap: bmesh.types.BMesh,
    xform: Matrix,
    scale: float = 1.0,
) -> None:
    """Append one crisp stylized Vietnamese Thiên Long blue ballpoint pen into 3 material BMesh buckets."""
    # Stylized scale (~0.24m long in hero hand so it's unmistakably readable on 9:16 mobile!)
    L = 0.24 * scale
    r = 0.0135 * scale

    def _cyl(bm: bmesh.types.BMesh, r1: float, r2: float, depth: float, z_off: float, segs: int = 6):
        ret = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth
        )
        m = xform @ Matrix.Translation((0.0, 0.0, z_off))
        bmesh.ops.transform(bm, matrix=m, verts=ret["verts"])

    # Hexagonal royal-blue barrel
    _cyl(bm_barrel, r, r, L * 0.72, 0.0, segs=6)
    # Chrome conical nib & ball tip at bottom (-Z)
    _cyl(bm_tip, r * 0.22, r * 0.96, L * 0.16, -L * 0.44, segs=10)
    # Iconic blue cap at top (+Z) with a signature SNAPPED/NOTCHED clip nub!
    _cyl(bm_cap, r * 1.15, r * 1.05, L * 0.24, L * 0.36, segs=8)
    # Snapped clip stub sticking slightly out on +X side of cap
    ret = bmesh.ops.create_cube(bm_cap, size=1.0)
    for v in ret["verts"]:
        v.co.x = v.co.x * (r * 0.65) + r * 1.35
        v.co.y = v.co.y * (r * 0.48)
        v.co.z = v.co.z * (L * 0.12) + L * 0.38
    bmesh.ops.transform(bm_cap, matrix=xform, verts=ret["verts"])


def _finish_pen_buckets(
    bm_barrel: bmesh.types.BMesh,
    bm_tip: bmesh.types.BMesh,
    bm_cap: bmesh.types.BMesh,
    m_barrel: bpy.types.Material,
    m_tip: bpy.types.Material,
    m_cap: bpy.types.Material,
) -> None:
    for nm, bm, mat in (
        ("PenBarrels", bm_barrel, m_barrel),
        ("PenTips", bm_tip, m_tip),
        ("PenCaps", bm_cap, m_cap),
    ):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f"{nm}_Mesh")
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        obj = bpy.data.objects.new(nm, me)
        obj.data.materials.append(mat)
        bpy.context.scene.collection.objects.link(obj)


def _export_glb(out_path: Path) -> None:
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        export_yup=True,
        export_materials="EXPORT",
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )
    kb = out_path.stat().st_size / 1024.0
    print(f"  [EP05 PROP] {out_path.name} -> {kb:.1f} KB", flush=True)


def build_single_blue_pen() -> None:
    clear_scene()
    m_barrel = make_mat("TL_BlueBarrel", (0.06, 0.34, 0.92, 1.0), rough=0.22, metal=0.10, emit=(0.04, 0.25, 0.85), emit_str=0.28)
    m_tip = make_mat("TL_ChromeTip", (0.86, 0.88, 0.92, 1.0), rough=0.18, metal=0.92)
    m_cap = make_mat("TL_BlueCap", (0.04, 0.22, 0.72, 1.0), rough=0.26, metal=0.05)

    bm_b, bm_t, bm_c = bmesh.new(), bmesh.new(), bmesh.new()
    # Slight angled grip orientation in Hand.R
    _add_pen_to_bmesh(bm_b, bm_t, bm_c, Matrix.Identity(4), scale=1.25)
    _finish_pen_buckets(bm_b, bm_t, bm_c, m_barrel, m_tip, m_cap)
    _export_glb(OUT_DIR / "blue_pen_single.glb")


def build_blue_pen_pile(count: int, spread_xy: tuple[float, float], mound_h: float, out_name: str, seed: int) -> None:
    clear_scene()
    m_barrel = make_mat("TL_BlueBarrel", (0.06, 0.34, 0.92, 1.0), rough=0.22, metal=0.10, emit=(0.05, 0.28, 0.90), emit_str=0.35)
    m_tip = make_mat("TL_ChromeTip", (0.86, 0.88, 0.92, 1.0), rough=0.18, metal=0.92)
    m_cap = make_mat("TL_BlueCap", (0.04, 0.22, 0.72, 1.0), rough=0.26, metal=0.05)

    bm_b, bm_t, bm_c = bmesh.new(), bmesh.new(), bmesh.new()
    rng = random.Random(seed)
    sx, sy = spread_xy

    for i in range(count):
        # Radial Gaussian-ish mound distribution so center stacks dramatically high!
        u = (i / max(1, count))
        r_norm = math.sqrt(rng.random())
        ang = rng.uniform(0, math.tau)
        px = math.cos(ang) * r_norm * sx
        py = math.sin(ang) * r_norm * sy
        # Height follows smooth mound dome + natural jumbled layering
        dome = max(0.0, 1.0 - r_norm * r_norm)
        pz = 0.018 + dome * mound_h * (0.25 + 0.75 * u) + rng.uniform(0.0, 0.025)
        # Pens lie mostly horizontal with chaotic crisscrossing tilt
        rx = math.radians(90.0 + rng.uniform(-22.0, 22.0) * (0.3 + dome))
        ry = math.radians(rng.uniform(-18.0, 18.0))
        rz = rng.uniform(0, math.tau)
        xf = Matrix.Translation((px, py, pz)) @ Euler((rx, ry, rz), "XYZ").to_matrix().to_4x4()
        _add_pen_to_bmesh(bm_b, bm_t, bm_c, xf, scale=0.95)

    _finish_pen_buckets(bm_b, bm_t, bm_c, m_barrel, m_tip, m_cap)
    _export_glb(OUT_DIR / out_name)


def build_exam_stack_10() -> None:
    clear_scene()
    m_paper = make_mat("ExamPaper", (0.86, 0.85, 0.80, 1.0), rough=0.72)
    m_red = make_mat("RedInk10", (0.88, 0.09, 0.12, 1.0), rough=0.35, emit=(0.85, 0.08, 0.10), emit_str=0.35)
    m_blue = make_mat("InkLines", (0.14, 0.24, 0.56, 1.0), rough=0.65)

    rng = random.Random(42)
    # 18 stacked slightly-skewed exam sheets
    for i in range(18):
        z = 0.008 + i * 0.014
        make_bevel_box(
            f"Sheet_{i}",
            (0.24, 0.32, 0.011),
            m_paper,
            loc=(rng.uniform(-0.012, 0.012), rng.uniform(-0.012, 0.012), z),
            rot_deg=(0, 0, rng.uniform(-8, 8)),
            bevel=0.002,
        )
    top_z = 0.008 + 18 * 0.014
    # Bold 3D red "10" badge on top exam sheet!
    # Digit "1"
    make_bevel_box("Mark_1", (0.018, 0.095, 0.006), m_red, loc=(-0.036, 0.055, top_z), bevel=0.002)
    # Digit "0" (4 crisp bars)
    make_bevel_box("Mark_0L", (0.016, 0.092, 0.006), m_red, loc=(0.010, 0.055, top_z), bevel=0.002)
    make_bevel_box("Mark_0R", (0.016, 0.092, 0.006), m_red, loc=(0.062, 0.055, top_z), bevel=0.002)
    make_bevel_box("Mark_0T", (0.066, 0.016, 0.006), m_red, loc=(0.036, 0.095, top_z), bevel=0.002)
    make_bevel_box("Mark_0B", (0.066, 0.016, 0.006), m_red, loc=(0.036, 0.015, top_z), bevel=0.002)
    # Blue text line stripes below the "10"
    for j in range(4):
        make_bevel_box(f"Line_{j}", (0.16, 0.008, 0.004), m_blue, loc=(0.0, -0.035 - j * 0.028, top_z), bevel=0.001)

    _export_glb(OUT_DIR / "exam_stack_10.glb")


def build_varsity_jacket_folded() -> None:
    clear_scene()
    m_black = make_mat("VarsityBlack", (0.10, 0.11, 0.14, 1.0), rough=0.62)
    m_red = make_mat("VarsityRed", (0.76, 0.10, 0.14, 1.0), rough=0.52, emit=(0.45, 0.04, 0.06), emit_str=0.14)
    m_cream = make_mat("VarsityCream", (0.84, 0.80, 0.72, 1.0), rough=0.58)
    m_gold = make_mat("VarsitySnap", (0.88, 0.72, 0.24, 1.0), rough=0.22, metal=0.88)

    # Neatly folded warm torso bundle
    make_bevel_box("JacketBody", (0.38, 0.30, 0.11), m_black, loc=(0.0, 0.0, 0.055), bevel=0.036, segments=3)
    # Signature red varsity sleeves folded cleanly across the front!
    make_bevel_box("SleeveL", (0.34, 0.10, 0.078), m_red, loc=(-0.03, 0.04, 0.125), rot_deg=(0, 4, 14), bevel=0.028, segments=3)
    make_bevel_box("SleeveR", (0.34, 0.10, 0.078), m_red, loc=(0.03, -0.04, 0.155), rot_deg=(0, -4, -12), bevel=0.028, segments=3)
    # Cream ribbed cuffs & collar trim
    make_bevel_box("CollarTrim", (0.20, 0.065, 0.055), m_cream, loc=(0.0, 0.135, 0.105), bevel=0.018, segments=2)
    make_bevel_box("CuffL", (0.055, 0.105, 0.082), m_cream, loc=(0.13, 0.075, 0.125), rot_deg=(0, 0, 14), bevel=0.015, segments=2)
    make_bevel_box("CuffR", (0.055, 0.105, 0.082), m_cream, loc=(-0.13, -0.075, 0.155), rot_deg=(0, 0, -12), bevel=0.015, segments=2)
    # 3 gold snap buttons along center placket
    for idx, py in enumerate((-0.07, 0.0, 0.07)):
        make_bevel_box(f"Snap_{idx}", (0.022, 0.022, 0.014), m_gold, loc=(0.0, py, 0.114), bevel=0.005, segments=2)

    _export_glb(OUT_DIR / "varsity_jacket_folded.glb")


def main() -> None:
    print("[EP05 ASSETS] Forging watertight 3D props in Blender 5.2...", flush=True)
    build_single_blue_pen()
    build_blue_pen_pile(10, (0.28, 0.22), 0.07, "blue_pen_pile_10.glb", seed=101)
    build_blue_pen_pile(50, (0.48, 0.36), 0.18, "blue_pen_pile_50.glb", seed=202)
    build_blue_pen_pile(400, (1.15, 0.85), 0.44, "blue_pen_pile_400.glb", seed=404)
    build_exam_stack_10()
    build_varsity_jacket_folded()
    print("[EP05 ASSETS] All 6 custom props exported cleanly!", flush=True)


if __name__ == "__main__":
    main()
