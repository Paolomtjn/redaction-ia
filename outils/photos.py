#!/usr/bin/env python3
"""Photos libres de droits pour les vidéos Machinal : chercher, filtrer par licence,
télécharger, noter, choisir, créditer, détourer.

    photos.py chercher "<requête>" [--n 12] [--sources commons,openverse,nasa,loc]
    photos.py video <video> [--scene s4] [--n 3]
    photos.py planche <video>            # planches-contact (candidats + photos choisies)
    photos.py credits                    # (re)génère CREDITS_PHOTOS.md
    photos.py detourer <image> [--modele u2net]

Sources sans clé : Wikimedia Commons, Openverse (Flickr, musées, administrations),
NASA, Library of Congress. Pexels / Unsplash / Pixabay : seulement si la variable
d'environnement PEXELS_API_KEY / UNSPLASH_ACCESS_KEY / PIXABAY_API_KEY existe.
Documentation : outils/PHOTOS.md.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import html
import io
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps

RACINE = Path(__file__).resolve().parent.parent          # redaction-ia/
VIDEOS = RACINE / "motion" / "videos"
PUBLIC = RACINE / "motion" / "public" / "photos"
CACHE = Path(__file__).resolve().parent / ".cache" / "photos"   # ignoré par git (.cache/)
CREDITS = RACINE / "CREDITS_PHOTOS.md"
REVUE = RACINE.parent / "revue-claude"
MODELES = RACINE.parent / "travail" / "modeles-rembg"   # poids rembg, hors dépôt

# en-tête HTTP : ASCII seulement, sans nom ni adresse
UA = "MachinalPhotoTool/1.0 (outil editorial ; contact via le depot)"
COTE_MIN = 1600        # grand côté minimal de l'original
COTE_IDEAL = 2000
COTE_MAX = 2160        # grand côté des fichiers enregistrés
QUALITE = 90
COTE_ALLEGE = 1280     # candidats non retenus : copie légère, pour comparer seulement
Image.MAX_IMAGE_PIXELS = 300_000_000

# ---------------------------------------------------------------------------
# Licences
# ---------------------------------------------------------------------------
# famille -> (points de note sur 15, libellé humain)
FAMILLES = {
    "cc0": (15, "CC0"),
    "pd": (15, "domaine public"),
    "etat": (13, "licence ouverte d'État"),
    "by": (10, "CC BY"),
    "by-sa": (5, "CC BY-SA"),
}

AGENCES = re.compile(
    r"\b(afp|agence france[- ]presse|getty|reuters|associated press|ap photo|epa|sipa|"
    r"shutterstock|alamy|abaca|maxppp|bloomberg|istock|adobe stock|picture alliance|"
    r"imago|zuma|bestimage|hans lucas|gamma|keystone|press association|xinhua)\b", re.I)
IA = re.compile(
    r"(ai[- ]generated|generated (by|with|using) (an? )?(ai|artificial)|stable diffusion|midjourney|"
    r"dall[- ·]?e|image générée par|généré par (ia|intelligence)|ai[- ]generated|"
    r"made with (ai|gemini|grok|flux)|synthetic image|text-to-image)", re.I)
PAS_PHOTO = re.compile(r"\b(logo|icon|diagram|map of|coat of arms|flag of|svg|clip ?art|"
                       r"illustration|drawing|screenshot|capture d'écran|blason|schéma)\b", re.I)


def classer_licence(court: str = "", code: str = "", url: str = "", conditions: str = ""):
    """Renvoie (famille, libellé, raison_du_refus). famille None = refusée."""
    brut = " ".join(x for x in (court, code, url, conditions) if x).lower()
    brut = brut.replace("_", "-")
    lib = (court or code or conditions or "").strip()
    if not brut.strip():
        return None, "", "licence inconnue"
    if "fair use" in brut or "non-free" in brut or "all rights reserved" in brut:
        return None, lib, "usage non libre (fair use / tous droits réservés)"
    if re.search(r"(^|[^a-z])nc([^a-z]|$)|noncommercial|non-commercial", brut):
        return None, lib, "licence NC (usage commercial interdit)"
    if re.search(r"(^|[^a-z])nd([^a-z]|$)|noderiv", brut):
        return None, lib, "licence ND (œuvres dérivées interdites)"
    if re.search(r"cc[- ]?0|cc-zero|publicdomain/zero", brut):
        return "cc0", "CC0 1.0", ""
    if re.search(r"by-sa|sharealike|share-alike", brut):
        v = re.search(r"by-sa[- /]*(\d\.\d)", brut)
        return "by-sa", "CC BY-SA" + (f" {v.group(1)}" if v else ""), ""
    if re.search(r"cc[- ]by|creativecommons\.org/licenses/by/|(^|\s)by(\s|$)", brut):
        v = re.search(r"by[- /]*(\d\.\d)", brut)
        return "by", "CC BY" + (f" {v.group(1)}" if v else ""), ""
    if re.search(r"licence ouverte|open licence|etalab|\bogl\b|open government licen[cs]e", brut):
        return "etat", lib or "Licence Ouverte", ""
    if re.search(r"public domain|domaine public|publicdomain|\bpdm\b|(^|[^a-z])pd([^a-z]|$)|"
                 r"no known (copyright )?restrictions|no restrictions|usgov|us-gov", brut):
        return "pd", "domaine public", ""
    if "gfdl" in brut or "gnu free documentation" in brut:
        return None, lib, "GFDL seule (inutilisable en vidéo)"
    return None, lib, f"licence non reconnue ou pas claire ({lib[:40]})"


def _texte(h: str | None, maxi: int = 90) -> str:
    """Champ HTML de Commons -> texte court."""
    if not h:
        return ""
    t = re.sub(r"<(style|script)[^>]*>.*?</\1>", " ", h, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t)
    t = re.sub(r"\s+", " ", t).strip(" ,;:-")
    t = re.sub(r"^(photo(graph)?( by)?|author|auteur|user|utilisateur)\s*:\s*", "", t, flags=re.I)
    t = re.sub(r"\s*\((talk|discussion|d)\s*[·|]?.*?\)", "", t)
    return t[:maxi].strip()


NOM_SOURCE = {"commons": "Wikimedia Commons", "flickr": "Flickr", "nasa": "NASA",
              "loc": "Library of Congress", "pexels": "Pexels", "unsplash": "Unsplash",
              "pixabay": "Pixabay"}


def credit_court(c: dict) -> str:
    """« Photo : Jane Doe / Wikimedia Commons, CC BY 4.0 »"""
    src = NOM_SOURCE.get(c.get("fournisseur") or c["source"], (c.get("fournisseur") or c["source"]).title())
    auteur = c.get("auteur") or ""
    if auteur and auteur.lower() != src.lower() and src.lower() not in auteur.lower():
        qui = f"{auteur} / {src}"
    else:
        qui = auteur or src
    return f"Photo : {qui}, {c['licence']}"


# ---------------------------------------------------------------------------
# Réseau (avec cache disque et débit limité par hôte)
# ---------------------------------------------------------------------------
_session = requests.Session()
_session.headers["User-Agent"] = UA
_dernier: dict[str, float] = {}
DELAI = {"api.openverse.org": 1.5, "commons.wikimedia.org": 1.0, "upload.wikimedia.org": 1.0,
         "www.loc.gov": 3.0, "images-api.nasa.gov": 0.5}
_hors_service: set[str] = set()


def _attendre(url: str):
    hote = urlparse(url).netloc
    d = DELAI.get(hote, 0.5)
    reste = _dernier.get(hote, 0) + d - time.time()
    if reste > 0:
        time.sleep(reste)
    _dernier[hote] = time.time()


def get_json(url: str, params: dict | None = None, entetes: dict | None = None, jours: float = 7):
    """GET JSON avec cache disque (les API anonymes ont des quotas : on ne redemande pas)."""
    hote = urlparse(url).netloc
    if hote in _hors_service:
        return None
    cle = hashlib.sha1((url + json.dumps(params or {}, sort_keys=True)).encode()).hexdigest()
    f = CACHE / "api" / f"{cle}.json"
    if f.exists() and time.time() - f.stat().st_mtime < jours * 86400:
        return json.loads(f.read_text())
    for essai in range(4):
        _attendre(url)
        try:
            r = _session.get(url, params=params, headers=entetes or {}, timeout=30)
        except requests.RequestException as e:
            print(f"  ! {hote} : {e.__class__.__name__}", file=sys.stderr)
            return None
        if r.status_code != 429 or essai == 3:
            break
        pause = min(60, int(r.headers.get("Retry-After") or 0) or 10 * (essai + 1))
        print(f"  … {hote} demande de ralentir : pause de {pause} s", file=sys.stderr)
        time.sleep(pause)
    if r.status_code in (403, 429, 503):
        print(f"  ! {hote} répond {r.status_code} : source désactivée pour cette exécution", file=sys.stderr)
        _hors_service.add(hote)
        return None
    if r.status_code != 200:
        return None
    try:
        d = r.json()
    except ValueError:
        return None
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(d))
    return d


def telecharger(url: str) -> bytes | None:
    cle = hashlib.sha1(url.encode()).hexdigest()
    f = CACHE / "img" / cle
    if f.exists():
        return f.read_bytes()
    for essai in range(3):
        _attendre(url)
        try:
            r = _session.get(url, timeout=90)
        except requests.RequestException:
            continue
        if r.status_code == 429:
            print(f"  … {urlparse(url).netloc} demande de ralentir (essai {essai + 1})", file=sys.stderr, flush=True)
            time.sleep(8 * (essai + 1))
            continue
        if r.status_code == 200 and len(r.content) > 20_000:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(r.content)
            return r.content
        break
    return None


def telecharger_petit(url: str) -> bytes | None:
    cle = hashlib.sha1(url.encode()).hexdigest()
    f = CACHE / "img" / cle
    if f.exists():
        return f.read_bytes()
    _attendre(url)
    try:
        r = _session.get(url, timeout=40)
    except requests.RequestException:
        return None
    if r.status_code != 200 or len(r.content) < 1500:
        return None
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(r.content)
    return r.content


# ---------------------------------------------------------------------------
# Sources
# ---------------------------------------------------------------------------
def _candidat(**k) -> dict:
    c = {"source": "", "fournisseur": "", "titre": "", "auteur": "", "licence": "", "famille": "",
         "licence_url": "", "page_url": "", "image_url": "", "telechargement_url": "",
         "largeur": 0, "hauteur": 0, "attribution_requise": True, "description": "",
         "avertissements": []}
    c.update(k)
    return c


def _refus(refus: list | None, titre: str, page: str, raison: str):
    if refus is not None:
        refus.append({"titre": titre[:90], "page_url": page, "raison": raison})


def _controle_commun(c: dict, refus, ctx: dict) -> bool:
    """Filtres valables pour toutes les sources. ctx : personne_publique, marque_ok."""
    t, p = c["titre"], c["page_url"]
    if not c["famille"]:
        return False
    champs = " ".join([c["auteur"], c.get("credit", "")])
    if AGENCES.search(champs):
        _refus(refus, t, p, f"photo d'agence ou de banque payante ({AGENCES.search(champs).group(0)})")
        return False
    if IA.search(" ".join([t, c["description"], c.get("categories", "")])):
        _refus(refus, t, p, "image générée par IA")
        return False
    if PAS_PHOTO.search(t) and not ctx.get("marque_ok"):
        _refus(refus, t, p, "logo, schéma ou illustration (pas une photographie)")
        return False
    if max(c["largeur"], c["hauteur"]) < COTE_MIN:
        _refus(refus, t, p, f"trop petite ({c['largeur']}×{c['hauteur']})")
        return False
    if c["largeur"] > 2.6 * c["hauteur"]:
        _refus(refus, t, p, "panorama trop allongé pour un cadrage vertical")
        return False
    return True


def _commons_pages(pages: list[dict], refus, ctx) -> list[dict]:
    res = []
    for pg in sorted(pages, key=lambda x: x.get("index", 0)):
        ii = (pg.get("imageinfo") or [{}])[0]
        em = {k: v.get("value", "") for k, v in (ii.get("extmetadata") or {}).items()}
        titre = pg.get("title", "").removeprefix("File:")
        page = ii.get("descriptionurl") or "https://commons.wikimedia.org/wiki/" + quote(pg.get("title", "").replace(" ", "_"))
        if ii.get("mime") not in ("image/jpeg", "image/png", "image/tiff", "image/webp"):
            continue
        fam, lib, raison = classer_licence(em.get("LicenseShortName", ""), em.get("License", ""),
                                           em.get("LicenseUrl", ""), em.get("UsageTerms", ""))
        if not fam:
            _refus(refus, titre, page, raison)
            continue
        restr = (em.get("Restrictions") or "").lower()
        if "personality" in restr and not ctx.get("personne_publique"):
            _refus(refus, titre, page, "droits de la personnalité signalés (personne reconnaissable)")
            continue
        if "trademark" in restr and not ctx.get("marque_ok"):
            _refus(refus, titre, page, "marque déposée signalée")
            continue
        cats = em.get("Categories", "")
        auteur = _texte(em.get("Artist"), 70)
        credit = _texte(em.get("Credit"), 120)
        if not auteur or auteur.lower() in ("unknown", "unknown author", "inconnu", "anonymous"):
            auteur = "" if fam in ("pd", "cc0") else (credit if credit and "own work" not in credit.lower() else "")
        if fam in ("by", "by-sa") and not auteur:
            _refus(refus, titre, page, "auteur introuvable alors que la licence exige de le créditer")
            continue
        avert = []
        if "insignia" in restr:
            avert.append("insigne officiel visible")
        if "personality" in restr:
            avert.append("droits de la personnalité : personnalité publique uniquement")
        if fam == "by-sa":
            avert.append("partage à l'identique : l'image retraitée reste sous CC BY-SA")
        l, h = ii.get("width", 0), ii.get("height", 0)
        c = _candidat(
            source="commons", fournisseur="commons", titre=re.sub(r"\.(jpe?g|png|tiff?|webp)$", "", titre, flags=re.I),
            auteur=auteur, credit=credit, licence=lib, famille=fam,
            licence_url=em.get("LicenseUrl", "") or ("https://creativecommons.org/publicdomain/mark/1.0/" if fam == "pd" else ""),
            page_url=page, image_url=ii.get("url", ""),
            telechargement_url=ii.get("thumburl") or ii.get("url", ""), ident=pg.get("title", ""),
            vignette_url="https://commons.wikimedia.org/wiki/Special:FilePath/" + quote(titre.replace(" ", "_")) + "?width=330",
            largeur=l, hauteur=h,
            attribution_requise=(em.get("AttributionRequired", "").lower() != "false") and fam not in ("pd", "cc0"),
            description=_texte(em.get("ImageDescription"), 300), categories=cats,
            date=_texte(em.get("DateTimeOriginal"), 30), avertissements=avert)
        if _controle_commun(c, refus, ctx):
            res.append(c)
    return res


_COMMONS = "https://commons.wikimedia.org/w/api.php"
_IIPROP = "url|extmetadata|size|mime"


def source_commons(q: str, n: int, refus=None, ctx=None) -> list[dict]:
    d = get_json(_COMMONS, {
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
        "gsrsearch": f"{q} filetype:bitmap -incategory:\"AI-generated images\"", "gsrlimit": min(50, max(n * 3, 20)),
        "prop": "imageinfo", "iiprop": _IIPROP, "iiurlwidth": 3840, "iiextmetadatalanguage": "en"})
    pages = list(((d or {}).get("query") or {}).get("pages", {}).values())
    return _commons_pages(pages, refus, ctx or {})[:n]


def commons_par_titres(titres: list[str], refus=None, ctx=None) -> list[dict]:
    """Candidats imposés : titres « File:… » ou adresses de pages Commons."""
    noms = []
    for t in titres:
        t = unquote(t.split("/wiki/")[-1]).replace("_", " ")
        noms.append(t if t.lower().startswith("file:") else "File:" + t)
    res = []
    for i in range(0, len(noms), 20):
        d = get_json(_COMMONS, {"action": "query", "format": "json", "titles": "|".join(noms[i:i + 20]),
                                "prop": "imageinfo", "iiprop": _IIPROP, "iiurlwidth": 3840,
                                "iiextmetadatalanguage": "en"})
        pages = list(((d or {}).get("query") or {}).get("pages", {}).values())
        par_titre = {p.get("title"): p for p in pages}
        ordonnees = [par_titre[x] for x in noms[i:i + 20] if x in par_titre]
        ordonnees += [p for p in pages if p not in ordonnees]
        for k, p in enumerate(ordonnees):
            p["index"] = k
        res += _commons_pages(ordonnees, refus, ctx or {})
    return res


def source_openverse(q: str, n: int, refus=None, ctx=None, source: str | None = None) -> list[dict]:
    """API anonyme (100 requêtes/min, 1000/jour). Wikimedia est exclu : interrogé directement."""
    params = {"q": q, "license_type": "commercial,modification", "page_size": 20,
              "size": "large", "mature": "false"}
    if source:
        params["source"] = source
    else:
        # wikimedia : interrogé directement ; rawpixel : fichiers de 1024 px, images d'IA mêlées
        params["excluded_source"] = "wikimedia,rawpixel"
    d = get_json("https://api.openverse.org/v1/images/", params)
    if d is not None and not d.get("results") and len(q.split()) > 2:
        # Openverse exige tous les mots : on retente avec les deux premiers
        d = get_json("https://api.openverse.org/v1/images/", dict(params, q=" ".join(q.split()[:2])))
    return _openverse_elements((d or {}).get("results", []), refus, ctx)[:n]


def openverse_par_id(ident: str, refus=None, ctx=None) -> list[dict]:
    d = get_json(f"https://api.openverse.org/v1/images/{ident}/", jours=60)
    return _openverse_elements([d] if d else [], refus, ctx)


def _grandes_flickr(url: str) -> list[str]:
    """Flickr via Openverse pointe vers la taille 1024 px : on tente d'abord 2048 puis 1600."""
    m = re.match(r"(https://[^/]*staticflickr\.com/.+_[0-9a-f]+)(_[a-z])?\.jpg$", url)
    return [f"{m.group(1)}_k.jpg", f"{m.group(1)}_h.jpg", url] if m else [url]


def _openverse_elements(elements: list[dict], refus=None, ctx=None) -> list[dict]:
    res = []
    for r in elements:
        titre = r.get("title") or "(sans titre)"
        page = r.get("foreign_landing_url") or ""
        lic = (r.get("license") or "").lower()
        fam, lib, raison = classer_licence(
            {"pdm": "public domain", "cc0": "cc0"}.get(lic, f"cc {lic} {r.get('license_version') or ''}"),
            "", r.get("license_url") or "")
        if not fam:
            _refus(refus, titre, page, raison)
            continue
        auteur = (r.get("creator") or "").strip()[:70]
        if fam in ("by", "by-sa") and not auteur:
            _refus(refus, titre, page, "auteur introuvable alors que la licence exige de le créditer")
            continue
        c = _candidat(
            source="openverse", fournisseur=r.get("source") or r.get("provider") or "openverse",
            titre=titre[:120], auteur=auteur, licence=lib, famille=fam,
            licence_url=r.get("license_url") or "", page_url=page, image_url=r.get("url") or "",
            telechargement_url=r.get("url") or "", autres_url=_grandes_flickr(r.get("url") or ""),
            vignette_url=r.get("thumbnail") or "", ident=f"openverse:{r.get('id')}",
            largeur=r.get("width") or 0, hauteur=r.get("height") or 0,
            attribution_requise=fam not in ("pd", "cc0"),
            description=" ".join(t.get("name", "") for t in (r.get("tags") or [])[:25]),
            avertissements=(["partage à l'identique : l'image retraitée reste sous CC BY-SA"] if fam == "by-sa" else [])
            + ["licence déclarée par Openverse : à recouper sur la page d'origine"])
        if _controle_commun(c, refus, ctx or {}):
            res.append(c)
    return res


def source_nasa(q: str, n: int, refus=None, ctx=None) -> list[dict]:
    """NASA Image and Video Library : domaine public sauf mention d'un tiers."""
    d = get_json("https://images-api.nasa.gov/search", {"q": q, "media_type": "image", "page_size": 20})
    res = []
    for it in ((d or {}).get("collection") or {}).get("items", []):
        m = (it.get("data") or [{}])[0]
        nid = m.get("nasa_id", "")
        titre = m.get("title", "")
        page = f"https://images.nasa.gov/details/{quote(nid)}"
        texte = " ".join(str(m.get(k, "")) for k in ("description", "photographer", "secondary_creator", "copyright"))
        if re.search(r"©|copyright|courtesy of|all rights|\besa\b|spacex|maxar|planet labs|jaxa", texte, re.I):
            _refus(refus, titre, page, "NASA : mention d'un tiers ou d'un copyright, domaine public incertain")
            continue
        liens = [x for x in it.get("links", []) if x.get("render") == "image"]
        liens.sort(key=lambda x: x.get("width") or 0, reverse=True)
        if not liens:
            continue
        g = liens[0]
        c = _candidat(
            source="nasa", fournisseur="nasa", titre=titre[:120],
            auteur=("NASA/" + m["center"]) if m.get("center") else "NASA",
            licence="domaine public (NASA)", famille="pd",
            licence_url="https://www.nasa.gov/nasa-brand-center/images-and-media/", page_url=page,
            image_url=g["href"], telechargement_url=g["href"], largeur=g.get("width") or 0,
            hauteur=g.get("height") or 0, attribution_requise=False,
            description=(m.get("description") or "")[:300],
            avertissements=["NASA : pas de logo NASA ni de suggestion de parrainage"])
        if _controle_commun(c, refus, ctx or {}):
            res.append(c)
    return res[:n]


def source_loc(q: str, n: int, refus=None, ctx=None) -> list[dict]:
    """Library of Congress (estampes et photographies). Seules les notices « No known
    restrictions » passent. Le site refuse souvent les clients automatiques (403) :
    la source se désactive alors d'elle-même."""
    d = get_json("https://www.loc.gov/pictures/search/", {"q": q, "fo": "json", "c": 20})
    res = []
    for r in (d or {}).get("results", [])[: n * 2]:
        lien = (r.get("links") or {}).get("item")
        if not lien:
            continue
        lien = ("https:" + lien) if lien.startswith("//") else lien
        it = get_json(lien, {"fo": "json"}, jours=60)
        item = (it or {}).get("item") or {}
        droits = str(item.get("rights_information") or item.get("rights_advisory") or "")
        titre = r.get("title", "")
        if "no known restrictions" not in droits.lower():
            _refus(refus, titre, lien, f"LoC : droits non dégagés ({droits[:50] or 'non précisés'})")
            continue
        fichiers = [x for x in (it or {}).get("resources", []) if x.get("largest") or x.get("larger")]
        if not fichiers:
            continue
        f0 = fichiers[0]
        url = f0.get("largest") or f0.get("larger")
        url = ("https:" + url) if url.startswith("//") else url
        if not url.lower().endswith((".jpg", ".jpeg", ".png")):
            url = f0.get("larger") or url
            url = ("https:" + url) if url.startswith("//") else url
        c = _candidat(
            source="loc", fournisseur="loc", titre=titre[:120], auteur=(r.get("creator") or "")[:70],
            licence="domaine public (aucune restriction connue)", famille="pd",
            licence_url="https://www.loc.gov/rr/print/res/rights.html", page_url=lien, image_url=url,
            telechargement_url=url, largeur=f0.get("largest_width") or 2000,
            hauteur=f0.get("largest_height") or 2000, attribution_requise=False,
            description=droits[:200], avertissements=["dimensions à vérifier après téléchargement"])
        if _controle_commun(c, refus, ctx or {}):
            res.append(c)
    return res[:n]


# --- Sources à clé : désactivées tant que la variable d'environnement n'existe pas ---------
def source_pexels(q, n, refus=None, ctx=None):
    cle = os.environ.get("PEXELS_API_KEY")
    if not cle:
        return []
    d = get_json("https://api.pexels.com/v1/search", {"query": q, "per_page": 20, "orientation": "portrait"},
                 entetes={"Authorization": cle})
    res = []
    for p in (d or {}).get("photos", []):
        c = _candidat(source="pexels", fournisseur="pexels", titre=(p.get("alt") or "Photo Pexels")[:120],
                      auteur=p.get("photographer", ""), licence="licence Pexels", famille="by",
                      licence_url="https://www.pexels.com/license/", page_url=p.get("url", ""),
                      image_url=p["src"]["original"], telechargement_url=p["src"].get("large2x") or p["src"]["original"],
                      largeur=p.get("width", 0), hauteur=p.get("height", 0), attribution_requise=False,
                      avertissements=["licence Pexels : pas de revente telle quelle ; personnes et marques non garanties"])
        if _controle_commun(c, refus, ctx or {}):
            res.append(c)
    return res[:n]


def source_unsplash(q, n, refus=None, ctx=None):
    cle = os.environ.get("UNSPLASH_ACCESS_KEY")
    if not cle:
        return []
    d = get_json("https://api.unsplash.com/search/photos", {"query": q, "per_page": 20},
                 entetes={"Authorization": f"Client-ID {cle}"})
    res = []
    for p in (d or {}).get("results", []):
        if p.get("premium") or p.get("plus"):
            continue      # Unsplash+ : licence payante
        c = _candidat(source="unsplash", fournisseur="unsplash",
                      titre=(p.get("description") or p.get("alt_description") or "Photo Unsplash")[:120],
                      auteur=(p.get("user") or {}).get("name", ""), licence="licence Unsplash", famille="by",
                      licence_url="https://unsplash.com/license", page_url=(p.get("links") or {}).get("html", ""),
                      image_url=p["urls"]["raw"], telechargement_url=p["urls"]["raw"] + "&w=2160&q=90&fm=jpg",
                      largeur=p.get("width", 0), hauteur=p.get("height", 0), attribution_requise=False,
                      avertissements=["licence Unsplash : personnes et marques non garanties"])
        if _controle_commun(c, refus, ctx or {}):
            res.append(c)
    return res[:n]


def source_pixabay(q, n, refus=None, ctx=None):
    cle = os.environ.get("PIXABAY_API_KEY")
    if not cle:
        return []
    d = get_json("https://pixabay.com/api/", {"key": cle, "q": q, "image_type": "photo", "per_page": 20,
                                               "safesearch": "true"})
    res = []
    for p in (d or {}).get("hits", []):
        if p.get("isAiGenerated"):
            continue
        c = _candidat(source="pixabay", fournisseur="pixabay", titre=(p.get("tags") or "Photo Pixabay")[:120],
                      auteur=p.get("user", ""), licence="licence Pixabay", famille="by",
                      licence_url="https://pixabay.com/service/license-summary/", page_url=p.get("pageURL", ""),
                      image_url=p.get("largeImageURL", ""), telechargement_url=p.get("largeImageURL", ""),
                      largeur=p.get("imageWidth", 0), hauteur=p.get("imageHeight", 0), attribution_requise=False,
                      avertissements=["licence Pixabay : personnes et marques non garanties"])
        if _controle_commun(c, refus, ctx or {}):
            res.append(c)
    return res[:n]


SOURCES = {"commons": source_commons, "openverse": source_openverse, "nasa": source_nasa,
           "loc": source_loc, "pexels": source_pexels, "unsplash": source_unsplash,
           "pixabay": source_pixabay}
SOURCES_DEFAUT = ["commons", "openverse"]
CHAMPS_PUBLICS = ["source", "titre", "auteur", "licence", "licence_url", "page_url", "image_url",
                  "largeur", "hauteur", "attribution_requise", "credit_court"]


def _pertinence(c: dict, q: str, rang: int) -> float:
    mots = [m for m in re.findall(r"\w{3,}", q.lower())]
    foin = (c["titre"] + " " + c.get("description", "") + " " + c.get("categories", "")).lower()
    part = sum(1 for m in mots if m in foin) / max(1, len(mots))
    return 0.6 * part + 0.4 * max(0.0, 1 - rang / 15)


def prenote(c: dict) -> float:
    """Note sur métadonnées seules (avant téléchargement), pour trier les candidats."""
    g = max(c["largeur"], c["hauteur"])
    res = min(1.0, max(0.0, (g - COTE_MIN) / (3000 - COTE_MIN)))
    portrait = 1.0 if c["hauteur"] >= c["largeur"] else 0.5
    return 0.6 * FAMILLES[c["famille"]][0] + 6 * res + 5 * portrait + 40 * c.get("pertinence", 0)


def chercher(q: str | list[str], n: int = 12, sources: list[str] | None = None,
             refus: list | None = None, ctx: dict | None = None) -> list[dict]:
    """Candidats normalisés, filtrés par licence et par taille, triés par pré-note."""
    reqs = [q] if isinstance(q, str) else list(q)
    vus, res = set(), []
    for src in sources or SOURCES_DEFAUT:
        for r in reqs:
            for rang, c in enumerate(SOURCES[src](r, max(n, 8), refus, ctx) or []):
                cle = c["page_url"] or c["image_url"]
                if cle in vus:
                    continue
                vus.add(cle)
                c["requete"] = r
                c["pertinence"] = round(_pertinence(c, r, rang), 3)
                c["credit_court"] = credit_court(c)
                res.append(c)
    res.sort(key=prenote, reverse=True)
    return res[:n]


# ---------------------------------------------------------------------------
# Image : enregistrement, analyse, note
# ---------------------------------------------------------------------------
def enregistrer(donnees: bytes, dest: Path) -> tuple[int, int, int, int] | None:
    """JPEG qualité 90, 2160 px max. Renvoie (l_fichier, h_fichier, l_source, h_source)."""
    try:
        im = Image.open(io.BytesIO(donnees))
        im = ImageOps.exif_transpose(im)
        l0, h0 = im.size
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            fond = Image.new("RGB", im.size, "white")
            fond.paste(im, mask=im.split()[-1])
            im = fond
        im = im.convert("RGB")
    except Exception:
        return None
    if max(im.size) > COTE_MAX:
        im.thumbnail((COTE_MAX, COTE_MAX), Image.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=QUALITE, optimize=True, progressive=True)
    return im.size[0], im.size[1], l0, h0


_cascade = None


def _visages(gris) -> int:
    """Visages de face assez grands pour être reconnus (cascade de Haar d'OpenCV : indice, pas preuve)."""
    global _cascade
    import cv2
    if _cascade is None:
        f = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
        _cascade = cv2.CascadeClassifier(str(f)) if f.exists() else False
    if not _cascade:
        return 0
    h, l = gris.shape
    mini = max(24, int(min(h, l) * 0.05))
    v = _cascade.detectMultiScale(gris, scaleFactor=1.1, minNeighbors=7, minSize=(mini, mini))
    return len(v)


def analyser(fichier: Path) -> dict:
    """Mesures visuelles sur une vignette de 360 px de large."""
    import cv2
    import numpy as np
    im = Image.open(fichier).convert("L")
    l, h = im.size
    v = im.resize((360, max(1, round(360 * h / l))), Image.LANCZOS)
    a = np.asarray(v, dtype=np.float32)
    contraste = float(a.std() / 255)
    moyenne = float(a.mean() / 255)
    bords = cv2.Canny(np.asarray(v), 80, 180)
    densite = float((bords > 0).mean())
    gx = cv2.Sobel(a, cv2.CV_32F, 1, 0)
    gy = cv2.Sobel(a, cv2.CV_32F, 0, 1)
    e = np.abs(gx) + np.abs(gy)
    # la matière au centre compte un peu plus (le sujet d'une photo est rarement au bord)
    ah, al = a.shape
    total = float(e.sum()) or 1.0
    if al / ah > 9 / 16:                       # trop large : fenêtre 9:16 pleine hauteur
        lf = max(1, round(ah * 9 / 16))
        col = e.sum(axis=0)
        cs = np.concatenate([[0], np.cumsum(col)])
        sommes = cs[lf:] - cs[:-lf]
        x = int(sommes.argmax())
        garde = float(sommes[x] / total)
        cadre = {"x": round(x / al, 4), "y": 0.0, "l": round(lf / al, 4), "h": 1.0}
        surface = lf / al
    else:                                      # plus étroit que 9:16 : on rogne la hauteur
        hf = max(1, round(al * 16 / 9))
        lig = e.sum(axis=1)
        cs = np.concatenate([[0], np.cumsum(lig)])
        sommes = cs[hf:] - cs[:-hf]
        y = int(sommes.argmax())
        garde = float(sommes[y] / total)
        cadre = {"x": 0.0, "y": round(y / ah, 4), "l": 1.0, "h": round(hf / ah, 4)}
        surface = hf / ah
    grand = np.asarray(im.resize((900, max(1, round(900 * h / l))), Image.BILINEAR))
    return {"contraste": round(contraste, 3), "luminosite": round(moyenne, 3),
            "densite_bords": round(densite, 3), "matiere_gardee_9x16": round(garde, 3),
            "surface_gardee_9x16": round(surface, 3), "recadrage_9x16": cadre,
            "visages_detectes": _visages(grand)}


def noter(c: dict, m: dict, personne_publique: str | None = None) -> tuple[float, dict]:
    """Note sur 100. Aide à la décision : le choix final se fait en regardant les images."""
    g = max(c["largeur"], c["hauteur"])
    d = {}
    d["resolution"] = round(15 * min(1.0, max(0.0, (g - COTE_MIN) / (2800 - COTE_MIN)) * 0.7 + 0.3), 1)
    # cadrage vertical : part de la matière conservée dans la meilleure fenêtre 9:16
    cadr = 1.0 if m["surface_gardee_9x16"] >= 0.8 else min(1.0, m["matiere_gardee_9x16"] * 1.5)
    d["cadrage_vertical"] = round(20 * cadr, 1)
    lis = min(1.0, m["contraste"] / 0.24)
    if m["luminosite"] < 0.18 or m["luminosite"] > 0.85:
        lis *= 0.7
    d["lisibilite"] = round(20 * lis, 1)
    d["simplicite"] = round(15 * max(0.0, 1 - m["densite_bords"] / 0.22), 1)
    d["licence"] = FAMILLES[c["famille"]][0]
    d["pertinence"] = round(15 * c.get("pertinence", 0.5), 1)
    if m["visages_detectes"] and not personne_publique:
        d["malus_visages"] = -25
    return round(sum(d.values()), 1), d


# ---------------------------------------------------------------------------
# Commande « video »
# ---------------------------------------------------------------------------
def _lire_narration(video: str) -> dict[str, str]:
    d = json.loads((VIDEOS / f"{video}.narration.json").read_text())
    sc = d.get("scenes", d) if isinstance(d, dict) else d
    return {s["id"]: s.get("texte", "") for s in sc}


def _memes(a: str, b: str) -> bool:
    n = lambda u: unquote(u).replace("_", " ").split("/wiki/")[-1].removeprefix("File:").strip().lower()
    return n(a) == n(b)


def _est(ref: str, c: dict) -> bool:
    """ref désigne-t-il ce candidat ? (adresse de page, titre Commons « File:… » ou openverse:<id>)"""
    return ref == c.get("ident") or _memes(ref, c["page_url"]) or _memes(ref, c.get("ident", ""))


def traiter_video(video: str, scene_seule: str | None = None, n: int = 3) -> dict:
    narration = _lire_narration(video)
    f_req = VIDEOS / f"{video}.photos.json"
    if not f_req.exists():
        sys.exit(f"Il manque {f_req} (requêtes par scène). Voir outils/PHOTOS.md.")
    req = json.loads(f_req.read_text())
    dossier = PUBLIC / video
    f_sortie = dossier / "photos.json"
    ancien = json.loads(f_sortie.read_text()) if f_sortie.exists() else {}
    sortie = {"video": video, "outil": "outils/photos.py", "genere_le": _dt.date.today().isoformat(),
              "regles": "licences commerciales uniquement (domaine public, CC0, CC BY, CC BY-SA, licences d'État)",
              "scenes": {}}
    for sid, conf in req.get("scenes", {}).items():
        if scene_seule and sid != scene_seule:
            if sid in ancien.get("scenes", {}):
                sortie["scenes"][sid] = ancien["scenes"][sid]
            continue
        print(f"[{video} {sid}] {conf.get('sujet', '')}", flush=True)
        ctx = {"personne_publique": conf.get("personne_publique"), "marque_ok": conf.get("marque_ok")}
        refus: list[dict] = []
        exclus = conf.get("exclure", {})
        if isinstance(exclus, list):
            exclus = {x: "écartée à la main" for x in exclus}
        cands = []
        if conf.get("imposer"):
            ov = [x for x in conf["imposer"] if x.startswith("openverse:")]
            cands = commons_par_titres([x for x in conf["imposer"] if x not in ov], refus, ctx)
            for x in ov:
                cands += openverse_par_id(x.split(":", 1)[1], refus, ctx)
            for i, c in enumerate(cands):
                c["requete"] = "(imposée)"
                c["pertinence"] = 1.0
                c["credit_court"] = credit_court(c)
        if len(cands) < conf.get("n", n) and conf.get("requetes"):
            for c in chercher(conf["requetes"], 14, conf.get("sources"), refus, ctx):
                if not any(c["page_url"] == x["page_url"] for x in cands):
                    cands.append(c)
        if conf.get("choix_manuel"):      # la photo choisie à la main passe en tête
            cands.sort(key=lambda c: not _est(conf["choix_manuel"], c))
        # Les noms de fichiers sont stables : une photo déjà présente garde sa lettre d'une exécution
        # à l'autre (le moteur vidéo y fait référence : « s2-a », « s4-e »…).
        deja = {c["page_url"]: c["lettre"] for c in ancien.get("scenes", {}).get(sid, {}).get("candidats", [])}
        reservees = {deja[c["page_url"]] for c in cands if c["page_url"] in deja}
        nb = conf.get("n", n)
        gardes = []
        for c in cands:
            if len(gardes) >= nb:
                break
            motif = next((r for u, r in exclus.items() if _est(u, c)), None)
            if motif:
                _refus(refus, c["titre"], c["page_url"], f"écartée à la main : {motif}")
                continue
            prises = {g["lettre"] for g in gardes}
            lettre = deja.get(c["page_url"]) or next(x for x in "abcdefghijklmnop" if x not in prises | reservees)
            dest = dossier / f"{sid}-{lettre}.jpg"
            donnees = None
            for u in c.get("autres_url") or [c["telechargement_url"], c["image_url"]]:
                donnees = donnees or (telecharger(u) if u else None)
            tailles = enregistrer(donnees, dest) if donnees else None
            if not tailles:
                _refus(refus, c["titre"], c["page_url"], "téléchargement ou décodage impossible")
                continue
            lf, hf, l0, h0 = tailles
            if max(lf, hf) < COTE_MIN:
                dest.unlink(missing_ok=True)
                _refus(refus, c["titre"], c["page_url"], f"fichier réellement servi trop petit ({lf}×{hf})")
                continue
            m = analyser(dest)
            note, detail = noter(c, m, ctx["personne_publique"])
            c.update({"lettre": lettre, "fichier": f"photos/{video}/{dest.name}", "largeur_fichier": lf,
                      "hauteur_fichier": hf, "poids_ko": round(dest.stat().st_size / 1024),
                      "mesures": m, "note": note, "detail_note": detail,
                      "modifications": "redimensionnée" if max(l0, h0, c["largeur"], c["hauteur"]) > COTE_MAX else "aucune"})
            if m["visages_detectes"]:
                c["avertissements"].append(f"{m['visages_detectes']} visage(s) détecté(s) : à vérifier à l'œil")
            if ctx["personne_publique"]:
                c["personne_publique"] = ctx["personne_publique"]
            for k in ("telechargement_url", "categories", "credit", "autres_url", "vignette_url"):
                c.pop(k, None)
            gardes.append(c)
            print(f"   {lettre}  {note:5.1f}  {c['licence']:<16} {c['titre'][:60]}", flush=True)
        # ménage : anciens fichiers de cette scène qui ne correspondent plus à un candidat
        for vieux in dossier.glob(f"{sid}-?.jpg"):
            if vieux.name not in {Path(c["fichier"]).name for c in gardes}:
                vieux.unlink()
        sc = {"scene": conf.get("scene", sid), "texte": narration.get(conf.get("scene", sid), ""), "sujet": conf.get("sujet", ""),
              "requetes": conf.get("requetes", []), "candidats": gardes}
        if not gardes:
            sc.update({"choix": None, "raison": "aucun candidat acceptable : la scène reste en motion design"})
        else:
            auto = max(gardes, key=lambda c: c["note"])
            choisi, manuel = auto, False
            if conf.get("choix_manuel"):
                for c in gardes:
                    if _est(conf["choix_manuel"], c) or conf["choix_manuel"] == c["lettre"]:
                        choisi, manuel = c, True
            if manuel:
                raison = conf.get("raison_manuelle", "choix fait en regardant les images")
                if choisi is not auto:
                    raison += f" (la note préférait {auto['lettre']} : {auto['note']} contre {choisi['note']})"
            else:
                dn = choisi["detail_note"]
                forts = sorted((k for k in dn if dn[k] > 0), key=lambda k: -dn[k])[:3]
                raison = f"meilleure note ({choisi['note']}/100) : " + ", ".join(f"{k.replace('_', ' ')} {dn[k]}" for k in forts)
            for c in gardes:          # les candidats non retenus sont gardés en 1280 px (poids du dépôt)
                if c is not choisi:
                    fc = dossier / Path(c["fichier"]).name
                    im = Image.open(fc)
                    im.thumbnail((COTE_ALLEGE, COTE_ALLEGE), Image.LANCZOS)
                    im.save(fc, "JPEG", quality=82, optimize=True, progressive=True)
                    c.update({"largeur_fichier": im.size[0], "hauteur_fichier": im.size[1],
                              "poids_ko": round(fc.stat().st_size / 1024), "allege": True})
            sc.update({"choix": choisi["lettre"], "choix_manuel": manuel, "raison": raison,
                       "fichier": choisi["fichier"], "credit_court": choisi["credit_court"],
                       "recadrage_9x16": choisi["mesures"]["recadrage_9x16"]})
            if conf.get("traitement"):
                sc["traitement_conseille"] = conf["traitement"]
            if ctx["personne_publique"]:
                sc["personne_publique"] = ctx["personne_publique"]
            base = dossier / Path(choisi["fichier"]).stem
            if conf.get("detourer") and not Path(f"{base}-sujet.png").exists():
                detourer(dossier / Path(choisi["fichier"]).name)
            if Path(f"{base}-sujet.png").exists():
                sc["detourage"] = {"sujet": f"photos/{video}/{base.name}-sujet.png",
                                   "fond": f"photos/{video}/{base.name}-fond.jpg",
                                   "modele": "rembg / u2net (Apache 2.0)"}
        # détourages orphelins
        for vieux in list(dossier.glob(f"{sid}-?-sujet.png")) + list(dossier.glob(f"{sid}-?-fond.jpg")):
            base_v = re.sub(r"-(sujet\.png|fond\.jpg)$", "", vieux.name)
            if base_v != Path(sc.get("fichier", "x")).stem:
                vieux.unlink()
        vus, courts = set(), []
        for r in refus:
            if r["page_url"] not in vus:
                vus.add(r["page_url"])
                courts.append(r)
        sc["refus"] = courts[:40]
        sc["refus_total"] = len(courts)
        sortie["scenes"][sid] = sc
    dossier.mkdir(parents=True, exist_ok=True)
    f_sortie.write_text(json.dumps(sortie, ensure_ascii=False, indent=1) + "\n")
    print(f"→ {f_sortie}")
    return sortie


# ---------------------------------------------------------------------------
# Crédits
# ---------------------------------------------------------------------------
def _choisies(video: str) -> list[tuple[str, dict, dict]]:
    f = PUBLIC / video / "photos.json"
    if not f.exists():
        return []
    d = json.loads(f.read_text())
    res = []
    for sid, sc in d["scenes"].items():
        for c in sc.get("candidats", []):
            if c["lettre"] == sc.get("choix"):
                res.append((sid, sc, c))
    return res


def _modifs(sc: dict, c: dict) -> str:
    m = ["recadrée", "retraitée (couleurs, trame)"]
    if sc.get("detourage"):
        m.append("sujet détouré")
    return ", ".join(m)


def lignes_description(video: str) -> list[str]:
    """Lignes de crédit à coller dans la description d'une vidéo.
    Obligatoires pour CC BY / BY-SA (auteur, licence, lien, mention des modifications) ;
    ajoutées par courtoisie pour le domaine public et CC0."""
    lignes = []
    for sid, sc, c in _choisies(video):
        qui = c["auteur"] or NOM_SOURCE.get(c["fournisseur"], c["fournisseur"])
        if c["famille"] in ("by", "by-sa"):
            l = f"« {c['titre']} », {qui}, {c['licence']} ({c['licence_url']}), {c['page_url']}, image modifiée ({_modifs(sc, c)})"
            if c["famille"] == "by-sa":
                l += " ; version modifiée partagée sous la même licence"
        else:
            l = f"« {c['titre']} », {qui}, {c['licence']}, {c['page_url']}"
        lignes.append(l)
    return (["Photos :"] + ["- " + l for l in lignes]) if lignes else []


def generer_credits() -> Path:
    t = ["# Crédits des photos", "",
         "Fichier généré par `outils/photos.py credits` : ne pas le modifier à la main.",
         "Toutes les photos sont sous une licence qui autorise l'usage commercial et la modification",
         "(domaine public, CC0, CC BY, CC BY-SA, licences ouvertes d'État). Aucune photo de presse.",
         "Les images sont recadrées et retraitées (bichromie, trame) dans les vidéos ; pour les licences",
         "CC BY-SA, la version retraitée reste disponible sous la même licence.", ""]
    total = 0
    for dossier in sorted(PUBLIC.glob("*/photos.json")):
        video = dossier.parent.name
        ch = _choisies(video)
        if not ch:
            continue
        t += [f"## {video}", "", "| Scène | Photo | Auteur | Licence | Source | Modifications |", "|---|---|---|---|---|---|"]
        for sid, sc, c in ch:
            total += 1
            lic = f"[{c['licence']}]({c['licence_url']})" if c["licence_url"] else c["licence"]
            src = NOM_SOURCE.get(c["fournisseur"], c["fournisseur"])
            titre = c["titre"].replace("|", "/")
            pp = f" (personnalité publique : {c['personne_publique']})" if c.get("personne_publique") else ""
            t.append(f"| {sid} | {titre}{pp} | {c['auteur'] or 'non précisé'} | {lic} | [{src}]({c['page_url']}) | {_modifs(sc, c)} |")
        t.append("")
    t += ["## Outils", "",
          "- Détourage : [rembg](https://github.com/danielgatis/rembg) (MIT), modèle U²-Net (Xuebin Qin et al., Apache 2.0).",
          "- Recherche : API de Wikimedia Commons, d'Openverse et de la NASA.", "",
          f"{total} photo(s) utilisée(s)."]
    CREDITS.write_text("\n".join(t) + "\n")
    return CREDITS


# ---------------------------------------------------------------------------
# Détourage (rembg) : sujet sur fond transparent + fond rebouché pour une parallaxe 2,5D
# ---------------------------------------------------------------------------
_sessions: dict = {}
MODELES_AUTORISES = {
    "u2net": "U²-Net, Apache 2.0",
    "u2netp": "U²-Net allégé, Apache 2.0",
    "silueta": "U²-Net compressé, Apache 2.0",
    "isnet-general-use": "IS-Net (DIS), Apache 2.0",
}   # jamais bria-rmbg (CC BY-NC) ni birefnet-* tant que la licence des poids n'est pas vérifiée


def detourer(image: str | Path, modele: str = "u2net") -> tuple[Path, Path]:
    import cv2
    import numpy as np
    if modele not in MODELES_AUTORISES:
        sys.exit(f"Modèle refusé : {modele}. Autorisés : {', '.join(MODELES_AUTORISES)}")
    MODELES.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("U2NET_HOME", str(MODELES))
    from rembg import new_session, remove
    if modele not in _sessions:
        _sessions[modele] = new_session(modele)
    image = Path(image)
    im = ImageOps.exif_transpose(Image.open(image)).convert("RGB")
    masque = remove(im, session=_sessions[modele], only_mask=True, post_process_mask=True)
    masque = masque.convert("L").resize(im.size, Image.LANCZOS)
    # sujet : PNG transparent, 1600 px max, rogné à la boîte englobante (+ marge)
    sujet = im.copy()
    sujet.putalpha(masque)
    boite = masque.point(lambda v: 255 if v > 24 else 0).getbbox()
    f_sujet = image.with_name(image.stem + "-sujet.png")
    f_fond = image.with_name(image.stem + "-fond.jpg")
    info = {"boite": None}
    if boite:
        marge = round(0.01 * max(im.size))
        boite = (max(0, boite[0] - marge), max(0, boite[1] - marge),
                 min(im.size[0], boite[2] + marge), min(im.size[1], boite[3] + marge))
        info["boite"] = [round(boite[0] / im.size[0], 4), round(boite[1] / im.size[1], 4),
                         round(boite[2] / im.size[0], 4), round(boite[3] / im.size[1], 4)]
        sujet = sujet.crop(boite)
    sujet.thumbnail((1600, 1600), Image.LANCZOS)
    sujet.save(f_sujet, optimize=True)
    # fond : trou rebouché à basse définition (inpainting Telea) puis flouté ; hors du trou, l'original
    a = np.asarray(im)
    m = np.asarray(masque)
    ech = 480 / max(im.size)
    petit = cv2.resize(a, None, fx=ech, fy=ech, interpolation=cv2.INTER_AREA)
    pm = cv2.resize(m, (petit.shape[1], petit.shape[0]), interpolation=cv2.INTER_AREA)
    trou = cv2.dilate((pm > 20).astype(np.uint8) * 255, np.ones((15, 15), np.uint8))
    bouche = cv2.inpaint(petit, trou, 9, cv2.INPAINT_TELEA)
    bouche = cv2.GaussianBlur(bouche, (0, 0), 3)
    grand = cv2.resize(bouche, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_CUBIC)
    alpha = cv2.resize(cv2.GaussianBlur(trou, (0, 0), 4), (a.shape[1], a.shape[0])).astype(np.float32)[..., None] / 255
    fond = (a * (1 - alpha) + grand * alpha).astype(np.uint8)
    Image.fromarray(fond).save(f_fond, "JPEG", quality=85, optimize=True, progressive=True)
    couverture = float((m > 128).mean())
    print(f"   détourage {image.name} : sujet = {couverture:.0%} de l'image → {f_sujet.name}, {f_fond.name}")
    return f_sujet, f_fond


# ---------------------------------------------------------------------------
# Planches-contact
# ---------------------------------------------------------------------------
def _police(taille: int):
    for p in (RACINE / "motion/public/polices", Path("/System/Library/Fonts/Supplemental"), Path("/System/Library/Fonts")):
        for nom in ("FamiljenGrotesk-Regular.ttf", "Arial.ttf", "Helvetica.ttc"):
            for f in p.rglob(nom) if p.exists() else []:
                try:
                    return ImageFont.truetype(str(f), taille)
                except OSError:
                    pass
    return ImageFont.load_default()


def _vignette(fichier: Path, titre: str, lignes: list[str], l: int = 360, surligne: bool = False,
              hmax: int = 480) -> Image.Image:
    im = Image.open(fichier).convert("RGB")
    im.thumbnail((l, hmax), Image.LANCZOS)
    pol, gras = _police(13), _police(15)
    d0 = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    texte = []
    for ligne in lignes:           # retour à la ligne simple
        mots, cur = ligne.split(), ""
        for mot in mots:
            if d0.textlength((cur + " " + mot).strip(), font=pol) > l - 12 and cur:
                texte.append(cur)
                cur = mot
            else:
                cur = (cur + " " + mot).strip()
        texte.append(cur)
    h = 26 + hmax + 8 + 17 * len(texte) + 8
    carte = Image.new("RGB", (l, h), "#10243F")
    d = ImageDraw.Draw(carte)
    d.text((6, 4), titre, font=gras, fill="#EEFF41" if surligne else "#F2F1EC")
    carte.paste(im, ((l - im.size[0]) // 2, 26 + (hmax - im.size[1]) // 2))
    for i, t in enumerate(texte):
        d.text((6, 26 + hmax + 8 + 17 * i), t, font=pol, fill="#F2F1EC")
    return carte


def _assembler(cartes: list[Image.Image], colonnes: int, dest: Path) -> Path:
    if not cartes:
        return dest
    l = cartes[0].size[0]
    rangs = [cartes[i:i + colonnes] for i in range(0, len(cartes), colonnes)]
    hauteurs = [max(c.size[1] for c in r) for r in rangs]
    planche = Image.new("RGB", (min(colonnes, len(cartes)) * (l + 10) + 10, sum(hauteurs) + 10 * (len(rangs) + 1)), "#0A1626")
    y = 10
    for r, hh in zip(rangs, hauteurs):
        for i, c in enumerate(r):
            planche.paste(c, (10 + i * (l + 10), y))
        y += hh + 10
    dest.parent.mkdir(parents=True, exist_ok=True)
    planche.save(dest, "JPEG", quality=88)
    return dest


def planche_recherche(cands: list[dict], dest: Path) -> Path:
    """Planche de vignettes numérotées pour choisir à l'œil avant de télécharger en grand."""
    cartes = []
    for i, c in enumerate(cands, 1):
        d = telecharger_petit(c.get("vignette_url") or c["image_url"])
        if not d:
            continue
        tmp = CACHE / "img" / ("v-" + hashlib.sha1(c["page_url"].encode()).hexdigest() + ".jpg")
        try:
            Image.open(io.BytesIO(d)).convert("RGB").save(tmp, "JPEG")
        except Exception:
            continue
        cartes.append(_vignette(tmp, f"{i}  {c['licence']}  {c['largeur']}×{c['hauteur']}",
                                [c["titre"][:44]], l=250, hmax=230))
    return _assembler(cartes, 6, dest)


def planches(video: str, dossier_candidats: Path | None = None) -> list[Path]:
    """Une planche par scène (candidats côte à côte) + la planche des photos choisies."""
    d = json.loads((PUBLIC / video / "photos.json").read_text())
    dossier_candidats = dossier_candidats or (RACINE.parent / "travail" / "photos-planches")
    faits, choisies = [], []
    for sid, sc in d["scenes"].items():
        cartes = []
        for c in sc.get("candidats", []):
            f = RACINE / "motion" / "public" / c["fichier"]
            elu = c["lettre"] == sc.get("choix")
            cartes.append(_vignette(f, f"{sid}-{c['lettre']}  note {c['note']}" + ("  ← choix" if elu else ""),
                                    [c["credit_court"], c["titre"][:70]], surligne=elu, hmax=300))
            if elu:
                choisies.append(_vignette(f, f"{sid} — {sc.get('sujet', '')[:34]}", [c["credit_court"]]))
        if cartes:
            faits.append(_assembler(cartes, max(3, len(cartes)), dossier_candidats / f"{video}-{sid}.jpg"))
    faits.append(_assembler(choisies, 5, REVUE / f"photos-{video}.jpg"))
    return faits


# ---------------------------------------------------------------------------
def main():
    p = argparse.ArgumentParser(description="Photos libres de droits pour les vidéos Machinal")
    s = p.add_subparsers(dest="cmd", required=True)
    a = s.add_parser("chercher", help="cherche des photos libres (JSON sur la sortie standard)")
    a.add_argument("requete")
    a.add_argument("--n", type=int, default=12)
    a.add_argument("--sources", default="commons,openverse,nasa,loc,pexels,unsplash,pixabay")
    a.add_argument("--refus", action="store_true", help="affiche aussi les images refusées et pourquoi")
    a.add_argument("--planche", help="écrit une planche de vignettes numérotées dans ce fichier JPEG")
    a = s.add_parser("video", help="télécharge, note et choisit les photos d'une vidéo")
    a.add_argument("video")
    a.add_argument("--scene")
    a.add_argument("--n", type=int, default=3)
    a = s.add_parser("planche", help="planches-contact d'une vidéo")
    a.add_argument("video")
    s.add_parser("credits", help="(re)génère CREDITS_PHOTOS.md")
    a = s.add_parser("detourer", help="sujet détouré (PNG) + fond rebouché (JPEG)")
    a.add_argument("image")
    a.add_argument("--modele", default="u2net", choices=list(MODELES_AUTORISES))
    a = s.add_parser("description", help="lignes de crédit pour la description d'une vidéo")
    a.add_argument("video")
    o = p.parse_args()
    if o.cmd == "chercher":
        refus: list[dict] = []
        res = chercher(o.requete, o.n, [x for x in o.sources.split(",") if x in SOURCES], refus)
        sortie = [{k: c[k] for k in CHAMPS_PUBLICS + ["ident"] if k in c} for c in res]
        if o.planche:
            planche_recherche(res, Path(o.planche))
        if o.refus:
            sortie = {"candidats": sortie, "refus": refus}
        print(json.dumps(sortie, ensure_ascii=False, indent=1))
    elif o.cmd == "video":
        traiter_video(o.video, o.scene, o.n)
    elif o.cmd == "planche":
        for f in planches(o.video):
            print(f)
    elif o.cmd == "credits":
        print(generer_credits())
    elif o.cmd == "detourer":
        detourer(o.image, o.modele)
    elif o.cmd == "description":
        print("\n".join(lignes_description(o.video)))


if __name__ == "__main__":
    main()
