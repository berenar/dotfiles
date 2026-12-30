#!/bin/bash
# Prepares a work folder for one video: setup.sh <work folder>
set -euo pipefail

work="${1:?Usage: setup.sh <work folder>}"
here="$(cd "$(dirname "$0")" && pwd)"

mkdir -p "$work"
cd "$work"
for file in recorder.cjs compose.cjs timing.cjs sheet.cjs voice.py; do
  cp "$here/$file" .
done
[ -f scenario.cjs ] || cp "$here/scenario.example.cjs" scenario.cjs
[ -f script.json ] || cp "$here/script.example.json" script.json
[ -f video.json ] || cp "$here/video.example.json" video.json

[ -f package.json ] || npm init -y >/dev/null
npm install --no-fund --no-audit playwright ffmpeg-static @napi-rs/canvas
# npm can be set to skip install scripts, and ffmpeg-static downloads ffmpeg in one
[ -x node_modules/ffmpeg-static/ffmpeg ] || node node_modules/ffmpeg-static/install.js
npx playwright install chromium

[ -d .venv ] || uv venv -q --python 3.12 .venv
uv pip install -q --python .venv/bin/python mlx-audio mlx-whisper soundfile
echo "Ready: $work"
