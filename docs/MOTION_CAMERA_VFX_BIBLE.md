# Motion, Camera, Directing, VFX, Color & SFX Bible (`video-factory` Studio V2)

> **Co-authored by Lead Architect + Peer `Animation, Color & Audio Co-Architect`** via **direct frame-by-frame visual & audio inspection** (`read_file` native video/audio streaming at `2–4 FPS`) of **6 mega-viral reference animations**:
> - **`mref01.mp4`** (`@tskyetherock`, 362K views, **18.4% like rate**, 162s @ 60fps — Action choreography, 3D slash arcs, particle bursts, melancholic color grade)
> - **`mref02.mp4`** (`@korbloxstudios`, **7.1M views**, 9.7% like rate, 140s @ 60fps — **GOLD STANDARD** for hook camera velocity, 90° profile staging, diegetic VFX, dark academia color grade)
> - **`mref03.mp4`** (`@funnyclipsandstories1234`, 70s — Snappy 2D/3D comic VFX, macro phone inserts, Shot/Reverse-Shot comedy reactions, warm-lamp vs cool-shadow contrast)
> - **`mref04.mp4`** (`@teenagerjohnlife`, **1.1M views**, **11.1% like rate**, 61s — Seamless aerial campus drone dive, true partner gaze/head tracking, crisp contact shadows, clean Foley sync)
> - **`mref05.mp4`** (`@fayde.up`, 172s @ 60fps — 1.18s micro-cut proof inserts, bird's-eye overhead & through-fence framing, crisp daylight shadows, living backgrounds)
> - **`ref06.mp4`** (`@ledblocks`, **14.5M views**, **21.1% like rate**, 56s — Comedy beat drops, hard audio-to-silence buzzer cuts, warm Pixar/Ghibli pastel grade with deep contact AO)

---

## 1. Cinematography & Directing Grammar (Fixing the "Static Wide + Stare-at-Camera" Error)

### The 5 Non-Negotiable Directing Laws Observed Across All 6 Refs
1. **Partner-First Staging (NEVER Double-Stare at Camera):**
   - In `mref02` (`01.25s`), `mref01` (`17–23s`), `mref03` (`20–22s`), and `mref04` (`18.5–21s`), characters in dialogue or confrontation ALWAYS face **each other** (`90°` profile or `3/4` toward partner), with their **Head + Neck + Eyes physically tracking the person or object they are reacting to** (e.g., `mref04` `12.5s`: all 3 bodyguards tilt their heads DOWN staring at the bicycle; `18.5s`: Max turns his head directly at John while handing the diamond pen).
   - **Exception:** Only break the 4th wall on a deliberate narrator aside or villain power-stare (`mref01` `21.25s`).
2. **True Shot / Reverse-Shot Speaker Focus (180° Rule):**
   - Whenever Character A speaks to Character B, CUT to an **Over-the-Shoulder (OTS) or Medium Close-Up (`45–75mm`, shallow DOF `f/2.2–2.8`)** focused strictly on **Character A**!
   - When Character B reacts or replies, CUT across the 180° line to the **Reverse OTS / Close-Up** on **Character B** (`mref03` `20.0s` Mom -> `21.0s` Kid -> `22.0s` Mom smiling; `mref04` `17.5s` John -> `18.5s` Max OTS -> `20.0s` 3/4 two-shot!).
   - Reserve wide establishing shots (`24–28mm`) strictly for **location reveals (`1.0–2.0s`), chases, or full-body dance gags (`ref06`)**.
3. **Hook Cut Velocity & Visual Proof Inserts (`1.0–1.5s/shot`):**
   - `mref02` executes **7 distinct camera setups in the first 10 seconds** (Hero MCU -> Bully squad -> 90° Slap Profile -> Gold-Eye CU -> Low-Angle Sneaker Push -> Extreme Insert Crunch -> Blurred POV).
   - `mref05` cuts **11 times in 13 seconds** (`1.18s/shot`), giving **every single spoken noun** (bell, 1986 calendar, padlock, carved chalk) its own dedicated **`0.5–1.5s` macro insert CU**.
4. **Signature Aerial-to-Ground Opening Dive (`mref04` & `ref06`):**
   - Both 1M+ and 14.5M hits open on a **high diagonal aerial campus/street overview** that **swoops smoothly downward** (`0.0–2.3s`) right into the protagonist's first action (`mref04` swoops down behind John's bike -> snappy cut to front 3/4 tracking; `ref06` dives straight into the shop door -> seamless interior match-cut!).
5. **Zero Dead Static Cameras:**
   - Every shot carries subtle life: **`0.20–0.45 m/s` push-in dolly**, lateral truck, micro-handheld drift (`±0.4°`), or whip-pan transition. Only hold a locked tripod on a full-body dance choreography (`ref06`).

---

## 2. Character Motion Grammar (Killing Robotic `math.sin()` Forever)

### Hybrid Motion Architecture (Mocap + Snappy Bezier Actions in Blender NLA)
- **Track A — Locomotion & Physical Comedy (Retargeted CC0/Mixamo Mocap `.fbx`/`.bvh`):**
  - Smooth walks, high-cadence sprints (`3.5–4.0 steps/sec`, `15–20°` torso lean, `±55°` arm swing as in `mref01`), jumps, chairs, dances (`105–130 BPM` hip/knee bounce + counter-rotating head tilt as in `ref06`).
- **Track B — Snappy Acting, Impacts & Reactions (Hand-Crafted Bezier Actions @ `24fps`):**
  - **Anticipation (Wind-Up):** **`4–6 frames` (`160–250ms`)** moving opposite to the main action (crouch before jump, hand pull-back before slap, slow menacing foot lift before stomp in `mref02` `04.25s`).
  - **Snap-to-Impact (Breakdown -> Contact):** **`3–5 frames` (`125–210ms`)** ultra-fast ease-out curve! (`mref02` glasses slap = `6f`, stomp = `4–5f`; `mref01` sword sweep = `6f`, collapse = `6f`; `ref06` dog snapping upright onto 2 legs = `6f`!).
  - **Overshoot & Settle:** **`3–4 frames` (`125–170ms`)** elastic bounce past target (`+10–15%`) then settle cleanly.
  - **Readability Hold:** **`6–12 frames` (`250–500ms`)** holding the peak emotional/comedic silhouette (with subtle breathing/micro-tremble) so mobile viewers instantly register the gag before cutting!
  - **Living Backgrounds (`mref05`):** Even background extras keep low-amplitude idle/walk/ball-pass loops so the campus never looks like frozen mannequins.

---

## 3. 4-Layer Facial Rig & Look-At Gaze System

### Why Static Single-PNG Faces Failed vs Our New 4-Layer Standard
| Layer / Rig Element | Observed Standard (`mref02`, `mref03`, `mref04`, `ref06`) | Studio V2 Implementation (`facial_rig.py`) |
| :--- | :--- | :--- |
| **Layer 1: Eyes & Tracking Pupils** | Side-glancing smirks (`mref02` `03.5s`), pupils darting at props (`mref04` `12.5s`), glowing eye transforms (`mref02` `02.25s`) | Independent UV-offset / bone-driven pupils (`EyeLook.L/R`) tracking the `GazeTarget` empty + emissive iris boost toggle |
| **Layer 2: Eyelids & Natural Blinking** | Smooth blink + closed-eye happy crescents (`^^` in `mref03` `22.0s` & `ref06` `15.5s`) | Independent upper/lower lid layer: automatic natural blink every **`2.5–4.5s`** (`3f` close, `1f` hold, `3f` open) + half-lid smirk/deadpan + closed-eye smile |
| **Layer 3: Morphable Brows** | Instant 1-frame snap between worried, angry-cute, raised shock, and slanted villain smirk | 8+ clean brow shapes (neutral, worried, angry, smug-tilt, raised-shock, sad-puppy, deadpan-flat, happy-arch) |
| **Layer 4: 12-Viseme Audio Lip-Sync + Comic FX** | Crisp open `O` shock, wide grin, squiggly nervous mouth (`mref02`), puffed-cheek blush + sweat drop (`mref03` `26.5s`) | Audio-envelope + phoneme-driven mouth visemes (`closed`, `A`, `E`, `I`, `O`, `U`, `F/V`, `M/P`, `smile`, `smirk`, `frown`, `shock_O`) + toggleable 2D/3D blush, sweat-drop, anger-vein |
| **Head / Neck Look-At Constraints** | Characters physically turn heads toward speaker or prop (`mref04` `18.5s`) | `DAMPED_TRACK` on `Neck` (`35%` influence) + `Head` (`75%` influence) toward a movable `LookTarget` Empty with anatomical `LIMIT_ROTATION` (`±55°` yaw, `±28°` pitch) |

---

## 4. Filmic High-Contrast Color Grading & Lighting (Fixing the Washed-Out Log Look)

Direct visual comparison of `mref02`, `mref04`, `mref05`, and `ref06` against our old Episode 01 renders proves **5 hard rules**:

1. **Kill Positive AgX Over-Exposure:** Lock `scene.view_settings.view_transform = "AgX"`, `look = "AgX - High Contrast"` (or `"AgX - Punchy"`), and **`exposure` between `-0.25` and `0.0`** (NEVER `+0.25..+0.35`!).
2. **Enforce `3:1` to `5:1` Key-to-Fill Ratio (NEVER `1:1` Stacked Lights!):**
   - Drop background HDRI strength from `1.65` snow-bounce down to **`0.35–0.70`** (using warm/neutral sky tint, never bright white bounce from below!).
   - Keep **1 crisp directional Key Sun/Spot** + **1 soft cool/warm Rim light** + **1 gentle low-energy Fill** (`<= 25%` of Key energy).
3. **Always Enable Grounding Contact Shadows & GTAO:**
   - Re-enable **`scene.eevee.use_gtao = True`** (`gtao_distance = 0.45m`, `gtao_factor = 1.15`) and keep `shadow_resolution_scale >= 0.75` (`shadow_pool_size = "256"`). Every foot, chair leg, and chin MUST cast a crisp dark grounding shadow (`~15–25%` luma, just like `mref04` & `ref06`)!
4. **Physically Grounded Albedos:**
   - Keep character skin & pastel clothing linear albedos in **`0.48–0.78`** (never `0.97–0.98`!) so colors stay rich and saturated under AgX instead of clipping white.
5. **Dedicated Post-Render Color Grade Pass (Blender Compositor + FFmpeg LUT/S-Curve):**
   - Subtle S-curve contrast (deepen shadow toe `-6%`, protect highlights), warm-key / cool-shadow split (`ColorBalance` Lift slightly cool blue, Gain slightly warm amber), subtle saturation boost (`+8–12%`), and clean edge vignette (`-18%` corners).

---

## 5. Stylized VFX & Diegetic Motion Graphics Library

Concrete VFX presets extracted directly from `mref01`–`mref05` & `ref06` to build in **Milestone 3 (`vfx_lib.py`)**:
1. **Impact Flash Frame (`mref02` `02.25s`):** 1–3 frame additive warm-gold or white-cyan radial screen wash (`120–220ms` decay) synced `0ms` to power awakening or shock twist.
2. **3D Curved Action Slash / Smear Arcs (`mref01` `20.25s`):** Tapering emissive crescent ribbons (`5–6 frames` / `200–250ms` lifetime) trailing fast arms, throws, or leaps.
3. **Sparkle / Dust / Coin Burst Particles (`mref01` `18.25s`, `mref02` `09.0s`):** 10–20 crisp geometric burst particles (golden pixel squares for magic/loot, soft puffs for foot skids/landings, `250–400ms`).
4. **Comic Emotion Popups & Speech Bubbles (`mref03` `03.0s`, `26.5s`; `mref04` `20.5s`):** 3D/2D camera-facing floating comic props — **anime sweat drop**, **anger vein**, **breath puff `"HUS"`**, **crisp white speech bubble**, **diegetic price/stat tag with vertical tether line (`$45,000`)**.
5. **Selective World Blur POV (`mref02` `07.25s`):** Heavy optical blur (`25–35px`) on background world while crisp glowing diegetic VFX/numbers snap into sharp foreground focus.

---

## 6. Pro SFX & SoundCraft DAW Mixing Grammar (`-30ms..0ms` Precision)

Direct listening across all 6 refs confirms why our old NumPy beeps felt amateur and how **`storytold/soundcraft` CLI + Real Studio WAV Library** will fix it 100%:
1. **Zero Synthetic Beeps — 100% Real Studio WAV Foley:**
   - Core library folders in `assets/sfx_library/`: `whoosh/`, `impact_slap/`, `comedy_pop_boing/`, `ui_chime_ding/`, `buzzer_alarm/`, `foley_steps/`, `foley_props/` (paper, glass, chain, shutter click, door), `riser_boom/`, `cat_real/`, `ambience/`.
2. **Frame-Exact Timing (`-30ms` to `0ms` Lead):**
   - Place physical impacts (slap, stomp, shutter click, sword slice) **`0ms`** on the contact frame; place whooshes & swells **`-80ms` to `-30ms`** leading into the cut/flash so ears anticipate the hit!
   - Staggered UI/VFX pop-ins (`mref02` `09.0s`): fire rising-pitch chimes **`150–250ms` apart** synced 1:1 with each visual pop.
3. **Hard Audio-Cut Comedy Contrast (`ref06`):**
   - Duck underscore **`-14 to -16 dB`** during narration.
   - On comedy gags, **pause VO completely**, let music drop or SFX hit at **`-6 to -3 dB`**, then chop the music **DEAD** with a crisp **Buzzer (`ERRR!`)** or **Cash Register (`KA-CHING!`)** on the exact visual reveal frame!
4. **Acoustic Space Matching in SoundCraft CLI:**
   - Apply SoundCraft's **IR Convolution Reverb** matched to each campus stage (tight dry room for Bedroom/Office, bright short tile slap for Lobby B, big cavernous decay for Indoor Gym, open dry air + subtle breeze ambience for Baobab/Canteen) + sidechain VO ducking + clean `-11.5 LUFS` / `LRA >= 7.0 LU` / `-1.0 dBFS` True Peak mastering!
