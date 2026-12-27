"""
Cinematic V2 Material, HDRI World, Lighting, Camera DOF & Compositor helpers
for Blender 5.2 EEVEE Next (`assets/cinematic_3d/MANIFEST.json`).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import bpy
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parents[5]
ASSET_ROOT = REPO_ROOT / "assets" / "cinematic_3d"
MANIFEST = json.loads((ASSET_ROOT / "MANIFEST.json").read_text())

_IMG_CACHE: dict[str, bpy.types.Image] = {}


def clear_image_cache() -> None:
    _IMG_CACHE.clear()


def load_image(rel_or_abs: str | Path, colorspace: str = "sRGB") -> bpy.types.Image:
    p = Path(rel_or_abs)
    if not p.is_absolute():
        p = ASSET_ROOT / p
    key = f"{p}::{colorspace}"
    if key in _IMG_CACHE:
        try:
            if _IMG_CACHE[key].name in bpy.data.images:
                return _IMG_CACHE[key]
        except ReferenceError:
            _IMG_CACHE.pop(key, None)
    img = bpy.data.images.load(str(p), check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    _IMG_CACHE[key] = img
    return img


def setup_eevee_cinematic(
    scene: bpy.types.Scene,
    width: int = 1080,
    height: int = 1920,
    fps: int = 24,
    samples: int = 48,
    glare_threshold: float = 1.15,
) -> None:
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    eevee = scene.eevee
    eevee.taa_render_samples = samples
    for attr, val in (
        ("use_raytracing", True),
        ("use_shadows", True),
        ("use_volumetric_shadows", True),
        ("shadow_resolution_scale", 1.0),
    ):
        if hasattr(eevee, attr):
            setattr(eevee, attr, val)

    # Film-grade AgX color management
    try:
        scene.view_settings.view_transform = "AgX"
        for look_candidate in ("AgX - Punchy", "AgX - Medium High Contrast", "None"):
            try:
                scene.view_settings.look = look_candidate
                break
            except Exception:
                continue
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = 0.05
    scene.view_settings.gamma = 1.0

    # Blender 5.2 Compositor Glare (cinematic soft FOG_GLOW bloom)
    try:
        ng = bpy.data.node_groups.new("CinematicComp", "CompositorNodeTree")
        scene.compositing_node_group = ng
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers")
        glare = ng.nodes.new("CompositorNodeGlare")
        if hasattr(glare, "glare_type"):
            glare.glare_type = "FOG_GLOW"
        elif "Type" in glare.inputs:
            glare.inputs["Type"].default_value = "Bloom" if "Bloom" in [i.identifier for i in glare.inputs["Type"].bl_rna.properties["default_value"].enum_items] else "Fog Glow"
        if "Quality" in glare.inputs:
            try:
                glare.inputs["Quality"].default_value = "High"
            except Exception:
                pass
        if "Threshold" in glare.inputs:
            glare.inputs["Threshold"].default_value = glare_threshold
        elif hasattr(glare, "threshold"):
            glare.threshold = glare_threshold
        if "Size" in glare.inputs:
            glare.inputs["Size"].default_value = 0.72
        elif hasattr(glare, "size"):
            glare.size = 7
        if "Strength" in glare.inputs:
            glare.inputs["Strength"].default_value = 0.55
        elif "Mix" in glare.inputs:
            glare.inputs["Mix"].default_value = -0.35
        out = ng.nodes.new("NodeGroupOutput")
        ng.links.new(rl.outputs["Image"], glare.inputs["Image"])
        ng.links.new(glare.outputs["Image"], out.inputs["Image"])
    except Exception as exc:
        print(f"[warn] Compositor bloom setup skipped: {exc}")


def setup_hdri_world(
    scene: bpy.types.Scene,
    hdri_alias: str,
    strength: float = 1.0,
    rotation_z_deg: float = 0.0,
    bg_tint: tuple[float, float, float] | None = None,
    bg_strength_override: float | None = None,
) -> None:
    """Configure a 2K Poly Haven CC0 HDRI world with independent rotation & optional camera tint."""
    world = bpy.data.worlds.new(f"World_{hdri_alias}")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg_light = nt.nodes.new("ShaderNodeBackground")
    bg_light.inputs["Strength"].default_value = strength

    if hdri_alias == "space":
        bg_light.inputs["Color"].default_value = (0.004, 0.007, 0.018, 1.0)
        bg_light.inputs["Strength"].default_value = 0.35
        nt.links.new(bg_light.outputs["Background"], out.inputs["Surface"])
        return

    hdri_file = MANIFEST["hdri"][hdri_alias]["file"]
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = load_image(hdri_file, colorspace="Linear Rec.709")

    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(rotation_z_deg))
    nt.links.new(texcoord.outputs["Generated"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], env.inputs["Vector"])

    color_out = env.outputs["Color"]
    if bg_tint is not None:
        mix_col = nt.nodes.new("ShaderNodeMix")
        mix_col.data_type = "RGBA"
        mix_col.blend_type = "MULTIPLY"
        mix_col.inputs["Factor"].default_value = 0.55
        mix_col.inputs[7].default_value = (*bg_tint, 1.0)
        nt.links.new(color_out, mix_col.inputs[6])
        color_out = mix_col.outputs[2]

    nt.links.new(color_out, bg_light.inputs["Color"])

    if bg_strength_override is not None:
        lp = nt.nodes.new("ShaderNodeLightPath")
        bg_cam = nt.nodes.new("ShaderNodeBackground")
        bg_cam.inputs["Strength"].default_value = bg_strength_override
        nt.links.new(color_out, bg_cam.inputs["Color"])
        mix_sh = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
        nt.links.new(bg_light.outputs["Background"], mix_sh.inputs[1])
        nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
        nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(bg_light.outputs["Background"], out.inputs["Surface"])


def make_pbr_material(
    name: str,
    pbr_alias: str,
    tint: tuple[float, float, float] | None = None,
    tint_strength: float = 0.75,
    scale: float = 4.0,
    metallic_override: float | None = None,
    roughness_scale: float = 1.0,
    normal_strength: float = 1.0,
    use_box_mapping: bool = True,
) -> bpy.types.Material:
    """Create a rich PBR material from our downloaded Poly Haven 1K texture sets."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs["Object" if use_box_mapping else "UV"], mp.inputs["Vector"])

    maps = MANIFEST["pbr"][pbr_alias]["maps"]

    def _tex(map_key: str, colorspace: str) -> bpy.types.ShaderNodeTexImage:
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = load_image(maps[map_key], colorspace=colorspace)
        if use_box_mapping:
            node.projection = "BOX"
            node.projection_blend = 0.25
        nt.links.new(mp.outputs["Vector"], node.inputs["Vector"])
        return node

    # Base color (+ optional tint + AO)
    if "diffuse" in maps:
        diff = _tex("diffuse", "sRGB")
        col_sock = diff.outputs["Color"]
        if tint is not None:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = tint_strength
            mix.inputs[7].default_value = (*tint, 1.0)
            nt.links.new(col_sock, mix.inputs[6])
            col_sock = mix.outputs[2]
    else:
        # e.g., knit_fabric has AO + Rough + Normal (ideal for tinting any sweater color!)
        rgb = nt.nodes.new("ShaderNodeRGB")
        rgb.outputs[0].default_value = (*(tint or (0.12, 0.34, 0.16)), 1.0)
        col_sock = rgb.outputs[0]

    if "ao" in maps:
        ao = _tex("ao", "Non-Color")
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = 0.45
        nt.links.new(col_sock, mix_ao.inputs[6])
        nt.links.new(ao.outputs["Color"], mix_ao.inputs[7])
        col_sock = mix_ao.outputs[2]

    nt.links.new(col_sock, bsdf.inputs["Base Color"])

    if "rough" in maps:
        r_node = _tex("rough", "Non-Color")
        if abs(roughness_scale - 1.0) > 0.01:
            math_n = nt.nodes.new("ShaderNodeMath")
            math_n.operation = "MULTIPLY"
            math_n.use_clamp = True
            math_n.inputs[1].default_value = roughness_scale
            nt.links.new(r_node.outputs["Color"], math_n.inputs[0])
            nt.links.new(math_n.outputs["Value"], bsdf.inputs["Roughness"])
        else:
            nt.links.new(r_node.outputs["Color"], bsdf.inputs["Roughness"])

    if metallic_override is not None:
        bsdf.inputs["Metallic"].default_value = metallic_override
    elif "metal" in maps:
        m_node = _tex("metal", "Non-Color")
        nt.links.new(m_node.outputs["Color"], bsdf.inputs["Metallic"])

    if "nor_gl" in maps:
        n_tex = _tex("nor_gl", "Non-Color")
        n_map = nt.nodes.new("ShaderNodeNormalMap")
        n_map.inputs["Strength"].default_value = normal_strength
        nt.links.new(n_tex.outputs["Color"], n_map.inputs["Color"])
        nt.links.new(n_map.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def make_stylized_material(
    name: str,
    color: tuple[float, float, float],
    roughness: float = 0.45,
    metallic: float = 0.0,
    subsurface: float = 0.0,
    coat: float = 0.0,
    emission: tuple[float, float, float] | None = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if subsurface > 0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.03
    if coat > 0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        if "Coat Roughness" in bsdf.inputs:
            bsdf.inputs["Coat Roughness"].default_value = 0.15
    if emission is not None and emission_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_face_decal_material(face_key: str) -> bpy.types.Material:
    """Transparent 2D Cartoon Face Decal material (`BLENDED`, no shadow casting)."""
    mat_name = f"FaceDecal_{face_key}"
    if mat_name in bpy.data.materials:
        return bpy.data.materials[mat_name]
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_image(MANIFEST["faces_2d"][face_key], colorspace="sRGB")
    tex.extension = "CLIP"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 0.28
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.35
    return mat


def make_aurora_material(name: str = "AuroraRibbon") -> bpy.types.Material:
    """Translucent glowing green-teal-violet Aurora Borealis ribbon shader."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

    # Vertical color gradient: bright emerald green -> cyan -> magenta top
    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    e0 = ramp_col.color_ramp.elements[0]
    e0.position, e0.color = 0.05, (0.08, 1.0, 0.45, 1.0)
    e1 = ramp_col.color_ramp.elements[1]
    e1.position, e1.color = 0.92, (0.45, 0.12, 0.95, 1.0)
    e_mid = ramp_col.color_ramp.elements.new(0.45)
    e_mid.color = (0.05, 0.85, 0.82, 1.0)
    nt.links.new(sep.outputs["Y"], ramp_col.inputs["Fac"])

    # Curtain streaks using stretched noise along X
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (14.0, 1.2, 1.0)
    nt.links.new(tc.outputs["UV"], mapping.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 4.0
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    # Vertical alpha fade (soft top & bottom)
    ramp_y = nt.nodes.new("ShaderNodeValToRGB")
    ramp_y.color_ramp.elements[0].position, ramp_y.color_ramp.elements[0].color = 0.0, (0, 0, 0, 1)
    ramp_y.color_ramp.elements[1].position, ramp_y.color_ramp.elements[1].color = 1.0, (0, 0, 0, 1)
    ym = ramp_y.color_ramp.elements.new(0.28)
    ym.color = (0.9, 0.9, 0.9, 1)
    ym2 = ramp_y.color_ramp.elements.new(0.68)
    ym2.color = (0.35, 0.35, 0.35, 1)
    nt.links.new(sep.outputs["Y"], ramp_y.inputs["Fac"])

    mult = nt.nodes.new("ShaderNodeMath")
    mult.operation = "MULTIPLY"
    nt.links.new(noise.outputs["Fac"], mult.inputs[0])
    nt.links.new(ramp_y.outputs["Color"], mult.inputs[1])

    nt.links.new(ramp_col.outputs["Color"], emit.inputs["Color"])
    emit.inputs["Strength"].default_value = 4.5
    nt.links.new(mult.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_camera(
    name: str,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    lens_mm: float = 50.0,
    fstop: float | None = 2.4,
    roll_deg: float = 0.0,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens_mm
    cam_data.clip_start = 0.05
    cam_data.clip_end = 500.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = Vector(location)

    direction = Vector(target) - cam_obj.location
    rot_quat = direction.to_track_quat("-Z", "Y")
    cam_obj.rotation_euler = rot_quat.to_euler()
    if abs(roll_deg) > 0.01:
        cam_obj.rotation_euler.rotate_axis("Z", math.radians(roll_deg))

    if fstop is not None:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_distance = direction.length
        cam_data.dof.aperture_fstop = fstop
    return cam_obj


def add_sun_light(
    name: str,
    rotation_deg: tuple[float, float, float],
    energy: float = 3.5,
    color: tuple[float, float, float] = (1.0, 0.86, 0.68),
    angle_deg: float = 2.5,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(obj)
    obj.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    return obj


def add_area_light(
    name: str,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    energy: float = 120.0,
    color: tuple[float, float, float] = (1.0, 0.9, 0.8),
    size: float = 2.0,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.color = color
    ld.size = size
    obj = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(obj)
    obj.location = Vector(location)
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return obj
