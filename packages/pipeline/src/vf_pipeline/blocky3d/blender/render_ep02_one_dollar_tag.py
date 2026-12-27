"""
Blender 5.2.6 LTS (EEVEE on RTX 4050) Authentic Roblox R6 Animation Renderer for:
  "IN THIS TOWN" — Episode 02: "THE ONE-DOLLAR TAG" (~37s, 1080x1920 @ 30fps)

Uses verified Aeresei R6_V222 MBlocky geometry (authentic rounded-cylinder Roblox head
+ crisp beveled R6 torso/limbs) imported directly from:
  tools/roblox_blender/animate-roblox-characters/.../Blender R6 Rig.blend

Run via official portable Blender with RTX 4050 Prime Offload:
  __NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia \
    tools/blender/blender -b --factory-startup --python \
    packages/pipeline/src/vf_pipeline/blocky3d/blender/render_ep02_one_dollar_tag.py \
    -- --timeline episodes/itt02_the_one_dollar_tag/build/shot_timeline.json --mode stills|full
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
from mathutils import Matrix, Vector

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from shared_assets import add_box, add_cyl, add_empty, hex_to_rgba, make_mat  # noqa: E402

REPO_ROOT = THIS_DIR.parents[5]
R6_V222_BLEND = (
    REPO_ROOT
    / "tools"
    / "roblox_blender"
    / "animate-roblox-characters"
    / "animate-roblox-characters"
    / "assets"
    / "external"
    / "r6-ik-fk-v222"
    / "Blender R6 Rig.blend"
)


# =============================================================================
# CORE HELPERS: VERIFIED ROBLOX R6 MESH LOADER, ALPHA DECALS & TAGS, CURVES
# =============================================================================

_R6_PROTO_MESHES: dict[str, bpy.types.Mesh] = {}


def load_verified_r6_meshes() -> dict[str, bpy.types.Mesh]:
    """
    Append the 6 authentic Roblox R6 MBlocky meshes from the SHA-256 verified V2.22 rig,
    bake Y-up -> Z-up orientation, and recenter each mesh cleanly around its anatomical joint pivot!
    Scale factor 0.36 maps 5.1 Roblox studs -> 1.84m tall character (consistent with Ep01).
    """
    global _R6_PROTO_MESHES
    if _R6_PROTO_MESHES:
        return _R6_PROTO_MESHES

    part_pivots = {
        "Head_MBlocky": (0.0, 0.0, 4.0),       # neck joint at Z=4.0 -> head sits 3.9..5.1
        "Torso_MBlocky": (0.0, 0.0, 2.0),      # waist/hips at Z=2.0 -> torso sits 2.0..4.0
        "Left Arm_MBlocky": (-1.5, 0.0, 3.65), # left shoulder pivot
        "Right Arm_MBlocky": (1.5, 0.0, 3.65), # right shoulder pivot
        "Left Leg_MBlocky": (-0.5, 0.0, 2.0),  # left hip pivot
        "Right Leg_MBlocky": (0.5, 0.0, 2.0),  # right hip pivot
    }
    scale = 0.36
    rot_x90 = Matrix.Rotation(math.pi / 2.0, 4, "X")

    with bpy.data.libraries.load(str(R6_V222_BLEND), link=False) as (data_from, data_to):
        data_to.objects = [n for n in part_pivots if n in data_from.objects]

    for obj in data_to.objects:
        if obj is None or obj.type != "MESH":
            continue
        mesh = obj.data.copy()
        mesh.name = f"Proto_{obj.name}"
        mesh.materials.clear()
        px, py, pz = part_pivots[obj.name]
        # Bake Y-up -> Z-up rotation, shift pivot to (0,0,0), and scale studs -> meters
        t_shift = Matrix.Translation(Vector((-px, -py, -pz)))
        t_scale = Matrix.Diagonal((scale, scale, scale, 1.0))
        xform = t_scale @ t_shift @ rot_x90
        mesh.transform(xform)
        mesh.update()
        _R6_PROTO_MESHES[obj.name] = mesh
        bpy.data.objects.remove(obj, do_unlink=True)

    if len(_R6_PROTO_MESHES) != 6:
        raise RuntimeError(f"Expected 6 verified R6 MBlocky meshes, loaded {list(_R6_PROTO_MESHES)}")
    return _R6_PROTO_MESHES


def spawn_r6_part(
    name: str,
    part_key: str,
    loc: tuple[float, float, float],
    mat: bpy.types.Material,
    parent: bpy.types.Object,
    collection: bpy.types.Collection,
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> bpy.types.Object:
    mesh = _R6_PROTO_MESHES[part_key].copy()
    mesh.name = f"{name}_Mesh"
    mesh.materials.clear()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.scale = scale
    obj.parent = parent
    collection.objects.link(obj)
    return obj


def make_alpha_emissive_mat(name: str, img_path: str, strength: float = 2.4) -> bpy.types.Material:
    """Alpha-blended emissive material for floating holographic price tags (zero dark box shadows!)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(img_path, check_existing=True)
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_alpha_decal_mat(name: str, img_path: str) -> bpy.types.Material:
    """Crisp lit Roblox 2D face decal material (transparent background + matte vinyl ink)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.42
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(img_path, check_existing=True)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_image_lit_mat(name: str, img_path: str, roughness: float = 0.65) -> bpy.types.Material:
    """Opaque lit image material (e.g., $1 dollar bill texture)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(img_path, check_existing=True)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_glass_mat(name: str = "MasonGlass") -> bpy.types.Material:
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = hex_to_rgba("#E4F6FF")
    bsdf.inputs["Roughness"].default_value = 0.06
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
    # Fresnel rim so jar looks like crisp clear glass without hiding the $1 bills inside!
    fres = nt.nodes.new("ShaderNodeLayerWeight")
    fres.inputs["Blend"].default_value = 0.34
    ramp = nt.nodes.new("ShaderNodeMath")
    ramp.operation = "MULTIPLY_ADD"
    ramp.inputs[1].default_value = 0.58
    ramp.inputs[2].default_value = 0.14
    nt.links.new(fres.outputs["Facing"], ramp.inputs[0])
    nt.links.new(ramp.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_ep02_materials(textures: dict[str, str]) -> dict[str, bpy.types.Material]:
    """Bright sunny suburban + authentic semi-gloss Roblox plastic + City Hall mahogany palette."""
    mats: dict[str, bpy.types.Material] = {
        # Shared Narrator Anchor (locked to Ep01 palette, Roblox smooth plastic sheen)
        "skin_warm": make_mat("Ep2_SkinWarm", "#E8BE9E", roughness=0.44, coat_weight=0.14),
        "skin_tan": make_mat("Ep2_SkinTan", "#D4A07A", roughness=0.45, coat_weight=0.14),
        "skin_light": make_mat("Ep2_SkinLight", "#F4D2B8", roughness=0.44, coat_weight=0.14),
        "hair_charcoal": make_mat("Ep2_HairCharcoal", "#1D1F24", roughness=0.68),
        "hair_brown": make_mat("Ep2_HairBrown", "#5A3825", roughness=0.65),
        "hair_blonde": make_mat("Ep2_HairBlonde", "#E6C15A", roughness=0.62),
        "hoodie_slate": make_mat("Ep2_HoodieSlate", "#465E78", roughness=0.58, coat_weight=0.08),
        "pants_dgray": make_mat("Ep2_PantsDGray", "#282D36", roughness=0.62),
        "boots_black": make_mat("Ep2_BootsBlack", "#121418", roughness=0.36, coat_weight=0.25),
        # Mayor & Barber & Townspeople outfits
        "suit_black": make_mat("Ep2_SuitBlack", "#171A22", roughness=0.38, coat_weight=0.28),
        "tophat_gloss": make_mat("Ep2_TopHatGloss", "#101218", roughness=0.16, coat_weight=0.85),
        "tie_red": make_mat("Ep2_TieRed", "#D9262E", roughness=0.34, coat_weight=0.22),
        "shirt_white": make_mat("Ep2_ShirtWhite", "#F4F6FA", roughness=0.50),
        "apron_red": make_mat("Ep2_ApronRed", "#D83038", roughness=0.52),
        "comb_blue": make_mat("Ep2_CombBlue", "#2C82E0", roughness=0.32, coat_weight=0.3),
        "shirt_teal": make_mat("Ep2_ShirtTeal", "#2BA89C", roughness=0.48),
        "shirt_coral": make_mat("Ep2_ShirtCoral", "#F06458", roughness=0.48),
        "shirt_yellow": make_mat("Ep2_ShirtYellow", "#F4C430", roughness=0.48),
        "shirt_purple": make_mat("Ep2_ShirtPurple", "#7E57C2", roughness=0.48),
        "shirt_orange": make_mat("Ep2_ShirtOrange", "#F28A30", roughness=0.48),
        "jeans_blue": make_mat("Ep2_JeansBlue", "#355C8C", roughness=0.62),
        # Sunny World & Architecture
        "grass_lush": make_mat("Ep2_GrassLush", "#56B847", roughness=0.76),
        "grass_stripe": make_mat("Ep2_GrassStripe", "#48A23B", roughness=0.78),
        "sidewalk": make_mat("Ep2_Sidewalk", "#D4CFC4", roughness=0.80),
        "asphalt": make_mat("Ep2_Asphalt", "#3E434D", roughness=0.84),
        "road_line": make_mat("Ep2_RoadLine", "#F4D03F", roughness=0.65),
        "shop_cream": make_mat("Ep2_ShopCream", "#F3E8D2", roughness=0.72),
        "shop_teal": make_mat("Ep2_ShopTeal", "#4AB3A8", roughness=0.68),
        "shop_coral": make_mat("Ep2_ShopCoral", "#E87A64", roughness=0.68),
        "shop_mustard": make_mat("Ep2_ShopMustard", "#E5B64C", roughness=0.68),
        "shop_blue": make_mat("Ep2_ShopBlue", "#5B92D6", roughness=0.68),
        "wood_fence": make_mat("Ep2_WoodFence", "#F6F4EE", roughness=0.65),
        "trunk_brown": make_mat("Ep2_TrunkBrown", "#7A5236", roughness=0.82),
        "leaf_bright": make_mat("Ep2_LeafBright", "#3CA642", roughness=0.72),
        "cloud_white": make_mat("Ep2_CloudWhite", "#FFFFFF", roughness=0.9, emission_hex="#FFFFFF", emission_strength=0.35),
        "glass_sky": make_mat("Ep2_GlassSky", "#88C9F2", roughness=0.14, coat_weight=0.75),
        # Props: Lawnmower, Bricks, Dogs, City Hall, Lemonade, Sunglasses, Sweat
        "mower_red": make_mat("Ep2_MowerRed", "#E02828", roughness=0.26, coat_weight=0.65),
        "metal_chrome": make_mat("Ep2_MetalChrome", "#D6DDE6", roughness=0.18, metallic=0.92),
        "brick_terra": make_mat("Ep2_BrickTerra", "#B84A32", roughness=0.82),
        "cone_orange": make_mat("Ep2_ConeOrange", "#FF6A1A", roughness=0.45),
        "wood_desk": make_mat("Ep2_WoodDesk", "#9E6B43", roughness=0.58),
        "mahogany": make_mat("Ep2_Mahogany", "#4A1E14", roughness=0.24, coat_weight=0.75),
        "mahogany_dark": make_mat("Ep2_MahoganyDark", "#32130C", roughness=0.32, coat_weight=0.55),
        "marble_cream": make_mat("Ep2_MarbleCream", "#EDE6D6", roughness=0.38, coat_weight=0.22),
        "brass_gold": make_mat("Ep2_BrassGold", "#E0B446", roughness=0.22, metallic=0.92),
        "rubber_band": make_mat("Ep2_RubberBand", "#D94336", roughness=0.72),
        "mason_glass": make_glass_mat("Ep2_MasonGlass"),
        "bill_green": make_mat("Ep2_BillGreen", "#5AA854", roughness=0.70),
        "lemonade_yel": make_mat("Ep2_LemonadeYel", "#FFE638", roughness=0.18, emission_hex="#FFE638", emission_strength=0.25),
        "shades_dark": make_mat("Ep2_ShadesDark", "#0A0C10", roughness=0.10, coat_weight=0.95),
        "sweat_blue": make_mat("Ep2_SweatBlue", "#38C0FF", roughness=0.15, emission_hex="#38C0FF", emission_strength=0.75),
        "gold_sparkle": make_mat("Ep2_GoldSparkle", "#FFE866", roughness=0.1, emission_hex="#FFD700", emission_strength=4.5),
        "dust_puff": make_mat("Ep2_DustPuff", "#F4ECE0", roughness=0.9, emission_hex="#FFF8EC", emission_strength=0.45),
        # Dog coats
        "dog_gold": make_mat("Ep2_DogGold", "#E0A448", roughness=0.62),
        "dog_brown": make_mat("Ep2_DogBrown", "#6E4228", roughness=0.65),
        "dog_white": make_mat("Ep2_DogWhite", "#F2F2EE", roughness=0.60),
        "dog_black": make_mat("Ep2_DogBlack", "#24262C", roughness=0.55),
        "dog_tan": make_mat("Ep2_DogTan", "#CFA074", roughness=0.62),
        "dog_spot": make_mat("Ep2_DogSpot", "#D87A42", roughness=0.62),
    }

    # Dollar bill texture
    if "dollar_1" in textures:
        mats["dollar_bill"] = make_image_lit_mat("Ep2_DollarBillMat", textures["dollar_1"], roughness=0.62)

    # All 2D Roblox Face Decal materials
    for expr in ["deadpan", "smug_grin", "mayor_smug", "mayor_shock", "mayor_miserable", "laugh", "barber_dizzy"]:
        k = f"face_{expr}"
        if k in textures:
            mats[k] = make_alpha_decal_mat(f"Ep2_{k}", textures[k])

    # All Floating Holographic Price Tag materials
    tag_strengths = {
        "tag_1_dim": 1.15,
        "tag_1_flicker": 0.35,
        "tag_500_ctrl": 1.35,
        "tag_10m": 3.8,
        "jar_500": 3.2,
    }
    for key, path in textures.items():
        if key.startswith("tag_") or key.startswith("jar_"):
            mats[key] = make_alpha_emissive_mat(f"Ep2_{key}", path, strength=tag_strengths.get(key, 2.55))

    return mats


def set_bezier_curves(obj: bpy.types.Object) -> None:
    """Apply snappy Moon-Animator-style AUTO_CLAMPED Bezier handles to all F-curves on an object."""
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    # Blender 5.x layered actions compatibility
    fcurves = []
    if hasattr(ad.action, "fcurves"):
        fcurves = list(ad.action.fcurves)
    elif hasattr(ad.action, "layers"):
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in getattr(strip, "channelbags", []):
                    fcurves.extend(cb.fcurves)
    for fc in fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"


def kf_loc(obj: bpy.types.Object, frame: int, loc: tuple[float, float, float]) -> None:
    obj.location = loc
    obj.keyframe_insert(data_path="location", frame=frame)


def kf_rot(obj: bpy.types.Object, frame: int, rot_deg: tuple[float, float, float]) -> None:
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)


def kf_scale(obj: bpy.types.Object, frame: int, sc: tuple[float, float, float]) -> None:
    obj.scale = sc
    obj.keyframe_insert(data_path="scale", frame=frame)


def kf_hide(obj: bpy.types.Object, frame: int, hide: bool) -> None:
    obj.hide_render = hide
    obj.hide_viewport = hide
    obj.keyframe_insert(data_path="hide_render", frame=frame)
    obj.keyframe_insert(data_path="hide_viewport", frame=frame)


# =============================================================================
# AUTHENTIC ROBLOX R6 CHARACTER BUILDER + FLOATING BILLBOARD PRICE TAGS
# =============================================================================

def add_floating_tag(
    name: str,
    tag_mat: bpy.types.Material,
    parent: bpy.types.Object,
    cam: bpy.types.Object,
    collection: bpy.types.Collection,
    z_offset: float = 0.62,
    width: float = 0.92,
    height: float = 0.40,
) -> bpy.types.Object:
    """
    Create a camera-facing glowing holographic price tag plane centered above a character's head.
    TRACK_TO constraint guarantees 100% crisp phone readability from any camera angle!
    """
    holder = add_empty(f"{name}_TagHolder", loc=(0.0, 0.0, z_offset), parent=parent, collection=collection)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.0, 0.0))
    plane = bpy.context.active_object
    plane.name = name
    plane.scale = (width, height, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    plane.data.materials.append(tag_mat)
    plane.visible_shadow = False
    plane.parent = holder
    for c in list(plane.users_collection):
        c.objects.unlink(plane)
    collection.objects.link(plane)

    # Always face the active shot camera flat (+Z normal tracks camera, +Y stays world up!)
    c_track = plane.constraints.new(type="TRACK_TO")
    c_track.target = cam
    c_track.track_axis = "TRACK_Z"
    c_track.up_axis = "UP_Y"
    return holder


def animate_tag_bob(holder: bpy.types.Object, f0: int, f1: int, base_z: float, amp: float = 0.045, period: int = 24) -> None:
    step = max(4, period // 4)
    for f in range(f0, f1 + step, step):
        phase = ((f - f0) / period) * 2.0 * math.pi
        kf_loc(holder, f, (0.0, 0.0, base_z + amp * math.sin(phase)))
    set_bezier_curves(holder)


def build_roblox_character(
    name: str,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
    shirt_key: str = "hoodie_slate",
    pants_key: str = "pants_dgray",
    skin_key: str = "skin_warm",
    hair_key: str | None = "hair_charcoal",
    face_key: str = "face_deadpan",
    alt_face_key: str | None = None,
    boots: bool = False,
    hoodie: bool = False,
    mayor_outfit: bool = False,
    barber_outfit: bool = False,
    sunglasses: bool = False,
    torso_width: float = 1.0,
    scale: float = 1.0,
) -> dict[str, bpy.types.Object]:
    """
    Build an authentic Roblox R6 character using verified MBlocky meshes (feet on Z=0, facing -Y!).
    Total height at scale=1.0 is ~1.84m (5.1 studs * 0.36).
    """
    root = add_empty(f"{name}_Root", collection=collection)
    root.scale = (scale, scale, scale)

    # Hips at Z = 0.72m (2.0 studs * 0.36)
    hips = add_empty(f"{name}_Hips", loc=(0.0, 0.0, 0.72), parent=root, collection=collection)

    # Torso (verified Torso_MBlocky!)
    torso = spawn_r6_part(
        f"{name}_Torso",
        "Torso_MBlocky",
        (0.0, 0.0, 0.0),
        mats[shirt_key],
        hips,
        collection,
        scale=(torso_width, 1.0, 1.0),
    )

    if hoodie:
        # Shared Narrator Anchor: slate-blue front pouch pocket + rear hood block + drawstrings
        add_box(f"{name}_Pocket", (0.44, 0.05, 0.19), loc=(0.0, -0.19, 0.16), mat=mats[shirt_key], parent=torso, bevel=0.014, collection=collection)
        add_box(f"{name}_Hood", (0.52, 0.18, 0.19), loc=(0.0, 0.21, 0.62), mat=mats[shirt_key], parent=torso, bevel=0.02, collection=collection)
        for dx in (-0.09, 0.09):
            add_box(f"{name}_String_{dx}", (0.024, 0.024, 0.22), loc=(dx, -0.195, 0.52), mat=mats["shirt_white"], parent=torso, bevel=0.005, collection=collection)

    if mayor_outfit:
        # Crisp white shirt V-front + bold red tie + gold lapel buttons!
        add_box(f"{name}_ShirtV", (0.24, 0.03, 0.44), loc=(0.0, -0.182, 0.48), mat=mats["shirt_white"], parent=torso, bevel=0.006, collection=collection)
        add_box(f"{name}_TieKnot", (0.10, 0.04, 0.09), loc=(0.0, -0.196, 0.64), mat=mats["tie_red"], parent=torso, bevel=0.01, collection=collection)
        add_box(f"{name}_TieBlade", (0.095, 0.035, 0.42), loc=(0.0, -0.195, 0.40), mat=mats["tie_red"], parent=torso, bevel=0.01, collection=collection)
        for bz in (0.18, 0.30):
            add_box(f"{name}_Btn_{bz}", (0.045, 0.03, 0.045), loc=(0.14, -0.188, bz), mat=mats["brass_gold"], parent=torso, bevel=0.008, collection=collection)

    if barber_outfit:
        # White-and-red vertical striped barber apron + blue blocky comb in pocket!
        for i in range(5):
            sx = -0.26 + i * 0.13
            sm = mats["apron_red"] if i % 2 == 0 else mats["shirt_white"]
            add_box(f"{name}_Stripe_{i}", (0.125, 0.035, 0.68), loc=(sx, -0.186, 0.34), mat=sm, parent=torso, bevel=0.005, collection=collection)
        add_box(f"{name}_BarberPocket", (0.18, 0.04, 0.14), loc=(0.17, -0.205, 0.44), mat=mats["shirt_white"], parent=torso, bevel=0.008, collection=collection)
        add_box(f"{name}_Comb", (0.075, 0.022, 0.16), loc=(0.17, -0.21, 0.54), rot=(0.0, 0.16, 0.0), mat=mats["comb_blue"], parent=torso, bevel=0.005, collection=collection)

    # Neck & Authentic Rounded Roblox Head_MBlocky (pivot at Z=0.72 above hips -> world Z=1.44)
    neck = add_empty(f"{name}_Neck", loc=(0.0, 0.0, 0.72), parent=hips, collection=collection)
    spawn_r6_part(f"{name}_Head", "Head_MBlocky", (0.0, 0.0, 0.0), mats[skin_key], neck, collection)

    # Expressive 2D Roblox Face Decal cleanly mounted flush on -Y front of Head_MBlocky (Y = -0.222)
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
        collection.objects.link(fp)
        return fp

    face_main = _mount_face(f"{name}_FaceMain", mats[face_key])
    face_alt = None
    if alt_face_key:
        face_alt = _mount_face(f"{name}_FaceAlt", mats[alt_face_key])
        face_alt.hide_render = True
        face_alt.hide_viewport = True

    # Hair / Top Hat / Sunglasses
    tophat = None
    if mayor_outfit:
        tophat = add_empty(f"{name}_TopHat", loc=(0.0, 0.0, 0.39), parent=neck, collection=collection)
        add_cyl(f"{name}_HatBrim", radius=0.35, depth=0.045, vertices=16, loc=(0.0, 0.0, 0.02), mat=mats["tophat_gloss"], parent=tophat, collection=collection)
        add_cyl(f"{name}_HatBand", radius=0.235, depth=0.07, vertices=16, loc=(0.0, 0.0, 0.07), mat=mats["tie_red"], parent=tophat, collection=collection)
        add_cyl(f"{name}_HatCrown", radius=0.225, depth=0.36, vertices=16, loc=(0.0, 0.0, 0.24), mat=mats["tophat_gloss"], parent=tophat, collection=collection)
    elif hair_key:
        # Messy stylized blocky Roblox hair clumps
        add_box(f"{name}_HairTop", (0.48, 0.46, 0.14), loc=(0.0, 0.02, 0.39), mat=mats[hair_key], parent=neck, bevel=0.022, collection=collection)
        add_box(f"{name}_HairBack", (0.46, 0.14, 0.34), loc=(0.0, 0.19, 0.23), mat=mats[hair_key], parent=neck, bevel=0.02, collection=collection)
        add_box(f"{name}_HairTuft1", (0.19, 0.16, 0.11), loc=(-0.11, -0.18, 0.40), rot=(0.22, 0.0, 0.22), mat=mats[hair_key], parent=neck, bevel=0.015, collection=collection)
        add_box(f"{name}_HairTuft2", (0.17, 0.14, 0.095), loc=(0.12, -0.17, 0.38), rot=(0.16, 0.0, -0.26), mat=mats[hair_key], parent=neck, bevel=0.015, collection=collection)

    shades_obj = None
    if sunglasses:
        shades_obj = add_empty(f"{name}_Shades", loc=(0.0, -0.238, 0.225), parent=neck, collection=collection)
        add_box(f"{name}_LensL", (0.145, 0.032, 0.095), loc=(-0.095, 0.0, 0.0), mat=mats["shades_dark"], parent=shades_obj, bevel=0.012, collection=collection)
        add_box(f"{name}_LensR", (0.145, 0.032, 0.095), loc=(0.095, 0.0, 0.0), mat=mats["shades_dark"], parent=shades_obj, bevel=0.012, collection=collection)
        add_box(f"{name}_Bridge", (0.08, 0.026, 0.028), loc=(0.0, 0.0, 0.018), mat=mats["shades_dark"], parent=shades_obj, bevel=0.004, collection=collection)
        add_box(f"{name}_ArmL", (0.022, 0.30, 0.026), loc=(-0.21, 0.15, 0.015), mat=mats["shades_dark"], parent=shades_obj, bevel=0.004, collection=collection)
        add_box(f"{name}_ArmR", (0.022, 0.30, 0.026), loc=(0.21, 0.15, 0.015), mat=mats["shades_dark"], parent=shades_obj, bevel=0.004, collection=collection)

    # Articulated Roblox R6 Arms (Left = -X, Right = +X)
    sh_x = 0.54 * (0.5 + 0.5 * torso_width)
    arm_L = add_empty(f"{name}_ArmL", loc=(-sh_x, 0.0, 0.59), parent=hips, collection=collection)
    spawn_r6_part(f"{name}_ArmLGeo", "Left Arm_MBlocky", (0.0, 0.0, 0.0), mats[shirt_key], arm_L, collection)
    # Skin-colored hand tip block cleanly capped at wrist bottom
    add_box(f"{name}_HandL", (0.33, 0.33, 0.16), loc=(0.0, 0.0, -0.53), mat=mats[skin_key], parent=arm_L, bevel=0.025, collection=collection)

    arm_R = add_empty(f"{name}_ArmR", loc=(sh_x, 0.0, 0.59), parent=hips, collection=collection)
    spawn_r6_part(f"{name}_ArmRGeo", "Right Arm_MBlocky", (0.0, 0.0, 0.0), mats[shirt_key], arm_R, collection)
    add_box(f"{name}_HandR", (0.33, 0.33, 0.16), loc=(0.0, 0.0, -0.53), mat=mats[skin_key], parent=arm_R, bevel=0.025, collection=collection)

    # Articulated Roblox R6 Legs (hip pivot Z=0.0 -> feet touch Z=-0.72 -> world Z=0.0!)
    leg_L = add_empty(f"{name}_LegL", loc=(-0.185, 0.0, 0.0), parent=hips, collection=collection)
    spawn_r6_part(f"{name}_LegLGeo", "Left Leg_MBlocky", (0.0, 0.0, 0.0), mats[pants_key], leg_L, collection)

    leg_R = add_empty(f"{name}_LegR", loc=(0.185, 0.0, 0.0), parent=hips, collection=collection)
    spawn_r6_part(f"{name}_LegRGeo", "Right Leg_MBlocky", (0.0, 0.0, 0.0), mats[pants_key], leg_R, collection)

    if boots:
        # Chunky black boots for Shared Protagonist Anchor!
        add_box(f"{name}_BootL", (0.37, 0.44, 0.22), loc=(0.0, -0.04, -0.61), mat=mats["boots_black"], parent=leg_L, bevel=0.025, collection=collection)
        add_box(f"{name}_BootR", (0.37, 0.44, 0.22), loc=(0.0, -0.04, -0.61), mat=mats["boots_black"], parent=leg_R, bevel=0.025, collection=collection)

    return {
        "root": root,
        "hips": hips,
        "torso": torso,
        "neck": neck,
        "arm_L": arm_L,
        "arm_R": arm_R,
        "leg_L": leg_L,
        "leg_R": leg_R,
        "face_main": face_main,
        "face_alt": face_alt,
        "tophat": tophat,
        "shades": shades_obj,
    }


def animate_walk_cycle(
    rig: dict[str, bpy.types.Object],
    f0: int,
    f1: int,
    stride_frames: int = 16,
    swing_deg: float = 34.0,
    bob_z: float = 0.055,
    arms: bool = True,
    arm_deg: float = 28.0,
    phase_offset: float = 0.0,
) -> None:
    """Snappy, stylized Roblox R6 walk cycle with hip bounce and shoulder swing."""
    step = max(3, stride_frames // 4)
    for f in range(f0, f1 + step, step):
        ph = ((f - f0) / stride_frames) * 2.0 * math.pi + phase_offset
        s = math.sin(ph)
        kf_rot(rig["leg_L"], f, (swing_deg * s, 0.0, 0.0))
        kf_rot(rig["leg_R"], f, (-swing_deg * s, 0.0, 0.0))
        if arms:
            kf_rot(rig["arm_L"], f, (-arm_deg * s, 0.0, 5.0))
            kf_rot(rig["arm_R"], f, (arm_deg * s, 0.0, -5.0))
        kf_loc(rig["hips"], f, (0.0, 0.0, 0.72 + abs(math.cos(ph)) * bob_z))
        kf_rot(rig["hips"], f, (0.0, 2.5 * s, 3.0 * s))
    for k in ("leg_L", "leg_R", "hips") + (("arm_L", "arm_R") if arms else ()):
        set_bezier_curves(rig[k])


# =============================================================================
# SHARED SUNNY PROPS & ARCHITECTURE HELPERS
# =============================================================================

def add_sunny_sky_clouds(parent: bpy.types.Object, mats: dict[str, bpy.types.Material], col: bpy.types.Collection, z_base: float = 9.5) -> None:
    for idx, (cx, cy, cz, sc) in enumerate([
        (-5.5, 16.0, z_base, 1.3),
        (4.8, 19.0, z_base + 1.4, 1.5),
        (-0.8, 24.0, z_base + 2.2, 1.7),
        (9.5, 14.0, z_base - 0.5, 1.1),
    ]):
        cl = add_empty(f"Cloud_{idx}", loc=(cx, cy, cz), parent=parent, collection=col)
        cl.scale = (sc, sc, sc)
        add_box(f"ClA_{idx}", (2.6, 1.2, 0.75), loc=(0.0, 0.0, 0.0), mat=mats["cloud_white"], parent=cl, bevel=0.14, collection=col)
        add_box(f"ClB_{idx}", (1.5, 1.1, 0.85), loc=(-0.5, 0.0, 0.42), mat=mats["cloud_white"], parent=cl, bevel=0.14, collection=col)
        add_box(f"ClC_{idx}", (1.3, 1.0, 0.68), loc=(0.75, 0.0, 0.30), mat=mats["cloud_white"], parent=cl, bevel=0.14, collection=col)


def add_sunny_tree(name: str, loc: tuple[float, float, float], sc: float, mats: dict[str, bpy.types.Material], parent: bpy.types.Object, col: bpy.types.Collection) -> None:
    tr = add_empty(name, loc=loc, parent=parent, collection=col)
    tr.scale = (sc, sc, sc)
    add_box(f"{name}_Tr", (0.38, 0.38, 1.7), loc=(0.0, 0.0, 0.85), mat=mats["trunk_brown"], parent=tr, bevel=0.03, collection=col)
    add_box(f"{name}_F1", (1.85, 1.85, 1.35), loc=(0.0, 0.0, 2.2), rot=(0, 0, 0.25), mat=mats["leaf_bright"], parent=tr, bevel=0.12, collection=col)
    add_box(f"{name}_F2", (1.25, 1.25, 1.05), loc=(0.15, -0.1, 3.15), rot=(0, 0, -0.3), mat=mats["grass_lush"], parent=tr, bevel=0.10, collection=col)


def build_red_lawnmower(name: str, mats: dict[str, bpy.types.Material], col: bpy.types.Collection, scale: float = 1.0) -> bpy.types.Object:
    root = add_empty(name, collection=col)
    root.scale = (scale, scale, scale)
    # Chunky bright red deck + engine block + 4 black wheels + angled chrome push handle!
    add_box(f"{name}_Deck", (0.62, 0.78, 0.16), loc=(0.0, 0.0, 0.18), mat=mats["mower_red"], parent=root, bevel=0.03, collection=col)
    add_box(f"{name}_Eng", (0.34, 0.36, 0.22), loc=(0.0, 0.04, 0.34), mat=mats["boots_black"], parent=root, bevel=0.025, collection=col)
    add_box(f"{name}_Cap", (0.14, 0.14, 0.06), loc=(0.0, 0.04, 0.46), mat=mats["mower_red"], parent=root, bevel=0.015, collection=col)
    for wx in (-0.34, 0.34):
        for wy in (-0.28, 0.28):
            add_cyl(f"{name}_Wh_{wx}_{wy}", radius=0.13, depth=0.09, vertices=12, loc=(wx, wy, 0.13), rot=(0.0, math.pi / 2.0, 0.0), mat=mats["boots_black"], parent=root, collection=col)
    # Handle bars angled up toward +Y (operator pushes toward -Y!)
    for hx in (-0.24, 0.24):
        add_box(f"{name}_Bar_{hx}", (0.04, 0.04, 1.05), loc=(hx, 0.56, 0.62), rot=(math.radians(-42.0), 0.0, 0.0), mat=mats["metal_chrome"], parent=root, bevel=0.008, collection=col)
    add_box(f"{name}_Grip", (0.56, 0.055, 0.055), loc=(0.0, 0.90, 1.01), mat=mats["boots_black"], parent=root, bevel=0.012, collection=col)
    return root


def build_dollar_bill_card(name: str, mats: dict[str, bpy.types.Material], col: bpy.types.Collection, size: tuple[float, float] = (0.32, 0.16)) -> bpy.types.Object:
    obj = add_box(name, (size[0], size[1], 0.012), mat=mats.get("dollar_bill", mats["bill_green"]), bevel=0.002, collection=col)
    return obj


def build_cash_brick(name: str, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    """Thick rectangular brick of $1 bills bound tightly with bright red rubber bands!"""
    root = add_empty(name, collection=col)
    add_box(f"{name}_Core", (0.38, 0.22, 0.24), loc=(0.0, 0.0, 0.12), mat=mats.get("dollar_bill", mats["bill_green"]), parent=root, bevel=0.012, collection=col)
    # Layered crisp bill stripes around edges
    for i in range(6):
        add_box(f"{name}_Layer_{i}", (0.386, 0.226, 0.012), loc=(0.0, 0.0, 0.03 + i * 0.038), mat=mats["bill_green"], parent=root, bevel=0.002, collection=col)
    # Crossed red rubber bands!
    add_box(f"{name}_Band1", (0.035, 0.236, 0.256), loc=(-0.08, 0.0, 0.12), mat=mats["rubber_band"], parent=root, bevel=0.005, collection=col)
    add_box(f"{name}_Band2", (0.035, 0.236, 0.256), loc=(0.08, 0.0, 0.12), mat=mats["rubber_band"], parent=root, bevel=0.005, collection=col)
    add_box(f"{name}_BandH", (0.396, 0.035, 0.256), loc=(0.0, 0.0, 0.12), mat=mats["rubber_band"], parent=root, bevel=0.005, collection=col)
    return root


def build_tiny_blocky_dog(name: str, coat_mat: bpy.types.Material, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    """Cute tiny blocky Roblox dog facing -Y with animated wagging tail & bounding legs!"""
    root = add_empty(name, collection=col)
    body = add_box(f"{name}_Body", (0.24, 0.44, 0.22), loc=(0.0, 0.0, 0.24), mat=coat_mat, parent=root, bevel=0.025, collection=col)
    add_box(f"{name}_Head", (0.22, 0.24, 0.20), loc=(0.0, -0.26, 0.36), mat=coat_mat, parent=root, bevel=0.025, collection=col)
    add_box(f"{name}_Snout", (0.12, 0.10, 0.09), loc=(0.0, -0.40, 0.32), mat=coat_mat, parent=root, bevel=0.015, collection=col)
    add_box(f"{name}_Nose", (0.05, 0.04, 0.04), loc=(0.0, -0.45, 0.35), mat=mats["boots_black"], parent=root, bevel=0.008, collection=col)
    for ex in (-0.06, 0.06):
        add_box(f"{name}_Eye_{ex}", (0.035, 0.025, 0.035), loc=(ex, -0.382, 0.40), mat=mats["boots_black"], parent=root, bevel=0.005, collection=col)
    for ex in (-0.12, 0.12):
        add_box(f"{name}_Ear_{ex}", (0.05, 0.09, 0.13), loc=(ex, -0.24, 0.38), rot=(0.0, 0.18 if ex > 0 else -0.18, 0.0), mat=mats["dog_brown"], parent=root, bevel=0.01, collection=col)
    add_box(f"{name}_Collar", (0.23, 0.06, 0.21), loc=(0.0, -0.16, 0.30), mat=mats["tie_red"], parent=root, bevel=0.01, collection=col)
    tail = add_empty(f"{name}_TailP", loc=(0.0, 0.21, 0.32), parent=root, collection=col)
    add_box(f"{name}_Tail", (0.055, 0.055, 0.18), loc=(0.0, 0.05, 0.07), rot=(0.55, 0.0, 0.0), mat=coat_mat, parent=tail, bevel=0.01, collection=col)
    legs = []
    for lx, ly in [(-0.08, -0.15), (0.08, -0.15), (-0.08, 0.15), (0.08, 0.15)]:
        lp = add_empty(f"{name}_LegP_{lx}_{ly}", loc=(lx, ly, 0.16), parent=root, collection=col)
        add_box(f"{name}_Leg_{lx}_{ly}", (0.075, 0.075, 0.17), loc=(0.0, 0.0, -0.08), mat=coat_mat, parent=lp, bevel=0.01, collection=col)
        legs.append(lp)
    return {"root": root, "body": body, "tail": tail, "legs": legs}


def add_camera(name: str, loc: tuple[float, float, float], target: tuple[float, float, float], lens: float, col: bpy.types.Collection) -> tuple[bpy.types.Object, bpy.types.Object]:
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.clip_start = 0.05
    cam_data.clip_end = 200.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.location = loc
    col.objects.link(cam_obj)

    tgt = add_empty(f"{name}_Target", loc=target, collection=col)
    c = cam_obj.constraints.new(type="TRACK_TO")
    c.target = tgt
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    return cam_obj, tgt


# =============================================================================
# SCENE & LIGHTING SETUP (BRIGHT SUNNY DAYLIGHT + AGX)
# =============================================================================

def setup_sunny_world_and_render(scene: bpy.types.Scene, width: int, height: int, fps: int, n_frames: int) -> None:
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

    # Native AgX with punchy vibrant contrast for sunny Roblox aesthetic
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            scene.view_settings.look = "None"
        except Exception:
            pass
    scene.view_settings.exposure = 0.15

    # Crisp Bright Sunny Sky Gradient (#55B4FF zenith -> #CBEBFF horizon)
    world = bpy.data.worlds.new("SunnyTownWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.15
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = hex_to_rgba("#CBEBFF")  # warm bright horizon
    mix.inputs[7].default_value = hex_to_rgba("#4CA9FF")  # crisp blue sky zenith
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    clamp = nt.nodes.new("ShaderNodeClamp")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], clamp.inputs["Value"])
    nt.links.new(clamp.outputs["Result"], mix.inputs[0])
    nt.links.new(mix.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Global Sunny Key Sun + Soft Cool Bounce Fill (in root scene collection so every shot has clean daylight!)
    sun_d = bpy.data.lights.new("GlobalSun", type="SUN")
    sun_d.energy = 3.8
    sun_d.color = hex_to_rgba("#FFF7E4")[:3]
    sun_d.angle = math.radians(2.8)
    sun_o = bpy.data.objects.new("GlobalSun", sun_d)
    sun_o.rotation_euler = (math.radians(48.0), math.radians(16.0), math.radians(-32.0))
    scene.collection.objects.link(sun_o)

    fill_d = bpy.data.lights.new("GlobalSkyFill", type="SUN")
    fill_d.energy = 0.95
    fill_d.color = hex_to_rgba("#B5DDFF")[:3]
    fill_o = bpy.data.objects.new("GlobalSkyFill", fill_d)
    fill_o.rotation_euler = (math.radians(65.0), math.radians(-18.0), math.radians(145.0))
    scene.collection.objects.link(fill_o)


# =============================================================================
# 11 SHOT BUILDERS (ALL STRICTLY FRAMED IN CENTER 60% VERTICAL SAFE ZONE!)
# =============================================================================

def build_shot1_main_street(sh: dict, beats: dict, mats: dict, fps: int) -> tuple[bpy.types.Collection, bpy.types.Object]:
    col = bpy.data.collections.new("Shot_shot1_main_street")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S1_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    f_pulse = int(round(beats["t_tag_pulse"] * fps))

    # Main street road + wide sunny sidewalks + colorful blocky shopfronts!
    add_box("S1_Road", (26.0, 38.0, 0.15), loc=(0.0, 12.0, -0.075), mat=mats["asphalt"], parent=root, bevel=0.0, collection=col)
    add_box("S1_SidewalkL", (4.2, 38.0, 0.14), loc=(-4.6, 12.0, 0.07), mat=mats["sidewalk"], parent=root, bevel=0.02, collection=col)
    add_box("S1_SidewalkR", (4.2, 38.0, 0.14), loc=(4.6, 12.0, 0.07), mat=mats["sidewalk"], parent=root, bevel=0.02, collection=col)
    add_box("S1_SidewalkC", (5.2, 38.0, 0.14), loc=(0.0, 12.0, 0.07), mat=mats["sidewalk"], parent=root, bevel=0.02, collection=col)
    add_box("S1_GrassBG", (40.0, 16.0, 0.12), loc=(0.0, 28.0, 0.04), mat=mats["grass_lush"], parent=root, bevel=0.0, collection=col)

    shop_colors = ["shop_coral", "shop_teal", "shop_mustard", "shop_blue", "shop_cream"]
    for i in range(5):
        sy = 2.0 + i * 5.2
        for side, sx in [("L", -5.2), ("R", 5.2)]:
            cm = mats[shop_colors[(i + (0 if side == "L" else 2)) % len(shop_colors)]]
            h = 4.4 + (i % 2) * 1.1
            add_box(f"S1_Shop_{side}_{i}", (3.4, 4.6, h), loc=(sx, sy, h / 2.0 + 0.14), mat=cm, parent=root, bevel=0.05, collection=col)
            # Awning & sunny storefront window
            ax = sx + (1.85 if side == "L" else -1.85)
            add_box(f"S1_Awn_{side}_{i}", (0.75, 3.4, 0.22), loc=(ax, sy, 2.55), rot=(0.0, 0.22 if side == "L" else -0.22, 0.0), mat=mats["apron_red" if i % 2 == 0 else "shop_blue"], parent=root, bevel=0.02, collection=col)
            wx = sx + (1.72 if side == "L" else -1.72)
            add_box(f"S1_Win_{side}_{i}", (0.08, 2.5, 1.35), loc=(wx, sy, 1.45), mat=mats["glass_sky"], parent=root, bevel=0.015, collection=col)

    for tx, ty in [(-2.6, 5.5), (2.7, 8.8), (-2.6, 13.5), (2.7, 17.2), (-2.5, 22.0), (2.5, 22.5)]:
        add_sunny_tree(f"S1_Tr_{tx}_{ty}", (tx, ty, 0.14), 0.78, mats, root, col)
    add_sunny_sky_clouds(root, mats, col, z_base=8.5)

    cam, tgt = add_camera("Cam_shot1_main_street", (0.0, -3.2, 1.42), (0.0, 6.5, 1.55), lens=34.0, col=col)
    kf_loc(cam, f0, (0.0, -3.2, 1.42))
    kf_loc(cam, f1, (0.0, 3.8, 1.46))
    kf_loc(tgt, f0, (0.0, 6.5, 1.55))
    kf_loc(tgt, f1, (0.0, 14.0, 1.58))
    set_bezier_curves(cam)
    set_bezier_curves(tgt)

    # 6 lively Roblox citizens walking in both directions with crisp bobbing glowing price tags!
    citizens = [
        ("C1", -0.82, 2.5, 7.6, "shirt_coral", "jeans_blue", "hair_brown", "skin_warm", "tag_45", 180.0, 0.0),
        ("C2", 0.80, 6.8, 1.8, "shirt_teal", "pants_dgray", "hair_blonde", "skin_light", "tag_120", 0.0, 1.2),
        ("C3", -0.10, 9.6, 4.4, "shirt_yellow", "jeans_blue", "hair_charcoal", "skin_tan", "tag_18", 0.0, 2.4),
        ("C4", 0.92, 11.2, 16.5, "shirt_purple", "pants_dgray", "hair_brown", "skin_warm", "tag_75", 180.0, 0.7),
        ("C5", -0.92, 13.8, 7.8, "shirt_orange", "jeans_blue", "hair_blonde", "skin_light", "tag_30", 0.0, 3.1),
    ]
    for cid, cx, y0, y1, sh_k, pn_k, hr_k, sk_k, tag_k, rz, ph in citizens:
        rig = build_roblox_character(f"S1_{cid}", mats, col, shirt_key=sh_k, pants_key=pn_k, hair_key=hr_k, skin_key=sk_k, face_key="face_laugh" if cid in ("C2", "C4") else "face_deadpan")
        rig["root"].parent = root
        rig["root"].rotation_euler = (0.0, 0.0, math.radians(rz))
        kf_loc(rig["root"], f0, (cx, y0, 0.14))
        kf_loc(rig["root"], f1, (cx, y1, 0.14))
        animate_walk_cycle(rig, f0, f1, stride_frames=16, phase_offset=ph)
        tag = add_floating_tag(f"S1_Tag_{cid}", mats[tag_k], rig["neck"], cam, col, z_offset=0.82, width=0.88, height=0.38)
        animate_tag_bob(tag, f0, f1, base_z=0.82, amp=0.045)
        # Pulse tag scale brighter/bigger in unison right on "glowing price tag"!
        kf_scale(tag, max(f0, f_pulse - 4), (1.0, 1.0, 1.0))
        kf_scale(tag, f_pulse + 3, (1.24, 1.24, 1.24))
        kf_scale(tag, min(f1, f_pulse + 12), (1.0, 1.0, 1.0))
        set_bezier_curves(tag)

    return col, cam


def build_shot2a_mayor_500(sh: dict, beats: dict, mats: dict, fps: int) -> tuple[bpy.types.Collection, bpy.types.Object]:
    col = bpy.data.collections.new("Shot_shot2a_mayor_500")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S2A_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    f_500 = int(round(beats["t_five_hundred_1"] * fps))

    # Grand bright stone City Hall steps + marble columns + clear blue sky!
    add_box("S2A_Plaza", (16.0, 14.0, 0.2), loc=(0.0, -3.5, -0.1), mat=mats["sidewalk"], parent=root, bevel=0.0, collection=col)
    for si in range(5):
        add_box(f"S2A_Step_{si}", (8.0, 0.62, 0.20), loc=(0.0, 0.6 + si * 0.56, 0.10 + si * 0.20), mat=mats["marble_cream"], parent=root, bevel=0.02, collection=col)
    add_box("S2A_Porch", (9.2, 4.0, 1.0), loc=(0.0, 4.9, 0.50), mat=mats["marble_cream"], parent=root, bevel=0.03, collection=col)
    for cx in (-3.2, -1.6, 1.6, 3.2):
        add_cyl(f"S2A_Col_{cx}", radius=0.34, depth=5.4, vertices=16, loc=(cx, 3.6, 3.7), mat=mats["marble_cream"], parent=root, collection=col)
    add_box("S2A_Pediment", (8.8, 2.2, 0.65), loc=(0.0, 3.6, 6.6), mat=mats["marble_cream"], parent=root, bevel=0.04, collection=col)
    add_sunny_sky_clouds(root, mats, col, z_base=8.8)

    cam, tgt = add_camera("Cam_shot2a_mayor_500", (0.55, -2.55, 1.15), (0.0, 0.9, 1.95), lens=38.0, col=col)
    kf_loc(cam, f0, (0.65, -2.65, 1.10))
    kf_loc(cam, f1, (0.35, -3.05, 1.05))
    kf_loc(tgt, f0, (0.0, 1.4, 2.15))
    kf_loc(tgt, f1, (0.0, 0.2, 1.68))
    set_bezier_curves(cam)
    set_bezier_curves(tgt)

    # Stout Mayor in sharp black suit, red tie, glossy black top hat, smug face!
    mayor = build_roblox_character(
        "S2A_Mayor",
        mats,
        col,
        shirt_key="suit_black",
        pants_key="suit_black",
        skin_key="skin_light",
        hair_key=None,
        face_key="face_mayor_smug",
        mayor_outfit=True,
        torso_width=1.18,
        scale=1.06,
    )
    mayor["root"].parent = root
    # Striding pompously down the stone steps with chin tilted smugly up!
    kf_loc(mayor["root"], f0, (0.0, 2.25, 0.80))
    kf_loc(mayor["root"], f1, (0.0, 0.05, 0.02))
    kf_rot(mayor["neck"], f0, (12.0, 0.0, -5.0))
    kf_rot(mayor["neck"], f1, (14.0, 0.0, 4.0))
    animate_walk_cycle(mayor, f0, f1, stride_frames=18, swing_deg=26.0, arm_deg=22.0)
    set_bezier_curves(mayor["root"])
    set_bezier_curves(mayor["neck"])

    # Oversized brightly glowing $500 tag hovering boldly above his tall top hat!
    tag = add_floating_tag("S2A_Tag500", mats["tag_500"], mayor["neck"], cam, col, z_offset=1.18, width=1.18, height=0.49)
    animate_tag_bob(tag, f0, f1, base_z=1.18, amp=0.05)
    # Sparkle glint & pop right on "five hundred"!
    glint = add_box("S2A_Glint", (0.24, 0.04, 0.24), loc=(0.52, -0.05, 0.14), rot=(0.0, math.pi / 4.0, 0.0), mat=mats["gold_sparkle"], parent=tag, bevel=0.01, collection=col)
    glint.visible_shadow = False
    kf_scale(glint, max(f0, f_500 - 3), (0.001, 0.001, 0.001))
    kf_scale(glint, f_500 + 2, (1.35, 1.35, 1.35))
    kf_scale(glint, min(f1, f_500 + 11), (0.001, 0.001, 0.001))
    kf_scale(tag, max(f0, f_500 - 3), (1.0, 1.0, 1.0))
    kf_scale(tag, f_500 + 3, (1.18, 1.18, 1.18))
    kf_scale(tag, min(f1, f_500 + 12), (1.0, 1.0, 1.0))
    set_bezier_curves(glint)
    set_bezier_curves(tag)

    return col, cam


def build_shot2b_barber_2(sh: dict, beats: dict, mats: dict, fps: int) -> tuple[bpy.types.Collection, bpy.types.Object]:
    col = bpy.data.collections.new("Shot_shot2b_barber_2")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S2B_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    f_flip = int(round(beats["t_backflips"] * fps))

    # Sunny sidewalk outside classic red-and-white striped barbershop!
    add_box("S2B_Sidewalk", (18.0, 12.0, 0.16), loc=(0.0, -1.5, -0.08), mat=mats["sidewalk"], parent=root, bevel=0.0, collection=col)
    add_box("S2B_Grass", (24.0, 10.0, 0.14), loc=(0.0, -9.0, -0.10), mat=mats["grass_lush"], parent=root, bevel=0.0, collection=col)
    add_box("S2B_ShopWall", (7.6, 3.6, 4.8), loc=(0.3, 3.6, 2.4), mat=mats["shop_cream"], parent=root, bevel=0.04, collection=col)
    # Red-and-white striped awning!
    for i in range(7):
        add_box(f"S2B_Awn_{i}", (0.86, 1.15, 0.18), loc=(-2.28 + i * 0.86, 1.45, 2.85), rot=(0.28, 0.0, 0.0), mat=mats["apron_red" if i % 2 == 0 else "shirt_white"], parent=root, bevel=0.015, collection=col)
    add_box("S2B_ShopWin", (3.2, 0.08, 1.65), loc=(0.5, 1.78, 1.55), mat=mats["glass_sky"], parent=root, bevel=0.02, collection=col)
    # Spinning iconic barber pole!
    pole = add_empty("S2B_BarberPole", loc=(-1.75, 1.62, 1.75), parent=root, collection=col)
    add_cyl("S2B_PoleBase", radius=0.14, depth=1.1, vertices=14, loc=(0.0, 0.0, 0.0), mat=mats["shirt_white"], parent=pole, collection=col)
    for si in range(4):
        add_box(f"S2B_PoleStr_{si}", (0.30, 0.12, 0.12), loc=(0.0, 0.0, -0.36 + si * 0.24), rot=(0.35, 0.35, si * 0.8), mat=mats["apron_red" if si % 2 == 0 else "shop_blue"], parent=pole, bevel=0.01, collection=col)
    kf_rot(pole, f0, (0.0, 0.0, 0.0))
    kf_rot(pole, f1, (0.0, 0.0, 540.0))

    cam, tgt = add_camera("Cam_shot2b_barber_2", (-0.15, -5.55, 1.62), (0.0, -0.2, 1.68), lens=34.0, col=col)

    # Barber (center-right) performing crisp stiff hilarious 360° airborne Roblox backflip synced to "backflips"!
    barber = build_roblox_character(
        "S2B_Barber",
        mats,
        col,
        shirt_key="shirt_white",
        pants_key="pants_dgray",
        hair_key="hair_brown",
        skin_key="skin_warm",
        face_key="face_barber_dizzy",
        barber_outfit=True,
    )
    barber["root"].parent = root
    barber["root"].location = (0.62, -0.35, 0.0)

    # Snappy Moon-Animator airborne backflip: rotate around HIPS (center of mass!) while jumping high above sidewalk!
    f_crouch = max(f0 + 4, f_flip - 18)
    f_launch = f_crouch + 5
    f_apex = f_launch + 7
    f_land = f_apex + 7
    f_settle = min(f1, f_land + 5)

    kf_loc(barber["root"], f0, (0.62, -0.35, 0.0))
    kf_rot(barber["hips"], f0, (0.0, 0.0, 0.0))
    kf_loc(barber["root"], f_crouch, (0.62, -0.35, -0.10))
    kf_rot(barber["hips"], f_crouch, (18.0, 0.0, 0.0))
    kf_loc(barber["root"], f_launch, (0.62, -0.35, 0.65))
    kf_rot(barber["hips"], f_launch, (-95.0, 0.0, 0.0))
    kf_loc(barber["root"], f_apex, (0.62, -0.35, 1.25))
    kf_rot(barber["hips"], f_apex, (-205.0, 0.0, 0.0))
    kf_loc(barber["root"], f_land, (0.62, -0.35, 0.0))
    kf_rot(barber["hips"], f_land, (-360.0, 0.0, 0.0))
    kf_loc(barber["root"], f_land + 2, (0.62, -0.35, -0.08))
    kf_loc(barber["root"], f_settle, (0.62, -0.35, 0.0))
    # Stiff comical outstretched arms during backflip! (-X swings forward/up!)
    kf_rot(barber["arm_L"], f_crouch, (45.0, 0.0, 22.0))
    kf_rot(barber["arm_R"], f_crouch, (45.0, 0.0, -22.0))
    kf_rot(barber["arm_L"], f_apex, (-148.0, 0.0, 32.0))
    kf_rot(barber["arm_R"], f_apex, (-148.0, 0.0, -32.0))
    kf_rot(barber["arm_L"], f_settle, (-15.0, 0.0, 12.0))
    kf_rot(barber["arm_R"], f_settle, (-15.0, 0.0, -12.0))
    for k in ("root", "hips", "arm_L", "arm_R"):
        set_bezier_curves(barber[k])

    # Keep $2 tag hovering cleanly upright above Barber's airborne jump space!
    tag_anchor = add_empty("S2B_TagAnchor", loc=(0.62, -0.35, 2.38), parent=root, collection=col)
    kf_loc(tag_anchor, f0, (0.62, -0.35, 2.38))
    kf_loc(tag_anchor, f_apex, (0.62, -0.35, 3.05))
    kf_loc(tag_anchor, f_land, (0.62, -0.35, 2.38))
    set_bezier_curves(tag_anchor)
    tag2 = add_floating_tag("S2B_Tag2", mats["tag_2"], tag_anchor, cam, col, z_offset=0.0, width=0.84, height=0.39)
    animate_tag_bob(tag2, f0, f1, base_z=0.0, amp=0.04)

    # Two small blocky kids on left laughing hard & waving crisp green $1 bills!
    for ki, (kx, ky, sh_k, hr_k, rz) in enumerate([(-1.05, -0.55, "shirt_yellow", "hair_blonde", 26.0), (-0.42, -0.05, "shirt_coral", "hair_charcoal", 36.0)]):
        kid = build_roblox_character(f"S2B_Kid_{ki}", mats, col, shirt_key=sh_k, pants_key="jeans_blue", hair_key=hr_k, face_key="face_laugh", scale=0.68)
        kid["root"].parent = root
        kid["root"].location = (kx, ky, 0.0)
        kid["root"].rotation_euler = (0.0, 0.0, math.radians(rz))
        # Attach $1 bill in raised waving right hand!
        bill = build_dollar_bill_card(f"S2B_KidBill_{ki}", mats, col, size=(0.34, 0.17))
        bill.parent = kid["arm_R"]
        bill.location = (0.0, -0.14, -0.58)
        bill.rotation_euler = (math.radians(85.0), 0.0, 0.0)
        for f in range(f0, f1 + 6, 6):
            ph = ((f - f0) / 12.0 + ki * 0.5) * 2.0 * math.pi
            kf_loc(kid["root"], f, (kx, ky, abs(math.sin(ph)) * 0.14))
            kf_rot(kid["arm_R"], f, (-148.0 - 20.0 * math.sin(ph), 0.0, -14.0))
            kf_rot(kid["arm_L"], f, (-25.0 * math.cos(ph), 0.0, 18.0))
        for k in ("root", "arm_R", "arm_L"):
            set_bezier_curves(kid[k])

    return col, cam


def build_shot3_stuck_1(sh: dict, beats: dict, mats: dict, fps: int) -> tuple[bpy.types.Collection, bpy.types.Object]:
    col = bpy.data.collections.new("Shot_shot3_stuck_1")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S3_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    f_dollar = int(round(beats["t_one_dollar"] * fps))

    # Sunny town sidewalk + colorful storefronts behind
    add_box("S3_Sidewalk", (20.0, 14.0, 0.16), loc=(0.0, 0.0, -0.08), mat=mats["sidewalk"], parent=root, bevel=0.0, collection=col)
    add_box("S3_Road", (20.0, 8.0, 0.14), loc=(0.0, 9.0, -0.12), mat=mats["asphalt"], parent=root, bevel=0.0, collection=col)
    for i, (sx, cm) in enumerate([(-4.5, "shop_teal"), (0.0, "shop_cream"), (4.5, "shop_mustard")]):
        add_box(f"S3_BgShop_{i}", (4.0, 3.0, 4.8), loc=(sx, 12.5, 2.4), mat=mats[cm], parent=root, bevel=0.05, collection=col)
    add_sunny_tree("S3_TrL", (-3.2, 5.2, 0.0), 0.9, mats, root, col)
    add_sunny_tree("S3_TrR", (3.4, 5.8, 0.0), 0.95, mats, root, col)
    add_sunny_sky_clouds(root, mats, col, z_base=7.8)

    # Fast snap-zoom from medium-wide onto medium close-up keeping pointing townspeople clearly visible!
    cam, tgt = add_camera("Cam_shot3_stuck_1", (0.0, -5.2, 1.50), (0.0, 0.0, 1.58), lens=30.0, col=col)
    kf_loc(cam, f0, (0.0, -5.2, 1.50))
    kf_loc(cam, f0 + 18, (0.0, -3.75, 1.56))
    kf_loc(cam, f1, (0.0, -3.45, 1.58))
    cam.data.lens = 30.0
    cam.data.keyframe_insert(data_path="lens", frame=f0)
    cam.data.lens = 36.0
    cam.data.keyframe_insert(data_path="lens", frame=f0 + 20)
    cam.data.lens = 38.0
    cam.data.keyframe_insert(data_path="lens", frame=f1)
    set_bezier_curves(cam)

    # SHARED PROTAGONIST (NARRATOR): deadpan stare, hands tucked toward hoodie pockets!
    narr = build_roblox_character(
        "S3_Narrator",
        mats,
        col,
        shirt_key="hoodie_slate",
        pants_key="pants_dgray",
        hair_key="hair_charcoal",
        skin_key="skin_warm",
        face_key="face_deadpan",
        boots=True,
        hoodie=True,
    )
    narr["root"].parent = root
    narr["arm_L"].rotation_euler = (math.radians(-16.0), 0.0, math.radians(-12.0))
    narr["arm_R"].rotation_euler = (math.radians(-16.0), 0.0, math.radians(12.0))

    # Tiny dim washed-out olive-gray $1 tag that sputters & flickers weakly on "one dollar"!
    tag_dim = add_floating_tag("S3_Tag1Dim", mats["tag_1_dim"], narr["neck"], cam, col, z_offset=0.80, width=0.62, height=0.30)
    tag_flk = add_floating_tag("S3_Tag1Flk", mats["tag_1_flicker"], narr["neck"], cam, col, z_offset=0.80, width=0.62, height=0.30)
    animate_tag_bob(tag_dim, f0, f1, base_z=0.80, amp=0.025)
    animate_tag_bob(tag_flk, f0, f1, base_z=0.80, amp=0.025)
    flk_frames = {f_dollar - 4, f_dollar - 3, f_dollar, f_dollar + 1, f_dollar + 5, f_dollar + 6, f_dollar + 12}
    for f in range(f0, f1 + 1):
        is_flk = f in flk_frames
        kf_hide(tag_dim.children[0], f, is_flk)
        kf_hide(tag_flk.children[0], f, not is_flk)

    # Laughing townspeople framed cleanly left & right pointing directly at Narrator's $1 tag!
    mockers = [
        ("M1", -1.16, 0.35, 52.0, "shirt_orange", "hair_blonde", "tag_45"),
        ("M2", 1.16, 0.35, -52.0, "shirt_purple", "hair_brown", "tag_75"),
    ]
    for mid, mx, my, rz, sh_k, hr_k, tk in mockers:
        m = build_roblox_character(f"S3_{mid}", mats, col, shirt_key=sh_k, pants_key="jeans_blue", hair_key=hr_k, face_key="face_laugh")
        m["root"].parent = root
        m["root"].location = (mx, my, 0.0)
        m["root"].rotation_euler = (0.0, 0.0, math.radians(rz))
        # Raise pointing arm FORWARD (-X!) directly up at Narrator's $1 tag!
        pt_arm = m["arm_R"] if mx < 0 else m["arm_L"]
        for f in range(f0, f1 + 6, 6):
            bob = math.sin((f - f0) * 0.5)
            kf_rot(pt_arm, f, (-112.0 - 8.0 * bob, 0.0, -14.0 if mx < 0 else 14.0))
            kf_rot(m["neck"], f, (10.0 + 4.0 * bob, 0.0, -10.0 if mx < 0 else 10.0))
            kf_loc(m["hips"], f, (0.0, 0.0, 0.72 + abs(bob) * 0.04))
        for k in (pt_arm, m["neck"], m["hips"]):
            set_bezier_curves(k)
        mt = add_floating_tag(f"S3_Tag_{mid}", mats[tk], m["neck"], cam, col, z_offset=0.80, width=0.76, height=0.33)
        animate_tag_bob(mt, f0, f1, base_z=0.80, amp=0.04)

    return col, cam


def build_shot4a_mowing(sh: dict, beats: dict, mats: dict, fps: int) -> tuple[bpy.types.Collection, bpy.types.Object]:
    col = bpy.data.collections.new("Shot_shot4a_mowing")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S4A_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]

    # Absurdly huge striped suburban lawn + crisp white picket fence + distant suburban house!
    for i in range(-8, 9):
        add_box(f"S4A_Stripe_{i}", (1.8, 18.0, 0.14), loc=(i * 1.8, 2.0, -0.07), mat=mats["grass_lush" if i % 2 == 0 else "grass_stripe"], parent=root, bevel=0.0, collection=col)
    for fi in range(-12, 13):
        add_box(f"S4A_Picket_{fi}", (0.14, 0.06, 1.05), loc=(fi * 0.9, 6.2, 0.52), mat=mats["wood_fence"], parent=root, bevel=0.01, collection=col)
    add_box("S4A_FenceRail", (24.0, 0.08, 0.09), loc=(0.0, 6.15, 0.72), mat=mats["wood_fence"], parent=root, bevel=0.01, collection=col)
    add_box("S4A_BgHouse", (7.5, 4.5, 4.2), loc=(1.5, 11.5, 2.1), mat=mats["shop_cream"], parent=root, bevel=0.05, collection=col)
    add_sunny_tree("S4A_Tr1", (-4.8, 8.8, 0.0), 1.1, mats, root, col)
    add_sunny_tree("S4A_Tr2", (6.5, 8.4, 0.0), 1.0, mats, root, col)
    add_sunny_sky_clouds(root, mats, col, z_base=8.2)

    # Narrator pushing chunky red lawnmower left -> right (+X)!
    mover = add_empty("S4A_Mover", loc=(-2.2, 0.0, 0.0), parent=root, collection=col)
    kf_loc(mover, f0, (-2.2, 0.0, 0.0))
    kf_loc(mover, f1, (2.4, 0.0, 0.0))

    narr = build_roblox_character("S4A_Narrator", mats, col, boots=True, hoodie=True, face_key="face_deadpan")
    narr["root"].parent = mover
    narr["root"].rotation_euler = (0.0, 0.0, math.radians(90.0))  # facing +X!
    animate_walk_cycle(narr, f0, f1, stride_frames=14, swing_deg=32.0, arms=False)
    # Leaning FORWARD (+X on torso) with arms reaching FORWARD (-X!) gripping the red mower handle!
    narr["torso"].rotation_euler = (math.radians(14.0), 0.0, 0.0)
    narr["arm_L"].rotation_euler = (math.radians(-56.0), 0.0, 0.0)
    narr["arm_R"].rotation_euler = (math.radians(-56.0), 0.0, 0.0)

    mower = build_red_lawnmower("S4A_Mower", mats, col, scale=1.0)
    mower.parent = mover
    mower.location = (1.35, 0.0, 0.0)
    mower.rotation_euler = (0.0, 0.0, math.radians(90.0))

    cam, tgt = add_camera("Cam_shot4a_mowing", (-1.5, -5.6, 1.55), (-1.4, 0.0, 1.25), lens=34.0, col=col)
    kf_loc(cam, f0, (-1.5, -5.6, 1.55))
    kf_loc(cam, f1, (3.1, -5.6, 1.55))
    kf_loc(tgt, f0, (-1.5, 0.0, 1.25))
    kf_loc(tgt, f1, (3.1, 0.0, 1.25))

    tag = add_floating_tag("S4A_Tag1", mats["tag_1_dim"], narr["neck"], cam, col, z_offset=0.80, width=0.64, height=0.30)
    animate_tag_bob(tag, f0, f1, base_z=0.80, amp=0.03)

    # Single green $1 bill floats up and zips cleanly into hoodie pocket!
    bill = build_dollar_bill_card("S4A_Bill", mats, col, size=(0.44, 0.22))
    bill.parent = mover
    f_mid = (f0 + f1) // 2
    kf_loc(bill, f0, (1.15, -0.45, 1.65))
    kf_loc(bill, f_mid, (0.55, -0.40, 1.25))
    kf_loc(bill, f1 - 5, (0.12, -0.25, 0.88))
    kf_scale(bill, f0, (1.1, 1.1, 1.1))
    kf_scale(bill, f_mid, (1.2, 1.2, 1.2))
    kf_scale(bill, f1 - 4, (0.05, 0.05, 0.05))
    set_bezier_curves(bill)

    return col, cam


def build_shot4b_bricks(sh: dict, beats: dict, mats: dict, fps: int) -> tuple[bpy.types.Collection, bpy.types.Object]:
    col = bpy.data.collections.new("Shot_shot4b_bricks")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S4B_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]

    # Sunny construction site: concrete pad, stacked cinder wall, orange cones!
    add_box("S4B_Ground", (22.0, 16.0, 0.16), loc=(0.0, 1.0, -0.08), mat=mats["sidewalk"], parent=root, bevel=0.0, collection=col)
    add_box("S4B_Wall", (9.0, 0.8, 3.6), loc=(0.5, 4.8, 1.8), mat=mats["asphalt"], parent=root, bevel=0.04, collection=col)
    for ci, cx in enumerate([-2.6, 2.5]):
        add_cyl(f"S4B_Cone_{ci}", radius=0.22, depth=0.62, vertices=10, loc=(cx, 2.2, 0.31), mat=mats["cone_orange"], parent=root, collection=col)
    add_sunny_sky_clouds(root, mats, col, z_base=8.0)

    mover = add_empty("S4B_Mover", loc=(-1.3, 0.0, 0.0), parent=root, collection=col)
    kf_loc(mover, f0, (-1.3, 0.0, 0.0))
    kf_loc(mover, f1, (1.2, 0.0, 0.0))

    narr = build_roblox_character("S4B_Narrator", mats, col, boots=True, hoodie=True, face_key="face_deadpan")
    narr["root"].parent = mover
    narr["root"].rotation_euler = (0.0, 0.0, math.radians(65.0))
    narr["arm_L"].rotation_euler = (math.radians(-78.0), 0.0, math.radians(-18.0))
    narr["arm_R"].rotation_euler = (math.radians(-78.0), 0.0, math.radians(18.0))
    animate_walk_cycle(narr, f0, f1, stride_frames=12, swing_deg=26.0, arms=False)

    # Tall, wobbling tower of terracotta-red bricks stacked higher than Narrator's eyes!
    stack = add_empty("S4B_BrickTower", loc=(0.0, -0.48, 0.92), parent=narr["root"], collection=col)
    for bi in range(11):
        jx = (0.03 if bi % 2 == 0 else -0.03) * (bi / 10.0)
        add_box(f"S4B_Br_{bi}", (0.46, 0.24, 0.115), loc=(jx, 0.0, bi * 0.118), rot=(0.0, 0.0, 0.06 if bi % 2 == 0 else -0.05), mat=mats["brick_terra"], parent=stack, bevel=0.012, collection=col)
    for f in range(f0, f1 + 4, 4):
        wob = math.sin((f - f0) * 0.65) * 9.5
        kf_rot(stack, f, (0.0, wob, 0.0))
    set_bezier_curves(stack)

    cam, tgt = add_camera("Cam_shot4b_bricks", (-0.8, -4.4, 1.05), (0.0, 0.0, 1.48), lens=36.0, col=col)
    kf_loc(cam, f0, (-1.0, -4.4, 1.05))
    kf_loc(cam, f1, (0.9, -4.4, 1.05))
    kf_loc(tgt, f0, (-1.1, 0.0, 1.48))
    kf_loc(tgt, f1, (1.0, 0.0, 1.48))

    tag = add_floating_tag("S4B_Tag1", mats["tag_1_dim"], narr["neck"], cam, col, z_offset=0.82, width=0.64, height=0.30)
    animate_tag_bob(tag, f0, f1, base_z=0.82, amp=0.03)

    bill = build_dollar_bill_card("S4B_Bill", mats, col, size=(0.44, 0.22))
    bill.parent = mover
    kf_loc(bill, f0, (1.05, -0.65, 1.80))
    kf_loc(bill, f1 - 4, (0.10, -0.25, 0.90))
    kf_scale(bill, f0, (1.15, 1.15, 1.15))
    kf_scale(bill, f1 - 3, (0.05, 0.05, 0.05))
    set_bezier_curves(bill)

    return col, cam


def build_shot4c_dogs(sh: dict, beats: dict, mats: dict, fps: int) -> tuple[bpy.types.Collection, bpy.types.Object]:
    col = bpy.data.collections.new("Shot_shot4c_dogs")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S4C_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]

    # Sunny street + sidewalk + passing trees & fences!
    add_box("S4C_Sidewalk", (30.0, 10.0, 0.16), loc=(2.0, 0.0, -0.08), mat=mats["sidewalk"], parent=root, bevel=0.0, collection=col)
    add_box("S4C_Grass", (30.0, 12.0, 0.14), loc=(2.0, 8.5, -0.10), mat=mats["grass_lush"], parent=root, bevel=0.0, collection=col)
    for tx in (-5.0, -1.0, 3.0, 7.0, 11.0):
        add_sunny_tree(f"S4C_Tr_{tx}", (tx, 5.2, 0.0), 0.95, mats, root, col)
    add_sunny_sky_clouds(root, mats, col, z_base=8.2)

    # Dynamic fast drag along +X!
    mover = add_empty("S4C_Mover", loc=(-3.0, 0.0, 0.0), parent=root, collection=col)
    kf_loc(mover, f0, (-3.0, 0.0, 0.0))
    kf_loc(mover, f1, (4.8, 0.0, 0.0))

    # Narrator leaning FAR BACKWARD (-26° around X!), heels skidding ahead, arms stretched FORWARD (-82°!) gripping leashes!
    narr = build_roblox_character("S4C_Narrator", mats, col, boots=True, hoodie=True, face_key="face_deadpan")
    narr["root"].parent = mover
    narr["root"].location = (-0.82, 0.0, 0.0)
    narr["root"].rotation_euler = (0.0, 0.0, math.radians(90.0))
    narr["hips"].rotation_euler = (math.radians(-26.0), 0.0, 0.0)   # leaning far backward!
    narr["leg_L"].rotation_euler = (math.radians(-18.0), 0.0, 0.0)  # heels skidding forward!
    narr["leg_R"].rotation_euler = (math.radians(-12.0), 0.0, 0.0)
    narr["arm_L"].rotation_euler = (math.radians(-84.0), 0.0, 0.0)  # arms stretched forward!
    narr["arm_R"].rotation_euler = (math.radians(-84.0), 0.0, 0.0)

    # SIX tiny varied-color chaotic blocky dogs pulling rapidly on taut leashes!
    dog_specs = [
        ("D1", 0.85, -0.58, "dog_gold", 0.0),
        ("D2", 1.32, -0.28, "dog_brown", 1.1),
        ("D3", 1.02, 0.05, "dog_white", 2.2),
        ("D4", 1.48, 0.30, "dog_spot", 0.7),
        ("D5", 0.92, 0.56, "dog_black", 3.1),
        ("D6", 1.38, -0.02, "dog_tan", 1.8),
    ]
    hand_pos = Vector((-0.26, 0.0, 1.05))
    for did, dx, dy, dmat, ph in dog_specs:
        dog = build_tiny_blocky_dog(f"S4C_{did}", mats[dmat], mats, col)
        dog["root"].parent = mover
        dog["root"].location = (dx, dy, 0.0)
        dog["root"].rotation_euler = (0.0, 0.0, math.radians(90.0))
        # Bounding energetic hops + rapid wagging tail!
        for f in range(f0, f1 + 4, 4):
            t_p = (f - f0) * 0.85 + ph
            kf_loc(dog["root"], f, (dx + 0.08 * math.sin(t_p), dy, abs(math.sin(t_p)) * 0.14))
            kf_rot(dog["tail"], f, (0.0, 0.0, 32.0 * math.sin(t_p * 2.0)))
        set_bezier_curves(dog["root"])
        set_bezier_curves(dog["tail"])

        # Taut red leash bar connecting Narrator's hands to dog collar!
        dog_neck = Vector((dx - 0.14, dy, 0.32))
        diff = dog_neck - hand_pos
        mid = (hand_pos + dog_neck) * 0.5
        leash = add_cyl(f"S4C_Leash_{did}", radius=0.012, depth=diff.length, vertices=6, loc=tuple(mid), mat=mats["tie_red"], parent=mover, collection=col)
        leash.rotation_euler = diff.to_track_quat("Z", "Y").to_euler()

    cam, tgt = add_camera("Cam_shot4c_dogs", (-2.95, -6.5, 1.42), (-2.95, 0.0, 1.04), lens=31.0, col=col)
    kf_loc(cam, f0, (-2.95, -6.5, 1.42))
    kf_loc(cam, f1, (4.85, -6.5, 1.42))
    kf_loc(tgt, f0, (-2.95, 0.0, 1.04))
    kf_loc(tgt, f1, (4.85, 0.0, 1.04))

    tag = add_floating_tag("S4C_Tag1", mats["tag_1_dim"], narr["neck"], cam, col, z_offset=0.82, width=0.64, height=0.30)
    animate_tag_bob(tag, f0, f1, base_z=0.82, amp=0.03)

    bill = build_dollar_bill_card("S4C_Bill", mats, col, size=(0.44, 0.22))
    bill.parent = mover
    kf_loc(bill, f0, (1.2, -0.5, 1.6))
    kf_loc(bill, f1 - 4, (-0.75, -0.2, 0.9))
    kf_scale(bill, f0, (1.15, 1.15, 1.15))
    kf_scale(bill, f1 - 3, (0.05, 0.05, 0.05))
    set_bezier_curves(bill)

    return col, cam


def build_shot5_mason_jar(sh: dict, beats: dict, mats: dict, fps: int) -> tuple[bpy.types.Collection, bpy.types.Object]:
    col = bpy.data.collections.new("Shot_shot5_mason_jar")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S5_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    f_498 = int(round(beats["t_498"] * fps))
    f_499 = int(round(beats["t_499"] * fps))
    f_500 = int(round(beats["t_five_hundred_2"] * fps))

    # Warm sunlit bedroom desk + cozy bedroom wall & sunlit window behind!
    add_box("S5_Desk", (4.8, 2.8, 0.14), loc=(0.0, 0.2, -0.07), mat=mats["wood_desk"], parent=root, bevel=0.02, collection=col)
    add_box("S5_Wall", (7.0, 0.2, 5.0), loc=(0.0, 1.9, 2.0), mat=mats["shop_cream"], parent=root, bevel=0.0, collection=col)
    add_box("S5_WinFrame", (2.2, 0.12, 2.0), loc=(0.9, 1.76, 1.65), mat=mats["wood_fence"], parent=root, bevel=0.02, collection=col)
    add_box("S5_WinGlass", (1.9, 0.08, 1.7), loc=(0.9, 1.72, 1.65), mat=mats["glass_sky"], parent=root, bevel=0.01, collection=col)

    # Clear blocky-faceted glass mason jar stuffed tightly with crumpled green $1 bills!
    jar_root = add_empty("S5_Jar", loc=(0.0, 0.0, 0.0), parent=root, collection=col)
    # Tight core of 32 crumpled green $1 bills inside jar
    for bi in range(32):
        ang = bi * 1.17
        rad = 0.03 + (bi % 4) * 0.042
        bz = 0.07 + (bi / 32.0) * 0.56
        add_box(
            f"S5_Crumple_{bi}",
            (0.24, 0.13, 0.045),
            loc=(rad * math.cos(ang), rad * math.sin(ang), bz),
            rot=(0.35 * math.sin(bi), 0.42 * math.cos(bi), ang),
            mat=mats.get("dollar_bill", mats["bill_green"]) if bi % 2 == 0 else mats["bill_green"],
            parent=jar_root,
            bevel=0.008,
            collection=col,
        )
    # 10-sided blocky-faceted clear glass jar shell + silver screw-neck rim!
    jar_glass = add_cyl("S5_JarBody", radius=0.31, depth=0.68, vertices=10, loc=(0.0, 0.0, 0.34), mat=mats["mason_glass"], parent=jar_root, collection=col)
    jar_glass.visible_shadow = False
    add_cyl("S5_JarNeck", radius=0.23, depth=0.10, vertices=12, loc=(0.0, 0.0, 0.72), mat=mats["metal_chrome"], parent=jar_root, collection=col)

    # Narrator's blocky wrist & hand (slate-blue hoodie cuff!) dropping two final $1 bills into open top!
    hand = add_empty("S5_HandRoot", loc=(0.78, -0.05, 1.38), rot=(0.0, math.radians(-22.0), 0.0), parent=root, collection=col)
    add_box("S5_Sleeve", (0.48, 0.24, 0.24), loc=(0.38, 0.0, 0.04), mat=mats["hoodie_slate"], parent=hand, bevel=0.025, collection=col)
    add_box("S5_Hand", (0.22, 0.20, 0.20), loc=(0.06, 0.0, 0.0), mat=mats["skin_warm"], parent=hand, bevel=0.025, collection=col)

    # Hand dips twice cleanly to release Bill 1 (for $499) and Bill 2 (for $500!)
    kf_loc(hand, f0, (0.75, -0.05, 1.32))
    kf_loc(hand, f_499 - 6, (0.26, -0.05, 1.15))
    kf_loc(hand, f_499 + 4, (0.58, -0.05, 1.30))
    kf_loc(hand, f_500 - 6, (0.24, -0.05, 1.12))
    kf_loc(hand, f_500 + 8, (0.85, -0.05, 1.38))
    set_bezier_curves(hand)

    for b_idx, f_drop in enumerate([f_499, f_500]):
        b = build_dollar_bill_card(f"S5_DropBill_{b_idx}", mats, col, size=(0.30, 0.15))
        b.parent = root
        kf_loc(b, max(f0, f_drop - 10), (0.14, -0.04, 1.08))
        kf_rot(b, max(f0, f_drop - 10), (15.0, 12.0, 20.0 * b_idx))
        kf_loc(b, f_drop, (0.0, 0.0, 0.66))
        kf_rot(b, f_drop, (45.0, -20.0, 50.0))
        kf_hide(b, f0, True)
        kf_hide(b, max(f0, f_drop - 10), False)
        set_bezier_curves(b)

    cam, tgt = add_camera("Cam_shot5_mason_jar", (0.0, -2.55, 0.96), (0.0, 0.0, 0.68), lens=36.0, col=col)
    kf_loc(cam, f0, (0.0, -2.65, 0.98))
    kf_loc(cam, f1, (0.0, -2.25, 0.90))
    set_bezier_curves(cam)

    # Crisp glowing digital counter floating cleanly inside 9:16 safe zone above the jar's rim: $498 -> $499 -> $500!
    c498 = add_floating_tag("S5_Cnt498", mats["jar_498"], jar_root, cam, col, z_offset=1.10, width=0.68, height=0.29)
    c499 = add_floating_tag("S5_Cnt499", mats["jar_499"], jar_root, cam, col, z_offset=1.10, width=0.70, height=0.30)
    c500 = add_floating_tag("S5_Cnt500", mats["jar_500"], jar_root, cam, col, z_offset=1.12, width=0.78, height=0.31)

    for f in range(f0, f1 + 1):
        kf_hide(c498.children[0], f, not (f < f_499))
        kf_hide(c499.children[0], f, not (f_499 <= f < f_500))
        kf_hide(c500.children[0], f, not (f >= f_500))

    # Pop punch on $500 hit!
    kf_scale(c500, max(f0, f_500 - 1), (0.75, 0.75, 0.75))
    kf_scale(c500, f_500 + 4, (1.22, 1.22, 1.22))
    kf_scale(c500, min(f1, f_500 + 10), (1.06, 1.06, 1.06))
    set_bezier_curves(c500)

    return col, cam


def build_shot6a_city_hall_doors(sh: dict, beats: dict, mats: dict, fps: int) -> tuple[bpy.types.Collection, bpy.types.Object]:
    col = bpy.data.collections.new("Shot_shot6a_city_hall_doors")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S6A_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    f_open = max(f0 + 4, min(f1 - 8, int(round(beats["t_city_hall"] * fps)) - 4))

    # Grand sunlit City Hall foyer: polished marble floor, towering columns, giant double mahogany doors!
    add_box("S6A_Floor", (14.0, 20.0, 0.16), loc=(0.0, 5.0, -0.08), mat=mats["marble_cream"], parent=root, bevel=0.0, collection=col)
    add_box("S6A_WallL", (3.6, 0.6, 5.6), loc=(-3.2, 0.0, 2.8), mat=mats["marble_cream"], parent=root, bevel=0.04, collection=col)
    add_box("S6A_WallR", (3.6, 0.6, 5.6), loc=(3.2, 0.0, 2.8), mat=mats["marble_cream"], parent=root, bevel=0.04, collection=col)
    add_box("S6A_Header", (10.0, 0.8, 1.6), loc=(0.0, 0.0, 4.9), mat=mats["marble_cream"], parent=root, bevel=0.04, collection=col)
    add_box("S6A_BackWall", (14.0, 0.5, 6.2), loc=(0.0, 12.0, 3.1), mat=mats["marble_cream"], parent=root, bevel=0.0, collection=col)
    for cy in (3.5, 7.0, 10.2):
        for cx in (-3.2, 3.2):
            add_cyl(f"S6A_Col_{cx}_{cy}", radius=0.38, depth=5.8, vertices=16, loc=(cx, cy, 2.9), mat=mats["marble_cream"], parent=root, collection=col)
    # Distant mahogany mayor desk visible straight through the opening doors!
    add_box("S6A_FarDesk", (3.0, 1.2, 0.95), loc=(0.0, 8.8, 0.48), mat=mats["mahogany"], parent=root, bevel=0.04, collection=col)

    # Towering double mahogany doors swinging dramatically wide open!
    door_L = add_empty("S6A_DoorL", loc=(-1.38, 0.0, 0.0), parent=root, collection=col)
    add_box("S6A_LeafL", (1.36, 0.16, 4.05), loc=(0.68, 0.0, 2.02), mat=mats["mahogany"], parent=door_L, bevel=0.025, collection=col)
    add_box("S6A_KnobL", (0.10, 0.24, 0.34), loc=(1.18, 0.0, 1.75), mat=mats["brass_gold"], parent=door_L, bevel=0.02, collection=col)

    door_R = add_empty("S6A_DoorR", loc=(1.38, 0.0, 0.0), parent=root, collection=col)
    add_box("S6A_LeafR", (1.36, 0.16, 4.05), loc=(-0.68, 0.0, 2.02), mat=mats["mahogany"], parent=door_R, bevel=0.025, collection=col)
    add_box("S6A_KnobR", (0.10, 0.24, 0.34), loc=(-1.18, 0.0, 1.75), mat=mats["brass_gold"], parent=door_R, bevel=0.02, collection=col)

    kf_rot(door_L, f0, (0.0, 0.0, 0.0))
    kf_rot(door_L, f_open + 10, (0.0, 0.0, 88.0))
    kf_rot(door_R, f0, (0.0, 0.0, 0.0))
    kf_rot(door_R, f_open + 10, (0.0, 0.0, -88.0))
    set_bezier_curves(door_L)
    set_bezier_curves(door_R)

    # Warm golden sunlight spot flooding through open City Hall doors!
    gl = bpy.data.lights.new("S6A_GoldenShaft", type="AREA")
    gl.energy = 850.0
    gl.color = hex_to_rgba("#FFE29A")[:3]
    gl.size = 3.5
    glo = bpy.data.objects.new("S6A_GoldenShaft", gl)
    glo.location = (0.0, 6.5, 4.8)
    glo.rotation_euler = (math.radians(24.0), 0.0, 0.0)
    col.objects.link(glo)

    # Heroic low-angle tracking shot gliding straight through the booming double doors!
    cam, tgt = add_camera("Cam_shot6a_city_hall_doors", (0.0, -4.6, 1.05), (0.0, 5.5, 1.95), lens=28.0, col=col)
    kf_loc(cam, f0, (0.0, -4.6, 1.05))
    kf_loc(cam, f1, (0.0, 1.8, 1.25))
    set_bezier_curves(cam)

    # Narrator striding boldly into City Hall carrying the thick cash brick!
    narr = build_roblox_character("S6A_Narrator", mats, col, boots=True, hoodie=True, face_key="face_deadpan")
    narr["root"].parent = root
    narr["root"].rotation_euler = (0.0, 0.0, math.radians(180.0))  # walking toward +Y!
    kf_loc(narr["root"], f0, (0.0, -1.6, 0.0))
    kf_loc(narr["root"], f1, (0.0, 3.8, 0.0))
    animate_walk_cycle(narr, f0, f1, stride_frames=14, swing_deg=34.0)
    brick = build_cash_brick("S6A_Brick", mats, col)
    brick.parent = narr["arm_R"]
    brick.location = (0.0, -0.10, -0.62)

    return col, cam


def build_shot6b_desk_slam(sh: dict, beats: dict, mats: dict, fps: int) -> tuple[bpy.types.Collection, bpy.types.Object]:
    col = bpy.data.collections.new("Shot_shot6b_desk_slam")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S6B_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    f_slap = max(f0 + 6, min(f1 - 8, int(round(beats["t_slapped"] * fps))))

    # Grand sunlit City Hall office interior + oversized polished mahogany desk!
    add_box("S6B_Floor", (12.0, 12.0, 0.16), loc=(0.0, 1.0, -0.08), mat=mats["marble_cream"], parent=root, bevel=0.0, collection=col)
    add_box("S6B_BackWall", (12.0, 0.4, 6.0), loc=(0.0, 5.2, 3.0), mat=mats["marble_cream"], parent=root, bevel=0.0, collection=col)
    add_box("S6B_WinTall", (2.6, 0.14, 3.8), loc=(0.0, 4.95, 2.5), mat=mats["glass_sky"], parent=root, bevel=0.03, collection=col)
    for cx in (-2.5, 2.5):
        add_cyl(f"S6B_Col_{cx}", radius=0.35, depth=5.6, vertices=16, loc=(cx, 4.4, 2.8), mat=mats["marble_cream"], parent=root, collection=col)

    # Oversized polished mahogany desk + brass nameplate!
    add_box("S6B_DeskBody", (2.8, 1.25, 0.92), loc=(0.0, 0.95, 0.46), mat=mats["mahogany"], parent=root, bevel=0.035, collection=col)
    add_box("S6B_DeskTop", (3.0, 1.42, 0.08), loc=(0.0, 0.95, 0.96), mat=mats["mahogany_dark"], parent=root, bevel=0.02, collection=col)
    add_box("S6B_Nameplate", (0.52, 0.10, 0.12), loc=(-0.72, 0.48, 1.06), rot=(0.0, 0.0, 0.2), mat=mats["brass_gold"], parent=root, bevel=0.01, collection=col)

    # Warm sunlit office area fill
    ol = bpy.data.lights.new("S6B_OfficeLight", type="AREA")
    ol.energy = 680.0
    ol.color = hex_to_rgba("#FFF2D4")[:3]
    ol.size = 3.2
    olo = bpy.data.objects.new("S6B_OfficeLight", ol)
    olo.location = (0.0, 1.0, 3.8)
    col.objects.link(olo)

    # Dynamic OTS camera positioned cleanly right-high looking past Narrator's left shoulder at Mayor + desk slam!
    cam, tgt = add_camera("Cam_shot6b_desk_slam", (1.28, -1.35, 1.92), (-0.05, 1.35, 1.52), lens=30.0, col=col)
    # Micro camera-shake right on "slapped"!
    kf_loc(cam, f0, (1.28, -1.35, 1.92))
    kf_loc(cam, f_slap - 1, (1.22, -1.25, 1.88))
    kf_loc(cam, f_slap + 1, (1.29, -1.22, 1.79))
    kf_loc(cam, f_slap + 3, (1.15, -1.26, 1.94))
    kf_loc(cam, f_slap + 5, (1.24, -1.24, 1.84))
    kf_loc(cam, f_slap + 8, (1.20, -1.22, 1.88))
    kf_loc(cam, f1, (1.14, -1.16, 1.88))
    set_bezier_curves(cam)

    # Mayor seated smugly behind desk -> SNAPS into wide-eyed shock on f_slap!
    mayor = build_roblox_character(
        "S6B_Mayor",
        mats,
        col,
        shirt_key="suit_black",
        pants_key="suit_black",
        skin_key="skin_light",
        hair_key=None,
        face_key="face_mayor_smug",
        alt_face_key="face_mayor_shock",
        mayor_outfit=True,
        torso_width=1.18,
        scale=1.04,
    )
    mayor["root"].parent = root
    mayor["root"].location = (0.12, 1.92, 0.08)
    # Swap smug -> bug-eyed shock face right on slam!
    kf_hide(mayor["face_main"], f0, False)
    kf_hide(mayor["face_alt"], f0, True)
    kf_hide(mayor["face_main"], f_slap, True)
    kf_hide(mayor["face_alt"], f_slap, False)
    # Mayor recoils backward (-X on hips) + throws arms UP (-X on arms!) + top hat pops in shock!
    kf_rot(mayor["hips"], f0, (0.0, 0.0, 0.0))
    kf_rot(mayor["hips"], f_slap - 1, (0.0, 0.0, 0.0))
    kf_rot(mayor["hips"], f_slap + 3, (-18.0, 0.0, 0.0))
    kf_rot(mayor["arm_L"], f_slap - 1, (-35.0, 0.0, 8.0))
    kf_rot(mayor["arm_R"], f_slap - 1, (-35.0, 0.0, -8.0))
    kf_rot(mayor["arm_L"], f_slap + 3, (-136.0, 0.0, 26.0))
    kf_rot(mayor["arm_R"], f_slap + 3, (-136.0, 0.0, -26.0))
    if mayor["tophat"]:
        kf_loc(mayor["tophat"], f_slap - 1, (0.0, 0.0, 0.39))
        kf_loc(mayor["tophat"], f_slap + 3, (0.0, 0.0, 0.56))
        kf_loc(mayor["tophat"], f_slap + 9, (0.0, 0.0, 0.39))
        set_bezier_curves(mayor["tophat"])
    for k in ("hips", "arm_L", "arm_R"):
        set_bezier_curves(mayor[k])

    m_tag = add_floating_tag("S6B_MayorTag", mats["tag_500"], mayor["neck"], cam, col, z_offset=1.38, width=0.96, height=0.40)
    animate_tag_bob(m_tag, f0, f1, base_z=1.38, amp=0.04)

    # Narrator positioned cleanly bottom-left foreground so he NEVER blocks Mayor or desk slam!
    narr = build_roblox_character("S6B_Narrator", mats, col, boots=True, hoodie=True, face_key="face_deadpan")
    narr["root"].parent = root
    narr["root"].location = (-0.78, -0.08, 0.0)
    narr["root"].rotation_euler = (0.0, 0.0, math.radians(-145.0))
    # Raise right arm high -> CRISP DOWNWARD SLAM (-X forward!) onto desk on f_slap!
    kf_rot(narr["arm_R"], f0, (-138.0, 0.0, -8.0))
    kf_rot(narr["arm_R"], f_slap - 3, (-150.0, 0.0, -6.0))
    kf_rot(narr["arm_R"], f_slap, (-66.0, 0.0, -6.0))
    kf_rot(narr["arm_R"], f1, (-66.0, 0.0, -6.0))
    set_bezier_curves(narr["arm_R"])

    # Thick rubber-banded brick of $1 bills slamming flat onto mahogany desk (Z = 1.00) + dust puffs!
    brick = build_cash_brick("S6B_CashBrick", mats, col)
    brick.parent = root
    kf_loc(brick, f0, (0.18, 0.55, 1.95))
    kf_rot(brick, f0, (25.0, -12.0, 12.0))
    kf_loc(brick, f_slap - 3, (0.16, 0.72, 2.02))
    kf_loc(brick, f_slap, (0.06, 0.88, 1.00))
    kf_rot(brick, f_slap, (0.0, 0.0, -8.0))
    kf_scale(brick, f_slap - 1, (1.0, 1.0, 1.0))
    kf_scale(brick, f_slap + 1, (1.14, 1.12, 0.84))  # snappy cartoon squash on impact!
    kf_scale(brick, f_slap + 4, (1.0, 1.0, 1.0))
    set_bezier_curves(brick)

    # Impact dust puffs bursting outward around cash brick on f_slap!
    for di in range(6):
        ang = di * (2.0 * math.pi / 6.0)
        dp = add_box(f"S6B_Dust_{di}", (0.16, 0.16, 0.12), loc=(0.06, 0.88, 1.04), mat=mats["dust_puff"], parent=root, bevel=0.05, collection=col)
        dp.visible_shadow = False
        kf_hide(dp, f0, True)
        kf_hide(dp, f_slap, False)
        kf_hide(dp, min(f1, f_slap + 14), True)
        kf_loc(dp, f_slap, (0.06 + 0.12 * math.cos(ang), 0.88 + 0.12 * math.sin(ang), 1.06))
        kf_loc(dp, min(f1, f_slap + 12), (0.06 + 0.58 * math.cos(ang), 0.88 + 0.58 * math.sin(ang), 1.24))
        kf_scale(dp, f_slap, (0.35, 0.35, 0.35))
        kf_scale(dp, f_slap + 5, (1.25, 1.25, 1.25))
        kf_scale(dp, min(f1, f_slap + 12), (0.05, 0.05, 0.05))
        set_bezier_curves(dp)

    return col, cam


def build_shot7_ten_million(sh: dict, beats: dict, mats: dict, fps: int) -> tuple[bpy.types.Collection, bpy.types.Object]:
    col = bpy.data.collections.new("Shot_shot7_ten_million")
    bpy.context.scene.collection.children.link(col)
    root = add_empty("S7_Root", collection=col)
    f0, f1 = sh["startFrame"], sh["endFrame"]
    f_pan_done = max(f0 + 18, int(round(beats["t_new_tag"] * fps)))
    f_10m = max(f_pan_done + 6, min(f1 - 12, int(round(beats["t_ten_million"] * fps))))

    # Bright sunny front yard: lush striped green lawn, white fence, cozy suburban house, blue sky!
    for i in range(-8, 9):
        add_box(f"S7_Stripe_{i}", (1.6, 16.0, 0.14), loc=(i * 1.6, 2.0, -0.07), mat=mats["grass_lush" if i % 2 == 0 else "grass_stripe"], parent=root, bevel=0.0, collection=col)
    for fi in range(-12, 13):
        add_box(f"S7_Picket_{fi}", (0.14, 0.06, 1.05), loc=(fi * 0.85, 5.2, 0.52), mat=mats["wood_fence"], parent=root, bevel=0.01, collection=col)
    add_box("S7_House", (8.4, 4.5, 4.4), loc=(0.5, 9.6, 2.2), mat=mats["shop_cream"], parent=root, bevel=0.05, collection=col)
    add_box("S7_Roof", (9.2, 5.2, 0.45), loc=(0.5, 9.6, 4.6), mat=mats["shop_blue"], parent=root, bevel=0.04, collection=col)
    add_sunny_tree("S7_TrL", (-5.2, 6.2, 0.0), 1.15, mats, root, col)
    add_sunny_tree("S7_TrR", (5.4, 6.4, 0.0), 1.10, mats, root, col)
    add_sunny_sky_clouds(root, mats, col, z_base=8.2)

    # Camera starts centered on miserable Mayor mowing left side -> pans smoothly right to Narrator in lawn chair -> punchline freeze!
    cam, tgt = add_camera("Cam_shot7_ten_million", (-1.85, -4.95, 1.50), (-1.85, 0.25, 1.42), lens=34.0, col=col)
    kf_loc(cam, f0, (-1.85, -4.95, 1.50))
    kf_loc(cam, f0 + 20, (-1.65, -4.85, 1.50))
    kf_loc(cam, f_pan_done, (2.25, -4.15, 1.48))
    kf_loc(cam, f_10m, (2.25, -3.95, 1.50))
    kf_loc(cam, f1, (2.25, -3.95, 1.50))

    kf_loc(tgt, f0, (-1.90, 0.25, 1.42))
    kf_loc(tgt, f0 + 20, (-1.70, 0.25, 1.42))
    kf_loc(tgt, f_pan_done, (2.25, 0.10, 1.45))
    kf_loc(tgt, f_10m, (2.25, 0.10, 1.52))
    kf_loc(tgt, f1, (2.25, 0.10, 1.52))
    set_bezier_curves(cam)
    set_bezier_curves(tgt)

    # LEFT SIDE: Miserable Mayor (full suit + red tie + top hat + sweat drops!) pushing tiny red lawnmower!
    m_mover = add_empty("S7_MayorMover", loc=(-2.35, 0.35, 0.0), parent=root, collection=col)
    kf_loc(m_mover, f0, (-2.35, 0.35, 0.0))
    kf_loc(m_mover, f1, (-0.35, 0.35, 0.0))

    mayor = build_roblox_character(
        "S7_Mayor",
        mats,
        col,
        shirt_key="suit_black",
        pants_key="suit_black",
        skin_key="skin_light",
        hair_key=None,
        face_key="face_mayor_miserable",
        mayor_outfit=True,
        torso_width=1.18,
        scale=1.05,
    )
    mayor["root"].parent = m_mover
    mayor["root"].rotation_euler = (0.0, 0.0, math.radians(90.0))
    animate_walk_cycle(mayor, f0, f1, stride_frames=20, swing_deg=22.0, arms=False)
    # Hunched miserably FORWARD (+X torso) with arms gripping red mower handle FORWARD (-X arms!)
    mayor["torso"].rotation_euler = (math.radians(18.0), 0.0, 0.0)
    mayor["arm_L"].rotation_euler = (math.radians(-58.0), 0.0, 0.0)
    mayor["arm_R"].rotation_euler = (math.radians(-58.0), 0.0, 0.0)

    # Stylized blue 3D sweat drops flying off Mayor's face!
    for si in range(4):
        sw = add_box(f"S7_Sweat_{si}", (0.065, 0.065, 0.11), loc=(0.0, -0.26, 0.28), mat=mats["sweat_blue"], parent=mayor["neck"], bevel=0.025, collection=col)
        sw.visible_shadow = False
        for f in range(f0, f1 + 8, 8):
            u = ((f - f0 + si * 5) % 16) / 16.0
            side = -1.0 if si % 2 == 0 else 1.0
            kf_loc(sw, f, (side * (0.24 + u * 0.48), -0.18 - u * 0.14, 0.30 + 0.18 * math.sin(u * math.pi) - u * 0.42))
        set_bezier_curves(sw)

    mower = build_red_lawnmower("S7_TinyMower", mats, col, scale=0.82)
    mower.parent = m_mover
    mower.location = (1.12, 0.0, 0.0)
    mower.rotation_euler = (0.0, 0.0, math.radians(90.0))

    # Mayor's dimmed/crossed $500 tag (visibly under control!)
    m_tag = add_floating_tag("S7_MayorTagCtrl", mats["tag_500_ctrl"], mayor["neck"], cam, col, z_offset=1.18, width=0.96, height=0.40)
    animate_tag_bob(m_tag, f0, f1, base_z=1.18, amp=0.03)

    # RIGHT SIDE: Narrator kicked back in striped folding lawn chair with sunglasses & yellow lemonade!
    chair = add_empty("S7_LawnChair", loc=(2.25, 0.15, 0.0), rot=(0.0, 0.0, math.radians(-12.0)), parent=root, collection=col)
    # Aluminum folding legs
    for lx in (-0.42, 0.42):
        add_box(f"S7_ChLegF_{lx}", (0.045, 0.045, 0.56), loc=(lx, -0.28, 0.28), rot=(0.18, 0.0, 0.0), mat=mats["metal_chrome"], parent=chair, bevel=0.008, collection=col)
        add_box(f"S7_ChLegB_{lx}", (0.045, 0.045, 0.56), loc=(lx, 0.32, 0.28), rot=(-0.18, 0.0, 0.0), mat=mats["metal_chrome"], parent=chair, bevel=0.008, collection=col)
        add_box(f"S7_ArmRest_{lx}", (0.08, 0.68, 0.05), loc=(lx, 0.02, 0.64), mat=mats["metal_chrome"], parent=chair, bevel=0.01, collection=col)
    # Blue-and-white striped fabric seat & reclined backrest!
    for si in range(5):
        sm = mats["shop_blue"] if si % 2 == 0 else mats["shirt_white"]
        add_box(f"S7_Seat_{si}", (0.155, 0.64, 0.05), loc=(-0.31 + si * 0.155, 0.0, 0.44), mat=sm, parent=chair, bevel=0.008, collection=col)
        add_box(f"S7_Back_{si}", (0.155, 0.05, 0.92), loc=(-0.31 + si * 0.155, 0.44, 0.85), rot=(math.radians(-22.0), 0.0, 0.0), mat=sm, parent=chair, bevel=0.008, collection=col)

    # Narrator lounging back with dark sunglasses, sipping lemonade -> victorious deadpan grin!
    narr = build_roblox_character(
        "S7_Narrator",
        mats,
        col,
        shirt_key="hoodie_slate",
        pants_key="pants_dgray",
        hair_key="hair_charcoal",
        skin_key="skin_warm",
        face_key="face_deadpan",
        alt_face_key="face_smug_grin",
        boots=True,
        hoodie=True,
        sunglasses=True,
    )
    narr["root"].parent = chair
    narr["root"].location = (0.0, 0.06, 0.0)
    # Comfortably reclined seated posture in striped lawn chair! (-X swings legs FORWARD!)
    narr["hips"].location = (0.0, 0.08, 0.50)
    narr["hips"].rotation_euler = (math.radians(-16.0), 0.0, 0.0)
    narr["leg_L"].rotation_euler = (math.radians(-78.0), 0.0, math.radians(-8.0))
    narr["leg_R"].rotation_euler = (math.radians(-76.0), 0.0, math.radians(10.0))
    narr["arm_L"].rotation_euler = (math.radians(-38.0), 0.0, math.radians(14.0))

    # Tall glass of bright yellow lemonade with red-and-white striped straw cleanly in right hand!
    cup = add_empty("S7_Lemonade", loc=(0.0, -0.10, -0.56), rot=(math.radians(52.0), 0.0, 0.0), parent=narr["arm_R"], collection=col)
    add_cyl("S7_CupLiquid", radius=0.092, depth=0.28, vertices=12, loc=(0.0, 0.0, 0.14), mat=mats["lemonade_yel"], parent=cup, collection=col)
    glass_cup = add_cyl("S7_CupGlass", radius=0.106, depth=0.32, vertices=12, loc=(0.0, 0.0, 0.15), mat=mats["mason_glass"], parent=cup, collection=col)
    glass_cup.visible_shadow = False
    add_cyl("S7_Straw1", radius=0.015, depth=0.42, vertices=8, loc=(0.03, 0.0, 0.25), rot=(0.0, 0.18, 0.0), mat=mats["apron_red"], parent=cup, collection=col)
    add_cyl("S7_Straw2", radius=0.016, depth=0.12, vertices=8, loc=(0.045, 0.0, 0.35), rot=(0.0, 0.18, 0.0), mat=mats["shirt_white"], parent=cup, collection=col)

    # Sip lemonade up at mouth (-106° forward!) -> lower glass smoothly (-54°) as grin appears right on f_10m!
    kf_rot(narr["arm_R"], f0, (-106.0, 0.0, 14.0))
    kf_rot(narr["arm_R"], f_pan_done + 2, (-106.0, 0.0, 14.0))
    kf_rot(narr["arm_R"], f_10m - 2, (-54.0, 0.0, 10.0))
    kf_rot(narr["arm_R"], f1, (-54.0, 0.0, 10.0))
    set_bezier_curves(narr["arm_R"])

    # Switch face from calm deadpan -> VICTORIOUS SMUG GRIN right as glass lowers!
    kf_hide(narr["face_main"], f0, False)
    kf_hide(narr["face_alt"], f0, True)
    kf_hide(narr["face_main"], f_10m - 3, True)
    kf_hide(narr["face_alt"], f_10m - 3, False)

    # JACKPOT TAG UPGRADE: Tiny dim $1 tag -> EXPLODES/EXPANDS into MASSIVE radiant $10,000,000 tag (cleanly uncropped!)
    tag_old = add_floating_tag("S7_Tag1Old", mats["tag_1_dim"], narr["neck"], cam, col, z_offset=0.84, width=0.62, height=0.30)
    tag_10m = add_floating_tag("S7_Tag10M", mats["tag_10m"], narr["neck"], cam, col, z_offset=0.92, width=1.52, height=0.42)

    kf_hide(tag_old.children[0], f0, False)
    kf_hide(tag_old.children[0], f_10m, True)
    kf_hide(tag_10m.children[0], f0, True)
    kf_hide(tag_10m.children[0], f_10m, False)

    # Jackpot explosive overshoot pop on f_10m -> hold solid for punchline freeze!
    kf_scale(tag_old, f_10m - 6, (1.0, 1.0, 1.0))
    kf_scale(tag_old, f_10m - 1, (1.55, 1.55, 1.55))
    kf_scale(tag_10m, f_10m, (0.25, 0.25, 0.25))
    kf_scale(tag_10m, f_10m + 4, (1.22, 1.22, 1.22))
    kf_scale(tag_10m, f_10m + 9, (1.04, 1.04, 1.04))
    kf_scale(tag_10m, f1, (1.06, 1.06, 1.06))
    set_bezier_curves(tag_old)
    set_bezier_curves(tag_10m)

    # Bursting golden 3D star sparkles radiating around the $10,000,000 jackpot tag!
    for sp_i in range(8):
        ang = sp_i * (2.0 * math.pi / 8.0)
        sp = add_box(f"S7_Sparkle_{sp_i}", (0.14, 0.04, 0.14), loc=(0.0, 0.0, 0.0), rot=(0.0, math.pi / 4.0, 0.0), mat=mats["gold_sparkle"], parent=tag_10m, bevel=0.01, collection=col)
        sp.visible_shadow = False
        kf_hide(sp, f0, True)
        kf_hide(sp, f_10m, False)
        rx = 1.15 * math.cos(ang)
        rz = 0.44 * math.sin(ang)
        kf_loc(sp, f_10m, (0.2 * math.cos(ang), -0.05, 0.1 * math.sin(ang)))
        kf_loc(sp, min(f1, f_10m + 10), (rx, -0.05, rz))
        kf_loc(sp, f1, (rx * 1.12, -0.05, rz * 1.12))
        kf_scale(sp, f_10m, (0.1, 0.1, 0.1))
        kf_scale(sp, f_10m + 5, (1.3, 1.3, 1.3))
        kf_scale(sp, f1, (0.85, 0.85, 0.85))
        set_bezier_curves(sp)

    return col, cam


# =============================================================================
# MAIN DRIVER: STILLS PREVIEW + CONTACT SHEET OR FULL 30FPS RTX 4050 RENDER
# =============================================================================

def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--timeline", required=True)
    p.add_argument("--mode", choices=["stills", "full"], default="stills")
    args, _ = p.parse_known_args(argv)
    return args


def main() -> None:
    args = parse_args()
    tl_path = Path(args.timeline).resolve()
    tl = json.loads(tl_path.read_text(encoding="utf-8"))
    build_dir = tl_path.parent
    fps = int(tl["fps"])
    n_frames = int(tl["durationInFrames"])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    setup_sunny_world_and_render(scene, int(tl["width"]), int(tl["height"]), fps, n_frames)

    load_verified_r6_meshes()
    mats = make_ep02_materials(tl.get("textures", {}))
    beats = tl["beats"]
    shot_map = {s["id"]: s for s in tl["shots"]}

    builders = [
        ("shot1_main_street", build_shot1_main_street),
        ("shot2a_mayor_500", build_shot2a_mayor_500),
        ("shot2b_barber_2", build_shot2b_barber_2),
        ("shot3_stuck_1", build_shot3_stuck_1),
        ("shot4a_mowing", build_shot4a_mowing),
        ("shot4b_bricks", build_shot4b_bricks),
        ("shot4c_dogs", build_shot4c_dogs),
        ("shot5_mason_jar", build_shot5_mason_jar),
        ("shot6a_city_hall_doors", build_shot6a_city_hall_doors),
        ("shot6b_desk_slam", build_shot6b_desk_slam),
        ("shot7_ten_million", build_shot7_ten_million),
    ]

    built: dict[str, tuple[bpy.types.Collection, bpy.types.Object]] = {}
    for sid, fn in builders:
        if sid in shot_map:
            col, cam = fn(shot_map[sid], beats, mats, fps)
            built[sid] = (col, cam)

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
        # Pick the single most expressive storytelling peak frame for each shot!
        peak_overrides = {
            "shot2b_barber_2": int(round(beats["t_backflips"] * fps)) - 6,      # mid-air backflip!
            "shot5_mason_jar": int(round(beats["t_five_hundred_2"] * fps)) + 4, # $500 hit!
            "shot6b_desk_slam": int(round(beats["t_slapped"] * fps)) + 3,       # cash brick slam + Mayor shock!
            "shot7_ten_million": n_frames - 8,                                  # $10,000,000 grin freeze!
        }
        # Also add a bonus still of Shot 7 left side (Miserable Mayor mowing!) so we QA BOTH halves of Shot 7!
        still_plan: list[tuple[str, str, int]] = []
        for s in tl["shots"]:
            sid = s["id"]
            if sid not in built:
                continue
            mid = peak_overrides.get(sid, (s["startFrame"] + s["endFrame"]) // 2)
            mid = max(s["startFrame"], min(s["endFrame"] - 1, mid))
            if sid == "shot7_ten_million":
                still_plan.append(("shot7a_mayor_mowing", sid, s["startFrame"] + 10))
                still_plan.append(("shot7b_ten_million_grin", sid, mid))
            else:
                still_plan.append((sid, sid, mid))

        rendered: list[Path] = []
        for idx, (label, sid, fr) in enumerate(still_plan):
            activate_shot(sid)
            scene.frame_set(fr)
            out_png = stills_dir / f"{idx:02d}_{label}_f{fr:04d}.png"
            scene.render.filepath = str(out_png)
            bpy.ops.render.render(write_still=True)
            rendered.append(out_png)
            print(f"[STILL] {out_png.name}")

        # Build crisp 4x3 labeled contact sheet for instant visual QA
        sheet = build_dir / "contact_sheet_ep02.jpg"
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
        for p in rendered:
            cmd.extend(["-i", str(p)])
        # Scale each vertical still to 360x640 -> 4x3 tile = 1440x1920!
        fc_parts = []
        for i, p in enumerate(rendered):
            lbl = p.stem[:22].replace(":", "_")
            fc_parts.append(
                f"[{i}:v]scale=360:640,drawbox=x=0:y=0:w=360:h=34:color=black@0.72:t=fill,"
                f"drawtext=text='{lbl}':x=10:y=9:fontsize=18:fontcolor=white[v{i}]"
            )
        inputs_concat = "".join(f"[v{i}]" for i in range(len(rendered)))
        fc = ";".join(fc_parts) + f";{inputs_concat}xstack=inputs={len(rendered)}:layout=0_0|360_0|720_0|1080_0|0_640|360_640|720_640|1080_640|0_1280|360_1280|720_1280|1080_1280[out]"
        cmd.extend(["-filter_complex", fc, "-map", "[out]", "-q:v", "2", str(sheet)])
        subprocess.run(cmd, check=True)
        print(f"[CONTACT_SHEET] {sheet}")
        return

    # FULL 30FPS SEQUENCE RENDER + H.264 MP4 ENCODE
    frames_dir = build_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for s in tl["shots"]:
        sid = s["id"]
        if sid not in built:
            continue
        activate_shot(sid)
        for fr in range(s["startFrame"], s["endFrame"]):
            out_png = frames_dir / f"frame_{fr:05d}.png"
            scene.frame_set(fr)
            scene.render.filepath = str(out_png)
            bpy.ops.render.render(write_still=True)

    base_mp4 = build_dir / "ep02_3d_base.mp4"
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
