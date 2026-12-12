#!/bin/bash
# « Mettre en ligne sur la plateforme » : envoie la vidéo finie et les fiches sur le site (GitHub Pages).
# Ne publie RIEN sur les réseaux sociaux. Les voix et les rushes ne partent jamais (.gitignore).
#   ./publier.sh [slug]
set -e
cd "$(dirname "$0")"
PY=../.venv/bin/python; [ -x "$PY" ] || PY=python3
"$PY" outils/construire.py
# garde-fou : aucun fichier de voix ou de rush ne doit être suivi par git
if git ls-files --others --cached --exclude-standard | grep -Ei '(\.wav|\.m4a|\.flac|voix-|rushes/)' ; then
  echo "✗ Fichier de voix ou de rush détecté : publication annulée." ; exit 1
fi
if [ -n "$1" ]; then git add "docs/videos/$1" "sujets/$1" 2>/dev/null || true; fi
git add docs/data sujets docs/videos
if git diff --cached --quiet; then echo "Rien de nouveau à mettre en ligne."; exit 0; fi
git commit -q -m "Mise en ligne${1:+ : $1}"
git pull --rebase -q --autostash
git push -q
echo "✓ En ligne d'ici 1 à 2 minutes : https://paolomtjn.github.io/redaction-ia/#/videos"
