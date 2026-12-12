"""
Capture d'un article à partir de son lien : titre, média, date, image principale.
On lit les métadonnées publiques de la page (balises Open Graph, celles qu'utilisent
les réseaux sociaux pour afficher un aperçu). Si le site bloque les robots simples,
on passe par Chrome (Playwright). Le résultat est mis en cache dans le dossier du sujet.

La « capture » affichée dans la vidéo est ensuite recomposée dans la charte du média
(carte papier, vrai titre, vraie image, nom du média, date) : plus lisible et plus
belle qu'une capture d'écran brute pleine de bandeaux cookies.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
MEDIAS = {
    "lemonde.fr": "Le Monde", "lefigaro.fr": "Le Figaro", "liberation.fr": "Libération", "lesechos.fr": "Les Échos",
    "francetvinfo.fr": "franceinfo", "arte.tv": "Arte", "theguardian.com": "The Guardian", "nytimes.com": "The New York Times",
    "reuters.com": "Reuters", "bbc.com": "BBC", "bbc.co.uk": "BBC", "apnews.com": "AP", "afp.com": "AFP", "ft.com": "Financial Times",
    "wsj.com": "The Wall Street Journal", "bloomberg.com": "Bloomberg", "washingtonpost.com": "The Washington Post", "lepoint.fr": "Le Point",
    "numerama.com": "Numerama", "next.ink": "Next", "radiofrance.fr": "Radio France", "europe1.fr": "Europe 1", "lexpress.fr": "L'Express",
    "techcrunch.com": "TechCrunch", "theverge.com": "The Verge", "wired.com": "Wired", "technologyreview.com": "MIT Technology Review",
    "cnil.fr": "CNIL", "europa.eu": "Union européenne", "ouest-france.fr": "Ouest-France", "20minutes.fr": "20 Minutes",
    "politico.eu": "Politico", "lesnumeriques.com": "Les Numériques", "01net.com": "01net", "huffingtonpost.fr": "HuffPost",
}


def nom_media(url: str, site_name: str | None) -> str:
    h = urlparse(url).netloc.lower().replace("www.", "")
    for dom, nom in MEDIAS.items():
        if h == dom or h.endswith("." + dom):
            return nom
    return (site_name or h).strip()


def date_fr(iso: str | None) -> str:
    if not iso:
        return ""
    try:
        d = dt.datetime.fromisoformat(iso.replace("Z", "+00:00")[:25])
        return f"{d.day} {MOIS[d.month - 1]} {d.year}"
    except Exception:
        return ""


def _meta(page: str, *noms: str) -> str | None:
    for n in noms:
        for motif in (rf'<meta[^>]+(?:property|name)=["\']{re.escape(n)}["\'][^>]*content=(?:"([^"]*)"|\'([^\']*)\')',
                      rf'<meta[^>]+content=(?:"([^"]*)"|\'([^\']*)\')[^>]*(?:property|name)=["\']{re.escape(n)}["\']'):
            m = re.search(motif, page, re.I)
            if m:
                return html.unescape(m.group(1) if m.group(1) is not None else m.group(2)).strip()
    return None


def _par_chrome(url: str) -> str:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome")
        pg = b.new_page(user_agent=UA, locale="fr-FR")
        pg.goto(url, wait_until="domcontentloaded", timeout=30000)
        pg.wait_for_timeout(1500)
        contenu = pg.content()
        b.close()
    return contenu


def capturer(url: str, dossier: Path) -> dict:
    dossier.mkdir(parents=True, exist_ok=True)
    cle = hashlib.sha1(url.encode()).hexdigest()[:10]
    f = dossier / f"article-{cle}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    page = ""
    try:
        r = requests.get(url, headers={"User-Agent": UA, "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8"}, timeout=20,
                         cookies={"CONSENT": "YES+", "SOCS": "CAI"})  # évite la page « Avant de continuer » de Google
        if r.ok:
            page = r.text
            url = r.url
    except Exception:
        pass
    if not _meta(page, "og:title"):
        try:
            page = _par_chrome(url)
        except Exception as e:
            print("  capture impossible :", e, file=sys.stderr)
    titre = _meta(page, "og:title", "twitter:title") or (re.search(r"<title>([^<]+)", page) or [None, ""])[1]
    titre = re.sub(r"\s*[|–-]\s*(Le Monde|Le Figaro|Libération|franceinfo|Les Echos|Les Échos).*$", "", html.unescape(titre or "")).strip()
    media_gn = ""
    if "google." in urlparse(url).netloc:
        # lien Google News : la page ne donne que « Titre - Média »
        if titre.lower() in ("avant de continuer", "before you continue", "google news"):
            titre = ""
        elif " - " in titre:
            titre, media_gn = titre.rsplit(" - ", 1)
    info = {
        "url": url,
        "titre": titre,
        "media": media_gn or nom_media(url, _meta(page, "og:site_name")),
        "date": date_fr(_meta(page, "article:published_time", "og:published_time", "datePublished", "pubdate")),
        "chapo": (_meta(page, "og:description", "description", "twitter:description") or "")[:260],
        "image": None,
    }
    img_url = _meta(page, "og:image", "twitter:image")
    if img_url:
        try:
            ri = requests.get(urljoin(url, img_url), headers={"User-Agent": UA}, timeout=20)
            if ri.ok and len(ri.content) > 3000:
                fi = dossier / f"article-{cle}.jpg"
                from PIL import Image
                import io

                im = Image.open(io.BytesIO(ri.content)).convert("RGB")
                im.thumbnail((1400, 1400))
                im.save(fi, quality=88)
                info["image"] = fi.name
        except Exception:
            pass
    if titre:  # on ne garde pas en cache une capture ratée
        f.write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    return info


if __name__ == "__main__":
    print(json.dumps(capturer(sys.argv[1], Path(sys.argv[2] if len(sys.argv) > 2 else "/tmp/articles")), ensure_ascii=False, indent=1))
