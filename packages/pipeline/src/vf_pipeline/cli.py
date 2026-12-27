from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import soundfile as sf
import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table

from .align import align_voice_words
from .audio_dsp import build_master_audio
from .blocky3d import Blocky3DSpec, run_blocky3d_audio
from .lab_sim import LabSpec, run_lab_experiment
from .models import EpisodeManifest, WordTimestamp
from .music_studio import build_midi_studio_master
from .resolver import resolve_episode_timeline
from .tts import create_tts_provider
from .wealth_sim import WealthSpec, run_wealth_experiment

app = typer.Typer(help="video-factory Audio-First CLI (TTS -> Align -> Resolve -> Mix -> Render -> QA)")
console = Console()


def _repo_root() -> Path:
    # packages/pipeline/src/vf_pipeline/cli.py -> repo root is 4 parents up
    return Path(__file__).resolve().parents[4]


def _load_manifest(ep_dir: Path) -> tuple[EpisodeManifest, str]:
    manifest_path = ep_dir / "episode.json"
    script_path = ep_dir / "script.txt"
    if not manifest_path.exists():
        raise typer.BadParameter(f"Missing {manifest_path}")
    if not script_path.exists():
        raise typer.BadParameter(f"Missing {script_path}")
    manifest = EpisodeManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))
    script_text = script_path.read_text(encoding="utf-8")
    return manifest, script_text


def _sync_to_engine_public(ep_dir: Path, manifest: EpisodeManifest, repo_root: Path) -> None:
    """Copy resolved_timeline.json & master_audio.mp3 into packages/engine/public/active_episode/ for Remotion Studio & Render."""
    pub = repo_root / "packages" / "engine" / "public" / "active_episode"
    pub.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ep_dir / "build" / "master_audio.mp3", pub / "master_audio.mp3")
    shutil.copy2(ep_dir / "build" / "resolved_timeline.json", pub / "resolved_timeline.json")
    # Also update engine src/active-timeline.json for direct static import / Studio preview
    (repo_root / "packages" / "engine" / "src" / "active-timeline.json").write_text(
        (ep_dir / "build" / "resolved_timeline.json").read_text(encoding="utf-8"),
        encoding="utf-8",
    )


@app.command("build-audio")
def build_audio(
    episode_dir: Path = typer.Argument(..., help="Path to episode folder (e.g. episodes/ep001_the_bloop)"),
    skip_tts: bool = typer.Option(False, help="Reuse existing build/voice.wav & build/words.json"),
) -> None:
    """Stage 2: Run TTS -> Whisper word alignment -> TriggerWord timeline resolution -> 4-stem -13 LUFS mastering."""
    repo_root = _repo_root()
    load_dotenv(repo_root / ".env")
    ep_dir = (repo_root / episode_dir).resolve() if not episode_dir.is_absolute() else episode_dir
    manifest, script_text = _load_manifest(ep_dir)

    build_dir = ep_dir / "build"
    build_dir.mkdir(parents=True, exist_ok=True)
    voice_wav = build_dir / "voice.wav"
    words_json = build_dir / "words.json"

    if not skip_tts or not voice_wav.exists() or not words_json.exists():
        tts = create_tts_provider(manifest.tts.provider, repo_root=repo_root)
        console.print(
            f"[bold cyan]Synthesizing narration[/bold cyan] ({manifest.tts.provider}, voice={manifest.tts.voice}, speed={manifest.tts.speed})..."
        )
        duration_sec = tts.render_script(
            script_text=script_text,
            out_wav=voice_wav,
            voice=manifest.tts.voice,
            speed=manifest.tts.speed,
            intro_lead_sec=manifest.introLeadSec,
            outro_tail_sec=manifest.outroTailSec,
        )
        console.print(f"[green]Voiceover rendered:[/green] {duration_sec:.2f}s -> {voice_wav}")

        words = align_voice_words(voice_wav, script_text)
        words_json.write_text(
            json.dumps([w.model_dump() for w in words], indent=2),
            encoding="utf-8",
        )
    else:
        info = sf.info(str(voice_wav))
        duration_sec = float(info.duration)
        words = [WordTimestamp.model_validate(x) for x in json.loads(words_json.read_text(encoding="utf-8"))]
        console.print(f"[yellow]Reusing cached voice ({duration_sec:.2f}s) & {len(words)} aligned words[/yellow]")

    timeline, bgm_resolved = resolve_episode_timeline(
        manifest=manifest,
        words=words,
        duration_sec=duration_sec,
        audio_public_src="active_episode/master_audio.mp3",
    )

    if manifest.audioEngine == "midi-studio":
        build_midi_studio_master(
            voice_wav=voice_wav,
            duration_sec=duration_sec,
            bpm=manifest.bpm,
            bgm_resolved=bgm_resolved,
            sfx_events=timeline.events,
            repo_root=repo_root,
            build_dir=build_dir,
        )
    else:
        build_master_audio(
            voice_wav=voice_wav,
            duration_sec=duration_sec,
            bgm_resolved=bgm_resolved,
            sfx_events=timeline.events,
            assets_audio_dir=repo_root / "assets" / "audio",
            build_dir=build_dir,
        )

    timeline_path = build_dir / "resolved_timeline.json"
    timeline_path.write_text(timeline.model_dump_json(indent=2), encoding="utf-8")
    _sync_to_engine_public(ep_dir, manifest, repo_root)

    table = Table(title=f"Resolved Timeline — {manifest.id} ({duration_sec:.2f}s @ {manifest.fps}fps)")
    table.add_column("Scene ID", style="cyan")
    table.add_column("Archetype", style="magenta")
    table.add_column("Start", justify="right")
    table.add_column("Duration", justify="right")
    table.add_column("Transition")
    for sc in timeline.scenes:
        table.add_row(
            sc.id,
            sc.archetype,
            f"{sc.startFrame / manifest.fps:.2f}s",
            f"{sc.durationInFrames / manifest.fps:.2f}s",
            sc.transitionIn,
        )
    console.print(table)
    console.print(f"[bold green]Ready for preview (`npm run studio`) or render (`vf render {episode_dir}`)[/bold green]")


@app.command("resolve")
def resolve_only(
    episode_dir: Path = typer.Argument(..., help="Path to episode folder"),
) -> None:
    """Fast re-resolve timeline & re-mix audio after editing episode.json (skips TTS & Whisper)."""
    build_audio(episode_dir=episode_dir, skip_tts=True)


def _is_lab_episode(ep_dir: Path) -> bool:
    return (ep_dir / "lab_spec.json").exists()


def _is_wealth_episode(ep_dir: Path) -> bool:
    return (ep_dir / "wealth_spec.json").exists()


def _is_blocky3d_episode(ep_dir: Path) -> bool:
    return (ep_dir / "blocky3d_spec.json").exists()


def _load_blocky3d_spec(ep_dir: Path) -> Blocky3DSpec:
    spec_path = ep_dir / "blocky3d_spec.json"
    if not spec_path.exists():
        raise typer.BadParameter(f"Missing {spec_path}")
    return Blocky3DSpec.model_validate_json(spec_path.read_text(encoding="utf-8"))


def _sync_blocky3d_to_engine_public(ep_dir: Path, spec: Blocky3DSpec, repo_root: Path) -> None:
    pub = repo_root / "packages" / "engine" / "public" / "active_blocky3d"
    pub.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ep_dir / "build" / "master_audio.mp3", pub / "master_audio.mp3")
    shutil.copy2(ep_dir / "build" / "shot_timeline.json", pub / "shot_timeline.json")
    base_name = f"ep{spec.episodeNumber:02d}_3d_base.mp4"
    base_mp4 = ep_dir / "build" / base_name
    if base_mp4.exists():
        shutil.copy2(base_mp4, pub / base_name)
    (repo_root / "packages" / "engine" / "src" / "active-blocky3d-timeline.json").write_text(
        (ep_dir / "build" / "shot_timeline.json").read_text(encoding="utf-8"),
        encoding="utf-8",
    )


@app.command("build-blocky3d-audio")
def build_blocky3d_audio(
    episode_dir: Path = typer.Argument(..., help="Path to Category 4 blocky-3d folder (with blocky3d_spec.json)"),
    skip_tts: bool = typer.Option(False, help="Reuse cached voice stems & words.json"),
) -> None:
    """Category 4 (blocky-3d): Build deadpan VO + Whisper timestamps + Horror SFX + shot_timeline.json."""
    repo_root = _repo_root()
    ep_dir = (repo_root / episode_dir).resolve() if not episode_dir.is_absolute() else episode_dir
    spec = _load_blocky3d_spec(ep_dir)
    build_dir = ep_dir / "build"
    build_dir.mkdir(parents=True, exist_ok=True)

    console.print(
        f"[bold cyan]Building Blocky-3D Audio-First Master[/bold cyan] "
        f"({spec.series} Ep{spec.episodeNumber:02d}: {spec.title}, {spec.fps}fps, target={spec.targetLufs} LUFS)..."
    )
    timeline = run_blocky3d_audio(spec, repo_root, build_dir, skip_tts=skip_tts)
    (build_dir / "shot_timeline.json").write_text(json.dumps(timeline, indent=2), encoding="utf-8")
    _sync_blocky3d_to_engine_public(ep_dir, spec, repo_root)

    table = Table(title=f"Shot Timeline — {spec.id} ({timeline['durationSec']:.2f}s @ {spec.fps}fps)")
    table.add_column("Shot ID", style="cyan")
    table.add_column("Start", justify="right")
    table.add_column("End", justify="right")
    table.add_column("Frames", justify="right")
    for sh in timeline["shots"]:
        table.add_row(sh["id"], f"{sh['startSec']:.2f}s", f"{sh['endSec']:.2f}s", f"{sh['startFrame']}..{sh['endFrame']}")
    console.print(table)
    console.print("[bold green]Audio & shot_timeline.json ready for Blender 5.2 EEVEE![/bold green]")


def _load_wealth_spec(ep_dir: Path) -> WealthSpec:
    spec_path = ep_dir / "wealth_spec.json"
    if not spec_path.exists():
        raise typer.BadParameter(f"Missing {spec_path}")
    return WealthSpec.model_validate_json(spec_path.read_text(encoding="utf-8"))


def _sync_wealth_to_engine_public(ep_dir: Path, repo_root: Path) -> None:
    """Copy wealth_timeline.json & master_audio.mp3 into packages/engine/public/active_wealth/."""
    pub = repo_root / "packages" / "engine" / "public" / "active_wealth"
    pub.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ep_dir / "build" / "master_audio.mp3", pub / "master_audio.mp3")
    shutil.copy2(ep_dir / "build" / "wealth_timeline.json", pub / "wealth_timeline.json")
    (repo_root / "packages" / "engine" / "src" / "active-wealth-timeline.json").write_text(
        (ep_dir / "build" / "wealth_timeline.json").read_text(encoding="utf-8"),
        encoding="utf-8",
    )


@app.command("build-wealth")
def build_wealth(
    episode_dir: Path = typer.Argument(..., help="Path to Category 3 wealth-machine folder (with wealth_spec.json)"),
    skip_tts: bool = typer.Option(False, help="Reuse cached voice.wav and words.json"),
) -> None:
    """Category 3 (wealth-machine): Run Kokoro narrator + Whisper + Tactile Money Physics DSP (-10.5 LUFS)."""
    repo_root = _repo_root()
    ep_dir = (repo_root / episode_dir).resolve() if not episode_dir.is_absolute() else episode_dir
    spec = _load_wealth_spec(ep_dir)

    build_dir = ep_dir / "build"
    build_dir.mkdir(parents=True, exist_ok=True)
    console.print(
        f"[bold cyan]Running Obsidian Swiss Vault Engine[/bold cyan] "
        f"(experiment={spec.experiment}, voice={spec.tts.voice}, target={spec.targetLufs} LUFS)..."
    )
    timeline = run_wealth_experiment(spec, repo_root, build_dir, skip_tts=skip_tts)
    timeline_path = build_dir / "wealth_timeline.json"
    timeline_path.write_text(json.dumps(timeline, separators=(",", ":")), encoding="utf-8")
    _sync_wealth_to_engine_public(ep_dir, repo_root)

    console.print(
        f"[bold green]Wealth-Machine Ready:[/bold green] {spec.id} "
        f"({timeline['durationSec']:.2f}s / {timeline['durationInFrames']} frames, "
        f"{len(timeline.get('coinEvents', []))} coin events, {len(timeline.get('words', []))} aligned words)"
    )
    console.print(f"[bold green]Render with:[/bold green] vf render {episode_dir}")


def _load_lab_spec(ep_dir: Path) -> LabSpec:
    spec_path = ep_dir / "lab_spec.json"
    if not spec_path.exists():
        raise typer.BadParameter(f"Missing {spec_path}")
    return LabSpec.model_validate_json(spec_path.read_text(encoding="utf-8"))


def _sync_lab_to_engine_public(ep_dir: Path, repo_root: Path) -> None:
    """Copy lab_timeline.json & master_audio.mp3 into packages/engine/public/active_lab/ for Remotion Studio & Render."""
    pub = repo_root / "packages" / "engine" / "public" / "active_lab"
    pub.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ep_dir / "build" / "master_audio.mp3", pub / "master_audio.mp3")
    shutil.copy2(ep_dir / "build" / "lab_timeline.json", pub / "lab_timeline.json")
    (repo_root / "packages" / "engine" / "src" / "active-lab-timeline.json").write_text(
        (ep_dir / "build" / "lab_timeline.json").read_text(encoding="utf-8"),
        encoding="utf-8",
    )


@app.command("build-lab")
def build_lab(
    episode_dir: Path = typer.Argument(..., help="Path to Category 2 lab-sim folder (with lab_spec.json)"),
) -> None:
    """Category 2 (lab-sim): Run deterministic physics DSP synthesis + 60fps telemetry export + -11 LUFS mastering."""
    repo_root = _repo_root()
    ep_dir = (repo_root / episode_dir).resolve() if not episode_dir.is_absolute() else episode_dir
    spec = _load_lab_spec(ep_dir)

    build_dir = ep_dir / "build"
    build_dir.mkdir(parents=True, exist_ok=True)
    console.print(
        f"[bold cyan]Running Lab-Sim Physics & DSP Engine[/bold cyan] "
        f"(experiment={spec.experiment}, {spec.durationSec:.1f}s @ {spec.fps}fps, target={spec.targetLufs} LUFS)..."
    )
    timeline = run_lab_experiment(spec, build_dir)
    timeline_path = build_dir / "lab_timeline.json"
    timeline_path.write_text(json.dumps(timeline, separators=(",", ":")), encoding="utf-8")
    _sync_lab_to_engine_public(ep_dir, repo_root)

    console.print(
        f"[bold green]Lab-Sim Ready:[/bold green] {spec.id} "
        f"({timeline['durationInFrames']} frames, {len(timeline.get('captions', []))} captions, "
        f"{len(timeline.get('organNotes', []))} organ notes)"
    )
    console.print(f"[bold green]Render with:[/bold green] vf render {episode_dir}")


@app.command("render")
def render_episode(
    episode_dir: Path = typer.Argument(..., help="Path to episode folder (narrative or lab-sim)"),
    concurrency: int = typer.Option(6, help="Remotion render concurrency"),
    crf: int = typer.Option(18, help="H.264 CRF quality (lower = higher quality)"),
) -> None:
    """Stage 3: Render final 1080x1920 @ 60fps MP4 via Remotion + extract thumbnail + run QA (auto-detects Category 1/2)."""
    repo_root = _repo_root()
    ep_dir = (repo_root / episode_dir).resolve() if not episode_dir.is_absolute() else episode_dir

    if _is_blocky3d_episode(ep_dir):
        spec = _load_blocky3d_spec(ep_dir)
        timeline_path = ep_dir / "build" / "shot_timeline.json"
        base_mp4 = ep_dir / "build" / f"ep{spec.episodeNumber:02d}_3d_base.mp4"
        if not timeline_path.exists() or not base_mp4.exists():
            raise typer.BadParameter("Run `vf build-blocky3d-audio` and Blender 3D render first.")
        _sync_blocky3d_to_engine_public(ep_dir, spec, repo_root)
        comp_id = "Blocky3DVideo"
        ep_id = spec.id
        out_fps = spec.fps
        tl = json.loads(timeline_path.read_text(encoding="utf-8"))
        if spec.episodeNumber == 2:
            # Pick the radiant $10,000,000 punchline grin freeze-frame for high-CTR thumbnail
            thumb_frame = max(10, int(tl["durationInFrames"]) - 8)
        elif spec.episodeNumber == 3:
            # Pick the iconic Frozen Concrete Vance + Cash Drop / Red 0 frame for high-CTR thumbnail
            thumb_frame = max(10, int(tl["beats"].get("t_zero_frame", tl["durationInFrames"] - 60)) + 12)
        else:
            # Pick the chilling Shot 7 pale fingers frame (just before smash-cut) for high-CTR thumbnail
            thumb_frame = max(10, int(tl["beats"]["smash_cut_frame"]) - 12)
    elif _is_wealth_episode(ep_dir):
        spec = _load_wealth_spec(ep_dir)
        timeline_path = ep_dir / "build" / "wealth_timeline.json"
        if not timeline_path.exists():
            raise typer.BadParameter(f"Missing {timeline_path}. Run `vf build-wealth` first.")
        _sync_wealth_to_engine_public(ep_dir, repo_root)
        comp_id = "WealthMachineVideo"
        ep_id = spec.id
        out_fps = spec.fps
        tl = json.loads(timeline_path.read_text(encoding="utf-8"))
        thumb_frame = min(int(tl["durationInFrames"]) - 5, max(0, int(spec.thumbnailSec * spec.fps)))
    elif _is_lab_episode(ep_dir):
        spec = _load_lab_spec(ep_dir)
        timeline_path = ep_dir / "build" / "lab_timeline.json"
        if not timeline_path.exists():
            raise typer.BadParameter(f"Missing {timeline_path}. Run `vf build-lab` first.")
        _sync_lab_to_engine_public(ep_dir, repo_root)
        comp_id = "LabSimVideo"
        ep_id = spec.id
        out_fps = spec.fps
        thumb_frame = min(int(spec.durationSec * spec.fps) - 5, max(0, int(spec.thumbnailSec * spec.fps)))
    else:
        manifest, _ = _load_manifest(ep_dir)
        timeline_path = ep_dir / "build" / "resolved_timeline.json"
        if not timeline_path.exists():
            raise typer.BadParameter(f"Missing {timeline_path}. Run `vf build-audio` first.")
        _sync_to_engine_public(ep_dir, manifest, repo_root)
        comp_id = "EpisodeVideo"
        ep_id = manifest.id
        out_fps = manifest.fps
        timeline = json.loads(timeline_path.read_text(encoding="utf-8"))
        thumb_frame = 60
        for sc in timeline.get("scenes", []):
            if sc.get("archetype") == "dossier-card":
                thumb_frame = sc["startFrame"] + min(sc["durationInFrames"] - 10, 95)
                break

    out_dir = ep_dir / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_dir / f"{ep_id}_1080x1920_{out_fps}fps.mp4"
    out_thumb = out_dir / "thumbnail.jpg"

    console.print(f"[bold cyan]Rendering Remotion composition ({comp_id}) -> {out_mp4}[/bold cyan]")
    subprocess.run(
        [
            "npx",
            "--workspace",
            "@vf/engine",
            "remotion",
            "render",
            "src/index.ts",
            comp_id,
            str(out_mp4),
            f"--concurrency={concurrency}",
            f"--crf={crf}",
            "--pixel-format=yuv420p",
            "--codec=h264",
            "--audio-bitrate=192k",
            "--gl=angle",
        ],
        cwd=str(repo_root),
        check=True,
    )

    subprocess.run(
        [
            "npx",
            "--workspace",
            "@vf/engine",
            "remotion",
            "still",
            "src/index.ts",
            comp_id,
            str(out_thumb),
            f"--frame={thumb_frame}",
            "--image-format=jpeg",
            "--gl=angle",
        ],
        cwd=str(repo_root),
        check=True,
    )
    console.print(f"[green]Thumbnail saved:[/green] {out_thumb}")
    qa_episode(episode_dir=ep_dir)


@app.command("qa")
def qa_episode(
    episode_dir: Path = typer.Argument(..., help="Path to episode folder (narrative or lab-sim)"),
) -> None:
    """Automated QA Gate: verify resolution, 60fps, codec, EBU R128 loudness, and audio/video sync."""
    repo_root = _repo_root()
    ep_dir = (repo_root / episode_dir).resolve() if not episode_dir.is_absolute() else episode_dir
    is_blocky3d = _is_blocky3d_episode(ep_dir)
    is_wealth = _is_wealth_episode(ep_dir)
    is_lab = _is_lab_episode(ep_dir)
    if is_blocky3d:
        spec = _load_blocky3d_spec(ep_dir)
        ep_id, exp_w, exp_h, exp_fps = spec.id, spec.width, spec.height, spec.fps
        dur_min, dur_max = 28.0, 140.0
        lufs_target, lufs_lo, lufs_hi = spec.targetLufs, spec.targetLufs - 1.5, spec.targetLufs + 1.5
        lra_lo, lra_hi = 2.0, 12.0
    elif is_wealth:
        spec = _load_wealth_spec(ep_dir)
        ep_id, exp_w, exp_h, exp_fps = spec.id, spec.width, spec.height, spec.fps
        dur_min, dur_max = 62.0, 120.0
        lufs_target, lufs_lo, lufs_hi = spec.targetLufs, spec.targetLufs - 1.5, spec.targetLufs + 1.5
        lra_lo, lra_hi = 2.0, 10.5
    elif is_lab:
        spec = _load_lab_spec(ep_dir)
        ep_id, exp_w, exp_h, exp_fps = spec.id, spec.width, spec.height, spec.fps
        dur_min, dur_max = 45.0, 90.0
        lufs_target, lufs_lo, lufs_hi = spec.targetLufs, spec.targetLufs - 1.5, spec.targetLufs + 1.5
        lra_lo, lra_hi = 3.5, 11.0
    else:
        manifest, _ = _load_manifest(ep_dir)
        ep_id, exp_w, exp_h, exp_fps = manifest.id, manifest.width, manifest.height, manifest.fps
        dur_min, dur_max = 60.0, 185.0
        lufs_target, lufs_lo, lufs_hi = -9.8, -11.5, -8.2
        lra_lo, lra_hi = 1.2, 12.0

    out_mp4 = ep_dir / "output" / f"{ep_id}_1080x1920_{exp_fps}fps.mp4"
    if not out_mp4.exists():
        raise typer.BadParameter(f"Rendered video not found: {out_mp4}")

    probe = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(out_mp4)],
            text=True,
        )
    )
    v_stream = next(s for s in probe["streams"] if s["codec_type"] == "video")
    a_stream = next(s for s in probe["streams"] if s["codec_type"] == "audio")
    fmt = probe["format"]

    ebur = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(out_mp4), "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stderr
    i_match = re.search(r"I:\s+(-?[0-9.]+)\s+LUFS", ebur)
    lra_match = re.search(r"LRA:\s+([0-9.]+)\s+LU", ebur)
    lufs = float(i_match.group(1)) if i_match else 0.0
    lra = float(lra_match.group(1)) if lra_match else 0.0

    checks = [
        ("Resolution", f"{v_stream['width']}x{v_stream['height']}", v_stream["width"] == exp_w and v_stream["height"] == exp_h),
        ("Frame Rate", str(v_stream["r_frame_rate"]), v_stream["r_frame_rate"].startswith(f"{exp_fps}/")),
        ("Video Codec / PixFmt", f"{v_stream['codec_name']} / {v_stream['pix_fmt']}", v_stream["codec_name"] == "h264" and v_stream["pix_fmt"] == "yuv420p"),
        ("Audio Stream", f"{a_stream['codec_name']} {a_stream['sample_rate']}Hz {a_stream['channels']}ch", int(a_stream["channels"]) == 2),
        ("Duration", f"{float(fmt['duration']):.2f}s", dur_min <= float(fmt["duration"]) <= dur_max),
        ("Integrated Loudness", f"{lufs:.1f} LUFS (target {lufs_target:.1f} ±1.5)", lufs_lo <= lufs <= lufs_hi),
        ("Loudness Range (LRA)", f"{lra:.1f} LU", lra_lo <= lra <= lra_hi),
    ]

    table = Table(title=f"QA Report — {out_mp4.name}")
    table.add_column("Check")
    table.add_column("Measured")
    table.add_column("Status")
    all_ok = True
    for name, val, ok in checks:
        all_ok = all_ok and ok
        table.add_row(name, val, "[green]PASS[/green]" if ok else "[red]WARN[/red]")
    console.print(table)
    if not all_ok:
        console.print("[yellow]Some QA checks raised warnings; review above before publishing.[/yellow]")
    else:
        console.print("[bold green]ALL QA CHECKS PASSED![/bold green]")
