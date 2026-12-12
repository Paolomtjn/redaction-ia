#!/bin/bash
# Lance les tests automatiques (quelques secondes).
cd "$(dirname "$0")"
PY=../.venv/bin/python; [ -x "$PY" ] || PY=python3
"$PY" -m unittest discover -s tests -v
