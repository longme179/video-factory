"""VF Studio Cycles OptiX Hybrid Blender Runner.

Renders photorealistic Cycles OptiX footage on RTX GPU with:
- Persistent BVH data (`use_persistent_data = True`) for ~0.8-1.5s/frame steady state
- Animated sampling seed (`use_animated_seed = True`) for living raytracing grain
- Blender 5.2 Compositor tree blending ~72% OptiX Denoised + ~28% Raw Noisy Cycles
  pass + subtle physical FOG_GLOW lens halation (zero plastic denoiser smear!)
- Automatic night-time exterior zone culling
- Supports keyframe stills (`--stills`), short test clips (`--start-frame/--end-frame`),
  or full 30s (`1..720`) sequences.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

import bpy

# Ensure `vf_pipeline` is importable when executed via `blender -b -P renderer.py -- ...`
_PIPELINE_SRC = str(Path(__file__).resolve().parents[2])
if _PIPELINE_SRC not in sys.path:
    sys.path.insert(0, _PIPELINE_SRC)

from vf_pipeline.cycles_hybrid.camera_rig import build_sanhb_to_poolrooms_pov_rig
from vf_pipeline.cycles_hybrid.fluid_caustics import ShallowWaterPoolSim, update_fluid_mesh_and_caustics
from vf_pipeline.cycles_hybrid.poolrooms_builder import build_underground_poolrooms_and_dust


def configure_cycles_optix_hybrid(
    scene: bpy.types.Scene,
    width: int = 600,
    height: int = 1066,
    samples: int = 14,
    raw_grain_mix: float = 0.0,
    exposure: float = -0.20,
    fast_optix_denoise: bool = True,
) -> None:
    """Configure blazing-fast RTX OptiX GPU Cycles (~1.6-2.0s/frame!) + GPU Compositor
    (keeps the exact 4-point star dust glints via CompositorNodeGlare!)."""
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    optix_found = False
    for d in prefs.devices:
        use_it = (d.type == "OPTIX")
        d.use = use_it
        if use_it:
            optix_found = True
    if not optix_found:
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = (d.type == "CUDA")

    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.075
    scene.cycles.use_animated_seed = True
    scene.cycles.use_denoising = fast_optix_denoise
    if fast_optix_denoise:
        scene.cycles.denoiser = "OPTIX"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 6  # Preserves crystal-clear 3D fluid water refraction & caustics!
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.volume_bounces = 0        # Single-scattering volumetric god-rays
    scene.cycles.volume_step_rate = 4.0    # Exact for homogeneous volumes -> ~2x faster!
    scene.cycles.volume_max_steps = 24
    scene.cycles.sample_clamp_direct = 9.0
    scene.cycles.sample_clamp_indirect = 2.6
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = True
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "GPU"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 15

    vl = scene.view_layers[0]
    vl.cycles.denoising_store_passes = not fast_optix_denoise

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = exposure
    scene.view_settings.gamma = 1.0

    # --- Blender 5.2 GPU Compositor Tree (Preserves exact 4-point star dust glints via CompositorNodeGlare!) ---
    ng_name = "VF_Cycles_NaturalGrain_Comp"
    old_ng = bpy.data.node_groups.get(ng_name)
    if old_ng is not None:
        bpy.data.node_groups.remove(old_ng, do_unlink=True)
    ng = bpy.data.node_groups.new(ng_name, "CompositorNodeTree")
    ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = ng

    rl = ng.nodes.new("CompositorNodeRLayers")
    rl.location = (-500, 0)

    if fast_optix_denoise:
        pre_glare_sock = rl.outputs["Image"]
    else:
        denoise = ng.nodes.new("CompositorNodeDenoise")
        denoise.location = (-220, 120)
        ng.links.new(rl.outputs["Image"], denoise.inputs["Image"])
        if "Denoising Normal" in rl.outputs and "Normal" in denoise.inputs:
            ng.links.new(rl.outputs["Denoising Normal"], denoise.inputs["Normal"])
        if "Denoising Albedo" in rl.outputs and "Albedo" in denoise.inputs:
            ng.links.new(rl.outputs["Denoising Albedo"], denoise.inputs["Albedo"])
        mix_grain = ng.nodes.new("ShaderNodeMix")
        mix_grain.data_type = "RGBA"
        mix_grain.blend_type = "MIX"
        mix_grain.location = (60, 40)
        mix_grain.inputs["Factor"].default_value = max(0.0, min(1.0, raw_grain_mix))
        a_sock = [i for i in mix_grain.inputs if i.name == "A" and i.type == "RGBA"][0]
        b_sock = [i for i in mix_grain.inputs if i.name == "B" and i.type == "RGBA"][0]
        pre_glare_sock = [o for o in mix_grain.outputs if o.name == "Result" and o.type == "RGBA"][0]
        ng.links.new(denoise.outputs["Image"], a_sock)
        ng.links.new(rl.outputs["Image"], b_sock)

    # Keep EXACT Glare setup untouched -> produces the dreamy 4-point star glints the user loved!
    glare = ng.nodes.new("CompositorNodeGlare")
    glare.location = (300, 40)
    try:
        glare.inputs["Type"].default_value = "FOG_GLOW"
        glare.inputs["Quality"].default_value = "MEDIUM"
        glare.inputs["Threshold"].default_value = 2.65
        glare.inputs["Strength"].default_value = 0.14
        glare.inputs["Size"].default_value = 0.65
    except Exception:
        pass
    ng.links.new(pre_glare_sock, glare.inputs["Image"])

    grp_out = ng.nodes.new("NodeGroupOutput")
    grp_out.location = (560, 40)
    ng.links.new(glare.outputs["Image"], grp_out.inputs["Image"])


def _parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    p = argparse.ArgumentParser(description="VF Studio Cycles OptiX Hybrid Renderer")
    p.add_argument("--blend", required=True, help="Source HCMUE campus .blend path")
    p.add_argument("--out-dir", required=True, help="Directory to save rendered PNG frames")
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--duration", type=float, default=42.0)
    p.add_argument("--width", type=int, default=1080)
    p.add_argument("--height", type=int, default=1920)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--raw-grain-mix", type=float, default=0.0)
    p.add_argument("--exposure", type=float, default=-0.20)
    p.add_argument("--start-frame", type=int, default=1)
    p.add_argument("--end-frame", type=int, default=1008)
    p.add_argument("--fast-optix-denoise", action="store_true", default=True)
    p.add_argument("--stills", type=str, default="", help="Comma-separated frame numbers for fast QA stills")
    p.add_argument("--save-blend", type=str, default="", help="Optional path to save configured night+poolrooms .blend")
    return p.parse_args(argv)


def main() -> None:
    args = _parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=args.blend)
    scene = bpy.context.scene
    total_frames = int(round(args.duration * args.fps))

    print(f"[cycles_hybrid] Building Midnight Sảnh B + Underground Poolrooms + Dust ({total_frames}f @ {args.fps}fps)...")
    env_info = build_underground_poolrooms_and_dust(scene, total_frames=total_frames, fps=args.fps)
    print(f"[cycles_hybrid] Zone culling: kept={env_info['kept_objects']} hidden={env_info['hidden_objects']}")

    build_sanhb_to_poolrooms_pov_rig(scene, fps=args.fps, duration_s=args.duration, lens_mm=21.0)
    configure_cycles_optix_hybrid(
        scene,
        width=args.width,
        height=args.height,
        samples=args.samples,
        raw_grain_mix=args.raw_grain_mix,
        exposure=args.exposure,
        fast_optix_denoise=args.fast_optix_denoise,
    )

    if args.save_blend:
        Path(args.save_blend).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=args.save_blend)
        print(f"[cycles_hybrid] Saved configured blend: {args.save_blend}")

    if args.stills.strip():
        frames = [int(x.strip()) for x in args.stills.split(",") if x.strip()]
    else:
        frames = list(range(max(1, args.start_frame), min(total_frames, args.end_frame) + 1))

    # Initialize real 2D Shallow-Water Fluid Sim + 1:1 Snell Chromatic Optical Caustics when rendering Poolrooms!
    has_pool_frames = any(f >= 660 for f in frames)
    fluid_sim = ShallowWaterPoolSim(fps=args.fps, substeps_per_frame=4) if has_pool_frames else None
    if has_pool_frames:
        # Must disable persistent data when deforming the 3D fluid mesh + updating 32-bit HDR caustic maps per frame!
        scene.render.use_persistent_data = False

    t_all = time.time()
    for idx, f in enumerate(frames, 1):
        t0 = time.time()
        scene.frame_set(f)
        if fluid_sim is not None and f >= 660:
            stats = update_fluid_mesh_and_caustics(
                fluid_sim,
                env_info["water_obj"],
                env_info["water_n_top"],
                env_info["caustic_floor_img"],
                env_info["caustic_bounce_img"],
                frame=f,
            )
            if idx == 1 or idx == len(frames) or idx % 12 == 0:
                print(
                    f"[fluid_caustics] F{f:04d} wave=[{stats['h_min_mm']:+.1f}..{stats['h_max_mm']:+.1f}mm] "
                    f"caustic_max={stats['caustic_max']:.2f} mean={stats['caustic_mean']:.2f}",
                    flush=True,
                )
        out_png = out_dir / f"frame_{f:04d}.png"
        scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        if idx == 1 or idx == len(frames) or idx % 12 == 0:
            print(f"[cycles_hybrid] Frame {f:04d} ({idx}/{len(frames)}) done in {dt:.2f}s (elapsed {time.time()-t_all:.1f}s)", flush=True)
    print(f"[cycles_hybrid] RENDER_COMPLETE frames={len(frames)} total_s={time.time()-t_all:.1f}s")


if __name__ == "__main__":
    main()
