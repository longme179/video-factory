#!/usr/bin/env python3
"""
VF Studio V4.1 — Autonomous Idea-to-MP4 Video Producer (`vf-produce`).

Enables ANY Antigravity Agent to turn a single declarative JSON spec (`spec.json`)
into a fully voiced, sound-designed, 3D/2D RTX-rendered, optionally VHS-graded,
guardrail-verified TikTok/Shorts MP4 in ONE command:

    tools/bin/vf-produce <spec.json> <output.mp4> [--qa] [--vhs <preset>] [--still <frame>]

Supported Engines (`spec.engine`):
  1. `"three_campus"`   -> Remotion `ThreeCampusStudio` (3D HCMUE/District 5/Backrooms/Poolrooms/POV Rules)
  2. `"tiktok_liminal"` -> Remotion `TikTokLiminalStudio` (2D Analog Horror, Local 58 EAS,
                           Doctor Nowhere Cutout, Win95 Dialog, Scream-Seam Loop, Dreamcore Montage)
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[4]
ENGINE_DIR = REPO_ROOT / "packages" / "engine"
PUB_DIR = ENGINE_DIR / "public"
PUB_STUDIO = PUB_DIR / "three_studio"
PUB_DRACO = PUB_DIR / "draco"
ASSETS_THREE = REPO_ROOT / "assets" / "three_studio"
VF_GUARD = REPO_ROOT / "tools" / "bin" / "vf-guard"
VHS_GRADE = REPO_ROOT / "tools" / "bin" / "vhs-grade"

sys.path.insert(0, str(REPO_ROOT / "packages" / "pipeline" / "src"))
from vf_pipeline.guardrails import apply_preset_to_timeline, load_json, save_json  # noqa: E402
from vf_pipeline.liminal_audio import build_liminal_audio_mix  # noqa: E402


def _hardlink_tree(src: Path, dst: Path) -> None:
    if not src.exists():
        return
    dst.mkdir(parents=True, exist_ok=True)
    subprocess.run(["cp", "-alf", f"{src}/.", str(dst)], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def stage_assets(spec: dict[str, Any], spec_dir: Path, engine: str) -> None:
    """Zero-copy stage all required 3D/2D/Draco assets into Remotion `public/`."""
    PUB_DIR.mkdir(parents=True, exist_ok=True)
    if engine == "three_campus":
        _hardlink_tree(ASSETS_THREE, PUB_STUDIO)
        face_src = REPO_ROOT / "assets" / "campus_studio" / "face_layers"
        if face_src.exists():
            _hardlink_tree(face_src, PUB_STUDIO / "face_layers")
        vfx_src = REPO_ROOT / "assets" / "campus_studio" / "vfx_sprites"
        if vfx_src.exists():
            _hardlink_tree(vfx_src, PUB_STUDIO / "vfx_sprites")
        PUB_DRACO.mkdir(parents=True, exist_ok=True)
        if not (PUB_DRACO / "draco_decoder.wasm").exists():
            draco_src = REPO_ROOT / "node_modules" / "three" / "examples" / "jsm" / "libs" / "draco" / "gltf"
            if draco_src.exists():
                for f in draco_src.iterdir():
                    shutil.copy2(f, PUB_DRACO / f.name)

    # Optional episode-local 2D assets folder (`spec.assets_dir` or `<spec_dir>/assets`)
    assets_dir_cfg = spec.get("assets_dir")
    ep_assets = (spec_dir / assets_dir_cfg) if assets_dir_cfg else (spec_dir / "assets")
    if ep_assets.exists() and ep_assets.is_dir():
        ep_id = spec.get("episode_id", spec_dir.name)
        _hardlink_tree(ep_assets, PUB_DIR / "liminal_assets" / ep_id)
        _hardlink_tree(ep_assets, PUB_DIR / "liminal_assets")


def resolve_relative_timings(items: list[dict[str, Any]], cue_map: dict[str, dict[str, Any]], total_dur: float) -> list[dict[str, Any]]:
    """
    Allow agents to anchor shot/scene timings either explicitly (`start_s`/`end_s`)
    OR declaratively to audio cues (`start_at_cue`, `end_after_cue`, `duration_s`, `auto_fill`).
    """
    out: list[dict[str, Any]] = []
    cursor = 0.0
    for idx, raw in enumerate(items):
        item = dict(raw)
        if "start_s" in item and item["start_s"] is not None:
            s = float(item["start_s"])
        elif item.get("start_at_cue") in cue_map:
            s = float(cue_map[item["start_at_cue"]]["start"]) + float(item.get("start_offset_s", 0.0))
        else:
            s = cursor

        if "end_s" in item and item["end_s"] is not None:
            e = float(item["end_s"])
        elif item.get("end_after_cue") in cue_map:
            e = float(cue_map[item["end_after_cue"]]["end"]) + float(item.get("end_offset_s", 0.2))
        elif "duration_s" in item and item["duration_s"] is not None:
            e = s + float(item["duration_s"])
        else:
            e = total_dur if idx == len(items) - 1 else s + max(1.0, (total_dur - s) / max(1, len(items) - idx))

        item["start_s"] = round(s, 3)
        item["end_s"] = round(max(s + 0.1, e), 3)
        cursor = item["end_s"]
        out.append(item)

    if out and out[-1]["end_s"] < total_dur:
        out[-1]["end_s"] = round(total_dur, 3)
    return out


def extract_visemes_if_needed(timeline: dict[str, Any], work_dir: Path) -> None:
    """Auto-extract 30fps lip-sync visemes for ThreeCampusStudio actors declaring `speaking_role`."""
    speaking_roles: set[str] = set()
    for s in timeline.get("shots", []):
        for a in s.get("actors", []):
            role = (a.get("face") or {}).get("speaking_role")
            if role:
                speaking_roles.add(str(role))
    if not speaking_roles:
        return
    try:
        from vf_pipeline.three_forge.audio_visemes import extract_episode_visemes

        vis: dict[str, dict[str, str]] = {}
        fps = int(timeline.get("fps", 30))
        for role in speaking_roles:
            role_cues = [c for c in timeline.get("cues", []) if c.get("role") == role]
            if not role_cues:
                continue
            wav_map = {c["id"]: str(work_dir / f"vo_{c['id']}.wav") for c in role_cues if (work_dir / f"vo_{c['id']}.wav").exists()}
            if wav_map:
                vis[role] = extract_episode_visemes(role_cues, wav_map, fps=fps)
        if vis:
            timeline["visemes"] = vis
    except Exception as exc:
        print(f"[vf-produce] WARN: lip-sync viseme extraction skipped ({exc})")


def main() -> int:
    ap = argparse.ArgumentParser(prog="vf-produce", description="VF Studio V4.1 Autonomous Idea-to-MP4 Producer")
    ap.add_argument("spec_json", type=Path, help="Declarative production spec JSON")
    ap.add_argument("output_mp4", type=Path, help="Final output MP4 path (or PNG when --still is set)")
    ap.add_argument("--preset", default=None, help="Override preset from config/presets/vf_presets.json")
    ap.add_argument("--vhs", default=None, help="Override ntsc-rs VHS preset (e.g. vhs_1989_kane | none)")
    ap.add_argument("--concurrency", type=int, default=None, help="Remotion render concurrency")
    ap.add_argument("--crf", type=int, default=None, help="H.264 CRF quality")
    ap.add_argument("--qa", action="store_true", help="Generate multi-frame QA contact sheet after render")
    ap.add_argument("--still", type=int, default=None, help="Render a single preview PNG at frame N instead of full MP4")
    ap.add_argument("--skip-guardrails", action="store_true", help="Bypass pre/post guardrails")
    args = ap.parse_args()

    spec_path = args.spec_json.resolve()
    out_path = args.output_mp4.resolve()
    if not spec_path.exists():
        print(f"[vf-produce] ERROR: spec not found: {spec_path}", file=sys.stderr)
        return 1

    spec = load_json(spec_path)
    engine = str(spec.get("engine", "three_campus"))
    ep_id = str(spec.get("episode_id", spec_path.stem))
    build_dir = spec_path.parent / "build"
    build_dir.mkdir(parents=True, exist_ok=True)
    fps = int(spec.get("fps", 30))

    print(f"[vf-produce] Episode='{ep_id}' engine='{engine}' preset='{args.preset or spec.get('preset', 'auto')}'")

    # 1. Stage all assets into Remotion public/
    stage_assets(spec, spec_path.parent, engine)

    # 2. Autonomous Audio-First Build (if audio_plan provided)
    resolved_cues = list(spec.get("cues", []))
    audio_src = spec.get("audioSrc")
    audio_dur = float(spec.get("duration_s", 0.0))

    audio_plan = spec.get("audio_plan")
    if isinstance(audio_plan, dict):
        master_wav = build_dir / f"{ep_id}_master.wav"
        print(f"[vf-produce] Stage 1/4: Building autonomous audio mix -> {master_wav.name}")
        res_audio = build_liminal_audio_mix(audio_plan, master_wav, build_dir / "audio_work")
        audio_dur = max(audio_dur, float(res_audio["duration_s"]))
        if res_audio["cues"]:
            resolved_cues = res_audio["cues"]
        # Stage master WAV into Remotion public/
        pub_audio_dir = PUB_STUDIO / "audio" if engine == "three_campus" else PUB_DIR / "liminal_audio"
        pub_audio_dir.mkdir(parents=True, exist_ok=True)
        staged_wav = pub_audio_dir / master_wav.name
        shutil.copy2(master_wav, staged_wav)
        audio_src = f"three_studio/audio/{master_wav.name}" if engine == "three_campus" else f"liminal_audio/{master_wav.name}"
        print(f"[vf-produce] Audio ready: duration={audio_dur:.2f}s, cues={len(resolved_cues)}")

    cue_map = {str(c.get("id", "")): c for c in resolved_cues if c.get("id")}

    # 3. Compile Final Engine Timeline JSON
    if engine == "three_campus":
        shots = resolve_relative_timings(spec.get("shots", []), cue_map, max(1.0, audio_dur))
        total_dur = max(audio_dur, shots[-1]["end_s"] if shots else 4.0)
        timeline: dict[str, Any] = {
            "episode_id": ep_id,
            "title": spec.get("title", ep_id),
            "preset": args.preset or spec.get("preset", "cinema_v4_tactile"),
            "vhs_preset": spec.get("vhs_preset"),
            "expect_seamless_loop": bool(spec.get("expect_seamless_loop", False)),
            "renderProfile": spec.get("renderProfile") or {},
            "crowdPreset": spec.get("crowdPreset"),
            "showCityContext": spec.get("showCityContext"),
            "fps": fps,
            "duration_s": round(total_dur, 3),
            "total_frames": max(30, int(round(total_dur * fps))),
            "width": int(spec.get("width", 1080)),
            "height": int(spec.get("height", 1920)),
            "audioSrc": audio_src,
            "channelHandle": spec.get("channelHandle", "@longme179"),
            "showWatermark": bool(spec.get("showWatermark", True)),
            "silent_caption_windows": spec.get("silent_caption_windows", []),
            "beat_times_s": spec.get("beat_times_s", []),
            "cues": resolved_cues,
            "shots": shots,
        }
        extract_visemes_if_needed(timeline, build_dir / "audio_work")
        timeline, resolved_preset, preset_cfg = apply_preset_to_timeline(timeline, args.preset)
        comp_id = "ThreeCampusStudio"
        active_tl = ENGINE_DIR / "src" / "active-three-timeline.json"
        compiled_tl = build_dir / "three_timeline.json"
    elif engine == "tiktok_liminal":
        scenes = resolve_relative_timings(spec.get("scenes", []), cue_map, max(1.0, audio_dur))
        total_dur = max(audio_dur, scenes[-1]["end_s"] if scenes else 4.0)
        timeline = {
            "episode_id": ep_id,
            "title": spec.get("title", ep_id),
            "preset": args.preset or spec.get("preset", "tiktok_analog_vhs"),
            "vhs_preset": spec.get("vhs_preset"),
            "expect_seamless_loop": bool(spec.get("expect_seamless_loop", False)),
            "fps": fps,
            "duration_s": round(total_dur, 3),
            "total_frames": max(30, int(round(total_dur * fps))),
            "width": int(spec.get("width", 1080)),
            "height": int(spec.get("height", 1920)),
            "audioSrc": audio_src,
            "channelHandle": spec.get("channelHandle", "@longme179"),
            "showWatermark": bool(spec.get("showWatermark", True)),
            "cues": resolved_cues,
            "scenes": scenes,
        }
        timeline, resolved_preset, preset_cfg = apply_preset_to_timeline(timeline, args.preset)
        comp_id = "TikTokLiminalStudio"
        active_tl = ENGINE_DIR / "src" / "active-liminal-timeline.json"
        compiled_tl = build_dir / "liminal_timeline.json"
    else:
        print(f"[vf-produce] ERROR: unsupported engine '{engine}' (use 'three_campus' or 'tiktok_liminal')", file=sys.stderr)
        return 1

    save_json(compiled_tl, timeline)
    save_json(active_tl, timeline)

    # 4. Pre-Render Guardrails (for 3D engine)
    if engine == "three_campus" and not args.skip_guardrails:
        print("[vf-produce] Stage 2/4: Running pre-render guardrails...")
        pre_cmd = [str(VF_GUARD), "check-pre", str(compiled_tl)]
        for r_dis in preset_cfg.get("disabledGuardrails", []):
            pre_cmd += ["--no-rule", r_dis]
        rc = subprocess.run(pre_cmd).returncode
        if rc != 0:
            return rc

    out_path.parent.mkdir(parents=True, exist_ok=True)
    render_env = dict(os.environ)
    render_env.update(
        {
            "__NV_PRIME_RENDER_OFFLOAD": "1",
            "__GLX_VENDOR_LIBRARY_NAME": "nvidia",
            "__EGL_VENDOR_LIBRARY_FILENAMES": "/usr/share/glvnd/egl_vendor.d/10_nvidia.json",
        }
    )

    # 5. Remotion Render (Still Preview OR Full RTX MP4)
    if args.still is not None:
        print(f"[vf-produce] Rendering still frame {args.still} ({comp_id}) -> {out_path}")
        subprocess.run(
            ["npx", "remotion", "still", "src/index.ts", comp_id, str(out_path), f"--frame={args.still}", "--gl=angle-egl"],
            cwd=str(ENGINE_DIR),
            env=render_env,
            check=True,
        )
        return 0

    rd_cfg = preset_cfg.get("render", {})
    conc = str(args.concurrency or rd_cfg.get("concurrency", 4))
    crf = str(args.crf or rd_cfg.get("crf", 18))

    print(f"[vf-produce] Stage 3/4: Rendering {comp_id} ({timeline['total_frames']}f @ {fps}fps, preset={resolved_preset}, CRF={crf})...")
    subprocess.run(
        [
            "npx", "remotion", "render", comp_id, str(out_path),
            "--gl=angle-egl", f"--concurrency={conc}", f"--crf={crf}", "--log=info",
        ],
        cwd=str(ENGINE_DIR),
        env=render_env,
        check=True,
    )

    # 6. Optional ntsc-rs v0.9.7 VHS/CRT Signal Degradation Pass
    vhs_preset = args.vhs if args.vhs is not None else timeline.get("vhs_preset")
    if vhs_preset and str(vhs_preset).lower() != "none":
        print(f"[vf-produce] Stage 3.5/4: Applying physical VHS pass ({vhs_preset})...")
        raw_tmp = out_path.with_name(f"{out_path.stem}_clean_pre_vhs.mp4")
        shutil.move(str(out_path), str(raw_tmp))
        subprocess.run([str(VHS_GRADE), str(raw_tmp), str(out_path), str(vhs_preset)], check=True)
        raw_tmp.unlink(missing_ok=True)

    # 7. Post-Render Guardrails & QA Contact Sheet
    if not args.skip_guardrails:
        print("[vf-produce] Stage 4/4: Running post-render guardrails...")
        post_cmd = [str(VF_GUARD), "check-post", str(out_path), str(compiled_tl)]
        if args.qa:
            post_cmd.append("--qa")
        rc = subprocess.run(post_cmd).returncode
        if rc != 0:
            return rc

    print(f"[vf-produce] SUCCESS -> {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
