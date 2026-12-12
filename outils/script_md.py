"""
Lecture d'un fichier script.md (le texte d'une vidéo).

Format (simple à écrire à la main) :

    ---
    titre: Le titre de la vidéo
    sources_ecran: Le Monde, Reuters
    ---

    ## accroche
    ecran: chiffre
    valeur: 1 sur 4
    legende: des emplois exposés à l'IA
    source: OIT, 2025

    Le texte dit par la voix (ou affiché en sous-titres).

Chaque bloc commence par « ## partie » (accroche, fait, contexte, explication,
concret, nuance, chute). Les lignes « clé: valeur » juste après décrivent ce
qui apparaît à l'écran ; le paragraphe suivant est le texte dit.
Une valeur avec des « | » devient une liste (ex. etapes: A | B | C).
"""

from __future__ import annotations

import re
from pathlib import Path

MOTS_PAR_SECONDE = 2.6   # débit d'une voix off TikTok posée mais dynamique
PAUSE_BLOC = 0.5
CLE_RE = re.compile(r"^([a-z_éè]+)\s*:\s*(.*)$")


def compter_mots(t: str) -> int:
    return len(re.findall(r"[\wÀ-ÿ'’%€$-]+", t))


def lire(chemin: str | Path) -> dict:
    texte = Path(chemin).read_text(encoding="utf-8").replace("\r", "")
    meta: dict = {}
    if texte.startswith("---"):
        _, entete, texte = texte.split("---", 2)
        for l in entete.strip().splitlines():
            m = CLE_RE.match(l.strip())
            if m:
                meta[m.group(1)] = m.group(2).strip()
    blocs = []
    for morceau in re.split(r"^##\s+", texte, flags=re.M)[1:]:
        lignes = morceau.split("\n")
        tete = lignes[0].strip()
        partie = tete.split()[0].lower() if tete else ""
        ecran: dict = {}
        i = 1
        while i < len(lignes) and not lignes[i].strip():
            i += 1
        while i < len(lignes) and lignes[i].strip():
            m = CLE_RE.match(lignes[i].strip())
            if not m:
                break
            k, v = m.group(1), m.group(2).strip()
            if k == "ecran":
                k = "type"
            ecran[k] = [x.strip() for x in v.split("|")] if "|" in v else v
            i += 1
        voix = " ".join(l.strip() for l in lignes[i:] if l.strip() and not l.strip().startswith("<!--"))
        voix = re.sub(r"\s+", " ", voix).strip()
        blocs.append({"partie": partie, "ecran": ecran, "voix": voix})
    t = 0.0
    total_mots = 0
    for b in blocs:
        n = compter_mots(b["voix"])
        total_mots += n
        b["mots"] = n
        b["duree"] = round(max(2.8, n / MOTS_PAR_SECONDE + PAUSE_BLOC), 2)
        b["debut"] = round(t, 2)
        t += b["duree"]
    return {"meta": meta, "blocs": blocs, "mots": total_mots, "duree": round(t, 1)}


if __name__ == "__main__":
    import json, sys
    print(json.dumps(lire(sys.argv[1]), ensure_ascii=False, indent=1))
