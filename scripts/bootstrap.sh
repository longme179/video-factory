#!/usr/bin/env bash
# ==============================================================================
# video-factory Bootstrap Script (Linux x86_64 + NVIDIA GPU)
# Reconstructs all heavy local dependencies excluded from Git:
#   1. Node.js workspace packages (Remotion engine & schema)
#   2. Python 3.11 venv (packages/pipeline/.venv) + audio/alignment/Roblox deps
#   3. Kokoro-82M ONNX offline TTS models (~338 MB) + ~/.cache/kokoro symlinks
#   4. Official Portable Blender 5.2.6 LTS (native AgX + RTX CUDA/OptiX)
#   5. Verified Roblox Blender rigs + 4 Linux-native Roblox story engines
#   6. Relative .agents/skills/ symlinks for Antigravity / Claude Code
#   7. Optional VoiceStudio AppImage + auto-import of bundled assets/voices/*.voice
#
# Usage:
#   ./scripts/bootstrap.sh             # full setup
#   ./scripts/bootstrap.sh --voices    # import bundled .voice profiles into running VoiceStudio only
# ==============================================================================
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BLENDER_VER="5.2.6"
BLENDER_URL="https://download.blender.org/release/Blender5.2/blender-${BLENDER_VER}-linux-x64.tar.xz"

import_voices() {
  local vs_bin="$REPO_ROOT/tools/voicestudio/VoiceStudio"
  if [ ! -x "$vs_bin" ]; then
    echo "[SKIP] VoiceStudio not installed at $vs_bin yet."
    echo "       Download latest Linux AppImage from https://github.com/debpalash/VoiceStudio/releases"
    echo "       Save to tools/voicestudio/VoiceStudio, chmod +x, complete first-run GUI setup, then run:"
    echo "       ./scripts/bootstrap.sh --voices"
    return 0
  fi
  echo "==> Importing bundled VoiceStudio voice profiles from assets/voices/..."
  for vf in "$REPO_ROOT"/assets/voices/*/*.voice; do
    [ -f "$vf" ] || continue
    echo "    importing $(basename "$vf")..."
    "$vs_bin" voices import "$vf" || echo "    [WARN] Failed to import $vf (ensure VoiceStudio setup is complete)"
  done
  "$vs_bin" voices list || true
}

if [ "${1:-}" = "--voices" ]; then
  import_voices
  exit 0
fi

echo "==> [1/7] Ensuring executable wrappers in tools/bin/..."
chmod +x "$REPO_ROOT"/tools/bin/*

echo "==> [2/7] Installing Node.js workspace dependencies..."
(cd "$REPO_ROOT" && npm install)

echo "==> [3/7] Setting up Python pipeline virtualenv (packages/pipeline/.venv)..."
if [ ! -d "$REPO_ROOT/packages/pipeline/.venv" ]; then
  uv venv --python 3.11 "$REPO_ROOT/packages/pipeline/.venv"
fi
uv pip install --python "$REPO_ROOT/packages/pipeline/.venv/bin/python" -e "$REPO_ROOT/packages/pipeline"
uv pip install --python "$REPO_ROOT/packages/pipeline/.venv/bin/python" \
  openpyxl opencv-python-headless edge-tts pocketsphinx

echo "==> [4/7] Fetching Kokoro-82M ONNX offline voice models..."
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

echo "==> [5/7] Installing Official Portable Blender ${BLENDER_VER} LTS (RTX CUDA/OptiX)..."
if [ ! -x "$REPO_ROOT/tools/blender/blender" ]; then
  mkdir -p "$REPO_ROOT/tools/blender"
  tmp_tar="/tmp/blender-${BLENDER_VER}-linux-x64.tar.xz"
  curl -fL -o "$tmp_tar" "$BLENDER_URL"
  tar -xf "$tmp_tar" -C "$REPO_ROOT/tools/blender"
  rm -f "$tmp_tar"
  ln -sfn "blender-${BLENDER_VER}-linux-x64/blender" "$REPO_ROOT/tools/blender/blender"
fi

echo "==> [6/7] Fetching verified Roblox Blender rigs & Linux-native story engines..."
mkdir -p "$REPO_ROOT/tools/roblox_blender" "$REPO_ROOT/tools/roblox_native"

clone_if_missing() {
  local url="$1" dst="$2"
  if [ ! -d "$dst" ]; then
    git clone --depth 1 "$url" "$dst"
  fi
}

# Verified Roblox Blender Rigs
clone_if_missing "https://github.com/Gl2imm/RBX_Toolbox.git" "$REPO_ROOT/tools/roblox_blender/RBX_Toolbox"
clone_if_missing "https://github.com/dillydog580/animate-roblox-characters.git" "$REPO_ROOT/tools/roblox_blender/animate-roblox-characters"
clone_if_missing "https://github.com/Roblox/avatar.git" "$REPO_ROOT/tools/roblox_blender/roblox-avatar"
clone_if_missing "https://github.com/Cautioned/Blender-Animations-Plugin.git" "$REPO_ROOT/tools/roblox_blender/Blender-Animations-Plugin"

# Fetch SHA-256 verified Aeresei R6 IK+FK V2.22 rig
if [ -f "$REPO_ROOT/tools/roblox_blender/animate-roblox-characters/animate-roblox-characters/scripts/fetch_assets.py" ]; then
  "$REPO_ROOT/packages/pipeline/.venv/bin/python" \
    "$REPO_ROOT/tools/roblox_blender/animate-roblox-characters/animate-roblox-characters/scripts/fetch_assets.py" \
    --component r6-ik-fk-v222 || true
fi

# 4 Linux-Native Roblox Story Engines
clone_if_missing "https://github.com/CocajolaOffical/town-story-engine.git" "$REPO_ROOT/tools/roblox_native/town-story-engine"
clone_if_missing "https://github.com/yuzhang-zhong/roblox-style-video.git" "$REPO_ROOT/tools/roblox_native/roblox-style-video"
clone_if_missing "https://github.com/playlikemen/roblox-reels-skill.git" "$REPO_ROOT/tools/roblox_native/roblox-reels-skill"
clone_if_missing "https://github.com/laSenu/roblox-in-this-town.git" "$REPO_ROOT/tools/roblox_native/roblox-in-this-town-spec"

# Configure town-story-engine for local RTX Blender + offline Kokoro
cat > "$REPO_ROOT/tools/roblox_native/town-story-engine/settings.json" <<EOF
{
  "voice": {
    "provider": "kokoro",
    "speed": 1.18,
    "edge_voice": "en-US-AndrewNeural",
    "kokoro_voice": "am_puck",
    "elevenlabs_voice": "TX3LPaxmHKxFdv7VOQHJ"
  },
  "blender": "$REPO_ROOT/tools/bin/blender-rtx",
  "render_jobs": 2
}
EOF

# Link Agent Skills using portable relative symlinks
mkdir -p "$REPO_ROOT/.agents/skills"
ln -sfn "../../tools/roblox_native/roblox-in-this-town-spec" "$REPO_ROOT/.agents/skills/roblox-in-this-town"
ln -sfn "../../tools/roblox_native/roblox-style-video/skills/roblox-style-video" "$REPO_ROOT/.agents/skills/roblox-style-video"
ln -sfn "../../tools/roblox_native/roblox-reels-skill/skills/roblox-reels" "$REPO_ROOT/.agents/skills/roblox-reels"

echo "==> [7/7] Checking VoiceStudio & importing bundled voices..."
import_voices

echo ""
echo "Bootstrap complete! Quick verification:"
echo "  Blender RTX:  $REPO_ROOT/tools/bin/blender-rtx --version"
echo "  Pipeline CLI: $REPO_ROOT/packages/pipeline/.venv/bin/vf --help"
echo "  Town Story:   $REPO_ROOT/tools/bin/town-story cast"
