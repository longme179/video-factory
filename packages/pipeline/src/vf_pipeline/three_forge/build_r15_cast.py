"""
VF Studio V7.0 Asset Forge — Authentic 1:1 Official Roblox `R15_Block.fbx` HCMUE Cast
(Built directly on Roblox Corporation's official `R15_Block.fbx` 15-part blocky rig +
Classic Roblox Shirt/Pants UV Textures + Layered Artist CC0 UGC Hair + Live 4-Layer
Animated `FaceCanvasMat` + Sleek Roblox UGC Accessories!)

Key V7.0 Architecture:
  - 1:1 official `R15_Block.fbx` geometry (`Head_Geo`, `UpperTorso_Geo`, `LowerTorso_Geo`,
    `Left/Right UpperArm/LowerArm/Hand/UpperLeg/LowerLeg/Foot_Geo`) with Roblox's native
    elbow/knee overlap -> ZERO joint gaps, ZERO uncanny anatomy, 100% viral TikTok Roblox look!
  - Crisp 512x512 Classic Roblox Shirt & Classic Pants textures painted directly onto
    `R15_Block.fbx`'s native `map1` UVs (hoodies, drawstrings, kangaroo pockets, varsity
    sleeves & patches, knit sweaters, pleated skirts, HCMUE PE uniform blue-white stripes,
    professor blazer + red tie, security uniform, THTH uniform, sneakers & laces).
  - Exact 20-bone `R15_TPose_21Bones` rig (`-70 deg` arm lift so `act_idle_breathe` lands
    100% flush against the Roblox torso while full 42 IK animations in `actions_humanoid_v3.glb`
    work cleanly with `hipsRestY` auto-grounding in Three.js!).
  - Artist-sculpted CC0 layered UGC Hair cleanly fitted over `Head_Geo` + thin Roblox UGC
    accessories (round gold / rect silver glasses, campus backpacks, canvas tote, chef cap,
    guard kepi, chef/canteen aprons; no Áo Dài flaps and no knit beanie).
  - Curved 4-Layer Animated `FaceCanvasMat` flush on front cylinder wall of `Head_Geo`
    (live blinking, look-at pupils, eyebrows, 30fps WAV lip-sync visemes, sweat/blush FX!).
"""

from __future__ import annotations

import json
import math
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import bmesh
import bpy
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw

from vf_pipeline.campus_studio.color_grading import (
    apply_filmic_eevee_settings,
    apply_filmic_lighting,
    clamp_character_albedo,
)

REPO_ROOT = Path(__file__).resolve().parents[5]
CAST_OUT = REPO_ROOT / "assets" / "three_studio" / "cast"
FACES_DIR = REPO_ROOT / "assets" / "campus_studio" / "faces"
ROBLOX_FBX = REPO_ROOT / "assets" / "three_studio" / "base_meshes" / "roblox_official" / "R15_Block.fbx"
VROID_DIR = REPO_ROOT / "assets" / "three_studio" / "base_meshes" / "vroid_cc0"
TMP_DIR = Path(tempfile.gettempdir()) / "vf_roblox_v7_build"


# ---------------------------------------------------------------------------
# Color & Texture Helpers (512x512 Authentic Roblox Classic Shirt / Pants / Face)
# ---------------------------------------------------------------------------
def rgb255(c: tuple[float, float, float]) -> tuple[int, int, int]:
    return (
        max(0, min(255, int(round(c[0] * 255)))),
        max(0, min(255, int(round(c[1] * 255)))),
        max(0, min(255, int(round(c[2] * 255)))),
    )


def shade255(c: tuple[float, float, float], k: float) -> tuple[int, int, int]:
    return (
        max(0, min(255, int(round(c[0] * k * 255)))),
        max(0, min(255, int(round(c[1] * k * 255)))),
        max(0, min(255, int(round(c[2] * k * 255)))),
    )


def make_pbr_mat(
    name: str,
    rgb: tuple[float, float, float],
    rough: float = 0.48,
    metal: float = 0.0,
) -> bpy.types.Material:
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    c = clamp_character_albedo(rgb, max_linear=0.80)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*c, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return m


def make_tex_mat(name: str, png_path: Path, rough: float = 0.58) -> bpy.types.Material:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(png_path), check_existing=False)
    img.pack()
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


EYE_PALETTE_255: dict[str, tuple[int, int, int]] = {
    "teal": (30, 166, 156),
    "amber": (204, 126, 30),
    "warm_brown": (128, 72, 36),
    "steel": (76, 114, 156),
    "gold": (188, 134, 34),
}


def paint_roblox_face_preview(
    tag: str,
    expr: str = "happy",
    eye_palette: str = "teal",
    lashes: bool = False,
) -> Path:
    """Crisp 512x512 Roblox 2D Face Decal preview (auto-overridden live in Three.js by FaceCanvasMat!)."""
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    W, H = 512, 512
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ir = EYE_PALETTE_255.get(eye_palette, (128, 72, 36))
    for sx in (-1, 1):
        cx, cy = 256 + sx * 86, 232
        d.ellipse([cx - 32, cy - 42, cx + 32, cy + 42], fill=(22, 24, 32, 255))
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 32], fill=(*ir, 255))
        d.ellipse([cx - 12, cy - 14, cx + 12, cy + 16], fill=(16, 18, 24, 255))
        d.ellipse([cx - 18, cy - 30, cx - 2, cy - 12], fill=(255, 255, 255, 255))
        d.ellipse([cx + 8, cy + 12, cx + 18, cy + 22], fill=(245, 250, 255, 230))
        if lashes:
            d.line([(cx + sx * 24, cy - 28), (cx + sx * 42, cy - 38)], fill=(20, 20, 26, 255), width=7)
            d.line([(cx + sx * 28, cy - 16), (cx + sx * 44, cy - 22)], fill=(20, 20, 26, 255), width=5)
        if expr == "stern":
            d.line([(cx - sx * 34, cy - 52), (cx + sx * 36, cy - 68)], fill=(35, 35, 42, 255), width=11)
        elif expr == "smug":
            y0, y1 = (cy - 68, cy - 56) if sx < 0 else (cy - 62, cy - 72)
            d.line([(cx - 30, y0), (cx + 30, y1)], fill=(28, 30, 38, 255), width=9)
        else:
            d.arc([cx - 32, cy - 78, cx + 32, cy - 44], 200, 340, fill=(45, 32, 26, 255), width=8)
    if expr == "smug":
        d.arc([196, 290, 324, 360], 15, 155, fill=(28, 28, 34, 255), width=9)
    elif expr == "stern":
        d.line([(212, 345), (300, 342)], fill=(28, 28, 34, 255), width=9)
    else:
        d.chord([206, 306, 306, 372], 0, 180, fill=(220, 96, 108, 255), outline=(28, 28, 34, 255), width=7)
    out = TMP_DIR / f"{tag}_face.png"
    img.save(out, format="PNG", optimize=True)
    return out


def paint_roblox_torso_tex(tag: str, spec: dict[str, Any]) -> Path:
    """Paint crisp 512x512 1:1 Classic Roblox Shirt texture directly onto R15_Block.fbx map1 UVs!"""
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    W, H = 512, 512
    top_rgb = spec["top"]
    skin_rgb = spec["skin"]
    acc_rgb = spec["accent"]
    bot_rgb = spec["bottom"]
    style = spec["style"]

    img = Image.new("RGB", (W, H), rgb255(top_rgb))
    d = ImageDraw.Draw(img)
    py = lambda v: int(round((1.0 - v) * H))
    px = lambda u: int(round(u * W))

    # Front [0.006..0.342] & Back [0.494..0.838] soft side shadows & hem ribbing
    for u0, u1 in ((0.006, 0.342), (0.494, 0.838)):
        d.rectangle([px(u0), py(0.73), px(u1), py(0.365)], fill=rgb255(top_rgb))
        d.rectangle([px(u0), py(0.408), px(u1), py(0.368)], fill=shade255(top_rgb, 0.86))
        d.rectangle([px(u0), py(0.73), px(u0 + 0.020), py(0.368)], fill=shade255(top_rgb, 0.88))
        d.rectangle([px(u1 - 0.020), py(0.73), px(u1), py(0.368)], fill=shade255(top_rgb, 0.88))

    # LowerTorso waistband (v = [0.02..0.365])
    d.rectangle([0, py(0.365), W, H], fill=rgb255(bot_rgb))
    d.rectangle([0, py(0.368), W, py(0.344)], fill=shade255(bot_rgb, 0.78))

    fc, bc = 0.174, 0.666
    # Clean skin neck scoop
    d.pieslice([px(fc - 0.066), py(0.785), px(fc + 0.066), py(0.668)], 0, 180, fill=rgb255(skin_rgb))
    d.arc([px(fc - 0.070), py(0.785), px(fc + 0.070), py(0.665)], 0, 180, fill=shade255(top_rgb, 0.72), width=4)

    if style == "hoodie":
        for sx in (-0.036, 0.036):
            x0 = px(fc + sx)
            d.line([(x0, py(0.675)), (x0, py(0.555))], fill=rgb255(acc_rgb), width=5)
            d.ellipse([x0 - 3, py(0.562), x0 + 3, py(0.548)], fill=(215, 218, 224))
        d.polygon(
            [(px(fc - 0.104), py(0.412)), (px(fc + 0.104), py(0.412)), (px(fc + 0.082), py(0.505)), (px(fc - 0.082), py(0.505))],
            fill=shade255(top_rgb, 0.90), outline=shade255(top_rgb, 0.66),
        )
        d.line([(px(fc - 0.082), py(0.505)), (px(fc + 0.082), py(0.505))], fill=shade255(top_rgb, 0.66), width=3)
        d.rounded_rectangle([px(bc - 0.112), py(0.725), px(bc + 0.112), py(0.605)], radius=16, fill=shade255(top_rgb, 0.92), outline=shade255(top_rgb, 0.68), width=3)

    elif style == "varsity":
        # Center placket + crimson hem & collar trim + varsity chest letter patch!
        d.rectangle([px(fc - 0.015), py(0.668), px(fc + 0.015), py(0.372)], fill=rgb255(acc_rgb))
        for bv in (0.62, 0.55, 0.48, 0.41):
            d.ellipse([px(fc) - 4, py(bv) - 4, px(fc) + 4, py(bv) + 4], fill=(235, 236, 240))
        d.rectangle([px(0.006), py(0.402), px(0.342), py(0.386)], fill=rgb255(acc_rgb))
        d.rectangle([px(0.494), py(0.402), px(0.838), py(0.386)], fill=rgb255(acc_rgb))
        d.rounded_rectangle([px(fc + 0.052), py(0.642), px(fc + 0.116), py(0.576)], radius=6, fill=rgb255(acc_rgb), outline=(240, 240, 236), width=3)

    elif style == "sweater":
        d.polygon([(px(fc), py(0.668)), (px(fc - 0.084), py(0.726)), (px(fc - 0.034), py(0.642))], fill=(244, 242, 238), outline=(196, 192, 186))
        d.polygon([(px(fc), py(0.668)), (px(fc + 0.084), py(0.726)), (px(fc + 0.034), py(0.642))], fill=(244, 242, 238), outline=(196, 192, 186))
        for bv in (0.61, 0.54, 0.47):
            d.ellipse([px(fc) - 4, py(bv) - 4, px(fc) + 4, py(bv) + 4], fill=(244, 242, 238), outline=shade255(top_rgb, 0.65))

    elif style == "blazer":
        d.polygon([(px(fc - 0.075), py(0.727)), (px(fc + 0.075), py(0.727)), (px(fc), py(0.492))], fill=(244, 245, 248))
        d.polygon([(px(fc - 0.018), py(0.695)), (px(fc + 0.018), py(0.695)), (px(fc + 0.012), py(0.655)), (px(fc - 0.012), py(0.655))], fill=rgb255(acc_rgb))
        d.polygon([(px(fc - 0.012), py(0.655)), (px(fc + 0.012), py(0.655)), (px(fc + 0.022), py(0.515)), (px(fc), py(0.490)), (px(fc - 0.022), py(0.515))], fill=rgb255(acc_rgb))
        d.line([(px(fc - 0.075), py(0.727)), (px(fc), py(0.492)), (px(fc + 0.075), py(0.727))], fill=shade255(top_rgb, 0.62), width=4)
        d.rectangle([px(fc + 0.064), py(0.616), px(fc + 0.114), py(0.600)], fill=(244, 245, 248))

    elif style == "chef":
        # Double-breasted chef tunic buttons + red neckerchief trim
        d.arc([px(fc - 0.072), py(0.785), px(fc + 0.072), py(0.662)], 0, 180, fill=rgb255(acc_rgb), width=6)
        for sx in (-0.042, 0.042):
            for bv in (0.61, 0.54, 0.47):
                d.ellipse([px(fc + sx) - 4, py(bv) - 4, px(fc + sx) + 4, py(bv) + 4], fill=(34, 36, 42))

    elif style == "hcmue_pe":
        # Authentic HCMUE Royal Blue PE Jersey with crisp white chest band + gold HCMUE crest!
        d.rectangle([px(0.006), py(0.562), px(0.342), py(0.512)], fill=(244, 246, 250))
        d.rectangle([px(0.494), py(0.562), px(0.838), py(0.512)], fill=(244, 246, 250))
        d.arc([px(fc - 0.070), py(0.785), px(fc + 0.070), py(0.662)], 0, 180, fill=(244, 246, 250), width=6)
        d.rounded_rectangle([px(fc + 0.062), py(0.642), px(fc + 0.110), py(0.588)], radius=5, fill=(232, 186, 48), outline=(244, 246, 250), width=2)

    elif style == "shirt_ribbon":
        # Clean white university blouse with crisp collar + pastel sky ribbon bow!
        d.polygon([(px(fc), py(0.666)), (px(fc - 0.082), py(0.726)), (px(fc - 0.032), py(0.642))], fill=(236, 238, 244), outline=(190, 196, 208))
        d.polygon([(px(fc), py(0.666)), (px(fc + 0.082), py(0.726)), (px(fc + 0.032), py(0.642))], fill=(236, 238, 244), outline=(190, 196, 208))
        d.polygon([(px(fc), py(0.648)), (px(fc - 0.044), py(0.666)), (px(fc - 0.040), py(0.620))], fill=rgb255(acc_rgb))
        d.polygon([(px(fc), py(0.648)), (px(fc + 0.044), py(0.666)), (px(fc + 0.040), py(0.620))], fill=rgb255(acc_rgb))
        d.ellipse([px(fc) - 6, py(0.648) - 6, px(fc) + 6, py(0.648) + 6], fill=shade255(acc_rgb, 0.85))
        for bv in (0.58, 0.51, 0.44):
            d.ellipse([px(fc) - 3, py(bv) - 3, px(fc) + 3, py(bv) + 3], fill=(200, 205, 215))

    elif style == "shirt_male":
        d.polygon([(px(fc), py(0.666)), (px(fc - 0.084), py(0.726)), (px(fc - 0.034), py(0.640))], fill=(235, 238, 245), outline=(185, 192, 204))
        d.polygon([(px(fc), py(0.666)), (px(fc + 0.084), py(0.726)), (px(fc + 0.034), py(0.640))], fill=(235, 238, 245), outline=(185, 192, 204))
        d.line([(px(fc), py(0.666)), (px(fc), py(0.372))], fill=(208, 212, 222), width=3)
        for bv in (0.61, 0.54, 0.47, 0.40):
            d.ellipse([px(fc) - 3, py(bv) - 3, px(fc) + 3, py(bv) + 3], fill=rgb255(acc_rgb))
        d.rectangle([px(fc + 0.056), py(0.628), px(fc + 0.114), py(0.562)], fill=shade255(top_rgb, 0.94), outline=(190, 196, 208), width=2)

    elif style == "cardigan":
        # Open pastel pink cardigan revealing crisp ivory inner tee!
        d.rectangle([px(fc - 0.068), py(0.726), px(fc + 0.068), py(0.370)], fill=(246, 244, 240))
        d.pieslice([px(fc - 0.064), py(0.785), px(fc + 0.064), py(0.668)], 0, 180, fill=rgb255(skin_rgb))
        d.line([(px(fc - 0.068), py(0.726)), (px(fc - 0.068), py(0.370))], fill=shade255(top_rgb, 0.72), width=4)
        d.line([(px(fc + 0.068), py(0.726)), (px(fc + 0.068), py(0.370))], fill=shade255(top_rgb, 0.72), width=4)

    elif style == "club_polo":
        # Deep navy HCMUE club polo with gold collar + placket + gold crest!
        d.polygon([(px(fc), py(0.668)), (px(fc - 0.082), py(0.726)), (px(fc - 0.032), py(0.642))], fill=shade255(top_rgb, 1.15), outline=rgb255(acc_rgb), width=3)
        d.polygon([(px(fc), py(0.668)), (px(fc + 0.082), py(0.726)), (px(fc + 0.032), py(0.642))], fill=shade255(top_rgb, 1.15), outline=rgb255(acc_rgb), width=3)
        d.rectangle([px(fc - 0.014), py(0.668), px(fc + 0.014), py(0.565)], fill=shade255(top_rgb, 0.82))
        d.rounded_rectangle([px(fc + 0.060), py(0.635), px(fc + 0.112), py(0.580)], radius=5, fill=rgb255(acc_rgb))

    elif style == "guard":
        # Sky-blue HCMUE security uniform: navy tie, twin pockets, gold badge, black belt & gold buckle!
        d.polygon([(px(fc - 0.016), py(0.692)), (px(fc + 0.016), py(0.692)), (px(fc + 0.018), py(0.505)), (px(fc), py(0.478)), (px(fc - 0.018), py(0.505))], fill=rgb255(acc_rgb))
        for sx in (-0.082, 0.082):
            d.rectangle([px(fc + sx - 0.032), py(0.625), px(fc + sx + 0.032), py(0.558)], fill=shade255(top_rgb, 0.90), outline=shade255(top_rgb, 0.65), width=2)
        d.rounded_rectangle([px(fc + 0.062), py(0.618), px(fc + 0.100), py(0.576)], radius=4, fill=(236, 188, 46))
        d.rectangle([0, py(0.368), W, py(0.338)], fill=(24, 26, 30))
        d.rectangle([px(fc - 0.026), py(0.368), px(fc + 0.026), py(0.338)], fill=(236, 188, 46))

    elif style == "lecturer_jade":
        d.polygon([(px(fc), py(0.666)), (px(fc - 0.080), py(0.726)), (px(fc - 0.030), py(0.642))], fill=shade255(top_rgb, 1.15), outline=rgb255(acc_rgb), width=2)
        d.polygon([(px(fc), py(0.666)), (px(fc + 0.080), py(0.726)), (px(fc + 0.030), py(0.642))], fill=shade255(top_rgb, 1.15), outline=rgb255(acc_rgb), width=2)
        d.ellipse([px(fc + 0.072) - 8, py(0.610) - 8, px(fc + 0.072) + 8, py(0.610) + 8], fill=(236, 192, 58), outline=(170, 130, 32), width=2)

    elif style == "canteen":
        d.arc([px(fc - 0.072), py(0.785), px(fc + 0.072), py(0.662)], 0, 180, fill=rgb255(acc_rgb), width=5)
        for bv in (0.61, 0.54, 0.47):
            d.ellipse([px(fc) - 4, py(bv) - 4, px(fc) + 4, py(bv) + 4], fill=rgb255(acc_rgb))

    elif style == "thth":
        # Authentic THPT Thực Hành ĐHSP sailor collar + navy bow!
        d.polygon([(px(fc), py(0.635)), (px(fc - 0.110), py(0.726)), (px(fc - 0.055), py(0.612))], fill=rgb255(acc_rgb), outline=(244, 246, 250), width=2)
        d.polygon([(px(fc), py(0.635)), (px(fc + 0.110), py(0.726)), (px(fc + 0.055), py(0.612))], fill=rgb255(acc_rgb), outline=(244, 246, 250), width=2)
        d.polygon([(px(fc), py(0.635)), (px(fc - 0.044), py(0.652)), (px(fc - 0.038), py(0.602))], fill=rgb255(acc_rgb))
        d.polygon([(px(fc), py(0.635)), (px(fc + 0.044), py(0.652)), (px(fc + 0.038), py(0.602))], fill=rgb255(acc_rgb))
        d.rectangle([px(bc - 0.120), py(0.726), px(bc + 0.120), py(0.620)], fill=rgb255(acc_rgb))
        d.rectangle([px(bc - 0.112), py(0.634), px(bc + 0.112), py(0.625)], fill=(244, 246, 250))

    out = TMP_DIR / f"{tag}_torso.png"
    img.save(out, format="PNG", optimize=True)
    return out


def paint_roblox_arm_tex(tag: str, spec: dict[str, Any]) -> Path:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    W, H = 512, 512
    sleeve_rgb = spec.get("sleeve", spec["top"])
    skin_rgb = spec["skin"]
    acc_rgb = spec["accent"]
    short_sleeve = bool(spec.get("short_sleeves", False))

    img = Image.new("RGB", (W, H), rgb255(skin_rgb))
    d = ImageDraw.Draw(img)
    py = lambda v: int(round((1.0 - v) * H))

    if short_sleeve:
        d.rectangle([0, 0, W, py(0.585)], fill=rgb255(sleeve_rgb))
        cuff_col = (244, 246, 250) if spec["style"] == "hcmue_pe" else shade255(sleeve_rgb, 0.80)
        d.rectangle([0, py(0.612), W, py(0.585)], fill=cuff_col)
    else:
        d.rectangle([0, 0, W, py(0.265)], fill=rgb255(sleeve_rgb))
        cuff_col = rgb255(acc_rgb) if spec["style"] == "varsity" else shade255(sleeve_rgb, 0.84)
        d.rectangle([0, py(0.305), W, py(0.265)], fill=cuff_col)

    out = TMP_DIR / f"{tag}_arm.png"
    img.save(out, format="PNG", optimize=True)
    return out


def paint_roblox_leg_tex(tag: str, spec: dict[str, Any]) -> Path:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    W, H = 512, 512
    bot_rgb = spec["bottom"]
    shoe_rgb = spec["shoe"]
    skin_rgb = spec["skin"]
    skirted = bool(spec.get("skirted", False))
    is_dress = bool(spec.get("dress_shoe", False))

    img = Image.new("RGB", (W, H), rgb255(bot_rgb))
    d = ImageDraw.Draw(img)
    py = lambda v: int(round((1.0 - v) * H))
    px = lambda u: int(round(u * W))

    if skirted:
        d.rectangle([0, py(0.585), W, py(0.235)], fill=rgb255(skin_rgb))
        d.rectangle([0, py(0.425), W, py(0.235)], fill=(242, 240, 236))
        d.rectangle([0, py(0.425), W, py(0.408)], fill=shade255(bot_rgb, 0.90))
        for i in range(0, W, 32):
            d.rectangle([i, 0, i + 6, py(0.585)], fill=shade255(bot_rgb, 0.78))
    else:
        d.rectangle([0, py(0.278), W, py(0.242)], fill=shade255(bot_rgb, 0.82))
        if spec["style"] == "hcmue_pe":
            # Crisp white athletic track stripe down outer leg (u = 0.58..0.64)!
            d.rectangle([px(0.59), 0, px(0.64), py(0.245)], fill=(244, 246, 250))

    # Crisp Roblox Sneakers / Loafers on Foot [v = 0.00..0.242]
    d.rectangle([0, py(0.242), W, H], fill=rgb255(shoe_rgb))
    sole_col = (240, 240, 238) if not is_dress else (38, 36, 38)
    d.rectangle([0, py(0.192), W, py(0.165)], fill=sole_col)
    if not is_dress:
        for lv in (0.226, 0.213, 0.200):
            d.rectangle([px(0.31), py(lv + 0.005), px(0.43), py(lv - 0.003)], fill=(244, 244, 242))

    out = TMP_DIR / f"{tag}_leg.png"
    img.save(out, format="PNG", optimize=True)
    return out


# ---------------------------------------------------------------------------
# 3D Roblox UGC Accessories (Glasses, Backpacks, Tote, Chef Cap, Guard Kepi, Aprons)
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
) -> None:
    rings = []
    n = len(pts_r)
    for idx, (x, y, z, r) in enumerate(pts_r):
        p_c = Vector((x, y, z))
        tang = (Vector(pts_r[idx + 1][:3]) - p_c).normalized() if idx < n - 1 else (p_c - Vector(pts_r[idx - 1][:3])).normalized()
        up_ref = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((0, 1, 0))
        sv = tang.cross(up_ref).normalized()
        uv = sv.cross(tang).normalized()
        rings.append([tuple(p_c + sv * (math.cos(2.0 * math.pi * j / segs_c) * r) + uv * (math.sin(2.0 * math.pi * j / segs_c) * r * squash_z)) for j in range(segs_c)])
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
    segs: int = 18,
    rings: int = 12,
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
    obj.vertex_groups.clear()
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    obj.parent = arm_obj
    obj.modifiers.new("Armature", "ARMATURE").object = arm_obj


def build_roblox_ugc_accessories(nm: str, spec: dict[str, Any], arm: bpy.types.Object) -> list[bpy.types.Object]:
    created: list[bpy.types.Object] = []

    # 1. Sleek Roblox UGC Glasses (Head)
    gl = spec.get("glasses")
    if gl in ("round_gold", "rect_silver"):
        bm = bmesh.new()
        gy, gz, ex_abs = -0.208, 1.448, 0.068
        m_gl = make_pbr_mat(
            f"{nm}_GlassesMetal",
            (0.86, 0.68, 0.22) if gl == "round_gold" else (0.76, 0.80, 0.86),
            rough=0.20,
            metal=0.88,
        )
        if gl == "round_gold":
            for sx in (-1.0, 1.0):
                add_torus_bm(bm, 0.044, 0.0045, (sx * ex_abs, gy, gz), 0, rot_deg=(90, 0, 0), maj_s=22, min_s=6)
                add_bevel_box_bm(bm, (0.006, 0.210, 0.006), (sx * 0.198, -0.098, gz + 0.006), 0, bevel=0.001)
                add_bevel_box_bm(bm, (0.088, 0.006, 0.006), (sx * 0.155, gy, gz + 0.004), 0, bevel=0.001)
            add_bevel_box_bm(bm, (0.052, 0.006, 0.006), (0.0, gy, gz + 0.006), 0, bevel=0.001)
        else:
            for sx in (-1.0, 1.0):
                ex = sx * ex_abs
                add_bevel_box_bm(bm, (0.092, 0.008, 0.008), (ex, gy, gz + 0.026), 0, bevel=0.0015)
                add_bevel_box_bm(bm, (0.092, 0.008, 0.008), (ex, gy, gz - 0.026), 0, bevel=0.0015)
                add_bevel_box_bm(bm, (0.008, 0.008, 0.058), (ex - sx * 0.042, gy, gz), 0, bevel=0.0015)
                add_bevel_box_bm(bm, (0.008, 0.008, 0.058), (ex + sx * 0.042, gy, gz), 0, bevel=0.0015)
                add_bevel_box_bm(bm, (0.006, 0.210, 0.006), (sx * 0.198, -0.098, gz + 0.006), 0, bevel=0.001)
                add_bevel_box_bm(bm, (0.086, 0.006, 0.006), (sx * 0.155, gy, gz + 0.004), 0, bevel=0.001)
            add_bevel_box_bm(bm, (0.054, 0.006, 0.006), (0.0, gy, gz + 0.006), 0, bevel=0.001)
        o_gl = _finalize_bmesh(f"{nm}_Glasses", bm, [m_gl])
        assign_single_bone(o_gl, arm, "Head")
        created.append(o_gl)

    # 2. Roblox UGC Hats (Chef Cap / Guard Kepi — NO beanie!)
    hat = spec.get("hat")
    if hat == "chef_cap":
        bm = bmesh.new()
        m_hat = make_pbr_mat(f"{nm}_ChefCap", (0.76, 0.16, 0.16), rough=0.48)
        add_sphere_bm(bm, (0.215, 0.220, 0.115), (0.0, 0.005, 1.655), 0)
        add_bevel_box_bm(bm, (0.230, 0.150, 0.018), (0.0, -0.175, 1.615), 0, rot_deg=(10, 0, 0), bevel=0.006)
        o_h = _finalize_bmesh(f"{nm}_ChefCapObj", bm, [m_hat])
        assign_single_bone(o_h, arm, "Head")
        created.append(o_h)
    elif hat == "guard_kepi":
        bm = bmesh.new()
        m_kepi = make_pbr_mat(f"{nm}_KepiNavy", (0.12, 0.17, 0.32), rough=0.46)
        m_gold = make_pbr_mat(f"{nm}_KepiGold", (0.88, 0.70, 0.20), rough=0.22, metal=0.88)
        m_vis = make_pbr_mat(f"{nm}_KepiVisor", (0.07, 0.08, 0.10), rough=0.28)
        kepi_rings = [
            [(math.cos(2.0 * math.pi * i / 24) * r, math.sin(2.0 * math.pi * i / 24) * r, z) for i in range(24)]
            for z, r in ((1.595, 0.208), (1.645, 0.218), (1.715, 0.238))
        ]
        loft_rings(bm, kepi_rings, True, True, 0)
        add_torus_bm(bm, 0.212, 0.009, (0.0, 0.0, 1.605), 1, maj_s=24, min_s=6)
        add_sphere_bm(bm, (0.026, 0.014, 0.030), (0.0, -0.215, 1.655), 1, segs=12, rings=8)
        add_bevel_box_bm(bm, (0.250, 0.155, 0.018), (0.0, -0.215, 1.595), 2, rot_deg=(12, 0, 0), bevel=0.005)
        o_h = _finalize_bmesh(f"{nm}_GuardKepiObj", bm, [m_kepi, m_gold, m_vis])
        assign_single_bone(o_h, arm, "Head")
        created.append(o_h)

    # 3. Clean Roblox Back Accessory: Campus Backpack (flush on UpperTorso back y=+0.159!)
    bp = spec.get("backpack")
    if bp is not None:
        bm = bmesh.new()
        m_bp = make_pbr_mat(f"{nm}_Backpack", bp, rough=0.55)
        m_acc = make_pbr_mat(f"{nm}_BackpackAcc", spec.get("backpack_acc", (0.82, 0.80, 0.76)), rough=0.48)
        add_bevel_box_bm(bm, (0.420, 0.170, 0.430), (0.0, 0.240, 1.015), 0, bevel=0.048, segments=3)
        add_bevel_box_bm(bm, (0.310, 0.060, 0.165), (0.0, 0.330, 0.915), 1, bevel=0.018)
        # Clean top carry loop
        add_torus_bm(bm, 0.045, 0.012, (0.0, 0.220, 1.240), 0, rot_deg=(90, 0, 0), maj_s=14, min_s=6)
        o_bp = _finalize_bmesh(f"{nm}_BackpackObj", bm, [m_bp, m_acc])
        assign_single_bone(o_bp, arm, "Chest")
        created.append(o_bp)

    # 4. Clean Roblox Side Accessory: Canvas Tote Bag
    tote = spec.get("tote_bag")
    if tote is not None:
        bm = bmesh.new()
        m_t = make_pbr_mat(f"{nm}_ToteCanvas", tote, rough=0.58)
        m_tr = make_pbr_mat(f"{nm}_ToteTrim", (0.84, 0.56, 0.66), rough=0.52)
        add_bevel_box_bm(bm, (0.110, 0.240, 0.255), (0.365, 0.030, 0.720), 0, bevel=0.024)
        add_bevel_box_bm(bm, (0.116, 0.246, 0.026), (0.365, 0.030, 0.805), 1, bevel=0.005)
        o_t = _finalize_bmesh(f"{nm}_ToteObj", bm, [m_t, m_tr])
        assign_single_bone(o_t, arm, "Hips")
        created.append(o_t)

    # 5. Clean Roblox Waist Apron (Chef / Canteen)
    apron = spec.get("apron")
    if apron is not None:
        bm = bmesh.new()
        m_ap = make_pbr_mat(f"{nm}_Apron", apron, rough=0.56)
        m_tr = make_pbr_mat(f"{nm}_ApronTrim", (0.90, 0.88, 0.86), rough=0.52)
        add_bevel_box_bm(bm, (0.655, 0.340, 0.055), (0.0, 0.0, 0.745), 0, bevel=0.012)
        add_bevel_box_bm(bm, (0.560, 0.030, 0.340), (0.0, -0.172, 0.595), 0, bevel=0.010)
        add_bevel_box_bm(bm, (0.280, 0.024, 0.120), (0.0, -0.188, 0.590), 0, bevel=0.008)
        add_bevel_box_bm(bm, (0.270, 0.016, 0.016), (0.0, -0.196, 0.642), 1, bevel=0.004)
        o_ap = _finalize_bmesh(f"{nm}_ApronObj", bm, [m_ap, m_tr])
        assign_single_bone(o_ap, arm, "Hips")
        created.append(o_ap)

    return created


# ---------------------------------------------------------------------------
# 15 Customized 1:1 Roblox HCMUE Cast Specifications (NO Áo Dài, NO Beanie!)
# ---------------------------------------------------------------------------
CAST_SPECS: dict[str, dict[str, Any]] = {
    "leo": {
        "name": "Leo", "skin": (0.94, 0.78, 0.65),
        "top": (0.14, 0.58, 0.52), "accent": (0.92, 0.90, 0.85),
        "bottom": (0.14, 0.19, 0.30), "shoe": (0.16, 0.56, 0.50),
        "hair_vrm": "HairSample_Male.vrm", "hair_rgb": (0.09, 0.11, 0.18),
        "style": "hoodie", "glasses": "round_gold",
        "backpack": (0.18, 0.22, 0.34), "backpack_acc": (0.82, 0.80, 0.74),
        "eye_palette": "teal", "face_expr": "smug",
    },
    "marcus": {
        "name": "Marcus", "skin": (0.91, 0.74, 0.60),
        "top": (0.14, 0.15, 0.20), "sleeve": (0.90, 0.89, 0.86), "accent": (0.76, 0.16, 0.20),
        "bottom": (0.13, 0.14, 0.18), "shoe": (0.76, 0.16, 0.20),
        "hair_vrm": "Sakurada_Fumiriya.vrm", "hair_rgb": (0.08, 0.09, 0.12),
        "style": "varsity", "eye_palette": "amber", "face_expr": "happy",
    },
    "maya": {
        "name": "Maya", "skin": (0.95, 0.80, 0.68),
        "top": (0.86, 0.64, 0.18), "accent": (0.95, 0.94, 0.90),
        "bottom": (0.16, 0.22, 0.40), "shoe": (0.34, 0.20, 0.13),
        "hair_vrm": "Sendagaya_Shibu.vrm", "hair_rgb": (0.48, 0.27, 0.15),
        "style": "sweater", "skirted": True, "dress_shoe": True,
        "eye_palette": "warm_brown", "face_expr": "happy", "lashes": True,
    },
    "mr_cole": {
        "name": "MrCole", "skin": (0.92, 0.77, 0.65),
        "top": (0.22, 0.24, 0.30), "accent": (0.78, 0.14, 0.16),
        "bottom": (0.18, 0.20, 0.26), "shoe": (0.12, 0.11, 0.11),
        "hair_vrm": "Sakurada_Fumiriya.vrm", "hair_rgb": (0.68, 0.70, 0.76),
        "style": "blazer", "dress_shoe": True, "glasses": "rect_silver",
        "eye_palette": "steel", "face_expr": "stern",
    },
    "chef_sam": {
        "name": "ChefSam", "skin": (0.89, 0.72, 0.58),
        "top": (0.94, 0.94, 0.92), "accent": (0.76, 0.16, 0.16),
        "bottom": (0.17, 0.19, 0.24), "shoe": (0.14, 0.13, 0.13),
        "hair_vrm": "HairSample_Male.vrm", "hair_rgb": (0.22, 0.16, 0.12),
        "style": "chef", "dress_shoe": True, "hat": "chef_cap", "apron": (0.76, 0.16, 0.16),
        "eye_palette": "gold", "face_expr": "happy",
    },
    "sv_pe_male": {
        "name": "SvPeMale", "skin": (0.93, 0.76, 0.63),
        "top": (0.15, 0.40, 0.84), "accent": (0.94, 0.95, 0.97),
        "bottom": (0.12, 0.17, 0.32), "shoe": (0.90, 0.91, 0.93),
        "hair_vrm": "Sakurada_Fumiriya.vrm", "hair_rgb": (0.09, 0.10, 0.14),
        "style": "hcmue_pe", "short_sleeves": True,
        "eye_palette": "warm_brown", "face_expr": "happy",
    },
    "sv_pe_female": {
        "name": "SvPeFemale", "skin": (0.95, 0.80, 0.68),
        "top": (0.16, 0.42, 0.86), "accent": (0.94, 0.95, 0.97),
        "bottom": (0.12, 0.17, 0.32), "shoe": (0.90, 0.91, 0.93),
        "hair_vrm": "Sendagaya_Shibu.vrm", "hair_rgb": (0.11, 0.10, 0.15),
        "style": "hcmue_pe", "short_sleeves": True,
        "eye_palette": "warm_brown", "face_expr": "happy", "lashes": True,
    },
    "sv_aodai": {
        # Kept preset key `sv_aodai` for timeline compatibility, styled as clean modern white blouse + navy trousers (NO Áo Dài!)
        "name": "SvAoDai", "skin": (0.96, 0.81, 0.69),
        "top": (0.95, 0.95, 0.94), "accent": (0.48, 0.68, 0.88),
        "bottom": (0.14, 0.20, 0.36), "shoe": (0.18, 0.16, 0.20),
        "hair_vrm": "Sendagaya_Shino.vrm", "hair_rgb": (0.08, 0.08, 0.12),
        "style": "shirt_ribbon", "dress_shoe": True,
        "eye_palette": "warm_brown", "face_expr": "happy", "lashes": True,
    },
    "sv_shirt_male": {
        "name": "SvShirtMale", "skin": (0.93, 0.77, 0.64),
        "top": (0.93, 0.94, 0.96), "accent": (0.32, 0.40, 0.54),
        "bottom": (0.16, 0.18, 0.23), "shoe": (0.20, 0.26, 0.40),
        "hair_vrm": "HairSample_Male.vrm", "hair_rgb": (0.12, 0.11, 0.14),
        "style": "shirt_male", "glasses": "rect_silver",
        "backpack": (0.14, 0.20, 0.36), "backpack_acc": (0.64, 0.72, 0.82),
        "eye_palette": "steel", "face_expr": "smug",
    },
    "sv_pastel_female": {
        "name": "SvPastelFemale", "skin": (0.95, 0.80, 0.68),
        "top": (0.86, 0.58, 0.68), "accent": (0.95, 0.94, 0.91),
        "bottom": (0.16, 0.20, 0.36), "shoe": (0.78, 0.56, 0.62),
        "hair_vrm": "Sendagaya_Shino.vrm", "hair_rgb": (0.36, 0.22, 0.15),
        "style": "cardigan", "skirted": True, "tote_bag": (0.84, 0.80, 0.72),
        "eye_palette": "warm_brown", "face_expr": "happy", "lashes": True,
    },
    "sv_club_polo": {
        "name": "SvClubPolo", "skin": (0.92, 0.75, 0.62),
        "top": (0.14, 0.24, 0.52), "accent": (0.86, 0.68, 0.20),
        "bottom": (0.68, 0.58, 0.42), "shoe": (0.22, 0.28, 0.42),
        "hair_vrm": "HairSample_Male.vrm", "hair_rgb": (0.22, 0.16, 0.12),
        "style": "club_polo", "short_sleeves": True, "glasses": "round_gold",
        "eye_palette": "amber", "face_expr": "smug",
    },
    "guard_bac": {
        "name": "GuardBac", "skin": (0.86, 0.69, 0.56),
        "top": (0.50, 0.70, 0.86), "accent": (0.12, 0.16, 0.30),
        "bottom": (0.12, 0.16, 0.30), "shoe": (0.10, 0.10, 0.12),
        "hair_vrm": "Sakurada_Fumiriya.vrm", "hair_rgb": (0.46, 0.48, 0.52),
        "style": "guard", "short_sleeves": True, "dress_shoe": True, "hat": "guard_kepi",
        "eye_palette": "steel", "face_expr": "stern",
    },
    "lecturer_ms_lan": {
        "name": "LecturerMsLan", "skin": (0.94, 0.78, 0.66),
        "top": (0.14, 0.56, 0.52), "accent": (0.86, 0.74, 0.42),
        "bottom": (0.15, 0.18, 0.28), "shoe": (0.14, 0.16, 0.19),
        "hair_vrm": "Sendagaya_Shino.vrm", "hair_rgb": (0.18, 0.12, 0.10),
        "style": "lecturer_jade", "dress_shoe": True, "glasses": "rect_silver",
        "eye_palette": "warm_brown", "face_expr": "happy", "lashes": True,
    },
    "canteen_co": {
        "name": "CanteenCo", "skin": (0.91, 0.74, 0.61),
        "top": (0.88, 0.80, 0.68), "accent": (0.68, 0.16, 0.20),
        "bottom": (0.18, 0.18, 0.24), "shoe": (0.20, 0.17, 0.16),
        "hair_vrm": "Sendagaya_Shibu.vrm", "hair_rgb": (0.26, 0.18, 0.13),
        "style": "canteen", "short_sleeves": True, "dress_shoe": True, "apron": (0.68, 0.16, 0.20),
        "eye_palette": "gold", "face_expr": "happy", "lashes": True,
    },
    "thth_student": {
        "name": "ThthStudent", "skin": (0.95, 0.80, 0.68),
        "top": (0.94, 0.95, 0.97), "accent": (0.14, 0.22, 0.46),
        "bottom": (0.14, 0.20, 0.38), "shoe": (0.88, 0.89, 0.91),
        "hair_vrm": "Sendagaya_Shibu.vrm", "hair_rgb": (0.09, 0.10, 0.14),
        "style": "thth", "short_sleeves": True, "skirted": True,
        "backpack": (0.18, 0.52, 0.84), "backpack_acc": (0.90, 0.90, 0.92),
        "eye_palette": "teal", "face_expr": "happy", "lashes": True,
    },
}


# ---------------------------------------------------------------------------
# Build Complete 1:1 Official Roblox `R15_Block.fbx` Character Rig
# ---------------------------------------------------------------------------
def build_r15_character(key: str) -> dict[str, Any]:
    spec = CAST_SPECS[key]
    nm = spec["name"]
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Import Roblox Corporation's official 15-part `R15_Block.fbx`
    bpy.ops.import_scene.fbx(filepath=str(ROBLOX_FBX))
    bpy.context.view_layer.update()

    geos = {o.name.split(".")[0]: o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith("_Geo")}
    mw_map = {gnm: o.matrix_world.copy() for gnm, o in geos.items()}
    all_pts = [mw_map[gnm] @ v.co for gnm, o in geos.items() for v in o.data.vertices]
    zmin, zmax = min(p.z for p in all_pts), max(p.z for p in all_pts)
    sf = 1.62 / max(1e-5, zmax - zmin)

    for o in list(bpy.data.objects):
        if o not in geos.values():
            bpy.data.objects.remove(o, do_unlink=True)

    for gnm, o in geos.items():
        for md in list(o.modifiers):
            o.modifiers.remove(md)
        mw = mw_map[gnm]
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
        for v in o.data.vertices:
            p = mw @ v.co
            v.co = Vector((p.x * sf, p.y * sf, (p.z - zmin) * sf))
        o.data.update()

    # Rotate Left & Right arms cleanly around EXACT ARM CENTERLINE SHOULDER SOCKETS (±0.476, 0.0, 1.112)
    # by exact -90/+90 deg into TRUE horizontal T-Pose so arm centerline stays 100% co-linear with
    # UpperArm/Forearm/Hand bones (ZERO upward shift into face/glasses, ZERO off-axis forearm swing!).
    piv_l = Vector((0.476, 0.0, 1.112))
    piv_r = Vector((-0.476, 0.0, 1.112))
    rot_l = Matrix.Translation(piv_l) @ Matrix.Rotation(math.radians(-90.0), 4, "Y") @ Matrix.Translation(-piv_l)
    rot_r = Matrix.Translation(piv_r) @ Matrix.Rotation(math.radians(+90.0), 4, "Y") @ Matrix.Translation(-piv_r)
    for gnm in ("LeftUpperArm_Geo", "LeftLowerArm_Geo", "LeftHand_Geo"):
        for v in geos[gnm].data.vertices:
            v.co = rot_l @ v.co
        geos[gnm].data.update()
    for gnm in ("RightUpperArm_Geo", "RightLowerArm_Geo", "RightHand_Geo"):
        for v in geos[gnm].data.vertices:
            v.co = rot_r @ v.co
        geos[gnm].data.update()

    # 2. Paint & assign crisp 512x512 Classic Roblox Shirt & Pants UV Textures!
    m_skin = make_pbr_mat(f"{nm}_Skin", spec["skin"], rough=0.44)
    m_torso = make_tex_mat(f"{nm}_RobloxShirt", paint_roblox_torso_tex(key, spec), rough=0.58)
    m_arm = make_tex_mat(f"{nm}_RobloxSleeve", paint_roblox_arm_tex(key, spec), rough=0.58)
    m_leg = make_tex_mat(f"{nm}_RobloxPants", paint_roblox_leg_tex(key, spec), rough=0.60)

    for gnm, o in geos.items():
        o.data.materials.clear()
        if "Head" in gnm:
            o.data.materials.append(m_skin)
        elif "Torso" in gnm:
            o.data.materials.append(m_torso)
        elif "Arm" in gnm or "Hand" in gnm:
            o.data.materials.append(m_arm)
        else:
            o.data.materials.append(m_leg)

    # 3. Build exact 20-bone `R15_TPose_21Bones` Armature snapped to `R15_Block.fbx` joints!
    ad = bpy.data.armatures.new(f"{nm}_RigData")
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

    _b("Root", (0, 0, 0.0), (0, 0, 0.14), None)
    _b("Hips", (0, 0, 0.635), (0, 0, 0.762), "Root")
    _b("Spine", (0, 0, 0.762), (0, 0, 0.960), "Hips")
    _b("Chest", (0, 0, 0.960), (0, 0, 1.220), "Spine")
    _b("Neck", (0, 0, 1.220), (0, 0, 1.270), "Chest")
    _b("Head", (0, 0, 1.270), (0, 0, 1.620), "Neck")

    # Exact arm joint centers after -90/+90 deg rotation around (±0.476, 0, 1.112):
    # Shoulder socket = ±0.476, Elbow = ±(0.476 + (1.112 - 0.964)) = ±0.624, Wrist = ±(0.476 + (1.112 - 0.722)) = ±0.866!
    _b("Shoulder.L", (0.200, 0, 1.112), (0.476, 0, 1.112), "Chest")
    _b("UpperArm.L", (0.476, 0, 1.112), (0.624, 0, 1.112), "Shoulder.L")
    _b("Forearm.L", (0.624, 0, 1.112), (0.866, 0, 1.112), "UpperArm.L")
    _b("Hand.L", (0.866, 0, 1.112), (0.960, 0, 1.112), "Forearm.L")

    _b("Shoulder.R", (-0.200, 0, 1.112), (-0.476, 0, 1.112), "Chest")
    _b("UpperArm.R", (-0.476, 0, 1.112), (-0.624, 0, 1.112), "Shoulder.R")
    _b("Forearm.R", (-0.624, 0, 1.112), (-0.866, 0, 1.112), "UpperArm.R")
    _b("Hand.R", (-0.866, 0, 1.112), (-0.960, 0, 1.112), "Forearm.R")

    _b("Thigh.L", (0.159, 0, 0.635), (0.159, -0.01, 0.374), "Hips", roll=0.0)
    _b("Shin.L", (0.159, -0.01, 0.374), (0.159, 0, 0.080), "Thigh.L", roll=0.0)
    _b("Foot.L", (0.159, 0, 0.080), (0.159, -0.15, 0.02), "Shin.L", roll=0.0)

    _b("Thigh.R", (-0.159, 0, 0.635), (-0.159, -0.01, 0.374), "Hips", roll=0.0)
    _b("Shin.R", (-0.159, -0.01, 0.374), (-0.159, 0, 0.080), "Thigh.R", roll=0.0)
    _b("Foot.R", (-0.159, 0, 0.080), (-0.159, -0.15, 0.02), "Shin.R", roll=0.0)

    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"

    part_to_bone = {
        "Head_Geo": "Head", "UpperTorso_Geo": "Chest", "LowerTorso_Geo": "Hips",
        "LeftUpperArm_Geo": "UpperArm.L", "LeftLowerArm_Geo": "Forearm.L", "LeftHand_Geo": "Hand.L",
        "RightUpperArm_Geo": "UpperArm.R", "RightLowerArm_Geo": "Forearm.R", "RightHand_Geo": "Hand.R",
        "LeftUpperLeg_Geo": "Thigh.L", "LeftLowerLeg_Geo": "Shin.L", "LeftFoot_Geo": "Foot.L",
        "RightUpperLeg_Geo": "Thigh.R", "RightLowerLeg_Geo": "Shin.R", "RightFoot_Geo": "Foot.R",
    }
    for gnm, o in geos.items():
        assign_single_bone(o, arm, part_to_bone[gnm])

    # Merge all 15 Roblox body parts cleanly into ONE sleek SkinnedMesh `{nm}_Body` (single draw-call efficiency!)
    geo_list = list(geos.values())
    for o in geo_list:
        if o.data.uv_layers:
            o.data.uv_layers[0].name = "UVMap"
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = geo_list[0]
    for o in geo_list:
        o.select_set(True)
    bpy.ops.object.join()
    body_obj = bpy.context.active_object
    body_obj.name = f"{nm}_Body"

    # 4. Curved 4-Layer Animated `FaceCanvasMat` flush on front cylinder wall of Head_Geo!
    nx, nz = 20, 14
    verts, faces, uvs = [], [], []
    yaw_h = math.radians(52.0)
    for j in range(nz + 1):
        v = j / float(nz)
        z = 1.295 + v * 0.265
        for i in range(nx + 1):
            u = i / float(nx)
            yaw = -yaw_h + u * 2.0 * yaw_h
            verts.append((0.1935 * math.sin(yaw), -0.1935 * math.cos(yaw), z))
            uvs.append((u, v))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    fm = bpy.data.meshes.new(f"{nm}_FaceCanvas_Mesh")
    fm.from_pydata(verts, [], faces)
    fm.update()
    uvl = fm.uv_layers.new(name="UVMap")
    for p in fm.polygons:
        p.use_smooth = True
        for li in p.loop_indices:
            uvl.data[li].uv = uvs[fm.loops[li].vertex_index]
    face_obj = bpy.data.objects.new(f"{nm}_FaceCanvas", fm)
    face_png = paint_roblox_face_preview(key, spec.get("face_expr", "happy"), spec["eye_palette"], bool(spec.get("lashes", False)))
    face_obj.data.materials.append(make_face_canvas_mat("FaceCanvasMat", preview_png=face_png))
    bpy.context.scene.collection.objects.link(face_obj)
    assign_single_bone(face_obj, arm, "Head")

    # 5. Artist-Sculpted Layered CC0 Roblox UGC Hair fitted cleanly OVER Head_Geo (zero bald spots, eyes 100% clear!)
    vrm_hair = spec["hair_vrm"]
    h_lnk = TMP_DIR / (Path(vrm_hair).stem + ".glb")
    if not h_lnk.exists():
        h_lnk.symlink_to(VROID_DIR / vrm_hair)
    b_h = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(h_lnk))
    h_added = list(set(bpy.data.objects) - b_h)
    hair_o = next(o for o in h_added if o.type == "MESH" and "Hair" in o.name)
    mw = hair_o.matrix_world.copy()
    for o in h_added:
        if o != hair_o:
            bpy.data.objects.remove(o, do_unlink=True)
    for md in list(hair_o.modifiers):
        hair_o.modifiers.remove(md)
    hair_o.parent = None
    hair_o.matrix_world = Matrix.Identity(4)

    pts = [Vector((-(mw @ v.co).x, -(mw @ v.co).y, (mw @ v.co).z)) for v in hair_o.data.vertices]
    hz1 = max(p.z for p in pts)
    top_pts = [p for p in pts if p.z > hz1 - 0.16]
    tw = max(p.x for p in top_pts) - min(p.x for p in top_pts)
    td = max(p.y for p in top_pts) - min(p.y for p in top_pts)
    sx = 0.518 / max(0.10, tw)
    sy = 0.518 / max(0.10, td)
    sz = 0.5 * (sx + sy) * 0.90
    tc_x = 0.5 * (min(p.x for p in top_pts) + max(p.x for p in top_pts))
    tc_y = 0.5 * (min(p.y for p in top_pts) + max(p.y for p in top_pts))

    hair_top_z = 1.665 if spec.get("hat") else 1.748
    for v, p in zip(hair_o.data.vertices, pts):
        nx_p = (p.x - tc_x) * sx
        ny_p = (p.y - tc_y) * sy + 0.014
        nz_p = hair_top_z + (p.z - hz1) * sz
        # Lift front bangs slightly above eyes so the animated Roblox FaceCanvas stays 100% readable!
        if ny_p < -0.10 and abs(nx_p) < 0.155 and nz_p < 1.545:
            nz_p = 1.545 + (nz_p - 1.545) * 0.32
            ny_p -= 0.016
        # Keep hair dome cleanly proud of Head_Geo's rounded top bevel!
        if not spec.get("hat") and nz_p > 1.54 and ny_p < -0.05:
            ny_p -= 0.012
        v.co = Vector((nx_p, ny_p, nz_p))
    hair_o.data.update()
    hair_o.name = f"{nm}_Hair"
    m_hair = make_pbr_mat(f"{nm}_UGCHair", spec["hair_rgb"], rough=0.46)
    m_hair.use_backface_culling = False
    hair_o.data.materials.clear()
    hair_o.data.materials.append(m_hair)
    assign_single_bone(hair_o, arm, "Head")

    # 6. Sleek Roblox UGC Accessories (glasses, backpacks, tote, chef cap, guard kepi, aprons — NO Áo Dài, NO beanie!)
    acc_objs = build_roblox_ugc_accessories(nm, spec, arm)
    all_meshes = [body_obj, face_obj, hair_o, *acc_objs]
    total_polys = sum(len(o.data.polygons) for o in all_meshes)

    return {
        "rig": arm,
        "meshes": all_meshes,
        "spec": spec,
        "polys": total_polys,
        "hips_z": 0.635,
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
        img = bpy.data.images.load(str(preview_png), check_existing=False)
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
        export_morph=False,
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
        "engine": "roblox_official_r15_block_v7",
        "characters": {},
    }
    humanoid_keys = list(CAST_SPECS.keys())

    for key in humanoid_keys:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        res = build_r15_character(key)
        kb = _export_glb(CAST_OUT / f"{key}.glb")
        manifest["characters"][key] = {
            "file": f"{key}.glb",
            "size_kb": kb,
            "eye_palette": res["spec"]["eye_palette"],
            "style": res["spec"]["style"],
            "bones": len(res["rig"].data.bones),
            "polys": res["polys"],
            "hips_z": res["hips_z"],
        }
        print(f"  [ROBLOX 1:1 V7 GLB] {key:16s} -> {kb:6.1f} KB ({res['polys']} polys, hips_z={res['hips_z']})", flush=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    milo = build_r15_milo()
    kb = _export_glb(CAST_OUT / "milo.glb")
    manifest["characters"]["milo"] = {"file": "milo.glb", "size_kb": kb, "bones": len(milo["rig"].data.bones)}
    print(f"  [CAST GLB] milo.glb         -> {kb:6.1f} KB ({len(milo['rig'].data.bones)} bones)", flush=True)

    (CAST_OUT / "cast_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # Render crisp VF Studio V7.0 16-Character 1:1 Roblox Lineup QA Sheet!
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    apply_filmic_eevee_settings(scene, width=1920, height=1080, fps=24, samples=24, bloom=True)
    apply_filmic_lighting(scene, focus_pt=(0.0, 0.5, 1.15), mood="filmic_daylight")

    floor_bm = bmesh.new()
    add_bevel_box_bm(floor_bm, (18.0, 12.0, 0.1), (0.0, 1.0, -0.05), 0, bevel=0.0)
    _finalize_bmesh("Floor", floor_bm, [make_pbr_mat("StudioFloor", (0.24, 0.26, 0.32), rough=0.45)])
    riser_bm = bmesh.new()
    add_bevel_box_bm(riser_bm, (14.0, 2.2, 0.42), (0.0, 1.9, 0.21), 0, bevel=0.02)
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
        x = (idx - (len(front_keys) - 1) * 0.5) * 1.32
        _import_posed(k, (x, 0.0, 0.0))

    for idx, k in enumerate(back_keys):
        x = (idx - (len(back_keys) - 1) * 0.5) * 1.28
        _import_posed(k, (x, 1.85, 0.42))

    _import_posed("milo", (-3.25, -0.42, 0.0))

    cam_d = bpy.data.cameras.new("LineupCam")
    cam_d.lens = 35.0
    cam_o = bpy.data.objects.new("LineupCam", cam_d)
    bpy.context.scene.collection.objects.link(cam_o)
    cam_o.location = Vector((0.0, -9.8, 1.58))
    cam_o.rotation_euler = (Vector((0.0, 0.55, 1.02)) - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_o

    lineup_out = CAST_OUT / "studio_v3_r15_cast_lineup.jpg"
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.render.filepath = str(lineup_out)
    bpy.ops.render.render(write_still=True)
    print(f"  [QA LINEUP V7] Saved -> {lineup_out}", flush=True)
    return manifest


if __name__ == "__main__":
    export_all_cast_and_lineup()
