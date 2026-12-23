#!/bin/bash
# sheet.sh out.jpg cols width img...   contact sheet
o=$1; c=$2; w=$3; shift 3; n=$#; r=$(((n+c-1)/c)); a=(); f=""; i=0
for p in "$@"; do a+=(-i "$p"); l=$(basename "$p" .png); f+="[$i]scale=$w:-1,drawtext=text='$l':x=8:y=8:fontsize=22:fontcolor=white:box=1:boxcolor=black@.5[v$i];"; i=$((i+1)); done
j=""; for ((k=0;k<n;k++)); do j+="[v$k]"; done
ffmpeg -v error -y "${a[@]}" -filter_complex "$f${j}concat=n=$n:v=1,tile=${c}x$r" -frames:v 1 "$o"
