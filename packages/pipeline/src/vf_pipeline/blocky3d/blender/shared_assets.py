"""
Shared Stylized Blocky Low-Poly 3D Asset Library for "IN THIS TOWN" (Episodes 01 & 02).

Runs inside Blender 5.2 LTS (`blender -b --python ...`).
Enforces Global Creative & Continuity Lock:
  - Clean beveled geometric silhouettes, matte painted wood/plastic materials
  - Reusable Protagonist (Narrator): messy dark-charcoal hair, muted slate-blue hoodie,
    dark gray pants, chunky black boots, calm deadpan face
  - Reusable Suburban Blocky House, Porch (exact 4 steps + slatted skirting),
    Digital Wristwatch, Metallic Keys, Neighbor, Old Man Miller, Aluminum Ladder, Pale Fingers
"""

from __future__ import annotations

import math
import bpy
from mathutils import Vector, Euler


def hex_to_rgba(hex_str: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    h = hex_str.lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    # Convert sRGB hex -> Linear RGB for physically accurate lighting in Blender
    def srgb_to_lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (srgb_to_lin(r), srgb_to_lin(g), srgb_to_lin(b), alpha)


def make_mat(
    name: str,
    hex_color: str,
    roughness: float = 0.78,
    metallic: float = 0.0,
    emission_hex: str | None = None,
    emission_strength: float = 0.0,
    coat_weight: float = 0.0,
    coat_roughness: float = 0.1,
) -> bpy.types.Material:
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = hex_to_rgba(hex_color)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = coat_roughness
    if emission_hex and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = hex_to_rgba(emission_hex)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_image_emission_mat(name: str, img_path: str, strength: float = 2.8) -> bpy.types.Material:
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name])
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(img_path, check_existing=True)
    tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def add_box(
    name: str,
    size: tuple[float, float, float],
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    mat: bpy.types.Material | None = None,
    parent: bpy.types.Object | None = None,
    bevel: float = 0.022,
    collection: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0.0:
        mod = obj.modifiers.new(name="Bevel", type="BEVEL")
        mod.width = min(bevel, min(size) * 0.28)
        mod.segments = 2
    if mat is not None:
        obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    if collection is not None:
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        collection.objects.link(obj)
    return obj


def add_cyl(
    name: str,
    radius: float,
    depth: float,
    vertices: int = 12,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    mat: bpy.types.Material | None = None,
    parent: bpy.types.Object | None = None,
    collection: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if mat is not None:
        obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    if collection is not None:
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        collection.objects.link(obj)
    return obj


def add_empty(
    name: str,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
    collection: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None)
    obj.location = loc
    obj.rotation_euler = rot
    if collection is not None:
        collection.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def create_palette_materials() -> dict[str, bpy.types.Material]:
    return {
        # Wood & Architecture
        "wood_porch": make_mat("WoodPorch", "#4B3B2E", roughness=0.84),
        "wood_step": make_mat("WoodStep", "#634E3D", roughness=0.80),
        "wood_step_wet": make_mat("WoodStepWet", "#1B1E19", roughness=0.09, coat_weight=0.95, coat_roughness=0.06),
        "wood_moss": make_mat("WoodMoss", "#223320", roughness=0.55, coat_weight=0.5),
        "wood_slat": make_mat("WoodSlat", "#2C241E", roughness=0.88),
        "siding_dark": make_mat("SidingDark", "#323A46", roughness=0.82),
        "siding_trim": make_mat("SidingTrim", "#8E949E", roughness=0.72),
        "roof_slate": make_mat("RoofSlate", "#1C212C", roughness=0.88),
        "door_wood": make_mat("DoorWood", "#542C24", roughness=0.72),
        "brass": make_mat("Brass", "#C9A24B", roughness=0.35, metallic=0.88),
        "glass_dark": make_mat("GlassDark", "#0C1220", roughness=0.12, coat_weight=0.7),
        "void_black": make_mat("VoidBlack", "#000000", roughness=1.0),
        # Ground & Exterior
        "grass_night": make_mat("GrassNight", "#1E2B22", roughness=0.94),
        "dirt_bare": make_mat("DirtBare", "#3C2B1E", roughness=0.95),
        "concrete": make_mat("Concrete", "#4A4F57", roughness=0.88),
        "tree_trunk": make_mat("TreeTrunk", "#2B211A", roughness=0.92),
        "tree_foliage": make_mat("TreeFoliage", "#15231D", roughness=0.90),
        "metal_aluminum": make_mat("MetalAluminum", "#D2D9E0", roughness=0.22, metallic=0.92),
        "metal_keys": make_mat("MetalKeys", "#E6ECF2", roughness=0.16, metallic=0.96),
        "pole_dark": make_mat("PoleDark", "#252930", roughness=0.65, metallic=0.45),
        # Shared Protagonist (Narrator) — Locked across Ep01 & Ep02!
        "skin_warm": make_mat("SkinWarm", "#D8B498", roughness=0.74),
        "hair_charcoal": make_mat("HairCharcoal", "#1D1F24", roughness=0.86),
        "hoodie_slate": make_mat("HoodieSlate", "#465E78", roughness=0.84),
        "pants_dgray": make_mat("PantsDGray", "#282D36", roughness=0.86),
        "boots_black": make_mat("BootsBlack", "#121418", roughness=0.48),
        # Neighbor & Old Man Miller
        "robe_dark": make_mat("RobeDark", "#2D3642", roughness=0.88),
        "miller_shirt": make_mat("MillerShirt", "#B9B5AA", roughness=0.85),
        "miller_hair": make_mat("MillerHair", "#A6ACB5", roughness=0.82),
        "miller_susp": make_mat("MillerSusp", "#5C2A24", roughness=0.75),
        "eye_black": make_mat("EyeBlack", "#08090C", roughness=0.25),
        "eye_white": make_mat("EyeWhite", "#EAEFF5", roughness=0.35),
        # Hero Horror Props & Entity
        "watch_body": make_mat("WatchBody", "#15171C", roughness=0.42),
        "watch_metal": make_mat("WatchMetal", "#727A84", roughness=0.28, metallic=0.82),
        "bulb_on": make_mat("BulbOn", "#FFE1A8", roughness=0.15, emission_hex="#FFB357", emission_strength=18.0),
        "bulb_off": make_mat("BulbOff", "#2C3038", roughness=0.18, coat_weight=0.7),
        "sodium_lamp": make_mat("SodiumLamp", "#FF8C32", roughness=0.2, emission_hex="#FF8C32", emission_strength=26.0),
        "entity_pale": make_mat("EntityPale", "#DCE2E8", roughness=0.48, coat_weight=0.25),
        "fog_sheet": make_mat("FogSheet", "#9BA4B0", roughness=1.0),
    }


def make_fog_card_mat(name: str = "FogCardMat", alpha: float = 0.22) -> bpy.types.Material:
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
    bsdf.inputs["Base Color"].default_value = hex_to_rgba("#9BA4B0")
    bsdf.inputs["Roughness"].default_value = 1.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = hex_to_rgba("#6E7B8C")
        bsdf.inputs["Emission Strength"].default_value = 0.14
    # Soft gradient alpha using Generated UV radial falloff
    tc = nt.nodes.new("ShaderNodeTexCoord")
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
    mapping.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = alpha
    nt.links.new(tc.outputs["Generated"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], grad.inputs["Vector"])
    nt.links.new(grad.outputs["Fac"], mul.inputs[0])
    nt.links.new(mul.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_blocky_character(
    name: str,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
    shirt_mat_key: str = "hoodie_slate",
    pants_mat_key: str = "pants_dgray",
    hair_mat_key: str = "hair_charcoal",
    boots_mat_key: str = "boots_black",
    terrified_eyes: bool = False,
    suspenders: bool = False,
    scale: float = 1.0,
) -> dict[str, bpy.types.Object]:
    """
    Build articulated stylized blocky low-poly character (feet on Z=0, facing -Y).
    Shared Narrator rig uses defaults; Neighbor & Old Man Miller customize outfit & eyes.
    """
    root = add_empty(f"{name}_Root", collection=collection)
    root.scale = (scale, scale, scale)
    hips = add_empty(f"{name}_Hips", loc=(0.0, 0.0, 0.88), parent=root, collection=collection)

    # Torso
    torso = add_box(f"{name}_Torso", (0.50, 0.28, 0.62), loc=(0.0, 0.0, 0.31), mat=mats[shirt_mat_key], parent=hips, bevel=0.03, collection=collection)
    if shirt_mat_key == "hoodie_slate":
        # Hoodie front pocket & rear hood block
        add_box(f"{name}_Pocket", (0.34, 0.04, 0.17), loc=(0.0, -0.15, 0.14), mat=mats[shirt_mat_key], parent=hips, bevel=0.015, collection=collection)
        add_box(f"{name}_Hood", (0.44, 0.14, 0.16), loc=(0.0, 0.16, 0.56), mat=mats[shirt_mat_key], parent=hips, bevel=0.02, collection=collection)
    if suspenders:
        add_box(f"{name}_SuspL", (0.055, 0.30, 0.63), loc=(-0.13, 0.0, 0.31), mat=mats["miller_susp"], parent=hips, bevel=0.008, collection=collection)
        add_box(f"{name}_SuspR", (0.055, 0.30, 0.63), loc=(0.13, 0.0, 0.31), mat=mats["miller_susp"], parent=hips, bevel=0.008, collection=collection)

    # Neck & Head Pivot
    neck = add_empty(f"{name}_Neck", loc=(0.0, 0.0, 0.64), parent=hips, collection=collection)
    add_box(f"{name}_Head", (0.40, 0.38, 0.42), loc=(0.0, 0.0, 0.22), mat=mats["skin_warm"], parent=neck, bevel=0.035, collection=collection)

    # Messy blocky hair clumps
    add_box(f"{name}_HairTop", (0.44, 0.42, 0.15), loc=(0.0, 0.01, 0.42), mat=mats[hair_mat_key], parent=neck, bevel=0.02, collection=collection)
    add_box(f"{name}_HairBack", (0.43, 0.12, 0.34), loc=(0.0, 0.18, 0.26), mat=mats[hair_mat_key], parent=neck, bevel=0.02, collection=collection)
    add_box(f"{name}_HairTuft1", (0.18, 0.16, 0.11), loc=(-0.10, -0.17, 0.43), rot=(0.2, 0.0, 0.22), mat=mats[hair_mat_key], parent=neck, bevel=0.015, collection=collection)
    add_box(f"{name}_HairTuft2", (0.16, 0.14, 0.09), loc=(0.11, -0.16, 0.41), rot=(0.15, 0.0, -0.25), mat=mats[hair_mat_key], parent=neck, bevel=0.015, collection=collection)

    # Eyes, Brows & Mouth (on -Y face)
    if terrified_eyes:
        # Wide terrified eyes + tiny constricted pupils + raised brows + tense open O-mouth
        add_box(f"{name}_EyeWL", (0.09, 0.03, 0.09), loc=(-0.095, -0.192, 0.24), mat=mats["eye_white"], parent=neck, bevel=0.01, collection=collection)
        add_box(f"{name}_EyeWR", (0.09, 0.03, 0.09), loc=(0.095, -0.192, 0.24), mat=mats["eye_white"], parent=neck, bevel=0.01, collection=collection)
        add_box(f"{name}_PupilL", (0.035, 0.035, 0.035), loc=(-0.095, -0.20, 0.245), mat=mats["eye_black"], parent=neck, bevel=0.005, collection=collection)
        add_box(f"{name}_PupilR", (0.035, 0.035, 0.035), loc=(0.095, -0.20, 0.245), mat=mats["eye_black"], parent=neck, bevel=0.005, collection=collection)
        add_box(f"{name}_BrowL", (0.11, 0.03, 0.025), loc=(-0.095, -0.196, 0.32), rot=(0.0, 0.22, 0.0), mat=mats[hair_mat_key], parent=neck, bevel=0.004, collection=collection)
        add_box(f"{name}_BrowR", (0.11, 0.03, 0.025), loc=(0.095, -0.196, 0.32), rot=(0.0, -0.22, 0.0), mat=mats[hair_mat_key], parent=neck, bevel=0.004, collection=collection)
        add_box(f"{name}_Mouth", (0.09, 0.03, 0.055), loc=(0.0, -0.192, 0.11), mat=mats["eye_black"], parent=neck, bevel=0.008, collection=collection)
    else:
        # Crisp calm deadpan minimalist features
        add_box(f"{name}_EyeL", (0.055, 0.03, 0.055), loc=(-0.09, -0.192, 0.24), mat=mats["eye_black"], parent=neck, bevel=0.008, collection=collection)
        add_box(f"{name}_EyeR", (0.055, 0.03, 0.055), loc=(0.09, -0.192, 0.24), mat=mats["eye_black"], parent=neck, bevel=0.008, collection=collection)
        add_box(f"{name}_BrowL", (0.10, 0.03, 0.022), loc=(-0.09, -0.195, 0.30), mat=mats[hair_mat_key], parent=neck, bevel=0.004, collection=collection)
        add_box(f"{name}_BrowR", (0.10, 0.03, 0.022), loc=(0.09, -0.195, 0.30), mat=mats[hair_mat_key], parent=neck, bevel=0.004, collection=collection)
        add_box(f"{name}_Mouth", (0.11, 0.025, 0.022), loc=(0.0, -0.192, 0.12), mat=mats["eye_black"], parent=neck, bevel=0.004, collection=collection)

    # Articulated Arms (L = -X, R = +X)
    arm_L = add_empty(f"{name}_ArmL", loc=(-0.34, 0.0, 0.56), parent=hips, collection=collection)
    add_box(f"{name}_SleeveL", (0.17, 0.17, 0.48), loc=(0.0, 0.0, -0.22), mat=mats[shirt_mat_key], parent=arm_L, bevel=0.022, collection=collection)
    add_box(f"{name}_HandL", (0.14, 0.14, 0.14), loc=(0.0, 0.0, -0.51), mat=mats["skin_warm"], parent=arm_L, bevel=0.02, collection=collection)

    arm_R = add_empty(f"{name}_ArmR", loc=(0.34, 0.0, 0.56), parent=hips, collection=collection)
    add_box(f"{name}_SleeveR", (0.17, 0.17, 0.48), loc=(0.0, 0.0, -0.22), mat=mats[shirt_mat_key], parent=arm_R, bevel=0.022, collection=collection)
    add_box(f"{name}_HandR", (0.14, 0.14, 0.14), loc=(0.0, 0.0, -0.51), mat=mats["skin_warm"], parent=arm_R, bevel=0.02, collection=collection)

    # Articulated Legs & Chunky Boots (hip Z=0.88 down to Z=0.0)
    leg_L = add_empty(f"{name}_LegL", loc=(-0.14, 0.0, 0.02), parent=hips, collection=collection)
    add_box(f"{name}_PantL", (0.20, 0.21, 0.64), loc=(0.0, 0.0, -0.32), mat=mats[pants_mat_key], parent=leg_L, bevel=0.022, collection=collection)
    add_box(f"{name}_BootL", (0.22, 0.34, 0.24), loc=(0.0, -0.05, -0.76), mat=mats[boots_mat_key], parent=leg_L, bevel=0.025, collection=collection)

    leg_R = add_empty(f"{name}_LegR", loc=(0.14, 0.0, 0.02), parent=hips, collection=collection)
    add_box(f"{name}_PantR", (0.20, 0.21, 0.64), loc=(0.0, 0.0, -0.32), mat=mats[pants_mat_key], parent=leg_R, bevel=0.022, collection=collection)
    add_box(f"{name}_BootR", (0.22, 0.34, 0.24), loc=(0.0, -0.05, -0.76), mat=mats[boots_mat_key], parent=leg_R, bevel=0.025, collection=collection)

    return {
        "root": root,
        "hips": hips,
        "torso": torso,
        "neck": neck,
        "arm_L": arm_L,
        "arm_R": arm_R,
        "leg_L": leg_L,
        "leg_R": leg_R,
    }


def build_suburban_house_porch(
    name: str,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
    torn_porch: bool = False,
    stretched_facade: bool = False,
    include_fifth_step: bool = False,
) -> dict[str, bpy.types.Object]:
    """
    Build stylized blocky suburban house facing -Y (front yard along -Y, porch steps descend toward -Y).
    Porch deck sits at Z = 1.00m.
    EXACTLY FOUR distinct countable wooden steps:
      Step 1 (bottom): Z=0.20, Y=-2.60
      Step 2:          Z=0.40, Y=-2.18
      Step 3:          Z=0.60, Y=-1.76
      Step 4 (top):    Z=0.80, Y=-1.34
      Porch Deck:      Z=1.00, Y=-1.10 .. 0.0
    """
    root = add_empty(f"{name}_Root", collection=collection)
    objs: dict[str, bpy.types.Object] = {"root": root}

    wall_h = 8.8 if stretched_facade else 5.2
    house_w = 7.4
    house_d = 5.4

    # Main House Block (front face at Y = 0.0)
    add_box(f"{name}_MainBody", (house_w, house_d, wall_h), loc=(0.0, house_d / 2.0, wall_h / 2.0), mat=mats["siding_dark"], parent=root, bevel=0.04, collection=collection)

    # Horizontal clapboard siding trim lines on front wall (clean stylized relief!)
    n_planks = int(wall_h / 0.42)
    for i in range(n_planks):
        pz = 0.25 + i * 0.42
        add_box(f"{name}_Siding_{i}", (house_w + 0.04, 0.04, 0.045), loc=(0.0, -0.015, pz), mat=mats["wood_slat"], parent=root, bevel=0.005, collection=collection)

    # Pitched Blocky Roof
    roof_z = wall_h + 0.25
    add_box(f"{name}_RoofL", (house_w * 0.62, house_d + 0.7, 0.26), loc=(-1.95, house_d / 2.0, roof_z + 0.85), rot=(0.0, -0.46, 0.0), mat=mats["roof_slate"], parent=root, bevel=0.03, collection=collection)
    add_box(f"{name}_RoofR", (house_w * 0.62, house_d + 0.7, 0.26), loc=(1.95, house_d / 2.0, roof_z + 0.85), rot=(0.0, 0.46, 0.0), mat=mats["roof_slate"], parent=root, bevel=0.03, collection=collection)
    add_box(f"{name}_Gable", (house_w * 0.76, house_d - 0.1, 1.55), loc=(0.0, house_d / 2.0, roof_z + 0.35), mat=mats["siding_dark"], parent=root, bevel=0.03, collection=collection)

    # Front Door (omit lower ground door on torn_porch so ONLY Miller's 2nd-story window + ladder read cleanly!)
    door_z0 = 4.25 if stretched_facade else 1.02
    door_h = 2.15
    if not torn_porch:
        if stretched_facade:
            # Warped vertically elongated wooden doorframe stretching all the way from deck to stranded door!
            add_box(f"{name}_StretchJambL", (0.14, 0.14, door_z0 + door_h - 0.95), loc=(-0.64, -0.07, (door_z0 + door_h + 0.95) / 2.0), mat=mats["siding_trim"], parent=root, bevel=0.015, collection=collection)
            add_box(f"{name}_StretchJambR", (0.14, 0.14, door_z0 + door_h - 0.95), loc=(0.64, -0.07, (door_z0 + door_h + 0.95) / 2.0), mat=mats["siding_trim"], parent=root, bevel=0.015, collection=collection)

        # Clean non-overlapping depth planes (zero z-fighting!): Frame @ Y=-0.04, Leaf @ Y=-0.10, Knob @ Y=-0.17
        add_box(f"{name}_DoorFrame", (1.38, 0.08, door_h + 0.16), loc=(0.0, -0.04, door_z0 + door_h / 2.0), mat=mats["siding_trim"], parent=root, bevel=0.015, collection=collection)
        add_box(f"{name}_DoorLeaf", (1.14, 0.06, door_h), loc=(0.0, -0.10, door_z0 + door_h / 2.0), mat=mats["door_wood"], parent=root, bevel=0.015, collection=collection)
        add_box(f"{name}_DoorPanelTop", (0.76, 0.025, 0.72), loc=(0.0, -0.135, door_z0 + 1.52), mat=mats["wood_porch"], parent=root, bevel=0.008, collection=collection)
        add_box(f"{name}_DoorPanelBot", (0.76, 0.025, 0.66), loc=(0.0, -0.135, door_z0 + 0.54), mat=mats["wood_porch"], parent=root, bevel=0.008, collection=collection)
        add_box(f"{name}_DoorKnob", (0.09, 0.08, 0.09), loc=(0.42, -0.16, door_z0 + 0.98), mat=mats["brass"], parent=root, bevel=0.018, collection=collection)

        # Bare Glass Porch Bulb overhead above the front door
        bulb_z = door_z0 + door_h + 0.36
        add_box(f"{name}_BulbMount", (0.18, 0.22, 0.14), loc=(0.0, -0.12, bulb_z + 0.08), mat=mats["pole_dark"], parent=root, bevel=0.015, collection=collection)
        bulb_obj = add_box(f"{name}_PorchBulb", (0.13, 0.13, 0.17), loc=(0.0, -0.20, bulb_z - 0.04), mat=mats["bulb_on"], parent=root, bevel=0.04, collection=collection)
        objs["bulb"] = bulb_obj

    # Front Windows (clean separated Y planes: Frame @ -0.04, Glass @ -0.095 -> zero z-fighting!)
    for wx in (-2.25, 2.25):
        add_box(f"{name}_WinFrame_{wx}", (1.18, 0.08, 1.28), loc=(wx, -0.04, 2.25), mat=mats["siding_trim"], parent=root, bevel=0.018, collection=collection)
        add_box(f"{name}_WinGlass_{wx}", (0.96, 0.04, 1.06), loc=(wx, -0.095, 2.25), mat=mats["glass_dark"], parent=root, bevel=0.008, collection=collection)
        add_box(f"{name}_WinMullH_{wx}", (0.98, 0.05, 0.05), loc=(wx, -0.105, 2.25), mat=mats["siding_trim"], parent=root, bevel=0.005, collection=collection)
        add_box(f"{name}_WinMullV_{wx}", (0.05, 0.05, 1.08), loc=(wx, -0.105, 2.25), mat=mats["siding_trim"], parent=root, bevel=0.005, collection=collection)

    if torn_porch:
        # Second-story open dark bedroom window (Miller's destination! Clean non-overlapping Y planes!)
        win2_x, win2_z = 0.0, 3.85
        add_box(f"{name}_Win2Frame", (1.30, 0.08, 1.34), loc=(win2_x, -0.04, win2_z), mat=mats["siding_trim"], parent=root, bevel=0.02, collection=collection)
        add_box(f"{name}_Win2Void", (1.06, 0.05, 1.12), loc=(win2_x, -0.095, win2_z), mat=mats["void_black"], parent=root, bevel=0.0, collection=collection)
        # Raised open sash pane at top half
        add_box(f"{name}_Win2Sash", (1.06, 0.05, 0.42), loc=(win2_x, -0.125, win2_z + 0.34), mat=mats["siding_trim"], parent=root, bevel=0.01, collection=collection)

        # Bare dirt patch & jagged broken wood stubs where porch used to be
        add_box(f"{name}_DirtPatch", (5.2, 2.8, 0.09), loc=(0.0, -1.35, 0.04), mat=mats["dirt_bare"], parent=root, bevel=0.03, collection=collection)
        for sx, rot_z, h_stub in [(-2.1, 0.18, 0.42), (-0.8, -0.24, 0.28), (1.1, 0.12, 0.35), (2.05, -0.15, 0.48)]:
            add_box(f"{name}_WoodStub_{sx}", (0.16, 0.16, h_stub), loc=(sx, -0.22, h_stub / 2.0), rot=(0.15, 0.12, rot_z), mat=mats["wood_porch"], parent=root, bevel=0.012, collection=collection)
        for dx, dy, rz in [(-1.4, -1.2, 0.6), (0.9, -1.6, -0.4), (1.7, -0.9, 1.1)]:
            add_box(f"{name}_Debris_{dx}", (0.55, 0.14, 0.05), loc=(dx, dy, 0.07), rot=(0.04, 0.02, rz), mat=mats["wood_slat"], parent=root, bevel=0.008, collection=collection)

        # Tall shiny silver aluminum extension ladder propped steeply to 2nd-story window!
        ladder_root = add_empty(f"{name}_Ladder", loc=(0.0, -1.48, 0.0), rot=(math.radians(-20.5), 0.0, 0.0), parent=root, collection=collection)
        ladder_len = 4.35
        add_box(f"{name}_RailL", (0.06, 0.09, ladder_len), loc=(-0.27, 0.0, ladder_len / 2.0), mat=mats["metal_aluminum"], parent=ladder_root, bevel=0.01, collection=collection)
        add_box(f"{name}_RailR", (0.06, 0.09, ladder_len), loc=(0.27, 0.0, ladder_len / 2.0), mat=mats["metal_aluminum"], parent=ladder_root, bevel=0.01, collection=collection)
        for r_i in range(13):
            rz = 0.28 + r_i * 0.31
            add_cyl(f"{name}_Rung_{r_i}", radius=0.022, depth=0.52, vertices=8, loc=(0.0, 0.0, rz), rot=(0.0, math.pi / 2.0, 0.0), mat=mats["metal_aluminum"], parent=ladder_root, collection=collection)
        objs["ladder"] = ladder_root
    else:
        # Raised Weathered Timber Porch Deck (Z=1.00m) + Posts + Roof Awning
        porch_w = 5.4
        porch_d = 1.65
        add_box(f"{name}_PorchDeck", (porch_w, porch_d, 0.12), loc=(0.0, -porch_d / 2.0, 0.94), mat=mats["wood_porch"], parent=root, bevel=0.02, collection=collection)
        # Pitch-black inner void box underneath the porch so gaps between slats are 100% pure black!
        add_box(f"{name}_UnderVoid", (porch_w - 0.24, porch_d - 0.16, 0.88), loc=(0.0, -porch_d / 2.0 + 0.05, 0.44), mat=mats["void_black"], parent=root, bevel=0.0, collection=collection)

        # Horizontal slatted dark wooden skirting around front & sides of porch with NARROW pitch-black gaps!
        slat_heights = [0.14, 0.33, 0.52, 0.71, 0.87]
        for s_i, sz in enumerate(slat_heights):
            # Left front skirt (left of steps)
            add_box(f"{name}_SlatFL_{s_i}", (1.65, 0.06, 0.11), loc=(-1.85, -porch_d + 0.03, sz), mat=mats["wood_slat"], parent=root, bevel=0.010, collection=collection)
            # Right front skirt (right of steps)
            add_box(f"{name}_SlatFR_{s_i}", (1.65, 0.06, 0.11), loc=(1.85, -porch_d + 0.03, sz), mat=mats["wood_slat"], parent=root, bevel=0.010, collection=collection)
            # Side skirts
            add_box(f"{name}_SlatSideL_{s_i}", (0.06, porch_d, 0.11), loc=(-porch_w / 2.0 + 0.03, -porch_d / 2.0, sz), mat=mats["wood_slat"], parent=root, bevel=0.010, collection=collection)
            add_box(f"{name}_SlatSideR_{s_i}", (0.06, porch_d, 0.11), loc=(porch_w / 2.0 - 0.03, -porch_d / 2.0, sz), mat=mats["wood_slat"], parent=root, bevel=0.010, collection=collection)

        # Porch Columns & Overhang (omit overhang on stretched_facade so 10ft warped door shoots clear into fog!)
        if not stretched_facade:
            for px in (-2.52, -1.05, 1.05, 2.52):
                add_box(f"{name}_Post_{px}", (0.15, 0.15, 2.45), loc=(px, -porch_d + 0.12, 2.22), mat=mats["siding_trim"], parent=root, bevel=0.015, collection=collection)
            add_box(f"{name}_PorchRoof", (porch_w + 0.3, porch_d + 0.35, 0.16), loc=(0.0, -porch_d / 2.0 - 0.05, 3.50), rot=(0.14, 0.0, 0.0), mat=mats["roof_slate"], parent=root, bevel=0.02, collection=collection)

        # EXACTLY FOUR COUNTABLE WOODEN PORCH STEPS (clearly spaced treads + crisp riser shadows!)
        step_w = 1.98
        step_d = 0.36
        for sx in (-step_w / 2.0 - 0.05, step_w / 2.0 + 0.05):
            add_box(f"{name}_Stringer_{sx}", (0.09, 1.75, 0.24), loc=(sx, -2.42, 0.44), rot=(math.radians(27.0), 0.0, 0.0), mat=mats["wood_porch"], parent=root, bevel=0.015, collection=collection)

        step_coords = [
            (1, -3.02, 0.20),
            (2, -2.62, 0.40),
            (3, -2.22, 0.60),
            (4, -1.82, 0.80),
        ]
        for idx, sy, sz in step_coords:
            st = add_box(f"{name}_Step_{idx}", (step_w, step_d, 0.075), loc=(0.0, sy, sz), mat=mats["wood_step"], parent=root, bevel=0.015, collection=collection)
            # Stepped dark riser & recessed pitch-black backing strictly UNDER this step (never protruding in front!)
            add_box(f"{name}_Riser_{idx}", (step_w - 0.06, 0.04, 0.15), loc=(0.0, sy + step_d * 0.36, sz - 0.10), mat=mats["void_black"], parent=root, bevel=0.0, collection=collection)
            objs[f"step_{idx}"] = st

        if include_fifth_step:
            # MUTATED FIFTH STEP: darker, waterlogged glistening rotting timber extending unnaturally after step 4!
            st5 = add_box(f"{name}_Step_5_Mutated", (step_w + 0.06, step_d + 0.08, 0.085), loc=(0.0, -1.40, 1.00), rot=(0.03, -0.02, 0.01), mat=mats["wood_step_wet"], parent=root, bevel=0.018, collection=collection)
            for mx, my, ms in [(-0.55, -1.48, 0.16), (0.38, -1.35, 0.19), (0.68, -1.46, 0.12), (-0.18, -1.30, 0.14)]:
                add_box(f"{name}_Moss_{mx}", (ms, ms * 0.65, 0.016), loc=(mx, my, 1.045), rot=(0.0, 0.0, mx * 2.0), mat=mats["wood_moss"], parent=root, bevel=0.006, collection=collection)
            objs["step_5"] = st5

    return objs


def build_digital_watch(
    name: str,
    mats: dict[str, bpy.types.Material],
    lcd_mat: bpy.types.Material,
    collection: bpy.types.Collection,
    parent: bpy.types.Object | None = None,
) -> dict[str, bpy.types.Object]:
    """Chunky blocky retro black digital wristwatch facing +Z with emissive green LCD face."""
    root = add_empty(f"{name}_Watch", parent=parent, collection=collection)
    # Chunky black strap bands wrapping wrist
    add_box(f"{name}_Strap", (0.20, 0.16, 0.20), loc=(0.0, 0.0, -0.03), mat=mats["watch_body"], parent=root, bevel=0.018, collection=collection)
    # Main octagonal/blocky watch casing
    add_box(f"{name}_Case", (0.24, 0.19, 0.075), loc=(0.0, 0.0, 0.08), mat=mats["watch_body"], parent=root, bevel=0.014, collection=collection)
    # Side metallic buttons
    for bx in (-0.125, 0.125):
        for by in (-0.045, 0.045):
            add_box(f"{name}_Btn_{bx}_{by}", (0.022, 0.026, 0.022), loc=(bx, by, 0.082), mat=mats["watch_metal"], parent=root, bevel=0.004, collection=collection)

    # Crisp UV-mapped LCD plane slightly proud of watch face
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.0, 0.119))
    lcd = bpy.context.active_object
    lcd.name = f"{name}_LCD"
    lcd.scale = (0.185, 0.105, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    lcd.data.materials.append(lcd_mat)
    lcd.parent = root
    for c in list(lcd.users_collection):
        c.objects.unlink(lcd)
    collection.objects.link(lcd)

    return {"root": root, "lcd": lcd}


def build_house_keys(
    name: str,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
) -> bpy.types.Object:
    """Small cluster of shiny metallic silver house keys on a keyring."""
    root = add_empty(f"{name}_Keys", collection=collection)
    # Keyring (flattened torus)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.042, minor_radius=0.007, major_segments=16, minor_segments=8, location=(0.0, 0.0, 0.008))
    ring = bpy.context.active_object
    ring.name = f"{name}_Ring"
    ring.data.materials.append(mats["metal_keys"])
    ring.parent = root
    for c in list(ring.users_collection):
        c.objects.unlink(ring)
    collection.objects.link(ring)

    # 3 distinct metallic keys fanning out cleanly
    for k_i, (ang, k_len) in enumerate([(-0.48, 0.145), (0.12, 0.165), (0.68, 0.135)]):
        kp = add_empty(f"{name}_KeyP_{k_i}", loc=(0.03 * math.cos(ang), 0.03 * math.sin(ang), 0.009 + k_i * 0.006), rot=(0.0, 0.0, ang), parent=root, collection=collection)
        # Key bow (head)
        add_box(f"{name}_KeyBow_{k_i}", (0.048, 0.044, 0.010), loc=(0.025, 0.0, 0.0), mat=mats["metal_keys"], parent=kp, bevel=0.004, collection=collection)
        # Key blade + blocky teeth
        add_box(f"{name}_KeyBlade_{k_i}", (k_len, 0.018, 0.008), loc=(0.045 + k_len / 2.0, 0.0, 0.0), mat=mats["metal_keys"], parent=kp, bevel=0.002, collection=collection)
        add_box(f"{name}_KeyTeeth_{k_i}", (0.045, 0.015, 0.007), loc=(0.045 + k_len * 0.72, -0.014, 0.0), mat=mats["metal_keys"], parent=kp, bevel=0.002, collection=collection)
    return root


def build_pale_fingers(
    name: str,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
) -> dict[str, bpy.types.Object]:
    """Two unnaturally chalk-pale (#DCE2E8), elongated blocky fingers curling over a wooden porch slat."""
    root = add_empty(f"{name}_FingersRoot", collection=collection)
    fingers: dict[str, bpy.types.Object] = {"root": root}
    for f_idx, (fx, f_len, tilt_z) in enumerate([(-0.075, 0.24, 0.06), (0.068, 0.27, -0.05)]):
        base = add_empty(f"{name}_F{f_idx}_Base", loc=(fx, 0.0, 0.0), rot=(0.0, 0.0, tilt_z), parent=root, collection=collection)
        # Proximal phalanx extending outward (-Y)
        add_box(f"{name}_F{f_idx}_Seg1", (0.056, f_len * 0.52, 0.046), loc=(0.0, -f_len * 0.26, 0.0), mat=mats["entity_pale"], parent=base, bevel=0.012, collection=collection)
        # Knuckle joint curling DOWN over the slat edge!
        knuckle = add_empty(f"{name}_F{f_idx}_Knuckle", loc=(0.0, -f_len * 0.50, 0.0), parent=base, collection=collection)
        add_box(f"{name}_F{f_idx}_Seg2", (0.050, f_len * 0.44, 0.042), loc=(0.0, -f_len * 0.22, 0.0), mat=mats["entity_pale"], parent=knuckle, bevel=0.011, collection=collection)
        tip_joint = add_empty(f"{name}_F{f_idx}_Tip", loc=(0.0, -f_len * 0.43, 0.0), parent=knuckle, collection=collection)
        add_box(f"{name}_F{f_idx}_Seg3", (0.044, f_len * 0.34, 0.036), loc=(0.0, -f_len * 0.17, 0.0), mat=mats["entity_pale"], parent=tip_joint, bevel=0.010, collection=collection)
        fingers[f"f{f_idx}_base"] = base
        fingers[f"f{f_idx}_knuckle"] = knuckle
        fingers[f"f{f_idx}_tip"] = tip_joint
    return fingers


def build_night_yard_and_trees(
    name: str,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
    with_streetlight: bool = True,
) -> dict[str, bpy.types.Object]:
    """Night suburban ground, sidewalk, blocky pine silhouettes, drifting fog cards, and sodium streetlight."""
    root = add_empty(f"{name}_Env", collection=collection)
    objs: dict[str, bpy.types.Object] = {"root": root}
    # Ground lawn & concrete sidewalk
    add_box(f"{name}_Ground", (34.0, 30.0, 0.2), loc=(0.0, 2.0, -0.1), mat=mats["grass_night"], parent=root, bevel=0.0, collection=collection)
    add_box(f"{name}_Sidewalk", (26.0, 1.5, 0.06), loc=(0.0, -5.2, 0.03), mat=mats["concrete"], parent=root, bevel=0.01, collection=collection)
    add_box(f"{name}_WalkPath", (1.85, 2.5, 0.05), loc=(0.0, -3.9, 0.025), mat=mats["concrete"], parent=root, bevel=0.01, collection=collection)

    # Stylized blocky dark pine silhouettes framing yard
    tree_spots = [(-5.4, 0.5, 1.1), (-6.8, -2.5, 0.9), (5.5, 0.2, 1.15), (6.9, -2.8, 0.95), (-4.2, 6.2, 1.3), (4.6, 6.5, 1.25)]
    for i, (tx, ty, sc) in enumerate(tree_spots):
        tr = add_empty(f"{name}_Tree_{i}", loc=(tx, ty, 0.0), parent=root, collection=collection)
        tr.scale = (sc, sc, sc)
        add_box(f"{name}_Trunk_{i}", (0.36, 0.36, 1.8), loc=(0.0, 0.0, 0.9), mat=mats["tree_trunk"], parent=tr, bevel=0.02, collection=collection)
        add_box(f"{name}_Fol1_{i}", (1.9, 1.9, 1.3), loc=(0.0, 0.0, 2.1), rot=(0, 0, 0.3), mat=mats["tree_foliage"], parent=tr, bevel=0.05, collection=collection)
        add_box(f"{name}_Fol2_{i}", (1.4, 1.4, 1.2), loc=(0.0, 0.0, 3.2), rot=(0, 0, 0.7), mat=mats["tree_foliage"], parent=tr, bevel=0.05, collection=collection)
        add_box(f"{name}_Fol3_{i}", (0.85, 0.85, 0.9), loc=(0.0, 0.0, 4.1), rot=(0, 0, 0.1), mat=mats["tree_foliage"], parent=tr, bevel=0.04, collection=collection)

    # Off-frame-left sodium-vapor orange streetlight (#FF8C32) casting harsh warm pools!
    if with_streetlight:
        pole_x, pole_y = -4.2, -4.6
        add_cyl(f"{name}_LampPole", radius=0.08, depth=5.6, vertices=8, loc=(pole_x, pole_y, 2.8), mat=mats["pole_dark"], parent=root, collection=collection)
        add_box(f"{name}_LampArm", (1.35, 0.09, 0.09), loc=(pole_x + 0.65, pole_y, 5.5), mat=mats["pole_dark"], parent=root, bevel=0.01, collection=collection)
        add_box(f"{name}_LampHead", (0.42, 0.24, 0.10), loc=(pole_x + 1.25, pole_y, 5.42), mat=mats["sodium_lamp"], parent=root, bevel=0.015, collection=collection)

        ld = bpy.data.lights.new(name=f"{name}_SodiumSpot", type="SPOT")
        ld.color = hex_to_rgba("#FF8C32")[:3]
        ld.energy = 1650.0
        ld.spot_size = math.radians(68.0)
        ld.spot_blend = 0.52
        ld.shadow_soft_size = 0.22
        lobj = bpy.data.objects.new(name=f"{name}_SodiumSpot", object_data=ld)
        lobj.location = (pole_x + 1.25, pole_y + 0.1, 5.32)
        # Aim directly across the 4 porch steps!
        direction = Vector((0.0, -2.2, 0.55)) - lobj.location
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        collection.objects.link(lobj)
        lobj.parent = root
        objs["sodium_light"] = lobj

    return objs
