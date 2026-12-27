"""
6-Character Shared-Armature Stylized Anime/Chibi Cast (`1:3.8` head-to-body ratio,
`1.58m–1.74m` real-world metric scale matching `HCMUE-in-3D` 1:1 architecture!):

  1. Minh     (`1.64m`, Protagonist Student — pastel-mint varsity hoodie, glasses, backpack)
  2. Linh     (`1.58m`, Best Friend — butter-yellow cardigan, navy pleated skirt, bob + clip)
  3. ThayHung (`1.74m`, Strict Dean — crisp white dress shirt, red tie, silver-streaked hair, clipboard)
  4. Khai     (`1.72m`, Mysterious Senior — charcoal long coat, windswept bangs, cool deadpan aura)
  5. ChuNam   (`1.66m`, Canteen Vendor — warm striped tee, crimson kebab apron, cozy mustache)
  6. BeMuop   (`0.42m`, Canteen C Orange Tabby Campus Cat — 13-bone articulated quadruped/dance rig!)

Rigging Architecture (Mixamo-compatible standard 19-bone humanoid Armature):
  - All 5 humanoids share identical bone names (`Root`, `Hips`, `Spine`, `Chest`, `Neck`, `Head`,
    `Shoulder.L/R`, `UpperArm.L/R`, `Forearm.L/R`, `Hand.L/R`, `Thigh.L/R`, `Shin.L/R`, `Foot.L/R`)
    so ANY Blender Action or Mixamo `.fbx` mocap clip plays seamlessly across the entire cast!
  - Character faces `-Y` in local rest pose (so `rotation_z = 0` looks South `-Y`, `180` looks North `+Y`).
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Vector

from vf_pipeline.cinematic3d.materials import (
    load_image,
    make_pbr_material,
    make_stylized_material,
)

REPO_ROOT = Path(__file__).resolve().parents[5]
FACES_DIR = REPO_ROOT / "assets" / "campus_studio" / "faces"


def _col(scene: bpy.types.Scene) -> bpy.types.Collection:
    c = bpy.data.collections.get("80_Campus_Cast")
    if c is None:
        c = bpy.data.collections.new("80_Campus_Cast")
        scene.collection.children.link(c)
    return c


def _attach_to_bone(obj: bpy.types.Object, arm_obj: bpy.types.Object, bone_name: str, scene: bpy.types.Scene) -> bpy.types.Object:
    """Link object into cast collection and bind cleanly to an Armature bone (with exact bone-space transform!)."""
    col = _col(scene)
    if obj.name not in col.objects:
        col.objects.link(obj)
    obj.parent = arm_obj
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    # Preserve world position relative to bone tail (Blender's BONE parenting attaches at bone TAIL!)
    bone = arm_obj.data.bones[bone_name]
    obj.matrix_parent_inverse = (arm_obj.matrix_world @ bone.matrix_local).inverted()
    # Adjust for Blender's built-in tail offset along bone local +Y
    from mathutils import Matrix
    tail_shift = Matrix.Translation((0.0, -bone.length, 0.0))
    obj.matrix_parent_inverse = tail_shift @ bone.matrix_local.inverted()
    return obj


def _make_capsule(
    name: str,
    r_bot: float,
    r_top: float,
    length: float,
    mat: bpy.types.Material,
    loc: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0, 0, 0),
    segments: int = 24,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments, radius1=r_bot, radius2=r_top, depth=length
    )
    cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 0.001]
    bmesh.ops.bevel(
        bm,
        geom=cap_edges,
        offset=min(r_bot, r_top, length * 0.42) * 0.58,
        segments=5,
        affect="EDGES",
        clamp_overlap=True,
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.data.materials.append(mat)
    return obj


def _make_skinned_torso(
    name: str,
    arm_obj: bpy.types.Object,
    scene: bpy.types.Scene,
    scale_h: float,
    mat_top: bpy.types.Material,
    mat_bot: bpy.types.Material,
    skirt: bool = False,
    long_coat: bool = False,
    apron: bool = False,
    mat_acc: bpy.types.Material | None = None,
) -> bpy.types.Object:
    """
    Build a SINGLE continuous, seamlessly lofted Stylized Anime Torso/Outfit mesh skinned via
    real Blender Vertex Groups (`Hips`, `Spine`, `Chest`) + Armature Modifier — ZERO accordion seams or waist gaps!
    """
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    # Lofted rings: (z, rx, ry, mat_idx) from hem/hips up to shoulder-neck cleanly!
    if skirt:
        profile = [
            (0.48, 0.275, 0.230, 1),  # flared pleated skirt hem (generous clearance for walk/dance!)
            (0.58, 0.240, 0.205, 1),
            (0.68, 0.205, 0.175, 1),
            (0.76, 0.168, 0.145, 1),  # high waist seam
            (0.84, 0.158, 0.134, 0),  # cardigan lower hem
            (0.96, 0.166, 0.142, 0),
            (1.08, 0.182, 0.150, 0),  # chest fullness
            (1.17, 0.174, 0.140, 0),  # shoulder slope
            (1.22, 0.102, 0.096, 0),  # neckline
        ]
    elif long_coat:
        profile = [
            (0.45, 0.250, 0.200, 0),  # sleek long coat hem
            (0.58, 0.220, 0.178, 0),
            (0.72, 0.188, 0.152, 0),
            (0.84, 0.172, 0.142, 0),
            (0.98, 0.182, 0.148, 0),
            (1.10, 0.200, 0.158, 0),
            (1.18, 0.192, 0.146, 0),
            (1.23, 0.105, 0.098, 0),
        ]
    elif apron:
        profile = [
            (0.54, 0.215, 0.180, 2),  # crimson apron hem
            (0.66, 0.198, 0.166, 2),
            (0.78, 0.182, 0.155, 2),
            (0.92, 0.180, 0.152, 2),
            (1.05, 0.186, 0.152, 0),  # warm shirt upper
            (1.16, 0.184, 0.146, 0),
            (1.22, 0.104, 0.096, 0),
        ]
    else:
        # Hoodie / Dress Shirt + Trousers seamless blend (zero waist pinch!)
        profile = [
            (0.66, 0.168, 0.148, 1),  # hips / upper trousers
            (0.75, 0.175, 0.152, 1),
            (0.81, 0.182, 0.154, 0),  # hoodie/shirt hem overlapping cleanly
            (0.92, 0.174, 0.146, 0),
            (1.04, 0.186, 0.154, 0),
            (1.15, 0.188, 0.148, 0),  # shoulders
            (1.22, 0.102, 0.096, 0),  # neck opening
        ]

    segs = 28
    rings = []
    for z, rx, ry, _ in profile:
        row = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            row.append(bm.verts.new((rx * math.cos(a) * scale_h, ry * math.sin(a) * scale_h, z * scale_h)))
        rings.append(row)

    for r_idx in range(len(rings) - 1):
        m_idx = profile[r_idx][3]
        for i in range(segs):
            ni = (i + 1) % segs
            f = bm.faces.new((rings[r_idx][i], rings[r_idx][ni], rings[r_idx + 1][ni], rings[r_idx + 1][i]))
            f.smooth = True
            f.material_index = m_idx

    # Cap bottom & top cleanly
    f_bot = bm.faces.new(list(reversed(rings[0])))
    f_bot.material_index = profile[0][3]
    f_top = bm.faces.new(rings[-1])
    f_top.material_index = profile[-1][3]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat_top)
    obj.data.materials.append(mat_bot)
    if mat_acc is not None:
        obj.data.materials.append(mat_acc)
    _col(scene).objects.link(obj)
    obj.parent = arm_obj

    # Smooth Vertex Group weights across Hips -> Spine -> Chest (+ Thigh.L/R on lower skirt/coat hem so thighs NEVER poke through!)
    vg_hips = obj.vertex_groups.new(name="Hips")
    vg_spine = obj.vertex_groups.new(name="Spine")
    vg_chest = obj.vertex_groups.new(name="Chest")
    vg_tl = obj.vertex_groups.new(name="Thigh.L")
    vg_tr = obj.vertex_groups.new(name="Thigh.R")
    for v in mesh.vertices:
        zn = v.co.z / scale_h
        xn = v.co.x / scale_h
        if (skirt or long_coat) and zn < 0.72:
            # Blend lower skirt/coat hem with left/right thigh so cloth swings forward organically with stride!
            leg_w = max(0.0, min(0.78, (0.72 - zn) / 0.24))
            wh = 1.0 - leg_w
            if xn < -0.02:
                vg_tl.add([v.index], leg_w, "REPLACE")
            elif xn > 0.02:
                vg_tr.add([v.index], leg_w, "REPLACE")
            else:
                vg_tl.add([v.index], leg_w * 0.5, "REPLACE")
                vg_tr.add([v.index], leg_w * 0.5, "REPLACE")
            vg_hips.add([v.index], wh, "REPLACE")
            continue
        if zn <= 0.80:
            wh, ws, wc = 1.0, 0.0, 0.0
        elif zn <= 0.96:
            t = (zn - 0.80) / 0.16
            wh, ws, wc = 1.0 - t, t, 0.0
        elif zn <= 1.10:
            t = (zn - 0.96) / 0.14
            wh, ws, wc = 0.0, 1.0 - t, t
        else:
            wh, ws, wc = 0.0, 0.0, 1.0
        if wh > 0.001:
            vg_hips.add([v.index], wh, "REPLACE")
        if ws > 0.001:
            vg_spine.add([v.index], ws, "REPLACE")
        if wc > 0.001:
            vg_chest.add([v.index], wc, "REPLACE")

    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    return obj


def _make_sphere(
    name: str,
    radius: float,
    scale: tuple[float, float, float],
    mat: bpy.types.Material,
    loc: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0, 0, 0),
    segments: int = 28,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=max(14, segments // 2), radius=radius)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.scale = Vector(scale)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.data.materials.append(mat)
    return obj


def _make_torus(
    name: str,
    major_r: float,
    minor_r: float,
    mat: bpy.types.Material,
    loc: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0, 0, 0),
    scale: tuple[float, float, float] = (1, 1, 1),
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    # Procedural torus without relying on active object context
    n_maj, n_min = 28, 12
    ring = []
    for i in range(n_maj):
        a = 2 * math.pi * i / n_maj
        row = []
        for j in range(n_min):
            b = 2 * math.pi * j / n_min
            r = major_r + minor_r * math.cos(b)
            row.append(bm.verts.new((r * math.cos(a), r * math.sin(a), minor_r * math.sin(b))))
        ring.append(row)
    for i in range(n_maj):
        ni = (i + 1) % n_maj
        for j in range(n_min):
            nj = (j + 1) % n_min
            f = bm.faces.new((ring[i][j], ring[ni][j], ring[ni][nj], ring[i][nj]))
            f.smooth = True
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.scale = Vector(scale)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.data.materials.append(mat)
    return obj


def make_anime_face_material(face_file: str) -> bpy.types.Material:
    mat_name = f"AnimeFace_{face_file}"
    if mat_name in bpy.data.materials:
        return bpy.data.materials[mat_name]
    mat = bpy.data.materials.new(mat_name)
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_image(FACES_DIR / face_file, colorspace="sRGB")
    tex.extension = "CLIP"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 0.24
    return mat


def set_character_face(face_obj: bpy.types.Object, face_file: str) -> None:
    mat = make_anime_face_material(face_file)
    if face_obj.data.materials:
        face_obj.data.materials[0] = mat
    else:
        face_obj.data.materials.append(mat)


def _make_face_patch(
    name: str,
    rx: float,
    ry: float,
    rz: float,
    face_file: str,
    center: tuple[float, float, float],
    span_u_deg: float = 96.0,
    span_v_deg: float = 84.0,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    cols, rows = 10, 8
    su, sv = math.radians(span_u_deg), math.radians(span_v_deg)
    grid = []
    for r in range(rows + 1):
        v = r / rows
        phi = (v - 0.5) * sv
        row = []
        for c in range(cols + 1):
            u = c / cols
            th = (u - 0.5) * su
            x = rx * math.cos(phi) * math.sin(th)
            y = -ry * math.cos(phi) * math.cos(th)
            z = rz * math.sin(phi)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    uv_l = bm.loops.layers.uv.new("UVMap")
    for r in range(rows):
        for c in range(cols):
            f = bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
            f.smooth = True
            for lp, uv in zip(f.loops, ((c / cols, r / rows), ((c + 1) / cols, r / rows), ((c + 1) / cols, (r + 1) / rows), (c / cols, (r + 1) / rows))):
                lp[uv_l].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.data.materials.append(make_anime_face_material(face_file))
    obj.visible_shadow = False
    return obj


# ===========================================================================
# 1. STANDARDIZED 19-BONE HUMANOID ARMATURE (1:3.8 Stylized Anime/Chibi)
# ===========================================================================
CAST_PRESETS: dict[str, dict[str, Any]] = {
    "minh": {
        "display_name": "Leo (Protagonist Student)",
        "height_m": 1.64,
        "skin": (0.76, 0.59, 0.49),
        "hair": (0.11, 0.09, 0.16),
        "hair_style": "messy_boy",
        "top_color": (0.18, 0.58, 0.52),  # rich deep mint-teal varsity hoodie (AgX-safe!)
        "top_accent": (0.78, 0.78, 0.82),
        "bottom_color": (0.12, 0.15, 0.25),
        "shoe_color": (0.76, 0.76, 0.80),
        "sole_color": (0.78, 0.24, 0.26),
        "face": "minh_happy.png",
        "eye_palette": "teal",
        "glasses": "round_gold",
        "skirt": False,
        "long_coat": False,
        "tie": False,
        "apron": False,
        "backpack": True,
    },
    "linh": {
        "display_name": "Maya (Energetic Best Friend)",
        "height_m": 1.58,
        "skin": (0.78, 0.61, 0.51),
        "hair": (0.26, 0.13, 0.09),
        "hair_style": "bob_clip",
        "top_color": (0.78, 0.58, 0.16),  # rich golden-mustard cardigan (AgX-safe!)
        "top_accent": (0.80, 0.78, 0.74),
        "bottom_color": (0.12, 0.15, 0.28),
        "shoe_color": (0.24, 0.13, 0.10),
        "sole_color": (0.76, 0.74, 0.70),
        "face": "linh_cheerful.png",
        "eye_palette": "amber",
        "glasses": None,
        "skirt": True,
        "long_coat": False,
        "tie": False,
        "apron": False,
        "backpack": False,
    },
    "thay_hung": {
        "display_name": "Mr. Cole (Strict Dean)",
        "height_m": 1.74,
        "skin": (0.72, 0.54, 0.43),
        "hair": (0.22, 0.25, 0.32),
        "hair_style": "parted_neat",
        "top_color": (0.76, 0.76, 0.80),  # crisp dress shirt (AgX-safe!)
        "top_accent": (0.14, 0.17, 0.26),
        "bottom_color": (0.09, 0.11, 0.18),
        "shoe_color": (0.08, 0.07, 0.09),
        "sole_color": (0.05, 0.05, 0.07),
        "face": "hung_strict.png",
        "eye_palette": "steel",
        "glasses": "rect_dark",
        "skirt": False,
        "long_coat": False,
        "tie": True,
        "apron": False,
        "backpack": False,
    },
    "khai": {
        "display_name": "Marcus (Rival Senior)",
        "height_m": 1.72,
        "skin": (0.75, 0.60, 0.52),
        "hair": (0.07, 0.08, 0.13),
        "hair_style": "swept_cool",
        "top_color": (0.12, 0.13, 0.20),  # sleek deep obsidian-navy coat
        "top_accent": (0.24, 0.42, 0.78),
        "bottom_color": (0.08, 0.09, 0.13),
        "shoe_color": (0.09, 0.09, 0.13),
        "sole_color": (0.24, 0.42, 0.78),
        "face": "khai_deadpan.png",
        "eye_palette": "cobalt",
        "glasses": None,
        "skirt": False,
        "long_coat": True,
        "tie": False,
        "apron": False,
        "backpack": False,
    },
    "chu_nam": {
        "display_name": "Chef Sam (Canteen Kebab Vendor)",
        "height_m": 1.66,
        "skin": (0.64, 0.46, 0.34),
        "hair": (0.16, 0.12, 0.11),
        "hair_style": "vendor_cap",
        "top_color": (0.76, 0.66, 0.52),
        "top_accent": (0.64, 0.11, 0.13),  # rich crimson canteen apron
        "bottom_color": (0.15, 0.17, 0.21),
        "shoe_color": (0.15, 0.10, 0.08),
        "sole_color": (0.08, 0.06, 0.05),
        "face": "chu_nam_warm.png",
        "eye_palette": "warm_brown",
        "glasses": None,
        "skirt": False,
        "long_coat": False,
        "tie": False,
        "apron": True,
        "backpack": False,
    },
}

# English-first cast aliases (zero breaking changes for legacy preset keys!)
CAST_ALIASES = {
    "leo": "minh",
    "maya": "linh",
    "mr_cole": "thay_hung",
    "marcus": "khai",
    "chef_sam": "chu_nam",
}


def build_humanoid_cast(
    preset_key: str,
    name: str | None = None,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_z_deg: float = 0.0,
    scene: bpy.types.Scene | None = None,
    use_4layer_face: bool = True,
) -> dict[str, Any]:
    """
    Build a Stylized Anime/Chibi (1:3.8 proportion, 1.58–1.74m) character driven by a
    real 19-bone Mixamo-compatible Blender Armature + 4-Layer Facial Rig + LookTarget Gaze!
    """
    scene = scene or bpy.context.scene
    resolved_key = CAST_ALIASES.get(preset_key, preset_key)
    cfg = CAST_PRESETS[resolved_key]
    cname = name or preset_key
    s = cfg["height_m"] / 1.64  # uniform real-world height scaler around 1.64m baseline

    # 1. Create 19-Bone Armature in Edit Mode (rest heights scaled to 1:3.8 anime-chibi!)
    # Base 1.64m heights: Foot=0.0..0.09, Knee=0.41, Hip=0.76, Waist=0.95, Chest/Shoulder=1.18, Neck=1.24, Head=1.24..1.64 (0.40m head = 1:4.1!)
    arm_data = bpy.data.armatures.new(f"{cname}_ArmatureData")
    arm_obj = bpy.data.objects.new(f"{cname}_Rig", arm_data)
    _col(scene).objects.link(arm_obj)
    arm_obj.location = Vector(location)
    arm_obj.rotation_euler = (0.0, 0.0, math.radians(rotation_z_deg))

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def _add_bone(bname: str, head: tuple[float, float, float], tail: tuple[float, float, float], parent_name: str | None = None):
        b = eb.new(bname)
        b.head = Vector(head) * s
        b.tail = Vector(tail) * s
        if parent_name:
            b.parent = eb[parent_name]
        return b

    _add_bone("Root", (0, 0, 0.0), (0, -0.25, 0.0), None)
    _add_bone("Hips", (0, 0, 0.76), (0, 0, 0.92), "Root")
    _add_bone("Spine", (0, 0, 0.92), (0, 0, 1.07), "Hips")
    _add_bone("Chest", (0, 0, 1.07), (0, 0, 1.22), "Spine")
    _add_bone("Neck", (0, 0, 1.22), (0, 0, 1.28), "Chest")
    _add_bone("Head", (0, 0, 1.28), (0, 0, 1.64), "Neck")

    for side, sx in (("L", -1.0), ("R", 1.0)):
        _add_bone(f"Shoulder.{side}", (sx * 0.07, 0, 1.18), (sx * 0.19, 0, 1.18), "Chest")
        _add_bone(f"UpperArm.{side}", (sx * 0.19, 0, 1.18), (sx * 0.22, 0, 0.93), f"Shoulder.{side}")
        _add_bone(f"Forearm.{side}", (sx * 0.22, 0, 0.93), (sx * 0.23, -0.02, 0.69), f"UpperArm.{side}")
        _add_bone(f"Hand.{side}", (sx * 0.23, -0.02, 0.69), (sx * 0.23, -0.03, 0.59), f"Forearm.{side}")

        _add_bone(f"Thigh.{side}", (sx * 0.10, 0, 0.75), (sx * 0.10, 0, 0.42), "Hips")
        _add_bone(f"Shin.{side}", (sx * 0.10, 0, 0.42), (sx * 0.10, 0.01, 0.10), f"Thigh.{side}")
        _add_bone(f"Foot.{side}", (sx * 0.10, 0.01, 0.10), (sx * 0.10, -0.15, 0.04), f"Shin.{side}")

    bpy.ops.object.mode_set(mode="OBJECT")

    # Set XYZ Euler rotation mode on all pose bones for clean predictable F-Curves!
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"

    # 2. Create Rich Stylized Materials (matte Pixar-clay hair roughness=0.68, clean knit shading!)
    skin_m = make_stylized_material(f"{cname}_Skin", cfg["skin"], roughness=0.42, subsurface=0.24, coat=0.08)
    hair_m = make_stylized_material(f"{cname}_Hair", cfg["hair"], roughness=0.68, coat=0.06)
    top_m = make_stylized_material(f"{cname}_Top", cfg["top_color"], roughness=0.72, subsurface=0.06)
    acc_m = make_stylized_material(f"{cname}_Acc", cfg["top_accent"], roughness=0.58)
    bot_m = make_stylized_material(f"{cname}_Bottom", cfg["bottom_color"], roughness=0.65)
    shoe_m = make_stylized_material(f"{cname}_Shoe", cfg["shoe_color"], roughness=0.34, coat=0.25)
    sole_m = make_stylized_material(f"{cname}_Sole", cfg["sole_color"], roughness=0.42)

    def _put(obj: bpy.types.Object, bone_name: str) -> bpy.types.Object:
        # Scale mesh position/size by `s` so bone attachments align 1:1
        obj.location = obj.location * s
        obj.scale = obj.scale * s
        return _attach_to_bone(obj, arm_obj, bone_name, scene)

    # 3. Seamless Skinned Single-Piece Anime Torso/Outfit (ZERO waist gap, ZERO under-skirt blocks!)
    _make_skinned_torso(
        f"{cname}_TorsoSkinned",
        arm_obj,
        scene,
        scale_h=s,
        mat_top=top_m,
        mat_bot=bot_m,
        skirt=cfg["skirt"],
        long_coat=cfg["long_coat"],
        apron=cfg["apron"],
        mat_acc=acc_m if cfg["apron"] else None,
    )
    _put(_make_capsule(f"{cname}_NeckMesh", 0.056, 0.052, 0.12, skin_m, (0, 0, 1.24)), "Neck")

    if cfg["tie"]:
        tie_m = make_stylized_material(f"{cname}_Tie", (0.86, 0.14, 0.20), roughness=0.40, coat=0.12)
        _put(_make_capsule(f"{cname}_TieB", 0.028, 0.018, 0.26, tie_m, (0, -0.158, 1.07), (4, 0, 0)), "Chest")
    if cfg["backpack"]:
        pack_m = make_stylized_material(f"{cname}_Pack", (0.20, 0.26, 0.42), roughness=0.58)
        _put(_make_capsule(f"{cname}_Backpack", 0.14, 0.125, 0.30, pack_m, (0, 0.20, 1.03)), "Chest")

    # 4. Head (1:3.8 stylized anime-chibi ovoid + LOWERED enlarged anime face eliminating blank chin!)
    hx, hy, hz = 0.205, 0.195, 0.202
    hc = (0.0, 0.0, 1.440)
    _put(_make_sphere(f"{cname}_HeadMesh", 1.0, (hx, hy, hz), skin_m, hc, segments=36), "Head")
    _put(_make_sphere(f"{cname}_EarL", 0.036, (0.6, 0.8, 1.0), skin_m, (-0.202, 0.0, 1.42)), "Head")
    _put(_make_sphere(f"{cname}_EarR", 0.036, (0.6, 0.8, 1.0), skin_m, (0.202, 0.0, 1.42)), "Head")

    # Face patch shifted DOWN -2.5cm to 1.412m & widened to 104°×92° so eyes sit cleanly below bangs & chin is balanced!
    face_obj = _put(_make_face_patch(f"{cname}_Face", hx * 1.012, hy * 1.012, hz * 1.012, cfg["face"], (0.0, 0.0, 1.412), 104.0, 92.0), "Head")
    if use_4layer_face:
        from vf_pipeline.campus_studio.facial_rig import build_4layer_face_material

        mat_4l = build_4layer_face_material(f"{cname}_Face4L", cfg.get("eye_palette", "teal"), cfg["skin"])
        if face_obj.data.materials:
            face_obj.data.materials[0] = mat_4l
        else:
            face_obj.data.materials.append(mat_4l)

    # Sculpted Character-Specific Hairstyles
    hs = cfg["hair_style"]
    _put(_make_sphere(f"{cname}_HairCap", 0.214, (1.05, 1.04, 0.94), hair_m, (0.0, 0.024, 1.485), segments=30), "Head")
    if hs == "messy_boy":
        for i, (loc, scl, rot) in enumerate((
            ((-0.11, -0.15, 1.56), (0.085, 0.07, 0.065), (16, -24, 18)),
            ((-0.02, -0.17, 1.58), (0.095, 0.07, 0.065), (20, -8, 8)),
            ((0.08, -0.16, 1.57), (0.09, 0.07, 0.065), (18, 16, -12)),
            ((-0.18, 0.01, 1.45), (0.065, 0.11, 0.13), (0, 8, 6)),
            ((0.18, 0.01, 1.45), (0.065, 0.11, 0.13), (0, -8, -6)),
        )):
            _put(_make_sphere(f"{cname}_Tuft_{i}", 1.0, scl, hair_m, loc, rot, 18), "Head")
        _put(_make_capsule(f"{cname}_Ahoge", 0.016, 0.005, 0.10, hair_m, (0.01, -0.01, 1.71), (-16, 22, 0)), "Head")
    elif hs == "bob_clip":
        for i, (loc, scl, rot) in enumerate((
            ((-0.10, -0.15, 1.56), (0.09, 0.07, 0.065), (18, -22, 16)),
            ((0.02, -0.17, 1.57), (0.10, 0.07, 0.065), (20, 6, -4)),
            ((0.11, -0.15, 1.56), (0.085, 0.07, 0.065), (18, 22, -16)),
            ((-0.19, 0.02, 1.39), (0.085, 0.14, 0.19), (0, 10, 6)),
            ((0.19, 0.02, 1.39), (0.085, 0.14, 0.19), (0, -10, -6)),
        )):
            _put(_make_sphere(f"{cname}_Bob_{i}", 1.0, scl, hair_m, loc, rot, 18), "Head")
        clip_m = make_stylized_material(f"{cname}_Clip", (1.0, 0.36, 0.48), roughness=0.22, coat=0.7)
        _put(_make_capsule(f"{cname}_HairClip", 0.018, 0.018, 0.07, clip_m, (0.13, -0.17, 1.53), (0, 72, 22)), "Head")
    elif hs == "swept_cool":
        for i, (loc, scl, rot) in enumerate((
            ((-0.09, -0.16, 1.55), (0.11, 0.07, 0.085), (24, -26, 24)),
            ((0.06, -0.17, 1.56), (0.11, 0.07, 0.07), (22, 14, -14)),
            ((-0.18, 0.02, 1.43), (0.07, 0.12, 0.16), (0, 8, 6)),
            ((0.18, 0.02, 1.43), (0.07, 0.12, 0.16), (0, -8, -6)),
        )):
            _put(_make_sphere(f"{cname}_Sweep_{i}", 1.0, scl, hair_m, loc, rot, 18), "Head")
    elif hs == "vendor_cap":
        cap_m = make_stylized_material(f"{cname}_Cap", (0.78, 0.16, 0.18), roughness=0.45)
        _put(_make_sphere(f"{cname}_CapDome", 0.22, (1.04, 1.06, 0.65), cap_m, (0.0, 0.0, 1.56), segments=24), "Head")
        _put(_make_sphere(f"{cname}_CapBrim", 0.16, (1.15, 1.1, 0.16), cap_m, (0.0, -0.16, 1.55), (8, 0, 0), 20), "Head")
    else:  # parted_neat
        _put(_make_sphere(f"{cname}_NeatWave", 0.12, (1.4, 0.85, 0.55), hair_m, (0.04, -0.12, 1.61), (14, -10, 10), 20), "Head")

    # Glasses aligned cleanly on lowered anime eyes (+5mm forward so zero bang overlap!)
    if cfg["glasses"] == "round_gold":
        gm = make_stylized_material(f"{cname}_GoldG", (0.94, 0.74, 0.30), roughness=0.22, metallic=0.88)
        _put(_make_torus(f"{cname}_GL", 0.062, 0.008, gm, (-0.070, -0.206, 1.416), (90, 0, 10)), "Head")
        _put(_make_torus(f"{cname}_GR", 0.062, 0.008, gm, (0.070, -0.206, 1.416), (90, 0, -10)), "Head")
    elif cfg["glasses"] == "rect_dark":
        gm = make_stylized_material(f"{cname}_DarkG", (0.10, 0.10, 0.16), roughness=0.26, coat=0.4)
        _put(_make_torus(f"{cname}_GL", 0.058, 0.009, gm, (-0.070, -0.208, 1.404), (90, 0, 0), (1.18, 0.80, 1.0)), "Head")
        _put(_make_torus(f"{cname}_GR", 0.058, 0.009, gm, (0.070, -0.208, 1.404), (90, 0, 0), (1.18, 0.80, 1.0)), "Head")

    # 5. Thickened Cohesive Stylized Limbs (zero floating ankles, soft plush mitten hands!)
    for side, sx in (("L", -1.0), ("R", 1.0)):
        _put(_make_sphere(f"{cname}_ShldBall_{side}", 0.072, (1, 1, 1), top_m, (sx * 0.185, 0.0, 1.155), segments=18), f"UpperArm.{side}")
        _put(_make_capsule(f"{cname}_UArm_{side}", 0.060, 0.068, 0.27, top_m, (sx * 0.205, 0.0, 1.045), (0, sx * -5, 0)), f"UpperArm.{side}")
        _put(_make_sphere(f"{cname}_Elbow_{side}", 0.056, (1, 1, 1), top_m, (sx * 0.22, 0.0, 0.93), segments=16), f"Forearm.{side}")
        _put(_make_capsule(f"{cname}_FArm_{side}", 0.052, 0.058, 0.25, top_m, (sx * 0.225, -0.01, 0.81)), f"Forearm.{side}")
        _put(_make_sphere(f"{cname}_HandM_{side}", 0.058, (0.95, 0.85, 1.15), skin_m, (sx * 0.23, -0.025, 0.65), segments=18), f"Hand.{side}")

        leg_mat = skin_m if cfg["skirt"] else bot_m
        _put(_make_capsule(f"{cname}_ThighM_{side}", 0.072, 0.084, 0.36, bot_m if not cfg["skirt"] else leg_mat, (sx * 0.10, 0.0, 0.585)), f"Thigh.{side}")
        _put(_make_sphere(f"{cname}_Knee_{side}", 0.066, (1, 1, 1), leg_mat, (sx * 0.10, 0.0, 0.42), segments=16), f"Shin.{side}")
        # Lengthened shin extending down to Z=0.07 cleanly inside shoe cuff (zero ankle gap!)
        _put(_make_capsule(f"{cname}_ShinM_{side}", 0.058, 0.068, 0.36, leg_mat, (sx * 0.10, 0.004, 0.245)), f"Shin.{side}")
        _put(_make_sphere(f"{cname}_ShoeM_{side}", 0.076, (0.98, 1.62, 0.86), shoe_m, (sx * 0.10, -0.045, 0.064), segments=20), f"Foot.{side}")
        _put(_make_sphere(f"{cname}_SoleM_{side}", 0.078, (1.0, 1.66, 0.30), sole_m, (sx * 0.10, -0.045, 0.022), segments=18), f"Foot.{side}")

    # Dedicated LookTarget empty for natural Neck + Head + Eye Gaze tracking!
    look_empty = bpy.data.objects.new(f"{cname}_LookTarget", None)
    look_empty.empty_display_size = 0.12
    look_empty.location = Vector(location) + Vector((0.0, -2.0, 1.42 * s))
    _col(scene).objects.link(look_empty)

    return {
        "rig": arm_obj,
        "face": face_obj,
        "look_target": look_empty,
        "preset": resolved_key,
        "eye_palette": cfg.get("eye_palette", "teal"),
        "height_m": cfg["height_m"],
        "head_z_offset": 1.42 * s,
        "use_4layer_face": use_4layer_face,
    }


def aim_character_gaze(
    char: dict[str, Any],
    target_xyz: tuple[float, float, float],
    *,
    head_weight: float = 0.85,
    max_yaw_deg: float = 52.0,
    max_pitch_deg: float = 26.0,
    eye_lead: float = 1.0,
) -> tuple[float, float]:
    """
    Naturally turn character's Neck (35%) + Head (65%) toward a 3D world `target_xyz`
    (with anatomical rotation limits) AND compute residual `(look_x, look_y)` for 4-layer eye pupil darting!
    Characters actually look at whoever they are talking to — NEVER awkwardly staring at camera!
    """
    rig = char["rig"]
    if char.get("look_target") is not None:
        char["look_target"].location = Vector(target_xyz)

    head_world = rig.location + Vector((0.0, 0.0, float(char.get("head_z_offset", 1.42))))
    delta = Vector(target_xyz) - head_world
    horiz = math.hypot(delta.x, delta.y)
    if horiz < 1e-4:
        return (0.0, 0.0)

    # World yaw of target vs character root facing (-Y at rz=0 -> front is (sin(rz), -cos(rz)))
    target_yaw = math.degrees(math.atan2(delta.x, -delta.y))
    body_yaw = math.degrees(rig.rotation_euler.z)
    rel_yaw = (target_yaw - body_yaw + 180.0) % 360.0 - 180.0
    rel_pitch = math.degrees(math.atan2(delta.z, horiz))  # +up, -down

    # Clamp head/neck turn to natural anatomy & apply head_weight (<1.0 gives cool side-eye glance!)
    head_yaw = max(-max_yaw_deg, min(max_yaw_deg, rel_yaw * head_weight))
    head_pitch = max(-max_pitch_deg, min(max_pitch_deg, rel_pitch * head_weight))

    pb = rig.pose.bones
    # Vertical bones (+Z): local X = +X (right-hand rule: +rx pitches -Y face DOWN, -rx pitches UP!), local Y = +Z (yaw)
    if "Neck" in pb:
        pb["Neck"].rotation_euler = (
            math.radians(-head_pitch * 0.35),
            math.radians(head_yaw * 0.35),
            0.0,
        )
    if "Head" in pb:
        pb["Head"].rotation_euler = (
            math.radians(-head_pitch * 0.65),
            math.radians(head_yaw * 0.65),
            0.0,
        )

    # Residual angle drives eye-pupil darting (`look_x` in [-1..+1], `look_y` in [-1..+1])!
    rem_yaw = rel_yaw - head_yaw
    rem_pitch = rel_pitch - head_pitch
    look_x = max(-1.0, min(1.0, (rem_yaw / 28.0) * eye_lead))
    look_y = max(-1.0, min(1.0, (rem_pitch / 22.0) * eye_lead))
    return (look_x, look_y)


# ===========================================================================
# 2. BÉ MƯỚP — CANTEEN C ORANGE TABBY CAMPUS CAT (13-Bone Articulated Rig!)
# ===========================================================================
def build_campus_cat(
    name: str = "BeMuop",
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_z_deg: float = 0.0,
    scene: bpy.types.Scene | None = None,
) -> dict[str, Any]:
    """Adorable stylized orange-tabby Canteen C Campus Cat with 13-bone articulated rig (walks, hops, wags tail, dances!)."""
    scene = scene or bpy.context.scene
    arm_data = bpy.data.armatures.new(f"{name}_CatArmData")
    arm_obj = bpy.data.objects.new(f"{name}_Rig", arm_data)
    _col(scene).objects.link(arm_obj)
    arm_obj.location = Vector(location)
    arm_obj.rotation_euler = (0.0, 0.0, math.radians(rotation_z_deg))

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def _b(bn: str, h: tuple[float, float, float], t: tuple[float, float, float], p: str | None = None):
        b = eb.new(bn)
        b.head = Vector(h)
        b.tail = Vector(t)
        if p:
            b.parent = eb[p]
        return b

    # Cat faces -Y; feet rest at Z=0.0, body center at Z=0.22, head center at Z=0.35
    _b("Root", (0, 0, 0.0), (0, -0.2, 0.0), None)
    _b("Pelvis", (0, 0.16, 0.22), (0, 0.02, 0.22), "Root")
    _b("Chest", (0, 0.02, 0.22), (0, -0.16, 0.25), "Pelvis")
    _b("Head", (0, -0.16, 0.25), (0, -0.26, 0.42), "Chest")
    # 3-segment gently sweeping S-curve cat tail angled backward & slightly right (zero unicorn horn silhouette!)
    _b("Tail1", (0, 0.22, 0.23), (0.04, 0.35, 0.28), "Pelvis")
    _b("Tail2", (0.04, 0.35, 0.28), (0.10, 0.45, 0.34), "Tail1")
    _b("Tail3", (0.10, 0.45, 0.34), (0.14, 0.52, 0.41), "Tail2")
    # 4 legs
    _b("LegFL", (-0.08, -0.12, 0.18), (-0.08, -0.12, 0.0), "Chest")
    _b("LegFR", (0.08, -0.12, 0.18), (0.08, -0.12, 0.0), "Chest")
    _b("LegBL", (-0.08, 0.14, 0.18), (-0.08, 0.14, 0.0), "Pelvis")
    _b("LegBR", (0.08, 0.14, 0.18), (0.08, 0.14, 0.0), "Pelvis")

    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"

    orange = make_stylized_material(f"{name}_Orange", (0.96, 0.60, 0.24), roughness=0.52, subsurface=0.15)
    stripe = make_stylized_material(f"{name}_Stripe", (0.76, 0.36, 0.10), roughness=0.58)
    cream = make_stylized_material(f"{name}_Cream", (0.99, 0.94, 0.86), roughness=0.50)
    collar_r = make_stylized_material(f"{name}_Collar", (0.92, 0.18, 0.22), roughness=0.35)
    bell_g = make_stylized_material(f"{name}_Bell", (0.98, 0.80, 0.22), roughness=0.18, metallic=0.92)

    def _p(obj: bpy.types.Object, bn: str) -> bpy.types.Object:
        return _attach_to_bone(obj, arm_obj, bn, scene)

    # Plump stylized body + belly + tabby back stripes
    _p(_make_sphere(f"{name}_BodyBack", 0.135, (0.95, 1.35, 0.92), orange, (0, 0.10, 0.22)), "Pelvis")
    _p(_make_sphere(f"{name}_BodyFront", 0.132, (0.96, 1.25, 0.95), orange, (0, -0.07, 0.23)), "Chest")
    _p(_make_sphere(f"{name}_Belly", 0.105, (0.90, 1.35, 0.72), cream, (0, -0.04, 0.17)), "Chest")
    _p(_make_torus(f"{name}_RedCollar", 0.105, 0.018, collar_r, (0, -0.16, 0.27), (52, 0, 0)), "Chest")
    _p(_make_sphere(f"{name}_GoldBell", 0.028, (1, 1, 1), bell_g, (0, -0.24, 0.22)), "Chest")

    # Big cute anime cat head + pointed ears + curved face decal!
    hx, hy, hz = 0.155, 0.145, 0.138
    _p(_make_sphere(f"{name}_HeadM", 1.0, (hx, hy, hz), orange, (0, -0.22, 0.35), segments=30), "Head")
    _p(_make_sphere(f"{name}_CheekCream", 0.125, (1.02, 0.72, 0.52), cream, (0, -0.27, 0.30)), "Head")
    for sx in (-1, 1):
        _p(_make_capsule(f"{name}_Ear_{sx}", 0.052, 0.008, 0.11, orange, (sx * 0.105, -0.21, 0.48), (0, sx * -18, 0)), "Head")
        _p(_make_capsule(f"{name}_EarIn_{sx}", 0.032, 0.005, 0.07, cream, (sx * 0.102, -0.23, 0.475), (0, sx * -18, 0)), "Head")
    face_obj = _p(_make_face_patch(f"{name}_Face", hx * 1.015, hy * 1.015, hz * 1.015, "cat_curious.png", (0, -0.22, 0.345), 104, 88), "Head")

    # 3-segment gently sweeping tabby tail
    _p(_make_capsule(f"{name}_T1", 0.036, 0.032, 0.16, orange, (0.02, 0.285, 0.255), (-65, 0, -18)), "Tail1")
    _p(_make_capsule(f"{name}_T2", 0.032, 0.028, 0.15, stripe, (0.07, 0.40, 0.31), (-56, 0, -28)), "Tail2")
    _p(_make_capsule(f"{name}_T3", 0.028, 0.022, 0.12, cream, (0.12, 0.485, 0.375), (-45, 0, -24)), "Tail3")

    # 4 plump paws with white socks!
    for bn, lx, ly in (("LegFL", -0.08, -0.12), ("LegFR", 0.08, -0.12), ("LegBL", -0.08, 0.14), ("LegBR", 0.08, 0.14)):
        _p(_make_capsule(f"{name}_{bn}", 0.036, 0.044, 0.16, orange, (lx, ly, 0.10)), bn)
        _p(_make_sphere(f"{name}_{bn}_Paw", 0.042, (1.0, 1.25, 0.72), cream, (lx, ly - 0.015, 0.032)), bn)

    return {"rig": arm_obj, "face": face_obj, "preset": "be_muop", "height_m": 0.42}
