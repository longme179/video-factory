---
trigger: always_on
---
# VF Studio (Video Factory Studio V3.3) — Workspace Turnkey Rules

Whenever working inside this repository (`video-factory`, canonical system name: **VF Studio**, brand handle `@longme179`), follow these locked production standards:

1. **Read the Master Bible First:**
   - **Master Bible (Single Source of Truth):** `docs/VF_STUDIO_MASTER_BIBLE.md`
   - Deep-Dives: `docs/STUDIO_V3_THREEJS_BLENDERMCP.md`, `docs/GOLDEN_STANDARD_STUDIO_V2.md`, `docs/MOTION_CAMERA_VFX_BIBLE.md`, `docs/TIKTOK_STORYTELLING_FRAMEWORK.md`
   - Primary Authoring Skill: `.agents/skills/video-factory/SKILL.md`
2. **Default Engine for `"In this school..."` 3D Shorts — VF Studio V3.3 (`ThreeCampusStudio` @ 30fps):**
   - ALWAYS set `"zone_glb": "campus_full"` for outdoor scenes (100% uncut HCMUE campus) or `"stage_lecture_hall_v3"` for classroom/lecture scenes.
   - ALWAYS render via `tools/bin/render-three-studio <timeline.json> <out.mp4> 4 18` (auto-stages hardlinks into `packages/engine/public/three_studio/` + `draco/` and runs RTX ANGLE-EGL).
   - ALWAYS extract 30fps WAV lip-sync visemes via `packages/pipeline/src/vf_pipeline/three_forge/audio_visemes.py`.
   - NEVER re-introduce FK leg rotations or cosine walk stances — author/modify animations ONLY through `HumanoidIKHelper` + `_gait_foot_curve` (Analytical 2-Bone Leg IK + 6-Point Anti-Moonwalk & Anti-Glitch Continuity/Seamless-Loop Validator) in `packages/pipeline/src/vf_pipeline/three_forge/build_actions_v3.py`.
   - Use `tools/bin/blender-mcp-gui` + `mcp-for-blender` (`blender` MCP server) to sculpt or customize new 3D props/stages into `assets/three_studio/`.
3. **Strict Voice & Audio Contract:**
   - English cast names only (`Leo`, `Marcus`/`Kevin`, `Maya`/`Linda`, `Mr. Cole`, `Chef Sam`, `Milo`, plus episode guests).
   - **ONLY the protagonist (`Leo`)** uses the fine-tuned **GPT-SoVITS v2** ITT voice (`models/itt_gptsovits/`, `tools/itt_voice_training/synth_itt_v2.py`); supporting cast use brisk, presence-boosted Kokoro (`1.18–1.22x`, `+1.8..+2.8 dB` for deep voices); `"HUSS! HUSS! HUSS!"` and Milo ALWAYS use the user's authentic WAVs (`huss_viral_triple_01.wav`, `cat_milo_viral_01.wav`) — never TTS!
   - **Voice Priority:** NEVER overlap loud SFX on unfinished speech — place punchy SFX/HUSS strictly after `cue.end + 0.03s`, mix via `tools/bin/soundcraft-cli` (`-11.5 LUFS`, `True Peak <= -1.0 dBFS`).
4. **Fresh Machine Bootstrap:**
   - If `tools/blender/blender`, `tools/soundcraft/soundcraft-cli`, `models/kokoro/`, or `models/itt_gptsovits/*.ckpt` are missing on a new machine, run `./scripts/bootstrap.sh --gptsovits`.
