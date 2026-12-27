"""
Blender 5.2 EEVEE Procedural 3D Renderer for "IN THIS TOWN" — Episode 01: "THE FIFTH STEP".

Reads `episodes/itt01_the_fifth_step/build/shot_timeline.json` and renders:
  --mode stills : 8 preview keyframes (1080x1920) for visual QA (~20s total)
  --mode full   : Full 30fps animated frame sequence -> FFmpeg CRF 14 MP4 (`ep01_3d_base.mp4`)

Run via:
  blender -b --python render_ep01_fifth_step.py -- --timeline <shot_timeline.json> --mode stills
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import bpy
from mathutils import Vector

# Ensure sibling shared_assets.py is importable inside Blender Python
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from shared_assets import (  # noqa: E402
    add_box,
    add_empty,
    build_blocky_character,
    build_digital_watch,
    build_house_keys,
    build_night_yard_and_trees,
    build_pale_fingers,
    build_suburban_house_porch,
    create_palette_materials,
    hex_to_rgba,
    make_fog_card_mat,
    make_image_emission_mat,
)


def parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--timeline", required=True, help="Path to shot_timeline.json")
    p.add_argument("--mode", choices=["stills", "full"], default="stills")
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--start-frame", type=int, default=0)
    p.add_argument("--end-frame", type=int, default=-1)
    p.add_argument("--no-encode", action="store_true")
    args, _ = p.parse_known_args(argv)
    return args


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_world_and_render(scene: bpy.types.Scene, width: int, height: int, fps: int, samples: int) -> None:
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = samples
    if hasattr(scene.eevee, "use_shadows"):
        scene.eevee.use_shadows = True

    # Midnight navy sky (#0A0F1E) + subtle low-end moonlight fill
    world = bpy.data.worlds.new("MidnightWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = hex_to_rgba("#0A0F1E")
    bg.inputs["Strength"].default_value = 0.55
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_light(
    name: str,
    ltype: str,
    color_hex: str,
    energy: float,
    loc: tuple[float, float, float],
    target: tuple[float, float, float] | None = None,
    spot_deg: float = 60.0,
    spot_blend: float = 0.5,
    radius: float = 0.2,
    collection: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name=name, type=ltype)
    ld.color = hex_to_rgba(color_hex)[:3]
    ld.energy = energy
    if ltype == "SPOT":
        ld.spot_size = math.radians(spot_deg)
        ld.spot_blend = spot_blend
        ld.shadow_soft_size = radius
    elif ltype == "POINT":
        ld.shadow_soft_size = radius
    elif ltype == "AREA":
        ld.size = radius
    lobj = bpy.data.objects.new(name=name, object_data=ld)
    lobj.location = loc
    if target is not None:
        d = Vector(target) - Vector(loc)
        lobj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    (collection or bpy.context.scene.collection).objects.link(lobj)
    return lobj


def add_camera(
    name: str,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    lens: float = 38.0,
    roll_deg: float = 0.0,
    dof_dist: float | None = None,
    fstop: float = 2.8,
    collection: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    cd = bpy.data.cameras.new(name=name)
    cd.lens = lens
    cd.clip_start = 0.02
    cd.clip_end = 100.0
    if dof_dist is not None:
        cd.dof.use_dof = True
        cd.dof.focus_distance = dof_dist
        cd.dof.aperture_fstop = fstop
    cobj = bpy.data.objects.new(name=name, object_data=cd)
    cobj.location = loc
    d = Vector(target) - Vector(loc)
    q = d.to_track_quat("-Z", "Y")
    cobj.rotation_euler = q.to_euler()
    if abs(roll_deg) > 1e-4:
        cobj.rotation_mode = "XYZ"
        # Apply local Z camera roll for Dutch angle!
        rot_mat = q.to_matrix() @ Vector((0, 0, 1)).rotation_difference(Vector((0, 0, 1))).to_matrix()
        from mathutils import Matrix
        m = q.to_matrix().to_4x4() @ Matrix.Rotation(math.radians(roll_deg), 4, "Z")
        cobj.rotation_euler = m.to_euler()
    (collection or bpy.context.scene.collection).objects.link(cobj)
    return cobj


def add_fog_bank(
    name: str,
    fog_mat: bpy.types.Material,
    spots: list[tuple[float, float, float, float, float]],
    collection: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Soft layered translucent gray ground fog planes (#9BA4B0) that read crisply in EEVEE."""
    planes: list[bpy.types.Object] = []
    for i, (fx, fy, fz, fw, fh) in enumerate(spots):
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(fx, fy, fz), rotation=(math.pi / 2.0, 0.0, 0.0))
        pl = bpy.context.active_object
        pl.name = f"{name}_Fog_{i}"
        pl.scale = (fw, fh, 1.0)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        pl.data.materials.append(fog_mat)
        for c in list(pl.users_collection):
            c.objects.unlink(pl)
        collection.objects.link(pl)
        planes.append(pl)
    return planes


def add_starfield(name: str, collection: bpy.types.Collection, y_plane: float = 16.0, z_min: float = 6.0, z_max: float = 18.0) -> None:
    star_mat = bpy.data.materials.new(name=f"{name}_StarMat")
    star_mat.use_nodes = True
    bsdf = next(n for n in star_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.85, 0.92, 1.0, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 6.0
    for i in range(28):
        sx = ((i * 73 + 19) % 24) - 12.0
        sz = z_min + ((i * 37 + 11) % 100) / 100.0 * (z_max - z_min)
        add_box(f"{name}_Star_{i}", (0.06, 0.06, 0.06), loc=(sx, y_plane, sz), mat=star_mat, bevel=0.0, collection=collection)


def set_collection_visibility(col_map: dict[str, bpy.types.Collection], active_key: str) -> None:
    for key, col in col_map.items():
        hide = key != active_key
        col.hide_render = hide
        col.hide_viewport = hide


def build_all_shots(timeline: dict) -> tuple[dict[str, bpy.types.Collection], dict[str, dict]]:
    scene = bpy.context.scene
    mats = create_palette_materials()
    fog_mat = make_fog_card_mat("Ep01FogMat", alpha=0.26)
    fog_thick_mat = make_fog_card_mat("Ep01ThickFogMat", alpha=0.44)

    lcd_tex = timeline["lcdTextures"]
    mat_1159_on = make_image_emission_mat("LCD_1159_ON", lcd_tex["1159_on"], strength=3.4)
    mat_1159_off = make_image_emission_mat("LCD_1159_OFF", lcd_tex["1159_off"], strength=3.4)
    mat_1201_on = make_image_emission_mat("LCD_1201_ON", lcd_tex["1201_on"], strength=3.4)

    cols: dict[str, bpy.types.Collection] = {}
    handles: dict[str, dict] = {}

    def make_col(key: str) -> bpy.types.Collection:
        c = bpy.data.collections.new(f"Col_{key}")
        scene.collection.children.link(c)
        cols[key] = c
        return c

    # =========================================================================
    # SHOT 1 — THE FOUR-STEP RULE (Low-angle static + sodium streetlight + 4 countable steps)
    # =========================================================================
    c1 = make_col("shot1")
    build_night_yard_and_trees("S1", mats, c1, with_streetlight=True)
    h1 = build_suburban_house_porch("S1_House", mats, c1, torn_porch=False, include_fifth_step=False)
    # Warm porch bulb + cold midnight navy rim light
    l1_bulb = add_light("S1_PorchLight", "POINT", "#FFB866", 75.0, (0.0, -0.35, 3.25), radius=0.18, collection=c1)
    add_light("S1_Moon", "AREA", "#3B5B8C", 180.0, (4.5, -5.5, 6.5), target=(0.0, -1.5, 1.0), radius=4.0, collection=c1)
    fogs1 = add_fog_bank("S1", fog_mat, [(-1.2, -3.5, 0.35, 4.8, 0.9), (1.3, -3.8, 0.28, 4.4, 0.8), (0.0, -4.2, 0.22, 5.5, 0.7)], c1)
    # Low-angle slightly elevated so ALL FOUR wooden steps read unmistakably 1-2-3-4 + slatted pitch-black gaps!
    cam1 = add_camera("Cam_S1", loc=(0.42, -6.45, 1.18), target=(0.0, -2.15, 0.92), lens=36.0, collection=c1)
    sodium1 = next(o for o in c1.objects if o.name.endswith("SodiumSpot"))
    handles["shot1"] = {"cam": cam1, "sodium": sodium1, "fogs": fogs1, "bulb_light": l1_bulb, "house": h1}

    # =========================================================================
    # SHOT 2A — CLIMBING BLIND (Neighbor head craned 90 deg straight up at starry sky)
    # =========================================================================
    c2a = make_col("shot2a")
    build_night_yard_and_trees("S2A", mats, c2a, with_streetlight=True)
    build_suburban_house_porch("S2A_House", mats, c2a, torn_porch=False, include_fifth_step=False)
    add_starfield("S2A", c2a, y_plane=12.0, z_min=4.5, z_max=14.0)
    add_light("S2A_PorchLight", "POINT", "#FFB866", 70.0, (0.0, -0.35, 3.25), radius=0.18, collection=c2a)
    add_light("S2A_RimOrange", "SPOT", "#FF8C32", 950.0, (-3.6, -4.2, 4.2), target=(0.0, -2.3, 1.8), spot_deg=52.0, collection=c2a)
    add_light("S2A_Moon", "AREA", "#4468A0", 210.0, (4.0, -4.0, 5.5), target=(0.0, -2.2, 1.5), radius=3.5, collection=c2a)
    add_fog_bank("S2A", fog_mat, [(0.0, -3.7, 0.35, 5.0, 0.9)], c2a)

    neighbor = build_blocky_character(
        "Neighbor", mats, c2a,
        shirt_mat_key="robe_dark", pants_mat_key="pants_dgray", hair_mat_key="hair_charcoal",
        terrified_eyes=True, scale=0.96,
    )
    # Neighbor faces +Y (climbing UP stairs toward door) with head cranked rigidly BACKWARD 84 deg straight at the sky!
    neighbor["root"].rotation_euler = (0.0, 0.0, math.pi)
    neighbor["neck"].rotation_euler = (math.radians(-82.0), 0.0, 0.0)
    # Arms raised slightly forward/outward feeling blindly in the dark
    neighbor["arm_L"].rotation_euler = (math.radians(38.0), math.radians(-16.0), 0.0)
    neighbor["arm_R"].rotation_euler = (math.radians(34.0), math.radians(16.0), 0.0)

    cam2a = add_camera("Cam_S2A", loc=(2.45, -3.55, 1.55), target=(0.0, -2.55, 1.48), lens=44.0, collection=c2a)
    handles["shot2a"] = {"cam": cam2a, "neighbor": neighbor}

    # =========================================================================
    # SHOT 2B — MACRO INSERT: 11:59 (Glowing phosphor-green digital watch + blinking colon)
    # =========================================================================
    c2b = make_col("shot2b")
    # Blocky dark wrist & slate-blue hoodie forearm sleeve entering frame cleanly
    wrist2b = add_empty("S2B_Wrist", loc=(0.0, 0.0, 0.0), rot=(0.0, math.radians(-8.0), math.radians(6.0)), collection=c2b)
    add_box("S2B_Sleeve", (0.72, 0.24, 0.22), loc=(-0.44, 0.0, 0.0), mat=mats["hoodie_slate"], parent=wrist2b, bevel=0.025, collection=c2b)
    add_box("S2B_Forearm", (0.28, 0.17, 0.16), loc=(0.04, 0.0, 0.0), mat=mats["skin_warm"], parent=wrist2b, bevel=0.02, collection=c2b)
    add_box("S2B_Hand", (0.20, 0.19, 0.13), loc=(0.24, 0.0, -0.01), mat=mats["skin_warm"], parent=wrist2b, bevel=0.022, collection=c2b)
    watch2b = build_digital_watch("S2B", mats, mat_1159_on, c2b, parent=wrist2b)

    # Local glowing green phosphor bounce light + soft orange streetlight rim on watch casing
    add_light("S2B_GreenGlow", "POINT", "#7CFF9B", 6.5, (0.0, -0.03, 0.24), radius=0.08, collection=c2b)
    add_light("S2B_RimOrange", "SPOT", "#FF8C32", 45.0, (-0.75, 0.65, 0.65), target=(0.0, 0.0, 0.08), spot_deg=45.0, collection=c2b)
    add_light("S2B_FillBlue", "AREA", "#24385A", 14.0, (0.6, -0.5, 0.7), target=(0.0, 0.0, 0.0), radius=0.8, collection=c2b)
    add_fog_bank("S2B", fog_thick_mat, [(0.0, 0.0, -0.65, 3.2, 3.2)], c2b)
    cam2b = add_camera("Cam_S2B", loc=(0.0, -0.04, 0.86), target=(0.0, 0.0, 0.09), lens=50.0, dof_dist=0.77, fstop=2.4, collection=c2b)
    handles["shot2b"] = {"cam": cam2b, "watch": watch2b, "wrist": wrist2b, "mat_on": mat_1159_on, "mat_off": mat_1159_off}

    # =========================================================================
    # SHOT 3 — OLD MAN MILLER'S LADDER (Torn-out porch, bare dirt, aluminum ladder to 2nd floor)
    # =========================================================================
    c3 = make_col("shot3")
    build_night_yard_and_trees("S3", mats, c3, with_streetlight=False)
    build_suburban_house_porch("S3_House", mats, c3, torn_porch=True, include_fifth_step=False)
    add_starfield("S3", c3, y_plane=16.0, z_min=6.5, z_max=16.0)
    # Cold blue moonlight illuminating the shiny aluminum ladder & bare dirt patch!
    add_light("S3_MoonKey", "SPOT", "#78A6E8", 2400.0, (-4.5, -7.2, 8.8), target=(0.0, -0.8, 2.2), spot_deg=62.0, radius=0.45, collection=c3)
    add_light("S3_MoonFill", "AREA", "#355382", 260.0, (5.5, -6.0, 5.2), target=(0.0, -0.5, 2.0), radius=5.0, collection=c3)
    add_light("S3_LadderRim", "POINT", "#A8C8F5", 95.0, (1.1, -2.2, 2.6), radius=0.35, collection=c3)
    add_fog_bank("S3", fog_mat, [(-1.8, -3.5, 0.4, 5.5, 1.0), (1.8, -3.8, 0.35, 5.2, 1.0), (0.0, -4.6, 0.25, 6.2, 0.8)], c3)

    miller = build_blocky_character(
        "Miller", mats, c3,
        shirt_mat_key="miller_shirt", pants_mat_key="pants_dgray", hair_mat_key="miller_hair",
        terrified_eyes=False, suspenders=True, scale=0.84,
    )
    # Face +Y (facing house/ladder), leaned parallel to ladder pitch (-20.5 deg)
    miller["root"].rotation_euler = (math.radians(-20.5), 0.0, math.pi)
    cam3 = add_camera("Cam_S3", loc=(-2.25, -8.55, 1.95), target=(0.15, -0.5, 2.35), lens=35.0, collection=c3)
    handles["shot3"] = {"cam": cam3, "miller": miller}

    # =========================================================================
    # SHOT 4 — DROPPED KEYS AT 12:01 (Top-down wooden planks, bouncing silver keys + 12:01 wrist)
    # =========================================================================
    c4 = make_col("shot4")
    # Dark damp weathered porch wooden planks deck right underneath camera
    for p_i in range(7):
        add_box(f"S4_Plank_{p_i}", (2.6, 0.22, 0.08), loc=(0.0, -0.72 + p_i * 0.24, -0.04), mat=mats["wood_porch"], bevel=0.012, collection=c4)
    # Pitch-black gap strips between planks
    add_box("S4_UnderDark", (3.0, 2.2, 0.05), loc=(0.0, 0.0, -0.09), mat=mats["void_black"], bevel=0.0, collection=c4)

    keys4 = build_house_keys("S4", mats, c4)
    keys4.scale = (1.35, 1.35, 1.35)
    keys4.location = (0.14, 0.16, 0.01)

    # Narrator's blocky wrist (slate-blue hoodie cuff visible!) entering from bottom-left!
    wrist4 = add_empty("S4_Wrist", loc=(-0.22, -0.34, 0.34), rot=(0.0, 0.0, math.radians(24.0)), collection=c4)
    add_box("S4_Sleeve", (0.72, 0.23, 0.21), loc=(-0.44, 0.0, 0.0), mat=mats["hoodie_slate"], parent=wrist4, bevel=0.024, collection=c4)
    add_box("S4_Forearm", (0.28, 0.165, 0.155), loc=(0.04, 0.0, 0.0), mat=mats["skin_warm"], parent=wrist4, bevel=0.018, collection=c4)
    add_box("S4_Hand", (0.20, 0.18, 0.12), loc=(0.24, 0.0, -0.01), mat=mats["skin_warm"], parent=wrist4, bevel=0.02, collection=c4)
    watch4 = build_digital_watch("S4", mats, mat_1201_on, c4, parent=wrist4)

    # Lighting: Warm orange streetlight rim reflecting sharply off silver keys + eerie green watch glow (balanced, zero blowout!)
    add_light("S4_StreetOrange", "SPOT", "#FF8C32", 42.0, (-0.95, 0.85, 1.35), target=(0.12, 0.12, 0.0), spot_deg=55.0, radius=0.18, collection=c4)
    add_light("S4_KeySparkle", "POINT", "#DCE8FF", 5.5, (0.35, 0.25, 0.62), radius=0.14, collection=c4)
    l4_green = add_light("S4_GreenWatch", "POINT", "#7CFF9B", 4.8, (-0.06, -0.20, 0.54), radius=0.08, collection=c4)
    cam4 = add_camera("Cam_S4", loc=(0.0, -0.04, 1.52), target=(0.0, -0.04, 0.06), lens=42.0, collection=c4)
    handles["shot4"] = {"cam": cam4, "keys": keys4, "wrist": wrist4, "green_light": l4_green}

    # =========================================================================
    # SHOT 5 — THE FIFTH STEP (POV looking down at chunky black boots: Steps 1-4 dry -> Step 5 WET ROT!)
    # =========================================================================
    c5 = make_col("shot5")
    build_night_yard_and_trees("S5", mats, c5, with_streetlight=True)
    h5 = build_suburban_house_porch("S5_House", mats, c5, torn_porch=False, include_fifth_step=True)
    # POV Narrator's lower legs & chunky black boots (separate roots for exact footfall animation!)
    boot_L = add_empty("S5_BootL", loc=(-0.19, -3.02, 0.24), collection=c5)
    add_box("S5_LegL", (0.20, 0.20, 0.72), loc=(0.0, 0.05, 0.46), mat=mats["pants_dgray"], parent=boot_L, bevel=0.022, collection=c5)
    add_box("S5_ShoeL", (0.24, 0.39, 0.22), loc=(0.0, 0.10, 0.11), mat=mats["boots_black"], parent=boot_L, bevel=0.025, collection=c5)

    boot_R = add_empty("S5_BootR", loc=(0.19, -3.42, 0.04), collection=c5)
    add_box("S5_LegR", (0.20, 0.20, 0.72), loc=(0.0, 0.05, 0.46), mat=mats["pants_dgray"], parent=boot_R, bevel=0.022, collection=c5)
    add_box("S5_ShoeR", (0.24, 0.39, 0.22), loc=(0.0, 0.10, 0.11), mat=mats["boots_black"], parent=boot_R, bevel=0.025, collection=c5)

    # Extra wet specular rim light aimed right at the mutated wet 5th step so it GLISTENS unnaturally!
    add_light("S5_WetGlint", "SPOT", "#8CB6E8", 320.0, (0.4, -0.3, 2.35), target=(0.0, -1.42, 1.02), spot_deg=42.0, radius=0.14, collection=c5)
    add_light("S5_OrangeSteps", "SPOT", "#FF8C32", 620.0, (-2.6, -3.8, 3.2), target=(0.0, -2.2, 0.55), spot_deg=58.0, radius=0.22, collection=c5)
    cam5 = add_camera("Cam_S5", loc=(0.0, -3.55, 1.75), target=(0.0, -2.80, 0.22), lens=32.0, collection=c5)
    handles["shot5"] = {"cam": cam5, "boot_L": boot_L, "boot_R": boot_R, "step_5": h5["step_5"]}

    # =========================================================================
    # SHOT 6 — THE STRETCHED DOOR & DEAD LIGHT (Door stretched 10ft into fog -> bulb flickers & POPS OUT!)
    # =========================================================================
    c6 = make_col("shot6")
    build_night_yard_and_trees("S6", mats, c6, with_streetlight=False)
    h6 = build_suburban_house_porch("S6_House", mats, c6, torn_porch=False, stretched_facade=True, include_fifth_step=True)
    add_starfield("S6", c6, y_plane=14.0, z_min=8.0, z_max=18.0)

    # Bare warm porch bulb light high above the stranded door (Z = 6.76m!)
    l6_bulb = add_light("S6_BulbLight", "POINT", "#FFB357", 290.0, (0.0, -0.45, 6.62), radius=0.15, collection=c6)
    # Oppressive dark blue-black moonlight that stays when bulb dies (giving eerie gloom silhouette!)
    add_light("S6_GloomMoon", "AREA", "#243A64", 110.0, (4.0, -6.0, 9.0), target=(0.0, 0.0, 4.5), radius=5.0, collection=c6)
    fogs6 = add_fog_bank(
        "S6", fog_thick_mat,
        [(-1.2, -1.5, 4.6, 5.5, 2.4), (1.3, -1.8, 5.8, 5.8, 2.6), (0.0, -2.2, 3.0, 6.2, 1.8), (0.0, -2.5, 1.2, 5.5, 1.2)],
        c6,
    )
    cam6 = add_camera("Cam_S6", loc=(0.0, -3.9, 1.45), target=(0.0, -0.1, 4.85), lens=26.0, collection=c6)
    handles["shot6"] = {"cam": cam6, "bulb": h6["bulb"], "bulb_light": l6_bulb, "mat_on": mats["bulb_on"], "mat_off": mats["bulb_off"], "fogs": fogs6}

    # =========================================================================
    # SHOT 7 — BENEATH THE WOOD (Dutch-angle slow push-in toward porch slats + 2 pale fingers curling!)
    # =========================================================================
    c7 = make_col("shot7")
    build_night_yard_and_trees("S7", mats, c7, with_streetlight=False)
    build_suburban_house_porch("S7_House", mats, c7, torn_porch=False, include_fifth_step=False)

    # Place Entity's 2 chalk-pale elongated blocky fingers right inside the dark gap between Slat 2 (Z=0.52) and Slat 3 (Z=0.71)!
    fingers7 = build_pale_fingers("S7_Entity", mats, c7)
    fingers7["root"].location = (-1.85, -1.48, 0.61)

    # Cold blue-white rim light kissing ONLY the wooden slats & the chalk-pale fingers while interior remains PITCH BLACK!
    add_light("S7_ColdRim", "SPOT", "#C8DCF2", 85.0, (-2.65, -2.75, 1.55), target=(-1.85, -1.62, 0.56), spot_deg=44.0, radius=0.12, collection=c7)
    add_light("S7_FaintSodium", "POINT", "#FF8C32", 18.0, (-3.4, -2.8, 0.90), radius=0.25, collection=c7)
    fogs7 = add_fog_bank("S7", fog_thick_mat, [(-1.85, -2.25, 0.16, 2.4, 0.45), (-1.45, -2.15, 0.12, 2.0, 0.38)], c7)
    cam7 = add_camera("Cam_S7", loc=(-1.85, -3.32, 0.58), target=(-1.85, -1.62, 0.54), lens=42.0, roll_deg=10.5, collection=c7)
    handles["shot7"] = {"cam": cam7, "fingers": fingers7, "fogs": fogs7}

    return cols, handles


def update_frame_state(
    frame: int,
    fps: int,
    timeline: dict,
    cols: dict[str, bpy.types.Collection],
    handles: dict[str, dict],
) -> bool:
    """Update exact shot visibility, camera motion, lights, and character poses for `frame`. Returns True if smash-cut black."""
    ts = frame / fps
    beats = timeline["beats"]
    smash_frame = int(beats["smash_cut_frame"])
    if frame >= smash_frame:
        return True  # Instant smash-cut to pure solid black!

    # Find active shot
    active_shot = timeline["shots"][0]
    for sh in timeline["shots"]:
        if sh["startFrame"] <= frame < sh["endFrame"]:
            active_shot = sh
            break

    sid = active_shot["id"]
    local_u = (frame - active_shot["startFrame"]) / max(1, active_shot["endFrame"] - active_shot["startFrame"])
    scene = bpy.context.scene

    if sid == "shot1_porch_rule":
        set_collection_visibility(cols, "shot1")
        h = handles["shot1"]
        scene.camera = h["cam"]
        # Subtle micro-handheld drift + sodium streetlight gentle electrical flicker
        h["cam"].location = (0.42 + 0.035 * math.sin(ts * 1.4), -6.45 + 0.04 * math.cos(ts * 0.9), 1.18 + 0.02 * math.sin(ts * 1.9))
        flick = 1650.0 * (0.94 + 0.06 * math.sin(ts * 37.0) - (0.35 if 1.65 < ts < 1.76 else 0.0))
        h["sodium"].data.energy = flick
        for idx, fg in enumerate(h["fogs"]):
            fg.location.x += 0.004 * (1 if idx % 2 == 0 else -1)

    elif sid in ("shot2a_climb_blind", "shot2a_climb_blind_2"):
        set_collection_visibility(cols, "shot2a")
        h = handles["shot2a"]
        scene.camera = h["cam"]
        # Map progress continuously across the whole Shot 2A span (steps 1 -> 4!)
        s2_start = timeline["shots"][1]["startSec"]
        s2_end = timeline["shots"][3]["endSec"] if len(timeline["shots"]) > 3 and "shot2a" in timeline["shots"][3]["id"] else active_shot["endSec"]
        u = max(0.0, min(1.0, (ts - s2_start) / max(0.1, s2_end - s2_start)))
        # Neighbor climbs awkwardly up the 4 porch steps (Y: -3.02 -> -1.55, Z: 0.20 -> 0.95)
        ny = -3.02 + u * 1.52
        nz = 0.20 + u * 0.78 + abs(math.sin(u * math.pi * 4.0)) * 0.06
        nb = h["neighbor"]
        nb["root"].location = (0.0, ny, nz)
        stride = math.sin(u * math.pi * 4.0)
        nb["leg_L"].rotation_euler = (math.radians(stride * 34.0), 0.0, 0.0)
        nb["leg_R"].rotation_euler = (math.radians(-stride * 34.0), 0.0, 0.0)
        # Head stays cranked rigidly BACKWARD -84 deg straight up at the starry sky!
        nb["neck"].rotation_euler = (math.radians(-84.0 + 3.0 * math.sin(ts * 6.0)), 0.0, 0.0)
        # Medium side-tracking camera follows upward alongside neighbor
        h["cam"].location = (2.35, ny - 0.85, nz + 1.28)
        d = Vector((0.0, ny + 0.05, nz + 1.25)) - h["cam"].location
        h["cam"].rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

    elif sid == "shot2b_watch_1159":
        set_collection_visibility(cols, "shot2b")
        h = handles["shot2b"]
        scene.camera = h["cam"]
        # Blink colon OFF once cleanly in middle of insert
        colon_off = 0.42 < local_u < 0.60
        h["watch"]["lcd"].data.materials[0] = h["mat_off"] if colon_off else h["mat_on"]
        # Subtle breathing wrist push-in
        h["cam"].location = (0.0, -0.04, 0.86 - local_u * 0.07)

    elif sid == "shot3_miller_ladder":
        set_collection_visibility(cols, "shot3")
        h = handles["shot3"]
        scene.camera = h["cam"]
        # Old Man Miller climbs steadily & hastily upward along the shiny aluminum ladder toward 2nd-story window!
        climb = 1.15 + local_u * 1.95
        ang = math.radians(20.5)
        mx = 0.0
        my = -1.48 + climb * math.sin(ang) - 0.24
        mz = climb * math.cos(ang)
        m = h["miller"]
        m["root"].location = (mx, my, mz)
        cyc = math.sin(local_u * math.pi * 7.0)
        m["arm_L"].rotation_euler = (math.radians(-115.0 + cyc * 28.0), 0.0, 0.0)
        m["arm_R"].rotation_euler = (math.radians(-115.0 - cyc * 28.0), 0.0, 0.0)
        m["leg_L"].rotation_euler = (math.radians(cyc * 30.0), 0.0, 0.0)
        m["leg_R"].rotation_euler = (math.radians(-cyc * 30.0), 0.0, 0.0)

    elif sid == "shot4_keys_1201":
        set_collection_visibility(cols, "shot4")
        h = handles["shot4"]
        scene.camera = h["cam"]
        t_keys = float(beats["t_keys"])
        t_1201 = float(beats["t_1201"])

        # Keys drop and bounce onto wooden planks synced strictly to "dropped my keys"!
        dt_k = ts - t_keys
        if dt_k < -0.15:
            h["keys"].location = (0.14, 0.16, 1.55)
        elif dt_k < 0.0:
            u_fall = (dt_k + 0.15) / 0.15
            h["keys"].location = (0.14, 0.16, 1.55 * (1.0 - u_fall * u_fall) + 0.01)
            h["keys"].rotation_euler = (0.0, 0.0, u_fall * 2.2)
        elif dt_k < 0.28:
            b = dt_k / 0.28
            h["keys"].location = (0.14 + 0.03 * b, 0.16 - 0.02 * b, 0.01 + abs(math.sin(b * math.pi * 2.0)) * 0.14 * (1.0 - b))
            h["keys"].rotation_euler = (0.0, 0.0, 2.2 + 0.4 * b)
        else:
            h["keys"].location = (0.17, 0.14, 0.01)
            h["keys"].rotation_euler = (0.0, 0.0, 2.6)

        # Narrator's blocky wrist (slate-blue hoodie cuff) enters bottom-left & rotates into readable center-lower focus on "12:01"!
        u_w = max(0.0, min(1.0, (ts - (t_1201 - 0.55)) / 0.65))
        ease_w = u_w * u_w * (3.0 - 2.0 * u_w)
        h["wrist"].location = (-0.58 + 0.52 * ease_w, -0.52 + 0.30 * ease_w, 0.34)
        h["wrist"].rotation_euler = (math.radians(28.0 * (1.0 - ease_w)), math.radians(-16.0 * (1.0 - ease_w)), math.radians(12.0))
        h["green_light"].location = (h["wrist"].location.x + 0.02, h["wrist"].location.y, 0.54)

    elif sid == "shot5_fifth_step":
        set_collection_visibility(cols, "shot5")
        h = handles["shot5"]
        scene.camera = h["cam"]
        t1, t2, t3, t4, t5 = float(beats["t_one"]), float(beats["t_two"]), float(beats["t_three"]), float(beats["t_four"]), float(beats["t_fifth"])

        # Step positions (Y, Z) for steps 1, 2, 3, 4, and the mutated wet 5th step!
        # L boot hits 1 & 3; R boot hits 2, 4, and 5!
        def smooth_interp(t_cur: float, t_a: float, t_b: float) -> float:
            if t_cur <= t_a:
                return 0.0
            if t_cur >= t_b:
                return 1.0
            u = (t_cur - t_a) / max(1e-4, t_b - t_a)
            return u * u * (3.0 - 2.0 * u)

        # Boot L: ground (-3.45, 0.0) -> Step 1 (-3.02, 0.24) on t1 -> Step 3 (-2.22, 0.64) on t3
        u_l1 = smooth_interp(ts, t1 - 0.25, t1)
        u_l3 = smooth_interp(ts, t3 - 0.28, t3)
        ly = -3.45 + u_l1 * 0.43 + u_l3 * 0.80
        lz = 0.0 + u_l1 * 0.24 + u_l3 * 0.40 + math.sin(u_l1 * math.pi) * 0.14 + math.sin(u_l3 * math.pi) * 0.16
        h["boot_L"].location = (-0.21, ly, lz)

        # Boot R: ground (-3.45, 0.0) -> Step 2 (-2.62, 0.44) on t2 -> Step 4 (-1.82, 0.84) on t4 -> WET 5TH STEP (-1.40, 1.04) on t5!
        u_r2 = smooth_interp(ts, t2 - 0.28, t2)
        u_r4 = smooth_interp(ts, t4 - 0.28, t4)
        u_r5 = smooth_interp(ts, t5 - 0.24, t5)
        ry = -3.45 + u_r2 * 0.83 + u_r4 * 0.80 + u_r5 * 0.42
        rz = 0.0 + u_r2 * 0.44 + u_r4 * 0.40 + u_r5 * 0.20 + math.sin(u_r2 * math.pi) * 0.15 + math.sin(u_r4 * math.pi) * 0.15 + math.sin(u_r5 * math.pi) * 0.12
        h["boot_R"].location = (0.21, ry, rz)

        # Reveal mutated wet 5th step right as boots climb toward step 4/5
        h["step_5"].hide_render = ts < (t4 - 0.3)

        # POV camera climbs smoothly behind boots looking straight down, then JOLTS + SHUDDERS on "fifth"!
        cam_y = min(ly, ry) - 0.62
        cam_z = max(lz, rz) + 1.68
        look_y = max(ly, ry) + 0.14
        look_z = max(lz, rz) - 0.04

        shudder_x = 0.0
        shudder_z = 0.0
        tilt_up = 0.0
        if ts >= t5:
            dt5 = ts - t5
            decay = math.exp(-dt5 * 7.5)
            shudder_x = math.sin(dt5 * 72.0) * 0.055 * decay
            shudder_z = math.cos(dt5 * 64.0) * 0.04 * decay
            tilt_up = min(0.45, dt5 * 0.35)  # Stunned upward tilt after hitting the 5th step!

        h["cam"].location = (shudder_x, cam_y, cam_z + shudder_z)
        d = Vector((0.0, look_y + tilt_up * 0.6, look_z + tilt_up * 0.9)) - h["cam"].location
        h["cam"].rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

    elif sid == "shot6_stretched_door":
        set_collection_visibility(cols, "shot6")
        h = handles["shot6"]
        scene.camera = h["cam"]
        t_died = float(beats["t_died"])

        # Slow dolly-out low angle tilting upward dramatically to exaggerate the 10-foot stretched door!
        cy = -3.75 - local_u * 1.85
        cz = 1.48 - local_u * 0.25
        tz = 4.25 + local_u * 1.45
        h["cam"].location = (0.0, cy, cz)
        d = Vector((0.0, -0.05, tz)) - h["cam"].location
        h["cam"].rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

        # Porch bulb flickers erratically twice, then POPS COMPLETELY DARK right on "died"!
        bulb_dead = (
            (t_died - 0.62 < ts < t_died - 0.50)
            or (t_died - 0.28 < ts < t_died - 0.18)
            or (ts >= t_died)
        )
        h["bulb"].data.materials[0] = h["mat_off"] if bulb_dead else h["mat_on"]
        h["bulb_light"].data.energy = 0.0 if bulb_dead else 290.0

    elif sid == "shot7_beneath_wood":
        set_collection_visibility(cols, "shot7")
        h = handles["shot7"]
        scene.camera = h["cam"]
        t_keep = float(beats["t_keep"])

        # Creeping slow Dutch-angle push-in straight toward the dark pitch-black gap between porch slats!
        cy = -3.32 + local_u * 0.72
        h["cam"].location = (-1.85, cy, 0.58)

        # Pale blocky fingers emerge slowly from pitch-black void & curl around lower slat lip halfway through "Keep counting."!
        u_f = max(0.0, min(1.0, (ts - (t_keep - 0.15)) / 1.35))
        ease_f = u_f * u_f * (3.0 - 2.0 * u_f)
        fg = h["fingers"]
        # Slide smoothly forward (-Y) out of pitch-black gap (Z=0.60) over the wooden slat edge (Y = -1.62)
        fg["root"].location = (-1.85, -1.42 - ease_f * 0.22, 0.605)
        # Curl knuckles downward tightly over the front edge of slat (Z=0.52) catching cold rim light!
        curl = max(0.0, min(1.0, (u_f - 0.30) / 0.70))
        for f_i in (0, 1):
            fg[f"f{f_i}_knuckle"].rotation_euler = (math.radians(-68.0 * curl), 0.0, 0.0)
            fg[f"f{f_i}_tip"].rotation_euler = (math.radians(-48.0 * curl), 0.0, 0.0)

    return False


def main() -> None:
    args = parse_args()
    tl_path = Path(args.timeline).resolve()
    timeline = json.loads(tl_path.read_text(encoding="utf-8"))
    build_dir = tl_path.parent

    clear_scene()
    scene = bpy.context.scene
    fps = int(timeline["fps"])
    width = int(timeline["width"])
    height = int(timeline["height"])
    setup_world_and_render(scene, width, height, fps, args.samples)
    cols, handles = build_all_shots(timeline)

    if args.mode == "stills":
        stills_dir = build_dir / "stills"
        stills_dir.mkdir(parents=True, exist_ok=True)
        # Pick 1 representative action frame per distinct shot!
        seen_base: set[str] = set()
        for sh in timeline["shots"]:
            sid = sh["id"]
            if sid in ("smash_cut_black", "shot2a_climb_blind_2"):
                continue
            if sid in seen_base:
                continue
            seen_base.add(sid)
            # Pick peak beat frame inside each shot
            if sid == "shot4_keys_1201":
                fr = int(round((float(timeline["beats"]["t_1201"]) + 0.35) * fps))
            elif sid == "shot5_fifth_step":
                fr = int(round((float(timeline["beats"]["t_fifth"]) + 0.15) * fps))
            elif sid == "shot6_stretched_door":
                fr = int(round((float(timeline["beats"]["t_died"]) - 0.40) * fps))
            elif sid == "shot7_beneath_wood":
                fr = max(sh["startFrame"], int(timeline["beats"]["smash_cut_frame"]) - 12)
            else:
                fr = (sh["startFrame"] + sh["endFrame"]) // 2

            update_frame_state(fr, fps, timeline, cols, handles)
            out_png = stills_dir / f"{sid}.png"
            scene.render.filepath = str(out_png)
            bpy.ops.render.render(write_still=True)
            print(f"[STILL] Rendered {out_png.name} (frame {fr})")
        return

    # === FULL ANIMATION SEQUENCE RENDER (supports parallel frame sharding!) ===
    frames_dir = build_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    n_frames = int(timeline["durationInFrames"])
    f_start = max(0, int(args.start_frame))
    f_end = n_frames if int(args.end_frame) < 0 else min(n_frames, int(args.end_frame))

    black_png = frames_dir / "_pure_black.png"
    if not black_png.exists():
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=black:s={width}x{height}:d=0.04", "-frames:v", "1", str(black_png)],
            check=True,
        )

    import shutil
    for fr in range(f_start, f_end):
        out_png = frames_dir / f"f_{fr:04d}.png"
        is_black = update_frame_state(fr, fps, timeline, cols, handles)
        if is_black:
            shutil.copy2(black_png, out_png)
        else:
            scene.render.filepath = str(out_png)
            bpy.ops.render.render(write_still=True)
        if (fr - f_start) % 60 == 0 or fr == f_end - 1:
            print(f"[FULL {f_start}..{f_end}] Frame {fr + 1}/{f_end}", flush=True)

    if not args.no_encode:
        out_mp4 = build_dir / "ep01_3d_base.mp4"
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-framerate", str(fps),
                "-i", str(frames_dir / "f_%04d.png"),
                "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p",
                str(out_mp4),
            ],
            check=True,
        )
        print(f"[DONE] Encoded 3D base MP4 -> {out_mp4}")


if __name__ == "__main__":
    main()
