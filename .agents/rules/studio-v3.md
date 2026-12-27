---
trigger: always_on
---
# Video Factory Studio V3.3 — Workspace Turnkey Rules

Whenever working inside this repository (`video-factory`, brand handle `@longme179`), follow these locked production standards:

1. **Read the Bibles First:**
   - Architecture & Studio V3.3 (Three.js 30fps + Blender MCP): `docs/STUDIO_V3_THREEJS_BLENDERMCP.md`
   - Studio V2 Golden Standard (Color, Face Rig, Voice Contract, Directing): `docs/GOLDEN_STANDARD_STUDIO_V2.md`
   - Motion, Camera & VFX Grammar: `docs/MOTION_CAMERA_VFX_BIBLE.md` + `docs/MOTION_PATTERNS.json`
   - TikTok Viral Storytelling Framework & Script DB: `docs/TIKTOK_STORYTELLING_FRAMEWORK.md` + `docs/VIRAL_SCRIPT_DATABASE.json`
   - Primary Authoring Skill: `.agents/skills/video-factory/SKILL.md`
2. **Default Engine for `"In this school..."` 3D Shorts — Studio V3.3 (`ThreeCampusStudio` @ 30fps):**
   - ALWAYS set `"zone_glb": "campus_full"` (`assets/three_studio/stages/campus_full.glb` — 100% uncut HCMUE campus, zero missing background!).
   - ALWAYS render via `tools/bin/render-three-studio <timeline.json> <out.mp4> 4 18` (auto-stages hardlinks into `packages/engine/public/three_studio/` + `draco/` and runs RTX ANGLE-EGL).
   - ALWAYS extract 30fps WAV lip-sync visemes via `packages/pipeline/src/vf_pipeline/three_forge/audio_visemes.py`.
   - NEVER re-introduce FK leg rotations — author/modify animations ONLY through `HumanoidIKHelper` (Analytical 2-Bone Leg IK + 4-Point Biomechanical Validator) in `packages/pipeline/src/vf_pipeline/three_forge/build_actions_v3.py`.
   - Use `tools/bin/blender-mcp-gui` + `mcp-for-blender` (`blender` MCP server) to sculpt or customize new 3D props/stages into `assets/three_studio/`.
3. **Strict Voice & Audio Contract:**
   - English cast names only (`Leo`, `Marcus`, `Maya`, `Mr. Cole`, `Chef Sam`, `Milo`, plus episode guests).
   - **ONLY the protagonist (`Leo`)** uses the fine-tuned **GPT-SoVITS v2** ITT voice (`models/itt_gptsovits/`, `tools/itt_voice_training/synth_itt_v2.py`); supporting cast use Kokoro; Milo uses real cat WAVs.
   - NEVER synthesize procedural NumPy beep SFX — pick real 48 kHz WAVs from the **97-file library** (`assets/sfx_library/manifest.json`) and mix via `tools/bin/soundcraft-cli` (`-11.5 LUFS`, `True Peak <= -1.0 dBFS`).
4. **Fresh Machine Bootstrap:**
   - If `tools/blender/blender`, `tools/soundcraft/soundcraft-cli`, `models/kokoro/`, or `models/itt_gptsovits/*.ckpt` are missing on a new machine, run `./scripts/bootstrap.sh` (and `./scripts/bootstrap.sh --gptsovits` for Leo's GPT-SoVITS v2 model).
