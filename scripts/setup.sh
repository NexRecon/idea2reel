#!/usr/bin/env bash
# One-command install: npm deps, headless Chromium, fonts, voice models, speech-recognition checker.
set -euo pipefail
cd "$(dirname "$0")/.."

need() { command -v "$1" >/dev/null || { echo "missing: $1 ($2)"; exit 1; }; }
need node "Node.js 22 or newer"
need npm "sudo apt install npm"
need ffmpeg "sudo apt install ffmpeg"
need curl "sudo apt install curl"
need bzip2 "sudo apt install bzip2"

npm ci --no-audit --no-fund || npm install --no-audit --no-fund
npx playwright-core install chromium

get() { [ -s "$2" ] || { echo "download $2"; curl -fsSL --retry 3 -o "$2.part" "$1" && mv "$2.part" "$2"; }; }

GF=https://raw.githubusercontent.com/google/fonts/main/ofl
mkdir -p assets/fonts
get "$GF/inter/Inter%5Bopsz,wght%5D.ttf"            assets/fonts/Inter.ttf
get "$GF/instrumentserif/InstrumentSerif-Italic.ttf" assets/fonts/InstrumentSerif-Italic.ttf
get "$GF/cairo/Cairo%5Bslnt,wght%5D.ttf"            assets/fonts/Cairo.ttf
get "$GF/amiri/Amiri-Bold.ttf"                       assets/fonts/Amiri-Bold.ttf
get "$GF/ibmplexmono/IBMPlexMono-Medium.ttf"         assets/fonts/IBMPlexMono-Medium.ttf

TTS=https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models
mkdir -p models
for m in kokoro-int8-en-v0_19 vits-piper-ar_JO-kareem-medium; do
  if [ ! -d "models/$m" ]; then
    get "$TTS/$m.tar.bz2" "models/$m.tar.bz2"
    tar -xjf "models/$m.tar.bz2" -C models && rm "models/$m.tar.bz2"
  fi
done

# Speech recognition is only used by `npm run check` (faster-whisper in its own venv).
if command -v uv >/dev/null; then
  [ -d .venv ] || uv venv -q -p 3.12 .venv
  uv pip install -q -p .venv/bin/python faster-whisper==1.2.1
else
  need python3 "sudo apt install python3-venv"
  [ -d .venv ] || python3 -m venv .venv
  .venv/bin/pip install -q faster-whisper==1.2.1
fi
.venv/bin/python -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8')"

echo "ready. Next: npm run setup:final (Blender), then npm test"
