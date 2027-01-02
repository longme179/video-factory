# Studio V3 — Blender MCP Asset Forge + Three.js Remotion Engine (30fps)

Studio V3 replaces slow Blender EEVEE frame-by-frame rendering (~45 min / 80s episode) with a **hybrid production pipeline**:
- **Asset Forge (Official Blender Lab MCP + Headless Python scripts):** Author, sculpt, rig, and Draco-compress 3D campus zones, R15 Vinyl-Pixar characters, props, and 30fps skeletal animations in Blender 5.2.6 LTS.
- **Real-Time Scene & Render Engine (`@remotion/three` + Three.js + RTX 4050 `--gl=angle-egl`):** Assemble declarative JSON timelines with `THREE.AgXToneMapping`, offline procedural Studio IBL (`<Lightformer>`), 2048px `PCFSoftShadowMap`, selective `Bloom`, real `DepthOfField`, 4-layer `CanvasTexture` dynamic faces + Look-At Gaze, 180° OTS/CU cinematography, comic VFX, and bold `Montserrat-900` captions at **~26.5 FPS** (~33× faster than Blender EEVEE — 384 frames `1080×1920 @ 30fps` in `14.5s` render / `20.3s` wall!).

---

## 1. Blender MCP Setup (Official Blender Lab MCP)

- **Blender 5.2 Extension:** Official Blender Lab MCP (`https://www.blender.org/lab/mcp-server/`, installed under `~/.config/blender/5.2/extensions/user_default/mcp/`, Auto Start enabled on `127.0.0.1:9876`)
- **Antigravity Plugin:** Official Marketplace `blender` plugin (`antigravity-plugins-official/plugin/blender` -> `blender_blender`, enable on-demand in Customizations)
- **Launch Blender GUI with MCP on RTX 4050:**
  ```bash
  tools/bin/blender-mcp-gui
  ```
  The official MCP bridge auto-starts on port `9876` (verify under `Edit → Preferences → Add-ons → MCP` with **Allow Online Access** enabled). Headless CLI mode is also supported via `blender --background <file.blend> --online-mode --command blender_mcp`.

---

## 2. Reusable Draco-Compressed 3D Assets (`assets/three_studio/`)

### Complete Uncut Campus GLB (`stages/campus_full.glb` — DEFAULT!)
- **`campus_full.glb`** exports **100% of ALL 8 collections (`00..07`, all 1,852 meshes: Blocks A–J, THTH, Gym, Canteen, all 418 trees, fences, lamps & perimeter context)** with **zero cut zones** and **zero missing background details from any camera angle**, batched by material into ~65 WebGL2 draw calls!
- Individual zone GLBs (`zone1..zone5`, `campus_aerial_lod`) remain available in `assets/three_studio/stages/` for legacy tests, but **all Studio V3.1+ episodes MUST default to `"zone_glb": "campus_full"`**!
| Zone GLB | Coverage | Size |
| :--- | :--- | :--- |
| `zone1_block_a_gate.glb` | Gate 1, Front Yard, Block A, Red-Carpet Stairs | 1.2 MB |
| `zone2_lobbyb_canteen.glb` | Block B, Lobby B, Canteen & Courtyard | 959 KB |
| `zone3_gym.glb` | Indoor Basketball Gym & Bleachers | 420 KB |
| `zone4_baobab_libg.glb` | Baobab Plaza, Library, Block G | 806 KB |
| `zone5_sanm_court.glb` | Outdoor Sân M Basketball Court & Block H | 558 KB |
| `campus_aerial_lod.glb` | Full HCMUE Campus Aerial Establishing Stage | 3.1 MB |

### R15 Vinyl-Pixar Cast (`cast/`, exported via `three_forge/build_r15_cast.py`)
- **True Horizontal T-Pose 20-bone Mixamo/CMU-compatible skeleton** (`Hips → Spine → Chest → Neck → Head`, `Shoulder/UpperArm/LowerArm/Hand`, `Thigh/Shin/Foot`) — zero arm-in-torso clipping!
- **6 Cast Members (`58–91 KB` each):** `leo.glb`, `marcus.glb`, `maya.glb`, `mr_cole.glb`, `chef_sam.glb`, `milo.glb` (11-bone quadruped).
- **Curved UV-mapped `FaceCanvasMat`** bound at runtime to `faceRig4Layer.ts` (512×512 live HTML5 Canvas compositing all 39 Studio V2 RGBA eye/lid/brow/mouth/FX sprites + deterministic natural blinking + audio lip-sync visemes).

### 30fps Action Libraries (`three_forge/build_actions_v3.py`) & Audio Lip-Sync (`three_forge/audio_visemes.py`)
- **Studio V3.3 Analytical 2-Bone Leg IK + Foot-Locking Solver (`HumanoidIKHelper`):**
  - R15 legs (`build_r15_cast.py`) feature full-diameter overlapping **Hip (`r=0.079`) + Knee (`r=0.074`) + Ankle (`r=0.064`)** ball joints, tapered capsules, `1.2cm` forward knee pre-bend, and locked `roll = 0.0`.
  - Every animation drives `Hips` in intuitive Blender world space (`+X` Left, `-Y` Front, `+Z` Up) and solves both legs analytically via Law of Cosines with a forward sagittal Pole Vector, shared pure 1-DOF knee hinge (`dot(Thigh.X, Shin.X) = 1.0000`), and horizontal flat-sole ground locking (`sole_z = 0.000m`).
  - Automated **5-Point Biomechanical Validator** verifies every frame of every clip before export (zero backward/ostrich knees, zero sideways knee twist, zero underground sinking, zero accidental floating, AND **Anti-Moonwalk Gait Check**: swing foot MUST move forward `-Y`, stance foot MUST move linearly backward `+Y` at constant ground speed, auto-synced in `ThreeCampusScene.tsx` to `worldSpeedMps / metersPerCycle` for zero foot skating!).

---

## 4. Episode 03 Lessons Learned (Locked into Studio V3.3 Forever)
1. **Anti-Moonwalk Locomotion Law:** Never use cosine stance curves or un-synced `action_speed` on walking/sprinting clips; `build_actions_v3.py` uses `_gait_foot_curve` (linear constant-velocity flat stance + forward smoothstep swing + heel-strike/toe-off ankle roll) verified by Check #5, and `ThreeCampusScene.tsx` auto-matches playback speed to `dist(pos_bl, end_pos_bl) / shotDurS`.
2. **9:16 Vertical Slide Framing Law:** In-world 16:9 lecture/screen slides (`screen_slide`) MUST be sized `<= 3.15m × 1.78m` with camera `>= 5.8m` back (`28mm` lens) so 100% of slide text reads clearly inside portrait 9:16 without horizontal edge cropping.
3. **Deep-Voice Dopamine & Strict Voice Priority Law:** Boost lower/supporting voices (`+1.8 to +2.8 dB` + 2.4 kHz presence EQ) and pace briskly (`1.18–1.22x`); place EVERY punchy SFX & authentic `"HUSS! HUSS! HUSS!"` WAV strictly AFTER `cue.end + 0.03s` so character dialogue is never cut off mid-word.
4. **Whisper Numeric Audit Law:** Always verify short numeric/decimal GPT-SoVITS cues (e.g., `5.25` → spell `"Five point twenty five"` instead of `"Five point two five"` to prevent dropped digits!).
- `actions_humanoid_v3.glb` (**18 IK-verified full-body clips @ 30fps**, including **7 distinct high-energy dances**: `act_victory_groove`, `act_party_hop`, `act_dance_disco_point`, `act_dance_shuffle_step`, `act_dance_hype_jump`, `act_dance_twist_groove`, `act_dance_wave_sway`, plus `act_talk_animated`, `act_idle_breathe`, `act_walk_natural`, `act_sprint_urgent`, `act_point_accuse`, `act_shock_recoil`, `act_smug_lean`, `act_dribble_ball`, `act_throw_overhand`, `act_slap_swat`, `act_sit_bench`)
- `actions_cat_v3.glb` (4 Milo clips: `cat_idle`, `cat_trot`, `cat_beg_paw`, `cat_pounce`)
- **30fps WAV Lip-Sync (`audio_visemes.py`):** Extracts frame-accurate visemes (`A/E/I/O/U/F/M/closed`) into `timeline.visemes` + drives subtle speaking head micro-nods in `ThreeCampusScene.tsx`.
- **Cinematic Atmosphere, AgX Film Grading, 35mm Grain & Pro VFX Suite (V3.2):**
  - High-contrast cinema lighting (`4.5:1` Key:Fill, strong `2.2–2.5` Rim Backlight, warm practical hero accent) + explicit `<ToneMapping mode={ToneMappingMode.AGX} />` inside `<EffectComposer>` (true Blender-5.2-identical AgX!) + `<ChromaticAberration>` (impact RGB-split punch) + `<Vignette>` + deterministic animated **35mm `<FilmGrainOverlay />`** in post-AgX LDR (`overlay` blend, zero HDR NaN).
  - Exponential atmospheric fog (`THREE.FogExp2`), procedural gradient sky dome + twilight stars, floating dust motes, glossy `PartyBalloons3D`, Fresnel-feathered volumetric disco light cones, per-actor soft ground contact shadows, and physical meter-accurate `DepthOfField` (`worldFocusDistance` + `worldFocusRange`).
  - **Pro 3D/2D VFX (`types.ts` / `ThreeCampusScene.tsx` / `ThreeCampusComposition.tsx`):** `spark_burst` (26 ballistic glowing sparks + expanding 3D shockwave ring), `slash_arc` (dual-ribbon glowing 3D anime energy arcs), `enable_confetti` (84 tumbling metallic celebration confetti ribbons), soft-halo `ComicPopup3D`, radial-masked `speedlines`, and horizontal anamorphic lens flare.

---

## 3. Rendering Any Studio V3 Episode on RTX 4050

Always use the wrapper (automatically hardlinks `assets/three_studio/` into `packages/engine/public/three_studio/` and configures NVIDIA ANGLE-EGL):
```bash
tools/bin/render-three-studio episodes/<ep_id>/build/three_timeline.json \
  episodes/<ep_id>/<ep_id>_FINAL_1080x1920_30fps.mp4 4 18
```

### Critical Linux / RTX 4050 Rules
1. **Use `--gl=angle-egl` (never `--gl=angle`):** Headless Chromium on Fedora requires `__EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/10_nvidia.json` + `--gl=angle-egl` for hardware WebGL2.
2. **Never use symlinks outside `packages/engine/public/`:** Remotion's static server returns `404` on out-of-root symlinks; `render-three-studio` uses zero-copy hardlinks (`cp -alf`).
3. **Zero-Suspense Guarantee:** `ThreeCampusComposition.tsx` mounts `<EpisodeAssetWarmer>` inside `<Suspense>` and uses offline procedural `<Lightformer>` IBL (never remote `<Environment preset=... />`), ensuring zero black/blank frames across parallel Remotion workers.
