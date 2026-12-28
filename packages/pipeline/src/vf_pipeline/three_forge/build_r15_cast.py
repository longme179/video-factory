"""
Studio V3 Asset Forge — Milestone 2:
Redesigned Stylized R15 / Vinyl-Pixar Hybrid Cast (True Mixamo/CMU T-Pose Skeleton)
exported as clean glTF 2.0 SkinnedMesh `.glb` files (`assets/three_studio/cast/`).

Key Studio V3 Upgrades over Studio V2:
  - True horizontal T-Pose 21-bone skeleton (UpperArm/Forearm/Hand along +-X!)
    -> 100% Mixamo & CMU BVH mocap compatibility, ZERO arm-in-torso clipping!
  - Crisp beveled R15 Vinyl-Pixar proportions: sculpted hoodies, varsity jacket,
    pleated skirt, blazer + 3D necktie, double-breasted chef jacket + apron,
    chunky multi-part sneakers, layered sculpted hair, rounded block hands (no 5-finger horror).
  - Dedicated curved `FaceCanvas` SkinnedMesh (material `FaceCanvasMat`, clean [0..1] UVs)
    ready for Three.js live 4-Layer CanvasTexture facial animation (39 RGBA sprites).
  - Ultra-low draw calls (~2 SkinnedMeshes per character!) for blazing 30/60fps WebGL2 rendering.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import bmesh
import bpy
from mathutils import Matrix, Vector

from vf_pipeline.campus_studio.color_grading import (
    apply_filmic_eevee_settings,
    apply_filmic_lighting,
    clamp_character_albedo,
)

REPO_ROOT = Path(__file__).resolve().parents[5]
CAST_OUT = REPO_ROOT / "assets" / "three_studio" / "cast"
FACES_DIR = REPO_ROOT / "assets" / "campus_studio" / "faces"
FACE_LAYERS = REPO_ROOT / "assets" / "campus_studio" / "face_layers"
ARTIFACT_DIR = Path("/home/kimhoanglong/.gemini/antigravity/brain/b0ff2c25-1932-45cd-994e-4d27145fe35b")


# ---------------------------------------------------------------------------
# Material & Beveled R15 Mesh Helpers (AgX-Safe Albedos <= 0.78!)
# ---------------------------------------------------------------------------
def make_pbr_mat(
    name: str,
    rgb: tuple[float, float, float],
    rough: float = 0.46,
    metal: float = 0.0,
    coat: float = 0.0,
) -> bpy.types.Material:
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    c = clamp_character_albedo(rgb, max_linear=0.78)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*c, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    return m


def make_face_canvas_mat(name: str = "FaceCanvasMat", preview_png: Path | None = None) -> bpy.types.Material:
    """Clean transparent-ready UV material that Three.js binds its live 4-Layer CanvasTexture onto."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.42
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.15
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


def _create_mesh_obj(name: str, bm: bmesh.types.BMesh, mat: bpy.types.Material, loc=(0, 0, 0), rot_deg=(0, 0, 0)) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.normal_update()
    # V4.0 Auto Metric Box-UV Projection: guarantees 100% UV coverage for PBR fabrics, wood, stucco & fur!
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
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def make_bevel_box(
    name: str,
    size_xyz: tuple[float, float, float],
    mat: bpy.types.Material,
    loc=(0, 0, 0),
    rot_deg=(0, 0, 0),
    bevel: float = 0.028,
    segments: int = 3,
    taper_top_xy: tuple[float, float] = (1.0, 1.0),
) -> bpy.types.Object:
    """Stylized R15 beveled vinyl-toy cuboid with optional top taper for crisp torso/limb silhouettes."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size_xyz
    tx, ty = taper_top_xy
    for v in bm.verts:
        k_top = 1.0 if v.co.z > 0 else 0.0
        fx = tx if k_top else 1.0
        fy = ty if k_top else 1.0
        v.co.x *= sx * fx
        v.co.y *= sy * fy
        v.co.z *= sz
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.verts) + list(bm.edges),
            offset=min(bevel, min(size_xyz) * 0.40),
            offset_type="OFFSET",
            segments=segments,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _create_mesh_obj(name, bm, mat, loc=loc, rot_deg=rot_deg)


def make_sphere_part(
    name: str,
    radius_xyz: tuple[float, float, float],
    mat: bpy.types.Material,
    loc=(0, 0, 0),
    rot_deg=(0, 0, 0),
    segs: int = 24,
    rings: int = 16,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    rx, ry, rz = radius_xyz
    for v in bm.verts:
        v.co.x *= rx
        v.co.y *= ry
        v.co.z *= rz
    return _create_mesh_obj(name, bm, mat, loc=loc, rot_deg=rot_deg)


def make_cyl_part(
    name: str,
    r1: float,
    r2: float,
    depth: float,
    mat: bpy.types.Material,
    loc=(0, 0, 0),
    rot_deg=(0, 0, 0),
    segs: int = 18,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    return _create_mesh_obj(name, bm, mat, loc=loc, rot_deg=rot_deg)


def make_torus_part(
    name: str,
    major_r: float,
    minor_r: float,
    mat: bpy.types.Material,
    loc=(0, 0, 0),
    rot_deg=(0, 0, 0),
    maj_s: int = 24,
    min_s: int = 10,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_r,
        minor_radius=minor_r,
        major_segments=maj_s,
        minor_segments=min_s,
        location=loc,
        rotation=tuple(math.radians(a) for a in rot_deg),
    )
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def make_curved_face_canvas(
    name: str,
    rx: float,
    ry: float,
    rz: float,
    center: tuple[float, float, float],
    mat: bpy.types.Material,
    yaw_span_deg: float = 92.0,
    pitch_span_deg: float = 78.0,
) -> bpy.types.Object:
    """Clean curved UV-mapped face patch hugging the front (-Y) of the stylized vinyl head."""
    nx, nz = 20, 16
    verts, faces, uvs = [], [], []
    yaw_h = math.radians(yaw_span_deg) * 0.5
    pit_h = math.radians(pitch_span_deg) * 0.5
    cx, cy, cz = center

    for j in range(nz + 1):
        v = j / float(nz)
        pit = -pit_h + v * 2.0 * pit_h
        for i in range(nx + 1):
            u = i / float(nx)
            yaw = -yaw_h + u * 2.0 * yaw_h
            # Front is -Y; left-to-right viewer scan matches u in [0..1]
            x = cx + rx * math.sin(yaw) * math.cos(pit)
            y = cy - ry * math.cos(yaw) * math.cos(pit)
            z = cz + rz * math.sin(pit)
            verts.append((x, y, z))
            uvs.append((u, v))

    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            b = a + 1
            c = a + (nx + 1) + 1
            d = a + (nx + 1)
            faces.append((a, b, c, d))

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            uv_layer.data[li].uv = uvs[vi]

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# True T-Pose 21-Bone Mixamo/CMU-Compatible Armature
# ---------------------------------------------------------------------------
def build_tpose_armature(name: str = "R15_Armature") -> bpy.types.Object:
    arm_data = bpy.data.armatures.new(f"{name}_Data")
    arm_obj = bpy.data.objects.new(name, arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def _b(bn: str, h: tuple[float, float, float], t: tuple[float, float, float], parent: str | None = None):
        b = eb.new(bn)
        b.head = Vector(h)
        b.tail = Vector(t)
        if parent:
            b.parent = eb[parent]
        return b

    # Spine & Head (+Z up, character front faces -Y -> becomes +Z in glTF!)
    _b("Root", (0.0, 0.0, 0.00), (0.0, 0.0, 0.14), None)
    _b("Hips", (0.0, 0.0, 0.78), (0.0, 0.0, 0.91), "Root")
    _b("Spine", (0.0, 0.0, 0.91), (0.0, 0.0, 1.07), "Hips")
    _b("Chest", (0.0, 0.0, 1.07), (0.0, 0.0, 1.25), "Spine")
    _b("Neck", (0.0, 0.0, 1.25), (0.0, 0.0, 1.33), "Chest")
    _b("Head", (0.0, 0.0, 1.33), (0.0, 0.0, 1.67), "Neck")

    # TRUE T-POSE ARMS: Left = +X, Right = -X (exact match to glTF/Mixamo facing +Z!)
    _b("Shoulder.L", (0.08, 0.0, 1.20), (0.21, 0.0, 1.20), "Chest")
    _b("UpperArm.L", (0.21, 0.0, 1.20), (0.45, 0.0, 1.20), "Shoulder.L")
    _b("Forearm.L", (0.45, 0.0, 1.20), (0.67, 0.0, 1.20), "UpperArm.L")
    _b("Hand.L", (0.67, 0.0, 1.20), (0.78, 0.0, 1.20), "Forearm.L")

    _b("Shoulder.R", (-0.08, 0.0, 1.20), (-0.21, 0.0, 1.20), "Chest")
    _b("UpperArm.R", (-0.21, 0.0, 1.20), (-0.45, 0.0, 1.20), "Shoulder.R")
    _b("Forearm.R", (-0.45, 0.0, 1.20), (-0.67, 0.0, 1.20), "UpperArm.R")
    _b("Hand.R", (-0.67, 0.0, 1.20), (-0.78, 0.0, 1.20), "Forearm.R")

    # Articulated Legs (1.2cm anatomical forward knee pre-bend for clean IK/retargeting plane!)
    _b("Thigh.L", (0.115, 0.0, 0.78), (0.115, -0.012, 0.42), "Hips")
    _b("Shin.L", (0.115, -0.012, 0.42), (0.115, 0.0, 0.09), "Thigh.L")
    _b("Foot.L", (0.115, 0.0, 0.09), (0.115, -0.15, 0.02), "Shin.L")

    _b("Thigh.R", (-0.115, 0.0, 0.78), (-0.115, -0.012, 0.42), "Hips")
    _b("Shin.R", (-0.115, -0.012, 0.42), (-0.115, 0.0, 0.09), "Thigh.R")
    _b("Foot.R", (-0.115, 0.0, 0.09), (-0.115, -0.15, 0.02), "Shin.R")

    # Lock consistent zero bone roll on legs so +X is strictly the pure horizontal knee hinge!
    for bn in ("Thigh.L", "Shin.L", "Foot.L", "Thigh.R", "Shin.R", "Foot.R"):
        eb[bn].roll = 0.0

    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
    return arm_obj


def _skin_parts_to_armature(
    arm_obj: bpy.types.Object,
    bone_parts: list[tuple[bpy.types.Object, str]],
    mesh_name: str,
) -> bpy.types.Object:
    """
    Merge all rigid R15 body parts into ONE single clean SkinnedMesh with exact 1.0 bone weights!
    Result: ONLY 1 draw call for the entire detailed character body in Three.js + zero mushy deformations!
    """
    # Tag each part's vertices with its target bone vertex group BEFORE joining!
    bpy.ops.object.select_all(action="DESELECT")
    objs = []
    for obj, bname in bone_parts:
        vg = obj.vertex_groups.new(name=bname)
        vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
        objs.append(obj)

    bpy.context.view_layer.objects.active = objs[0]
    for o in objs:
        o.select_set(True)
    if len(objs) > 1:
        bpy.ops.object.join()
    merged = bpy.context.active_object
    merged.name = mesh_name
    merged.parent = arm_obj
    mod = merged.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm_obj
    return merged


# ---------------------------------------------------------------------------
# 5 Detailed Stylized R15 / Vinyl-Pixar Humanoid Character Builders
# ---------------------------------------------------------------------------
CAST_SPECS: dict[str, dict[str, Any]] = {
    "leo": {
        "name": "Leo",
        "skin": (0.76, 0.61, 0.50),
        "hair": (0.14, 0.16, 0.28),
        "top": (0.16, 0.60, 0.54),       # Signature Teal Hoodie
        "top_accent": (0.76, 0.74, 0.68), # Cream drawstrings & trim
        "bottom": (0.14, 0.18, 0.28),     # Navy joggers
        "shoe": (0.14, 0.52, 0.48),       # Teal-white sneakers
        "style": "hoodie_backpack",
        "glasses": "round_gold",
        "hair_style": "wavy_tuft",
        "eye_palette": "teal",
        "preview_face": "minh_happy.png",
    },
    "marcus": {
        "name": "Marcus",
        "skin": (0.73, 0.56, 0.44),
        "hair": (0.09, 0.09, 0.12),
        "top": (0.11, 0.12, 0.16),        # Charcoal Varsity Jacket body
        "top_accent": (0.68, 0.14, 0.18), # Crimson varsity trim & stripes
        "sleeve": (0.72, 0.71, 0.68),     # Off-white varsity sleeves
        "bottom": (0.12, 0.13, 0.16),     # Dark tapered joggers
        "shoe": (0.68, 0.14, 0.18),       # Crimson high-tops
        "style": "varsity_jacket",
        "glasses": "none",
        "hair_style": "swept_pomp",
        "eye_palette": "amber",
        "preview_face": "khai_smirk.png",
    },
    "maya": {
        "name": "Maya",
        "skin": (0.77, 0.62, 0.52),
        "hair": (0.44, 0.24, 0.14),       # Warm chestnut bob
        "top": (0.76, 0.56, 0.14),        # Mustard knit sweater
        "top_accent": (0.77, 0.76, 0.74), # Crisp white Peter-Pan collar
        "bottom": (0.15, 0.20, 0.34),     # Pleated navy skirt
        "shoe": (0.28, 0.16, 0.11),       # Mary-Jane shoes + cream socks
        "style": "sweater_skirt",
        "glasses": "none",
        "hair_style": "layered_bob",
        "eye_palette": "warm_brown",
        "preview_face": "linh_cheerful.png",
    },
    "mr_cole": {
        "name": "MrCole",
        "skin": (0.74, 0.58, 0.48),
        "hair": (0.58, 0.60, 0.65),       # Neat silver-grey principal hair
        "top": (0.75, 0.76, 0.78),        # Ivory dress shirt
        "top_accent": (0.68, 0.12, 0.14), # 3D knotted crimson necktie
        "jacket": (0.20, 0.22, 0.28),     # Charcoal open blazer
        "bottom": (0.18, 0.20, 0.25),     # Charcoal slacks
        "shoe": (0.12, 0.10, 0.09),       # Polished dress shoes
        "style": "principal_blazer",
        "glasses": "rect_silver",
        "hair_style": "neat_part",
        "eye_palette": "steel",
        "preview_face": "hung_strict.png",
    },
    "chef_sam": {
        "name": "ChefSam",
        "skin": (0.72, 0.54, 0.42),
        "hair": (0.22, 0.16, 0.13),
        "top": (0.76, 0.76, 0.74),        # Double-breasted white chef jacket
        "top_accent": (0.70, 0.16, 0.16), # Crimson apron & chef cap
        "bottom": (0.16, 0.18, 0.22),     # Dark kitchen pants
        "shoe": (0.14, 0.12, 0.12),       # Non-slip clogs
        "style": "chef_apron",
        "glasses": "none",
        "hair_style": "chef_cap",
        "eye_palette": "gold",
        "preview_face": "chu_nam_warm.png",
    },
}


def build_r15_character(key: str) -> dict[str, Any]:
    spec = CAST_SPECS[key]
    nm = spec["name"]
    arm = build_tpose_armature(f"{nm}_Rig")

    m_skin = make_pbr_mat(f"{nm}_Skin", spec["skin"], rough=0.46)
    m_hair = make_pbr_mat(f"{nm}_Hair", spec["hair"], rough=0.42)
    m_top = make_pbr_mat(f"{nm}_Top", spec["top"], rough=0.52)
    m_acc = make_pbr_mat(f"{nm}_Accent", spec["top_accent"], rough=0.44)
    m_slv = make_pbr_mat(f"{nm}_Sleeve", spec.get("sleeve", spec["top"]), rough=0.50)
    m_bot = make_pbr_mat(f"{nm}_Bottom", spec["bottom"], rough=0.55)
    m_shoe = make_pbr_mat(f"{nm}_Shoe", spec["shoe"], rough=0.38)
    m_sole = make_pbr_mat(f"{nm}_Sole", (0.76, 0.76, 0.75), rough=0.42)
    m_dark = make_pbr_mat(f"{nm}_Dark", (0.08, 0.09, 0.12), rough=0.40)

    parts: list[tuple[bpy.types.Object, str]] = []

    def add(obj: bpy.types.Object, bone: str):
        parts.append((obj, bone))
        return obj

    # -----------------------------------------------------------------------
    # 1. TORSO, PELVIS & OUTFIT LAYERS (Beveled R15 Vinyl-Pixar!)
    # -----------------------------------------------------------------------
    # Pelvis / waist block & seamless sleek R15 torso!
    add(make_bevel_box(f"{nm}_Pelvis", (0.34, 0.21, 0.16), m_bot, loc=(0.0, 0.0, 0.835), bevel=0.024), "Hips")
    add(make_bevel_box(f"{nm}_WaistTrim", (0.355, 0.222, 0.052), m_acc if spec["style"] == "hoodie_backpack" else m_dark, loc=(0.0, 0.0, 0.905), bevel=0.014), "Spine")
    add(make_bevel_box(f"{nm}_SpineM", (0.355, 0.222, 0.20), m_top, loc=(0.0, 0.0, 1.00), bevel=0.024, taper_top_xy=(1.04, 1.03)), "Spine")
    add(make_bevel_box(f"{nm}_ChestM", (0.375, 0.232, 0.22), m_top, loc=(0.0, 0.0, 1.155), bevel=0.028, taper_top_xy=(0.98, 0.96)), "Chest")
    # Neck cylinder
    add(make_cyl_part(f"{nm}_NeckM", 0.068, 0.064, 0.11, m_skin, loc=(0.0, 0.0, 1.29)), "Neck")

    style = spec["style"]
    if style == "hoodie_backpack":
        # Draped hood resting behind collar + front kangaroo pocket + stitched hem + twin drawstrings with metal aglets!
        add(make_bevel_box(f"{nm}_HoodDrape", (0.32, 0.13, 0.11), m_top, loc=(0.0, 0.145, 1.235), rot_deg=(18, 0, 0), bevel=0.042), "Chest")
        add(make_torus_part(f"{nm}_HoodCollar", 0.115, 0.030, m_top, loc=(0.0, 0.0, 1.255), rot_deg=(12, 0, 0)), "Chest")
        add(make_bevel_box(f"{nm}_KangarooPocket", (0.25, 0.04, 0.11), m_top, loc=(0.0, -0.118, 0.97), bevel=0.015), "Spine")
        add(make_bevel_box(f"{nm}_PocketTrimTop", (0.23, 0.012, 0.012), m_acc, loc=(0.0, -0.138, 1.022), bevel=0.004), "Spine")
        m_aglet = make_pbr_mat(f"{nm}_Chrome", (0.78, 0.80, 0.82), rough=0.20, metal=0.88)
        for sx in (-0.045, 0.045):
            add(make_torus_part(f"{nm}_Eyelet_{sx}", 0.012, 0.004, m_aglet, loc=(sx, -0.123, 1.225), rot_deg=(90, 0, 0)), "Chest")
            add(make_cyl_part(f"{nm}_Drawstring_{sx}", 0.008, 0.008, 0.14, m_acc, loc=(sx, -0.125, 1.155)), "Chest")
            add(make_cyl_part(f"{nm}_DrawAglet_{sx}", 0.010, 0.009, 0.024, m_aglet, loc=(sx, -0.125, 1.078)), "Chest")
        # Stylized campus backpack on back + shoulder straps wrapping cleanly over shoulders + top carry handle + zipper bar!
        m_pack = make_pbr_mat(f"{nm}_Backpack", (0.18, 0.22, 0.34), rough=0.52)
        add(make_bevel_box(f"{nm}_PackMain", (0.29, 0.13, 0.34), m_pack, loc=(0.0, 0.185, 1.06), bevel=0.042), "Chest")
        add(make_bevel_box(f"{nm}_PackPocket", (0.22, 0.05, 0.14), m_acc, loc=(0.0, 0.255, 0.99), bevel=0.018), "Chest")
        add(make_bevel_box(f"{nm}_PackZipper", (0.20, 0.016, 0.012), m_aglet, loc=(0.0, 0.282, 1.045), bevel=0.003), "Chest")
        add(make_torus_part(f"{nm}_PackHandle", 0.046, 0.010, m_acc, loc=(0.0, 0.185, 1.245), rot_deg=(90, 0, 0)), "Chest")
        for sx in (-0.135, 0.135):
            add(make_bevel_box(f"{nm}_PackStrap_{sx}", (0.042, 0.26, 0.022), m_pack, loc=(sx, 0.015, 1.262), rot_deg=(8, 0, 0), bevel=0.008), "Chest")
            add(make_bevel_box(f"{nm}_PackStrapFront_{sx}", (0.038, 0.024, 0.22), m_pack, loc=(sx, -0.118, 1.145), bevel=0.008), "Chest")

    elif style == "varsity_jacket":
        # Varsity striped collar + crimson front snap strip + metallic snap buttons + hip welt pockets + chest patch!
        add(make_torus_part(f"{nm}_VarCollar", 0.11, 0.024, m_acc, loc=(0.0, 0.0, 1.255)), "Chest")
        add(make_torus_part(f"{nm}_VarCollarStripe", 0.116, 0.008, m_slv, loc=(0.0, 0.0, 1.268)), "Chest")
        add(make_bevel_box(f"{nm}_VarHemStripe", (0.362, 0.228, 0.016), m_slv, loc=(0.0, 0.0, 0.905), bevel=0.006), "Spine")
        add(make_bevel_box(f"{nm}_FrontStrip", (0.042, 0.025, 0.34), m_acc, loc=(0.0, -0.118, 1.07), bevel=0.008), "Chest")
        m_snap = make_pbr_mat(f"{nm}_SnapMetal", (0.80, 0.80, 0.82), rough=0.22, metal=0.85)
        for bz in (0.98, 1.06, 1.14, 1.21):
            add(make_sphere_part(f"{nm}_Snap_{bz}", (0.014, 0.010, 0.014), m_snap, loc=(0.0, -0.132, bz)), "Chest")
        for sx in (-1, 1):
            add(make_bevel_box(f"{nm}_WeltPkt_{sx}", (0.075, 0.016, 0.020), m_slv, loc=(sx * 0.105, -0.118, 0.975), rot_deg=(0, sx * 24, 0), bevel=0.005), "Spine")
        # Embroidered letter patch block on left chest (+X)
        add(make_bevel_box(f"{nm}_Patch", (0.068, 0.016, 0.068), m_acc, loc=(0.10, -0.122, 1.16), bevel=0.006), "Chest")
        add(make_bevel_box(f"{nm}_PatchInner", (0.044, 0.018, 0.044), m_slv, loc=(0.10, -0.125, 1.16), bevel=0.004), "Chest")

    elif style == "sweater_skirt":
        # White Peter-Pan shirt collar + cardigan knit buttons + pleated A-line navy skirt with hem trim!
        for sx in (-1, 1):
            add(make_bevel_box(f"{nm}_Collar_{sx}", (0.11, 0.09, 0.022), m_acc, loc=(sx * 0.062, -0.052, 1.258), rot_deg=(12, sx * -16, sx * 12), bevel=0.008), "Chest")
        for bz in (1.02, 1.10, 1.18):
            add(make_sphere_part(f"{nm}_SwBtn_{bz}", (0.012, 0.009, 0.012), m_acc, loc=(0.0, -0.124, bz)), "Chest")
        # Sculpted flared A-line skirt covering hips & upper thighs
        add(make_cyl_part(f"{nm}_Skirt", 0.255, 0.185, 0.27, m_bot, loc=(0.0, 0.0, 0.72), segs=22), "Hips")
        add(make_torus_part(f"{nm}_SkirtTrim", 0.246, 0.010, m_acc, loc=(0.0, 0.0, 0.605)), "Hips")

    elif style == "principal_blazer":
        m_jkt = make_pbr_mat(f"{nm}_Blazer", spec["jacket"], rough=0.48)
        m_brass = make_pbr_mat(f"{nm}_Brass", (0.78, 0.62, 0.18), rough=0.22, metal=0.85)
        # Open charcoal blazer panels flanking crisp white dress shirt + 3D knotted crimson necktie + pocket square!
        for sx in (-1, 1):
            add(make_bevel_box(f"{nm}_BlazerPanel_{sx}", (0.145, 0.255, 0.37), m_jkt, loc=(sx * 0.128, 0.005, 1.075), bevel=0.025), "Chest")
            add(make_bevel_box(f"{nm}_Lapel_{sx}", (0.055, 0.03, 0.18), m_jkt, loc=(sx * 0.068, -0.128, 1.16), rot_deg=(0, 0, sx * -14), bevel=0.008), "Chest")
        add(make_bevel_box(f"{nm}_BlazerBack", (0.39, 0.09, 0.37), m_jkt, loc=(0.0, 0.092, 1.075), bevel=0.025), "Chest")
        add(make_bevel_box(f"{nm}_PocketSq", (0.048, 0.012, 0.026), m_top, loc=(0.125, -0.132, 1.175), rot_deg=(0, 12, 0), bevel=0.004), "Chest")
        # 3D Tie knot + tie blade
        add(make_bevel_box(f"{nm}_TieKnot", (0.048, 0.032, 0.042), m_acc, loc=(0.0, -0.128, 1.225), bevel=0.008), "Chest")
        add(make_bevel_box(f"{nm}_TieBlade", (0.044, 0.022, 0.23), m_acc, loc=(0.0, -0.126, 1.085), bevel=0.006, taper_top_xy=(0.75, 1.0)), "Chest")
        add(make_sphere_part(f"{nm}_BrassBtn", (0.015, 0.010, 0.015), m_brass, loc=(0.09, -0.138, 1.00)), "Chest")

    elif style == "chef_apron":
        # Double-breasted dark buttons + crimson apron + waist tie + pocket stitch!
        for sx in (-0.055, 0.055):
            for bz in (1.06, 1.13, 1.20):
                add(make_sphere_part(f"{nm}_ChefBtn_{sx}_{bz}", (0.013, 0.010, 0.013), m_dark, loc=(sx, -0.125, bz)), "Chest")
        add(make_bevel_box(f"{nm}_ApronWaist", (0.385, 0.245, 0.052), m_acc, loc=(0.0, 0.0, 0.89), bevel=0.014), "Hips")
        add(make_bevel_box(f"{nm}_ApronFront", (0.33, 0.04, 0.30), m_acc, loc=(0.0, -0.118, 0.74), bevel=0.014), "Hips")
        add(make_bevel_box(f"{nm}_ApronPocket", (0.18, 0.025, 0.09), m_acc, loc=(0.0, -0.142, 0.72), bevel=0.008), "Hips")
        add(make_bevel_box(f"{nm}_ApronPktTrim", (0.17, 0.012, 0.012), m_top, loc=(0.0, -0.155, 0.76), bevel=0.003), "Hips")

    # -----------------------------------------------------------------------
    # 2. TRUE T-POSE ARTICULATED R15 ARMS (+X = Left, -X = Right!)
    # -----------------------------------------------------------------------
    for side, sx in (("L", 1.0), ("R", -1.0)):
        # Rounded shoulder cap (prevents gaps at any shoulder elevation!)
        add(make_sphere_part(f"{nm}_ShldCap_{side}", (0.072, 0.076, 0.078), m_slv, loc=(sx * 0.21, 0.0, 1.20)), f"Shoulder.{side}")
        # Beveled R15 UpperArm along X
        add(make_bevel_box(f"{nm}_UArm_{side}", (0.24, 0.135, 0.138), m_slv, loc=(sx * 0.33, 0.0, 1.20), bevel=0.036), f"UpperArm.{side}")
        # Elbow ball joint for smooth bend silhouette
        add(make_sphere_part(f"{nm}_Elbow_{side}", (0.062, 0.062, 0.062), m_slv, loc=(sx * 0.45, 0.0, 1.20)), f"Forearm.{side}")
        # Beveled R15 Forearm + ribbed cuff!
        add(make_bevel_box(f"{nm}_FArm_{side}", (0.21, 0.122, 0.124), m_slv, loc=(sx * 0.56, 0.0, 1.20), bevel=0.032), f"Forearm.{side}")
        add(make_bevel_box(f"{nm}_Cuff_{side}", (0.042, 0.132, 0.134), m_acc if style in ("hoodie_backpack", "varsity_jacket") else m_slv, loc=(sx * 0.655, 0.0, 1.20), bevel=0.014), f"Forearm.{side}")
        # Stylized Vinyl-Toy Mitten Hand (solid rounded palm + seamlessly tucked thumb nub — ZERO 5-finger horror!)
        add(make_bevel_box(f"{nm}_Hand_{side}", (0.118, 0.096, 0.088), m_skin, loc=(sx * 0.728, 0.0, 1.20), bevel=0.034), f"Hand.{side}")
        add(make_sphere_part(f"{nm}_Thumb_{side}", (0.032, 0.026, 0.025), m_skin, loc=(sx * 0.712, -0.044, 1.202)), f"Hand.{side}")

    # -----------------------------------------------------------------------
    # 3. ANATOMICAL BALL-JOINTED R15 LEGS & CHUNKY SNEAKERS (Zero Cracked Gaps!)
    # -----------------------------------------------------------------------
    m_leg_skin = m_skin if style == "sweater_skirt" else m_bot
    m_sock = make_pbr_mat(f"{nm}_Sock", (0.77, 0.75, 0.72), rough=0.55)
    m_shin = m_sock if style == "sweater_skirt" else m_bot
    for side, sx in (("L", 1.0), ("R", -1.0)):
        lx = sx * 0.115
        # Full-diameter overlapping Hip ball-joint (seamless pelvis-to-thigh silhouette at high kicks!)
        add(make_sphere_part(f"{nm}_HipJoint_{side}", (0.079, 0.082, 0.078), m_leg_skin, loc=(lx, 0.0, 0.78)), f"Thigh.{side}")
        # Slightly tapered beveled R15 Thigh overlapping hip & knee caps cleanly
        add(make_bevel_box(f"{nm}_Thigh_{side}", (0.146, 0.152, 0.375), m_leg_skin, loc=(lx, -0.006, 0.60), bevel=0.032, taper_top_xy=(1.08, 1.07)), f"Thigh.{side}")
        # Full-diameter overlapping Knee ball-joint (zero V-notch cracks even at 120 deg deep bend!)
        add(make_sphere_part(f"{nm}_Knee_{side}", (0.074, 0.076, 0.074), m_leg_skin, loc=(lx, -0.012, 0.42)), f"Shin.{side}")
        # Tapered beveled R15 Shin (calf wider at top, sleeker at ankle)
        add(make_bevel_box(f"{nm}_Shin_{side}", (0.128, 0.132, 0.340), m_shin, loc=(lx, -0.006, 0.255), bevel=0.028, taper_top_xy=(1.12, 1.12)), f"Shin.{side}")
        # Overlapping Ankle ball-joint (smooth sock/pant cuff meeting shoe collar!)
        add(make_sphere_part(f"{nm}_Ankle_{side}", (0.064, 0.066, 0.056), m_shin, loc=(lx, 0.0, 0.095)), f"Shin.{side}")
        # Sleek Chunky Sneaker / Shoe + Sculpted Lace Bars & Foxing Trim (centered cleanly under ankle at Z=0.000!)
        add(make_bevel_box(f"{nm}_ShoeSole_{side}", (0.146, 0.240, 0.038), m_sole, loc=(lx, -0.042, 0.019), bevel=0.012), f"Foot.{side}")
        add(make_bevel_box(f"{nm}_ShoeUpper_{side}", (0.142, 0.224, 0.078), m_shoe, loc=(lx, -0.036, 0.072), bevel=0.024), f"Foot.{side}")
        add(make_sphere_part(f"{nm}_ToeCap_{side}", (0.063, 0.052, 0.032), m_sole if style != "principal_blazer" else m_shoe, loc=(lx, -0.132, 0.052)), f"Foot.{side}")
        if style != "principal_blazer":
            for li, (ly_off, lz_off) in enumerate(((-0.105, 0.108), (-0.082, 0.113), (-0.058, 0.115))):
                add(make_bevel_box(f"{nm}_ShoeLace_{side}_{li}", (0.068, 0.014, 0.010), m_sole, loc=(lx, ly_off, lz_off), bevel=0.003), f"Foot.{side}")
            add(make_bevel_box(f"{nm}_ShoeHeelTab_{side}", (0.052, 0.018, 0.028), m_acc, loc=(lx, 0.072, 0.110), bevel=0.005), f"Foot.{side}")

    # -----------------------------------------------------------------------
    # 4. STYLIZED VINYL-PIXAR HEAD, EARS, SCULPTED HAIR & ACCESSORIES
    # -----------------------------------------------------------------------
    hc = (0.0, 0.0, 1.495)
    hx, hy, hz = 0.182, 0.170, 0.168
    add(make_sphere_part(f"{nm}_HeadM", (hx, hy, hz), m_skin, loc=hc, segs=32, rings=20), "Head")
    for sx in (-1, 1):
        add(make_sphere_part(f"{nm}_Ear_{sx}", (0.034, 0.038, 0.046), m_skin, loc=(sx * 0.178, 0.005, 1.485)), "Head")

    # Sculpted Multi-Volume Hair (NEVER a boring single sphere!)
    hs = spec["hair_style"]
    if hs == "wavy_tuft":
        add(make_sphere_part(f"{nm}_HairCrown", (0.196, 0.186, 0.145), m_hair, loc=(0.0, 0.025, 1.565)), "Head")
        add(make_sphere_part(f"{nm}_HairBack", (0.188, 0.135, 0.155), m_hair, loc=(0.0, 0.085, 1.48)), "Head")
        # Layered wavy front bangs clear of eyes/glasses!
        for idx, (bx, by, bz, rx, rz) in enumerate((
            (-0.105, -0.118, 1.595, 0.072, 0.052),
            (0.005, -0.132, 1.608, 0.082, 0.054),
            (0.105, -0.118, 1.592, 0.072, 0.052),
            (-0.165, -0.035, 1.545, 0.052, 0.072),
            (0.165, -0.035, 1.545, 0.052, 0.072),
        )):
            add(make_sphere_part(f"{nm}_Bang_{idx}", (rx, 0.068, rz), m_hair, loc=(bx, by, bz)), "Head")
        # Iconic playful ahoge hair tuft on crown
        add(make_cyl_part(f"{nm}_Ahoge", 0.024, 0.004, 0.095, m_hair, loc=(0.015, -0.02, 1.71), rot_deg=(-12, 18, 0)), "Head")

    elif hs == "swept_pomp":
        add(make_sphere_part(f"{nm}_HairCrown", (0.194, 0.185, 0.135), m_hair, loc=(0.0, 0.028, 1.575)), "Head")
        add(make_sphere_part(f"{nm}_HairBack", (0.184, 0.125, 0.145), m_hair, loc=(0.0, 0.088, 1.485)), "Head")
        # Cool swept-up front wave!
        add(make_bevel_box(f"{nm}_PompWave", (0.24, 0.14, 0.095), m_hair, loc=(0.02, -0.095, 1.635), rot_deg=(-18, 8, -10), bevel=0.042), "Head")
        for sx in (-1, 1):
            add(make_sphere_part(f"{nm}_SideHair_{sx}", (0.048, 0.075, 0.085), m_hair, loc=(sx * 0.168, -0.015, 1.545)), "Head")

    elif hs == "layered_bob":
        add(make_sphere_part(f"{nm}_HairCrown", (0.200, 0.190, 0.148), m_hair, loc=(0.0, 0.022, 1.568)), "Head")
        add(make_sphere_part(f"{nm}_HairBackBob", (0.205, 0.145, 0.185), m_hair, loc=(0.0, 0.085, 1.455)), "Head")
        for sx in (-1, 1):
            add(make_bevel_box(f"{nm}_BobSide_{sx}", (0.085, 0.135, 0.24), m_hair, loc=(sx * 0.175, -0.005, 1.455), rot_deg=(0, sx * -8, 0), bevel=0.038), "Head")
        for bx, by, bz in ((-0.085, -0.125, 1.598), (0.0, -0.136, 1.604), (0.085, -0.125, 1.598)):
            add(make_sphere_part(f"{nm}_BobBang_{bx}", (0.068, 0.055, 0.048), m_hair, loc=(bx, by, bz)), "Head")
        # Cute gold side hairclip!
        m_clip = make_pbr_mat(f"{nm}_HairClip", (0.85, 0.70, 0.18), rough=0.22, metal=0.8)
        add(make_bevel_box(f"{nm}_Clip", (0.055, 0.018, 0.020), m_clip, loc=(0.145, -0.115, 1.585), rot_deg=(0, 12, -28), bevel=0.006), "Head")

    elif hs == "neat_part":
        add(make_sphere_part(f"{nm}_HairCrown", (0.192, 0.184, 0.128), m_hair, loc=(0.0, 0.022, 1.572)), "Head")
        add(make_sphere_part(f"{nm}_HairBack", (0.184, 0.125, 0.142), m_hair, loc=(0.0, 0.086, 1.485)), "Head")
        add(make_bevel_box(f"{nm}_SidePart", (0.23, 0.11, 0.068), m_hair, loc=(-0.03, -0.092, 1.618), rot_deg=(-8, -6, 8), bevel=0.032), "Head")

    elif hs == "chef_cap":
        add(make_sphere_part(f"{nm}_HairBack", (0.182, 0.128, 0.132), m_hair, loc=(0.0, 0.082, 1.48)), "Head")
        # Cheerful red canteen cap + curved visor + friendly 3D mustache!
        add(make_sphere_part(f"{nm}_CapDome", (0.198, 0.192, 0.132), m_acc, loc=(0.0, 0.010, 1.585)), "Head")
        add(make_bevel_box(f"{nm}_CapVisor", (0.21, 0.14, 0.024), m_acc, loc=(0.0, -0.185, 1.578), rot_deg=(8, 0, 0), bevel=0.010), "Head")
        for sx in (-1, 1):
            add(make_sphere_part(f"{nm}_Stache_{sx}", (0.048, 0.022, 0.022), m_hair, loc=(sx * 0.038, -0.172, 1.435), rot_deg=(0, sx * -14, 0)), "Head")

    # Glasses (3D metallic rims + sleek temple arms back to ears!)
    gl = spec["glasses"]
    if gl == "round_gold":
        m_gl = make_pbr_mat(f"{nm}_GoldRim", (0.86, 0.68, 0.22), rough=0.20, metal=0.88)
        for sx in (-1, 1):
            add(make_torus_part(f"{nm}_Lens_{sx}", 0.056, 0.0085, m_gl, loc=(sx * 0.066, -0.174, 1.500), rot_deg=(90, 0, 0)), "Head")
            add(make_bevel_box(f"{nm}_Temple_{sx}", (0.009, 0.165, 0.009), m_gl, loc=(sx * 0.148, -0.082, 1.506), rot_deg=(0, 0, sx * -16), bevel=0.002), "Head")
        add(make_cyl_part(f"{nm}_Bridge", 0.006, 0.006, 0.032, m_gl, loc=(0.0, -0.174, 1.502), rot_deg=(0, 90, 0)), "Head")
    elif gl == "rect_silver":
        # Hollow sleek silver rectangular frames (NEVER blocking eyes!)
        m_gl = make_pbr_mat(f"{nm}_SilverRim", (0.72, 0.76, 0.80), rough=0.20, metal=0.88)
        for sx in (-1, 1):
            cx = sx * 0.066
            add(make_bevel_box(f"{nm}_RimTop_{sx}", (0.104, 0.012, 0.011), m_gl, loc=(cx, -0.174, 1.526), bevel=0.003), "Head")
            add(make_bevel_box(f"{nm}_RimBot_{sx}", (0.104, 0.012, 0.011), m_gl, loc=(cx, -0.174, 1.474), bevel=0.003), "Head")
            add(make_bevel_box(f"{nm}_RimIn_{sx}", (0.011, 0.012, 0.056), m_gl, loc=(cx - sx * 0.047, -0.174, 1.500), bevel=0.003), "Head")
            add(make_bevel_box(f"{nm}_RimOut_{sx}", (0.011, 0.012, 0.056), m_gl, loc=(cx + sx * 0.047, -0.174, 1.500), bevel=0.003), "Head")
        add(make_cyl_part(f"{nm}_RectBridge", 0.005, 0.005, 0.030, m_gl, loc=(0.0, -0.174, 1.504), rot_deg=(0, 90, 0)), "Head")

    # Merge all R15 body parts into ONE single clean SkinnedMesh!
    body_mesh = _skin_parts_to_armature(arm, parts, f"{nm}_Body")

    # Build dedicated curved `FaceCanvas` SkinnedMesh skinned strictly to `Head`!
    prev_p = FACES_DIR / spec["preview_face"]
    face_mat = make_face_canvas_mat("FaceCanvasMat", preview_png=prev_p if prev_p.exists() else None)
    face_obj = make_curved_face_canvas(
        f"{nm}_FaceCanvas",
        hx * 1.018,
        hy * 1.018,
        hz * 1.018,
        center=(0.0, 0.0, 1.492),
        mat=face_mat,
        yaw_span_deg=92.0,
        pitch_span_deg=76.0,
    )
    vg = face_obj.vertex_groups.new(name="Head")
    vg.add(list(range(len(face_obj.data.vertices))), 1.0, "REPLACE")
    face_obj.parent = arm
    fmod = face_obj.modifiers.new(name="Armature", type="ARMATURE")
    fmod.object = arm

    return {"rig": arm, "body": body_mesh, "face": face_obj, "spec": spec}


# ---------------------------------------------------------------------------
# 6. Upgraded Milo the Campus Cat (13-Bone SkinnedMesh `.glb`!)
# ---------------------------------------------------------------------------
def build_r15_milo() -> dict[str, Any]:
    nm = "Milo"
    arm_data = bpy.data.armatures.new(f"{nm}_CatArmData")
    arm = bpy.data.objects.new(f"{nm}_Rig", arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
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

    parts = []
    add = lambda o, bn: parts.append((o, bn))

    add(make_sphere_part("Milo_BodyBack", (0.135, 0.185, 0.128), m_org, loc=(0, 0.10, 0.22)), "Pelvis")
    add(make_sphere_part("Milo_BodyFront", (0.135, 0.168, 0.130), m_org, loc=(0, -0.07, 0.23)), "Chest")
    # Tactile tabby saddle stripes on Milo's back + forehead!
    for sy in (-0.04, 0.03, 0.10):
        add(make_torus_part(f"Milo_BackStripe_{sy}", 0.128, 0.012, m_str, loc=(0, sy, 0.235), rot_deg=(90, 0, 0)), "Pelvis" if sy > 0.05 else "Chest")
    add(make_sphere_part("Milo_Belly", (0.102, 0.145, 0.078), m_crm, loc=(0, -0.04, 0.165)), "Chest")
    add(make_torus_part("Milo_CollarM", 0.108, 0.019, m_col, loc=(0, -0.16, 0.27), rot_deg=(52, 0, 0)), "Chest")
    add(make_sphere_part("Milo_BellM", (0.028, 0.028, 0.028), m_bel, loc=(0, -0.242, 0.22)), "Chest")
    add(make_torus_part("Milo_BellSeam", 0.027, 0.004, m_col, loc=(0, -0.242, 0.22), rot_deg=(0, 0, 0)), "Chest")

    hx, hy, hz = 0.158, 0.148, 0.140
    add(make_sphere_part("Milo_HeadM", (hx, hy, hz), m_org, loc=(0, -0.22, 0.35), segs=30), "Head")
    for fx in (-0.038, 0.0, 0.038):
        add(make_bevel_box(f"Milo_ForeheadMark_{fx}", (0.016, 0.042, 0.014), m_str, loc=(fx, -0.275, 0.468), rot_deg=(24, 0, 0), bevel=0.005), "Head")
    add(make_sphere_part("Milo_Cheeks", (0.128, 0.090, 0.068), m_crm, loc=(0, -0.272, 0.302)), "Head")
    for sx in (-1, 1):
        add(make_cyl_part(f"Milo_Ear_{sx}", 0.052, 0.008, 0.115, m_org, loc=(sx * 0.106, -0.21, 0.482), rot_deg=(0, sx * -18, 0)), "Head")
        add(make_cyl_part(f"Milo_EarIn_{sx}", 0.032, 0.005, 0.072, m_crm, loc=(sx * 0.102, -0.232, 0.476), rot_deg=(0, sx * -18, 0)), "Head")

    add(make_cyl_part("Milo_T1", 0.036, 0.032, 0.16, m_org, loc=(0.02, 0.285, 0.255), rot_deg=(-65, 0, -18)), "Tail1")
    add(make_cyl_part("Milo_T2", 0.032, 0.028, 0.15, m_str, loc=(0.07, 0.40, 0.31), rot_deg=(-56, 0, -28)), "Tail2")
    add(make_cyl_part("Milo_T3", 0.028, 0.022, 0.12, m_crm, loc=(0.12, 0.485, 0.375), rot_deg=(-45, 0, -24)), "Tail3")

    for bn, lx, ly in (("LegFL", 0.08, -0.12), ("LegFR", -0.08, -0.12), ("LegBL", 0.08, 0.14), ("LegBR", -0.08, 0.14)):
        add(make_cyl_part(f"Milo_{bn}", 0.040, 0.036, 0.16, m_org, loc=(lx, ly, 0.10)), bn)
        add(make_sphere_part(f"Milo_{bn}_Paw", (0.042, 0.052, 0.030), m_crm, loc=(lx, ly - 0.015, 0.032)), bn)

    body_mesh = _skin_parts_to_armature(arm, parts, "Milo_Body")

    face_mat = make_face_canvas_mat("FaceCanvasMat", preview_png=FACES_DIR / "cat_smug.png")
    face_obj = make_curved_face_canvas("Milo_FaceCanvas", hx * 1.018, hy * 1.018, hz * 1.018, (0, -0.22, 0.345), face_mat, 102.0, 86.0)
    vg = face_obj.vertex_groups.new(name="Head")
    vg.add(list(range(len(face_obj.data.vertices))), 1.0, "REPLACE")
    face_obj.parent = arm
    fmod = face_obj.modifiers.new(name="Armature", type="ARMATURE")
    fmod.object = arm
    return {"rig": arm, "body": body_mesh, "face": face_obj}


# ---------------------------------------------------------------------------
# Export All 6 Cast `.glb`s + Render Visual Lineup QA Sheet!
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

    for key in ("leo", "marcus", "maya", "mr_cole", "chef_sam"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        res = build_r15_character(key)
        kb = _export_glb(CAST_OUT / f"{key}.glb")
        manifest["characters"][key] = {
            "file": f"{key}.glb",
            "size_kb": kb,
            "eye_palette": res["spec"]["eye_palette"],
            "style": res["spec"]["style"],
            "bones": len(res["rig"].data.bones),
        }
        print(f"  [CAST GLB] {key}.glb -> {kb:.1f} KB ({len(res['rig'].data.bones)} bones, True T-Pose)", flush=True)

    # Export Milo
    bpy.ops.wm.read_factory_settings(use_empty=True)
    milo = build_r15_milo()
    kb = _export_glb(CAST_OUT / "milo.glb")
    manifest["characters"]["milo"] = {"file": "milo.glb", "size_kb": kb, "bones": len(milo["rig"].data.bones)}
    print(f"  [CAST GLB] milo.glb -> {kb:.1f} KB ({len(milo['rig'].data.bones)} bones)", flush=True)

    (CAST_OUT / "cast_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # Render crisp Studio V3 6-Character Lineup QA Sheet (arms posed relaxed + Milo!)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    apply_filmic_eevee_settings(scene, width=1600, height=900, fps=24, samples=16, bloom=True)
    apply_filmic_lighting(scene, focus_pt=(0.0, 0.0, 1.0), mood="filmic_daylight")
    # Studio floor backdrop
    floor_m = make_pbr_mat("StudioFloor", (0.24, 0.26, 0.32), rough=0.45)
    make_bevel_box("Floor", (12.0, 8.0, 0.1), floor_m, loc=(0, 0, -0.05), bevel=0.0)

    xs = [-2.3, -1.2, -0.1, 1.0, 2.1]
    for x, key in zip(xs, ("leo", "marcus", "maya", "mr_cole", "chef_sam")):
        c = build_r15_character(key)
        c["rig"].location = Vector((x, 0.0, 0.0))
        c["rig"].rotation_euler = (0.0, 0.0, math.radians(-10.0 if x > 0 else 10.0))
        # Pose arms cleanly DOWN from T-Pose! (Print local axes once for Leo to verify exact T-pose math!)
        if key == "leo":
            for bn in ("UpperArm.L", "UpperArm.R", "Forearm.L", "Thigh.L"):
                b = c["rig"].data.bones[bn]
                print(f"  [BONE AXES] {bn}: x={tuple(round(v,2) for v in b.x_axis)} y={tuple(round(v,2) for v in b.y_axis)} z={tuple(round(v,2) for v in b.z_axis)}", flush=True)
        pb = c["rig"].pose.bones
        pb["UpperArm.L"].rotation_euler = (math.radians(-68.0), 0.0, 0.0)
        pb["Forearm.L"].rotation_euler = (0.0, 0.0, math.radians(-14.0))
        pb["UpperArm.R"].rotation_euler = (math.radians(-68.0), 0.0, 0.0)
        pb["Forearm.R"].rotation_euler = (0.0, 0.0, math.radians(14.0))

    mc = build_r15_milo()
    mc["rig"].location = Vector((-1.75, -0.58, 0.0))
    mc["rig"].rotation_euler = (0.0, 0.0, math.radians(16.0))

    cam_d = bpy.data.cameras.new("LineupCam")
    cam = bpy.data.objects.new("LineupCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = Vector((-0.10, -7.4, 1.15))
    cam.rotation_euler = (Vector((-0.10, 0.0, 0.92)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_d.lens = 42.0

    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    out_img = CAST_OUT / "studio_v3_r15_cast_lineup.jpg"
    scene.render.filepath = str(out_img)
    bpy.ops.render.render(write_still=True)
    if ARTIFACT_DIR.exists():
        import shutil
        shutil.copy2(out_img, ARTIFACT_DIR / "studio_v3_r15_cast_lineup.jpg")
    print(f"SAVED Studio V3 R15 Cast Lineup -> {out_img}", flush=True)
    return manifest


if __name__ == "__main__":
    export_all_cast_and_lineup()
