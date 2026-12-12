#!/bin/bash
# Monte une vidéo facecam (format 2) : ./facecam.sh rushes/ma-video.mp4 "Titre" [domaine]
cd "$(dirname "$0")"
PY=../.venv/bin/python; [ -x "$PY" ] || PY=python3
"$PY" video/facecam.py "$@" && "$PY" outils/construire.py
