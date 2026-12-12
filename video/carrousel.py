"""
Carrousel Instagram (1080 × 1350, format 4:5) fabriqué à partir du même script.md que la vidéo.

    python video/carrousel.py sujets/<slug>

Une diapositive de titre, une par partie du script (le visuel + le texte), une de sources.
Sortie : docs/videos/<slug>/carrousel/01.jpg, 02.jpg… (+ carrousel.zip pour tout télécharger d'un coup).
"""
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

ICI = Path(__file__).resolve().parent
ROOT = ICI.parent
sys.path.insert(0, str(ICI))
sys.path.insert(0, str(ROOT / "outils"))
import calques as C  # noqa: E402
import monter as M  # noqa: E402
import script_md  # noqa: E402

W, H = 1080, 1350
X0, LARG = 72, 936
CORPS_CSS = "font-family:Familjen;font-weight:500;font-size:40px;line-height:1.3;letter-spacing:-.003em"


def typo(t: str) -> str:
    """Espaces insécables à la française : jamais un « : » ou un « ? » seul en début de ligne."""
    import re
    t = re.sub(r" ([:;?!»%€])", "\u00a0\\1", t)
    return re.sub(r"« ", "«\u00a0", t)


def coller(fond: Image.Image, r: dict, x: float, y: float, f: float = 1.0) -> None:
    im = r["img"]
    if f != 1.0:
        im = im.resize((max(1, int(im.width * f)), max(1, int(im.height * f))), Image.LANCZOS)
    fond.alpha_composite(im, (int(x), int(y)))


def ajuster(rendus: list[dict], haut: int, bas: int, fond: Image.Image, centre=True, gauche=False) -> int:
    """Place un groupe de calques dans la bande [haut, bas], réduit si besoin, centré. Renvoie le bas réel."""
    if not rendus:
        return haut
    y0 = min(r["y"] for r in rendus)
    y1 = max(r["y"] + r["h"] for r in rendus)
    x0 = min(r["x"] for r in rendus)
    x1 = max(r["x"] + r["w"] for r in rendus)
    f = min(1.0, (bas - haut) / max(1, y1 - y0), LARG / max(1, x1 - x0))
    h = (y1 - y0) * f
    dy = haut + ((bas - haut - h) / 2 if centre else 0)
    dx = (W - (x1 - x0) * f) / 2 if f < 1 else 0
    for r in rendus:
        x = (x0 + (r["x"] - x0) * f + (0 if gauche else dx - x0)) if f < 1 else r["x"]
        coller(fond, r, x, dy + (r["y"] - y0) * f, f)
    return int(dy + h)


def tete(fond: Image.Image, atelier: C.Atelier, sombre: bool, n: int, total: int, domaine: str) -> None:
    lab = M.THEMES.get(domaine, "")
    rs = atelier.rendre(
        f'<div class="calque marque" data-id="m" style="position:absolute;left:{X0}px;top:64px">{C.esc(M.MEDIA["nom"])}<i></i></div>'
        f'<div class="calque domaine" data-id="d" style="position:absolute;right:72px;top:74px">{C.esc(lab)} · {n}/{total}</div>', sombre=sombre)
    for r in rs:
        coller(fond, r, r["x"], r["y"])
    d = ImageDraw.Draw(fond)
    # filet de progression : neutre (le jaune est réservé à un seul élément par image)
    couleur = (42, 65, 102) if sombre else (207, 205, 196)
    plein = (143, 163, 191) if sombre else (20, 24, 31)
    d.rectangle((X0, 132, W - X0, 134), fill=couleur)
    d.rectangle((X0, 132, X0 + int((W - 2 * X0) * n / total), 134), fill=plein)


def creer(dossier: Path) -> Path:
    dossier = dossier.resolve()
    slug = dossier.name
    sc = script_md.lire(dossier / "script.md")
    sujet = json.loads((dossier / "sujet.json").read_text(encoding="utf-8")) if (dossier / "sujet.json").exists() else {}
    meta = sc["meta"]
    if meta.get("format") == "breaking":
        print("· Format breaking : pas de carrousel.")
        return ROOT / "docs" / "videos" / slug
    domaine = meta.get("domaine") or sujet.get("domaine", "tech")
    blocs = [b for b in sc["blocs"] if b["voix"]]
    total = len(blocs) + 2
    sortie = ROOT / "docs" / "videos" / slug / "carrousel"
    sortie.mkdir(parents=True, exist_ok=True)
    for vieux in sortie.glob("*.jpg"):
        vieux.unlink()
    fonds = {"papier": M.fond("papier").crop((0, 0, W, H)), "encre": M.fond("encre").crop((0, 0, W, H))}
    fichiers = []
    atelier = C.Atelier()
    try:
        # 1. titre
        f = fonds["encre"].copy()
        tete(f, atelier, True, 1, total, domaine)
        ch = meta.get("cover_chiffre", "")
        taille = int(min(260, 1100 / max(1, len(ch) * 0.5))) if ch else 0
        html = (f'<div class="calque c chiffre" data-id="ch" style="top:300px;font-size:{taille}px;color:var(--jaune)">{C.esc(ch)}</div>' if ch else "")
        html += f'<div class="calque c titre" data-id="t" style="top:{330 + int(taille * .95) if ch else 380}px;font-size:{96 if ch else 112}px;color:var(--papier)">{C.inline(meta.get("titre", sujet.get("titre", "")))}</div>'
        html += '<div class="calque c" data-id="g" style="top:1190px;font:500 28px/1 Martian;letter-spacing:.06em;text-transform:uppercase;color:var(--attenue)">Glisse pour comprendre →</div>'
        for r in atelier.rendre(html, sombre=True):
            coller(f, r, r["x"], r["y"])
        fichiers.append(f)

        # 2. une diapositive par partie
        for k, b in enumerate(blocs, start=2):
            b["fond"] = b["ecran"].get("fond") or ("encre" if b["partie"] in ("accroche", "chute") else "papier")
            sombre = b["fond"] == "encre"
            f = fonds[b["fond"]].copy()
            tete(f, atelier, sombre, k, total, domaine)
            doublon = b["ecran"].get("valeur") and b["ecran"].get("valeur") == meta.get("cover_chiffre")  # déjà sur la 1re image
            corps, _ = M.html_element(b["ecran"], dossier, sombre) if b["ecran"].get("type") and not doublon else ("", {})
            bas_visuel = 180
            if corps:
                rs = atelier.rendre(f'<div style="position:absolute;left:0;top:200px;width:1080px">{corps}</div>', sombre=sombre)
                visuel = [r for r in rs if r["id"] != "src"]
                src = [r for r in rs if r["id"] == "src"]
                bas_visuel = ajuster(visuel, 190, 700, f)
                if src:
                    coller(f, src[0], src[0]["x"], bas_visuel + 22)
                    bas_visuel += 22 + src[0]["h"]
            texte = C.inline(typo(b["voix"]))
            rt = atelier.rendre(f'<div class="calque c" data-id="x" style="top:0;{CORPS_CSS};color:var(--t)">{texte}</div>', sombre=sombre)
            ajuster(rt, max(bas_visuel + 50, 560 if corps else 260), 1290, f, centre=not corps, gauche=True)
            fichiers.append(f)

        # 3. sources
        f = fonds["papier"].copy()
        tete(f, atelier, False, total, total, domaine)
        srcs = "".join(f'<div style="margin-bottom:18px"><b>{C.esc(s.get("media", ""))}</b> — {C.esc(s.get("titre", ""))[:140]}'
                       f'{(" (" + C.esc(s.get("date", "")) + ")") if s.get("date") else ""}</div>' for s in sujet.get("sources", [])[:8])
        html = (f'<div class="calque c" data-id="h" style="top:200px;font:880 84px/.9 BigShoulders;text-transform:uppercase">Nos sources</div>'
                f'<div class="calque c" data-id="s" style="top:310px;font:400 24px/1.45 Martian;color:var(--t2)">{srcs}</div>')
        rs = atelier.rendre(html)
        for r in rs:
            if r["id"] == "h":
                coller(f, r, r["x"], r["y"])
        ajuster([r for r in rs if r["id"] == "s"], 310, 1040, f, centre=False, gauche=True)
        fin = atelier.rendre(f'<div class="calque c" data-id="f" style="top:1100px"><span class="marque" style="font-size:56px">{C.esc(M.MEDIA["nom"])}<i></i></span>'
                             f'<div style="font:500 32px/1.3 Familjen;color:var(--t2);margin-top:14px">{C.esc(M.MEDIA.get("baseline", ""))} Suis @{C.esc(M.MEDIA.get("pseudo", ""))}</div></div>')
        for r in fin:
            coller(f, r, r["x"], r["y"])
        fichiers.append(f)
    finally:
        atelier.fermer()

    noms = []
    for i, im in enumerate(fichiers, 1):
        p = sortie / f"{i:02d}.jpg"
        im.convert("RGB").save(p, quality=90)
        noms.append(p)
    with zipfile.ZipFile(sortie / "carrousel.zip", "w") as z:
        for p in noms:
            z.write(p, f"{slug}-{p.name}")
    print(f"✓ Carrousel : {len(noms)} images dans docs/videos/{slug}/carrousel/")
    return sortie


if __name__ == "__main__":
    for a in sys.argv[1:]:
        creer(Path(a))
