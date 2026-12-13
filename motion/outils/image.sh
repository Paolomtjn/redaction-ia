#!/bin/bash
# Images de contrôle : outils/image.sh <video> <sortie-prefixe> <frame> [frame…]   (échelle 0.5 par défaut, ECHELLE=1 pour la pleine définition)
cd "$(dirname "$0")/.."
V="$1"; P="$2"; shift 2
for F in "$@"; do npx remotion still Machinal "$P-$F.png" --props="props/$V.json" --frame="$F" --scale="${ECHELLE:-0.5}" --log=error 2>&1 | grep -v -i webpack || true; done
