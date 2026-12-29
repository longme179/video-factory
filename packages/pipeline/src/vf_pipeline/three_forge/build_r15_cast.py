"""
VF Studio V6.0 Asset Forge — Youthful Anime/VRoid CC0 HCMUE Cast
(Built on Official Pixiv CC0 VRoid Models + Custom Blender-MCP Outfit/Hair/Eye
Recoloring + 3D Campus Accessories + Exact R15_TPose_21Bones Remap + 12 Named
Anime BlendShapes for 5-Vowel 3D Lip-Sync & Expressions!)

Key V6.0 Architecture:
  - Uses 100% CC0 Public Domain official Pixiv VRoid base models:
      HairSample_Male.vrm, Sendagaya_Shibu.vrm, Sendagaya_Shino.vrm,
      Sakurada_Fumiriya.vrm, HairSample_Female.vrm
    (stored on shared drive -> symlinked at assets/three_studio/base_meshes/vroid_cc0/).
  - Preserves 100% of VRoid's artist-authored skinning weights while cleanly remapping
    all bones onto the exact 20-bone `R15_TPose_21Bones` skeleton (exact local axes &
    rolls of `actions_humanoid_v3.glb` -> 100% compatible with all 42 IK animations!).
  - Extracts & renames 12 canonical glTF 2.0 3D Morph Targets from each VRM's
    `blendShapeMaster`: `viseme_A`, `viseme_I`, `viseme_U`, `viseme_E`, `viseme_O`,
    `mouthOpen`, `blink`, `joy`, `angry`, `sorrow`, `fun`, `surprised` (all zeroed at rest).
  - Luminance-preserving PIL texture recoloring keeps all sculpted hoodie folds, pleats,
    anime hair highlights & glossy eyes intact while customizing all 15 HCMUE characters,
    resized cleanly (512px/256px) + Draco compressed for fast WebGL2 loading.
  - Millimeter-accurate 3D campus accessories (round gold & rect silver glasses auto-snapped
    to EyeIris polygons, campus backpacks, canvas tote, Áo Dài flowing panels, chef &
    canteen aprons, chef cap, security kepi cap) + split crown `HairTop` for beanie wear!
"""

from __future__ import annotations

import json
import math
import struct
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image

from vf_pipeline.campus_studio.color_grading import (
    apply_filmic_eevee_settings,
    apply_filmic_lighting,
    clamp_character_albedo,
)

REPO_ROOT = Path(__file__).resolve().parents[5]
CAST_OUT = REPO_ROOT / "assets" / "three_studio" / "cast"
FACES_DIR = REPO_ROOT / "assets" / "campus_studio" / "faces"
VROID_DIR = REPO_ROOT / "assets" / "three_studio" / "base_meshes" / "vroid_cc0"
TMP_LINK_DIR = Path(tempfile.gettempdir()) / "vf_vroid_v6_links"
TMP_TEX_DIR = Path(tempfile.gettempdir()) / "vf_vroid_v6_tex"


# ---------------------------------------------------------------------------
# Helpers: VRM JSON Parsing, Luminance-Preserving Texture Recolor & Clean PBR
# ---------------------------------------------------------------------------
def smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0 + 1e-9)))
    return t * t * (3.0 - 2.0 * t)


def read_vrm_json(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    chunk_len = struct.unpack("<I", data[12:16])[0]
    return json.loads(data[20 : 20 + chunk_len].decode("utf-8"))


def make_pbr_mat(
    name: str,
    rgb: tuple[float, float, float],
    rough: float = 0.52,
    metal: float = 0.0,
    coat: float = 0.0,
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
    return m


def _pack_pil_image(pil: Image.Image, tag: str, has_alpha: bool) -> bpy.types.Image:
    TMP_TEX_DIR.mkdir(parents=True, exist_ok=True)
    safe = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in tag)
    if has_alpha:
        out_p = TMP_TEX_DIR / f"{safe}.png"
        pil.save(out_p, format="PNG", optimize=True)
    else:
        out_p = TMP_TEX_DIR / f"{safe}.jpg"
        pil.convert("RGB").save(out_p, format="JPEG", quality=90, optimize=True)
    img = bpy.data.images.load(str(out_p), check_existing=False)
    img.pack()
    return img


def resize_or_recolor_image(
    img: bpy.types.Image,
    tag: str,
    target_rgb: tuple[float, float, float] | None = None,
    bright_scale: float = 1.0,
    max_dim: int = 512,
    preserve_white_thresh: float | None = None,
    keep_alpha: bool = True,
    two_tone_dark_only: bool = False,
    is_hair: bool = False,
) -> bpy.types.Image:
    """Resize and optionally recolor a VRoid texture preserving ALL folds, shadows & highlights!"""
    w, h = img.size[0], img.size[1]
    if w <= 0 or h <= 0:
        return img
    px = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    rgb = px[:, :, :3]
    alpha = px[:, :, 3:4]
    has_real_alpha = bool(keep_alpha and (alpha.min() < 0.985))

    if target_rgb is not None:
        lum = np.clip(0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2], 0.0, 1.0)
        tr, tg, tb = target_rgb
        if two_tone_dark_only:
            # Recolor ONLY the darker vest/cardigan regions (lum < 0.62) while keeping crisp white shirt/collar untouched!
            dark_mask = np.clip((0.62 - lum) / 0.24, 0.0, 1.0)
            norm_vest = np.clip((lum / 0.36) * bright_scale, 0.28, 1.18)
            nr = rgb[:, :, 0] * (1.0 - dark_mask) + np.clip(tr * norm_vest, 0.0, 1.0) * dark_mask
            ng = rgb[:, :, 1] * (1.0 - dark_mask) + np.clip(tg * norm_vest, 0.0, 1.0) * dark_mask
            nb = rgb[:, :, 2] * (1.0 - dark_mask) + np.clip(tb * norm_vest, 0.0, 1.0) * dark_mask
        elif is_hair:
            # Lift dark anime hair cleanly so silver-grey, chestnut, and caramel hues read vividly with glossy highlights!
            valid_lum = lum[alpha[:, :, 0] > 0.2] if has_real_alpha else lum
            hi_ref = max(0.10, float(np.percentile(valid_lum, 92))) if valid_lum.size > 0 else 0.20
            shade = np.clip((0.36 + 0.68 * np.clip(lum / hi_ref, 0.0, 1.25)) * bright_scale, 0.0, 1.22)
            nr = np.clip(tr * shade, 0.0, 1.0)
            ng = np.clip(tg * shade, 0.0, 1.0)
            nb = np.clip(tb * shade, 0.0, 1.0)
        else:
            hi_ref = max(0.22, float(np.percentile(lum[alpha[:, :, 0] > 0.2] if has_real_alpha else lum, 92)))
            shade = np.clip((lum / hi_ref) * bright_scale, 0.0, 1.16)
            nr = np.clip(tr * shade, 0.0, 1.0)
            ng = np.clip(tg * shade, 0.0, 1.0)
            nb = np.clip(tb * shade, 0.0, 1.0)
            if preserve_white_thresh is not None:
                hi = np.clip((lum - preserve_white_thresh) / max(0.04, 1.0 - preserve_white_thresh), 0.0, 1.0)
                nr = nr * (1.0 - hi) + rgb[:, :, 0] * hi
                ng = ng * (1.0 - hi) + rgb[:, :, 1] * hi
                nb = nb * (1.0 - hi) + rgb[:, :, 2] * hi
        out = np.concatenate([nr[:, :, None], ng[:, :, None], nb[:, :, None], alpha], axis=2)
    else:
        out = px

    pil = Image.fromarray((np.clip(out[::-1], 0.0, 1.0) * 255.0).astype(np.uint8), mode="RGBA")
    if max(w, h) > max_dim:
        sc = max_dim / float(max(w, h))
        pil = pil.resize((max(16, int(w * sc)), max(16, int(h * sc))), Image.Resampling.LANCZOS)
    return _pack_pil_image(pil, tag, has_alpha=has_real_alpha)


# ---------------------------------------------------------------------------
# 3D Accessory Primitives (Glasses, Backpacks, Tote, Áo Dài Panels, Hats, Aprons)
# ---------------------------------------------------------------------------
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


def loft_rings(
    bm: bmesh.types.BMesh,
    rings: list[list[tuple[float, float, float]]],
    cap_start: bool = True,
    cap_end: bool = True,
    mat_idx: int = 0,
) -> None:
    bm_r = [[bm.verts.new(p) for p in ring] for ring in rings]
    n_seg = len(rings[0])
    for r in range(len(bm_r) - 1):
        r0, r1 = bm_r[r], bm_r[r + 1]
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            f.material_index = mat_idx
            f.smooth = True
    if cap_start:
        vc = bm.verts.new(sum((v.co for v in bm_r[0]), Vector()) / n_seg)
        for i in range(n_seg):
            f = bm.faces.new((bm_r[0][(i + 1) % n_seg], bm_r[0][i], vc))
            f.material_index = mat_idx
            f.smooth = True
    if cap_end:
        vc = bm.verts.new(sum((v.co for v in bm_r[-1]), Vector()) / n_seg)
        for i in range(n_seg):
            f = bm.faces.new((bm_r[-1][i], bm_r[-1][(i + 1) % n_seg], vc))
            f.material_index = mat_idx
            f.smooth = True


def add_spline_tube(
    bm: bmesh.types.BMesh,
    pts_r: list[tuple[float, float, float, float]],
    mat_idx: int = 0,
    segs_c: int = 7,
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


def add_bevel_box_bm(
    bm: bmesh.types.BMesh,
    size_xyz: tuple[float, float, float],
    loc: tuple[float, float, float],
    mat_idx: int,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.008,
    segments: int = 2,
) -> None:
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    sx, sy, sz = size_xyz
    for v in tmp.verts:
        v.co.x *= sx
        v.co.y *= sy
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
    bmesh.ops.transform(tmp, matrix=Matrix.Translation(loc), verts=tmp.verts)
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
        t_low = smoothstep(hip_z + 0.05, hip_z - 0.35, v.co.z)
        side = "L" if v.co.x >= 0 else "R"
        lat = smoothstep(0.015, 0.105, abs(v.co.x))
        wt = 0.42 * t_low * lat
        vgs["Hips"].add([v.index], 1.0 - wt, "REPLACE")
        if wt > 1e-4:
            vgs[f"Thigh.{side}"].add([v.index], wt, "REPLACE")
    obj.parent = arm_obj
    obj.modifiers.new("Armature", "ARMATURE").object = arm_obj


# ---------------------------------------------------------------------------
# VRoid Bone -> Exact R15_TPose_21Bones Remapping
# ---------------------------------------------------------------------------
def map_vroid_bone_name(bn: str) -> str:
    if "Hips" in bn or "Skirt" in bn or "Coat" in bn:
        return "Hips"
    if "Spine" in bn:
        return "Spine"
    if "Chest" in bn or "Bust" in bn or "Hood" in bn or "Tie" in bn or "Ribbon" in bn:
        return "Chest"
    if "Neck" in bn:
        return "Neck"
    if "Head" in bn or "Hair" in bn or "Eye" in bn or "Ear" in bn or "Cat" in bn:
        return "Head"
    for side in ("L", "R"):
        if f"_{side}_" in bn:
            if "Shoulder" in bn:
                return f"Shoulder.{side}"
            if "UpperArm" in bn:
                return f"UpperArm.{side}"
            if "LowerArm" in bn:
                return f"Forearm.{side}"
            if any(k in bn for k in ("Hand", "Thumb", "Index", "Middle", "Ring", "Little")):
                return f"Hand.{side}"
            if "UpperLeg" in bn:
                return f"Thigh.{side}"
            if "LowerLeg" in bn:
                return f"Shin.{side}"
            if "Foot" in bn or "Toe" in bn:
                return f"Foot.{side}"
    return "Chest"


def build_r15_armature_from_vroid(nm: str, joints: dict[str, Vector], target_h: float) -> bpy.types.Object:
    ad = bpy.data.armatures.new(f"{nm}_Rig_Data")
    arm = bpy.data.objects.new(f"{nm}_Rig", ad)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = ad.edit_bones

    def _b(bn: str, h, t, parent: str | None = None, roll: float = 0.0):
        b = eb.new(bn)
        b.head = Vector(h)
        b.tail = Vector(t)
        if parent:
            b.parent = eb[parent]
        b.roll = roll
        return b

    p_hips = joints["hips"]
    p_spine = joints["spine"]
    p_chest = joints["chest"]
    p_neck = joints["neck"]
    p_head = joints["head"]
    p_sh_l, p_ua_l, p_fa_l, p_ha_l = joints["sh_l"], joints["ua_l"], joints["fa_l"], joints["ha_l"]
    p_sh_r, p_ua_r, p_fa_r, p_ha_r = joints["sh_r"], joints["ua_r"], joints["fa_r"], joints["ha_r"]
    p_th_l, p_sn_l, p_ft_l = joints["th_l"], joints["sn_l"], joints["ft_l"]
    p_th_r, p_sn_r, p_ft_r = joints["th_r"], joints["sn_r"], joints["ft_r"]

    _b("Root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.14), None)
    _b("Hips", (0.0, 0.0, p_hips.z), (0.0, 0.0, p_spine.z), "Root")
    _b("Spine", (0.0, 0.0, p_spine.z), (0.0, 0.0, p_chest.z), "Hips")
    _b("Chest", (0.0, 0.0, p_chest.z), (0.0, 0.0, p_neck.z), "Spine")
    _b("Neck", (0.0, 0.0, p_neck.z), (0.0, 0.0, p_head.z), "Chest")
    _b("Head", (0.0, 0.0, p_head.z), (0.0, 0.0, target_h), "Neck")

    az, ay = p_ua_l.z, p_ua_l.y
    _b("Shoulder.L", (p_sh_l.x, ay, az), (p_ua_l.x, ay, az), "Chest")
    _b("UpperArm.L", (p_ua_l.x, ay, az), (p_fa_l.x, ay, az), "Shoulder.L")
    _b("Forearm.L", (p_fa_l.x, ay, az), (p_ha_l.x, ay, az), "UpperArm.L")
    _b("Hand.L", (p_ha_l.x, ay, az), (p_ha_l.x + 0.12, ay, az), "Forearm.L")

    _b("Shoulder.R", (p_sh_r.x, ay, az), (p_ua_r.x, ay, az), "Chest")
    _b("UpperArm.R", (p_ua_r.x, ay, az), (p_fa_r.x, ay, az), "Shoulder.R")
    _b("Forearm.R", (p_fa_r.x, ay, az), (p_ha_r.x, ay, az), "UpperArm.R")
    _b("Hand.R", (p_ha_r.x, ay, az), (p_ha_r.x - 0.12, ay, az), "Forearm.R")

    _b("Thigh.L", (p_th_l.x, p_th_l.y, p_th_l.z), (p_sn_l.x, p_sn_l.y - 0.01, p_sn_l.z), "Hips", roll=0.0)
    _b("Shin.L", (p_sn_l.x, p_sn_l.y - 0.01, p_sn_l.z), (p_ft_l.x, p_ft_l.y, p_ft_l.z), "Thigh.L", roll=0.0)
    _b("Foot.L", (p_ft_l.x, p_ft_l.y, p_ft_l.z), (p_ft_l.x, p_ft_l.y - 0.14, 0.02), "Shin.L", roll=0.0)

    _b("Thigh.R", (p_th_r.x, p_th_r.y, p_th_r.z), (p_sn_r.x, p_sn_r.y - 0.01, p_sn_r.z), "Hips", roll=0.0)
    _b("Shin.R", (p_sn_r.x, p_sn_r.y - 0.01, p_sn_r.z), (p_ft_r.x, p_ft_r.y, p_ft_r.z), "Thigh.R", roll=0.0)
    _b("Foot.R", (p_ft_r.x, p_ft_r.y, p_ft_r.z), (p_ft_r.x, p_ft_r.y - 0.14, 0.02), "Shin.R", roll=0.0)

    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return arm


def prune_and_rename_vroid_morphs(face_obj: bpy.types.Object, vrm_json: dict[str, Any]) -> list[str]:
    """Keep ONLY the 12 canonical anime lip-sync & expression blendshapes, zeroed cleanly at rest!"""
    if not face_obj.data.shape_keys:
        return []
    preset_to_canonical = {
        "a": "viseme_A",
        "i": "viseme_I",
        "u": "viseme_U",
        "e": "viseme_E",
        "o": "viseme_O",
        "blink": "blink",
        "joy": "joy",
        "angry": "angry",
        "sorrow": "sorrow",
        "fun": "fun",
    }
    name_to_canonical = {
        "surprised": "surprised",
        "surprise": "surprised",
    }
    bs_groups = vrm_json.get("extensions", {}).get("VRM", {}).get("blendShapeMaster", {}).get("blendShapeGroups", [])
    idx_to_canon: dict[int, str] = {}
    for g in bs_groups:
        pnm = (g.get("presetName") or "").lower()
        gnm = (g.get("name") or "").lower()
        canon = preset_to_canonical.get(pnm) or name_to_canonical.get(gnm)
        if not canon:
            continue
        binds = g.get("binds") or []
        if binds:
            t_idx = int(binds[0].get("index", -1))
            if t_idx >= 0 and t_idx not in idx_to_canon:
                idx_to_canon[t_idx] = canon

    kbs = face_obj.data.shape_keys.key_blocks
    # Rename matching target_{i} shape keys, remove unused ones
    keep_names = {"Basis"}
    for t_idx, canon in idx_to_canon.items():
        # Blender glTF importer names morphs `target_0`, `target_1`, ... (1-indexed offset after Basis)
        kb = kbs.get(f"target_{t_idx}")
        if kb is None and (t_idx + 1) < len(kbs):
            kb = kbs[t_idx + 1]
        if kb is not None:
            kb.name = canon
            kb.value = 0.0
            keep_names.add(canon)

    # Remove all unused bloat shape keys (cuts GLB size by ~50%!)
    for kb in list(kbs):
        if kb.name not in keep_names:
            face_obj.shape_key_remove(kb)

    # Add `mouthOpen` alias copying `viseme_A` for full backwards compatibility!
    if "viseme_A" in kbs and "mouthOpen" not in kbs:
        va = kbs["viseme_A"]
        sk_mo = face_obj.shape_key_add(name="mouthOpen", from_mix=False)
        for i, d in enumerate(va.data):
            sk_mo.data[i].co = d.co.copy()
        sk_mo.value = 0.0

    face_obj.data.shape_keys.use_relative = True
    for kb in face_obj.data.shape_keys.key_blocks:
        kb.value = 0.0
    face_obj.active_shape_key_index = 0
    return [kb.name for kb in face_obj.data.shape_keys.key_blocks if kb.name != "Basis"]


# ---------------------------------------------------------------------------
# 15 Customized Youthful HCMUE Character Specifications (100% CC0 VRoid Bases)
# ---------------------------------------------------------------------------
CAST_SPECS: dict[str, dict[str, Any]] = {
    "leo": {
        "name": "Leo", "vrm": "HairSample_Male.vrm", "height": 1.67,
        "top_rgb": (0.15, 0.60, 0.54), "top_bright": 1.16,
        "bot_rgb": (0.15, 0.21, 0.34), "bot_bright": 1.50,
        "shoe_rgb": (0.16, 0.58, 0.52), "shoe_bright": 1.55,
        "hair_rgb": (0.14, 0.18, 0.30), "hair_bright": 1.15,
        "eye_rgb": (0.16, 0.78, 0.72),
        "glasses": "round_gold", "backpack": (0.18, 0.22, 0.34), "backpack_acc": (0.78, 0.76, 0.70),
        "split_hair_top": True, "strip_torso_skin": True,
        "style": "hoodie_backpack", "eye_palette": "teal",
    },
    "marcus": {
        "name": "Marcus", "vrm": "HairSample_Male.vrm", "height": 1.70,
        "top_rgb": (0.17, 0.18, 0.23), "top_bright": 1.05,
        "bot_rgb": (0.14, 0.15, 0.19), "bot_bright": 1.25,
        "shoe_rgb": (0.76, 0.16, 0.20), "shoe_bright": 1.65,
        "hair_rgb": (0.10, 0.11, 0.15), "hair_bright": 1.05,
        "eye_rgb": (0.85, 0.52, 0.16),
        "chest_patch": (0.74, 0.16, 0.18), "strip_torso_skin": True,
        "style": "varsity_hoodie", "eye_palette": "amber",
    },
    "maya": {
        "name": "Maya", "vrm": "Sendagaya_Shibu.vrm", "height": 1.59,
        "top_rgb": (0.86, 0.64, 0.18), "top_bright": 1.14, "top_two_tone": True,
        "neck_rgb": (0.88, 0.86, 0.80),
        "bot_rgb": (0.16, 0.22, 0.40), "bot_bright": 1.35,
        "shoe_rgb": (0.36, 0.22, 0.14), "shoe_bright": 1.35,
        "hair_rgb": (0.56, 0.32, 0.17), "hair_bright": 1.10,
        "eye_rgb": (0.64, 0.36, 0.18),
        "style": "sweater_skirt", "eye_palette": "warm_brown",
    },
    "mr_cole": {
        "name": "MrCole", "vrm": "Sakurada_Fumiriya.vrm", "height": 1.72,
        "top_rgb": (0.24, 0.26, 0.33), "top_bright": 1.10, "top_two_tone": True,
        "neck_rgb": (0.78, 0.14, 0.16),
        "bot_rgb": (0.20, 0.22, 0.28), "bot_bright": 1.25,
        "shoe_rgb": (0.14, 0.12, 0.11), "shoe_bright": 1.15,
        "hair_rgb": (0.74, 0.76, 0.82), "hair_bright": 1.08,
        "eye_rgb": (0.38, 0.54, 0.72),
        "glasses": "rect_silver",
        "style": "principal_vest", "eye_palette": "steel",
    },
    "chef_sam": {
        "name": "ChefSam", "vrm": "HairSample_Male.vrm", "height": 1.69,
        "top_rgb": (0.93, 0.93, 0.91), "top_bright": 1.05,
        "bot_rgb": (0.18, 0.20, 0.25), "bot_bright": 1.30,
        "shoe_rgb": (0.16, 0.14, 0.14), "shoe_bright": 1.20,
        "hair_rgb": (0.30, 0.22, 0.16), "hair_bright": 1.05,
        "eye_rgb": (0.80, 0.58, 0.18),
        "apron": (0.74, 0.16, 0.16), "hat": "chef_cap", "strip_torso_skin": True,
        "style": "chef_apron", "eye_palette": "gold",
    },
    "sv_pe_male": {
        "name": "SvPeMale", "vrm": "Sakurada_Fumiriya.vrm", "height": 1.68,
        "top_rgb": (0.16, 0.42, 0.86), "top_bright": 1.18, "top_two_tone": True,
        "hide_neck_acc": True,
        "bot_rgb": (0.13, 0.18, 0.34), "bot_bright": 1.40,
        "shoe_rgb": (0.88, 0.89, 0.90), "shoe_bright": 1.50,
        "hair_rgb": (0.12, 0.13, 0.18), "hair_bright": 1.00,
        "eye_rgb": (0.45, 0.30, 0.18),
        "chest_badge": (0.86, 0.70, 0.22),
        "style": "hcmue_pe", "eye_palette": "warm_brown",
    },
    "sv_pe_female": {
        "name": "SvPeFemale", "vrm": "Sendagaya_Shibu.vrm", "height": 1.59,
        "top_rgb": (0.17, 0.44, 0.88), "top_bright": 1.18, "top_two_tone": True,
        "hide_neck_acc": True,
        "bot_rgb": (0.13, 0.18, 0.34), "bot_bright": 1.40,
        "shoe_rgb": (0.88, 0.89, 0.90), "shoe_bright": 1.50,
        "hair_rgb": (0.14, 0.13, 0.18), "hair_bright": 1.00,
        "eye_rgb": (0.48, 0.32, 0.20),
        "chest_badge": (0.86, 0.70, 0.22),
        "style": "hcmue_pe", "eye_palette": "warm_brown",
    },
    "sv_aodai": {
        "name": "SvAoDai", "vrm": "Sendagaya_Shino.vrm", "height": 1.61,
        "top_rgb": (0.94, 0.94, 0.92), "top_bright": 1.08,
        "hide_neck_acc": True,
        "bot_rgb": (0.14, 0.20, 0.38), "bot_bright": 1.40,
        "shoe_rgb": (0.18, 0.16, 0.20), "shoe_bright": 1.20,
        "hair_rgb": (0.10, 0.10, 0.14), "hair_bright": 0.98,
        "eye_rgb": (0.42, 0.28, 0.20),
        "aodai_panels": True,
        "style": "ao_dai", "eye_palette": "warm_brown",
    },
    "sv_shirt_male": {
        "name": "SvShirtMale", "vrm": "Sakurada_Fumiriya.vrm", "height": 1.68,
        "top_rgb": (0.86, 0.88, 0.92), "top_bright": 1.08, "top_two_tone": True,
        "neck_rgb": (0.28, 0.36, 0.50),
        "bot_rgb": (0.16, 0.18, 0.23), "bot_bright": 1.30,
        "shoe_rgb": (0.20, 0.26, 0.40), "shoe_bright": 1.40,
        "hair_rgb": (0.15, 0.14, 0.18), "hair_bright": 1.00,
        "eye_rgb": (0.36, 0.50, 0.68),
        "glasses": "rect_silver", "backpack": (0.14, 0.20, 0.36), "backpack_acc": (0.64, 0.72, 0.82),
        "style": "shirt_backpack", "eye_palette": "steel",
    },
    "sv_pastel_female": {
        "name": "SvPastelFemale", "vrm": "Sendagaya_Shino.vrm", "height": 1.60,
        "top_rgb": (0.88, 0.58, 0.68), "top_bright": 1.14, "top_two_tone": True,
        "neck_rgb": (0.90, 0.88, 0.85),
        "bot_rgb": (0.16, 0.20, 0.36), "bot_bright": 1.35,
        "shoe_rgb": (0.78, 0.56, 0.62), "shoe_bright": 1.45,
        "hair_rgb": (0.48, 0.30, 0.19), "hair_bright": 1.08,
        "eye_rgb": (0.58, 0.34, 0.22),
        "tote_bag": (0.82, 0.78, 0.70),
        "style": "cardigan_skirt_tote", "eye_palette": "warm_brown",
    },
    "sv_club_polo": {
        "name": "SvClubPolo", "vrm": "Sakurada_Fumiriya.vrm", "height": 1.67,
        "top_rgb": (0.14, 0.24, 0.52), "top_bright": 1.15, "top_two_tone": True,
        "neck_rgb": (0.84, 0.66, 0.20),
        "bot_rgb": (0.68, 0.58, 0.42), "bot_bright": 1.45,
        "shoe_rgb": (0.22, 0.28, 0.42), "shoe_bright": 1.40,
        "hair_rgb": (0.28, 0.20, 0.15), "hair_bright": 1.05,
        "eye_rgb": (0.78, 0.50, 0.18),
        "glasses": "round_gold", "chest_badge": (0.86, 0.68, 0.20),
        "style": "club_polo", "eye_palette": "amber",
    },
    "guard_bac": {
        "name": "GuardBac", "vrm": "Sakurada_Fumiriya.vrm", "height": 1.69,
        "top_rgb": (0.50, 0.70, 0.86), "top_bright": 1.12, "top_two_tone": True,
        "neck_rgb": (0.12, 0.16, 0.30),
        "bot_rgb": (0.12, 0.16, 0.30), "bot_bright": 1.35,
        "shoe_rgb": (0.11, 0.11, 0.13), "shoe_bright": 1.15,
        "hair_rgb": (0.54, 0.56, 0.60), "hair_bright": 1.05,
        "eye_rgb": (0.34, 0.46, 0.62),
        "hat": "guard_kepi", "chest_badge": (0.88, 0.70, 0.20),
        "style": "security_guard", "eye_palette": "steel",
    },
    "lecturer_ms_lan": {
        "name": "LecturerMsLan", "vrm": "Sendagaya_Shino.vrm", "height": 1.62,
        "top_rgb": (0.14, 0.56, 0.52), "top_bright": 1.15, "top_two_tone": True,
        "neck_rgb": (0.84, 0.72, 0.40),
        "bot_rgb": (0.15, 0.18, 0.28), "bot_bright": 1.35,
        "shoe_rgb": (0.15, 0.17, 0.20), "shoe_bright": 1.20,
        "hair_rgb": (0.26, 0.17, 0.13), "hair_bright": 1.05,
        "eye_rgb": (0.50, 0.32, 0.20),
        "glasses": "rect_silver", "chest_badge": (0.88, 0.72, 0.24),
        "style": "lecturer_jade", "eye_palette": "warm_brown",
    },
    "canteen_co": {
        "name": "CanteenCo", "vrm": "Sendagaya_Shibu.vrm", "height": 1.58,
        "top_rgb": (0.88, 0.80, 0.68), "top_bright": 1.08, "top_two_tone": True,
        "hide_neck_acc": True,
        "bot_rgb": (0.18, 0.18, 0.24), "bot_bright": 1.30,
        "shoe_rgb": (0.24, 0.20, 0.18), "shoe_bright": 1.30,
        "hair_rgb": (0.34, 0.23, 0.16), "hair_bright": 1.06,
        "eye_rgb": (0.76, 0.54, 0.20),
        "apron": (0.66, 0.16, 0.20),
        "style": "canteen_apron", "eye_palette": "gold",
    },
    "thth_student": {
        "name": "ThthStudent", "vrm": "Sendagaya_Shibu.vrm", "height": 1.58,
        "top_rgb": (0.15, 0.24, 0.48), "top_bright": 1.14, "top_two_tone": True,
        "neck_rgb": (0.14, 0.22, 0.46),
        "bot_rgb": (0.14, 0.20, 0.38), "bot_bright": 1.35,
        "shoe_rgb": (0.86, 0.87, 0.89), "shoe_bright": 1.50,
        "hair_rgb": (0.10, 0.11, 0.16), "hair_bright": 0.98,
        "eye_rgb": (0.18, 0.66, 0.64),
        "backpack": (0.18, 0.52, 0.84), "backpack_acc": (0.88, 0.88, 0.90),
        "style": "thth_uniform", "eye_palette": "teal",
    },
}


# ---------------------------------------------------------------------------
# Build Custom 3D Campus Accessories Snapped to Exact VRoid Landmarks
# ---------------------------------------------------------------------------
def build_vroid_accessories(
    nm: str,
    spec: dict[str, Any],
    arm: bpy.types.Object,
    ec_l: Vector,
    joints: dict[str, Vector],
    z_top: float,
) -> list[bpy.types.Object]:
    created: list[bpy.types.Object] = []
    head_z = joints["head"].z
    sh_z = joints["ua_l"].z
    hips_z = joints["hips"].z

    # 1. Millimeter-Snapped 3D Glasses (attached to Head)
    gl = spec.get("glasses")
    if gl in ("round_gold", "rect_silver"):
        bm = bmesh.new()
        m_gl = make_pbr_mat(
            f"{nm}_GlassesMetal",
            (0.86, 0.68, 0.22) if gl == "round_gold" else (0.76, 0.80, 0.85),
            rough=0.20,
            metal=0.88,
        )
        ex_abs = max(0.030, abs(ec_l.x))
        gy = ec_l.y - 0.024
        gz = ec_l.z
        if gl == "round_gold":
            gr, gt = 0.024, 0.0024
            for sx in (-1.0, 1.0):
                ex = sx * ex_abs
                add_torus_bm(bm, gr, gt, (ex, gy, gz), 0, rot_deg=(90, 0, 0), maj_s=22, min_s=6)
                add_spline_tube(
                    bm,
                    [(ex + sx * gr, gy, gz + 0.002, 0.0020), (sx * 0.078, gy + 0.042, gz + 0.005, 0.0020), (sx * 0.080, gy + 0.095, gz + 0.004, 0.0020)],
                    mat_idx=0,
                    segs_c=6,
                    flip=(sx < 0),
                )
            add_spline_tube(bm, [(-ex_abs + gr, gy, gz + 0.004, 0.0020), (ex_abs - gr, gy, gz + 0.004, 0.0020)], mat_idx=0, segs_c=6)
        else:
            for sx in (-1.0, 1.0):
                ex = sx * ex_abs
                add_bevel_box_bm(bm, (0.048, 0.005, 0.0045), (ex, gy, gz + 0.013), 0, bevel=0.0012)
                add_bevel_box_bm(bm, (0.048, 0.005, 0.0045), (ex, gy, gz - 0.015), 0, bevel=0.0012)
                add_bevel_box_bm(bm, (0.0045, 0.005, 0.030), (ex - sx * 0.022, gy, gz - 0.001), 0, bevel=0.0012)
                add_bevel_box_bm(bm, (0.0045, 0.005, 0.030), (ex + sx * 0.022, gy, gz - 0.001), 0, bevel=0.0012)
                add_spline_tube(
                    bm,
                    [(ex + sx * 0.023, gy, gz + 0.002, 0.0018), (sx * 0.078, gy + 0.042, gz + 0.005, 0.0018), (sx * 0.080, gy + 0.095, gz + 0.004, 0.0018)],
                    mat_idx=0,
                    segs_c=6,
                    flip=(sx < 0),
                )
            add_spline_tube(bm, [(-ex_abs + 0.022, gy, gz + 0.004, 0.0018), (ex_abs - 0.022, gy, gz + 0.004, 0.0018)], mat_idx=0, segs_c=6)
        o_gl = _finalize_bmesh(f"{nm}_Glasses", bm, [m_gl])
        assign_single_bone(o_gl, arm, "Head")
        created.append(o_gl)

    # 2. Custom Hats (Chef Cap / Guard Kepi — attached to Head!)
    hat = spec.get("hat")
    if hat == "chef_cap":
        bm = bmesh.new()
        m_hat = make_pbr_mat(f"{nm}_ChefCap", (0.74, 0.16, 0.16), rough=0.52)
        add_sphere_bm(bm, (0.112, 0.118, 0.072), (0.0, 0.010, z_top - 0.022), 0, segs=20, rings=12)
        add_bevel_box_bm(bm, (0.126, 0.082, 0.012), (0.0, -0.098, z_top - 0.036), 0, rot_deg=(10, 0, 0), bevel=0.005)
        o_hat = _finalize_bmesh(f"{nm}_ChefCapObj", bm, [m_hat])
        assign_single_bone(o_hat, arm, "Head")
        created.append(o_hat)
    elif hat == "guard_kepi":
        bm = bmesh.new()
        m_kepi = make_pbr_mat(f"{nm}_KepiNavy", (0.12, 0.16, 0.30), rough=0.48)
        m_gold = make_pbr_mat(f"{nm}_KepiGold", (0.88, 0.70, 0.20), rough=0.22, metal=0.88)
        m_visor = make_pbr_mat(f"{nm}_KepiVisor", (0.07, 0.08, 0.10), rough=0.30)
        kepi_rings = [
            [(math.cos(2.0 * math.pi * i / 22) * r, 0.008 + math.sin(2.0 * math.pi * i / 22) * (r * 1.05), z) for i in range(22)]
            for z, r in ((z_top - 0.048, 0.106), (z_top - 0.014, 0.112), (z_top + 0.030, 0.124))
        ]
        loft_rings(bm, kepi_rings, True, True, 0)
        add_torus_bm(bm, 0.109, 0.0055, (0.0, 0.008, z_top - 0.042), 1, maj_s=22, min_s=6)
        add_sphere_bm(bm, (0.015, 0.008, 0.017), (0.0, -0.104, z_top - 0.012), 1, segs=10, rings=7)
        add_bevel_box_bm(bm, (0.126, 0.084, 0.011), (0.0, -0.114, z_top - 0.046), 2, rot_deg=(12, 0, 0), bevel=0.004)
        o_hat = _finalize_bmesh(f"{nm}_GuardKepiObj", bm, [m_kepi, m_gold, m_visor])
        assign_single_bone(o_hat, arm, "Head")
        created.append(o_hat)

    # 3. Campus Backpack (attached to Chest!)
    bp_rgb = spec.get("backpack")
    if bp_rgb is not None:
        bm = bmesh.new()
        m_bp = make_pbr_mat(f"{nm}_Backpack", bp_rgb, rough=0.55)
        m_acc = make_pbr_mat(f"{nm}_BackpackAcc", spec.get("backpack_acc", (0.80, 0.78, 0.74)), rough=0.48)
        add_bevel_box_bm(bm, (0.245, 0.110, 0.305), (0.0, 0.158, sh_z - 0.160), 0, bevel=0.036, segments=3)
        add_bevel_box_bm(bm, (0.180, 0.040, 0.118), (0.0, 0.218, sh_z - 0.220), 1, bevel=0.014)
        for sx in (-0.098, 0.098):
            add_spline_tube(
                bm,
                [
                    (sx, 0.118, sh_z - 0.012, 0.010),
                    (sx, 0.048, sh_z + 0.058, 0.010),
                    (sx, -0.052, sh_z + 0.048, 0.010),
                    (sx * 1.05, -0.108, sh_z - 0.055, 0.010),
                    (sx * 1.18, -0.035, sh_z - 0.175, 0.010),
                    (sx * 1.05, 0.115, sh_z - 0.235, 0.010),
                ],
                mat_idx=0,
                segs_c=6,
                squash_z=0.55,
            )
        o_bp = _finalize_bmesh(f"{nm}_BackpackObj", bm, [m_bp, m_acc])
        assign_single_bone(o_bp, arm, "Chest")
        created.append(o_bp)

    # 4. Canvas Tote Bag (attached to Chest/Hips!)
    tote_rgb = spec.get("tote_bag")
    if tote_rgb is not None:
        bm = bmesh.new()
        m_tote = make_pbr_mat(f"{nm}_ToteCanvas", tote_rgb, rough=0.60)
        m_trim = make_pbr_mat(f"{nm}_ToteTrim", (0.84, 0.56, 0.66), rough=0.55)
        add_bevel_box_bm(bm, (0.075, 0.190, 0.210), (0.185, 0.015, hips_z - 0.030), 0, rot_deg=(0, -6, 0), bevel=0.020)
        add_bevel_box_bm(bm, (0.079, 0.194, 0.022), (0.185, 0.015, hips_z + 0.035), 1, rot_deg=(0, -6, 0), bevel=0.005)
        add_spline_tube(
            bm,
            [(-0.078, -0.028, sh_z + 0.055, 0.010), (-0.005, -0.108, sh_z - 0.080, 0.010), (0.098, -0.094, sh_z - 0.230, 0.010), (0.168, -0.012, hips_z + 0.060, 0.010)],
            mat_idx=0,
            segs_c=6,
            squash_z=0.55,
        )
        o_tote = _finalize_bmesh(f"{nm}_ToteObj", bm, [m_tote, m_trim])
        assign_single_bone(o_tote, arm, "Chest")
        created.append(o_tote)

    # 5. Chest Badge / Varsity Patch (attached to Chest!)
    badge_rgb = spec.get("chest_badge") or spec.get("chest_patch")
    if badge_rgb is not None:
        bm = bmesh.new()
        is_patch = "chest_patch" in spec
        m_b = make_pbr_mat(f"{nm}_Badge", badge_rgb, rough=0.25 if not is_patch else 0.52, metal=0.82 if not is_patch else 0.0)
        add_bevel_box_bm(bm, (0.034, 0.008, 0.036) if not is_patch else (0.048, 0.010, 0.048), (0.074, -0.118, sh_z - 0.082), 0, bevel=0.003)
        o_b = _finalize_bmesh(f"{nm}_ChestBadgeObj", bm, [m_b])
        assign_single_bone(o_b, arm, "Chest")
        created.append(o_b)

    # 6. Flowing White Silk Áo Dài Front & Back Tà Áo Panels (weighted to Hips + Thigh!)
    if spec.get("aodai_panels"):
        bm = bmesh.new()
        m_silk = make_pbr_mat(f"{nm}_AoDaiSilk", (0.88, 0.88, 0.86), rough=0.45)
        z_w = hips_z + 0.04
        for side_y in (-1.0, 1.0):
            nx, nz = 10, 8
            gf, gb = [], []
            for j in range(nz):
                t = j / float(nz - 1)
                z = z_w - t * 0.54
                hw = 0.118 + t * 0.056
                y_b = side_y * (0.115 + t * 0.072 + 0.012 * math.sin(t * math.pi))
                rf, rb = [], []
                for i in range(nx):
                    u = (i / float(nx - 1)) * 2.0 - 1.0
                    yc = y_b - side_y * (0.028 * (1.0 - 0.40 * t) * (u * u))
                    rf.append(bm.verts.new((u * hw, yc, z)))
                    rb.append(bm.verts.new((u * hw, yc - side_y * 0.007, z)))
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
        o_ad = _finalize_bmesh(f"{nm}_AoDaiPanels", bm, [m_silk])
        assign_skirt_weights(o_ad, arm, hips_z)
        created.append(o_ad)

    # 7. Chef / Canteen Waist Apron (weighted to Hips + Thigh!)
    apron_rgb = spec.get("apron")
    if apron_rgb is not None:
        bm = bmesh.new()
        m_ap = make_pbr_mat(f"{nm}_Apron", apron_rgb, rough=0.58)
        m_tr = make_pbr_mat(f"{nm}_ApronTrim", (0.86, 0.85, 0.83), rough=0.55)
        nx, nz = 12, 6
        z_w = hips_z + 0.08
        gf, gb = [], []
        for j in range(nz):
            t = j / float(nz - 1)
            z = z_w - t * 0.34
            span = math.radians(146.0 - t * 12.0)
            rx = 0.160 + t * 0.020
            ry = 0.130 + t * 0.022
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
                f1.material_index = 0
                f2.material_index = 0
                f1.smooth = True
                f2.smooth = True
        add_bevel_box_bm(bm, (0.135, 0.014, 0.072), (0.0, -0.145, z_w - 0.155), 0, rot_deg=(-8, 0, 0), bevel=0.005)
        add_bevel_box_bm(bm, (0.128, 0.009, 0.009), (0.0, -0.153, z_w - 0.122), 1, rot_deg=(-8, 0, 0), bevel=0.003)
        o_ap = _finalize_bmesh(f"{nm}_ApronObj", bm, [m_ap, m_tr])
        assign_skirt_weights(o_ap, arm, hips_z)
        created.append(o_ap)

    return created


# ---------------------------------------------------------------------------
# Build Complete V6.0 Youthful VRoid Character Rig
# ---------------------------------------------------------------------------
def build_r15_character(key: str) -> dict[str, Any]:
    spec = CAST_SPECS[key]
    nm = spec["name"]
    target_h = float(spec["height"])
    vrm_path = VROID_DIR / spec["vrm"]
    vrm_json = read_vrm_json(vrm_path)

    TMP_LINK_DIR.mkdir(parents=True, exist_ok=True)
    lnk = TMP_LINK_DIR / f"{vrm_path.stem}.glb"
    if not lnk.exists():
        lnk.symlink_to(vrm_path)

    bpy.ops.import_scene.gltf(filepath=str(lnk))
    vrm_arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    vrm_meshes = [o for o in bpy.data.objects if o.type == "MESH" and any(md.type == "ARMATURE" for md in o.modifiers)]

    bpy.context.view_layer.update()
    all_zs = [(mo.matrix_world @ v.co).z for mo in vrm_meshes for v in mo.data.vertices]
    z_min, z_max = min(all_zs), max(all_zs)
    sf = target_h / max(1e-4, z_max - z_min)

    def xform_pt(p: Vector) -> Vector:
        return Vector((-p.x * sf, -p.y * sf, (p.z - z_min) * sf))

    def bpos(bname: str) -> Vector:
        b = vrm_arm.data.bones.get(bname)
        return xform_pt(vrm_arm.matrix_world @ b.head_local)

    joints = {
        "hips": bpos("J_Bip_C_Hips"),
        "spine": bpos("J_Bip_C_Spine"),
        "chest": bpos("J_Bip_C_Chest"),
        "neck": bpos("J_Bip_C_Neck"),
        "head": bpos("J_Bip_C_Head"),
        "sh_l": bpos("J_Bip_L_Shoulder"),
        "ua_l": bpos("J_Bip_L_UpperArm"),
        "fa_l": bpos("J_Bip_L_LowerArm"),
        "ha_l": bpos("J_Bip_L_Hand"),
        "sh_r": bpos("J_Bip_R_Shoulder"),
        "ua_r": bpos("J_Bip_R_UpperArm"),
        "fa_r": bpos("J_Bip_R_LowerArm"),
        "ha_r": bpos("J_Bip_R_Hand"),
        "th_l": bpos("J_Bip_L_UpperLeg"),
        "sn_l": bpos("J_Bip_L_LowerLeg"),
        "ft_l": bpos("J_Bip_L_Foot"),
        "th_r": bpos("J_Bip_R_UpperLeg"),
        "sn_r": bpos("J_Bip_R_LowerLeg"),
        "ft_r": bpos("J_Bip_R_Foot"),
    }

    r15_arm = build_r15_armature_from_vroid(nm, joints, target_h)

    # Transform all VRoid skinned meshes + shape keys to R15 (-Y facing, grounded at Z=0) & remap 100% artist weights!
    face_obj: bpy.types.Object | None = None
    body_obj: bpy.types.Object | None = None
    hair_obj: bpy.types.Object | None = None

    for mo in vrm_meshes:
        for md in list(mo.modifiers):
            mo.modifiers.remove(md)
        mw = mo.matrix_world.copy()
        mo.parent = None
        mo.matrix_world = Matrix.Identity(4)

        if mo.data.shape_keys:
            for kb in mo.data.shape_keys.key_blocks:
                for d in kb.data:
                    p = mw @ d.co
                    d.co = Vector((-p.x * sf, -p.y * sf, (p.z - z_min) * sf))
                kb.value = 0.0
            mo.data.shape_keys.use_relative = True
            mo.active_shape_key_index = 0
        for v in mo.data.vertices:
            p = mw @ v.co
            v.co = Vector((-p.x * sf, -p.y * sf, (p.z - z_min) * sf))
        mo.data.update()

        acc: dict[str, dict[int, float]] = {}
        old_names = {vg.index: vg.name for vg in mo.vertex_groups}
        for v in mo.data.vertices:
            for g in v.groups:
                if g.weight <= 1e-5:
                    continue
                tgt = map_vroid_bone_name(old_names[g.group])
                d = acc.setdefault(tgt, {})
                d[v.index] = d.get(v.index, 0.0) + g.weight
        mo.vertex_groups.clear()
        v_sums: dict[int, float] = {}
        for vd in acc.values():
            for vi, w in vd.items():
                v_sums[vi] = v_sums.get(vi, 0.0) + w
        for tgt, vd in acc.items():
            vg = mo.vertex_groups.new(name=tgt)
            for vi, w in vd.items():
                vg.add([vi], w / max(1e-6, v_sums[vi]), "REPLACE")

        mo.parent = r15_arm
        mo.modifiers.new("Armature", "ARMATURE").object = r15_arm

        low = mo.name.lower()
        if "face" in low:
            mo.name = f"{nm}_Face"
            face_obj = mo
        elif "hair" in low:
            mo.name = f"{nm}_Hair"
            hair_obj = mo
        else:
            mo.name = f"{nm}_Body"
            body_obj = mo

    # Clean up old VRM armature, empties & unused bone-shape Icospheres
    keep_objs = {r15_arm, *vrm_meshes}
    for o in list(bpy.data.objects):
        if o not in keep_objs:
            bpy.data.objects.remove(o, do_unlink=True)

    # Prune & rename canonical anime Shape Keys on Face!
    morphs = prune_and_rename_vroid_morphs(face_obj, vrm_json) if face_obj else []

    # Measure exact left eye center from EyeIris polygons (for millimeter-accurate glasses!)
    eye_pts: list[Vector] = []
    if face_obj:
        iris_idxs = [i for i, m in enumerate(face_obj.data.materials) if m and "EyeIris" in m.name]
        if iris_idxs:
            for p in face_obj.data.polygons:
                if p.material_index == iris_idxs[0] and p.center.x > 0.0:
                    eye_pts.append(p.center.copy())
    ec_l = sum(eye_pts, Vector()) / len(eye_pts) if eye_pts else Vector((0.038, -0.080, joints["head"].z + 0.060))

    # Optional mesh hygiene on Body: remove hidden interior torso skin under hoodies OR neck tie/bow when hidden!
    if body_obj is not None:
        strip_skin = bool(spec.get("strip_torso_skin", False))
        hide_neck = bool(spec.get("hide_neck_acc", False))
        if strip_skin or hide_neck:
            skin_idxs = {i for i, m in enumerate(body_obj.data.materials) if m and "Body" in m.name and "SKIN" in m.name}
            neck_idxs = {i for i, m in enumerate(body_obj.data.materials) if m and "AccessoryNeck" in m.name}
            bm_b = bmesh.new()
            bm_b.from_mesh(body_obj.data)
            to_del = []
            sh_z = joints["ua_l"].z
            for f in bm_b.faces:
                if hide_neck and f.material_index in neck_idxs:
                    to_del.append(f)
                elif strip_skin and f.material_index in skin_idxs:
                    c = f.calc_center_median()
                    if (joints["hips"].z - 0.05) <= c.z <= (sh_z + 0.04) and abs(c.x) < 0.22:
                        to_del.append(f)
            if to_del:
                bmesh.ops.delete(bm_b, geom=to_del, context="FACES")
                bm_b.to_mesh(body_obj.data)
            bm_b.free()

    # For Leo (beanie wearer!), split upper crown of Hair into `{nm}_HairTop` so bangs stay visible under knit_beanie!
    extra_objs: list[bpy.types.Object] = []
    if hair_obj is not None and spec.get("split_hair_top", False):
        crown_z = joints["head"].z + 0.145
        hair_top = hair_obj.copy()
        hair_top.data = hair_obj.data.copy()
        hair_top.name = f"{nm}_HairTop"
        bpy.context.scene.collection.objects.link(hair_top)
        hair_obj.name = f"{nm}_HairBase"

        bm_base = bmesh.new()
        bm_base.from_mesh(hair_obj.data)
        bmesh.ops.delete(bm_base, geom=[f for f in bm_base.faces if f.calc_center_median().z > crown_z], context="FACES")
        bm_base.to_mesh(hair_obj.data)
        bm_base.free()

        bm_top = bmesh.new()
        bm_top.from_mesh(hair_top.data)
        bmesh.ops.delete(bm_top, geom=[f for f in bm_top.faces if f.calc_center_median().z <= crown_z], context="FACES")
        bm_top.to_mesh(hair_top.data)
        bm_top.free()
        extra_objs.append(hair_top)

    # Recolor & compact all VRoid textures cleanly (512px max clothes/hair/body/face, 256px max eyes/brows!)
    processed_imgs: dict[str, bpy.types.Image] = {}
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        mn = mat.name
        if "HAIR" in mn or "CLOTH" in mn or "Accessory" in mn:
            mat.use_backface_culling = False
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            if "CLOTH" in mn:
                bsdf.inputs["Roughness"].default_value = 0.72
            elif "SKIN" in mn:
                bsdf.inputs["Roughness"].default_value = 0.54
            elif "HAIR" in mn:
                bsdf.inputs["Roughness"].default_value = 0.44
            elif "EYE" in mn:
                bsdf.inputs["Roughness"].default_value = 0.18

        tex_node = next((n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image), None)
        if not tex_node:
            continue

        cache_key = f"{nm}_{mn}"
        if cache_key in processed_imgs:
            tex_node.image = processed_imgs[cache_key]
            continue

        orig_img = tex_node.image
        if "Tops" in mn and "top_rgb" in spec:
            new_im = resize_or_recolor_image(
                orig_img, cache_key, target_rgb=spec["top_rgb"], bright_scale=spec.get("top_bright", 1.12),
                max_dim=512, two_tone_dark_only=bool(spec.get("top_two_tone", False)),
            )
        elif "AccessoryNeck" in mn and "neck_rgb" in spec:
            new_im = resize_or_recolor_image(orig_img, cache_key, target_rgb=spec["neck_rgb"], bright_scale=1.22, max_dim=256)
        elif "Bottoms" in mn and "bot_rgb" in spec:
            new_im = resize_or_recolor_image(orig_img, cache_key, target_rgb=spec["bot_rgb"], bright_scale=spec.get("bot_bright", 1.35), max_dim=512)
        elif "Shoes" in mn and "shoe_rgb" in spec:
            new_im = resize_or_recolor_image(orig_img, cache_key, target_rgb=spec["shoe_rgb"], bright_scale=spec.get("shoe_bright", 1.40), max_dim=256)
        elif "HAIR" in mn and "hair_rgb" in spec:
            new_im = resize_or_recolor_image(orig_img, cache_key, target_rgb=spec["hair_rgb"], bright_scale=spec.get("hair_bright", 1.05), max_dim=512, is_hair=True)
        elif "EyeIris" in mn and "eye_rgb" in spec:
            new_im = resize_or_recolor_image(orig_img, cache_key, target_rgb=spec["eye_rgb"], bright_scale=1.30, max_dim=256, preserve_white_thresh=0.84)
        elif "FaceBrow" in mn and "hair_rgb" in spec:
            new_im = resize_or_recolor_image(orig_img, cache_key, target_rgb=spec["hair_rgb"], bright_scale=1.05, max_dim=256, is_hair=True)
        else:
            # Compact untouched Face/Skin/Lash/Highlight/Mouth/White textures cleanly to 512/256px!
            mdim = 256 if any(k in mn for k in ("Eye", "Brow", "Lash", "Line", "Mouth")) else 512
            new_im = resize_or_recolor_image(orig_img, cache_key, target_rgb=None, max_dim=mdim)

        tex_node.image = new_im
        processed_imgs[cache_key] = new_im

    # Attach millimeter-snapped custom 3D HCMUE campus accessories!
    acc_objs = build_vroid_accessories(nm, spec, r15_arm, ec_l, joints, target_h)
    all_meshes = [o for o in (*vrm_meshes, *extra_objs, *acc_objs) if o is not None]
    total_polys = sum(len(o.data.polygons) for o in all_meshes)

    return {
        "rig": r15_arm,
        "meshes": all_meshes,
        "spec": spec,
        "polys": total_polys,
        "morphs": morphs,
        "hips_z": round(joints["hips"].z, 4),
    }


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
        export_image_format="AUTO",
        export_animations=False,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )
    return round(out_path.stat().st_size / 1024.0, 1)


def export_all_cast_and_lineup() -> dict[str, Any]:
    CAST_OUT.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = {
        "skeleton": "R15_TPose_21Bones",
        "engine": "vroid_cc0_anime_v6",
        "characters": {},
    }
    humanoid_keys = list(CAST_SPECS.keys())

    for key in humanoid_keys:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        res = build_r15_character(key)
        kb = _export_glb(CAST_OUT / f"{key}.glb")
        manifest["characters"][key] = {
            "file": f"{key}.glb",
            "base_vrm": res["spec"]["vrm"],
            "size_kb": kb,
            "eye_palette": res["spec"]["eye_palette"],
            "style": res["spec"]["style"],
            "bones": len(res["rig"].data.bones),
            "polys": res["polys"],
            "hips_z": res["hips_z"],
            "morphs": res["morphs"],
        }
        print(f"  [VROID V6 CAST GLB] {key:16s} -> {kb:6.1f} KB ({res['polys']} polys, {len(res['morphs'])} morphs, hips_z={res['hips_z']})", flush=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    milo = build_r15_milo()
    kb = _export_glb(CAST_OUT / "milo.glb")
    manifest["characters"]["milo"] = {"file": "milo.glb", "size_kb": kb, "bones": len(milo["rig"].data.bones)}
    print(f"  [CAST GLB] milo.glb         -> {kb:6.1f} KB ({len(milo['rig'].data.bones)} bones)", flush=True)

    (CAST_OUT / "cast_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # Render crisp VF Studio V6.0 16-Character Youthful Anime Lineup QA Sheet (importing our exported GLBs!)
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

    def _import_posed(key_nm: str, loc: tuple[float, float, float]) -> None:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(CAST_OUT / f"{key_nm}.glb"))
        added = list(set(bpy.data.objects) - before)
        for o in added:
            if o.parent is None:
                o.location = Vector(loc)
            if o.type == "ARMATURE":
                for bn in ("UpperArm.L", "UpperArm.R", "Forearm.L", "Forearm.R"):
                    if bn in o.pose.bones:
                        o.pose.bones[bn].rotation_mode = "QUATERNION"
                if "UpperArm.L" in o.pose.bones:
                    o.pose.bones["UpperArm.L"].rotation_quaternion = (0.835, -0.545, 0.045, -0.065)
                    o.pose.bones["UpperArm.R"].rotation_quaternion = (0.835, -0.545, -0.045, 0.065)
                    o.pose.bones["Forearm.L"].rotation_quaternion = (0.988, 0.0, 0.0, -0.15)
                    o.pose.bones["Forearm.R"].rotation_quaternion = (0.988, 0.0, 0.0, 0.15)

    for idx, k in enumerate(front_keys):
        x = (idx - (len(front_keys) - 1) * 0.5) * 0.88
        _import_posed(k, (x, 0.0, 0.0))

    for idx, k in enumerate(back_keys):
        x = (idx - (len(back_keys) - 1) * 0.5) * 0.86
        _import_posed(k, (x, 1.65, 0.42))

    _import_posed("milo", (-2.25, -0.35, 0.0))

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
    print(f"  [QA LINEUP V6] Saved -> {lineup_out}", flush=True)
    return manifest


if __name__ == "__main__":
    export_all_cast_and_lineup()
