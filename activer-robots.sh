#!/bin/bash
# ============================================================
#  Active les robots GitHub (veille toutes les 30 min + sujets proposés en ligne),
#  pour que tout tourne même quand le Mac est éteint.
#  À lancer UNE SEULE FOIS :   ./activer-robots.sh
#  (GitHub va te demander d'autoriser « workflow » dans ton navigateur : accepte.)
# ============================================================
cd "$(dirname "$0")" || exit 1
if ! gh auth status 2>&1 | grep -q "'workflow'"; then
  echo "→ GitHub va ouvrir une page pour autoriser les robots (droit « workflow »)."
  gh auth refresh -h github.com -s workflow || exit 1
fi
mkdir -p .github/workflows
cp robots-github/*.yml .github/workflows/
git add .github/workflows
git commit -qm "Activation des robots GitHub (veille + sujets)" || true
git pull --rebase --autostash -q && git push -q || exit 1
gh workflow run veille.yml >/dev/null 2>&1 && echo "✓ Robots activés : la veille tourne maintenant toutes les 30 min sur GitHub, même Mac éteint."
