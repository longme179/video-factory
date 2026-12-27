"""
100% Original Hybrid Pop-Mart Vinyl-Toy & Astro-Bot Character Rigs
for Cloud IT Academy (`cloud01_3am_boba`).
Zero Roblox boxes — pure soft spherical/capsule designer-toy proportions!

Coordinate convention:
  - Characters face `-Y` (camera sits at `-Y` looking `+Y`)
  - Feet rest at `Z = 0.0`
"""

from __future__ import annotations

import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

from vf_pipeline.cinematic3d.materials import (
    load_image,
    make_pbr_material,
    make_stylized_material,
)

REPO_ROOT = Path(__file__).resolve().parents[5]
TEX_DIR = REPO_ROOT / "assets" / "cloud_academy" / "textures"


def _link(obj: bpy.types.Object, parent: bpy.types.Object | None = None) -> bpy.types.Object:
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _sphere(
    name: str,
    radius: float,
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
    mat: bpy.types.Material | None = None,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
    segments: int = 32,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=max(16, segments // 2), radius=radius)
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


def _capsule(
    name: str,
    radius_bottom: float,
    radius_top: float,
    length: float,
    mat: bpy.types.Material | None = None,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
    segments: int = 28,
) -> bpy.types.Object:
    """Smooth rounded capsule / tapered vinyl-toy torso or limb."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius_bottom,
        radius2=radius_top,
        depth=length,
    )
    cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 0.001]
    bmesh.ops.bevel(
        bm,
        geom=cap_edges,
        offset=min(radius_bottom, radius_top, length * 0.42) * 0.62,
        segments=6,
        affect="EDGES",
        clamp_overlap=True,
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


def _torus(
    name: str,
    major_r: float,
    minor_r: float,
    mat: bpy.types.Material,
    location: tuple[float, float, float],
    rotation_deg: tuple[float, float, float] = (0, 0, 0),
    scale: tuple[float, float, float] = (1, 1, 1),
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_r,
        minor_radius=minor_r,
        major_segments=32,
        minor_segments=14,
        location=location,
        rotation=tuple(math.radians(a) for a in rotation_deg),
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = Vector(scale)
    for p in obj.data.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def make_cloud_decal_material(
    filename: str,
    emissive: bool = False,
    emission_strength: float = 3.2,
    alpha_blend: bool = True,
) -> bpy.types.Material:
    mat_name = f"CloudDecal_{filename}_{emissive}"
    if mat_name in bpy.data.materials:
        return bpy.data.materials[mat_name]
    mat = bpy.data.materials.new(mat_name)
    if alpha_blend and hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_image(TEX_DIR / filename, colorspace="sRGB")
    tex.extension = "CLIP"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if alpha_blend:
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 0.14 if emissive else 0.22
    if emissive:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.85
    return mat


def _spherical_face_patch(
    name: str,
    radius_x: float,
    radius_y: float,
    radius_z: float,
    span_u: float,
    span_v: float,
    tex_file: str,
    center: tuple[float, float, float],
    parent: bpy.types.Object,
    emissive: bool = False,
    emission_strength: float = 3.2,
) -> bpy.types.Object:
    """Spherical-cap UV patch hugging a round Pop-Mart vinyl head or curved CRT visor seamlessly!"""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    cols, rows = 12, 10
    grid = []
    for r in range(rows + 1):
        v = r / rows
        phi = (v - 0.5) * span_v  # elevation (-span/2 .. +span/2)
        row = []
        for c in range(cols + 1):
            u = c / cols
            theta = (u - 0.5) * span_u  # azimuth around -Y
            x = radius_x * math.cos(phi) * math.sin(theta)
            y = -radius_y * math.cos(phi) * math.cos(theta)
            z = radius_z * math.sin(phi)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)

    uv_l = bm.loops.layers.uv.new("UVMap")
    for r in range(rows):
        for c in range(cols):
            f = bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
            f.smooth = True
            for lp, uv in zip(
                f.loops,
                (
                    (c / cols, r / rows),
                    ((c + 1) / cols, r / rows),
                    ((c + 1) / cols, (r + 1) / rows),
                    (c / cols, (r + 1) / rows),
                ),
            ):
                lp[uv_l].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.data.materials.append(
        make_cloud_decal_material(tex_file, emissive=emissive, emission_strength=emission_strength, alpha_blend=not emissive)
    )
    obj.visible_shadow = False
    return _link(obj, parent)


def build_boba_cup(
    name: str,
    parent: bpy.types.Object,
    location: tuple[float, float, float],
    rotation_deg: tuple[float, float, float] = (0, 0, 0),
    glowing_3am_pearl: bool = True,
) -> bpy.types.Object:
    """Adorable translucent Cloud Boba Cup with a blazing glowing violet 4TB 3AM boba pearl rising up the straw!"""
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    root.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    _link(root, parent)

    milk_tea = make_stylized_material("BobaMilkTea", (0.94, 0.80, 0.66), roughness=0.22, subsurface=0.25, coat=0.75)
    lid_mat = make_stylized_material("BobaLid", (0.96, 0.98, 1.0), roughness=0.14, coat=0.9)
    straw_mat = make_stylized_material("BobaStraw", (0.36, 0.88, 0.78), roughness=0.25, coat=0.6)
    pearl_dark = make_stylized_material("BobaPearlDark", (0.10, 0.06, 0.09), roughness=0.15, coat=0.9)
    pearl_3am = make_stylized_material(
        "BobaPearl3AM",
        (0.86, 0.18, 1.0),
        roughness=0.12,
        emission=(0.84, 0.14, 1.0),
        emission_strength=4.6,
    )

    _capsule(f"{name}_Cup", 0.082, 0.108, 0.24, milk_tea, (0, 0, 0.12), parent=root)
    _sphere(f"{name}_DomeLid", 0.112, (1.0, 1.0, 0.55), lid_mat, (0, 0, 0.245), parent=root, segments=24)
    _torus(f"{name}_Rim", 0.110, 0.012, lid_mat, (0, 0, 0.242), parent=root)
    _capsule(f"{name}_Straw", 0.018, 0.018, 0.30, straw_mat, (0.01, -0.01, 0.36), (6, 4, 0), parent=root)
    # Normal dark pearls peeking near cup base
    for px, py in ((-0.055, -0.055), (0.045, -0.06), (0.0, -0.072)):
        _sphere(f"{name}_P", 0.022, mat=pearl_dark, location=(px, py, 0.045), parent=root, segments=12)
    if glowing_3am_pearl:
        # Giant unmistakable glowing violet-magenta 4TB 3AM pearl rising up the straw!
        _sphere(f"{name}_3AMPearl", 0.036, mat=pearl_3am, location=(0.014, -0.014, 0.42), parent=root, segments=18)
    return root


def build_mochi_intern(
    name: str = "Mochi",
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_z_deg: float = 0.0,
    face_tex: str = "mochi_slurp_glitch.png",
    hold_boba: bool = True,
) -> dict[str, bpy.types.Object]:
    """
    Build MOCHI — 100% original Pop-Mart Vinyl-Toy Intern!
    Soft spherical chibi head, sculpted clay bob hair + ahoge sprout, chunky round glasses,
    pastel-mint oversized hoodie, white chunky sneakers, floating INTERN badge, glowing boba tea!
    """
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    root.rotation_euler = (0.0, 0.0, math.radians(rotation_z_deg))
    _link(root)

    skin = make_stylized_material("Mochi_VinylSkin", (0.98, 0.84, 0.74), roughness=0.34, subsurface=0.28, coat=0.18)
    hair = make_stylized_material("Mochi_ClayHair", (0.22, 0.16, 0.26), roughness=0.32, coat=0.38)
    hoodie = make_pbr_material(
        "Mochi_MintHoodie",
        "knit_fabric",
        tint=(0.44, 0.86, 0.76),
        scale=11.0,
        roughness_scale=1.1,
        normal_strength=0.95,
    )
    hoodie_trim = make_stylized_material("Mochi_CreamTrim", (0.98, 0.96, 0.92), roughness=0.45)
    shorts = make_stylized_material("Mochi_NavyPants", (0.18, 0.22, 0.36), roughness=0.55)
    shoe_white = make_stylized_material("Mochi_SneakerW", (0.97, 0.97, 0.99), roughness=0.26, coat=0.45)
    shoe_coral = make_stylized_material("Mochi_SneakerCoral", (0.98, 0.44, 0.46), roughness=0.32, coat=0.35)
    glasses_gold = make_stylized_material("Mochi_Glasses", (0.95, 0.74, 0.34), roughness=0.18, metallic=0.88)
    lanyard_coral = make_stylized_material("Mochi_Lanyard", (0.98, 0.42, 0.48), roughness=0.42)
    badge_glow = make_stylized_material("Mochi_Badge", (0.96, 0.98, 1.0), roughness=0.2, emission=(0.55, 0.95, 1.0), emission_strength=1.4)

    # Chunky designer chibi legs + oversized sneakers (feet Z=0)
    leg_l = bpy.data.objects.new(f"{name}_LegL", None)
    leg_l.location = Vector((-0.16, 0.0, 0.44))
    _link(leg_l, root)
    _capsule(f"{name}_LegMeshL", 0.11, 0.125, 0.34, shorts, (0, 0, -0.14), parent=leg_l)
    _sphere(f"{name}_ShoeL", 0.16, (0.92, 1.38, 0.68), shoe_white, (0, -0.05, -0.34), parent=leg_l, segments=22)
    _sphere(f"{name}_ShoeSoleL", 0.165, (0.95, 1.42, 0.28), shoe_coral, (0, -0.05, -0.40), parent=leg_l, segments=20)

    leg_r = bpy.data.objects.new(f"{name}_LegR", None)
    leg_r.location = Vector((0.16, 0.0, 0.44))
    _link(leg_r, root)
    _capsule(f"{name}_LegMeshR", 0.11, 0.125, 0.34, shorts, (0, 0, -0.14), parent=leg_r)
    _sphere(f"{name}_ShoeR", 0.16, (0.92, 1.38, 0.68), shoe_white, (0, -0.05, -0.34), parent=leg_r, segments=22)
    _sphere(f"{name}_ShoeSoleR", 0.165, (0.95, 1.42, 0.28), shoe_coral, (0, -0.05, -0.40), parent=leg_r, segments=20)

    # Soft pear-shaped Pop-Mart Hoodie Torso (Z=0.44..1.04)
    torso = bpy.data.objects.new(f"{name}_TorsoPivot", None)
    torso.location = Vector((0.0, 0.0, 0.46))
    _link(torso, root)
    _capsule(f"{name}_HoodieBody", 0.34, 0.26, 0.58, hoodie, (0.0, 0.0, 0.30), parent=torso)
    # Puffy hoodie collar roll + drawstrings + kangaroo pocket
    _torus(f"{name}_HoodCollar", 0.25, 0.085, hoodie, (0.0, 0.02, 0.56), (12, 0, 0), (1.05, 1.0, 0.85), torso)
    _sphere(f"{name}_HoodBack", 0.24, (1.15, 0.72, 0.82), hoodie, (0.0, 0.22, 0.52), parent=torso)
    _capsule(f"{name}_StringL", 0.015, 0.015, 0.22, hoodie_trim, (-0.08, -0.27, 0.42), (10, 0, 6), parent=torso)
    _capsule(f"{name}_StringR", 0.015, 0.015, 0.22, hoodie_trim, (0.08, -0.27, 0.42), (10, 0, -6), parent=torso)
    _sphere(f"{name}_Pocket", 0.20, (1.15, 0.45, 0.55), hoodie, (0.0, -0.27, 0.18), parent=torso, segments=20)
    # Coral INTERN lanyard & glowing ID badge
    _capsule(f"{name}_Badge", 0.085, 0.085, 0.11, badge_glow, (0.0, -0.32, 0.32), (8, 0, 0), parent=torso)
    _capsule(f"{name}_LanL", 0.012, 0.012, 0.24, lanyard_coral, (-0.07, -0.26, 0.45), (16, 0, -24), parent=torso)
    _capsule(f"{name}_LanR", 0.012, 0.012, 0.24, lanyard_coral, (0.07, -0.26, 0.45), (16, 0, 24), parent=torso)

    # Big iconic silky spherical Pop-Mart Head (pivot at Z=0.60 above torso -> head center Z=1.44 world!)
    head = bpy.data.objects.new(f"{name}_HeadPivot", None)
    head.location = Vector((0.0, 0.0, 0.60))
    _link(head, torso)
    rx, ry, rz = 0.46, 0.43, 0.42
    _sphere(f"{name}_HeadMesh", 1.0, (rx, ry, rz), skin, (0.0, 0.0, 0.38), parent=head, segments=40)
    # Cute round little ears
    _sphere(f"{name}_EarL", 0.082, (0.65, 0.85, 1.0), skin, (-0.45, 0.0, 0.34), parent=head)
    _sphere(f"{name}_EarR", 0.082, (0.65, 0.85, 1.0), skin, (0.45, 0.0, 0.34), parent=head)
    # Spherical-cap Pop-Mart Face Decal hugging the front curve seamlessly!
    face = _spherical_face_patch(
        f"{name}_Face",
        rx * 1.012,
        ry * 1.012,
        rz * 1.012,
        span_u=math.radians(96),
        span_v=math.radians(82),
        tex_file=face_tex,
        center=(0.0, 0.0, 0.36),
        parent=head,
    )

    # Sculpted glossy clay Pop-Mart bob hair + bangs + cute ahoge sprout!
    _sphere(f"{name}_HairCap", 0.465, (1.06, 1.02, 0.96), hair, (0.0, 0.05, 0.45), parent=head, segments=36)
    bangs = [
        ((-0.26, -0.32, 0.60), (0.19, 0.16, 0.14), (18, -28, 22)),
        ((-0.08, -0.37, 0.64), (0.22, 0.16, 0.14), (24, -12, 8)),
        ((0.12, -0.36, 0.63), (0.21, 0.16, 0.14), (22, 14, -12)),
        ((0.28, -0.30, 0.58), (0.18, 0.16, 0.14), (16, 30, -24)),
        # Soft puffy bob side cheeks
        ((-0.42, 0.02, 0.38), (0.15, 0.24, 0.30), (0, 10, 6)),
        ((0.42, 0.02, 0.38), (0.15, 0.24, 0.30), (0, -10, -6)),
    ]
    for i, (loc, scl, rot) in enumerate(bangs):
        _sphere(f"{name}_Bang_{i}", 1.0, scl, hair, loc, rot, parent=head, segments=20)
    # Iconic cute little ahoge hair sprout on crown!
    _capsule(f"{name}_Ahoge", 0.036, 0.012, 0.22, hair, (0.02, -0.02, 0.94), (-18, 22, 0), parent=head)

    # Oversized chunky gold round nerd glasses!
    _torus(f"{name}_GlassL", 0.135, 0.018, glasses_gold, (-0.155, -0.435, 0.39), (90, 0, 12), parent=head)
    _torus(f"{name}_GlassR", 0.135, 0.018, glasses_gold, (0.155, -0.435, 0.39), (90, 0, -12), parent=head)
    _capsule(f"{name}_GlassBridge", 0.014, 0.014, 0.07, glasses_gold, (0.0, -0.455, 0.40), (0, 90, 0), parent=head)

    # Soft rounded raglan chibi arms + plump hands
    arm_l = bpy.data.objects.new(f"{name}_ArmL", None)
    arm_l.location = Vector((-0.31, 0.0, 0.48))
    _link(arm_l, torso)
    _capsule(f"{name}_ArmMeshL", 0.088, 0.105, 0.36, hoodie, (0, 0, -0.16), parent=arm_l)
    _sphere(f"{name}_HandL", 0.082, mat=skin, location=(0, 0, -0.37), parent=arm_l, segments=18)

    arm_r = bpy.data.objects.new(f"{name}_ArmR", None)
    arm_r.location = Vector((0.31, 0.0, 0.48))
    _link(arm_r, torso)
    _capsule(f"{name}_ArmMeshR", 0.088, 0.105, 0.36, hoodie, (0, 0, -0.16), parent=arm_r)
    _sphere(f"{name}_HandR", 0.082, mat=skin, location=(0, 0, -0.37), parent=arm_r, segments=18)

    boba = None
    if hold_boba:
        # Both cute hands holding the glowing boba cup right up near Mochi's shocked mouth!
        arm_l.rotation_euler = (math.radians(-68), math.radians(12), math.radians(32))
        arm_r.rotation_euler = (math.radians(-68), math.radians(-12), math.radians(-32))
        boba = build_boba_cup(f"{name}_Boba", torso, (0.0, -0.42, 0.34), (10, 0, 0), glowing_3am_pearl=True)

    return {"root": root, "torso": torso, "head": head, "face": face, "arm_l": arm_l, "arm_r": arm_r, "leg_l": leg_l, "leg_r": leg_r, "boba": boba}


def build_chief_patch(
    name: str = "ChiefPatch",
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    face_tex: str = "boss_furious.png",
) -> dict[str, bpy.types.Object]:
    """Build CHIEF PATCH — Vinyl-Toy Senior IT Director (ivory shirt, coral tie, rectangular glasses)."""
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    root.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    _link(root)

    skin = make_stylized_material("Patch_Skin", (0.95, 0.80, 0.68), roughness=0.36, subsurface=0.22, coat=0.15)
    hair = make_stylized_material("Patch_Hair", (0.34, 0.38, 0.48), roughness=0.35, coat=0.25)
    shirt = make_stylized_material("Patch_Shirt", (0.97, 0.96, 0.94), roughness=0.52)
    tie = make_stylized_material("Patch_Tie", (0.96, 0.24, 0.32), roughness=0.35, coat=0.2)
    slacks = make_stylized_material("Patch_Slacks", (0.16, 0.20, 0.32), roughness=0.58)
    shoe = make_stylized_material("Patch_Shoe", (0.12, 0.10, 0.14), roughness=0.24, coat=0.55)
    frame_dark = make_stylized_material("Patch_Glasses", (0.10, 0.10, 0.16), roughness=0.2, coat=0.6)

    leg_l = _capsule(f"{name}_LegL", 0.11, 0.13, 0.48, slacks, (-0.16, 0, 0.28), parent=root)
    leg_r = _capsule(f"{name}_LegR", 0.11, 0.13, 0.48, slacks, (0.16, 0, 0.28), parent=root)
    _sphere(f"{name}_ShoeL", 0.15, (0.88, 1.35, 0.58), shoe, (0, -0.05, -0.24), parent=leg_l)
    _sphere(f"{name}_ShoeR", 0.15, (0.88, 1.35, 0.58), shoe, (0, -0.05, -0.24), parent=leg_r)

    torso = bpy.data.objects.new(f"{name}_Torso", None)
    torso.location = Vector((0, 0, 0.52))
    _link(torso, root)
    _capsule(f"{name}_ShirtBody", 0.32, 0.30, 0.66, shirt, (0, 0, 0.34), parent=torso)
    # Iconic flying coral-red necktie!
    _capsule(f"{name}_TieKnot", 0.055, 0.065, 0.08, tie, (0, -0.31, 0.58), parent=torso)
    _capsule(f"{name}_TieBlade", 0.075, 0.035, 0.44, tie, (0, -0.33, 0.34), (16, 0, 0), parent=torso)

    head = bpy.data.objects.new(f"{name}_Head", None)
    head.location = Vector((0, 0, 0.68))
    _link(head, torso)
    rx, ry, rz = 0.43, 0.41, 0.44
    _sphere(f"{name}_HeadMesh", 1.0, (rx, ry, rz), skin, (0, 0, 0.40), parent=head, segments=36)
    _sphere(f"{name}_EarL", 0.075, (0.65, 0.85, 1.0), skin, (-0.43, 0, 0.37), parent=head)
    _sphere(f"{name}_EarR", 0.075, (0.65, 0.85, 1.0), skin, (0.43, 0, 0.37), parent=head)
    face = _spherical_face_patch(f"{name}_Face", rx * 1.012, ry * 1.012, rz * 1.012, math.radians(94), math.radians(82), face_tex, (0, 0, 0.39), head)

    # Neat parted silver-navy hair swoosh
    _sphere(f"{name}_HairCap", 0.435, (1.04, 1.02, 0.82), hair, (0, 0.05, 0.54), parent=head, segments=30)
    _sphere(f"{name}_HairWave", 0.24, (1.55, 0.92, 0.58), hair, (0.06, -0.24, 0.72), (16, -12, 12), parent=head, segments=22)

    # Thick rectangular horn-rimmed IT boss glasses
    for sx in (-0.155, 0.155):
        _torus(f"{name}_RectG_{sx}", 0.125, 0.020, frame_dark, (sx, -0.415, 0.41), (90, 0, 0), (1.18, 0.82, 1.0), head)
    _capsule(f"{name}_GBridge", 0.016, 0.016, 0.08, frame_dark, (0, -0.425, 0.42), (0, 90, 0), parent=head)

    arm_l = bpy.data.objects.new(f"{name}_ArmL", None)
    arm_l.location = Vector((-0.34, 0, 0.54))
    _link(arm_l, torso)
    _capsule(f"{name}_ArmMeshL", 0.085, 0.10, 0.42, shirt, (0, 0, -0.19), parent=arm_l)
    _sphere(f"{name}_HandL", 0.082, mat=skin, location=(0, 0, -0.43), parent=arm_l)

    arm_r = bpy.data.objects.new(f"{name}_ArmR", None)
    arm_r.location = Vector((0.34, 0, 0.54))
    _link(arm_r, torso)
    _capsule(f"{name}_ArmMeshR", 0.085, 0.10, 0.42, shirt, (0, 0, -0.19), parent=arm_r)
    _sphere(f"{name}_HandR", 0.082, mat=skin, location=(0, 0, -0.43), parent=arm_r)

    return {"root": root, "torso": torso, "head": head, "face": face, "arm_l": arm_l, "arm_r": arm_r, "leg_l": leg_l, "leg_r": leg_r}


def build_server_bot(
    name: str,
    location: tuple[float, float, float],
    rotation_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    screen_tex: str = "bot_404.png",
    scale: float = 1.0,
    accent_color: tuple[float, float, float] = (1.0, 0.24, 0.66),
) -> bpy.types.Object:
    """
    Adorable hovering Astro-Bot meets CRT Server-Bot!
    Glossy pearl-white vinyl capsule + glowing LED visor screen + stubby vinyl ears + thruster halo!
    """
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    root.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    root.scale = (scale, scale, scale)
    _link(root)

    shell_white = make_stylized_material("Bot_PearlWhite", (0.96, 0.97, 1.0), roughness=0.16, coat=0.92)
    shell_mint = make_stylized_material("Bot_PastelMint", (0.52, 0.90, 0.84), roughness=0.22, coat=0.65)
    visor_bezel = make_stylized_material("Bot_Bezel", (0.14, 0.16, 0.24), roughness=0.18, coat=0.8)
    glow = make_stylized_material(f"Bot_Glow_{name}", accent_color, roughness=0.2, emission=accent_color, emission_strength=6.5)

    # Hovering capsule torso + head pod
    _capsule(f"{name}_Body", 0.22, 0.29, 0.44, shell_white, (0, 0, 0.30), parent=root)
    _torus(f"{name}_Collar", 0.26, 0.036, shell_mint, (0, 0, 0.50), parent=root)
    _torus(f"{name}_ThrusterHalo", 0.17, 0.025, glow, (0, 0, 0.04), parent=root)

    # Glossy rounded CRT head shell
    hx, hy, hz = 0.38, 0.34, 0.32
    _sphere(f"{name}_Head", 1.0, (hx, hy, hz), shell_white, (0, 0, 0.82), parent=root, segments=32)
    _torus(f"{name}_Bezel", 0.29, 0.032, visor_bezel, (0, -0.22, 0.82), (90, 0, 0), (1.06, 0.82, 1.0), root)
    # Glowing LED Screen Visor!
    _spherical_face_patch(
        f"{name}_LED",
        hx * 1.01,
        hy * 1.01,
        hz * 1.01,
        span_u=math.radians(82),
        span_v=math.radians(68),
        tex_file=screen_tex,
        center=(0, 0, 0.82),
        parent=root,
        emissive=True,
        emission_strength=3.0,
    )
    # Cute vinyl ear-antennas with glowing tips
    for sx in (-1, 1):
        _capsule(f"{name}_Ear_{sx}", 0.055, 0.035, 0.18, shell_mint, (sx * 0.32, 0.0, 1.08), (0, sx * 22, 0), parent=root)
        _sphere(f"{name}_Tip_{sx}", 0.045, mat=glow, location=(sx * 0.36, 0.0, 1.18), parent=root, segments=14)
        # Floating stubby little hands
        _capsule(f"{name}_Arm_{sx}", 0.065, 0.075, 0.24, shell_white, (sx * 0.36, -0.04, 0.34), (-35, sx * 26, 0), parent=root)
    return root
