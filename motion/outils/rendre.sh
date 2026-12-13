#!/bin/bash
# Rendu final d'une vidéo Machinal : motion/outils/rendre.sh <video> [--scale 0.5] [--sans-voix]
# 1) plan calé sur la voix et la musique  2) rendu Remotion  3) son à -14 LUFS (2 passes)  4) planche de contrôle + fiche
set -e
export LC_ALL=C
cd "$(dirname "$0")/.."
V="$1"; shift
SCALE=1; EXTRA=(); SUF=""; CONC="${CONCURRENCE:-3}"
while [ $# -gt 0 ]; do case "$1" in --scale) SCALE="$2"; shift 2;; --voix) EXTRA+=("$1" "$2"); [ "$2" = vraie ] && SUF="-vraie"; shift 2;; *) EXTRA+=("$1"); shift;; esac; done
N="$V$SUF"
OUT="$HOME/media-ia/travail/rendus-motion"; mkdir -p "$OUT"
node outils/preparer.mjs "$V" "${EXTRA[@]}"
npx remotion render Machinal "$OUT/$N-brut.mp4" --props="props/$N.json" --concurrency="$CONC" --scale="$SCALE" --codec=h264 --crf=16 --audio-bitrate=320k --log=error 2>&1 | grep -v -i webpack || true
# Loudness : -14 LUFS intégré, crête vraie -1,5 dBTP
M=$(ffmpeg -hide_banner -i "$OUT/$N-brut.mp4" -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
gi() { echo "$M" | python3 -c "import json,sys;print(json.load(sys.stdin)['$1'])"; }
ffmpeg -v error -y -i "$OUT/$N-brut.mp4" -c:v copy -af "loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=$(gi input_i):measured_TP=$(gi input_tp):measured_LRA=$(gi input_lra):measured_thresh=$(gi input_thresh):offset=$(gi target_offset):linear=true,aresample=48000" -c:a aac -b:a 320k -movflags +faststart "$OUT/$N.mp4"
rm -f "$OUT/$N-brut.mp4"
LUFS=$(ffmpeg -hide_banner -i "$OUT/$N.mp4" -af ebur128 -f null - 2>&1 | grep -E "^\s+I:" | tail -1 | awk '{print $2}')
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT/$N.mp4")
H=$(date +%H%M)
LC_ALL=C outils/planche.sh "$OUT/$N.mp4" "$HOME/media-ia/revue-claude/$N-$H.jpg" 10 >/dev/null 2>&1
SONS=$(grep -ho 'nom="[a-z-]*"' src/scenes/*.tsx src/Video.tsx | sort | uniq -c | awk '{printf "%s×%s ", $2, $1}' | sed 's/nom=//g; s/"//g')
MUS=$(python3 -c "import json;print(json.load(open('props/$N.json')).get('musique',{}).get('fichier','aucune'))")
VOIX=$(python3 -c "import json;print({'vraie':'oui (vraie voix de Paolo)','reconstruite':'oui (voix reconstruite par IA)'}.get(json.load(open('props/$N.json')).get('voix'),'non'))")
cat > "$HOME/media-ia/revue-claude/$N-$H.txt" <<FICHE
Vidéo : $N   (rendu de $H)
Durée : $(printf '%.1f' "$D") s   ·   1080×1920, 30 i/s, H.264 CRF 16, AAC 320k
Niveau sonore intégré : $LUFS LUFS (cible -14), crête vraie ≤ -1,5 dBTP
Voix : $VOIX
Musique : $MUS (Kevin MacLeod, CC BY 4.0)
Sons (types utilisés dans le moteur, avec variantes) : $SONS
Transitions : $(python3 -c "import json;print(', '.join(s.get('transition','') for s in json.load(open('props/$N.json'))['plan']))")
FICHE
echo "$OUT/$N.mp4 · $(printf '%.1f' "$D") s · $LUFS LUFS · planche revue-claude/$N-$H.jpg"
