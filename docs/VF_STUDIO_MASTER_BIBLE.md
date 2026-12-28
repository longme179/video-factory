# VF Studio (Video Factory Studio) — Master Production Bible (v3.3)

> **Canonical System Name:** **VF Studio** *(short for **Video Factory Studio**, channel brand **`@longme179`**, repository `longme179/video-factory`)*.
> Whenever referencing this production toolkit, engine, pipeline, or agent skill across episodes, docs, or fresh machines, use the unified name **VF Studio** (current generation: **VF Studio V3.3**).

This Master Bible consolidates every locked technical, visual, animation, audio, and storytelling law earned across Episodes 01–03 into **one single source of truth**. Detailed deep-dives remain linked below.

---

## 1. System Architecture & Sub-Bible Index

| Module | Canonical File | Role |
| :--- | :--- | :--- |
| **Master Bible (Start Here)** | `docs/VF_STUDIO_MASTER_BIBLE.md` | Unified name, turnkey laws & episode checklist |
| **3D Real-Time Engine & BlenderMCP** | `docs/STUDIO_V3_THREEJS_BLENDERMCP.md` | Three.js Remotion 30fps, Draco GLBs, Analytical Leg IK |
| **Color, Face Rig & Directing Standard** | `docs/GOLDEN_STANDARD_STUDIO_V2.md` | AgX contrast, 4-layer face sprites, 180° OTS/CU grammar |
| **Motion, Camera & VFX Patterns** | `docs/MOTION_CAMERA_VFX_BIBLE.md` + `docs/MOTION_PATTERNS.json` | Frame-accurate beats, camera moves, VFX timing |
| **TikTok Viral Framework & Script DB** | `docs/TIKTOK_STORYTELLING_FRAMEWORK.md` + `docs/VIRAL_SCRIPT_DATABASE.json` | Hook/twist architecture & measured retention rules |
| **Workspace Rules & Skill** | `.agents/rules/studio-v3.md` + `.agents/skills/video-factory/SKILL.md` | Auto-loaded by Antigravity on any freshly cloned machine |

---

## 2. The 10 Non-Negotiable Laws of VF Studio V3.3

### Visual & 3D World Laws
1. **100% Uncut Campus & Reusable Interiors (ZERO Missing Background):**
   - Outdoor HCMUE scenes MUST use `"zone_glb": "campus_full"` (`assets/three_studio/stages/campus_full.glb`, `2.7 MB`, all 1,852 meshes batched by material).
   - Classroom/exam/professor scenes reuse `"zone_glb": "stage_lecture_hall_v3"` (`assets/three_studio/stages/stage_lecture_hall_v3.glb`) with live glowing `screen_slide` textures.
2. **Filmic AgX + 35mm Film Grain + Tack-Sharp 1080p Focus:**
   - Render exclusively via `tools/bin/render-three-studio <timeline.json> <out.mp4> 4 18` (RTX ANGLE-EGL hardware WebGL2 at **~18–21 FPS = ~2.5 min per 100s episode**).
   - Keep `<ToneMapping mode={ToneMappingMode.AGX} />` inside `<EffectComposer>`, `4.5:1` Key:Fill + strong Rim Backlight (`2.2–2.5`), `THREE.FogExp2` + procedural sky dome + dust motes, and animated post-AgX 35mm `<FilmGrainOverlay />`.
   - Lock `<ThreeCanvas camera={{ near: 0.25, far: 220 }} />` and sync `DepthOfField` (`resolutionScale={1.0}`) ONLY on tight OTS/Close-Up lenses (`fstop <= 2.15`) with `-0.25m` near-safety bias so faces/hands are **100% tack-sharp**.
3. **9:16 Portrait Slide, Prop & Aura Cinema VFX Law (V3.4 Upgrades):**
   - In-world 16:9 screens (`screen_slide`) MUST be sized `<= 3.15m × 1.78m` with camera `>= 5.8m` back (`28mm`) so zero text clips off the left/right vertical edges.
   - Attach handheld props (`magnifying_glass`, `ruler_prop`, `red_grading_pen`, `linguistics_textbook`) directly via `ActorSpec.held_prop` and headgear (`knit_beanie`, `party_hat_*`) via `ActorSpec.party_hat`.
   - **V3.4 Aura Cinema Weapons (adapted from 4.55M-view `rea-video` breakdown of `@idlemerchantrng`):**
     - `world_desaturate: true` (TRUE 3D Selective Color Time-Freeze: stage & non-hero actors turn monochrome stone-grey while hero `keep_color` stays 100% vivid).
     - `mood: "filmic_eclipse"` + `enable_falling_stars: true` (instant noon-to-eclipse night sky with falling luminous star streaks pooling around hero's feet).
     - `face.fx: "silver_glow" | "gold_glow"` (luminous glowing eyes + wispy upward eye-smoke light trails on the 4-layer CanvasTexture face rig).
     - `vfx.kind: "aura_pillar"` (Fresnel-feathered volumetric sky beam + ground halo ring) & `"impact_silhouette"` (2–4 frame high-contrast anime impact silhouette flash on climax collisions).
     - **Dual-Hierarchy Captions + Top Hook Badge:** use `style: "whisper"` (clean italic serif, zero pill box) for deadpan hero lines, `style: "shout"` (58px ALL-CAPS gold stroke) for climax screams, `*KEYWORD*` inline gold highlights, `top_badge` for 0–3s hook framing, and `silent_caption_windows` for 6–15s pure-visual climax breathing!
     - **Reference Reverse-Engineering CLI:** `tools/bin/rea-video decompose <ref.mp4> -o <out> --lang en --ocr-lang en` + agent visual `review`/`apply-review` (skill linked at `.agents/skills/rea-video`).

### Character Rigging & Animation Laws
4. **Ball-Jointed R15 Vinyl-Pixar Anatomy (Zero Cracked Gaps):**
   - All humanoid cast (`leo`, `marcus`, `maya`, `mr_cole`, `chef_sam`) use True Horizontal T-Pose 20-bone armatures with full-diameter overlapping **Hip (`r=0.079`) + Knee (`r=0.074`) + Ankle (`r=0.064`)** spheres, `1.2cm` forward knee pre-bend, and locked `roll = 0.0` (`build_r15_cast.py`).
5. **Analytical 2-Bone Leg IK + Anti-Moonwalk + Anti-Glitch Continuity (6-Point Validator):**
   - NEVER animate legs with loose FK angles! Every animation in `build_actions_v3.py` drives `Hips` in world space (`+X` Left, `-Y` Front, `+Z` Up) and solves legs analytically via `HumanoidIKHelper` (Law of Cosines + forward sagittal Pole Vector + shared pure 1-DOF knee hinge + flat horizontal grounded soles `sole_z = 0.000m`).
   - Walking/sprinting clips (`act_walk_natural`, `act_sprint_urgent`) use **`_gait_foot_curve`**: linear constant-velocity flat stance (`-stride -> +stride`) + forward smoothstep swing (`+stride -> -stride`) with heel-strike/toe-off ankle roll, verified by **Check #5 (Anti-Moonwalk)** and auto-synced in `ThreeCampusScene.tsx` to `dist(pos_bl, end_pos_bl) / (shotDurS * metersPerCycle)` for **zero foot skating**.
   - **Check #6 (Anti-Glitch Continuity & Seamless Loop):** Every exported clip is mathematically asserted to have ZERO 1-frame snap/teleport discontinuities (`max_hips_step <= 0.055m`, `max_bone_rot_step <= 28°/f`), every looping clip (`is_oneshot=False`) MUST have exact `frame 0 == frame N` seamless looping (`seam <= 0.005m / 2.5°`), and one-shot clips (`act_shock_recoil`, `act_throw_overhand`) default to non-looping in `ThreeCampusScene.tsx`.
6. **4-Layer Dynamic Facial Rig + 30fps WAV Lip-Sync + 180° Directing:**
   - Every episode extracts frame-accurate 30fps lip-sync visemes via `three_forge/audio_visemes.py` (`speaking_role`) paired with anatomical `Neck 35% + Head 65% + EyeLook` gaze tracking and speaking micro-nods.
   - Stage dialogues face-to-face and cut cleanly across the same `cam_side` (`ots` `52mm f/2.1` → reverse `closeup` `64–68mm f/2.0`).

### Audio, Voice & Viral Pacing Laws
7. **Strict English Cast & Protagonist Voice Contract:**
   - **ONLY the protagonist (`Leo`)** uses the fine-tuned **GPT-SoVITS v2 ITT model** (`models/itt_gptsovits/GPT_weights_v2/itt_v2-e18.ckpt` & `SoVITS_weights_v2/itt_v2_e12_s216.pth`, auto-restored via `./scripts/bootstrap.sh --gptsovits` from GitHub Release `v3.3-models`).
   - Supporting characters use distinct Kokoro voices; **Milo** uses the authentic user cat WAV (`cat_milo_viral_01.wav`); **"HUSS! HUSS! HUSS!"** ALWAYS uses the authentic user viral WAV (`huss_viral_triple_01.wav`) — NEVER synthesized by TTS!
8. **Deep-Voice Dopamine & Strict Voice Priority Law:**
   - Boost lower/supporting voices (`+1.8 to +2.8 dB`, `2.4 kHz` presence EQ) and pace them briskly (`1.18–1.22x`) for effortless mobile retention.
   - **Character dialogue ALWAYS wins:** place every punchy SFX and `"HUSS!"` strictly in clean post-speech gaps (`cue.end + 0.03s`..`0.12s`) so zero words or final syllables are ever cut off.
9. **Whisper Numeric & Pronunciation Audit Law:**
   - Always inspect Whisper WER logs before rendering. Spell tricky short decimals/acronyms cleanly for TTS (e.g., `"Five point twenty five"` for `5.25`, `"I P A"` for IPA) while displaying crisp symbols (`5.25`, `[pʰ]`, `/p/`) in `Montserrat-900` captions.
10. **Real Studio WAV SFX + SoundCraft CLI Mastering (`-11.5 LUFS`):**
    - Pick real 48 kHz WAVs exclusively from the **97-file library** (`assets/sfx_library/manifest.json`), mix with `TEMPOREX - Numbers (Instrumental)` (or approved episode BGM) through `tools/bin/soundcraft-cli` with `-16 dB` VO ducking, hard `mute_bgm_windows` on climax reveals, and `True Peak <= -1.0 dBFS`.

---

## 3. Standard Turnkey Episode Production Checklist (VF Studio V3.3)

1. **Plan & Script (`<ep_id>_plan.md`):** Confirm hook, 3-beat escalation, climax silence drop, full-circle twist, new props/slides, and BGM.
2. **Optional New 3D Assets (`three_forge/` or `tools/bin/blender-mcp-gui`):** Sculpt & export Draco GLBs into `assets/three_studio/{stages,props}/` and slides into `assets/three_studio/slides/`.
3. **Audio-First (`campus_studio/audio_<ep>.py`):** Batch GPU GPT-SoVITS v2 (Leo) + brisk boosted Kokoro (cast) + real WAV SFX/HUSS/Milo + SoundCraft CLI master → verify Whisper log & `-11.5 LUFS`.
4. **Timeline & 30fps Lip-Sync (`three_forge/build_<ep>_timeline.py`):** Build declarative `three_timeline.json` anchored to exact cue timestamps + 30fps visemes.
5. **RTX Render (~2.5 min):** `tools/bin/render-three-studio episodes/<ep>/build/three_timeline.json episodes/<ep>/<ep>_FINAL_1080x1920_30fps.mp4 4 18`.
6. **16-Frame High-Res Visual QA + Polish:** Inspect every scene (`schoolXX_final_qa_sheet.jpg` + thumbnail + walk stride check), fix any framing/lighting defects immediately, re-render in ~2.5 min, and push reusable code/assets/docs to `origin/main` (keeping heavy MP4s gitignored).


---

## 8. VF Studio V3.5 — Cinema Look-Dev, Reusable Presets & Toggleable Guardrails (`vf-guard`)

All production standards from V3.3–V3.5 are now packaged into **declarative presets** and **toggleable pre/post render guardrails** so every episode can pick a look in one flag and enforce quality gates automatically:

### 8.1 Reusable Presets (`config/presets/vf_presets.json`)
Pass `--preset <name>` to `tools/bin/render-three-studio` (or set `"preset": "<name>"` inside any `timeline.json`, with optional per-episode `renderProfile` overrides):
- **`aura_cinema_v35`** *(default)*: Full Lighting V3.5 (`N8AO`, `4096×4096` adaptive shadows, Camera-Relative 3-Point Hero Rim Rig, Volumetric God-Rays, Block A warm practicals, Mie clouds, evening ground specular sheen, Light-Bending Shockwave VFX, `CRF 18`).
- **`campus_comedy_v35`**: Sitcom/storytime look (`N8AO`, `DOF`, `2048` shadows for faster renders, bright daylight/twilight, `CRF 18`).
- **`dark_mystery_v35`**: High-contrast dark academia/thriller look (`4096` shadows, deeper `N8AO`, stronger 35mm grain `0.095`, `CRF 18`).
- **`fast_draft`**: ~3× faster timing/blocking preview (`N8AO=false`, `DOF=false`, `GodRays=false`, `LightBending=false`, `1024` shadows, `CRF 24`).

### 8.2 Toggleable Guardrails (`config/guardrails.json` + `tools/bin/vf-guard`)
Every rule can be flipped ON/OFF permanently (`tools/bin/vf-guard toggle <rule_id> on|off [--severity error|warn]`) or skipped per render (`--no-rule <rule_id>` / `--skip-guardrails`):
- **Pre-Render (`check-pre`):** `action_exists`, `assets_exist`, `gate_clearance` (`Y >= 1.05m` near Block A iron gate), `lipsync_visemes_present`, `voice_priority`, `voice_contract`.
- **Post-Render (`check-post`):** `zero_black_frames` (`ffmpeg blackdetect`), `audio_loudness_lufs` (`ffmpeg ebur128`), `auto_qa_sheet` (`--qa` flag or toggle ON).

### 8.3 Hard-Won V3.5 3D Rig & Shader Guardrails
- **SkinnedMesh Frustum Culling:** Always set `frustumCulled = false` on animated characters & attachments in `ThreeCampusScene.tsx` so Hair/Glasses/Face primitives never vanish during deep crouches or airborne drops.
- **Blender 5.2 Bevel Rule:** Always pass `geom=list(bm.verts) + list(bm.edges)`, `offset_type="OFFSET"`, `profile=0.5`, and `bmesh.ops.recalc_face_normals(bm, faces=bm.faces)` to `bmesh.ops.bevel(...)`.
- **Zero-NaN GLSL Shaders:** Always re-normalize interpolated varyings and clamp `clamp(..., 0.0001, 1.0)` before every `pow()` call so `<Bloom mipmapBlur />` never produces solid black frames.
