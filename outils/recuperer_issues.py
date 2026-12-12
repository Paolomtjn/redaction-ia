"""
Récupère les sujets proposés en ligne (issues GitHub « [Sujet] … ») et crée leurs fiches.
Lancé par studio.sh et par la veille locale. Nécessite la commande gh (connectée).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import construire  # noqa: E402
import nouveau_sujet  # noqa: E402

REPO = "Paolomtjn/redaction-ia"


def main() -> int:
    try:
        r = subprocess.run(["gh", "issue", "list", "--repo", REPO, "--state", "open", "--json", "number,title,body,author", "--limit", "50"],
                           capture_output=True, text=True, timeout=60)
        issues = json.loads(r.stdout or "[]")
    except Exception as e:
        print("Impossible de lire les issues :", e)
        return 0
    n = 0
    for it in issues:
        if not it["title"].startswith("[Sujet]") or it["author"]["login"].lower() != "paolomtjn":
            continue
        os.environ.update({"ISSUE_TITLE": it["title"], "ISSUE_BODY": it["body"] or "", "ISSUE_NUMBER": str(it["number"])})
        slug = nouveau_sujet.depuis_issue()
        subprocess.run(["gh", "issue", "close", str(it["number"]), "--repo", REPO, "--comment",
                        f"Fiche créée ✓ : https://paolomtjn.github.io/redaction-ia/#/sujet/{slug}"], capture_output=True, timeout=60)
        print("Nouveau sujet depuis GitHub :", slug)
        n += 1
    if n:
        construire.construire()
    return n


if __name__ == "__main__":
    main()
