#!/bin/bash
# Planche pour la revue : N images à intervalles réguliers, côte à côte, 360 px de large chacune.
# Usage : outils/planche.sh video.mp4 sortie.jpg [N=10] [debut=0] [fin=durée]
V="$1"; S="$2"; N="${3:-10}"
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V")
A="${4:-0}"; B="${5:-$D}"
TMP=$(mktemp -d)
for i in $(seq 0 $((N-1))); do
  t=$(python3 -c "print($A + ($B-$A)*($i+0.5)/$N)")
  ffmpeg -v error -ss "$t" -i "$V" -frames:v 1 -vf "scale=360:-2" "$TMP/$(printf %02d $i).png" -y
done
ffmpeg -v error -pattern_type glob -i "$TMP/*.png" -vf "tile=${N}x1:padding=4:color=white" -frames:v 1 -q:v 3 "$S" -y
rm -rf "$TMP"
echo "$S"
