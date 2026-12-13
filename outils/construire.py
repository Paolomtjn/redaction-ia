"""
Construit les données de la plateforme (docs/data/*.json) à partir des dossiers sujets/.
Lancé automatiquement par le studio et par GitHub Actions. À la main :
    python outils/construire.py
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import script_md  # noqa: E402

ROOT = ICI.parent
SUJETS = ROOT / "sujets"
DOCS = ROOT / "docs"
ORDRE = ["idee", "verifier", "script", "montage", "pret", "publie"]


def construire() -> list[dict]:
    out = []
    for d in sorted(SUJETS.iterdir()) if SUJETS.exists() else []:
        f = d / "sujet.json"
        if not f.exists():
            continue
        s = json.loads(f.read_text(encoding="utf-8"))
        s["slug"] = d.name
        sc = d / "script.md"
        if sc.exists():
            p = script_md.lire(sc)
            s["script"] = {"mots": p["mots"], "duree": p["duree"], "blocs": p["blocs"], "sources_ecran": p["meta"].get("sources_ecran", "")}
            if not s.get("titre"):
                s["titre"] = p["meta"].get("titre", d.name)
        vd = DOCS / "videos" / d.name
        meta = json.loads((vd / "meta.json").read_text(encoding="utf-8")) if (vd / "meta.json").exists() else {}
        # Depuis décembre 2026 : les MP4 sont publiés en « release » GitHub (meta.json → mp4_url), plus dans git
        if (vd / "video.mp4").exists() or meta.get("mp4_url"):
            desc = (vd / "description.txt").read_text(encoding="utf-8") if (vd / "description.txt").exists() else ""
            s["video"] = {
                # lecteur : version web légère servie par GitHub Pages (Safari ne lit pas les fichiers d'une release,
                # envoyés en application/octet-stream) ; téléchargement : le fichier d'origine de la release
                "mp4": (f"videos/{d.name}/video.mp4?v={int((vd / 'video.mp4').stat().st_mtime)}" if (vd / "video.mp4").exists() else meta.get("mp4_url")),
                "telecharger": meta.get("mp4_url") or f"videos/{d.name}/video.mp4",
                "cover": f"videos/{d.name}/cover.jpg",
                "description": desc,
                "duree": meta.get("duree", 0),
                "voix": meta.get("voix", "aucune"),
                "rendu_le": meta.get("rendu_le", ""),
                "format": meta.get("format", "motion"),
            }
            car = sorted((vd / "carrousel").glob("*.jpg")) if (vd / "carrousel").exists() else []
            if car:
                s["video"]["carrousel"] = [f"videos/{d.name}/carrousel/{p.name}" for p in car]
                s["video"]["carrousel_zip"] = f"videos/{d.name}/carrousel/carrousel.zip"
        out.append(s)
    out.sort(key=lambda s: (ORDRE.index(s.get("statut", "idee")) if s.get("statut") in ORDRE else 0, s.get("cree_le", "")), reverse=True)
    # les essais techniques et la vidéo de présentation passent après les sujets d'actualité
    out.sort(key=lambda s: s.get("origine") in ("essai", "presentation"))
    (DOCS / "data").mkdir(parents=True, exist_ok=True)
    (DOCS / "data" / "sujets.json").write_text(json.dumps({"sujets": out}, ensure_ascii=False, indent=1), encoding="utf-8")
    for src, dst in [("GUIDE_ECRITURE.md", "guide-ecriture.md"), ("MODE_EMPLOI.md", "mode-emploi.md")]:
        if (ROOT / src).exists():
            shutil.copy(ROOT / src, DOCS / "data" / dst)
    return out


if __name__ == "__main__":
    L = construire()
    print(f"{len(L)} sujets · {sum(1 for s in L if 'video' in s)} vidéos")
