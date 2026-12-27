"""
Blender 5.2.6 LTS (EEVEE on RTX 4050) Authentic Roblox R6 Animation Renderer for:
  "IN THIS TOWN" — Episode 03: "100 WORDS A DAY" (~95-110s, 1080x1920 @ 30fps)

Features:
  - Authentic Aeresei R6_V222 MBlocky geometry + BLENDED crisp 2D Roblox face decals & glowing word counters
  - 13 distinct high-retention shots across 2 rich locations (Town Street + Grand Town Vault Lobby)
  - Instant mid-shot Concrete Statue transformation (Shot 2 citizen, Shot 10 Mr. Vance, Shot 13 1s Narrator freeze!)
  - Multi-shard parallel RTX 4050 GPU rendering (--mode stills | shard | full | encode)
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from shared_assets import add_box, add_cyl, add_empty, build_digital_watch, hex_to_rgba, make_image_emission_mat, make_mat  # noqa: E402
from render_ep02_one_dollar_tag import (  # noqa: E402
    add_camera,
    add_floating_tag,
    add_sunny_sky_clouds,
    add_sunny_tree,
    animate_tag_bob,
    animate_walk_cycle,
    kf_hide,
    kf_loc,
    kf_rot,
    kf_scale,
    load_verified_r6_meshes,
    make_alpha_decal_mat,
    make_alpha_emissive_mat,
    make_image_lit_mat,
    set_bezier_curves,
    spawn_r6_part,
)


# =============================================================================
# MATERIALS & ENHANCED CHARACTER / PROP BUILDERS FOR EPISODE 03
# =============================================================================

def make_ep03_materials(textures: dict[str, str]) -> dict[str, bpy.types.Material]:
    mats: dict[str, bpy.types.Material] = {
        # Characters & Skin
        "skin_warm": make_mat("E3_SkinWarm", "#E8BE9E", roughness=0.44, coat_weight=0.14),
        "skin_light": make_mat("E3_SkinLight", "#F4D2B8", roughness=0.44, coat_weight=0.14),
        "skin_tan": make_mat("E3_SkinTan", "#D4A07A", roughness=0.45, coat_weight=0.14),
        "hair_charcoal": make_mat("E3_HairCharcoal", "#1D1F24", roughness=0.68),
        "hair_brown": make_mat("E3_HairBrown", "#5C3A24", roughness=0.64),
        "hair_blonde": make_mat("E3_HairBlonde", "#E6C15A", roughness=0.62),
        # Shared Narrator Anchor
        "hoodie_slate": make_mat("E3_HoodieSlate", "#465E78", roughness=0.58, coat_weight=0.08),
        "pants_dgray": make_mat("E3_PantsDGray", "#282D36", roughness=0.62),
        "boots_black": make_mat("E3_BootsBlack", "#121418", roughness=0.36, coat_weight=0.25),
        # Mia, Mr. Vance, Sheriff, Citizens
        "mia_coral": make_mat("E3_MiaCoral", "#F26A63", roughness=0.52),
        "jeans_blue": make_mat("E3_JeansBlue", "#355C8C", roughness=0.62),
        "vance_suit": make_mat("E3_VanceSuit", "#1B202B", roughness=0.36, coat_weight=0.30),
        "vance_gold": make_mat("E3_VanceGold", "#E8B938", roughness=0.26, metallic=0.82),
        "shirt_white": make_mat("E3_ShirtWhite", "#F4F6FA", roughness=0.48),
        "sheriff_tan": make_mat("E3_SheriffTan", "#B59564", roughness=0.56),
        "sheriff_navy": make_mat("E3_SheriffNavy", "#1D2C44", roughness=0.56),
        "sheriff_hat": make_mat("E3_SheriffHat", "#5C4328", roughness=0.62),
        "shirt_teal": make_mat("E3_ShirtTeal", "#2BA89C", roughness=0.48),
        "shirt_coral": make_mat("E3_ShirtCoral", "#F06458", roughness=0.48),
        "shirt_yellow": make_mat("E3_ShirtYellow", "#F4C430", roughness=0.48),
        "shirt_purple": make_mat("E3_ShirtPurple", "#7E57C2", roughness=0.48),
        "shirt_orange": make_mat("E3_ShirtOrange", "#F28A30", roughness=0.48),
        # Solid Concrete Statue Material (instant unmistakable visual transformation!)
        "statue_stone": make_mat("E3_StatueStone", "#9AA0A8", roughness=0.88),
        "statue_dark": make_mat("E3_StatueDark", "#747A82", roughness=0.90),
        # Town Street & Grand Town Vault Architecture
        "grass_lush": make_mat("E3_GrassLush", "#56B847", roughness=0.76),
        "sidewalk": make_mat("E3_Sidewalk", "#D4CFC4", roughness=0.80),
        "asphalt": make_mat("E3_Asphalt", "#3A404A", roughness=0.84),
        "shop_cream": make_mat("E3_ShopCream", "#F3E8D2", roughness=0.72),
        "shop_teal": make_mat("E3_ShopTeal", "#4AB3A8", roughness=0.68),
        "shop_coral": make_mat("E3_ShopCoral", "#E87A64", roughness=0.68),
        "shop_mustard": make_mat("E3_ShopMustard", "#E5B64C", roughness=0.68),
        "shop_blue": make_mat("E3_ShopBlue", "#5B92D6", roughness=0.68),
        "trunk_brown": make_mat("E3_TrunkBrown", "#7A5236", roughness=0.82),
        "leaf_bright": make_mat("E3_LeafBright", "#3CA642", roughness=0.72),
        "cloud_white": make_mat("E3_CloudWhite", "#FFFFFF", roughness=0.9, emission_hex="#FFFFFF", emission_strength=0.35),
        "glass_sky": make_mat("E3_GlassSky", "#88C9F2", roughness=0.14, coat_weight=0.75),
        # Bank / Town Vault Materials
        "granite_ext": make_mat("E3_GraniteExt", "#D8D4C8", roughness=0.58),
        "marble_floor": make_mat("E3_MarbleFloor", "#ECE8DF", roughness=0.16, coat_weight=0.75),
        "marble_col": make_mat("E3_MarbleCol", "#E4DEC8", roughness=0.34, coat_weight=0.25),
        "vault_steel": make_mat("E3_VaultSteel", "#5E6876", roughness=0.26, metallic=0.88),
        "vault_dark": make_mat("E3_VaultDark", "#181C24", roughness=0.65),
        "brass_gold": make_mat("E3_BrassGold", "#E0B446", roughness=0.22, metallic=0.92),
        "mahogany": make_mat("E3_Mahogany", "#4A2016", roughness=0.26, coat_weight=0.68),
        "alarm_red": make_mat("E3_AlarmRed", "#FF2430", roughness=0.12, emission_hex="#FF1E2B", emission_strength=14.0),
        "booster_cyan": make_mat("E3_BoosterCyan", "#30F0FF", roughness=0.12, emission_hex="#30F0FF", emission_strength=6.0),
        "cardboard": make_mat("E3_Cardboard", "#C89C68", roughness=0.85),
        "bill_green": make_mat("E3_BillGreen", "#58A452", roughness=0.68),
        "rubber_band": make_mat("E3_RubberBand", "#D93A32", roughness=0.70),
        "dust_puff": make_mat("E3_DustPuff", "#F6F0E6", roughness=0.90, emission_hex="#FFF8EC", emission_strength=0.4),
        "gold_sparkle": make_mat("E3_GoldSparkle", "#FFE866", roughness=0.1, emission_hex="#FFD700", emission_strength=4.5),
        "watch_body": make_mat("E3_WatchBody", "#15171C", roughness=0.40),
        "watch_metal": make_mat("E3_WatchMetal", "#78808C", roughness=0.28, metallic=0.82),
    }

    if "bill_100" in textures:
        mats["bill_100"] = make_image_lit_mat("E3_Bill100Mat", textures["bill_100"], roughness=0.62)
    if "sign_hello" in textures:
        mats["sign_hello"] = make_image_lit_mat("E3_SignHelloMat", textures["sign_hello"], roughness=0.78)
    if "sign_pawn_receipt" in textures:
        mats["sign_pawn_receipt"] = make_image_lit_mat("E3_SignReceiptMat", textures["sign_pawn_receipt"], roughness=0.72)
    if "sign_town_vault" in textures:
        mats["sign_town_vault"] = make_image_lit_mat("E3_SignVaultMat", textures["sign_town_vault"], roughness=0.45)
    if "lcd_1159" in textures:
        mats["lcd_1159"] = make_image_emission_mat("E3_LCD1159", textures["lcd_1159"], strength=2.6)

    for k, p in textures.items():
        if k.startswith("face_"):
            mats[k] = make_alpha_decal_mat(f"E3_{k}", p)
        elif k.startswith("cnt_"):
            strength = 3.2 if ("gold" in k or "red" in k or "100" in k) else 2.5
            mats[k] = make_alpha_emissive_mat(f"E3_{k}", p, strength=strength)

    return mats


def build_ep03_char(
    name: str,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    role: str = "narrator",
    face_key: str = "face_deadpan",
    alt_face_key: str | None = None,
    concrete_statue: bool = False,
    shirt_key: str = "shirt_teal",
    pants_key: str = "jeans_blue",
    hair_key: str = "hair_brown",
    skin_key: str = "skin_warm",
    scale: float = 1.0,
) -> dict[str, bpy.types.Object]:
    """
    Build authentic Roblox R6 MBlocky characters for Episode 03 cast:
      role: 'narrator' | 'mia' | 'vance' | 'sheriff' | 'citizen'
      concrete_statue=True converts the entire character into a solid matte concrete-gray statue!
    """
    torso_w = 1.0
    if role == "narrator":
        shirt_key, pants_key, hair_key, skin_key = "hoodie_slate", "pants_dgray", "hair_charcoal", "skin_warm"
    elif role == "mia":
        shirt_key, pants_key, hair_key, skin_key, scale = "mia_coral", "jeans_blue", "hair_brown", "skin_warm", 0.78
    elif role == "vance":
        shirt_key, pants_key, hair_key, skin_key, torso_w, scale = "vance_suit", "vance_suit", "hair_charcoal", "skin_light", 1.18, 1.06
    elif role == "sheriff":
        shirt_key, pants_key, hair_key, skin_key, scale = "sheriff_tan", "sheriff_navy", "hair_brown", "skin_tan", 1.04

    if concrete_statue:
        shirt_key = "statue_stone"
        pants_key = "statue_dark"
        hair_key = "statue_dark"
        skin_key = "statue_stone"

    root = add_empty(f"{name}_Root", collection=col)
    root.scale = (scale, scale, scale)
    hips = add_empty(f"{name}_Hips", loc=(0.0, 0.0, 0.72), parent=root, collection=col)
    torso = spawn_r6_part(f"{name}_Torso", "Torso_MBlocky", (0.0, 0.0, 0.0), mats[shirt_key], hips, col, scale=(torso_w, 1.0, 1.0))

    if role == "narrator":
        add_box(f"{name}_Pocket", (0.44, 0.05, 0.19), loc=(0.0, -0.19, 0.16), mat=mats[shirt_key], parent=torso, bevel=0.014, collection=col)
        add_box(f"{name}_Hood", (0.52, 0.18, 0.19), loc=(0.0, 0.21, 0.62), mat=mats[shirt_key], parent=torso, bevel=0.02, collection=col)
        if not concrete_statue:
            for dx in (-0.09, 0.09):
                add_box(f"{name}_Str_{dx}", (0.024, 0.024, 0.22), loc=(dx, -0.195, 0.52), mat=mats["shirt_white"], parent=torso, bevel=0.005, collection=col)
    elif role == "vance":
        w_m = mats["statue_stone"] if concrete_statue else mats["shirt_white"]
        t_m = mats["statue_dark"] if concrete_statue else mats["vance_gold"]
        add_box(f"{name}_ShirtV", (0.24, 0.03, 0.44), loc=(0.0, -0.184, 0.48), mat=w_m, parent=torso, bevel=0.006, collection=col)
        add_box(f"{name}_Tie", (0.095, 0.038, 0.48), loc=(0.0, -0.198, 0.44), mat=t_m, parent=torso, bevel=0.01, collection=col)
    elif role == "sheriff":
        # Gold 5-point sheriff star badge + dark belt!
        add_box(f"{name}_Badge", (0.12, 0.04, 0.12), loc=(-0.18, -0.192, 0.48), rot=(0.0, math.pi / 4.0, 0.0), mat=mats["brass_gold"], parent=torso, bevel=0.01, collection=col)
        add_box(f"{name}_Belt", (0.76, 0.40, 0.10), loc=(0.0, 0.0, 0.06), mat=mats["boots_black"], parent=torso, bevel=0.01, collection=col)

    neck = add_empty(f"{name}_Neck", loc=(0.0, 0.0, 0.72), parent=hips, collection=col)
    spawn_r6_part(f"{name}_Head", "Head_MBlocky", (0.0, 0.0, 0.0), mats[skin_key], neck, col)

    def _mount_face(fname: str, fmat: bpy.types.Material) -> bpy.types.Object:
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, -0.224, 0.18), rotation=(math.pi / 2.0, 0.0, 0.0))
        fp = bpy.context.active_object
        fp.name = fname
        fp.scale = (0.37, 0.37, 1.0)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        fp.data.materials.append(fmat)
        fp.visible_shadow = False
        fp.parent = neck
        for c in list(fp.users_collection):
            c.objects.unlink(fp)
        col.objects.link(fp)
        return fp

    face_main = _mount_face(f"{name}_FaceMain", mats[face_key])
    face_alt = None
    if alt_face_key:
        face_alt = _mount_face(f"{name}_FaceAlt", mats[alt_face_key])
        face_alt.hide_render = True
        face_alt.hide_viewport = True

    if role == "sheriff":
        # Wide-brim Sheriff Hat!
        add_cyl(f"{name}_HatBrim", radius=0.40, depth=0.045, vertices=16, loc=(0.0, 0.0, 0.39), mat=mats["sheriff_hat"], parent=neck, collection=col)
        add_cyl(f"{name}_HatCrown", radius=0.22, depth=0.22, vertices=14, loc=(0.0, 0.0, 0.50), mat=mats["sheriff_hat"], parent=neck, collection=col)
        add_box(f"{name}_HatStar", (0.08, 0.04, 0.08), loc=(0.0, -0.22, 0.49), rot=(0.0, math.pi / 4.0, 0.0), mat=mats["brass_gold"], parent=neck, bevel=0.006, collection=col)
    elif role == "mia":
        # Cute hair with twin side buns/ponytail!
        add_box(f"{name}_HairTop", (0.48, 0.46, 0.14), loc=(0.0, 0.02, 0.39), mat=mats[hair_key], parent=neck, bevel=0.025, collection=col)
        add_box(f"{name}_HairBack", (0.46, 0.16, 0.38), loc=(0.0, 0.19, 0.20), mat=mats[hair_key], parent=neck, bevel=0.02, collection=col)
        add_box(f"{name}_Pony", (0.18, 0.24, 0.24), loc=(0.0, 0.30, 0.28), rot=(-0.25, 0.0, 0.0), mat=mats[hair_key], parent=neck, bevel=0.03, collection=col)
    else:
        add_box(f"{name}_HairTop", (0.48, 0.46, 0.14), loc=(0.0, 0.02, 0.39), mat=mats[hair_key], parent=neck, bevel=0.022, collection=col)
        add_box(f"{name}_HairBack", (0.46, 0.14, 0.34), loc=(0.0, 0.19, 0.23), mat=mats[hair_key], parent=neck, bevel=0.02, collection=col)
        if role != "vance":
            add_box(f"{name}_Tuft1", (0.19, 0.16, 0.11), loc=(-0.11, -0.18, 0.40), rot=(0.22, 0.0, 0.22), mat=mats[hair_key], parent=neck, bevel=0.015, collection=col)
            add_box(f"{name}_Tuft2", (0.17, 0.14, 0.095), loc=(0.12, -0.17, 0.38), rot=(0.16, 0.0, -0.26), mat=mats[hair_key], parent=neck, bevel=0.015, collection=col)

    sh_x = 0.54 * (0.5 + 0.5 * torso_w)
    arm_L = add_empty(f"{name}_ArmL", loc=(-sh_x, 0.0, 0.59), parent=hips, collection=col)
    spawn_r6_part(f"{name}_ArmLGeo", "Left Arm_MBlocky", (0.0, 0.0, 0.0), mats[shirt_key], arm_L, col)
    add_box(f"{name}_HandL", (0.33, 0.33, 0.16), loc=(0.0, 0.0, -0.53), mat=mats[skin_key], parent=arm_L, bevel=0.025, collection=col)

    arm_R = add_empty(f"{name}_ArmR", loc=(sh_x, 0.0, 0.59), parent=hips, collection=col)
    spawn_r6_part(f"{name}_ArmRGeo", "Right Arm_MBlocky", (0.0, 0.0, 0.0), mats[shirt_key], arm_R, col)
    add_box(f"{name}_HandR", (0.33, 0.33, 0.16), loc=(0.0, 0.0, -0.53), mat=mats[skin_key], parent=arm_R, bevel=0.025, collection=col)

    leg_L = add_empty(f"{name}_LegL", loc=(-0.185, 0.0, 0.0), parent=hips, collection=col)
    spawn_r6_part(f"{name}_LegLGeo", "Left Leg_MBlocky", (0.0, 0.0, 0.0), mats[pants_key], leg_L, col)
    leg_R = add_empty(f"{name}_LegR", loc=(0.185, 0.0, 0.0), parent=hips, collection=col)
    spawn_r6_part(f"{name}_LegRGeo", "Right Leg_MBlocky", (0.0, 0.0, 0.0), mats[pants_key], leg_R, col)

    if role == "narrator":
        bm = mats["statue_dark"] if concrete_statue else mats["boots_black"]
        add_box(f"{name}_BootL", (0.37, 0.44, 0.22), loc=(0.0, -0.04, -0.61), mat=bm, parent=leg_L, bevel=0.025, collection=col)
        add_box(f"{name}_BootR", (0.37, 0.44, 0.22), loc=(0.0, -0.04, -0.61), mat=bm, parent=leg_R, bevel=0.025, collection=col)

    return {
        "root": root, "hips": hips, "torso": torso, "neck": neck,
        "arm_L": arm_L, "arm_R": arm_R, "leg_L": leg_L, "leg_R": leg_R,
        "face_main": face_main, "face_alt": face_alt,
    }


def hide_char_tree(root: bpy.types.Object, frame: int, hide: bool) -> None:
    """Keyframe visibility of an entire character hierarchy cleanly (for instant normal <-> concrete statue swap!)."""
    stack = [root]
    while stack:
        o = stack.pop()
        if o.type == "MESH":
            kf_hide(o, frame, hide)
        stack.extend(o.children)


def build_cardboard_sign_prop(name: str, front_mat: bpy.types.Material, mats: dict, col: bpy.types.Collection, w: float = 1.05, h: float = 0.70) -> bpy.types.Object:
    root = add_empty(name, collection=col)
    add_box(f"{name}_Board", (w, 0.035, h), loc=(0.0, 0.0, 0.0), mat=mats["cardboard"], parent=root, bevel=0.008, collection=col)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, -0.022, 0.0), rotation=(math.pi / 2.0, 0.0, 0.0))
    fp = bpy.context.active_object
    fp.name = f"{name}_Face"
    fp.scale = (w - 0.04, h - 0.04, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    fp.data.materials.append(front_mat)
    fp.visible_shadow = False
    fp.parent = root
    for c in list(fp.users_collection):
        c.objects.unlink(fp)
    col.objects.link(fp)
    return root


def build_vault_cash_brick(name: str, mats: dict, col: bpy.types.Collection) -> bpy.types.Object:
    root = add_empty(name, collection=col)
    add_box(f"{name}_Core", (0.42, 0.24, 0.26), loc=(0.0, 0.0, 0.13), mat=mats.get("bill_100", mats["bill_green"]), parent=root, bevel=0.012, collection=col)
    add_box(f"{name}_B1", (0.04, 0.255, 0.275), loc=(-0.09, 0.0, 0.13), mat=mats["rubber_band"], parent=root, bevel=0.005, collection=col)
    add_box(f"{name}_B2", (0.04, 0.255, 0.275), loc=(0.09, 0.0, 0.13), mat=mats["rubber_band"], parent=root, bevel=0.005, collection=col)
    return root


def build_town_street_set(prefix: str, root: bpy.types.Object, mats: dict, col: bpy.types.Collection) -> None:
    add_box(f"{prefix}_Road", (26.0, 36.0, 0.14), loc=(0.0, 10.0, -0.07), mat=mats["asphalt"], parent=root, bevel=0.0, collection=col)
    add_box(f"{prefix}_SwC", (6.4, 36.0, 0.14), loc=(0.0, 10.0, 0.07), mat=mats["sidewalk"], parent=root, bevel=0.02, collection=col)
    shop_cols = ["shop_teal", "shop_coral", "shop_mustard", "shop_blue", "shop_cream"]
    for i in range(4):
        sy = 2.0 + i * 5.5
        for side, sx in [("L", -5.2), ("R", 5.2)]:
            h = 4.5 + (i % 2) * 1.1
            add_box(f"{prefix}_Sh_{side}_{i}", (3.4, 4.8, h), loc=(sx, sy, h / 2.0 + 0.14), mat=mats[shop_cols[(i + (0 if side == "L" else 2)) % 5]], parent=root, bevel=0.05, collection=col)
            wx = sx + (1.72 if side == "L" else -1.72)
            add_box(f"{prefix}_Wn_{side}_{i}", (0.08, 2.6, 1.4), loc=(wx, sy, 1.5), mat=mats["glass_sky"], parent=root, bevel=0.015, collection=col)
    for tx, ty in [(-2.9, 6.0), (2.9, 9.0), (-2.9, 14.5), (2.9, 17.5)]:
        add_sunny_tree(f"{prefix}_Tr_{tx}_{ty}", (tx, ty, 0.14), 0.85, mats, root, col)
    add_sunny_sky_clouds(root, mats, col, z_base=8.8)


def build_vault_lobby_set(prefix: str, root: bpy.types.Object, mats: dict, col: bpy.types.Collection, with_alarm_light: bool = False) -> dict[str, bpy.types.Object]:
    """Grand sunlit/dramatic marble Town Vault Lobby with giant round steel vault door + marble columns!"""
    add_box(f"{prefix}_Floor", (14.0, 18.0, 0.16), loc=(0.0, 3.0, -0.08), mat=mats["marble_floor"], parent=root, bevel=0.0, collection=col)
    add_box(f"{prefix}_BackW", (14.0, 0.5, 6.4), loc=(0.0, 9.5, 3.2), mat=mats["marble_col"], parent=root, bevel=0.0, collection=col)
    add_box(f"{prefix}_SideL", (0.5, 18.0, 6.4), loc=(-5.8, 3.0, 3.2), mat=mats["marble_col"], parent=root, bevel=0.0, collection=col)
    add_box(f"{prefix}_SideR", (0.5, 18.0, 6.4), loc=(5.8, 3.0, 3.2), mat=mats["marble_col"], parent=root, bevel=0.0, collection=col)
    for cy in (1.5, 5.5, 8.6):
        for cx in (-3.6, 3.6):
            add_cyl(f"{prefix}_Col_{cx}_{cy}", radius=0.38, depth=6.2, vertices=16, loc=(cx, cy, 3.1), mat=mats["marble_col"], parent=root, collection=col)

    # Giant open round steel vault doorway at back wall (Y=9.1)
    add_box(f"{prefix}_VaultFrame", (3.6, 0.6, 3.8), loc=(0.0, 9.0, 1.9), mat=mats["vault_steel"], parent=root, bevel=0.04, collection=col)
    add_box(f"{prefix}_VaultVoid", (2.5, 0.5, 2.9), loc=(0.0, 8.92, 1.5), mat=mats["vault_dark"], parent=root, bevel=0.0, collection=col)
    # Massive circular vault door swung open to the right!
    add_cyl(f"{prefix}_VaultDoor", radius=1.28, depth=0.32, vertices=20, loc=(2.15, 7.9, 1.55), rot=(math.pi / 2.0, 0.0, math.radians(-58.0)), mat=mats["vault_steel"], parent=root, collection=col)
    add_cyl(f"{prefix}_VaultWheel", radius=0.52, depth=0.40, vertices=12, loc=(2.05, 7.72, 1.55), rot=(math.pi / 2.0, 0.0, math.radians(-58.0)), mat=mats["brass_gold"], parent=root, collection=col)

    # Warm overhead lobby lighting so every face & counter pops!
    ll = bpy.data.lights.new(f"{prefix}_LobbyArea", type="AREA")
    ll.energy = 750.0
    ll.color = hex_to_rgba("#FFF5E4")[:3]
    ll.size = 4.5
    llo = bpy.data.objects.new(f"{prefix}_LobbyArea", ll)
    llo.location = (0.0, 2.2, 5.2)
    col.objects.link(llo)

    objs: dict[str, bpy.types.Object] = {}
    if with_alarm_light:
        add_cyl(f"{prefix}_AlarmHousing", radius=0.22, depth=0.28, vertices=14, loc=(0.0, 8.5, 4.15), mat=mats["alarm_red"], parent=root, collection=col)
        al = bpy.data.lights.new(f"{prefix}_AlarmPoint", type="POINT")
        al.color = hex_to_rgba("#FF1C28")[:3]
        al.energy = 1400.0
        alo = bpy.data.objects.new(f"{prefix}_AlarmPoint", al)
        alo.location = (0.0, 7.8, 4.0)
        col.objects.link(alo)
        objs["alarm_light"] = alo
    return objs


# =============================================================================
# 13 CINEMATIC SHOT BUILDERS
# =============================================================================

def build_shot01(sh: dict, beats: dict, mats: dict, fps: int):
    col = bpy.data.collections.new("Shot_shot01_midnight_reset")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S01_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    f_pop = int(round(beats["t_reset100"] * fps))
    build_town_street_set("S01", root, mats, col)

    cam, tgt = add_camera("Cam_shot01", (0.0, -3.5, 1.50), (0.0, 3.0, 1.55), lens=34.0, col=col)
    kf_loc(cam, f0, (0.0, -3.5, 1.50))
    kf_loc(cam, f1, (0.0, 1.5, 1.54))
    kf_loc(tgt, f0, (0.0, 3.0, 1.55))
    kf_loc(tgt, f1, (0.0, 8.0, 1.58))
    set_bezier_curves(cam); set_bezier_curves(tgt)

    # Narrator dead-center readable from Frame 0!
    narr = build_ep03_char("S01_Narr", mats, col, role="narrator", face_key="face_deadpan")
    narr["root"].parent = root
    kf_loc(narr["root"], f0, (0.0, 2.2, 0.14))
    kf_loc(narr["root"], f1, (0.0, 0.4, 0.14))
    animate_walk_cycle(narr, f0, f1, stride_frames=16)
    t_n = add_floating_tag("S01_TagN", mats["cnt_100"], narr["neck"], cam, col, z_offset=0.84, width=0.92, height=0.43)
    animate_tag_bob(t_n, f0, f1, base_z=0.84, amp=0.045)
    kf_scale(t_n, max(f0, f_pop - 3), (0.75, 0.75, 0.75))
    kf_scale(t_n, f_pop + 3, (1.28, 1.28, 1.28))
    kf_scale(t_n, min(f1, f_pop + 12), (1.02, 1.02, 1.02))
    set_bezier_curves(t_n)

    for idx, (cx, y0, y1, sh_k, hr_k) in enumerate([(-1.25, 4.2, 1.8, "shirt_coral", "hair_blonde"), (1.25, 5.4, 2.5, "shirt_teal", "hair_brown")]):
        c = build_ep03_char(f"S01_C{idx}", mats, col, role="citizen", shirt_key=sh_k, hair_key=hr_k, face_key="face_deadpan")
        c["root"].parent = root
        kf_loc(c["root"], f0, (cx, y0, 0.14))
        kf_loc(c["root"], f1, (cx, y1, 0.14))
        animate_walk_cycle(c, f0, f1, stride_frames=16, phase_offset=idx * 1.4)
        tc = add_floating_tag(f"S01_TagC{idx}", mats["cnt_100"], c["neck"], cam, col, z_offset=0.84, width=0.86, height=0.40)
        animate_tag_bob(tc, f0, f1, base_z=0.84, amp=0.04)
    return col, cam


def build_shot02(sh: dict, beats: dict, mats: dict, fps: int):
    col = bpy.data.collections.new("Shot_shot02_frozen_statue")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S02_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    f_frz = min(f1 - 10, f0 + 22)
    build_town_street_set("S02", root, mats, col)

    cam, tgt = add_camera("Cam_shot02", (0.55, -3.6, 1.48), (0.0, 0.4, 1.42), lens=35.0, col=col)
    kf_loc(cam, f0, (0.55, -3.6, 1.48))
    kf_loc(cam, f1, (-0.35, -3.2, 1.48))
    set_bezier_curves(cam)

    # Normal citizen yelling -> INSTANTLY TURNS INTO SOLID CONCRETE STATUE ON f_frz!
    live = build_ep03_char("S02_Live", mats, col, role="citizen", shirt_key="shirt_yellow", hair_key="hair_brown", face_key="face_vance_yell")
    live["root"].parent = root
    live["root"].location = (0.0, 0.4, 0.14)
    live["arm_L"].rotation_euler = (math.radians(-115.0), 0.0, math.radians(18.0))
    live["arm_R"].rotation_euler = (math.radians(-92.0), 0.0, math.radians(-22.0))
    live["leg_L"].rotation_euler = (math.radians(-24.0), 0.0, 0.0)
    live["leg_R"].rotation_euler = (math.radians(20.0), 0.0, 0.0)

    statue = build_ep03_char("S02_Statue", mats, col, role="citizen", concrete_statue=True, face_key="face_statue_panic")
    statue["root"].parent = root
    statue["root"].location = (0.0, 0.4, 0.14)
    statue["arm_L"].rotation_euler = (math.radians(-115.0), 0.0, math.radians(18.0))
    statue["arm_R"].rotation_euler = (math.radians(-92.0), 0.0, math.radians(-22.0))
    statue["leg_L"].rotation_euler = (math.radians(-24.0), 0.0, 0.0)
    statue["leg_R"].rotation_euler = (math.radians(20.0), 0.0, 0.0)

    hide_char_tree(live["root"], f0, False)
    hide_char_tree(statue["root"], f0, True)
    hide_char_tree(live["root"], f_frz, True)
    hide_char_tree(statue["root"], f_frz, False)

    t1 = add_floating_tag("S02_T1", mats["cnt_1_red"], live["neck"], cam, col, z_offset=0.84, width=0.80, height=0.40)
    t0 = add_floating_tag("S02_T0", mats["cnt_0_red"], statue["neck"], cam, col, z_offset=0.84, width=0.88, height=0.44)
    kf_hide(t1.children[0], f0, False); kf_hide(t1.children[0], f_frz, True)
    kf_hide(t0.children[0], f0, True);  kf_hide(t0.children[0], f_frz, False)
    kf_scale(t0, f_frz, (1.35, 1.35, 1.35)); kf_scale(t0, f_frz + 8, (1.05, 1.05, 1.05)); set_bezier_curves(t0)

    # Bystander calmly walking past the concrete statue!
    passer = build_ep03_char("S02_Passer", mats, col, role="citizen", shirt_key="shirt_purple", face_key="face_deadpan")
    passer["root"].parent = root
    kf_loc(passer["root"], f0, (1.45, 4.2, 0.14))
    kf_loc(passer["root"], f1, (1.45, -1.8, 0.14))
    animate_walk_cycle(passer, f0, f1, stride_frames=16)
    add_floating_tag("S02_PassTag", mats["cnt_14"], passer["neck"], cam, col, z_offset=0.82, width=0.76, height=0.36)
    return col, cam


def build_shot03(sh: dict, beats: dict, mats: dict, fps: int):
    col = bpy.data.collections.new("Shot_shot03_mia_signs")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S03_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    build_town_street_set("S03", root, mats, col)

    cam, tgt = add_camera("Cam_shot03", (0.0, -3.45, 1.30), (0.0, 0.0, 1.25), lens=36.0, col=col)
    kf_loc(cam, f0, (-0.35, -3.55, 1.32))
    kf_loc(cam, f1, (0.28, -3.15, 1.28))
    set_bezier_curves(cam)

    # Cute little sister Mia holding up her cheerful handwritten cardboard sign!
    mia = build_ep03_char("S03_Mia", mats, col, role="mia", face_key="face_mia_smile")
    mia["root"].parent = root
    mia["root"].location = (0.0, 0.0, 0.14)
    mia["arm_L"].rotation_euler = (math.radians(-78.0), 0.0, math.radians(-14.0))
    mia["arm_R"].rotation_euler = (math.radians(-78.0), 0.0, math.radians(14.0))

    sign = build_cardboard_sign_prop("S03_SignHello", mats["sign_hello"], mats, col, w=1.08, h=0.72)
    sign.parent = mia["root"]
    kf_loc(sign, f0, (0.0, -0.58, 0.78))
    kf_loc(sign, f0 + 18, (0.0, -0.58, 1.05))
    kf_loc(sign, f1, (0.0, -0.58, 1.05))
    set_bezier_curves(sign)

    tm = add_floating_tag("S03_TagMia", mats["cnt_12"], mia["neck"], cam, col, z_offset=0.86, width=0.82, height=0.40)
    animate_tag_bob(tm, f0, f1, base_z=0.86, amp=0.04)

    # Two background citizens whispering quietly with 10 & 18 tags
    for idx, (cx, rz, sk, tk) in enumerate([(-1.45, -40.0, "shirt_teal", "cnt_10"), (1.42, 42.0, "shirt_orange", "cnt_18")]):
        w = build_ep03_char(f"S03_Wh{idx}", mats, col, role="citizen", shirt_key=sk, face_key="face_deadpan")
        w["root"].parent = root
        w["root"].location = (cx, 2.2, 0.14)
        w["root"].rotation_euler = (0.0, 0.0, math.radians(rz))
        add_floating_tag(f"S03_WT{idx}", mats[tk], w["neck"], cam, col, z_offset=0.82, width=0.76, height=0.36)
    return col, cam


def build_shot04(sh: dict, beats: dict, mats: dict, fps: int):
    col = bpy.data.collections.new("Shot_shot04_boss_vance_400")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S04_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    f_400 = int(round(beats["t_400"] * fps))

    # Grand Town Vault stone facade & steps!
    add_box("S04_Plaza", (18.0, 14.0, 0.16), loc=(0.0, -3.5, -0.08), mat=mats["sidewalk"], parent=root, bevel=0.0, collection=col)
    for si in range(4):
        add_box(f"S04_St_{si}", (8.5, 0.62, 0.20), loc=(0.0, 0.6 + si * 0.56, 0.10 + si * 0.20), mat=mats["granite_ext"], parent=root, bevel=0.02, collection=col)
    add_box("S04_Facade", (9.8, 3.6, 5.8), loc=(0.0, 4.8, 2.9), mat=mats["granite_ext"], parent=root, bevel=0.04, collection=col)
    for cx in (-3.4, -1.7, 1.7, 3.4):
        add_cyl(f"S04_Col_{cx}", radius=0.34, depth=5.2, vertices=16, loc=(cx, 3.1, 3.4), mat=mats["marble_col"], parent=root, collection=col)
    # Engraved TOWN VAULT header sign cleanly inside 9:16 top framing
    vsign = build_cardboard_sign_prop("S04_VaultSign", mats["sign_town_vault"], mats, col, w=3.2, h=0.78)
    vsign.parent = root
    vsign.location = (0.0, 2.9, 4.15)
    add_sunny_sky_clouds(root, mats, col, z_base=8.8)

    cam, tgt = add_camera("Cam_shot04", (0.55, -2.95, 1.25), (0.0, 0.9, 1.85), lens=36.0, col=col)
    kf_loc(cam, f0, (0.65, -2.95, 1.20))
    kf_loc(cam, f1, (-0.35, -3.35, 1.18))
    set_bezier_curves(cam)

    # Pompous Mr. Vance strutting down vault steps holding glowing blue illegal word-booster vial!
    vance = build_ep03_char("S04_Vance", mats, col, role="vance", face_key="face_vance_smug")
    vance["root"].parent = root
    kf_loc(vance["root"], f0, (0.0, 2.1, 0.60))
    kf_loc(vance["root"], f1, (0.0, -0.2, 0.0))
    animate_walk_cycle(vance, f0, f1, stride_frames=18, swing_deg=24.0, arms=False)
    vance["arm_L"].rotation_euler = (math.radians(-18.0), 0.0, math.radians(8.0))
    vance["arm_R"].rotation_euler = (math.radians(-78.0), 0.0, math.radians(-12.0))
    # Glowing neon-cyan illegal word-booster vial in right hand!
    add_cyl("S04_Booster", radius=0.08, depth=0.28, vertices=12, loc=(0.0, -0.10, -0.58), rot=(math.radians(78.0), 0.0, 0.0), mat=mats["booster_cyan"], parent=vance["arm_R"], collection=col)

    tv = add_floating_tag("S04_Tag400", mats["cnt_400_gold"], vance["neck"], cam, col, z_offset=0.96, width=1.16, height=0.52)
    animate_tag_bob(tv, f0, f1, base_z=0.96, amp=0.05)
    kf_scale(tv, max(f0, f_400 - 3), (1.0, 1.0, 1.0))
    kf_scale(tv, f_400 + 4, (1.26, 1.26, 1.26))
    kf_scale(tv, min(f1, f_400 + 14), (1.06, 1.06, 1.06))
    set_bezier_curves(tv)
    return col, cam


def build_shot05(sh: dict, beats: dict, mats: dict, fps: int):
    col = bpy.data.collections.new("Shot_shot05_vault_alarm")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S05_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    f_lock = int(round(beats["t_locked"] * fps))
    lobby = build_vault_lobby_set("S05", root, mats, col, with_alarm_light=True)

    # Pulse red vault alarm beacon rhythmically!
    al = lobby["alarm_light"]
    for f in range(f0, f1 + 6, 6):
        al.data.energy = 2400.0 if ((f - f0) // 6) % 2 == 0 else 180.0
        al.data.keyframe_insert(data_path="energy", frame=f)

    # Empty steel cash table inside open vault!
    add_box("S05_EmptyTable", (1.6, 0.9, 0.85), loc=(0.0, 7.6, 0.42), mat=mats["mahogany"], parent=root, bevel=0.02, collection=col)

    # Sheriff stepping forward raising hand ("Nobody move!")
    sheriff = build_ep03_char("S05_Sheriff", mats, col, role="sheriff", face_key="face_sheriff_stern")
    sheriff["root"].parent = root
    kf_loc(sheriff["root"], f0, (-0.3, 3.8, 0.0))
    kf_loc(sheriff["root"], f_lock, (0.0, 1.4, 0.0))
    kf_loc(sheriff["root"], f1, (0.0, 1.4, 0.0))
    animate_walk_cycle(sheriff, f0, f_lock, stride_frames=14, arms=False)
    kf_rot(sheriff["arm_R"], f0, (-20.0, 0.0, 0.0))
    kf_rot(sheriff["arm_R"], f_lock, (-115.0, 0.0, -14.0))
    set_bezier_curves(sheriff["root"]); set_bezier_curves(sheriff["arm_R"])

    cam, tgt = add_camera("Cam_shot05", (0.85, -2.5, 1.65), (0.0, 3.8, 1.75), lens=30.0, col=col)
    kf_loc(cam, f0, (0.85, -2.5, 1.65))
    kf_loc(cam, f1, (-0.45, -1.9, 1.55))
    set_bezier_curves(cam)
    return col, cam


def build_shot06(sh: dict, beats: dict, mats: dict, fps: int):
    col = bpy.data.collections.new("Shot_shot06_narrator_three")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S06_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    build_vault_lobby_set("S06", root, mats, col)

    cam, tgt = add_camera("Cam_shot06", (0.0, -3.2, 1.54), (0.0, 0.0, 1.62), lens=38.0, col=col)
    kf_loc(cam, f0, (0.0, -3.4, 1.54))
    kf_loc(cam, f1, (0.0, -2.6, 1.58))
    set_bezier_curves(cam)

    narr = build_ep03_char("S06_Narr", mats, col, role="narrator", face_key="face_sealed_lips")
    narr["root"].parent = root
    narr["arm_L"].rotation_euler = (math.radians(-14.0), 0.0, math.radians(-10.0))
    narr["arm_R"].rotation_euler = (math.radians(-14.0), 0.0, math.radians(10.0))
    t3 = add_floating_tag("S06_Tag3", mats["cnt_3_amber"], narr["neck"], cam, col, z_offset=0.84, width=0.84, height=0.44)
    animate_tag_bob(t3, f0, f1, base_z=0.84, amp=0.035)

    for idx, cx in enumerate([-1.6, 1.6]):
        c = build_ep03_char(f"S06_Crowd{idx}", mats, col, role="citizen", shirt_key="shirt_teal" if idx == 0 else "shirt_purple", face_key="face_deadpan")
        c["root"].parent = root
        c["root"].location = (cx, 2.4, 0.0)
    return col, cam


def build_shot07(sh: dict, beats: dict, mats: dict, fps: int):
    col = bpy.data.collections.new("Shot_shot07_vance_accuses")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S07_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    build_vault_lobby_set("S07", root, mats, col)

    cam, tgt = add_camera("Cam_shot07", (-1.15, -1.75, 1.68), (0.35, 1.35, 1.55), lens=34.0, col=col)
    kf_loc(cam, f0, (-1.15, -1.75, 1.68))
    kf_loc(cam, f1, (-0.95, -1.25, 1.66))
    set_bezier_curves(cam)

    # Narrator bottom-left OTS staying dead calm
    narr = build_ep03_char("S07_Narr", mats, col, role="narrator", face_key="face_sealed_lips")
    narr["root"].parent = root
    narr["root"].location = (-0.95, -0.35, 0.0)
    narr["root"].rotation_euler = (0.0, 0.0, math.radians(150.0))

    # Furious Vance jabbing finger straight toward Narrator while yelling!
    vance = build_ep03_char("S07_Vance", mats, col, role="vance", face_key="face_vance_yell")
    vance["root"].parent = root
    vance["root"].location = (0.25, 1.45, 0.0)
    vance["root"].rotation_euler = (0.0, 0.0, math.radians(-22.0))
    for f in range(f0, f1 + 8, 8):
        jab = math.sin((f - f0) * 0.65)
        kf_rot(vance["arm_R"], f, (-95.0 - 16.0 * jab, 0.0, -8.0))
        kf_rot(vance["arm_L"], f, (-40.0 + 18.0 * jab, 0.0, 18.0))
        kf_rot(vance["hips"], f, (10.0 + 4.0 * jab, 0.0, 0.0))
    for k in ("arm_R", "arm_L", "hips"):
        set_bezier_curves(vance[k])

    # Sheriff standing right beside Vance watching sternly
    sheriff = build_ep03_char("S07_Sheriff", mats, col, role="sheriff", face_key="face_sheriff_stern")
    sheriff["root"].parent = root
    sheriff["root"].location = (1.55, 2.15, 0.0)
    sheriff["root"].rotation_euler = (0.0, 0.0, math.radians(-28.0))
    return col, cam


def build_shot08(sh: dict, beats: dict, mats: dict, fps: int):
    col = bpy.data.collections.new("Shot_shot08_mia_receipt")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S08_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    f_rec = int(round(beats["t_receipt"] * fps))
    build_vault_lobby_set("S08", root, mats, col)

    cam, tgt = add_camera("Cam_shot08", (0.0, -3.25, 1.25), (0.0, 0.0, 1.15), lens=36.0, col=col)
    kf_loc(cam, f0, (0.0, -3.55, 1.28))
    kf_loc(cam, f_rec, (0.0, -2.25, 1.06))
    kf_loc(cam, f1, (0.0, -2.05, 1.04))
    kf_loc(tgt, f0, (0.0, 0.0, 1.18))
    kf_loc(tgt, f_rec, (0.0, -0.52, 0.96))
    kf_loc(tgt, f1, (0.0, -0.52, 0.96))
    set_bezier_curves(cam); set_bezier_curves(tgt)

    # Mia steps calmly right into center and raises the PAWN SHOP RECEIPT cardboard sign!
    mia = build_ep03_char("S08_Mia", mats, col, role="mia", face_key="face_mia_smile")
    mia["root"].parent = root
    kf_loc(mia["root"], f0, (-1.2, 0.0, 0.0))
    kf_loc(mia["root"], min(f_rec - 4, f0 + 36), (0.0, 0.0, 0.0))
    kf_loc(mia["root"], f1, (0.0, 0.0, 0.0))
    set_bezier_curves(mia["root"])
    mia["arm_L"].rotation_euler = (math.radians(-78.0), 0.0, math.radians(-14.0))
    mia["arm_R"].rotation_euler = (math.radians(-78.0), 0.0, math.radians(14.0))

    sign = build_cardboard_sign_prop("S08_ReceiptSign", mats["sign_pawn_receipt"], mats, col, w=1.18, h=0.78)
    sign.parent = mia["root"]
    sign.location = (0.0, -0.56, 0.96)
    add_floating_tag("S08_MiaTag", mats["cnt_12"], mia["neck"], cam, col, z_offset=0.86, width=0.78, height=0.38)
    return col, cam


def build_shot09(sh: dict, beats: dict, mats: dict, fps: int):
    col = bpy.data.collections.new("Shot_shot09_flashing_two")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S09_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    f_fl = int(round(beats["t_flash_two"] * fps))
    build_vault_lobby_set("S09", root, mats, col)

    # Dramatic low-angle whip-tilt UP onto Vance's head revealing flashing RED 2!
    cam, tgt = add_camera("Cam_shot09", (0.25, -2.85, 1.25), (0.0, 0.2, 1.65), lens=36.0, col=col)
    kf_loc(tgt, f0, (0.0, 0.2, 1.55))
    kf_loc(tgt, f_fl, (0.0, 0.2, 2.25))
    kf_loc(tgt, f1, (0.0, 0.2, 2.30))
    set_bezier_curves(tgt)

    vance = build_ep03_char("S09_Vance", mats, col, role="vance", face_key="face_vance_shock")
    vance["root"].parent = root
    vance["root"].location = (0.0, 0.2, 0.0)
    t2 = add_floating_tag("S09_Tag2Red", mats["cnt_2_red"], vance["neck"], cam, col, z_offset=0.98, width=1.08, height=0.54)
    animate_tag_bob(t2, f0, f1, base_z=0.98, amp=0.04)
    # Urgent red flashing pulse!
    for f in range(f0, f1 + 6, 6):
        sc = 1.22 if ((f - f0) // 6) % 2 == 0 else 0.95
        kf_scale(t2, f, (sc, sc, sc))
    set_bezier_curves(t2)
    return col, cam


def build_shot10(sh: dict, beats: dict, mats: dict, fps: int):
    col = bpy.data.collections.new("Shot_shot10_thats_fake_zero")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S10_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    f_fake = int(round(beats["t_thats_fake"] * fps))
    f_zero = max(f_fake + 8, min(f1 - 8, int(round(beats["t_zero"] * fps))))
    build_vault_lobby_set("S10", root, mats, col)

    cam, tgt = add_camera("Cam_shot10", (0.35, -3.15, 1.55), (0.0, 0.0, 1.68), lens=36.0, col=col)
    # Micro impact shake right on "Zero." concrete freeze!
    kf_loc(cam, f0, (0.35, -3.15, 1.55))
    kf_loc(cam, f_zero - 1, (0.28, -2.95, 1.55))
    kf_loc(cam, f_zero + 1, (0.36, -2.92, 1.46))
    kf_loc(cam, f_zero + 3, (0.20, -2.96, 1.62))
    kf_loc(cam, f_zero + 6, (0.28, -2.95, 1.55))
    set_bezier_curves(cam)

    # Live Panicking Vance -> INSTANTLY FREEZES INTO SOLID CONCRETE STATUE MID-YELL ON f_zero!
    live = build_ep03_char("S10_VanceLive", mats, col, role="vance", face_key="face_vance_yell")
    live["root"].parent = root
    live["arm_R"].rotation_euler = (math.radians(-136.0), 0.0, math.radians(-16.0))
    live["arm_L"].rotation_euler = (math.radians(-68.0), 0.0, math.radians(24.0))

    statue = build_ep03_char("S10_VanceStatue", mats, col, role="vance", concrete_statue=True, face_key="face_vance_statue")
    statue["root"].parent = root
    statue["arm_R"].rotation_euler = (math.radians(-136.0), 0.0, math.radians(-16.0))
    statue["arm_L"].rotation_euler = (math.radians(-68.0), 0.0, math.radians(24.0))

    hide_char_tree(live["root"], f0, False)
    hide_char_tree(statue["root"], f0, True)
    hide_char_tree(live["root"], f_zero, True)
    hide_char_tree(statue["root"], f_zero, False)

    # Counter ticks 2 -> 1 -> 0!
    t2 = add_floating_tag("S10_T2", mats["cnt_2_red"], live["neck"], cam, col, z_offset=0.96, width=1.02, height=0.52)
    t1 = add_floating_tag("S10_T1", mats["cnt_1_red"], live["neck"], cam, col, z_offset=0.96, width=1.02, height=0.52)
    t0 = add_floating_tag("S10_T0", mats["cnt_0_red"], statue["neck"], cam, col, z_offset=0.98, width=1.18, height=0.58)
    f_one = (f_fake + f_zero) // 2
    for f in range(f0, f1 + 1):
        kf_hide(t2.children[0], f, not (f < f_one))
        kf_hide(t1.children[0], f, not (f_one <= f < f_zero))
        kf_hide(t0.children[0], f, not (f >= f_zero))
    kf_scale(t0, f_zero, (1.42, 1.42, 1.42)); kf_scale(t0, min(f1, f_zero + 8), (1.08, 1.08, 1.08)); set_bezier_curves(t0)
    return col, cam


def build_shot11(sh: dict, beats: dict, mats: dict, fps: int):
    col = bpy.data.collections.new("Shot_shot11_cash_drops")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S11_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    f_hit = max(f0 + 18, min(f1 - 12, int(round(beats["t_cash_hit"] * fps)) - 4))
    build_vault_lobby_set("S11", root, mats, col)

    cam, tgt = add_camera("Cam_shot11", (0.65, -3.55, 1.62), (0.0, 0.0, 1.42), lens=34.0, col=col)
    kf_loc(tgt, f0, (0.0, 0.0, 1.55))
    kf_loc(tgt, f_hit - 4, (0.0, -0.25, 0.85))
    kf_loc(tgt, f_hit + 8, (0.0, -0.55, 0.42))
    kf_loc(tgt, f1, (0.0, -0.55, 0.42))
    set_bezier_curves(tgt)

    # Concrete-frozen Vance mid-yell, one arm stuck straight up in the air!
    statue = build_ep03_char("S11_VanceStatue", mats, col, role="vance", concrete_statue=True, face_key="face_vance_statue")
    statue["root"].parent = root
    statue["arm_R"].rotation_euler = (math.radians(-136.0), 0.0, math.radians(-16.0))
    statue["arm_L"].rotation_euler = (math.radians(-68.0), 0.0, math.radians(24.0))
    add_floating_tag("S11_T0", mats["cnt_0_red"], statue["neck"], cam, col, z_offset=0.98, width=1.08, height=0.54)

    # Thick stack of $50,000 vault cash slides right out of coat pocket and SLAMS onto marble floor!
    brick = build_vault_cash_brick("S11_CashBrick", mats, col)
    brick.parent = root
    kf_loc(brick, f0, (-0.32, -0.22, 0.92))
    kf_rot(brick, f0, (12.0, 18.0, 0.0))
    kf_loc(brick, f_hit - 12, (-0.36, -0.34, 0.88))
    kf_loc(brick, f_hit, (-0.18, -0.62, 0.0))
    kf_rot(brick, f_hit, (0.0, 0.0, 18.0))
    kf_scale(brick, f_hit - 1, (1.0, 1.0, 1.0))
    kf_scale(brick, f_hit + 1, (1.16, 1.14, 0.82))
    kf_scale(brick, f_hit + 4, (1.0, 1.0, 1.0))
    set_bezier_curves(brick)

    # Dust puffs on floor impact!
    for di in range(6):
        ang = di * (2.0 * math.pi / 6.0)
        dp = add_box(f"S11_Dust_{di}", (0.14, 0.14, 0.10), loc=(-0.18, -0.62, 0.06), mat=mats["dust_puff"], parent=root, bevel=0.04, collection=col)
        dp.visible_shadow = False
        kf_hide(dp, f0, True); kf_hide(dp, f_hit, False); kf_hide(dp, min(f1, f_hit + 14), True)
        kf_loc(dp, f_hit, (-0.18 + 0.12 * math.cos(ang), -0.62 + 0.12 * math.sin(ang), 0.08))
        kf_loc(dp, min(f1, f_hit + 12), (-0.18 + 0.56 * math.cos(ang), -0.62 + 0.56 * math.sin(ang), 0.22))
        set_bezier_curves(dp)

    # Sheriff standing left staring down in stunned silence!
    sh_c = build_ep03_char("S11_Sheriff", mats, col, role="sheriff", face_key="face_sheriff_stern")
    sh_c["root"].parent = root
    sh_c["root"].location = (-1.45, 0.55, 0.0)
    sh_c["root"].rotation_euler = (0.0, 0.0, math.radians(48.0))
    sh_c["neck"].rotation_euler = (math.radians(-22.0), 0.0, 0.0)
    return col, cam


def build_shot12(sh: dict, beats: dict, mats: dict, fps: int):
    col = bpy.data.collections.new("Shot_shot12_nice_try_boss")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S12_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    f_nice = int(round(beats["t_nice"] * fps))
    f_try = int(round(beats["t_try"] * fps))
    f_boss = int(round(beats["t_boss_end"] * fps))
    build_vault_lobby_set("S12", root, mats, col)

    # Camera starts glancing at Narrator's 11:59 wristwatch -> swings back so BOTH Narrator's counter (3->2->1->0) and frozen Vance fit cleanly!
    cam, tgt = add_camera("Cam_shot12", (-0.15, -3.25, 1.66), (0.05, 0.15, 1.62), lens=34.0, col=col)
    kf_loc(cam, f0, (-0.35, -2.15, 1.48))
    kf_loc(cam, min(f_nice - 10, f0 + 48), (-0.15, -3.35, 1.68))
    kf_loc(cam, f1, (-0.10, -3.20, 1.68))
    set_bezier_curves(cam)

    # Concrete-frozen Vance on right
    statue = build_ep03_char("S12_VanceStatue", mats, col, role="vance", concrete_statue=True, face_key="face_vance_statue")
    statue["root"].parent = root
    statue["root"].location = (0.68, 0.25, 0.0)
    statue["root"].rotation_euler = (0.0, 0.0, math.radians(-52.0))
    statue["arm_R"].rotation_euler = (math.radians(-136.0), 0.0, math.radians(-16.0))

    # Narrator walks right up to frozen Vance, glances at 11:59 watch, smirks & spends last 3 words!
    narr = build_ep03_char("S12_Narr", mats, col, role="narrator", face_key="face_smug_grin")
    narr["root"].parent = root
    narr["root"].location = (-0.55, 0.05, 0.0)
    narr["root"].rotation_euler = (0.0, 0.0, math.radians(52.0))
    kf_rot(narr["arm_L"], f0, (-88.0, 0.0, -18.0))
    kf_rot(narr["arm_L"], f0 + 42, (-88.0, 0.0, -18.0))
    kf_rot(narr["arm_L"], f0 + 62, (-14.0, 0.0, -10.0))
    set_bezier_curves(narr["arm_L"])

    # Glowing 11:59 retro digital watch on Narrator's raised left wrist!
    w = build_digital_watch("S12_Watch", mats, mats["lcd_1159"], col, parent=narr["arm_L"])
    w["root"].location = (0.0, -0.14, -0.44)
    w["root"].rotation_euler = (math.radians(-68.0), 0.0, 0.0)
    w["root"].scale = (1.15, 1.15, 1.15)

    # Narrator's counter cleanly ticks 3 -> 2 -> 1 -> 0 strictly on "Nice", "try,", "boss."!
    t3 = add_floating_tag("S12_T3", mats["cnt_3_amber"], narr["neck"], cam, col, z_offset=0.88, width=0.86, height=0.44)
    t2 = add_floating_tag("S12_T2", mats["cnt_2_amber"], narr["neck"], cam, col, z_offset=0.88, width=0.86, height=0.44)
    t1 = add_floating_tag("S12_T1", mats["cnt_1_amber"], narr["neck"], cam, col, z_offset=0.88, width=0.86, height=0.44)
    t0 = add_floating_tag("S12_T0", mats["cnt_0_red"], narr["neck"], cam, col, z_offset=0.88, width=0.92, height=0.46)
    for f in range(f0, f1 + 1):
        kf_hide(t3.children[0], f, not (f < f_nice))
        kf_hide(t2.children[0], f, not (f_nice <= f < f_try))
        kf_hide(t1.children[0], f, not (f_try <= f < f_boss))
        kf_hide(t0.children[0], f, not (f >= f_boss))
    return col, cam


def build_shot13(sh: dict, beats: dict, mats: dict, fps: int):
    col = bpy.data.collections.new("Shot_shot13_midnight_win")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S13_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    f_mid = max(f0 + 18, min(f1 - 24, int(round(beats["t_midnight"] * fps))))
    build_vault_lobby_set("S13", root, mats, col)

    cam, tgt = add_camera("Cam_shot13", (0.0, -3.75, 1.52), (0.0, 0.25, 1.50), lens=34.0, col=col)
    kf_loc(cam, f0, (0.0, -3.55, 1.52))
    kf_loc(cam, f1, (0.0, -4.05, 1.54))
    set_bezier_curves(cam)

    # Narrator frozen concrete for 1 second -> SNAPS BACK TO FULL COLOR + RADIANT 100 COUNTER AT MIDNIGHT!
    n_frz = build_ep03_char("S13_NarrFrz", mats, col, role="narrator", concrete_statue=True, face_key="face_statue_panic")
    n_frz["root"].parent = root
    n_frz["root"].location = (-0.55, -0.35, 0.0)

    n_win = build_ep03_char("S13_NarrWin", mats, col, role="narrator", face_key="face_smug_grin")
    n_win["root"].parent = root
    n_win["root"].location = (-0.55, -0.35, 0.0)
    n_win["arm_L"].rotation_euler = (math.radians(-18.0), 0.0, math.radians(-12.0))
    n_win["arm_R"].rotation_euler = (math.radians(-18.0), 0.0, math.radians(12.0))

    hide_char_tree(n_frz["root"], f0, False)
    hide_char_tree(n_win["root"], f0, True)
    hide_char_tree(n_frz["root"], f_mid, True)
    hide_char_tree(n_win["root"], f_mid, False)

    t0 = add_floating_tag("S13_T0", mats["cnt_0_red"], n_frz["neck"], cam, col, z_offset=0.86, width=0.88, height=0.44)
    t100 = add_floating_tag("S13_T100", mats["cnt_100"], n_win["neck"], cam, col, z_offset=0.90, width=1.12, height=0.52)
    kf_hide(t0.children[0], f0, False);   kf_hide(t0.children[0], f_mid, True)
    kf_hide(t100.children[0], f0, True);  kf_hide(t100.children[0], f_mid, False)
    kf_scale(t100, f_mid, (0.35, 0.35, 0.35))
    kf_scale(t100, f_mid + 5, (1.28, 1.28, 1.28))
    kf_scale(t100, f_mid + 11, (1.05, 1.05, 1.05))
    set_bezier_curves(t100)

    # Golden sparkles bursting around 100 reset!
    for sp_i in range(6):
        ang = sp_i * (2.0 * math.pi / 6.0)
        sp = add_box(f"S13_Sp_{sp_i}", (0.12, 0.04, 0.12), loc=(0.0, 0.0, 0.0), rot=(0.0, math.pi / 4.0, 0.0), mat=mats["gold_sparkle"], parent=t100, bevel=0.01, collection=col)
        sp.visible_shadow = False
        kf_hide(sp, f0, True); kf_hide(sp, f_mid, False)
        kf_loc(sp, f_mid, (0.15 * math.cos(ang), -0.05, 0.1 * math.sin(ang)))
        kf_loc(sp, min(f1, f_mid + 12), (0.85 * math.cos(ang), -0.05, 0.42 * math.sin(ang)))
        set_bezier_curves(sp)

    # Background Right: Sheriff marching concrete-statue Vance clearly visible across the background doorway!
    escort = add_empty("S13_Escort", loc=(0.65, 2.6, 0.0), parent=root, collection=col)
    kf_loc(escort, f_mid, (0.55, 2.6, 0.0))
    kf_loc(escort, f1, (1.85, 4.4, 0.0))
    set_bezier_curves(escort)

    sheriff = build_ep03_char("S13_Sheriff", mats, col, role="sheriff", face_key="face_sheriff_stern")
    sheriff["root"].parent = escort
    sheriff["root"].location = (-0.65, 0.0, 0.0)
    sheriff["root"].rotation_euler = (0.0, 0.0, math.radians(125.0))
    animate_walk_cycle(sheriff, f_mid, f1, stride_frames=16)

    v_st = build_ep03_char("S13_VanceOut", mats, col, role="vance", concrete_statue=True, face_key="face_vance_statue")
    v_st["root"].parent = escort
    v_st["root"].location = (0.28, 0.15, 0.0)
    v_st["root"].rotation_euler = (0.0, 0.0, math.radians(-20.0))
    v_st["arm_R"].rotation_euler = (math.radians(-136.0), 0.0, math.radians(-16.0))
    add_floating_tag("S13_VT0", mats["cnt_0_red"], v_st["neck"], cam, col, z_offset=0.96, width=0.88, height=0.44)
    return col, cam


# =============================================================================
# SCENE SETUP + MAIN DRIVER (STILLS / SHARD / FULL / ENCODE)
# =============================================================================

def setup_world_and_render(scene: bpy.types.Scene, width: int, height: int, fps: int, n_frames: int) -> None:
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except Exception:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.frame_start = 0
    scene.frame_end = n_frames - 1
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = 16
        if hasattr(scene.eevee, "use_shadows"):
            scene.eevee.use_shadows = True

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.12

    world = bpy.data.worlds.new("Ep03World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.1
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = hex_to_rgba("#CBEBFF")
    mix.inputs[7].default_value = hex_to_rgba("#4EA8FF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    clamp = nt.nodes.new("ShaderNodeClamp")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], clamp.inputs["Value"])
    nt.links.new(clamp.outputs["Result"], mix.inputs[0])
    nt.links.new(mix.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_d = bpy.data.lights.new("GlobalSun", type="SUN")
    sun_d.energy = 3.4
    sun_d.color = hex_to_rgba("#FFF7E4")[:3]
    sun_d.angle = math.radians(2.8)
    sun_o = bpy.data.objects.new("GlobalSun", sun_d)
    sun_o.rotation_euler = (math.radians(48.0), math.radians(16.0), math.radians(-32.0))
    scene.collection.objects.link(sun_o)

    fill_d = bpy.data.lights.new("GlobalFill", type="SUN")
    fill_d.energy = 0.9
    fill_d.color = hex_to_rgba("#B5DDFF")[:3]
    fill_o = bpy.data.objects.new("GlobalFill", fill_d)
    fill_o.rotation_euler = (math.radians(65.0), math.radians(-18.0), math.radians(145.0))
    scene.collection.objects.link(fill_o)


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--timeline", required=True)
    p.add_argument("--mode", choices=["stills", "shard", "full", "encode"], default="stills")
    p.add_argument("--frame-start", type=int, default=0)
    p.add_argument("--frame-end", type=int, default=-1)
    args, _ = p.parse_known_args(argv)
    return args


def main() -> None:
    args = parse_args()
    tl_path = Path(args.timeline).resolve()
    tl = json.loads(tl_path.read_text(encoding="utf-8"))
    build_dir = tl_path.parent
    fps = int(tl["fps"])
    n_frames = int(tl["durationInFrames"])
    frames_dir = build_dir / "frames"

    if args.mode == "encode":
        base_mp4 = build_dir / "ep03_3d_base.mp4"
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-framerate", str(fps),
                "-i", str(frames_dir / "frame_%05d.png"),
                "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                str(base_mp4),
            ],
            check=True,
        )
        print(f"[DONE] Encoded 3D base MP4 -> {base_mp4}")
        return

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    setup_world_and_render(scene, int(tl["width"]), int(tl["height"]), fps, n_frames)

    load_verified_r6_meshes()
    mats = make_ep03_materials(tl.get("textures", {}))
    beats = tl["beats"]
    shot_map = {s["id"]: s for s in tl["shots"]}

    builders = [
        ("shot01_midnight_reset", build_shot01),
        ("shot02_frozen_statue", build_shot02),
        ("shot03_mia_signs", build_shot03),
        ("shot04_boss_vance_400", build_shot04),
        ("shot05_vault_alarm", build_shot05),
        ("shot06_narrator_three", build_shot06),
        ("shot07_vance_accuses", build_shot07),
        ("shot08_mia_receipt", build_shot08),
        ("shot09_flashing_two", build_shot09),
        ("shot10_thats_fake_zero", build_shot10),
        ("shot11_cash_drops", build_shot11),
        ("shot12_nice_try_boss", build_shot12),
        ("shot13_midnight_win", build_shot13),
    ]

    built: dict[str, tuple[bpy.types.Collection, bpy.types.Object]] = {}
    for sid, fn in builders:
        if sid in shot_map:
            built[sid] = fn(shot_map[sid], beats, mats, fps)

    def activate_shot(active_sid: str) -> None:
        for sid, (col, cam) in built.items():
            is_act = sid == active_sid
            col.hide_render = not is_act
            col.hide_viewport = not is_act
            if is_act:
                scene.camera = cam

    if args.mode == "stills":
        stills_dir = build_dir / "stills"
        stills_dir.mkdir(parents=True, exist_ok=True)
        peak_overrides = {
            "shot02_frozen_statue": shot_map["shot02_frozen_statue"]["startFrame"] + 34,
            "shot08_mia_receipt": int(round(beats["t_receipt"] * fps)) + 10,
            "shot10_thats_fake_zero": int(round(beats["t_zero"] * fps)) + 8,
            "shot11_cash_drops": int(round(beats["t_cash_hit"] * fps)) + 4,
            "shot12_nice_try_boss": int(round(beats["t_nice"] * fps)) + 2,
            "shot13_midnight_win": n_frames - 18,
        }
        rendered: list[Path] = []
        for idx, s in enumerate(tl["shots"]):
            sid = s["id"]
            if sid not in built:
                continue
            fr = peak_overrides.get(sid, (s["startFrame"] + s["endFrame"]) // 2)
            fr = max(s["startFrame"], min(s["endFrame"] - 1, fr))
            activate_shot(sid)
            scene.frame_set(fr)
            out_png = stills_dir / f"{idx:02d}_{sid}_f{fr:04d}.png"
            scene.render.filepath = str(out_png)
            bpy.ops.render.render(write_still=True)
            rendered.append(out_png)
            print(f"[STILL] {out_png.name}")

        # Build crisp 5x3 contact sheet (13 shots + 2 black pads) -> 1800x1920
        sheet = build_dir / "contact_sheet_ep03.jpg"
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
        for p in rendered:
            cmd.extend(["-i", str(p)])
        fc_parts = []
        coords = []
        for i, p in enumerate(rendered):
            lbl = p.stem[:22].replace(":", "_")
            fc_parts.append(
                f"[{i}:v]scale=360:640,drawbox=x=0:y=0:w=360:h=34:color=black@0.72:t=fill,"
                f"drawtext=text='{lbl}':x=10:y=9:fontsize=18:fontcolor=white[v{i}]"
            )
            coords.append(f"{(i % 5) * 360}_{(i // 5) * 640}")
        inputs_concat = "".join(f"[v{i}]" for i in range(len(rendered)))
        fc = ";".join(fc_parts) + f";{inputs_concat}xstack=inputs={len(rendered)}:layout={'|'.join(coords)}:fill=black[out]"
        cmd.extend(["-filter_complex", fc, "-map", "[out]", "-q:v", "2", str(sheet)])
        subprocess.run(cmd, check=True)
        print(f"[CONTACT_SHEET] {sheet}")
        return

    frames_dir.mkdir(parents=True, exist_ok=True)
    f_lo = max(0, args.frame_start)
    f_hi = n_frames if args.frame_end < 0 else min(n_frames, args.frame_end)
    for s in tl["shots"]:
        sid = s["id"]
        if sid not in built:
            continue
        s0 = max(f_lo, s["startFrame"])
        s1 = min(f_hi, s["endFrame"])
        if s0 >= s1:
            continue
        activate_shot(sid)
        for fr in range(s0, s1):
            out_png = frames_dir / f"frame_{fr:05d}.png"
            scene.frame_set(fr)
            scene.render.filepath = str(out_png)
            bpy.ops.render.render(write_still=True)

    print(f"[SHARD_DONE] Rendered frames {f_lo}..{f_hi}")
    if args.mode == "full":
        base_mp4 = build_dir / "ep03_3d_base.mp4"
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-framerate", str(fps),
                "-i", str(frames_dir / "frame_%05d.png"),
                "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                str(base_mp4),
            ],
            check=True,
        )
        print(f"[DONE] Rendered 3D base MP4 -> {base_mp4}")


if __name__ == "__main__":
    main()
