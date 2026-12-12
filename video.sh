#!/bin/bash
# Monte une vidéo (format 1 : voix off + motion design) à partir d'un dossier de sujet.
#   ./video.sh sujets/mon-sujet/            → docs/videos/mon-sujet/video.mp4 + cover + description + carrousel Instagram
#   ./video.sh sujets/mon-sujet/ --apercu   → rendu rapide pour vérifier
cd "$(dirname "$0")" || exit 1
PY="../.venv/bin/python"; [ -x "$PY" ] || PY="python3"
if [ -z "$1" ]; then echo "Usage : ./video.sh sujets/mon-sujet/"; exit 1; fi
"$PY" video/monter.py "$@" && { [[ " $* " == *" --apercu "* ]] || "$PY" video/carrousel.py "$1"; } && "$PY" outils/construire.py
