# Video Factory Toolkit (`@longme179`)

A Linux-native, audio-first vertical short-form video production toolkit (`1080×1920`, `30/60fps`, EBU R128 mastered) built on **Python DSP + Remotion + Blender 5.2 LTS (NVIDIA RTX) + VoiceStudio / Kokoro / Whisper**.

---

## 4 Supported Video Categories

| Category | Engine | Style & Audio Spec | CLI Commands |
| :--- | :--- | :--- | :--- |
| **1. `narrative`** | Remotion 2D Editorial + Python MIDI/SFX | 6-beat DreadLore-style vector storytelling (`60fps`, `-9.8 LUFS`, `bm_george`) | `vf build-audio <dir>` → `vf render <dir>` |
| **2. `lab-sim`** | Remotion Analog Oscilloscope + 3-Layer Physics DSP | Zero-VO acoustic/physics experiments (`60fps`, `-11.0 LUFS`, `0.000ms` drift) | `vf build-lab <dir>` → `vf render <dir>` |
| **3. `wealth-machine`** | Remotion Obsidian Swiss Vault + Coin Physics | High-RPM finance shorts (`>62s` CRP-ready, `60fps`, `-10.5 LUFS`) + Bio Digital Product | `vf build-wealth <dir>` → `vf render <dir>` |
| **4. `blocky-3d` / Roblox** | Blender 5.2.6 LTS RTX + Remotion + Native Roblox Suite | *"In This Town..."* vertical Roblox R6/R15 animation (`30fps`, `-10.0 LUFS`) | `vf build-blocky3d-audio <dir>` → `tools/bin/blender-rtx ...` → `vf render <dir>` |

---

## Repository Structure

```text
video-factory/
├── packages/
│   ├── pipeline/          # Python CLI (`vf`), TTS providers (VoiceStudio/Kokoro/Edge), Whisper, DSP, Blender 3D scripts
│   ├── engine/            # Remotion compositions (EpisodeVideo, LabSimVideo, WealthMachineVideo, Blocky3DVideo, PFPs)
│   └── schema/            # Shared TypeScript timeline schemas
├── assets/
│   ├── voices/            # Reusable VoiceStudio multi-mood profiles (InThisTown_Viral, Hype, Punchline: .voice + ref.wav/txt)
│   ├── blocky3d_textures/ # Reusable 2D Roblox face decals, $1 bill, retro LCD textures
│   ├── branding/          # Channel PFP assets (@longme179)
│   ├── audio/             # Common SFX / BGM library
│   └── fonts/             # Local typography assets
├── templates/             # Clean starter specs for all 4 categories (cat1..cat4)
├── episodes/              # Lightweight reference specs & scripts only (all MP4/build outputs gitignored)
├── products/              # Companion bio digital product toolkit (Wealth Machine Simulator Pro)
├── tools/
│   └── bin/               # Portable Linux launchers (blender-rtx, town-story, roblox-director, roblox-reels-build, vs-speak)
├── scripts/
│   └── bootstrap.sh       # One-command setup on any fresh Linux machine (restores Blender, Kokoro, Roblox repos, voices)
├── docs/                  # Architecture & design specifications
└── .agents/skills/        # AI coding agent skills (video-factory + bootstrapped Roblox craft skills)
```

---

## Fresh Machine Setup (Linux)

1. **Prerequisites:** Node.js `20+`, Python `3.11+`, `uv`, `ffmpeg`, `git`.
2. **Run bootstrap:**
   ```bash
   ./scripts/bootstrap.sh
   ```
   This installs npm/Python dependencies, downloads Kokoro ONNX (`models/kokoro/`), installs portable **Blender 5.2.6 LTS** (`tools/blender/`), fetches verified Roblox Blender rigs + 4 Linux-native Roblox story engines (`town-story-engine`, `roblox-style-video`, `roblox-reels-skill`, `laSenu/roblox-in-this-town`), and wires relative `.agents/skills/` links.
3. **Restore bundled VoiceStudio voices (`InThisTown_Viral`, `InThisTown_Hype`, `InThisTown_Punchline`):**
   - Place the Linux `VoiceStudio` AppImage at `tools/voicestudio/VoiceStudio`, run it once to complete GUI model setup (e.g. `k2-fsa/OmniVoice`), then run:
   ```bash
   ./scripts/bootstrap.sh --voices
   ```

---

## Quick Usage

### Speak with Saved Cloned Voices
```bash
tools/bin/vs-speak out.wav "In this town, every price tag floats above your head." InThisTown_Viral 1.04
tools/bin/vs-speak hype.wav "Check his pockets, Sheriff!" InThisTown_Hype 1.04
tools/bin/vs-speak twist.wav "Nice try, boss." InThisTown_Punchline 1.00
```

### Start a New Episode from Templates
```bash
cp -r templates/cat4_blocky3d episodes/itt03_my_story
packages/pipeline/.venv/bin/vf build-blocky3d-audio episodes/itt03_my_story
packages/pipeline/.venv/bin/vf render episodes/itt03_my_story --concurrency 6
```

### Native Linux Roblox Story Engines
```bash
tools/bin/town-story cast                        # 33 bundled real Roblox avatars + Blender RTX spring engine
tools/bin/roblox-director director.mjs --help    # Node.js + FFmpeg director, 41 faces, 55 chars, story_arc.svg
tools/bin/roblox-reels-build                     # Three.js + Remotion toon 3D pipeline (hardware ANGLE GL)
```
