#!/bin/bash
# ours now | Blender test | closest reference frame (local only: contains reference frames, build/ is git-ignored)
cd "$(dirname "$0")/../build/looktest"
for k in hero name many; do
ffmpeg -v error -y -i cur_$k.png -i ../../out/looktest/$k.png -i ref_$k.png -filter_complex "[0]drawtext=text='NOW (Three.js)':x=20:y=20:fontsize=34:fontcolor=white:box=1:boxcolor=black@.6[a];[1]scale=720:1280,drawtext=text='TEST (Blender Cycles)':x=20:y=20:fontsize=34:fontcolor=white:box=1:boxcolor=black@.6[b];[2]drawtext=text='REFERENCE (filmed screen)':x=20:y=270:fontsize=34:fontcolor=white[c];[a][b][c]hstack=3" ../../out/looktest/compare_$k.png; done
