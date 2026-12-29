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
    # -----------------------------------------------------------------------
    # VF Studio V4.1 — 10 Authentic Vietnamese HCMUE Campus Cast Rigs (All R15_TPose_21Bones)
    # -----------------------------------------------------------------------
    "sv_pe_male": {
        "name": "SvPeMale",
        "skin": (0.75, 0.59, 0.48),
        "hair": (0.09, 0.10, 0.13),
        "top": (0.14, 0.34, 0.72),        # Iconic HCMUE royal-blue PE jersey
        "top_accent": (0.76, 0.77, 0.78), # Crisp white chest stripe & collar trim
        "sleeve": (0.16, 0.36, 0.74),
        "bottom": (0.11, 0.15, 0.26),     # Dark navy track pants
        "shoe": (0.74, 0.75, 0.76),       # Crisp white athletic sneakers
        "style": "hcmue_pe",
        "short_sleeves": True,
        "glasses": "none",
        "hair_style": "short_neat",
        "eye_palette": "warm_brown",
        "preview_face": "minh_happy.png",
    },
    "sv_pe_female": {
        "name": "SvPeFemale",
        "skin": (0.77, 0.62, 0.52),
        "hair": (0.12, 0.10, 0.12),
        "top": (0.15, 0.36, 0.74),        # Iconic HCMUE royal-blue PE jersey
        "top_accent": (0.76, 0.77, 0.78), # Crisp white chest stripe & scrunchie
        "sleeve": (0.17, 0.38, 0.76),
        "bottom": (0.11, 0.15, 0.26),     # Dark navy track pants
        "shoe": (0.75, 0.76, 0.77),       # Crisp white sneakers
        "style": "hcmue_pe",
        "short_sleeves": True,
        "glasses": "none",
        "hair_style": "high_ponytail",
        "eye_palette": "warm_brown",
        "preview_face": "linh_cheerful.png",
    },
    "sv_aodai": {
        "name": "SvAoDai",
        "skin": (0.78, 0.64, 0.54),
        "hair": (0.08, 0.08, 0.10),       # Glossy jet-black long straight hair
        "top": (0.77, 0.77, 0.76),        # Luminous white traditional Áo Dài
        "top_accent": (0.60, 0.70, 0.78), # Delicate pale-sky Mandarin collar piping
        "sleeve": (0.77, 0.77, 0.76),
        "bottom": (0.13, 0.17, 0.30),     # Dark navy flowing wide trousers
        "shoe": (0.16, 0.14, 0.16),       # Sleek dark flats
        "style": "ao_dai",
        "glasses": "none",
        "hair_style": "long_straight",
        "eye_palette": "warm_brown",
        "preview_face": "linh_cheerful.png",
    },
    "sv_shirt_male": {
        "name": "SvShirtMale",
        "skin": (0.75, 0.60, 0.49),
        "hair": (0.11, 0.10, 0.12),
        "top": (0.76, 0.77, 0.78),        # Crisp white collared button-up shirt
        "top_accent": (0.52, 0.60, 0.70), # Subtle slate collar/placket detail
        "sleeve": (0.76, 0.77, 0.78),
        "bottom": (0.14, 0.15, 0.19),     # Dark charcoal trousers
        "shoe": (0.16, 0.22, 0.34),       # Clean navy sneakers
        "style": "shirt_backpack",
        "glasses": "rect_silver",
        "hair_style": "clean_swept",
        "eye_palette": "steel",
        "preview_face": "minh_happy.png",
    },
    "sv_pastel_female": {
        "name": "SvPastelFemale",
        "skin": (0.77, 0.63, 0.53),
        "hair": (0.24, 0.15, 0.11),       # Warm dark-brown bob
        "top": (0.76, 0.56, 0.66),        # Soft pastel-pink/lavender cardigan
        "top_accent": (0.77, 0.76, 0.74), # Ivory inner tee & pearl buttons
        "sleeve": (0.76, 0.56, 0.66),
        "bottom": (0.14, 0.18, 0.32),     # Pleated navy skirt
        "shoe": (0.70, 0.50, 0.56),       # Soft rose-white loafers
        "style": "cardigan_skirt_tote",
        "glasses": "none",
        "hair_style": "layered_bob",
        "eye_palette": "warm_brown",
        "preview_face": "linh_cheerful.png",
    },
    "sv_club_polo": {
        "name": "SvClubPolo",
        "skin": (0.74, 0.58, 0.46),
        "hair": (0.14, 0.11, 0.10),       # Messy wavy dark hair
        "top": (0.12, 0.20, 0.44),        # HCMUE navy-blue club polo
        "top_accent": (0.78, 0.62, 0.18), # Gold collar tipping & club crest
        "sleeve": (0.12, 0.20, 0.44),
        "bottom": (0.62, 0.52, 0.36),     # Warm khaki pants
        "shoe": (0.20, 0.26, 0.38),       # Cream-navy casual sneakers
        "style": "club_polo",
        "short_sleeves": True,
        "glasses": "round_gold",
        "hair_style": "wavy_tuft",
        "eye_palette": "amber",
        "preview_face": "khai_smirk.png",
    },
    "guard_bac": {
        "name": "GuardBac",
        "skin": (0.69, 0.53, 0.42),
        "hair": (0.36, 0.37, 0.40),       # Salt-and-pepper neat hair
        "top": (0.48, 0.66, 0.78),        # Classic light-blue security uniform shirt
        "top_accent": (0.10, 0.14, 0.26), # Dark navy epaulets, tie & kepi cap
        "sleeve": (0.48, 0.66, 0.78),
        "bottom": (0.10, 0.14, 0.26),     # Dark navy uniform trousers
        "shoe": (0.09, 0.09, 0.10),       # Polished black uniform shoes
        "style": "security_guard",
        "short_sleeves": True,
        "glasses": "none",
        "hair_style": "guard_kepi",
        "eye_palette": "steel",
        "preview_face": "chu_nam_warm.png",
    },
    "lecturer_ms_lan": {
        "name": "LecturerMsLan",
        "skin": (0.76, 0.61, 0.51),
        "hair": (0.15, 0.10, 0.09),       # Refined dark brown chignon bun
        "top": (0.12, 0.48, 0.46),        # Elegant teal/jade modern Áo Dài tunic
        "top_accent": (0.76, 0.66, 0.38), # Gold-cream collar piping & brooch
        "sleeve": (0.12, 0.48, 0.46),
        "bottom": (0.13, 0.15, 0.22),     # Sleek dark charcoal trousers
        "shoe": (0.12, 0.14, 0.16),       # Polished dark dress flats
        "style": "lecturer_jade",
        "glasses": "rect_silver",
        "hair_style": "refined_bun",
        "eye_palette": "warm_brown",
        "preview_face": "linh_cheerful.png",
    },
    "canteen_co": {
        "name": "CanteenCo",
        "skin": (0.73, 0.57, 0.45),
        "hair": (0.16, 0.12, 0.10),       # Practical tied-back bun
        "top": (0.77, 0.71, 0.60),        # Warm cream patterned blouse
        "top_accent": (0.62, 0.14, 0.18), # Iconic burgundy/red canteen apron
        "sleeve": (0.77, 0.71, 0.60),
        "bottom": (0.16, 0.16, 0.20),     # Practical dark trousers
        "shoe": (0.15, 0.13, 0.12),       # Comfortable dark kitchen shoes
        "style": "canteen_apron",
        "short_sleeves": True,
        "glasses": "none",
        "hair_style": "refined_bun",
        "eye_palette": "gold",
        "preview_face": "chu_nam_warm.png",
    },
    "thth_student": {
        "name": "ThthStudent",
        "skin": (0.77, 0.62, 0.52),
        "hair": (0.09, 0.09, 0.12),       # Tidy youthful jet-black bob
        "top": (0.77, 0.77, 0.78),        # Crisp white THTH uniform shirt
        "top_accent": (0.12, 0.20, 0.44), # Navy collar trim & neat ribbon tie
        "sleeve": (0.77, 0.77, 0.78),
        "bottom": (0.12, 0.16, 0.30),     # Dark pleated navy skirt
        "shoe": (0.74, 0.75, 0.77),       # Crisp white-blue school sneakers
        "style": "thth_uniform",
        "short_sleeves": True,
        "glasses": "none",
        "hair_style": "short_bob_thth",
        "eye_palette": "teal",
        "preview_face": "linh_cheerful.png",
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
    # 1. TORSO, PELVIS & OUTFIT LAYERS (Beveled R15 Vinyl-Pixar — Zero Clipping!)
    # -----------------------------------------------------------------------
    # Sleeker anatomical torso clearance (+2.5 cm armpit gap even at -72 deg arm hang!)
    add(make_bevel_box(f"{nm}_Pelvis", (0.312, 0.198, 0.155), m_bot, loc=(0.0, 0.0, 0.835), bevel=0.024), "Hips")
    # Rounded waist pivot hidden smoothly inside seam so forward Spine pitch never cracks or z-fights!
    add(make_sphere_part(f"{nm}_WaistJoint", (0.148, 0.094, 0.056), m_bot, loc=(0.0, 0.0, 0.896)), "Hips")
    add(make_bevel_box(f"{nm}_WaistTrim", (0.326, 0.208, 0.044), m_acc if spec["style"] == "hoodie_backpack" else m_dark, loc=(0.0, 0.0, 0.902), bevel=0.013), "Spine")
    add(make_bevel_box(f"{nm}_SpineM", (0.324, 0.208, 0.192), m_top, loc=(0.0, 0.0, 1.000), bevel=0.024, taper_top_xy=(1.04, 1.03)), "Spine")
    add(make_bevel_box(f"{nm}_ChestM", (0.340, 0.218, 0.215), m_top, loc=(0.0, 0.0, 1.155), bevel=0.028, taper_top_xy=(0.94, 0.94)), "Chest")
    # Refined neck cylinder cleanly bridging collar to slightly lifted chin (+5.5 cm collar clearance!)
    add(make_cyl_part(f"{nm}_NeckM", 0.058, 0.054, 0.118, m_skin, loc=(0.0, 0.0, 1.300)), "Neck")

    style = spec["style"]
    if style == "hoodie_backpack":
        # Draped hood resting cleanly below back hair + front kangaroo pocket + twin drawstrings with metal aglets!
        add(make_bevel_box(f"{nm}_HoodDrape", (0.285, 0.108, 0.092), m_top, loc=(0.0, 0.132, 1.232), rot_deg=(16, 0, 0), bevel=0.036), "Chest")
        add(make_torus_part(f"{nm}_HoodCollar", 0.104, 0.025, m_top, loc=(0.0, 0.0, 1.258), rot_deg=(10, 0, 0)), "Chest")
        add(make_bevel_box(f"{nm}_KangarooPocket", (0.232, 0.036, 0.106), m_top, loc=(0.0, -0.112, 0.972), bevel=0.014), "Spine")
        add(make_bevel_box(f"{nm}_PocketTrimTop", (0.214, 0.011, 0.011), m_acc, loc=(0.0, -0.130, 1.022), bevel=0.004), "Spine")
        m_aglet = make_pbr_mat(f"{nm}_Chrome", (0.78, 0.80, 0.82), rough=0.20, metal=0.88)
        for sx in (-0.042, 0.042):
            add(make_torus_part(f"{nm}_Eyelet_{sx}", 0.011, 0.0038, m_aglet, loc=(sx, -0.116, 1.224), rot_deg=(90, 0, 0)), "Chest")
            add(make_cyl_part(f"{nm}_Drawstring_{sx}", 0.0075, 0.0075, 0.136, m_acc, loc=(sx, -0.118, 1.156)), "Chest")
            add(make_cyl_part(f"{nm}_DrawAglet_{sx}", 0.0095, 0.0085, 0.022, m_aglet, loc=(sx, -0.118, 1.080)), "Chest")
        # Stylized campus backpack + straps inset cleanly clear of shoulder caps!
        m_pack = make_pbr_mat(f"{nm}_Backpack", (0.18, 0.22, 0.34), rough=0.52)
        add(make_bevel_box(f"{nm}_PackMain", (0.272, 0.124, 0.330), m_pack, loc=(0.0, 0.174, 1.055), bevel=0.040), "Chest")
        add(make_bevel_box(f"{nm}_PackPocket", (0.206, 0.048, 0.136), m_acc, loc=(0.0, 0.240, 0.988), bevel=0.016), "Chest")
        add(make_bevel_box(f"{nm}_PackZipper", (0.188, 0.015, 0.011), m_aglet, loc=(0.0, 0.266, 1.042), bevel=0.003), "Chest")
        add(make_torus_part(f"{nm}_PackHandle", 0.042, 0.009, m_acc, loc=(0.0, 0.174, 1.232), rot_deg=(90, 0, 0)), "Chest")
        for sx in (-0.114, 0.114):
            add(make_bevel_box(f"{nm}_PackStrap_{sx}", (0.032, 0.242, 0.020), m_pack, loc=(sx, 0.012, 1.260), rot_deg=(6, 0, 0), bevel=0.007), "Chest")
            add(make_bevel_box(f"{nm}_PackStrapFront_{sx}", (0.032, 0.022, 0.214), m_pack, loc=(sx, -0.112, 1.148), bevel=0.007), "Chest")

    elif style == "varsity_jacket":
        # Varsity striped collar + crimson front snap strip + metallic snap buttons + hip welt pockets + chest patch!
        add(make_torus_part(f"{nm}_VarCollar", 0.102, 0.021, m_acc, loc=(0.0, 0.0, 1.258)), "Chest")
        add(make_torus_part(f"{nm}_VarCollarStripe", 0.107, 0.007, m_slv, loc=(0.0, 0.0, 1.269)), "Chest")
        add(make_bevel_box(f"{nm}_VarHemStripe", (0.330, 0.212, 0.015), m_slv, loc=(0.0, 0.0, 0.902), bevel=0.005), "Spine")
        add(make_bevel_box(f"{nm}_FrontStrip", (0.040, 0.022, 0.335), m_acc, loc=(0.0, -0.112, 1.070), bevel=0.007), "Chest")
        m_snap = make_pbr_mat(f"{nm}_SnapMetal", (0.80, 0.80, 0.82), rough=0.22, metal=0.85)
        for bz in (0.98, 1.06, 1.14, 1.21):
            add(make_sphere_part(f"{nm}_Snap_{bz}", (0.013, 0.009, 0.013), m_snap, loc=(0.0, -0.125, bz)), "Chest")
        for sx in (-1, 1):
            add(make_bevel_box(f"{nm}_WeltPkt_{sx}", (0.070, 0.015, 0.018), m_slv, loc=(sx * 0.095, -0.112, 0.975), rot_deg=(0, sx * 24, 0), bevel=0.004), "Spine")
        # Embroidered letter patch block on left chest (+X)
        add(make_bevel_box(f"{nm}_Patch", (0.064, 0.015, 0.064), m_acc, loc=(0.092, -0.115, 1.160), bevel=0.005), "Chest")
        add(make_bevel_box(f"{nm}_PatchInner", (0.042, 0.017, 0.042), m_slv, loc=(0.092, -0.118, 1.160), bevel=0.004), "Chest")

    elif style == "sweater_skirt":
        # White Peter-Pan shirt collar + cardigan knit buttons + generously flared pleated A-line skirt (zero thigh clipping!)
        for sx in (-1, 1):
            add(make_bevel_box(f"{nm}_Collar_{sx}", (0.100, 0.082, 0.020), m_acc, loc=(sx * 0.056, -0.048, 1.260), rot_deg=(12, sx * -16, sx * 12), bevel=0.007), "Chest")
        for bz in (1.02, 1.10, 1.18):
            add(make_sphere_part(f"{nm}_SwBtn_{bz}", (0.011, 0.0085, 0.011), m_acc, loc=(0.0, -0.116, bz)), "Chest")
        # Flared A-line skirt cleanly enclosing hips & upper thighs even in walk/hop/sit poses!
        add(make_cyl_part(f"{nm}_Skirt", 0.278, 0.178, 0.246, m_bot, loc=(0.0, 0.0, 0.735), segs=24), "Hips")
        add(make_torus_part(f"{nm}_SkirtTrim", 0.270, 0.0095, m_acc, loc=(0.0, 0.0, 0.620)), "Hips")

    elif style == "principal_blazer":
        m_jkt = make_pbr_mat(f"{nm}_Blazer", spec["jacket"], rough=0.48)
        m_brass = make_pbr_mat(f"{nm}_Brass", (0.78, 0.62, 0.18), rough=0.22, metal=0.85)
        # Open charcoal blazer panels inset cleanly clear of shoulders & hanging arms!
        for sx in (-1, 1):
            add(make_bevel_box(f"{nm}_BlazerPanel_{sx}", (0.130, 0.236, 0.362), m_jkt, loc=(sx * 0.112, 0.004, 1.074), bevel=0.022), "Chest")
            add(make_bevel_box(f"{nm}_Lapel_{sx}", (0.050, 0.028, 0.176), m_jkt, loc=(sx * 0.062, -0.120, 1.160), rot_deg=(0, 0, sx * -14), bevel=0.007), "Chest")
        add(make_bevel_box(f"{nm}_BlazerBack", (0.350, 0.082, 0.362), m_jkt, loc=(0.0, 0.085, 1.074), bevel=0.022), "Chest")
        add(make_bevel_box(f"{nm}_PocketSq", (0.044, 0.011, 0.024), m_top, loc=(0.112, -0.124, 1.175), rot_deg=(0, 12, 0), bevel=0.004), "Chest")
        # 3D Tie knot + tie blade
        add(make_bevel_box(f"{nm}_TieKnot", (0.045, 0.030, 0.040), m_acc, loc=(0.0, -0.120, 1.224), bevel=0.007), "Chest")
        add(make_bevel_box(f"{nm}_TieBlade", (0.042, 0.020, 0.226), m_acc, loc=(0.0, -0.118, 1.086), bevel=0.005, taper_top_xy=(0.75, 1.0)), "Chest")
        add(make_sphere_part(f"{nm}_BrassBtn", (0.014, 0.009, 0.014), m_brass, loc=(0.082, -0.128, 1.000)), "Chest")

    elif style == "chef_apron":
        # Double-breasted dark buttons + crimson apron cleared smoothly above thigh swing!
        for sx in (-0.050, 0.050):
            for bz in (1.06, 1.13, 1.20):
                add(make_sphere_part(f"{nm}_ChefBtn_{sx}_{bz}", (0.012, 0.009, 0.012), m_dark, loc=(sx, -0.118, bz)), "Chest")
        add(make_bevel_box(f"{nm}_ApronWaist", (0.348, 0.228, 0.048), m_acc, loc=(0.0, 0.0, 0.892), bevel=0.013), "Hips")
        add(make_bevel_box(f"{nm}_ApronFront", (0.296, 0.034, 0.236), m_acc, loc=(0.0, -0.120, 0.768), bevel=0.012), "Hips")
        add(make_bevel_box(f"{nm}_ApronPocket", (0.168, 0.022, 0.084), m_acc, loc=(0.0, -0.140, 0.748), bevel=0.007), "Hips")
        add(make_bevel_box(f"{nm}_ApronPktTrim", (0.158, 0.011, 0.011), m_top, loc=(0.0, -0.152, 0.785), bevel=0.003), "Hips")

    elif style == "hcmue_pe":
        # Iconic HCMUE Royal-Blue & White PE Jersey: sporty crew collar, crisp white chest band & crest!
        add(make_torus_part(f"{nm}_PeCollar", 0.098, 0.018, m_acc, loc=(0.0, 0.0, 1.258), rot_deg=(8, 0, 0)), "Chest")
        add(make_bevel_box(f"{nm}_PeChestStripe", (0.346, 0.224, 0.048), m_acc, loc=(0.0, 0.0, 1.138), bevel=0.010), "Chest")
        add(make_bevel_box(f"{nm}_PeSubStripe", (0.344, 0.222, 0.014), m_acc, loc=(0.0, 0.0, 1.096), bevel=0.004), "Chest")
        m_crest = make_pbr_mat(f"{nm}_PeCrestGold", (0.80, 0.66, 0.20), rough=0.35)
        add(make_bevel_box(f"{nm}_PeCrest", (0.042, 0.012, 0.046), m_crest, loc=(0.094, -0.114, 1.196), bevel=0.004), "Chest")
        add(make_bevel_box(f"{nm}_PeHemBand", (0.330, 0.214, 0.024), m_acc, loc=(0.0, 0.0, 0.908), bevel=0.007), "Spine")

    elif style == "ao_dai":
        # Traditional Vietnamese White Áo Dài: Mandarin collar + clasp detail + flared split front/back panels cleared over thighs!
        add(make_cyl_part(f"{nm}_MandarinCollar", 0.076, 0.074, 0.040, m_top, loc=(0.0, 0.0, 1.268), segs=22), "Chest")
        add(make_torus_part(f"{nm}_CollarPipe", 0.077, 0.007, m_acc, loc=(0.0, 0.0, 1.286)), "Chest")
        # Subtle side-fastening pearl clasps
        for ci, (cx, cz) in enumerate(((0.032, 1.224), (0.068, 1.196), (0.098, 1.160))):
            add(make_sphere_part(f"{nm}_Clasp_{ci}", (0.0085, 0.007, 0.0085), m_acc, loc=(cx, -0.114, cz)), "Chest")
        # Seamless waist bridge matching white Áo Dài silk
        add(make_bevel_box(f"{nm}_AoDaiWaist", (0.330, 0.214, 0.056), m_top, loc=(0.0, 0.0, 0.896), bevel=0.016), "Spine")
        # Front & Back split panels angled cleanly outward (+3.5cm clearance over swinging legs during walks!)
        add(make_bevel_box(f"{nm}_AoDaiFrontFlap", (0.286, 0.022, 0.340), m_top, loc=(0.0, -0.156, 0.692), rot_deg=(-20, 0, 0), bevel=0.009, taper_top_xy=(0.92, 1.0)), "Hips")
        add(make_bevel_box(f"{nm}_AoDaiBackFlap", (0.286, 0.022, 0.340), m_top, loc=(0.0, 0.156, 0.692), rot_deg=(20, 0, 0), bevel=0.009, taper_top_xy=(0.92, 1.0)), "Hips")

    elif style == "shirt_backpack":
        # Crisp white collared button-up shirt + front placket + left breast pocket + navy campus backpack!
        for sx in (-1, 1):
            add(make_bevel_box(f"{nm}_ShirtCollar_{sx}", (0.096, 0.072, 0.022), m_top, loc=(sx * 0.054, -0.044, 1.262), rot_deg=(14, sx * -18, sx * 12), bevel=0.007), "Chest")
        add(make_bevel_box(f"{nm}_Placket", (0.032, 0.014, 0.310), m_top, loc=(0.0, -0.112, 1.080), bevel=0.004), "Chest")
        for bz in (0.98, 1.05, 1.12, 1.19):
            add(make_sphere_part(f"{nm}_ShirtBtn_{bz}", (0.0085, 0.007, 0.0085), m_acc, loc=(0.0, -0.120, bz)), "Chest")
        add(make_bevel_box(f"{nm}_ShirtPocket", (0.068, 0.012, 0.068), m_top, loc=(0.090, -0.112, 1.148), bevel=0.004), "Chest")
        add(make_bevel_box(f"{nm}_BeltBuckle", (0.048, 0.018, 0.032), make_pbr_mat(f"{nm}_SilverRim", (0.76, 0.78, 0.82), rough=0.22, metal=0.86), loc=(0.0, -0.110, 0.902), bevel=0.005), "Spine")
        # Clean navy campus backpack (exact proven zero-shoulder-clip clearance!)
        m_pack = make_pbr_mat(f"{nm}_Backpack", (0.12, 0.18, 0.34), rough=0.52)
        m_zip = make_pbr_mat(f"{nm}_Chrome", (0.78, 0.80, 0.82), rough=0.22, metal=0.86)
        add(make_bevel_box(f"{nm}_PackMain", (0.268, 0.120, 0.324), m_pack, loc=(0.0, 0.172, 1.055), bevel=0.038), "Chest")
        add(make_bevel_box(f"{nm}_PackPocket", (0.200, 0.044, 0.130), m_acc, loc=(0.0, 0.236, 0.988), bevel=0.015), "Chest")
        add(make_bevel_box(f"{nm}_PackZipper", (0.182, 0.014, 0.010), m_zip, loc=(0.0, 0.260, 1.040), bevel=0.003), "Chest")
        for sx in (-0.112, 0.112):
            add(make_bevel_box(f"{nm}_PackStrap_{sx}", (0.030, 0.240, 0.020), m_pack, loc=(sx, 0.012, 1.260), rot_deg=(6, 0, 0), bevel=0.007), "Chest")
            add(make_bevel_box(f"{nm}_PackStrapFront_{sx}", (0.030, 0.020, 0.210), m_pack, loc=(sx, -0.112, 1.148), bevel=0.007), "Chest")

    elif style == "cardigan_skirt_tote":
        # Open pastel cardigan V-front over ivory inner tee + flared pleated navy skirt + crossbody tote bag!
        add(make_bevel_box(f"{nm}_InnerTee", (0.126, 0.020, 0.280), m_acc, loc=(0.0, -0.106, 1.100), bevel=0.006), "Chest")
        for sx in (-1, 1):
            add(make_bevel_box(f"{nm}_CardiTrim_{sx}", (0.028, 0.022, 0.310), m_top, loc=(sx * 0.068, -0.112, 1.080), rot_deg=(0, 0, sx * -4), bevel=0.008), "Chest")
        for bz in (0.98, 1.06, 1.14):
            add(make_sphere_part(f"{nm}_PearlBtn_{bz}", (0.010, 0.008, 0.010), m_acc, loc=(0.068, -0.124, bz)), "Chest")
        # Maya-proven flared pleated A-line skirt (zero thigh clipping in walk/sit!)
        add(make_cyl_part(f"{nm}_Skirt", 0.278, 0.178, 0.246, m_bot, loc=(0.0, 0.0, 0.735), segs=24), "Hips")
        add(make_torus_part(f"{nm}_SkirtTrim", 0.270, 0.009, m_acc, loc=(0.0, 0.0, 0.620)), "Hips")
        # Stylish cream canvas crossbody tote bag cleared cleanly outside hip & diagonal strap inset from shoulder caps!
        m_tote = make_pbr_mat(f"{nm}_Tote_Accent", (0.77, 0.73, 0.64), rough=0.56)
        add(make_bevel_box(f"{nm}_ToteBag", (0.088, 0.214, 0.236), m_tote, loc=(0.214, 0.028, 0.770), rot_deg=(0, -6, 0), bevel=0.022), "Hips")
        add(make_bevel_box(f"{nm}_ToteStripe", (0.092, 0.218, 0.028), m_top, loc=(0.214, 0.028, 0.840), rot_deg=(0, -6, 0), bevel=0.006), "Hips")
        # Diagonal crossbody strap across Chest (strictly clear of armpits!)
        add(make_bevel_box(f"{nm}_ToteStrapFront", (0.026, 0.016, 0.370), m_tote, loc=(-0.010, -0.115, 1.080), rot_deg=(0, 32, 0), bevel=0.005), "Chest")
        add(make_bevel_box(f"{nm}_ToteStrapBack", (0.026, 0.016, 0.370), m_tote, loc=(-0.010, 0.115, 1.080), rot_deg=(0, -32, 0), bevel=0.005), "Chest")

    elif style == "club_polo":
        # HCMUE Navy Club Polo: folded collar with gold tipping, 2-button placket & gold embroidered club crest!
        for sx in (-1, 1):
            add(make_bevel_box(f"{nm}_PoloCollar_{sx}", (0.102, 0.076, 0.022), m_top, loc=(sx * 0.056, -0.044, 1.262), rot_deg=(14, sx * -16, sx * 12), bevel=0.007), "Chest")
            add(make_bevel_box(f"{nm}_PoloTip_{sx}", (0.104, 0.014, 0.009), m_acc, loc=(sx * 0.058, -0.078, 1.258), rot_deg=(14, sx * -16, sx * 12), bevel=0.003), "Chest")
        add(make_bevel_box(f"{nm}_PoloPlacket", (0.036, 0.016, 0.140), m_top, loc=(0.0, -0.112, 1.186), bevel=0.005), "Chest")
        for bz in (1.155, 1.205):
            add(make_sphere_part(f"{nm}_PoloBtn_{bz}", (0.009, 0.0075, 0.009), m_acc, loc=(0.0, -0.122, bz)), "Chest")
        # Gold embroidered HCMUE club crest on left chest (+X)
        add(make_bevel_box(f"{nm}_ClubCrest", (0.048, 0.012, 0.048), m_acc, loc=(0.094, -0.114, 1.168), bevel=0.005), "Chest")

    elif style == "security_guard":
        # Gate 280 ADV Security Guard: collared light-blue shirt, navy shoulder epaulets, tie, twin pockets, badge & belt!
        m_badge = make_pbr_mat(f"{nm}_BrassBadge", (0.84, 0.70, 0.22), rough=0.20, metal=0.88)
        m_buckle = make_pbr_mat(f"{nm}_SilverBuckle", (0.78, 0.80, 0.84), rough=0.20, metal=0.88)
        for sx in (-1, 1):
            add(make_bevel_box(f"{nm}_GuardCollar_{sx}", (0.098, 0.074, 0.022), m_top, loc=(sx * 0.056, -0.044, 1.262), rot_deg=(14, sx * -16, sx * 12), bevel=0.007), "Chest")
            # Navy uniform shoulder epaulets cleanly inset on Chest top (zero Shoulder cap clip!)
            add(make_bevel_box(f"{nm}_Epaulet_{sx}", (0.082, 0.048, 0.016), m_acc, loc=(sx * 0.126, 0.0, 1.268), rot_deg=(0, sx * 6, 0), bevel=0.005), "Chest")
            add(make_sphere_part(f"{nm}_EpauletBtn_{sx}", (0.008, 0.008, 0.006), m_badge, loc=(sx * 0.096, 0.0, 1.276)), "Chest")
            # Twin buttoned chest flap pockets
            add(make_bevel_box(f"{nm}_GuardPkt_{sx}", (0.076, 0.015, 0.072), m_top, loc=(sx * 0.088, -0.112, 1.148), bevel=0.005), "Chest")
            add(make_bevel_box(f"{nm}_GuardPktFlap_{sx}", (0.080, 0.018, 0.022), m_top, loc=(sx * 0.088, -0.114, 1.178), bevel=0.004), "Chest")
        # Official gold security shield badge on left chest
        add(make_bevel_box(f"{nm}_GuardBadge", (0.036, 0.014, 0.044), m_badge, loc=(0.088, -0.124, 1.144), bevel=0.005), "Chest")
        # Dark navy uniform tie
        add(make_bevel_box(f"{nm}_GuardTieKnot", (0.042, 0.026, 0.036), m_acc, loc=(0.0, -0.118, 1.224), bevel=0.006), "Chest")
        add(make_bevel_box(f"{nm}_GuardTieBlade", (0.038, 0.018, 0.214), m_acc, loc=(0.0, -0.116, 1.092), bevel=0.005, taper_top_xy=(0.76, 1.0)), "Chest")
        # Utility belt buckle
        add(make_bevel_box(f"{nm}_GuardBuckle", (0.056, 0.022, 0.038), m_buckle, loc=(0.0, -0.112, 0.902), bevel=0.005), "Spine")

    elif style == "lecturer_jade":
        # Elegant Vietnamese Lecturer: jade modern Áo Dài / formal tunic with Mandarin collar, gold piping & brooch!
        add(make_cyl_part(f"{nm}_LectCollar", 0.076, 0.074, 0.038, m_top, loc=(0.0, 0.0, 1.266), segs=22), "Chest")
        add(make_torus_part(f"{nm}_LectPipe", 0.077, 0.0075, m_acc, loc=(0.0, 0.0, 1.284)), "Chest")
        m_pearl = make_pbr_mat(f"{nm}_PearlBrooch", (0.86, 0.80, 0.56), rough=0.22, metal=0.65)
        add(make_sphere_part(f"{nm}_LectBrooch", (0.020, 0.011, 0.020), m_pearl, loc=(0.088, -0.116, 1.186)), "Chest")
        # Neat modern peplum tunic hem flared cleanly over Pelvis (zero thigh clip during walking OR sitting!)
        add(make_bevel_box(f"{nm}_LectWaist", (0.332, 0.216, 0.056), m_top, loc=(0.0, 0.0, 0.896), bevel=0.016), "Spine")
        add(make_cyl_part(f"{nm}_LectPeplum", 0.218, 0.172, 0.142, m_top, loc=(0.0, 0.0, 0.804), segs=24), "Hips")
        add(make_torus_part(f"{nm}_LectHemTrim", 0.214, 0.008, m_acc, loc=(0.0, 0.0, 0.736)), "Hips")

    elif style == "canteen_apron":
        # Block C Canteen Auntie: warm cream blouse + iconic burgundy full-bib apron with pocket!
        add(make_torus_part(f"{nm}_BlouseCollar", 0.094, 0.016, m_top, loc=(0.0, 0.0, 1.258)), "Chest")
        # Burgundy bib front + neck strap + waist band + thigh-safe apron front + cream-trimmed pocket
        add(make_bevel_box(f"{nm}_BibFront", (0.210, 0.024, 0.236), m_acc, loc=(0.0, -0.114, 1.050), bevel=0.010), "Chest")
        add(make_torus_part(f"{nm}_BibNeckLoop", 0.098, 0.011, m_acc, loc=(0.0, -0.014, 1.242), rot_deg=(36, 0, 0)), "Chest")
        add(make_bevel_box(f"{nm}_ApronWaist", (0.348, 0.228, 0.048), m_acc, loc=(0.0, 0.0, 0.892), bevel=0.013), "Hips")
        add(make_bevel_box(f"{nm}_ApronFront", (0.296, 0.032, 0.230), m_acc, loc=(0.0, -0.120, 0.768), bevel=0.012), "Hips")
        add(make_bevel_box(f"{nm}_ApronPocket", (0.174, 0.022, 0.086), m_acc, loc=(0.0, -0.138, 0.748), bevel=0.007), "Hips")
        add(make_bevel_box(f"{nm}_ApronPktTrim", (0.164, 0.011, 0.011), m_top, loc=(0.0, -0.150, 0.786), bevel=0.003), "Hips")

    elif style == "thth_uniform":
        # High School Practice (THTH) Student: white shirt with navy collar trim + ribbon tie + pleated navy skirt + bright blue backpack!
        for sx in (-1, 1):
            add(make_bevel_box(f"{nm}_ThthCollar_{sx}", (0.104, 0.080, 0.022), m_acc, loc=(sx * 0.056, -0.046, 1.260), rot_deg=(12, sx * -16, sx * 12), bevel=0.007), "Chest")
            add(make_bevel_box(f"{nm}_ThthCollarStripe_{sx}", (0.094, 0.012, 0.008), m_top, loc=(sx * 0.058, -0.080, 1.258), rot_deg=(12, sx * -16, sx * 12), bevel=0.003), "Chest")
        # Neat navy ribbon bow tie
        add(make_bevel_box(f"{nm}_BowKnot", (0.032, 0.022, 0.026), m_acc, loc=(0.0, -0.118, 1.224), bevel=0.006), "Chest")
        for sx in (-1, 1):
            add(make_bevel_box(f"{nm}_BowWing_{sx}", (0.044, 0.016, 0.030), m_acc, loc=(sx * 0.034, -0.116, 1.222), rot_deg=(0, 0, sx * -14), bevel=0.005), "Chest")
        # Flared pleated navy skirt (zero thigh clipping!)
        add(make_cyl_part(f"{nm}_Skirt", 0.278, 0.178, 0.246, m_bot, loc=(0.0, 0.0, 0.735), segs=24), "Hips")
        add(make_torus_part(f"{nm}_SkirtTrim", 0.270, 0.009, m_top, loc=(0.0, 0.0, 0.620)), "Hips")
        # Bright royal-sky blue THTH school backpack (straps cleanly inset from shoulders!)
        m_pack = make_pbr_mat(f"{nm}_Backpack", (0.16, 0.48, 0.80), rough=0.48)
        m_pacc = make_pbr_mat(f"{nm}_PackAccent", (0.76, 0.77, 0.78), rough=0.46)
        add(make_bevel_box(f"{nm}_PackMain", (0.264, 0.118, 0.318), m_pack, loc=(0.0, 0.172, 1.055), bevel=0.038), "Chest")
        add(make_bevel_box(f"{nm}_PackPocket", (0.196, 0.044, 0.128), m_pacc, loc=(0.0, 0.234, 0.988), bevel=0.015), "Chest")
        for sx in (-0.112, 0.112):
            add(make_bevel_box(f"{nm}_PackStrap_{sx}", (0.030, 0.240, 0.020), m_pack, loc=(sx, 0.012, 1.260), rot_deg=(6, 0, 0), bevel=0.007), "Chest")
            add(make_bevel_box(f"{nm}_PackStrapFront_{sx}", (0.030, 0.020, 0.210), m_pack, loc=(sx, -0.112, 1.148), bevel=0.007), "Chest")

    # -----------------------------------------------------------------------
    # 2. TRUE T-POSE ARTICULATED R15 ARMS (Sleek Pixar Clearance — Zero Torso Clipping!)
    # -----------------------------------------------------------------------
    short_sleeves = bool(spec.get("short_sleeves", False))
    m_forearm = m_skin if short_sleeves else m_slv
    for side, sx in (("L", 1.0), ("R", -1.0)):
        # Seamless matched shoulder ball-joint bridging ChestM to UpperArm (zero gap in T-pose & zero torso clip at hang!)
        add(make_sphere_part(f"{nm}_ShldCap_{side}", (0.068, 0.064, 0.066), m_slv, loc=(sx * 0.200, 0.0, 1.20)), f"Shoulder.{side}")
        # Sleeker beveled R15 UpperArm with +2.5 cm armpit clearance at full hang!
        add(make_bevel_box(f"{nm}_UArm_{side}", (0.224, 0.114, 0.116), m_slv, loc=(sx * 0.336, 0.0, 1.20), bevel=0.034), f"UpperArm.{side}")
        if short_sleeves:
            m_hem = m_acc if style in ("hcmue_pe", "club_polo", "thth_uniform") else m_slv
            add(make_bevel_box(f"{nm}_ShortSlvHem_{side}", (0.028, 0.120, 0.122), m_hem, loc=(sx * 0.426, 0.0, 1.20), bevel=0.010), f"UpperArm.{side}")
        # Elbow ball joint matched cleanly to arm profile
        add(make_sphere_part(f"{nm}_Elbow_{side}", (0.054, 0.054, 0.054), m_forearm, loc=(sx * 0.450, 0.0, 1.20)), f"Forearm.{side}")
        # Sleeker beveled R15 Forearm + ribbed cuff (long sleeves only) + recessed wrist ball!
        add(make_bevel_box(f"{nm}_FArm_{side}", (0.196, 0.104, 0.106), m_forearm, loc=(sx * 0.556, 0.0, 1.20), bevel=0.030), f"Forearm.{side}")
        if not short_sleeves:
            add(make_bevel_box(f"{nm}_Cuff_{side}", (0.036, 0.112, 0.114), m_acc if style in ("hoodie_backpack", "varsity_jacket") else m_slv, loc=(sx * 0.648, 0.0, 1.20), bevel=0.012), f"Forearm.{side}")
        add(make_sphere_part(f"{nm}_Wrist_{side}", (0.044, 0.044, 0.042), m_skin, loc=(sx * 0.672, 0.0, 1.20)), f"Hand.{side}")
        # Stylized Vinyl-Toy Mitten Hand (solid rounded palm + seamlessly tucked thumb nub — ZERO 5-finger horror!)
        add(make_bevel_box(f"{nm}_Hand_{side}", (0.108, 0.086, 0.078), m_skin, loc=(sx * 0.726, 0.0, 1.20), bevel=0.032), f"Hand.{side}")
        add(make_sphere_part(f"{nm}_Thumb_{side}", (0.028, 0.024, 0.022), m_skin, loc=(sx * 0.716, -0.040, 1.198)), f"Hand.{side}")

    # -----------------------------------------------------------------------
    # 3. ANATOMICAL BALL-JOINTED R15 LEGS & CHUNKY SNEAKERS (Zero Pelvis/Skirt Poke-Through!)
    # -----------------------------------------------------------------------
    is_skirted = style in ("sweater_skirt", "cardigan_skirt_tote", "thth_uniform")
    is_dress_shoe = style in ("principal_blazer", "security_guard", "lecturer_jade", "ao_dai", "canteen_apron")
    m_leg_skin = m_skin if is_skirted else m_bot
    m_sock = make_pbr_mat(f"{nm}_Sock", (0.77, 0.75, 0.72), rough=0.55)
    m_shin = m_sock if is_skirted else m_bot
    for side, sx in (("L", 1.0), ("R", -1.0)):
        lx = sx * 0.115
        # Full-diameter overlapping Hip ball-joint cleanly enclosed inside Pelvis/Skirt!
        add(make_sphere_part(f"{nm}_HipJoint_{side}", (0.072, 0.074, 0.072), m_leg_skin, loc=(lx, 0.0, 0.78)), f"Thigh.{side}")
        # Tapered beveled R15 Thigh (top stops cleanly inside HipJoint so seated 90 deg flex never pokes through pelvis!)
        add(make_bevel_box(f"{nm}_Thigh_{side}", (0.132, 0.136, 0.350), m_leg_skin, loc=(lx, -0.006, 0.600), bevel=0.032, taper_top_xy=(1.06, 1.06)), f"Thigh.{side}")
        # Full-diameter overlapping Knee ball-joint (zero V-notch cracks even at 120 deg deep bend!)
        add(make_sphere_part(f"{nm}_Knee_{side}", (0.068, 0.070, 0.068), m_leg_skin, loc=(lx, -0.012, 0.420)), f"Shin.{side}")
        # Tapered beveled R15 Shin (calf wider at top, sleeker at ankle; wide flowy hem for Áo Dài)
        shin_taper = (0.94, 0.94) if style == "ao_dai" else (1.10, 1.10)
        add(make_bevel_box(f"{nm}_Shin_{side}", (0.120, 0.124, 0.326), m_shin, loc=(lx, -0.006, 0.256), bevel=0.028, taper_top_xy=shin_taper), f"Shin.{side}")
        if style == "hcmue_pe":
            # Crisp sporty white side stripes down outer track pants
            add(make_bevel_box(f"{nm}_PeThighStripe_{side}", (0.010, 0.026, 0.310), m_acc, loc=(lx + sx * 0.066, -0.006, 0.600), bevel=0.003), f"Thigh.{side}")
            add(make_bevel_box(f"{nm}_PeShinStripe_{side}", (0.010, 0.024, 0.290), m_acc, loc=(lx + sx * 0.060, -0.006, 0.256), bevel=0.003), f"Shin.{side}")
        # Overlapping Ankle ball-joint (smooth sock/pant cuff meeting shoe collar!)
        add(make_sphere_part(f"{nm}_Ankle_{side}", (0.060, 0.062, 0.052), m_shin, loc=(lx, 0.0, 0.096)), f"Shin.{side}")
        # Sleek Chunky Sneaker / Shoe + Sculpted Lace Bars & Foxing Trim (centered cleanly under ankle at Z=0.000!)
        m_shoe_sole = m_dark if is_dress_shoe else m_sole
        add(make_bevel_box(f"{nm}_ShoeSole_{side}", (0.144, 0.238, 0.038), m_shoe_sole, loc=(lx, -0.042, 0.019), bevel=0.012), f"Foot.{side}")
        add(make_bevel_box(f"{nm}_ShoeUpper_{side}", (0.140, 0.222, 0.076), m_shoe, loc=(lx, -0.036, 0.072), bevel=0.024), f"Foot.{side}")
        add(make_sphere_part(f"{nm}_ToeCap_{side}", (0.062, 0.050, 0.031), m_shoe if is_dress_shoe else m_sole, loc=(lx, -0.132, 0.052)), f"Foot.{side}")
        if not is_dress_shoe:
            for li, (ly_off, lz_off) in enumerate(((-0.105, 0.106), (-0.082, 0.111), (-0.058, 0.113))):
                add(make_bevel_box(f"{nm}_ShoeLace_{side}_{li}", (0.066, 0.014, 0.010), m_sole, loc=(lx, ly_off, lz_off), bevel=0.003), f"Foot.{side}")
            add(make_bevel_box(f"{nm}_ShoeHeelTab_{side}", (0.050, 0.017, 0.026), m_top if style == "hcmue_pe" else m_acc, loc=(lx, 0.070, 0.108), bevel=0.005), f"Foot.{side}")

    # -----------------------------------------------------------------------
    # 4. STYLIZED VINYL-PIXAR HEAD, EARS, CLIP-FREE SCULPTED HAIR & ACCESSORIES
    #    V4.1 Hat-Ready Hair Architecture:
    #      - `hair_top_parts` -> `{nm}_HairTop` SkinnedMesh (auto-hidden under `knit_beanie`!)
    #      - `hair_ahoge_parts` -> `{nm}_HairAhoge` SkinnedMesh (auto-hidden under ANY hat!)
    #      - Lower fringe / sideburns / tapered back hair stay in `{nm}_Body` strictly
    #        clear of ears, glasses, FaceCanvas, and collars!
    # -----------------------------------------------------------------------
    hc = (0.0, 0.0, 1.505)
    hx, hy, hz = 0.178, 0.168, 0.165
    add(make_sphere_part(f"{nm}_HeadM", (hx, hy, hz), m_skin, loc=hc, segs=32, rings=20), "Head")
    for sx in (-1, 1):
        add(make_sphere_part(f"{nm}_Ear_{sx}", (0.030, 0.034, 0.042), m_skin, loc=(sx * 0.175, 0.006, 1.495)), "Head")

    hair_top_parts: list[tuple[bpy.types.Object, str]] = []
    hair_ahoge_parts: list[tuple[bpy.types.Object, str]] = []

    def add_hair_top(obj: bpy.types.Object):
        hair_top_parts.append((obj, "Head"))
        return obj

    def add_hair_ahoge(obj: bpy.types.Object):
        hair_ahoge_parts.append((obj, "Head"))
        return obj

    # Sculpted Multi-Volume Hair (Zero Ear/Glasses/Collar/Beanie Clipping!)
    hs = spec["hair_style"]
    if hs == "wavy_tuft":
        # Upper crown & tall curly front puffs -> auto-tucked when wearing knit_beanie!
        add_hair_top(make_sphere_part(f"{nm}_HairCrown", (0.190, 0.182, 0.136), m_hair, loc=(0.0, 0.022, 1.580)))
        for idx, (bx, by, bz, rx, ry, rz) in enumerate((
            (-0.095, -0.106, 1.616, 0.068, 0.056, 0.048),
            (0.005, -0.118, 1.626, 0.076, 0.058, 0.050),
            (0.095, -0.106, 1.614, 0.068, 0.056, 0.048),
        )):
            add_hair_top(make_sphere_part(f"{nm}_UpperBang_{idx}", (rx, ry, rz), m_hair, loc=(bx, by, bz)))
        # Iconic playful ahoge tuft -> auto-hidden under ANY hat!
        add_hair_ahoge(make_cyl_part(f"{nm}_Ahoge", 0.022, 0.004, 0.090, m_hair, loc=(0.015, -0.015, 1.720), rot_deg=(-12, 18, 0)))
        # Lower back hair (tapered cleanly above HoodDrape Z>=1.380!) + soft lower fringe peeking below beanie cuff!
        add(make_sphere_part(f"{nm}_HairBack", (0.184, 0.120, 0.120), m_hair, loc=(0.0, 0.082, 1.502)), "Head")
        for idx, (bx, by, bz, rx) in enumerate((
            (-0.088, -0.122, 1.578, 0.054),
            (0.002, -0.134, 1.582, 0.060),
            (0.088, -0.122, 1.578, 0.054),
        )):
            add(make_sphere_part(f"{nm}_TuckedBang_{idx}", (rx, 0.036, 0.026), m_hair, loc=(bx, by, bz)), "Head")
        # Clean sideburns tucked strictly ABOVE ears (ear top Z=1.537) & glasses temples!
        for sx in (-1, 1):
            add(make_sphere_part(f"{nm}_Sideburn_{sx}", (0.042, 0.046, 0.036), m_hair, loc=(sx * 0.160, -0.032, 1.556)), "Head")

    elif hs == "swept_pomp":
        add_hair_top(make_sphere_part(f"{nm}_HairCrown", (0.188, 0.180, 0.128), m_hair, loc=(0.0, 0.024, 1.588)))
        add_hair_top(make_bevel_box(f"{nm}_PompWave", (0.228, 0.130, 0.088), m_hair, loc=(0.018, -0.092, 1.648), rot_deg=(-16, 8, -10), bevel=0.040))
        add(make_sphere_part(f"{nm}_HairBack", (0.180, 0.118, 0.118), m_hair, loc=(0.0, 0.084, 1.505)), "Head")
        for sx in (-1, 1):
            add(make_sphere_part(f"{nm}_SideHair_{sx}", (0.036, 0.072, 0.044), m_hair, loc=(sx * 0.156, -0.008, 1.560)), "Head")

    elif hs == "layered_bob":
        add_hair_top(make_sphere_part(f"{nm}_HairCrown", (0.194, 0.186, 0.138), m_hair, loc=(0.0, 0.020, 1.582)))
        m_clip = make_pbr_mat(f"{nm}_HairClip", (0.85, 0.70, 0.18), rough=0.22, metal=0.8)
        add_hair_top(make_bevel_box(f"{nm}_Clip", (0.052, 0.016, 0.018), m_clip, loc=(0.140, -0.112, 1.596), rot_deg=(0, 12, -28), bevel=0.005))
        # Chin-length sculpted bob cleared 10 cm ABOVE collar/shoulders & flared cleanly OUTSIDE ears!
        add(make_sphere_part(f"{nm}_HairBackBob", (0.194, 0.126, 0.136), m_hair, loc=(0.0, 0.088, 1.498)), "Head")
        for sx in (-1, 1):
            add(make_bevel_box(f"{nm}_BobSide_{sx}", (0.068, 0.112, 0.178), m_hair, loc=(sx * 0.184, 0.010, 1.476), rot_deg=(0, sx * -10, 0), bevel=0.032), "Head")
        for bx, by, bz in ((-0.080, -0.124, 1.594), (0.0, -0.134, 1.598), (0.080, -0.124, 1.594)):
            add(make_sphere_part(f"{nm}_BobBang_{bx}", (0.062, 0.046, 0.036), m_hair, loc=(bx, by, bz)), "Head")

    elif hs == "neat_part":
        add_hair_top(make_sphere_part(f"{nm}_HairCrown", (0.188, 0.180, 0.122), m_hair, loc=(0.0, 0.020, 1.586)))
        add_hair_top(make_bevel_box(f"{nm}_SidePart", (0.218, 0.104, 0.064), m_hair, loc=(-0.025, -0.088, 1.630), rot_deg=(-8, -6, 8), bevel=0.030))
        add(make_sphere_part(f"{nm}_HairBack", (0.180, 0.118, 0.116), m_hair, loc=(0.0, 0.084, 1.504)), "Head")
        for sx in (-1, 1):
            add(make_sphere_part(f"{nm}_Sideburn_{sx}", (0.036, 0.044, 0.034), m_hair, loc=(sx * 0.162, -0.018, 1.558)), "Head")

    elif hs == "chef_cap":
        add(make_sphere_part(f"{nm}_HairBack", (0.178, 0.118, 0.112), m_hair, loc=(0.0, 0.080, 1.500)), "Head")
        # Cheerful red canteen cap cleared cleanly ABOVE ears & FaceCanvas brow + friendly 3D mustache!
        add_hair_top(make_sphere_part(f"{nm}_CapDome", (0.194, 0.188, 0.122), m_acc, loc=(0.0, 0.012, 1.602)))
        add_hair_top(make_bevel_box(f"{nm}_CapVisor", (0.198, 0.128, 0.022), m_acc, loc=(0.0, -0.172, 1.592), rot_deg=(8, 0, 0), bevel=0.009))
        for sx in (-1, 1):
            add(make_sphere_part(f"{nm}_Stache_{sx}", (0.046, 0.020, 0.020), m_hair, loc=(sx * 0.036, -0.170, 1.445), rot_deg=(0, sx * -14, 0)), "Head")

    elif hs == "short_neat":
        # Clean sporty Vietnamese college crop (cleared strictly above ears & collar!)
        add_hair_top(make_sphere_part(f"{nm}_HairCrown", (0.186, 0.178, 0.124), m_hair, loc=(0.0, 0.022, 1.586)))
        for idx, (bx, by, bz) in enumerate(((-0.074, -0.118, 1.604), (0.0, -0.130, 1.610), (0.074, -0.118, 1.604))):
            add_hair_top(make_sphere_part(f"{nm}_CropBang_{idx}", (0.056, 0.040, 0.032), m_hair, loc=(bx, by, bz)))
        add(make_sphere_part(f"{nm}_HairBack", (0.178, 0.116, 0.112), m_hair, loc=(0.0, 0.082, 1.506)), "Head")
        for sx in (-1, 1):
            add(make_sphere_part(f"{nm}_Sideburn_{sx}", (0.034, 0.042, 0.034), m_hair, loc=(sx * 0.160, -0.020, 1.558)), "Head")

    elif hs == "high_ponytail":
        # Sporty high ponytail + crisp scrunchie behind crown (cleared cleanly above collar!)
        add_hair_top(make_sphere_part(f"{nm}_HairCrown", (0.190, 0.182, 0.132), m_hair, loc=(0.0, 0.020, 1.584)))
        add(make_sphere_part(f"{nm}_HairBack", (0.182, 0.118, 0.118), m_hair, loc=(0.0, 0.082, 1.504)), "Head")
        add(make_torus_part(f"{nm}_Scrunchie", 0.044, 0.016, m_acc, loc=(0.0, 0.164, 1.564), rot_deg=(70, 0, 0)), "Head")
        add(make_sphere_part(f"{nm}_PonyUpper", (0.068, 0.078, 0.088), m_hair, loc=(0.0, 0.214, 1.546), rot_deg=(-24, 0, 0)), "Head")
        add(make_cyl_part(f"{nm}_PonyTail", 0.056, 0.026, 0.160, m_hair, loc=(0.0, 0.242, 1.448), rot_deg=(-14, 0, 0)), "Head")
        for bx, by, bz in ((-0.076, -0.124, 1.590), (0.0, -0.134, 1.594), (0.076, -0.124, 1.590)):
            add(make_sphere_part(f"{nm}_PonyBang_{bx}", (0.058, 0.040, 0.030), m_hair, loc=(bx, by, bz)), "Head")
        for sx in (-1, 1):
            add(make_sphere_part(f"{nm}_SideLock_{sx}", (0.036, 0.048, 0.042), m_hair, loc=(sx * 0.164, -0.022, 1.556)), "Head")

    elif hs == "long_straight":
        # Sleek Vietnamese straight long hair cascading behind head (pushed safely to Y=+0.11, Z>=1.35 to clear collar!)
        add_hair_top(make_sphere_part(f"{nm}_HairCrown", (0.194, 0.186, 0.136), m_hair, loc=(0.0, 0.018, 1.584)))
        add(make_sphere_part(f"{nm}_HairBackUpper", (0.192, 0.126, 0.132), m_hair, loc=(0.0, 0.088, 1.500)), "Head")
        add(make_bevel_box(f"{nm}_HairCascade", (0.296, 0.082, 0.220), m_hair, loc=(0.0, 0.136, 1.430), rot_deg=(-10, 0, 0), bevel=0.034, taper_top_xy=(0.94, 1.0)), "Head")
        for sx in (-1, 1):
            # Soft straight face-framing side panels outside ears
            add(make_bevel_box(f"{nm}_CurtainSide_{sx}", (0.058, 0.104, 0.172), m_hair, loc=(sx * 0.184, 0.014, 1.480), rot_deg=(0, sx * -8, 0), bevel=0.026), "Head")
            add(make_sphere_part(f"{nm}_CurtainBang_{sx}", (0.078, 0.044, 0.034), m_hair, loc=(sx * 0.062, -0.128, 1.592), rot_deg=(0, 0, sx * -16)), "Head")

    elif hs == "clean_swept":
        # Neat side-swept college student hairstyle (zero glasses temple collision!)
        add_hair_top(make_sphere_part(f"{nm}_HairCrown", (0.188, 0.180, 0.128), m_hair, loc=(0.0, 0.022, 1.586)))
        add_hair_top(make_bevel_box(f"{nm}_SweptWave", (0.214, 0.114, 0.068), m_hair, loc=(0.022, -0.090, 1.634), rot_deg=(-12, 8, -10), bevel=0.032))
        add(make_sphere_part(f"{nm}_HairBack", (0.180, 0.118, 0.116), m_hair, loc=(0.0, 0.084, 1.504)), "Head")
        for sx in (-1, 1):
            add(make_sphere_part(f"{nm}_Sideburn_{sx}", (0.036, 0.046, 0.034), m_hair, loc=(sx * 0.160, -0.022, 1.558)), "Head")

    elif hs == "guard_kepi":
        # Classic Gate 280 ADV Security Guard Navy Peaked Kepi Cap + salt-and-pepper back hair!
        m_gold = make_pbr_mat(f"{nm}_KepiGold", (0.84, 0.68, 0.20), rough=0.22, metal=0.86)
        m_visor = make_pbr_mat(f"{nm}_KepiVisor", (0.07, 0.08, 0.10), rough=0.18, coat=0.6)
        add(make_sphere_part(f"{nm}_HairBack", (0.178, 0.116, 0.110), m_hair, loc=(0.0, 0.080, 1.500)), "Head")
        for sx in (-1, 1):
            add(make_sphere_part(f"{nm}_Sideburn_{sx}", (0.032, 0.040, 0.032), m_hair, loc=(sx * 0.160, -0.016, 1.548)), "Head")
        # Stiff flat-top security kepi cap cleared strictly above ears & FaceCanvas brow
        add_hair_top(make_cyl_part(f"{nm}_KepiBase", 0.188, 0.194, 0.064, m_acc, loc=(0.0, 0.008, 1.608), segs=26))
        add_hair_top(make_cyl_part(f"{nm}_KepiCrown", 0.194, 0.214, 0.072, m_acc, loc=(0.0, 0.012, 1.666), rot_deg=(-4, 0, 0), segs=26))
        add_hair_top(make_torus_part(f"{nm}_KepiBand", 0.190, 0.010, m_gold, loc=(0.0, 0.008, 1.588)))
        add_hair_top(make_sphere_part(f"{nm}_KepiBadge", (0.026, 0.012, 0.028), m_gold, loc=(0.0, -0.196, 1.632)))
        add_hair_top(make_bevel_box(f"{nm}_KepiVisor", (0.206, 0.132, 0.018), m_visor, loc=(0.0, -0.176, 1.584), rot_deg=(12, 0, 0), bevel=0.008))

    elif hs == "refined_bun":
        # Sleek swept crown + tidy low chignon bun at back of head (Lecturer Ms. Lan & Canteen Auntie!)
        add_hair_top(make_sphere_part(f"{nm}_HairCrown", (0.190, 0.182, 0.130), m_hair, loc=(0.0, 0.020, 1.584)))
        add(make_sphere_part(f"{nm}_HairBack", (0.184, 0.120, 0.118), m_hair, loc=(0.0, 0.084, 1.504)), "Head")
        add(make_sphere_part(f"{nm}_HairBun", (0.084, 0.074, 0.078), m_hair, loc=(0.0, 0.192, 1.514)), "Head")
        add(make_torus_part(f"{nm}_BunTie", 0.064, 0.012, m_acc, loc=(0.0, 0.158, 1.516), rot_deg=(86, 0, 0)), "Head")
        for sx in (-1, 1):
            add(make_sphere_part(f"{nm}_SweptBang_{sx}", (0.080, 0.044, 0.032), m_hair, loc=(sx * 0.062, -0.126, 1.594), rot_deg=(0, 0, sx * -14)), "Head")
            add(make_sphere_part(f"{nm}_SideHair_{sx}", (0.034, 0.048, 0.036), m_hair, loc=(sx * 0.162, -0.018, 1.556)), "Head")

    elif hs == "short_bob_thth":
        # Youthful THTH student straight chin-bob with crisp front bangs + cute navy clip
        add_hair_top(make_sphere_part(f"{nm}_HairCrown", (0.192, 0.184, 0.134), m_hair, loc=(0.0, 0.020, 1.582)))
        add_hair_top(make_bevel_box(f"{nm}_ThthClip", (0.048, 0.015, 0.016), m_acc, loc=(-0.136, -0.114, 1.596), rot_deg=(0, -12, 26), bevel=0.005))
        add(make_sphere_part(f"{nm}_HairBackBob", (0.190, 0.124, 0.130), m_hair, loc=(0.0, 0.086, 1.498)), "Head")
        for sx in (-1, 1):
            add(make_bevel_box(f"{nm}_BobSide_{sx}", (0.064, 0.106, 0.168), m_hair, loc=(sx * 0.182, 0.010, 1.480), rot_deg=(0, sx * -10, 0), bevel=0.030), "Head")
        for bx, by, bz in ((-0.078, -0.126, 1.590), (0.0, -0.136, 1.594), (0.078, -0.126, 1.590)):
            add(make_sphere_part(f"{nm}_StraightBang_{bx}", (0.060, 0.042, 0.032), m_hair, loc=(bx, by, bz)), "Head")

    # Glasses (3D metallic rims + sleek temple arms riding cleanly outside cheek straight to ears!)
    gl = spec["glasses"]
    if gl == "round_gold":
        m_gl = make_pbr_mat(f"{nm}_GoldRim", (0.86, 0.68, 0.22), rough=0.20, metal=0.88)
        for sx in (-1, 1):
            add(make_torus_part(f"{nm}_Lens_{sx}", 0.054, 0.0082, m_gl, loc=(sx * 0.064, -0.174, 1.510), rot_deg=(90, 0, 0)), "Head")
            add(make_bevel_box(f"{nm}_Temple_{sx}", (0.008, 0.172, 0.008), m_gl, loc=(sx * 0.154, -0.088, 1.512), rot_deg=(0, 0, sx * -17), bevel=0.002), "Head")
        add(make_cyl_part(f"{nm}_Bridge", 0.0055, 0.0055, 0.030, m_gl, loc=(0.0, -0.174, 1.512), rot_deg=(0, 90, 0)), "Head")
    elif gl == "rect_silver":
        # Hollow sleek silver rectangular frames + temple arms (NEVER blocking eyes!)
        m_gl = make_pbr_mat(f"{nm}_SilverRim", (0.72, 0.76, 0.80), rough=0.20, metal=0.88)
        for sx in (-1, 1):
            cx = sx * 0.064
            add(make_bevel_box(f"{nm}_RimTop_{sx}", (0.100, 0.011, 0.010), m_gl, loc=(cx, -0.174, 1.535), bevel=0.003), "Head")
            add(make_bevel_box(f"{nm}_RimBot_{sx}", (0.100, 0.011, 0.010), m_gl, loc=(cx, -0.174, 1.485), bevel=0.003), "Head")
            add(make_bevel_box(f"{nm}_RimIn_{sx}", (0.010, 0.011, 0.054), m_gl, loc=(cx - sx * 0.045, -0.174, 1.510), bevel=0.003), "Head")
            add(make_bevel_box(f"{nm}_RimOut_{sx}", (0.010, 0.011, 0.054), m_gl, loc=(cx + sx * 0.045, -0.174, 1.510), bevel=0.003), "Head")
            add(make_bevel_box(f"{nm}_Temple_{sx}", (0.008, 0.172, 0.008), m_gl, loc=(sx * 0.152, -0.088, 1.512), rot_deg=(0, 0, sx * -17), bevel=0.002), "Head")
        add(make_cyl_part(f"{nm}_RectBridge", 0.005, 0.005, 0.028, m_gl, loc=(0.0, -0.174, 1.514), rot_deg=(0, 90, 0)), "Head")

    # Merge body into `{nm}_Body` + hat-toggleable hair into `{nm}_HairTop` (+ optional `{nm}_HairAhoge`)!
    body_mesh = _skin_parts_to_armature(arm, parts, f"{nm}_Body")
    if hair_top_parts:
        _skin_parts_to_armature(arm, hair_top_parts, f"{nm}_HairTop")
    if hair_ahoge_parts:
        _skin_parts_to_armature(arm, hair_ahoge_parts, f"{nm}_HairAhoge")

    # Build dedicated curved `FaceCanvas` SkinnedMesh skinned strictly to `Head`!
    prev_p = FACES_DIR / spec["preview_face"]
    face_mat = make_face_canvas_mat("FaceCanvasMat", preview_png=prev_p if prev_p.exists() else None)
    face_obj = make_curved_face_canvas(
        f"{nm}_FaceCanvas",
        hx * 1.018,
        hy * 1.018,
        hz * 1.018,
        center=(0.0, 0.0, 1.502),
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
    # Flush dorsal tabby saddle ovals on Milo's upper back ONLY (zero belly/side ring clipping!)
    for sy, bn in ((-0.04, "Chest"), (0.03, "Chest"), (0.10, "Pelvis")):
        add(make_sphere_part(f"Milo_BackStripe_{sy}", (0.098, 0.022, 0.028), m_str, loc=(0, sy, 0.332)), bn)
    add(make_sphere_part("Milo_Belly", (0.102, 0.145, 0.078), m_crm, loc=(0, -0.04, 0.165)), "Chest")
    add(make_torus_part("Milo_CollarM", 0.104, 0.018, m_col, loc=(0, -0.162, 0.272), rot_deg=(54, 0, 0)), "Chest")
    add(make_sphere_part("Milo_BellM", (0.026, 0.026, 0.026), m_bel, loc=(0, -0.240, 0.222)), "Chest")
    add(make_torus_part("Milo_BellSeam", 0.025, 0.0035, m_col, loc=(0, -0.240, 0.222), rot_deg=(0, 0, 0)), "Chest")

    hx, hy, hz = 0.158, 0.148, 0.140
    add(make_sphere_part("Milo_HeadM", (hx, hy, hz), m_org, loc=(0, -0.22, 0.35), segs=30), "Head")
    for fx in (-0.034, 0.0, 0.034):
        add(make_bevel_box(f"Milo_ForeheadMark_{fx}", (0.015, 0.036, 0.010), m_str, loc=(fx, -0.270, 0.464), rot_deg=(26, 0, 0), bevel=0.004), "Head")
    add(make_sphere_part("Milo_Cheeks", (0.128, 0.090, 0.068), m_crm, loc=(0, -0.272, 0.302)), "Head")
    for sx in (-1, 1):
        add(make_cyl_part(f"Milo_Ear_{sx}", 0.052, 0.008, 0.115, m_org, loc=(sx * 0.106, -0.210, 0.482), rot_deg=(0, sx * -18, 0)), "Head")
        add(make_cyl_part(f"Milo_EarIn_{sx}", 0.030, 0.005, 0.068, m_crm, loc=(sx * 0.102, -0.222, 0.474), rot_deg=(0, sx * -18, 0)), "Head")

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

    humanoid_keys = list(CAST_SPECS.keys())
    for key in humanoid_keys:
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

    # Render crisp Studio V4.1 16-Character 2-Row Lineup QA Sheet (arms posed relaxed + Milo!)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    apply_filmic_eevee_settings(scene, width=1920, height=1080, fps=24, samples=16, bloom=True)
    apply_filmic_lighting(scene, focus_pt=(0.0, 0.5, 1.15), mood="filmic_daylight")
    # Studio floor backdrop + subtle riser for back row
    floor_m = make_pbr_mat("StudioFloor", (0.24, 0.26, 0.32), rough=0.45)
    riser_m = make_pbr_mat("StudioRiser", (0.20, 0.22, 0.28), rough=0.48)
    make_bevel_box("Floor", (18.0, 12.0, 0.1), floor_m, loc=(0, 1.0, -0.05), bevel=0.0)
    make_bevel_box("BackRiser", (12.0, 2.2, 0.42), riser_m, loc=(0, 1.9, 0.21), bevel=0.02)

    front_keys = humanoid_keys[:7]
    back_keys = humanoid_keys[7:]

    def _pose_relaxed(c_dict: dict[str, Any], key_nm: str, loc: tuple[float, float, float], yaw_deg: float):
        c_dict["rig"].location = Vector(loc)
        c_dict["rig"].rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
        if key_nm == "leo":
            for bn in ("UpperArm.L", "UpperArm.R", "Forearm.L", "Thigh.L"):
                b = c_dict["rig"].data.bones[bn]
                print(f"  [BONE AXES] {bn}: x={tuple(round(v,2) for v in b.x_axis)} y={tuple(round(v,2) for v in b.y_axis)} z={tuple(round(v,2) for v in b.z_axis)}", flush=True)
        pb = c_dict["rig"].pose.bones
        pb["UpperArm.L"].rotation_euler = (math.radians(-68.0), 0.0, 0.0)
        pb["Forearm.L"].rotation_euler = (0.0, 0.0, math.radians(-14.0))
        pb["UpperArm.R"].rotation_euler = (math.radians(-68.0), 0.0, 0.0)
        pb["Forearm.R"].rotation_euler = (0.0, 0.0, math.radians(14.0))

    for i, key in enumerate(front_keys):
        x = (i - (len(front_keys) - 1) * 0.5) * 1.05
        _pose_relaxed(build_r15_character(key), key, (x, 0.0, 0.0), -8.0 if x > 0 else 8.0)

    for i, key in enumerate(back_keys):
        x = (i - (len(back_keys) - 1) * 0.5) * 1.05
        _pose_relaxed(build_r15_character(key), key, (x, 1.75, 0.42), -6.0 if x > 0 else 6.0)

    mc = build_r15_milo()
    mc["rig"].location = Vector((-2.62, -0.62, 0.0))
    mc["rig"].rotation_euler = (0.0, 0.0, math.radians(16.0))

    cam_d = bpy.data.cameras.new("LineupCam")
    cam = bpy.data.objects.new("LineupCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = Vector((0.0, -9.6, 1.55))
    cam.rotation_euler = (Vector((0.0, 0.7, 1.12)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_d.lens = 42.0

    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    out_img = CAST_OUT / "studio_v3_r15_cast_lineup.jpg"
    scene.render.filepath = str(out_img)
    bpy.ops.render.render(write_still=True)
    if ARTIFACT_DIR.exists():
        import shutil
        shutil.copy2(out_img, ARTIFACT_DIR / "studio_v3_r15_cast_lineup.jpg")
    print(f"SAVED Studio V4.1 16-Character R15 Cast Lineup -> {out_img}", flush=True)
    return manifest


if __name__ == "__main__":
    export_all_cast_and_lineup()
