# VF Studio — Video Factory Studio (`@longme179`, V3.3 Turnkey Repo)

> **Start here:** Read the unified **[VF Studio Master Production Bible](docs/VF_STUDIO_MASTER_BIBLE.md)** for all 10 locked visual, animation, audio, and storytelling laws.

A Linux-native, audio-first vertical short-form video production studio (`1080×1920`, `30/60fps`, EBU R128 mastered) powered by **Three.js + Remotion Hardware WebGL2 (RTX `--gl=angle-egl`) + Blender 5.2 LTS & BlenderMCP Asset Forge + GPT-SoVITS v2 / Kokoro / Whisper + SoundCraft CLI**.

Clone this repository on any fresh Linux machine, run `./scripts/bootstrap.sh`, open the folder in **Antigravity**, and every skill, rule, production bible, 3D campus/cast/animation library, 97 real WAV SFX library, and render CLI is immediately ready.

---

## 6 Supported Video Categories

| Category | Engine | Style & Audio Spec | Render Command |
| :--- | :--- | :--- | :--- |
| **1. `narrative`** | Remotion 2D Editorial + Python DSP | 6-beat DreadLore vector storytelling (`60fps`, `-9.8 LUFS`) | `vf build-audio <dir>` → `vf render <dir>` |
| **2. `lab-sim`** | Remotion Analog Oscilloscope + Physics DSP | Zero-VO acoustic/physics lab (`60fps`, `-11.0 LUFS`, `0.000ms` drift) | `vf build-lab <dir>` → `vf render <dir>` |
| **3. `wealth-machine`** | Remotion Swiss Vault + Coin Physics | High-RPM finance shorts (`>62s`, `60fps`, `-10.5 LUFS`) | `vf build-wealth <dir>` → `vf render <dir>` |
| **4. `blocky-3d`** | Blender 5.2 RTX + Native Roblox Engines | *"In This Town..."* R6/R15 shorts (`30fps`, `-10.0 LUFS`) | `tools/bin/town-story` / `roblox-director` / `roblox-reels-build` |
| **5. Studio V2 (EEVEE)** | Blender 5.2 EEVEE Filmic AgX + SoundCraft | Reference offline 3D *"In This School..."* (`24fps`, `-11.5 LUFS`) | `tools/bin/blender-rtx -b --python ...` |
| **6. Studio V3.3 (DEFAULT!)** | **Blender MCP Asset Forge + Three.js Remotion 30fps** | **~14× faster (~3 min/80s ep!)**, 100% uncut `campus_full.glb`, Analytical 2-Bone Leg IK (18 actions), 4-Layer Lip-Sync Face Rig, AgX + 35mm Film Grain + Pro 3D/2D VFX | **`tools/bin/render-three-studio <timeline.json> <out.mp4> 4 18`** |

---

## Everything Bundled in This Repo (Ready Out of the Box)

```text
video-factory/
├── .agents/
│   ├── rules/studio-v3.md              # Always-on Antigravity Studio V3.3 workspace rules
│   └── skills/video-factory/SKILL.md   # Full authoring & production skill (+ bootstrapped Roblox skills)
├── docs/                               # Complete Production Bibles & Viral Databases
│   ├── STUDIO_V3_THREEJS_BLENDERMCP.md # Studio V3.3 Three.js + BlenderMCP + Analytical Leg IK Bible
│   ├── GOLDEN_STANDARD_STUDIO_V2.md    # Filmic AgX, 4-Layer Face Rig, Voice Contract & 180° Directing
│   ├── MOTION_CAMERA_VFX_BIBLE.md      # Frame-accurate action timing, camera grammar & VFX recipes
│   ├── MOTION_PATTERNS.json            # Machine-readable motion/camera pattern presets
│   ├── TIKTOK_STORYTELLING_FRAMEWORK.md# Measured viral retention architecture & pacing laws
│   └── VIRAL_SCRIPT_DATABASE.json      # Structured viral hook/twist database
├── assets/
│   ├── three_studio/                   # Studio V3.3 Draco GLBs:
│   │   ├── stages/campus_full.glb      #   100% uncut HCMUE campus (2.7 MB, all 1,852 meshes batched)
│   │   ├── cast/*.glb                  #   6 ball-jointed R15 Vinyl-Pixar T-Pose cast (Leo..Milo)
│   │   ├── props/*.glb                 #   10 reusable Draco 3D props
│   │   └── actions_{humanoid,cat}_v3.glb # 18 IK-verified 30fps humanoid + 4 cat animations
│   ├── campus_studio/                  # 39 RGBA 4-layer face sprites, VFX sprites, actions_lib.blend
│   ├── sfx_library/                    # 97 curated 48 kHz real WAV SFX + manifest.json
│   ├── voices/                         # Bundled multi-mood VoiceStudio profiles (.voice + ref WAVs)
│   └── branding/                       # @longme179 channel PFPs & assets
├── models/itt_gptsovits/prompts/       # 5 clean Leo reference WAV prompts (weights in GitHub Release v3.3-models)
├── packages/
│   ├── engine/src/three_studio/        # Declarative <ThreeCampusStudio /> WebGL2 AgX + Grain + VFX engine
│   └── pipeline/src/vf_pipeline/       # Python CLI (`vf`), three_forge (IK/GLB/visemes), campus_studio, voice
├── tools/
│   ├── bin/                            # Turnkey CLI wrappers (render-three-studio, blender-mcp-gui, blender-rtx, soundcraft-cli, ...)
│   ├── blender_mcp/addon.py            # Official ahujasid/blender-mcp Blender 5.2 addon
│   └── itt_voice_training/             # GPT-SoVITS v2 training & batch GPU inference scripts
├── templates/                          # Clean starter specs for cat1..cat6 (including cat6_studio_v3)
└── scripts/bootstrap.sh                # One-command fresh-machine + Antigravity restorer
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
3. **Open in Antigravity & Verify Render:**
   ```bash
   tools/bin/render-three-studio packages/engine/src/active-three-timeline.json /tmp/test_v3.mp4 4 18
   ```
   *(Optional live 3D sculpting: run `tools/bin/blender-mcp-gui`, press `N` → **BlenderMCP** → **Connect**.)*
