"""
Dessin des éléments graphiques (« calques ») avec Chrome.

Chaque élément de la vidéo (titre, chiffre, carte, capture d'article, sous-titres…)
est mis en page en HTML/CSS avec la charte du média, puis photographié par Chrome
avec un fond transparent. Python se charge ensuite de les animer image par image.
Avantage : une typographie parfaite (crénage, ligatures, césure), des cartes en
vectoriel bien lissées, et des règles de mise en page faciles à modifier (CSS).
"""
from __future__ import annotations

import base64
import html
import io
import json
import math
import re
from pathlib import Path

from PIL import Image

ICI = Path(__file__).resolve().parent
ROOT = ICI.parent
POLICES = ROOT / "docs" / "assets" / "fonts"
W, H = 1080, 1920
X0, LARGEUR = 72, 864           # zone utile : de x=72 à x=936 (à droite : les boutons TikTok)

PALETTE = {
    "papier": "#F4EFE6", "papier2": "#ECE5D8", "papier3": "#E2D9C8", "blanc": "#FBF8F2",
    "encre": "#16130F", "encre2": "#3B352D", "gris": "#7C7366", "filet": "#D8CFBF",
    "rouge": "#D7381B", "bleu": "#1F3B5C",
}

CSS = f"""
@font-face {{ font-family: Fraunces; src: url("{(POLICES / 'Fraunces.ttf').as_uri()}"); font-weight: 100 900; }}
@font-face {{ font-family: Fraunces; src: url("{(POLICES / 'Fraunces-Italic.ttf').as_uri()}"); font-weight: 100 900; font-style: italic; }}
@font-face {{ font-family: Schibsted; src: url("{(POLICES / 'SchibstedGrotesk.ttf').as_uri()}"); font-weight: 400 900; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ background: transparent; width: {W}px; }}
body {{ font-family: Schibsted, sans-serif; color: var(--t); -webkit-font-smoothing: antialiased; text-rendering: geometricPrecision; }}
:root {{ {' '.join(f'--{k}: {v};' for k, v in PALETTE.items())} --t: var(--encre); --t2: var(--encre2); --fond: var(--papier); }}
.sombre {{ --t: var(--papier); --t2: #CFC6B7; --fond: var(--encre); --filet: #3B352D; --gris: #A89F90; }}
.c {{ position: absolute; left: {X0}px; width: {LARGEUR}px; }}
.pile {{ position: absolute; top: 0; left: 0; width: {W}px; }}
.pile > .c {{ position: relative; }}
body.isole .calque:not(.solo) {{ visibility: hidden !important; }}
body.isole .calque.solo, body.isole .calque.solo * {{ visibility: visible; }}
.serif {{ font-family: Fraunces, serif; font-variation-settings: "SOFT" 0, "WONK" 0; }}
.kicker {{ font: 700 38px/1.1 Schibsted; color: var(--rouge); letter-spacing: -0.005em; }}
.titre {{ font-family: Fraunces; font-weight: 650; font-size: 104px; line-height: .98; letter-spacing: -0.025em; font-variation-settings: "opsz" 144, "SOFT" 0, "WONK" 0; text-wrap: balance; }}
.titre .pt {{ display: inline-block; width: .16em; height: .16em; background: var(--rouge); margin-left: .06em; }}
.ligne {{ display: block; }}
.chiffre {{ font-family: Fraunces; font-weight: 800; line-height: .86; letter-spacing: -0.045em; font-variation-settings: "opsz" 144, "SOFT" 0, "WONK" 0; font-variant-numeric: lining-nums; white-space: nowrap; }}
.legende {{ font-family: Fraunces; font-weight: 420; font-size: 54px; line-height: 1.14; letter-spacing: -0.01em; font-variation-settings: "opsz" 36; color: var(--t); text-wrap: pretty; }}
.legende b {{ font-weight: 650; }}
.source {{ font: 500 29px/1.3 Schibsted; color: var(--gris); }}
.source b {{ color: var(--t2); font-weight: 700; }}
.citation {{ font-family: Fraunces; font-style: italic; font-weight: 430; font-size: 66px; line-height: 1.12; letter-spacing: -0.015em; font-variation-settings: "opsz" 72; text-wrap: pretty; }}
.guillemet {{ font-family: Fraunces; font-weight: 800; font-size: 260px; line-height: .7; color: var(--rouge); height: 130px; }}
.auteur {{ font: 700 36px/1.2 Schibsted; }}
.auteur span {{ display: block; font-weight: 500; color: var(--gris); font-size: 30px; margin-top: 4px; }}
.texte-cle {{ font-family: Fraunces; font-weight: 560; font-size: 82px; line-height: 1.04; letter-spacing: -0.02em; font-variation-settings: "opsz" 120; text-wrap: balance; }}
.texte-cle em {{ font-style: italic; color: var(--rouge); font-weight: 560; }}
.carte-article {{ background: var(--blanc); border-radius: 14px; box-shadow: 0 30px 60px -20px rgba(22,19,15,.45), 0 0 0 1px rgba(22,19,15,.06); overflow: hidden; width: {LARGEUR}px; }}
.carte-article .tete {{ display: flex; align-items: center; gap: 16px; padding: 26px 30px 0; }}
.carte-article .media {{ font: 800 34px/1 Schibsted; letter-spacing: -0.01em; color: var(--encre); }}
.carte-article .date {{ font: 500 26px/1 Schibsted; color: var(--gris); margin-left: auto; }}
.carte-article .fav {{ width: 40px; height: 40px; border-radius: 8px; object-fit: cover; }}
.carte-article .h {{ font-family: Fraunces; font-weight: 640; font-size: 54px; line-height: 1.06; letter-spacing: -0.018em; color: var(--encre); padding: 20px 30px 26px; font-variation-settings: "opsz" 72; text-wrap: balance; }}
.carte-article .img {{ width: 100%; aspect-ratio: 2/1; object-fit: cover; display: block; }}
.carte-article .chapo {{ font-family: Fraunces; font-weight: 400; font-size: 33px; line-height: 1.3; color: var(--encre2); padding: 0 30px 24px; font-variation-settings: "opsz" 24; border-top: 2px solid var(--filet); margin: 0 30px; padding: 20px 0 22px; }}
.carte-article .url {{ font: 500 24px/1 Schibsted; color: var(--gris); padding: 0 30px 26px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
mark {{ background: linear-gradient(transparent 58%, rgba(215,56,27,.35) 58%); color: inherit; }}
.etape {{ display: flex; gap: 26px; align-items: flex-start; }}
.etape .n {{ flex: none; width: 76px; height: 76px; border-radius: 50%; background: var(--encre); color: var(--papier); font: 700 40px/76px Fraunces; text-align: center; }}
.sombre .etape .n {{ background: var(--papier); color: var(--encre); }}
.etape .n.r {{ background: var(--rouge); color: #fff; }}
.etape .t {{ font-family: Fraunces; font-weight: 600; font-size: 50px; line-height: 1.08; letter-spacing: -0.012em; padding-top: 6px; font-variation-settings: "opsz" 48; }}
.etape .t small {{ display: block; font: 500 31px/1.25 Schibsted; color: var(--t2); margin-top: 8px; letter-spacing: 0; }}
.fleche {{ width: 76px; height: 54px; display: flex; justify-content: center; }}
.fleche i {{ width: 4px; background: var(--filet); }}
.point {{ display: flex; gap: 24px; align-items: baseline; font-family: Fraunces; font-weight: 560; font-size: 52px; line-height: 1.1; letter-spacing: -0.01em; font-variation-settings: "opsz" 48; }}
.point::before {{ content: ""; flex: none; width: 22px; height: 22px; background: var(--rouge); transform: translateY(-8px); }}
.barre-lab {{ display: flex; justify-content: space-between; align-items: baseline; font: 700 36px/1.2 Schibsted; margin-bottom: 12px; }}
.barre-lab .v {{ font: 800 64px/1 Fraunces; letter-spacing: -0.03em; font-variation-settings: "opsz" 96; }}
.barre {{ height: 46px; background: var(--encre); }}
.sombre .barre {{ background: var(--papier); }}
.barre.r {{ background: var(--rouge); }}
.date-chrono {{ display: grid; grid-template-columns: 210px 1fr; gap: 28px; align-items: baseline; }}
.date-chrono .an {{ font: 800 72px/1 Fraunces; letter-spacing: -0.03em; color: var(--rouge); font-variation-settings: "opsz" 96; }}
.date-chrono .ev {{ font-family: Fraunces; font-weight: 500; font-size: 46px; line-height: 1.1; font-variation-settings: "opsz" 36; }}
.sous-titre {{ font: 800 66px/1.16 Schibsted; letter-spacing: -0.018em; text-wrap: balance; }}
.sous-titre span {{ display: inline; padding: 0 .06em; margin: 0 -.06em; border-radius: 4px; }}
.sous-titre span.k .kk {{ background: var(--rouge); color: #fff; padding: 0 .06em; margin: 0 -.06em; border-radius: 4px; box-decoration-break: clone; -webkit-box-decoration-break: clone; }}
.sous-titre.ombre {{ color: #fff; text-shadow: 0 2px 4px rgba(0,0,0,.55), 0 4px 22px rgba(0,0,0,.45); }}
.sous-titre.ombre span.k .kk {{ text-shadow: none; }}
.bandeau-fc {{ background: var(--papier); padding: 30px 34px 34px; border-radius: 6px; box-shadow: 0 24px 60px -20px rgba(0,0,0,.6); border-left: 12px solid var(--rouge); box-sizing: border-box; }}
.titre-fc {{ font-family: Fraunces; font-weight: 650; font-size: 64px; line-height: 1.02; letter-spacing: -0.02em; color: var(--encre); font-variation-settings: "opsz" 96, "SOFT" 0, "WONK" 0; text-wrap: balance; margin-top: 10px; }}
.carte-incruste {{ background: var(--papier); padding: 40px 40px 34px; border-radius: 8px; box-shadow: 0 30px 70px -20px rgba(0,0,0,.6); box-sizing: border-box; }}
.carte-incruste > * {{ position: relative !important; left: 0 !important; top: 0 !important; width: auto !important; }}
.marque.sur-video {{ text-shadow: 0 2px 12px rgba(0,0,0,.5); }}
.marque {{ font: 650 44px/1 Fraunces; letter-spacing: -0.02em; font-variation-settings: "opsz" 72, "SOFT" 0, "WONK" 0; white-space: nowrap; }}
.marque i {{ display: inline-block; width: .17em; height: .17em; background: var(--rouge); margin-left: .05em; }}
.domaine {{ font: 700 30px/1 Schibsted; color: var(--rouge); white-space: nowrap; }}
.legende-carte {{ font: 700 32px/1.2 Schibsted; display: flex; gap: 26px; flex-wrap: wrap; }}
.legende-carte span::before {{ content: ""; display: inline-block; width: 24px; height: 24px; background: var(--rouge); margin-right: 10px; vertical-align: -3px; }}
.legende-carte span.b::before {{ background: var(--encre); }}
.fin-titre {{ font-family: Fraunces; font-weight: 650; font-size: 150px; line-height: .95; letter-spacing: -0.03em; font-variation-settings: "opsz" 144, "SOFT" 0, "WONK" 0; }}
.fin-titre i {{ display: inline-block; width: .16em; height: .16em; background: var(--rouge); margin-left: .05em; }}
.fin-base {{ font-family: Fraunces; font-style: italic; font-weight: 420; font-size: 52px; line-height: 1.15; color: var(--t2); }}
.fin-src {{ font: 500 28px/1.35 Schibsted; color: var(--gris); }}
.fin-src b {{ color: var(--t); }}
.mention-ia {{ font: 600 28px/1.3 Schibsted; color: var(--t2); border: 2px solid var(--filet); border-radius: 8px; padding: 14px 18px; display: inline-block; }}
"""


def esc(s: str) -> str:
    return html.escape(str(s or ""), quote=True)


def inline(s: str) -> str:
    """Mise en forme légère dans les textes du script : **gras**, *italique*, ==surligné==."""
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\*(.+?)\*", r"<em>\1</em>", s)
    s = re.sub(r"==(.+?)==", r"<mark>\1</mark>", s)
    return s


class Atelier:
    """Ouvre Chrome une fois, et « photographie » des morceaux de HTML."""

    def __init__(self) -> None:
        from playwright.sync_api import sync_playwright

        self._pw = sync_playwright().start()
        self._b = self._pw.chromium.launch(channel="chrome", args=["--font-render-hinting=none", "--disable-lcd-text"])
        self.page = self._b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        self._tmp = ICI / ".atelier.html"

    def fermer(self) -> None:
        try:
            self._b.close()
            self._pw.stop()
        finally:
            self._tmp.unlink(missing_ok=True)

    def rendre(self, corps: str, sombre: bool = False, mesurer: str | None = None) -> list[dict]:
        """Rend une page contenant des éléments .calque[data-id] ; renvoie pour chacun son image et sa position.
        mesurer : sélecteur CSS d'éléments internes dont on veut aussi les rectangles (ex. les mots d'un sous-titre)."""
        page_html = f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body class='{'sombre' if sombre else ''}'>{corps}</body></html>"
        self._tmp.write_text(page_html, encoding="utf-8")
        self.page.goto(self._tmp.as_uri())
        self.page.evaluate("document.fonts.ready")
        self.page.wait_for_function("Array.from(document.images).every(i => i.complete)", timeout=15000)
        infos = self.page.evaluate(
            """(sel) => Array.from(document.querySelectorAll('.calque')).map(el => {
                const r = el.getBoundingClientRect();
                const sous = sel ? Array.from(el.querySelectorAll(sel)).map(s => { const q = s.getClientRects();
                    return Array.from(q).map(x => ({x: x.left - r.left, y: x.top - r.top, w: x.width, h: x.height, i: +s.dataset.i, k: s.classList.contains('k')})); }).flat() : [];
                return {id: el.dataset.id, x: r.left, y: r.top, w: r.width, h: r.height, sous};
            })""",
            mesurer,
        )
        out = []
        PAD = 24
        for inf in infos:
            self.page.evaluate("""(id) => { document.body.classList.add('isole');
                document.querySelectorAll('.calque').forEach(e => e.classList.toggle('solo', e.dataset.id === id)); }""", inf["id"])
            x0 = max(0, inf["x"] - PAD)
            y0 = max(0, inf["y"] - PAD)
            clip = {"x": x0, "y": y0, "width": min(W - x0, inf["w"] + 2 * PAD), "height": inf["h"] + 2 * PAD}
            png = self.page.screenshot(clip=clip, omit_background=True, animations="disabled", full_page=True)
            img = Image.open(io.BytesIO(png)).convert("RGBA")
            bbox = img.getbbox()
            dx, dy = x0, y0
            if bbox:
                img = img.crop(bbox)
                dx, dy = x0 + bbox[0], y0 + bbox[1]
            sous = [{**s_, "x": s_["x"] + inf["x"] - dx, "y": s_["y"] + inf["y"] - dy} for s_ in inf["sous"]]
            out.append({**inf, "x": dx, "y": dy, "w": img.width, "h": img.height, "sous": sous, "img": img})
        self.page.evaluate("document.body.classList.remove('isole')")
        return out


def image_data_uri(chemin_ou_octets) -> str:
    if isinstance(chemin_ou_octets, (bytes, bytearray)):
        b = bytes(chemin_ou_octets)
    else:
        b = Path(chemin_ou_octets).read_bytes()
    typ = "png" if b[:4] == b"\x89PNG" else "jpeg"
    return f"data:image/{typ};base64,{base64.b64encode(b).decode()}"


# ------------------------------------------------------------------
# Cartes (Natural Earth, domaine public) dessinées en SVG
# ------------------------------------------------------------------
_PAYS = None
ZONES = {  # lon_min, lat_min, lon_max, lat_max
    "monde": (-170, -58, 190, 84),
    "europe": (-12, 34, 34, 71),
    "france": (-5.5, 41.2, 10, 51.3),
    "usa": (-126, 23, -66, 50),
    "amerique": (-130, -56, -34, 60),
    "asie": (60, -10, 150, 55),
    "afrique": (-20, -36, 55, 38),
    "moyen-orient": (25, 12, 63, 42),
}


def pays_geo():
    global _PAYS
    if _PAYS is None:
        _PAYS = json.loads((ICI / "donnees" / "pays.json").read_text(encoding="utf-8"))
    return _PAYS


def carte_svg(zone: str, rouges: list[str], bleus: list[str], points: list[tuple[str, float, float]], largeur: int = LARGEUR, sombre: bool = False):
    """Renvoie (svg_base, {iso: svg_pays_rouge}, svg_points, hauteur). Projection équirectangulaire corrigée (cos lat)."""
    lon0, lat0, lon1, lat1 = ZONES.get(zone, ZONES["monde"])
    latm = math.radians((lat0 + lat1) / 2)
    kx = math.cos(latm) if zone != "monde" else 0.82
    w_geo = (lon1 - lon0) * kx
    h_geo = lat1 - lat0
    hmax = 620
    s = min(largeur / w_geo, hmax / h_geo)
    if w_geo * s < largeur:  # on élargit la zone pour remplir toute la largeur (pas de bords coupés)
        extra = (largeur / s - w_geo) / kx / 2
        lon0, lon1 = lon0 - extra, lon1 + extra
        w_geo = (lon1 - lon0) * kx
    hauteur = int(h_geo * s)
    ox = 0

    def proj(lon, lat):
        return (ox + (lon - lon0) * kx * s, (lat1 - lat) * s)

    def chemin(geom_type, coords):
        polys = coords if geom_type == "MultiPolygon" else [coords]
        d = []
        for poly in polys:
            for anneau in poly:
                if not anneau:
                    continue
                lons = [p[0] for p in anneau]
                if max(lons) < lon0 - 30 or min(lons) > lon1 + 30:
                    continue
                pts = [proj(lon, lat) for lon, lat in anneau]
                d.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z")
        return "".join(d)

    fond = "#2B2620" if sombre else "#E2D9C8"
    trait = "#16130F" if sombre else "#F4EFE6"
    base, couches = [], {}
    for p in pays_geo():
        d = chemin(p["type"], p["coords"])
        if not d:
            continue
        coul = "#16130F" if p["iso"] in bleus and not sombre else ("#F4EFE6" if p["iso"] in bleus else fond)
        base.append(f'<path d="{d}" fill="{coul}" stroke="{trait}" stroke-width="1.4" stroke-linejoin="round"/>')
        if p["iso"] in rouges:
            couches[p["iso"]] = f'<path d="{d}" fill="#D7381B" stroke="{trait}" stroke-width="1.4" stroke-linejoin="round"/>'
    pts = []
    for nom, lon, lat in points:
        x, y = proj(lon, lat)
        pts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="13" fill="#D7381B" stroke="{trait}" stroke-width="4"/>'
                   f'<text x="{x + 22:.1f}" y="{y + 11:.1f}" font-family="Schibsted" font-weight="800" font-size="34" fill="{"#F4EFE6" if sombre else "#16130F"}" '
                   f'paint-order="stroke" stroke="{fond if not sombre else "#16130F"}" stroke-width="8">{esc(nom)}</text>')
    vb = f'viewBox="0 0 {largeur} {hauteur}" width="{largeur}" height="{hauteur}"'
    def clip(n):
        return f'<defs><clipPath id="cl{n}"><rect width="{largeur}" height="{hauteur}" rx="6"/></clipPath></defs>'
    svg_base = f'<svg {vb}>{clip("b")}<g clip-path="url(#clb)">{"".join(base)}</g></svg>'
    svg_r = {iso: f'<svg {vb}>{clip(iso)}<g clip-path="url(#cl{iso})">{c}</g></svg>' for iso, c in couches.items()}
    svg_pts = f'<svg {vb}>{"".join(pts)}</svg>' if pts else ""
    return svg_base, svg_r, svg_pts, hauteur
