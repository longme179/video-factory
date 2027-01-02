#!/usr/bin/env python3
"""
VF Studio V3.5 — Toggleable Guardrails & Reusable Preset Engine (`vf-guard`).

Zero-dependency stdlib + ffmpeg runner enforcing modular production guardrails
from `config/guardrails.json` and applying visual/render presets from
`config/presets/vf_presets.json`.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[4]
PRESETS_PATH = REPO_ROOT / "config" / "presets" / "vf_presets.json"
GUARDRAILS_PATH = REPO_ROOT / "config" / "guardrails.json"
ACTIONS_MANIFEST = REPO_ROOT / "assets" / "three_studio" / "actions_v3_manifest.json"
ASSETS_THREE = REPO_ROOT / "assets" / "three_studio"
PUB_THREE = REPO_ROOT / "packages" / "engine" / "public" / "three_studio"

LEGACY_VIET_NAMES = {"minh", "khai", "linh", "hung", "chu nam", "chú năm", "thầy hùng"}


def load_json(p: Path) -> dict[str, Any]:
    return json.loads(p.read_text(encoding="utf-8"))


def save_json(p: Path, data: dict[str, Any]) -> None:
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# 1. Preset Resolution & Application
# ---------------------------------------------------------------------------
def resolve_preset(preset_name: str | None = None) -> tuple[str, dict[str, Any]]:
    cfg = load_json(PRESETS_PATH)
    presets = cfg.get("presets", {})
    name = preset_name or cfg.get("default_preset", "aura_cinema_v35")
    if name not in presets:
        avail = ", ".join(sorted(presets.keys()))
        raise ValueError(f"Unknown preset '{name}'. Available presets: {avail}")
    return name, presets[name]


def apply_preset_to_timeline(
    timeline: dict[str, Any],
    preset_name: str | None = None,
) -> tuple[dict[str, Any], str, dict[str, Any]]:
    chosen_name = preset_name or timeline.get("preset")
    name, preset = resolve_preset(chosen_name)
    out = dict(timeline)
    out["preset"] = name

    # Preset renderProfile forms the base; explicit per-timeline renderProfile keys override cleanly.
    merged_profile = dict(preset.get("renderProfile", {}))
    merged_profile.update(timeline.get("renderProfile") or {})
    out["renderProfile"] = merged_profile

    if "vhs_preset" not in out and preset.get("vhsPreset"):
        out["vhs_preset"] = preset.get("vhsPreset")

    # Sync legacy top-level enableN8AO / enableDOF flags for full compatibility.
    if "enableN8AO" in merged_profile:
        out["enableN8AO"] = bool(merged_profile["enableN8AO"])
    if "enableDOF" in merged_profile:
        out["enableDOF"] = bool(merged_profile["enableDOF"])
    return out, name, preset


# ---------------------------------------------------------------------------
# 2. Pre-Render Guardrails
# ---------------------------------------------------------------------------
def _rule_active(
    rule_id: str,
    rules_cfg: dict[str, Any],
    disabled: set[str],
    enabled_override: set[str],
) -> tuple[bool, str, dict[str, Any]]:
    r = rules_cfg.get(rule_id)
    if not r:
        return False, "warn", {}
    if rule_id in disabled:
        return False, r.get("severity", "warn"), r.get("params", {})
    if rule_id in enabled_override:
        return True, r.get("severity", "warn"), r.get("params", {})
    return bool(r.get("enabled", True)), r.get("severity", "warn"), r.get("params", {})


def check_action_exists(tl: dict[str, Any]) -> list[str]:
    if not ACTIONS_MANIFEST.exists():
        return [f"Missing actions manifest: {ACTIONS_MANIFEST}"]
    man = load_json(ACTIONS_MANIFEST)
    valid_h = {c["name"] for c in man.get("humanoid", {}).get("clips", [])}
    valid_c = {c["name"] for c in man.get("cat", {}).get("clips", [])}
    issues: list[str] = []
    for shot in tl.get("shots", []):
        sid = shot.get("id", "?")
        for a in shot.get("actors", []):
            act = a.get("action", "")
            is_cat = a.get("preset") == "milo"
            valid = valid_c if is_cat else valid_h
            if act not in valid:
                issues.append(f"{sid}/{a.get('id')}: unknown action '{act}' (not in {'cat' if is_cat else 'humanoid'} manifest)")
    return issues


def check_assets_exist(tl: dict[str, Any]) -> list[str]:
    issues: list[str] = []
    checked: set[Path] = set()

    def _chk(label: str, path: Path) -> None:
        if path in checked:
            return
        checked.add(path)
        if not path.exists():
            issues.append(f"Missing {label}: {path.relative_to(REPO_ROOT) if path.is_relative_to(REPO_ROOT) else path}")

    for shot in tl.get("shots", []):
        sid = shot.get("id", "?")
        z = shot.get("zone_glb")
        if z:
            _chk(f"{sid} stage", ASSETS_THREE / "stages" / f"{z}.glb")
        for a in shot.get("actors", []):
            pr = a.get("preset")
            if pr:
                _chk(f"{sid} cast", ASSETS_THREE / "cast" / f"{pr}.glb")
            hat = a.get("party_hat")
            if hat:
                _chk(f"{sid} hat", ASSETS_THREE / "props" / f"{hat}.glb")
            hp = a.get("held_prop")
            if isinstance(hp, dict) and hp.get("glb"):
                _chk(f"{sid} held_prop", ASSETS_THREE / "props" / f"{hp['glb']}.glb")
        for p in shot.get("props", []) or []:
            if p.get("glb"):
                _chk(f"{sid} prop", ASSETS_THREE / "props" / f"{p['glb']}.glb")
        sl = shot.get("screen_slide")
        if isinstance(sl, dict) and sl.get("png"):
            _chk(f"{sid} slide", ASSETS_THREE / "slides" / sl["png"])

    audio_src = tl.get("audioSrc")
    if audio_src:
        rel = audio_src.removeprefix("three_studio/")
        cand1 = PUB_THREE / rel
        cand2 = ASSETS_THREE / rel
        if not cand1.exists() and not cand2.exists():
            issues.append(f"Missing audioSrc: {audio_src} (checked public/three_studio & assets/three_studio)")
    return issues


def check_gate_clearance(tl: dict[str, Any], params: dict[str, Any]) -> list[str]:
    min_y = float(params.get("min_y_m", 0.65))
    x_min = float(params.get("x_min", 68.0))
    x_max = float(params.get("x_max", 86.0))
    max_z = float(params.get("max_z_m", 2.35))
    issues: list[str] = []
    for shot in tl.get("shots", []):
        if shot.get("zone_glb") not in ("campus_full", "zone1_block_a_gate"):
            continue
        cam = shot.get("camera", {})
        if cam.get("mode") != "custom":
            continue
        for key in ("loc_bl", "end_loc_bl"):
            pt = cam.get(key)
            if isinstance(pt, list) and len(pt) == 3:
                x, y, z = float(pt[0]), float(pt[1]), float(pt[2])
                if x_min <= x <= x_max and z <= max_z and y < min_y:
                    issues.append(
                        f"{shot.get('id')}.{key}=[{x:.2f},{y:.2f},{z:.2f}] has Y<{min_y:.2f}m near Block A iron gate!"
                    )
    return issues


def check_lipsync_visemes_present(tl: dict[str, Any]) -> list[str]:
    vis = tl.get("visemes") or {}
    issues: list[str] = []
    checked_roles: set[str] = set()
    for shot in tl.get("shots", []):
        for a in shot.get("actors", []):
            sr = (a.get("face") or {}).get("speaking_role")
            if sr and sr not in checked_roles:
                checked_roles.add(sr)
                if not vis.get(sr) and not vis.get(a.get("id", "")):
                    issues.append(f"speaking_role '{sr}' has no 30fps lip-sync visemes in timeline.visemes")
    return issues


def check_voice_priority(tl_path: Path, tl: dict[str, Any], params: dict[str, Any]) -> list[str]:
    min_gap = float(params.get("min_gap_s", 0.03))
    manifest_p = tl_path.parent / "audio_manifest.json"
    if not manifest_p.exists():
        return []
    man = load_json(manifest_p)
    cues = man.get("cues", [])
    sfx_events = man.get("sfx", []) or man.get("sfx_events", [])
    issues: list[str] = []
    for ev in sfx_events:
        st = float(ev.get("start", ev.get("t", -1.0)))
        name = str(ev.get("file", ev.get("id", "")))
        if st < 0 or not any(k in name.lower() for k in ("huss", "slap", "boom", "punch", "explosion")):
            continue
        for c in cues:
            c_st, c_en = float(c.get("start", 0.0)), float(c.get("end", 0.0))
            if c_st <= st < (c_en + min_gap) and "huss" not in str(c.get("text", "")).lower():
                issues.append(
                    f"Loud SFX '{name}' @ {st:.2f}s overlaps unfinished cue '{c.get('id')}' (ends {c_en:.2f}s)"
                )
    return issues


def check_voice_contract(tl_path: Path, tl: dict[str, Any]) -> list[str]:
    issues: list[str] = []
    for c in tl.get("cues", []):
        spk = str(c.get("speaker", "")).strip().lower()
        if spk in LEGACY_VIET_NAMES:
            issues.append(f"Cue '{c.get('id')}' uses legacy non-English speaker '{c.get('speaker')}' (use English cast names)")
    manifest_p = tl_path.parent / "audio_manifest.json"
    if manifest_p.exists():
        man = load_json(manifest_p)
        for c in man.get("cues", []):
            engine = str(c.get("engine", "")).lower()
            role = str(c.get("role", "")).lower()
            if "gptsovits" in engine and role not in ("leo", "minh"):
                issues.append(f"Cue '{c.get('id')}' assigns GPT-SoVITS ITT voice to non-protagonist role '{role}'")
    return issues


def check_prop_hand_sync(tl: dict[str, Any]) -> list[str]:
    """
    Ensure every hand-interactive prop (basketball dribble, overhand throw, bone-attached prop)
    is strictly bound to a live skeleton bone via `prop.sync` — NEVER blind hardcoded world bounce/offsets!
    """
    issues: list[str] = []
    for shot in tl.get("shots", []):
        sid = shot.get("id", "?")
        actors = shot.get("actors") or []
        props = shot.get("props") or []
        actor_ids = {a.get("id") for a in actors}

        # 1. Validate every prop that declares `sync` or deprecated blind `bounce_amp`
        dribble_bound_actors: set[str] = set()
        throw_bound_actors: set[str] = set()
        for p in props:
            pid = p.get("id", "?")
            sync = p.get("sync")
            if isinstance(sync, dict):
                aid = sync.get("actor_id")
                mode = sync.get("mode")
                if aid not in actor_ids:
                    issues.append(f"{sid}/{pid}: sync.actor_id '{aid}' not found in shot actors {sorted(a for a in actor_ids if a)}")
                if mode == "dribble" and aid:
                    dribble_bound_actors.add(aid)
                elif mode == "throw_release" and aid:
                    throw_bound_actors.add(aid)
            elif p.get("bounce_amp") and p.get("glb") == "basketball":
                issues.append(
                    f"{sid}/{pid}: basketball uses blind bounce_amp/bounce_hz without live bone `sync` (use sync.mode='dribble'!)"
                )

        # 2. Every actor dribbling MUST have a bone-synced dribble prop (no invisible air-dribbling or desync!)
        for a in actors:
            aid = a.get("id", "?")
            act = a.get("action", "")
            if act == "act_dribble_ball" and aid not in dribble_bound_actors:
                issues.append(
                    f"{sid}/{aid}: plays 'act_dribble_ball' without a prop bound via sync={{mode:'dribble', actor_id:'{aid}'}}"
                )
            if act == "act_throw_overhand":
                has_blind_moving_ball = any(
                    (p.get("glb") == "basketball" and p.get("end_pos_bl") and not p.get("sync"))
                    for p in props
                )
                if has_blind_moving_ball and aid not in throw_bound_actors:
                    issues.append(
                        f"{sid}/{aid}: plays 'act_throw_overhand' with un-synced moving basketball (use sync.mode='throw_release'!)"
                    )
    return issues


def run_preflight(
    tl_path: Path,
    disabled: set[str],
    enabled_override: set[str],
) -> int:
    tl = load_json(tl_path)
    gcfg = load_json(GUARDRAILS_PATH).get("rules", {})

    checks = [
        ("action_exists", lambda p: check_action_exists(tl)),
        ("assets_exist", lambda p: check_assets_exist(tl)),
        ("gate_clearance", lambda p: check_gate_clearance(tl, p)),
        ("prop_hand_sync", lambda p: check_prop_hand_sync(tl)),
        ("lipsync_visemes_present", lambda p: check_lipsync_visemes_present(tl)),
        ("voice_priority", lambda p: check_voice_priority(tl_path, tl, p)),
        ("voice_contract", lambda p: check_voice_contract(tl_path, tl)),
    ]

    errors = 0
    warns = 0
    print(f"[vf-guard PRE] Checking {tl_path} (preset={tl.get('preset', 'default')})")
    for rid, fn in checks:
        active, sev, params = _rule_active(rid, gcfg, disabled, enabled_override)
        if not active:
            print(f"  [SKIP] {rid}")
            continue
        issues = fn(params)
        if not issues:
            print(f"  [PASS] {rid}")
        else:
            tag = "FAIL" if sev == "error" else "WARN"
            if sev == "error":
                errors += len(issues)
            else:
                warns += len(issues)
            print(f"  [{tag}] {rid} ({len(issues)} issue{'s' if len(issues) != 1 else ''}):")
            for msg in issues[:12]:
                print(f"         - {msg}")
    print(f"[vf-guard PRE] Summary: errors={errors}, warnings={warns}")
    return 1 if errors > 0 else 0


# ---------------------------------------------------------------------------
# 3. Post-Render Guardrails
# ---------------------------------------------------------------------------
def check_zero_black_frames(mp4_path: Path, params: dict[str, Any]) -> tuple[list[str], str]:
    d = float(params.get("min_duration_s", 0.03))
    pth = float(params.get("pix_th", 0.10))
    cmd = [
        "ffmpeg", "-hide_banner", "-i", str(mp4_path),
        "-vf", f"blackdetect=d={d}:pix_th={pth}",
        "-f", "null", "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    hits = [ln.strip() for ln in proc.stderr.splitlines() if "black_start:" in ln]
    if hits:
        return [f"Black frame segment detected: {h}" for h in hits], f"{len(hits)} black segments"
    return [], "0 black frames"


def check_audio_loudness_lufs(mp4_path: Path, params: dict[str, Any]) -> tuple[list[str], str]:
    min_lufs = float(params.get("min_lufs", -13.5))
    max_lufs = float(params.get("max_lufs", -10.0))
    max_tp = float(params.get("max_true_peak_dbfs", -0.8))
    cmd = [
        "ffmpeg", "-hide_banner", "-i", str(mp4_path),
        "-af", "ebur128=peak=true",
        "-f", "null", "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    stderr = proc.stderr
    m_i = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", stderr)
    m_tp = re.findall(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", stderr)
    if not m_i:
        return ["Could not measure integrated loudness (missing audio stream?)"], "no audio"
    lufs = float(m_i[-1])
    tp = float(m_tp[-1]) if m_tp else -99.0
    detail = f"I={lufs:.1f} LUFS, TP={tp:.1f} dBFS"
    issues: list[str] = []
    if lufs < min_lufs or lufs > max_lufs:
        issues.append(f"Integrated loudness {lufs:.1f} LUFS outside target [{min_lufs}, {max_lufs}] LUFS")
    if tp > max_tp:
        issues.append(f"True Peak {tp:.1f} dBFS exceeds ceiling {max_tp} dBFS")
    return issues, detail


def generate_auto_qa_sheet(mp4_path: Path, tl_path: Path | None) -> Path:
    qdir = mp4_path.parent / f"qa_{mp4_path.stem}"
    qdir.mkdir(parents=True, exist_ok=True)
    picks: list[tuple[str, float]] = []
    if tl_path and tl_path.exists():
        tl = load_json(tl_path)
        shots = tl.get("shots", [])
        step = max(1, len(shots) // 12)
        for s in shots[::step][:12]:
            mid = 0.5 * (float(s["start_s"]) + float(s["end_s"]))
            picks.append((str(s["id"]).split("_")[0], mid))
    if not picks:
        # Fallback: probe duration & pick 6 evenly spaced timestamps
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(mp4_path)],
            capture_output=True, text=True, check=True,
        )
        dur = max(1.0, float(probe.stdout.strip()))
        picks = [(f"F{i+1}", dur * (i + 0.5) / 6.0) for i in range(6)]

    # Pad/trim to a clean 3-column grid (6, 9, or 12 frames)
    cols = 4 if len(picks) >= 12 else 3
    rows = max(1, len(picks) // cols)
    picks = picks[: cols * rows]

    imgs: list[str] = []
    for i, (lbl, t) in enumerate(picks):
        p = qdir / f"f{i:02d}.png"
        subprocess.run(
            ["ffmpeg", "-y", "-ss", f"{t:.3f}", "-i", str(mp4_path), "-frames:v", "1", str(p)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        imgs.append(str(p))

    out_sheet = mp4_path.parent / f"{mp4_path.stem}_qa_sheet.jpg"
    fc = ""
    for i, (lbl, t) in enumerate(picks):
        fc += f'[{i}:v]scale=320:568,drawtext=text="{lbl} {t:.1f}s":x=10:y=10:fontsize=22:fontcolor=0xffe047:box=1:boxcolor=black@0.72[v{i}];'
    row_tags = []
    for r in range(rows):
        chunk = "".join(f"[v{r * cols + c}]" for c in range(cols))
        fc += f"{chunk}hstack=inputs={cols}[r{r}];"
        row_tags.append(f"[r{r}]")
    if rows > 1:
        fc += f"{''.join(row_tags)}vstack=inputs={rows}[out]"
    else:
        fc = fc.replace("[r0];", "[out]")
    cmd = ["ffmpeg", "-y"]
    for im in imgs:
        cmd += ["-i", im]
    cmd += ["-filter_complex", fc, "-map", "[out]", "-q:v", "2", str(out_sheet)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_sheet


def check_seamless_loop(mp4_path: Path, params: dict[str, Any]) -> tuple[list[str], str]:
    """Compare first and last rendered frames to verify TikTok seamless loop continuity."""
    min_sim = float(params.get("min_similarity", 0.80))
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(mp4_path)],
        capture_output=True, text=True, check=True,
    )
    dur = max(0.2, float(probe.stdout.strip()))
    def _grab(ts: float) -> bytes:
        return subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{max(0.0, ts):.3f}", "-i", str(mp4_path),
             "-frames:v", "1", "-vf", "scale=90:160:flags=bilinear", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
            capture_output=True, check=True,
        ).stdout
    b0 = _grab(0.05)
    b1 = _grab(max(0.05, dur - 0.08))
    if not b0 or len(b0) != len(b1):
        return ["Could not extract first/last frames for loop check"], "extract failed"
    diffs = [abs(a - b) / 255.0 for a, b in zip(b0, b1)]
    mean_diff = sum(diffs) / max(1, len(diffs))
    sim = max(0.0, 1.0 - mean_diff * 3.0)
    detail = f"loop_sim={sim:.2f} (target >= {min_sim:.2f})"
    if sim < min_sim:
        return [f"First/last frame seam mismatch: {detail}"], detail
    return [], detail


def run_postrender(
    mp4_path: Path,
    tl_path: Path | None,
    disabled: set[str],
    enabled_override: set[str],
    force_qa: bool = False,
) -> int:
    if not mp4_path.exists():
        print(f"[vf-guard POST] ERROR: MP4 not found: {mp4_path}", file=sys.stderr)
        return 1
    gcfg = load_json(GUARDRAILS_PATH).get("rules", {})
    eff_disabled = set(disabled)
    eff_enabled = set(enabled_override)
    preset_audio_cfg: dict[str, Any] = {}
    if tl_path and tl_path.exists():
        try:
            tl = load_json(tl_path)
            if tl.get("expect_seamless_loop"):
                eff_enabled.add("seamless_loop_check")
            p_name = tl.get("preset")
            if p_name:
                _, p_cfg = resolve_preset(p_name)
                for r_dis in p_cfg.get("disabledGuardrails", []):
                    if r_dis not in enabled_override:
                        eff_disabled.add(r_dis)
                preset_audio_cfg = p_cfg.get("audio", {})
        except Exception:
            pass
    errors = 0
    warns = 0
    print(f"[vf-guard POST] Inspecting {mp4_path.name}")

    # 1. Zero Black Frames
    active, sev, params = _rule_active("zero_black_frames", gcfg, eff_disabled, eff_enabled)
    if active:
        issues, detail = check_zero_black_frames(mp4_path, params)
        if not issues:
            print(f"  [PASS] zero_black_frames ({detail})")
        else:
            tag = "FAIL" if sev == "error" else "WARN"
            if sev == "error":
                errors += len(issues)
            else:
                warns += len(issues)
            print(f"  [{tag}] zero_black_frames ({detail}):")
            for m in issues[:8]:
                print(f"         - {m}")
    else:
        print("  [SKIP] zero_black_frames")

    # 2. Audio Loudness LUFS (preset-aware window for Dreamcore -20 LUFS vs Analog/Rules -12 LUFS!)
    active, sev, params = _rule_active("audio_loudness_lufs", gcfg, eff_disabled, eff_enabled)
    if active:
        lufs_params = dict(params)
        lr = preset_audio_cfg.get("lufsRange")
        if isinstance(lr, list) and len(lr) == 2:
            lufs_params["min_lufs"] = float(lr[0])
            lufs_params["max_lufs"] = float(lr[1])
        if "truePeakDbfs" in preset_audio_cfg:
            lufs_params["max_true_peak_dbfs"] = float(preset_audio_cfg["truePeakDbfs"]) + 0.3
        issues, detail = check_audio_loudness_lufs(mp4_path, lufs_params)
        if not issues:
            print(f"  [PASS] audio_loudness_lufs ({detail})")
        else:
            tag = "FAIL" if sev == "error" else "WARN"
            if sev == "error":
                errors += len(issues)
            else:
                warns += len(issues)
            print(f"  [{tag}] audio_loudness_lufs ({detail}):")
            for m in issues:
                print(f"         - {m}")
    else:
        print("  [SKIP] audio_loudness_lufs")

    # 3. Seamless Loop Check (auto-enabled when timeline.expect_seamless_loop is true)
    active, sev, params = _rule_active("seamless_loop_check", gcfg, eff_disabled, eff_enabled)
    if active:
        issues, detail = check_seamless_loop(mp4_path, params)
        if not issues:
            print(f"  [PASS] seamless_loop_check ({detail})")
        else:
            tag = "FAIL" if sev == "error" else "WARN"
            if sev == "error":
                errors += len(issues)
            else:
                warns += len(issues)
            print(f"  [{tag}] seamless_loop_check ({detail}):")
            for m in issues:
                print(f"         - {m}")

    # 4. Auto QA Contact Sheet
    active, _, _ = _rule_active("auto_qa_sheet", gcfg, eff_disabled, eff_enabled)
    if active or force_qa:
        sheet = generate_auto_qa_sheet(mp4_path, tl_path)
        print(f"  [QA]   auto_qa_sheet -> {sheet}")

    print(f"[vf-guard POST] Summary: errors={errors}, warnings={warns}")
    return 1 if errors > 0 else 0


# ---------------------------------------------------------------------------
# 4. CLI Entrypoint
# ---------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(prog="vf-guard", description="VF Studio V3.5 Presets & Toggleable Guardrails CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list-presets", help="List available render & visual presets")
    sub.add_parser("list-guardrails", help="List all toggleable guardrail rules")

    p_tog = sub.add_parser("toggle", help="Toggle a guardrail rule ON or OFF in config/guardrails.json")
    p_tog.add_argument("rule_id", help="Rule ID (e.g., zero_black_frames, gate_clearance, auto_qa_sheet)")
    p_tog.add_argument("state", choices=["on", "off"], help="Enable or disable rule")
    p_tog.add_argument("--severity", choices=["error", "warn"], default=None, help="Optionally update rule severity")

    p_ap = sub.add_parser("apply-preset", help="Apply a preset's renderProfile to a timeline JSON")
    p_ap.add_argument("preset", help="Preset name (use 'auto' to use timeline.preset or default)")
    p_ap.add_argument("timeline_in", type=Path)
    p_ap.add_argument("timeline_out", type=Path, nargs="?", default=None)
    p_ap.add_argument("--print-render-args", action="store_true", help="Print 'CONCURRENCY CRF PRESET' to stdout")

    p_pre = sub.add_parser("check-pre", help="Run Pre-Render Guardrails on a timeline JSON")
    p_pre.add_argument("timeline", type=Path)
    p_pre.add_argument("--no-rule", action="append", default=[], help="Disable a rule for this run")
    p_pre.add_argument("--enable-rule", action="append", default=[], help="Enable a rule for this run")

    p_post = sub.add_parser("check-post", help="Run Post-Render Guardrails on a rendered MP4")
    p_post.add_argument("mp4", type=Path)
    p_post.add_argument("timeline", type=Path, nargs="?", default=None)
    p_post.add_argument("--qa", action="store_true", help="Force-generate multi-shot QA contact sheet")
    p_post.add_argument("--no-rule", action="append", default=[], help="Disable a rule for this run")
    p_post.add_argument("--enable-rule", action="append", default=[], help="Enable a rule for this run")

    args = ap.parse_args()

    if args.cmd == "list-presets":
        cfg = load_json(PRESETS_PATH)
        def_p = cfg.get("default_preset")
        print(f"VF Studio V3.5 Presets ({PRESETS_PATH.relative_to(REPO_ROOT)}):")
        for k, v in cfg.get("presets", {}).items():
            mark = " [DEFAULT]" if k == def_p else ""
            rp = v.get("renderProfile", {})
            rd = v.get("render", {})
            print(f"  - {k}{mark}: {v.get('description', '')}")
            print(
                f"      N8AO={rp.get('enableN8AO')} DOF={rp.get('enableDOF')} "
                f"GodRays={rp.get('enableGodRays')} Practicals={rp.get('enableBlockAPracticals')} "
                f"Sheen={rp.get('enableGroundSheen')} LightBend={rp.get('enableLightBending')} "
                f"Shadow={rp.get('shadowMapSize')} CRF={rd.get('crf')}"
            )
        return 0

    if args.cmd == "list-guardrails":
        cfg = load_json(GUARDRAILS_PATH)
        print(f"VF Studio V3.5 Guardrails ({GUARDRAILS_PATH.relative_to(REPO_ROOT)}):")
        for k, v in cfg.get("rules", {}).items():
            st = "ON " if v.get("enabled") else "OFF"
            print(f"  [{st}] ({v.get('stage','?'):4s} | {v.get('severity','?'):5s}) {k:24s} — {v.get('description','')}")
        return 0

    if args.cmd == "toggle":
        cfg = load_json(GUARDRAILS_PATH)
        rules = cfg.get("rules", {})
        if args.rule_id not in rules:
            print(f"ERROR: Unknown rule '{args.rule_id}'. Valid: {', '.join(rules.keys())}", file=sys.stderr)
            return 1
        rules[args.rule_id]["enabled"] = args.state == "on"
        if args.severity:
            rules[args.rule_id]["severity"] = args.severity
        save_json(GUARDRAILS_PATH, cfg)
        print(
            f"[vf-guard] Updated '{args.rule_id}' -> enabled={rules[args.rule_id]['enabled']}, "
            f"severity={rules[args.rule_id]['severity']}"
        )
        return 0

    if args.cmd == "apply-preset":
        tl = load_json(args.timeline_in)
        p_req = None if args.preset == "auto" else args.preset
        updated, name, preset = apply_preset_to_timeline(tl, p_req)
        out_p = args.timeline_out or args.timeline_in
        save_json(out_p, updated)
        if args.print_render_args:
            rd = preset.get("render", {})
            print(f"{rd.get('concurrency', 4)} {rd.get('crf', 18)} {name}")
        else:
            print(f"[vf-guard] Applied preset '{name}' -> {out_p}")
        return 0

    if args.cmd == "check-pre":
        return run_preflight(args.timeline, set(args.no_rule), set(args.enable_rule))

    if args.cmd == "check-post":
        return run_postrender(args.mp4, args.timeline, set(args.no_rule), set(args.enable_rule), force_qa=args.qa)

    return 0


if __name__ == "__main__":
    sys.exit(main())
