"""
Cover (image de couverture) d'une vidéo, 1080×1920.
Pensée pour la grille du profil TikTok, qui recadre au centre en 3:4 (1080×1440) :
tout l'essentiel (domaine, titre court, chiffre) tient dans cette zone centrale.
Toutes les covers partagent la même construction → la grille du profil est cohérente.
Clés utiles dans l'en-tête du script.md : cover (titre court), cover_chiffre, cover_fond (papier|encre|rouge).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import calques as C  # noqa: E402

MEDIA = json.loads((ICI.parent / "docs" / "data" / "media.json").read_text(encoding="utf-8"))
THEMES = {"travail": "Travail", "ecole": "École", "sante": "Santé", "culture": "Culture", "info": "Info & médias", "politique": "Politique",
          "justice": "Justice", "planete": "Planète", "guerre": "Guerre", "economie": "Économie", "quotidien": "Vie quotidienne", "sport": "Sport", "tech": "Tech"}


def creer(sc: dict, sujet: dict, domaine: str, sortie: Path, atelier: C.Atelier | None = None) -> None:
    m = sc["meta"]
    titre = m.get("cover") or m.get("titre", "")
    chiffre = m.get("cover_chiffre", "")
    # taille du chiffre selon sa longueur : il ne doit jamais déborder sur le titre
    taille_ch = int(min(300, 1000 / max(1, len(chiffre) * 0.46)))
    fond = m.get("cover_fond", "papier")
    couleurs = {"papier": ("#F4EFE6", "#16130F", "#D7381B", "#7C7366"), "encre": ("#16130F", "#F4EFE6", "#D7381B", "#A89F90"),
                "rouge": ("#D7381B", "#FBF8F2", "#16130F", "#F6DCD3")}[fond]
    bg, txt, acc, gris = couleurs
    carre = "" if titre.rstrip()[-1:] in "?!…" else f"<span style=\"display:inline-block;width:.16em;height:.16em;background:{acc if fond != 'rouge' else txt};margin-left:.06em\"></span>"
    taille = 150 if len(titre) < 28 else 126 if len(titre) < 48 else 104
    html_ = f"""
    <div class="calque" data-id="cover" style="position:relative;width:1080px;height:1920px;background:{bg};color:{txt};overflow:hidden">
      <div style="position:absolute;left:72px;right:72px;top:300px;height:1;border-top:3px solid {txt}"></div>
      <div style="position:absolute;left:72px;top:330px;font:700 44px/1 Schibsted;color:{acc}">{C.esc(THEMES.get(domaine, ''))}</div>
      <div style="position:absolute;right:72px;top:330px;font:650 44px/1 Fraunces;letter-spacing:-.02em;font-variation-settings:'opsz' 72">{C.esc(MEDIA['nom'])}<i style="display:inline-block;width:.17em;height:.17em;background:{acc if fond != 'rouge' else txt};margin-left:.05em"></i></div>
      {f'<div style="position:absolute;left:66px;top:{470 + (300 - taille_ch) // 2}px;white-space:nowrap;font:800 {taille_ch}px/.86 Fraunces;letter-spacing:-.05em;color:{acc};font-variation-settings:{chr(39)}opsz{chr(39)} 144">{C.esc(chiffre)}</div>' if chiffre else ''}
      <div style="position:absolute;left:72px;right:72px;top:{820 if chiffre else 520}px;bottom:{290}px;display:flex;align-items:{'flex-start' if chiffre else 'center'}">
        <div style="font-family:Fraunces;font-weight:650;font-size:{taille}px;line-height:.98;letter-spacing:-.03em;font-variation-settings:'opsz' 144,'SOFT' 0,'WONK' 0;text-wrap:balance">{C.inline(titre)}{carre}</div>
      </div>
      <div style="position:absolute;left:72px;right:72px;bottom:240px;border-top:3px solid {txt}"></div>
    </div>"""
    propre = atelier is None
    atelier = atelier or C.Atelier()
    try:
        r = atelier.rendre(html_)[0]
    finally:
        if propre:
            atelier.fermer()
    r["img"].convert("RGB").save(sortie, quality=92)


if __name__ == "__main__":
    sys.path.insert(0, str(ICI.parent / "outils"))
    import script_md

    d = Path(sys.argv[1])
    sc = script_md.lire(d / "script.md")
    sj = json.loads((d / "sujet.json").read_text()) if (d / "sujet.json").exists() else {}
    creer(sc, sj, sc["meta"].get("domaine") or sj.get("domaine", "tech"), Path(sys.argv[2] if len(sys.argv) > 2 else "/tmp/cover.jpg"))
