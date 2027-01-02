# VF Studio (Video Factory Studio) — Master Production Bible (v4.0)

> **Canonical System Name:** **VF Studio** *(short for **Video Factory Studio**, channel brand **`@longme179`**, repository `longme179/video-factory`)*.
> Whenever referencing this production toolkit, engine, pipeline, or agent skill across episodes, docs, or fresh machines, use the unified name **VF Studio** (current generation: **VF Studio V4.0 — Tactile Toy-Cinema**).

This Master Bible consolidates every locked technical, visual, animation, audio, and storytelling law earned across Episodes 01–05 into **one single source of truth**. Detailed deep-dives remain linked below.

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

---

## 9. VF Studio V3.6 — Vietnamese Cinema, Stability, Shared-Material Hygiene & Iconic HCMUE Landmarks (Earned in Ep05)

### 9.1 Shared-Material Albedo Guard (ZERO Pitch-Black Walls or Ceilings)
- In `ZoneStage` (`ThreeCampusScene.tsx`), `campus_full.glb` shares materials like `mat_wall_block_b_white` across 25+ meshes. Applying `std.color.multiplyScalar(k)` inside `gltf.scene.traverse(...)` without a per-material guard compounds `k^N → 0.0001` and turns bright white walls/ceilings pitch black!
- **Law:** Always guard material-level mutations with `if (!std.userData.__albedoPatched) { std.userData.__albedoPatched = true; ... }` so every unique material is adjusted **at most once** (`0.88` for white/cream/marble).

### 9.2 Gimbal-Smooth Camera Stability & Locked Per-Shot Shadow Frustum
- **No Near-Nyquist Camera Strobing:** At 30fps, high-frequency `shake_amp` (`58–71 rad/s`) advances ~136°/frame and violently flips the ground/background back and forth (±56px/frame on 1080p) when applied only to `locBL`.
- **Law:** Keep `shake_amp = 0` on smooth orbit/dialogue/close-up shots. For impact beats, `ThreeCampusScene.tsx` applies damped shake (`Math.exp(-shotTimeS * 8.5)`, `20 / 16 / 23 rad/s`, `0.48×` amplitude) and translates `targetBL` by `0.65×` of the lens offset so backgrounds never strobe.
- **Locked Per-Shot Shadow Frustum:** Compute `shotShadowHalf` once from the shot's camera endpoints (`loc_bl` & `end_loc_bl`) instead of stepping discretely mid-shot (`42m → 16.5m → 8.2m`), preventing shadow popping during aerial dives. Always call `camera.updateMatrixWorld(true)` immediately after `lookAt()` / `updateProjectionMatrix()`.
- **Quantitative Shake/Flicker Diagnostics:** When verifying motion fixes, compute consecutive optical shift `(dx, dy)` and temporal sign-flip oscillation heatmaps (`(F[t]-F[t-1]) * (F[t+1]-F[t]) < 0`) on a short `--frames=0-480` test clip before running a full render.

### 9.3 100% Verbatim Vietnamese Subtitles, Lip-Sync & `RoToiChoi_VN` Voice Model
- **Verbatim Subtitle Law:** Display `"text"` MUST match 100% verbatim what the character speaks in `"tts_text"` — never abbreviate or summarize spoken lines.
- **Token-First Highlight & Adaptive Chunking (`ThreeCampusComposition.tsx`):** Parse `*KEYWORD*` highlights on the full cue text FIRST, glue standalone trailing punctuation (`,`, `.`, `!`, `?`, `…`, `”`) onto the preceding word token, then split into character-weighted adaptive chunks (`<= 7 words/beat`) — preventing leaked `*` characters and orphaned leading commas.
- **Vietnamese Typography & Visemes:** Use `Montserrat` (`700-italic` for `whisper`, `900` for body/shout; never `Georgia` on Linux for Vietnamese diacritics). `audio_visemes.py` normalizes Unicode via `NFKD` so Vietnamese diacritic vowels map cleanly to `A/E/I/O/U`.
- **Vietnamese Voice Clone (`RoToiChoi_VN` 48kHz):** Fine-tuned VieNeu-TTS v3 Turbo LoRA (`models/rotoichoi_vieneu_lora/`, CLI `tools/bin/vi-speak`) for narrator/protagonist + VieNeu built-in `Hải Đăng` for supporting dialogue.

### 9.4 Iconic HCMUE Landmarks, Architectural Practicals & Cold Monochrome Contrast
| Landmark (`campus_full.glb`) | Verified Blender Coords (Z-up) | Clearance / Camera & Lighting Notes |
| :--- | :--- | :--- |
| **Block B Self-Study Hall (Sảnh B)** | `StudyTable_13`: `[82.5, 80.8, 0.45]` (tabletop `Z=1.18m`), `PepsiVending_01`: `[76.8, 83.2]`, `Elevators_BurgundyStripes`: `X[66.7,75.3], Y=82.1` | Seat actors on north round stools at `Y = 81.60` (`rot_z_deg ±18`); auto-lit by 4 ceiling practicals (`Z=3.35–3.45m`) whenever `focusBL[1] in [64..100]`. |
| **`I ❤️ HCMUE` Front Yard Monument** | Plinth `X[96.3,103.7], Y[8.5,9.5]`, facing South (`-Y`) | `Sedan_FrontYard_02` sits at `Y[6.53, 8.47]` → stand actors at `Y <= 5.4` (`[100.0, 4.9, 0.03]`) and keep cameras inside `Y >= 2.25m` (clear of perimeter pillars at `Y=1.5`). Auto-lit by warm uplights when `focusBL[0] in [88..112], focusBL[1] <= 18`. |
| **Block A Grand Stairs & Portico** | `[76.5, 5.6, 0.03]` (`TitleFriezeUV` at `Z=19–20m`) | Keep ground cameras inside `Y >= 1.10m` (clear of Gate 1 iron bars); warm portico practicals auto-enabled on evening/twilight moods. |
| **Cây Baobab 1993 & Sân M** | Baobab `[47.0, 118.0, 0.0]`; Sân M `[25.5, 220.0, 0.025]` | Red `"CÂY BAO BÁP"` plaque & `"THƯ VIỆN"` background naturally visible when framing North-Northwest. |

- **Cold Monochrome Selective Color:** When `world_desaturate: true` and `star_color !== "#ff2a48"`, `FilmicLighting` switches rim & bounce lights to icy moonlight-blue (`#84c6ff` / `#5c88c4`) instead of crimson, preventing red wall bleed and making colored props (e.g. 400 blue pens) pop vividly.
- **Exact Action-Impact Sync & Fast Pre-Render Stills:** Match `act_dap_up` palm contact (`0.736s` into clip) by starting the shot at `t_slap - 0.736` (`phase_offset_s: 0.0`). Always capture 2–4 targeted `remotion still` frames (`cd packages/engine && npx remotion still ... --frame=N --gl=angle-egl`) before launching a full 4,000+ frame render.

---

## 10. VF Studio V4.0 — Tactile Toy-Cinema Overhaul (`cinema_v4_tactile`)

Upgrades the entire HCMUE world, Lecture Hall, R15 cast, and props from smooth flat albedos to rich **Stylized Pixar / Tactile Toy-Cinema** micro-detail at **~16 FPS on RTX 4050** with only **1.98 MB** of texture assets:

1. **Compact Seamless PBR Texture Pack (`assets/three_studio/textures_v4/`, `build_pbr_textures_v4.py`):**
   - 18 seamless 512×512 WebP PBR sets (`*_albedo.webp`, `*_normal.webp`, `*_rough.webp` = 54 files, `1.98 MB` total): `plaster_stucco`, `terrazzo_sanhb`, `asphalt_saigon`, `terracotta_tile`, `acrylic_court`, `concrete_roof`, `baobab_bark`, `foliage_leaf`, `wood_desk`, `chalkboard_slate`, `carpet_aisle`, `fabric_fleece`, `fabric_wool_knit`, `fabric_denim`, `leather_sneaker`, `stylized_hair`, `vinyl_skin`, `cat_fur`.
   - Runtime auto-mapped in `packages/engine/src/three_studio/pbrLibraryV4.ts` with deterministic **World-Space Metric Box-UVs** on untextured architectural meshes (zero stretch, preserving all baked signs/Pepsi/compass/`FaceCanvasMat`) and pre-decoded before Frame 0 in `ThreeCampusComposition.tsx`.
2. **Automatic Lived-In HCMUE Set-Dressing (`build_v4_set_dressing.py`, `CampusSetDressing3D`):**
   - Toggleable via `renderProfile.enableSetDressing`: recessed Sảnh B LED ceiling panels (`Z=4.19m`), student study clutter (open spiral notebook, `cà phê sữa đá` cup + straw, mint thermos, floor backpack on `StudyTable_12..13`), HCMUE club bulletin board beside the Pepsi machine, golden fallen leaves under Baobab Tree, and frontyard terracotta planters.
   - `stage_lecture_hall_v3.glb` upgraded to **139/139 UV coverage** with round wall clock, chalk tray + colored chalks + board eraser, and ceiling structural beam ribs.
3. **Full-UV R15 Cast, Hat-Ready Hair & Clip-Free Clearance Standard (`build_r15_cast.py`, `build_ep03_assets.py`, `ThreeCampusScene.tsx`):**
   - Automatic metric Box-UVs in `_create_mesh_obj` guarantee **100% UV coverage** on all 6 cast rigs (fixing `maya.glb`), smooth 24-rib sculpted `knit_beanie.glb` (`bmesh` vertex-displaced knit dome + ribbed rolled cuff — zero spiky floating ribs), and all props.
   - **Hat-Ready Hair Separation (Zero Hair-Through-Hat Clipping):** Each humanoid `.glb` exports `{nm}_HairTop` (upper crown / pomp / tall front curls) and `{nm}_HairAhoge` as separate `Head`-skinned meshes alongside `{nm}_Body` (lower tapered back hair, tucked bangs, and sideburns strictly above ears & glasses). `ThreeCampusScene.tsx` automatically hides `HairTop` when wearing `knit_beanie` and hides `HairAhoge` under any hat.
   - **Clip-Free Anatomical Clearances:** Sleeker torso (`ChestM` `0.340m`, `SpineM` `0.324m`) + `UArm` (`0.114m`) guarantee **+2.5 cm armpit clearance** even at `-72°` arm hang; recessed `WaistJoint` + rounded `HipJoint`/`WristBall` eliminate pelvis/skirt/cuff poke-through; Maya's chin-length bob & flared A-line skirt (`r_bot=0.278m`) clear shoulders & thighs at full motion; glasses temples ride cleanly outside cheeks straight to ears; Milo uses flush dorsal tabby ovals instead of full-body rings. Zero bone changes (100% compatible with all 30 IK actions).
4. **Live Bone-Anchored Prop Sync & `findBone` Contract (`ThreeCampusScene.tsx`, `types.ts`, `prop_hand_sync` Guardrail):**
   - **Three.js Bone-Name Sanitization Rule:** `GLTFLoader` strips `.` from Blender `.L`/`.R` bones (`Hand.R` → `HandR`). ALWAYS look up skeleton bones through `findBone(root, name)` (never raw `getObjectByName("Hand.R")`) so `held_prop` attachments and bone-synced props NEVER silently fall back to `null`.
   - **Zero Blind Hand-Prop Offsets:** Every dribbling basketball, thrown projectile, or bone-tracked prop MUST bind `PropSpec.sync` (`mode: "dribble" | "throw_release" | "follow_bone"`, `actor_id`, `hand`, `floor_z`, `ball_radius`, `release_s`). `ThreeCampusScene.tsx` evaluates the actor's live `HandR`/`HandL` world transform synchronously per frame so the ball kisses the palm and court floor to the single millimeter. Enforced automatically by `prop_hand_sync` in `config/guardrails.json`.
5. **Toggleable Preset (`config/presets/vf_presets.json`):**
   - Use `--preset cinema_v4_tactile` (`enablePBRTextures: true`, `enableSetDressing: true`, `pbrNormalStrength: 1.0`, `N8AO`, `4K shadows`, `God-Rays`), while keeping `aura_cinema_v35` intact for side-by-side comparison.

---

## 11. VF Studio V4.1 — Autonomous Idea-to-MP4 TikTok Liminal, Dreamcore, Analog Horror & POV Rules (`tools/bin/vf-produce`)

Designed so any Antigravity Agent can go from **1 user prompt → 1 declarative `spec.json` → 1 command (`tools/bin/vf-produce`) → final QA-verified TikTok MP4**:

1. **Dual-Engine Support:**
   - `ThreeCampusStudio` (`engine: "three_campus"`): Adds 4 dedicated moods (`backrooms_fluorescent` with 60Hz micro-flicker, `poolrooms_cyan`, `dreamcore_bliss`, `analog_crt_night`), camera-mounted POV `flashlight`, lifted CRT blacks (`#242229`), and TikTok safe-zone overlays (`IosRuleBanner`, `HeldPhoneHud`, `VhsCamcorderHud`, `WeirdcoreTextLayer`, `BlackCensorBox`, `caption_above_phone`).
   - `TikTokLiminalStudio` (`engine: "tiktok_liminal"`): Fast 10–15s render engine for 2D/code-render `eas_broadcast` (Local 58), `scream_loop` (9s `loop_sim >= 0.93` bookends), `win95_analog`, `cutout_puppet` (Doctor Nowhere 4-frame motion echo + 4th-wall top glass cracks), `dreamcore_montage`, and `blackout_card`.
2. **Offline Liminal Audio Engine (`packages/pipeline/src/vf_pipeline/liminal_audio.py`):**
   - Zero-cost local voice synthesis (`vi_lora`, `vi_builtin`, `en_kokoro`, `sam_robot`), acoustic FX (`phone_call`, `radio_vhs`, `hazmat_mask`, `reversed_whisper`, `pitch_down`, `paulstretch_pad`), 10 procedural liminal SFX/beds (`fluorescent_hum_60hz`, `sub_dread_drone`, `eas_same_alert`, `ios_ping`, `phone_ring_vibrate`, `water_drip_cavern`, `wet_footsteps_pool`, `glitch_scream_burst`, `dreamcore_pad`, `glass_thud_crack`), 3 room reverbs (`poolrooms_natatorium`, `backrooms_corridor`, `vhs_tv_speaker`), and genre-calibrated EBU R128 mastering (`-20 LUFS` Dreamcore/Poolrooms; `-12 LUFS` Analog/Rules).
3. **Physical VHS/CRT CLI (`tools/bin/vhs-grade` + `tools/bin/ntsc-rs-cli` v0.9.7):**
   - Runs lossless `ffv1` through `ntsc-rs v0.9.7` using 4 verified presets in `config/presets/vhs/` (`vhs_1989_kane`, `crt_broadcast_local58`, `digicam_2006_dreamcore`, `glitch_red_analog`) while preserving original audio untouched (auto-fallback to FFmpeg analog filtergraph).
4. **Preset-Aware Guardrails & Loop Verification (`vf-guard`):**
   - 4 TikTok presets (`tiktok_poolrooms_clean`, `tiktok_dreamcore_bliss`, `tiktok_analog_vhs`, `tiktok_pov_rules`) configure custom `audio.lufsRange`, `disabledGuardrails` (allowing intentional Analog blackouts), and automatic `seamless_loop_check` when `expect_seamless_loop: true`. Starter templates live in `config/templates/tiktok_autonomous_templates.json`.
