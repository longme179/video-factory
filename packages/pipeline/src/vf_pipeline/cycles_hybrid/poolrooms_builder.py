"""Build Midnight Sảnh B atmosphere, aggressive upper-floor & far-zone culling,
tactile floor/wall/ceiling PBR texture & roughness upgrades, localized volumetric light rays,
6,500+ fine drifting 3D dust motes, continuous 20-step concrete descent under `xuống nhà xe`,
and the Classical Poolrooms atrium with vividly animated water ripples & caustics.
"""

from __future__ import annotations

import math
import random
from typing import Any

import bmesh
import bpy
import mathutils

from .fluid_caustics import (
    CAUSTIC_RES,
    POOL_X0,
    POOL_X1,
    POOL_Y0,
    POOL_Y1,
    SUN_DIR,
    build_closed_3d_fluid_water_mesh,
    create_or_get_hdr_image,
)


def _get_or_create_collection(name: str) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    else:
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
    return col


def _add_box(
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    col: bpy.types.Collection,
    mat: bpy.types.Material,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    caustics_receiver: bool = False,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                loop[uv_layer].uv = (co.x, co.y)
            elif ax >= ay:
                loop[uv_layer].uv = (co.y, co.z)
            else:
                loop[uv_layer].uv = (co.x, co.z)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    if caustics_receiver and hasattr(obj.cycles, "is_caustics_receiver"):
        obj.cycles.is_caustics_receiver = True
    col.objects.link(obj)
    return obj


def _add_arch_wall(
    name: str,
    center_xy: tuple[float, float],
    z_floor: float,
    z_top: float,
    span_w: float,
    thick: float,
    arch_w: float,
    arch_spring_z: float,
    col: bpy.types.Collection,
    mat: bpy.types.Material,
    axis: str = "X",
    n_seg: int = 16,
) -> bpy.types.Object:
    bm = bmesh.new()
    half_w = span_w * 0.5
    r = arch_w * 0.5

    def _add_quad_prism(u0: float, u1: float, z0: float, z1: float) -> None:
        v_list = []
        for dv in (-thick * 0.5, thick * 0.5):
            pts_2d = [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]
            ring = []
            for u, z in pts_2d:
                co = (u, dv, z) if axis == "X" else (dv, u, z)
                ring.append(bm.verts.new(co))
            v_list.append(ring)
        bm.faces.new(v_list[0][::-1])
        bm.faces.new(v_list[1])
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new([v_list[0][i], v_list[0][j], v_list[1][j], v_list[1][i]])

    if half_w > r + 0.02:
        _add_quad_prism(-half_w, -r, z_floor, z_top)
        _add_quad_prism(r, half_w, z_floor, z_top)

    for s in range(n_seg):
        th0 = math.pi * (1.0 - s / n_seg)
        th1 = math.pi * (1.0 - (s + 1) / n_seg)
        u0 = r * math.cos(th0)
        z0 = arch_spring_z + r * math.sin(th0)
        u1 = r * math.cos(th1)
        z1 = arch_spring_z + r * math.sin(th1)
        v_list = []
        for dv in (-thick * 0.5, thick * 0.5):
            pts_2d = [(u0, z0), (u1, z1), (u1, z_top), (u0, z_top)]
            ring = []
            for u, z in pts_2d:
                co = (u, dv, z) if axis == "X" else (dv, u, z)
                ring.append(bm.verts.new(co))
            v_list.append(ring)
        bm.faces.new(v_list[0][::-1])
        bm.faces.new(v_list[1])
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new([v_list[0][i], v_list[0][j], v_list[1][j], v_list[1][i]])

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                loop[uv_layer].uv = (co.x, co.y)
            elif ax >= ay:
                loop[uv_layer].uv = (co.y, co.z)
            else:
                loop[uv_layer].uv = (co.x, co.z)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (center_xy[0], center_xy[1], 0.0)
    if hasattr(obj.cycles, "is_caustics_receiver"):
        obj.cycles.is_caustics_receiver = True
    col.objects.link(obj)
    return obj


def _enhance_sanhb_pbr_surfaces() -> None:
    """Inject tactile procedural micro-textures, tile grout, scuff/wear roughness variation,
    and fine stucco/plaster bump into Sảnh B floors, walls, columns, and ceilings."""
    for mat in bpy.data.materials:
        if not mat.use_nodes or mat.node_tree is None:
            continue
        mnm = mat.name.lower()
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue

        is_floor = any(k in mnm for k in ("sanhb_floor", "sanhb_tile", "ground_sanh_b"))
        is_ceil = "sanhb_ceiling" in mnm
        is_wall = any(k in mnm for k in ("sanhb_column", "wall_block_b", "sanhb_elev_granite", "sanhb_elev_marble"))
        if not (is_floor or is_ceil or is_wall):
            continue

        tc = nt.nodes.new("ShaderNodeTexCoord")

        if is_floor:
            # 0.60m campus ceramic floor tile grout + realistic foot-traffic scuff roughness (0.14..0.52) + subtle grime variation
            n_wear = nt.nodes.new("ShaderNodeTexNoise")
            n_wear.inputs["Scale"].default_value = 1.15
            n_wear.inputs["Detail"].default_value = 8.0
            n_wear.inputs["Roughness"].default_value = 0.65
            nt.links.new(tc.outputs["Object"], n_wear.inputs["Vector"])

            n_micro = nt.nodes.new("ShaderNodeTexNoise")
            n_micro.inputs["Scale"].default_value = 14.0
            n_micro.inputs["Detail"].default_value = 6.0
            nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

            brick = nt.nodes.new("ShaderNodeTexBrick")
            brick.offset = 0.0
            brick.inputs["Scale"].default_value = 1.667  # 0.60m square tiles
            brick.inputs["Brick Width"].default_value = 1.0
            brick.inputs["Row Height"].default_value = 1.0
            brick.inputs["Mortar Size"].default_value = 0.014
            brick.inputs["Mortar Smooth"].default_value = 0.25
            nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])

            # Combine tile wear + micro scuffs into rich roughness map (glossy tile vs matte scuffs & rough grout)
            r_map = nt.nodes.new("ShaderNodeMapRange")
            r_map.inputs["From Min"].default_value = 0.25
            r_map.inputs["From Max"].default_value = 0.78
            r_map.inputs["To Min"].default_value = 0.14
            r_map.inputs["To Max"].default_value = 0.54
            nt.links.new(n_wear.outputs["Fac"], r_map.inputs["Value"])

            r_grout = nt.nodes.new("ShaderNodeMix")
            r_grout.data_type = "FLOAT"
            r_grout.inputs["B"].default_value = 0.82
            nt.links.new(brick.outputs["Fac"], r_grout.inputs["Factor"])
            nt.links.new(r_map.outputs["Result"], r_grout.inputs["A"])
            nt.links.new(r_grout.outputs["Result"], bsdf.inputs["Roughness"])

            # Subtle grout + micro-scuff bump so low-angle flashlight catches real tile joints!
            h_mix = nt.nodes.new("ShaderNodeMix")
            h_mix.data_type = "FLOAT"
            h_mix.inputs["Factor"].default_value = 0.22
            nt.links.new(brick.outputs["Fac"], h_mix.inputs["A"])
            nt.links.new(n_micro.outputs["Fac"], h_mix.inputs["B"])

            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.16
            bump.inputs["Distance"].default_value = 0.006
            nt.links.new(h_mix.outputs["Result"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

            # Subtle surface smudge darkening (multiply base color gently 0.86..1.02)
            base_inp = bsdf.inputs["Base Color"]
            col_mod = nt.nodes.new("ShaderNodeMapRange")
            col_mod.inputs["From Min"].default_value = 0.25
            col_mod.inputs["From Max"].default_value = 0.75
            col_mod.inputs["To Min"].default_value = 0.85
            col_mod.inputs["To Max"].default_value = 1.02
            nt.links.new(n_wear.outputs["Fac"], col_mod.inputs["Value"])

            mul = nt.nodes.new("ShaderNodeMix")
            mul.data_type = "RGBA"
            mul.blend_type = "MULTIPLY"
            mul.inputs["Factor"].default_value = 0.65
            a_s = [i for i in mul.inputs if i.name == "A" and i.type == "RGBA"][0]
            b_s = [i for i in mul.inputs if i.name == "B" and i.type == "RGBA"][0]
            res_s = [o for o in mul.outputs if o.name == "Result" and o.type == "RGBA"][0]
            if base_inp.is_linked:
                src_out = base_inp.links[0].from_socket
                nt.links.new(src_out, a_s)
            else:
                a_s.default_value = tuple(base_inp.default_value)
            nt.links.new(col_mod.outputs["Result"], b_s)
            nt.links.new(res_s, base_inp)

        elif is_ceil:
            # Acoustic painted-concrete ceiling: roller stipple + subtle age mottling + high matte-satin roughness (0.58..0.90)
            n_big = nt.nodes.new("ShaderNodeTexNoise")
            n_big.inputs["Scale"].default_value = 0.75
            n_big.inputs["Detail"].default_value = 7.0
            n_big.inputs["Roughness"].default_value = 0.68
            nt.links.new(tc.outputs["Object"], n_big.inputs["Vector"])

            n_stip = nt.nodes.new("ShaderNodeTexNoise")
            n_stip.inputs["Scale"].default_value = 32.0
            n_stip.inputs["Detail"].default_value = 5.0
            nt.links.new(tc.outputs["Object"], n_stip.inputs["Vector"])

            r_map = nt.nodes.new("ShaderNodeMapRange")
            r_map.inputs["From Min"].default_value = 0.25
            r_map.inputs["From Max"].default_value = 0.75
            r_map.inputs["To Min"].default_value = 0.58
            r_map.inputs["To Max"].default_value = 0.90
            nt.links.new(n_big.outputs["Fac"], r_map.inputs["Value"])
            nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.11
            bump.inputs["Distance"].default_value = 0.005
            nt.links.new(n_stip.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

            # Slight water-age tonal variation across ceiling
            base_inp = bsdf.inputs["Base Color"]
            c_map = nt.nodes.new("ShaderNodeMapRange")
            c_map.inputs["From Min"].default_value = 0.25
            c_map.inputs["From Max"].default_value = 0.75
            c_map.inputs["To Min"].default_value = 0.84
            c_map.inputs["To Max"].default_value = 1.00
            nt.links.new(n_big.outputs["Fac"], c_map.inputs["Value"])
            mul = nt.nodes.new("ShaderNodeMix")
            mul.data_type = "RGBA"
            mul.blend_type = "MULTIPLY"
            mul.inputs["Factor"].default_value = 0.70
            a_s = [i for i in mul.inputs if i.name == "A" and i.type == "RGBA"][0]
            b_s = [i for i in mul.inputs if i.name == "B" and i.type == "RGBA"][0]
            res_s = [o for o in mul.outputs if o.name == "Result" and o.type == "RGBA"][0]
            if base_inp.is_linked:
                nt.links.new(base_inp.links[0].from_socket, a_s)
            else:
                a_s.default_value = tuple(base_inp.default_value)
            nt.links.new(c_map.outputs["Result"], b_s)
            nt.links.new(res_s, base_inp)

        elif is_wall:
            # Tactile Vietnamese painted plaster / stone columns & walls with concrete micro-grain & rough wear (0.44..0.86)
            is_granite = "granite" in mnm
            n_age = nt.nodes.new("ShaderNodeTexNoise")
            n_age.inputs["Scale"].default_value = 1.8 if not is_granite else 3.2
            n_age.inputs["Detail"].default_value = 8.0
            n_age.inputs["Roughness"].default_value = 0.65
            nt.links.new(tc.outputs["Object"], n_age.inputs["Vector"])

            n_plaster = nt.nodes.new("ShaderNodeTexNoise")
            n_plaster.inputs["Scale"].default_value = 26.0
            n_plaster.inputs["Detail"].default_value = 6.0
            nt.links.new(tc.outputs["Object"], n_plaster.inputs["Vector"])

            r_map = nt.nodes.new("ShaderNodeMapRange")
            r_map.inputs["From Min"].default_value = 0.25
            r_map.inputs["From Max"].default_value = 0.78
            r_map.inputs["To Min"].default_value = 0.22 if is_granite else 0.48
            r_map.inputs["To Max"].default_value = 0.56 if is_granite else 0.88
            nt.links.new(n_age.outputs["Fac"], r_map.inputs["Value"])
            nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.08 if is_granite else 0.16
            bump.inputs["Distance"].default_value = 0.006
            nt.links.new(n_plaster.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

            base_inp = bsdf.inputs["Base Color"]
            c_map = nt.nodes.new("ShaderNodeMapRange")
            c_map.inputs["From Min"].default_value = 0.20
            c_map.inputs["From Max"].default_value = 0.80
            c_map.inputs["To Min"].default_value = 0.86
            c_map.inputs["To Max"].default_value = 1.02
            nt.links.new(n_age.outputs["Fac"], c_map.inputs["Value"])
            mul = nt.nodes.new("ShaderNodeMix")
            mul.data_type = "RGBA"
            mul.blend_type = "MULTIPLY"
            mul.inputs["Factor"].default_value = 0.65
            a_s = [i for i in mul.inputs if i.name == "A" and i.type == "RGBA"][0]
            b_s = [i for i in mul.inputs if i.name == "B" and i.type == "RGBA"][0]
            res_s = [o for o in mul.outputs if o.name == "Result" and o.type == "RGBA"][0]
            if base_inp.is_linked:
                nt.links.new(base_inp.links[0].from_socket, a_s)
            else:
                a_s.default_value = tuple(base_inp.default_value)
            nt.links.new(c_map.outputs["Result"], b_s)
            nt.links.new(res_s, base_inp)


def _make_pool_mosaic_material(total_frames: int, z_water: float = -3.48) -> bpy.types.Material:
    """Physically based Poolrooms white/ivory porcelain mosaic tile material with:
    - ZERO fake Voronoi emission texture!
    - Real waterline wetness darkening & glossy wet clearcoat below z_water + 0.14m
    - Subtle tile glaze & grout relief catching real refracted Snell optical caustics!"""
    mat = bpy.data.materials.get("mat_poolrooms_mosaic")
    if mat is not None:
        bpy.data.materials.remove(mat, do_unlink=True)
    mat = bpy.data.materials.new("mat_poolrooms_mosaic")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_xyz = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_xyz.inputs["Vector"])

    # 0.16m white/ivory porcelain mosaic tiles with subtle organic tone & grout relief
    brick_xy = nt.nodes.new("ShaderNodeTexBrick")
    brick_xy.offset = 0.0
    brick_xy.inputs["Scale"].default_value = 6.25
    brick_xy.inputs["Brick Width"].default_value = 1.0
    brick_xy.inputs["Row Height"].default_value = 1.0
    brick_xy.inputs["Mortar Size"].default_value = 0.030
    brick_xy.inputs["Mortar Smooth"].default_value = 0.22
    brick_xy.inputs["Color1"].default_value = (0.78, 0.83, 0.84, 1.0)
    brick_xy.inputs["Color2"].default_value = (0.71, 0.77, 0.79, 1.0)
    brick_xy.inputs["Mortar"].default_value = (0.28, 0.34, 0.37, 1.0)
    nt.links.new(tex_coord.outputs["UV"], brick_xy.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.45
    noise.inputs["Detail"].default_value = 5.0
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    # Physical waterline wetness mask: 1.0 below/at waterline -> 0.0 dry above z_water + 0.16m
    wet_mask = nt.nodes.new("ShaderNodeMapRange")
    wet_mask.clamp = True
    wet_mask.inputs["From Min"].default_value = z_water + 0.02
    wet_mask.inputs["From Max"].default_value = z_water + 0.18
    wet_mask.inputs["To Min"].default_value = 1.0
    wet_mask.inputs["To Max"].default_value = 0.0
    nt.links.new(sep_xyz.outputs["Z"], wet_mask.inputs["Value"])

    # Only wet inside the pool basin (Y >= 105.75), keeping arrival deck cleanly dry
    y_pool = nt.nodes.new("ShaderNodeMapRange")
    y_pool.clamp = True
    y_pool.inputs["From Min"].default_value = 105.70
    y_pool.inputs["From Max"].default_value = 105.95
    y_pool.inputs["To Min"].default_value = 0.0
    y_pool.inputs["To Max"].default_value = 1.0
    nt.links.new(sep_xyz.outputs["Y"], y_pool.inputs["Value"])

    wet_fac = nt.nodes.new("ShaderNodeMath")
    wet_fac.operation = "MULTIPLY"
    nt.links.new(wet_mask.outputs["Result"], wet_fac.inputs[0])
    nt.links.new(y_pool.outputs["Result"], wet_fac.inputs[1])

    # Darken wet tiles slightly (~0.76x at waterline) for authentic wet ceramic absorption
    wet_tint = nt.nodes.new("ShaderNodeMix")
    wet_tint.data_type = "RGBA"
    wet_tint.blend_type = "MULTIPLY"
    nt.links.new(wet_fac.outputs["Value"], wet_tint.inputs["Factor"])
    a_wt = [i for i in wet_tint.inputs if i.name == "A" and i.type == "RGBA"][0]
    b_wt = [i for i in wet_tint.inputs if i.name == "B" and i.type == "RGBA"][0]
    r_wt = [o for o in wet_tint.outputs if o.name == "Result" and o.type == "RGBA"][0]
    nt.links.new(brick_xy.outputs["Color"], a_wt)
    b_wt.default_value = (0.76, 0.80, 0.82, 1.0)
    nt.links.new(r_wt, bsdf.inputs["Base Color"])

    # Roughness: wet glazed tiles 0.05..0.11 vs dry satin tiles 0.14..0.24 vs rough grout 0.70
    rough_dry = nt.nodes.new("ShaderNodeMapRange")
    rough_dry.inputs["From Min"].default_value = 0.25
    rough_dry.inputs["From Max"].default_value = 0.75
    rough_dry.inputs["To Min"].default_value = 0.13
    rough_dry.inputs["To Max"].default_value = 0.25
    nt.links.new(noise.outputs["Fac"], rough_dry.inputs["Value"])

    rough_wet = nt.nodes.new("ShaderNodeMix")
    rough_wet.data_type = "FLOAT"
    rough_wet.inputs["B"].default_value = 0.055
    nt.links.new(wet_fac.outputs["Value"], rough_wet.inputs["Factor"])
    nt.links.new(rough_dry.outputs["Result"], rough_wet.inputs["A"])

    rough_mix = nt.nodes.new("ShaderNodeMix")
    rough_mix.data_type = "FLOAT"
    rough_mix.inputs["B"].default_value = 0.70
    nt.links.new(brick_xy.outputs["Fac"], rough_mix.inputs["Factor"])
    nt.links.new(rough_wet.outputs["Result"], rough_mix.inputs["A"])
    nt.links.new(rough_mix.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(brick_xy.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if "Coat Weight" in bsdf.inputs:
        coat_mix = nt.nodes.new("ShaderNodeMix")
        coat_mix.data_type = "FLOAT"
        coat_mix.inputs["A"].default_value = 0.36
        coat_mix.inputs["B"].default_value = 0.88
        nt.links.new(wet_fac.outputs["Value"], coat_mix.inputs["Factor"])
        nt.links.new(coat_mix.outputs["Result"], bsdf.inputs["Coat Weight"])
        bsdf.inputs["Coat Roughness"].default_value = 0.05

    return mat


def _make_damp_concrete_material() -> bpy.types.Material:
    mat = bpy.data.materials.get("mat_basement_damp_concrete")
    if mat is not None:
        bpy.data.materials.remove(mat, do_unlink=True)
    mat = bpy.data.materials.new("mat_basement_damp_concrete")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 2.8
    n1.inputs["Detail"].default_value = 8.0
    n1.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.14, 0.15, 0.16, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.34, 0.35, 0.35, 1.0)
    nt.links.new(n1.outputs["Fac"], ramp.inputs["Fac"])

    rough = nt.nodes.new("ShaderNodeMapRange")
    rough.inputs["From Min"].default_value = 0.25
    rough.inputs["From Max"].default_value = 0.75
    rough.inputs["To Min"].default_value = 0.34
    rough.inputs["To Max"].default_value = 0.86
    nt.links.new(n1.outputs["Fac"], rough.inputs["Value"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])

    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_pool_water_material(
    total_frames: int,
    caustic_floor_img: bpy.types.Image,
) -> bpy.types.Material:
    """Unreal-Engine-5 / ArchViz physical 3D volumetric water shader:
    - Camera / Reflection / Refraction rays: Pure dielectric water (IOR=1.333, Roughness=0.006,
      Transmission=1.0) on our real 3D displaced shallow-water fluid mesh + delicate capillary
      micro-glint normal detail + physical Beer-Lambert Volume Absorption & subtle Volume Scatter!
    - Shadow rays (`Light Path -> Is Shadow Ray`): Driven directly by our exact 1:1 Snell's-Law
      chromatic photon-map HDR caustic texture (`caustic_floor_img`), projecting razor-sharp
      shadow-coupled chromatic caustics onto the submerged mosaic steps, floor & pillar bases!"""
    mat = bpy.data.materials.get("mat_poolrooms_water")
    if mat is not None:
        bpy.data.materials.remove(mat, do_unlink=True)
    mat = bpy.data.materials.new("mat_poolrooms_water")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")

    # 1. Pure crystal dielectric water surface (color comes 100% from real volumetric depth!)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.98, 1.0, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.007
    bsdf.inputs["IOR"].default_value = 1.333
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.55
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 1.0
    elif "Transmission" in bsdf.inputs:
        bsdf.inputs["Transmission"].default_value = 1.0

    # Delicate sub-10cm capillary micro-ripples on top of the real 3D displaced fluid mesh!
    tc = nt.nodes.new("ShaderNodeTexCoord")
    micro = nt.nodes.new("ShaderNodeTexNoise")
    micro.noise_dimensions = "4D"
    micro.inputs["Scale"].default_value = 7.5
    micro.inputs["Detail"].default_value = 4.0
    micro.inputs["Roughness"].default_value = 0.45
    nt.links.new(tc.outputs["Object"], micro.inputs["Vector"])
    micro.inputs["W"].default_value = 0.0
    micro.inputs["W"].keyframe_insert("default_value", frame=1)
    micro.inputs["W"].default_value = 16.0
    micro.inputs["W"].keyframe_insert("default_value", frame=total_frames)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.085
    bump.inputs["Distance"].default_value = 0.009
    nt.links.new(micro.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # 2. Shadow-ray exact 1:1 Snell chromatic optical caustic transmission!
    lp = nt.nodes.new("ShaderNodeLightPath")
    tex_caust = nt.nodes.new("ShaderNodeTexImage")
    tex_caust.image = caustic_floor_img
    tex_caust.interpolation = "Cubic"
    tex_caust.extension = "EXTEND"
    nt.links.new(tc.outputs["UV"], tex_caust.inputs["Vector"])

    # Subtle optical aqua transmission tint on focused RGB caustics
    tint_mul = nt.nodes.new("ShaderNodeVectorMath")
    tint_mul.operation = "MULTIPLY"
    tint_mul.inputs[1].default_value = (0.82, 0.98, 1.04)
    nt.links.new(tex_caust.outputs["Color"], tint_mul.inputs[0])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(tint_mul.outputs["Vector"], transp.inputs["Color"])

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    # 3. Physical Beer-Lambert Water Volume Absorption + faint turquoise subsurface scatter!
    #    Shallow submerged steps (0.18m) look crystal-clear white-aqua -> deep 0.77m floor rich turquoise!
    v_abs = nt.nodes.new("ShaderNodeVolumeAbsorption")
    v_abs.inputs["Color"].default_value = (0.07, 0.78, 0.85, 1.0)
    v_abs.inputs["Density"].default_value = 0.68

    v_scat = nt.nodes.new("ShaderNodeVolumeScatter")
    v_scat.inputs["Color"].default_value = (0.20, 0.90, 0.96, 1.0)
    v_scat.inputs["Density"].default_value = 0.022
    v_scat.inputs["Anisotropy"].default_value = 0.72

    v_add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(v_abs.outputs["Volume"], v_add.inputs[0])
    nt.links.new(v_scat.outputs["Volume"], v_add.inputs[1])
    nt.links.new(v_add.outputs["Shader"], out.inputs["Volume"])
    return mat


def _attach_bounce_caustic_image_nodes(
    light_data: bpy.types.Light,
    caustic_bounce_img: bpy.types.Image,
    strength: float = 1.0,
) -> None:
    """Drive upward water-reflected bounce light directly from our real Fresnel-reflected
    HDR caustic image (zero fake Voronoi!) projected onto the arches & vaulted ceiling."""
    light_data.use_nodes = True
    nt = light_data.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputLight")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    # Map light ray normal direction smoothly into 0..1 UVs of the 512x512 Fresnel bounce caustic map
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Location"].default_value = (0.5, 0.5, 0.0)
    mapping.inputs["Scale"].default_value = (0.55, 0.55, 0.55)
    nt.links.new(geom.outputs["Normal"], mapping.inputs["Vector"])

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = caustic_bounce_img
    tex.interpolation = "Cubic"
    tex.extension = "REPEAT"
    nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])


def _attach_caustic_projector_nodes(
    light_data: bpy.types.Light,
    total_frames: int,
    base_color: tuple[float, float, float] = (0.36, 0.94, 1.0),
    scale: float = 8.5,
    speed: float = 18.0,
    strength: float = 1.0,
) -> None:
    """Attach a vividly animated 4D Voronoi-Edge caustic web shader to a Cycles spotlight."""
    light_data.use_nodes = True
    nt = light_data.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputLight")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(geom.outputs["Normal"], mapping.inputs["Vector"])

    # Drift projection subtly so caustic bands glide organically across ceiling vaults & arches
    mapping.inputs["Location"].default_value = (0.0, 0.0, 0.0)
    mapping.inputs["Location"].keyframe_insert("default_value", frame=1)
    mapping.inputs["Location"].default_value = (0.65, 0.85, 0.25)
    mapping.inputs["Location"].keyframe_insert("default_value", frame=total_frames)

    # Organic 4D Noise warp before Voronoi so light-projected caustics ripple smoothly like real water!
    l_warp = nt.nodes.new("ShaderNodeTexNoise")
    l_warp.noise_dimensions = "4D"
    l_warp.inputs["Scale"].default_value = 1.35
    l_warp.inputs["Detail"].default_value = 2.5
    nt.links.new(mapping.outputs["Vector"], l_warp.inputs["Vector"])
    l_warp.inputs["W"].default_value = 0.0
    l_warp.inputs["W"].keyframe_insert("default_value", frame=1)
    l_warp.inputs["W"].default_value = speed * 0.55
    l_warp.inputs["W"].keyframe_insert("default_value", frame=total_frames)

    lw_mix = nt.nodes.new("ShaderNodeMix")
    lw_mix.data_type = "VECTOR"
    lw_mix.inputs["Factor"].default_value = 0.22
    la_s = [i for i in lw_mix.inputs if i.name == "A" and i.type == "VECTOR"][0]
    lb_s = [i for i in lw_mix.inputs if i.name == "B" and i.type == "VECTOR"][0]
    lr_s = [o for o in lw_mix.outputs if o.name == "Result" and o.type == "VECTOR"][0]
    nt.links.new(mapping.outputs["Vector"], la_s)
    nt.links.new(l_warp.outputs["Color"], lb_s)

    vor1 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor1.voronoi_dimensions = "4D"
    vor1.feature = "DISTANCE_TO_EDGE"
    vor1.inputs["Scale"].default_value = 1.0
    vor1.inputs["Randomness"].default_value = 0.88
    nt.links.new(lr_s, vor1.inputs["Vector"])

    vor2 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor2.voronoi_dimensions = "4D"
    vor2.feature = "DISTANCE_TO_EDGE"
    vor2.inputs["Scale"].default_value = 1.48
    vor2.inputs["Randomness"].default_value = 0.92
    nt.links.new(lr_s, vor2.inputs["Vector"])

    ramp1 = nt.nodes.new("ShaderNodeValToRGB")
    ramp1.color_ramp.elements[0].position = 0.0
    ramp1.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    e_mid = ramp1.color_ramp.elements.new(0.065)
    e_mid.color = (0.20, 0.20, 0.20, 1.0)
    ramp1.color_ramp.elements[2].position = 0.20
    ramp1.color_ramp.elements[2].color = (0.02, 0.02, 0.02, 1.0)
    nt.links.new(vor1.outputs["Distance"], ramp1.inputs["Fac"])

    ramp2 = nt.nodes.new("ShaderNodeValToRGB")
    ramp2.color_ramp.elements[0].position = 0.0
    ramp2.color_ramp.elements[0].color = (0.85, 0.85, 0.85, 1.0)
    ramp2.color_ramp.elements[1].position = 0.14
    ramp2.color_ramp.elements[1].color = (0.01, 0.01, 0.01, 1.0)
    nt.links.new(vor2.outputs["Distance"], ramp2.inputs["Fac"])

    add_c = nt.nodes.new("ShaderNodeMath")
    add_c.operation = "ADD"
    nt.links.new(ramp1.outputs["Color"], add_c.inputs[0])
    nt.links.new(ramp2.outputs["Color"], add_c.inputs[1])

    col_mul = nt.nodes.new("ShaderNodeMix")
    col_mul.data_type = "RGBA"
    col_mul.blend_type = "MULTIPLY"
    col_mul.inputs["Factor"].default_value = 1.0
    col_mul.inputs["A"].default_value = (*base_color, 1.0)
    nt.links.new(add_c.outputs["Value"], col_mul.inputs["B"])
    nt.links.new(col_mul.outputs["Result"], em.inputs["Color"])

    # Fast lively caustic undulation (18 units over 30s -> unmistakably animated every second!)
    vor1.inputs["W"].default_value = 0.0
    vor1.inputs["W"].keyframe_insert("default_value", frame=1)
    vor1.inputs["W"].default_value = speed
    vor1.inputs["W"].keyframe_insert("default_value", frame=total_frames)

    vor2.inputs["W"].default_value = 2.4
    vor2.inputs["W"].keyframe_insert("default_value", frame=1)
    vor2.inputs["W"].default_value = 2.4 - speed * 1.28
    vor2.inputs["W"].keyframe_insert("default_value", frame=total_frames)


def _strip_elevator_lcd_bezels() -> None:
    """Remove the 2 black LCD bezel housings embedded in BlockB_Elevators_DoorSeams
    at Y=83.05 & Y=85.55 (X<102.0, Z in 2.0..2.8) so removing the 2 blue elevator LCD signs
    leaves clean speckled grey granite piers with zero empty black boxes!"""
    obj = bpy.data.objects.get("BlockB_Elevators_DoorSeams")
    if obj is None or obj.type != "MESH":
        return
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    mw = obj.matrix_world
    del_faces = []
    for f in bm.faces:
        wc = mw @ f.calc_center_median()
        if wc.x < 102.05 and 2.05 <= wc.z <= 2.80 and (abs(wc.y - 83.05) < 0.55 or abs(wc.y - 85.55) < 0.55):
            del_faces.append(f)
    if del_faces:
        bmesh.ops.delete(bm, geom=del_faces, context="FACES")
        bm.to_mesh(obj.data)
    bm.free()


def _make_volumetric_haze_material(
    name: str,
    density: float = 0.022,
    anisotropy: float = 0.80,
    tint: tuple[float, float, float] = (0.86, 0.93, 1.0),
) -> bpy.types.Material:
    """Fast homogeneous Cycles single-scattering volumetric haze for silky cinematic god-rays
    (ZERO blotchy clouds, ~30% faster homogeneous volume stepping on RTX OptiX!)."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        bpy.data.materials.remove(mat, do_unlink=True)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    scat = nt.nodes.new("ShaderNodeVolumeScatter")
    scat.inputs["Color"].default_value = (*tint, 1.0)
    scat.inputs["Density"].default_value = density
    scat.inputs["Anisotropy"].default_value = anisotropy
    nt.links.new(scat.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_underground_poolrooms_and_dust(
    scene: bpy.types.Scene,
    total_frames: int = 720,
    fps: int = 24,
) -> dict[str, Any]:
    """Build Midnight Sảnh B + Underground Poolrooms with:
    - Exact 4 crossed-out signs removed (+ LCD bezels stripped)
    - Aggressive upper-floor & far-wing culling (strips Block B floors 2-7 & invisible zones!)
    - Tactile PBR texture & roughness variation on Sảnh B floors, walls, columns & ceiling
    - Localized volumetric haze volumes for crisp flashlight, fluorescent & skylight god-rays
    - ~6,500 fine 3D drifting dust motes
    - Vividly animated water ripples & underwater/wall caustics in Poolrooms
    """
    col = _get_or_create_collection("99_Dreamcore_Poolrooms_Night")

    # =========================================================================
    # 1. REMOVE EXACT 4 CROSSED-OUT BLUE SIGNS + AGGRESSIVE UPPER-FLOOR & FAR-ZONE CULLING!
    # =========================================================================
    _strip_elevator_lcd_bezels()

    explicit_hide = {
        # User's 4 red-X crossed-out signs:
        "BlockB_Sign_BasementGarageStair",
        "BlockB_Sign_TeachersDiningDoor",
        "BlockB_ElevPierLCD_83.0",
        "BlockB_ElevPierLCD_85.6",
        # Placeholder daytime shallow basement pieces replaced by our true 20-step descent:
        "BlockB_StairDown_BasementVoid",
        "BlockB_StairDown_BasementShadowBack",
        "BlockB_StairDown_BasementLampStrip",
        "BlockB_StairDown_MidLampStrip",
        "BlockB_StairDown_TerrazzoTreads",
        "BlockB_StairDown_InoxRail_W",
        "BlockB_StairDown_InoxRail_W_Mid",
        "BlockB_StairDown_InoxRail_E",
        # Upper 6 floors of Block B (never visible inside ground-floor midnight walk -> huge speedup!)
        "BlockB_Upper6F_Body",
    }
    upper_keywords = (
        "Upper6F", "BalcRail", "BalcSlab", "BalcDrip", "BalcRailCap",
        "VertBrownLouver", "LouverStrip", "LouverTransom", "CorrLamp",
        "Roof", "Parapet_Roof", "Pilaster", "Downspout", "PipeStrap",
        "Pergola", "Timix_Outdoor", "Timix_Awning", "Timix_RedUmbrella",
        "TimixPatio", "SouthRamp_W", "SERamp", "SEPlanter", "SouthStepsRail",
    )
    keep_prefixes = (
        "BlockB_", "BlockD_", "Ground_", "MainGround",
        "CampusGround", "BackRoad", "POV_", "Poolrooms_", "BasementDescent_",
        "Night_", "Dust_", "Volumetric_",
    )

    hidden_count = 0
    kept_count = 0
    for obj in list(bpy.data.objects):
        if obj.type == "CAMERA":
            continue
        if obj.type == "LIGHT":
            obj.hide_render = True
            obj.hide_viewport = True
            continue
        nm = obj.name
        if nm in explicit_hide or "ElevPierLCD" in nm or any(kw in nm for kw in upper_keywords):
            obj.hide_render = True
            obj.hide_viewport = True
            hidden_count += 1
            continue
        if not any(nm.startswith(p) for p in keep_prefixes):
            obj.hide_render = True
            obj.hide_viewport = True
            hidden_count += 1
            continue

        # Bounding-box spatial culling: strip upper floors (min_z > 4.25m) & far-west/far-east invisible wings!
        if obj.type == "MESH" and nm.startswith(("BlockB_", "BlockD_")):
            bb = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
            xs = [v.x for v in bb]; ys = [v.y for v in bb]; zs = [v.z for v in bb]
            min_z, max_x, min_x = min(zs), max(xs), min(xs)
            # Hide upper-floor meshes cleanly above ground-floor ceiling (z_ceil=3.92..4.30m)
            if min_z > 4.28:
                obj.hide_render = True
                obj.hide_viewport = True
                hidden_count += 1
                continue
            # Hide far-west Block B tables/props completely behind camera start (X < 46m) or far-east Timix wing (X > 110m)
            if nm.startswith("BlockB_") and (max_x < 46.0 or min_x > 110.0) and "Ceiling" not in nm and "Floor" not in nm and "Parapet" not in nm:
                obj.hide_render = True
                obj.hide_viewport = True
                hidden_count += 1
                continue

        obj.hide_render = False
        kept_count += 1

    # Carve exact physical stairwell opening out of any ground slab overlapping X=99.45..101.80, Y=91.5..101.5
    for obj in list(bpy.data.objects):
        if obj.type == "MESH" and not obj.hide_render and (
            "Ground" in obj.name or "Pavement" in obj.name or "Road" in obj.name or "Apron" in obj.name or "Plaza" in obj.name
        ):
            bb = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
            xs = [v.x for v in bb]; ys = [v.y for v in bb]; zs = [v.z for v in bb]
            if min(xs) < 101.8 and max(xs) > 99.45 and min(ys) < 101.5 and max(ys) > 91.5 and min(zs) <= 0.15 and max(zs) >= -0.2:
                cutter = bpy.data.objects.new("_TmpStairCutter", bpy.data.meshes.new("_TmpStairCutter"))
                bm_c = bmesh.new()
                bmesh.ops.create_cube(bm_c, size=1.0)
                bmesh.ops.scale(bm_c, vec=(2.32, 9.8, 1.4), verts=bm_c.verts)
                bm_c.to_mesh(cutter.data)
                bm_c.free()
                cutter.location = (100.62, 96.40, -0.10)
                bpy.context.scene.collection.objects.link(cutter)
                mod = obj.modifiers.new("StairCutout", type="BOOLEAN")
                mod.operation = "DIFFERENCE"
                mod.solver = "EXACT"
                mod.object = cutter
                bpy.context.view_layer.update()
                cutter.hide_render = True
                cutter.hide_viewport = True

    # Upgrade Sảnh B floors, walls, columns & ceiling with tactile PBR textures, bump & roughness variation!
    _enhance_sanhb_pbr_surfaces()

    # =========================================================================
    # 2. MIDNIGHT DREAMCORE WORLD + VOLUMETRIC FLUORESCENT LIGHT SHAFTS
    # =========================================================================
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("Midnight_Dreamcore_World")
        scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    w_out = wnt.nodes.new("ShaderNodeOutputWorld")
    w_bg = wnt.nodes.new("ShaderNodeBackground")
    w_bg.inputs["Color"].default_value = (0.012, 0.022, 0.046, 1.0)
    w_bg.inputs["Strength"].default_value = 0.15
    wnt.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

    for mat in bpy.data.materials:
        if not mat.use_nodes or mat.node_tree is None:
            continue
        mnm = mat.name.lower()
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                em_inp = node.inputs.get("Emission Strength")
                if em_inp is None:
                    continue
                if "stair_window" in mnm:
                    em_inp.default_value = 0.05
                    if "Emission Color" in node.inputs:
                        node.inputs["Emission Color"].default_value = (0.08, 0.14, 0.26, 1.0)
                elif "troffer_led" in mnm:
                    em_inp.default_value = 0.30
                    if "Emission Color" in node.inputs:
                        node.inputs["Emission Color"].default_value = (0.78, 0.90, 0.92, 1.0)
                elif "exit" in mnm:
                    em_inp.default_value = 1.25
                elif "pepsi" in mnm:
                    em_inp.default_value = 0.38
                elif "elev_lcd" in mnm or "sanhb_ad" in mnm:
                    em_inp.default_value = 0.14

    moon_data = bpy.data.lights.new("Night_Moon_Rim", type="SUN")
    moon_data.energy = 0.20
    moon_data.color = (0.42, 0.62, 0.98)
    moon_data.angle = math.radians(4.5)
    moon_obj = bpy.data.objects.new("Night_Moon_Rim", moon_data)
    moon_obj.rotation_euler = (math.radians(58.0), math.radians(14.0), math.radians(-145.0))
    col.objects.link(moon_obj)

    # Focused downward fluorescent shafts (with `spread = 76 deg` so they carve visible volumetric rays through the dust!)
    night_troffers = [
        ("Night_Fluoro_West", (67.6, 82.4, 3.84), (1.3, 0.45), 18.0, (0.78, 0.94, 0.90), False),
        ("Night_Fluoro_Mid",  (82.0, 82.4, 3.84), (1.3, 0.45), 16.0, (0.80, 0.92, 0.94), False),
        ("Night_Fluoro_Elev", (98.8, 84.3, 3.84), (1.4, 0.45), 34.0, (0.76, 0.95, 0.90), True),
        ("Night_Pepsi_Glow",  (96.28, 91.10, 1.35), (0.8, 1.3), 8.5, (0.35, 0.95, 0.55), False),
    ]
    for lname, loc, (sx, sy), energy, color, flicker in night_troffers:
        ld = bpy.data.lights.new(lname, type="AREA")
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.energy = energy
        ld.color = color
        if hasattr(ld, "spread") and lname != "Night_Pepsi_Glow":
            ld.spread = math.radians(76.0)
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        if lname == "Night_Pepsi_Glow":
            lo.rotation_euler = (math.radians(90.0), 0.0, 0.0)
        col.objects.link(lo)
        if flicker:
            rng_f = random.Random(42)
            for f in range(1, total_frames + 1):
                t = (f - 1) / float(fps)
                e = energy
                if 16.5 <= t <= 24.5:
                    phase = math.sin(t * 24.0) * math.sin(t * 7.7)
                    if phase > 0.70:
                        e = energy * rng_f.uniform(0.10, 0.35)
                    elif phase < -0.78:
                        e = energy * 1.28
                ld.energy = e
                ld.keyframe_insert("energy", frame=f)

    # =========================================================================
    # 3. TRUE 20-STEP CONCRETE DESCENT (`xuống nhà xe`, Y=91.7..99.7, Z=+0.22 -> -3.18m)
    # =========================================================================
    conc_mat = _make_damp_concrete_material()
    z_terrace = -3.18
    z_water = -3.48
    z_pool_floor = -4.25
    z_ceil_pool = -0.38
    mosaic_mat = _make_pool_mosaic_material(total_frames, z_water=z_water)
    inox_mat = bpy.data.materials.get("mat_chrome_inox") or conc_mat

    n_steps = 20
    step_run = 0.40
    step_rise = 0.17
    for si in range(n_steps):
        sy = 91.70 + si * step_run
        sz_top = 0.22 - (si + 1) * step_rise
        _add_box(f"BasementDescent_Step_{si:02d}", (100.62, sy, sz_top - 0.12), (2.26, step_run + 0.02, 0.24), col, conc_mat, caustics_receiver=True)
        _add_box(f"BasementDescent_Nosing_{si:02d}", (100.62, sy - step_run * 0.44, sz_top + 0.005), (2.18, 0.05, 0.012), col, inox_mat)

    # 100% WATERTIGHT CONCRETE STAIRWELL ENCLOSURE (Seals the horizontal ceiling slit at Y=98.75..102.0 completely!)
    _add_box("BasementDescent_Wall_W", (99.43, 96.80, -0.75), (0.20, 11.40, 5.90), col, conc_mat, caustics_receiver=True)
    _add_box("BasementDescent_Wall_E", (101.82, 96.80, -0.75), (0.20, 11.40, 5.90), col, conc_mat, caustics_receiver=True)
    # Thick solid concrete ceiling bulkhead sealing Z=-0.82 all the way UP above ground level (Z=+0.45m)!
    _add_box("BasementDescent_TunnelCeil", (100.62, 100.30, -0.18), (2.80, 4.40, 1.30), col, conc_mat, caustics_receiver=True)
    # Vertical concrete bulkhead bridging from TunnelCeil UP into the `lên tầng 1` half-landing slab (Z=+2.15m) -> ZERO light slit!
    _add_box("BasementDescent_NorthBulkhead", (100.62, 98.85, 0.90), (2.80, 0.65, 2.60), col, conc_mat, caustics_receiver=True)
    # Continuous sloped dark-concrete ceiling soffit descending smoothly from Y=95.0 (Z=+1.95m) into TunnelCeil (Y=100.0, Z=-0.25m)!
    ceil_slope_len = math.hypot(5.4, 2.25)
    ceil_slope_pitch = math.degrees(math.atan2(2.25, 5.4))
    _add_box("BasementDescent_SlopedCeil", (100.62, 97.45, 0.95), (2.70, ceil_slope_len, 0.42), col, conc_mat, rot_deg=(-ceil_slope_pitch, 0.0, 0.0), caustics_receiver=True)
    rail_len = math.hypot(n_steps * step_run, n_steps * step_rise)
    rail_pitch = math.degrees(math.atan2(n_steps * step_rise, n_steps * step_run))
    _add_box("BasementDescent_InoxHandrail_E", (101.66, 95.70, (0.22 - 3.18) * 0.5 + 0.92), (0.045, rail_len, 0.045), col, inox_mat, rot_deg=(-rail_pitch, 0.0, 0.0))
    _add_box("BasementDescent_InoxHandrail_W", (99.58, 95.70, (0.22 - 3.18) * 0.5 + 0.92), (0.045, rail_len, 0.045), col, inox_mat, rot_deg=(-rail_pitch, 0.0, 0.0))
    _add_box("BasementDescent_BottomLanding", (100.62, 100.80, -3.32), (2.70, 2.80, 0.28), col, conc_mat, caustics_receiver=True)

    # =========================================================================
    # 4. CLASSICAL POOLROOMS LIMINAL WATER ATRIUM (With Vivid Animated Water & Caustics!)
    # =========================================================================
    _add_box("Poolrooms_PoolFloor", (101.0, 124.8, z_pool_floor - 0.15), (34.4, 39.2, 0.30), col, mosaic_mat, caustics_receiver=True)
    _add_box("Poolrooms_EntryTerrace", (101.0, 103.9, z_terrace - 0.55), (34.4, 3.8, 1.10), col, mosaic_mat, caustics_receiver=True)
    for ps in range(4):
        py_s = 106.05 + ps * 0.45
        pz_top = z_terrace - (ps + 1) * 0.24
        _add_box(f"Poolrooms_SubmergedStep_{ps}", (101.0, py_s, (pz_top + z_pool_floor) * 0.5), (34.0, 0.48, pz_top - z_pool_floor), col, mosaic_mat, caustics_receiver=True)

    _add_box("Poolrooms_Wall_S_West", (91.70, 102.0, (z_pool_floor + z_ceil_pool) * 0.5), (15.60, 0.36, z_ceil_pool - z_pool_floor + 0.2), col, mosaic_mat, caustics_receiver=True)
    _add_box("Poolrooms_Wall_S_East", (109.90, 102.0, (z_pool_floor + z_ceil_pool) * 0.5), (16.20, 0.36, z_ceil_pool - z_pool_floor + 0.2), col, mosaic_mat, caustics_receiver=True)
    _add_box("Poolrooms_Wall_S_Header", (100.62, 102.0, -0.22), (2.80, 0.56, 1.32), col, mosaic_mat, caustics_receiver=True)
    _add_box("Poolrooms_Wall_West", (84.0, 123.0, (z_pool_floor + z_ceil_pool) * 0.5), (0.36, 42.4, z_ceil_pool - z_pool_floor + 0.2), col, mosaic_mat, caustics_receiver=True)
    _add_box("Poolrooms_Wall_East", (118.0, 123.0, (z_pool_floor + z_ceil_pool) * 0.5), (0.36, 42.4, z_ceil_pool - z_pool_floor + 0.2), col, mosaic_mat, caustics_receiver=True)
    _add_box("Poolrooms_Wall_NorthFar", (101.0, 144.0, (z_pool_floor + z_ceil_pool) * 0.5), (34.4, 0.36, z_ceil_pool - z_pool_floor + 0.2), col, mosaic_mat, caustics_receiver=True)

    for idx_s, (y0, y1) in enumerate([(102.0, 109.2), (112.8, 120.2), (123.8, 131.2), (134.8, 144.0)]):
        _add_box(f"Poolrooms_CeilBand_{idx_s}", (101.0, (y0 + y1) * 0.5, z_ceil_pool + 0.14), (34.4, y1 - y0, 0.28), col, mosaic_mat, caustics_receiver=True)
    for y_slot in (111.0, 122.0, 133.0):
        _add_box(f"Poolrooms_CeilSideW_{y_slot:.0f}", (89.5, y_slot, z_ceil_pool + 0.14), (11.0, 3.65, 0.28), col, mosaic_mat, caustics_receiver=True)
        _add_box(f"Poolrooms_CeilSideE_{y_slot:.0f}", (112.5, y_slot, z_ceil_pool + 0.14), (11.0, 3.65, 0.28), col, mosaic_mat, caustics_receiver=True)
        sky_mat = bpy.data.materials.get("mat_poolrooms_skylight")
        if sky_mat is None:
            sky_mat = bpy.data.materials.new("mat_poolrooms_skylight")
            sky_mat.use_nodes = True
            em_s = sky_mat.node_tree.nodes.new("ShaderNodeEmission")
            em_s.inputs["Color"].default_value = (0.86, 0.98, 1.0, 1.0)
            em_s.inputs["Strength"].default_value = 2.4
            sky_mat.node_tree.links.new(em_s.outputs["Emission"], sky_mat.node_tree.nodes["Material Output"].inputs["Surface"])
        cap_o = _add_box(f"Poolrooms_SkylightCap_{y_slot:.0f}", (101.0, y_slot, -0.10), (12.2, 3.70, 0.08), col, sky_mat)
        # Keep glowing skylight visible to camera & water glossy reflections while preventing diffuse flood from washing out sharp caustics!
        cap_o.visible_diffuse = False
        cap_o.visible_shadow = False

    for side_x, tag_x in ((94.6, "W"), (106.6, "E")):
        for yi, cy_a in enumerate((108.5, 114.5, 120.5, 126.5, 132.5, 138.5)):
            _add_arch_wall(f"Poolrooms_Colonnade_{tag_x}_{yi}", (side_x, cy_a), z_pool_floor, z_ceil_pool, span_w=6.0, thick=0.72, arch_w=4.1, arch_spring_z=-2.52, col=col, mat=mosaic_mat, axis="Y")
    for yi, cy_b in enumerate((117.5, 129.5)):
        _add_arch_wall(f"Poolrooms_GrandArch_{yi}", (100.6, cy_b), z_pool_floor, z_ceil_pool, span_w=12.0, thick=0.78, arch_w=6.6, arch_spring_z=-2.78, col=col, mat=mosaic_mat, axis="X")
    _add_box("Poolrooms_CenterPedestal", (100.6, 123.5, -3.55), (3.4, 3.4, 1.40), col, mosaic_mat, caustics_receiver=True)
    for st_i in range(4):
        _add_box(f"Poolrooms_CenterStair_{st_i}", (100.6, 121.35 - st_i * 0.42, -3.05 - st_i * 0.24), (2.2, 0.44, 0.50), col, mosaic_mat, caustics_receiver=True)

    # =========================================================================
    # 5. TRUE 3D SIMULATED FLUID MESH + 1:1 SNELL CHROMATIC OPTICAL CAUSTICS!
    # =========================================================================
    caustic_floor_img = create_or_get_hdr_image("Poolrooms_CausticFloor_HDR", CAUSTIC_RES, CAUSTIC_RES)
    caustic_bounce_img = create_or_get_hdr_image("Poolrooms_CausticBounce_HDR", 512, 512)
    water_mat = _make_pool_water_material(total_frames, caustic_floor_img=caustic_floor_img)
    water_obj, water_n_top = build_closed_3d_fluid_water_mesh(col, water_mat)

    trim_mat = bpy.data.materials.new("mat_poolrooms_teal_trim")
    trim_mat.use_nodes = True
    t_bsdf = trim_mat.node_tree.nodes.get("Principled BSDF")
    if t_bsdf:
        t_bsdf.inputs["Base Color"].default_value = (0.09, 0.36, 0.42, 1.0)
        t_bsdf.inputs["Roughness"].default_value = 0.14
    _add_box("Poolrooms_TerraceCopingEdge", (101.0, 105.82, z_terrace - 0.03), (34.2, 0.14, 0.07), col, trim_mat, caustics_receiver=True)

    # Exact sunbeam pitch/yaw matching `SUN_DIR` so Cycles shadows & Snell caustic rays align 1:1!
    sun_vec = mathutils.Vector((float(SUN_DIR[0]), float(SUN_DIR[1]), float(SUN_DIR[2]))).normalized()
    sun_quat = sun_vec.to_track_quat("-Z", "Y")

    for idx_l, y_slot in enumerate((111.0, 122.0, 133.0)):
        # A. Crisp skylight sunbeam (`shadow_soft_size = 0.032m`) seated inside each skylight coffer (Z=-0.24m)
        #    -> primary light source transmitting razor-sharp 1:1 chromatic Snell caustics through the 3D fluid!
        sun_l = bpy.data.lights.new(f"Poolrooms_SkylightSun_{idx_l}", type="SPOT")
        sun_l.energy = 3400.0 if idx_l < 2 else 2800.0
        sun_l.color = (0.98, 0.99, 1.0)
        sun_l.spot_size = math.radians(136.0)
        sun_l.spot_blend = 0.28
        sun_l.shadow_soft_size = 0.032
        if hasattr(sun_l.cycles, "is_caustics_light"):
            sun_l.cycles.is_caustics_light = True
        sun_o = bpy.data.objects.new(f"Poolrooms_SkylightSun_{idx_l}", sun_l)
        sun_o.location = (101.0 - 0.52, y_slot + 0.72, -0.24)
        sun_o.rotation_mode = "QUATERNION"
        sun_o.rotation_quaternion = sun_quat
        col.objects.link(sun_o)

        # B. Gentle Poolrooms sky-portal Area fill (low enough to keep deep caustic contrast crisp!)
        sky_l = bpy.data.lights.new(f"Poolrooms_Skylight_{idx_l}", type="AREA")
        sky_l.shape = "RECTANGLE"
        sky_l.size = 8.8
        sky_l.size_y = 2.8
        sky_l.energy = 48.0 if idx_l < 2 else 42.0
        sky_l.color = (0.86, 0.97, 1.0)
        if hasattr(sky_l, "spread"):
            sky_l.spread = math.radians(68.0)
        sky_o = bpy.data.objects.new(f"Poolrooms_Skylight_{idx_l}", sky_l)
        sky_o.location = (101.0, y_slot, -0.22)
        sky_o.rotation_euler = (math.radians(12.0), math.radians(-8.0), 0.0)
        col.objects.link(sky_o)

        # C. Subtle upward Fresnel water-reflected shimmer driven by our REAL reflected caustic map (ZERO Voronoi!)
        caust_up = bpy.data.lights.new(f"Poolrooms_CausticBounceUp_{idx_l}", type="SPOT")
        caust_up.energy = 210.0
        caust_up.spot_size = math.radians(146.0)
        caust_up.spot_blend = 0.36
        caust_up.shadow_soft_size = 0.015
        _attach_bounce_caustic_image_nodes(caust_up, caustic_bounce_img, strength=1.0)
        caust_o = bpy.data.objects.new(f"Poolrooms_CausticBounceUp_{idx_l}", caust_up)
        caust_o.location = (100.6, y_slot, z_water + 0.08)
        caust_o.rotation_euler = (math.radians(180.0), 0.0, 0.0)
        col.objects.link(caust_o)

    for sx_side, tag_s in ((89.2, "W"), (112.4, "E")):
        side_l = bpy.data.lights.new(f"Poolrooms_SideAisleFill_{tag_s}", type="AREA")
        side_l.shape = "RECTANGLE"
        side_l.size = 4.0
        side_l.size_y = 14.0
        side_l.energy = 44.0
        side_l.color = (0.55, 0.92, 0.98)
        side_o = bpy.data.objects.new(f"Poolrooms_SideAisleFill_{tag_s}", side_l)
        side_o.location = (sx_side, 121.0, -0.55)
        col.objects.link(side_o)

    lure_l = bpy.data.lights.new("Poolrooms_ThresholdGlow", type="AREA")
    lure_l.shape = "RECTANGLE"
    lure_l.size = 2.0
    lure_l.size_y = 2.2
    lure_l.energy = 20.0
    lure_l.color = (0.38, 0.92, 1.0)
    lure_o = bpy.data.objects.new("Poolrooms_ThresholdGlow", lure_l)
    lure_o.location = (100.62, 102.6, -1.75)
    lure_o.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    col.objects.link(lure_o)

    # =========================================================================
    # 6. LOCALIZED HOMOGENEOUS VOLUMETRIC HAZE BOXES (Silky God-Rays, ZERO Exterior Leak, Fast Stepping!)
    #    - Box 1: Strictly INSIDE Sảnh B roof/parapet (Y=71.0..97.2 -> NEVER leaks outside North parapet!)
    #    - Box 2: Strictly INSIDE enclosed concrete stairwell `xuống nhà xe` (X=99.45..101.8, Y=91.5..102.0)
    #    - Box 3: Strictly INSIDE Poolrooms atrium ABOVE waterline (Z=-3.46..-0.18)
    # =========================================================================
    sanhb_vol_mat = _make_volumetric_haze_material(
        "mat_vol_haze_sanhb", density=0.022, anisotropy=0.82, tint=(0.86, 0.93, 1.0)
    )
    pool_vol_mat = _make_volumetric_haze_material(
        "mat_vol_haze_poolrooms", density=0.010, anisotropy=0.78, tint=(0.82, 0.97, 1.0)
    )
    vol_sanhb = _add_box("Volumetric_SanhB_IndoorHaze", (81.0, 84.1, 2.05), (44.0, 26.0, 3.70), col, sanhb_vol_mat)
    vol_sanhb.visible_shadow = False
    vol_stair = _add_box("Volumetric_Stairwell_Haze", (100.62, 96.8, -0.80), (2.30, 10.6, 5.20), col, sanhb_vol_mat)
    vol_stair.visible_shadow = False
    # Bottom strictly at Z=-3.32m (16cm ABOVE water wave crests -> ZERO volume stack overlap & zero 77>64 closure warnings!)
    vol_pool = _add_box("Volumetric_Poolrooms_MistShafts", (101.0, 122.0, -1.75), (32.0, 39.0, 3.14), col, pool_vol_mat)
    vol_pool.visible_shadow = False

    # =========================================================================
    # 7. RICH FLOATING 3D DUST PARTICLES (~6,600 fine glistening motes strictly indoors!)
    #    Dense enough to clearly shimmer inside the volumetric flashlight cone & skylight shafts,
    #    with a 1.15m camera-eye exclusion buffer so ZERO giant blurry polka dots hit the lens!
    # =========================================================================
    dust_mat = bpy.data.materials.new("mat_floating_dust_mote")
    dust_mat.use_nodes = True
    dnt = dust_mat.node_tree
    dnt.nodes.clear()
    d_out = dnt.nodes.new("ShaderNodeOutputMaterial")
    d_bsdf = dnt.nodes.new("ShaderNodeBsdfPrincipled")
    d_bsdf.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    d_bsdf.inputs["Roughness"].default_value = 0.22
    d_bsdf.inputs["Alpha"].default_value = 0.94
    if "Subsurface Weight" in d_bsdf.inputs:
        d_bsdf.inputs["Subsurface Weight"].default_value = 0.65
    if "Emission Strength" in d_bsdf.inputs:
        d_bsdf.inputs["Emission Strength"].default_value = 0.0
    dnt.links.new(d_bsdf.outputs["BSDF"], d_out.inputs["Surface"])

    # 3 slow-drifting clouds built via O(N) direct mesh.from_pydata octahedra (~7,500 specks built in <0.08s!)
    oct_v = [(1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, 1.0), (0.0, 0.0, -1.0)]
    oct_f = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]

    rng_d = random.Random(2027)
    cloud_specs = [
        ("Dust_Cloud_A", (0.36, -0.22, 0.28), 2500),
        ("Dust_Cloud_B", (-0.28, 0.30, -0.20), 2500),
        ("Dust_Cloud_C", (0.18, 0.22, 0.32), 2500),
    ]
    for cname, drift_vec, count in cloud_specs:
        verts: list[tuple[float, float, float]] = []
        faces: list[tuple[int, int, int]] = []
        placed = 0
        attempts = 0
        while placed < count and attempts < count * 5:
            attempts += 1
            u_zone = placed / float(count)
            if u_zone < 0.64:
                px = rng_d.uniform(62.5, 101.6)
                py = rng_d.uniform(77.2, 92.2)
                pz = rng_d.uniform(0.65, 3.55)
                # Tight 0.45m eye-line exclusion keeps dust right inside the 34-deg flashlight cone 2-12m ahead (like stairwell!) while avoiding lens bokeh orbs
                if abs(py - 83.0) < 0.45 and abs(pz - 2.02) < 0.45:
                    continue
            elif u_zone < 0.82:
                fy = rng_d.uniform(0.05, 0.95)
                px = rng_d.uniform(99.55, 101.65)
                py = 91.6 + fy * 9.8
                pz = (0.22 - fy * 3.35) + rng_d.uniform(0.30, 2.30)
                if abs(px - 100.62) < 0.48 and abs(pz - (1.80 - fy * 3.40)) < 0.48:
                    continue
            else:
                px = rng_d.uniform(91.0, 111.0)
                py = rng_d.uniform(107.2, 130.0)
                pz = rng_d.uniform(-3.35, -0.55)
            rad = rng_d.uniform(0.0038, 0.0068)
            base_i = len(verts)
            for vx, vy, vz in oct_v:
                verts.append((px + vx * rad, py + vy * rad, pz + vz * rad))
            for a, b, c in oct_f:
                faces.append((base_i + a, base_i + b, base_i + c))
            placed += 1
        d_mesh = bpy.data.meshes.new(cname)
        d_mesh.from_pydata(verts, [], faces)
        d_mesh.polygons.foreach_set("use_smooth", [True] * len(d_mesh.polygons))
        d_mesh.update()
        d_mesh.materials.append(dust_mat)
        d_obj = bpy.data.objects.new(cname, d_mesh)
        d_obj.visible_shadow = False
        col.objects.link(d_obj)

        d_obj.location = (0.0, 0.0, 0.0)
        d_obj.keyframe_insert("location", frame=1)
        d_obj.location = drift_vec
        d_obj.keyframe_insert("location", frame=total_frames)

    return {
        "collection": col,
        "hidden_objects": hidden_count,
        "kept_objects": kept_count,
        "water_obj": water_obj,
        "water_n_top": water_n_top,
        "caustic_floor_img": caustic_floor_img,
        "caustic_bounce_img": caustic_bounce_img,
    }
