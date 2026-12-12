"""
Montage automatique d'une vidéo « voix off + motion design » (format 1).

    python video/monter.py sujets/mon-sujet/        (ou ./video.sh sujets/mon-sujet/)

Entrée : sujets/<sujet>/script.md (+ sujet.json pour les sources)
         + éventuellement sujets/<sujet>/voix.wav (la voix, vraie ou reconstruite)
Sortie : docs/videos/<sujet>/video.mp4 (1080×1920), cover.jpg, description.txt, meta.json

Étapes : 1) lecture du script  2) calage du temps (sur la voix si elle existe, grâce
à Whisper ; sinon au rythme de lecture)  3) dessin des éléments par Chrome
4) animation image par image  5) mixage (musique baissée sous la voix)  6) encodage.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ICI = Path(__file__).resolve().parent
ROOT = ICI.parent
sys.path.insert(0, str(ICI))
sys.path.insert(0, str(ROOT / "outils"))
import calques as C  # noqa: E402
import script_md  # noqa: E402
from article import capturer  # noqa: E402

W, H, FPS = 1080, 1920, 30
SR = 44100
ZONE_HAUT, ZONE_BAS = 330, 1075     # zone des visuels
Y_SOUS_TITRES = 1150                # haut des sous-titres (finissent avant ~1420 : sous l'interface TikTok, rien d'important)
INTRO = 0.5                         # générique de début (secondes)
OUTRO = 3.2                         # générique de fin
MEDIA = json.loads((ROOT / "docs" / "data" / "media.json").read_text(encoding="utf-8"))
THEMES = {"travail": "Travail & emploi", "ecole": "École & éducation", "sante": "Santé", "culture": "Culture & création", "info": "Info & médias",
          "politique": "Politique", "justice": "Justice & libertés", "planete": "Planète & énergie", "guerre": "Guerre & sécurité",
          "economie": "Économie", "quotidien": "Vie quotidienne", "sport": "Sport", "tech": "Modèles & tech"}
RGB = {k: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) for k, v in C.PALETTE.items()}


def ease(p: float) -> float:
    p = min(1.0, max(0.0, p))
    return 1 - (1 - p) ** 3


def ease_io(p: float) -> float:
    p = min(1.0, max(0.0, p))
    return 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2


# ------------------------------------------------------------------
# Calques animés
# ------------------------------------------------------------------
class Calque:
    __slots__ = ("img", "x", "y", "t_in", "t_out", "anim", "d_in", "d_out", "cache", "derive", "groupe")

    def __init__(self, img, x, y, t_in, t_out, anim="monte", d_in=0.5, d_out=0.18, derive=0.0, groupe=None):
        self.img, self.x, self.y = img, int(round(x)), int(round(y))
        self.t_in, self.t_out, self.anim, self.d_in, self.d_out = t_in, t_out, anim, d_in, d_out
        self.cache: dict = {}
        self.derive = derive   # pixels de glissement lent vers le haut pendant toute la durée (effet « vivant »)
        self.groupe = groupe

    def actif(self, t):
        return self.t_in <= t < self.t_out + 0.001

    def alpha_img(self, a: float):
        k = int(round(a * 24))
        if k >= 24:
            return self.img
        if k not in self.cache:
            im = self.img.copy()
            im.putalpha(im.getchannel("A").point(lambda v, f=k / 24: int(v * f)))
            self.cache[k] = im
        return self.cache[k]

    def dessiner(self, frame: Image.Image, t: float):
        p = ease((t - self.t_in) / self.d_in) if self.d_in > 0 else 1.0
        q = ease((self.t_out - t) / self.d_out) if self.d_out > 0 else 1.0
        a = min(p, q)
        if a <= 0.01:
            return
        dy = -self.derive * ((t - self.t_in) / max(0.1, self.t_out - self.t_in))
        x, y = self.x, self.y + dy
        img = self.img
        if self.anim == "monte":
            y += (1 - p) * 42
        elif self.anim == "pop":
            y += (1 - p) * 14
        elif self.anim == "masque":
            # la ligne monte depuis un cache placé à sa position finale
            h = img.height
            decal = int((1 - p) * h * 0.9)
            if decal >= h:
                return
            visible = img.crop((0, 0, img.width, h - decal))
            im = self._a(visible, q, cle=None)
            frame.alpha_composite(im, (int(x), int(y + decal)))
            return
        elif self.anim == "revele":
            w = int(img.width * p)
            if w <= 0:
                return
            im = img.crop((0, 0, w, img.height))
            im = self._a(im, q, cle=None)
            frame.alpha_composite(im, (int(x), int(y)))
            return
        elif self.anim == "echelle":
            s = 0.6 + 0.4 * ease(min(1, (t - self.t_in) / self.d_in) * 1.0)
            w2, h2 = max(1, int(img.width * s)), max(1, int(img.height * s))
            im = img.resize((w2, h2), Image.BICUBIC)
            im = self._a(im, a, cle=None)
            frame.alpha_composite(im, (int(x + (img.width - w2) / 2), int(y + (img.height - h2) / 2)))
            return
        frame.alpha_composite(self.alpha_img(a), (int(x), int(round(y))))

    @staticmethod
    def _a(im, a, cle=None):
        if a >= 0.99:
            return im
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
        return im


# ------------------------------------------------------------------
# Fonds
# ------------------------------------------------------------------
def fond(nom: str) -> Image.Image:
    """Papier ou encre, avec un grain très léger (évite l'aplat numérique et les bandes de compression)."""
    base = np.zeros((H, W, 3), np.float32)
    base[:] = RGB["papier"] if nom == "papier" else RGB["bleu"]   # « encre » = fond bleu de Prusse (charte Machinal)
    rng = np.random.default_rng(3 if nom == "papier" else 5)
    grain = rng.normal(0, 1.0, (H // 2, W // 2)).astype(np.float32)
    grain = np.kron(grain, np.ones((2, 2), np.float32))
    amp = 3.2 if nom == "papier" else 2.6
    base += grain[..., None] * amp
    # vignettage très doux
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2)
    base *= (1 - 0.06 * np.clip(d - 0.25, 0, 1))[..., None]
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")


# ------------------------------------------------------------------
# Découpage des sous-titres et calage du temps
# ------------------------------------------------------------------
def mots_de(texte: str) -> list[dict]:
    """Découpe le texte en mots ; **mot** = mot-clé mis en avant (en jaune surligneur)."""
    out = []
    cle = False
    for brut in texte.split():
        debut = brut.startswith("**")
        if debut:
            cle = True
        propre = brut.replace("**", "")
        out.append({"mot": propre, "cle": cle})
        if brut.endswith("**") or brut.endswith("**,") or brut.endswith("**.") or re.search(r"\*\*[,.;:!?»)]*$", brut):
            cle = False
    out = [m for m in out if m["mot"]]
    # la ponctuation isolée (« » : ; ? !) se colle au mot voisin, avec une espace insécable
    fusion = []
    attente = ""
    for m in out:
        if m["mot"] in ("«", "“", "(", "—", "–") and m is not out[-1]:
            attente += m["mot"] + "\u00a0"
            continue
        if m["mot"] in ("»", "”", ":", ";", "?", "!", ")") and fusion:
            fusion[-1]["mot"] += "\u00a0" + m["mot"]
            continue
        m["mot"] = attente + m["mot"]
        attente = ""
        fusion.append(m)
    return fusion


PETITS = {"à", "de", "d'", "la", "le", "les", "l'", "un", "une", "des", "du", "et", "en", "au", "aux", "ou", "par", "pour", "sur",
          "dans", "avec", "que", "qui", "ne", "se", "ce", "sa", "son", "ses", "ta", "ton", "tes", "leur", "plus", "pas", "est", "c'est"}


def morceaux(mots: list[dict], max_car=34, max_mots=6) -> list[list[int]]:
    """Regroupe les mots en sous-titres de 1 à 2 lignes, en coupant de préférence après une ponctuation."""
    groupes, cur, n = [], [], 0
    for i, m in enumerate(mots):
        l = len(m["mot"]) + 1
        if cur and (n + l > max_car or len(cur) >= max_mots):
            groupes.append(cur)
            cur, n = [], 0
        cur.append(i)
        n += l
        if re.search(r"[.!?;:][\s\u00a0»”)]*$", m["mot"]) or (re.search(r",$", m["mot"]) and n > max_car * 0.55):
            groupes.append(cur)
            cur, n = [], 0
    if cur:
        groupes.append(cur)
    # un sous-titre ne finit pas sur un petit mot (« à », « de »…) : il passe au suivant
    for k in range(len(groupes) - 1):
        while len(groupes[k]) > 2 and mots[groupes[k][-1]]["mot"].lower() in PETITS:
            groupes[k + 1].insert(0, groupes[k].pop())
    # évite un dernier mot tout seul
    if len(groupes) > 1 and len(groupes[-1]) == 1 and len(groupes[-2]) < max_mots:
        dernier = groupes.pop()
        groupes[-1] += dernier
    return groupes


def caler_sans_voix(blocs: list[dict], t0: float) -> float:
    """Sans voix : chaque mot apparaît au rythme d'une lecture posée (2,6 mots/s), pauses aux ponctuations."""
    t = t0
    for b in blocs:
        b["t0"] = t
        mots = b["mots"]
        tm = t + 0.35
        for m in mots:
            m["t"] = tm
            base = 0.25 + 0.016 * len(m["mot"])
            if re.search(r"[.!?]$", m["mot"]):
                base += 0.32
            elif re.search(r"[,;:]$", m["mot"]):
                base += 0.12
            m["d"] = base
            tm += base
        fin = tm + 0.45
        if not mots:
            fin = t + max(2.8, float(b["ecran"].get("duree", 3.2)))
        if b["ecran"].get("duree"):
            fin = max(fin, t + float(b["ecran"]["duree"]))
        b["t1"] = fin
        t = fin
    return t


def caler_sur_voix(blocs: list[dict], t0: float, mots_voix: list[dict]) -> float:
    """Avec voix : on aligne les mots du script sur les mots reconnus par Whisper (dans l'ordre)."""
    import difflib

    def n(s):
        return re.sub(r"[^\wà-ÿ]", "", s.lower())

    script = [(bi, mi, n(m["mot"])) for bi, b in enumerate(blocs) for mi, m in enumerate(b["mots"])]
    reco = [n(w["mot"]) for w in mots_voix]
    sm = difflib.SequenceMatcher(a=[s[2] for s in script], b=reco, autojunk=False)
    temps = [None] * len(script)
    for a, bb, size in sm.get_matching_blocks():
        for k in range(size):
            temps[a + k] = (mots_voix[bb + k]["debut"] + t0, mots_voix[bb + k]["fin"] - mots_voix[bb + k]["debut"])
    # interpolation des trous
    connus = [i for i, x in enumerate(temps) if x]
    for i in range(len(temps)):
        if temps[i] is None:
            av = max([j for j in connus if j < i], default=None)
            ap = min([j for j in connus if j > i], default=None)
            if av is not None and ap is not None:
                f = (i - av) / (ap - av)
                temps[i] = (temps[av][0] + f * (temps[ap][0] - temps[av][0]), 0.3)
            elif av is not None:
                temps[i] = (temps[av][0] + 0.35 * (i - av), 0.3)
            else:
                temps[i] = (t0 + 0.35 * i, 0.3)
    for (bi, mi, _), (tt, d) in zip(script, temps):
        blocs[bi]["mots"][mi]["t"] = tt
        blocs[bi]["mots"][mi]["d"] = d
    t = t0
    for i, b in enumerate(blocs):
        b["t0"] = t if i == 0 else blocs[i - 1]["t1"]
        if b["mots"]:
            fin_mots = b["mots"][-1]["t"] + b["mots"][-1]["d"]
            suivant = next((bl["mots"][0]["t"] for bl in blocs[i + 1:] if bl["mots"]), fin_mots + 0.6)
            b["t1"] = max(fin_mots + 0.15, suivant - 0.12)
        else:
            b["t1"] = b["t0"] + max(2.8, float(b["ecran"].get("duree", 3.0)))
        b["t0"] = min(b["t0"], b["mots"][0]["t"] - 0.3) if b["mots"] else b["t0"]
    return blocs[-1]["t1"]


# ------------------------------------------------------------------
# Construction des visuels de chaque bloc (HTML → calques)
# ------------------------------------------------------------------
def liste(v) -> list[str]:
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def html_element(e: dict, dossier: Path, sombre: bool) -> tuple[str, dict]:
    """Renvoie le HTML des calques du visuel + des consignes d'animation par identifiant."""
    typ = (e.get("type") or "").lower()
    anim: dict[str, tuple[str, float]] = {}   # id -> (animation, délai)
    h = ""
    src = f'<div class="calque c source" data-id="src">{C.inline(e["source"])}</div>' if e.get("source") else ""
    if typ in ("titre", "accroche") and not e.get("texte") and e.get("titre"):
        e = {**e, "texte": e["titre"]}          # on accepte « titre: » comme « texte: »
    if typ == "liste" and not e.get("points") and e.get("liste"):
        e = {**e, "points": e["liste"]}         # on accepte « liste: » comme « points: »
    if typ in ("titre", "accroche"):
        if e.get("texte", "").rstrip().endswith(".") and not e["texte"].rstrip().endswith(".."):
            e = {**e, "texte": e["texte"].rstrip()[:-1]}   # (ancienne charte : carré final ; masqué dans la charte Machinal)
        pt = "" if e.get("texte", "").rstrip()[-1:] in "?!…" else '<span class="pt"></span>'
        kick = f'<div class="calque c kicker" data-id="k">{C.esc(e["surtitre"])}</div>' if e.get("surtitre") else ""
        h = f'<div class="pile">{kick}<div class="calque c titre" data-id="t" style="margin-top:22px;position:relative;font-size:{e.get("taille", 104)}px">{C.inline(e.get("texte", ""))}{pt}</div></div>'
        anim = {"k": ("monte", 0.0), "t": ("masque", 0.08)}
    elif typ == "chiffre":
        val = e.get("valeur", "")
        taille = int(e.get("taille", 0)) or (300 if len(val) <= 4 else 240 if len(val) <= 6 else 180 if len(val) <= 9 else 130)
        kick = f'<div class="calque c kicker" data-id="k" style="position:relative;margin-bottom:26px">{C.esc(e["surtitre"])}</div>' if e.get("surtitre") else ""
        h = (f'<div class="pile">{kick}<div class="calque c chiffre" data-id="v" style="position:relative;font-size:{taille}px;color:var(--accent)">{C.esc(val)}</div>'
             f'<div class="calque c legende" data-id="l" style="position:relative;margin-top:34px">{C.inline(e.get("legende", ""))}</div></div>')
        anim = {"k": ("monte", 0.0), "v": ("masque", 0.05), "l": ("monte", 0.35)}
    elif typ == "citation":
        h = (f'<div class="pile"><div class="calque c guillemet" data-id="g" style="position:relative">«</div>'
             f'<div class="calque c citation" data-id="q" style="position:relative;margin-top:40px">{C.inline(e.get("texte", ""))}</div>'
             f'<div class="calque c auteur" data-id="a" style="position:relative;margin-top:36px">{C.esc(e.get("auteur", ""))}<span>{C.esc(e.get("role", ""))}</span></div></div>')
        anim = {"g": ("echelle", 0.0), "q": ("monte", 0.15), "a": ("monte", 0.45)}
    elif typ == "texte":
        h = f'<div class="calque c texte-cle" data-id="t" style="top:0">{C.inline(e.get("texte", ""))}</div>'
        anim = {"t": ("masque", 0.0)}
    elif typ == "article":
        info = capturer(e["url"], dossier / "medias") if e.get("url") else {}
        titre = e.get("titre") or info.get("titre", "")
        if e.get("surligne") and e["surligne"] in titre:
            titre_html = C.esc(titre).replace(C.esc(e["surligne"]), f"<mark>{C.esc(e['surligne'])}</mark>")
        else:
            titre_html = C.esc(titre)
        img = ""
        if info.get("image") and str(e.get("image", "non")).lower() == "oui":  # photos de presse : jamais par défaut (droits)
            img = f'<img class="img" src="{C.image_data_uri(dossier / "medias" / info["image"])}">'
        ch = e.get("chapo", info.get("chapo", ""))
        if ch and len(ch) > 200:
            ch = ch[:200].rsplit(" ", 1)[0] + "…"
        chapo = f'<div class="chapo">{C.esc(ch)}</div>' if ch and str(e.get("chapo", "")).lower() != "non" else ""
        media = e.get("media") or info.get("media", "")
        date = e.get("date") or info.get("date", "")
        dom = re.sub(r"^https?://(www\.)?([^/]+).*", r"\2", info.get("url") or e.get("url", ""))
        h = (f'<div class="calque c carte-article" data-id="art" style="top:0;transform:rotate(-1.2deg)">'
             f'<div class="tete"><span class="media">{C.esc(media)}</span><span class="date">{C.esc(date)}</span></div>'
             f'<div class="h">{titre_html}</div>{chapo}{img}<div class="url" style="padding-top:{18 if img else 0}px">{C.esc(dom)}</div></div>')
        anim = {"art": ("monte", 0.0)}
    elif typ == "carte":
        zone = e.get("zone", "monde")
        rouges = liste(e.get("pays"))
        bleus = liste(e.get("pays_noirs"))
        pts = []
        for p in liste(e.get("points")):
            m = re.match(r"(.+?)\s*\(\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*\)", p)
            if m:
                pts.append((m.group(1), float(m.group(2)), float(m.group(3))))
        base, rs, svg_pts, hc = C.carte_svg(zone, rouges, bleus, pts, sombre=sombre)
        dy_c = 80 if e.get("titre") else 0
        couches = "".join(f'<div class="calque c" data-id="p{i}" style="top:{dy_c}px">{svg}</div>' for i, svg in enumerate(rs.values()))
        kick = f'<div class="calque c kicker" data-id="k" style="top:0">{C.esc(e["titre"])}</div>' if e.get("titre") else ""
        leg = ""
        if e.get("legende"):
            items = liste(e["legende"])
            leg = '<div class="calque c legende-carte" data-id="leg" style="top:%dpx">%s</div>' % (hc + 28 + dy_c, "".join(f'<span class="{"b" if k else ""}">{C.esc(x)}</span>' for k, x in enumerate(items)))
        h = (kick + f'<div class="calque c" data-id="base" style="top:{dy_c}px">{base}</div>' + couches
             + (f'<div class="calque c" data-id="pts" style="top:{dy_c}px">{svg_pts}</div>' if svg_pts else "") + leg)
        anim = {"k": ("monte", 0.0), "base": ("fondu", 0.0), "pts": ("pop", 0.9 + 0.2 * len(rs)), "leg": ("monte", 0.8)}
        for i in range(len(rs)):
            anim[f"p{i}"] = ("fondu", 0.5 + 0.22 * i)
    elif typ in ("schema", "etapes"):
        etapes = liste(e.get("etapes"))
        details = liste(e.get("details"))
        kick = f'<div class="calque c kicker" data-id="k" style="position:relative;margin-bottom:34px">{C.esc(e["titre"])}</div>' if e.get("titre") else ""
        items = []
        for i, et in enumerate(etapes):
            d = f"<small>{C.inline(details[i])}</small>" if i < len(details) and details[i] else ""
            rouge = " r" if i == len(etapes) - 1 and e.get("final_rouge", "oui") != "non" else ""
            items.append(f'<div class="calque c etape" data-id="e{i}" style="position:relative"><div class="n{rouge}">{i + 1}</div><div class="t">{C.inline(et)}{d}</div></div>')
            if i < len(etapes) - 1:
                items.append(f'<div class="calque c fleche" data-id="f{i}" style="position:relative"><i></i></div>')
        h = f'<div class="pile">{kick}{"".join(items)}</div>'
        anim = {"k": ("monte", 0.0)}
        n = len(etapes)
        for i in range(n):
            anim[f"e{i}"] = ("monte", 0.2 + i * float(e.get("rythme", 0.9)))
            anim[f"f{i}"] = ("revele", 0.2 + i * float(e.get("rythme", 0.9)) + 0.45)
    elif typ == "liste":
        pts = liste(e.get("points"))
        kick = f'<div class="calque c kicker" data-id="k" style="position:relative;margin-bottom:34px">{C.esc(e["titre"])}</div>' if e.get("titre") else ""
        items = "".join(f'<div class="calque c point" data-id="i{i}" style="position:relative;margin-bottom:34px">{C.inline(p)}</div>' for i, p in enumerate(pts))
        h = f'<div class="pile">{kick}{items}</div>'
        anim = {"k": ("monte", 0.0)} | {f"i{i}": ("monte", 0.25 + i * float(e.get("rythme", 0.8))) for i in range(len(pts))}
    elif typ in ("comparaison", "barres"):
        barres = []
        for b in liste(e.get("barres")):
            lab, _, v = b.rpartition("=")
            barres.append((lab.strip(), v.strip()))
        vals = [float(re.sub(r"[^\d.]", "", v.replace(",", ".")) or 0) for _, v in barres]
        mx = max(vals) if vals else 1
        unite = ("\u202f" + C.esc(e["unite"])) if e.get("unite") else ""
        kick = f'<div class="calque c kicker" data-id="k" style="position:relative;margin-bottom:40px">{C.esc(e["titre"])}</div>' if e.get("titre") else ""
        items = []
        for i, ((lab, v), x) in enumerate(zip(barres, vals)):
            rouge = " r" if i == int(e.get("rouge", len(barres) - 1)) else ""
            items.append(f'<div class="calque c barre-lab" data-id="l{i}" style="position:relative"><span>{C.esc(lab)}</span><span class="v">{C.esc(v)}{unite}</span></div>'
                         f'<div class="calque c barre{rouge}" data-id="b{i}" style="position:relative;width:{max(12, x / mx * 864):.0f}px;margin-bottom:44px"></div>')
        h = f'<div class="pile">{kick}{"".join(items)}</div>'
        anim = {"k": ("monte", 0.0)}
        for i in range(len(barres)):
            anim[f"l{i}"] = ("monte", 0.2 + i * 0.6)
            anim[f"b{i}"] = ("revele", 0.35 + i * 0.6)
    elif typ == "chronologie":
        dates = []
        for d in liste(e.get("dates")):
            an, _, ev = d.partition("=")
            dates.append((an.strip(), ev.strip()))
        kick = f'<div class="calque c kicker" data-id="k" style="position:relative;margin-bottom:40px">{C.esc(e["titre"])}</div>' if e.get("titre") else ""
        items = "".join(f'<div class="calque c date-chrono" data-id="d{i}" style="position:relative;margin-bottom:44px"><div class="an">{C.esc(a)}</div><div class="ev">{C.inline(ev)}</div></div>' for i, (a, ev) in enumerate(dates))
        h = f'<div class="pile">{kick}{items}</div>'
        anim = {"k": ("monte", 0.0)} | {f"d{i}": ("monte", 0.25 + i * float(e.get("rythme", 0.8))) for i in range(len(dates))}
    elif typ == "image":
        chemin = e.get("fichier", "")
        p = (dossier / chemin) if chemin else None
        if p and p.exists():
            h = (f'<div class="calque c" data-id="im" style="top:0"><img src="{C.image_data_uri(p)}" style="width:864px;border-radius:10px;display:block;max-height:640px;object-fit:cover"></div>'
                 + (f'<div class="calque c source" data-id="cr" style="top:{min(660, 640) + 16}px">{C.esc(e.get("credit", ""))}</div>' if e.get("credit") else ""))
            anim = {"im": ("fondu", 0.0), "cr": ("monte", 0.4)}
    if src:
        h += src
        anim["src"] = ("monte", 0.6)
    return h, anim


def construire_visuels(atelier: C.Atelier, bloc: dict, dossier: Path) -> list[Calque]:
    e = bloc["ecran"]
    sombre = bloc["fond"] == "encre"
    corps, anim = html_element(e, dossier, sombre)
    if not corps:
        return []
    rendus = atelier.rendre(f'<div style="position:absolute;left:0;top:{ZONE_HAUT}px;width:{W}px">{corps}</div>', sombre=sombre)
    if not rendus:
        return []
    # la source va en bas de la zone ; le reste est centré verticalement dans la zone des visuels
    corps_r = [r for r in rendus if r["id"] != "src"]
    src_r = [r for r in rendus if r["id"] == "src"]
    if corps_r:
        haut = min(r["y"] for r in corps_r)
        bas = max(r["y"] + r["h"] for r in corps_r)
        dispo_bas = ZONE_BAS - (70 if src_r else 0)
        dispo = dispo_bas - ZONE_HAUT
        if bas - haut > dispo:  # trop grand : on réduit tout le visuel pour qu'il tienne dans sa zone
            f = dispo / (bas - haut)
            for r in corps_r:
                r["img"] = r["img"].resize((max(1, int(r["img"].width * f)), max(1, int(r["img"].height * f))), Image.LANCZOS)
                r["x"] = C.X0 + (r["x"] - C.X0) * f + (C.LARGEUR * (1 - f)) / 2
                r["y"] = haut + (r["y"] - haut) * f
                r["h"] = r["img"].height
                r["w"] = r["img"].width
            bas = haut + (bas - haut) * f
        decal = (ZONE_HAUT + (dispo_bas - ZONE_HAUT - (bas - haut)) / 2) - haut
        if e.get("type") in ("titre", "accroche", "texte"):
            decal = (ZONE_HAUT + (dispo_bas - ZONE_HAUT - (bas - haut)) * 0.55) - haut
        for r in corps_r:
            r["y"] += decal
    if src_r:
        bas_contenu = max((r["y"] + r["h"] for r in corps_r), default=ZONE_BAS - 60)
        src_r[0]["y"] = min(ZONE_BAS - src_r[0]["h"], bas_contenu + 34)
    out = []
    t0, t1 = bloc["t0"], bloc["t1"]
    entree = 0.12
    for r in rendus:
        a, delai = anim.get(r["id"], ("monte", 0.0))
        derive = 16 if e.get("type") in ("article", "image", "carte") else 6
        out.append(Calque(r["img"], r["x"], r["y"], t0 + entree + delai, t1 - 0.02, a, d_in=0.55 if a != "revele" else 0.6, derive=derive))
    return out


def mot_html(m: dict) -> str:
    """Un mot de sous-titre ; pour un mot-clé, seul le mot est surligné, pas la ponctuation qui l'entoure."""
    if not m["cle"]:
        return C.esc(m["mot"])
    g = re.match(r"^([«“(—–\u00a0]*)(.*?)([\u00a0]?[»”:;?!),.]*)$", m["mot"])
    avant, coeur, apres = (g.group(1), g.group(2), g.group(3)) if g else ("", m["mot"], "")
    return f'{C.esc(avant)}<span class="kk">{C.esc(coeur)}</span>{C.esc(apres)}'


def construire_sous_titres(atelier: C.Atelier, bloc: dict, sur_video: bool = False) -> list[Calque]:
    mots = bloc["mots"]
    if not mots:
        return []
    groupes = morceaux(mots)
    sombre = bloc["fond"] == "encre"
    cl_ombre = " ombre" if sur_video else ""
    html = ""
    for g, idx in enumerate(groupes):
        spans = " ".join(f'<span data-i="{i}" class="{"k" if mots[i]["cle"] else ""}">{mot_html(mots[i])}</span>' for i in idx)
        html += f'<div class="calque c sous-titre{cl_ombre}" data-id="g{g}" style="top:{Y_SOUS_TITRES + g * 400}px">{spans}</div>'
    rendus = atelier.rendre(html, sombre=sombre, mesurer="span[data-i]")
    out = []
    for g, (idx, r) in enumerate(zip(groupes, rendus)):
        fin_groupe = mots[groupes[g + 1][0]]["t"] - 0.04 if g + 1 < len(groupes) else bloc["t1"] - 0.05
        y_base = Y_SOUS_TITRES
        for s in r["sous"]:
            i = s["i"]
            m = 22 if sur_video else 0
            box = (max(0, int(s["x"]) - 8 - m), max(0, int(s["y"]) - 4 - m), min(r["img"].width, int(s["x"] + s["w"]) + 8 + m), min(r["img"].height, int(s["y"] + s["h"]) + 6 + m))
            img = r["img"].crop(box)
            out.append(Calque(img, r["x"] + box[0], y_base + box[1], mots[i]["t"], fin_groupe, "revele" if s["k"] else "pop",
                              d_in=0.2 if s["k"] else 0.14, d_out=0.08))
    return out


def construire_bandeau(atelier: C.Atelier, domaine: str, breaking: bool = False) -> dict:
    lab = "● Dernière minute" if breaking else THEMES.get(domaine, "")
    corps = (f'<div class="calque marque" data-id="m" style="position:absolute;left:72px;top:190px">{C.esc(MEDIA["nom"])}<i></i></div>'
             f'<div class="calque domaine" data-id="d" style="position:absolute;right:72px;top:200px">{C.esc(lab)}</div>')
    clair = {r["id"]: r for r in atelier.rendre(corps)}
    sombre = {r["id"]: r for r in atelier.rendre(corps, sombre=True)}
    return {"clair": clair, "sombre": sombre}


def construire_intro_outro(atelier: C.Atelier, sources: list[str], voix: str) -> dict:
    mention = {"clone": "Voix de Paolo reconstruite par IA.", "vraie": "", "aucune": ""}.get(voix, "")
    srcs = " · ".join(sources[:5])
    corps = (f'<div class="calque fin-titre" data-id="t" style="position:absolute;left:72px;top:640px">{C.esc(MEDIA["nom"])}<i></i></div>'
             f'<div class="calque fin-base c" data-id="b" style="top:820px">{C.esc(MEDIA.get("baseline", ""))}</div>'
             + (f'<div class="calque fin-src c" data-id="s" style="top:1010px"><b>Sources</b> · {C.esc(srcs)}<br>Liens complets en description.</div>' if srcs.strip() else "")
             + (f'<div class="calque c" data-id="ia" style="top:1180px"><span class="mention-ia">{C.esc(mention)}</span></div>' if mention else "")
             + f'<div class="calque c" data-id="suivre" style="top:1260px;font:500 30px/1 Martian;letter-spacing:.04em;color:var(--attenue)">@{C.esc(MEDIA.get("pseudo", ""))}</div>')
    fin = {r["id"]: r for r in atelier.rendre(corps)}
    intro = {r["id"]: r for r in atelier.rendre(
        f'<div class="calque fin-titre" data-id="t" style="position:absolute;left:72px;top:820px;color:var(--papier)">{C.esc(MEDIA["nom"])}<i></i></div>', sombre=True)}
    return {"fin": fin, "intro": intro}


# ------------------------------------------------------------------
# Audio
# ------------------------------------------------------------------
def lire_audio(chemin: Path, duree: float) -> np.ndarray:
    """Décode n'importe quel fichier audio en stéréo 44,1 kHz (float32)."""
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(chemin), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-t", f"{duree:.2f}", "-"],
                       capture_output=True, check=True)
    x = np.frombuffer(p.stdout, np.float32).reshape(-1, 2).copy()
    n = int(duree * SR)
    if len(x) < n:
        x = np.pad(x, ((0, n - len(x)), (0, 0)))
    return x[:n]


def normaliser(wav: Path, cible: float = -15.0) -> None:
    """Met le son au bon volume pour les réseaux (≈ -15 LUFS, crêtes sous -1,5 dB), en deux passes (mesure, puis réglage)."""
    mesure = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(wav), "-af", f"loudnorm=I={cible}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                            capture_output=True, text=True).stderr
    m = json.loads(mesure[mesure.rindex("{"): mesure.rindex("}") + 1])
    filtre = (f"loudnorm=I={cible}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
              f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    tmp = wav.with_name(wav.stem + "-norm.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-af", filtre, "-ar", str(SR), str(tmp)], check=True)
    tmp.replace(wav)


def mixer(duree: float, blocs: list[dict], domaine: str, voix_wav: Path | None, t_voix: float, sortie: Path) -> None:
    n = int(duree * SR)
    musique_f = ICI / "sons" / ("fond-tension.mp3" if domaine in ("politique", "guerre", "justice") else "fond-veille.mp3")
    mus = lire_audio(musique_f, duree)
    mix = np.zeros((n, 2), np.float32)
    if voix_wav and voix_wav.exists():
        v = lire_audio(voix_wav, duree - t_voix)
        v = np.pad(v, ((int(t_voix * SR), 0), (0, 0)))[:n]
        # « ducking » : la musique baisse automatiquement quand la voix parle
        env = np.abs(v).mean(axis=1)
        k = int(0.25 * SR)
        env = np.convolve(env, np.ones(k) / k, mode="same")
        parle = np.clip(env / 0.02, 0, 1)
        gain_mus = 0.42 - 0.30 * parle
        mix += v * 1.0 + mus * gain_mus[:, None]
    else:
        mix += mus * 0.62
    # fondu de fin de la musique
    f = int(2.5 * SR)
    mix[-f:] *= np.linspace(1, 0, f)[:, None]
    # petits sons : générique au début et à la fin, « tic » aux changements de plan
    def poser(fichier, t, g):
        s = lire_audio(ICI / "sons" / fichier, 2.0)
        i = int(t * SR)
        if i >= n:
            return
        m = min(len(s), n - i)
        mix[i:i + m] += s[:m] * g
    poser("generique.mp3", 0.0, 0.55)
    for b in blocs[1:]:
        poser("transition.mp3", b["t0"], 0.35)
    poser("generique.mp3", duree - OUTRO + 0.1, 0.45)
    pic = np.max(np.abs(mix))
    if pic > 0.89:
        mix *= 0.89 / pic
    pcm = (mix * 32767).astype("<i2")
    with wave.open(str(sortie), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


# ------------------------------------------------------------------
# Programme principal
# ------------------------------------------------------------------
def transcrire_voix(wav: Path) -> list[dict]:
    """Horodatage mot par mot de la voix avec Whisper (faster-whisper, en local, gratuit)."""
    from faster_whisper import WhisperModel

    modele = WhisperModel("small", device="cpu", compute_type="int8", download_root=str(ROOT.parent / "modeles" / "whisper"))
    segs, _ = modele.transcribe(str(wav), language="fr", word_timestamps=True, vad_filter=False)
    return [{"mot": w.word.strip(), "debut": w.start, "fin": w.end} for s in segs for w in (s.words or [])]


def monter(dossier: Path, apercu: bool = False, qualite: str = "normale") -> Path:
    debut_chrono = time.time()
    dossier = dossier.resolve()
    slug = dossier.name
    sc = script_md.lire(dossier / "script.md")
    sujet = json.loads((dossier / "sujet.json").read_text(encoding="utf-8")) if (dossier / "sujet.json").exists() else {}
    domaine = sc["meta"].get("domaine") or sujet.get("domaine", "tech")
    blocs = sc["blocs"]
    breaking = sc["meta"].get("format", "") == "breaking"   # format court (15-20 s), tout sur encre, bandeau « Dernière minute »
    for i, b in enumerate(blocs):
        b["mots"] = mots_de(b["voix"])
        b["fond"] = b["ecran"].get("fond") or ("encre" if b["partie"] in ("accroche", "chute") or breaking else "papier")

    # La voix : vraie voix (voix-vraie.wav) ou reconstruite (voix.wav) ; sinon pas de voix.
    voix_wav, voix_type = None, "aucune"
    for nom, typ in (("voix-vraie.wav", "vraie"), ("voix.wav", "clone")):
        if (dossier / nom).exists():
            voix_wav, voix_type = dossier / nom, typ
            break
    t_debut = INTRO
    if voix_wav:
        print("• Calage des sous-titres sur la voix (Whisper)…")
        duree_contenu = caler_sur_voix(blocs, t_debut, transcrire_voix(voix_wav))
    else:
        print("• Pas de voix : texte à l'écran au rythme de lecture.")
        duree_contenu = caler_sans_voix(blocs, t_debut)
    duree = duree_contenu + OUTRO
    print(f"• Durée : {duree:.1f} s ({len(blocs)} blocs)")

    print("• Dessin des éléments (Chrome)…")
    atelier = C.Atelier()
    try:
        calques: list[Calque] = []
        for b in blocs:
            calques += construire_visuels(atelier, b, dossier)
            calques += construire_sous_titres(atelier, b)
        bandeau = construire_bandeau(atelier, domaine, breaking)
        sources_noms = []
        for s in sujet.get("sources", []):
            if s.get("media") and s["media"] not in sources_noms:
                sources_noms.append(s["media"])
        if sc["meta"].get("sources_ecran"):
            sources_noms = [x.strip() for x in sc["meta"]["sources_ecran"].split(",")]
        io = construire_intro_outro(atelier, sources_noms, voix_type)
    finally:
        atelier.fermer()

    fonds = {"papier": fond("papier"), "encre": fond("encre")}
    t_outro = duree - OUTRO
    # calques du générique de fin
    fin = io["fin"]
    ordre_fin = [("t", "masque", 0.15), ("b", "monte", 0.45), ("s", "monte", 0.7), ("ia", "monte", 0.85), ("suivre", "monte", 1.0)]
    for k, a, d in ordre_fin:
        if k in fin:
            r = fin[k]
            calques.append(Calque(r["img"], r["x"], r["y"], t_outro + d, duree + 1, a, d_in=0.55, d_out=0))

    sortie_dir = ROOT / "docs" / "videos" / slug
    sortie_dir.mkdir(parents=True, exist_ok=True)
    travail = ROOT.parent / "travail" / "rendus"
    travail.mkdir(parents=True, exist_ok=True)
    wav = travail / f"{slug}-mix.wav"
    print("• Mixage audio…")
    mixer(duree, blocs, domaine, voix_wav, t_debut, wav)
    normaliser(wav, -15.0 if voix_wav else -16.0)

    mp4 = sortie_dir / "video.mp4"
    fps = 15 if apercu else FPS
    n_img = int(duree * fps)
    crf = {"normale": "20", "haute": "17"}.get(qualite, "20")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
           "-i", str(wav), "-c:v", "libx264", "-preset", "medium" if not apercu else "veryfast", "-crf", crf, "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", str(mp4)]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    print(f"• Rendu de {n_img} images…")
    tri = sorted(calques, key=lambda c: c.t_in)
    intro = io["intro"]["t"]
    for f in range(n_img):
        t = f / fps
        # fond du bloc en cours (avec volet de transition quand le fond change)
        if t >= t_outro:
            nom_fond = "papier"
            b_prec = blocs[-1]["fond"]
            p = ease_io((t - t_outro) / 0.4)
        else:
            bi = next((i for i, b in enumerate(blocs) if b["t0"] <= t < b["t1"]), 0)
            nom_fond = blocs[bi]["fond"] if t >= INTRO else "encre"
            b_prec = blocs[bi - 1]["fond"] if bi > 0 else "encre"
            p = ease_io((t - blocs[bi]["t0"]) / 0.4) if t >= INTRO else 1
        if b_prec != nom_fond and p < 1:
            frame = fonds[b_prec].copy()
            hh = int(H * p)
            if hh > 0:
                frame.paste(fonds[nom_fond].crop((0, H - hh, W, H)), (0, H - hh))
        else:
            frame = fonds[nom_fond].copy()
        # générique de début : nom du média, 0,5 s
        if t < INTRO + 0.25:
            pr = ease(t / 0.3)
            c = int(150 * pr)
            dr = ImageDraw.Draw(frame)
            a = 1 - ease((t - INTRO + 0.1) / 0.3) if t > INTRO - 0.1 else 1
            if a > 0.02:
                im = intro["img"] if a > 0.98 else Calque._a(intro["img"], a)
                frame.alpha_composite(im, (int(intro["x"]), int(intro["y"] + (1 - pr) * 30)))
        # bandeau (nom du média + domaine) et filet de progression
        if INTRO * 0.6 <= t < t_outro:
            jeu = bandeau["sombre" if nom_fond == "encre" else "clair"]
            for r in jeu.values():
                frame.alpha_composite(r["img"], (int(r["x"]), int(r["y"])))
            dr = ImageDraw.Draw(frame)
            dr.rectangle((72, 262, W - 72, 264), fill=(42, 65, 102) if nom_fond == "encre" else RGB["filet"])
            prog = max(0.0, min(1, (t - INTRO) / max(1, t_outro - INTRO)))
            dr.rectangle((72, 261, 72 + int((W - 144) * prog), 265), fill=RGB["attenue"] if nom_fond == "encre" else RGB["encre"])
        for c in tri:
            if c.t_in > t:
                break
            if c.actif(t):
                c.dessiner(frame, t)
            elif c.cache and t > c.t_out:
                c.cache.clear()
        enc.stdin.write(frame.convert("RGB").tobytes())
        if f % (fps * 10) == 0:
            print(f"  {t:5.1f} s / {duree:.1f} s")
    enc.stdin.close()
    enc.wait()
    if enc.returncode != 0:
        raise RuntimeError("ffmpeg a échoué")
    wav.unlink(missing_ok=True)   # le mixage intermédiaire ne sert plus (disque)

    # métadonnées, description, cover
    meta = {"duree": round(duree, 1), "voix": voix_type, "rendu_le": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "blocs": len(blocs), "format": sc["meta"].get("format", "motion"),
            "temps_de_rendu_s": round(time.time() - debut_chrono)}
    (sortie_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    (sortie_dir / "description.txt").write_text(description(sc, sujet, voix_type), encoding="utf-8")
    import cover
    cover.creer(sc, sujet, domaine, sortie_dir / "cover.jpg")
    # le sujet passe en « Prêt » dans la conférence de rédaction (sauf simple aperçu)
    if not apercu and sujet and sujet.get("statut") in ("idee", "verifier", "script", "montage"):
        sujet["statut"] = "pret"
        (dossier / "sujet.json").write_text(json.dumps(sujet, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✓ Vidéo prête : {mp4.relative_to(ROOT)} ({duree:.0f} s, rendu en {time.time() - debut_chrono:.0f} s)")
    return mp4


def description(sc: dict, sujet: dict, voix: str) -> str:
    m = sc["meta"]
    lignes = [m.get("description_titre") or m.get("titre", ""), ""]
    if m.get("description"):
        lignes += [m["description"], ""]
    srcs = sujet.get("sources", [])
    if srcs:
        lignes.append("Sources :")
        for s in srcs[: int(m.get("nb_sources_description", 6))]:
            lignes.append(f"– {s.get('media', '')}, « {s.get('titre', '')} »{(' (' + s['date'] + ')') if s.get('date') else ''} : {s.get('lien', '')}")
        lignes.append("")
    if voix == "clone":
        lignes.append("🎙️ Voix de Paolo reconstruite par IA (outil libre, sur son ordinateur). Script écrit et vérifié par un humain.")
    elif voix == "aucune":
        lignes.append("Script écrit et vérifié par la rédaction. Montage automatisé, musique originale.")
    lignes.append("")
    tags = m.get("hashtags") or "#IA #intelligenceartificielle #actu #apprendresurtiktok"
    lignes.append(tags)
    return "\n".join(lignes).strip() + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Monte une vidéo à partir d'un dossier de sujet.")
    ap.add_argument("dossier")
    ap.add_argument("--apercu", action="store_true", help="rendu rapide (15 images/s) pour vérifier")
    ap.add_argument("--qualite", default="normale", choices=["normale", "haute"])
    a = ap.parse_args()
    monter(Path(a.dossier), apercu=a.apercu, qualite=a.qualite)
