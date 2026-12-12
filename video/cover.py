"""
Cover (image de couverture) d'une vidéo, 1080×1920.
Pensée pour la grille du profil TikTok, qui recadre au centre en 3:4 (1080×1440) :
tout l'essentiel (domaine, titre court, chiffre) tient dans cette zone centrale.
Toutes les covers partagent la même construction → la grille du profil est cohérente.
Clés utiles dans l'en-tête du script.md : cover (titre court), cover_chiffre, cover_fond (encre = bleu de Prusse, par défaut | papier).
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
    fond = m.get("cover_fond", "encre")
    # Charte Machinal « Rotative » : bleu de Prusse par défaut (« encre » et l'ancien « rouge » y mènent), papier en option.
    # Un seul élément jaune : le chiffre s'il existe, sinon un trait de surligneur sous le titre.
    if fond == "papier":
        bg, txt, acc, gris, jaune_txt = "#F2F1EC", "#14181F", "#14181F", "#5B6B80", False
    else:
        bg, txt, acc, gris, jaune_txt = "#10243F", "#F2F1EC", "#EEFF41", "#8FA3BF", True
    trait = "" if chiffre else ('<div style="width:46%;height:.2em;margin-top:.16em;background:#EEFF41;border-radius:.1em .04em .12em .03em;'
                                'transform:rotate(-2deg);opacity:.95"></div>')
    taille = 160 if len(titre) < 28 else 132 if len(titre) < 48 else 108
    chiffre_html = ""
    if chiffre:
        surl = "" if jaune_txt else "background:linear-gradient(transparent 55%,#EEFF41 55%,#EEFF41 90%,transparent 90%);"
        chiffre_html = (f'<div style="position:absolute;left:66px;top:{470 + (300 - taille_ch) // 2}px;white-space:nowrap;'
                        f'font:880 {taille_ch}px/.86 BigShoulders;color:{acc};{surl}">{C.esc(chiffre)}</div>')
    html_ = f"""
    <div class="calque" data-id="cover" style="position:relative;width:1080px;height:1920px;background:{bg};color:{txt};overflow:hidden">
      <div style="position:absolute;left:72px;right:72px;top:300px;height:1;border-top:3px solid {txt}"></div>
      <div style="position:absolute;left:72px;top:334px;font:500 34px/1 Martian;letter-spacing:.06em;text-transform:uppercase;color:{gris}">▸ {C.esc(THEMES.get(domaine, ''))}</div>
      <div style="position:absolute;right:72px;top:326px;font:880 48px/1 BigShoulders;text-transform:uppercase;letter-spacing:.01em">{C.esc(MEDIA['nom'])}</div>
      {chiffre_html}
      <div style="position:absolute;left:72px;right:72px;top:{820 if chiffre else 520}px;bottom:{290}px;display:flex;align-items:{'flex-start' if chiffre else 'center'}">
        <div><div style="font-family:BigShoulders;font-weight:850;font-size:{taille}px;line-height:.9;text-transform:uppercase;text-wrap:balance">{C.inline(titre)}</div>{trait}</div>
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
