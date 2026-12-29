"""
VF Studio V5.0 Asset Forge — Artist-Sculpted Pixar/Blender-Studio Human Cast
(Built on Official Blender Studio CC0 Human Base Meshes + Automatic Bone Heat
R15_TPose_21Bones Rigging + Face-Set Tailored Draped Clothing + 3D Morph Targets!)

Key V5.0 Architecture:
  - Uses official Blender Studio CC0 `GEO-body_male_stylized` & `GEO-body_female_stylized`
    (100% Public Domain, artist-sculpted anatomy: real eyelids, 3D eyeballs, nose, lips,
    ears, clavicles, elbows, 5-finger hands, knees, calves, ankles).
  - Automatic A-Pose -> True Horizontal T-Pose conversion via Blender Bone Heat, then
    re-rigged to exact `R15_TPose_21Bones` (20 bones, 100% compatible with all 42 IK
    animations in `actions_humanoid_v3.glb` & `actions_cat_v3.glb`).
  - Tailored 3D Clothing extracted directly from anatomical Face Sets with cloth drape
    relaxation, Solidify thickness, Decimate optimization, and `DATA_TRANSFER` skinning
    from body -> clothes (ZERO body-through-cloth clipping!).
  - Razor-sharp packed 256x256 Pixar Eye Textures (iris gradient + limbal ring + glossy
    specular catchlights) + 3D sculpted eyebrows & upper lash rims + sculpted multi-strand
    hair (`{nm}_HairTop` & `{nm}_HairAhoge` cleanly separable for hats/beanies!).
  - Real glTF 2.0 3D Morph Targets (`blink`, `mouthOpen`) on every human head so Three.js
    blinks 3D eyelids and lip-syncs 3D mouths directly to 30fps WAV visemes!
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
from PIL import Image, ImageDraw

from vf_pipeline.campus_studio.color_grading import (
    apply_filmic_eevee_settings,
    apply_filmic_lighting,
    clamp_character_albedo,
)

REPO_ROOT = Path(__file__).resolve().parents[5]
CAST_OUT = REPO_ROOT / "assets" / "three_studio" / "cast"
EYE_TEX_DIR = CAST_OUT / "textures"
FACES_DIR = REPO_ROOT / "assets" / "campus_studio" / "faces"
BASE_BUNDLE = REPO_ROOT / "assets" / "three_studio" / "base_meshes" / "blender_human_bundle" / "human_base_meshes_bundle.blend"

EYE_PALETTE_RGB: dict[str, tuple[int, int, int]] = {
    "teal": (30, 152, 142),
    "amber": (192, 118, 28),
    "warm_brown": (94, 52, 26),
    "steel": (68, 102, 140),
    "gold": (176, 124, 30),
}


# ---------------------------------------------------------------------------
# Helpers: AgX-Safe PBR Materials, Packed Pixar Eye Textures & Clean Box UVs
# ---------------------------------------------------------------------------
def smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0 + 1e-9)))
    return t * t * (3.0 - 2.0 * t)


def make_pbr_mat(
    name: str,
    rgb: tuple[float, float, float],
    rough: float = 0.50,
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
            bsdf.inputs["Subsurface Scale"].default_value = 0.012
    return m


def ensure_pixar_eye_textures() -> dict[str, Path]:
    EYE_TEX_DIR.mkdir(parents=True, exist_ok=True)
    out_map: dict[str, Path] = {}
    sz = 256
    cx, cy = sz * 0.5, sz * 0.5
    for pal, (ir, ig, ib) in EYE_PALETTE_RGB.items():
        p = EYE_TEX_DIR / f"pixar_eye_{pal}.png"
        img = Image.new("RGB", (sz, sz), (242, 240, 238))
        px = img.load()
        for y in range(sz):
            for x in range(sz):
                dx, dy = (x - cx) / (sz * 0.5), (y - cy) / (sz * 0.5)
                r = math.hypot(dx, dy)
                if r < 0.27:
                    px[x, y] = (10, 11, 16)
                elif r < 0.555:
                    ang = math.atan2(dy, dx)
                    t_r = (r - 0.27) / 0.285
                    fiber = 0.92 + 0.08 * math.sin(ang * 28.0) * math.cos(t_r * 6.0)
                    shade = (1.22 - 0.34 * (dy / 0.555)) * fiber
                    limbal = 0.42 if r > 0.505 else 1.0
                    px[x, y] = (
                        max(0, min(255, int(ir * shade * limbal))),
                        max(0, min(255, int(ig * shade * limbal))),
                        max(0, min(255, int(ib * shade * limbal))),
                    )
                elif r < 0.585:
                    px[x, y] = (198, 200, 204)
                else:
                    v = max(210, int(244 - max(0.0, r - 0.65) * 45))
                    px[x, y] = (v, v - 2, v - 4)
        draw = ImageDraw.Draw(img)
        draw.ellipse([cx - 38, cy - 38, cx - 12, cy - 12], fill=(255, 255, 255))
        draw.ellipse([cx + 16, cy + 18, cx + 28, cy + 30], fill=(242, 248, 255))
        img.save(p, format="PNG", optimize=True)
        out_map[pal] = p
    return out_map


def apply_pixar_eye_uv_mat(eye_obj: bpy.types.Object, mat_name: str, png_path: Path) -> None:
    me = eye_obj.data
    verts = [v.co for v in me.vertices]
    ec = sum(verts, Vector()) / len(verts)
    r_eye = max((v - ec).length for v in verts)
    bm = bmesh.new()
    bm.from_mesh(me)
    uv_l = bm.loops.layers.uv.verify()
    for f in bm.faces:
        f.material_index = 0
        f.smooth = True
        for lp in f.loops:
            d = lp.vert.co - ec
            if d.y < 0.0:
                u = 0.5 + (d.x / (r_eye * 2.0))
                v = 0.5 + (d.z / (r_eye * 2.0))
            else:
                u, v = 0.05, 0.05
            lp[uv_l].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, v)))
    bm.to_mesh(me)
    bm.free()

    m = bpy.data.materials.get(mat_name)
    if m is None:
        m = bpy.data.materials.new(mat_name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.06
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 1.0
        tex = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(str(png_path), check_existing=True)
        img.pack()
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    me.materials.clear()
    me.materials.append(m)


def apply_box_uvs(mesh: bpy.types.Mesh) -> None:
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()
    uv_l = bm.loops.layers.uv.verify()
    for f in bm.faces:
        nx, ny, nz = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for lp in f.loops:
            co = lp.vert.co
            if nz >= nx and nz >= ny:
                lp[uv_l].uv = (co.x, co.y)
            elif ny >= nx:
                lp[uv_l].uv = (co.x, co.z)
            else:
                lp[uv_l].uv = (co.y, co.z)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True


def _finalize_bmesh(name: str, bm: bmesh.types.BMesh, mats: list[bpy.types.Material]) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(me)
    bm.free()
    apply_box_uvs(me)
    obj = bpy.data.objects.new(name, me)
    for m in mats:
        obj.data.materials.append(m)
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Sculpting Primitives (Lofts, Hair Locks, Splines, Accessories)
# ---------------------------------------------------------------------------
def loft_rings(
    bm: bmesh.types.BMesh,
    rings: list[list[tuple[float, float, float]]],
    cap_start: bool = True,
    cap_end: bool = True,
    mat_idx: int = 0,
    row_mats: list[int] | None = None,
) -> None:
    bm_r = [[bm.verts.new(p) for p in ring] for ring in rings]
    n_seg = len(rings[0])
    for r in range(len(bm_r) - 1):
        mi = row_mats[r] if row_mats is not None else mat_idx
        r0, r1 = bm_r[r], bm_r[r + 1]
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            f.material_index = mi
            f.smooth = True
    if cap_start:
        vc = bm.verts.new(sum((v.co for v in bm_r[0]), Vector()) / n_seg)
        mi0 = row_mats[0] if row_mats is not None else mat_idx
        for i in range(n_seg):
            f = bm.faces.new((bm_r[0][(i + 1) % n_seg], bm_r[0][i], vc))
            f.material_index = mi0
            f.smooth = True
    if cap_end:
        vc = bm.verts.new(sum((v.co for v in bm_r[-1]), Vector()) / n_seg)
        mi1 = row_mats[-1] if row_mats is not None else mat_idx
        for i in range(n_seg):
            f = bm.faces.new((bm_r[-1][i], bm_r[-1][(i + 1) % n_seg], vc))
            f.material_index = mi1
            f.smooth = True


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
        tang = (Vector(pts_r[idx + 1][:3]) - p_c).normalized() if idx < n - 1 else (p_c - Vector(pts_r[idx - 1][:3])).normalized()
        up_ref = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((0, 1, 0))
        sv = tang.cross(up_ref).normalized()
        uv = sv.cross(tang).normalized()
        ring = [tuple(p_c + sv * (math.cos(2.0 * math.pi * j / segs_c) * r) + uv * (math.sin(2.0 * math.pi * j / segs_c) * r * squash_z)) for j in range(segs_c)]
        if flip:
            ring.reverse()
        rings.append(ring)
    loft_rings(bm, rings, True, True, mat_idx)


def add_hair_lock(
    bm: bmesh.types.BMesh,
    ctrl_pts: list[tuple[float, float, float]],
    w0: float,
    t0: float,
    w1: float = 0.005,
    t1: float = 0.003,
    segs_u: int = 9,
    segs_c: int = 7,
    hc: tuple[float, float, float] = (0.0, -0.01, 1.54),
    mat_idx: int = 0,
) -> None:
    rings, samples = [], []
    n_c = len(ctrl_pts)
    for s in range(segs_u + 1):
        u = s / float(segs_u)
        tf = u * (n_c - 1)
        idx = min(n_c - 2, int(tf))
        f = tf - idx
        p0, p1 = Vector(ctrl_pts[max(0, idx - 1)]), Vector(ctrl_pts[idx])
        p2, p3 = Vector(ctrl_pts[min(n_c - 1, idx + 1)]), Vector(ctrl_pts[min(n_c - 1, idx + 2)])
        f2, f3 = f * f, f * f * f
        pt = 0.5 * ((2.0 * p1) + (-p0 + p2) * f + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * f2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * f3)
        samples.append((pt, u))
    hc_v = Vector(hc)
    for idx, (pt, u) in enumerate(samples):
        tang = (samples[idx + 1][0] - pt).normalized() if idx < len(samples) - 1 else (pt - samples[idx - 1][0]).normalized()
        out_n = pt - hc_v
        out_n = out_n - tang * out_n.dot(tang)
        out_n = out_n.normalized() if out_n.length > 1e-5 else Vector((0, 0, 1))
        side = tang.cross(out_n).normalized()
        env = math.sin(min(1.0, u * 1.3) * math.pi * 0.5) if u < 0.18 else (1.0 - smoothstep(0.42, 1.0, u))
        w = w1 + (w0 - w1) * max(0.0, env)
        th = t1 + (t0 - t1) * max(0.0, env)
        rings.append([tuple(pt + side * (math.cos(2.0 * math.pi * j / segs_c) * w) + out_n * (math.sin(2.0 * math.pi * j / segs_c) * th)) for j in range(segs_c)])
    loft_rings(bm, rings, True, True, mat_idx)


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
    mx = (
        Matrix.Translation(loc)
        @ Matrix.Rotation(math.radians(rot_deg[2]), 4, "Z")
        @ Matrix.Rotation(math.radians(rot_deg[1]), 4, "Y")
        @ Matrix.Rotation(math.radians(rot_deg[0]), 4, "X")
    )
    bmesh.ops.transform(tmp, matrix=mx, verts=tmp.verts)
    vmap = {v: bm.verts.new(v.co) for v in tmp.verts}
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
    mx = (
        Matrix.Translation(loc)
        @ Matrix.Rotation(math.radians(rot_deg[2]), 4, "Z")
        @ Matrix.Rotation(math.radians(rot_deg[1]), 4, "Y")
        @ Matrix.Rotation(math.radians(rot_deg[0]), 4, "X")
    )
    bmesh.ops.transform(tmp, matrix=mx, verts=tmp.verts)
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
    maj_s: int = 22,
    min_s: int = 7,
) -> None:
    mx = (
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
        rings.append([tuple(mx @ (c_pt + r_dir * (math.cos(2.0 * math.pi * j / min_s) * minor_r) + z_dir * (math.sin(2.0 * math.pi * j / min_s) * minor_r))) for j in range(min_s)])
    loft_rings(bm, rings, False, False, mat_idx)


# ---------------------------------------------------------------------------
# True T-Pose 20-Bone Skeleton (`R15_TPose_21Bones` Contract)
# ---------------------------------------------------------------------------
def build_tpose_armature(name: str = "R15_Armature", metrics: dict[str, Any] | None = None) -> bpy.types.Object:
    arm_data = bpy.data.armatures.new(f"{name}_Data")
    arm_obj = bpy.data.objects.new(name, arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def _b(bn: str, h, t, parent: str | None = None):
        b = eb.new(bn)
        b.head = Vector(h)
        b.tail = Vector(t)
        if parent:
            b.parent = eb[parent]
        return b

    m = metrics or {}
    sh_z = float(m.get("sh_z", 1.20))
    sh_x = float(m.get("sh_x", 0.21))
    el_x = float(m.get("el_x", 0.45))
    wr_x = float(m.get("wr_x", 0.67))
    hd_x = wr_x + 0.11
    head_z = float(m.get("head_z", 1.33))
    target_h = float(m.get("target_h", 1.67))
    neck_z = sh_z + 0.055
    hip_x = float(m.get("hip_x", 0.095))
    kn_z = float(m.get("kn_z", 0.45))
    an_x = float(m.get("an_x", 0.092))
    an_z = float(m.get("an_z", 0.10))

    _b("Root", (0.0, 0.0, 0.00), (0.0, 0.0, 0.14), None)
    _b("Hips", (0.0, 0.0, 0.78), (0.0, 0.0, 0.91), "Root")
    _b("Spine", (0.0, 0.0, 0.91), (0.0, 0.0, 1.07), "Hips")
    _b("Chest", (0.0, 0.0, 1.07), (0.0, 0.0, neck_z), "Spine")
    _b("Neck", (0.0, 0.0, neck_z), (0.0, 0.0, head_z), "Chest")
    _b("Head", (0.0, 0.0, head_z), (0.0, 0.0, target_h), "Neck")

    _b("Shoulder.L", (0.06, 0.0, sh_z), (sh_x, 0.0, sh_z), "Chest")
    _b("UpperArm.L", (sh_x, 0.0, sh_z), (el_x, 0.0, sh_z), "Shoulder.L")
    _b("Forearm.L", (el_x, 0.0, sh_z), (wr_x, 0.0, sh_z), "UpperArm.L")
    _b("Hand.L", (wr_x, 0.0, sh_z), (hd_x, 0.0, sh_z), "Forearm.L")

    _b("Shoulder.R", (-0.06, 0.0, sh_z), (-sh_x, 0.0, sh_z), "Chest")
    _b("UpperArm.R", (-sh_x, 0.0, sh_z), (-el_x, 0.0, sh_z), "Shoulder.R")
    _b("Forearm.R", (-el_x, 0.0, sh_z), (-wr_x, 0.0, sh_z), "UpperArm.R")
    _b("Hand.R", (-wr_x, 0.0, sh_z), (-hd_x, 0.0, sh_z), "Forearm.R")

    _b("Thigh.L", (hip_x, 0.0, 0.78), (an_x, -0.012, kn_z), "Hips")
    _b("Shin.L", (an_x, -0.012, kn_z), (an_x, 0.0, an_z), "Thigh.L")
    _b("Foot.L", (an_x, 0.0, an_z), (an_x, -0.15, 0.02), "Shin.L")

    _b("Thigh.R", (-hip_x, 0.0, 0.78), (-an_x, -0.012, kn_z), "Hips")
    _b("Shin.R", (-an_x, -0.012, kn_z), (-an_x, 0.0, an_z), "Thigh.R")
    _b("Foot.R", (-an_x, 0.0, an_z), (-an_x, -0.15, 0.02), "Shin.R")

    for bn in ("Thigh.L", "Shin.L", "Foot.L", "Thigh.R", "Shin.R", "Foot.R"):
        eb[bn].roll = 0.0
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
    return arm_obj


# ---------------------------------------------------------------------------
# Load & Convert Official Blender Studio CC0 Stylized Base Mesh -> Clean T-Pose
# ---------------------------------------------------------------------------
def load_tpose_blender_studio_base(female: bool) -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object, dict[str, Any]]:
    base_nm = "GEO-body_female_stylized" if female else "GEO-body_male_stylized"
    target_h = 1.60 if female else 1.67
    with bpy.data.libraries.load(str(BASE_BUNDLE), link=False) as (_, dt):
        dt.objects = [base_nm, f"{base_nm}.eye.L", f"{base_nm}.eye.R"]
    body = bpy.data.objects[base_nm]
    eye_l = bpy.data.objects[f"{base_nm}.eye.L"]
    eye_r = bpy.data.objects[f"{base_nm}.eye.R"]
    for o in (body, eye_l, eye_r):
        bpy.context.scene.collection.objects.link(o)
        for md in list(o.modifiers):
            o.modifiers.remove(md)

    bpy.context.view_layer.update()
    bb = [body.matrix_world @ Vector(c) for c in body.bound_box]
    cx = 0.5 * (min(p.x for p in bb) + max(p.x for p in bb))
    zmin = min(p.z for p in bb)
    sf = target_h / (max(p.z for p in bb) - zmin)

    for o in (body, eye_l, eye_r):
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
        for v in o.data.vertices:
            p = mw @ v.co
            v.co = Vector(((p.x - cx) * sf, p.y * sf, (p.z - zmin) * sf))
        o.data.update()

    fs_a = body.data.attributes.get(".sculpt_face_set")
    fs_polys: dict[int, list[bpy.types.MeshPolygon]] = {}
    for poly, d in zip(body.data.polygons, fs_a.data):
        fs_polys.setdefault(d.value, []).append(poly)

    def fs_b(f1: int, f2: int, side: int = 1) -> Vector:
        v1 = {vi for p in fs_polys[f1] if p.center.x * side > 0.005 for vi in p.vertices}
        v2 = {vi for p in fs_polys[f2] if p.center.x * side > 0.005 for vi in p.vertices}
        pts = [body.data.vertices[vi].co for vi in (v1 & v2)]
        return sum(pts, Vector()) / len(pts)

    hip_l = fs_b(258, 256, +1)
    y_shift = hip_l.y
    for o in (body, eye_l, eye_r):
        for v in o.data.vertices:
            v.co.y -= y_shift
        o.data.update()

    sh_l = fs_b(260, 263, +1)
    el_l = fs_b(263, 262, +1)
    wr_l = fs_b(262, 273, +1)
    hip_l = fs_b(258, 256, +1)
    kn_l = fs_b(256, 257, +1)
    an_l = fs_b(257, 288, +1)

    # Temporary A-Pose Helper Armature -> Bone Heat -> Rotate arms cleanly to TRUE T-Pose -> Bake!
    ad = bpy.data.armatures.new("TmpA_Data")
    aa = bpy.data.objects.new("TmpA", ad)
    bpy.context.scene.collection.objects.link(aa)
    bpy.context.view_layer.objects.active = aa
    aa.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = ad.edit_bones

    def _b(bn, h, t, p=None):
        b = eb.new(bn)
        b.head = Vector(h)
        b.tail = Vector(t)
        if p:
            b.parent = eb[p]
        return b

    _b("Hips", (0, 0, hip_l.z), (0, 0, hip_l.z + 0.16), None)
    _b("Spine", (0, 0, hip_l.z + 0.16), (0, 0, sh_l.z - 0.12), "Hips")
    _b("Chest", (0, 0, sh_l.z - 0.12), (0, 0, sh_l.z + 0.07), "Spine")
    _b("Neck", (0, 0, sh_l.z + 0.07), (0, 0, sh_l.z + 0.16), "Chest")
    _b("Head", (0, 0, sh_l.z + 0.16), (0, 0, target_h), "Neck")
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        sh = Vector((sgn * abs(sh_l.x), sh_l.y, sh_l.z))
        el = Vector((sgn * abs(el_l.x), el_l.y, el_l.z))
        wr = Vector((sgn * abs(wr_l.x), wr_l.y, wr_l.z))
        ht = wr + (wr - el).normalized() * 0.14
        _b(f"Shoulder.{side}", (sgn * 0.055, sh.y, sh.z), sh, "Chest")
        _b(f"UpperArm.{side}", sh, el, f"Shoulder.{side}")
        _b(f"Forearm.{side}", el, wr, f"UpperArm.{side}")
        _b(f"Hand.{side}", wr, ht, f"Forearm.{side}")
        hp = Vector((sgn * abs(hip_l.x), hip_l.y, hip_l.z))
        kn = Vector((sgn * abs(kn_l.x), kn_l.y, kn_l.z))
        an = Vector((sgn * abs(an_l.x), an_l.y, an_l.z))
        _b(f"Thigh.{side}", hp, kn, "Hips")
        _b(f"Shin.{side}", kn, an, f"Thigh.{side}")
        _b(f"Foot.{side}", an, (hp.x, an.y - 0.14, 0.02), f"Shin.{side}")
    bpy.ops.object.mode_set(mode="OBJECT")

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    aa.select_set(True)
    bpy.context.view_layer.objects.active = aa
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")

    for side, sgn in (("L", 1.0), ("R", -1.0)):
        pb_u = aa.pose.bones[f"UpperArm.{side}"]
        pb_f = aa.pose.bones[f"Forearm.{side}"]
        pb_u.rotation_mode = "QUATERNION"
        pb_f.rotation_mode = "QUATERNION"
        bu = aa.data.bones[f"UpperArm.{side}"]
        cur_u = (bu.tail_local - bu.head_local).normalized()
        tgt = Vector((sgn, 0.0, 0.0))
        q_w = cur_u.rotation_difference(tgt)
        mr = bu.matrix_local.to_3x3()
        pb_u.rotation_quaternion = (mr.inverted() @ q_w.to_matrix() @ mr).to_quaternion()
        bpy.context.view_layer.update()
        cur_f = (pb_f.tail - pb_f.head).normalized()
        q_fw = cur_f.rotation_difference(tgt)
        mf = pb_f.matrix.to_3x3()
        pb_f.rotation_quaternion = (mf.inverted() @ q_fw.to_matrix() @ mf).to_quaternion()
        bpy.context.view_layer.update()

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.modifier_apply(modifier=next(md.name for md in body.modifiers if md.type == "ARMATURE"))
    body.parent = None
    body.vertex_groups.clear()
    bpy.data.objects.remove(aa, do_unlink=True)

    # Measure exact head/eye/arm/ankle metrics on the baked T-pose base mesh
    head_vs = [body.data.vertices[vi].co for p, d in zip(body.data.polygons, body.data.attributes.get(".sculpt_face_set").data) if d.value in (44, 46, 49) for vi in p.vertices]
    ec_l = sum((v.co for v in eye_l.data.vertices), Vector()) / len(eye_l.data.vertices)
    upper_arm_len = (el_l - sh_l).length
    forearm_len = (wr_l - el_l).length
    metrics = {
        "z_top": max(v.z for v in head_vs),
        "z_bot": min(v.z for v in head_vs),
        "y_front": min(v.y for v in head_vs),
        "y_back": max(v.y for v in head_vs),
        "hc_y": 0.5 * (min(v.y for v in head_vs) + max(v.y for v in head_vs)),
        "hc_z": 0.5 * (max(v.z for v in head_vs) + min(v.z for v in head_vs)) + 0.01,
        "ec_l": ec_l,
        "sh_x": abs(sh_l.x),
        "sh_z": sh_l.z,
        "el_x": abs(sh_l.x) + upper_arm_len,
        "wr_x": abs(sh_l.x) + upper_arm_len + forearm_len,
        "head_z": sh_l.z + 0.125,
        "hip_x": max(0.085, abs(hip_l.x)),
        "hip_z": hip_l.z,
        "kn_z": kn_l.z,
        "an_x": abs(an_l.x),
        "an_z": an_l.z,
        "target_h": target_h,
    }
    return body, eye_l, eye_r, metrics


# ---------------------------------------------------------------------------
# Tailored 3D Garment Extraction Directly Over Real Sculpted Anatomy
# ---------------------------------------------------------------------------
def extract_draped_garment(
    src_obj: bpy.types.Object,
    name: str,
    fs_ids: set[int],
    inflate: float = 0.014,
    smooth_iters: int = 8,
    solidify: float = 0.006,
    mat: bpy.types.Material | None = None,
    z_min: float | None = None,
    z_max: float | None = None,
    abs_x_max: float | None = None,
    relax_waist: bool = False,
    relax_legs: bool = False,
    wide_trousers: bool = False,
    open_v_front: bool = False,
    decimate_ratio: float = 0.52,
) -> bpy.types.Object:
    dup = src_obj.copy()
    dup.data = src_obj.data.copy()
    dup.name = name
    bpy.context.scene.collection.objects.link(dup)

    fs_a = dup.data.attributes.get(".sculpt_face_set")
    bm = bmesh.new()
    bm.from_mesh(dup.data)
    bm.faces.ensure_lookup_table()
    to_del = []
    for f, d in zip(bm.faces, fs_a.data):
        keep = d.value in fs_ids
        c = f.calc_center_median()
        if keep and z_min is not None and c.z < z_min:
            keep = False
        if keep and z_max is not None and c.z > z_max:
            keep = False
        if keep and abs_x_max is not None and abs(c.x) > abs_x_max:
            keep = False
        if keep and open_v_front and c.y < -0.025:
            # Open V-front jacket/blazer/cardigan cleanly revealing inner shirt & tie!
            v_half = 0.042 + 0.025 * smoothstep(1.05, 1.28, c.z)
            if abs(c.x) < v_half:
                keep = False
        if not keep:
            to_del.append(f)
    bmesh.ops.delete(bm, geom=to_del, context="FACES")

    for _ in range(smooth_iters):
        bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.48, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()

    for v in bm.verts:
        extra = 0.0
        if relax_waist and 0.78 <= v.co.z <= 1.12 and abs(v.co.x) < 0.20:
            extra += 0.017 * math.exp(-((v.co.z - 0.94) / 0.11) ** 2)
        if relax_legs and 0.11 <= v.co.z <= 0.72:
            extra += 0.012 * math.exp(-((v.co.z - 0.44) / 0.16) ** 2) + 0.007
        if wide_trousers and 0.08 <= v.co.z <= 0.70:
            # Graceful flowing wide Vietnamese Áo Dài silk trousers!
            extra += 0.010 + 0.028 * smoothstep(0.66, 0.12, v.co.z)
        v.co += v.normal * (inflate + extra)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(dup.data)
    bm.free()

    if solidify > 0:
        sol = dup.modifiers.new("Solidify", "SOLIDIFY")
        sol.thickness = solidify
        sol.offset = 1.0
        bpy.context.view_layer.objects.active = dup
        dup.select_set(True)
        bpy.ops.object.modifier_apply(modifier="Solidify")
        dup.select_set(False)

    if 0.25 < decimate_ratio < 0.99:
        dec = dup.modifiers.new("Decimate", "DECIMATE")
        dec.ratio = decimate_ratio
        bpy.context.view_layer.objects.active = dup
        dup.select_set(True)
        bpy.ops.object.modifier_apply(modifier="Decimate")
        dup.select_set(False)

    apply_box_uvs(dup.data)
    dup.data.materials.clear()
    if mat:
        dup.data.materials.append(mat)
    return dup


def build_sculpted_shoes(
    name: str,
    m_shoe: bpy.types.Material,
    m_sole: bpy.types.Material,
    m_acc: bpy.types.Material,
    lx_val: float = 0.095,
    female: bool = False,
    is_dress: bool = False,
) -> bpy.types.Object:
    bm = bmesh.new()
    s = 0.92 if female else 1.0
    for sx in (1.0, -1.0):
        lx = sx * lx_val
        slices = [
            ( 0.085 * s, 0.035 * s, 0.007, 0.094 if not is_dress else 0.080),
            ( 0.060 * s, 0.047 * s, 0.000, 0.104 if not is_dress else 0.086),
            ( 0.012 * s, 0.051 * s, 0.000, 0.100 if not is_dress else 0.080),
            (-0.042 * s, 0.054 * s, 0.000, 0.090 if not is_dress else 0.072),
            (-0.095 * s, 0.056 * s, 0.000, 0.071 if not is_dress else 0.058),
            (-0.140 * s, 0.049 * s, 0.003, 0.051 if not is_dress else 0.044),
            (-0.168 * s, 0.033 * s, 0.009, 0.037 if not is_dress else 0.032),
            (-0.178 * s, 0.017 * s, 0.015, 0.024 if not is_dress else 0.021),
        ]
        s_r, u_r = [], []
        for y, hw, zb, zt in slices:
            zm = zb + (0.018 if is_dress else 0.026)
            sr, ur = [], []
            for i in range(16):
                a = 2.0 * math.pi * i / 16
                ca, sa = math.cos(a), math.sin(a)
                sr.append((lx + ca * hw * 1.05, y, zb + (sa * 0.5 + 0.5) * (zm - zb)))
                tf = 0.78 if sa > 0 else 1.0
                ur.append((lx + ca * hw * tf, y, (zm - 0.004) + (sa * 0.5 + 0.5) * max(0.012, zt - zm + 0.004)))
            s_r.append(sr)
            u_r.append(ur)
        loft_rings(bm, s_r, True, True, 1)
        loft_rings(bm, u_r, True, True, 0)
        if not is_dress:
            for ly, lz in ((-0.088, 0.078), (-0.064, 0.086), (-0.040, 0.093)):
                add_bevel_box_bm(bm, (0.048 * s, 0.010, 0.006), (lx, ly * s, lz), 1, bevel=0.002)
            add_bevel_box_bm(bm, (0.032 * s, 0.010, 0.018), (lx, 0.064 * s, 0.098), 2, bevel=0.003)
    return _finalize_bmesh(name, bm, [m_shoe, m_sole, m_acc])


def build_pleated_skirt_or_aodai(
    name: str,
    style: str,
    mats: list[bpy.types.Material],
    hip_z: float,
) -> bpy.types.Object | None:
    if style in ("sweater_skirt", "cardigan_skirt_tote", "thth_uniform"):
        bm = bmesh.new()
        n_p, pleats = 36, 12
        # Clean waist anchored right around real female hip_z + flared sinusoidal pleats!
        z_top = hip_z + 0.165
        rows = [
            (z_top,        0.132, 0.096, 0.002, 0),
            (z_top - 0.06, 0.158, 0.114, 0.006, 0),
            (z_top - 0.14, 0.194, 0.142, 0.011, 0),
            (z_top - 0.22, 0.228, 0.166, 0.015, 0),
            (z_top - 0.28, 0.246, 0.180, 0.016, 1),
            (z_top - 0.30, 0.252, 0.184, 0.016, 0),
            (z_top - 0.295, 0.236, 0.172, 0.010, 0),
        ]
        rings = [
            [(math.cos(2.0 * math.pi * i / n_p) * rx * (1.0 + (amp / rx) * math.sin(2.0 * math.pi * i / n_p * pleats)),
              0.002 + math.sin(2.0 * math.pi * i / n_p) * ry * (1.0 + (amp / rx) * math.sin(2.0 * math.pi * i / n_p * pleats)),
              z)
             for i in range(n_p)]
            for z, rx, ry, amp, _ in rows
        ]
        loft_rings(bm, rings, False, False, row_mats=[r[4] for r in rows[:-1]])
        return _finalize_bmesh(name, bm, mats)

    if style == "ao_dai":
        bm = bmesh.new()
        z_w = hip_z + 0.145
        for side_y in (-1.0, 1.0):
            nx, nz = 10, 8
            gf, gb = [], []
            for j in range(nz):
                t = j / float(nz - 1)
                z = z_w - t * 0.50
                hw = 0.116 + t * 0.050
                y_b = side_y * (0.104 + t * 0.082 + 0.015 * math.sin(t * math.pi))
                rf, rb = [], []
                for i in range(nx):
                    u = (i / float(nx - 1)) * 2.0 - 1.0
                    yc = y_b - side_y * (0.030 * (1.0 - 0.45 * t) * (u * u))
                    rf.append(bm.verts.new((u * hw, yc, z)))
                    rb.append(bm.verts.new((u * hw, yc - side_y * 0.008, z)))
                gf.append(rf)
                gb.append(rb)
            for j in range(nz - 1):
                for i in range(nx - 1):
                    if side_y < 0:
                        f1 = bm.faces.new((gf[j][i], gf[j][i + 1], gf[j + 1][i + 1], gf[j + 1][i]))
                        f2 = bm.faces.new((gb[j][i + 1], gb[j][i], gb[j + 1][i], gb[j + 1][i + 1]))
                    else:
                        f1 = bm.faces.new((gf[j][i + 1], gf[j][i], gf[j + 1][i], gf[j + 1][i + 1]))
                        f2 = bm.faces.new((gb[j][i], gb[j][i + 1], gb[j + 1][i + 1], gb[j + 1][i]))
                    f1.material_index = 0
                    f2.material_index = 0
                    f1.smooth = True
                    f2.smooth = True
        return _finalize_bmesh(name, bm, mats)

    if style == "lecturer_jade":
        bm = bmesh.new()
        n_p = 28
        z_w = hip_z + 0.145
        rows = [(z_w, 0.136, 0.100, 0), (z_w - 0.08, 0.164, 0.120, 0), (z_w - 0.15, 0.184, 0.136, 1), (z_w - 0.17, 0.188, 0.140, 0)]
        rings = [[(math.cos(2.0 * math.pi * i / n_p) * rx, 0.002 + math.sin(2.0 * math.pi * i / n_p) * ry, z) for i in range(n_p)] for z, rx, ry, _ in rows]
        loft_rings(bm, rings, False, False, row_mats=[r[3] for r in rows[:-1]])
        return _finalize_bmesh(name, bm, mats)

    if style in ("chef_apron", "canteen_apron"):
        bm = bmesh.new()
        nx, nz = 12, 6
        z_w = hip_z + 0.145
        gf, gb = [], []
        for j in range(nz):
            t = j / float(nz - 1)
            z = z_w - t * 0.28
            span = math.radians(150.0 - t * 14.0)
            rx = 0.166 + t * 0.022
            ry = 0.120 + t * 0.026
            rf, rb = [], []
            for i in range(nx):
                u = (i / float(nx - 1)) - 0.5
                ang = -math.pi * 0.5 + u * span
                px, py = math.cos(ang) * rx, math.sin(ang) * ry
                rf.append(bm.verts.new((px, py, z)))
                rb.append(bm.verts.new((px * 0.94, py * 0.94, z)))
            gf.append(rf)
            gb.append(rb)
        for j in range(nz - 1):
            for i in range(nx - 1):
                f1 = bm.faces.new((gf[j][i], gf[j][i + 1], gf[j + 1][i + 1], gf[j + 1][i]))
                f2 = bm.faces.new((gb[j][i + 1], gb[j][i], gb[j + 1][i], gb[j + 1][i + 1]))
                f1.material_index = 1
                f2.material_index = 1
                f1.smooth = True
                f2.smooth = True
        add_bevel_box_bm(bm, (0.142, 0.016, 0.074), (0.0, -0.138, z_w - 0.14), 1, rot_deg=(-8, 0, 0), bevel=0.005)
        add_bevel_box_bm(bm, (0.134, 0.010, 0.010), (0.0, -0.147, z_w - 0.105), 0, rot_deg=(-8, 0, 0), bevel=0.003)
        return _finalize_bmesh(name, bm, mats)

    return None


# ---------------------------------------------------------------------------
# Sculpted Pixar Hair (12 Styles) + 3D Eyebrows + Lash Rim + Clear Glasses
# ---------------------------------------------------------------------------
def build_hair_brows_glasses(
    nm: str,
    spec: dict[str, Any],
    metrics: dict[str, Any],
    m_hair: bpy.types.Material,
    m_acc: bpy.types.Material,
    m_metal: bpy.types.Material,
    m_dark: bpy.types.Material,
) -> tuple[bpy.types.Object | None, bpy.types.Object | None, bpy.types.Object]:
    """Returns (hair_top_toggleable, hair_ahoge_toggleable, head_details_brows_lashes_glasses_lowhair)."""
    z_top = metrics["z_top"]
    y_front = metrics["y_front"]
    hc_y = metrics["hc_y"]
    hc_z = metrics["hc_z"]
    ec_l = metrics["ec_l"]
    hc = (0.0, hc_y, hc_z)
    hs = spec["hair_style"]
    h_mats = [m_hair, m_acc, m_metal, m_dark]

    bm_top = bmesh.new()
    bm_aho = bmesh.new()
    bm_det = bmesh.new()

    def add_crown_dome(bm: bmesh.types.BMesh, rx=0.104, ry=0.114, rz=0.092, dz=-0.070) -> None:
        tmp = bmesh.new()
        bmesh.ops.create_uvsphere(tmp, u_segments=24, v_segments=12, radius=1.0)
        for v in tmp.verts:
            ux, uy, uz = v.co.x, v.co.y, v.co.z
            if uz < -0.15:
                uz = -0.15 + (uz + 0.15) * 0.25
            v.co = Vector((ux * rx, hc_y + 0.014 + uy * ry, z_top + dz + uz * rz))
        vmap = {v: bm.verts.new(v.co) for v in tmp.verts}
        for f in tmp.faces:
            nf = bm.faces.new([vmap[v] for v in f.verts])
            nf.material_index = 0
            nf.smooth = True
        tmp.free()

    def add_back_hair_locks(bm: bmesh.types.BMesh, z_end_off=-0.188, w0=0.033, flare=0.0) -> None:
        for ang_deg in range(-78, 82, 20):
            ar = math.radians(ang_deg)
            sa, ca = math.sin(ar), math.cos(ar)
            add_hair_lock(
                bm,
                [
                    (0.0, hc_y + 0.014, z_top + 0.015),
                    (sa * 0.090, hc_y + ca * 0.096, z_top - 0.038),
                    (sa * (0.105 + flare * 0.5), hc_y + ca * (0.112 + flare * 0.5), z_top - 0.118),
                    (sa * (0.082 + flare), hc_y + ca * (0.092 + flare), z_top + z_end_off),
                ],
                w0,
                0.016,
                hc=hc,
                mat_idx=0,
            )

    part_pt = (-0.018, hc_y - 0.004, z_top + 0.018)

    if hs == "wavy_tuft":
        add_crown_dome(bm_top)
        add_back_hair_locks(bm_det, -0.185)
        for pts, w0, t0 in (
            ([part_pt, (-0.048, y_front + 0.025, z_top - 0.012), (-0.076, y_front + 0.010, z_top - 0.056), (-0.088, y_front + 0.028, z_top - 0.094)], 0.032, 0.017),
            ([part_pt, (-0.018, y_front + 0.014, z_top - 0.010), (-0.040, y_front - 0.008, z_top - 0.056), (-0.055, y_front + 0.004, z_top - 0.088)], 0.036, 0.018),
            ([part_pt, (0.014, y_front + 0.012, z_top - 0.008), (0.012, y_front - 0.014, z_top - 0.054), (0.002, y_front - 0.004, z_top - 0.086)], 0.039, 0.019),
            ([part_pt, (0.044, y_front + 0.018, z_top - 0.010), (0.060, y_front - 0.002, z_top - 0.056), (0.062, y_front + 0.012, z_top - 0.090)], 0.035, 0.018),
            ([part_pt, (0.072, y_front + 0.030, z_top - 0.016), (0.094, y_front + 0.024, z_top - 0.062), (0.098, y_front + 0.045, z_top - 0.100)], 0.031, 0.016),
            ([(-0.024, hc_y + 0.014, z_top + 0.014), (-0.082, hc_y - 0.024, z_top - 0.030), (-0.102, hc_y - 0.030, z_top - 0.084), (-0.096, hc_y - 0.012, z_top - 0.128)], 0.027, 0.014),
            ([(0.024, hc_y + 0.014, z_top + 0.014), (0.084, hc_y - 0.022, z_top - 0.030), (0.102, hc_y - 0.026, z_top - 0.084), (0.098, hc_y - 0.010, z_top - 0.128)], 0.027, 0.014),
        ):
            add_hair_lock(bm_top, pts, w0, t0, hc=hc, mat_idx=0)
        add_hair_lock(bm_aho, [(0.005, hc_y, z_top + 0.012), (0.018, hc_y - 0.014, z_top + 0.048), (0.038, hc_y - 0.026, z_top + 0.072)], 0.015, 0.010, w1=0.003, t1=0.003, segs_u=6, segs_c=6, hc=hc)

    elif hs == "swept_pomp":
        add_crown_dome(bm_top)
        add_back_hair_locks(bm_det, -0.180)
        for dx, dz, w0 in ((-0.048, 0.000, 0.034), (0.000, 0.014, 0.044), (0.048, 0.004, 0.036)):
            add_hair_lock(bm_top, [(dx - 0.018, hc_y + 0.015, z_top + 0.012 + dz), (dx, y_front + 0.035, z_top + 0.032 + dz), (dx + 0.016, y_front - 0.014, z_top - 0.018 + dz), (dx + 0.026, y_front - 0.008, z_top - 0.058)], w0, 0.022, hc=hc)

    elif hs in ("neat_part", "clean_swept", "short_neat"):
        add_crown_dome(bm_top, rz=0.088)
        add_back_hair_locks(bm_det, -0.180)
        sw = -1.0 if hs == "neat_part" else 1.0
        for off, w0 in ((-0.068, 0.030), (-0.032, 0.034), (0.004, 0.038), (0.040, 0.034), (0.072, 0.030)):
            add_hair_lock(
                bm_top,
                [(off * 0.4, hc_y, z_top + 0.016), (off + sw * 0.012, y_front + 0.018, z_top - 0.014), (off + sw * 0.022, y_front - 0.006, z_top - 0.056), (off + sw * 0.028, y_front + 0.004, z_top - 0.084)],
                w0,
                0.016,
                hc=hc,
            )

    elif hs in ("layered_bob", "short_bob_thth"):
        add_crown_dome(bm_top, rx=0.102, ry=0.110)
        add_back_hair_locks(bm_det, -0.235, w0=0.035, flare=0.018)
        for sx in (-1.0, 1.0):
            for dy_o, w0 in ((-0.018, 0.030), (0.022, 0.034), (0.062, 0.034)):
                add_hair_lock(
                    bm_det,
                    [(sx * 0.050, hc_y + dy_o * 0.4, z_top + 0.010), (sx * 0.104, hc_y + dy_o, z_top - 0.055), (sx * 0.118, hc_y + dy_o, z_top - 0.145), (sx * 0.104, hc_y + dy_o - 0.008, z_top - 0.228)],
                    w0,
                    0.017,
                    hc=hc,
                )
        for bx, w0 in ((-0.052, 0.030), (-0.016, 0.034), (0.020, 0.034), (0.054, 0.030)):
            add_hair_lock(bm_top, [(bx * 0.5, hc_y, z_top + 0.014), (bx, y_front + 0.016, z_top - 0.016), (bx * 1.12, y_front - 0.008, z_top - 0.058), (bx * 1.14, y_front + 0.002, z_top - 0.088)], w0, 0.015, hc=hc)
        clip_m = 2 if hs == "layered_bob" else 1
        clip_x = 0.086 if hs == "layered_bob" else -0.086
        add_bevel_box_bm(bm_top, (0.036, 0.010, 0.012), (clip_x, y_front + 0.028, z_top - 0.048), clip_m, rot_deg=(0, 10, -26 if clip_x > 0 else 26), bevel=0.003)

    elif hs == "high_ponytail":
        add_crown_dome(bm_top, rx=0.104, ry=0.112)
        add_back_hair_locks(bm_det, -0.175, w0=0.032)
        for bx, w0 in ((-0.068, 0.032), (-0.032, 0.036), (0.004, 0.038), (0.038, 0.036), (0.070, 0.032)):
            add_hair_lock(bm_top, [(bx * 0.45, hc_y, z_top + 0.015), (bx, y_front + 0.014, z_top - 0.014), (bx * 1.08, y_front - 0.008, z_top - 0.056), (bx * 1.10, y_front + 0.002, z_top - 0.088)], w0, 0.016, hc=hc)
        add_torus_bm(bm_det, 0.034, 0.013, (0.0, hc_y + 0.118, z_top - 0.042), 1, rot_deg=(70, 0, 0), maj_s=16, min_s=7)
        for dx, dz, w0 in ((-0.020, 0.0, 0.030), (0.0, 0.010, 0.038), (0.020, 0.0, 0.030)):
            add_hair_lock(bm_det, [(dx * 0.3, hc_y + 0.120, z_top - 0.042), (dx * 0.8, hc_y + 0.178, z_top - 0.052 + dz), (dx * 1.0, hc_y + 0.198, z_top - 0.135), (dx * 0.7, hc_y + 0.185, z_top - 0.240)], w0, 0.022, w1=0.008, hc=hc)

    elif hs == "long_straight":
        add_crown_dome(bm_top, rx=0.104, ry=0.112)
        for ang_deg in range(-68, 72, 17):
            ar = math.radians(ang_deg)
            sa, ca = math.sin(ar), math.cos(ar)
            add_hair_lock(
                bm_det,
                [
                    (0.0, hc_y + 0.014, z_top + 0.014),
                    (sa * 0.102, hc_y + ca * 0.108, z_top - 0.055),
                    (sa * 0.118, hc_y + 0.035 + ca * 0.108, z_top - 0.175),
                    (sa * 0.112, hc_y + 0.068 + ca * 0.098, z_top - 0.305),
                ],
                0.036,
                0.016,
                w1=0.015,
                hc=hc,
            )
        for sx in (-1.0, 1.0):
            add_hair_lock(bm_top, [(0.0, hc_y, z_top + 0.014), (sx * 0.042, y_front + 0.012, z_top - 0.018), (sx * 0.078, y_front - 0.002, z_top - 0.068), (sx * 0.092, y_front + 0.018, z_top - 0.108)], 0.030, 0.015, hc=hc)
            add_hair_lock(bm_det, [(sx * 0.052, hc_y - 0.005, z_top + 0.008), (sx * 0.106, hc_y - 0.010, z_top - 0.065), (sx * 0.114, hc_y, z_top - 0.165), (sx * 0.104, hc_y + 0.015, z_top - 0.245)], 0.028, 0.015, hc=hc)

    elif hs == "refined_bun":
        add_crown_dome(bm_top, rx=0.102, ry=0.110)
        add_back_hair_locks(bm_det, -0.172, w0=0.028)
        add_sphere_bm(bm_det, (0.058, 0.052, 0.054), (0.0, hc_y + 0.132, z_top - 0.100), 0, segs=16, rings=10)
        add_torus_bm(bm_det, 0.046, 0.009, (0.0, hc_y + 0.108, z_top - 0.098), 1, rot_deg=(86, 0, 0), maj_s=16, min_s=7)
        for sx in (-1.0, 1.0):
            add_hair_lock(bm_top, [(0.0, hc_y, z_top + 0.014), (sx * 0.045, y_front + 0.014, z_top - 0.016), (sx * 0.088, y_front + 0.010, z_top - 0.060), (sx * 0.104, hc_y - 0.010, z_top - 0.106)], 0.032, 0.015, hc=hc)

    elif hs == "chef_cap":
        add_back_hair_locks(bm_det, -0.175, w0=0.028)
        add_sphere_bm(bm_top, (0.118, 0.124, 0.082), (0.0, hc_y + 0.006, z_top - 0.016), 1, segs=20, rings=12)
        add_bevel_box_bm(bm_top, (0.132, 0.090, 0.014), (0.0, y_front - 0.020, z_top - 0.032), 1, rot_deg=(8, 0, 0), bevel=0.005)
        for sx in (-1.0, 1.0):
            add_spline_tube(bm_det, [(sx * 0.006, ec_l.y - 0.034, ec_l.z - 0.052, 0.0085), (sx * 0.026, ec_l.y - 0.030, ec_l.z - 0.056, 0.0070), (sx * 0.042, ec_l.y - 0.020, ec_l.z - 0.062, 0.0040)], mat_idx=0, segs_c=7, flip=(sx < 0))

    elif hs == "guard_kepi":
        add_back_hair_locks(bm_det, -0.175, w0=0.028)
        kepi_rings = [
            [(math.cos(2.0 * math.pi * i / 22) * r, hc_y + 0.006 + math.sin(2.0 * math.pi * i / 22) * (r * 1.04), z) for i in range(22)]
            for z, r in ((z_top - 0.042, 0.110), (z_top - 0.008, 0.116), (z_top + 0.038, 0.130))
        ]
        loft_rings(bm_top, kepi_rings, True, True, 1)
        add_torus_bm(bm_top, 0.113, 0.006, (0.0, hc_y + 0.006, z_top - 0.036), 2, maj_s=22, min_s=6)
        add_sphere_bm(bm_top, (0.016, 0.008, 0.018), (0.0, y_front - 0.016, z_top - 0.006), 2, segs=10, rings=7)
        add_bevel_box_bm(bm_top, (0.134, 0.090, 0.012), (0.0, y_front - 0.024, z_top - 0.040), 3, rot_deg=(12, 0, 0), bevel=0.005)

    # Expressive 3D Sculpted Eyebrows + Clean Upper Eyelash Rim (proud of both male & female brow ridges!)
    for sx in (-1.0, 1.0):
        ex = sx * abs(ec_l.x)
        by = ec_l.y - 0.041
        bz = ec_l.z + 0.028
        add_hair_lock(
            bm_det,
            [(ex - sx * 0.020, by - 0.004, bz - 0.002), (ex + sx * 0.002, by - 0.005, bz + 0.006), (ex + sx * 0.024, by + 0.006, bz - 0.002)],
            0.0056,
            0.0036,
            w1=0.002,
            t1=0.002,
            segs_u=6,
            segs_c=6,
            hc=hc,
            mat_idx=0,
        )
        # Upper lash line hugging real upper eyelid rim cleanly above bright iris!
        ly = ec_l.y - 0.036
        lz = ec_l.z + 0.015
        add_hair_lock(
            bm_det,
            [(ex - sx * 0.014, ly - 0.002, lz - 0.004), (ex, ly - 0.004, lz + 0.003), (ex + sx * 0.016, ly + 0.003, lz - 0.003)],
            0.0020,
            0.0016,
            w1=0.001,
            t1=0.001,
            segs_u=6,
            segs_c=6,
            hc=hc,
            mat_idx=3,
        )

    # Clear 3D Metallic Glasses (+48mm proud of eyeball center — zero brow clip!)
    gl = spec.get("glasses", "none")
    gy = ec_l.y - 0.048
    if gl == "round_gold":
        gr, gt = 0.027, 0.0030
        for sx in (-1.0, 1.0):
            ex = sx * abs(ec_l.x)
            add_torus_bm(bm_det, gr, gt, (ex, gy, ec_l.z - 0.002), 2, rot_deg=(90, 0, 0), maj_s=22, min_s=6)
            add_spline_tube(bm_det, [(ex + sx * gr, gy, ec_l.z + 0.001, 0.0024), (sx * 0.098, hc_y - 0.02, ec_l.z + 0.003, 0.0024), (sx * 0.104, hc_y + 0.026, ec_l.z + 0.007, 0.0024)], mat_idx=2, segs_c=6, flip=(sx < 0))
        add_spline_tube(bm_det, [(-abs(ec_l.x) + gr, gy, ec_l.z + 0.003, 0.0024), (abs(ec_l.x) - gr, gy, ec_l.z + 0.003, 0.0024)], mat_idx=2, segs_c=6)
    elif gl == "rect_silver":
        for sx in (-1.0, 1.0):
            ex = sx * abs(ec_l.x)
            add_bevel_box_bm(bm_det, (0.056, 0.006, 0.0055), (ex, gy, ec_l.z + 0.015), 2, bevel=0.0015)
            add_bevel_box_bm(bm_det, (0.056, 0.006, 0.0055), (ex, gy, ec_l.z - 0.018), 2, bevel=0.0015)
            add_bevel_box_bm(bm_det, (0.0055, 0.006, 0.036), (ex - sx * 0.026, gy, ec_l.z - 0.0015), 2, bevel=0.0015)
            add_bevel_box_bm(bm_det, (0.0055, 0.006, 0.036), (ex + sx * 0.026, gy, ec_l.z - 0.0015), 2, bevel=0.0015)
            add_spline_tube(bm_det, [(ex + sx * 0.027, gy, ec_l.z + 0.001, 0.0022), (sx * 0.098, hc_y - 0.02, ec_l.z + 0.003, 0.0022), (sx * 0.104, hc_y + 0.026, ec_l.z + 0.007, 0.0022)], mat_idx=2, segs_c=6, flip=(sx < 0))
        add_spline_tube(bm_det, [(-abs(ec_l.x) + 0.026, gy, ec_l.z + 0.003, 0.0022), (abs(ec_l.x) - 0.026, gy, ec_l.z + 0.003, 0.0022)], mat_idx=2, segs_c=6)

    o_top = _finalize_bmesh(f"{nm}_HairTop", bm_top, h_mats) if len(bm_top.faces) > 0 else None
    o_aho = _finalize_bmesh(f"{nm}_HairAhoge", bm_aho, h_mats) if len(bm_aho.faces) > 0 else None
    o_det = _finalize_bmesh(f"{nm}_HeadDetails", bm_det, h_mats)
    for bmt, ot in ((bm_top, o_top), (bm_aho, o_aho)):
        if ot is None:
            bmt.free()
    return o_top, o_aho, o_det


# ---------------------------------------------------------------------------
# Sculpted Outfit Accessories (Hood Cowl, Pocket, Ties, Collars, Backpacks, Tote)
# ---------------------------------------------------------------------------
def build_outfit_accessories(
    nm: str,
    spec: dict[str, Any],
    metrics: dict[str, Any],
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object | None:
    style = spec["style"]
    sh_z = metrics["sh_z"]
    hip_z = metrics["hip_z"]
    bm = bmesh.new()
    # slots: 0=top, 1=accent, 2=sleeve, 3=dark, 4=metal, 5=extra(pack/blazer/tote)
    det_mats = [mats["top"], mats["accent"], mats["sleeve"], mats["dark"], mats["metal"], mats["extra"]]

    if style == "hoodie_backpack":
        # Cozy draped hood cowl resting cleanly behind neck/upper back!
        hood_rings = [
            [(math.cos(2.0 * math.pi * i / 18) * rx, cy + math.sin(2.0 * math.pi * i / 18) * ry, cz) for i in range(18)]
            for cy, cz, rx, ry in (
                (0.015, sh_z + 0.088, 0.084, 0.074),
                (0.068, sh_z + 0.066, 0.112, 0.068),
                (0.125, sh_z + 0.036, 0.118, 0.050),
                (0.155, sh_z - 0.002, 0.098, 0.030),
            )
        ]
        loft_rings(bm, hood_rings, True, True, 0)
        # Kangaroo pocket cleanly proud on hoodie belly
        add_bevel_box_bm(bm, (0.215, 0.034, 0.105), (0.0, -0.118, hip_z + 0.165), 0, bevel=0.016, segments=2)
        for sx in (-0.036, 0.036):
            add_spline_tube(bm, [(sx, -0.090, sh_z + 0.065, 0.0055), (sx * 1.06, -0.118, sh_z + 0.015, 0.0055), (sx * 1.08, -0.124, sh_z - 0.052, 0.0055), (sx * 1.04, -0.118, sh_z - 0.105, 0.0055)], mat_idx=1, segs_c=6)
        # Campus backpack + curved shoulder straps proud of hoodie chest
        add_bevel_box_bm(bm, (0.245, 0.112, 0.305), (0.0, 0.175, sh_z - 0.145), 5, bevel=0.040, segments=3)
        add_bevel_box_bm(bm, (0.184, 0.042, 0.122), (0.0, 0.236, sh_z - 0.210), 1, bevel=0.014)
        for sx in (-0.114, 0.114):
            add_spline_tube(bm, [(sx, 0.130, sh_z + 0.010, 0.013), (sx, 0.045, sh_z + 0.072, 0.013), (sx, -0.055, sh_z + 0.068, 0.013), (sx, -0.132, sh_z - 0.015, 0.013), (sx, -0.136, sh_z - 0.145, 0.013)], mat_idx=5, segs_c=7, squash_z=0.55)

    elif style == "varsity_jacket":
        add_torus_bm(bm, 0.088, 0.018, (0.0, 0.004, sh_z + 0.072), 1, rot_deg=(12, 0, 0))
        add_bevel_box_bm(bm, (0.032, 0.018, 0.340), (0.0, -0.118, sh_z - 0.130), 1, bevel=0.005)
        for bz in (sh_z - 0.24, sh_z - 0.16, sh_z - 0.08, sh_z):
            add_sphere_bm(bm, (0.010, 0.007, 0.010), (0.0, -0.128, bz), 4, segs=8, rings=6)
        add_bevel_box_bm(bm, (0.056, 0.012, 0.056), (0.082, -0.118, sh_z - 0.040), 1, bevel=0.004)
        add_bevel_box_bm(bm, (0.036, 0.014, 0.036), (0.082, -0.120, sh_z - 0.040), 2, bevel=0.003)

    elif style == "sweater_skirt":
        for sx in (-1.0, 1.0):
            add_bevel_box_bm(bm, (0.082, 0.062, 0.016), (sx * 0.046, -0.044, sh_z + 0.075), 1, rot_deg=(14, sx * -16, sx * 12), bevel=0.005)
        for bz in (sh_z - 0.16, sh_z - 0.09, sh_z - 0.02):
            add_sphere_bm(bm, (0.009, 0.006, 0.009), (0.0, -0.118, bz), 1, segs=8, rings=6)

    elif style == "principal_blazer":
        add_bevel_box_bm(bm, (0.036, 0.024, 0.032), (0.0, -0.114, sh_z + 0.035), 1, bevel=0.005)
        add_bevel_box_bm(bm, (0.034, 0.014, 0.210), (0.0, -0.114, sh_z - 0.095), 1, bevel=0.004, taper_top_xy=(0.74, 1.0))
        add_bevel_box_bm(bm, (0.036, 0.010, 0.020), (0.105, -0.124, sh_z - 0.030), 0, rot_deg=(0, 10, 0), bevel=0.003)

    elif style == "chef_apron":
        add_torus_bm(bm, 0.084, 0.015, (0.0, 0.004, sh_z + 0.070), 0, rot_deg=(12, 0, 0))
        for sx in (-0.045, 0.045):
            for bz in (sh_z - 0.14, sh_z - 0.07, sh_z):
                add_sphere_bm(bm, (0.010, 0.007, 0.010), (sx, -0.122, bz), 3, segs=8, rings=6)

    elif style == "hcmue_pe":
        add_torus_bm(bm, 0.084, 0.015, (0.0, 0.004, sh_z + 0.070), 1, rot_deg=(12, 0, 0))
        ry_c = 0.122 if spec["female"] else 0.130
        add_bevel_box_bm(bm, (0.036, 0.010, 0.040), (0.084, -(ry_c + 0.002), sh_z - 0.008), 4, bevel=0.003)

    elif style == "ao_dai":
        r0 = [(math.cos(2.0 * math.pi * i / 22) * 0.064, 0.002 + math.sin(2.0 * math.pi * i / 22) * 0.062, sh_z + 0.064) for i in range(22)]
        r1 = [(math.cos(2.0 * math.pi * i / 22) * 0.060, 0.002 + math.sin(2.0 * math.pi * i / 22) * 0.058, sh_z + 0.102) for i in range(22)]
        loft_rings(bm, [r0, r1], False, False, 0)
        add_torus_bm(bm, 0.061, 0.0055, (0.0, 0.002, sh_z + 0.102), 1)
        for cx, cz in ((0.030, sh_z + 0.032), (0.062, sh_z + 0.004), (0.088, sh_z - 0.028)):
            add_sphere_bm(bm, (0.007, 0.005, 0.007), (cx, -0.114, cz), 1, segs=8, rings=6)

    elif style == "shirt_backpack":
        for sx in (-1.0, 1.0):
            add_bevel_box_bm(bm, (0.084, 0.060, 0.016), (sx * 0.048, -0.044, sh_z + 0.072), 0, rot_deg=(14, sx * -16, sx * 12), bevel=0.005)
        for bz in (sh_z - 0.21, sh_z - 0.14, sh_z - 0.07, sh_z):
            add_sphere_bm(bm, (0.008, 0.006, 0.008), (0.0, -0.122, bz), 1, segs=8, rings=6)
        add_bevel_box_bm(bm, (0.242, 0.108, 0.300), (0.0, 0.172, sh_z - 0.145), 5, bevel=0.038, segments=3)
        add_bevel_box_bm(bm, (0.180, 0.040, 0.120), (0.0, 0.232, sh_z - 0.210), 1, bevel=0.014)
        for sx in (-0.112, 0.112):
            add_spline_tube(bm, [(sx, 0.128, sh_z + 0.010, 0.012), (sx, 0.044, sh_z + 0.070, 0.012), (sx, -0.052, sh_z + 0.065, 0.012), (sx, -0.128, sh_z - 0.015, 0.012), (sx, -0.132, sh_z - 0.145, 0.012)], mat_idx=5, segs_c=6, squash_z=0.55)

    elif style == "cardigan_skirt_tote":
        add_bevel_box_bm(bm, (0.080, 0.195, 0.215), (0.210, 0.020, hip_z + 0.025), 5, rot_deg=(0, -6, 0), bevel=0.022, segments=2)
        add_bevel_box_bm(bm, (0.084, 0.199, 0.024), (0.210, 0.020, hip_z + 0.088), 0, rot_deg=(0, -6, 0), bevel=0.005)
        add_spline_tube(bm, [(-0.080, -0.035, sh_z + 0.068, 0.011), (-0.008, -0.120, sh_z - 0.065, 0.011), (0.105, -0.102, sh_z - 0.220, 0.011), (0.190, -0.018, hip_z + 0.120, 0.011)], mat_idx=5, segs_c=6, squash_z=0.55)

    elif style == "club_polo":
        for sx in (-1.0, 1.0):
            add_bevel_box_bm(bm, (0.086, 0.064, 0.016), (sx * 0.048, -0.044, sh_z + 0.072), 0, rot_deg=(14, sx * -16, sx * 12), bevel=0.005)
            add_bevel_box_bm(bm, (0.088, 0.012, 0.007), (sx * 0.050, -0.072, sh_z + 0.068), 1, rot_deg=(14, sx * -16, sx * 12), bevel=0.002)
        add_bevel_box_bm(bm, (0.042, 0.010, 0.042), (0.084, -0.120, sh_z - 0.028), 1, bevel=0.003)

    elif style == "security_guard":
        for sx in (-1.0, 1.0):
            add_bevel_box_bm(bm, (0.084, 0.062, 0.016), (sx * 0.048, -0.044, sh_z + 0.072), 0, rot_deg=(14, sx * -16, sx * 12), bevel=0.005)
            add_bevel_box_bm(bm, (0.070, 0.042, 0.012), (sx * 0.118, 0.0, sh_z + 0.072), 1, rot_deg=(0, sx * 10, 0), bevel=0.004)
            add_bevel_box_bm(bm, (0.068, 0.012, 0.064), (sx * 0.082, -0.120, sh_z - 0.045), 0, bevel=0.004)
        add_bevel_box_bm(bm, (0.032, 0.012, 0.040), (0.082, -0.128, sh_z - 0.046), 4, bevel=0.003)
        add_bevel_box_bm(bm, (0.036, 0.022, 0.032), (0.0, -0.120, sh_z + 0.032), 1, bevel=0.005)
        add_bevel_box_bm(bm, (0.032, 0.014, 0.205), (0.0, -0.118, sh_z - 0.092), 1, bevel=0.004, taper_top_xy=(0.76, 1.0))
        add_bevel_box_bm(bm, (0.048, 0.018, 0.032), (0.0, -0.114, hip_z + 0.135), 4, bevel=0.004)

    elif style == "lecturer_jade":
        r0 = [(math.cos(2.0 * math.pi * i / 22) * 0.064, 0.002 + math.sin(2.0 * math.pi * i / 22) * 0.062, sh_z + 0.062) for i in range(22)]
        r1 = [(math.cos(2.0 * math.pi * i / 22) * 0.060, 0.002 + math.sin(2.0 * math.pi * i / 22) * 0.058, sh_z + 0.098) for i in range(22)]
        loft_rings(bm, [r0, r1], False, False, 0)
        add_torus_bm(bm, 0.061, 0.0055, (0.0, 0.002, sh_z + 0.098), 1)
        add_sphere_bm(bm, (0.016, 0.009, 0.016), (0.078, -0.118, sh_z - 0.010), 4, segs=10, rings=7)

    elif style == "canteen_apron":
        add_bevel_box_bm(bm, (0.175, 0.018, 0.215), (0.0, -0.118, sh_z - 0.135), 1, bevel=0.008)
        add_torus_bm(bm, 0.084, 0.009, (0.0, -0.010, sh_z + 0.058), 1, rot_deg=(36, 0, 0))

    elif style == "thth_uniform":
        for sx in (-1.0, 1.0):
            add_bevel_box_bm(bm, (0.088, 0.066, 0.016), (sx * 0.048, -0.044, sh_z + 0.074), 1, rot_deg=(12, sx * -16, sx * 12), bevel=0.005)
            add_bevel_box_bm(bm, (0.078, 0.010, 0.006), (sx * 0.050, -0.072, sh_z + 0.072), 0, rot_deg=(12, sx * -16, sx * 12), bevel=0.002)
        add_bevel_box_bm(bm, (0.026, 0.016, 0.020), (0.0, -0.114, sh_z + 0.036), 1, bevel=0.004)
        for sx in (-1.0, 1.0):
            add_bevel_box_bm(bm, (0.036, 0.012, 0.024), (sx * 0.028, -0.112, sh_z + 0.034), 1, rot_deg=(0, 0, sx * -14), bevel=0.003)
        add_bevel_box_bm(bm, (0.232, 0.104, 0.290), (0.0, 0.168, sh_z - 0.140), 5, bevel=0.036, segments=3)
        add_bevel_box_bm(bm, (0.172, 0.038, 0.114), (0.0, 0.226, sh_z - 0.200), 0, bevel=0.012)
        for sx in (-0.104, 0.104):
            add_spline_tube(bm, [(sx, 0.122, sh_z + 0.010, 0.011), (sx, 0.042, sh_z + 0.068, 0.011), (sx, -0.048, sh_z + 0.062, 0.011), (sx, -0.122, sh_z - 0.015, 0.011), (sx, -0.126, sh_z - 0.140, 0.011)], mat_idx=5, segs_c=6, squash_z=0.55)

    if len(bm.faces) == 0:
        bm.free()
        return None
    return _finalize_bmesh(f"{nm}_Accessories", bm, det_mats)


# ---------------------------------------------------------------------------
# Add Real 3D glTF Morph Targets (`blink` + `mouthOpen`) to Artist-Sculpted Head!
# ---------------------------------------------------------------------------
def add_3d_face_morph_targets(body_obj: bpy.types.Object, ec_l: Vector) -> None:
    fs_a = body_obj.data.attributes.get(".sculpt_face_set")
    if fs_a is None:
        return
    # Gather vertices belonging to eyelid face sets (28, 37) and lip/jaw face sets (48, 49)
    eyelid_vs: set[int] = set()
    lip_vs: set[int] = set()
    jaw_vs: set[int] = set()
    for p, d in zip(body_obj.data.polygons, fs_a.data):
        if d.value in (28, 37):
            eyelid_vs.update(p.vertices)
        elif d.value == 48:
            lip_vs.update(p.vertices)
        elif d.value == 49:
            jaw_vs.update(p.vertices)

    if not lip_vs or not eyelid_vs:
        return
    lip_center_z = sum(body_obj.data.vertices[vi].co.z for vi in lip_vs) / len(lip_vs)

    # Create Basis + `blink` + `mouthOpen` Shape Keys (explicitly zeroed at rest so eyes stay WIDE OPEN!)
    body_obj.shape_key_add(name="Basis", from_mix=False)
    body_obj.data.shape_keys.use_relative = True
    sk_blink = body_obj.shape_key_add(name="blink", from_mix=False)
    sk_blink.value = 0.0
    for vi in eyelid_vs:
        co = body_obj.data.vertices[vi].co
        # Smoothly close upper eyelids downward toward eye midline ec_l.z!
        if co.z > ec_l.z + 0.001 and co.y < ec_l.y + 0.010:
            w = smoothstep(ec_l.z + 0.001, ec_l.z + 0.014, co.z) * (1.0 - smoothstep(ec_l.z + 0.016, ec_l.z + 0.032, co.z))
            sk_blink.data[vi].co = Vector((co.x, co.y - 0.003 * w, co.z - 0.017 * w))

    sk_mouth = body_obj.shape_key_add(name="mouthOpen", from_mix=False)
    sk_mouth.value = 0.0
    for vi in (lip_vs | jaw_vs):
        co = body_obj.data.vertices[vi].co
        # Open lower lip & drop chin smoothly for 3D lip-sync!
        if co.z < lip_center_z + 0.002 and co.y < ec_l.y + 0.020:
            w_lip = 1.0 if vi in lip_vs else 0.55 * (1.0 - smoothstep(0.0, 0.055, abs(co.x)))
            sk_mouth.data[vi].co = Vector((co.x, co.y + 0.005 * w_lip, co.z - 0.016 * w_lip))
    body_obj.active_shape_key_index = 0


# ---------------------------------------------------------------------------
# Weight Transfer & Clean Join Helpers
# ---------------------------------------------------------------------------
def transfer_weights_from_body(target_obj: bpy.types.Object, body_obj: bpy.types.Object, arm_obj: bpy.types.Object) -> None:
    target_obj.parent = arm_obj
    dt_m = target_obj.modifiers.new("TransferWeights", "DATA_TRANSFER")
    dt_m.object = body_obj
    dt_m.use_vert_data = True
    dt_m.data_types_verts = {"VGROUP_WEIGHTS"}
    dt_m.vert_mapping = "POLYINTERP_NEAREST"
    bpy.context.view_layer.objects.active = target_obj
    target_obj.select_set(True)
    bpy.ops.object.datalayout_transfer(modifier="TransferWeights")
    bpy.ops.object.modifier_apply(modifier="TransferWeights")
    target_obj.select_set(False)
    target_obj.modifiers.new("Armature", "ARMATURE").object = arm_obj


def assign_single_bone(obj: bpy.types.Object, arm_obj: bpy.types.Object, bone_name: str) -> None:
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    obj.parent = arm_obj
    obj.modifiers.new("Armature", "ARMATURE").object = arm_obj


def assign_skirt_weights(obj: bpy.types.Object, arm_obj: bpy.types.Object, hip_z: float) -> None:
    for b in arm_obj.data.bones:
        obj.vertex_groups.new(name=b.name)
    vgs = {vg.name: vg for vg in obj.vertex_groups}
    for v in obj.data.vertices:
        t_low = smoothstep(hip_z + 0.14, hip_z - 0.18, v.co.z)
        side = "L" if v.co.x >= 0 else "R"
        lat = smoothstep(0.015, 0.115, abs(v.co.x))
        wt = 0.42 * t_low * lat
        vgs["Hips"].add([v.index], 1.0 - wt, "REPLACE")
        if wt > 1e-4:
            vgs[f"Thigh.{side}"].add([v.index], wt, "REPLACE")
    obj.parent = arm_obj
    obj.modifiers.new("Armature", "ARMATURE").object = arm_obj


# ---------------------------------------------------------------------------
# 15 Authentic Stylized Human Cast Specifications (Original 5 + 10 HCMUE)
# ---------------------------------------------------------------------------
CAST_SPECS: dict[str, dict[str, Any]] = {
    "leo": {
        "name": "Leo", "female": False,
        "skin": (0.76, 0.57, 0.46), "hair": (0.11, 0.13, 0.22),
        "top": (0.14, 0.55, 0.49), "top_accent": (0.80, 0.78, 0.72),
        "bottom": (0.13, 0.17, 0.26), "shoe": (0.14, 0.50, 0.46),
        "style": "hoodie_backpack", "glasses": "round_gold",
        "hair_style": "wavy_tuft", "eye_palette": "teal",
    },
    "marcus": {
        "name": "Marcus", "female": False,
        "skin": (0.73, 0.55, 0.43), "hair": (0.09, 0.09, 0.12),
        "top": (0.11, 0.12, 0.16), "top_accent": (0.68, 0.14, 0.18),
        "sleeve": (0.74, 0.73, 0.70), "bottom": (0.12, 0.13, 0.16),
        "shoe": (0.68, 0.14, 0.18), "style": "varsity_jacket",
        "glasses": "none", "hair_style": "swept_pomp", "eye_palette": "amber",
    },
    "maya": {
        "name": "Maya", "female": True,
        "skin": (0.77, 0.60, 0.50), "hair": (0.42, 0.23, 0.13),
        "top": (0.76, 0.56, 0.15), "top_accent": (0.78, 0.77, 0.75),
        "bottom": (0.15, 0.20, 0.34), "shoe": (0.28, 0.16, 0.11),
        "style": "sweater_skirt", "glasses": "none",
        "hair_style": "layered_bob", "eye_palette": "warm_brown",
    },
    "mr_cole": {
        "name": "MrCole", "female": False,
        "skin": (0.74, 0.57, 0.47), "hair": (0.58, 0.60, 0.65),
        "top": (0.76, 0.77, 0.78), "top_accent": (0.68, 0.12, 0.14),
        "jacket": (0.20, 0.22, 0.28), "sleeve": (0.20, 0.22, 0.28),
        "bottom": (0.18, 0.20, 0.25), "shoe": (0.12, 0.10, 0.09),
        "style": "principal_blazer", "glasses": "rect_silver",
        "hair_style": "neat_part", "eye_palette": "steel",
    },
    "chef_sam": {
        "name": "ChefSam", "female": False,
        "skin": (0.72, 0.53, 0.41), "hair": (0.22, 0.16, 0.13),
        "top": (0.76, 0.76, 0.74), "top_accent": (0.70, 0.16, 0.16),
        "bottom": (0.16, 0.18, 0.22), "shoe": (0.14, 0.12, 0.12),
        "style": "chef_apron", "glasses": "none",
        "hair_style": "chef_cap", "eye_palette": "gold",
    },
    "sv_pe_male": {
        "name": "SvPeMale", "female": False,
        "skin": (0.75, 0.57, 0.46), "hair": (0.09, 0.10, 0.13),
        "top": (0.14, 0.34, 0.72), "top_accent": (0.77, 0.78, 0.79),
        "sleeve": (0.16, 0.36, 0.74), "bottom": (0.11, 0.15, 0.26),
        "shoe": (0.74, 0.75, 0.76), "style": "hcmue_pe", "short_sleeves": True,
        "glasses": "none", "hair_style": "short_neat", "eye_palette": "warm_brown",
    },
    "sv_pe_female": {
        "name": "SvPeFemale", "female": True,
        "skin": (0.77, 0.60, 0.50), "hair": (0.12, 0.10, 0.12),
        "top": (0.15, 0.36, 0.74), "top_accent": (0.77, 0.78, 0.79),
        "sleeve": (0.17, 0.38, 0.76), "bottom": (0.11, 0.15, 0.26),
        "shoe": (0.75, 0.76, 0.77), "style": "hcmue_pe", "short_sleeves": True,
        "glasses": "none", "hair_style": "high_ponytail", "eye_palette": "warm_brown",
    },
    "sv_aodai": {
        "name": "SvAoDai", "female": True,
        "skin": (0.78, 0.62, 0.52), "hair": (0.08, 0.08, 0.10),
        "top": (0.77, 0.77, 0.76), "top_accent": (0.58, 0.70, 0.80),
        "sleeve": (0.77, 0.77, 0.76), "bottom": (0.13, 0.17, 0.30),
        "shoe": (0.16, 0.14, 0.16), "style": "ao_dai",
        "glasses": "none", "hair_style": "long_straight", "eye_palette": "warm_brown",
    },
    "sv_shirt_male": {
        "name": "SvShirtMale", "female": False,
        "skin": (0.75, 0.58, 0.47), "hair": (0.11, 0.10, 0.12),
        "top": (0.76, 0.77, 0.78), "top_accent": (0.52, 0.60, 0.70),
        "sleeve": (0.76, 0.77, 0.78), "bottom": (0.14, 0.15, 0.19),
        "shoe": (0.16, 0.22, 0.34), "style": "shirt_backpack",
        "glasses": "rect_silver", "hair_style": "clean_swept", "eye_palette": "steel",
    },
    "sv_pastel_female": {
        "name": "SvPastelFemale", "female": True,
        "skin": (0.77, 0.61, 0.51), "hair": (0.24, 0.15, 0.11),
        "top": (0.76, 0.56, 0.66), "top_accent": (0.77, 0.76, 0.74),
        "sleeve": (0.76, 0.56, 0.66), "bottom": (0.14, 0.18, 0.32),
        "shoe": (0.70, 0.50, 0.56), "style": "cardigan_skirt_tote",
        "glasses": "none", "hair_style": "layered_bob", "eye_palette": "warm_brown",
    },
    "sv_club_polo": {
        "name": "SvClubPolo", "female": False,
        "skin": (0.74, 0.57, 0.45), "hair": (0.14, 0.11, 0.10),
        "top": (0.12, 0.20, 0.44), "top_accent": (0.78, 0.62, 0.18),
        "sleeve": (0.12, 0.20, 0.44), "bottom": (0.62, 0.52, 0.36),
        "shoe": (0.20, 0.26, 0.38), "style": "club_polo", "short_sleeves": True,
        "glasses": "round_gold", "hair_style": "wavy_tuft", "eye_palette": "amber",
    },
    "guard_bac": {
        "name": "GuardBac", "female": False,
        "skin": (0.69, 0.52, 0.41), "hair": (0.36, 0.37, 0.40),
        "top": (0.48, 0.66, 0.78), "top_accent": (0.10, 0.14, 0.26),
        "sleeve": (0.48, 0.66, 0.78), "bottom": (0.10, 0.14, 0.26),
        "shoe": (0.09, 0.09, 0.10), "style": "security_guard", "short_sleeves": True,
        "glasses": "none", "hair_style": "guard_kepi", "eye_palette": "steel",
    },
    "lecturer_ms_lan": {
        "name": "LecturerMsLan", "female": True,
        "skin": (0.76, 0.59, 0.49), "hair": (0.15, 0.10, 0.09),
        "top": (0.12, 0.48, 0.46), "top_accent": (0.76, 0.66, 0.38),
        "sleeve": (0.12, 0.48, 0.46), "bottom": (0.13, 0.15, 0.22),
        "shoe": (0.12, 0.14, 0.16), "style": "lecturer_jade",
        "glasses": "rect_silver", "hair_style": "refined_bun", "eye_palette": "warm_brown",
    },
    "canteen_co": {
        "name": "CanteenCo", "female": True,
        "skin": (0.73, 0.55, 0.44), "hair": (0.16, 0.12, 0.10),
        "top": (0.77, 0.71, 0.60), "top_accent": (0.62, 0.14, 0.18),
        "sleeve": (0.77, 0.71, 0.60), "bottom": (0.16, 0.16, 0.20),
        "shoe": (0.15, 0.13, 0.12), "style": "canteen_apron", "short_sleeves": True,
        "glasses": "none", "hair_style": "refined_bun", "eye_palette": "gold",
    },
    "thth_student": {
        "name": "ThthStudent", "female": True,
        "skin": (0.77, 0.60, 0.50), "hair": (0.09, 0.09, 0.12),
        "top": (0.77, 0.77, 0.78), "top_accent": (0.12, 0.20, 0.44),
        "sleeve": (0.77, 0.77, 0.78), "bottom": (0.12, 0.16, 0.30),
        "shoe": (0.74, 0.75, 0.77), "style": "thth_uniform", "short_sleeves": True,
        "glasses": "none", "hair_style": "short_bob_thth", "eye_palette": "teal",
    },
}


# ---------------------------------------------------------------------------
# Build Complete Pixar Stylized Human Character Rig (V5.0)
# ---------------------------------------------------------------------------
def build_r15_character(key: str, eye_textures: dict[str, Path]) -> dict[str, Any]:
    spec = CAST_SPECS[key]
    nm = spec["name"]
    female = bool(spec["female"])
    style = spec["style"]
    short_sleeves = bool(spec.get("short_sleeves", False))
    is_skirted = style in ("sweater_skirt", "cardigan_skirt_tote", "thth_uniform")
    is_dress_shoe = style in ("principal_blazer", "security_guard", "lecturer_jade", "ao_dai", "canteen_apron", "sweater_skirt", "cardigan_skirt_tote")

    # 1. Load & convert official Blender Studio CC0 stylized base mesh to exact T-Pose!
    body, eye_l, eye_r, metrics = load_tpose_blender_studio_base(female=female)
    body.name = f"{nm}_HeadAndSkin"

    m_skin = make_pbr_mat(f"{nm}_Skin", spec["skin"], rough=0.44, subsurface=0.22)
    m_lip = make_pbr_mat(f"{nm}_Lips", (spec["skin"][0] * 0.90, spec["skin"][1] * 0.62, spec["skin"][2] * 0.68), rough=0.38)
    m_hair = make_pbr_mat(f"{nm}_Hair", spec["hair"], rough=0.44)
    m_top = make_pbr_mat(f"{nm}_Top", spec["top"], rough=0.66)
    m_acc = make_pbr_mat(f"{nm}_Accent", spec["top_accent"], rough=0.48)
    m_slv = make_pbr_mat(f"{nm}_Sleeve", spec.get("sleeve", spec["top"]), rough=0.62)
    m_bot = make_pbr_mat(f"{nm}_Bottom", spec["bottom"], rough=0.68)
    m_sock = make_pbr_mat(f"{nm}_Sock", (0.78, 0.76, 0.73), rough=0.58)
    m_shoe = make_pbr_mat(f"{nm}_Shoe", spec["shoe"], rough=0.42)
    m_sole = make_pbr_mat(f"{nm}_Sole", (0.80, 0.80, 0.79), rough=0.45)
    m_dark = make_pbr_mat(f"{nm}_Dark", (0.07, 0.08, 0.11), rough=0.42)

    if spec.get("glasses") == "round_gold" or style in ("hcmue_pe", "security_guard", "principal_blazer", "lecturer_jade"):
        m_metal = make_pbr_mat(f"{nm}_GoldMetal", (0.86, 0.68, 0.22), rough=0.20, metal=0.88)
    else:
        m_metal = make_pbr_mat(f"{nm}_SilverMetal", (0.74, 0.78, 0.82), rough=0.20, metal=0.88)

    if style == "hoodie_backpack":
        m_extra = make_pbr_mat(f"{nm}_Backpack", (0.18, 0.22, 0.34), rough=0.55)
    elif style == "shirt_backpack":
        m_extra = make_pbr_mat(f"{nm}_Backpack", (0.12, 0.18, 0.34), rough=0.55)
    elif style == "thth_uniform":
        m_extra = make_pbr_mat(f"{nm}_Backpack", (0.16, 0.48, 0.80), rough=0.50)
    elif style == "cardigan_skirt_tote":
        m_extra = make_pbr_mat(f"{nm}_ToteCanvas", (0.77, 0.73, 0.64), rough=0.58)
    elif style == "principal_blazer":
        m_extra = make_pbr_mat(f"{nm}_Blazer", spec["jacket"], rough=0.52)
    else:
        m_extra = m_acc

    # Assign skin + warm sculpted lips directly on base mesh (clamp chin stray faces out!)
    ec_l = metrics["ec_l"]
    body.data.materials.clear()
    body.data.materials.append(m_skin)
    body.data.materials.append(m_lip)
    for p, d in zip(body.data.polygons, body.data.attributes.get(".sculpt_face_set").data):
        p.use_smooth = True
        is_lip = (d.value == 48 and abs(p.center.x) < 0.036 and (ec_l.z - 0.095) <= p.center.z <= (ec_l.z - 0.050))
        p.material_index = 1 if is_lip else 0

    # Apply packed 256x256 Pixar eyes
    eye_png = eye_textures[spec["eye_palette"]]
    apply_pixar_eye_uv_mat(eye_l, f"{nm}_PixarEye", eye_png)
    apply_pixar_eye_uv_mat(eye_r, f"{nm}_PixarEye", eye_png)

    # 2. Extract Tailored Draped 3D Clothing Directly from Real Sculpted Anatomy!
    cloth_objs: list[bpy.types.Object] = []
    hip_z = metrics["hip_z"]

    if style == "varsity_jacket":
        # Separate torso (charcoal) & sleeves (off-white!)
        cloth_objs.append(extract_draped_garment(body, f"{nm}_JacketBody", {259, 258}, inflate=0.015, smooth_iters=8, solidify=0.007, mat=m_top, z_min=hip_z + 0.04, relax_waist=True))
        cloth_objs.append(extract_draped_garment(body, f"{nm}_JacketSleeves", {260, 263, 262}, inflate=0.014, smooth_iters=6, solidify=0.006, mat=m_slv))
    elif style == "principal_blazer":
        # Crisp white inner dress shirt + open V-front charcoal blazer draped over it!
        cloth_objs.append(extract_draped_garment(body, f"{nm}_DressShirt", {259, 258}, inflate=0.009, smooth_iters=6, solidify=0.004, mat=m_top, z_min=hip_z + 0.06))
        cloth_objs.append(extract_draped_garment(body, f"{nm}_Blazer", {259, 260, 263, 262, 258}, inflate=0.018, smooth_iters=8, solidify=0.007, mat=m_extra, z_min=hip_z + 0.01, relax_waist=True, open_v_front=True))
    elif style == "cardigan_skirt_tote":
        # Ivory inner tee + open V-front pastel cardigan!
        cloth_objs.append(extract_draped_garment(body, f"{nm}_InnerTee", {259, 258}, inflate=0.008, smooth_iters=6, solidify=0.004, mat=m_acc, z_min=hip_z + 0.06))
        cloth_objs.append(extract_draped_garment(body, f"{nm}_Cardigan", {259, 260, 263, 262, 258}, inflate=0.015, smooth_iters=8, solidify=0.006, mat=m_top, z_min=hip_z + 0.04, relax_waist=True, open_v_front=True))
    elif short_sleeves:
        # Short-sleeve top: cuts cleanly at mid-upper-arm (abs_x_max=0.355), exposing real bare sculpted arms!
        short_top = extract_draped_garment(body, f"{nm}_ShortTop", {259, 260, 263, 258}, inflate=0.013, smooth_iters=8, solidify=0.006, mat=m_top, z_min=hip_z + 0.05, abs_x_max=0.360, relax_waist=True)
        if style == "hcmue_pe":
            # Assign crisp native white HCMUE PE chest band & sleeve cuff directly on mesh polygons (zero Z-fighting!)
            short_top.data.materials.append(m_acc)
            sh_z = metrics["sh_z"]
            for p in short_top.data.polygons:
                cz, ax = p.center.z, abs(p.center.x)
                if (sh_z - 0.105 <= cz <= sh_z - 0.058 and ax < 0.21) or (ax > 0.335):
                    p.material_index = 1
        cloth_objs.append(short_top)
    else:
        # Full long-sleeve tailored top (hoodie / sweater / shirt / Áo Dài / chef / lecturer)
        cloth_objs.append(extract_draped_garment(body, f"{nm}_TopGarment", {259, 260, 263, 262, 258}, inflate=0.014, smooth_iters=9, solidify=0.007, mat=m_top, z_min=hip_z + 0.03, relax_waist=(style in ("hoodie_backpack", "chef_apron"))))

    # Lower garments: relaxed trousers OR knee-high socks (for skirted female rigs)
    if is_skirted:
        # Mid-calf cream socks extracted cleanly from lower shin!
        cloth_objs.append(extract_draped_garment(body, f"{nm}_Socks", {257, 288}, inflate=0.004, smooth_iters=3, solidify=0.003, mat=m_sock, z_min=0.09, z_max=0.29, decimate_ratio=0.65))
    else:
        cloth_objs.append(extract_draped_garment(body, f"{nm}_Trousers", {258, 256, 257}, inflate=0.011, smooth_iters=8, solidify=0.006, mat=m_bot, z_min=0.10, z_max=hip_z + 0.14, relax_legs=(style != "ao_dai"), wide_trousers=(style == "ao_dai")))

    # Sculpted curved footwear
    shoes_obj = build_sculpted_shoes(f"{nm}_Shoes", m_shoe, m_sole, m_acc, lx_val=metrics["an_x"], female=female, is_dress=is_dress_shoe)
    cloth_objs.append(shoes_obj)

    # Tailored outfit accessories (hood cowl, pocket, drawstrings, ties, backpacks, tote, collars)
    acc_obj = build_outfit_accessories(nm, spec, metrics, {"top": m_top, "accent": m_acc, "sleeve": m_slv, "dark": m_dark, "metal": m_metal, "extra": m_extra})
    if acc_obj is not None:
        cloth_objs.append(acc_obj)

    # Optional pleated skirt / Áo Dài panels / peplum / apron
    skirt_mats = [m_top, m_acc] if style in ("ao_dai", "lecturer_jade", "chef_apron", "canteen_apron") else [m_bot, m_acc]
    skirt_obj = build_pleated_skirt_or_aodai(f"{nm}_SkirtOrFlap", style, skirt_mats, hip_z)

    # Sculpted Pixar Hair + 3D Eyebrows + Lash Rim + Glasses
    hair_top, hair_ahoge, head_det = build_hair_brows_glasses(nm, spec, metrics, m_hair, m_acc, m_metal, m_dark)

    # 3. RIG TO EXACT `R15_TPose_21Bones` (WITH TRUE ANATOMICAL JOINT POSITIONS) + DATA TRANSFER TO ALL CLOTHES!
    arm = build_tpose_armature(f"{nm}_Rig", metrics=metrics)
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")

    for co in cloth_objs:
        transfer_weights_from_body(co, body, arm)
    if skirt_obj is not None:
        assign_skirt_weights(skirt_obj, arm, hip_z)

    for ho in (eye_l, eye_r, head_det):
        assign_single_bone(ho, arm, "Head")
    if hair_top is not None:
        assign_single_bone(hair_top, arm, "Head")
    if hair_ahoge is not None:
        assign_single_bone(hair_ahoge, arm, "Head")

    # 4. Delete hidden interior skin faces underneath opaque clothing (ZERO skin poke-through + huge poly savings!)
    bm_c = bmesh.new()
    bm_c.from_mesh(body.data)
    bm_c.faces.ensure_lookup_table()
    fs_a = body.data.attributes.get(".sculpt_face_set")
    hide_fs = {259, 260, 258, 288, 316, 317, 318, 319, 320, 321, 322}
    if not short_sleeves:
        hide_fs |= {263, 262}
    if not is_skirted:
        hide_fs |= {256, 257}
    to_rm = []
    for f, d in zip(bm_c.faces, fs_a.data):
        if d.value in hide_fs:
            to_rm.append(f)
        elif short_sleeves and d.value == 263 and abs(f.calc_center_median().x) < 0.335:
            to_rm.append(f)
    bmesh.ops.delete(bm_c, geom=to_rm, context="FACES")
    bm_c.to_mesh(body.data)
    bm_c.free()
    apply_box_uvs(body.data)

    # 5. Add real 3D glTF Morph Targets (`blink`, `mouthOpen`) directly on the sculpted face mesh!
    add_3d_face_morph_targets(body, metrics["ec_l"])

    # Merge all non-morph body/cloth/eye/head-detail pieces cleanly into `{nm}_Outfit` (single unified UVMap!)
    body.name = f"{nm}_Body"
    outfit_parts = [o for o in (*cloth_objs, skirt_obj, eye_l, eye_r, head_det) if o is not None]
    for o in outfit_parts:
        while len(o.data.uv_layers) > 1:
            o.data.uv_layers.remove(o.data.uv_layers[-1])
        if o.data.uv_layers:
            o.data.uv_layers[0].name = "UVMap"
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = outfit_parts[0]
    for o in outfit_parts:
        o.select_set(True)
    if len(outfit_parts) > 1:
        bpy.ops.object.join()
    outfit_merged = bpy.context.active_object
    outfit_merged.name = f"{nm}_Outfit"

    return {"rig": arm, "body": body, "outfit": outfit_merged, "spec": spec}


# ---------------------------------------------------------------------------
# Milo the Campus Cat (Preserved 11-Bone SkinnedMesh `.glb` with 2D FaceCanvas!)
# ---------------------------------------------------------------------------
def make_face_canvas_mat(name: str = "FaceCanvasMat", preview_png: Path | None = None) -> bpy.types.Material:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.42
    if preview_png and preview_png.exists():
        tex = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(str(preview_png), check_existing=True)
        img.pack()
        tex.image = img
        tex.extension = "CLIP"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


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

    def _add_cat(pname: str, bn: str, fn) -> None:
        bm = bmesh.new()
        fn(bm)
        obj = _finalize_bmesh(pname, bm, c_mats)
        assign_single_bone(obj, arm, bn)
        pieces.append(obj)

    _add_cat("Milo_PelvisM", "Pelvis", lambda bm: (add_sphere_bm(bm, (0.135, 0.185, 0.128), (0, 0.10, 0.22), 0, segs=20, rings=12), add_sphere_bm(bm, (0.098, 0.022, 0.028), (0, 0.10, 0.332), 1)))
    _add_cat("Milo_ChestM", "Chest", lambda bm: (add_sphere_bm(bm, (0.135, 0.168, 0.130), (0, -0.07, 0.23), 0, segs=20, rings=12), add_sphere_bm(bm, (0.098, 0.022, 0.028), (0, -0.04, 0.332), 1), add_sphere_bm(bm, (0.098, 0.022, 0.028), (0, 0.03, 0.332), 1), add_sphere_bm(bm, (0.102, 0.145, 0.078), (0, -0.04, 0.165), 2), add_torus_bm(bm, 0.104, 0.018, (0, -0.162, 0.272), 3, rot_deg=(54, 0, 0)), add_sphere_bm(bm, (0.026, 0.026, 0.026), (0, -0.240, 0.222), 4)))
    hx, hy, hz = 0.158, 0.148, 0.140
    _add_cat("Milo_HeadM", "Head", lambda bm: (add_sphere_bm(bm, (hx, hy, hz), (0, -0.22, 0.35), 0, segs=24, rings=14), add_sphere_bm(bm, (0.128, 0.090, 0.068), (0, -0.272, 0.302), 2), *[add_bevel_box_bm(bm, (0.015, 0.036, 0.010), (fx, -0.270, 0.464), 1, rot_deg=(26, 0, 0), bevel=0.004) for fx in (-0.034, 0.0, 0.034)], *[add_spline_tube(bm, [(sx * 0.096, -0.210, 0.435, 0.048), (sx * 0.114, -0.210, 0.535, 0.007)], mat_idx=0, segs_c=10) for sx in (-1.0, 1.0)], *[add_spline_tube(bm, [(sx * 0.094, -0.224, 0.445, 0.026), (sx * 0.108, -0.222, 0.506, 0.004)], mat_idx=2, segs_c=8) for sx in (-1.0, 1.0)]))
    _add_cat("Milo_T1", "Tail1", lambda bm: add_spline_tube(bm, [(0.0, 0.22, 0.23, 0.036), (0.04, 0.35, 0.28, 0.032)], mat_idx=0, segs_c=10))
    _add_cat("Milo_T2", "Tail2", lambda bm: add_spline_tube(bm, [(0.04, 0.35, 0.28, 0.032), (0.10, 0.45, 0.34, 0.028)], mat_idx=1, segs_c=10))
    _add_cat("Milo_T3", "Tail3", lambda bm: add_spline_tube(bm, [(0.10, 0.45, 0.34, 0.028), (0.14, 0.52, 0.41, 0.020)], mat_idx=2, segs_c=10))
    for bn, lx, ly in (("LegFL", 0.08, -0.12), ("LegFR", -0.08, -0.12), ("LegBL", 0.08, 0.14), ("LegBR", -0.08, 0.14)):
        _add_cat(f"Milo_{bn}", bn, lambda bm, x=lx, y=ly: (add_spline_tube(bm, [(x, y, 0.18, 0.040), (x, y, 0.03, 0.034)], mat_idx=0, segs_c=10), add_sphere_bm(bm, (0.042, 0.052, 0.030), (x, y - 0.015, 0.032), 2)))

    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = pieces[0]
    for o in pieces:
        o.select_set(True)
    bpy.ops.object.join()
    body_mesh = bpy.context.active_object
    body_mesh.name = "Milo_Body"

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
    assign_single_bone(face_obj, arm, "Head")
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
        export_morph=True,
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
    eye_textures = ensure_pixar_eye_textures()
    manifest: dict[str, Any] = {"skeleton": "R15_TPose_21Bones", "engine": "blender_studio_cc0_v5", "characters": {}}
    humanoid_keys = list(CAST_SPECS.keys())

    for key in humanoid_keys:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        res = build_r15_character(key, eye_textures)
        kb = _export_glb(CAST_OUT / f"{key}.glb")
        polys = len(res["body"].data.polygons) + len(res["outfit"].data.polygons)
        manifest["characters"][key] = {
            "file": f"{key}.glb",
            "size_kb": kb,
            "eye_palette": res["spec"]["eye_palette"],
            "style": res["spec"]["style"],
            "bones": len(res["rig"].data.bones),
            "polys": polys,
            "morphs": ["blink", "mouthOpen"],
        }
        print(f"  [PIXAR V5 CAST GLB] {key}.glb -> {kb:.1f} KB ({polys} polys, {len(res['rig'].data.bones)} bones, 3D morphs)", flush=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    milo = build_r15_milo()
    kb = _export_glb(CAST_OUT / "milo.glb")
    manifest["characters"]["milo"] = {"file": "milo.glb", "size_kb": kb, "bones": len(milo["rig"].data.bones)}
    print(f"  [CAST GLB] milo.glb -> {kb:.1f} KB ({len(milo['rig'].data.bones)} bones)", flush=True)

    (CAST_OUT / "cast_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # Render crisp VF Studio V5.0 16-Character Pixar Lineup QA Sheet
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
        for bn in ("UpperArm.L", "UpperArm.R", "Forearm.L", "Forearm.R"):
            rig.pose.bones[bn].rotation_mode = "QUATERNION"
        rig.pose.bones["UpperArm.L"].rotation_quaternion = (0.835, -0.545, 0.045, -0.065)
        rig.pose.bones["UpperArm.R"].rotation_quaternion = (0.835, -0.545, -0.045, 0.065)
        rig.pose.bones["Forearm.L"].rotation_quaternion = (0.988, 0.0, 0.0, -0.15)
        rig.pose.bones["Forearm.R"].rotation_quaternion = (0.988, 0.0, 0.0, 0.15)

    for idx, k in enumerate(front_keys):
        x = (idx - (len(front_keys) - 1) * 0.5) * 0.88
        _pose_relaxed(build_r15_character(k, eye_textures), (x, 0.0, 0.0))

    for idx, k in enumerate(back_keys):
        x = (idx - (len(back_keys) - 1) * 0.5) * 0.86
        _pose_relaxed(build_r15_character(k, eye_textures), (x, 1.65, 0.42))

    milo_l = build_r15_milo()
    milo_l["rig"].location = Vector((-2.25, -0.35, 0.0))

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
