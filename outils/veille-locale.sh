#!/bin/bash
# Fait tourner la veille depuis le Mac toutes les 30 minutes et publie le résultat,
# en attendant que les robots GitHub soient activés (./activer-robots.sh).
# S'arrête tout seul dès que les robots GitHub sont actifs, ou à l'heure donnée (par défaut 12:00).
cd "$(dirname "$0")/.." || exit 1
FIN="${1:-1200}"
PY="${PY:-python3}"
while [ "$(date +%H%M)" -lt "$FIN" ]; do
  if gh api repos/Paolomtjn/redaction-ia/contents/.github/workflows/veille.yml >/dev/null 2>&1; then
    echo "[$(date +%H:%M)] Robots GitHub actifs : la veille locale s'arrête."; exit 0
  fi
  echo "[$(date +%H:%M)] Veille locale…"
  git pull --rebase --autostash -q || true
  "$PY" veille/run.py 2>&1 | grep -v "Tip:"
  "$PY" outils/recuperer_issues.py
  git add docs/data/veille.json state/ sujets/ docs/data/sujets.json
  git diff --cached --quiet || git commit -qm "veille : mise à jour (Mac)"
  git pull --rebase --autostash -q && git push -q || echo "push raté, on réessaiera"
  sleep 1800
done
