"""
VF Studio V7.0 — Episode 06 ("IN THIS SCHOOL, DANCING IS ILLEGAL") 3D Props Forge

Builds 3 crisp, high-contrast 3D Roblox-Noir props into `assets/three_studio/props/`:
  1. `no_dancing_sign.glb`: 2.45m steel street pole + circular 🚫 No Dancing sign
     (1024x1024 PIL high-contrast Roblox dancer silhouette + thick prohibition slash)
  2. `principal_sign.glb`: 3.6m bold institutional architectural plaque `"THE PRINCIPAL"`
     for HCMUE Block A Grand Entrance (`YOU GO TO THE PRINCIPAL`)
  3. `dancing_illegal_curb_sign.glb`: Compact sidewalk warning sign `"DANCING IS ILLEGAL"`
     for Giant Mr. Cole / HCMUE campus foreground world-building
"""

from __future__ import annotations

import math
import shutil
import tempfile
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[5]
PROPS_OUT = REPO_ROOT / "assets" / "three_studio" / "props"
PUB_PROPS = REPO_ROOT / "packages" / "engine" / "public" / "three_studio" / "props"
TMP_DIR = Path(tempfile.gettempdir()) / "vf_ep06_props"


def _find_bold_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        REPO_ROOT / "packages" / "engine" / "public" / "fonts" / "Montserrat-Black.ttf",
        REPO_ROOT / "packages" / "engine" / "public" / "fonts" / "Montserrat-ExtraBold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/liberation-sans-fonts/LiberationSans-Bold.ttf"),
    ]
    for p in candidates:
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def _make_metal_mat(name: str, rgb: tuple[float, float, float], rough: float = 0.35, metal: float = 0.78) -> bpy.types.Material:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return m


def _make_tex_mat(name: str, png_path: Path, rough: float = 0.28, metal: float = 0.08) -> bpy.types.Material:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(png_path), check_existing=False)
    img.pack()
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def _export_glb(out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        export_yup=True,
        export_apply=True,
    )
    kb = out_path.stat().st_size / 1024.0
    print(f"  [PROP] Exported {out_path.name} ({kb:.1f} KB)", flush=True)
    if PUB_PROPS.exists():
        dst = PUB_PROPS / out_path.name
        if dst.exists():
            dst.unlink()
        shutil.copy2(out_path, dst)


def _paint_no_dancing_disc() -> Path:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    S = 1024
    img = Image.new("RGB", (S, S), (242, 242, 240))
    d = ImageDraw.Draw(img)
    cx, cy = S // 2, S // 2

    # Crisp dark outer rim + bold red/noir prohibition circle
    d.ellipse([18, 18, S - 18, S - 18], fill=(248, 248, 246), outline=(24, 24, 28), width=22)
    d.ellipse([66, 66, S - 66, S - 66], outline=(196, 26, 36), width=86)

    # Iconic Roblox-style energetic dancing figure silhouette right in the center!
    ink = (18, 20, 24)
    # Head (slightly tilted blocky Roblox head)
    d.rounded_rectangle([cx - 66, 210, cx + 66, 336], radius=24, fill=ink)
    # Torso (tilted dynamic dance lean)
    d.polygon([(cx - 84, 354), (cx + 96, 344), (cx + 76, 566), (cx - 98, 574)], fill=ink)
    # Left arm flung UP high!
    d.polygon([(cx - 84, 366), (cx - 216, 250), (cx - 266, 304), (cx - 118, 434)], fill=ink)
    d.rounded_rectangle([cx - 294, 224, cx - 208, 314], radius=16, fill=ink)
    # Right arm snapped OUT & DOWN!
    d.polygon([(cx + 88, 360), (cx + 244, 436), (cx + 216, 502), (cx + 68, 428)], fill=ink)
    d.polygon([(cx + 216, 444), (cx + 292, 344), (cx + 346, 386), (cx + 266, 496)], fill=ink)
    # Left leg planted wide!
    d.polygon([(cx - 92, 566), (cx - 12, 566), (cx - 86, 804), (cx - 166, 784)], fill=ink)
    # Right leg kicking high to the side!
    d.polygon([(cx + 4, 564), (cx + 80, 560), (cx + 236, 718), (cx + 178, 774)], fill=ink)

    # Musical note icons floating beside the dancer so the icon reads "NO DANCING" instantly!
    for nx, ny in ((232, 540), (766, 286)):
        d.ellipse([nx - 26, ny + 36, nx + 24, ny + 76], fill=ink)
        d.rectangle([nx + 10, ny - 44, nx + 26, ny + 56], fill=ink)
        d.polygon([(nx + 10, ny - 44), (nx + 64, ny - 26), (nx + 64, ny - 2), (nx + 10, ny - 20)], fill=ink)

    # Thick diagonal prohibition slash across the dancer (with thin crisp white halo so it pops!)
    d.line([(210, 210), (S - 210, S - 210)], fill=(248, 248, 246), width=102)
    d.line([(204, 204), (S - 204, S - 204)], fill=(196, 26, 36), width=76)

    out = TMP_DIR / "no_dancing_disc.png"
    img.save(out, format="PNG")
    return out


def build_no_dancing_sign() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_pole = _make_metal_mat("NoDance_PoleSteel", (0.28, 0.30, 0.33), rough=0.34, metal=0.82)
    m_rim = _make_metal_mat("NoDance_RimDark", (0.10, 0.11, 0.13), rough=0.32, metal=0.65)
    m_face = _make_tex_mat("NoDance_Face", _paint_no_dancing_disc(), rough=0.26, metal=0.05)

    # Base concrete/iron plinth flange (Z = 0.0 .. 0.14)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.16, depth=0.14, location=(0, 0, 0.07))
    base = bpy.context.active_object
    base.name = "NoDance_BaseFlange"
    base.data.materials.append(m_rim)

    # Main 2.45m galvanized steel pole (Z = 0.0 .. 2.45)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.045, depth=2.45, location=(0, 0, 1.225))
    pole = bpy.context.active_object
    pole.name = "NoDance_Pole"
    pole.data.materials.append(m_pole)

    # Sign backing disc (centered at Z=2.04, Y=-0.065 facing -Y)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=48, radius=0.48, depth=0.045,
        location=(0, -0.068, 2.04),
        rotation=(math.radians(90), 0, 0),
    )
    disc_back = bpy.context.active_object
    disc_back.name = "NoDance_DiscBack"
    disc_back.data.materials.append(m_rim)

    # Mounting bracket clamps connecting pole to sign back
    for bz in (1.76, 2.32):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.032, bz))
        br = bpy.context.active_object
        br.scale = (0.14, 0.09, 0.055)
        bpy.ops.object.transform_apply(scale=True)
        br.data.materials.append(m_rim)

    # Front UV-mapped circular sign face (slightly forward at Y=-0.093, facing -Y!)
    me = bpy.data.meshes.new("NoDance_FrontFace")
    bm = bmesh.new()
    segs = 48
    r = 0.455
    cy = -0.093
    cz = 2.04
    v_center = bm.verts.new((0.0, cy, cz))
    ring = []
    for i in range(segs):
        ang = (2.0 * math.pi * i) / segs
        ring.append(bm.verts.new((math.cos(ang) * r, cy, cz + math.sin(ang) * r)))
    bm.verts.ensure_lookup_table()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for i in range(segs):
        v1 = ring[i]
        v2 = ring[(i + 1) % segs]
        # Face normal pointing -Y (outward toward camera!)
        f = bm.faces.new((v_center, v2, v1))
        for loop in f.loops:
            co = loop.vert.co
            u = 0.5 + (co.x / (2.0 * r))
            v = 0.5 + ((co.z - cz) / (2.0 * r))
            loop[uv_layer].uv = (u, v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    face_obj = bpy.data.objects.new("NoDance_FrontFace", me)
    bpy.context.collection.objects.link(face_obj)
    face_obj.data.materials.append(m_face)

    _export_glb(PROPS_OUT / "no_dancing_sign.glb")


def _paint_plaque_tex(filename: str, main_text: str, sub_text: str, w: int = 2048, h: int = 640, dark_bg: bool = True) -> Path:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    bg = (22, 24, 28) if dark_bg else (244, 244, 240)
    fg = (246, 246, 244) if dark_bg else (18, 20, 24)
    accent = (210, 210, 206) if dark_bg else (196, 26, 36)
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)

    # Crisp double architectural border
    d.rectangle([18, 18, w - 18, h - 18], outline=fg, width=14)
    d.rectangle([44, 44, w - 44, h - 44], outline=accent, width=6)

    f_main = _find_bold_font(196 if len(main_text) <= 15 else 148)
    f_sub = _find_bold_font(62)

    bb = d.textbbox((0, 0), main_text, font=f_main)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text(((w - tw) / 2, h * 0.36 - th / 2), main_text, font=f_main, fill=fg)

    if sub_text:
        bb2 = d.textbbox((0, 0), sub_text, font=f_sub)
        tw2, th2 = bb2[2] - bb2[0], bb2[3] - bb2[1]
        d.line([(w * 0.16, h * 0.65), (w * 0.84, h * 0.65)], fill=accent, width=5)
        d.text(((w - tw2) / 2, h * 0.77 - th2 / 2), sub_text, font=f_sub, fill=accent)

    out = TMP_DIR / filename
    img.save(out, format="PNG")
    return out


def build_rect_plaque(
    glb_name: str,
    main_text: str,
    sub_text: str,
    width: float,
    height: float,
    dark_bg: bool = True,
    with_posts: bool = False,
) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_frame = _make_metal_mat("Plaque_Frame", (0.14, 0.15, 0.17), rough=0.32, metal=0.75)
    m_face = _make_tex_mat("Plaque_Face", _paint_plaque_tex(f"{glb_name}.png", main_text, sub_text, dark_bg=dark_bg), rough=0.30, metal=0.06)

    z_center = (1.15 if with_posts else 0.0)
    # Architectural thick sign box
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, z_center))
    box = bpy.context.active_object
    box.name = f"{glb_name}_Frame"
    box.scale = (width, 0.14, height)
    bpy.ops.object.transform_apply(scale=True)
    box.data.materials.append(m_frame)

    if with_posts:
        for sx in (-width * 0.38, width * 0.38):
            bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.036, depth=z_center, location=(sx, 0, z_center * 0.5))
            p = bpy.context.active_object
            p.data.materials.append(m_frame)

    # Front UV quad facing -Y!
    me = bpy.data.meshes.new(f"{glb_name}_Face")
    bm = bmesh.new()
    hw = width * 0.48
    hh = height * 0.46
    y_f = -0.074
    v0 = bm.verts.new((-hw, y_f, z_center - hh))
    v1 = bm.verts.new((hw, y_f, z_center - hh))
    v2 = bm.verts.new((hw, y_f, z_center + hh))
    v3 = bm.verts.new((-hw, y_f, z_center + hh))
    f = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    fobj = bpy.data.objects.new(f"{glb_name}_Face", me)
    bpy.context.collection.objects.link(fobj)
    fobj.data.materials.append(m_face)

    _export_glb(PROPS_OUT / f"{glb_name}.glb")


def main() -> None:
    build_no_dancing_sign()
    build_rect_plaque(
        "principal_sign",
        "THE PRINCIPAL",
        "OFFICE OF DISCIPLINE • HCMUE",
        width=4.2,
        height=1.25,
        dark_bg=True,
        with_posts=False,
    )
    build_rect_plaque(
        "dancing_illegal_curb_sign",
        "DANCING IS ILLEGAL",
        "BY ORDER OF THE PRINCIPAL",
        width=2.1,
        height=0.72,
        dark_bg=False,
        with_posts=True,
    )
    print("[EP06 PROPS DONE] All 3 props exported & staged!")


if __name__ == "__main__":
    main()
