"""
Stylized "Mini-Pixar" Roblox-R15 Character Rigs with:
  - Smooth chamfered/beveled proportions (never raw untextured primitive cubes)
  - PBR knit sweater, brushed gold/purple armor, rustic wood props, sculpted 3D anime hair
  - Expressive 2D Cartoon Face Decal UV-swap planes (`BLENDED`, shadow-free)
  - Clean modular hierarchy so every character works identically for Look-Dev & 24fps animation

Coordinate convention:
  - Character faces `-Y` (camera sits at `-Y` looking `+Y`)
  - Feet rest at `Z = 0.0`
  - Arms hang along `-Z`: negative `rotation_euler.x` swings arms FORWARD/UP (`-Y`), positive swings BACK.
"""

from __future__ import annotations

import math
import bpy
import bmesh
from mathutils import Vector

from .materials import (
    make_face_decal_material,
    make_pbr_material,
    make_stylized_material,
)


def _link(obj: bpy.types.Object, parent: bpy.types.Object | None = None) -> bpy.types.Object:
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _make_rounded_box(
    name: str,
    size: tuple[float, float, float],
    bevel: float = 0.055,
    segments: int = 4,
    mat: bpy.types.Material | None = None,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
    subsurf: int = 0,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    bmesh.ops.bevel(
        bm,
        geom=list(bm.edges),
        offset=min(bevel, min(size) * 0.38),
        segments=segments,
        affect="EDGES",
        clamp_overlap=True,
    )
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    if mat:
        obj.data.materials.append(mat)
    if subsurf > 0:
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
    return _link(obj, parent)


def _make_roblox_head(
    name: str,
    radius: float = 0.295,
    height: float = 0.56,
    mat: bpy.types.Material | None = None,
    location: tuple[float, float, float] = (0.0, 0.0, 0.27),
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    """Silky-smooth authentic Roblox/Mini-Pixar pill-cylinder head (zero corner pinching!)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=36, radius1=radius, radius2=radius, depth=height
    )
    # Bevel only the top & bottom cap rim edges into smooth round domes
    cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 0.001]
    bmesh.ops.bevel(bm, geom=cap_edges, offset=0.115, segments=6, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    if mat:
        obj.data.materials.append(mat)
    return _link(obj, parent)
def _make_cylinder(
    name: str,
    radius: float,
    depth: float,
    verts: int = 24,
    mat: bpy.types.Material | None = None,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=verts, radius1=radius, radius2=radius, depth=depth
    )
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    obj.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    if mat:
        obj.data.materials.append(mat)
    return _link(obj, parent)


def _make_sphere(
    name: str,
    radius: float,
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
    mat: bpy.types.Material | None = None,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
    segments: int = 24,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=max(12, segments // 2), radius=radius)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    obj.scale = Vector(scale)
    obj.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    if mat:
        obj.data.materials.append(mat)
    return _link(obj, parent)


def _make_face_plane(
    name: str,
    width: float,
    height: float,
    face_key: str,
    location: tuple[float, float, float],
    parent: bpy.types.Object,
) -> bpy.types.Object:
    """Slightly curved UV-mapped decal quad facing -Y so 2D cartoon faces wrap cleanly without clipping."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    cols, rows = 6, 4
    verts_grid = []
    for r in range(rows + 1):
        row_v = []
        v_coord = r / rows
        z = (v_coord - 0.5) * height
        for c in range(cols + 1):
            u_coord = c / cols
            x = (u_coord - 0.5) * width
            # Gentle cylinder bend back into +Y at edges
            curve_y = 0.014 * ((u_coord - 0.5) * 2.0) ** 2
            row_v.append(bm.verts.new((x, curve_y, z)))
        verts_grid.append(row_v)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for r in range(rows):
        for c in range(cols):
            # Face normal points toward -Y (viewer)
            v00 = verts_grid[r][c]
            v10 = verts_grid[r][c + 1]
            v11 = verts_grid[r + 1][c + 1]
            v01 = verts_grid[r + 1][c]
            f = bm.faces.new((v00, v10, v11, v01))
            f.smooth = True
            uvs = [
                (c / cols, r / rows),
                ((c + 1) / cols, r / rows),
                ((c + 1) / cols, (r + 1) / rows),
                (c / cols, (r + 1) / rows),
            ]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    obj.data.materials.append(make_face_decal_material(face_key))
    obj.visible_shadow = False
    return _link(obj, parent)


def _add_sculpted_hair_kael(head: bpy.types.Object, hair_mat: bpy.types.Material) -> None:
    """Layered anime-Roblox tousled hair tufts positioned cleanly ABOVE the face (head spans Z=0.0..0.54)."""
    # Main sculpted crown cap sitting cleanly over top/back of head (Z=0.45..0.64)
    _make_sphere("Kael_Hair_Crown", 0.34, scale=(1.10, 1.08, 0.62), mat=hair_mat, location=(0.0, 0.03, 0.50), parent=head)
    _make_sphere("Kael_Hair_Back", 0.32, scale=(1.08, 0.58, 0.96), mat=hair_mat, location=(0.0, 0.22, 0.30), parent=head)
    # Swept front bangs hovering cleanly across forehead (Z=0.44..0.54, well above eyes at Z=0.28!)
    tufts = [
        ((-0.21, -0.22, 0.46), (0.15, 0.12, 0.095), (16, -24, 18)),
        ((-0.06, -0.26, 0.48), (0.18, 0.12, 0.100), (20, -10, 8)),
        ((0.11, -0.25, 0.47), (0.17, 0.12, 0.095), (18, 14, -12)),
        ((0.23, -0.19, 0.44), (0.13, 0.11, 0.105), (10, 26, -22)),
        # Sideburns / ear locks framing cheeks
        ((-0.30, -0.01, 0.32), (0.085, 0.15, 0.20), (0, 6, 8)),
        ((0.30, -0.01, 0.32), (0.085, 0.15, 0.20), (0, -6, -8)),
        # Soft top swoop volume
        ((-0.07, -0.04, 0.60), (0.22, 0.17, 0.09), (-10, 12, 12)),
        ((0.13, 0.05, 0.59), (0.19, 0.16, 0.085), (-14, -16, -8)),
    ]
    for idx, (loc, scl, rot) in enumerate(tufts):
        _make_sphere(f"Kael_Hair_Tuft_{idx}", 1.0, scale=scl, mat=hair_mat, location=loc, rotation_deg=rot, parent=head, segments=16)


def _add_pepper_shaker(parent: bpy.types.Object, location: tuple[float, float, float]) -> bpy.types.Object:
    """Tiny glossy glass-and-brass pepper shaker held by Kael."""
    root = bpy.data.objects.new("PepperShaker", None)
    root.location = Vector(location)
    _link(root, parent)
    glass_dark = make_stylized_material("PepperBody", (0.08, 0.07, 0.07), roughness=0.18, coat=0.8)
    brass = make_stylized_material("PepperCapBrass", (0.86, 0.68, 0.26), roughness=0.22, metallic=0.92)
    label = make_stylized_material("PepperLabel", (0.94, 0.88, 0.72), roughness=0.65)
    _make_cylinder("Pepper_Jar", 0.068, 0.17, verts=16, mat=glass_dark, location=(0, 0, 0), parent=root)
    _make_cylinder("Pepper_Band", 0.071, 0.075, verts=16, mat=label, location=(0, 0, -0.01), parent=root)
    _make_sphere("Pepper_Cap", 0.068, scale=(1.0, 1.0, 0.62), mat=brass, location=(0, 0, 0.095), parent=root)
    return root


def build_kael(
    name: str = "Kael",
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_z_deg: float = 0.0,
    face_key: str = "kael_cool",
    hold_pepper: bool = True,
) -> dict[str, bpy.types.Object]:
    """Build Kael — @longme179's recurring 'Mini-Pixar' Roblox-R15 protagonist."""
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    root.rotation_euler = (0.0, 0.0, math.radians(rotation_z_deg))
    _link(root)

    skin = make_stylized_material("Kael_Skin", (0.93, 0.75, 0.60), roughness=0.46, subsurface=0.22)
    hair = make_stylized_material("Kael_Hair", (0.20, 0.11, 0.065), roughness=0.38, coat=0.25)
    sweater = make_pbr_material(
        "Kael_Sweater_PBR",
        "knit_fabric",
        tint=(0.07, 0.34, 0.18),
        scale=10.0,
        roughness_scale=1.15,
        normal_strength=1.45,
    )
    scarf = make_pbr_material(
        "Kael_Scarf_PBR",
        "knit_fabric",
        tint=(0.68, 0.08, 0.09),
        scale=12.0,
        roughness_scale=1.1,
        normal_strength=1.35,
    )
    gold = make_stylized_material("Kael_BellGold", (0.95, 0.74, 0.22), roughness=0.18, metallic=0.95)
    pants = make_pbr_material(
        "Kael_Pants_PBR",
        "knit_fabric",
        tint=(0.24, 0.16, 0.10),
        scale=8.0,
        roughness_scale=1.25,
        normal_strength=0.9,
    )
    boot = make_stylized_material("Kael_Boots", (0.12, 0.08, 0.06), roughness=0.52)

    # Legs & chunky boots (feet at Z=0)
    leg_l = _make_rounded_box(f"{name}_LegL", (0.28, 0.30, 0.66), 0.07, 4, pants, (-0.17, 0.0, 0.45), root)
    leg_r = _make_rounded_box(f"{name}_LegR", (0.28, 0.30, 0.66), 0.07, 4, pants, (0.17, 0.0, 0.45), root)
    _make_rounded_box(f"{name}_BootL", (0.31, 0.38, 0.22), 0.06, 3, boot, (0.0, -0.04, -0.34), leg_l)
    _make_rounded_box(f"{name}_BootR", (0.31, 0.38, 0.22), 0.06, 3, boot, (0.0, -0.04, -0.34), leg_r)

    # Torso pivot at hips (Z=0.78)
    torso = bpy.data.objects.new(f"{name}_TorsoPivot", None)
    torso.location = Vector((0.0, 0.0, 0.78))
    _link(torso, root)
    _make_rounded_box(f"{name}_TorsoMesh", (0.74, 0.44, 0.74), 0.11, 5, sweater, (0.0, 0.0, 0.37), torso)
    # Chunky sweater hem rib
    _make_rounded_box(f"{name}_Hem", (0.76, 0.46, 0.11), 0.04, 3, sweater, (0.0, 0.0, 0.05), torso)

    # Layered crimson scarf wrapped around collar + draped tail + gold bell
    _make_rounded_box(f"{name}_ScarfCollar", (0.64, 0.46, 0.18), 0.08, 4, scarf, (0.0, -0.01, 0.72), torso)
    _make_rounded_box(f"{name}_ScarfTail", (0.18, 0.11, 0.44), 0.045, 3, scarf, (-0.21, -0.23, 0.48), torso)
    bell = _make_sphere(f"{name}_GoldBell", 0.068, mat=gold, location=(-0.21, -0.25, 0.25), parent=torso)
    _make_cylinder(f"{name}_BellRing", 0.072, 0.018, verts=16, mat=gold, location=(0, 0, -0.01), parent=bell)

    # Head pivot at neck (Z=0.80 above torso = 1.58 world)
    head = bpy.data.objects.new(f"{name}_HeadPivot", None)
    head.location = Vector((0.0, 0.0, 0.80))
    _link(head, torso)
    _make_roblox_head(f"{name}_HeadMesh", radius=0.295, height=0.56, mat=skin, location=(0.0, 0.0, 0.27), parent=head)
    # Subtle cute stylized ears
    _make_sphere(f"{name}_EarL", 0.062, scale=(0.55, 0.8, 1.0), mat=skin, location=(-0.295, 0.0, 0.25), parent=head)
    _make_sphere(f"{name}_EarR", 0.062, scale=(0.55, 0.8, 1.0), mat=skin, location=(0.295, 0.0, 0.25), parent=head)
    face_obj = _make_face_plane(f"{name}_Face", 0.46, 0.46, face_key, (0.0, -0.302, 0.25), head)
    _add_sculpted_hair_kael(head, hair)

    # Arms (pivoted at shoulders)
    arm_l = bpy.data.objects.new(f"{name}_ArmL", None)
    arm_l.location = Vector((-0.51, 0.0, 0.63))
    _link(arm_l, torso)
    _make_rounded_box(f"{name}_SleeveL", (0.26, 0.28, 0.56), 0.075, 4, sweater, (0.0, 0.0, -0.26), arm_l)
    _make_rounded_box(f"{name}_HandL", (0.20, 0.20, 0.18), 0.065, 4, skin, (0.0, 0.0, -0.58), arm_l)

    arm_r = bpy.data.objects.new(f"{name}_ArmR", None)
    arm_r.location = Vector((0.51, 0.0, 0.63))
    _link(arm_r, torso)
    _make_rounded_box(f"{name}_SleeveR", (0.26, 0.28, 0.56), 0.075, 4, sweater, (0.0, 0.0, -0.26), arm_r)
    _make_rounded_box(f"{name}_HandR", (0.20, 0.20, 0.18), 0.065, 4, skin, (0.0, 0.0, -0.58), arm_r)

    shaker = _add_pepper_shaker(arm_r, (0.0, -0.09, -0.60)) if hold_pepper else None
    if hold_pepper:
        # Raise right arm slightly showing the pepper shaker casually
        arm_r.rotation_euler = (math.radians(-62), math.radians(-8), math.radians(-12))
        arm_l.rotation_euler = (math.radians(8), math.radians(6), 0.0)

    return {
        "root": root,
        "torso": torso,
        "head": head,
        "face": face_obj,
        "arm_l": arm_l,
        "arm_r": arm_r,
        "leg_l": leg_l,
        "leg_r": leg_r,
        "shaker": shaker,
    }


def build_boss_ironjaw(
    name: str = "BossIronjaw",
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_z_deg: float = 0.0,
    face_key: str = "boss_smug",
    scale: float = 1.08,
    include_cape: bool = True,
) -> dict[str, bpy.types.Object]:
    """Build Boss Ironjaw — boastful purple-and-gold armored knight antagonist."""
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    root.rotation_euler = (0.0, 0.0, math.radians(rotation_z_deg))
    root.scale = (scale, scale, scale)
    _link(root)

    skin = make_stylized_material("Boss_Skin", (0.94, 0.77, 0.62), roughness=0.45, subsurface=0.18)
    armor_dark = make_stylized_material("Boss_ArmorDark", (0.18, 0.10, 0.34), roughness=0.28, metallic=0.68, coat=0.35)
    armor_gold = make_stylized_material("Boss_ArmorGold", (1.0, 0.78, 0.20), roughness=0.22, metallic=0.92, coat=0.25)
    cape_mat = make_pbr_material(
        "Boss_Cape",
        "knit_fabric",
        tint=(0.38, 0.11, 0.68),
        scale=9.0,
        roughness_scale=1.0,
        normal_strength=0.9,
    )
    plume_mat = make_stylized_material("Boss_Plume", (0.56, 0.20, 0.94), roughness=0.38, coat=0.25)

    # Armored greaves
    leg_l = _make_rounded_box(f"{name}_LegL", (0.31, 0.32, 0.72), 0.07, 4, armor_dark, (-0.19, 0.0, 0.38), root)
    leg_r = _make_rounded_box(f"{name}_LegR", (0.31, 0.32, 0.72), 0.07, 4, armor_dark, (0.19, 0.0, 0.38), root)
    _make_rounded_box(f"{name}_KneeL", (0.20, 0.12, 0.16), 0.04, 3, armor_gold, (0.0, -0.15, 0.08), leg_l)
    _make_rounded_box(f"{name}_KneeR", (0.20, 0.12, 0.16), 0.04, 3, armor_gold, (0.0, -0.15, 0.08), leg_r)

    # Torso breastplate
    torso = bpy.data.objects.new(f"{name}_TorsoPivot", None)
    torso.location = Vector((0.0, 0.0, 0.76))
    _link(torso, root)
    _make_rounded_box(f"{name}_Chest", (0.86, 0.52, 0.82), 0.12, 5, armor_dark, (0.0, 0.0, 0.42), torso)
    # Gold belt & chest trim emblem
    _make_rounded_box(f"{name}_Belt", (0.90, 0.56, 0.13), 0.04, 3, armor_gold, (0.0, 0.0, 0.08), torso)
    _make_cylinder(f"{name}_Crest", 0.16, 0.06, verts=20, mat=armor_gold, location=(0.0, -0.25, 0.46), rotation_deg=(90, 0, 0), parent=torso)

    if include_cape:
        cape = _make_rounded_box(f"{name}_Cape", (0.88, 0.07, 1.12), 0.03, 3, cape_mat, (0.0, 0.30, 0.18), torso)
        cape.rotation_euler = (math.radians(10), 0.0, 0.0)
        _make_rounded_box(f"{name}_CapeTrim", (0.90, 0.08, 0.09), 0.02, 2, armor_gold, (0.0, 0.0, -0.52), cape)

    # Head + Open-Front Gold-Trimmed Knight Helmet + Purple Plume
    head = bpy.data.objects.new(f"{name}_HeadPivot", None)
    head.location = Vector((0.0, 0.0, 0.86))
    _link(head, torso)
    _make_rounded_box(f"{name}_HeadSkin", (0.58, 0.54, 0.56), 0.12, 4, skin, (0.0, -0.02, 0.28), head)
    face_obj = _make_face_plane(f"{name}_Face", 0.49, 0.49, face_key, (0.0, -0.295, 0.27), head)

    # Helmet shell wrapping top/sides/back so face stays 100% open & readable!
    _make_rounded_box(f"{name}_HelmTop", (0.72, 0.68, 0.22), 0.08, 4, armor_dark, (0.0, 0.02, 0.56), head)
    _make_rounded_box(f"{name}_HelmBack", (0.72, 0.26, 0.64), 0.08, 4, armor_dark, (0.0, 0.24, 0.30), head)
    _make_rounded_box(f"{name}_HelmSideL", (0.14, 0.62, 0.60), 0.05, 3, armor_dark, (-0.33, 0.02, 0.30), head)
    _make_rounded_box(f"{name}_HelmSideR", (0.14, 0.62, 0.60), 0.05, 3, armor_dark, (0.33, 0.02, 0.30), head)
    # Raised gold visor border frame around the face opening
    _make_rounded_box(f"{name}_VisorTop", (0.76, 0.14, 0.10), 0.04, 3, armor_gold, (0.0, -0.27, 0.56), head)
    _make_rounded_box(f"{name}_VisorL", (0.09, 0.12, 0.58), 0.03, 3, armor_gold, (-0.34, -0.25, 0.28), head)
    _make_rounded_box(f"{name}_VisorR", (0.09, 0.12, 0.58), 0.03, 3, armor_gold, (0.34, -0.25, 0.28), head)
    # Bouncy feather plume crest on helmet top
    _make_cylinder(f"{name}_PlumeBase", 0.09, 0.10, verts=16, mat=armor_gold, location=(0.0, 0.0, 0.68), parent=head)
    _make_sphere(f"{name}_Plume1", 0.13, scale=(0.65, 1.35, 1.65), mat=plume_mat, location=(0.0, 0.04, 0.86), rotation_deg=(-18, 0, 0), parent=head)
    _make_sphere(f"{name}_Plume2", 0.11, scale=(0.55, 1.2, 1.4), mat=plume_mat, location=(0.0, 0.17, 0.92), rotation_deg=(-45, 0, 0), parent=head)

    # Arms with oversized golden-rimmed pauldrons!
    arm_l = bpy.data.objects.new(f"{name}_ArmL", None)
    arm_l.location = Vector((-0.60, 0.0, 0.68))
    _link(arm_l, torso)
    _make_sphere(f"{name}_PauldronL", 0.25, scale=(1.1, 1.0, 0.95), mat=armor_dark, location=(-0.03, 0.0, 0.04), parent=arm_l)
    _make_cylinder(f"{name}_PauldronRimL", 0.255, 0.055, verts=20, mat=armor_gold, location=(-0.03, 0.0, -0.05), parent=arm_l)
    _make_rounded_box(f"{name}_ArmMeshL", (0.28, 0.28, 0.56), 0.07, 4, armor_dark, (0.0, 0.0, -0.32), arm_l)
    _make_rounded_box(f"{name}_GauntletL", (0.26, 0.26, 0.20), 0.06, 3, armor_gold, (0.0, 0.0, -0.62), arm_l)

    arm_r = bpy.data.objects.new(f"{name}_ArmR", None)
    arm_r.location = Vector((0.60, 0.0, 0.68))
    _link(arm_r, torso)
    _make_sphere(f"{name}_PauldronR", 0.25, scale=(1.1, 1.0, 0.95), mat=armor_dark, location=(0.03, 0.0, 0.04), parent=arm_r)
    _make_cylinder(f"{name}_PauldronRimR", 0.255, 0.055, verts=20, mat=armor_gold, location=(0.03, 0.0, -0.05), parent=arm_r)
    _make_rounded_box(f"{name}_ArmMeshR", (0.28, 0.28, 0.56), 0.07, 4, armor_dark, (0.0, 0.0, -0.32), arm_r)
    _make_rounded_box(f"{name}_GauntletR", (0.26, 0.26, 0.20), 0.06, 3, armor_gold, (0.0, 0.0, -0.62), arm_r)

    return {
        "root": root,
        "torso": torso,
        "head": head,
        "face": face_obj,
        "arm_l": arm_l,
        "arm_r": arm_r,
        "leg_l": leg_l,
        "leg_r": leg_r,
    }


def build_minion(
    name: str,
    location: tuple[float, float, float],
    rotation_z_deg: float = 0.0,
    face_key: str = "minion_nervous",
    with_spear: bool = True,
    scale: float = 0.84,
) -> dict[str, bpy.types.Object]:
    """Smaller purple-and-gold armored guard minion holding a tall golden spear."""
    rig = build_boss_ironjaw(
        name=name,
        location=location,
        rotation_z_deg=rotation_z_deg,
        face_key=face_key,
        scale=scale,
        include_cape=False,
    )
    if with_spear:
        shaft_mat = make_pbr_material("SpearWood", "rustic_wood", scale=4.0)
        gold = make_stylized_material("SpearGold", (0.96, 0.76, 0.22), roughness=0.2, metallic=0.95)
        pennant_mat = make_stylized_material("SpearPennant", (0.48, 0.14, 0.85), roughness=0.55)
        spear = _make_cylinder(f"{name}_SpearShaft", 0.032, 2.35, verts=12, mat=shaft_mat, location=(0.0, -0.18, -0.25), parent=rig["arm_r"])
        # Spearhead cone
        mesh = bpy.data.meshes.new(f"{name}_SpearTip")
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.09, radius2=0.0, depth=0.36)
        bm.to_mesh(mesh)
        bm.free()
        tip = bpy.data.objects.new(f"{name}_SpearTip", mesh)
        tip.location = Vector((0, 0, 1.32))
        tip.data.materials.append(gold)
        _link(tip, spear)
        _make_rounded_box(f"{name}_Pennant", (0.02, 0.28, 0.42), 0.008, 2, pennant_mat, (0.0, 0.15, 0.88), spear)
        rig["arm_r"].rotation_euler = (math.radians(-38), 0.0, 0.0)
    return rig


def build_baker(
    name: str = "Baker",
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_z_deg: float = 0.0,
    face_key: str = "town_happy",
) -> dict[str, bpy.types.Object]:
    """Friendly medieval market baker with puffy chef toque & tray of golden buns."""
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    root.rotation_euler = (0.0, 0.0, math.radians(rotation_z_deg))
    _link(root)

    skin = make_stylized_material("Baker_Skin", (0.76, 0.54, 0.39), roughness=0.46, subsurface=0.18)
    shirt = make_pbr_material("Baker_Shirt", "knit_fabric", tint=(0.92, 0.88, 0.80), scale=12.0, normal_strength=0.7)
    apron = make_stylized_material("Baker_Apron", (0.96, 0.94, 0.90), roughness=0.65)
    pants = make_stylized_material("Baker_Pants", (0.24, 0.22, 0.26), roughness=0.7)
    wood = make_pbr_material("Baker_TrayWood", "rustic_wood", scale=5.0)
    bun = make_stylized_material("Baker_Bun", (0.88, 0.56, 0.20), roughness=0.38, coat=0.2)

    _make_rounded_box(f"{name}_LegL", (0.28, 0.29, 0.74), 0.07, 4, pants, (-0.17, 0.0, 0.37), root)
    _make_rounded_box(f"{name}_LegR", (0.28, 0.29, 0.74), 0.07, 4, pants, (0.17, 0.0, 0.37), root)

    torso = bpy.data.objects.new(f"{name}_TorsoPivot", None)
    torso.location = Vector((0.0, 0.0, 0.74))
    _link(torso, root)
    _make_rounded_box(f"{name}_Torso", (0.76, 0.46, 0.76), 0.11, 4, shirt, (0.0, 0.0, 0.38), torso)
    _make_rounded_box(f"{name}_ApronMesh", (0.58, 0.06, 0.78), 0.025, 3, apron, (0.0, -0.23, 0.28), torso)

    head = bpy.data.objects.new(f"{name}_HeadPivot", None)
    head.location = Vector((0.0, 0.0, 0.78))
    _link(head, torso)
    _make_roblox_head(f"{name}_HeadMesh", radius=0.295, height=0.56, mat=skin, location=(0.0, 0.0, 0.27), parent=head)
    face_obj = _make_face_plane(f"{name}_Face", 0.46, 0.46, face_key, (0.0, -0.302, 0.25), head)

    # Poofy Chef Toque hat
    _make_cylinder(f"{name}_HatBand", 0.31, 0.22, verts=20, mat=apron, location=(0.0, 0.0, 0.58), parent=head)
    for dx, dy, dz, r in ((0.0, 0.0, 0.78, 0.24), (-0.16, 0.0, 0.74, 0.18), (0.16, 0.0, 0.74, 0.18), (0.0, -0.14, 0.73, 0.18), (0.0, 0.14, 0.73, 0.18)):
        _make_sphere(f"{name}_HatPuff", r, mat=apron, location=(dx, dy, dz), parent=head, segments=16)

    # Arms holding wooden bread tray
    arm_l = bpy.data.objects.new(f"{name}_ArmL", None)
    arm_l.location = Vector((-0.51, 0.0, 0.62))
    arm_l.rotation_euler = (math.radians(-68), 0.0, math.radians(16))
    _link(arm_l, torso)
    _make_rounded_box(f"{name}_SleeveL", (0.24, 0.25, 0.54), 0.07, 4, shirt, (0.0, 0.0, -0.25), arm_l)
    _make_rounded_box(f"{name}_HandL", (0.19, 0.19, 0.17), 0.06, 3, skin, (0.0, 0.0, -0.56), arm_l)

    arm_r = bpy.data.objects.new(f"{name}_ArmR", None)
    arm_r.location = Vector((0.51, 0.0, 0.62))
    arm_r.rotation_euler = (math.radians(-68), 0.0, math.radians(-16))
    _link(arm_r, torso)
    _make_rounded_box(f"{name}_SleeveR", (0.24, 0.25, 0.54), 0.07, 4, shirt, (0.0, 0.0, -0.25), arm_r)
    _make_rounded_box(f"{name}_HandR", (0.19, 0.19, 0.17), 0.06, 3, skin, (0.0, 0.0, -0.56), arm_r)

    # Wooden bread tray + 5 golden baked buns
    tray = _make_rounded_box(f"{name}_Tray", (0.92, 0.52, 0.07), 0.02, 3, wood, (0.0, -0.62, 0.42), torso)
    for bx, by in ((-0.26, -0.09), (0.0, -0.10), (0.26, -0.09), (-0.14, 0.10), (0.15, 0.10)):
        _make_sphere(f"{name}_Bun", 0.11, scale=(1.1, 0.95, 0.72), mat=bun, location=(bx, by, 0.08), parent=tray, segments=14)

    return {"root": root, "torso": torso, "head": head, "face": face_obj, "arm_l": arm_l, "arm_r": arm_r}


def build_penguin(
    name: str,
    location: tuple[float, float, float],
    rotation_z_deg: float = 0.0,
    scale: float = 1.0,
    hero_face: bool = False,
) -> bpy.types.Object:
    """Plump cute stylized penguin (foreground hero gets `penguin_grumpy` face decal)."""
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    root.rotation_euler = (0.0, 0.0, math.radians(rotation_z_deg))
    root.scale = (scale, scale, scale)
    _link(root)

    dark_slate = make_stylized_material("Penguin_Slate", (0.16, 0.20, 0.26), roughness=0.72)
    belly_white = make_stylized_material("Penguin_White", (0.94, 0.96, 0.99), roughness=0.75)
    beak_orange = make_stylized_material("Penguin_Orange", (0.96, 0.54, 0.10), roughness=0.35, coat=0.25)

    _make_sphere(f"{name}_Body", 0.34, scale=(0.95, 0.88, 1.25), mat=dark_slate, location=(0.0, 0.0, 0.44), parent=root, segments=20)
    _make_sphere(f"{name}_Belly", 0.27, scale=(0.88, 0.65, 1.12), mat=belly_white, location=(0.0, -0.15, 0.40), parent=root, segments=16)
    _make_sphere(f"{name}_Head", 0.26, scale=(1.02, 0.96, 0.96), mat=dark_slate, location=(0.0, -0.02, 0.90), parent=root, segments=20)
    _make_sphere(f"{name}_FacePatch", 0.22, scale=(0.95, 0.65, 0.86), mat=belly_white, location=(0.0, -0.12, 0.88), parent=root, segments=16)
    # Cute flippers & orange feet + beak
    _make_sphere(f"{name}_WingL", 0.14, scale=(0.45, 0.8, 2.2), mat=dark_slate, location=(-0.33, 0.0, 0.46), rotation_deg=(0, 18, 0), parent=root, segments=12)
    _make_sphere(f"{name}_WingR", 0.14, scale=(0.45, 0.8, 2.2), mat=dark_slate, location=(0.33, 0.0, 0.46), rotation_deg=(0, -18, 0), parent=root, segments=12)
    _make_rounded_box(f"{name}_FootL", (0.14, 0.22, 0.07), 0.03, 2, beak_orange, (-0.12, -0.08, 0.035), root)
    _make_rounded_box(f"{name}_FootR", (0.14, 0.22, 0.07), 0.03, 2, beak_orange, (0.12, -0.08, 0.035), root)

    # Orange 3D cone beak pointing OUTWARD toward -Y (tip toward camera, slightly angled down!)
    bm_beak = bmesh.new()
    bmesh.ops.create_cone(bm_beak, cap_ends=True, segments=14, radius1=0.072, radius2=0.008, depth=0.18)
    m_beak = bpy.data.meshes.new(f"{name}_Beak")
    bm_beak.to_mesh(m_beak)
    bm_beak.free()
    for p in m_beak.polygons:
        p.use_smooth = True
    beak = bpy.data.objects.new(f"{name}_Beak", m_beak)
    beak.location = Vector((0.0, -0.31, 0.82))
    beak.rotation_euler = (math.radians(102), 0.0, 0.0)
    beak.data.materials.append(beak_orange)
    _link(beak, root)

    if hero_face:
        _make_face_plane(f"{name}_GrumpyEyes", 0.34, 0.34, "penguin_grumpy", (0.0, -0.275, 0.93), root)
    else:
        eye_mat = make_stylized_material("Penguin_DotEye", (0.04, 0.04, 0.06), roughness=0.15)
        _make_sphere(f"{name}_EyeL", 0.032, mat=eye_mat, location=(-0.09, -0.24, 0.93), parent=root, segments=10)
        _make_sphere(f"{name}_EyeR", 0.032, mat=eye_mat, location=(0.09, -0.24, 0.93), parent=root, segments=10)
    return root
