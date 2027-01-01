# VF Studio — Video Factory Studio (`@longme179`, V4.0 Tactile Toy-Cinema)

> [!NOTE]
> **Unofficial Personal Project & Legal Disclaimer / Tuyên bố miễn trừ trách nhiệm & Lưu ý pháp lý:**
> - **English:** This is an independent, non-commercial personal creative and engineering toolkit. All bundled 3D campus stages (derived from [longme179/HCMUE-in-3D](https://github.com/longme179/HCMUE-in-3D)) and any fictional shorts or visual effects produced with this toolkit are **not affiliated with, endorsed by, or representing** Ho Chi Minh City University of Education (HCMUE), Saigon University (SGU), University of Science (HCMUS), Le Hong Phong High School for the Gifted, or any other institution. For legal compliance in creative and fictional media, **national flags and official state emblems are intentionally omitted** from all bundled 3D maps and preview renders. For feedback or takedown requests, please open an issue at [github.com/longme179/video-factory/issues](https://github.com/longme179/video-factory/issues).
> - **Tiếng Việt:** Đây là bộ công cụ cá nhân độc lập, phi thương mại phục vụ học tập kỹ thuật đồ họa và sản xuất nội dung sáng tạo. Toàn bộ bản đồ 3D khuôn viên đi kèm (chuyển đổi từ [longme179/HCMUE-in-3D](https://github.com/longme179/HCMUE-in-3D)) và các video/kịch bản hư cấu dựng từ bộ công cụ này **không đại diện, không liên kết và không được bảo trợ** bởi Trường ĐH Sư phạm TP.HCM (HCMUE) hay bất kỳ trường học, cơ quan, tổ chức nào lân cận. Để tuân thủ quy định pháp luật và tránh rủi ro trong quá trình dựng nội dung sáng tạo/hư cấu, **hình ảnh Quốc kỳ Việt Nam và các biểu trưng nhà nước đã được chủ động lược bỏ** khỏi toàn bộ mô hình bản đồ 3D và ảnh xem trước. Mọi yêu cầu góp ý hoặc gỡ bỏ, vui lòng mở issue tại [github.com/longme179/video-factory/issues](https://github.com/longme179/video-factory/issues).

> **Start here:** Read the unified **[VF Studio Master Production Bible](docs/VF_STUDIO_MASTER_BIBLE.md)** for all locked V4.0 visual, PBR, IK animation, bilingual voice, guardrail, and storytelling standards.

A Linux-native, audio-first vertical short-form video production studio (`1080×1920`, `30/60fps`, EBU R128 mastered) powered by **Three.js + Remotion Hardware WebGL2 (RTX `--gl=angle-egl`) + Blender 5.2 LTS & BlenderMCP Asset Forge + GPT-SoVITS v2 / VieNeu-TTS v3 Turbo LoRA / Kokoro / Whisper + SoundCraft CLI + Toggleable Presets & Guardrails**.

Clone this repository on any fresh Linux machine, run `./scripts/bootstrap.sh --gptsovits`, open the folder in **Antigravity**, and every skill, rule, production bible, V4.0 PBR texture pack, 3D campus/cast/animation library, bilingual voice pipeline, 97 real WAV SFX library, preset/guardrail CLI, and hardware renderer is immediately ready.

---

## 6 Supported Video Categories

| Category | Engine | Style & Audio Spec | Render Command |
| :--- | :--- | :--- | :--- |
| **1. `narrative`** | Remotion 2D Editorial + Python DSP | 6-beat DreadLore vector storytelling (`60fps`, `-9.8 LUFS`) | `vf build-audio <dir>` → `vf render <dir>` |
| **2. `lab-sim`** | Remotion Analog Oscilloscope + Physics DSP | Zero-VO acoustic/physics lab (`60fps`, `-11.0 LUFS`, `0.000ms` drift) | `vf build-lab <dir>` → `vf render <dir>` |
| **3. `wealth-machine`** | Remotion Swiss Vault + Coin Physics | High-RPM finance shorts (`>62s`, `60fps`, `-10.5 LUFS`) | `vf build-wealth <dir>` → `vf render <dir>` |
| **4. `blocky-3d`** | Blender 5.2 RTX + Native Roblox Engines | *"In This Town..."* R6/R15 shorts (`30fps`, `-10.0 LUFS`) | `tools/bin/town-story` / `roblox-director` / `roblox-reels-build` |
| **5. Studio V2 (EEVEE)** | Blender 5.2 EEVEE Filmic AgX + SoundCraft | Reference offline 3D *"In This School..."* (`24fps`, `-11.5 LUFS`) | `tools/bin/blender-rtx -b --python ...` |
| **6. Studio V4.0 (DEFAULT!)** | **BlenderMCP Asset Forge + Three.js Remotion 30fps (`ThreeCampusStudio`)** | **11–16 FPS on RTX 4050**, 100% uncut `campus_full.glb`, **18 seamless WebP PBR texture sets** (`~2 MB`, World-Space Metric Box-UVs), **HCMUE lived-in set-dressing**, full-UV R15 micro-geometry, **25 humanoid + 5 cat 2-Bone IK actions**, N8AO + 4K Shadows + God-Rays + Light-Bending VFX, EN/VI lip-sync & verbatim captions, **5 presets + 9 toggleable guardrails** | **`tools/bin/render-three-studio <timeline.json> <out.mp4> --preset cinema_v4_tactile --qa`** |

---

## VF Studio V4.0 Presets & Toggleable Guardrails

Manage visual profiles in [`config/presets/vf_presets.json`](config/presets/vf_presets.json) and toggle QA checks in [`config/guardrails.json`](config/guardrails.json) via `tools/bin/vf-guard`:

| Preset (`--preset <name>`) | Highlights |
| :--- | :--- |
| **`cinema_v4_tactile`** *(V4.0 Default)* | 18 WebP PBR sets + World-Space Box-UVs + `CampusSetDressing3D` + full-UV R15 micro-detail + N8AO + 4K shadows + God-Rays + Light-Bending VFX (`CRF 18`) |
| **`aura_cinema_v35`** | Blockbuster Anime/Pixar V3.5 baseline (N8AO, 4K shadows, God-Rays, Light-Bending, flat/clean surfaces without V4 PBR/clutter) |
| **`campus_comedy_v35`** | Snappy sitcom / storytime lighting with 2K shadows for faster turnaround |
| **`dark_mystery_v35`** | High-contrast dark academia / thriller grade (deep N8AO, heavy 35mm film grain, 4K shadows) |
| **`fast_draft`** | ~3× faster timing/blocking preview (disables N8AO/DOF/God-Rays, 1K shadows, `CRF 24`) |

```bash
# Inspect presets & 9 guardrails (6 pre-render + 3 post-render)
tools/bin/vf-guard list-presets
tools/bin/vf-guard list-guardrails

# Toggle any guardrail persistently, or bypass per-render with --no-rule / --skip-guardrails
tools/bin/vf-guard toggle gate_clearance off
tools/bin/render-three-studio <timeline.json> <out.mp4> --preset cinema_v4_tactile --qa
```

---

## Bilingual Voice & Audio Contract (EN + VI)

- **English Series (*"In this school..."*):** **Leo** exclusively uses fine-tuned **GPT-SoVITS v2** ITT (`models/itt_gptsovits/`); supporting cast use brisk, presence-boosted **Kokoro ONNX** (`1.18–1.22×`).
- **Vietnamese Series (*"Ở ngôi trường này..."*):** **Leo / Narrator** uses our fine-tuned 48 kHz **VieNeu-TTS v3 Turbo LoRA** (`RoToiChoi_VN`, portable adapter in `models/rotoichoi_vieneu_lora/`, CLI `tools/bin/vi-speak`); supporting dialogue uses VieNeu built-in voices.
- **Lip-Sync, Captions & Mastering:** 30fps WAV lip-sync visemes supporting English + Vietnamese `NFKD` diacritics (`audio_visemes.py`), 100% verbatim adaptive captions (`Montserrat` bold/italic), 97 curated 48 kHz real WAV SFX (`assets/sfx_library/manifest.json`), mastered via **SoundCraft CLI** to `-11.5 LUFS` (`True Peak <= -1.0 dBFS`).

---

## Everything Bundled in This Repo (Ready Out of the Box)

```text
video-factory/
├── .agents/
│   ├── rules/studio-v3.md                  # Always-on Antigravity VF Studio V4.0 workspace rules
│   └── skills/                             # video-factory, rea-video, roblox-in-this-town, roblox-reels, roblox-style-video
├── config/
│   ├── presets/vf_presets.json             # 5 reusable render presets (cinema_v4_tactile .. fast_draft)
│   └── guardrails.json                     # 9 toggleable pre/post render QA rules
├── docs/                                   # Complete Production Bibles & Viral Databases
│   ├── VF_STUDIO_MASTER_BIBLE.md           # Single Source of Truth (Sections 1–10, including V4.0)
│   ├── STUDIO_V3_THREEJS_BLENDERMCP.md     # Three.js + BlenderMCP + Analytical 2-Bone IK Bible
│   ├── GOLDEN_STANDARD_STUDIO_V2.md        # Filmic AgX, 4-Layer Face Rig, Voice Contract & 180° Directing
│   ├── MOTION_CAMERA_VFX_BIBLE.md          # Frame-accurate action timing, camera grammar & VFX recipes
│   ├── MOTION_PATTERNS.json                # Machine-readable motion/camera pattern presets
│   ├── TIKTOK_STORYTELLING_FRAMEWORK.md    # Measured viral retention architecture & pacing laws
│   └── VIRAL_SCRIPT_DATABASE.json          # Structured viral hook/twist database
├── assets/
│   ├── three_studio/                       # VF Studio V4.0 Draco GLBs & PBR Library:
│   │   ├── textures_v4/                    #   18 seamless 512×512 WebP PBR sets (54 maps, ~2.0 MB) + manifest.json
│   │   ├── stages/*.glb                    #   8 stages: uncut campus_full.glb (2.7 MB), upgraded stage_lecture_hall_v3.glb, 5 zones + aerial LOD
│   │   ├── cast/*.glb                      #   6 full-UV R15 Vinyl-Pixar micro-detail rigs (leo, marcus, maya, mr_cole, chef_sam, milo)
│   │   ├── props/*.glb                     #   30 reusable Draco 3D props (incl. 5 HCMUE lived-in sd_* set-dressing packs & ribbed knit_beanie)
│   │   └── actions_{humanoid,cat}_v3.glb   #   25 IK-verified humanoid + 5 cat 30fps animations (6-Point Anti-Moonwalk validated)
│   ├── campus_studio/                      # 39 RGBA 4-layer face sprites, VFX sprites, actions_lib.blend
│   ├── sfx_library/                        # 97 curated 48 kHz real WAV SFX + manifest.json
│   ├── voices/                             # Bundled multi-mood VoiceStudio profiles (.voice + ref WAVs)
│   └── branding/                           # @longme179 channel PFPs & assets
├── models/
│   ├── itt_gptsovits/prompts/              # 5 clean English Leo reference WAV prompts (weights in GitHub Release v3.3-models)
│   └── rotoichoi_vieneu_lora/              # Portable 48 kHz Vietnamese VieNeu-TTS v3 Turbo LoRA adapter + gold ref
├── packages/
│   ├── engine/src/three_studio/            # <ThreeCampusStudio /> WebGL2 AgX + pbrLibraryV4 + CampusSetDressing3D + N8AO/VFX engine
│   └── pipeline/src/vf_pipeline/           # Python CLI (`vf`), guardrails, three_forge (PBR/set-dressing/IK/GLB/visemes), voice
├── tools/
│   ├── bin/                                # render-three-studio, vf-guard, vi-speak, vs-speak, rea-video, blender-mcp-gui, blender-rtx, soundcraft-cli
│   ├── blender_mcp/addon.py                # Official ahujasid/blender-mcp Blender 5.2 addon
│   └── itt_voice_training/                 # GPT-SoVITS v2 training & batch GPU inference scripts
├── templates/                              # Clean starter specs for cat1..cat6 (including cat6_studio_v3)
└── scripts/bootstrap.sh                    # One-command fresh-machine + Antigravity restorer
```

---

## Fresh Machine + Antigravity Setup (3 Commands)

1. **Prerequisites:** Linux `x86_64` (NVIDIA GPU recommended), Node.js `20+`, Python `3.11+`, `uv`, `ffmpeg`, `git`.
2. **Clone & Bootstrap Everything:**
   ```bash
   git clone https://github.com/longme179/video-factory.git
   cd video-factory
   ./scripts/bootstrap.sh --gptsovits
   ```
   This installs Node/Python packages, Kokoro ONNX, portable **Blender 5.2.6 LTS**, auto-enables **BlenderMCP** in Blender 5.2 & registers `"blender"` (`uvx mcp-for-blender`) in `~/.gemini/config/mcp_config.json`, downloads **SoundCraft CLI**, clones **HCMUE-in-3D**, hardlinks `packages/engine/public/three_studio/`, downloads **Leo's fine-tuned GPT-SoVITS v2 weights** from GitHub Release `v3.3-models`, and links `.agents/skills/`.
3. **Open in Antigravity & Verify Render (V4.0):**
   ```bash
   tools/bin/render-three-studio packages/engine/src/active-three-timeline.json /tmp/test_v4.mp4 --preset cinema_v4_tactile --qa
   ```
   *(Optional live 3D sculpting: run `tools/bin/blender-mcp-gui`, press `N` → **BlenderMCP** → **Connect**.)*
