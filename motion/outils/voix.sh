#!/bin/bash
# Voix reconstruite (Chatterbox Multilingual) pour une vidéo : motion/outils/voix.sh <video>
# Entrée : motion/videos/<video>.narration.json ; sortie : motion/public/voix/<video>/ (exclu de git, jamais publié)
set -e
cd "$(dirname "$0")/.."
V="$1"
PY="$HOME/media-ia/travail/venv-voix/bin/python"
mkdir -p "public/voix/$V"
"$PY" ../video/voix_clone.py "videos/$V.narration.json" "public/voix/$V/" "${@:2}"
