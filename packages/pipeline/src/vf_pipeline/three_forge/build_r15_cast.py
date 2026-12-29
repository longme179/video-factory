"""
VF Studio V4.2 Asset Forge — Organic Unified-Manifold Stylized Human Cast
(100% True Mixamo/CMU R15_TPose_21Bones Skeleton Compatible!)

Upgrades from V4.1 blocky R15 primitives -> True Pixar/Anime-Stylized Human Characters:
  - Single-piece watertight manifold Catmull-Clark Subsurf Upper Body (Neck -> Sloped
    Shoulders -> Seamless Armhole Bridge -> Continuous Deltoid/Bicep/Elbow/Forearm ->
    Sculpted Arched Palm + Fingers + Angled Thumb) — ZERO block seams & ZERO joint marbles!
  - Single-piece watertight manifold Subsurf Trousers (Waist -> Hips/Seat -> Manifold
    Crotch Fork -> Continuous Thigh/Knee/Calf/Hem) OR Organic Bare Legs + 36-Pleat
    Undulating A-Line Skirt!
  - Distinct anatomical Male vs Female silhouettes (sloped shoulders, tapered waist,
    soft bust/hip curve, slender limbs/hands).
  - Sculpted Stylized Human Head (oval cranium, soft tapered jawline & chin, cheekbones,
    delicate Pixar nose, C-shaped outer ears) + BVH-projected curved `FaceCanvas`
    (material `FaceCanvasMat`, clean [0..1] UVs) for 4-Layer 39-sprite live facial animation!
  - Multi-strand curved hair locks (Catmull-Rom swept ribbons + smooth nape shell) with
    hat-toggleable `{nm}_HairTop` & `{nm}_HairAhoge` SkinnedMeshes.
  - Smooth analytical cosine multi-bone Linear-Blend Skinning (normalized <= 4 bones/vert)
    verified across walk, sit, wave, idle, and dance clips in `actions_humanoid_v3.glb`.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from vf_pipeline.campus_studio.color_grading import (
    apply_filmic_eevee_settings,
    apply_filmic_lighting,
    clamp_character_albedo,
)

REPO_ROOT = Path(__file__).resolve().parents[5]
CAST_OUT = REPO_ROOT / "assets" / "three_studio" / "cast"
FACES_DIR = REPO_ROOT / "assets" / "campus_studio" / "faces"


# ---------------------------------------------------------------------------
# Helpers: AgX-Safe PBR Materials, Box-UVs & Smoothstep Math
# ---------------------------------------------------------------------------
def smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0 + 1e-9)))
    return t * t * (3.0 - 2.0 * t)


def make_pbr_mat(
    name: str,
    rgb: tuple[float, float, float],
    rough: float = 0.48,
    metal: float = 0.0,
    coat: float = 0.0,
    subsurface: float = 0.0,
) -> bpy.types.Material:
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    c = clamp_character_albedo(rgb, max_linear=0.78)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*c, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if subsurface > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.014
    return m


def make_face_canvas_mat(name: str = "FaceCanvasMat", preview_png: Path | None = None) -> bpy.types.Material:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.42
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.14
    if preview_png and preview_png.exists():
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(preview_png), check_existing=True)
        tex.extension = "CLIP"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.76, 0.62, 0.52, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def _apply_box_uvs(mesh: bpy.types.Mesh) -> None:
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        nx, ny, nz = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for loop in f.loops:
            co = loop.vert.co
            if nz >= nx and nz >= ny:
                loop[uv_layer].uv = (co.x, co.y)
            elif ny >= nx:
                loop[uv_layer].uv = (co.x, co.z)
            else:
                loop[uv_layer].uv = (co.y, co.z)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True


def _finalize_bmesh(
    name: str,
    bm: bmesh.types.BMesh,
    mats: list[bpy.types.Material],
    subsurf_levels: int = 0,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    for m in mats:
        obj.data.materials.append(m)
    bpy.context.scene.collection.objects.link(obj)
    if subsurf_levels > 0:
        sub = obj.modifiers.new("Subsurf", "SUBSURF")
        sub.levels = subsurf_levels
        sub.render_levels = subsurf_levels
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.modifier_apply(modifier="Subsurf")
        obj.select_set(False)
    _apply_box_uvs(obj.data)
    return obj


# ---------------------------------------------------------------------------
# Organic BMesh Primitives (Lofts, Tubes, Curved Ribbons, Bevel Details)
# ---------------------------------------------------------------------------
def loft_rings(
    bm: bmesh.types.BMesh,
    rings: list[list[tuple[float, float, float]]],
    cap_start: bool = True,
    cap_end: bool = True,
    mat_idx: int = 0,
    row_mats: list[int] | None = None,
) -> list[list[bmesh.types.BMVert]]:
    bm_rings = [[bm.verts.new(p) for p in ring] for ring in rings]
    n_seg = len(rings[0])
    for r in range(len(bm_rings) - 1):
        mi = row_mats[r] if row_mats is not None else mat_idx
        r0, r1 = bm_rings[r], bm_rings[r + 1]
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            f.material_index = mi
            f.smooth = True
    if cap_start:
        c = sum((v.co for v in bm_rings[0]), Vector()) / n_seg
        vc = bm.verts.new(c)
        mi0 = row_mats[0] if row_mats is not None else mat_idx
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            f = bm.faces.new((bm_rings[0][ni], bm_rings[0][i], vc))
            f.material_index = mi0
            f.smooth = True
    if cap_end:
        c = sum((v.co for v in bm_rings[-1]), Vector()) / n_seg
        vc = bm.verts.new(c)
        mi1 = row_mats[-1] if row_mats is not None else mat_idx
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            f = bm.faces.new((bm_rings[-1][i], bm_rings[-1][ni], vc))
            f.material_index = mi1
            f.smooth = True
    return bm_rings


def add_spline_tube(
    bm: bmesh.types.BMesh,
    pts_r: list[tuple[float, float, float, float]],
    mat_idx: int = 0,
    segs_c: int = 8,
    squash_z: float = 1.0,
    flip: bool = False,
) -> None:
    rings = []
    n = len(pts_r)
    for idx, (x, y, z, r) in enumerate(pts_r):
        p_c = Vector((x, y, z))
        if idx < n - 1:
            p_o = Vector(pts_r[idx + 1][:3])
            tang = (p_o - p_c).normalized()
        else:
            p_p = Vector(pts_r[idx - 1][:3])
            tang = (p_c - p_p).normalized()
        up_ref = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((0, 1, 0))
        side_v = tang.cross(up_ref).normalized()
        up_v = side_v.cross(tang).normalized()
        ring = [
            tuple(
                p_c
                + side_v * (math.cos(2.0 * math.pi * j / segs_c) * r)
                + up_v * (math.sin(2.0 * math.pi * j / segs_c) * r * squash_z)
            )
            for j in range(segs_c)
        ]
        if flip:
            ring.reverse()
        rings.append(ring)
    loft_rings(bm, rings, cap_start=True, cap_end=True, mat_idx=mat_idx)


def add_hair_lock(
    bm: bmesh.types.BMesh,
    ctrl_pts: list[tuple[float, float, float]],
    w0: float,
    t0: float,
    w1: float = 0.007,
    t1: float = 0.004,
    segs_u: int = 10,
    segs_c: int = 8,
    head_center: tuple[float, float, float] = (0.0, 0.0, 1.502),
    mat_idx: int = 0,
) -> None:
    rings, samples = [], []
    n_c = len(ctrl_pts)
    for s in range(segs_u + 1):
        u = s / float(segs_u)
        tf = u * (n_c - 1)
        idx = min(n_c - 2, int(tf))
        f = tf - idx
        p0 = Vector(ctrl_pts[max(0, idx - 1)])
        p1 = Vector(ctrl_pts[idx])
        p2 = Vector(ctrl_pts[min(n_c - 1, idx + 1)])
        p3 = Vector(ctrl_pts[min(n_c - 1, idx + 2)])
        f2, f3 = f * f, f * f * f
        pt = 0.5 * ((2.0 * p1) + (-p0 + p2) * f + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * f2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * f3)
        samples.append((pt, u))
    hc = Vector(head_center)
    for idx, (pt, u) in enumerate(samples):
        tang = (samples[idx + 1][0] - pt).normalized() if idx < len(samples) - 1 else (pt - samples[idx - 1][0]).normalized()
        out_n = pt - hc
        out_n = out_n - tang * out_n.dot(tang)
        out_n = out_n.normalized() if out_n.length > 1e-5 else Vector((0, 0, 1))
        side = tang.cross(out_n).normalized()
        env = math.sin(min(1.0, u * 1.25) * math.pi * 0.5) if u < 0.2 else (1.0 - smoothstep(0.45, 1.0, u))
        w = w1 + (w0 - w1) * max(0.0, env)
        th = t1 + (t0 - t1) * max(0.0, env)
        rings.append([
            tuple(pt + side * (math.cos(2.0 * math.pi * j / segs_c) * w) + out_n * (math.sin(2.0 * math.pi * j / segs_c) * th))
            for j in range(segs_c)
        ])
    loft_rings(bm, rings, cap_start=True, cap_end=True, mat_idx=mat_idx)


def add_bevel_box_bm(
    bm: bmesh.types.BMesh,
    size_xyz: tuple[float, float, float],
    loc: tuple[float, float, float],
    mat_idx: int,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.008,
    segments: int = 2,
    taper_top_xy: tuple[float, float] = (1.0, 1.0),
) -> None:
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    sx, sy, sz = size_xyz
    tx, ty = taper_top_xy
    for v in tmp.verts:
        k = 1.0 if v.co.z > 0 else 0.0
        v.co.x *= sx * (tx if k else 1.0)
        v.co.y *= sy * (ty if k else 1.0)
        v.co.z *= sz
    if bevel > 0.0:
        bmesh.ops.bevel(
            tmp,
            geom=list(tmp.verts) + list(tmp.edges),
            offset=min(bevel, min(size_xyz) * 0.40),
            offset_type="OFFSET",
            segments=segments,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    mat_xform = (
        Matrix.Translation(loc)
        @ Matrix.Rotation(math.radians(rot_deg[2]), 4, "Z")
        @ Matrix.Rotation(math.radians(rot_deg[1]), 4, "Y")
        @ Matrix.Rotation(math.radians(rot_deg[0]), 4, "X")
    )
    bmesh.ops.transform(tmp, matrix=mat_xform, verts=tmp.verts)
    vmap = {}
    for v in tmp.verts:
        vmap[v] = bm.verts.new(v.co)
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.material_index = mat_idx
        nf.smooth = True
    tmp.free()


def add_sphere_bm(
    bm: bmesh.types.BMesh,
    radius_xyz: tuple[float, float, float],
    loc: tuple[float, float, float],
    mat_idx: int,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    segs: int = 16,
    rings: int = 10,
) -> None:
    tmp = bmesh.new()
    bmesh.ops.create_uvsphere(tmp, u_segments=segs, v_segments=rings, radius=1.0)
    rx, ry, rz = radius_xyz
    for v in tmp.verts:
        v.co.x *= rx
        v.co.y *= ry
        v.co.z *= rz
    mat_xform = (
        Matrix.Translation(loc)
        @ Matrix.Rotation(math.radians(rot_deg[2]), 4, "Z")
        @ Matrix.Rotation(math.radians(rot_deg[1]), 4, "Y")
        @ Matrix.Rotation(math.radians(rot_deg[0]), 4, "X")
    )
    bmesh.ops.transform(tmp, matrix=mat_xform, verts=tmp.verts)
    vmap = {v: bm.verts.new(v.co) for v in tmp.verts}
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.material_index = mat_idx
        nf.smooth = True
    tmp.free()


def add_torus_bm(
    bm: bmesh.types.BMesh,
    major_r: float,
    minor_r: float,
    loc: tuple[float, float, float],
    mat_idx: int,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    maj_s: int = 24,
    min_s: int = 8,
) -> None:
    mat_xform = (
        Matrix.Translation(loc)
        @ Matrix.Rotation(math.radians(rot_deg[2]), 4, "Z")
        @ Matrix.Rotation(math.radians(rot_deg[1]), 4, "Y")
        @ Matrix.Rotation(math.radians(rot_deg[0]), 4, "X")
    )
    rings = []
    for i in range(maj_s + 1):
        a = 2.0 * math.pi * (i % maj_s) / maj_s
        ca, sa = math.cos(a), math.sin(a)
        c_pt = Vector((ca * major_r, sa * major_r, 0.0))
        r_dir = Vector((ca, sa, 0.0))
        z_dir = Vector((0.0, 0.0, 1.0))
        ring = []
        for j in range(min_s):
            b = 2.0 * math.pi * j / min_s
            pt = mat_xform @ (c_pt + r_dir * (math.cos(b) * minor_r) + z_dir * (math.sin(b) * minor_r))
            ring.append(tuple(pt))
        rings.append(ring)
    loft_rings(bm, rings, cap_start=False, cap_end=False, mat_idx=mat_idx)


# ---------------------------------------------------------------------------
# True T-Pose 20-Bone Mixamo/CMU-Compatible Armature (EXACT V3/V4 Contract!)
# ---------------------------------------------------------------------------
def build_tpose_armature(name: str = "R15_Armature") -> bpy.types.Object:
    arm_data = bpy.data.armatures.new(f"{name}_Data")
    arm_obj = bpy.data.objects.new(name, arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def _b(bn: str, h: tuple[float, float, float], t: tuple[float, float, float], parent: str | None = None):
        b = eb.new(bn)
        b.head = Vector(h)
        b.tail = Vector(t)
        if parent:
            b.parent = eb[parent]
        return b

    _b("Root", (0.0, 0.0, 0.00), (0.0, 0.0, 0.14), None)
    _b("Hips", (0.0, 0.0, 0.78), (0.0, 0.0, 0.91), "Root")
    _b("Spine", (0.0, 0.0, 0.91), (0.0, 0.0, 1.07), "Hips")
    _b("Chest", (0.0, 0.0, 1.07), (0.0, 0.0, 1.25), "Spine")
    _b("Neck", (0.0, 0.0, 1.25), (0.0, 0.0, 1.33), "Chest")
    _b("Head", (0.0, 0.0, 1.33), (0.0, 0.0, 1.67), "Neck")

    _b("Shoulder.L", (0.08, 0.0, 1.20), (0.21, 0.0, 1.20), "Chest")
    _b("UpperArm.L", (0.21, 0.0, 1.20), (0.45, 0.0, 1.20), "Shoulder.L")
    _b("Forearm.L", (0.45, 0.0, 1.20), (0.67, 0.0, 1.20), "UpperArm.L")
    _b("Hand.L", (0.67, 0.0, 1.20), (0.78, 0.0, 1.20), "Forearm.L")

    _b("Shoulder.R", (-0.08, 0.0, 1.20), (-0.21, 0.0, 1.20), "Chest")
    _b("UpperArm.R", (-0.21, 0.0, 1.20), (-0.45, 0.0, 1.20), "Shoulder.R")
    _b("Forearm.R", (-0.45, 0.0, 1.20), (-0.67, 0.0, 1.20), "UpperArm.R")
    _b("Hand.R", (-0.67, 0.0, 1.20), (-0.78, 0.0, 1.20), "Forearm.R")

    _b("Thigh.L", (0.115, 0.0, 0.78), (0.115, -0.012, 0.42), "Hips")
    _b("Shin.L", (0.115, -0.012, 0.42), (0.115, 0.0, 0.09), "Thigh.L")
    _b("Foot.L", (0.115, 0.0, 0.09), (0.115, -0.15, 0.02), "Shin.L")

    _b("Thigh.R", (-0.115, 0.0, 0.78), (-0.115, -0.012, 0.42), "Hips")
    _b("Shin.R", (-0.115, -0.012, 0.42), (-0.115, 0.0, 0.09), "Thigh.R")
    _b("Foot.R", (-0.115, 0.0, 0.09), (-0.115, -0.15, 0.02), "Shin.R")

    for bn in ("Thigh.L", "Shin.L", "Foot.L", "Thigh.R", "Shin.R", "Foot.R"):
        eb[bn].roll = 0.0

    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
    return arm_obj


# ---------------------------------------------------------------------------
# Smooth Analytical Multi-Bone Linear-Blend Skinning
# ---------------------------------------------------------------------------
def assign_smooth_humanoid_weights(
    mesh_obj: bpy.types.Object,
    arm_obj: bpy.types.Object,
    mode: str = "body",
) -> None:
    """
    Smoothly skins organic continuous geometry to R15_TPose_21Bones:
      - mode="body": full torso/neck/arms/hands/hips/legs/feet smooth transitions
      - mode="head": 100% Head bone (FaceCanvas, HairTop, HairAhoge)
      - mode="skirt": Hips + gentle Thigh.L/R sway falloff so pleated skirts & Ao Dai
        panels drape organically over walking/sitting legs!
      - mode="upper_detail": Chest/Spine/Neck/Hips transitions (backpacks, lapels, ties, pockets)
    """
    for b in arm_obj.data.bones:
        if b.name not in mesh_obj.vertex_groups:
            mesh_obj.vertex_groups.new(name=b.name)
    vgs = {vg.name: vg for vg in mesh_obj.vertex_groups}

    for v in mesh_obj.data.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        w: dict[str, float] = {}

        if mode == "head":
            w["Head"] = 1.0
        elif mode == "skirt":
            # Smooth hip-to-thigh fabric follow (allows seated/walking legs to push skirt gently!)
            t_low = smoothstep(0.84, 0.56, z)
            side = "L" if x >= 0 else "R"
            lat = smoothstep(0.015, 0.120, abs(x))
            wt = 0.42 * t_low * lat
            w["Hips"] = 1.0 - wt
            if wt > 1e-4:
                w[f"Thigh.{side}"] = wt
        elif mode == "upper_detail":
            if z < 0.87:
                w["Hips"] = 1.0
            elif z < 0.96:
                t = smoothstep(0.87, 0.96, z)
                w["Hips"], w["Spine"] = 1.0 - t, t
            elif z < 1.03:
                w["Spine"] = 1.0
            elif z < 1.11:
                t = smoothstep(1.03, 1.11, z)
                w["Spine"], w["Chest"] = 1.0 - t, t
            else:
                w["Chest"] = 1.0
        elif abs(x) > 0.160 and z > 1.06:
            # Continuous Arm -> Hand chain
            side = "L" if x > 0 else "R"
            ax = abs(x)
            if ax < 0.245:
                t = smoothstep(0.160, 0.245, ax)
                w["Chest"] = (1.0 - t) * 0.55
                w[f"Shoulder.{side}"] = (1.0 - t) * 0.45 + t * 0.30
                w[f"UpperArm.{side}"] = t * 0.70
            elif ax < 0.42:
                t = smoothstep(0.21, 0.29, ax)
                w[f"Shoulder.{side}"] = (1.0 - t) * 0.30
                w[f"UpperArm.{side}"] = 1.0 - (1.0 - t) * 0.30
            elif ax < 0.49:
                t = smoothstep(0.42, 0.49, ax)
                w[f"UpperArm.{side}"] = 1.0 - t
                w[f"Forearm.{side}"] = t
            elif ax < 0.648:
                w[f"Forearm.{side}"] = 1.0
            elif ax < 0.695:
                t = smoothstep(0.648, 0.695, ax)
                w[f"Forearm.{side}"] = 1.0 - t
                w[f"Hand.{side}"] = t
            else:
                w[f"Hand.{side}"] = 1.0
        elif z < 0.790:
            # Continuous Pelvis -> Thigh -> Knee -> Shin -> Foot chain
            side = "L" if x >= 0 else "R"
            if z > 0.680:
                t_z = smoothstep(0.790, 0.680, z)
                t_lat = smoothstep(0.015, 0.080, abs(x))
                wt = t_z * t_lat
                w["Hips"] = 1.0 - wt
                w[f"Thigh.{side}"] = wt
            elif z > 0.465:
                w[f"Thigh.{side}"] = 1.0
            elif z > 0.375:
                t = smoothstep(0.465, 0.375, z)
                w[f"Thigh.{side}"] = 1.0 - t
                w[f"Shin.{side}"] = t
            elif z > 0.115:
                w[f"Shin.{side}"] = 1.0
            elif z > 0.082:
                t = smoothstep(0.115, 0.082, z)
                w[f"Shin.{side}"] = 1.0 - t
                w[f"Foot.{side}"] = t
            else:
                w[f"Foot.{side}"] = 1.0
        else:
            # Torso -> Neck -> Head chain
            if z < 0.87:
                w["Hips"] = 1.0
            elif z < 0.96:
                t = smoothstep(0.87, 0.96, z)
                w["Hips"], w["Spine"] = 1.0 - t, t
            elif z < 1.03:
                w["Spine"] = 1.0
            elif z < 1.12:
                t = smoothstep(1.03, 1.12, z)
                w["Spine"], w["Chest"] = 1.0 - t, t
            elif z < 1.245:
                w["Chest"] = 1.0
            elif z < 1.295:
                t = smoothstep(1.245, 1.295, z)
                w["Chest"], w["Neck"] = 1.0 - t, t
            elif z < 1.355:
                t = smoothstep(1.295, 1.355, z)
                w["Neck"], w["Head"] = 1.0 - t, t
            else:
                w["Head"] = 1.0

        tot = sum(w.values()) or 1.0
        for bn, val in w.items():
            if val > 1e-4:
                vgs[bn].add([v.index], val / tot, "REPLACE")


def _join_skinned_meshes(arm_obj: bpy.types.Object, objs: list[bpy.types.Object], out_name: str) -> bpy.types.Object:
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = objs[0]
    for o in objs:
        o.select_set(True)
    if len(objs) > 1:
        bpy.ops.object.join()
    merged = bpy.context.active_object
    merged.name = out_name
    merged.parent = arm_obj
    mod = merged.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm_obj
    return merged


# ---------------------------------------------------------------------------
# 15 Authentic Stylized Humanoid Cast Specifications (Original 5 + 10 HCMUE)
# ---------------------------------------------------------------------------
CAST_SPECS: dict[str, dict[str, Any]] = {
    "leo": {
        "name": "Leo",
        "female": False,
        "skin": (0.76, 0.60, 0.49),
        "hair": (0.12, 0.14, 0.24),
        "top": (0.15, 0.57, 0.51),
        "top_rib": (0.11, 0.46, 0.41),
        "top_accent": (0.78, 0.76, 0.70),
        "bottom": (0.14, 0.18, 0.28),
        "shoe": (0.14, 0.52, 0.48),
        "style": "hoodie_backpack",
        "glasses": "round_gold",
        "hair_style": "wavy_tuft",
        "eye_palette": "teal",
        "preview_face": "minh_happy.png",
    },
    "marcus": {
        "name": "Marcus",
        "female": False,
        "skin": (0.73, 0.56, 0.44),
        "hair": (0.09, 0.09, 0.12),
        "top": (0.11, 0.12, 0.16),
        "top_rib": (0.64, 0.14, 0.18),
        "top_accent": (0.68, 0.14, 0.18),
        "sleeve": (0.73, 0.72, 0.69),
        "bottom": (0.12, 0.13, 0.16),
        "shoe": (0.68, 0.14, 0.18),
        "style": "varsity_jacket",
        "glasses": "none",
        "hair_style": "swept_pomp",
        "eye_palette": "amber",
        "preview_face": "khai_smirk.png",
    },
    "maya": {
        "name": "Maya",
        "female": True,
        "skin": (0.77, 0.62, 0.52),
        "hair": (0.42, 0.23, 0.13),
        "top": (0.76, 0.56, 0.15),
        "top_rib": (0.66, 0.46, 0.11),
        "top_accent": (0.78, 0.77, 0.75),
        "bottom": (0.15, 0.20, 0.34),
        "shoe": (0.28, 0.16, 0.11),
        "style": "sweater_skirt",
        "glasses": "none",
        "hair_style": "layered_bob",
        "eye_palette": "warm_brown",
        "preview_face": "linh_cheerful.png",
    },
    "mr_cole": {
        "name": "MrCole",
        "female": False,
        "skin": (0.74, 0.58, 0.48),
        "hair": (0.58, 0.60, 0.65),
        "top": (0.76, 0.77, 0.78),
        "top_rib": (0.20, 0.22, 0.28),
        "top_accent": (0.68, 0.12, 0.14),
        "jacket": (0.20, 0.22, 0.28),
        "sleeve": (0.20, 0.22, 0.28),
        "bottom": (0.18, 0.20, 0.25),
        "shoe": (0.12, 0.10, 0.09),
        "style": "principal_blazer",
        "glasses": "rect_silver",
        "hair_style": "neat_part",
        "eye_palette": "steel",
        "preview_face": "hung_strict.png",
    },
    "chef_sam": {
        "name": "ChefSam",
        "female": False,
        "skin": (0.72, 0.54, 0.42),
        "hair": (0.22, 0.16, 0.13),
        "top": (0.76, 0.76, 0.74),
        "top_rib": (0.70, 0.70, 0.68),
        "top_accent": (0.70, 0.16, 0.16),
        "bottom": (0.16, 0.18, 0.22),
        "shoe": (0.14, 0.12, 0.12),
        "style": "chef_apron",
        "glasses": "none",
        "hair_style": "chef_cap",
        "eye_palette": "gold",
        "preview_face": "chu_nam_warm.png",
    },
    "sv_pe_male": {
        "name": "SvPeMale",
        "female": False,
        "skin": (0.75, 0.59, 0.48),
        "hair": (0.09, 0.10, 0.13),
        "top": (0.14, 0.34, 0.72),
        "top_rib": (0.76, 0.77, 0.78),
        "top_accent": (0.76, 0.77, 0.78),
        "sleeve": (0.16, 0.36, 0.74),
        "bottom": (0.11, 0.15, 0.26),
        "shoe": (0.74, 0.75, 0.76),
        "style": "hcmue_pe",
        "short_sleeves": True,
        "glasses": "none",
        "hair_style": "short_neat",
        "eye_palette": "warm_brown",
        "preview_face": "minh_happy.png",
    },
    "sv_pe_female": {
        "name": "SvPeFemale",
        "female": True,
        "skin": (0.77, 0.62, 0.52),
        "hair": (0.12, 0.10, 0.12),
        "top": (0.15, 0.36, 0.74),
        "top_rib": (0.76, 0.77, 0.78),
        "top_accent": (0.76, 0.77, 0.78),
        "sleeve": (0.17, 0.38, 0.76),
        "bottom": (0.11, 0.15, 0.26),
        "shoe": (0.75, 0.76, 0.77),
        "style": "hcmue_pe",
        "short_sleeves": True,
        "glasses": "none",
        "hair_style": "high_ponytail",
        "eye_palette": "warm_brown",
        "preview_face": "linh_cheerful.png",
    },
    "sv_aodai": {
        "name": "SvAoDai",
        "female": True,
        "skin": (0.78, 0.64, 0.54),
        "hair": (0.08, 0.08, 0.10),
        "top": (0.77, 0.77, 0.76),
        "top_rib": (0.77, 0.77, 0.76),
        "top_accent": (0.58, 0.70, 0.80),
        "sleeve": (0.77, 0.77, 0.76),
        "bottom": (0.13, 0.17, 0.30),
        "shoe": (0.16, 0.14, 0.16),
        "style": "ao_dai",
        "glasses": "none",
        "hair_style": "long_straight",
        "eye_palette": "warm_brown",
        "preview_face": "linh_cheerful.png",
    },
    "sv_shirt_male": {
        "name": "SvShirtMale",
        "female": False,
        "skin": (0.75, 0.60, 0.49),
        "hair": (0.11, 0.10, 0.12),
        "top": (0.76, 0.77, 0.78),
        "top_rib": (0.12, 0.13, 0.16),
        "top_accent": (0.52, 0.60, 0.70),
        "sleeve": (0.76, 0.77, 0.78),
        "bottom": (0.14, 0.15, 0.19),
        "shoe": (0.16, 0.22, 0.34),
        "style": "shirt_backpack",
        "glasses": "rect_silver",
        "hair_style": "clean_swept",
        "eye_palette": "steel",
        "preview_face": "minh_happy.png",
    },
    "sv_pastel_female": {
        "name": "SvPastelFemale",
        "female": True,
        "skin": (0.77, 0.63, 0.53),
        "hair": (0.24, 0.15, 0.11),
        "top": (0.76, 0.56, 0.66),
        "top_rib": (0.68, 0.48, 0.58),
        "top_accent": (0.77, 0.76, 0.74),
        "sleeve": (0.76, 0.56, 0.66),
        "bottom": (0.14, 0.18, 0.32),
        "shoe": (0.70, 0.50, 0.56),
        "style": "cardigan_skirt_tote",
        "glasses": "none",
        "hair_style": "layered_bob",
        "eye_palette": "warm_brown",
        "preview_face": "linh_cheerful.png",
    },
    "sv_club_polo": {
        "name": "SvClubPolo",
        "female": False,
        "skin": (0.74, 0.58, 0.46),
        "hair": (0.14, 0.11, 0.10),
        "top": (0.12, 0.20, 0.44),
        "top_rib": (0.12, 0.20, 0.44),
        "top_accent": (0.78, 0.62, 0.18),
        "sleeve": (0.12, 0.20, 0.44),
        "bottom": (0.62, 0.52, 0.36),
        "shoe": (0.20, 0.26, 0.38),
        "style": "club_polo",
        "short_sleeves": True,
        "glasses": "round_gold",
        "hair_style": "wavy_tuft",
        "eye_palette": "amber",
        "preview_face": "khai_smirk.png",
    },
    "guard_bac": {
        "name": "GuardBac",
        "female": False,
        "skin": (0.69, 0.53, 0.42),
        "hair": (0.36, 0.37, 0.40),
        "top": (0.48, 0.66, 0.78),
        "top_rib": (0.10, 0.14, 0.26),
        "top_accent": (0.10, 0.14, 0.26),
        "sleeve": (0.48, 0.66, 0.78),
        "bottom": (0.10, 0.14, 0.26),
        "shoe": (0.09, 0.09, 0.10),
        "style": "security_guard",
        "short_sleeves": True,
        "glasses": "none",
        "hair_style": "guard_kepi",
        "eye_palette": "steel",
        "preview_face": "chu_nam_warm.png",
    },
    "lecturer_ms_lan": {
        "name": "LecturerMsLan",
        "female": True,
        "skin": (0.76, 0.61, 0.51),
        "hair": (0.15, 0.10, 0.09),
        "top": (0.12, 0.48, 0.46),
        "top_rib": (0.12, 0.48, 0.46),
        "top_accent": (0.76, 0.66, 0.38),
        "sleeve": (0.12, 0.48, 0.46),
        "bottom": (0.13, 0.15, 0.22),
        "shoe": (0.12, 0.14, 0.16),
        "style": "lecturer_jade",
        "glasses": "rect_silver",
        "hair_style": "refined_bun",
        "eye_palette": "warm_brown",
        "preview_face": "linh_cheerful.png",
    },
    "canteen_co": {
        "name": "CanteenCo",
        "female": True,
        "skin": (0.73, 0.57, 0.45),
        "hair": (0.16, 0.12, 0.10),
        "top": (0.77, 0.71, 0.60),
        "top_rib": (0.62, 0.14, 0.18),
        "top_accent": (0.62, 0.14, 0.18),
        "sleeve": (0.77, 0.71, 0.60),
        "bottom": (0.16, 0.16, 0.20),
        "shoe": (0.15, 0.13, 0.12),
        "style": "canteen_apron",
        "short_sleeves": True,
        "glasses": "none",
        "hair_style": "refined_bun",
        "eye_palette": "gold",
        "preview_face": "chu_nam_warm.png",
    },
    "thth_student": {
        "name": "ThthStudent",
        "female": True,
        "skin": (0.77, 0.62, 0.52),
        "hair": (0.09, 0.09, 0.12),
        "top": (0.77, 0.77, 0.78),
        "top_rib": (0.12, 0.20, 0.44),
        "top_accent": (0.12, 0.20, 0.44),
        "sleeve": (0.77, 0.77, 0.78),
        "bottom": (0.12, 0.16, 0.30),
        "shoe": (0.74, 0.75, 0.77),
        "style": "thth_uniform",
        "short_sleeves": True,
        "glasses": "none",
        "hair_style": "short_bob_thth",
        "eye_palette": "teal",
        "preview_face": "linh_cheerful.png",
    },
}


# ---------------------------------------------------------------------------
# 1. Unified Manifold Upper Body (Torso + Neck + Continuous Arms + Sculpted Hands)
# ---------------------------------------------------------------------------
def _build_unified_upper(
    name: str,
    mats: list[bpy.types.Material],
    female: bool,
    short_sleeves: bool,
    style: str,
) -> bpy.types.Object:
    """
    Material slots:
      0 = skin, 1 = top, 2 = top_rib (hem/cuff/belt), 3 = sleeve, 4 = accent
    """
    bm = bmesh.new()
    is_tucked = style in ("shirt_backpack", "security_guard", "thth_uniform", "club_polo", "hcmue_pe")
    hem_mat = 2 if (style in ("hoodie_backpack", "varsity_jacket", "sweater_skirt", "cardigan_skirt_tote") or is_tucked) else 1
    slv_cuff_mat = 2 if style in ("hoodie_backpack", "varsity_jacket", "hcmue_pe", "club_polo", "thth_uniform") else 3
    if style == "principal_blazer":
        torso_mat = 1  # shirt core visible at center; blazer overlay hugs cleanly outside
    else:
        torso_mat = 1

    if female:
        rows = [
            (0.835, 0.142, 0.094,  0.002, hem_mat),
            (0.872, 0.146, 0.098,  0.002, torso_mat),
            (0.930, 0.130, 0.088,  0.000, torso_mat),  # sculpted natural waist
            (1.000, 0.138, 0.095, -0.004, torso_mat),
            (1.075, 0.150, 0.112, -0.013, torso_mat),  # soft feminine bust contour
            (1.135, 0.156, 0.104, -0.006, torso_mat),  # ARMHOLE ROW 0
            (1.198, 0.162, 0.096,  0.000, torso_mat),  # ARMHOLE ROW 1
            (1.250, 0.148, 0.086,  0.002, torso_mat),  # ARMHOLE ROW 2
            (1.276, 0.084, 0.070,  0.004, 0),
            (1.298, 0.055, 0.054,  0.002, 0),
            (1.345, 0.053, 0.053,  0.000, 0),
            (1.395, 0.064, 0.064,  0.000, 0),
        ]
    else:
        rows = [
            (0.822, 0.156, 0.104,  0.002, hem_mat),
            (0.865, 0.162, 0.108,  0.002, torso_mat),
            (0.935, 0.156, 0.105,  0.000, torso_mat),
            (1.010, 0.160, 0.109, -0.003, torso_mat),
            (1.078, 0.170, 0.115, -0.006, torso_mat),
            (1.135, 0.176, 0.111, -0.004, torso_mat),  # ARMHOLE ROW 0
            (1.200, 0.182, 0.104,  0.000, torso_mat),  # ARMHOLE ROW 1
            (1.254, 0.164, 0.093,  0.002, torso_mat),  # ARMHOLE ROW 2
            (1.278, 0.092, 0.078,  0.004, 0),
            (1.300, 0.060, 0.058,  0.002, 0),
            (1.345, 0.057, 0.056,  0.000, 0),
            (1.395, 0.068, 0.068,  0.000, 0),
        ]

    n_seg = 12
    ring_angs = [math.radians(a) for a in (0, 32, 62, 90, 118, 148, 180, 212, 242, 270, 298, 328)]
    v_grid = []
    for z, rx, ry, dy, _ in rows:
        ring = []
        for ang in ring_angs:
            ca, sa = math.cos(ang), math.sin(ang)
            px = math.copysign(abs(ca) ** 0.93, ca) * rx
            py = dy + math.copysign(abs(sa) ** 0.93, sa) * ry
            ring.append(bm.verts.new((px, py, z)))
        v_grid.append(ring)

    for r in range(len(rows) - 1):
        mi = rows[r][4]
        for c in range(n_seg):
            nc = (c + 1) % n_seg
            if r in (5, 6) and c in (11, 0, 5, 6):
                continue
            f = bm.faces.new((v_grid[r][c], v_grid[r][nc], v_grid[r + 1][nc], v_grid[r + 1][c]))
            f.material_index = mi
            f.smooth = True

    bm.verts.remove(v_grid[6][0])
    bm.verts.remove(v_grid[6][6])

    # Recessed hem thickness + cap
    hem_in = [bm.verts.new((v.co.x * 0.88, v.co.y * 0.88, rows[0][0] + 0.014)) for v in v_grid[0]]
    for c in range(n_seg):
        nc = (c + 1) % n_seg
        f = bm.faces.new((v_grid[0][nc], v_grid[0][c], hem_in[c], hem_in[nc]))
        f.material_index = hem_mat
        f.smooth = True
    c_bot = bm.verts.new((0.0, 0.0, rows[0][0] + 0.018))
    c_top = bm.verts.new((0.0, 0.0, rows[-1][0]))
    for c in range(n_seg):
        nc = (c + 1) % n_seg
        f1 = bm.faces.new((hem_in[nc], hem_in[c], c_bot))
        f1.material_index = hem_mat
        f1.smooth = True
        f2 = bm.faces.new((v_grid[-1][c], v_grid[-1][nc], c_top))
        f2.material_index = 0
        f2.smooth = True

    arm_angs = [math.radians(a) for a in (-135, -90, -45, 0, 45, 90, 135, 180)]
    s = 0.85 if female else 1.0

    if short_sleeves:
        arm_sections = [
            (0.215, 0.066 * s, 0.066 * s,  0.002, 3),
            (0.275, 0.058 * s, 0.059 * s,  0.000, 3),
            (0.340, 0.057 * s, 0.058 * s, -0.001, 3),  # short sleeve opening
            (0.365, 0.059 * s, 0.060 * s, -0.001, slv_cuff_mat),  # sleeve hem band
            (0.370, 0.044 * s, 0.045 * s, -0.001, 0),  # organic bare upper arm emerging cleanly!
            (0.425, 0.043 * s, 0.044 * s, -0.001, 0),
            (0.455, 0.042 * s, 0.043 * s,  0.000, 0),  # elbow
            (0.485, 0.043 * s, 0.044 * s,  0.000, 0),
            (0.555, 0.040 * s, 0.041 * s,  0.001, 0),  # bare forearm
            (0.625, 0.035 * s, 0.034 * s,  0.000, 0),
            (0.672, 0.031 * s, 0.028 * s,  0.000, 0),  # slim wrist
            (0.710, 0.043 * s, 0.022 * s, -0.003, 0),  # arched palm
            (0.738, 0.042 * s, 0.018 * s, -0.005, 0),  # knuckles
            (0.766, 0.034 * s, 0.014 * s, -0.012, 0),  # mid fingers
            (0.788, 0.021 * s, 0.010 * s, -0.021, 0),  # fingertips
        ]
    else:
        arm_sections = [
            (0.215, 0.067 * s, 0.067 * s,  0.002, 3),
            (0.275, 0.057 * s, 0.059 * s,  0.000, 3),
            (0.355, 0.053 * s, 0.055 * s, -0.002, 3),
            (0.425, 0.049 * s, 0.050 * s, -0.001, 3),
            (0.455, 0.048 * s, 0.049 * s,  0.000, 3),  # elbow
            (0.485, 0.049 * s, 0.050 * s,  0.000, 3),
            (0.555, 0.046 * s, 0.047 * s,  0.001, 3),
            (0.625, 0.042 * s, 0.043 * s,  0.000, 3),
            (0.636, 0.045 * s, 0.045 * s,  0.000, slv_cuff_mat),
            (0.665, 0.041 * s, 0.041 * s,  0.000, slv_cuff_mat),
            (0.668, 0.031 * s, 0.028 * s,  0.000, 0),  # wrist inset
            (0.686, 0.033 * s, 0.026 * s,  0.000, 0),
            (0.712, 0.043 * s, 0.022 * s, -0.003, 0),  # palm
            (0.738, 0.042 * s, 0.018 * s, -0.005, 0),  # knuckles
            (0.766, 0.034 * s, 0.014 * s, -0.012, 0),  # fingers
            (0.788, 0.021 * s, 0.010 * s, -0.021, 0),  # fingertips
        ]

    left_loop = [
        v_grid[5][11], v_grid[5][0], v_grid[5][1], v_grid[6][1],
        v_grid[7][1], v_grid[7][0], v_grid[7][11], v_grid[6][11],
    ]
    right_loop = [
        v_grid[5][7], v_grid[5][6], v_grid[5][5], v_grid[6][5],
        v_grid[7][5], v_grid[7][6], v_grid[7][7], v_grid[6][7],
    ]

    for sx, start_loop in ((1.0, left_loop), (-1.0, right_loop)):
        prev = start_loop
        for ax, ry, rz, dz, mi in arm_sections:
            cur = [bm.verts.new((sx * ax, math.cos(a) * ry, 1.200 + dz + math.sin(a) * rz)) for a in arm_angs]
            for i in range(8):
                ni = (i + 1) % 8
                f = bm.faces.new((prev[i], prev[ni], cur[ni], cur[i]) if sx > 0 else (prev[ni], prev[i], cur[i], cur[ni]))
                f.material_index = mi
                f.smooth = True
            prev = cur
        tip = bm.verts.new((sx * 0.795, -0.002, 1.175))
        for i in range(8):
            ni = (i + 1) % 8
            f = bm.faces.new((prev[i], prev[ni], tip) if sx > 0 else (prev[ni], prev[i], tip))
            f.material_index = 0
            f.smooth = True

        # Organic sculpted thumb curving naturally from palm base
        add_spline_tube(
            bm,
            [
                (sx * 0.692, -0.021 * s, 1.196, 0.0145 * s),
                (sx * 0.712, -0.041 * s, 1.189, 0.0125 * s),
                (sx * 0.732, -0.053 * s, 1.183, 0.0105 * s),
                (sx * 0.745, -0.057 * s, 1.179, 0.0075 * s),
            ],
            mat_idx=0,
            segs_c=8,
            squash_z=0.88,
            flip=(sx < 0),
        )

    return _finalize_bmesh(name, bm, mats, subsurf_levels=1)


# ---------------------------------------------------------------------------
# 2. Unified Manifold Lower Body (Trousers OR Organic Bare Legs + Socks)
# ---------------------------------------------------------------------------
def _build_unified_lower(
    name: str,
    mats: list[bpy.types.Material],
    female: bool,
    style: str,
) -> bpy.types.Object:
    """
    Material slots: 0 = skin, 1 = bottom (trousers/brief), 2 = sock, 3 = accent
    """
    bm = bmesh.new()
    is_skirted = style in ("sweater_skirt", "cardigan_skirt_tote", "thth_uniform")
    is_wide_hem = style == "ao_dai"

    pelv_angs = [math.radians(a) for a in (0, 30, 62, 90, 118, 150, 180, 210, 242, 270, 298, 330)]
    hip_w = 0.166 if female else 0.158
    p_rows = [
        (0.892, hip_w * 0.88, 0.095, 0.000),
        (0.838, hip_w * 0.96, 0.103, 0.004),
        (0.785, hip_w * 1.02, 0.109, 0.008),
        (0.735, hip_w * 1.00, 0.105, 0.006),
    ]
    p_grid = []
    for z, rx, ry, dy in p_rows:
        p_grid.append([
            bm.verts.new((math.copysign(abs(math.cos(a)) ** 0.94, math.cos(a)) * rx, dy + math.copysign(abs(math.sin(a)) ** 0.94, math.sin(a)) * ry, z))
            for a in pelv_angs
        ])

    for r in range(len(p_rows) - 1):
        for c in range(12):
            nc = (c + 1) % 12
            f = bm.faces.new((p_grid[r + 1][c], p_grid[r + 1][nc], p_grid[r][nc], p_grid[r][c]))
            f.material_index = 1
            f.smooth = True
    c_w = bm.verts.new((0.0, 0.0, p_rows[0][0]))
    for c in range(12):
        nc = (c + 1) % 12
        f = bm.faces.new((p_grid[0][c], p_grid[0][nc], c_w))
        f.material_index = 1
        f.smooth = True

    v_crotch = bm.verts.new((0.0, 0.006, 0.708))
    left_start = [p_grid[3][0], p_grid[3][1], p_grid[3][2], p_grid[3][3], v_crotch, p_grid[3][9], p_grid[3][10], p_grid[3][11]]
    right_start = [v_crotch, p_grid[3][3], p_grid[3][4], p_grid[3][5], p_grid[3][6], p_grid[3][7], p_grid[3][8], p_grid[3][9]]

    leg_angs = [math.radians(a) for a in (0, 45, 90, 135, 180, 225, 270, 315)]
    ls = 0.88 if is_skirted else (0.93 if female else 1.0)
    m_th = 0 if is_skirted else 1
    m_sh = 2 if is_skirted else 1  # Socks below knee/mid-calf for skirted uniforms!

    if is_wide_hem:
        # Flowing wide Vietnamese Áo Dài silk trousers!
        leg_sections = [
            (0.675, 0.078 * ls, 0.084 * ls,  0.002, 1),
            (0.580, 0.074 * ls, 0.078 * ls, -0.004, 1),
            (0.475, 0.072 * ls, 0.074 * ls, -0.009, 1),
            (0.420, 0.071 * ls, 0.073 * ls, -0.011, 1),
            (0.365, 0.072 * ls, 0.074 * ls, -0.005, 1),
            (0.260, 0.075 * ls, 0.078 * ls,  0.001, 1),
            (0.145, 0.079 * ls, 0.082 * ls,  0.000, 1),
            (0.095, 0.082 * ls, 0.085 * ls,  0.000, 1),
            (0.086, 0.050 * ls, 0.052 * ls,  0.000, 1),
        ]
    elif is_skirted:
        # Slender sculpted bare legs + knee/mid-calf cream socks!
        leg_sections = [
            (0.675, 0.076 * ls, 0.082 * ls,  0.002, 0),
            (0.580, 0.068 * ls, 0.073 * ls, -0.005, 0),
            (0.475, 0.058 * ls, 0.061 * ls, -0.010, 0),
            (0.420, 0.054 * ls, 0.057 * ls, -0.012, 0),  # graceful bare knee
            (0.365, 0.056 * ls, 0.059 * ls, -0.005, 0),
            (0.300, 0.059 * ls, 0.063 * ls,  0.004, 0),  # anatomical calf curve
            (0.245, 0.056 * ls, 0.059 * ls,  0.003, 2),  # sock cuff top!
            (0.228, 0.052 * ls, 0.055 * ls,  0.002, 2),
            (0.155, 0.044 * ls, 0.046 * ls,  0.000, 2),  # slender ankle
            (0.095, 0.041 * ls, 0.043 * ls,  0.000, 2),
        ]
    else:
        # Tailored joggers / slacks / track pants
        leg_sections = [
            (0.675, 0.080 * ls, 0.086 * ls,  0.002, m_th),
            (0.580, 0.072 * ls, 0.077 * ls, -0.005, m_th),
            (0.475, 0.064 * ls, 0.068 * ls, -0.010, m_th),
            (0.420, 0.061 * ls, 0.064 * ls, -0.012, m_th),
            (0.365, 0.062 * ls, 0.065 * ls, -0.005, m_sh),
            (0.295, 0.063 * ls, 0.067 * ls,  0.004, m_sh),
            (0.205, 0.056 * ls, 0.059 * ls,  0.002, m_sh),
            (0.130, 0.052 * ls, 0.054 * ls,  0.000, m_sh),
            (0.108, 0.055 * ls, 0.056 * ls,  0.000, m_sh),
            (0.095, 0.043 * ls, 0.044 * ls,  0.000, m_sh),
        ]

    for sx, start_loop in ((1.0, left_start), (-1.0, right_start)):
        lx = sx * 0.115
        prev = start_loop
        for lz, rx, ry, dy, mi in leg_sections:
            cur = [bm.verts.new((lx + math.cos(a) * rx, dy + math.sin(a) * ry, lz)) for a in leg_angs]
            for i in range(8):
                ni = (i + 1) % 8
                f = bm.faces.new((cur[i], cur[ni], prev[ni], prev[i]))
                f.material_index = mi
                f.smooth = True
            prev = cur
        c_end = bm.verts.new((lx, 0.0, 0.092))
        for i in range(8):
            ni = (i + 1) % 8
            f = bm.faces.new((prev[ni], prev[i], c_end))
            f.material_index = leg_sections[-1][4]
            f.smooth = True

    return _finalize_bmesh(name, bm, mats, subsurf_levels=2 if is_skirted else 1)


# ---------------------------------------------------------------------------
# 3. Sculpted Pleated A-Line Skirt / Flowing Áo Dài Panels (Soft Thigh-Blended)
# ---------------------------------------------------------------------------
def _build_skirt_or_aodai_panels(
    name: str,
    mats: list[bpy.types.Material],
    style: str,
) -> bpy.types.Object | None:
    """mats: 0 = main fabric (bottom or top), 1 = accent trim"""
    if style in ("sweater_skirt", "cardigan_skirt_tote", "thth_uniform"):
        bm = bmesh.new()
        n_p = 36
        pleats = 12
        # Multi-pleated undulating A-line skirt cleanly enclosing hips & swinging thighs!
        skirt_rows = [
            (0.870, 0.146, 0.099, 0.002, 0),
            (0.815, 0.174, 0.118, 0.006, 0),
            (0.745, 0.212, 0.146, 0.011, 0),
            (0.670, 0.246, 0.172, 0.015, 0),
            (0.618, 0.264, 0.186, 0.016, 1),  # crisp hem accent stripe
            (0.598, 0.270, 0.190, 0.016, 0),
            (0.602, 0.252, 0.176, 0.010, 0),  # turned inner hem thickness!
        ]
        rings = []
        row_mats = []
        for idx, (z, rx, ry, amp, mi) in enumerate(skirt_rows):
            ring = []
            for i in range(n_p):
                a = 2.0 * math.pi * i / n_p
                wave = 1.0 + (amp / rx) * math.sin(a * pleats)
                ring.append((math.cos(a) * rx * wave, 0.003 + math.sin(a) * ry * wave, z))
            rings.append(ring)
            if idx < len(skirt_rows) - 1:
                row_mats.append(mi)
        loft_rings(bm, rings, cap_start=False, cap_end=False, row_mats=row_mats)
        return _finalize_bmesh(name, bm, mats, subsurf_levels=0)

    if style == "ao_dai":
        bm = bmesh.new()
        # Flowing curved Vietnamese Áo Dài front & back silk `tà áo` panels draping gracefully to mid-calf!
        for side_y in (-1.0, 1.0):
            # Build curved ribbon sheet (10 verts wide x 8 rows tall) with thickness
            nx, nz = 10, 8
            grid_f, grid_b = [], []
            for j in range(nz):
                t = j / float(nz - 1)
                z = 0.875 - t * 0.495  # waist 0.875 -> graceful below-knee 0.380!
                hw = 0.125 + t * 0.052  # gently flares downward
                y_base = side_y * (0.106 + t * 0.088 + 0.016 * math.sin(t * math.pi))
                rf, rb = [], []
                for i in range(nx):
                    u = (i / float(nx - 1)) * 2.0 - 1.0
                    x = u * hw
                    # Gentle cylindrical curve hugging hips at top, softly billowing below
                    y_curve = y_base - side_y * (0.032 * (1.0 - 0.45 * t) * (u * u))
                    rf.append(bm.verts.new((x, y_curve, z)))
                    rb.append(bm.verts.new((x, y_curve - side_y * 0.009, z)))
                grid_f.append(rf)
                grid_b.append(rb)
            for j in range(nz - 1):
                for i in range(nx - 1):
                    if side_y < 0:
                        f1 = bm.faces.new((grid_f[j][i], grid_f[j][i + 1], grid_f[j + 1][i + 1], grid_f[j + 1][i]))
                        f2 = bm.faces.new((grid_b[j][i + 1], grid_b[j][i], grid_b[j + 1][i], grid_b[j + 1][i + 1]))
                    else:
                        f1 = bm.faces.new((grid_f[j][i + 1], grid_f[j][i], grid_f[j + 1][i], grid_f[j + 1][i + 1]))
                        f2 = bm.faces.new((grid_b[j][i], grid_b[j][i + 1], grid_b[j + 1][i + 1], grid_b[j + 1][i]))
                    f1.material_index = 0
                    f2.material_index = 0
                    f1.smooth = True
                    f2.smooth = True
            # Stitch perimeter edges
            for i in range(nx - 1):
                for row_idx, flip_e in ((0, side_y > 0), (nz - 1, side_y < 0)):
                    a, b, c, d = grid_f[row_idx][i], grid_f[row_idx][i + 1], grid_b[row_idx][i + 1], grid_b[row_idx][i]
                    f = bm.faces.new((a, b, c, d) if flip_e else (d, c, b, a))
                    f.material_index = 0
                    f.smooth = True
            for j in range(nz - 1):
                for col_idx, flip_e in ((0, side_y < 0), (nx - 1, side_y > 0)):
                    a, b, c, d = grid_f[j][col_idx], grid_f[j + 1][col_idx], grid_b[j + 1][col_idx], grid_b[j][col_idx]
                    f = bm.faces.new((a, b, c, d) if flip_e else (d, c, b, a))
                    f.material_index = 0
                    f.smooth = True
        return _finalize_bmesh(name, bm, mats, subsurf_levels=0)

    if style == "lecturer_jade":
        bm = bmesh.new()
        n_p = 28
        peplum_rows = [
            (0.875, 0.148, 0.100, 0),
            (0.810, 0.172, 0.118, 0),
            (0.745, 0.194, 0.134, 1),
            (0.730, 0.198, 0.138, 0),
            (0.734, 0.184, 0.126, 0),
        ]
        rings = [
            [(math.cos(2.0 * math.pi * i / n_p) * rx, 0.002 + math.sin(2.0 * math.pi * i / n_p) * ry, z) for i in range(n_p)]
            for z, rx, ry, _ in peplum_rows
        ]
        loft_rings(bm, rings, cap_start=False, cap_end=False, row_mats=[r[3] for r in peplum_rows[:-1]])
        return _finalize_bmesh(name, bm, mats, subsurf_levels=0)

    if style in ("chef_apron", "canteen_apron"):
        bm = bmesh.new()
        # Contoured curved waist apron draping over front hips & upper thighs (zero thigh clip!)
        nx, nz = 12, 6
        grid_f, grid_b = [], []
        for j in range(nz):
            t = j / float(nz - 1)
            z = 0.885 - t * 0.255
            ang_span = math.radians(150.0 - t * 14.0)
            rx = 0.168 + t * 0.022
            ry = 0.116 + t * 0.026
            rf, rb = [], []
            for i in range(nx):
                u = (i / float(nx - 1)) - 0.5
                ang = -math.pi * 0.5 + u * ang_span
                px = math.cos(ang) * rx
                py = math.sin(ang) * ry
                rf.append(bm.verts.new((px, py, z)))
                rb.append(bm.verts.new((px * 0.94, py * 0.94, z)))
            grid_f.append(rf)
            grid_b.append(rb)
        for j in range(nz - 1):
            for i in range(nx - 1):
                f1 = bm.faces.new((grid_f[j][i], grid_f[j][i + 1], grid_f[j + 1][i + 1], grid_f[j + 1][i]))
                f2 = bm.faces.new((grid_b[j][i + 1], grid_b[j][i], grid_b[j + 1][i], grid_b[j + 1][i + 1]))
                f1.material_index = 1
                f2.material_index = 1
                f1.smooth = True
                f2.smooth = True
        # Apron pocket & trim
        add_bevel_box_bm(bm, (0.145, 0.018, 0.078), (0.0, -0.132, 0.745), 1, rot_deg=(-8, 0, 0), bevel=0.006)
        add_bevel_box_bm(bm, (0.138, 0.010, 0.010), (0.0, -0.142, 0.782), 0, rot_deg=(-8, 0, 0), bevel=0.003)
        return _finalize_bmesh(name, bm, mats, subsurf_levels=0)

    return None


# ---------------------------------------------------------------------------
# 4. Sculpted Organic Footwear + Outfit Details (Pockets, Collars, Blazers, Bags)
# ---------------------------------------------------------------------------
def _build_shoes_and_outfit_details(
    nm: str,
    spec: dict[str, Any],
    mats: dict[str, bpy.types.Material],
) -> tuple[bpy.types.Object, bpy.types.Object | None]:
    """Returns (shoes_obj [body-skinned], outfit_details_obj [upper_detail-skinned])."""
    style = spec["style"]
    female = bool(spec.get("female", False))
    is_dress = style in ("principal_blazer", "security_guard", "lecturer_jade", "ao_dai", "canteen_apron", "sweater_skirt", "cardigan_skirt_tote")

    # A. Sculpted Curved Organic Footwear (Sneakers / Loafers / Dress Shoes)
    bm_sh = bmesh.new()
    sh_mats = [mats["shoe"], mats["sole"], mats["dark"], mats["accent"], mats["top"]]
    sole_m = 2 if style in ("principal_blazer", "security_guard", "lecturer_jade", "ao_dai", "canteen_apron") else 1
    sh_s = 0.92 if female else 1.0

    for sx in (1.0, -1.0):
        lx = sx * 0.115
        shoe_slices = [
            ( 0.075 * sh_s, 0.042 * sh_s, 0.007, 0.094 if not is_dress else 0.082),
            ( 0.050 * sh_s, 0.056 * sh_s, 0.000, 0.104 if not is_dress else 0.088),
            ( 0.004 * sh_s, 0.060 * sh_s, 0.000, 0.100 if not is_dress else 0.082),
            (-0.046 * sh_s, 0.062 * sh_s, 0.000, 0.092 if not is_dress else 0.074),
            (-0.095 * sh_s, 0.064 * sh_s, 0.000, 0.074 if not is_dress else 0.060),
            (-0.138 * sh_s, 0.057 * sh_s, 0.003, 0.054 if not is_dress else 0.046),
            (-0.166 * sh_s, 0.039 * sh_s, 0.009, 0.039 if not is_dress else 0.034),
            (-0.175 * sh_s, 0.020 * sh_s, 0.015, 0.026 if not is_dress else 0.023),
        ]
        sole_rings, up_rings = [], []
        for y, hw, zb, zt in shoe_slices:
            z_mid = zb + (0.020 if is_dress else 0.028)
            sr, ur = [], []
            for i in range(16):
                a = 2.0 * math.pi * i / 16
                ca, sa = math.cos(a), math.sin(a)
                sr.append((lx + ca * hw * 1.04, y, zb + (sa * 0.5 + 0.5) * (z_mid - zb)))
                tf = 0.78 if sa > 0 else 1.0
                ur.append((lx + ca * hw * tf, y, (z_mid - 0.004) + (sa * 0.5 + 0.5) * max(0.012, zt - z_mid + 0.004)))
            sole_rings.append(sr)
            up_rings.append(ur)
        loft_rings(bm_sh, sole_rings, True, True, sole_m)
        loft_rings(bm_sh, up_rings, True, True, 0)
        if not is_dress:
            for ly, lz in ((-0.090, 0.080), (-0.066, 0.089), (-0.042, 0.095)):
                add_bevel_box_bm(bm_sh, (0.056 * sh_s, 0.011, 0.007), (lx, ly * sh_s, lz), 1, bevel=0.002)
            add_bevel_box_bm(bm_sh, (0.038 * sh_s, 0.012, 0.022), (lx, 0.062 * sh_s, 0.102), 3, bevel=0.004)

    # PE Track-pant outer stripes (sit right along thighs/shins so skinned with shoes/body!)
    if style == "hcmue_pe":
        for sx in (1.0, -1.0):
            lx = sx * 0.115
            add_spline_tube(
                bm_sh,
                [
                    (lx + sx * 0.078, 0.002, 0.715, 0.008),
                    (lx + sx * 0.068, -0.006, 0.545, 0.0075),
                    (lx + sx * 0.061, -0.012, 0.420, 0.0075),
                    (lx + sx * 0.063, 0.003, 0.295, 0.0075),
                    (lx + sx * 0.052, 0.000, 0.130, 0.007),
                ],
                mat_idx=3,
                segs_c=6,
                flip=(sx < 0),
            )

    shoes_obj = _finalize_bmesh(f"{nm}_Shoes", bm_sh, sh_mats, subsurf_levels=0)

    # B. Tailored Upper Outfit Details (Cleanly proud of Subsurf torso, ZERO Z-fighting!)
    bm_d = bmesh.new()
    det_mats = [mats["top"], mats["accent"], mats["sleeve"], mats["dark"], mats["metal"], mats["extra"], mats["bottom"]]
    # slot map: 0=top, 1=accent, 2=sleeve, 3=dark, 4=metal, 5=extra(pack/blazer/tote/gold), 6=bottom

    if style == "hoodie_backpack":
        # Draped organic hood cleanly OUTSIDE back wall (+Y shifted +0.028 so zero back Z-fighting!)
        hood_rings = [
            [(math.cos(2 * math.pi * i / 18) * rx, cy + math.sin(2 * math.pi * i / 18) * ry, cz) for i in range(18)]
            for cy, cz, rx, ry in (
                (0.020, 1.276, 0.096, 0.086),
                (0.062, 1.264, 0.118, 0.082),
                (0.118, 1.240, 0.128, 0.064),
                (0.158, 1.206, 0.118, 0.046),
                (0.172, 1.174, 0.088, 0.026),
            )
        ]
        loft_rings(bm_d, hood_rings, True, True, 0)
        # Sculpted kangaroo pocket sitting cleanly proud on hoodie front belly (Y=-0.118)
        pkt_rings = [
            [(math.cos(2 * math.pi * i / 16) * rx, -0.116 + math.sin(2 * math.pi * i / 16) * ry, pz) for i in range(16)]
            for pz, rx, ry in ((0.880, 0.114, 0.018), (0.920, 0.112, 0.024), (0.964, 0.090, 0.020), (0.992, 0.074, 0.010))
        ]
        loft_rings(bm_d, pkt_rings, True, True, 0)
        # Curved hoodie drawstrings + metallic aglets
        for sx in (-0.036, 0.036):
            add_spline_tube(
                bm_d,
                [(sx, -0.098, 1.258, 0.0055), (sx * 1.06, -0.120, 1.212, 0.0055), (sx * 1.10, -0.126, 1.148, 0.0055), (sx * 1.06, -0.121, 1.092, 0.0055)],
                mat_idx=1,
                segs_c=6,
            )
            add_sphere_bm(bm_d, (0.007, 0.007, 0.012), (sx * 1.06, -0.121, 1.080), 4, segs=8, rings=6)
        # Sleek contoured backpack + shoulder straps cleanly hugging collar/chest
        add_bevel_box_bm(bm_d, (0.256, 0.118, 0.320), (0.0, 0.186, 1.045), 5, bevel=0.042, segments=3)
        add_bevel_box_bm(bm_d, (0.194, 0.044, 0.130), (0.0, 0.250, 0.980), 1, bevel=0.016, segments=2)
        add_bevel_box_bm(bm_d, (0.175, 0.012, 0.009), (0.0, 0.272, 1.032), 4, bevel=0.003)
        for sx in (-0.112, 0.112):
            add_spline_tube(
                bm_d,
                [(sx, 0.135, 1.200, 0.014), (sx, 0.060, 1.258, 0.014), (sx, -0.040, 1.262, 0.014), (sx, -0.116, 1.195, 0.014), (sx, -0.120, 1.055, 0.014), (sx, -0.105, 0.945, 0.013)],
                mat_idx=5,
                segs_c=8,
                squash_z=0.55,
            )

    elif style == "varsity_jacket":
        add_torus_bm(bm_d, 0.098, 0.020, (0.0, 0.004, 1.266), 1, rot_deg=(10, 0, 0))
        add_torus_bm(bm_d, 0.102, 0.007, (0.0, 0.004, 1.278), 2, rot_deg=(10, 0, 0))
        add_bevel_box_bm(bm_d, (0.036, 0.018, 0.355), (0.0, -0.118, 1.062), 1, bevel=0.006)
        for bz in (0.96, 1.04, 1.12, 1.20):
            add_sphere_bm(bm_d, (0.011, 0.008, 0.011), (0.0, -0.128, bz), 4, segs=10, rings=6)
        add_bevel_box_bm(bm_d, (0.060, 0.012, 0.060), (0.088, -0.118, 1.155), 1, bevel=0.004)
        add_bevel_box_bm(bm_d, (0.038, 0.014, 0.038), (0.088, -0.121, 1.155), 2, bevel=0.003)

    elif style == "sweater_skirt":
        for sx in (-1.0, 1.0):
            add_bevel_box_bm(bm_d, (0.088, 0.068, 0.018), (sx * 0.050, -0.044, 1.266), 1, rot_deg=(14, sx * -16, sx * 12), bevel=0.006)
        for bz in (1.01, 1.09, 1.17):
            add_sphere_bm(bm_d, (0.010, 0.007, 0.010), (0.0, -0.120, bz), 1, segs=10, rings=6)

    elif style == "principal_blazer":
        # Sculpted organic wrap-around charcoal blazer shell (contours smoothly around torso, open V-front!)
        b_rows = [
            (0.805, 0.170, 0.118, 0.044),
            (0.925, 0.168, 0.116, 0.044),
            (1.045, 0.178, 0.124, 0.052),
            (1.145, 0.186, 0.122, 0.064),
            (1.228, 0.172, 0.106, 0.076),
            (1.262, 0.114, 0.088, 0.068),
        ]
        n_arc = 22
        outer_grid, inner_grid = [], []
        for z, rx, ry, v_gap in b_rows:
            a_open = math.asin(min(0.85, v_gap / rx))
            a_start = -math.pi * 0.5 + a_open
            a_end = 1.5 * math.pi - a_open
            ro, ri = [], []
            for i in range(n_arc):
                a = a_start + (a_end - a_start) * (i / float(n_arc - 1))
                ca, sa = math.cos(a), math.sin(a)
                ox, oy = ca * rx, sa * ry
                ro.append(bm_d.verts.new((ox, oy, z)))
                ri.append(bm_d.verts.new((ox * 0.91, oy * 0.91, z)))
            outer_grid.append(ro)
            inner_grid.append(ri)
        for r in range(len(b_rows) - 1):
            for c in range(n_arc - 1):
                f1 = bm_d.faces.new((outer_grid[r][c], outer_grid[r][c + 1], outer_grid[r + 1][c + 1], outer_grid[r + 1][c]))
                f2 = bm_d.faces.new((inner_grid[r][c + 1], inner_grid[r][c], inner_grid[r + 1][c], inner_grid[r + 1][c + 1]))
                f1.material_index = 5
                f2.material_index = 5
                f1.smooth = True
                f2.smooth = True
        for r in range(len(b_rows) - 1):
            for ci, flp in ((0, True), (n_arc - 1, False)):
                a, b, c, d = outer_grid[r][ci], outer_grid[r + 1][ci], inner_grid[r + 1][ci], inner_grid[r][ci]
                f = bm_d.faces.new((a, b, c, d) if flp else (d, c, b, a))
                f.material_index = 5
                f.smooth = True
        for c in range(n_arc - 1):
            f_bot = bm_d.faces.new((outer_grid[0][c + 1], outer_grid[0][c], inner_grid[0][c], inner_grid[0][c + 1]))
            f_bot.material_index = 5
            f_bot.smooth = True
        for sx in (-1.0, 1.0):
            add_bevel_box_bm(bm_d, (0.040, 0.018, 0.168), (sx * 0.068, -0.118, 1.168), 5, rot_deg=(0, 0, sx * -16), bevel=0.006)
        add_bevel_box_bm(bm_d, (0.038, 0.009, 0.020), (0.112, -0.122, 1.166), 0, rot_deg=(0, 10, 0), bevel=0.003)
        add_bevel_box_bm(bm_d, (0.038, 0.024, 0.034), (0.0, -0.120, 1.224), 1, bevel=0.006)
        add_bevel_box_bm(bm_d, (0.036, 0.015, 0.214), (0.0, -0.118, 1.092), 1, bevel=0.004, taper_top_xy=(0.74, 1.0))
        add_sphere_bm(bm_d, (0.011, 0.007, 0.011), (0.064, -0.124, 0.992), 4, segs=10, rings=6)

    elif style == "chef_apron":
        add_torus_bm(bm_d, 0.094, 0.016, (0.0, 0.004, 1.266), 0, rot_deg=(10, 0, 0))
        for sx in (-0.048, 0.048):
            for bz in (1.05, 1.12, 1.19):
                add_sphere_bm(bm_d, (0.011, 0.008, 0.011), (sx, -0.124, bz), 3, segs=10, rings=6)
        add_torus_bm(bm_d, 0.145, 0.020, (0.0, 0.002, 0.875), 1, rot_deg=(0, 0, 0))

    elif style == "hcmue_pe":
        add_torus_bm(bm_d, 0.094, 0.016, (0.0, 0.004, 1.266), 1, rot_deg=(10, 0, 0))
        # Crisp white sporty HCMUE chest stripe & sub-stripe wrapping smoothly around chest!
        rx_c = 0.156 if female else 0.178
        ry_c = 0.114 if female else 0.120
        for z_b, h_b in ((1.132, 0.044), (1.092, 0.014)):
            r0 = [(math.cos(2 * math.pi * i / 24) * rx_c, -0.006 + math.sin(2 * math.pi * i / 24) * ry_c, z_b - h_b * 0.5) for i in range(24)]
            r1 = [(math.cos(2 * math.pi * i / 24) * rx_c, -0.006 + math.sin(2 * math.pi * i / 24) * ry_c, z_b + h_b * 0.5) for i in range(24)]
            loft_rings(bm_d, [r0, r1], False, False, 1)
        add_bevel_box_bm(bm_d, (0.038, 0.010, 0.042), (0.088, -(ry_c + 0.004), 1.192), 4, bevel=0.003)

    elif style == "ao_dai":
        # Graceful Mandarin collar + pale-sky piping + side pearl clasps
        r_c0 = [(math.cos(2 * math.pi * i / 22) * 0.072, 0.002 + math.sin(2 * math.pi * i / 22) * 0.068, 1.258) for i in range(22)]
        r_c1 = [(math.cos(2 * math.pi * i / 22) * 0.068, 0.002 + math.sin(2 * math.pi * i / 22) * 0.064, 1.298) for i in range(22)]
        loft_rings(bm_d, [r_c0, r_c1], False, False, 0)
        add_torus_bm(bm_d, 0.069, 0.006, (0.0, 0.002, 1.298), 1)
        for cx, cz in ((0.032, 1.224), (0.068, 1.196), (0.096, 1.162)):
            add_sphere_bm(bm_d, (0.008, 0.006, 0.008), (cx, -0.114, cz), 1, segs=8, rings=6)

    elif style == "shirt_backpack":
        for sx in (-1.0, 1.0):
            add_bevel_box_bm(bm_d, (0.090, 0.066, 0.018), (sx * 0.052, -0.044, 1.268), 0, rot_deg=(14, sx * -16, sx * 12), bevel=0.006)
        add_bevel_box_bm(bm_d, (0.030, 0.012, 0.320), (0.0, -0.118, 1.072), 0, bevel=0.004)
        for bz in (0.97, 1.04, 1.11, 1.18):
            add_sphere_bm(bm_d, (0.008, 0.006, 0.008), (0.0, -0.125, bz), 1, segs=8, rings=6)
        add_bevel_box_bm(bm_d, (0.064, 0.010, 0.064), (0.088, -0.118, 1.148), 0, bevel=0.003)
        add_bevel_box_bm(bm_d, (0.044, 0.016, 0.028), (0.0, -0.114, 0.855), 4, bevel=0.004)
        # Navy backpack + curved straps
        add_bevel_box_bm(bm_d, (0.252, 0.114, 0.316), (0.0, 0.184, 1.045), 5, bevel=0.040, segments=3)
        add_bevel_box_bm(bm_d, (0.188, 0.042, 0.126), (0.0, 0.246, 0.980), 1, bevel=0.015)
        for sx in (-0.110, 0.110):
            add_spline_tube(
                bm_d,
                [(sx, 0.132, 1.200, 0.013), (sx, 0.058, 1.258, 0.013), (sx, -0.040, 1.262, 0.013), (sx, -0.116, 1.195, 0.013), (sx, -0.118, 1.055, 0.013), (sx, -0.104, 0.945, 0.012)],
                mat_idx=5,
                segs_c=8,
                squash_z=0.55,
            )

    elif style == "cardigan_skirt_tote":
        add_bevel_box_bm(bm_d, (0.116, 0.018, 0.290), (0.0, -0.112, 1.088), 1, bevel=0.006)
        for bz in (0.98, 1.06, 1.14):
            add_sphere_bm(bm_d, (0.009, 0.007, 0.009), (0.064, -0.122, bz), 1, segs=8, rings=6)
        # Cream crossbody tote bag + diagonal curved strap
        add_bevel_box_bm(bm_d, (0.084, 0.206, 0.228), (0.214, 0.025, 0.775), 5, rot_deg=(0, -6, 0), bevel=0.024, segments=3)
        add_bevel_box_bm(bm_d, (0.088, 0.210, 0.026), (0.214, 0.025, 0.842), 0, rot_deg=(0, -6, 0), bevel=0.006)
        add_spline_tube(
            bm_d,
            [(-0.085, -0.040, 1.262, 0.012), (-0.010, -0.122, 1.120, 0.012), (0.110, -0.105, 0.960, 0.012), (0.195, -0.020, 0.875, 0.012)],
            mat_idx=5,
            segs_c=6,
            squash_z=0.55,
        )

    elif style == "club_polo":
        for sx in (-1.0, 1.0):
            add_bevel_box_bm(bm_d, (0.094, 0.070, 0.018), (sx * 0.054, -0.044, 1.268), 0, rot_deg=(14, sx * -16, sx * 12), bevel=0.006)
            add_bevel_box_bm(bm_d, (0.096, 0.012, 0.008), (sx * 0.056, -0.076, 1.264), 1, rot_deg=(14, sx * -16, sx * 12), bevel=0.003)
        add_bevel_box_bm(bm_d, (0.032, 0.014, 0.135), (0.0, -0.118, 1.186), 0, bevel=0.004)
        for bz in (1.155, 1.205):
            add_sphere_bm(bm_d, (0.008, 0.006, 0.008), (0.0, -0.126, bz), 1, segs=8, rings=6)
        add_bevel_box_bm(bm_d, (0.044, 0.010, 0.044), (0.090, -0.119, 1.168), 1, bevel=0.004)

    elif style == "security_guard":
        for sx in (-1.0, 1.0):
            add_bevel_box_bm(bm_d, (0.092, 0.068, 0.018), (sx * 0.052, -0.044, 1.268), 0, rot_deg=(14, sx * -16, sx * 12), bevel=0.006)
            add_bevel_box_bm(bm_d, (0.074, 0.044, 0.014), (sx * 0.122, 0.0, 1.268), 1, rot_deg=(0, sx * 10, 0), bevel=0.004)
            add_bevel_box_bm(bm_d, (0.072, 0.012, 0.068), (sx * 0.086, -0.118, 1.148), 0, bevel=0.004)
        add_bevel_box_bm(bm_d, (0.034, 0.012, 0.042), (0.086, -0.126, 1.146), 4, bevel=0.004)
        add_bevel_box_bm(bm_d, (0.038, 0.024, 0.034), (0.0, -0.122, 1.226), 1, bevel=0.005)
        add_bevel_box_bm(bm_d, (0.034, 0.016, 0.214), (0.0, -0.120, 1.096), 1, bevel=0.004, taper_top_xy=(0.76, 1.0))
        add_bevel_box_bm(bm_d, (0.050, 0.018, 0.034), (0.0, -0.116, 0.855), 4, bevel=0.004)

    elif style == "lecturer_jade":
        r_c0 = [(math.cos(2 * math.pi * i / 22) * 0.072, 0.002 + math.sin(2 * math.pi * i / 22) * 0.068, 1.258) for i in range(22)]
        r_c1 = [(math.cos(2 * math.pi * i / 22) * 0.068, 0.002 + math.sin(2 * math.pi * i / 22) * 0.064, 1.296) for i in range(22)]
        loft_rings(bm_d, [r_c0, r_c1], False, False, 0)
        add_torus_bm(bm_d, 0.069, 0.006, (0.0, 0.002, 1.296), 1)
        add_sphere_bm(bm_d, (0.018, 0.010, 0.018), (0.084, -0.118, 1.184), 4, segs=12, rings=8)

    elif style == "canteen_apron":
        add_torus_bm(bm_d, 0.088, 0.014, (0.0, 0.002, 1.266), 0, rot_deg=(10, 0, 0))
        add_bevel_box_bm(bm_d, (0.194, 0.020, 0.230), (0.0, -0.116, 1.040), 1, bevel=0.009)
        add_torus_bm(bm_d, 0.092, 0.010, (0.0, -0.012, 1.246), 1, rot_deg=(36, 0, 0))

    elif style == "thth_uniform":
        for sx in (-1.0, 1.0):
            add_bevel_box_bm(bm_d, (0.096, 0.072, 0.018), (sx * 0.052, -0.044, 1.266), 1, rot_deg=(12, sx * -16, sx * 12), bevel=0.006)
            add_bevel_box_bm(bm_d, (0.086, 0.010, 0.007), (sx * 0.054, -0.076, 1.264), 0, rot_deg=(12, sx * -16, sx * 12), bevel=0.003)
        add_bevel_box_bm(bm_d, (0.028, 0.018, 0.022), (0.0, -0.118, 1.226), 1, bevel=0.005)
        for sx in (-1.0, 1.0):
            add_bevel_box_bm(bm_d, (0.040, 0.014, 0.026), (sx * 0.032, -0.116, 1.224), 1, rot_deg=(0, 0, sx * -14), bevel=0.004)
        # Bright sky-blue THTH backpack + straps
        add_bevel_box_bm(bm_d, (0.244, 0.110, 0.306), (0.0, 0.180, 1.045), 5, bevel=0.038, segments=3)
        add_bevel_box_bm(bm_d, (0.182, 0.040, 0.120), (0.0, 0.240, 0.980), 0, bevel=0.014)
        for sx in (-0.104, 0.104):
            add_spline_tube(
                bm_d,
                [(sx, 0.128, 1.198, 0.012), (sx, 0.054, 1.254, 0.012), (sx, -0.038, 1.258, 0.012), (sx, -0.110, 1.192, 0.012), (sx, -0.112, 1.055, 0.012), (sx, -0.098, 0.945, 0.011)],
                mat_idx=5,
                segs_c=6,
                squash_z=0.55,
            )

    details_obj = _finalize_bmesh(f"{nm}_Details", bm_d, det_mats, subsurf_levels=0) if len(bm_d.faces) > 0 else None
    if details_obj is None:
        bm_d.free()
    return shoes_obj, details_obj


# ---------------------------------------------------------------------------
# 5. Sculpted Pixar Human Head + C-Shaped Ears + Glasses + BVH FaceCanvas
# ---------------------------------------------------------------------------
def _build_human_head_and_face(
    nm: str,
    spec: dict[str, Any],
    m_skin: bpy.types.Material,
    m_glasses: bpy.types.Material,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    female = bool(spec.get("female", False))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=22, radius=1.0)
    rx_base = 0.134 if female else 0.140
    ry_base = 0.146 if female else 0.150
    rz_base = 0.154 if female else 0.158
    cz0 = 1.494

    for v in bm.verts:
        ux, uy, uz = v.co.x, v.co.y, v.co.z
        x, y, z = ux * rx_base, uy * ry_base, uz * rz_base
        if uy > 0.0:
            y += 0.014 * (uy ** 1.3) * math.exp(-((uz - 0.14) / 0.58) ** 2)
        if uz < 0.08:
            t = min(1.0, (0.08 - uz) / 1.08)
            x *= 1.0 - (0.30 if female else 0.24) * (t ** 1.55)
            if uy > 0.0:
                y *= 1.0 - 0.22 * (t ** 1.35)
            fw = max(0.0, -uy)
            chin_w = math.exp(-((uz + 0.78) / 0.30) ** 2) * math.exp(-(ux / 0.48) ** 2) * (fw ** 1.4)
            y -= 0.013 * chin_w
            z -= 0.008 * chin_w
        if uy < -0.35:
            fw = (-uy - 0.35) / 0.65
            cheek_w = math.exp(-((uz + 0.16) / 0.26) ** 2) * math.exp(-((abs(ux) - 0.48) / 0.30) ** 2) * fw
            y -= 0.010 * cheek_w
            x += math.copysign(0.005 * cheek_w, ux)
            nose_tip = math.exp(-((uz + 0.12) / 0.10) ** 2) * math.exp(-(ux / 0.12) ** 2) * (fw ** 2)
            nose_bridge = math.exp(-((uz - 0.01) / 0.15) ** 2) * math.exp(-(ux / 0.09) ** 2) * (fw ** 2)
            y -= 0.018 * nose_tip + 0.007 * nose_bridge
        v.co = Vector((x, y, cz0 + z))

    # Build temporary pure-head object to BVH-project FaceCanvas cleanly (before adding glasses!)
    head_for_bvh = _finalize_bmesh(f"{nm}_HeadSurfaceTmp", bm.copy(), [m_skin], subsurf_levels=0)

    # Sculpted human outer ears
    for sx in (-1.0, 1.0):
        ear_rings = []
        for dx, ry_e, rz_e, dy_b in (
            (0.000, 0.012, 0.022, 0.000),
            (0.012, 0.018, 0.031, 0.006),
            (0.021, 0.020, 0.033, 0.012),
            (0.025, 0.014, 0.025, 0.016),
            (0.020, 0.008, 0.015, 0.013),
        ):
            ring = [
                (
                    sx * (rx_base * 0.94 + dx),
                    0.012 + dy_b + math.cos(2.0 * math.pi * i / 12) * ry_e * (0.82 if math.sin(2.0 * math.pi * i / 12) < 0 else 1.0),
                    1.490 + math.sin(2.0 * math.pi * i / 12) * rz_e,
                )
                for i in range(12)
            ]
            if sx < 0:
                ring.reverse()
            ear_rings.append(ring)
        loft_rings(bm, ear_rings, True, True, 0)

    # Sleek 3D Metallic Glasses hugging sculpted human nose & ears
    gl = spec.get("glasses", "none")
    if gl == "round_gold":
        for sx in (-1.0, 1.0):
            add_torus_bm(bm, 0.043, 0.0052, (sx * 0.052, -0.154, 1.500), 1, rot_deg=(90, 0, 0), maj_s=22, min_s=8)
            add_spline_tube(
                bm,
                [(sx * 0.095, -0.152, 1.504, 0.0040), (sx * 0.130, -0.075, 1.506, 0.0040), (sx * 0.144, 0.015, 1.512, 0.0040), (sx * 0.140, 0.036, 1.494, 0.0038)],
                mat_idx=1,
                segs_c=6,
                flip=(sx < 0),
            )
        add_spline_tube(bm, [(-0.010, -0.155, 1.505, 0.0040), (0.010, -0.155, 1.505, 0.0040)], mat_idx=1, segs_c=6)
    elif gl == "rect_silver":
        for sx in (-1.0, 1.0):
            cx = sx * 0.053
            add_bevel_box_bm(bm, (0.084, 0.009, 0.008), (cx, -0.154, 1.522), 1, bevel=0.002)
            add_bevel_box_bm(bm, (0.084, 0.009, 0.008), (cx, -0.154, 1.478), 1, bevel=0.002)
            add_bevel_box_bm(bm, (0.008, 0.009, 0.048), (cx - sx * 0.039, -0.154, 1.500), 1, bevel=0.002)
            add_bevel_box_bm(bm, (0.008, 0.009, 0.048), (cx + sx * 0.039, -0.154, 1.500), 1, bevel=0.002)
            add_spline_tube(
                bm,
                [(sx * 0.093, -0.152, 1.504, 0.0038), (sx * 0.128, -0.075, 1.506, 0.0038), (sx * 0.142, 0.015, 1.512, 0.0038), (sx * 0.138, 0.036, 1.494, 0.0036)],
                mat_idx=1,
                segs_c=6,
                flip=(sx < 0),
            )
        add_spline_tube(bm, [(-0.014, -0.154, 1.506, 0.0038), (0.014, -0.154, 1.506, 0.0038)], mat_idx=1, segs_c=6)

    head_obj = _finalize_bmesh(f"{nm}_Head", bm, [m_skin, m_glasses], subsurf_levels=0)

    # BVH-Project FaceCanvas cleanly onto the sculpted face surface (+0.0020m normal offset!)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(head_for_bvh, deps)
    center = Vector((0.0, 0.0, 1.498))
    nx, nz = 22, 18
    yaw_h = math.radians(86.0) * 0.5
    pit_h = math.radians(74.0) * 0.5
    verts, faces, uvs = [], [], []
    for j in range(nz + 1):
        v = j / float(nz)
        pit = -pit_h + v * 2.0 * pit_h
        for i in range(nx + 1):
            u = i / float(nx)
            yaw = -yaw_h + u * 2.0 * yaw_h
            d_out = Vector((math.sin(yaw) * math.cos(pit), -math.cos(yaw) * math.cos(pit), math.sin(pit))).normalized()
            loc, norm, _, _ = bvh.ray_cast(center + d_out * 0.40, -d_out, 0.45)
            p = (loc + norm.normalized() * 0.0020) if loc is not None else (center + d_out * 0.14)
            verts.append(tuple(p))
            uvs.append((u, v))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))

    # Clean up temporary BVH mesh
    bpy.data.objects.remove(head_for_bvh, do_unlink=True)

    fmesh = bpy.data.meshes.new(f"{nm}_FaceCanvas_Mesh")
    fmesh.from_pydata(verts, [], faces)
    fmesh.update()
    uv_layer = fmesh.uv_layers.new(name="UVMap")
    for poly in fmesh.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            uv_layer.data[li].uv = uvs[fmesh.loops[li].vertex_index]

    prev_p = FACES_DIR / spec["preview_face"]
    face_mat = make_face_canvas_mat("FaceCanvasMat", preview_png=prev_p if prev_p.exists() else None)
    face_obj = bpy.data.objects.new(f"{nm}_FaceCanvas", fmesh)
    face_obj.data.materials.append(face_mat)
    bpy.context.scene.collection.objects.link(face_obj)
    return head_obj, face_obj


# ---------------------------------------------------------------------------
# 6. Multi-Strand Curved Hair (All 12 Styles, Hat-Toggleable HairTop + HairAhoge!)
# ---------------------------------------------------------------------------
def _build_strand_hair(
    nm: str,
    spec: dict[str, Any],
    m_hair: bpy.types.Material,
    m_acc: bpy.types.Material,
    m_gold: bpy.types.Material,
    m_dark: bpy.types.Material,
) -> tuple[bpy.types.Object | None, bpy.types.Object | None, bpy.types.Object | None]:
    """Returns (hair_low_for_body, hair_top_toggleable, hair_ahoge_toggleable)."""
    hs = spec["hair_style"]
    h_mats = [m_hair, m_acc, m_gold, m_dark]
    bm_low = bmesh.new()
    bm_top = bmesh.new()
    bm_aho = bmesh.new()

    def add_scalp_dome(bm: bmesh.types.BMesh, sx: float = 0.149, sy: float = 0.159, sz: float = 0.136, cz: float = 1.532) -> None:
        tmp = bmesh.new()
        bmesh.ops.create_uvsphere(tmp, u_segments=26, v_segments=14, radius=1.0)
        for v in tmp.verts:
            ux, uy, uz = v.co.x, v.co.y, v.co.z
            if uz < -0.18:
                uz = -0.18 + (uz + 0.18) * 0.25
            v.co = Vector((ux * sx, uy * sy + 0.005, cz + uz * sz))
        vmap = {v: bm.verts.new(v.co) for v in tmp.verts}
        for f in tmp.faces:
            nf = bm.faces.new([vmap[v] for v in f.verts])
            nf.material_index = 0
            nf.smooth = True
        tmp.free()

    def add_nape_shell(bm: bmesh.types.BMesh, z_bottom_scale: float = 0.118) -> None:
        tmp = bmesh.new()
        bmesh.ops.create_uvsphere(tmp, u_segments=24, v_segments=14, radius=1.0)
        for v in tmp.verts:
            ux, uy, uz = v.co.x, v.co.y, v.co.z
            if uy < 0.0:
                uy *= 0.24
            t_low = smoothstep(0.0, -0.9, uz)
            v.co = Vector((ux * 0.144 * (1.0 - 0.18 * t_low), 0.032 + uy * 0.130 * (1.0 - 0.15 * t_low), 1.498 + uz * z_bottom_scale))
        vmap = {v: bm.verts.new(v.co) for v in tmp.verts}
        for f in tmp.faces:
            nf = bm.faces.new([vmap[v] for v in f.verts])
            nf.material_index = 0
            nf.smooth = True
        tmp.free()

    def add_back_locks(bm: bmesh.types.BMesh, z_end: float = 1.398, y_flare: float = 0.0) -> None:
        for ang_deg in range(-80, 85, 20):
            ar = math.radians(ang_deg)
            sa, ca = math.sin(ar), math.cos(ar)
            pts = [
                (sa * 0.08, 0.04 + ca * 0.07, 1.620),
                (sa * 0.140, 0.025 + ca * 0.136, 1.558),
                (sa * 0.144, 0.020 + ca * 0.140, 1.480),
                (sa * (0.118 + y_flare), 0.018 + ca * (0.115 + y_flare), z_end),
            ]
            add_hair_lock(bm, pts, 0.040, 0.018, segs_u=8, segs_c=6)

    if hs == "wavy_tuft":
        add_scalp_dome(bm_top)
        add_nape_shell(bm_low)
        add_back_locks(bm_low, 1.398)
        # Lifted slightly above glasses rim (Z >= 1.552!)
        for pts, w0, t0 in (
            ([(0.02, -0.02, 1.655), (-0.01, -0.114, 1.624), (-0.048, -0.152, 1.584), (-0.072, -0.146, 1.552)], 0.036, 0.017),
            ([(0.02, -0.01, 1.660), (0.015, -0.116, 1.630), (0.018, -0.156, 1.590), (0.008, -0.150, 1.556)], 0.042, 0.019),
            ([(0.03, -0.01, 1.655), (0.062, -0.104, 1.622), (0.094, -0.138, 1.582), (0.110, -0.120, 1.548)], 0.036, 0.017),
            ([(-0.02, 0.00, 1.650), (-0.085, -0.080, 1.612), (-0.122, -0.098, 1.568), (-0.132, -0.060, 1.525)], 0.030, 0.015),
            ([(0.04, 0.00, 1.650), (0.100, -0.070, 1.610), (0.132, -0.078, 1.566), (0.138, -0.046, 1.525)], 0.030, 0.015),
        ):
            add_hair_lock(bm_top, pts, w0, t0, segs_u=8, segs_c=6)
        # Playful curved ahoge in HairAhoge!
        add_hair_lock(bm_aho, [(0.005, -0.005, 1.655), (0.020, -0.018, 1.698), (0.042, -0.032, 1.728)], 0.018, 0.012, w1=0.003, t1=0.003, segs_u=6, segs_c=6)

    elif hs == "swept_pomp":
        add_scalp_dome(bm_top)
        add_nape_shell(bm_low)
        add_back_locks(bm_low, 1.402)
        for dx, dz, w0 in ((-0.055, 0.00, 0.042), (0.00, 0.014, 0.052), (0.055, 0.005, 0.044)):
            add_hair_lock(bm_top, [(dx - 0.02, 0.02, 1.650 + dz), (dx, -0.075, 1.668 + dz), (dx + 0.02, -0.145, 1.635 + dz), (dx + 0.035, -0.150, 1.588)], w0, 0.024, segs_u=8, segs_c=6)

    elif hs in ("layered_bob", "short_bob_thth"):
        add_scalp_dome(bm_top, sx=0.146, sy=0.156)
        add_nape_shell(bm_low, z_bottom_scale=0.134)
        add_back_locks(bm_low, 1.355, y_flare=0.016)
        # Soft curved cheek-framing bob side locks sweeping gracefully around face!
        for sx in (-1.0, 1.0):
            for dy_o, w0 in ((-0.020, 0.036), (0.028, 0.040), (0.075, 0.040)):
                add_hair_lock(
                    bm_low,
                    [(sx * 0.070, dy_o * 0.5, 1.635), (sx * 0.142, dy_o, 1.565), (sx * 0.156, dy_o, 1.465), (sx * 0.136, dy_o - 0.012, 1.375)],
                    w0,
                    0.020,
                    segs_u=9,
                    segs_c=6,
                )
        # Soft bangs
        for bx, w0 in ((-0.055, 0.036), (0.0, 0.040), (0.055, 0.036)):
            add_hair_lock(bm_top, [(bx * 0.6, -0.02, 1.648), (bx, -0.115, 1.618), (bx * 1.15, -0.148, 1.568), (bx * 1.18, -0.142, 1.542)], w0, 0.016, segs_u=8, segs_c=6)
        # Cute hair clip
        clip_m = 2 if hs == "layered_bob" else 1
        clip_x = 0.118 if hs == "layered_bob" else -0.118
        add_bevel_box_bm(bm_top, (0.044, 0.014, 0.015), (clip_x, -0.095, 1.588), clip_m, rot_deg=(0, 10, -26 if clip_x > 0 else 26), bevel=0.004)

    elif hs in ("neat_part", "clean_swept", "short_neat"):
        add_scalp_dome(bm_top, sx=0.149, sy=0.159, sz=0.134, cz=1.534)
        add_nape_shell(bm_low)
        add_back_locks(bm_low, 1.400)
        sweep = -1.0 if hs == "neat_part" else 1.0
        for off, w0 in ((-0.095, 0.036), (-0.048, 0.042), (0.0, 0.046), (0.048, 0.042), (0.095, 0.036)):
            add_hair_lock(
                bm_top,
                [(off * 0.45, -0.02, 1.650), (off + sweep * 0.018, -0.112, 1.622), (off + sweep * 0.032, -0.148, 1.580), (off + sweep * 0.040, -0.142, 1.552)],
                w0,
                0.019,
                segs_u=8,
                segs_c=6,
            )

    elif hs == "high_ponytail":
        add_scalp_dome(bm_top, sx=0.146, sy=0.156)
        add_nape_shell(bm_low)
        # Swept-back bangs
        for bx in (-0.052, 0.0, 0.052):
            add_hair_lock(bm_top, [(bx * 0.6, -0.02, 1.648), (bx, -0.115, 1.618), (bx * 1.1, -0.148, 1.572), (bx * 1.12, -0.142, 1.546)], 0.036, 0.016, segs_u=8, segs_c=6)
        # Scrunchie + lush curved multi-strand ponytail cascading cleanly behind crown!
        add_torus_bm(bm_low, 0.038, 0.014, (0.0, 0.148, 1.568), 1, rot_deg=(70, 0, 0), maj_s=18, min_s=8)
        for dx, dz, w0 in ((-0.022, 0.0, 0.034), (0.0, 0.012, 0.044), (0.022, 0.0, 0.034)):
            add_hair_lock(
                bm_low,
                [(dx * 0.3, 0.150, 1.568), (dx * 0.8, 0.215, 1.555 + dz), (dx * 1.1, 0.242, 1.475), (dx * 0.8, 0.228, 1.372)],
                w0,
                0.024,
                w1=0.010,
                segs_u=10,
                segs_c=6,
            )

    elif hs == "long_straight":
        add_scalp_dome(bm_top, sx=0.148, sy=0.158)
        add_nape_shell(bm_low, z_bottom_scale=0.132)
        # Long flowing silky straight Vietnamese hair cascading behind shoulders down to mid-back!
        for ang_deg in range(-68, 72, 17):
            ar = math.radians(ang_deg)
            sa, ca = math.sin(ar), math.cos(ar)
            pts = [
                (sa * 0.085, 0.04 + ca * 0.075, 1.622),
                (sa * 0.144, 0.028 + ca * 0.138, 1.545),
                (sa * 0.152, 0.055 + ca * 0.130, 1.430),
                (sa * 0.136, 0.085 + ca * 0.115, 1.320),
            ]
            add_hair_lock(bm_low, pts, 0.042, 0.018, w1=0.016, segs_u=10, segs_c=6)
        for sx in (-1.0, 1.0):
            # Soft curtain bangs & framing side locks
            add_hair_lock(bm_top, [(0.0, -0.03, 1.648), (sx * 0.048, -0.122, 1.615), (sx * 0.095, -0.136, 1.562), (sx * 0.115, -0.115, 1.522)], 0.034, 0.016, segs_u=8, segs_c=6)
            add_hair_lock(bm_low, [(sx * 0.075, -0.01, 1.630), (sx * 0.146, -0.015, 1.555), (sx * 0.154, -0.005, 1.455), (sx * 0.138, 0.012, 1.375)], 0.034, 0.017, segs_u=9, segs_c=6)

    elif hs == "refined_bun":
        add_scalp_dome(bm_top, sx=0.146, sy=0.156)
        add_nape_shell(bm_low)
        add_sphere_bm(bm_low, (0.074, 0.066, 0.068), (0.0, 0.174, 1.510), 0, segs=18, rings=12)
        add_torus_bm(bm_low, 0.056, 0.011, (0.0, 0.144, 1.512), 1, rot_deg=(86, 0, 0), maj_s=18, min_s=8)
        for sx in (-1.0, 1.0):
            add_hair_lock(bm_top, [(0.0, -0.02, 1.648), (sx * 0.055, -0.118, 1.618), (sx * 0.110, -0.122, 1.572), (sx * 0.135, -0.060, 1.525)], 0.036, 0.016, segs_u=8, segs_c=6)

    elif hs == "chef_cap":
        add_nape_shell(bm_low)
        # Sculpted crimson chef cap
        add_sphere_bm(bm_top, (0.154, 0.160, 0.108), (0.0, 0.010, 1.592), 1, segs=22, rings=14)
        add_bevel_box_bm(bm_top, (0.166, 0.112, 0.018), (0.0, -0.150, 1.584), 1, rot_deg=(8, 0, 0), bevel=0.007)
        # Friendly sculpted curved mustache
        for sx in (-1.0, 1.0):
            add_spline_tube(bm_low, [(sx * 0.008, -0.152, 1.448, 0.013), (sx * 0.036, -0.148, 1.442, 0.011), (sx * 0.058, -0.135, 1.434, 0.006)], mat_idx=0, segs_c=8, flip=(sx < 0))

    elif hs == "guard_kepi":
        add_nape_shell(bm_low)
        # Crisp Gate 280 ADV Security Guard Navy Peaked Kepi Cap!
        kepi_rings = [
            [(math.cos(2 * math.pi * i / 24) * r, 0.010 + math.sin(2 * math.pi * i / 24) * (r * 1.04), z) for i in range(24)]
            for z, r in ((1.578, 0.148), (1.622, 0.154), (1.678, 0.172))
        ]
        loft_rings(bm_top, kepi_rings, True, True, 1)
        add_torus_bm(bm_top, 0.152, 0.008, (0.0, 0.010, 1.584), 2, maj_s=24, min_s=6)
        add_sphere_bm(bm_top, (0.022, 0.010, 0.024), (0.0, -0.162, 1.622), 2, segs=12, rings=8)
        add_bevel_box_bm(bm_top, (0.172, 0.114, 0.015), (0.0, -0.152, 1.578), 3, rot_deg=(12, 0, 0), bevel=0.006)

    o_low = _finalize_bmesh(f"{nm}_HairLow", bm_low, h_mats, subsurf_levels=0) if len(bm_low.faces) > 0 else None
    o_top = _finalize_bmesh(f"{nm}_HairTop", bm_top, h_mats, subsurf_levels=0) if len(bm_top.faces) > 0 else None
    o_aho = _finalize_bmesh(f"{nm}_HairAhoge", bm_aho, h_mats, subsurf_levels=0) if len(bm_aho.faces) > 0 else None
    for bm_tmp, o_tmp in ((bm_low, o_low), (bm_top, o_top), (bm_aho, o_aho)):
        if o_tmp is None:
            bm_tmp.free()
    return o_low, o_top, o_aho


# ---------------------------------------------------------------------------
# Assemble Complete Character Rig & Export `.glb`
# ---------------------------------------------------------------------------
def build_r15_character(key: str) -> dict[str, Any]:
    spec = CAST_SPECS[key]
    nm = spec["name"]
    female = bool(spec.get("female", False))
    style = spec["style"]
    short_sleeves = bool(spec.get("short_sleeves", False))

    arm = build_tpose_armature(f"{nm}_Rig")

    m_skin = make_pbr_mat(f"{nm}_Skin", spec["skin"], rough=0.44, subsurface=0.22)
    m_hair = make_pbr_mat(f"{nm}_Hair", spec["hair"], rough=0.40)
    m_top = make_pbr_mat(f"{nm}_Top", spec["top"], rough=0.58)
    m_rib = make_pbr_mat(f"{nm}_TopRib", spec.get("top_rib", spec["top"]), rough=0.64)
    m_acc = make_pbr_mat(f"{nm}_Accent", spec["top_accent"], rough=0.46)
    m_slv = make_pbr_mat(f"{nm}_Sleeve", spec.get("sleeve", spec["top"]), rough=0.54)
    m_bot = make_pbr_mat(f"{nm}_Bottom", spec["bottom"], rough=0.60)
    m_sock = make_pbr_mat(f"{nm}_Sock", (0.77, 0.75, 0.72), rough=0.56)
    m_shoe = make_pbr_mat(f"{nm}_Shoe", spec["shoe"], rough=0.40)
    m_sole = make_pbr_mat(f"{nm}_Sole", (0.78, 0.78, 0.77), rough=0.44)
    m_dark = make_pbr_mat(f"{nm}_Dark", (0.08, 0.09, 0.12), rough=0.40)

    # Metallic & outfit extra material
    if spec.get("glasses") == "round_gold" or style in ("hcmue_pe", "security_guard", "principal_blazer", "lecturer_jade"):
        m_metal = make_pbr_mat(f"{nm}_GoldMetal", (0.86, 0.68, 0.22), rough=0.20, metal=0.88)
    else:
        m_metal = make_pbr_mat(f"{nm}_SilverMetal", (0.74, 0.78, 0.82), rough=0.20, metal=0.88)

    if style == "hoodie_backpack":
        m_extra = make_pbr_mat(f"{nm}_Backpack", (0.18, 0.22, 0.34), rough=0.52)
    elif style == "shirt_backpack":
        m_extra = make_pbr_mat(f"{nm}_Backpack", (0.12, 0.18, 0.34), rough=0.52)
    elif style == "thth_uniform":
        m_extra = make_pbr_mat(f"{nm}_Backpack", (0.16, 0.48, 0.80), rough=0.48)
    elif style == "cardigan_skirt_tote":
        m_extra = make_pbr_mat(f"{nm}_ToteCanvas", (0.77, 0.73, 0.64), rough=0.56)
    elif style == "principal_blazer":
        m_extra = make_pbr_mat(f"{nm}_Blazer", spec["jacket"], rough=0.50)
    else:
        m_extra = m_acc

    # 1. Unified Manifold Upper + Lower
    upper_obj = _build_unified_upper(f"{nm}_Upper", [m_skin, m_top, m_rib, m_slv, m_acc], female=female, short_sleeves=short_sleeves, style=style)
    lower_obj = _build_unified_lower(f"{nm}_Lower", [m_skin, m_bot, m_sock, m_acc], female=female, style=style)
    assign_smooth_humanoid_weights(upper_obj, arm, mode="body")
    assign_smooth_humanoid_weights(lower_obj, arm, mode="body")

    # 2. Shoes + Outfit Details + Optional Pleated Skirt / Áo Dài Panels
    shoes_obj, details_obj = _build_shoes_and_outfit_details(
        nm,
        spec,
        {"top": m_top, "accent": m_acc, "sleeve": m_slv, "dark": m_dark, "metal": m_metal, "extra": m_extra, "bottom": m_bot, "shoe": m_shoe, "sole": m_sole},
    )
    assign_smooth_humanoid_weights(shoes_obj, arm, mode="body")
    if details_obj is not None:
        assign_smooth_humanoid_weights(details_obj, arm, mode="upper_detail")

    skirt_mats = [m_top, m_acc] if style in ("ao_dai", "lecturer_jade", "chef_apron", "canteen_apron") else [m_bot, m_acc]
    skirt_obj = _build_skirt_or_aodai_panels(f"{nm}_SkirtPanel", skirt_mats, style)
    if skirt_obj is not None:
        assign_smooth_humanoid_weights(skirt_obj, arm, mode="skirt")

    # 3. Sculpted Human Head + BVH FaceCanvas + Layered Multi-Strand Hair
    head_obj, face_obj = _build_human_head_and_face(nm, spec, m_skin, m_metal)
    assign_smooth_humanoid_weights(head_obj, arm, mode="head")
    assign_smooth_humanoid_weights(face_obj, arm, mode="head")

    hair_low, hair_top, hair_ahoge = _build_strand_hair(nm, spec, m_hair, m_acc, m_metal, m_dark)
    if hair_low is not None:
        assign_smooth_humanoid_weights(hair_low, arm, mode="head")

    # Join all main body parts into ONE single clean `{nm}_Body` SkinnedMesh (ultra-low draw calls!)
    body_pieces = [o for o in (upper_obj, lower_obj, shoes_obj, details_obj, skirt_obj, head_obj, hair_low) if o is not None]
    body_mesh = _join_skinned_meshes(arm, body_pieces, f"{nm}_Body")

    # Keep FaceCanvas, HairTop, HairAhoge as separate SkinnedMeshes for ThreeCampusScene live animation & hat toggling!
    face_obj.parent = arm
    face_obj.modifiers.new(name="Armature", type="ARMATURE").object = arm

    if hair_top is not None:
        assign_smooth_humanoid_weights(hair_top, arm, mode="head")
        hair_top.parent = arm
        hair_top.modifiers.new(name="Armature", type="ARMATURE").object = arm

    if hair_ahoge is not None:
        assign_smooth_humanoid_weights(hair_ahoge, arm, mode="head")
        hair_ahoge.parent = arm
        hair_ahoge.modifiers.new(name="Armature", type="ARMATURE").object = arm

    return {"rig": arm, "body": body_mesh, "face": face_obj, "spec": spec}


# ---------------------------------------------------------------------------
# Milo the Campus Cat (Preserved 11-Bone SkinnedMesh `.glb`!)
# ---------------------------------------------------------------------------
def build_r15_milo() -> dict[str, Any]:
    nm = "Milo"
    arm_data = bpy.data.armatures.new(f"{nm}_CatArmData")
    arm = bpy.data.objects.new(f"{nm}_Rig", arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def _b(bn: str, h, t, p=None):
        b = eb.new(bn)
        b.head = Vector(h)
        b.tail = Vector(t)
        if p:
            b.parent = eb[p]
        return b

    _b("Root", (0, 0, 0.0), (0, -0.2, 0.0), None)
    _b("Pelvis", (0, 0.16, 0.22), (0, 0.02, 0.22), "Root")
    _b("Chest", (0, 0.02, 0.22), (0, -0.16, 0.25), "Pelvis")
    _b("Head", (0, -0.16, 0.25), (0, -0.26, 0.42), "Chest")
    _b("Tail1", (0, 0.22, 0.23), (0.04, 0.35, 0.28), "Pelvis")
    _b("Tail2", (0.04, 0.35, 0.28), (0.10, 0.45, 0.34), "Tail1")
    _b("Tail3", (0.10, 0.45, 0.34), (0.14, 0.52, 0.41), "Tail2")
    _b("LegFL", (0.08, -0.12, 0.18), (0.08, -0.12, 0.0), "Chest")
    _b("LegFR", (-0.08, -0.12, 0.18), (-0.08, -0.12, 0.0), "Chest")
    _b("LegBL", (0.08, 0.14, 0.18), (0.08, 0.14, 0.0), "Pelvis")
    _b("LegBR", (-0.08, 0.14, 0.18), (-0.08, 0.14, 0.0), "Pelvis")

    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"

    m_org = make_pbr_mat("Milo_Orange", (0.76, 0.44, 0.16), rough=0.48)
    m_str = make_pbr_mat("Milo_Stripe", (0.58, 0.26, 0.08), rough=0.52)
    m_crm = make_pbr_mat("Milo_Cream", (0.78, 0.74, 0.66), rough=0.48)
    m_col = make_pbr_mat("Milo_Collar", (0.74, 0.14, 0.18), rough=0.32)
    m_bel = make_pbr_mat("Milo_Bell", (0.86, 0.68, 0.18), rough=0.18, metal=0.90)
    c_mats = [m_org, m_str, m_crm, m_col, m_bel]

    pieces: list[bpy.types.Object] = []

    def _add_cat_part(pname: str, bn: str, build_fn) -> None:
        bm = bmesh.new()
        build_fn(bm)
        obj = _finalize_bmesh(pname, bm, c_mats, subsurf_levels=0)
        vg = obj.vertex_groups.new(name=bn)
        vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
        pieces.append(obj)

    _add_cat_part("Milo_PelvisM", "Pelvis", lambda bm: (
        add_sphere_bm(bm, (0.135, 0.185, 0.128), (0, 0.10, 0.22), 0, segs=22, rings=14),
        add_sphere_bm(bm, (0.098, 0.022, 0.028), (0, 0.10, 0.332), 1),
    ))
    _add_cat_part("Milo_ChestM", "Chest", lambda bm: (
        add_sphere_bm(bm, (0.135, 0.168, 0.130), (0, -0.07, 0.23), 0, segs=22, rings=14),
        add_sphere_bm(bm, (0.098, 0.022, 0.028), (0, -0.04, 0.332), 1),
        add_sphere_bm(bm, (0.098, 0.022, 0.028), (0, 0.03, 0.332), 1),
        add_sphere_bm(bm, (0.102, 0.145, 0.078), (0, -0.04, 0.165), 2),
        add_torus_bm(bm, 0.104, 0.018, (0, -0.162, 0.272), 3, rot_deg=(54, 0, 0)),
        add_sphere_bm(bm, (0.026, 0.026, 0.026), (0, -0.240, 0.222), 4),
    ))

    hx, hy, hz = 0.158, 0.148, 0.140

    def _build_milo_head(bm: bmesh.types.BMesh):
        add_sphere_bm(bm, (hx, hy, hz), (0, -0.22, 0.35), 0, segs=26, rings=16)
        add_sphere_bm(bm, (0.128, 0.090, 0.068), (0, -0.272, 0.302), 2)
        for fx in (-0.034, 0.0, 0.034):
            add_bevel_box_bm(bm, (0.015, 0.036, 0.010), (fx, -0.270, 0.464), 1, rot_deg=(26, 0, 0), bevel=0.004)
        for sx in (-1.0, 1.0):
            add_spline_tube(bm, [(sx * 0.096, -0.210, 0.435, 0.048), (sx * 0.114, -0.210, 0.535, 0.007)], mat_idx=0, segs_c=10)
            add_spline_tube(bm, [(sx * 0.094, -0.224, 0.445, 0.026), (sx * 0.108, -0.222, 0.506, 0.004)], mat_idx=2, segs_c=8)

    _add_cat_part("Milo_HeadM", "Head", _build_milo_head)
    _add_cat_part("Milo_T1", "Tail1", lambda bm: add_spline_tube(bm, [(0.0, 0.22, 0.23, 0.036), (0.04, 0.35, 0.28, 0.032)], mat_idx=0, segs_c=10))
    _add_cat_part("Milo_T2", "Tail2", lambda bm: add_spline_tube(bm, [(0.04, 0.35, 0.28, 0.032), (0.10, 0.45, 0.34, 0.028)], mat_idx=1, segs_c=10))
    _add_cat_part("Milo_T3", "Tail3", lambda bm: add_spline_tube(bm, [(0.10, 0.45, 0.34, 0.028), (0.14, 0.52, 0.41, 0.020)], mat_idx=2, segs_c=10))
    for bn, lx, ly in (("LegFL", 0.08, -0.12), ("LegFR", -0.08, -0.12), ("LegBL", 0.08, 0.14), ("LegBR", -0.08, 0.14)):
        _add_cat_part(
            f"Milo_{bn}",
            bn,
            lambda bm, x=lx, y=ly: (
                add_spline_tube(bm, [(x, y, 0.18, 0.040), (x, y, 0.03, 0.034)], mat_idx=0, segs_c=10),
                add_sphere_bm(bm, (0.042, 0.052, 0.030), (x, y - 0.015, 0.032), 2),
            ),
        )

    body_mesh = _join_skinned_meshes(arm, pieces, "Milo_Body")

    # Curved cat FaceCanvas
    nx, nz = 20, 16
    verts, faces, uvs = [], [], []
    yaw_h, pit_h = math.radians(102.0) * 0.5, math.radians(86.0) * 0.5
    for j in range(nz + 1):
        v = j / float(nz)
        pit = -pit_h + v * 2.0 * pit_h
        for i in range(nx + 1):
            u = i / float(nx)
            yaw = -yaw_h + u * 2.0 * yaw_h
            verts.append((hx * 1.018 * math.sin(yaw) * math.cos(pit), -0.22 - hy * 1.018 * math.cos(yaw) * math.cos(pit), 0.345 + hz * 1.018 * math.sin(pit)))
            uvs.append((u, v))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    fmesh = bpy.data.meshes.new("Milo_FaceCanvas_Mesh")
    fmesh.from_pydata(verts, [], faces)
    fmesh.update()
    uv_l = fmesh.uv_layers.new(name="UVMap")
    for poly in fmesh.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            uv_l.data[li].uv = uvs[fmesh.loops[li].vertex_index]
    face_obj = bpy.data.objects.new("Milo_FaceCanvas", fmesh)
    face_obj.data.materials.append(make_face_canvas_mat("FaceCanvasMat", preview_png=FACES_DIR / "cat_smug.png"))
    bpy.context.scene.collection.objects.link(face_obj)
    vg = face_obj.vertex_groups.new(name="Head")
    vg.add(list(range(len(face_obj.data.vertices))), 1.0, "REPLACE")
    face_obj.parent = arm
    face_obj.modifiers.new(name="Armature", type="ARMATURE").object = arm
    return {"rig": arm, "body": body_mesh, "face": face_obj}


# ---------------------------------------------------------------------------
# Export All 16 Cast `.glb`s + Render Visual Lineup QA Sheet
# ---------------------------------------------------------------------------
def _export_glb(out_path: Path) -> float:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        use_selection=False,
        export_yup=True,
        export_apply=False,
        export_skins=True,
        export_all_influences=False,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_animations=False,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )
    return round(out_path.stat().st_size / 1024.0, 1)


def export_all_cast_and_lineup() -> dict[str, Any]:
    CAST_OUT.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = {"skeleton": "R15_TPose_21Bones", "characters": {}}
    humanoid_keys = list(CAST_SPECS.keys())

    for key in humanoid_keys:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        res = build_r15_character(key)
        kb = _export_glb(CAST_OUT / f"{key}.glb")
        polys = len(res["body"].data.polygons)
        manifest["characters"][key] = {
            "file": f"{key}.glb",
            "size_kb": kb,
            "eye_palette": res["spec"]["eye_palette"],
            "style": res["spec"]["style"],
            "bones": len(res["rig"].data.bones),
            "polys": polys,
        }
        print(f"  [ORGANIC CAST GLB] {key}.glb -> {kb:.1f} KB ({polys} polys, {len(res['rig'].data.bones)} bones)", flush=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    milo = build_r15_milo()
    kb = _export_glb(CAST_OUT / "milo.glb")
    manifest["characters"]["milo"] = {"file": "milo.glb", "size_kb": kb, "bones": len(milo["rig"].data.bones)}
    print(f"  [CAST GLB] milo.glb -> {kb:.1f} KB ({len(milo['rig'].data.bones)} bones)", flush=True)

    (CAST_OUT / "cast_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # Render crisp VF Studio V4.2 16-Character Organic Lineup QA Sheet (arms posed relaxed using real bone axes!)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    apply_filmic_eevee_settings(scene, width=1920, height=1080, fps=24, samples=24, bloom=True)
    apply_filmic_lighting(scene, focus_pt=(0.0, 0.5, 1.15), mood="filmic_daylight")

    floor_bm = bmesh.new()
    add_bevel_box_bm(floor_bm, (18.0, 12.0, 0.1), (0.0, 1.0, -0.05), 0, bevel=0.0)
    _finalize_bmesh("Floor", floor_bm, [make_pbr_mat("StudioFloor", (0.24, 0.26, 0.32), rough=0.45)])
    riser_bm = bmesh.new()
    add_bevel_box_bm(riser_bm, (12.0, 2.2, 0.42), (0.0, 1.9, 0.21), 0, bevel=0.02)
    _finalize_bmesh("BackRiser", riser_bm, [make_pbr_mat("StudioRiser", (0.20, 0.22, 0.28), rough=0.48)])

    front_keys = humanoid_keys[:7]
    back_keys = humanoid_keys[7:]

    def _pose_relaxed(c_dict: dict[str, Any], loc: tuple[float, float, float]) -> None:
        rig = c_dict["rig"]
        rig.location = Vector(loc)
        # Natural relaxed standing pose (matching real actions_humanoid_v3.glb bone axes!)
        rig.pose.bones["UpperArm.L"].rotation_mode = "QUATERNION"
        rig.pose.bones["UpperArm.R"].rotation_mode = "QUATERNION"
        rig.pose.bones["Forearm.L"].rotation_mode = "QUATERNION"
        rig.pose.bones["Forearm.R"].rotation_mode = "QUATERNION"
        # Lower arms smoothly down by sides (~68 deg) with slight friendly elbow bend
        rig.pose.bones["UpperArm.L"].rotation_quaternion = (0.835, -0.545, 0.045, -0.065)
        rig.pose.bones["UpperArm.R"].rotation_quaternion = (0.835, -0.545, -0.045, 0.065)
        rig.pose.bones["Forearm.L"].rotation_quaternion = (0.988, 0.0, 0.0, -0.15)
        rig.pose.bones["Forearm.R"].rotation_quaternion = (0.988, 0.0, 0.0, 0.15)

    for idx, k in enumerate(front_keys):
        x = (idx - (len(front_keys) - 1) * 0.5) * 0.92
        _pose_relaxed(build_r15_character(k), (x, 0.0, 0.0))

    for idx, k in enumerate(back_keys):
        x = (idx - (len(back_keys) - 1) * 0.5) * 0.90
        _pose_relaxed(build_r15_character(k), (x, 1.65, 0.42))

    milo_l = build_r15_milo()
    milo_l["rig"].location = Vector((-2.30, -0.35, 0.0))

    cam_d = bpy.data.cameras.new("LineupCam")
    cam_d.lens = 38.0
    cam_o = bpy.data.objects.new("LineupCam", cam_d)
    bpy.context.scene.collection.objects.link(cam_o)
    cam_o.location = Vector((0.0, -7.8, 1.48))
    cam_o.rotation_euler = (Vector((0.0, 0.55, 1.02)) - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_o

    lineup_out = CAST_OUT / "studio_v3_r15_cast_lineup.jpg"
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.render.filepath = str(lineup_out)
    bpy.ops.render.render(write_still=True)
    print(f"  [QA LINEUP] Saved -> {lineup_out}", flush=True)
    return manifest


if __name__ == "__main__":
    export_all_cast_and_lineup()
