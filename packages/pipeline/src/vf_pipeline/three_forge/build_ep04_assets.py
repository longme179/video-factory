"""
VF Studio V3.4 Asset Forge — Episode 04 Ultra-Detailed Reusable Props:
  1. `assets/three_studio/props/aura_obelisk_intact.glb`
     - Multi-tiered beveled octagonal granite pedestal with bronze corner studs & recessed glowing floor rune ring
     - Subdivided, chiseled weathered basalt monolith with carved horizontal relief collars & bronze brackets
     - Intricate branching geometric rune circuitry + multi-ring crystal hand-scanner medallion
     - Ornate 4-prong gold crown collar cradling a floating faceted crystal apex
  2. `assets/three_studio/props/aura_obelisk_cracked.glb`
     - Violently cleaved 3-chunk shattered monolith with tilted jagged halves & levitating upper spire
     - Blazing crystalline Crimson-Red lava core + obsidian void lightning veins inside the rift
     - 16 orbiting beveled rock shards & broken bronze ring fragments suspended in zero-gravity
  3. `assets/three_studio/props/gold_crown.glb` (Royal gold crown with ruby jewels for Victor)
  4. `assets/three_studio/vfx_sprites/aura_zero.png` (Comic popup "0.0 AURA?!")
"""

from __future__ import annotations

import math
import random
from pathlib import Path

try:
    import bpy
    import bmesh
    HAS_BPY = True
except ImportError:
    HAS_BPY = False

try:
    from PIL import Image, ImageDraw, ImageFont
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

REPO_ROOT = Path(__file__).resolve().parents[5]
PROPS_DIR = REPO_ROOT / "assets" / "three_studio" / "props"
SPRITES_DIR = REPO_ROOT / "assets" / "three_studio" / "vfx_sprites"


def _mat(
    name: str,
    rgba: tuple[float, float, float, float],
    rough: float = 0.65,
    metal: float = 0.0,
    emit: tuple[float, float, float] | None = None,
    emit_str: float = 0.0,
):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit and emit_str > 0:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    return m


def _bevel_and_chisel(obj, bevel_w: float = 0.025, noise_amp: float = 0.0, seed: int = 7) -> None:
    """Apply crisp architectural bevels and optional organic chiseled rock micro-facets."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if bevel_w > 0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.verts) + list(bm.edges),
            offset=bevel_w,
            offset_type="OFFSET",
            segments=2,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    if noise_amp > 0:
        rng = random.Random(seed)
        bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=2, use_grid_fill=True)
        for v in bm.verts:
            v.co.x += rng.uniform(-noise_amp, noise_amp)
            v.co.y += rng.uniform(-noise_amp, noise_amp)
            v.co.z += rng.uniform(-noise_amp * 0.45, noise_amp * 0.45)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def _export_glb(out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        export_yup=True,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )
    print(f"  [EP04 PROP] {out_path.name}: {out_path.stat().st_size / 1024:.1f} KB", flush=True)


def _add_pedestal(m_granite, m_basalt, m_bronze, m_rune_ring) -> None:
    # Tier 1: Wide beveled octagonal stone base
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=1.08, depth=0.18, location=(0, 0, 0.09))
    o = bpy.context.active_object
    _bevel_and_chisel(o, bevel_w=0.025)
    o.data.materials.append(m_granite)

    # Tier 2: Mid stepped altar plinth
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.84, depth=0.20, location=(0, 0, 0.27))
    o = bpy.context.active_object
    _bevel_and_chisel(o, bevel_w=0.022)
    o.data.materials.append(m_basalt)

    # Tier 3: Upper carved socket collar
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.62, depth=0.14, location=(0, 0, 0.43))
    o = bpy.context.active_object
    _bevel_and_chisel(o, bevel_w=0.018)
    o.data.materials.append(m_granite)

    # 8 Bronze corner guard pillars & rune studs around pedestal perimeter
    for i in range(8):
        a = (i / 8.0) * math.tau + math.pi / 8.0
        px, py = math.cos(a) * 0.90, math.sin(a) * 0.90
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, py, 0.22), rotation=(0, 0, a))
        p = bpy.context.active_object
        p.scale = (0.09, 0.09, 0.26)
        _bevel_and_chisel(p, bevel_w=0.012)
        p.data.materials.append(m_bronze)
        # Small glowing rune node on each corner stud
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.028, location=(px, py, 0.37))
        bpy.context.active_object.data.materials.append(m_rune_ring)

    # Recessed glowing arcane floor circle on Tier 2 ledge
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.73, minor_radius=0.016, major_segments=32, minor_segments=8, location=(0, 0, 0.375)
    )
    bpy.context.active_object.data.materials.append(m_rune_ring)


def build_obelisk_intact() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_granite = _mat("ObeliskGranite", (0.14, 0.16, 0.20, 1.0), rough=0.76)
    m_basalt = _mat("ObeliskBasalt", (0.09, 0.11, 0.15, 1.0), rough=0.68)
    m_stone_light = _mat("ObeliskStoneEdge", (0.22, 0.25, 0.30, 1.0), rough=0.62)
    m_bronze = _mat("ObeliskBronze", (0.76, 0.58, 0.20, 1.0), rough=0.28, metal=0.88)
    m_rune = _mat("ObeliskRuneCyan", (0.28, 0.82, 1.0, 1.0), rough=0.18, emit=(0.32, 0.86, 1.0), emit_str=3.4)
    m_crystal = _mat("ObeliskCrystalCore", (0.55, 0.92, 1.0, 1.0), rough=0.08, metal=0.15, emit=(0.45, 0.90, 1.0), emit_str=4.5)

    _add_pedestal(m_granite, m_basalt, m_bronze, m_rune)

    # Chiseled beveled octagonal/4-sided monolith shaft (Z=0.50..3.06)
    bpy.ops.mesh.primitive_cone_add(
        vertices=4, radius1=0.52, radius2=0.33, depth=2.56, location=(0, 0, 1.78), rotation=(0, 0, math.radians(45))
    )
    shaft = bpy.context.active_object
    _bevel_and_chisel(shaft, bevel_w=0.055, noise_amp=0.010, seed=11)
    shaft.data.materials.append(m_basalt)

    # 3 Carved horizontal bronze & stone architectural relief bands along the shaft
    for z_band, r_band in ((0.78, 0.42), (1.92, 0.35), (2.88, 0.29)):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, z_band))
        b = bpy.context.active_object
        b.scale = (r_band * 1.56, r_band * 1.56, 0.085)
        _bevel_and_chisel(b, bevel_w=0.014)
        b.data.materials.append(m_stone_light if z_band == 1.92 else m_bronze)

    # Corner vertical stone buttress ribs on all 4 beveled edges
    for i in range(4):
        a = math.radians(45 + i * 90)
        rx, ry = math.cos(a) * 0.36, math.sin(a) * 0.36
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(rx, ry, 1.74), rotation=(0, 0, a))
        rib = bpy.context.active_object
        rib.scale = (0.08, 0.08, 2.30)
        _bevel_and_chisel(rib, bevel_w=0.012)
        rib.data.materials.append(m_granite)

    # Intricate branching geometric rune circuitry on all 4 faces!
    for ang_deg in (0, 90, 180, 270):
        rad = math.radians(ang_deg)
        nx, ny = math.sin(rad), -math.cos(rad)
        tx, ty = math.cos(rad), math.sin(rad)

        # Central vertical rune spine (tapered with monolith face!)
        for seg_z, seg_h, off_r in ((1.02, 0.42, 0.345), (1.62, 0.48, 0.315), (2.36, 0.68, 0.275)):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(nx * off_r, ny * off_r, seg_z), rotation=(0, 0, rad))
            o = bpy.context.active_object
            o.scale = (0.032, 0.022, seg_h)
            o.data.materials.append(m_rune)

        # Diagonal rune branches + diamond glyph nodes on each face
        for bz, br, side in ((1.10, 0.34, -1), (1.10, 0.34, 1), (2.25, 0.28, -1), (2.25, 0.28, 1), (2.58, 0.26, -1), (2.58, 0.26, 1)):
            bx = nx * br + tx * (side * 0.095)
            by = ny * br + ty * (side * 0.095)
            bpy.ops.mesh.primitive_cube_add(
                size=1.0,
                location=(bx, by, bz),
                rotation=(0, math.radians(side * 32), rad),
            )
            o = bpy.context.active_object
            o.scale = (0.022, 0.020, 0.18)
            o.data.materials.append(m_rune)

        # Glowing diamond rune jewel near top of each face
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.048, location=(nx * 0.27, ny * 0.27, 2.42))
        o = bpy.context.active_object
        o.scale = (0.9, 0.5, 1.4)
        o.rotation_euler = (0, 0, rad)
        o.data.materials.append(m_crystal)

    # Ornate Multi-Ring Hand-Touch Aura Scanner Medallion on front (-Y) face at Z=1.36!
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.19, minor_radius=0.024, major_segments=24, minor_segments=10,
        location=(0, -0.35, 1.36), rotation=(math.radians(90), 0, 0),
    )
    bpy.context.active_object.data.materials.append(m_bronze)
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.13, minor_radius=0.015, major_segments=24, minor_segments=8,
        location=(0, -0.365, 1.36), rotation=(math.radians(90), 0, 0),
    )
    bpy.context.active_object.data.materials.append(m_rune)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.095, location=(0, -0.35, 1.36))
    lens = bpy.context.active_object
    lens.scale = (1.0, 0.42, 1.0)
    lens.data.materials.append(m_crystal)

    # Crowning 4-Prong Bronze Spire Cradle + Floating Faceted Apex Crystal (Z=3.05..3.72)!
    for i in range(4):
        a = math.radians(45 + i * 90)
        px, py = math.cos(a) * 0.22, math.sin(a) * 0.22
        bpy.ops.mesh.primitive_cone_add(
            vertices=6, radius1=0.055, radius2=0.015, depth=0.46,
            location=(px, py, 3.24), rotation=(math.sin(a) * 0.22, -math.cos(a) * 0.22, a),
        )
        bpy.context.active_object.data.materials.append(m_bronze)

    # Floating octahedral Aura Crystal floating cleanly above the cradle!
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.14, radius2=0.005, depth=0.28, location=(0, 0, 3.60))
    bpy.context.active_object.data.materials.append(m_crystal)
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.14, radius2=0.005, depth=0.22, location=(0, 0, 3.35), rotation=(math.pi, 0, 0))
    bpy.context.active_object.data.materials.append(m_crystal)

    _export_glb(PROPS_DIR / "aura_obelisk_intact.glb")


def build_obelisk_cracked() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_granite = _mat("ObeliskCharGranite", (0.09, 0.09, 0.12, 1.0), rough=0.80)
    m_basalt = _mat("ObeliskCharBasalt", (0.06, 0.06, 0.08, 1.0), rough=0.74)
    m_bronze = _mat("ObeliskDarkBronze", (0.48, 0.34, 0.14, 1.0), rough=0.38, metal=0.85)
    m_crimson = _mat("ObeliskCrimsonCore", (1.0, 0.08, 0.18, 1.0), rough=0.15, emit=(1.0, 0.09, 0.20), emit_str=7.5)
    m_crimson_hot = _mat("ObeliskCrimsonHot", (1.0, 0.55, 0.62, 1.0), rough=0.10, emit=(1.0, 0.45, 0.52), emit_str=9.0)
    m_void = _mat("ObeliskVoidBlack", (0.015, 0.005, 0.018, 1.0), rough=0.92)

    _add_pedestal(m_granite, m_basalt, m_bronze, m_crimson)

    # Left jagged cleaved basalt monolith half leaning outward (-X)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.34, -0.02, 1.62), rotation=(0.05, math.radians(-13), 0.08))
    left_h = bpy.context.active_object
    left_h.scale = (0.32, 0.62, 2.38)
    _bevel_and_chisel(left_h, bevel_w=0.035, noise_amp=0.024, seed=21)
    left_h.data.materials.append(m_basalt)

    # Right jagged cleaved basalt monolith half leaning outward (+X)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.36, 0.03, 1.56), rotation=(-0.04, math.radians(15), -0.07))
    right_h = bpy.context.active_object
    right_h.scale = (0.32, 0.62, 2.26)
    _bevel_and_chisel(right_h, bevel_w=0.035, noise_amp=0.024, seed=37)
    right_h.data.materials.append(m_basalt)

    # Levitating shattered upper crown chunk tilted dramatically overhead!
    bpy.ops.mesh.primitive_cone_add(
        vertices=4, radius1=0.34, radius2=0.16, depth=0.72,
        location=(0.10, -0.06, 3.22), rotation=(0.18, math.radians(14), math.radians(52)),
    )
    top_chunk = bpy.context.active_object
    _bevel_and_chisel(top_chunk, bevel_w=0.03, noise_amp=0.018, seed=53)
    top_chunk.data.materials.append(m_granite)

    # Broken bronze scanner medallion halves clinging to the split edges!
    for side, sx, rz in ((-1, -0.24, -0.35), (1, 0.25, 0.38)):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, -0.34, 1.36), rotation=(0, side * 0.25, rz))
        br = bpy.context.active_object
        br.scale = (0.14, 0.05, 0.22)
        _bevel_and_chisel(br, bevel_w=0.01)
        br.data.materials.append(m_bronze)

    # Blazing Crimson-Black Void Energy Rift erupting through the center crack!
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.15, depth=3.15, location=(0, 0, 1.98))
    bpy.context.active_object.data.materials.append(m_crimson)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.068, depth=3.25, location=(0, 0, 2.02))
    bpy.context.active_object.data.materials.append(m_void)

    # Jagged crimson lightning veins arcing outward from the center rift
    for i in range(6):
        a = (i / 6.0) * math.tau + 0.3
        z_v = 0.85 + i * 0.42
        bpy.ops.mesh.primitive_cube_add(
            size=1.0,
            location=(math.cos(a) * 0.22, math.sin(a) * 0.22, z_v),
            rotation=(0.35 * math.sin(a), 0.45 * math.cos(a), a),
        )
        v = bpy.context.active_object
        v.scale = (0.025, 0.025, 0.55)
        v.data.materials.append(m_crimson_hot if i % 2 == 0 else m_crimson)

    # 16 Orbiting Chiseled Rock Shards & Glowing Crimson Crystal Splinters suspended in mid-air!
    rng = random.Random(99)
    for i in range(16):
        a = i * 2.3999632
        rad = 0.46 + (i % 5) * 0.14
        sz = 0.85 + (i / 16.0) * 2.65
        sc = 0.075 + (i % 4) * 0.038
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=sc, location=(math.cos(a) * rad, math.sin(a) * rad, sz))
        sh = bpy.context.active_object
        sh.rotation_euler = (rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3))
        sh.scale = (rng.uniform(0.7, 1.4), rng.uniform(0.5, 1.0), rng.uniform(1.0, 1.8))
        sh.data.materials.append(m_crimson if i % 4 == 0 else (m_bronze if i % 5 == 0 else m_basalt))

    _export_glb(PROPS_DIR / "aura_obelisk_cracked.glb")


def build_gold_crown() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_gold = _mat("RoyalGold", (0.95, 0.76, 0.22, 1.0), rough=0.22, metal=0.92, emit=(0.85, 0.65, 0.15), emit_str=0.35)
    m_gem = _mat("CrownRuby", (0.95, 0.15, 0.28, 1.0), rough=0.12, metal=0.1, emit=(0.95, 0.18, 0.32), emit_str=1.6)

    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.165, depth=0.065, location=(0, 0, 0.032))
    bpy.context.active_object.data.materials.append(m_gold)

    for i in range(6):
        a = (i / 6.0) * math.tau
        x = math.cos(a) * 0.155
        y = math.sin(a) * 0.155
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.042, radius2=0.008, depth=0.115, location=(x, y, 0.115))
        bpy.context.active_object.data.materials.append(m_gold)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.018, location=(x, y, 0.175))
        bpy.context.active_object.data.materials.append(m_gem if i % 2 == 0 else m_gold)

    _export_glb(PROPS_DIR / "gold_crown.glb")


def build_ep04_sprites() -> None:
    if not HAS_PIL:
        return
    SPRITES_DIR.mkdir(parents=True, exist_ok=True)
    w, h = 512, 256
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = []
    cx, cy = w // 2, h // 2
    for i in range(24):
        ang = (i / 24.0) * math.tau
        rx = 232 if i % 2 == 0 else 178
        ry = 108 if i % 2 == 0 else 78
        pts.append((cx + math.cos(ang) * rx, cy + math.sin(ang) * ry))
    d.polygon(pts, fill=(24, 16, 28, 240), outline=(255, 42, 72, 255))
    try:
        font = ImageFont.truetype("/usr/share/fonts/google-montserrat/Montserrat-Black.ttf", 72)
    except Exception:
        font = ImageFont.load_default()
    txt = "0.0 AURA?!"
    bbox = d.textbbox((0, 0), txt, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx, ty = cx - tw // 2, cy - th // 2 - 8
    d.text((tx, ty), txt, font=font, fill=(255, 226, 92, 255), stroke_width=6, stroke_fill=(12, 8, 18, 255))
    out = SPRITES_DIR / "aura_zero.png"
    im.save(out)
    print(f"  [EP04 SPRITE] {out.name}", flush=True)


if __name__ == "__main__":
    if HAS_BPY:
        build_obelisk_intact()
        build_obelisk_cracked()
        build_gold_crown()
    if HAS_PIL:
        build_ep04_sprites()
