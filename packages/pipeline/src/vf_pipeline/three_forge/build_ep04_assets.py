"""
VF Studio V3.4 Asset Forge — Episode 04 Reusable Props:
  1. `assets/three_studio/props/aura_obelisk_intact.glb` (3.4m HCMUE Campus Aura Stone monument with glowing cyan/gold rune core)
  2. `assets/three_studio/props/aura_obelisk_cracked.glb` (Split 3.4m Aura Stone with floating shards & blazing Crimson-Black rift!)
  3. `assets/three_studio/props/gold_crown.glb` (Arrogant Golden Aura Rival Crown for Victor)
  4. `assets/three_studio/vfx_sprites/aura_zero.png` (Comic popup "0.0 AURA?!")
"""

from __future__ import annotations

import math
from pathlib import Path

try:
    import bpy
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


def _mat(name: str, rgba: tuple[float, float, float, float], rough: float = 0.65, metal: float = 0.0, emit: tuple[float, float, float] | None = None, emit_str: float = 0.0):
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


def build_obelisk_intact() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_base = _mat("ObeliskBase", (0.14, 0.16, 0.20, 1.0), rough=0.78)
    m_stone = _mat("ObeliskStone", (0.20, 0.23, 0.28, 1.0), rough=0.70)
    m_rune = _mat("ObeliskRune", (0.25, 0.72, 0.95, 1.0), rough=0.25, emit=(0.35, 0.82, 1.0), emit_str=2.6)
    m_trim = _mat("ObeliskGoldTrim", (0.78, 0.62, 0.22, 1.0), rough=0.32, metal=0.82)

    # Stepped circular/octagonal stone plinth
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.88, depth=0.24, location=(0, 0, 0.12))
    bpy.context.active_object.data.materials.append(m_base)
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.68, depth=0.22, location=(0, 0, 0.34))
    bpy.context.active_object.data.materials.append(m_base)

    # Tall tapered monolithic stone obelisk shaft (Z=0.45..3.05)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.48, radius2=0.31, depth=2.60, location=(0, 0, 1.75), rotation=(0, 0, math.radians(45)))
    bpy.context.active_object.data.materials.append(m_stone)

    # Pyramidion tip (Z=3.05..3.52)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.31, radius2=0.02, depth=0.48, location=(0, 0, 3.29), rotation=(0, 0, math.radians(45)))
    bpy.context.active_object.data.materials.append(m_trim)

    # Glowing vertical rune bands on all 4 faces + center scanner crystal orb
    for ang_deg in (0, 90, 180, 270):
        rad = math.radians(ang_deg)
        sx = math.sin(rad) * 0.285
        sy = -math.cos(rad) * 0.285
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, sy, 1.75), rotation=(0, 0, rad))
        o = bpy.context.active_object
        o.scale = (0.045, 0.025, 1.05)
        o.data.materials.append(m_rune)

    # Hand-touch glowing scanner medallion on front (-Y) face at chest height Z=1.32
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.14, depth=0.04, location=(0, -0.32, 1.32), rotation=(math.radians(90), 0, 0))
    bpy.context.active_object.data.materials.append(m_rune)

    _export_glb(PROPS_DIR / "aura_obelisk_intact.glb")


def build_obelisk_cracked() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_base = _mat("ObeliskBaseDark", (0.10, 0.10, 0.13, 1.0), rough=0.82)
    m_stone = _mat("ObeliskStoneChar", (0.14, 0.14, 0.17, 1.0), rough=0.75)
    m_crimson = _mat("ObeliskCrimsonCore", (1.0, 0.08, 0.18, 1.0), rough=0.18, emit=(1.0, 0.10, 0.22), emit_str=6.5)
    m_void = _mat("ObeliskVoid", (0.02, 0.01, 0.02, 1.0), rough=0.9)

    # Cracked plinth
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.90, depth=0.24, location=(0, 0, 0.12))
    bpy.context.active_object.data.materials.append(m_base)
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.68, depth=0.22, location=(0, 0, 0.34))
    bpy.context.active_object.data.materials.append(m_base)

    # Left split half leaning outward (-X)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.27, 0.0, 1.68), rotation=(0.04, math.radians(-11), 0.06))
    o = bpy.context.active_object
    o.scale = (0.28, 0.56, 2.55)
    o.data.materials.append(m_stone)

    # Right split half leaning outward (+X)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.28, 0.02, 1.62), rotation=(-0.03, math.radians(13), -0.05))
    o = bpy.context.active_object
    o.scale = (0.28, 0.56, 2.45)
    o.data.materials.append(m_stone)

    # Blazing Crimson-Black energy core erupting from the split crack!
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.12, depth=2.85, location=(0, 0, 1.85))
    bpy.context.active_object.data.materials.append(m_crimson)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.055, depth=2.95, location=(0, 0, 1.90))
    bpy.context.active_object.data.materials.append(m_void)

    # Levitating shattered rock shards orbiting the cracked obelisk!
    shard_specs = [
        (-0.55, -0.35, 1.35, 0.14), (0.62, -0.25, 1.85, 0.16),
        (-0.48, 0.42, 2.35, 0.13), (0.52, 0.38, 2.65, 0.15),
        (-0.18, -0.52, 2.95, 0.12), (0.22, 0.48, 1.15, 0.14),
        (0.05, -0.10, 3.25, 0.18),
    ]
    for i, (sx, sy, sz, sc) in enumerate(shard_specs):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=sc, location=(sx, sy, sz))
        sh = bpy.context.active_object
        sh.rotation_euler = (i * 0.7, i * 1.1, i * 0.5)
        sh.scale = (1.1, 0.75, 1.35)
        sh.data.materials.append(m_stone if i % 2 == 0 else m_crimson)

    _export_glb(PROPS_DIR / "aura_obelisk_cracked.glb")


def build_gold_crown() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_gold = _mat("RoyalGold", (0.95, 0.76, 0.22, 1.0), rough=0.22, metal=0.92, emit=(0.85, 0.65, 0.15), emit_str=0.35)
    m_gem = _mat("CrownRuby", (0.95, 0.15, 0.28, 1.0), rough=0.12, metal=0.1, emit=(0.95, 0.18, 0.32), emit_str=1.6)

    # Crown base band
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.165, depth=0.065, location=(0, 0, 0.032))
    bpy.context.active_object.data.materials.append(m_gold)

    # 6 royal crown spires + tip pearls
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
    # Jagged red-gold comic starburst
    pts = []
    cx, cy = w // 2, h // 2
    for i in range(24):
        ang = (i / 24.0) * math.tau
        rx = (232 if i % 2 == 0 else 178)
        ry = (108 if i % 2 == 0 else 78)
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
