#!/usr/bin/env bash
# Optional: Blender Cycles as a Python module, only needed for `--final` renders (about 1 GB, GPU recommended).
set -euo pipefail
cd "$(dirname "$0")/.."
PKGS="bpy==5.2.6 numpy pillow shapely"
IDX="--extra-index-url https://download.blender.org/pypi/"
if command -v uv >/dev/null; then
  [ -d .venv-bpy ] || uv venv -q -p 3.13 .venv-bpy
  uv pip install -q -p .venv-bpy/bin/python $PKGS $IDX
elif command -v python3.13 >/dev/null; then
  [ -d .venv-bpy ] || python3.13 -m venv .venv-bpy
  .venv-bpy/bin/pip install -q $PKGS $IDX
else
  echo "Blender needs Python 3.13: install uv (https://docs.astral.sh/uv/) or: sudo apt install python3.13 python3.13-venv"; exit 1
fi
.venv-bpy/bin/python -c "import bpy, shapely; print('Blender', bpy.app.version_string, 'ready')" | tail -1
