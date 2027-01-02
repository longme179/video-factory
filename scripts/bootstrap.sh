#!/usr/bin/env bash
# ==============================================================================
# video-factory Turnkey Bootstrap Script (Linux x86_64 + NVIDIA GPU + Antigravity)
# Reconstructs EVERY heavy local dependency excluded from Git so cloning this
# repo + installing Antigravity gives a 100% complete Studio V3.3 workstation:
#   1. Node.js workspace packages (Remotion 4 + @remotion/three + Three.js + postprocessing)
#   2. Python 3.11 venv (packages/pipeline/.venv) + audio/Whisper/DSP deps
#   3. Kokoro-82M ONNX offline TTS models (~338 MB) + ~/.cache/kokoro symlinks
#   4. Official Portable Blender 5.2.6 LTS (native AgX + RTX CUDA/OptiX)
#   5. Official Blender Lab MCP extension check (`https://www.blender.org/lab/mcp-server/`)
#      + Antigravity official `blender` plugin (`blender_blender`)
#   6. `storytold/soundcraft` CLI (real WAV mixing engine) + `longme179/HCMUE-in-3D`
#   7. Remotion public/ hardlink staging for `assets/three_studio/` + Draco WASM
#   8. Verified Roblox Blender rigs + 4 Linux-native Roblox story engines + `.agents/skills/`
#   9. Optional `--gptsovits`: clones GPT-SoVITS v2 & pulls Leo's fine-tuned voice
#      weights (`itt_v2-e18.ckpt` + `itt_v2_e12_s216.pth`) from GitHub Release `v3.3-models`!
#  10. Optional VoiceStudio AppImage + auto-import of bundled `assets/voices/*.voice`
#
# Usage:
#   ./scripts/bootstrap.sh               # Full Studio V3.3 setup
#   ./scripts/bootstrap.sh --gptsovits   # Also install GPT-SoVITS v2 + Leo ITT voice weights
#   ./scripts/bootstrap.sh --voices      # Import bundled .voice profiles into VoiceStudio only
#   ./scripts/bootstrap.sh --mcp         # Check official Blender Lab MCP extension & Antigravity plugin only
# ==============================================================================
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BLENDER_VER="5.2.6"
BLENDER_URL="https://download.blender.org/release/Blender5.2/blender-${BLENDER_VER}-linux-x64.tar.xz"
SOUNDCRAFT_VER="v0.21.0"
VOICE_RELEASE_BASE="https://github.com/longme179/video-factory/releases/download/v3.3-models"
EDGERUNNERS_RELEASE_BASE="https://github.com/longme179/video-factory/releases/download/edgerunners-voices-v1"

DO_GPTSOVITS=0
DO_EDGERUNNERS=0
for arg in "$@"; do
  case "$arg" in
    --gptsovits) DO_GPTSOVITS=1; DO_EDGERUNNERS=1 ;;
    --edgerunners) DO_EDGERUNNERS=1 ;;
  esac
done

clone_if_missing() {
  local url="$1" dst="$2"
  if [ ! -d "$dst" ]; then
    git clone --depth 1 "$url" "$dst"
  fi
}

setup_blender_mcp() {
  echo "==> Checking official Blender Lab MCP (https://www.blender.org/lab/mcp-server/)..."
  local ext_dir="$HOME/.config/blender/5.2/extensions/user_default/mcp"
  if [ -d "$ext_dir" ]; then
    echo "    [OK] Official Blender Lab MCP extension found at $ext_dir"
  else
    echo "    [TODO] Install the official Blender Lab MCP extension in Blender 5.2 from https://www.blender.org/lab/mcp-server/ (and enable 'Allow Online Access' + Auto Start)."
  fi
  if [ -d "$HOME/.gemini/config/plugins/blender" ]; then
    echo "    [OK] Official Antigravity 'blender' plugin installed (enable on-demand when sculpting)."
  else
    echo "    [TODO] Install the official 'Blender' plugin from Antigravity Marketplace (antigravity-plugins-official/plugin/blender)."
  fi
}

setup_gptsovits_leo() {
  echo "==> Installing GPT-SoVITS v2 & Leo fine-tuned ITT voice weights..."
  mkdir -p "$REPO_ROOT/models/itt_gptsovits/GPT_weights_v2" "$REPO_ROOT/models/itt_gptsovits/SoVITS_weights_v2"
  clone_if_missing "https://github.com/RVC-Boss/GPT-SoVITS.git" "$REPO_ROOT/tools/GPT-SoVITS"

  local gpt_ckpt="$REPO_ROOT/models/itt_gptsovits/GPT_weights_v2/itt_v2-e18.ckpt"
  local sov_pth="$REPO_ROOT/models/itt_gptsovits/SoVITS_weights_v2/itt_v2_e12_s216.pth"
  if [ ! -f "$gpt_ckpt" ]; then
    echo "    Downloading Leo GPT-SoVITS GPT weight (itt_v2-e18.ckpt)..."
    curl -fL -o "$gpt_ckpt" "$VOICE_RELEASE_BASE/itt_v2-e18.ckpt" || echo "    [WARN] Release asset not found; train locally via tools/itt_voice_training/train_itt_gptsovits.py"
  fi
  if [ ! -f "$sov_pth" ]; then
    echo "    Downloading Leo GPT-SoVITS SoVITS weight (itt_v2_e12_s216.pth)..."
    curl -fL -o "$sov_pth" "$VOICE_RELEASE_BASE/itt_v2_e12_s216.pth" || echo "    [WARN] Release asset not found; train locally via tools/itt_voice_training/train_itt_gptsovits.py"
  fi
}

setup_gptsovits_edgerunners() {
  echo "==> Downloading David Martinez & Lucy fine-tuned GPT-SoVITS v2 voice weights..."
  clone_if_missing "https://github.com/RVC-Boss/GPT-SoVITS.git" "$REPO_ROOT/tools/GPT-SoVITS"
  for spec in \
    "david GPT_weights_v2 david_v2-e15.ckpt" \
    "david SoVITS_weights_v2 david_v2_e12_s252.pth" \
    "lucy GPT_weights_v2 lucy_v2-e15.ckpt" \
    "lucy SoVITS_weights_v2 lucy_v2_e12_s252.pth"; do
    set -- $spec
    local ch="$1" sub="$2" fname="$3"
    local dst="$REPO_ROOT/models/edgerunners_voices/$ch/$sub/$fname"
    mkdir -p "$(dirname "$dst")"
    if [ ! -f "$dst" ]; then
      echo "    Downloading $ch/$fname..."
      curl -fL -o "$dst" "$EDGERUNNERS_RELEASE_BASE/$fname" || echo "    [WARN] Failed to download $fname from $EDGERUNNERS_RELEASE_BASE"
    fi
  done
}

import_voices() {
  local vs_bin="$REPO_ROOT/tools/voicestudio/VoiceStudio"
  if [ ! -x "$vs_bin" ]; then
    echo "[SKIP] VoiceStudio not installed at $vs_bin yet (optional; Studio V3 uses GPT-SoVITS + Kokoro)."
    return 0
  fi
  echo "==> Importing bundled VoiceStudio voice profiles from assets/voices/..."
  for vf in "$REPO_ROOT"/assets/voices/*/*.voice; do
    [ -f "$vf" ] || continue
    "$vs_bin" voices import "$vf" || echo "    [WARN] Failed to import $(basename "$vf")"
  done
}

if [ "${1:-}" = "--voices" ]; then
  import_voices
  exit 0
elif [ "${1:-}" = "--mcp" ]; then
  setup_blender_mcp
  exit 0
elif [ "${1:-}" = "--edgerunners" ]; then
  setup_gptsovits_edgerunners
  exit 0
fi

echo "==> [1/9] Ensuring executable wrappers in tools/bin/..."
chmod +x "$REPO_ROOT"/tools/bin/*

echo "==> [2/9] Installing Node.js workspace dependencies..."
(cd "$REPO_ROOT" && npm install)

echo "==> [3/9] Setting up Python pipeline virtualenv (packages/pipeline/.venv)..."
if [ ! -d "$REPO_ROOT/packages/pipeline/.venv" ]; then
  uv venv --python 3.11 "$REPO_ROOT/packages/pipeline/.venv"
fi
uv pip install --python "$REPO_ROOT/packages/pipeline/.venv/bin/python" -e "$REPO_ROOT/packages/pipeline"
uv pip install --python "$REPO_ROOT/packages/pipeline/.venv/bin/python" \
  openpyxl opencv-python-headless edge-tts pocketsphinx pillow numpy

echo "==> [4/9] Fetching Kokoro-82M ONNX offline voice models..."
mkdir -p "$REPO_ROOT/models/kokoro" "$HOME/.cache/kokoro"
if [ ! -f "$REPO_ROOT/models/kokoro/kokoro-v1.0.onnx" ]; then
  curl -fL -o "$REPO_ROOT/models/kokoro/kokoro-v1.0.onnx" \
    "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
fi
if [ ! -f "$REPO_ROOT/models/kokoro/voices-v1.0.bin" ]; then
  curl -fL -o "$REPO_ROOT/models/kokoro/voices-v1.0.bin" \
    "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"
fi
ln -sfn "$REPO_ROOT/models/kokoro/kokoro-v1.0.onnx" "$HOME/.cache/kokoro/kokoro-v1.0.onnx"
ln -sfn "$REPO_ROOT/models/kokoro/voices-v1.0.bin" "$HOME/.cache/kokoro/voices-v1.0.bin"

echo "==> [5/9] Installing Official Portable Blender ${BLENDER_VER} LTS (RTX CUDA/OptiX)..."
if [ ! -x "$REPO_ROOT/tools/blender/blender" ]; then
  mkdir -p "$REPO_ROOT/tools/blender"
  tmp_tar="/tmp/blender-${BLENDER_VER}-linux-x64.tar.xz"
  curl -fL -o "$tmp_tar" "$BLENDER_URL"
  tar -xf "$tmp_tar" -C "$REPO_ROOT/tools/blender"
  rm -f "$tmp_tar"
  ln -sfn "blender-${BLENDER_VER}-linux-x64/blender" "$REPO_ROOT/tools/blender/blender"
fi

echo "==> [6/9] Setting up BlenderMCP & Antigravity MCP config..."
setup_blender_mcp

echo "==> [7/9] Fetching HCMUE-in-3D source map, SoundCraft CLI & staging Three.js Studio V3 assets..."
mkdir -p "$REPO_ROOT/tools/worlds" "$REPO_ROOT/tools/soundcraft"
clone_if_missing "https://github.com/longme179/HCMUE-in-3D.git" "$REPO_ROOT/tools/worlds/HCMUE-in-3D"

if [ ! -x "$REPO_ROOT/tools/soundcraft/soundcraft-cli" ]; then
  echo "    Fetching storytold/soundcraft ${SOUNDCRAFT_VER} Linux CLI..."
  sc_url=$(curl -s "https://api.github.com/repos/storytold/soundcraft/releases/tags/${SOUNDCRAFT_VER}" | \
    python3 -c 'import sys,json; d=json.load(sys.stdin); print(next((a["browser_download_url"] for a in d.get("assets",[]) if "linux" in a["name"].lower() and "x86_64" in a["name"].lower() and a["name"].endswith(".tar.gz")), ""))' 2>/dev/null || true)
  if [ -n "$sc_url" ]; then
    curl -fL -o /tmp/soundcraft.tar.gz "$sc_url"
    tar -xzf /tmp/soundcraft.tar.gz -C "$REPO_ROOT/tools/soundcraft" --strip-components=1 2>/dev/null || tar -xzf /tmp/soundcraft.tar.gz -C "$REPO_ROOT/tools/soundcraft"
    rm -f /tmp/soundcraft.tar.gz
    chmod +x "$REPO_ROOT/tools/soundcraft/soundcraft-cli" 2>/dev/null || true
  else
    echo "    [WARN] Download SoundCraft Linux binary from https://github.com/storytold/soundcraft/releases into tools/soundcraft/"
  fi
fi

# VF Studio V4.1: ntsc-rs v0.9.7 Linux CLI for authentic physical VHS/CRT analog horror grading
if [ ! -x "$REPO_ROOT/tools/ntsc-rs/ntsc-rs-linux-standalone/ntsc-rs-cli" ]; then
  echo "    Fetching ntsc-rs v0.9.7 Linux standalone CLI..."
  mkdir -p "$REPO_ROOT/tools/ntsc-rs"
  if curl -fL -o /tmp/ntsc-rs-v0.9.7.zip "https://github.com/ntsc-rs/ntsc-rs/releases/download/v0.9.7/ntsc-rs-linux-standalone.zip"; then
    unzip -o /tmp/ntsc-rs-v0.9.7.zip -d "$REPO_ROOT/tools/ntsc-rs" >/dev/null
    rm -f /tmp/ntsc-rs-v0.9.7.zip
    chmod +x "$REPO_ROOT/tools/ntsc-rs/ntsc-rs-linux-standalone/ntsc-rs-cli" "$REPO_ROOT/tools/ntsc-rs/ntsc-rs-linux-standalone/ntsc-rs-standalone"
    ln -sfn "../ntsc-rs/ntsc-rs-linux-standalone/ntsc-rs-cli" "$REPO_ROOT/tools/bin/ntsc-rs-cli"
  else
    echo "    [WARN] Could not download ntsc-rs v0.9.7 (vhs-grade will fall back to FFmpeg analog filtergraph)."
  fi
fi

# Zero-copy hardlink staging for Three.js Remotion Engine (Remotion blocks external symlinks)
PUB_STUDIO="$REPO_ROOT/packages/engine/public/three_studio"
PUB_DRACO="$REPO_ROOT/packages/engine/public/draco"
mkdir -p "$PUB_STUDIO/face_layers" "$PUB_STUDIO/vfx_sprites" "$PUB_DRACO"
cp -alf "$REPO_ROOT/assets/three_studio/"* "$PUB_STUDIO/" 2>/dev/null || true
cp -alf "$REPO_ROOT/assets/campus_studio/face_layers/"* "$PUB_STUDIO/face_layers/" 2>/dev/null || true
cp -alf "$REPO_ROOT/assets/campus_studio/vfx_sprites/"* "$PUB_STUDIO/vfx_sprites/" 2>/dev/null || true
if [ -d "$REPO_ROOT/node_modules/three/examples/jsm/libs/draco/gltf" ]; then
  cp -f "$REPO_ROOT/node_modules/three/examples/jsm/libs/draco/gltf/"* "$PUB_DRACO/"
fi

echo "==> [8/9] Fetching verified Roblox Blender rigs, 4 Linux-native engines & linking .agents/skills/..."
mkdir -p "$REPO_ROOT/tools/roblox_blender" "$REPO_ROOT/tools/roblox_native"
clone_if_missing "https://github.com/Gl2imm/RBX_Toolbox.git" "$REPO_ROOT/tools/roblox_blender/RBX_Toolbox"
clone_if_missing "https://github.com/dillydog580/animate-roblox-characters.git" "$REPO_ROOT/tools/roblox_blender/animate-roblox-characters"
clone_if_missing "https://github.com/Roblox/avatar.git" "$REPO_ROOT/tools/roblox_blender/roblox-avatar"
clone_if_missing "https://github.com/Cautioned/Blender-Animations-Plugin.git" "$REPO_ROOT/tools/roblox_blender/Blender-Animations-Plugin"
clone_if_missing "https://github.com/CocajolaOffical/town-story-engine.git" "$REPO_ROOT/tools/roblox_native/town-story-engine"
clone_if_missing "https://github.com/yuzhang-zhong/roblox-style-video.git" "$REPO_ROOT/tools/roblox_native/roblox-style-video"
clone_if_missing "https://github.com/playlikemen/roblox-reels-skill.git" "$REPO_ROOT/tools/roblox_native/roblox-reels-skill"
clone_if_missing "https://github.com/laSenu/roblox-in-this-town.git" "$REPO_ROOT/tools/roblox_native/roblox-in-this-town-spec"

mkdir -p "$REPO_ROOT/.agents/skills"
ln -sfn "../../tools/roblox_native/roblox-in-this-town-spec" "$REPO_ROOT/.agents/skills/roblox-in-this-town"
ln -sfn "../../tools/roblox_native/roblox-style-video/skills/roblox-style-video" "$REPO_ROOT/.agents/skills/roblox-style-video"
ln -sfn "../../tools/roblox_native/roblox-reels-skill/skills/roblox-reels" "$REPO_ROOT/.agents/skills/roblox-reels"

echo "==> [9/9] Checking GPT-SoVITS Leo / Edgerunners voices & optional VoiceStudio..."
if [ "$DO_GPTSOVITS" -eq 1 ]; then
  setup_gptsovits_leo
  setup_gptsovits_edgerunners
else
  echo "    [TIP] Run './scripts/bootstrap.sh --gptsovits' to install GPT-SoVITS v2 + Leo/David/Lucy voice checkpoints."
fi
import_voices

echo ""
echo "=============================================================================="
echo " Studio V3.3 Bootstrap Complete! Ready for Antigravity!"
echo "   Render V3.3:  tools/bin/render-three-studio packages/engine/src/active-three-timeline.json out.mp4 4 18"
echo "   Blender MCP:  tools/bin/blender-mcp-gui"
echo "   SoundCraft:   tools/bin/soundcraft-cli --version"
echo "   Pipeline CLI: packages/pipeline/.venv/bin/vf --help"
echo "=============================================================================="
