---
name: video-factory
description: Author, build, preview, and render DreadLore-style 2D vector puppet storytelling shorts (1080x1920 @ 60fps) using the Audio-First Remotion + Python pipeline.
---

# Video Factory Authoring & Production Skill

Use this skill whenever creating a new episode, theme preset, or custom 2D SVG rig in `/home/kimhoanglong/video-factory`.

## 1. The 6-Beat Narrative Formula (350–400 words, ~140 WPM, 150–175s)

Every `episodes/<ep_id>/script.txt` MUST follow this proven retention architecture:
1. **Beat 0 — Auditory Pattern Interrupt (`0–2.8s`):** Zero speech (`introLeadSec: 2.6`). Lead with a signature sound motif + diegetic visual waves.
2. **Beat 1 — Paradox / Counter-Intuitive Hook (`2.8–12s`):** Two short sentences presenting a survival rule or impossible fact that locks curiosity immediately.
3. **Beat 2 — Reality Anchor (`12–18s`):** `dossier-card` (Threat/Anomaly Meter + side icons + typewriter coordinates) -> `tactical-geo-map` (`d3-geo` glowing region + triangulation pins).
4. **Beat 3 — Cozy Setup + 3 Chekhov's Guns + Archive Lore (`18–75s`):** Establish human warmth/normalcy, plant **3 concrete visual objects/instruments**, then cut to `archive-flashback` (silhouette/blueprint style) to explain the lore and survival rule.
5. **Beat 4 — First-Person Encounter + False Relief #1 + Payoff (`75–145s`):** Switch to first-person sensory immersion, include **1 false relief** followed by escalation, cite **ultra-specific numbers/sensory details**, then fire all 3 planted Chekhov's Guns in rapid succession.
6. **Beat 5 — False Relief #2 -> Quiet Twist -> Circular Loop (`145–170s`):** Brief warm resolution (4–6s) shattered by 1 small ominous detail -> live lighting/palette shift -> final line echoes Beat 1 in present tense -> visual loop back to opening close-up.

### Script Pause Markup
Insert `[PAUSE:0.5]` (seconds) on its own line or between sentences to force exact dramatic silences before twists/reveals.

## 2. The 5 Reusable Scene Archetypes

| Archetype | Use For | Key Props |
| :--- | :--- | :--- |
| `parallax-exterior` | Establishing shots, travel, day-to-night shifts, circular opening/ending | `timeOfDay`, `transitionToTimeOfDay`, `cameraZoom`, `mascot`, `subjectRig`, `vfx`, `headlineEcho` |
| `dossier-card` | Bestiary / Anomaly / Case File card (`3–4s`) | `title`, `subtitle`, `meterLabel`, `meterLevel`, `meterValue`, `leftIcon`, `rightIcon`, `footerLine1`, `footerLine2`, `portraitRig` |
| `tactical-geo-map` | Glowing world/region map zoom (`2.5–4s`) | `regionTitle`, `regionSubtitle`, `centerLonLat`, `scale`, `highlightCountries`, `pins`, `triangulationOrigin`, `showRings` |
| `archive-flashback` | Lore / history / scale comparison (`25–45s`) | `style` (`parchment` \| `sonar-blueprint` \| `newsprint`), `beats[]` (silhouette panels, scale bars, accent highlights, tally/counter) |
| `cutaway-stage` | Interior action, Chekhov's Gun props, POV viewport/crack mask | `setting`, `cameraPan`, `propsOnWall`, `gauges`, `povMask`, `mascot`, `companion`, `alarmState`, `lightOut` |

## 3. Audio-First TriggerWord Rule

**Never hardcode timestamps for scenes after Scene 0.** Anchor every scene and SFX cue in `episode.json` using `startTrigger: { phrase: "...", occurrence: 1, offsetSec: -0.15 }`. The pipeline runs TTS -> Whisper forced alignment -> `resolver.py` to compute frame-accurate 60fps boundaries.

## 4. SVG Rig Spec (Custom Per-Episode Assets)

When adding a new monster, vehicle, or creature rig under `packages/engine/src/rigs/` or `episodes/<ep>/assets/`:
- Use crisp dark ink outlines (`stroke="#090D16"`, `strokeWidth={2.5–4}`) + 2–3 layered tonal gradients + subtle rim light.
- Separate articulated parts into `<g transform="translate(px, py) rotate(angle)">` groups with explicit pivot origins so Remotion drives smooth 60fps breathing, swimming, walking, or reaching cycles mathematically.
- Keep `MascotRig` simple and endearing; make the anomaly/monster **3x more detailed** for tonal contrast.

## 5. Standard Staged Workflow (HITL)

> Always invoke the venv binary `packages/pipeline/.venv/bin/vf` directly (do NOT use `uv run`, which re-syncs pinned CUDA/HF packages).

### Category 1 — Narrated 2D Editorial Storytelling (`episode.json` + `script.txt`, Audio V4 `-9.8 LUFS`)
```bash
packages/pipeline/.venv/bin/vf build-audio episodes/ep003_platform_zero
packages/pipeline/.venv/bin/vf render episodes/ep003_platform_zero --concurrency 6
```

### Category 2 — Zero-VO Analog Oscilloscope Lab (`lab_spec.json`, Audio Lab V2 `-11.0 LUFS`)
See `DESIGN_SPEC_CAT2_LAB_SIM.md` for full 4-act physics-to-music design rules:
- **Zero voiceover + 3-Layer Cinematic Physics Audio (`lab_sim/dsp_kit.py`):** Every experiment combines (1) Zero-seam phase-locked physics oscillator with distance air-absorption, (2) Dark `36–80 Hz` sub-bass/tension drone foundation, and (3) Industrial foley & milestone impacts (`breaker_thunk`, `tape_brake_drop`, `milestone_shimmer_hit`, `shutter_slam`) with cinematic dynamic contrast (`LRA 5–7 LU`). Drives BOTH 48kHz stereo audio AND 60fps Remotion telemetry (`LabSimVideo`) with `0.000ms` drift.
- **4-Layer Visual Ergonomics:** Top crimson hook pill + blinking `● REC LAB-XX` header → Center 2.5D atmospheric lab stage → Minimalist retro monospace subtitles → Persistent bottom Oscilloscope / 7-Segment LED / Piano-Roll HUD (`@longme179`).
- **Build & Render:**
```bash
packages/pipeline/.venv/bin/vf build-lab episodes/lab001_why_sirens_sound_scary
packages/pipeline/.venv/bin/vf render episodes/lab001_why_sirens_sound_scary --concurrency 6
```

### Category 3 — Obsidian Swiss Vault Wealth Machine (`wealth_spec.json`, Hybrid Authority + Tactile Coin ASMR `-10.5 LUFS`, `>62s` CRP-ready)
- **Visual Identity:** Matte Charcoal `#0B0D11` × Champagne Brass `#D4AF37` × Compound Emerald `#22C58B` × Inflation Crimson `#E04F45`, Solari mechanical split-flap counters, interlocking Swiss watch gears, and dual-chamber 2D coin physics synced `0.000ms` to metallic coin clinks.
- **Audio Engine:** Calm British narrator (`Kokoro bm_george -0.75st`, ~105–120 surgical words) + deliberate ASMR breathing windows (4 Hz Swiss escapement, Split-Flap clacks, ascending pentatonic coin cascades, inflation furnace rumble, minimalist felt-piano & cello).
- **Build & Render:**
```bash
packages/pipeline/.venv/bin/vf build-wealth episodes/fin001_10k_inflation_vs_compound
packages/pipeline/.venv/bin/vf render episodes/fin001_10k_inflation_vs_compound --concurrency 6
```

### Category 4 — Blocky 3D & Native Linux Roblox Animation (`blocky3d_spec.json`, RTX 4050 Blender 5.2.6 LTS + Multi-Engine Native Suite)
- **Universal RTX 4050 Blender Wrapper:** Always invoke `tools/bin/blender-rtx` (sets `__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia` and runs portable `tools/blender/blender` 5.2.6 LTS with native AgX & CUDA/OptiX; never `/usr/bin/blender`).
- **4 Adapted Linux-Native Roblox Engines (`tools/roblox_native/` & `tools/bin/`):**
  1. **`tools/bin/town-story`** (`CocajolaOffical/town-story-engine`, ★459, MIT): Full `plan.json` → Blender RTX 4050 spring-physics engine with **33 real Roblox avatars** (real clothing/hair/hats), R6/R15 animation libraries, CC0 Kenney/BigSoundBank SFX, ambientCG ground textures, and offline Kokoro (`~/.cache/kokoro` symlinked to `models/kokoro/`). Commands: `tools/bin/town-story cast`, `new`, `voice`, `check`, `preview`, `final`, `demo`.
  2. **`tools/bin/roblox-director`** (`yuzhang-zhong/roblox-style-video`, ★59, MIT): Zero-dependency Node.js + FFmpeg + optional RTX Blender (`--backend auto`) director with **41 face decals + 55 blocky characters**, `director.mjs` (film grammar, `story_arc.svg`, overhead chat bubbles, 20 score moods, 74 SFX, `--motion bounce`), `render_preview.mjs`, and `publish_kit.mjs`.
  3. **`tools/bin/roblox-reels-build`** (`playlikemen/roblox-reels-skill`, ★101, MIT): Three.js + Remotion + Kokoro/faster-whisper (`--gl=angle` hardware GL on RTX 4050) + `short_qa.py` + `hat-town` template.
  4. **Viral Craft & Voice Bible (`.agents/skills/roblox-in-this-town/` → `laSenu/roblox-in-this-town`, ★510, MIT):** Frame-by-frame measured viral specs (1.5s readable character hook, 1.4–2.6s median shot length, player-camera framing, 75+ pitfalls) + measured viral voice presets in `packages/pipeline/src/vf_pipeline/blocky3d/voice_presets.py`:
     - `viral_high_female` (`af_heart +0.6st @ 1.25x` → **199.6 Hz**, **4.17 wps** — exact `laSenu` `170–213 Hz / 3.5–4.7 wps` bullseye!)
     - `viral_high_male` (`am_puck +5.2st @ 1.20x` → **~170 Hz**, **4.05 wps** — energetic high-pitched young-male storyteller)
     - `deadpan_british` (`bm_george -0.55st @ 1.08x` → **~110 Hz** — classic eerie horror narrator)
- **Verified Roblox Blender Rigs (`tools/roblox_blender/`):** `RBX_Toolbox/RBX_Templates.blend`, SHA-256 verified Aeresei `Blender R6 Rig.blend` V2.22, official `Roblox/avatar`, `Cautioned/Blender-Animations-Plugin`, plus reusable textures in `assets/blocky3d_textures/`.
- **Build & Render (Custom Video-Factory Episodes):**
```bash
packages/pipeline/.venv/bin/vf build-blocky3d-audio episodes/<ep_id>
tools/bin/blender-rtx -b --factory-startup --python <renderer.py> -- --timeline episodes/<ep_id>/build/shot_timeline.json --mode full
packages/pipeline/.venv/bin/vf render episodes/<ep_id> --concurrency 6
```

### Category 5 — HCMUE-in-3D Studio V2 (`"In this school..."` Series — LOCKED GOLDEN STANDARD)
See **`docs/GOLDEN_STANDARD_STUDIO_V2.md`** and **`docs/MOTION_CAMERA_VFX_BIBLE.md`** (non-negotiable production rules):
- **Filmic High-Contrast Color Grading (`campus_studio/color_grading.py`):** ALWAYS use `apply_filmic_eevee_settings()` + `apply_filmic_lighting()` (`AgX - High Contrast`, Blender 5.2 **Fast GI AO `use_fast_gi=True`**, `3.5:1–5:1` Key:Fill + `280W` cool Rim, `FilmicGradeComp` Lift/Gamma/Gain + selective Bloom, grounded linear albedos `<= 0.78`, and FFmpeg S-curve/vignette post-grade). NEVER revert to flat Log `exposure=+0.35` / `HDRI=1.65` / `use_fast_gi=False`.
- **4-Layer Facial Rig + Natural Look-At (`campus_studio/facial_rig.py` + `characters.py`):** ALWAYS build cast with `use_4layer_face=True` (39 independent RGBA sprites: UV-tracking pupils + seamless elliptical blinking lids + 8 brows + 12 audio-driven lip-sync visemes via `extract_audio_visemes()` + blush/sweat FX) and drive gaze with `aim_character_gaze()` (Neck 35% + Head 65% + Eye pupil darting — characters ALWAYS look at their partner/prop, never double-staring at camera!).
- **180° Shot/Reverse-Shot Directing (`campus_studio/directing.py`):** Stage dialogues face-to-face via `compute_dialogue_staging()` and cut cleanly across the same `cam_side` (`shot_profile_90` -> `shot_ots` `52mm f/2.4` -> reverse `shot_ots` -> `shot_closeup` `70mm f/2.2` with real Thin-Lens DOF focused on active speaker).
- **English Cast & Strict Voice Contract (`vf_pipeline.voice.itt_engine`):** English names (`Leo`, `Marcus`, `Maya`, `Mr. Cole`, `Chef Sam`, `Milo`). **ONLY Leo** uses the fine-tuned **GPT-SoVITS v2** model (`models/itt_gptsovits/`, `cut0`, `engdict-hot.rep` heteronym fixes + Whisper `WER <= 0.05` auto-retry); supporting cast use Kokoro; Milo uses real cat SFX.
- **High-Visibility Captions (`CampusStoryVideo`):** Bold **Montserrat-900 Sans-Serif** inside a clean dark translucent pill (zero Serif, auto-hidden on silence/comedy drops, `@longme179` watermark).
- **Hybrid Motion Library & VFX/Camera FX (`campus_studio/motion_mixer.py`, `vfx_lib.py`, `camera_fx.py`):** Use `queue_nla_action()` to blend the **22 reusable actions** in `assets/campus_studio/actions_lib.blend` (6 real unrestricted CMU BVH mocap clips + 12 snappy Bezier humanoid actions + 4 cat actions), layered with `vfx_lib.py` (impact flash, 3D slash arc, particle bursts, comic popups, speedlines, POV blur) and `camera_fx.py` (whip-pan, punch-zoom, impact shake, handheld micro-drift).
- **Pro Audio & Real WAV SFX (`tools/bin/soundcraft-cli` + `campus_studio/soundcraft_mix.py`):** NEVER synthesize procedural NumPy beeps! Pick real 48 kHz WAV SFX via `pick_sfx()` from the **97-file library** (`assets/sfx_library/manifest.json`) and mix via `mix_episode_audio()` through native `storytold/soundcraft` CLI v0.21.0 (`ROOM_PRESETS`, `-15 dB` VO ducking, `mute_bgm_windows`, `-11.5 LUFS` / `LRA >= 7.0 LU` / `True Peak <= -1.0 dBFS`).

### Category 6 — HCMUE-in-3D Studio V3 (Blender MCP Asset Forge + Three.js Remotion 30fps — FAST DEFAULT!)
See **`docs/STUDIO_V3_THREEJS_BLENDERMCP.md`** (~24× faster than Blender EEVEE, ~2 min per 80s episode on RTX 4050):
- **Blender MCP (`tools/bin/blender-mcp-gui`):** Official Blender Lab MCP extension (`https://www.blender.org/lab/mcp-server/`, v1.0.3, `blender` Antigravity plugin -> `blender_blender`) enabled in Blender 5.2 with Auto Start for interactive 3D prop/character/stage sculpting & Draco GLB export into `assets/three_studio/`.
- **100% Uncut Complete Campus GLB (`campus_full.glb`, `2.7 MB`) + 6 Redesigned R15 Vinyl-Pixar T-Pose Cast + 18 Full-Body 30fps Actions + 30fps WAV Lip-Sync (`audio_visemes.py`):** `assets/three_studio/{stages/campus_full.glb,cast,props,actions_humanoid_v3.glb,actions_cat_v3.glb}` — ALWAYS use `"zone_glb": "campus_full"` (ALL 8 collections `00..07`, 1,852 meshes batched by material -> ZERO missing background buildings/trees from any angle!).
- **Declarative Three.js Engine (`packages/engine/src/three_studio/`):** `<Composition id="ThreeCampusStudio" />` renders `THREE.AgXToneMapping` + offline `<Lightformer>` Studio IBL + 2048px PCF shadows + selective `Bloom` + `DepthOfField` + 4-Layer `CanvasTexture` Face Rig + Look-At Gaze + 180° OTS/CU directing + comic VFX + `Montserrat-900` captions at **30fps**.
- **Render Command:**
```bash
tools/bin/render-three-studio episodes/<ep_id>/build/three_timeline.json episodes/<ep_id>/<ep_id>_FINAL_1080x1920_30fps.mp4 4 18
```

### Category 7 — VF Studio V4.1 Autonomous Idea-to-MP4 TikTok Liminal / Dreamcore / Analog / POV Rules (`tools/bin/vf-produce`)
Turn any user idea into a finished, voiced, sound-designed, optionally VHS-graded, guardrail-verified **1080×1920 TikTok MP4** from **one declarative `spec.json`** without writing throwaway build scripts:
1. **Pick 1 of 5 Proven TikTok Formats** (templates in `config/templates/tiktok_autonomous_templates.json`):
   - **60s Zero-Text Poolrooms/Liminal 1-Take** (`engine: "three_campus"`, `preset: "tiktok_poolrooms_clean"`, `mood: "poolrooms_cyan"`, 0 VHS, 0 text, ASMR footsteps/drips or ambient pad `-20 LUFS`).
   - **14s Megalophobia / Bliss Dreamcore** (`engine: "three_campus"` or `"tiktok_liminal"`, `preset: "tiktok_dreamcore_bliss"`, `mood: "dreamcore_bliss"`, 4×3.5s angles or 8×1.8s plates, 0 VHS, `-20 LUFS`).
   - **9–15s Seamless-Loop Analog / Uncanny 2D** (`engine: "tiktok_liminal"`, `preset: "tiktok_analog_vhs"`, `expect_seamless_loop: true`, `scream_loop` / `win95_analog` / `cutout_puppet` / `eas_broadcast`, `vhs_preset: "crt_broadcast_local58"` or `"glitch_red_analog"`).
   - **65–85s POV Rules Horror at Night Campus** (`engine: "three_campus"`, `preset: "tiktok_pov_rules"`, `mood: "analog_crt_night"`, `flashlight: true`, `caption_above_phone: true`, `overlays.ios_rule_banner` + `overlays.held_phone`, `ios_ping` every 12–15s, `-12 LUFS`).
   - **VN 3D Backrooms/Poolrooms Lore Explainer** (`engine: "three_campus"`, `RoToiChoi_VN` `vi_lora` + `karaoke_vn` captions + real 3D walkthrough).
2. **Preview Key Frames First (`--still`):**
```bash
tools/bin/vf-produce episodes/<ep_id>/spec.json episodes/<ep_id>/preview_f30.png --still 30
```
3. **One-Command Autonomous Build + Render + VHS + QA:**
```bash
tools/bin/vf-produce episodes/<ep_id>/spec.json episodes/<ep_id>/<ep_id>_FINAL_1080x1920.mp4 --qa
```
4. **Standalone Physical VHS Pass (`ntsc-rs v0.9.7`):**
```bash
tools/bin/vhs-grade in.mp4 out_vhs.mp4 vhs_1989_kane   # or crt_broadcast_local58 | digicam_2006_dreamcore | glitch_red_analog
```
