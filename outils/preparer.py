"""
« Préparer le sujet » : transforme une fiche (sujets/<slug>/sujet.json) en dossier prêt à écrire.

    python outils/preparer.py sujets/<slug>

Ce que ça fait :
  1. contrôle les faits : chaque fait doit avoir au moins 2 sources ; signale ceux qui n'en ont qu'une
     ou qui ne sont pas encore vérifiés ;
  2. lit les articles sources (titre, chapô, date, média) et les met en cache pour les cartes d'articles ;
  3. si le script n'existe pas encore : écrit un brouillon de script.md dans la structure du guide
     (accroche → fait → contexte → concrètement → nuance → chute), avec les faits et les sources
     déjà placés en commentaires. Il reste à écrire le texte : l'outil ne rédige pas à ta place ;
  4. passe le sujet en « Script » dans la conférence de rédaction.
Rien n'est publié : tout reste sur le Mac jusqu'à « Mettre en ligne ».
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "video"))
sys.path.insert(0, str(ROOT / "outils"))


def preparer(dossier: Path) -> int:
    dossier = dossier.resolve()
    f = dossier / "sujet.json"
    if not f.exists():
        print(f"✗ Pas de fiche {f}")
        return 1
    s = json.loads(f.read_text(encoding="utf-8"))
    sources = s.get("sources", [])
    print(f"Sujet : {s.get('titre')}\n")

    # 1) contrôle des faits
    print("1. Contrôle des faits (règle : 2 sources minimum)")
    alertes = 0
    for i, fa in enumerate(s.get("faits", []), 1):
        n = len(set(fa.get("sources", [])))
        etat = "✓" if n >= 2 and fa.get("verifie") else "⚠"
        if etat == "⚠":
            alertes += 1
        raison = "" if etat == "✓" else (" — une seule source" if n < 2 else " — pas encore marqué vérifié")
        print(f"   {etat} {i}. {fa.get('fait', '')[:110]}{raison}")
    if not s.get("faits"):
        print("   ⚠ Aucun fait noté pour l'instant : ajoute-les dans sujet.json (ou demande à Claude).")
        alertes += 1
    medias = {x.get("media") for x in sources if x.get("media")}
    if len(medias) < 2:
        print(f"   ⚠ Seulement {len(medias)} média(s) différent(s) : il en faut au moins 2.")
        alertes += 1

    # 2) lecture des articles sources
    print("\n2. Lecture des articles sources")
    try:
        import article
        for x in sources[:8]:
            if not x.get("lien"):
                continue
            try:
                a = article.capturer(x["lien"], dossier / "medias")
                if a.get("titre"):
                    print(f"   ✓ {a.get('media', '?')} — {a.get('titre', '')[:80]}")
                else:
                    print(f"   · {x.get('media', '')} : page illisible automatiquement (lien Google News ou site fermé) — ouvre le lien à la main")
            except Exception as e:  # un site qui bloque ne doit pas tout arrêter
                print(f"   · {x.get('media', '')} : illisible ({type(e).__name__}), on garde la fiche telle quelle")
    except ImportError as e:
        print(f"   · module article indisponible ({e})")

    # 3) brouillon du script
    sc = dossier / "script.md"
    print("\n3. Script")
    if sc.exists():
        import script_md
        p = script_md.lire(sc)
        print(f"   Le script existe déjà : {p['mots']} mots, environ {p['duree']:.0f} s. Je n'y touche pas.")
    else:
        faits = s.get("faits", [])

        def com(fa):
            refs = ", ".join(sources[k].get("media", "?") for k in fa.get("sources", []) if k < len(sources))
            return f"<!-- FAIT : {fa.get('fait', '')} [{refs}] -->"

        def lien(k):
            return sources[k]["lien"] if k < len(sources) else ""

        lignes = ["---", f"titre: {s.get('titre', '')}", f"cover: {s.get('titre', '')}", f"domaine: {s.get('domaine', 'tech')}",
                  "description: (2 phrases : ce qui se passe, et pourquoi ça te concerne)",
                  "hashtags: #IA #apprendresurtiktok",
                  "sources_ecran: " + ", ".join(sorted(medias))[:120], "---", "",
                  f"<!-- ANGLE : {s.get('angle', '')} -->", ""]
        plan = [("accroche", "ecran: titre\ntexte: (le titre choc mais exact)", "À ÉCRIRE : la phrase qui donne envie de rester (un chiffre, une scène, une question)."),
                ("fait", f"ecran: article\nurl: {lien(0)}", "À ÉCRIRE : ce qui s'est passé, qui l'a révélé, quand."),
                ("contexte", "ecran: chiffre\nvaleur: \nlegende: \nsource: ", "À ÉCRIRE : le chiffre ou le contexte qui fait comprendre l'ampleur."),
                ("concret", "ecran: etapes\netapes: A | B | C", "À ÉCRIRE : concrètement, pour toi, ça change quoi ?"),
                ("nuance", "ecran: liste\npoints: \nsource: ", "À ÉCRIRE : ce qu'on ne sait pas, ce qui tempère."),
                ("chute", "ecran: texte\ntexte: ", "À ÉCRIRE : la phrase qui reste, puis la question ouverte.")]
        corps = []
        for k, (partie, ecran, voix) in enumerate(plan):
            corps.append(f"## {partie}\n{ecran}\n")
            if partie in ("fait", "contexte", "nuance"):
                corps += [com(fa) for fa in faits[(k - 1) * 3:(k - 1) * 3 + 3]]
            corps.append(voix + "\n")
        sc.write_text("\n".join(lignes + corps), encoding="utf-8")
        print(f"   ✓ Brouillon écrit : sujets/{dossier.name}/script.md (les faits sont placés en commentaires, à transformer en texte).")
        print("   Règles : GUIDE_ECRITURE.md. Vise 250 à 380 mots (1 min 40 à 2 min 30).")
        if s.get("statut") in (None, "idee", "verifier"):
            s["statut"] = "script"
            f.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
            print("   Le sujet passe en « Script » dans la conférence de rédaction.")

    print(f"\n{'✓ Prêt' if not alertes else f'⚠ {alertes} point(s) à vérifier avant de monter'}.")
    try:
        import construire
        construire.construire()
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    sys.exit(preparer(Path(sys.argv[1])))
