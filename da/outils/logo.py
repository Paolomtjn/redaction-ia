"""
Génère le logo du média (SVG vectorisé, sans dépendance à la police) et ses variantes PNG.
Le nom vient de docs/data/media.json : changer de nom = relancer ce script.
    python da/outils/logo.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[2]
POLICES = ROOT / "video" / "polices"
SORTIE = ROOT / "docs" / "assets" / "logo"
ENCRE, PAPIER, ROUGE = "#16130F", "#F4EFE6", "#D7381B"


def chemin_texte(texte: str, police: Path, taille: float, x0: float = 0, y0: float = 0, approche: float = -0.012):
    """Renvoie (path_d, largeur) du texte vectorisé, ligne de base en y0."""
    f = TTFont(police)
    gs = f.getGlyphSet()
    cmap = f.getBestCmap()
    upm = f["head"].unitsPerEm
    k = taille / upm
    # crénage simple (paires de la table GPOS « kern » via feaLib non dispo : on lit la table kern si elle existe)
    d_total, x = [], x0
    noms = [cmap.get(ord(c)) for c in texte]
    for i, n in enumerate(noms):
        if n is None:
            continue
        pen = SVGPathPen(gs)
        tp = TransformPen(pen, (k, 0, 0, -k, x, y0))
        gs[n].draw(tp)
        d_total.append(pen.getCommands())
        x += gs[n].width * k + approche * taille
    return " ".join(d_total), x - x0 - approche * taille


def metriques(police: Path, taille: float):
    f = TTFont(police)
    upm = f["head"].unitsPerEm
    os2 = f["OS/2"]
    return os2.sCapHeight * taille / upm, os2.sxHeight * taille / upm


def logo_svg(nom: str, couleur_texte: str, fond: str | None = None, taille: float = 200) -> tuple[str, float, float]:
    police = POLICES / "Fraunces-Display.ttf"
    cap, xh = metriques(police, taille)
    marge = taille * 0.18
    base = marge + cap
    d, w = chemin_texte(nom, police, taille, marge, base)
    # le « point » : un carré vermillon posé sur la ligne de base (le coup, le point final)
    cote = taille * 0.17
    px = marge + w + taille * 0.045
    W = px + cote + marge
    H = base + taille * 0.24 + marge * 0.6
    fond_svg = f'<rect width="100%" height="100%" fill="{fond}"/>' if fond else ""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.1f} {H:.1f}" width="{W:.0f}" height="{H:.0f}">'
           f'<title>{nom}</title>{fond_svg}<path d="{d}" fill="{couleur_texte}"/>'
           f'<rect x="{px:.1f}" y="{base - cote:.1f}" width="{cote:.1f}" height="{cote:.1f}" fill="{ROUGE}"/></svg>')
    return svg, W, H


def monogramme_svg(nom: str, fond: str, lettre: str, rond: bool = True, taille: int = 1000) -> str:
    police = POLICES / "Fraunces-Display.ttf"
    t = taille * 0.62
    cap, _ = metriques(police, t)
    d, w = chemin_texte(nom[0].upper(), police, t, 0, 0, 0)
    cote = t * 0.17
    gap = t * 0.05
    total = w + gap + cote
    x0 = (taille - total) / 2
    y0 = (taille + cap) / 2
    d, _ = chemin_texte(nom[0].upper(), police, t, x0, y0, 0)
    forme = f'<circle cx="{taille/2}" cy="{taille/2}" r="{taille/2}" fill="{fond}"/>' if rond else f'<rect width="{taille}" height="{taille}" fill="{fond}"/>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {taille} {taille}" width="{taille}" height="{taille}">{forme}'
            f'<path d="{d}" fill="{lettre}"/><rect x="{x0 + w + gap:.1f}" y="{y0 - cote:.1f}" width="{cote:.1f}" height="{cote:.1f}" fill="{ROUGE}"/></svg>')


def png(svg_path: Path, png_path: Path, largeur: int, fond: str | None = None) -> None:
    from playwright.sync_api import sync_playwright
    svg = svg_path.read_text()
    import re
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
    h = round(largeur * vb[3] / vb[2])
    html = f'<html><body style="margin:0;background:{fond or "transparent"}"><img src="{svg_path.as_uri()}" style="width:{largeur}px;height:{h}px;display:block"></body></html>'
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome")
        pg = b.new_page(viewport={"width": largeur, "height": h})
        tmp = png_path.with_suffix(".tmp.html")
        tmp.write_text(html)
        pg.goto(tmp.as_uri())
        pg.screenshot(path=str(png_path), omit_background=fond is None)
        tmp.unlink()
        b.close()


def main() -> None:
    nom = json.loads((ROOT / "docs" / "data" / "media.json").read_text())["nom"]
    SORTIE.mkdir(parents=True, exist_ok=True)
    fichiers = {
        "logo-clair.svg": logo_svg(nom, ENCRE)[0],
        "logo-sombre.svg": logo_svg(nom, PAPIER)[0],
        "logo-sur-papier.svg": logo_svg(nom, ENCRE, PAPIER)[0],
        "logo-sur-encre.svg": logo_svg(nom, PAPIER, ENCRE)[0],
        "avatar.svg": monogramme_svg(nom, ENCRE, PAPIER),
        "avatar-clair.svg": monogramme_svg(nom, PAPIER, ENCRE),
        "favicon.svg": monogramme_svg(nom, ENCRE, PAPIER, rond=False, taille=64),
    }
    for n, s in fichiers.items():
        (SORTIE / n).write_text(s)
    png(SORTIE / "logo-clair.svg", SORTIE / "logo-clair.png", 1600)
    png(SORTIE / "logo-sombre.svg", SORTIE / "logo-sombre.png", 1600)
    png(SORTIE / "logo-sur-papier.svg", SORTIE / "logo-sur-papier.png", 1600)
    png(SORTIE / "logo-sur-encre.svg", SORTIE / "logo-sur-encre.png", 1600)
    png(SORTIE / "avatar.svg", SORTIE / "avatar.png", 1000)
    png(SORTIE / "avatar-clair.svg", SORTIE / "avatar-clair.png", 1000)
    png(SORTIE / "avatar.svg", SORTIE / "icone-512.png", 512)
    png(SORTIE / "favicon.svg", SORTIE / "apple-touch-icon.png", 180)
    print("Logo généré pour", nom, "→", SORTIE)


if __name__ == "__main__":
    main()
