#!/usr/bin/env python3
"""Export a clean, Three.js-optimized campus_full.glb from HCMUE-in-3D/models/hcmue_campus_3d.blend
(ZERO Blender lights/cameras, emissives clamped <= 1.35, Draco+WebP compressed) and hardlink into
packages/engine/public/three_studio/stages/ along with city_context_500m.glb."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import bpy

HCMUE_REPO = Path("/home/kimhoanglong/.gemini/antigravity/brain/b0ff2c25-1932-45cd-994e-4d27145fe35b/scratch/HCMUE-in-3D")
VF_ROOT = Path("/home/kimhoanglong/video-factory")
BLEND_SRC = HCMUE_REPO / "models" / "hcmue_campus_3d.blend"
ASSETS_STAGES = VF_ROOT / "assets" / "three_studio" / "stages"
PUBLIC_STAGES = VF_ROOT / "packages" / "engine" / "public" / "three_studio" / "stages"


def _hardlink_or_copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() or dst.is_symlink():
        dst.unlink()
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def main() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_SRC))

    # Remove all lights, cameras, and the linked 98_CityContext_Backdrop (loaded separately by Three.js!)
    removed = 0
    if "98_CityContext_Backdrop" in bpy.data.collections:
        col = bpy.data.collections["98_CityContext_Backdrop"]
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
            removed += 1
        bpy.data.collections.remove(col)

    for obj in list(bpy.data.objects):
        if obj.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(obj, do_unlink=True)
            removed += 1

    # Clamp all Emission Strengths <= 1.35 so Three.js Bloom never blows out to white!
    clamped = 0
    for mat in bpy.data.materials:
        if not mat or not mat.use_nodes or not mat.node_tree:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                em = node.inputs.get("Emission Strength")
                if em is not None and not em.is_linked and em.default_value > 1.35:
                    em.default_value = 1.35
                    clamped += 1
            elif node.type == "EMISSION":
                st = node.inputs.get("Strength")
                if st is not None and not st.is_linked and st.default_value > 1.35:
                    st.default_value = 1.35
                    clamped += 1

    ASSETS_STAGES.mkdir(parents=True, exist_ok=True)
    out_glb = ASSETS_STAGES / "campus_full.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_lights=False,
        export_cameras=False,
        export_image_format="WEBP",
        export_image_quality=76,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )
    _hardlink_or_copy(out_glb, PUBLIC_STAGES / "campus_full.glb")

    city_src = HCMUE_REPO / "models" / "city_context_500m.glb"
    if city_src.is_file():
        shutil.copy2(city_src, ASSETS_STAGES / "city_context_500m.glb")
        _hardlink_or_copy(ASSETS_STAGES / "city_context_500m.glb", PUBLIC_STAGES / "city_context_500m.glb")

    print(
        f"SYNCED_THREEJS_STAGES: removed={removed} clamped_emissives={clamped} "
        f"campus_full={out_glb.stat().st_size / (1024*1024):.2f}MB "
        f"city_context={(ASSETS_STAGES / 'city_context_500m.glb').stat().st_size / (1024*1024):.2f}MB"
    )


if __name__ == "__main__":
    main()
