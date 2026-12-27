"""
Reusable 3D Props & Procedural Signage Textures for Episode 02 ("EVERYBODY PARTIES EXCEPT ME")
and future HCMUE-in-3D Campus Studio V2 productions.

All textures use bold Montserrat-900 typography (zero blurry bitmap fallbacks).
All 3D materials respect the Studio V2 Golden Standard (AgX-safe albedos <= 0.78, emissive bloom accents).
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
    bpy = None  # Allow texture generation outside Blender (in packages/pipeline/.venv)
    Vector = None

REPO_ROOT = Path(__file__).resolve().parents[5]
EP02_TEX_DIR = REPO_ROOT / "assets" / "campus_studio" / "props_ep02"
VFX_TEX_DIR = REPO_ROOT / "assets" / "campus_studio" / "vfx_sprites"
FONT_BOLD = REPO_ROOT / "tools" / "roblox_native" / "town-story-engine" / "assets" / "fonts" / "Montserrat-900.ttf"


# ---------------------------------------------------------------------------
# 1. Crisp Montserrat-900 Texture Generator (Run in packages/pipeline/.venv)
# ---------------------------------------------------------------------------
def generate_ep02_textures() -> dict[str, str]:
    from PIL import Image, ImageDraw, ImageFont

    EP02_TEX_DIR.mkdir(parents=True, exist_ok=True)
    VFX_TEX_DIR.mkdir(parents=True, exist_ok=True)

    def _font(sz: int):
        return ImageFont.truetype(str(FONT_BOLD), sz) if FONT_BOLD.exists() else ImageFont.load_default()

    out: dict[str, str] = {}

    # 1. "HUSS!" Comic Popup Sprite (saved directly into vfx_sprites so spawn_comic_popup("huss") works!)
    im = Image.new("RGBA", (768, 384), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Jagged comic starburst behind text
    cx, cy = 384, 192
    pts = []
    for i in range(24):
        ang = 2.0 * math.pi * i / 24.0
        rx = 340 if i % 2 == 0 else 235
        ry = 160 if i % 2 == 0 else 108
        pts.append((cx + rx * math.cos(ang), cy + ry * math.sin(ang)))
    d.polygon(pts, fill=(255, 214, 48, 245), outline=(20, 14, 24, 255))
    d.line(pts + [pts[0]], fill=(20, 14, 24, 255), width=12)
    d.text((cx, cy - 6), "HUSS!", fill=(255, 52, 42, 255), font=_font(162), anchor="mm", stroke_width=14, stroke_fill=(255, 255, 255, 255))
    p_huss = VFX_TEX_DIR / "huss.png"
    im.save(p_huss, "PNG")
    out["huss"] = str(p_huss)

    # 2. "CAMPUS PARTY GAME" Overhead Yellow Banner
    im = Image.new("RGB", (1280, 320), (242, 196, 36))
    d = ImageDraw.Draw(im)
    d.rectangle([16, 16, 1264, 304], outline=(24, 20, 34), width=16)
    d.rectangle([34, 34, 1246, 286], outline=(228, 62, 54), width=8)
    d.text((640, 160), "CAMPUS PARTY GAME", fill=(24, 20, 34), font=_font(92), anchor="mm", stroke_width=5, stroke_fill=(255, 248, 210))
    p_ban = EP02_TEX_DIR / "banner_campus_party.png"
    im.save(p_ban, "PNG")
    out["banner_campus_party"] = str(p_ban)

    # 3. Stadium LED Scoreboards (`PARTY 0 - LEO 0 / 18 / 50`)
    for leo_score in (0, 18, 50):
        im = Image.new("RGB", (1024, 420), (14, 16, 24))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([14, 14, 1010, 406], radius=24, fill=(18, 22, 34), outline=(72, 86, 120), width=10)
        # Header bar
        d.rectangle([32, 32, 992, 104], fill=(28, 36, 56))
        d.text((512, 68), "SAN M COURT · SCOREBOARD", fill=(220, 232, 255), font=_font(38), anchor="mm")
        # Left box: PARTY
        d.rounded_rectangle([54, 130, 468, 376], radius=16, fill=(10, 12, 18), outline=(240, 74, 84), width=6)
        d.text((261, 174), "PARTY", fill=(255, 118, 124), font=_font(48), anchor="mm")
        d.text((261, 290), "00", fill=(255, 76, 86), font=_font(132), anchor="mm")
        # Right box: LEO
        col_hi = (88, 245, 162) if leo_score >= 50 else (255, 214, 68)
        d.rounded_rectangle([556, 130, 970, 376], radius=16, fill=(10, 12, 18), outline=col_hi, width=6)
        d.text((763, 174), "LEO", fill=(168, 226, 255), font=_font(48), anchor="mm")
        d.text((763, 290), f"{leo_score:02d}", fill=col_hi, font=_font(132), anchor="mm")
        # Center VS dot
        d.text((512, 260), "-", fill=(180, 195, 225), font=_font(86), anchor="mm")
        p_sb = EP02_TEX_DIR / f"scoreboard_0_{leo_score}.png"
        im.save(p_sb, "PNG")
        out[f"scoreboard_0_{leo_score}"] = str(p_sb)

    # 4. Glowing Lit Window Silhouette Texture (Students Grinding in Library Tower G!)
    im = Image.new("RGB", (512, 512), (255, 208, 108))
    d = ImageDraw.Draw(im)
    # Warm radial glow gradient effect via layered rectangles
    d.rectangle([0, 0, 512, 512], fill=(255, 196, 88))
    d.rectangle([28, 28, 484, 484], fill=(255, 224, 136))
    # Dark grinding silhouette (person lifting / boxing / strumming)
    sil = (28, 24, 38)
    d.ellipse([206, 110, 306, 210], fill=sil)  # head
    d.rounded_rectangle([186, 212, 326, 440], radius=28, fill=sil)  # torso
    d.line([(195, 250), (118, 165), (156, 118)], fill=sil, width=36)  # left raised arm
    d.line([(317, 250), (394, 165), (356, 118)], fill=sil, width=36)  # right raised arm
    # Window mullions
    d.rectangle([0, 0, 512, 22], fill=(22, 26, 38))
    d.rectangle([0, 490, 512, 512], fill=(22, 26, 38))
    d.rectangle([0, 0, 22, 512], fill=(22, 26, 38))
    d.rectangle([490, 0, 512, 512], fill=(22, 26, 38))
    d.rectangle([248, 0, 264, 512], fill=(22, 26, 38))
    d.rectangle([0, 248, 512, 264], fill=(22, 26, 38))
    p_win = EP02_TEX_DIR / "window_grind_silhouette.png"
    im.save(p_win, "PNG")
    out["window_grind_silhouette"] = str(p_win)

    print(f"Generated {len(out)} Ep02 signage & VFX textures in {EP02_TEX_DIR} / {VFX_TEX_DIR}")
    return out


# ---------------------------------------------------------------------------
# 2. Blender 5.2 Reusable 3D Prop Builders
# ---------------------------------------------------------------------------
def _prop_col(scene):
    col = bpy.data.collections.get("85_Ep02_Props")
    if col is None:
        col = bpy.data.collections.new("85_Ep02_Props")
        scene.collection.children.link(col)
    return col


def _link_only(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def _mat(name: str, rgb: tuple[float, float, float], rough: float = 0.45, metal: float = 0.0, emit: float = 0.0):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def _img_emit_mat(name: str, img_path: Path, emit_strength: float = 1.15):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(img_path), check_existing=True)
    bsdf.inputs["Roughness"].default_value = 0.35
    bsdf.inputs["Emission Strength"].default_value = emit_strength
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def _add_child_mesh(parent, col, prim_fn, name: str, mat, loc=(0, 0, 0), rot_deg=(0, 0, 0), scale=(1, 1, 1), **kwargs):
    prim_fn(**kwargs)
    o = bpy.context.active_object
    o.name = name
    o.parent = parent
    o.location = Vector(loc)
    o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    o.scale = scale
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    _link_only(o, col)
    return o


def build_basketball(name: str = "Prop_Basketball", location=(0, 0, 0.13), scene=None):
    scene = scene or bpy.context.scene
    col = _prop_col(scene)
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    col.objects.link(root)

    m_ball = _mat(f"{name}_Orange", (0.72, 0.25, 0.04), rough=0.55)
    m_seam = _mat(f"{name}_Seam", (0.04, 0.04, 0.05), rough=0.65)
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_uv_sphere_add, f"{name}_Sphere", m_ball, segments=24, ring_count=16, radius=0.132)
    # 3 orthogonal black basketball seams
    for idx, rot in enumerate(((0, 0, 0), (90, 0, 0), (0, 90, 0))):
        _add_child_mesh(root, col, bpy.ops.mesh.primitive_torus_add, f"{name}_Seam{idx}", m_seam, rot_deg=rot, major_radius=0.132, minor_radius=0.006, major_segments=24, minor_segments=8)
    return root


def build_basketball_hoop(name: str = "Prop_HeroHoop", location=(0, 0, 0), rot_z_deg: float = 0.0, scene=None):
    """Crisp outdoor basketball hoop (3.05m regulation rim height) for unmistakable hero swish shots."""
    scene = scene or bpy.context.scene
    col = _prop_col(scene)
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    root.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    col.objects.link(root)

    m_pole = _mat(f"{name}_Pole", (0.14, 0.16, 0.22), rough=0.35, metal=0.6)
    m_board = _mat(f"{name}_Board", (0.76, 0.77, 0.78), rough=0.22)
    m_red = _mat(f"{name}_Red", (0.74, 0.12, 0.08), rough=0.35)
    m_rim = _mat(f"{name}_Rim", (0.78, 0.24, 0.04), rough=0.28, metal=0.45)
    m_net = _mat(f"{name}_Net", (0.78, 0.78, 0.78), rough=0.75)

    # Vertical stanchion & angled boom extending toward -Y
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cylinder_add, f"{name}_Post", m_pole, loc=(0, 0.65, 1.75), radius=0.09, depth=3.5)
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cube_add, f"{name}_Boom", m_pole, loc=(0, 0.30, 3.25), scale=(0.08, 0.42, 0.08))
    # Backboard facing -Y
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cube_add, f"{name}_Backboard", m_board, loc=(0, -0.05, 3.35), scale=(0.90, 0.04, 0.56))
    # Red target square on front (-Y)
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cube_add, f"{name}_SqTop", m_red, loc=(0, -0.095, 3.44), scale=(0.30, 0.008, 0.02))
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cube_add, f"{name}_SqBot", m_red, loc=(0, -0.095, 3.04), scale=(0.30, 0.008, 0.02))
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cube_add, f"{name}_SqL", m_red, loc=(-0.29, -0.095, 3.24), scale=(0.02, 0.008, 0.22))
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cube_add, f"{name}_SqR", m_red, loc=(0.29, -0.095, 3.24), scale=(0.02, 0.008, 0.22))
    # Orange rim at (0, -0.34, 3.05) + flared net cone
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_torus_add, f"{name}_Rim", m_rim, loc=(0, -0.34, 3.05), major_radius=0.23, minor_radius=0.018, major_segments=24, minor_segments=8)
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cone_add, f"{name}_Net", m_net, loc=(0, -0.34, 2.82), vertices=14, radius1=0.14, radius2=0.22, depth=0.44, end_fill_type="NOTHING")
    return root


def build_party_hat(
    name: str = "Prop_PartyHat",
    color_rgb: tuple[float, float, float] = (0.14, 0.52, 0.86),
    stripe_rgb: tuple[float, float, float] = (0.96, 0.78, 0.14),
    scale_factor: float = 1.0,
    scene=None,
):
    """Festive striped party cone + fluffy pom-pom (scale_factor=0.48 fits Milo the cat!)."""
    scene = scene or bpy.context.scene
    col = _prop_col(scene)
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)

    m_cone = _mat(f"{name}_Cone", color_rgb, rough=0.42)
    m_trim = _mat(f"{name}_Trim", stripe_rgb, rough=0.38, emit=0.18)
    r = 0.115 * scale_factor
    h = 0.28 * scale_factor
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cone_add, f"{name}_ConeM", m_cone, loc=(0, 0, h * 0.5), vertices=18, radius1=r, radius2=0.008 * scale_factor, depth=h)
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_torus_add, f"{name}_Brim", m_trim, loc=(0, 0, 0.012 * scale_factor), major_radius=r * 1.02, minor_radius=0.018 * scale_factor, major_segments=18, minor_segments=8)
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_uv_sphere_add, f"{name}_Pom", m_trim, loc=(0, 0, h + 0.025 * scale_factor), radius=0.036 * scale_factor, segments=14, ring_count=10)
    return root


def attach_prop_to_bone(prop_root, rig, bone_name: str, local_loc=(0, 0, 0), local_rot_deg=(0, 0, 0)):
    prop_root.parent = rig
    prop_root.parent_type = "BONE"
    prop_root.parent_bone = bone_name
    prop_root.location = Vector(local_loc)
    prop_root.rotation_euler = tuple(math.radians(a) for a in local_rot_deg)
    return prop_root


def build_string_lights(
    name: str,
    p_start: tuple[float, float, float],
    p_end: tuple[float, float, float],
    *,
    sag_m: float = 0.65,
    count: int = 11,
    colors: list[tuple[float, float, float]] | None = None,
    emit_strength: float = 9.0,
    add_practical_light: bool = True,
    scene=None,
):
    scene = scene or bpy.context.scene
    col = _prop_col(scene)
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)

    palette = colors or [
        (1.0, 0.86, 0.35),
        (1.0, 0.32, 0.42),
        (0.28, 0.85, 1.0),
        (0.42, 1.0, 0.58),
    ]
    a, b = Vector(p_start), Vector(p_end)
    m_wire = _mat(f"{name}_Wire", (0.06, 0.06, 0.08), rough=0.7)
    bulbs = []
    for i in range(count):
        u = i / float(max(1, count - 1))
        pt = a.lerp(b, u)
        pt.z -= 4.0 * sag_m * u * (1.0 - u)
        col_rgb = palette[i % len(palette)]
        mb = _mat(f"{name}_BulbMat_{i % len(palette)}", col_rgb, rough=0.18, emit=emit_strength)
        bulb = _add_child_mesh(root, col, bpy.ops.mesh.primitive_uv_sphere_add, f"{name}_Bulb{i:02d}", mb, loc=tuple(pt), radius=0.095, segments=12, ring_count=8)
        bulb.visible_shadow = False
        bulbs.append(bulb)
        if i < count - 1:
            u2 = (i + 1) / float(max(1, count - 1))
            pt2 = a.lerp(b, u2)
            pt2.z -= 4.0 * sag_m * u2 * (1.0 - u2)
            mid = (pt + pt2) * 0.5
            vec = pt2 - pt
            seg_len = max(0.05, vec.length)
            quat = vec.normalized().to_track_quat("Z", "Y")
            bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.014, depth=seg_len, location=mid)
            w = bpy.context.active_object
            w.name = f"{name}_Wire{i:02d}"
            w.parent = root
            w.rotation_euler = quat.to_euler()
            w.data.materials.append(m_wire)
            w.visible_shadow = False
            _link_only(w, col)

    if add_practical_light:
        mid_pt = a.lerp(b, 0.5)
        mid_pt.z -= sag_m + 0.35
        ld = bpy.data.lights.new(f"{name}_Light", type="POINT")
        ld.energy = 420.0
        ld.color = (1.0, 0.88, 0.62)
        ld.shadow_soft_size = 0.85
        lo = bpy.data.objects.new(f"{name}_Light", ld)
        lo.parent = root
        lo.location = mid_pt
        col.objects.link(lo)
    return root


def build_scoreboard_3d(name: str = "Prop_ScoreboardLED", location=(0, 0, 4.4), rot_z_deg: float = 0.0, scene=None):
    """3D Stadium LED Scoreboard with swappable 0 / 18 / 50 materials!"""
    scene = scene or bpy.context.scene
    col = _prop_col(scene)
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    root.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    col.objects.link(root)

    m_frame = _mat(f"{name}_Frame", (0.08, 0.10, 0.14), rough=0.35, metal=0.5)
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cube_add, f"{name}_Box", m_frame, loc=(0, 0.09, 0), scale=(1.75, 0.12, 0.74))

    mats = {
        score: _img_emit_mat(f"{name}_Mat_{score}", EP02_TEX_DIR / f"scoreboard_0_{score}.png", emit_strength=1.55)
        for score in (0, 18, 50)
    }
    # Screen plane facing -Y
    bpy.ops.mesh.primitive_plane_add(size=1.0)
    scr = bpy.context.active_object
    scr.name = f"{name}_Screen"
    scr.parent = root
    scr.location = Vector((0.0, -0.04, 0.0))
    scr.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    scr.scale = (3.32, 1.36, 1.0)
    scr.data.materials.append(mats[0])
    scr.visible_shadow = False
    _link_only(scr, col)
    return {"root": root, "screen": scr, "mats": mats}


def build_banner_3d(name: str = "Prop_PartyBanner", location=(0, 0, 5.8), rot_z_deg: float = 0.0, scene=None):
    scene = scene or bpy.context.scene
    col = _prop_col(scene)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_euler = (math.radians(90.0), 0.0, math.radians(rot_z_deg))
    obj.scale = (5.2, 1.30, 1.0)
    obj.data.materials.append(_img_emit_mat(f"{name}_Mat", EP02_TEX_DIR / "banner_campus_party.png", emit_strength=0.65))
    _link_only(obj, col)
    return obj


def build_dj_deck(name: str = "Prop_DJDeck", location=(0, 0, 0), rot_z_deg: float = 0.0, scene=None):
    scene = scene or bpy.context.scene
    col = _prop_col(scene)
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    root.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    col.objects.link(root)

    m_red = _mat(f"{name}_Red", (0.68, 0.12, 0.14), rough=0.35)
    m_dark = _mat(f"{name}_Dark", (0.08, 0.09, 0.12), rough=0.32, metal=0.3)
    m_silver = _mat(f"{name}_Platter", (0.58, 0.62, 0.68), rough=0.22, metal=0.8)
    m_glow = _mat(f"{name}_Glow", (0.18, 0.88, 1.0), rough=0.2, emit=6.5)

    # DJ table booth (clean waist height so DJ torso & shocked face read 100% clearly!)
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cube_add, f"{name}_Booth", m_red, loc=(0, 0, 0.42), scale=(0.82, 0.34, 0.42))
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cube_add, f"{name}_Top", m_dark, loc=(0, 0, 0.86), scale=(0.86, 0.38, 0.04))
    # Dual vinyl platters + cyan LED strip
    for sx in (-0.38, 0.38):
        _add_child_mesh(root, col, bpy.ops.mesh.primitive_cylinder_add, f"{name}_Platter_{sx}", m_silver, loc=(sx, 0, 0.90), radius=0.19, depth=0.03)
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cube_add, f"{name}_LED", m_glow, loc=(0, -0.35, 0.64), scale=(0.68, 0.015, 0.045))
    # Twin side speakers placed wide so they frame without blocking the DJ!
    for sx in (-1.38, 1.38):
        _add_child_mesh(root, col, bpy.ops.mesh.primitive_cube_add, f"{name}_Spk_{sx}", m_dark, loc=(sx, 0.15, 0.62), scale=(0.24, 0.22, 0.62))
        _add_child_mesh(root, col, bpy.ops.mesh.primitive_torus_add, f"{name}_Cone_{sx}", m_glow, loc=(sx, -0.08, 0.78), rot_deg=(90, 0, 0), major_radius=0.13, minor_radius=0.018)
    return root


def build_round_party_table(name: str = "Prop_RoundTable", location=(0, 0, 0), cloth_rgb=(0.14, 0.42, 0.72), scene=None):
    scene = scene or bpy.context.scene
    col = _prop_col(scene)
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    col.objects.link(root)

    m_cloth = _mat(f"{name}_Cloth", cloth_rgb, rough=0.58)
    m_rim = _mat(f"{name}_Rim", (0.76, 0.74, 0.70), rough=0.4)
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cylinder_add, f"{name}_Base", m_cloth, loc=(0, 0, 0.39), radius=0.56, depth=0.78, vertices=24)
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cylinder_add, f"{name}_Top", m_rim, loc=(0, 0, 0.79), radius=0.59, depth=0.04, vertices=24)
    return root


def build_birthday_cake(name: str = "Prop_BirthdayCake", location=(0, 0, 0.81), scene=None):
    scene = scene or bpy.context.scene
    col = _prop_col(scene)
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    col.objects.link(root)

    m_cream = _mat(f"{name}_Cream", (0.78, 0.72, 0.66), rough=0.45)
    m_pink = _mat(f"{name}_Pink", (0.78, 0.34, 0.46), rough=0.38)
    m_flame = _mat(f"{name}_Flame", (1.0, 0.76, 0.18), rough=0.1, emit=14.0)
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cylinder_add, f"{name}_Tier1", m_cream, loc=(0, 0, 0.09), radius=0.22, depth=0.18, vertices=20)
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cylinder_add, f"{name}_Tier2", m_pink, loc=(0, 0, 0.22), radius=0.15, depth=0.12, vertices=20)
    for idx, (cx, cy) in enumerate(((-0.05, 0), (0.05, 0), (0, 0.05))):
        _add_child_mesh(root, col, bpy.ops.mesh.primitive_cylinder_add, f"{name}_Cdl{idx}", m_cream, loc=(cx, cy, 0.33), radius=0.012, depth=0.11, vertices=8)
        fl = _add_child_mesh(root, col, bpy.ops.mesh.primitive_uv_sphere_add, f"{name}_Flm{idx}", m_flame, loc=(cx, cy, 0.40), radius=0.022, scale=(0.8, 0.8, 1.5))
        fl.visible_shadow = False
    return root


def build_disco_rig(name: str = "Prop_DiscoRig", location=(0, 0, 3.1), scene=None):
    """Hanging disco ball + 3 vibrant rotating spot lights for Leo & Milo's finale dance!"""
    scene = scene or bpy.context.scene
    col = _prop_col(scene)
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    col.objects.link(root)

    m_ball = _mat(f"{name}_Ball", (0.76, 0.78, 0.82), rough=0.08, metal=0.95, emit=0.55)
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_ico_sphere_add, f"{name}_Sphere", m_ball, subdivisions=2, radius=0.24)
    # 3 vivid rotating colored disco spots pointing downward onto Leo & Milo!
    for idx, (col_rgb, ang_deg) in enumerate((((1.0, 0.22, 0.65), 0), ((0.18, 0.88, 1.0), 120), ((1.0, 0.86, 0.20), 240))):
        ld = bpy.data.lights.new(f"{name}_Spot{idx}", type="SPOT")
        ld.energy = 1100.0
        ld.color = col_rgb
        ld.spot_size = math.radians(48.0)
        ld.spot_blend = 0.45
        lo = bpy.data.objects.new(f"{name}_Spot{idx}", ld)
        lo.parent = root
        rad = math.radians(ang_deg)
        lo.location = Vector((math.cos(rad) * 0.4, math.sin(rad) * 0.4, -0.15))
        lo.rotation_euler = (math.radians(28.0), 0.0, rad)
        col.objects.link(lo)
    return root


def build_electric_guitar(name: str = "Prop_Guitar", location=(0, 0, 0), scene=None):
    scene = scene or bpy.context.scene
    col = _prop_col(scene)
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    col.objects.link(root)

    m_body = _mat(f"{name}_Body", (0.76, 0.14, 0.22), rough=0.22, metal=0.15)
    m_neck = _mat(f"{name}_Neck", (0.48, 0.30, 0.16), rough=0.45)
    m_guard = _mat(f"{name}_Guard", (0.76, 0.76, 0.76), rough=0.3)
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cube_add, f"{name}_BodyM", m_body, loc=(0, 0, 0), scale=(0.18, 0.04, 0.24))
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cube_add, f"{name}_GuardM", m_guard, loc=(0.02, -0.042, 0.02), scale=(0.11, 0.008, 0.14))
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cube_add, f"{name}_NeckM", m_neck, loc=(0, 0, 0.44), scale=(0.032, 0.02, 0.28))
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cube_add, f"{name}_HeadM", m_body, loc=(0, 0, 0.76), scale=(0.055, 0.02, 0.08))
    return root


def build_punching_bag(name: str = "Prop_PunchingBag", location=(0, 0, 0), scene=None):
    scene = scene or bpy.context.scene
    col = _prop_col(scene)
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    col.objects.link(root)

    m_bag = _mat(f"{name}_Leather", (0.68, 0.12, 0.12), rough=0.42)
    m_chain = _mat(f"{name}_Chain", (0.55, 0.58, 0.62), rough=0.25, metal=0.85)
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cylinder_add, f"{name}_ChainM", m_chain, loc=(0, 0, 2.55), radius=0.018, depth=1.5)
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cylinder_add, f"{name}_BagM", m_bag, loc=(0, 0, 1.32), radius=0.24, depth=1.18, vertices=20)
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_uv_sphere_add, f"{name}_CapTop", m_bag, loc=(0, 0, 1.91), radius=0.24, scale=(1, 1, 0.35))
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_uv_sphere_add, f"{name}_CapBot", m_bag, loc=(0, 0, 0.73), radius=0.24, scale=(1, 1, 0.35))
    return root


def build_exercise_mat(name: str, location=(0, 0, 0.015), rot_z_deg: float = 0.0, color_rgb=(0.76, 0.32, 0.52), scene=None):
    scene = scene or bpy.context.scene
    col = _prop_col(scene)
    m = _mat(f"{name}_Mat", color_rgb, rough=0.72)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    o.scale = (1.10, 2.05, 0.03)
    o.data.materials.append(m)
    _link_only(o, col)
    return o


def build_wooden_bench(name: str = "Prop_Bench", location=(0, 0, 0), rot_z_deg: float = 0.0, scene=None):
    scene = scene or bpy.context.scene
    col = _prop_col(scene)
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    root.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    col.objects.link(root)

    m_wood = _mat(f"{name}_Wood", (0.44, 0.26, 0.14), rough=0.62)
    m_leg = _mat(f"{name}_Leg", (0.14, 0.16, 0.20), rough=0.45, metal=0.6)
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cube_add, f"{name}_Seat", m_wood, loc=(0, 0, 0.45), scale=(0.85, 0.24, 0.04))
    _add_child_mesh(root, col, bpy.ops.mesh.primitive_cube_add, f"{name}_Back", m_wood, loc=(0, 0.22, 0.78), rot_deg=(12, 0, 0), scale=(0.85, 0.04, 0.22))
    for sx in (-0.68, 0.68):
        _add_child_mesh(root, col, bpy.ops.mesh.primitive_cube_add, f"{name}_Leg_{sx}", m_leg, loc=(sx, 0, 0.22), scale=(0.05, 0.22, 0.22))
    return root


def build_party_balloons(name: str, center=(0, 0, 2.2), count: int = 8, spread_m: float = 2.6, seed: int = 11, scene=None):
    scene = scene or bpy.context.scene
    col = _prop_col(scene)
    root = bpy.data.objects.new(name, None)
    root.location = Vector(center)
    col.objects.link(root)
    rng = random.Random(seed)
    palette = [(0.78, 0.18, 0.28), (0.18, 0.56, 0.78), (0.78, 0.66, 0.14), (0.42, 0.76, 0.34), (0.68, 0.28, 0.76)]
    for i in range(count):
        bx = rng.uniform(-spread_m, spread_m)
        by = rng.uniform(-spread_m * 0.6, spread_m * 0.6)
        bz = rng.uniform(-0.3, 0.9)
        m = _mat(f"{name}_Mat_{i % len(palette)}", palette[i % len(palette)], rough=0.20)
        _add_child_mesh(root, col, bpy.ops.mesh.primitive_uv_sphere_add, f"{name}_B{i:02d}", m, loc=(bx, by, bz), radius=0.22, scale=(0.88, 0.88, 1.15), segments=16, ring_count=12)
    return root


def build_lit_window_grid(name: str, origin=(0, 0, 4.0), rot_z_deg: float = 0.0, cols: int = 5, rows: int = 4, dx: float = 2.6, dz: float = 3.1, scene=None):
    """Array of glowing lit silhouette windows mounted on Tower G facade so students visibly grind inside!"""
    scene = scene or bpy.context.scene
    col = _prop_col(scene)
    root = bpy.data.objects.new(name, None)
    root.location = Vector(origin)
    root.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    col.objects.link(root)

    mat = _img_emit_mat(f"{name}_WinMat", EP02_TEX_DIR / "window_grind_silhouette.png", emit_strength=2.6)
    panes = []
    for r in range(rows):
        for c in range(cols):
            bpy.ops.mesh.primitive_plane_add(size=1.0)
            p = bpy.context.active_object
            p.name = f"{name}_W_{r}_{c}"
            p.parent = root
            p.location = Vector(((c - (cols - 1) * 0.5) * dx, 0.0, r * dz))
            p.rotation_euler = (math.radians(90.0), 0.0, 0.0)
            p.scale = (1.55, 1.55, 1.0)
            p.data.materials.append(mat)
            p.visible_shadow = False
            _link_only(p, col)
            panes.append(p)
    return root, panes


if __name__ == "__main__":
    generate_ep02_textures()
