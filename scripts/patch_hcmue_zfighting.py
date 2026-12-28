#!/usr/bin/env python3
"""
Reusable HCMUE-in-3D Block A Z-Fighting Patcher (Blender 5.2+):
  1. Lifts all 12 Block A Grand Stair red carpet runners (`BlockA_Stairs_Runner*`) cleanly
     above the cream stone steps (+2.5cm Z, -2.0cm Y on sloped runs) to eliminate carpet Z-fighting.
  2. Separates all 6 Block A sloped stair coping ledges (`BlockA_StairCoping*` +4.5cm Z)
     from the underlying terracotta cheek walls (`BlockA_StairCheek*` -2.5cm Z) to eliminate
     reddish brick bleed on both stair sidebars.

Can be run standalone on any HCMUE `.glb` or `.blend` file:
  tools/bin/blender-rtx --background --python scripts/patch_hcmue_zfighting.py -- <input.glb|blend> [output.glb|blend]
"""
from __future__ import annotations

import sys
from pathlib import Path
import bpy


def apply_hcmue_zfighting_patches() -> tuple[int, int]:
    runners_fixed = 0
    copings_fixed = 0

    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        nm = o.name
        # Case A: Individual Block A meshes (HCMUE-in-3D source .blend / zone1_block_a_gate.glb)
        if nm.startswith("BlockA_Stairs_Runner"):
            if "Land" in nm:
                o.location.z += 0.025
            else:
                o.location.z += 0.028
                o.location.y -= 0.022
            runners_fixed += 1
        elif nm in (
            "BlockA_StairCopingE_Lo", "BlockA_StairCopingE_Up", "BlockA_StairCopingMidE",
            "BlockA_StairCopingW_Lo", "BlockA_StairCopingW_Up", "BlockA_StairCopingMidW",
        ):
            o.location.z += 0.045
            copings_fixed += 1
        elif nm in (
            "BlockA_StairCheekE_Lo", "BlockA_StairCheekE_Up", "BlockA_StairCheekE_Mid",
            "BlockA_StairCheekW_Lo", "BlockA_StairCheekW_Up", "BlockA_StairCheekW_Mid",
        ):
            o.location.z -= 0.025
            copings_fixed += 1
        # Case B: Material-merged campus_full.glb meshes (patch exact Block A stair vertices in world space!)
        elif "mat_stairs_red_runner" in nm.lower():
            mw = o.matrix_world
            mw_inv = mw.inverted()
            moved = 0
            for v in o.data.vertices:
                w = mw @ v.co
                if 70.0 <= w.x <= 83.0 and 9.2 <= w.y <= 18.0 and 0.0 <= w.z <= 4.6:
                    w.z += 0.026
                    if not (13.15 <= w.y <= 15.05):
                        w.y -= 0.020
                    v.co = mw_inv @ w
                    moved += 1
            if moved:
                o.data.update()
                runners_fixed += moved
        elif "mat_pillar_white" in nm.lower() or "mat_wall_terracotta" in nm.lower():
            is_coping = "mat_pillar_white" in nm.lower()
            mw = o.matrix_world
            mw_inv = mw.inverted()
            moved = 0
            for v in o.data.vertices:
                w = mw @ v.co
                in_x = (68.85 <= w.x <= 69.65) or (83.35 <= w.x <= 84.15)
                if in_x and 9.45 <= w.y <= 17.75 and 0.80 <= w.z <= 5.15:
                    w.z += 0.045 if is_coping else -0.025
                    v.co = mw_inv @ w
                    moved += 1
            if moved:
                o.data.update()
                copings_fixed += moved

    return runners_fixed, copings_fixed


def patch_file(src: Path, dst: Path) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if src.suffix.lower() == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(src))
        rf, cf = apply_hcmue_zfighting_patches()
        bpy.ops.wm.save_as_mainfile(filepath=str(dst))
    else:
        bpy.ops.import_scene.gltf(filepath=str(src))
        rf, cf = apply_hcmue_zfighting_patches()
        bpy.ops.export_scene.gltf(
            filepath=str(dst),
            export_format="GLB",
            export_materials="EXPORT",
            export_image_format="AUTO",
            export_draco_mesh_compression_enable=True,
            export_draco_mesh_compression_level=6,
        )
    print(f"  [PATCHED] {dst.name}: runners={rf}, copings_cheeks={cf}", flush=True)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if argv:
        inp = Path(argv[0])
        out = Path(argv[1]) if len(argv) > 1 else inp
        patch_file(inp, out)
    else:
        repo = Path("/home/kimhoanglong/video-factory")
        for rel in ("assets/three_studio/stages/campus_full.glb", "assets/three_studio/stages/zone1_block_a_gate.glb"):
            p = repo / rel
            if p.exists():
                patch_file(p, p)
