"""
Stylized 3D/2D VFX Library for HCMUE Campus Studio V2 (`vfx_lib.py`).

Implements Section 5 of `docs/MOTION_CAMERA_VFX_BIBLE.md` & `docs/MOTION_PATTERNS.json`:
  1. `spawn_impact_flash`       — Additive screen-space radial flash wash (`mref02` 02.25s, 3-5f decay)
  2. `spawn_slash_arc_3d`       — Tapering 3D curved emissive action/slash crescent (`mref01` 20.25s, 5-6f)
  3. `spawn_particle_burst`     — Radial 3D geometric particle burst (`gold_squares`, `dust_puffs`, `coins`)
  4. `spawn_comic_popup`        — Billboard speech bubble, diegetic `$45,000` price tag + tether, `!`, `?`,
                                   anger vein, or breath puff with 3-frame `1.12x` overshoot pop-in!
  5. `spawn_speedlines_overlay` — Radial anime action speedlines framing the lens perimeter!
  6. `apply_pov_world_blur`     — Blender 5.2 Compositor selective optical blur (`mref02` 07.25s POV!)
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Any

try:
    import bpy
    from mathutils import Vector
except ImportError:
    bpy = None  # type: ignore[assignment]
    Vector = None  # type: ignore[assignment]

REPO_ROOT = Path(__file__).resolve().parents[5]
VFX_TEX_DIR = REPO_ROOT / "assets" / "campus_studio" / "vfx_sprites"


def _vfx_col(scene: bpy.types.Scene) -> bpy.types.Collection:
    c = bpy.data.collections.get("85_Campus_VFX")
    if c is None:
        c = bpy.data.collections.new("85_Campus_VFX")
        scene.collection.children.link(c)
    return c


def _link_only(obj: bpy.types.Object, col: bpy.types.Collection) -> None:
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def _key_visibility(obj: bpy.types.Object, start_frame: int, end_frame: int) -> None:
    """Animate object cleanly visible strictly on `[start_frame, end_frame]`."""
    for f, hide in ((start_frame - 1, True), (start_frame, False), (end_frame, False), (end_frame + 1, True)):
        obj.hide_render = hide
        obj.hide_viewport = hide
        obj.keyframe_insert(data_path="hide_render", frame=f)
        obj.keyframe_insert(data_path="hide_viewport", frame=f)


def _make_additive_vfx_mat(name: str, rgb: tuple[float, float, float], strength: float = 4.0) -> bpy.types.Material:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    add = nt.nodes.new("ShaderNodeAddShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.name = "VFX_Emit"
    emit.inputs["Color"].default_value = (*rgb, 1.0)
    emit.inputs["Strength"].default_value = float(strength)
    nt.links.new(trans.outputs["BSDF"], add.inputs[0])
    nt.links.new(emit.outputs["Emission"], add.inputs[1])
    nt.links.new(add.outputs["Shader"], out.inputs["Surface"])
    return m


def _make_solid_emit_mat(name: str, rgb: tuple[float, float, float], strength: float = 8.0, rough: float = 0.25) -> bpy.types.Material:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = float(strength)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


# ---------------------------------------------------------------------------
# 1. IMPACT FLASH FRAME (`mref02` 02.25s — Additive 3-5f Full-Frame Wash!)
# ---------------------------------------------------------------------------
def spawn_impact_flash(
    scene: bpy.types.Scene,
    cam: bpy.types.Object,
    *,
    color_rgb: tuple[float, float, float] = (1.0, 0.84, 0.35),
    start_frame: int = 1,
    duration_frames: int = 5,
    peak_strength: float = 1.65,
    name: str = "VFX_ImpactFlash",
) -> bpy.types.Object:
    """Parent a thin additive flash plane just in front of `cam` that peaks on `start_frame` and decays smoothly."""
    col = _vfx_col(scene)
    bpy.ops.mesh.primitive_plane_add(size=1.2, location=(0.0, 0.0, -0.35))
    plane = bpy.context.active_object
    plane.name = name
    plane.parent = cam
    plane.visible_shadow = False
    _link_only(plane, col)

    mat = _make_additive_vfx_mat(f"{name}_Mat", color_rgb, strength=peak_strength)
    plane.data.materials.append(mat)
    emit_node = mat.node_tree.nodes["VFX_Emit"]

    # Peak immediately on start_frame -> exponential decay over duration_frames!
    for i in range(duration_frames + 1):
        u = i / float(max(1, duration_frames))
        val = peak_strength * ((1.0 - u) ** 2.0)
        emit_node.inputs["Strength"].default_value = val
        emit_node.inputs["Strength"].keyframe_insert(data_path="default_value", frame=start_frame + i)

    _key_visibility(plane, start_frame, start_frame + duration_frames)
    return plane


# ---------------------------------------------------------------------------
# 2. 3D CURVED ANIME SLASH / SMEAR ARC (`mref01` 20.25s — 5-6f Lifetime!)
# ---------------------------------------------------------------------------
def spawn_slash_arc_3d(
    scene: bpy.types.Scene,
    location: tuple[float, float, float],
    *,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    radius: float = 1.15,
    width: float = 0.24,
    arc_deg: float = 135.0,
    color_rgb: tuple[float, float, float] = (0.96, 0.98, 1.0),
    start_frame: int = 1,
    lifetime_frames: int = 6,
    name: str = "VFX_SlashArc",
) -> bpy.types.Object:
    """Procedural tapering curved crescent mesh slicing cleanly through 3D space over 5–6 frames!"""
    col = _vfx_col(scene)
    segs = 18
    verts = []
    faces = []
    half_rad = math.radians(arc_deg) * 0.5
    for i in range(segs + 1):
        u = i / float(segs)
        ang = -half_rad + u * 2.0 * half_rad
        # Sharp tapered ends, fat luminous center (classic anime crescent!)
        taper = math.sin(math.pi * u) ** 0.85
        r_in = radius - width * taper * 0.65
        r_out = radius + width * taper * 0.35
        verts.append((r_in * math.cos(ang), r_in * math.sin(ang), 0.0))
        verts.append((r_out * math.cos(ang), r_out * math.sin(ang), 0.0))
        if i < segs:
            b = i * 2
            faces.append((b, b + 1, b + 3, b + 2))

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.visible_shadow = False
    obj.data.materials.append(_make_solid_emit_mat(f"{name}_Mat", color_rgb, strength=11.0))
    col.objects.link(obj)

    # Snappy sweep rotation + scale pop -> dissolve!
    base_rz = math.radians(rot_deg[2])
    obj.scale = (0.35, 0.35, 1.0)
    obj.rotation_euler.z = base_rz - math.radians(32.0)
    obj.keyframe_insert("scale", frame=start_frame)
    obj.keyframe_insert("rotation_euler", frame=start_frame)

    mid = start_frame + max(1, lifetime_frames // 2)
    obj.scale = (1.12, 1.12, 1.0)
    obj.rotation_euler.z = base_rz + math.radians(14.0)
    obj.keyframe_insert("scale", frame=mid)
    obj.keyframe_insert("rotation_euler", frame=mid)

    end = start_frame + lifetime_frames
    obj.scale = (1.28, 0.12, 1.0)
    obj.rotation_euler.z = base_rz + math.radians(42.0)
    obj.keyframe_insert("scale", frame=end)
    obj.keyframe_insert("rotation_euler", frame=end)

    _key_visibility(obj, start_frame, end)
    return obj


# ---------------------------------------------------------------------------
# 3. RADIAL 3D PARTICLE BURST (`gold_squares`, `dust_puffs`, `coins`)
# ---------------------------------------------------------------------------
def spawn_particle_burst(
    scene: bpy.types.Scene,
    location: tuple[float, float, float],
    *,
    style: str = "gold_squares",
    count: int = 14,
    radius_m: float = 0.85,
    start_frame: int = 1,
    lifetime_frames: int = 9,
    seed: int = 42,
    name: str = "VFX_Burst",
) -> bpy.types.Object:
    """Spawn an explosive 3D geometric burst (pixel sparkles, foot-skid dust puffs, or spinning gold coins)."""
    col = _vfx_col(scene)
    rng = random.Random(seed)
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    col.objects.link(root)

    if style == "dust_puffs":
        mat = _make_solid_emit_mat(f"{name}_DustMat", (0.86, 0.83, 0.78), strength=0.35, rough=0.85)
    elif style == "coins":
        mat = _make_solid_emit_mat(f"{name}_CoinMat", (1.0, 0.78, 0.16), strength=3.5, rough=0.18)
    else:  # gold_squares (`mref02` 09.00s signature pixel sparkles!)
        mat = _make_solid_emit_mat(f"{name}_SparkMat", (1.0, 0.86, 0.24), strength=9.5, rough=0.20)

    end = start_frame + lifetime_frames
    for i in range(count):
        if style == "dust_puffs":
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rng.uniform(0.06, 0.12))
        elif style == "coins":
            bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.055, depth=0.014)
        else:
            bpy.ops.mesh.primitive_cube_add(size=rng.uniform(0.045, 0.085))
        p = bpy.context.active_object
        p.name = f"{name}_P{i:02d}"
        p.parent = root
        p.visible_shadow = False
        p.data.materials.append(mat)
        _link_only(p, col)

        ang = (2.0 * math.pi * i / count) + rng.uniform(-0.22, 0.22)
        dist = radius_m * rng.uniform(0.55, 1.15)
        vz = rng.uniform(0.18, 0.85) if style != "dust_puffs" else rng.uniform(0.05, 0.35)
        dx, dy = math.cos(ang) * dist, math.sin(ang) * dist

        p.location = Vector((0.0, 0.0, 0.0))
        p.scale = (0.2, 0.2, 0.2)
        p.rotation_euler = (0.0, 0.0, 0.0)
        p.keyframe_insert("location", frame=start_frame)
        p.keyframe_insert("scale", frame=start_frame)
        p.keyframe_insert("rotation_euler", frame=start_frame)

        mid = start_frame + max(2, lifetime_frames // 2)
        p.location = Vector((dx * 0.72, dy * 0.72, vz))
        p.scale = (1.15, 1.15, 1.15)
        p.rotation_euler = (rng.uniform(-3, 3), rng.uniform(-3, 3), rng.uniform(-3, 3))
        p.keyframe_insert("location", frame=mid)
        p.keyframe_insert("scale", frame=mid)
        p.keyframe_insert("rotation_euler", frame=mid)

        # Gravity arc down & shrink out
        p.location = Vector((dx, dy, max(0.02, vz - (0.45 if style == "coins" else 0.12))))
        p.scale = (0.02, 0.02, 0.02)
        p.rotation_euler = (rng.uniform(-6, 6), rng.uniform(-6, 6), rng.uniform(-6, 6))
        p.keyframe_insert("location", frame=end)
        p.keyframe_insert("scale", frame=end)
        p.keyframe_insert("rotation_euler", frame=end)
        _key_visibility(p, start_frame, end)

    return root


# ---------------------------------------------------------------------------
# 4. COMIC POP-UPS & DIEGETIC TAGS (3-Frame 1.12x Overshoot Pop-In!)
# ---------------------------------------------------------------------------
def generate_comic_popup_textures() -> dict[str, str]:
    """Generate crisp transparent RGBA comic VFX sprites in `assets/campus_studio/vfx_sprites/` (run outside Blender)."""
    from PIL import Image, ImageDraw, ImageFont

    VFX_TEX_DIR.mkdir(parents=True, exist_ok=True)
    font_p = REPO_ROOT / "tools" / "roblox_native" / "town-story-engine" / "assets" / "fonts" / "Montserrat-900.ttf"
    f_big = ImageFont.truetype(str(font_p), 210) if font_p.exists() else ImageFont.load_default()
    f_med = ImageFont.truetype(str(font_p), 96) if font_p.exists() else ImageFont.load_default()
    out: dict[str, str] = {}

    def _save(im, name):
        p = VFX_TEX_DIR / f"{name}.png"
        im.save(p, "PNG")
        out[name] = str(p)

    # 1. Exclamation ("!")
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((256, 256), "!", fill=(255, 62, 72, 255), font=f_big, anchor="mm", stroke_width=18, stroke_fill=(20, 14, 24, 255))
    _save(im, "exclamation")

    # 2. Question ("?")
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((256, 256), "?", fill=(255, 224, 72, 255), font=f_big, anchor="mm", stroke_width=18, stroke_fill=(20, 14, 24, 255))
    _save(im, "question")

    # 3. Anime Anger Vein (classic 4-curve red cross mark)
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col = (242, 46, 58, 255)
    for box, s0, s1 in (
        ([80, 80, 240, 240], 0, 90),
        ([272, 80, 432, 240], 90, 180),
        ([80, 272, 240, 432], 270, 360),
        ([272, 272, 432, 432], 180, 270),
    ):
        d.arc(box, start=s0, end=s1, fill=(24, 14, 22, 255), width=36)
        d.arc(box, start=s0, end=s1, fill=col, width=22)
    _save(im, "anger_vein")

    # 4. Crisp Speech Bubble template (inspired by mref04 20.5s "Keep it.")
    im = Image.new("RGBA", (768, 384), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([32, 24, 736, 276], radius=64, fill=(255, 255, 255, 255), outline=(22, 18, 30, 255), width=16)
    d.polygon([(310, 268), (384, 364), (434, 268)], fill=(255, 255, 255, 255))
    d.line([(310, 272), (384, 364), (434, 272)], fill=(22, 18, 30, 255), width=16)
    d.text((384, 148), "WAIT A SEC!", fill=(20, 16, 28, 255), font=f_med, anchor="mm")
    _save(im, "speech_bubble")

    # 5. Diegetic Floating Price Tag ("$45,000" inspired by mref02 09.5s!)
    im = Image.new("RGBA", (768, 320), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([24, 24, 744, 220], radius=36, fill=(20, 18, 28, 230), outline=(255, 212, 64, 255), width=14)
    d.text((384, 122), "$45,000", fill=(255, 224, 82, 255), font=f_med, anchor="mm", stroke_width=6, stroke_fill=(24, 16, 10, 255))
    # Tether line + glowing white dot below
    d.line([(384, 220), (384, 294)], fill=(255, 230, 110, 255), width=10)
    d.ellipse([364, 278, 404, 318], fill=(255, 255, 255, 255))
    _save(im, "price_tag")

    # 6. Radial Anime Speedlines (1080x1920 transparent center, dense crisp streaks around edges!)
    im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rng = random.Random(99)
    cx, cy = 540, 960
    for i in range(96):
        ang = (2.0 * math.pi * i / 96.0) + rng.uniform(-0.02, 0.02)
        r0 = rng.uniform(520, 740)
        r1 = 1320.0
        w = rng.randint(5, 16)
        x0, y0 = cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)
        x1, y1 = cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)
        alpha = rng.randint(155, 235)
        d.line([(x0, y0), (x1, y1)], fill=(255, 255, 255, alpha), width=w)
    _save(im, "speedlines")

    print(f"Generated {len(out)} stylized VFX RGBA sprites in {VFX_TEX_DIR}")
    return out


def spawn_comic_popup(
    scene: bpy.types.Scene,
    location: tuple[float, float, float],
    cam: bpy.types.Object,
    *,
    kind: str = "exclamation",
    width_m: float = 0.55,
    start_frame: int = 1,
    duration_frames: int = 28,
    name: str | None = None,
) -> bpy.types.Object:
    """Spawn a camera-facing RGBA comic popup (`exclamation`, `question`, `anger_vein`, `speech_bubble`, `price_tag`) with 3-frame `1.12x` overshoot pop-in!"""
    col = _vfx_col(scene)
    img_path = VFX_TEX_DIR / f"{kind}.png"
    if not img_path.exists():
        raise FileNotFoundError(f"Run generate_comic_popup_textures() first — missing {img_path}")
    img = bpy.data.images.load(str(img_path), check_existing=True)
    aspect = img.size[1] / float(max(1, img.size[0])) if img.size[0] else 1.0

    nm = name or f"VFX_Popup_{kind}_{start_frame}"
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = nm
    obj.visible_shadow = False
    _link_only(obj, col)

    # Track camera automatically so billboard ALWAYS faces lens crisply!
    con = obj.constraints.new("TRACK_TO")
    con.target = cam
    con.track_axis = "TRACK_Z"
    con.up_axis = "UP_Y"

    mat = bpy.data.materials.new(f"{nm}_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"
    bsdf.inputs["Roughness"].default_value = 0.4
    bsdf.inputs["Emission Strength"].default_value = 0.95
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    obj.data.materials.append(mat)

    # 3-frame Snappy Overshoot Pop-In (`0.05 -> 1.12 -> 1.00`) matching MOTION_PATTERNS.json!
    sx, sy = width_m, width_m * aspect
    for df, mult in ((0, 0.08), (2, 1.14), (4, 1.00), (max(5, duration_frames - 2), 1.00), (duration_frames, 0.05)):
        obj.scale = (sx * mult, sy * mult, 1.0)
        obj.keyframe_insert("scale", frame=start_frame + df)

    _key_visibility(obj, start_frame, start_frame + duration_frames)
    return obj


# ---------------------------------------------------------------------------
# 5. RADIAL ANIME SPEEDLINES OVERLAY (Lens-Locked Perimeter Action Streaks!)
# ---------------------------------------------------------------------------
def spawn_speedlines_overlay(
    scene: bpy.types.Scene,
    cam: bpy.types.Object,
    *,
    start_frame: int = 1,
    duration_frames: int = 14,
    name: str = "VFX_Speedlines",
) -> bpy.types.Object:
    """Mount animated flickering radial anime speedlines cleanly around the 9:16 lens perimeter."""
    col = _vfx_col(scene)
    img_path = VFX_TEX_DIR / "speedlines.png"
    if not img_path.exists():
        raise FileNotFoundError(f"Run generate_comic_popup_textures() first — missing {img_path}")
    img = bpy.data.images.load(str(img_path), check_existing=True)

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.0, -0.50))
    obj = bpy.context.active_object
    obj.name = name
    obj.parent = cam
    obj.scale = (0.42, 0.74, 1.0)
    obj.visible_shadow = False
    _link_only(obj, col)

    mat = bpy.data.materials.new(f"{name}_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    bsdf.inputs["Emission Strength"].default_value = 1.6
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    obj.data.materials.append(mat)

    # Energetic 2-frame step-jitter rotation so lines pulse like hand-drawn anime!
    for f in range(start_frame, start_frame + duration_frames + 1, 2):
        obj.rotation_euler = (0.0, 0.0, math.radians(((f - start_frame) * 19) % 360))
        obj.keyframe_insert("rotation_euler", frame=f)

    _key_visibility(obj, start_frame, start_frame + duration_frames)
    return obj


# ---------------------------------------------------------------------------
# 6. SELECTIVE WORLD BLUR POV (`mref02` 07.25s — Blender 5.2 Compositor Blur!)
# ---------------------------------------------------------------------------
def apply_pov_world_blur(scene: bpy.types.Scene, strength_px: float = 28.0, active: bool = True) -> bool:
    """
    Toggle a clean Gaussian optical blur inside Blender 5.2's `scene.compositing_node_group`
    for 1st-person blurred-vision POV shots (`mref02` 07.25s)!
    """
    ng = getattr(scene, "compositing_node_group", None)
    if ng is None:
        return False
    blur = ng.nodes.get("VFX_POVBlur")
    if not active:
        if blur is not None and "Size" in blur.inputs:
            blur.inputs["Size"].default_value = (0.0, 0.0)
        return True

    if blur is None:
        # Insert Blur node right before the Group Output node
        gout = next((n for n in ng.nodes if n.type == "GROUP_OUTPUT"), None)
        if gout is None or not gout.inputs or not gout.inputs[0].is_linked:
            return False
        src_socket = gout.inputs[0].links[0].from_socket
        ng.links.remove(gout.inputs[0].links[0])
        blur = ng.nodes.new("CompositorNodeBlur")
        blur.name = "VFX_POVBlur"
        if "Type" in blur.inputs:
            blur.inputs["Type"].default_value = "Fast Gaussian"
        ng.links.new(src_socket, blur.inputs["Image"])
        ng.links.new(blur.outputs["Image"], gout.inputs[0])

    if "Size" in blur.inputs:
        blur.inputs["Size"].default_value = (float(strength_px), float(strength_px))
    return True


if __name__ == "__main__":
    generate_comic_popup_textures()
