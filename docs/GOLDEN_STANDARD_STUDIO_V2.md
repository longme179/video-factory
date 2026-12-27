# GOLDEN STANDARD — HCMUE-in-3D Studio V2 (`@longme179`)

> **Status:** LOCKED USER-APPROVED GOLDEN STANDARD (QA Grade **A+ · 9.7 / 10**, verified via direct video & audio inspection on [M2_Dialogue_Directing_FaceRig_Demo_1080x1920_24fps.mp4](file:///home/kimhoanglong/video-factory/demo_outputs/m2_showcase/M2_Dialogue_Directing_FaceRig_Demo_1080x1920_24fps.mp4) and [M2_Color_Grade_AB_Comparison.jpg](file:///home/kimhoanglong/video-factory/demo_outputs/m2_showcase/M2_Color_Grade_AB_Comparison.jpg)).
>
> **Mandatory Rule for All Future Episodes & Agents:** NEVER regress to flat Log lighting (`exposure +0.35`, `HDRI 1.65`, `use_fast_gi=False`), static single-PNG faces, wide staring-at-camera dialogue staging, or zero-shot OmniVoice for the ITT protagonist. Every new `"In this school..."` / 3D campus production MUST inherit this Golden Standard.

---

## 1. Visual Color Grading & Lighting Standard (`color_grading.py`)

**Module:** [color_grading.py](file:///home/kimhoanglong/video-factory/packages/pipeline/src/vf_pipeline/campus_studio/color_grading.py)

| Parameter | Golden Standard Value | Why (Verified in M2 A/B) |
| :--- | :--- | :--- |
| **Render Engine** | Blender 5.2.6 LTS `BLENDER_EEVEE` (`tools/bin/blender-rtx`) | `~0.66s/frame` @ `720×1280` JPEG Q95 -> Lanczos upscale to `1080×1920` (indistinguishable from native 1080p!) |
| **Color Management** | `view_transform = "AgX"`, `look = "AgX - High Contrast"`, `gamma = 1.0` | Rich filmic highlight roll-off without milky flatness |
| **Grounding AO (Blender 5.2)** | `use_fast_gi = True`, `fast_gi_method = "AMBIENT_OCCLUSION_ONLY"`, `fast_gi_distance = 0.45`, `fast_gi_ray_count = 2`, `fast_gi_step_count = 6` | Replaces removed `use_gtao` in Blender 5.2; restores deep contact shadows under shoes, chairs & chins |
| **Shadow Precision** | `use_raytracing = False`, `shadow_resolution_scale = 0.75`, `shadow_pool_size = "256"`, `shadow_ray_count = 2`, `shadow_step_count = 6` | Crisp grounding shadows without VRAM thrashing on RTX 4050 6GB |
| **Key-to-Fill Ratio** | **3.5:1 to 5:1** (`filmic_daylight`: `HDRI=0.52`, `Key Sun=4.4`, `Rim Area=280W`, `Fill Area=95W`, `exposure=+0.12`) | Rich shadow depth + crisp cool rim highlight separating dark hair/coats cleanly from dark interiors |
| **Character Albedo Ceiling** | Linear albedo clamped `<= 0.78` (`skin ~0.75`, outfits `0.12–0.78`) | Eliminates white clipping into AgX's desaturated highlight shoulder |
| **Blender 5.2 Compositor (`FilmicGradeComp`)** | `CompositorNodeColorBalance` (`Color Lift (0.985, 0.992, 1.012)`, `Color Gamma (0.970, 0.975, 0.985)`, `Color Gain (1.030, 1.012, 0.985)`) + `HueSat (1.08)` + selective `Glare ("Fog Glow", Threshold=1.35, Strength=0.18)` | Warm highlights, subtle cool shadows, emissive-only bloom |
| **FFmpeg Post-Grade Filter** | `curves=m='0/0 0.18/0.145 0.5/0.51 0.82/0.86 1/1',eq=saturation=1.06:contrast=1.04,vignette=PI/6` | Final cinema S-curve contrast & soft edge vignette |

---

## 2. 4-Layer Independent Facial Rig & Look-At Gaze Standard (`facial_rig.py` + `characters.py`)

**Modules:** [facial_rig.py](file:///home/kimhoanglong/video-factory/packages/pipeline/src/vf_pipeline/campus_studio/facial_rig.py) · [characters.py](file:///home/kimhoanglong/video-factory/packages/pipeline/src/vf_pipeline/campus_studio/characters.py)
**Assets:** `assets/campus_studio/face_layers/` (39 seamless RGBA sprites)

1. **4 Independent Real-Time Shader Layers (`build_4layer_face_material` + `update_4layer_face`):**
   - **Layer 1 (Eyes + Live Pupil Gaze):** Sclera + UV-shifted Iris/Pupil (`EyeLookMap`, clamped safely inside sclera alpha) with 6 eye palettes (`teal`, `amber`, `steel`, `cobalt`, `warm_brown`, `gold`), `normal`/`tiny` shock pupils, and optional `eye_glow` emissive boost.
   - **Layer 2 (Elliptical Eyelids & Automatic Blink):** `open`, `half_smug`, `half_tired`, `closed_blink`, `happy_crescent` (`^^`) clipped cleanly to sclera ellipse (ZERO rectangular edge seams!), driven by `natural_blink_lid()` every ~3.4s.
   - **Layer 3 (8 Morphable Brows):** `neutral`, `happy`, `worried`, `angry`, `smug`, `shock`, `sad`, `deadpan` — instant 1-frame expression snaps.
   - **Layer 4 (12-Viseme Audio Lip-Sync + Comic FX):** `closed`, `A`, `E`, `I`, `O`, `U`, `F`, `M`, `smile`, `smirk`, `frown`, `shock_O` extracted directly from real WAV audio via `extract_audio_visemes()` + toggleable `blush` and cheek-positioned cyan anime `sweat` drop (clear of all bangs/hair!).
2. **Natural Head/Neck/Eye Look-At Tracking (`aim_character_gaze`):**
   - Distributes target angle anatomically across **`Neck` (`35%`) + `Head` (`65%`)** (`±52°` yaw, `±26°` pitch) with residual angle driving eye-pupil darting (`look_x`, `look_y`).
   - **Verified Blender Bone Pitch Sign:** Because vertical humanoid bones (`+Z`) have `local X = (+1, 0, 0)` and nose forward `-Y`, **`+rx` pitches face DOWN and `-rx` pitches face UP** (`math.radians(-head_pitch * weight)`). Characters genuinely pitch heads & eyes down when looking at the floor/props!

---

## 3. Cinematography & 180° Directing Standard (`directing.py`)

**Module:** [directing.py](file:///home/kimhoanglong/video-factory/packages/pipeline/src/vf_pipeline/campus_studio/directing.py)

1. **Partner-First Dialogue Staging (`compute_dialogue_staging`):**
   - Characters stand **face-to-face** along the 180° axis with a subtle `14–15°` open shoulder cheat toward `cam_side` — **NEVER double-staring at the camera!**
2. **Order-Invariant 180° Camera Side:**
   - `shot_ots(A, B, cam_side=-1)` and `shot_ots(B, A, cam_side=-1)` stay mathematically locked on the **exact same side** of the 180° line.
3. **Speaker-Focused Lenses & Real Thin-Lens DOF (`aim_camera_at` / `apply_shot`):**
   - **`shot_profile_90` (`44–45mm f/2.8`):** Brief `1.0–1.5s` spatial confrontation establisher.
   - **`shot_ots` (`52mm f/2.4`):** Over-the-shoulder medium close-up focused strictly on the active speaker (blurred listener shoulder framing foreground edge).
   - **`shot_closeup` (`68–70mm f/2.2`):** Expressive emotional reaction / twist / punchline close-up.
   - **`shot_prop_insert` (`75mm f/2.0`):** `0.6–1.5s` macro proof insert.
   - **Zero static dead cameras:** Every shot carries gentle `0.15–0.30 m/s` dolly life via `u in [0, 1]`.

---

## 4. Cast Naming, Voice & Typography Standard

1. **English-First Campus Cast (`CAST_ALIASES` in `characters.py`):**
   - **Leo** (`"leo"` -> `"minh"`, protagonist — **ONLY character using fine-tuned ITT voice!**)
   - **Marcus** (`"marcus"` -> `"khai"`, rival — Kokoro `am_fenrir`)
   - **Maya** (`"maya"` -> `"linh"`, best friend — Kokoro `af_bella`)
   - **Mr. Cole** (`"mr_cole"` -> `"thay_hung"`, dean — Kokoro `am_michael`)
   - **Chef Sam** (`"chef_sam"` -> `"chu_nam"`, canteen chef — Kokoro `bm_george`)
   - **Milo** (`"be_muop"`, orange tabby campus cat — real cat SFX only!)
2. **Fine-Tuned ITT Protagonist Voice (`models/itt_gptsovits/` + `vf_pipeline.voice.itt_engine`):**
   - **GPT-SoVITS v2** fine-tuned on all 10 studio recordings (`227.1s`, 34 utterances): `itt_v2-e18.ckpt` + `itt_v2_e12_s216.pth`, `cut0` unbroken full-sentence phrasing, `parallel_infer=False`, `fragment_interval=0.3`, `pad_ms=160.0` (zero truncated endings!).
   - **Heteronym Hot-Dictionary (`tools/GPT-SoVITS/GPT_SoVITS/text/engdict-hot.rep` + `normalize_for_g2p`):** Maps ambiguous English heteronyms directly to ARPAbet (`LYVES L AY1 V Z`, `DOAVE D OW1 V`) + automatic **Whisper WER Gate (`wer_threshold=0.05`, up to 6 seeds)** achieving **`WER = 0.000`**!
3. **High-Visibility Captions (`CampusStoryComposition.tsx`):**
   - **Bold Sans-Serif (`Montserrat-900.ttf`)** inside a sleek dark translucent pill (`rgba(10,12,20,0.64)`, speaker color accents, zero Serif, zero single-word orphan wraps, auto-hidden during silence/visual payoff drops, subtle `@longme179` watermark).

---

## 5. Hybrid Animation, VFX, Camera FX & Pro SoundCraft Audio Standard (Milestone 3 — LOCKED)

1. **Hybrid Animation Library & Blender 5.2 NLA Mixer (`campus_studio/motion_mixer.py` -> `assets/campus_studio/actions_lib.blend`):**
   - **22 Reusable Actions @ 24fps** indexed in [actions_manifest.json](file:///home/kimhoanglong/video-factory/assets/campus_studio/actions_manifest.json):
     - **6 Real Unrestricted CMU Human Mocap Clips (`assets/campus_studio/mocap/`):** `mocap_cmu_walk_normal`, `mocap_cmu_walk_brisk`, `mocap_cmu_run_sprint`, `mocap_cmu_dance_groove`, `mocap_cmu_jump_hop`, `mocap_cmu_turn_dodge` (**19/19 bones retargeted** via `retarget_bvh_mocap()`, plus `retarget_mixamo_fbx()` for external Mixamo clips).
     - **12 Snappy Bezier Humanoid Actions (`4-6f` anticipation, `3-5f` snap, `3-4f` overshoot, `6-12f` hold):** `act_idle_breathe`, `act_walk_natural`, `act_sprint_urgent`, `act_stop_skid`, `act_shock_recoil`, `act_point_accuse`, `act_slap_swat`, `act_dodge_duck`, `act_throw_overhand`, `act_victory_groove`, `act_smug_lean`, `act_sit_desk`.
     - **4 Campus Cat Actions:** `act_cat_trot`, `act_cat_pounce_leap`, `act_cat_beg_paw`, `act_cat_panic_paws`.
   - **Collision-Free NLA Cross-Fading:** `queue_nla_action(rig, action_name, start_frame, end_frame=..., blend_in=4, blend_out=4)` automatically layers overlapping strips (`StudioMotion` / `StudioMotion_L2`) so Mocap + Snappy Actions blend cleanly with zero NLA errors.
2. **Stylized VFX & Camera FX Libraries (`campus_studio/vfx_lib.py` + `camera_fx.py`):**
   - **6 Verified Blender 5.2 VFX Presets** (+ 6 crisp RGBA sprites in `assets/campus_studio/vfx_sprites/`): `spawn_impact_flash`, `spawn_slash_arc_3d`, `spawn_particle_burst` (`gold_squares`/`dust_puffs`/`coins`), `spawn_comic_popup` (`exclamation`/`question`/`anger_vein`/`speech_bubble`/`price_tag` with 3-frame `1.14x` overshoot pop-in), `spawn_speedlines_overlay`, and `apply_pov_world_blur`.
   - **4 Camera Dynamics Presets:** `apply_whip_pan`, `apply_punch_zoom`, `apply_impact_shake`, `apply_handheld_micro_drift`.
3. **Native `storytold/soundcraft` CLI (`v0.21.0`) + 95 Real Studio WAV SFX (`campus_studio/soundcraft_mix.py`):**
   - **Zero Synthetic NumPy Beeps:** **95 normalized 48 kHz 16-bit PCM WAVs** (CC0 + Commercial-OK) across **10 categories** in `assets/sfx_library/` indexed by `assets/sfx_library/manifest.json` (`whoosh`, `impact_slap`, `comedy_pop_boing`, `ui_chime_ding`, `buzzer_alarm`, `foley_steps`, `foley_props`, `riser_boom`, `cat_real`, `ambience`).
   - **Headless Rust DAW Mixing (`tools/bin/soundcraft-cli`, 0 MB VRAM, 31 DSP plugins):** `mix_episode_audio()` handles `-30ms..0ms` SFX offsets, semitone pitch variation, `-15 dB` smooth VO ducking, `mute_bgm_windows` hard comedy silence cuts, 6 stage-matched `ROOM_PRESETS` (`dry_office`, `lobby_b`, `indoor_gym`, `outdoor_campus`, `canteen`, `dark_academia`), and EBU R128 mastering (`-11.5 LUFS`, `LRA >= 7.0 LU`, `True Peak <= -1.0 dBFS`) with deterministic FFmpeg fallback.
