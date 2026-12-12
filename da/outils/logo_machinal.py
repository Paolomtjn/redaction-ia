"""
Logo de Machinal, direction artistique « Rotative » (piste A, décembre 2026).

Le nom en Big Shoulders (capitales, graisse 880) barré d'un trait de surligneur
jaune dessiné à la main : une bande aux bords irréguliers, légèrement penchée,
qui s'effiloche à la fin comme un vrai feutre. Sur fond sombre, la partie des
lettres couverte par le jaune passe à l'encre (comme un mot surligné).

Tout le texte est converti en tracés (fontTools) : les SVG s'affichent sans la police.
Les PNG sont rendus par Chrome headless.

    ~/media-ia/.venv/bin/python da/outils/logo_machinal.py
"""
from __future__ import annotations

import json
import math
import random
import re
import shutil
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parents[2]
POLICE = ROOT / "video" / "polices" / "machinal" / "BigShoulders-VF.ttf"
SORTIE = ROOT / "docs" / "assets" / "logo"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# Couleurs de la piste A « Rotative »
BLEU = "#10243F"       # fond bleu de Prusse
PROFOND = "#0A1729"
PAPIER = "#F2F1EC"
ENCRE = "#14181F"
JAUNE = "#EEFF41"      # surligneur : ce qui compte
GRAISSE = 880


@lru_cache(maxsize=None)
def police(graisse: int = GRAISSE) -> TTFont:
    f = TTFont(POLICE)
    return instancer.instantiateVariableFont(f, {"wght": graisse, "opsz": 72})


def crenage(f: TTFont) -> dict[tuple[str, str], int]:
    """Paires de crénage lues dans la table GPOS (PairPos formats 1 et 2)."""
    paires: dict[tuple[str, str], int] = {}
    if "GPOS" not in f:
        return paires
    gpos = f["GPOS"].table
    for lk in gpos.LookupList.Lookup:
        for st in lk.SubTable:
            if lk.LookupType == 9:
                st = st.ExtSubTable
            if getattr(st, "LookupType", lk.LookupType) != 2:
                continue
            premiers = st.Coverage.glyphs
            if st.Format == 1:
                for g1, ps in zip(premiers, st.PairSet):
                    for pv in ps.PairValueRecord:
                        v = getattr(pv.Value1, "XAdvance", 0) or 0
                        paires.setdefault((g1, pv.SecondGlyph), v)
            elif st.Format == 2:
                c1, c2 = st.ClassDef1.classDefs, st.ClassDef2.classDefs
                tous2 = set(f.getGlyphOrder())
                for g1 in premiers:
                    rec = st.Class1Record[c1.get(g1, 0)]
                    for g2 in tous2:
                        v = getattr(rec.Class2Record[c2.get(g2, 0)].Value1, "XAdvance", 0) or 0
                        if v:
                            paires.setdefault((g1, g2), v)
    return paires


@lru_cache(maxsize=None)
def table_crenage() -> dict:
    return crenage(police())


def texte_en_traces(texte: str, taille: float, x0: float, y0: float, approche: float = 0.0) -> tuple[str, float]:
    """Renvoie (path d, largeur) du texte vectorisé, ligne de base en y0."""
    f = police()
    gs, cmap = f.getGlyphSet(), f.getBestCmap()
    k = taille / f["head"].unitsPerEm
    kern = table_crenage()
    noms = [cmap[ord(c)] for c in texte]
    d, x = [], x0
    for i, n in enumerate(noms):
        pen = SVGPathPen(gs)
        gs[n].draw(TransformPen(pen, (k, 0, 0, -k, x, y0)))
        d.append(pen.getCommands())
        x += gs[n].width * k
        if i < len(noms) - 1:
            x += kern.get((n, noms[i + 1]), 0) * k + approche * taille
    return " ".join(d), x - x0


def hauteur_capitale(taille: float) -> float:
    f = police()
    return f["OS/2"].sCapHeight * taille / f["head"].unitsPerEm


def trait_surligneur(x: float, y: float, l: float, h: float, graine: int = 7, pente: float = -1.6) -> str:
    """Bande de feutre dessinée : bords qui ondulent, attaque arrondie et
    appuyée, fin effilochée en quelques fibres. Renvoie un path d."""
    r = random.Random(graine)
    n = 26
    haut, bas = [], []
    for i in range(n + 1):
        t = i / n
        px = x + t * l
        onde = math.sin(t * math.pi * 1.3 + 0.4) * h * 0.035
        haut.append((px, y + onde + r.uniform(-1, 1) * h * 0.028))
        bas.append((px, y + h + onde * 0.6 + r.uniform(-1, 1) * h * 0.03))
    # fin effilochée : la bande se sépare en fibres de longueurs différentes
    fibres = 5
    fin = []
    for j in range(fibres + 1):
        ty = j / fibres
        py = y + ty * h + r.uniform(-0.03, 0.03) * h
        lon = l + h * (0.16 + 0.34 * r.random()) * (1.0 if j % 2 == 0 else 0.45)
        fin.append((x + lon, py))
    # attaque : légèrement en biais et arrondie (le feutre se pose)
    d = [f"M{haut[0][0] + h * 0.10:.1f},{haut[0][1]:.1f}"]
    for px, py in haut[1:]:
        d.append(f"L{px:.1f},{py:.1f}")
    for j, (px, py) in enumerate(fin):
        if j == 0:
            d.append(f"L{px:.1f},{py:.1f}")
            continue
        # creux entre deux fibres
        cx = x + l + h * (0.00 + 0.04 * r.random())
        cy = (fin[j - 1][1] + py) / 2
        d.append(f"L{cx:.1f},{cy:.1f} L{px:.1f},{py:.1f}")
    for px, py in reversed(bas[:-1]):
        d.append(f"L{px:.1f},{py:.1f}")
    x0b, y0b = bas[0]
    d.append(f"Q{x - h * 0.06:.1f},{y0b - h * 0.05:.1f} {x - h * 0.02:.1f},{y + h * 0.5:.1f}")
    d.append(f"Q{x - h * 0.01:.1f},{haut[0][1] + h * 0.04:.1f} {haut[0][0] + h * 0.10:.1f},{haut[0][1]:.1f} Z")
    cx, cy = x + l / 2, y + h / 2
    return " ".join(d), f"rotate({pente} {cx:.1f} {cy:.1f})"


def composer(texte_d: str, bande_d: str, bande_tr: str, couleur: str, sur_sombre: bool, id_: str) -> str:
    """Texte + surligneur. Sur fond sombre, les lettres passent à l'encre sous le jaune."""
    if sur_sombre:
        return (f'<defs><clipPath id="{id_}"><path d="{bande_d}" transform="{bande_tr}"/></clipPath></defs>'
                f'<path d="{texte_d}" fill="{couleur}"/>'
                f'<path d="{bande_d}" transform="{bande_tr}" fill="{JAUNE}"/>'
                f'<path d="{texte_d}" fill="{ENCRE}" clip-path="url(#{id_})"/>')
    return (f'<path d="{bande_d}" transform="{bande_tr}" fill="{JAUNE}"/>'
            f'<path d="{texte_d}" fill="{couleur}"/>')


def logo_svg(nom: str, couleur: str, fond: str | None, sur_sombre: bool, taille: float = 240) -> str:
    texte = nom.upper()
    cap = hauteur_capitale(taille)
    marge_x, marge_y = taille * 0.26, taille * 0.24
    base = marge_y + cap
    d, w = texte_en_traces(texte, taille, marge_x, base, approche=0.012)
    # le trait couvre la moitié basse des lettres et déborde des deux côtés
    hb = cap * 0.56
    bande, tr = trait_surligneur(marge_x - taille * 0.09, base - hb * 0.86, w + taille * 0.13, hb, graine=11)
    W, H = marge_x * 2 + w, base + marge_y
    fond_svg = f'<rect width="100%" height="100%" fill="{fond}"/>' if fond else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.1f} {H:.1f}" width="{W:.0f}" height="{H:.0f}">'
            f'<title>{nom}</title>{fond_svg}{composer(d, bande, tr, couleur, sur_sombre, "s")}</svg>')


def monogramme_svg(nom: str, fond: str, lettre: str, sur_sombre: bool, rond: bool = False, taille: int = 1000) -> str:
    """« M » surligné, centré, pensé pour un recadrage rond (TikTok, 110 px)."""
    t = taille * 0.70
    cap = hauteur_capitale(t)
    _, w = texte_en_traces(nom[0].upper(), t, 0, 0)
    x0 = (taille - w) / 2
    base = (taille + cap) / 2 + taille * 0.01
    d, _ = texte_en_traces(nom[0].upper(), t, x0, base)
    hb = cap * 0.44
    bande, tr = trait_surligneur(x0 - taille * 0.09, base - hb * 1.30, w + taille * 0.13, hb, graine=5, pente=-4)
    forme = (f'<circle cx="{taille/2}" cy="{taille/2}" r="{taille/2}" fill="{fond}"/>' if rond
             else f'<rect width="{taille}" height="{taille}" fill="{fond}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {taille} {taille}" width="{taille}" height="{taille}">'
            f'<title>{nom}</title>{forme}{composer(d, bande, tr, lettre, sur_sombre, "m")}</svg>')


def trait_svg() -> str:
    """Le trait seul, étirable (preserveAspectRatio="none") : utilisé par le site en CSS."""
    l, h = 1000.0, 120.0
    d, tr = trait_surligneur(14, 10, l - 90, h - 20, graine=11, pente=-0.8)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {l:.0f} {h:.0f}" preserveAspectRatio="none">'
            f'<path d="{d}" transform="{tr}" fill="{JAUNE}"/></svg>')


def rendre_png(svgs: list[tuple[Path, Path, int]]) -> None:
    """Rend chaque SVG en PNG (largeur donnée) avec Chrome headless, fond transparent."""
    with tempfile.TemporaryDirectory(prefix="logo-machinal-") as tmp:
        tmp = Path(tmp)
        for svg_path, png_path, largeur in svgs:
            vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', svg_path.read_text()).group(1).split()]
            h = round(largeur * vb[3] / vb[2])
            html = tmp / "p.html"
            html.write_text(f'<html><body style="margin:0;background:transparent;overflow:hidden">'
                            f'<img src="{svg_path.as_uri()}" style="width:{largeur}px;height:{h}px;display:block"></body></html>')
            sortie = tmp / "p.png"
            subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                            "--default-background-color=00000000", "--force-device-scale-factor=1",
                            f"--user-data-dir={tmp / 'profil'}",
                            f"--window-size={largeur},{h}", f"--screenshot={sortie}", html.as_uri()],
                           check=True, capture_output=True, timeout=60)
            shutil.move(sortie, png_path)


def main() -> None:
    nom = json.loads((ROOT / "docs" / "data" / "media.json").read_text())["nom"]
    SORTIE.mkdir(parents=True, exist_ok=True)
    fichiers = {
        "logo-clair.svg": logo_svg(nom, ENCRE, None, False),           # pour fonds clairs
        "logo-sombre.svg": logo_svg(nom, PAPIER, None, True),          # pour fonds sombres
        "logo-sur-papier.svg": logo_svg(nom, ENCRE, PAPIER, False),
        "logo-sur-encre.svg": logo_svg(nom, PAPIER, BLEU, True),       # fond bleu de Prusse
        "avatar.svg": monogramme_svg(nom, BLEU, PAPIER, True),
        "avatar-clair.svg": monogramme_svg(nom, PAPIER, ENCRE, False),
        "favicon.svg": monogramme_svg(nom, BLEU, PAPIER, True, taille=64),
        "trait.svg": trait_svg(),
    }
    for n, s in fichiers.items():
        (SORTIE / n).write_text(s)
    S = SORTIE
    rendre_png([
        (S / "logo-clair.svg", S / "logo-clair.png", 1600),
        (S / "logo-sombre.svg", S / "logo-sombre.png", 1600),
        (S / "logo-sur-papier.svg", S / "logo-sur-papier.png", 1600),
        (S / "logo-sur-encre.svg", S / "logo-sur-encre.png", 1600),
        (S / "avatar.svg", S / "avatar.png", 1000),
        (S / "avatar-clair.svg", S / "avatar-clair.png", 1000),
    ])
    # petites icônes : réduction de l'avatar 1000 px (Chrome headless gère mal les très petites fenêtres)
    from PIL import Image
    grand = Image.open(S / "avatar.png").convert("RGB")
    for nom_png, cote in (("icone-512.png", 512), ("apple-touch-icon.png", 180)):
        grand.resize((cote, cote), Image.LANCZOS).save(S / nom_png, optimize=True)
    print("Logo généré pour", nom, "→", SORTIE)


if __name__ == "__main__":
    main()
