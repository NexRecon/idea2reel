#!/bin/bash
# quick look at all three scenes side by side: preview.sh <tag> [samples] [scale%]
cd "$(dirname "$0")/.."; b=build/looktest
for k in hero name many; do (timeout 300 .venv-bpy/bin/python looktest/look.py $k ${2:-64} ${3:-45} $b/$k.$1.png > $b/$k.txt 2>&1; grep -E "RENDER|Error|error:" $b/$k.txt | grep -v HIP) & done; wait
ffmpeg -v error -y -i $b/hero.$1.png -i $b/name.$1.png -i $b/many.$1.png -filter_complex hstack=3 $b/$1.png
