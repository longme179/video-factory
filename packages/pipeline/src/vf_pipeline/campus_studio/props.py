"""
Reusable 3D Storytelling Props & High-Contrast 2D Graphic Textures for HCMUE Campus Studio:
  - Dynamic Glowing Ground Shadow Discs (Cyan / Crimson / Gold) — Mute-Proof Visual Language!
  - Engraved Gate Rule Plaque ("TWO LIVING SHADOWS") — Montserrat-900 ultra-bold!
  - Expulsion Slip ("EXPELLED 12:00 PM") & Honor Certificate ("A+")
  - Spicy Kebab Skewer (from Chú Năm's Canteen C cart!)
  - Indoor Gym Main Breaker Box & Clean Additive Spotlight Cone + Fresnel Swap Shockwave
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[5]
PROPS_TEX_DIR = REPO_ROOT / "assets" / "campus_studio" / "props"


def _font(size: int, serif: bool = False):
    from PIL import ImageFont

    candidates = (
        [
            REPO_ROOT / "assets" / "cinematic_3d" / "fonts" / "PlayfairDisplay-ExtraBold.ttf",
            REPO_ROOT / "assets" / "cinematic_3d" / "fonts" / "Cinzel-Bold.ttf",
            REPO_ROOT / "tools" / "roblox_native" / "town-story-engine" / "assets" / "fonts" / "Montserrat-900.ttf",
        ]
        if serif
        else [
            REPO_ROOT / "tools" / "roblox_native" / "town-story-engine" / "assets" / "fonts" / "Montserrat-900.ttf",
            REPO_ROOT / "tools" / "roblox_native" / "town-story-engine" / "assets" / "fonts" / "Montserrat-800.ttf",
            REPO_ROOT / "assets" / "cinematic_3d" / "fonts" / "PlayfairDisplay-ExtraBold.ttf",
        ]
    )
    for p in candidates:
        if p.exists():
            return ImageFont.truetype(str(p), size)
    raise FileNotFoundError(f"No TTF font found in candidates: {candidates}")


def generate_prop_textures() -> dict[str, str]:
    """Generate mobile-legible, ultra-bold high-contrast 2D prop textures (zero bitmap fallback, zero tofu glyphs!)."""
    from PIL import Image, ImageDraw

    PROPS_TEX_DIR.mkdir(parents=True, exist_ok=True)
    out: dict[str, str] = {}

    # 1. Gate Rule Plaque (1024x768) — Huge dark-on-gold focal band: "TWO LIVING SHADOWS"
    im = Image.new("RGBA", (1024, 768), (28, 22, 18, 255))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([22, 22, 1002, 746], radius=28, fill=(38, 28, 22, 255), outline=(232, 184, 76, 255), width=18)
    d.rounded_rectangle([48, 48, 976, 720], radius=18, outline=(176, 132, 52, 255), width=5)
    d.text((512, 118), "SCHOOL RULE #1", fill=(255, 222, 128, 255), font=_font(62), anchor="mm")
    d.line([(120, 174), (904, 174)], fill=(232, 184, 76, 255), width=6)
    d.text((512, 232), "IF ANY", fill=(248, 242, 228, 255), font=_font(52), anchor="mm")
    # High-contrast golden-cream banner for the fair-play loophole!
    d.rounded_rectangle([68, 282, 956, 488], radius=24, fill=(255, 224, 102, 255), outline=(255, 248, 210, 255), width=6)
    d.text((512, 344), "TWO LIVING", fill=(24, 16, 10, 255), font=_font(96), anchor="mm")
    d.text((512, 434), "SHADOWS", fill=(188, 24, 34, 255), font=_font(98), anchor="mm")
    d.text((512, 566), "TOUCH -> SWAP LIVES", fill=(255, 250, 238, 255), font=_font(64), anchor="mm")
    d.text((512, 650), "FOR 1 FULL YEAR", fill=(245, 206, 106, 255), font=_font(50), anchor="mm")
    p_plaque = PROPS_TEX_DIR / "gate_rule_plaque.png"
    im.save(p_plaque, "PNG")
    out["gate_rule_plaque"] = str(p_plaque)

    # 2. Crimson Expulsion Slip (720x960) — Giant mobile-readable EXPELLED + 12:00 PM!
    im2 = Image.new("RGBA", (720, 960), (255, 250, 242, 255))
    d2 = ImageDraw.Draw(im2)
    d2.rectangle([20, 20, 700, 940], outline=(204, 24, 42, 255), width=22)
    d2.rectangle([42, 42, 678, 198], fill=(204, 24, 42, 255))
    d2.text((360, 120), "FINAL NOTICE", fill=(255, 252, 246, 255), font=_font(72), anchor="mm")
    d2.text((360, 282), "MARCUS - CHEATING", fill=(30, 24, 32, 255), font=_font(52), anchor="mm")
    d2.rounded_rectangle([54, 356, 666, 580], radius=22, fill=(255, 234, 236, 255), outline=(218, 18, 36, 255), width=18)
    d2.text((360, 468), "EXPELLED", fill=(218, 18, 36, 255), font=_font(104), anchor="mm")
    d2.text((360, 668), "LOCKS IN AT", fill=(54, 48, 56, 255), font=_font(48), anchor="mm")
    d2.text((360, 792), "12:00 PM", fill=(218, 18, 36, 255), font=_font(118), anchor="mm")
    p_expel = PROPS_TEX_DIR / "expelled_slip.png"
    im2.save(p_expel, "PNG")
    out["expelled_slip"] = str(p_expel)

    # 3. Honor Certificate (760x640) — Giant unmistakable "A+" award!
    im3 = Image.new("RGBA", (760, 640), (255, 252, 238, 255))
    d3 = ImageDraw.Draw(im3)
    d3.rounded_rectangle([18, 18, 742, 622], radius=24, outline=(218, 160, 28, 255), width=22)
    d3.rounded_rectangle([48, 48, 712, 592], radius=14, outline=(36, 98, 178, 255), width=8)
    d3.text((380, 118), "HONOR AWARD", fill=(24, 66, 134, 255), font=_font(68), anchor="mm")
    d3.text((380, 190), "MODEL STUDENT: MARCUS", fill=(42, 36, 32, 255), font=_font(40), anchor="mm")
    d3.ellipse([190, 228, 570, 588], fill=(255, 224, 72, 255), outline=(204, 128, 16, 255), width=16)
    d3.text((380, 408), "A+", fill=(208, 24, 34, 255), font=_font(215), anchor="mm")
    p_aplus = PROPS_TEX_DIR / "aplus_cert.png"
    im3.save(p_aplus, "PNG")
    out["aplus_cert"] = str(p_aplus)

    print(f"Generated {len(out)} bold high-contrast 2D prop textures in {PROPS_TEX_DIR}")
    return out


# ---------------------------------------------------------------------------
# Blender 3D Prop Builders (only imported inside Blender runtime!)
# ---------------------------------------------------------------------------
def _props_col(scene):
    import bpy

    c = bpy.data.collections.get("80_Campus_Cast")
    if c is None:
        c = bpy.data.collections.new("80_Campus_Cast")
        scene.collection.children.link(c)
    return c


def make_emissive_mat(name: str, rgb: tuple[float, float, float], strength: float = 5.0, alpha: float = 1.0):
    import bpy

    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.35
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def make_additive_beam_mat(name: str, rgb: tuple[float, float, float], strength: float = 0.16, fresnel_power: float = 2.0):
    """Noise-free silky anime additive light beam (Transparent + subtle Emission faded smoothly toward edges)."""
    import bpy

    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    add = nt.nodes.new("ShaderNodeAddShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    emit = nt.nodes.new("ShaderNodeEmission")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    inv = nt.nodes.new("ShaderNodeMath")
    pw = nt.nodes.new("ShaderNodeMath")
    mul = nt.nodes.new("ShaderNodeMath")

    lw.inputs["Blend"].default_value = 0.45
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    pw.operation = "POWER"
    pw.inputs[1].default_value = fresnel_power
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = strength
    emit.inputs["Color"].default_value = (*rgb, 1.0)

    nt.links.new(lw.outputs["Facing"], inv.inputs[1])
    nt.links.new(inv.outputs["Value"], pw.inputs[0])
    nt.links.new(pw.outputs["Value"], mul.inputs[0])
    nt.links.new(mul.outputs["Value"], emit.inputs["Strength"])
    nt.links.new(trans.outputs["BSDF"], add.inputs[0])
    nt.links.new(emit.outputs["Emission"], add.inputs[1])
    nt.links.new(add.outputs["Shader"], out.inputs["Surface"])
    return m


def make_fresnel_shockwave_mat(name: str, rgb: tuple[float, float, float], strength: float = 9.0, power: float = 3.2):
    """Crystal-clear Fresnel rim-only energy shell — keeps characters inside 100% sharply visible!"""
    import bpy

    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    add = nt.nodes.new("ShaderNodeAddShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    emit = nt.nodes.new("ShaderNodeEmission")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    pw = nt.nodes.new("ShaderNodeMath")
    mul = nt.nodes.new("ShaderNodeMath")

    lw.inputs["Blend"].default_value = 0.50
    pw.operation = "POWER"
    pw.inputs[1].default_value = power
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = strength
    emit.inputs["Color"].default_value = (*rgb, 1.0)

    # LayerWeight.Facing is 0 at center, 1 at silhouette grazing edges -> pure glowing rim!
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    nt.links.new(pw.outputs["Value"], mul.inputs[0])
    nt.links.new(mul.outputs["Value"], emit.inputs["Strength"])
    nt.links.new(trans.outputs["BSDF"], add.inputs[0])
    nt.links.new(emit.outputs["Emission"], add.inputs[1])
    nt.links.new(add.outputs["Shader"], out.inputs["Surface"])
    return m


def make_image_card_mat(name: str, image_path: Path, emit_strength: float = 0.45):
    import bpy

    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(image_path), check_existing=True)
    img.reload()
    tex.image = img
    bsdf.inputs["Roughness"].default_value = 0.40
    bsdf.inputs["Emission Strength"].default_value = emit_strength
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def build_glowing_shadow_disc(
    name: str,
    color_rgb: tuple[float, float, float],
    radius_x: float = 0.52,
    radius_y: float = 1.05,
    emit_strength: float = 4.5,
    scene=None,
):
    import bpy

    scene = scene or bpy.context.scene
    col = _props_col(scene)
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)

    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=1.0, depth=0.012, location=(0, 0, 0.014))
    outer = bpy.context.active_object
    outer.name = f"{name}_Rim"
    outer.scale = (radius_x, radius_y, 1.0)
    outer.data.materials.append(make_emissive_mat(f"{name}_RimMat", color_rgb, strength=emit_strength, alpha=1.0))
    outer.parent = root
    for c in list(outer.users_collection):
        c.objects.unlink(outer)
    col.objects.link(outer)

    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.84, depth=0.016, location=(0, 0, 0.017))
    inner = bpy.context.active_object
    inner.name = f"{name}_Core"
    inner.scale = (radius_x, radius_y, 1.0)
    core_rgb = (color_rgb[0] * 0.14, color_rgb[1] * 0.14, color_rgb[2] * 0.16)
    inner.data.materials.append(make_emissive_mat(f"{name}_CoreMat", core_rgb, strength=0.35, alpha=1.0))
    inner.parent = root
    for c in list(inner.users_collection):
        c.objects.unlink(inner)
    col.objects.link(inner)

    return {"root": root, "outer": outer, "inner": inner}


def build_textured_card(
    name: str,
    image_path: Path,
    width: float,
    height: float,
    thickness: float = 0.015,
    emit_strength: float = 0.45,
    scene=None,
):
    import bpy

    scene = scene or bpy.context.scene
    col = _props_col(scene)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (width, height, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    obj.data.materials.append(make_image_card_mat(f"{name}_Mat", image_path, emit_strength=emit_strength))
    if thickness > 0.002:
        mod = obj.modifiers.new("Solidify", "SOLIDIFY")
        mod.thickness = thickness
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def build_kebab_skewer(name: str = "Prop_KebabSkewer", scene=None):
    import bpy

    scene = scene or bpy.context.scene
    col = _props_col(scene)
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)

    def _mat(mname, rgb, rough=0.45, emit=0.0):
        m = bpy.data.materials.get(mname) or bpy.data.materials.new(mname)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        if emit > 0:
            bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit
        return m

    m_stick = _mat("Kebab_Stick", (0.76, 0.58, 0.34), 0.65)
    m_meat = _mat("Kebab_Meat", (0.64, 0.24, 0.09), 0.28, emit=0.22)
    m_veg = _mat("Kebab_Pepper", (0.20, 0.72, 0.22), 0.35, emit=0.14)
    m_gold = _mat("Kebab_Glaze", (0.98, 0.62, 0.14), 0.22, emit=0.52)

    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.011, depth=0.48, location=(0, 0, 0.24))
    stick = bpy.context.active_object
    stick.name = f"{name}_Stick"
    stick.data.materials.append(m_stick)
    stick.parent = root

    pieces = [
        (0.17, (0.074, 0.074, 0.060), m_meat),
        (0.24, (0.068, 0.068, 0.036), m_veg),
        (0.31, (0.078, 0.078, 0.064), m_gold),
        (0.38, (0.072, 0.072, 0.058), m_meat),
    ]
    objs = [stick]
    for idx, (z, sc, mat) in enumerate(pieces):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1.0, location=(0, 0, z))
        p = bpy.context.active_object
        p.name = f"{name}_Chunk{idx}"
        p.scale = sc
        p.data.materials.append(mat)
        p.parent = root
        objs.append(p)

    for o in objs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    return root


def build_gym_breaker_box(name: str = "Prop_GymBreaker", location=(136.6, 125.6, 1.55), scene=None):
    import bpy

    scene = scene or bpy.context.scene
    col = _props_col(scene)
    root = bpy.data.objects.new(name, None)
    root.location = location
    col.objects.link(root)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    box = bpy.context.active_object
    box.name = f"{name}_Box"
    box.scale = (0.44, 0.18, 0.62)
    box.data.materials.append(make_emissive_mat(f"{name}_Steel", (0.28, 0.34, 0.42), strength=0.12, alpha=1.0))
    box.parent = root

    # Stand post down to gym floor so breaker never floats in mid-air!
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.055, depth=1.35, location=(0, 0, -0.72))
    post = bpy.context.active_object
    post.name = f"{name}_Post"
    post.data.materials.append(make_emissive_mat(f"{name}_PostMat", (0.18, 0.20, 0.24), strength=0.05, alpha=1.0))
    post.parent = root

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.28, -0.04, 0.08))
    lever = bpy.context.active_object
    lever.name = f"{name}_Lever"
    lever.scale = (0.16, 0.06, 0.30)
    lever.data.materials.append(make_emissive_mat(f"{name}_RedLever", (1.0, 0.14, 0.16), strength=1.8, alpha=1.0))
    lever.parent = root

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.052, location=(0, -0.10, 0.20))
    led = bpy.context.active_object
    led.name = f"{name}_LED"
    led.data.materials.append(make_emissive_mat(f"{name}_LEDMat", (0.20, 1.0, 0.45), strength=7.5, alpha=1.0))
    led.parent = root

    for o in (box, post, lever, led):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    return {"root": root, "lever": lever, "led": led}


def build_swap_flash_orb(name: str = "Prop_SwapFlashOrb", scene=None):
    """Crystal-clear Fresnel rim-only energy shell + glowing floor shockwave ring + burst Point light!"""
    import bpy

    scene = scene or bpy.context.scene
    col = _props_col(scene)
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1.0, location=(0, 0, 0.72))
    orb = bpy.context.active_object
    orb.name = f"{name}_Sphere"
    for p in orb.data.polygons:
        p.use_smooth = True
    orb.data.materials.append(make_fresnel_shockwave_mat(f"{name}_OrbMat", (1.0, 0.80, 0.22), strength=11.0, power=3.4))
    orb.visible_shadow = False
    orb.parent = root

    bpy.ops.mesh.primitive_torus_add(major_radius=1.10, minor_radius=0.055, location=(0, 0, 0.08))
    ring = bpy.context.active_object
    ring.name = f"{name}_Ring"
    for p in ring.data.polygons:
        p.use_smooth = True
    ring.data.materials.append(make_emissive_mat(f"{name}_RingMat", (1.0, 0.36, 0.16), strength=14.0, alpha=1.0))
    ring.visible_shadow = False
    ring.parent = root

    # Golden burst Point Light so characters inside get illuminated with warm cinema rim light!
    pl_data = bpy.data.lights.new(f"{name}_Light", type="POINT")
    pl_data.energy = 1600.0
    pl_data.color = (1.0, 0.76, 0.28)
    pl_data.shadow_soft_size = 0.6
    pl = bpy.data.objects.new(f"{name}_Light", pl_data)
    pl.location = (0, 0, 0.95)
    pl.parent = root

    for o in (orb, ring, pl):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    return {"root": root, "orb": orb, "ring": ring, "light": pl}
