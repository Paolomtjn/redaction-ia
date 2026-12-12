"""
Crée la fiche d'un sujet (sujets/<slug>/sujet.json).

Utilisé :
- par le bouton « En faire une vidéo » du studio ;
- par GitHub Actions quand tu proposes un sujet en ligne (issue GitHub) ;
- à la main : python outils/nouveau_sujet.py "Titre" [lien]

Si le sujet vient de la veille, la fiche est pré-remplie : titre en français,
toutes les sources qui en parlent, domaine, résumé et angle proposé.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUJETS = ROOT / "sujets"
VEILLE = ROOT / "docs" / "data" / "veille.json"

ANGLES = {
    "travail": "Quels métiers, quelles tâches, quelles personnes sont concernés, et qu'est-ce qui change concrètement dans une journée de travail ?",
    "ecole": "Ce que ça change pour un élève, un prof, un parent : la règle, la pratique, et ce qu'on apprend vraiment.",
    "sante": "Ce que ça change pour un patient : le diagnostic, l'accès aux soins, les erreurs possibles, et qui est responsable.",
    "culture": "Qui crée, qui est payé, qui est copié : ce que ça change pour les artistes et pour le public.",
    "info": "Comment savoir ce qui est vrai : ce que ça change pour l'info qu'on lit et qu'on partage.",
    "politique": "Qui décide des règles de l'IA, et ce que cette décision change pour toi.",
    "justice": "Tes droits, tes données, ta vie privée : ce que dit le droit et ce qui se passe en vrai.",
    "planete": "Le coût physique de l'IA (électricité, eau, terres) et qui le paie.",
    "guerre": "Ce que l'IA change dans la guerre et la sécurité, et les limites que personne n'a encore fixées.",
    "economie": "D'où vient l'argent, où il va, et ce que ça change si la bulle éclate (ou pas).",
    "quotidien": "Ce que ça change dans les relations, la solitude, la vie de famille.",
    "sport": "Ce que l'IA change sur le terrain, à l'arbitrage, et pour les supporters.",
    "tech": "Au-delà de l'annonce : à quoi ça sert vraiment, pour qui, et qu'est-ce que ça change pour les gens ?",
}


def slugifier(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    mots = [m for m in t.split("-") if m not in {"le", "la", "les", "de", "des", "du", "un", "une", "et", "a", "l", "d", "en", "sur", "pour", "the", "of"}]
    return "-".join(mots[:7])[:60] or "sujet"


def creer(titre: str = "", lien: str = "", veille_id: str = "", angle: str = "", notes: str = "", origine: str = "studio") -> str:
    sources, domaine, resume = [], "tech", ""
    if veille_id and VEILLE.exists():
        v = json.loads(VEILLE.read_text(encoding="utf-8"))
        c = next((x for x in v["sujets"] if x["id"] == veille_id), None)
        if c:
            titre = titre or c["titre"]
            domaine = c["theme"] if c["theme"] != "autre" else "tech"
            for a in c["articles"][:12]:
                sources.append({"titre": a["titre"], "titre_vo": a.get("titre_vo"), "lien": a["lien"], "media": a["source"],
                                "date": dt.datetime.fromtimestamp(a["date"]).strftime("%d/%m/%Y") if a.get("date") else ""})
            medias = sorted({a["source"] for a in c["articles"]})
            resume = (f"Repéré dans la veille le {dt.datetime.fromtimestamp(c['premiere_vue']).strftime('%d/%m à %H h %M')}. "
                      f"{len(medias)} média(s) en parlent : {', '.join(medias[:10])}.")
            if c.get("resume"):
                resume += f"\n\n> {c['resume']}"
    if lien and not any(s["lien"] == lien for s in sources):
        sources.insert(0, {"titre": titre, "lien": lien, "media": re.sub(r"^www\.", "", re.sub(r"^https?://([^/]+).*", r"\1", lien)), "date": ""})
    if not titre:
        raise ValueError("Il faut un titre ou un sujet de la veille.")
    slug = slugifier(titre)
    base, k = slug, 2
    while (SUJETS / slug).exists():
        slug = f"{base}-{k}"
        k += 1
    d = SUJETS / slug
    d.mkdir(parents=True)
    fiche = {
        "titre": titre,
        "statut": "idee",
        "domaine": domaine,
        "format": "motion",
        "angle": angle or ANGLES.get(domaine, ANGLES["tech"]),
        "resume": resume + (("\n\n" + notes) if notes else ""),
        "cree_le": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "origine": origine,
        "veille_id": veille_id or None,
        "sources": sources,
        "faits": [],
    }
    (d / "sujet.json").write_text(json.dumps(fiche, ensure_ascii=False, indent=1), encoding="utf-8")
    return slug


def depuis_issue() -> str:
    """Lit l'issue GitHub (variables d'environnement fournies par Actions)."""
    titre = re.sub(r"^\[Sujet\]\s*", "", os.environ.get("ISSUE_TITLE", "")).strip()
    corps = os.environ.get("ISSUE_BODY", "") or ""
    m = re.search(r"veille_id:\s*([0-9a-f]{12})", corps)
    liens = re.findall(r"https?://\S+", corps)
    angle = ""
    ma = re.search(r"Angle[^:\n]*:\s*(.+)", corps)
    if ma and ma.group(1).strip() and not ma.group(1).strip().startswith("_"):
        angle = ma.group(1).strip()
    mt = re.search(r"^Titre\s*:\s*(.+)$", corps, re.M)
    if not titre and mt:
        titre = mt.group(1).strip()
    notes = f"Proposé depuis GitHub (issue n°{os.environ.get('ISSUE_NUMBER', '?')})."
    return creer(titre=titre, lien=(liens[0].rstrip(").,") if liens and not m else ""), veille_id=m.group(1) if m else "",
                 angle=angle, notes=notes, origine="issue")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--issue":
        print(depuis_issue())
    elif len(sys.argv) > 1:
        print(creer(titre=sys.argv[1], lien=sys.argv[2] if len(sys.argv) > 2 else ""))
    else:
        print(__doc__)
