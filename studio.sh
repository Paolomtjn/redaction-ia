#!/bin/bash
# Ouvre la plateforme en mode studio sur le Mac (avec les boutons qui lancent les outils).
cd "$(dirname "$0")" || exit 1
PY="../.venv/bin/python"; [ -x "$PY" ] || PY="python3"
git pull --rebase --autostash -q 2>/dev/null || true   # récupère la veille et les sujets proposés en ligne
( sleep 1.5; open "http://localhost:8765" ) &
exec "$PY" outils/studio.py 8765
