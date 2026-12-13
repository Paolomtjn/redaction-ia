#!/bin/bash
# Publie une vidéo Machinal finie : MP4 en « release » GitHub (pas dans git), cover + description + meta dans docs/videos/<sujet>/
# Usage : motion/outils/publier.sh <sujet> [fichier.mp4]
set -e
cd "$(dirname "$0")/../.."
S="$1"; F="${2:-$HOME/media-ia/travail/rendus-motion/$S.mp4}"
TAG="videos-machinal"
gh release view "$TAG" >/dev/null 2>&1 || gh release create "$TAG" --title "Vidéos Machinal" --notes "Les vidéos finies du média Machinal (lues par la plateforme). Les MP4 ne sont plus stockés dans l'historique git." >/dev/null
cp "$F" "/tmp/$S.mp4"
gh release upload "$TAG" "/tmp/$S.mp4" --clobber
rm -f "/tmp/$S.mp4"
URL="https://github.com/Paolomtjn/redaction-ia/releases/download/$TAG/$S.mp4"
D="docs/videos/$S"; mkdir -p "$D"
ffmpeg -v error -y -ss 6.5 -i "$F" -frames:v 1 -vf scale=540:-2 -q:v 3 "$D/cover.jpg"
DUREE=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$F")
VOIX=$(python3 -c "import json;p=json.load(open('motion/props/$S.json'));print(p.get('voix') or ('reconstruite' if p.get('mentionVoix') else 'aucune'))")
python3 - "$D/meta.json" "$URL" "$DUREE" "$VOIX" <<'PY'
import json, sys, os, datetime
p, url, duree, voix = sys.argv[1:]
m = json.load(open(p)) if os.path.exists(p) else {}
m.update({"mp4_url": url, "duree": round(float(duree), 1), "voix": voix, "rendu_le": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "format": "motion-remotion"})
json.dump(m, open(p, "w"), ensure_ascii=False, indent=1)
PY
# Description : crédits obligatoires (musique CC BY, voix reconstruite)
python3 - "$D/description.txt" "$S" <<'PY'
import json, sys, os, re
p, s = sys.argv[1:]
props = json.load(open(f"motion/props/{s}.json"))
mus = json.load(open("motion/public/musique/musique.json"))
m = next((x for x in mus if props.get("musique") and x["fichier"] in props["musique"]["fichier"]), None)
txt = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
txt = re.split(r"\n—\n", txt)[0].rstrip()
txt = txt.replace("Contrecoup", "Machinal").replace("Montage automatisé, musique originale.", "Motion design et montage : Machinal.")
add = ["—"]
if props.get("mentionVoix"): add.append("Voix reconstruite par IA à partir de la voix de l'auteur.")
if m: add.append(f"Musique : {m.get('attribution', m['titre'] + ' – ' + m['auteur'] + ' (CC BY 4.0)')}")
for c in props.get("creditsPhotos", []): add.append(c)
if props.get("creditsPhotos"): add.append("Photos retraitées (recadrage, bichromie tramée) par Machinal.")
add.append("Sources : " + props.get("sources", ""))
open(p, "w", encoding="utf-8").write(txt + "\n\n" + "\n".join(add) + "\n")
PY
# Version web légère dans docs/ (GitHub Pages) : c'est elle que lit le lecteur de la plateforme (Safari ne lit pas la release)
if [ "$F" = "$HOME/media-ia/travail/rendus-motion/$S.mp4" ]; then motion/outils/version-web.sh "$S"; else motion/outils/version-web.sh "$S" "$F"; fi
echo "$URL"
