---
trigger: always_on
---
# VF Studio (Video Factory Studio V3.6) — Workspace Turnkey Rules

Whenever working inside this repository (`video-factory`, canonical system name: **VF Studio**, brand handle `@longme179`), follow these locked production standards:

1. **Read the Master Bible First:**
   - **Master Bible (Single Source of Truth):** `docs/VF_STUDIO_MASTER_BIBLE.md`
   - Deep-Dives: `docs/STUDIO_V3_THREEJS_BLENDERMCP.md`, `docs/GOLDEN_STANDARD_STUDIO_V2.md`, `docs/MOTION_CAMERA_VFX_BIBLE.md`, `docs/TIKTOK_STORYTELLING_FRAMEWORK.md`
   - Primary Authoring Skill: `.agents/skills/video-factory/SKILL.md`
2. **Default Engine for `"In this school..."` / Vietnamese HCMUE 3D Shorts — VF Studio V3.6 (`ThreeCampusStudio` @ 30fps):**
   - ALWAYS set `"zone_glb": "campus_full"` for outdoor/open-lobby scenes (100% uncut HCMUE campus — Block A, Sảnh B Self-Study, `I ❤️ HCMUE`, Baobab, Sân M) or `"stage_lecture_hall_v3"` for classroom/lecture scenes.
   - ALWAYS render via `tools/bin/render-three-studio <timeline.json> <out.mp4> [--preset aura_cinema_v35|campus_comedy_v35|dark_mystery_v35|fast_draft] [--qa]` — it automatically applies the preset's `renderProfile`, runs **Pre-Render Guardrails** (`tools/bin/vf-guard check-pre`), stages hardlinks into `packages/engine/public/three_studio/` + `draco/`, renders via RTX ANGLE-EGL, and runs **Post-Render Guardrails** (`zero_black_frames`, `audio_loudness_lufs`, optional `--qa`).
   - **Preview Before Full Render:** When staging new HCMUE landmarks or lighting changes, ALWAYS capture 2–4 targeted `remotion still` previews (`cd packages/engine && npx remotion still src/index.ts ThreeCampusStudio <out.png> --frame=N --gl=angle-egl`) and visually inspect them via `read_file` BEFORE launching a full multi-minute render.
   - **Presets & Toggleable Guardrails:** Manage reusable visual/render presets in `config/presets/vf_presets.json` and toggle individual guardrails on/off via `config/guardrails.json` or `tools/bin/vf-guard toggle <rule_id> on|off` (bypass per-run with `--no-rule <id>` or `--skip-guardrails`).
   - ALWAYS extract 30fps WAV lip-sync visemes via `packages/pipeline/src/vf_pipeline/three_forge/audio_visemes.py` (supports English + Vietnamese `NFKD` diacritics).
   - NEVER re-introduce FK leg rotations or cosine walk stances — author/modify animations ONLY through `HumanoidIKHelper` (`solve_leg` + `solve_arm` 2-Bone IK + `_gait_foot_curve` + 6-Point Anti-Moonwalk & Anti-Glitch Validator) in `packages/pipeline/src/vf_pipeline/three_forge/build_actions_v3.py`.
   - **3D Rig, Material, Camera & Shader Hygiene (V3.5–V3.6 Hard-Won Rules):**
     - **Shared Material Patch Guard:** When modifying `THREE.MeshStandardMaterial` inside `gltf.scene.traverse(...)`, ALWAYS guard with `if (!std.userData.__albedoPatched)` so shared campus materials (e.g. `mat_wall_block_b_white`) NEVER compound `multiplyScalar^N` into pitch-black walls/ceilings!
     - **Camera Shake & Shadow Frustum Stability:** NEVER use nonstop near-Nyquist camera shake (`58–71 rad/s`) or shake `locBL` without shifting `targetBL`; use damped impact shake (`Math.exp(-shotTimeS * 8.5)`, `<= 23 rad/s`, `targetBL += 0.65 * offset`), keep `shake_amp = 0` on smooth orbit/dialogue shots, lock `shotShadowHalf` constant per shot (zero mid-dive shadow popping), and ALWAYS call `camera.updateMatrixWorld(true)` after updating camera transforms.
     - **SkinnedMesh Frustum Culling:** ALWAYS set `frustumCulled = false` on animated `SkinnedMesh` actors & attachments so Hair/Glasses/Face never vanish on deep crouches/jumps.
     - **Blender 5.2 Bevel Rule:** ALWAYS pass `geom=list(bm.verts) + list(bm.edges)`, `offset_type="OFFSET"`, `profile=0.5`, and `bmesh.ops.recalc_face_normals(...)` to `bmesh.ops.bevel` (prevents shredded hands/cuffs/props).
     - **Zero-NaN GLSL Shaders:** ALWAYS clamp inputs (`clamp(..., 0.0001, 1.0)`) before `pow()` in custom Three.js GLSL shaders so `<Bloom mipmapBlur />` never produces `NaN` black frames.
     - **HCMUE Clearance & Iconic Landmarks:** Keep ground cameras near Block A inside `Y >= 1.10m` (clear of Gate 1 iron bars); near `I ❤️ HCMUE` (`X=100, Y=9.0`) keep actors at `Y <= 5.4` (clear of `Sedan_FrontYard_02` at `Y[6.53, 8.47]`) and cameras inside `Y >= 2.25m` (clear of perimeter pillars); in Block B Ground-Floor Self-Study Hall (Sảnh B, `Z=0.45m`, `StudyTable_13` at `[82.5, 80.8]`), seat actors on north stools at `Y=81.60` (`rot_z_deg ~ ±18`) with Pepsi machine (`[76.8, 83.2]`) & burgundy-striped elevators (`Y=82.1`) in frame.
   - Use `tools/bin/blender-mcp-gui` + `mcp-for-blender` (`blender` MCP server) to sculpt or customize new 3D props/stages into `assets/three_studio/`.
3. **Strict Voice, Subtitle & Audio Contract:**
   - **Verbatim Subtitles & Vietnamese Typography:** Every cue's display `"text"` MUST match 100% verbatim what is spoken in `"tts_text"` (never summarize/truncate!). Parse `*...*` gold highlights on the full cue text BEFORE adaptive chunking (`<= 7 words/beat`), glue standalone punctuation to the preceding word, and use `Montserrat` (`700-italic` for `whisper`, `900` for body/shout — never `Georgia` on Linux for Vietnamese diacritics).
   - **English Series (`"In this school..."`):** English cast names only (`Leo`, `Marcus`/`Kevin`, `Maya`/`Linda`, `Mr. Cole`, `Chef Sam`, `Milo`); **ONLY `Leo`** uses fine-tuned **GPT-SoVITS v2** ITT (`models/itt_gptsovits/`); supporting cast use brisk, presence-boosted Kokoro (`1.18–1.22x`, `+1.8..+2.8 dB`).
   - **Vietnamese Series (`"Ở ngôi trường này..."`):** Narrator/Leo uses our fine-tuned 48kHz **VieNeu-TTS v3 Turbo LoRA** (`RoToiChoi_VN`, portable adapter in `models/rotoichoi_vieneu_lora/`, CLI `tools/bin/vi-speak`); supporting dialogue uses VieNeu built-in voices (`Hải Đăng`, etc.).
   - **Authentic SFX & Voice Priority:** `"HUSS! HUSS! HUSS!"` and Milo ALWAYS use the user's authentic WAVs (`huss_viral_triple_01.wav`, `cat_milo_viral_01.wav`) — never TTS! NEVER overlap loud SFX on unfinished speech — place punchy SFX strictly after `cue.end + 0.03s`, master to `-11.5 LUFS`, `True Peak <= -1.0 dBFS`.
4. **Fresh Machine Bootstrap:**
   - If `tools/blender/blender`, `tools/soundcraft/soundcraft-cli`, `models/kokoro/`, or `models/itt_gptsovits/*.ckpt` are missing on a new machine, run `./scripts/bootstrap.sh --gptsovits`.
