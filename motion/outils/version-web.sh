#!/bin/bash
# Version web légère d'une vidéo Machinal, servie par GitHub Pages (docs/videos/<sujet>/video.mp4).
# Pourquoi : la release GitHub envoie les MP4 en téléchargement (application/octet-stream) et Safari refuse de les lire.
# La release garde le fichier d'origine (bouton « Télécharger ») ; le lecteur de la plateforme lit cette version-ci.
# Usage : motion/outils/version-web.sh <sujet> [fichier.mp4]
# Garde-fou : uniquement la voix reconstruite (ou aucune voix). Jamais la vraie voix de Paolo.
set -e
cd "$(dirname "$0")/../.."
S="$1"; F="${2:-$HOME/media-ia/travail/rendus-motion/$S.mp4}"
[ -n "$S" ] && [ -f "$F" ] || { echo "Usage : $0 <sujet> [fichier.mp4]"; exit 1; }
case "$S$F" in *vraie*) echo "✗ Vraie voix : jamais en ligne. Annulé."; exit 1;; esac
VOIX=$(python3 -c "import json;p=json.load(open('motion/props/$S.json'));print(p.get('voix') or ('reconstruite' if p.get('mentionVoix') else 'aucune'))")
case "$VOIX" in reconstruite|aucune) ;; *) echo "✗ Voix « $VOIX » : seule la voix reconstruite va en ligne. Annulé."; exit 1;; esac
# les fichiers audio des segments doivent tous venir de voix/<sujet>/ (voix reconstruite), jamais de voix-vraie/
if ! python3 -c "import json,sys;f=[s.get('fichier','') for s in json.load(open('motion/props/$S.json')).get('segments',[])];sys.exit(0 if all(x.startswith('voix/$S/') for x in f) else 1)"; then
  echo "✗ Un segment de voix de $S ne vient pas de voix/$S/ (voix reconstruite). Annulé."; exit 1
fi
D="docs/videos/$S"; mkdir -p "$D"
TMP="$(mktemp -d)/video.mp4"
# H.264 High + AAC, 1080x1920, débit plafonné à 1,5 Mb/s (≈ 20 Mo pour 1 min 45), index en tête de fichier (faststart)
ffmpeg -v error -y -i "$F" -map 0:v:0 -map 0:a:0 -map_metadata -1 \
  -vf "scale=1080:1920:flags=lanczos" -c:v libx264 -preset slow -profile:v high -level 4.1 -pix_fmt yuv420p \
  -crf 23 -maxrate 1500k -bufsize 3000k -g 60 \
  -c:a aac -b:a 128k -ar 48000 -ac 2 -movflags +faststart "$TMP"
OCTETS=$(stat -f%z "$TMP" 2>/dev/null || stat -c%s "$TMP")
if [ "$OCTETS" -ge 25000000 ]; then echo "✗ $S : $OCTETS octets, plus de 25 Mo. Annulé."; exit 1; fi
mv "$TMP" "$D/video.mp4"
python3 - "$D/meta.json" "$OCTETS" <<'PY'
import json, sys, os
p, octets = sys.argv[1:]
m = json.load(open(p)) if os.path.exists(p) else {}
m.update({"mp4_web": "video.mp4", "mp4_web_octets": int(octets)})
json.dump(m, open(p, "w"), ensure_ascii=False, indent=1)
PY
echo "$D/video.mp4 ($((OCTETS / 1000000)) Mo)"
