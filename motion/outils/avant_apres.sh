#!/bin/bash
# Avant / après : la même scène (l'accroche) dans l'ancien moteur et dans le nouveau, côte à côte.
# Usage : motion/outils/avant_apres.sh <ancien.mp4> <nouveau.mp4> <sortie.mp4> [durée=9]
set -e
cd "$(dirname "$0")/.."
A="$1"; B="$2"; S="$3"; D="${4:-9}"
F="$PWD/public/polices/FamiljenGrotesk-VF.ttf"
ffmpeg -v error -y -t "$D" -i "$A" -t "$D" -i "$B" -filter_complex "
[0:v]scale=540:960,setsar=1,fps=30,drawbox=y=0:w=iw:h=70:color=black@0.75:t=fill,drawtext=fontfile=$F:text='AVANT (nuit du 11 déc.)':x=(w-tw)/2:y=20:fontsize=30:fontcolor=white[a];
[1:v]scale=540:960,setsar=1,fps=30,drawbox=y=0:w=iw:h=70:color=black@0.75:t=fill,drawtext=fontfile=$F:text='APRÈS (Machinal, 12 déc.)':x=(w-tw)/2:y=20:fontsize=30:fontcolor=0xEEFF41[b];
[a][b]hstack=2[v]" -map "[v]" -map 1:a? -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest "$S"
echo "$S"
