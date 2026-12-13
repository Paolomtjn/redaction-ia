"""
Vraie voix : de l'enregistrement brut d'une lecture aux voix off par scène et au jeu de données de clonage.

    ~/media-ia/travail/venv-voix/bin/python video/voix_vraie.py <enregistrement> <texte.md> [--ids a,b,c]

<texte.md> : une section « ## titre » par vidéo, un paragraphe par scène (ce que Paolo devait lire).
L'identifiant de chaque vidéo vient de --ids (dans l'ordre des sections), d'un « {#identifiant} » en fin de
titre, ou à défaut du titre mis en minuscules-avec-tirets.

Ce que fait l'outil, dans l'ordre (chaque étape est mise en cache, --etapes permet d'en rejouer une partie) :
  1. transcrire  Whisper large-v3 (faster-whisper, local) sur tout l'enregistrement, horodatage par mot
                 → <travail>/transcription.json
  2. aligner     chaque paragraphe du texte est retrouvé dans la transcription ; les reprises (phrase redite
                 après un raté), les apartés, les titres lus et les sons non transcrits sont repérés et coupés ;
                 on garde la DERNIÈRE prise. Ce que Paolo a dit en plus ou autrement est gardé et signalé.
                 → <travail>/alignement.json + <travail>/decisions.md (journal lisible, à relire)
  3. monter      passe-haut 70 Hz, coupes au milieu des silences (marges, fondus), pauses plafonnées, raccords
                 comblés avec le vrai bruit de la pièce, niveau à -18 LUFS par paragraphe, crêtes ≤ -1,5 dBTP
                 → <voix-off>/<video>/sN.wav (48 kHz mono 16 bits)
  4. verifier    Whisper relit chaque sN.wav : horodatage des mots sur le fichier final, fidélité, doublons
                 → <voix-off>/<video>/segments.json (même format que la voix reconstruite) + <travail>/controle.json
  5. dataset     une phrase (ou un groupe de 3 à 12 s) par fichier, 48 kHz et 24 kHz, mesures (f0, niveau, débit)
                 → <dataset>/wav, wav24, metadata.csv, RESUME.md
  6. references  un extrait de 10 à 20 s par ton (accroche, explication, chute, question, chiffre)
                 → <references>/*.wav + references.json

Un fichier <travail>/corrections.json permet de reprendre la main :
    {"retirer": [[début, fin, "pourquoi"], ...], "garder": [[début, fin, "pourquoi"], ...]}
(les temps sont ceux de l'enregistrement d'origine ; « retirer » coupe les mots dont le milieu tombe dans
l'intervalle, « garder » interdit à l'outil de les couper).

Garde-fou : aucun fichier de voix ne doit entrer dans le dépôt public ; l'outil refuse d'écrire dans le dépôt
ailleurs que dans un dossier ignoré par git.

Dépendances (venv ~/media-ia/travail/venv-voix) : faster-whisper (MIT), numpy, scipy, soundfile, librosa (ISC),
pyloudnorm (MIT), num2words (LGPL).
"""
from __future__ import annotations

import argparse
import csv
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from voix_clone import UNITES, nombres_en_lettres, unites  # noqa: E402

ICI = Path(__file__).resolve().parent
ROOT = ICI.parent
SR = 48000
CIBLE_LUFS = -18.0
PLAFOND_DBTP = -1.5
PAUSE_MAX_PHRASE = 0.70      # plafond d'une pause entre deux phrases
PAUSE_MAX_INTERNE = 0.50     # plafond d'une pause au milieu d'une phrase
MARGE_AVANT = 0.09           # air gardé avant l'attaque
MARGE_APRES = 0.11           # air gardé après la fin


def dire(*a):
    print(*a, flush=True)


# ================================================================ texte à lire

def lire_texte(md: Path, ids: list[str] | None) -> list[dict]:
    """Sections « ## titre » → [{"id", "titre", "paragraphes": [str]}] (le chapeau avant la 1re section est ignoré)."""
    videos: list[dict] = []
    for ligne in md.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if ligne.startswith("## "):
            titre = ligne[3:].strip()
            m = re.search(r"\{#([\w-]+)\}\s*$", titre)
            ident = m.group(1) if m else None
            titre = re.sub(r"\s*\{#[\w-]+\}\s*$", "", titre)
            videos.append({"id": ident, "titre": titre, "paragraphes": []})
        elif ligne and not ligne.startswith("#") and videos:
            videos[-1]["paragraphes"].append(ligne)
    if ids:
        if len(ids) != len(videos):
            sys.exit(f"--ids : {len(ids)} identifiants pour {len(videos)} sections dans {md.name}")
        for v, i in zip(videos, ids):
            v["id"] = i
    for v in videos:
        if not v["id"]:
            t = unicodedata.normalize("NFD", v["titre"].lower())
            t = "".join(c for c in t if unicodedata.category(c) != "Mn")
            v["id"] = re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:48].rstrip("-")
    return videos


_OUVRANTS = "«“(["


def mots_affiches(texte: str) -> list[str]:
    """Les mots tels qu'on les affiche : la ponctuation isolée est collée au mot voisin (« : » au mot d'avant,
    « « » au mot d'après), « 30 000 » et « 5 % » restent un seul mot."""
    out: list[str] = []
    attente = ""
    for w in texte.split():
        if not re.search(r"\w", w):
            if w in _OUVRANTS:
                attente += w + " "
            elif out:
                out[-1] += (" " + w) if w[0] in ":;?!»" else w
            continue
        w = attente + w
        attente = ""
        if out and re.fullmatch(r"\d{1,3}(?: \d{3})*", out[-1]) and re.fullmatch(r"\d{3}\W*", w):
            out[-1] += " " + w
        elif out and re.sub(r"[^\w%€$]", "", w) in ("%", "€", "$") and re.search(r"\d$", out[-1]):
            out[-1] += " " + w
        else:
            out.append(w)
    return out


def mots_de(texte: str) -> list[str]:
    """Découpe un texte affiché en mots (l'espace insécable ne sépare pas : « conversation. » » est un mot)."""
    return [m for m in re.split(r"[ \t\n]+", texte) if m]


def fin_de_phrase(mot: str) -> bool:
    return bool(re.search(r"[.!?…][»\"”)  ]*$", mot))


# ================================================================ unités de comparaison

def cles(mot: str) -> list[str]:
    """Un mot affiché → ses unités comparables (minuscules, sans accents, nombres en lettres)."""
    m = re.sub(r"\b1(er|ère|re)\b", "premier", mot)
    m = re.sub(r"(\d)\.(\d)", r"\1,\2", m)
    m = re.sub(r"(\d)[   ](\d{3})(?!\d)", r"\1\2", m)
    try:
        dit = nombres_en_lettres(m)
    except Exception:  # noqa: BLE001
        dit = m
    nu = re.sub(r"[^\w%€$]", "", dit)
    if nu in UNITES:
        dit = UNITES[nu]
    return unites(dit)


def unites_de(mots: list[str]) -> tuple[list[str], list[list[int]]]:
    """Unités de comparaison d'une suite de mots + pour chacune, les indices des mots qui la portent."""
    us, idx = [], []
    for k, m in enumerate(mots):
        for u in cles(m):
            us.append(u)
            idx.append([k])
    return us, idx


def fusion_composes(us: list[str], idx: list[list[int]], vocab: set[str]):
    """« watt » + « heure » = « wattheure » si l'autre côté l'écrit en un mot."""
    out_u, out_i = [], []
    k = 0
    while k < len(us):
        fait = False
        for n in (3, 2):
            if k + n <= len(us):
                colle = "".join(us[k:k + n])
                if colle in vocab and not all(u in vocab for u in us[k:k + n]):
                    out_u.append(colle)
                    out_i.append(sorted({i for l in idx[k:k + n] for i in l}))
                    k += n
                    fait = True
                    break
        if not fait:
            out_u.append(us[k])
            out_i.append(idx[k])
            k += 1
    return out_u, out_i


_HOMOPHONES = [{"ce", "se", "ceux"}, {"ces", "ses", "c", "s", "sait", "sais"}, {"on", "ont"}, {"son", "sont"}, {"et", "est", "es", "ai"},
               {"peu", "peut", "peux"}, {"quel", "quelle", "qu", "quels"}, {"ou", "aout"}, {"a", "as", "ah"},
               {"leur", "leurs"}, {"tout", "tous", "toute"}, {"cet", "cette", "sept"}, {"an", "en"}, {"ni", "n", "nie"},
               {"du", "due", "dus"}, {"la", "l"}, {"mai", "mais", "mes", "met"}, {"si", "s", "six", "ci"}]
_HOMO = {}
for _cl in _HOMOPHONES:
    for _u in _cl:
        _HOMO.setdefault(_u, set()).update(_cl)
_SIM: dict[tuple[str, str], int] = {}


def sim(a: str, b: str) -> int:
    """2 = même unité, 1 = quasi la même (variante de transcription, homophone), 0 = autre chose."""
    if a == b:
        return 2
    k = (a, b)
    r = _SIM.get(k)
    if r is None:
        r = 0
        if b in _HOMO.get(a, ()):
            r = 1
        elif len(a) >= 4 and len(b) >= 4 and abs(len(a) - len(b)) <= 3:
            if difflib.SequenceMatcher(a=a, b=b, autojunk=False).ratio() >= 0.8:
                r = 1
        _SIM[k] = r
    return r


# ================================================================ alignement (programmation dynamique)

_APP, _QUASI, _SUB, _OMIS, _INS, _INS_SUITE = 40, 30, -20, -20, -24, -1


def aligner_dp(T: list[str], V: list[str]) -> list[tuple]:
    """Aligne les unités du texte T sur celles de la transcription V.

    Trous dans V « affines » (une prise ratée entière coûte à peine plus qu'un mot en trop) ; à score égal, on
    apparie le texte à l'occurrence la plus TARDIVE (la dernière prise).
    Renvoie la liste ordonnée des opérations : ("=", i, j) apparié, ("~", i, j) quasi, ("x", i, j) autre mot,
    ("-", i, None) unité du texte non dite, ("+", None, j) unité dite en plus."""
    n, m = len(T), len(V)
    NEG = -10 ** 9
    M = [[NEG] * (m + 1) for _ in range(n + 1)]
    I = [[NEG] * (m + 1) for _ in range(n + 1)]
    D = [[NEG] * (m + 1) for _ in range(n + 1)]
    M[0][0] = 0
    for j in range(1, m + 1):
        I[0][j] = _INS + _INS_SUITE * (j - 1)
    for i in range(1, n + 1):
        D[i][0] = _OMIS * i
    for i in range(1, n + 1):
        ti = T[i - 1]
        Mi, Ii, Di, Mp, Ip, Dp = M[i], I[i], D[i], M[i - 1], I[i - 1], D[i - 1]
        for j in range(1, m + 1):
            s = sim(ti, V[j - 1])
            sc = _APP if s == 2 else _QUASI if s == 1 else _SUB
            Mi[j] = max(Mp[j - 1], Ip[j - 1], Dp[j - 1]) + sc
            Ii[j] = max(Mi[j - 1] + _INS, Ii[j - 1] + _INS_SUITE, Di[j - 1] + _INS)
            Di[j] = max(Mp[j], Ip[j], Dp[j]) + _OMIS
    ops = []
    i, j = n, m
    etat = max((M[n][m], 2, "M"), (I[n][m], 1, "I"), (D[n][m], 0, "D"))[2]
    while i > 0 or j > 0:
        if etat == "M":
            s = sim(T[i - 1], V[j - 1])
            ops.append(("=" if s == 2 else "~" if s == 1 else "x", i - 1, j - 1))
            i, j = i - 1, j - 1
            etat = max((M[i][j], 2, "M"), (I[i][j], 1, "I"), (D[i][j], 0, "D"))[2]
        elif etat == "I":
            ops.append(("+", None, j - 1))
            cands = [(M[i][j - 1] + _INS, 2, "M"), (I[i][j - 1] + _INS_SUITE, 1, "I"), (D[i][j - 1] + _INS, 0, "D")]
            j -= 1
            etat = max(cands)[2]
        else:
            ops.append(("-", i - 1, None))
            i -= 1
            etat = max((M[i][j], 2, "M"), (I[i][j], 1, "I"), (D[i][j], 0, "D"))[2]
    ops.reverse()
    return ops


def _lettres_proches(a: str, b: str, seuil: float = 0.7) -> bool:
    return len(a) >= 4 and len(b) >= 4 and difflib.SequenceMatcher(a=a, b=b, autojunk=False).ratio() >= seuil


def marquer_variantes(ops: list[tuple], T: list[str], V: list[str]) -> list[tuple]:
    """Dans un bloc sans appariement, si les lettres mises bout à bout se ressemblent (« 12 000 litres » pour
    « 12 millilitres », « 130 poisons » pour « centres antipoison »), c'est Whisper qui a mal entendu, pas
    Paolo qui a changé : les opérations du bloc deviennent « v » (variante)."""
    out = list(ops)
    k = 0
    while k < len(out):
        if out[k][0] in "=~":
            k += 1
            continue
        e = k
        while e < len(out) and out[e][0] not in "=~":
            e += 1
        bloc = out[k:e]
        # on essaie le bloc entier puis des sous-blocs contigus (pour isoler la variante d'un ajout voisin)
        fait = False
        for a in range(len(bloc)):
            for b in range(len(bloc), a, -1):
                tb = "".join(T[o[1]] for o in bloc[a:b] if o[1] is not None)
                vb = "".join(V[o[2]] for o in bloc[a:b] if o[2] is not None)
                if tb and vb and _lettres_proches(tb, vb, 0.72 if (a, b) == (0, len(bloc)) else 0.8):
                    for q in range(k + a, k + b):
                        out[q] = ("v",) + out[q][1:]
                    fait = True
                    break
            if fait:
                break
        k = e
    return out


class Alignement:
    """Texte (mots affichés) ↔ transcription (mots Whisper) : qui est apparié à qui."""

    def __init__(self, mots_texte: list[str], mots_w: list[str]):
        self.mt, self.mw = mots_texte, mots_w
        T, it = unites_de(mots_texte)
        V, iv = unites_de(mots_w)
        T, it = fusion_composes(T, it, set(V))
        V, iv = fusion_composes(V, iv, set(T))
        self.T, self.it, self.V, self.iv = T, it, V, iv
        self.ops = marquer_variantes(aligner_dp(T, V), T, V)
        self.t_app = [False] * len(mots_texte)   # mot du texte retrouvé (au moins une unité)
        self.w_app = [False] * len(mots_w)       # mot dit apparié au texte
        self.w_vers_t: list[set[int]] = [set() for _ in mots_w]
        self.w_exact = [True] * len(mots_w)      # apparié sans variante ni quasi
        for op, i, j in self.ops:
            if op in "=~v" and i is not None and j is not None:
                for a in it[i]:
                    self.t_app[a] = True
                for b in iv[j]:
                    self.w_app[b] = True
                    self.w_vers_t[b].update(it[i])
                    if op != "=":
                        self.w_exact[b] = False
        n_u = sum(1 for o in self.ops if o[1] is not None)
        self.fidelite = sum(1 for o in self.ops if o[0] in "=~v" and o[1] is not None) / max(1, n_u)

    def dits(self) -> tuple[list[dict], list[dict]]:
        """Ce qui a été dit, dans l'ordre, avec l'orthographe du texte quand le mot est apparié.
        → ([{"mot", "statut": texte|change|ajoute, "w": [indices de mots Whisper], "t": indice texte}], écarts)"""
        seq: list[dict] = []
        vu_t, vu_w = set(), set()
        ecarts: list[dict] = []
        for op, i, j in self.ops:
            tws = self.it[i] if i is not None else []
            wws = self.iv[j] if j is not None else []
            for b in wws:  # mots dits sans équivalent dans le texte
                if b not in vu_w and not self.w_app[b]:
                    vu_w.add(b)
                    remplace = [a for a in tws if not self.t_app[a]]
                    seq.append({"mot": self.mw[b], "statut": "change" if (op == "x" and remplace) else "ajoute", "w": [b],
                                "t": remplace[0] if remplace else None})
            if op in "=~v":
                for a in tws:
                    if a not in vu_t:
                        vu_t.add(a)
                        seq.append({"mot": self.mt[a], "statut": "texte", "w": [], "t": a})
                for b in wws:
                    vu_w.add(b)
                    # rattache le mot Whisper au dernier mot du texte émis qui lui correspond
                    for e in reversed(seq):
                        if e["statut"] == "texte" and e["t"] in self.w_vers_t[b]:
                            if b not in e["w"]:
                                e["w"].append(b)
                            break
        # un mot du texte apparié mais sans mot Whisper propre (mot composé) : on lui prête ceux de son voisin
        for k, e in enumerate(seq):
            if not e["w"]:
                voisins = [seq[q]["w"] for q in (k - 1, k + 1) if 0 <= q < len(seq) and seq[q]["w"]]
                e["w"] = list(voisins[0]) if voisins else []
        omis = [a for a in range(len(self.mt)) if not self.t_app[a]]
        return seq, [{"type": "omis", "t": a, "mot": self.mt[a]} for a in omis] + ecarts


# ================================================================ audio : enveloppe, silences, filtres

def charger_audio(chemin: Path) -> np.ndarray:
    """Lit n'importe quel fichier audio en mono 48 kHz float32 (soundfile, sinon ffmpeg)."""
    import soundfile as sf
    try:
        x, sr = sf.read(str(chemin), dtype="float32", always_2d=True)
        x = x.mean(axis=1)
    except Exception:  # noqa: BLE001
        sr = None
    if sr != SR:
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(chemin), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                           capture_output=True, check=True)
        x = np.frombuffer(r.stdout, dtype=np.float32).copy()
    return np.ascontiguousarray(x, dtype=np.float32)


def passe_haut(x: np.ndarray, fc: float = 70.0) -> np.ndarray:
    """Passe-haut à phase nulle (Butterworth 2 appliqué dans les deux sens : -12 dB à fc/2 environ ×2)."""
    from scipy import signal
    sos = signal.butter(2, fc / (SR / 2), "highpass", output="sos")
    return signal.sosfiltfilt(sos, x).astype(np.float32)


class Enveloppe:
    """Niveau par fenêtres de 10 ms (pas de 5 ms) ; sert à trouver les silences, jamais à couper dans un mot."""

    def __init__(self, x: np.ndarray, seuil: float | None = None):
        self.pas = SR // 200
        n = len(x) // self.pas
        e = (x[: n * self.pas].astype(np.float64) ** 2).reshape(n, self.pas).sum(axis=1)
        e2 = e[:-1] + e[1:] if n > 1 else e
        self.db = 10 * np.log10(e2 / (2 * self.pas) + 1e-12)
        self.bruit = float(np.percentile(self.db, 10))
        self.seuil = float(seuil) if seuil is not None else self.bruit + 14.0
        self.calme = self.db < self.seuil
        self.duree = len(x) / SR

    def _t(self, k: int) -> float:
        return k * self.pas / SR

    def silences(self, ta: float, tb: float, mini: float = 0.04) -> list[tuple[float, float]]:
        """Plages calmes (≥ mini) qui touchent [ta, tb] ; celles qui débordent sont prolongées jusqu'au son."""
        n = len(self.calme)
        a = max(0, min(n - 1, int(ta * SR / self.pas)))
        b = max(a + 1, min(n, int(tb * SR / self.pas) + 1))
        out = []
        k = a
        while k < b:
            if self.calme[k]:
                r0 = k
                while r0 > 0 and self.calme[r0 - 1]:
                    r0 -= 1
                r1 = k
                while r1 < n and self.calme[r1]:
                    r1 += 1
                t0, t1 = self._t(r0), self._t(r1 + 1)
                if t1 - t0 >= mini:
                    out.append((t0, t1))
                k = r1
            else:
                k += 1
        return out

    def creux(self, ta: float, tb: float) -> float:
        """Instant le plus calme de [ta, tb] (quand il n'y a pas de vrai silence où couper)."""
        n = len(self.db)
        a = max(0, min(n - 1, int(ta * SR / self.pas)))
        b = max(a + 1, min(n, int(tb * SR / self.pas) + 1))
        return self._t(a + int(np.argmin(self.db[a:b])) + 1)

    def niveau_max(self, ta: float, tb: float) -> float:
        n = len(self.db)
        a = max(0, min(n - 1, int(ta * SR / self.pas)))
        b = max(a + 1, min(n, int(tb * SR / self.pas) + 1))
        return float(self.db[a:b].max())

    def longs_silences(self, mini: float = 0.5, marge_db: float = 4.0) -> list[tuple[float, float]]:
        """Plages de vrai bruit de pièce (nettement sous le seuil), pour combler les raccords."""
        tres = self.db < (self.seuil - marge_db)
        out, k, n = [], 0, len(tres)
        while k < n:
            if tres[k]:
                r = k
                while r < n and tres[r]:
                    r += 1
                if self._t(r - k) >= mini:
                    out.append((self._t(k) + 0.06, self._t(r) - 0.06))
                k = r
            else:
                k += 1
        return out


def attenuer_clics(x: np.ndarray, env: Enveloppe) -> int:
    """Clics isolés (≤ 30 ms de son entre 200 ms et 100 ms de silence) : atténués de 16 dB, en place.
    Les souffles (plus longs) et les fins de mots (collées à la parole) ne sont pas touchés."""
    calme, pas, n = env.calme, env.pas, len(env.calme)
    k, nb = 0, 0
    while k < n:
        if not calme[k]:
            r = k
            while r < n and not calme[r]:
                r += 1
            if (r - k) <= 6 and k >= 40 and calme[k - 40:k].all() and r + 20 <= n and calme[r:r + 20].all() \
                    and env.db[k:r].max() > env.seuil + 4:
                a, b = max(0, (k - 1) * pas), min(len(x), (r + 2) * pas)
                g = np.ones(b - a, dtype=np.float32)
                rampe = min(int(0.003 * SR), (b - a) // 2)
                g[:] = 0.16
                g[:rampe] = np.linspace(1, 0.16, rampe)
                g[-rampe:] = np.linspace(0.16, 1, rampe)
                x[a:b] *= g
                nb += 1
            k = r
        else:
            k += 1
    return nb


def fondu_croise(a: np.ndarray, b: np.ndarray, n: int) -> np.ndarray:
    """Recolle a puis b en les fondant sur n échantillons (puissance constante : ce sont deux bruits de pièce)."""
    n = min(n, len(a), len(b))
    if n <= 0:
        return np.concatenate([a, b])
    t = np.linspace(0, np.pi / 2, n, dtype=np.float32)
    milieu = a[-n:] * np.cos(t) + b[:n] * np.sin(t)
    return np.concatenate([a[:-n], milieu, b[n:]])


def fondus(x: np.ndarray, entree: float = 0.015, sortie: float = 0.03) -> np.ndarray:
    x = x.copy()
    ni, no = min(len(x) // 2, int(SR * entree)), min(len(x) // 2, int(SR * sortie))
    if ni:
        x[:ni] *= np.sin(np.linspace(0, np.pi / 2, ni, dtype=np.float32)) ** 2
    if no:
        x[-no:] *= np.cos(np.linspace(0, np.pi / 2, no, dtype=np.float32)) ** 2
    return x


def crete_vraie(x: np.ndarray) -> float:
    """Crête vraie (dBTP), suréchantillonnage ×4."""
    from scipy import signal
    if len(x) == 0:
        return -120.0
    return float(20 * np.log10(np.abs(signal.resample_poly(x, 4, 1)).max() + 1e-12))


def limiter(x: np.ndarray, plafond_db: float = PLAFOND_DBTP, fenetre: float = 0.005) -> tuple[np.ndarray, dict]:
    """Limiteur à anticipation, transparent : n'agit que sur les crêtes qui dépassent le plafond (crête vraie)."""
    from scipy import signal
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    L = 10 ** (plafond_db / 20)
    info = {"reduction_max_db": 0.0, "part_limitee": 0.0}
    for _ in range(3):
        xo = np.abs(signal.resample_poly(x, 4, 1))
        pk = xo[: len(x) * 4].reshape(-1, 4).max(axis=1)
        if pk.max() <= L * 1.002:
            break
        g = np.minimum(1.0, (L * 0.995) / np.maximum(pk, 1e-9))
        n = int(SR * fenetre)
        g = uniform_filter1d(minimum_filter1d(g, size=2 * n + 1), size=2 * n + 1)
        info["reduction_max_db"] = round(info["reduction_max_db"] - 20 * np.log10(g.min()), 2)
        info["part_limitee"] = round(max(info["part_limitee"], float((g < 0.98).mean())), 5)
        x = (x * g).astype(np.float32)
    return x, info


def sonie(x: np.ndarray) -> float:
    import pyloudnorm
    if len(x) < SR * 0.5:
        return float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9))
    return float(pyloudnorm.Meter(SR).integrated_loudness(x.astype(np.float64)))


def niveler(x: np.ndarray, cible: float = CIBLE_LUFS) -> tuple[np.ndarray, dict]:
    """Un seul gain pour tout le morceau (pas de pompage), puis limiteur sur les seules crêtes."""
    l0 = sonie(x)
    gain = cible - l0 if np.isfinite(l0) else 0.0
    y, info = limiter(x * (10 ** (gain / 20)))
    info.update({"lufs_avant": round(l0, 2), "gain_db": round(gain, 2), "lufs": round(sonie(y), 2), "crete_dbtp": round(crete_vraie(y), 2)})
    return y.astype(np.float32), info


def ecrire_wav(chemin: Path, x: np.ndarray, sr: int = SR) -> None:
    import soundfile as sf
    chemin.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(chemin), np.clip(x, -1, 1), sr, subtype="PCM_16")


def verifier_sortie(dossier: Path) -> None:
    """Refuse d'écrire de la voix dans le dépôt public hors d'un dossier ignoré par git (wav ET json)."""
    try:
        dossier.resolve().relative_to(ROOT)
    except ValueError:
        return
    for nom in ("x.wav", "segments.json"):
        r = subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", str(dossier.resolve() / nom)], capture_output=True)
        if r.returncode != 0:
            sys.exit(f"Refus : {dossier} est dans le dépôt public et {nom} n'y est pas ignoré par git.")


# ================================================================ Whisper

NOMS_PROPRES = ("ChatGPT, OpenAI, Codex, Sam Altman, Sasha Luccioni, AFP, Samu, Gemini, Getty Images, Stability AI, "
                "Stable Diffusion, Anthropic, Claude, PIRG, Kumma, CNIL, RGPD, Sarah El Haïry, Cayla, Terra Nova, "
                "Toluna Harris Interactive, Perplexity, AI Act, wattheure")
_WHISPER = None


def whisper(nom: str = "large-v3"):
    global _WHISPER
    if _WHISPER is None:
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        from faster_whisper import WhisperModel
        dire(f"• chargement de Whisper {nom} (CPU, int8)…")
        _WHISPER = WhisperModel(nom, device="cpu", compute_type="int8", cpu_threads=4)
    return _WHISPER


def transcrire(chemin: Path, vad: bool, noms: str = NOMS_PROPRES, bavard: bool = False) -> dict:
    """Transcription avec horodatage par mot. vad=True pour un long enregistrement brut (silences, apartés)."""
    kw = dict(language="fr", word_timestamps=True, beam_size=5, condition_on_previous_text=False, hotwords=noms or None)
    if vad:
        kw.update(vad_filter=True, vad_parameters=dict(min_silence_duration_ms=400, speech_pad_ms=200))
    segs, info = whisper().transcribe(str(chemin), **kw)
    out = []
    for s in segs:
        out.append({"debut": round(s.start, 3), "fin": round(s.end, 3), "texte": s.text.strip(),
                    "mots": [{"mot": w.word.strip(), "debut": round(w.start, 3), "fin": round(w.end, 3), "prob": round(w.probability, 3)}
                             for w in (s.words or [])]})
        if bavard:
            dire(f"  [{s.start:7.1f}] {s.text.strip()}")
    return {"fichier": str(chemin), "duree": round(info.duration, 3), "modele": "faster-whisper large-v3 (int8)", "segments": out}


def transcrire_cache(chemin: Path, cache: Path) -> dict:
    cle = hashlib.sha1(chemin.read_bytes()).hexdigest()[:20]
    f = cache / f"{cle}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    t = transcrire(chemin, vad=False)
    cache.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(t, ensure_ascii=False), encoding="utf-8")
    return t


def mots_whisper(trans: dict) -> list[dict]:
    """Mots de la transcription à plat ; « 0 » + « ,33 » et « 12 » + « 000 » sont recollés."""
    out: list[dict] = []
    for s in trans["segments"]:
        for w in s["mots"]:
            m = w["mot"].strip()
            if not m:
                continue
            if out and re.match(r"^[,.]?\d", m) and re.search(r"\d$", out[-1]["mot"]) and \
                    (m[0] in ",." or re.fullmatch(r"\d{3}\W*", m)) and w["debut"] - out[-1]["fin"] < 0.4:
                out[-1]["mot"] += ("" if m[0] in ",." else " ") + m
                out[-1]["fin"] = w["fin"]
                out[-1]["prob"] = min(out[-1]["prob"], w.get("prob", 1))
            elif out and not re.search(r"\w", m):
                out[-1]["mot"] += m
            else:
                out.append({"mot": m, "debut": w["debut"], "fin": w["fin"], "prob": w.get("prob", 1)})
    for k, w in enumerate(out):
        w["k"] = k
        w["u"] = cles(w["mot"])
    return out


# ================================================================ étape 2 : décisions (quoi garder, quoi couper)

APARTES = re.compile(
    r"\b(je (recommence|reprends|la refais|le refais|me suis tromp\w+|reprend)|on (reprend|recommence|refait)|pardon|"
    r"excuse[sz]?[- ]moi|merde|putain|zut|attends?|je refais|c'est parti|je bois|(premier|deuxi[eè]me|troisi[eè]me|quatri[eè]me|cinqui[eè]me|sixi[eè]me|dernier|prochain) texte|"
    r"texte suivant|c'était pour le|j'ai bugu?gé|je la refais|non c'est pas ça|je reprends)\b", re.I)


REPRISE_DITE = re.compile(r"\b(recommence|reprends?|refais|refait|trompé)\b", re.I)


def milieu(w: dict) -> float:
    return (w["debut"] + w["fin"]) / 2


class Lecture:
    """L'enregistrement, sa transcription et son enveloppe : tout ce qu'il faut pour décider et couper."""

    def __init__(self, W: list[dict], env: Enveloppe):
        self.W, self.env = W, env
        self._pause: dict[int, tuple] = {}

    def trou(self, a: int) -> tuple[float, float, float]:
        """Silence entre le mot a et le mot a+1 : (fin du son, reprise du son, durée). Sans silence : durée 0."""
        r = self._pause.get(a)
        if r is None:
            wa, wb = self.W[a], self.W[a + 1]
            ta, tb = milieu(wa), max(milieu(wb), milieu(wa) + 0.02)
            runs = self.env.silences(ta, tb)
            if runs:
                t0, t1 = max(runs, key=lambda s: s[1] - s[0])
                r = (t0, t1, t1 - t0)
            else:
                c = self.env.creux(max(ta, wa["fin"] - 0.08), min(tb, wb["debut"] + 0.08) if wb["debut"] + 0.08 > wa["fin"] - 0.08 else tb)
                r = (c, c, 0.0)
            self._pause[a] = r
        return r

    def pause_avant(self, k: int) -> float:
        return self.trou(k - 1)[2] if k > 0 else 9.0


def _prefixe_commun(R: list[str], F: list[str]) -> int:
    """Nombre d'unités de tête de R redites en tête de F (la dernière de R peut être un mot tronqué)."""
    n = 0
    for k, u in enumerate(R):
        if k >= len(F):
            break
        if sim(u, F[k]) or (k == len(R) - 1 and len(u) >= 2 and F[k].startswith(u)):
            n += 1
        else:
            break
    return n


def _unites(mots: list[dict]) -> list[str]:
    return [u for w in mots for u in w["u"]]


def decider_paragraphe(lec: Lecture, mots_texte: list[str], ks: list[int], proteges: set[int]) -> dict:
    """Pour un paragraphe : quels mots de la transcription (indices ks) on garde.

    Boucle : on aligne, on cherche une suite de mots non appariés qui est le DÉBUT RATÉ de ce qui suit (reprise),
    ou la REDITE propre de ce qui précède, ou un aparté ; on retire, on réaligne."""
    W = lec.W
    gardes = list(ks)
    coupes: list[dict] = []
    alertes: list[dict] = []
    vus: set[tuple] = set()
    for _ in range(60):
        ali = Alignement(mots_texte, [W[k]["mot"] for k in gardes])
        n = len(gardes)
        action = None
        p = 0
        while p < n and action is None:
            if ali.w_app[p]:
                p += 1
                continue
            r0 = p
            while p < n and not ali.w_app[p]:
                p += 1
            r1 = p
            # --- A. début raté de ce qui suit
            Fu = _unites([W[k] for k in gardes[r1:r1 + 14]])
            for s in range(r0, r1):
                if not Fu:
                    break
                meilleur = None
                for e in range(s + 1, r1 + 1):
                    if gardes[e - 1] + 1 != (gardes[e] if e < n else -1) and e < n:
                        pass  # déjà un raccord ici : la pause n'est plus mesurable, on fait avec
                    Ru = _unites([W[k] for k in gardes[s:e]])
                    if not Ru:
                        continue
                    # ce qui suit le raté : la suite à partir de e
                    Fe = _unites([W[k] for k in gardes[e:e + len(Ru) + 6]])
                    lcp, dec = max((_prefixe_commun(Ru, Fe[o:]), -o) for o in (0, 1, 2))
                    proche = difflib.SequenceMatcher(a=Ru, b=Fe[-dec:len(Ru) - dec + 3], autojunk=False).ratio() >= 0.5
                    if (lcp >= 2 and proche) or (lcp >= 1 and len(Ru) <= 2):
                        pz = lec.pause_avant(gardes[e]) if e < n else 0.0
                        reste = len(Ru) - lcp
                        tronque = lcp == len(Ru) and -dec + lcp - 1 < len(Fe) and Ru[-1] != Fe[-dec + lcp - 1] and Fe[-dec + lcp - 1].startswith(Ru[-1])
                        cand = (pz, e, lcp, reste, -dec, tronque)
                        if meilleur is None or cand > meilleur:
                            meilleur = cand
                if meilleur:
                    pz, e, lcp, reste, dec, tronque = meilleur
                    idx = gardes[s:e]
                    if any(k in proteges for k in idx):
                        continue
                    begaiement = (e - s) <= 2 and reste == 0
                    # une vraie reprise : précédée d'une pause, ou mot tronqué, ou bégaiement, ou long passage redit tel quel
                    if pz >= 0.35 or (tronque and pz >= 0.1) or (dec == 0 and (begaiement or (lcp >= 4 and reste <= 1))):
                        action = ("reprise", s, e, f"redit ensuite ({lcp} mots communs, pause {pz:.2f} s)")
                    else:
                        cle = ("oral", gardes[s], gardes[e - 1])
                        if cle not in vus:
                            vus.add(cle)
                            alertes.append({"type": "repetition_gardee", "t": W[gardes[s]]["debut"],
                                            "texte": " ".join(W[k]["mot"] for k in idx),
                                            "note": f"répétition sans vraie pause ({pz:.2f} s) : gardée comme tournure orale"})
                    if action:
                        break
            if action:
                break
            # --- B. redite propre de ce qui précède (la 1re version a été appariée, la 2e non)
            Ru = _unites([W[k] for k in gardes[r0:r1]])
            if len(Ru) >= 3 and r0 > 0:
                for q in range(r0 - 1, max(-1, r0 - len(Ru) - 12), -1):
                    Pu = _unites([W[k] for k in gardes[q:r0]])
                    if len(Pu) >= 2 and all(sim(a, b) for a, b in zip(Pu[:2], Ru[:2])):
                        ratio = difflib.SequenceMatcher(a=Pu, b=Ru, autojunk=False).ratio()
                        pz = lec.pause_avant(gardes[r0])
                        if ratio >= 0.9 and pz >= 0.35 and not any(k in proteges for k in gardes[q:r0]):
                            action = ("reprise", q, r0, f"redit juste après (ressemblance {ratio:.2f}, pause {pz:.2f} s)")
                        elif ratio >= 0.6:
                            cle = ("redite", gardes[q], gardes[r1 - 1])
                            if cle not in vus:
                                vus.add(cle)
                                alertes.append({"type": "redite_possible", "t": W[gardes[q]]["debut"],
                                                "texte": " ".join(W[k]["mot"] for k in gardes[q:r1]),
                                                "note": f"deux formulations proches à la suite (ressemblance {ratio:.2f}, pause {pz:.2f} s) : les deux gardées"})
                        break
            if action:
                break
            # --- C. aparté
            txt = " ".join(W[k]["mot"] for k in gardes[r0:r1])
            ma = APARTES.search(txt)
            if ma and not any(k in proteges for k in gardes[r0:r1]):
                # l'aparté = la phrase (ponctuation de Whisper ou pause nette) qui contient l'expression repérée
                pos, u0, u1 = 0, None, None
                for q in range(r0, r1):
                    fin_mot = pos + len(W[gardes[q]]["mot"])
                    if u0 is None and fin_mot > ma.start():
                        u0 = q
                    if fin_mot >= ma.end() and u1 is None:
                        u1 = q + 1
                    pos = fin_mot + 1
                u0, u1 = (r0 if u0 is None else u0), (r1 if u1 is None else u1)
                while u0 > r0 and not fin_de_phrase(W[gardes[u0 - 1]]["mot"]) and lec.pause_avant(gardes[u0]) < 0.5:
                    u0 -= 1
                while u1 < r1 and not fin_de_phrase(W[gardes[u1 - 1]]["mot"]) and lec.pause_avant(gardes[u1]) < 0.5:
                    u1 += 1
                dit = " ".join(W[k]["mot"] for k in gardes[u0:u1])
                action = ("aparte", u0, u1, "aparté")
                if REPRISE_DITE.search(dit) and u1 < n:
                    # « je recommence » : on cherche à quel endroit du texte la lecture reprend, et on retire
                    # tout ce qui avait déjà été lu à partir de cet endroit (la prise abandonnée)
                    al2 = Alignement(mots_texte, [W[k]["mot"] for k in gardes[u1:]])
                    t0 = next((min(al2.w_vers_t[b]) for b in range(len(al2.mw)) if al2.w_app[b]), None)
                    if t0 is not None:
                        q0 = next((q for q in range(0, u0) if ali.w_app[q] and min(ali.w_vers_t[q]) >= t0), r0)
                        q0 = min(q0, u0)
                        while q0 > 0 and not ali.w_app[q0 - 1]:
                            q0 -= 1  # les mots ajoutés juste avant font partie de la prise abandonnée
                        if not any(k in proteges for k in gardes[q0:u0]):
                            action = ("reprise", q0, u1, f"prise abandonnée, puis « {dit[:40]} »")
        if action is None:
            break
        raison, s, e, note = action
        idx = gardes[s:e]
        coupes.append({"raison": raison, "debut": W[idx[0]]["debut"], "fin": W[idx[-1]]["fin"], "mots": idx,
                       "texte": " ".join(W[k]["mot"] for k in idx), "note": note})
        gardes = gardes[:s] + gardes[e:]
    ali = Alignement(mots_texte, [W[k]["mot"] for k in gardes])
    seq, ecarts = ali.dits()
    for e in seq:
        e["w"] = sorted(gardes[b] for b in e["w"])
    return {"gardes": gardes, "dits": seq, "ecarts": ecarts, "coupes": coupes, "alertes": alertes,
            "fidelite_premiere_passe": round(ali.fidelite, 3)}


def repartir(videos: list[dict], W: list[dict], lec: Lecture, retires: set[int] = frozenset()) -> tuple[list[dict], list[dict], list[tuple[int, int]]]:
    """Attribue les mots de la transcription aux paragraphes (et aux titres, s'ils sont lus).
    → (blocs [{video, para, titre?, ks}], coupes hors paragraphes, plages de parole libre)"""
    blocs = []
    for vi, v in enumerate(videos):
        blocs.append({"video": vi, "para": None, "mots": mots_affiches(v["titre"])})
        for pi, p in enumerate(v["paragraphes"]):
            blocs.append({"video": vi, "para": pi, "mots": mots_affiches(p)})
    # alignement global à l'envers (difflib préfère alors la DERNIÈRE occurrence)
    Tu, Tb = [], []
    for bi, b in enumerate(blocs):
        for u in unites_de(b["mots"])[0]:
            Tu.append(u)
            Tb.append(bi)
    Vu, Vk = [], []
    for w in W:
        if w["k"] in retires:
            continue
        for u in w["u"]:
            Vu.append(u)
            Vk.append(w["k"])
    Tu2, Tb2 = fusion_composes(Tu, [[b] for b in Tb], set(Vu))
    Vu2, Vk2 = fusion_composes(Vu, [[k] for k in Vk], set(Tu2))
    sm = difflib.SequenceMatcher(a=Tu2[::-1], b=Vu2[::-1], autojunk=False)
    nT, nV = len(Tu2), len(Vu2)
    app: dict[int, list[int]] = {}
    for a, b, n in sm.get_matching_blocks():
        if n < 2:
            continue  # un mot isolé n'ancre rien
        for q in range(n):
            bi = Tb2[nT - 1 - (a + q)][0]
            app.setdefault(bi, []).append(Vk2[nV - 1 - (b + q)][0])
    for bi, b in enumerate(blocs):
        ks = sorted(app.get(bi, []))
        n_u = len(unites_de(b["mots"])[0])
        b["lu"] = len(ks) >= max(2, 0.4 * n_u)
        b["premier"], b["dernier"] = (ks[0], ks[-1]) if b["lu"] else (None, None)
        if b["para"] is not None and not b["lu"]:
            dire(f"  ! paragraphe {b['video'] + 1}.{b['para'] + 1} introuvable dans l'enregistrement")
    lus = [b for b in blocs if b["lu"]]
    # frontières entre blocs lus consécutifs
    coupes, libres = [], []

    def debut_ressemble(b: dict, k: int) -> bool:
        tete = unites_de(b["mots"])[0][:4]
        suite = _unites(W[k:k + 5])
        return sum(1 for u in tete if u in suite) >= 2

    for q, b in enumerate(lus):
        if q == 0:
            # avant le premier bloc : on remonte tant que la pause reste courte
            k = b["premier"]
            while k > 0 and lec.pause_avant(k) < 0.8:
                k -= 1
            b["k0"] = k
            if k > 0:
                libres.append((0, k))
        if q + 1 < len(lus):
            nx = lus[q + 1]
            a, z = b["dernier"] + 1, nx["premier"]       # frontière possible : a..z (le bloc suivant commence à f)
            cands = list(range(a, z + 1))
            f = None
            for k in cands:  # la première position, après une pause, où l'on entend le début du bloc suivant
                if lec.pause_avant(k) >= 0.3 and debut_ressemble(nx, k):
                    f = k
                    break
            if f is None:
                f = max(cands, key=lambda k: (lec.pause_avant(k), -k))
            fin_b = f
            entre_videos = nx["video"] != b["video"] or nx["para"] is None or b["para"] is None
            if entre_videos:
                # ce qui traîne entre deux vidéos (aparté) : après la première grosse pause, ce n'est plus le paragraphe
                for k in range(a, f):
                    if lec.pause_avant(k) >= 0.8:
                        fin_b = k
                        break
            b["k1"], nx["k0"] = fin_b, f
            if fin_b < f:
                coupes.append({"raison": "aparte", "debut": W[fin_b]["debut"], "fin": W[f - 1]["fin"], "mots": list(range(fin_b, f)),
                               "texte": " ".join(w["mot"] for w in W[fin_b:f]), "note": "entre deux vidéos"})
        else:
            k = b["dernier"] + 1
            while k < len(W) and lec.pause_avant(k) < 0.8:
                k += 1
            b["k1"] = k
            if k < len(W):
                libres.append((k, len(W)))
    for b in lus:
        b["ks"] = list(range(b["k0"], b["k1"]))
        if b["para"] is None and b["ks"]:
            coupes.append({"raison": "titre", "debut": W[b["ks"][0]]["debut"], "fin": W[b["ks"][-1]]["fin"], "mots": b["ks"],
                           "texte": " ".join(W[k]["mot"] for k in b["ks"]), "note": "titre lu (et aparté autour)"})
    return blocs, coupes, libres


def etape_aligner(videos: list[dict], W: list[dict], lec: Lecture, corrections: dict) -> dict:
    retirer = [(float(a), float(b)) for a, b, *_ in corrections.get("retirer", [])]
    garder = [(float(a), float(b)) for a, b, *_ in corrections.get("garder", [])]
    proteges = {w["k"] for w in W if any(a <= milieu(w) <= b for a, b in garder)}
    retires = {w["k"] for w in W if any(a <= milieu(w) <= b for a, b in retirer)}
    blocs, coupes_hors, libres = repartir(videos, W, lec, retires)
    res = {"videos": [], "coupes_hors": coupes_hors, "libres": [[W[a]["debut"], W[b - 1]["fin"], a, b] for a, b in libres]}
    for vi, v in enumerate(videos):
        paras = []
        for b in blocs:
            if b["video"] != vi or b["para"] is None:
                continue
            if not b["lu"]:
                paras.append({"id": f"s{b['para'] + 1}", "texte": v["paragraphes"][b["para"]], "absent": True})
                continue
            ks = [k for k in b["ks"] if k not in retires]
            d = decider_paragraphe(lec, b["mots"], ks, proteges)
            manu = [k for k in b["ks"] if k in retires]
            if manu:
                # regroupe les retraits manuels en plages
                plage = [manu[0]]
                for k in manu[1:] + [None]:
                    if k is not None and k == plage[-1] + 1:
                        plage.append(k)
                        continue
                    d["coupes"].append({"raison": "correction", "debut": W[plage[0]]["debut"], "fin": W[plage[-1]]["fin"], "mots": plage,
                                        "texte": " ".join(W[q]["mot"] for q in plage), "note": "retrait manuel (corrections.json)"})
                    plage = [k]
            d.update({"id": f"s{b['para'] + 1}", "texte": v["paragraphes"][b["para"]], "mots_texte": b["mots"]})
            paras.append(d)
        res["videos"].append({"id": v["id"], "titre": v["titre"], "paragraphes": paras})
    return res


def ecrire_decisions(ali: dict, W: list[dict], chemin: Path) -> None:
    """Journal lisible : pour chaque paragraphe, ce qui est gardé, coupé, changé."""
    L = ["# Décisions de montage (à relire)", "",
         "Légende : ~~barré~~ = coupé ; **gras** = dit par Paolo mais absent du texte ; [omis : …] = dans le texte, pas dit.", ""]
    for c in ali["coupes_hors"]:
        L.append(f"- hors paragraphes, {c['raison']} [{c['debut']:.1f}–{c['fin']:.1f}] : ~~{c['texte']}~~")
    for lib in ali["libres"]:
        L.append(f"- parole libre [{lib[0]:.1f}–{lib[1]:.1f}] : {' '.join(w['mot'] for w in W[lib[2]:lib[3]])[:300]}")
    for v in ali["videos"]:
        L += ["", f"## {v['id']}", ""]
        for p in v["paragraphes"]:
            if p.get("absent"):
                L.append(f"### {p['id']} — ABSENT de l'enregistrement")
                continue
            g = p["gardes"]
            L.append(f"### {p['id']}  [{W[g[0]]['debut']:.1f}–{W[g[-1]]['fin']:.1f}]  fidélité au texte {p['fidelite_premiere_passe']:.2f}")
            L.append("")
            L.append("> " + " ".join(("**" + e["mot"] + "**") if e["statut"] != "texte" else e["mot"] for e in p["dits"]))
            om = [e["mot"] for e in p["ecarts"] if e["type"] == "omis"]
            if om:
                L.append(f"- [omis : {' · '.join(om)}]")
            for c in p["coupes"]:
                L.append(f"- coupé ({c['raison']}) [{c['debut']:.1f}–{c['fin']:.1f}] : ~~{c['texte']}~~ — {c['note']}")
            for a in p["alertes"]:
                L.append(f"- à vérifier [{a['t']:.1f}] : « {a['texte']} » — {a['note']}")
            L.append("")
    chemin.write_text("\n".join(L) + "\n", encoding="utf-8")


# ================================================================ étape 3 : montage

def pauses_typiques(ali: dict, lec: Lecture) -> dict:
    """Les pauses naturelles de Paolo (médianes), entre phrases et après une virgule."""
    ph, vi = [], []
    for v in ali["videos"]:
        for p in v["paragraphes"]:
            if p.get("absent"):
                continue
            for e, s in zip(p["dits"], p["dits"][1:]):
                if not e["w"] or not s["w"] or s["w"][0] != e["w"][-1] + 1:
                    continue
                d = lec.trou(e["w"][-1])[2]
                if fin_de_phrase(e["mot"]):
                    ph.append(d)
                elif re.search(r"[,;:]\W*$", e["mot"]):
                    vi.append(d)
    med = lambda l, d: float(np.median(l)) if l else d  # noqa: E731
    return {"phrase": round(min(PAUSE_MAX_PHRASE, med(ph, 0.5)), 3), "virgule": round(min(0.4, med(vi, 0.2)), 3),
            "phrase_brute": round(med(ph, 0.5), 3), "n_phrase": len(ph), "n_virgule": len(vi)}


def monter_paragraphe(x: np.ndarray, lec: Lecture, p: dict, typ: dict, tons: list[tuple[float, float]]) -> tuple[np.ndarray, dict]:
    """Assemble un paragraphe : morceaux gardés, pauses plafonnées, raccords comblés au bruit de pièce."""
    W, env = lec.W, lec.env
    dits = [e for e in p["dits"] if e["w"]]
    # suite des mots Whisper gardés, avec pour chacun « fin de phrase » et « virgule » (d'après ce qui est affiché)
    info_mot: dict[int, dict] = {}
    for e in dits:
        info_mot[e["w"][-1]] = {"phrase": fin_de_phrase(e["mot"]), "virgule": bool(re.search(r"[,;:]\W*$", e["mot"]))}
    gardes = p["gardes"]
    # pauses naturelles de ce paragraphe (pour les raccords entre phrases)
    nat = [lec.trou(a)[2] for a, b in zip(gardes, gardes[1:]) if b == a + 1 and info_mot.get(a, {}).get("phrase")]
    pause_phrase = min(PAUSE_MAX_PHRASE, float(np.median(nat))) if len(nat) >= 2 else typ["phrase"]

    # attaque du premier mot, fin du dernier
    w0, w1 = W[gardes[0]], W[gardes[-1]]
    runs = env.silences(max(0.0, w0["debut"] - 0.7), milieu(w0), mini=0.06)
    runs = [r for r in runs if r[1] <= milieu(w0) + 0.02] or runs
    vrais = [r for r in runs if r[1] - r[0] >= 0.15]
    r = vrais[-1] if vrais else (max(runs, key=lambda q: q[1] - q[0]) if runs else None)
    debut = r[1] if r else max(0.0, w0["debut"] - 0.05)
    av_debut = (r[1] - r[0]) if r else 0.05
    runs = env.silences(milieu(w1), min(env.duree, w1["fin"] + 0.9), mini=0.06)
    longs = [r for r in runs if r[1] - r[0] >= 0.15]
    r = longs[0] if longs else (max(runs, key=lambda s: s[1] - s[0]) if runs else None)
    fin = r[0] if r else min(env.duree, w1["fin"] + 0.05)
    ap_fin = (r[1] - r[0]) if r else 0.05

    # jonctions : (fin du son côté A, silence dispo après A, reprise du son côté B, silence dispo avant B, pause visée, nature)
    morceaux = []       # [(t_on, t_off)]
    jonctions = []      # entre morceaux k et k+1
    t_on = debut
    journal = []
    for a, b in zip(gardes, gardes[1:]):
        im = info_mot.get(a, {})
        if b == a + 1:
            ta, tb = milieu(W[a]), max(milieu(W[b]), milieu(W[a]) + 0.02)
            runs = env.silences(ta, tb)
            if not runs:
                continue
            gros = [r for r in runs if r[1] - r[0] >= 0.15]
            ile = None
            if len(gros) >= 2:
                # du son non transcrit entre deux vrais silences (toux, faux départ que Whisper a tu, clic long)
                i0, i1 = gros[0][1], gros[-1][0]
                if i1 - i0 >= 0.10 and env.niveau_max(i0, i1) >= env.seuil + 10:
                    ile = (i0, i1)
            if ile and not any(a <= k <= b for k in p.get("_proteges", ())):
                t_off, avA = gros[0][0], gros[0][1] - gros[0][0]
                on_b, avB = gros[-1][1], gros[-1][1] - gros[-1][0]
                G = pause_phrase if im.get("phrase") else (typ["virgule"] if im.get("virgule") else min(0.15, avA + avB))
                journal.append({"type": "son_non_transcrit", "t": round(ile[0], 2), "duree": round(ile[1] - ile[0], 2),
                                "niveau_db": round(env.niveau_max(*ile), 1), "apres": W[a]["mot"], "avant": W[b]["mot"]})
            else:
                t0, t1 = max(runs, key=lambda s: s[1] - s[0])
                d = t1 - t0
                plafond = PAUSE_MAX_PHRASE if im.get("phrase") else PAUSE_MAX_INTERNE
                if d <= plafond + 0.02:
                    continue
                t_off, avA, on_b, avB, G = t0, d, t1, d, plafond
                if not im.get("phrase"):
                    journal.append({"type": "hesitation", "t": round(t0, 2), "duree": round(d, 2), "apres": W[a]["mot"], "avant": W[b]["mot"]})
                else:
                    journal.append({"type": "pause_plafonnee", "t": round(t0, 2), "duree": round(d, 2)})
            nature = "pause"
        else:
            tA = lec.trou(a) if a + 1 < len(W) else (W[a]["fin"], W[a]["fin"], 0.0)
            tB = lec.trou(b - 1)
            t_off, avA = tA[0], tA[2]
            on_b, avB = tB[1], tB[2]
            if im.get("phrase"):
                G = pause_phrase
            elif im.get("virgule"):
                G = typ["virgule"]
            else:
                G = 0.07
            nature = "raccord"
            journal.append({"type": "raccord", "t": round(t_off, 2), "reprise": round(on_b, 2), "pause": round(G, 2),
                            "serre": bool(avA == 0.0 or avB == 0.0), "dans_phrase": not im.get("phrase"),
                            "apres": W[a]["mot"], "avant": W[b]["mot"]})
        morceaux.append((t_on, t_off))
        jonctions.append({"avA": avA, "avB": avB, "G": G, "nature": nature, "t_off": t_off, "on_b": on_b})
        t_on = on_b
    morceaux.append((t_on, fin))

    xf = int(0.015 * SR)
    s = lambda t: int(round(t * SR))  # noqa: E731
    pre = min(MARGE_AVANT, av_debut)
    post = min(0.15, ap_fin)
    sortie = x[s(morceaux[0][0] - pre):s(morceaux[0][1])].copy()
    carte = [(morceaux[0][0] - pre, morceaux[0][1], 0.0)]   # (temps source début, fin, temps destination du début)
    raccords = []
    for (on, off), j in zip(morceaux[1:], jonctions):
        G, avA, avB = j["G"], j["avA"], j["avB"]
        if j["nature"] == "pause":
            # même silence des deux côtés : on en garde le début et la fin, on retire le milieu
            ta = min(0.25, G * 0.4)
            tb = G - ta
        else:
            tb = min(avB, max(G - 0.10, G * 0.6))
            ta = min(avA, G - tb)
        manque = G - ta - tb
        queue = x[s(j["t_off"]):s(j["t_off"] + ta)]
        tete = x[s(on - tb):s(on)]
        sortie = np.concatenate([sortie, queue])
        if manque > 0.02 and tons:
            # pas assez de silence vrai autour : bruit de pièce prélevé au plus près dans l'enregistrement
            t0, t1 = min(tons, key=lambda r: abs((r[0] + r[1]) / 2 - on))
            n = s(manque) + 2 * xf
            src = x[s(t0):s(t1)]
            ton = np.tile(src, int(np.ceil(n / max(1, len(src)))))[:n]
            sortie = fondu_croise(sortie, ton, xf)
        point = len(sortie) / SR
        sortie = fondu_croise(sortie, np.concatenate([tete, x[s(on):s(off)]]), xf if (len(queue) and len(tete)) else int(0.008 * SR))
        t_dst_on = len(sortie) / SR - (off - on)
        carte.append((on, off, t_dst_on))
        raccords.append({"t": round(point, 3), "nature": j["nature"], "pause": round(G, 3)})
    queue = x[s(morceaux[-1][1]):s(morceaux[-1][1] + post)]
    sortie = fondus(np.concatenate([sortie, queue]))
    return sortie.astype(np.float32), {"carte": carte, "raccords": raccords, "journal": journal, "pause_phrase": round(pause_phrase, 3)}


def vers_final(carte: list[tuple], t: float) -> float | None:
    for a, b, d in carte:
        if a - 0.2 <= t <= b + 0.2:
            return max(0.0, d + (t - a))
    return None


# ================================================================ étape 4 : vérification, horodatage final

def horodater(mots_dits: list[str], wh: list[dict], duree: float) -> tuple[list[dict], float, Alignement]:
    """Cale les mots attendus sur la relecture Whisper du fichier final. → (mots horodatés, fidélité, alignement)"""
    ali = Alignement(mots_dits, [w["mot"] for w in wh])
    n = len(mots_dits)
    debut: list[float | None] = [None] * n
    fin: list[float | None] = [None] * n
    for op, i, j in ali.ops:
        if op in "=~v" and i is not None and j is not None:
            ws = [wh[b] for b in ali.iv[j]]
            d, f = min(w["debut"] for w in ws), max(w["fin"] for w in ws)
            for a in ali.it[i]:
                debut[a] = d if debut[a] is None else min(debut[a], d)
                fin[a] = f if fin[a] is None else max(fin[a], f)
    # plusieurs mots affichés sur un même mot Whisper (ou l'inverse) : on partage le temps au prorata des lettres
    k = 0
    while k < n:
        if debut[k] is None:
            k += 1
            continue
        e = k + 1
        while e < n and debut[e] is not None and debut[e] == debut[k] and fin[e] == fin[k]:
            e += 1
        if e - k > 1:
            poids = [max(1, len("".join(cles(mots_dits[q])))) for q in range(k, e)]
            t0, t1, tot = debut[k], fin[k], sum(poids)
            t = t0
            for q, pd in zip(range(k, e), poids):
                debut[q], fin[q] = t, t + (t1 - t0) * pd / tot
                t = fin[q]
        k = e
    # trous : interpolation entre voisins
    k = 0
    while k < n:
        if debut[k] is not None:
            k += 1
            continue
        e = k
        while e < n and debut[e] is None:
            e += 1
        t0 = fin[k - 1] if k > 0 else 0.0
        t1 = debut[e] if e < n else duree
        poids = [max(1, len("".join(cles(mots_dits[q])))) for q in range(k, e)]
        tot, t = sum(poids), t0
        for q, pd in zip(range(k, e), poids):
            debut[q], fin[q] = t, t + (t1 - t0) * pd / tot
            t = fin[q]
        k = e
    mots = []
    for k in range(n):
        d = min(max(0.0, debut[k]), max(0.0, duree - 0.05))
        f = max(d + 0.05, fin[k])
        if mots and d < mots[-1]["debut"]:
            d = mots[-1]["debut"]
        if mots and mots[-1]["fin"] > d:
            mots[-1]["fin"] = round(max(mots[-1]["debut"], d), 3)
        mots.append({"mot": mots_dits[k], "debut": round(d, 3), "fin": round(min(f, duree), 3)})
    return mots, ali.fidelite, ali


# ================================================================ mesures (jeu de données)

_VOY = "aeiouyàâäéèêëîïôöùûüœ"


def syllabes(texte: str) -> int:
    """Nombre approximatif de syllabes prononcées (groupes de voyelles, « e » final muet retiré)."""
    n = 0
    for m in re.findall(r"[a-zàâäéèêëîïôöùûüœç]+", " ".join(cles_lettres(w) for w in texte.split()).lower()):
        g = len(re.findall(f"[{_VOY}]+", m))
        if g > 1 and re.search(rf"[^{_VOY}]e(s)?$", m):
            g -= 1
        n += max(1, g)
    return n


def cles_lettres(mot: str) -> str:
    m = re.sub(r"(\d)\.(\d)", r"\1,\2", mot)
    try:
        return nombres_en_lettres(m)
    except Exception:  # noqa: BLE001
        return m


_MOIS = r"(janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre)"
_NOMBRES = r"\b(deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|quinze|vingt|trente|quarante|cinquante|cent|cents|mille|millions?|milliards?|quart|moitié|tiers|demi)\b"


def nb_chiffres(texte: str) -> int:
    """Nombres « qui comptent » dans une phrase (les dates et les années ne comptent pas)."""
    t = re.sub(rf"\b\d{{1,2}}(er)?\s+(et\s+\d{{1,2}}\s+)?{_MOIS}", " ", texte, flags=re.I)
    t = re.sub(r"\b(19|20)\d\d\b", " ", t)
    return len(re.findall(r"\d+(?:[,.  ]\d+)*", t)) + len(re.findall(_NOMBRES, t, flags=re.I))


def type_de(texte: str, para: int, n_paras: int) -> tuple[str, str]:
    """Ton d'une phrase → (type, marques). La place dans la vidéo prime ; « marques » garde question/chiffre."""
    nm = max(1, len(mots_de(texte)))
    nc = nb_chiffres(texte)
    marques = []
    if "?" in texte:
        marques.append("question")
    if nc >= 2 or (nc >= 1 and nm <= 10) or nc / nm >= 0.15:
        marques.append("chiffre")
    if para == 0:
        t = "accroche"
    elif para == n_paras - 1:
        t = "chute"
    elif texte.rstrip(" »\" ").endswith("?"):
        t = "question"
    elif "chiffre" in marques:
        t = "chiffre"
    else:
        t = "explication"
    return t, "+".join(marques)


# ================================================================ f0 (une fois par fichier, en cache)

def piste_f0(chemin: Path, cache: Path) -> tuple[np.ndarray, np.ndarray]:
    """f0 toutes les 10 ms (NaN hors voisement) d'un wav, par pYIN ; mis en cache."""
    cle = hashlib.sha1(chemin.read_bytes()).hexdigest()[:20]
    f = cache / f"f0-{cle}.npy"
    if f.exists():
        f0 = np.load(f)
    else:
        import librosa
        y = librosa.resample(charger_audio(chemin), orig_sr=SR, target_sr=16000, res_type="soxr_hq")
        f0, voise, _ = librosa.pyin(y, fmin=60, fmax=350, sr=16000, frame_length=1024, hop_length=160)
        f0 = np.where(voise, f0, np.nan).astype(np.float32)
        cache.mkdir(parents=True, exist_ok=True)
        np.save(f, f0)
    return np.arange(len(f0)) * 0.01, f0


def mesurer(x: np.ndarray, texte: str, seuil: float, f0: np.ndarray) -> dict:
    """Mesures d'un extrait : f0 (médiane, écart en demi-tons), niveau des passages parlés, débit."""
    env = Enveloppe(x, seuil=seuil)
    parle = env.db[~env.calme]
    duree = len(x) / SR
    d_parole = float((~env.calme).sum() * env.pas / SR)
    nm, ns = len(mots_de(texte)), syllabes(texte)
    out = {"duree": round(duree, 2), "mots_par_s": round(nm / duree, 2), "syllabes_par_s": round(ns / duree, 2),
           "part_pauses": round(max(0.0, 1 - d_parole / duree), 2),
           "rms_db": round(float(10 * np.log10(np.mean(10 ** (parle / 10)))) if len(parle) else -99.0, 1)}
    f = f0[np.isfinite(f0)]
    if len(f) >= 10:
        med = float(np.median(f))
        out.update({"f0_mediane": round(med, 1), "f0_ecart_demitons": round(float(np.std(12 * np.log2(f / med))), 2)})
    else:
        out.update({"f0_mediane": 0.0, "f0_ecart_demitons": 0.0})
    return out


# ================================================================ étapes 3 et 4 : voix off par scène

def etape_monter(ali: dict, x: np.ndarray, lec: Lecture, voix_off: Path, travail: Path, proteges: set[int]) -> dict:
    typ = pauses_typiques(ali, lec)
    tons = lec.env.longs_silences()
    dire(f"• pauses naturelles : {typ['phrase_brute']:.2f} s entre phrases (médiane sur {typ['n_phrase']}), "
         f"{typ['virgule']:.2f} s après une virgule ; {len(tons)} plages de bruit de pièce")
    controle = {"pauses": typ, "videos": {}}
    for v in ali["videos"]:
        dossier = voix_off / v["id"]
        verifier_sortie(dossier)
        dossier.mkdir(parents=True, exist_ok=True)
        cv = controle["videos"][v["id"]] = {}
        for p in v["paragraphes"]:
            if p.get("absent"):
                continue
            p["_proteges"] = proteges
            brut, info = monter_paragraphe(x, lec, p, typ, tons)
            fini, niv = niveler(brut)
            ecrire_wav(dossier / f"{p['id']}.wav", fini)
            info.update(niv)
            info["duree"] = round(len(fini) / SR, 3)
            info["source"] = [round(lec.W[p["gardes"][0]]["debut"], 2), round(lec.W[p["gardes"][-1]]["fin"], 2)]
            cv[p["id"]] = info
        dire(f"  {v['id']} : {sum(i['duree'] for i in cv.values()):.1f} s en {len(cv)} scènes")
    (travail / "montage.json").write_text(json.dumps(controle, ensure_ascii=False, indent=1), encoding="utf-8")
    return controle


def groupes_ecarts(dits: list[dict]) -> list[str]:
    """Les passages dits par Paolo qui ne sont pas dans le texte, regroupés."""
    out, cour = [], []
    for e in dits + [{"statut": "texte", "mot": ""}]:
        if e["statut"] != "texte":
            cour.append(e["mot"])
        elif cour:
            out.append(" ".join(cour))
            cour = []
    return out


def etape_verifier(ali: dict, montage: dict, voix_off: Path, travail: Path) -> dict:
    cache = travail / "cache"
    bilan = {}
    for v in ali["videos"]:
        dossier = voix_off / v["id"]
        segs, bv = [], []
        for p in v["paragraphes"]:
            if p.get("absent"):
                continue
            f = dossier / f"{p['id']}.wav"
            m = montage["videos"][v["id"]][p["id"]]
            wh = mots_whisper(transcrire_cache(f, cache))
            dits = [e for e in p["dits"] if e["w"]]
            affiches = [e["mot"] for e in dits]
            mots, fid_coupe, al = horodater(affiches, wh, m["duree"])
            fid_texte = Alignement(p["mots_texte"], [w["mot"] for w in wh]).fidelite
            n_att, n_ent = len(al.T), len(al.V)
            non_retrouves = [affiches[a] for a in range(len(affiches)) if not al.t_app[a]]
            en_trop = [wh[b]["mot"] for b in range(len(wh)) if not al.w_app[b]]
            seg = {"id": p["id"], "fichier": f.name, "duree": m["duree"], "mots": mots,
                   "texte": p["texte"], "fidelite": round(fid_texte, 3), "mots_par_seconde": round(len(affiches) / m["duree"], 2),
                   "texte_dit": " ".join(affiches), "fidelite_coupe": round(fid_coupe, 3),
                   "transcription": " ".join(w["mot"] for w in wh),
                   "ecarts": {"dit_en_plus_ou_autrement": groupes_ecarts(dits),
                              "omis": [e["mot"] for e in p["ecarts"] if e["type"] == "omis"]},
                   "raccords": [r["t"] for r in m["raccords"] if r["nature"] == "raccord"]}
            segs.append(seg)
            bv.append({"id": p["id"], "duree": m["duree"], "fidelite": seg["fidelite"], "fidelite_coupe": seg["fidelite_coupe"],
                       "unites_attendues": n_att, "unites_entendues": n_ent, "non_retrouves": non_retrouves, "en_trop": en_trop,
                       "statuts": [e["statut"] for e in dits], "retrouve": [bool(al.t_app[a]) for a in range(len(affiches))],
                       "reprises": sum(1 for c in p["coupes"] if c["raison"] == "reprise"),
                       "coupes": len(p["coupes"]), "lufs": m["lufs"], "crete_dbtp": m["crete_dbtp"], "gain_db": m["gain_db"]})
            alerte = "" if fid_coupe >= 0.97 and n_ent <= n_att * 1.04 + 1 else "  <-- à regarder"
            dire(f"  {v['id']} {p['id']} : {m['duree']:5.1f} s  fidélité texte {fid_texte:.2f}  coupe {fid_coupe:.2f}  "
                 f"unités {n_ent}/{n_att}{alerte}" + (f"  manquent {non_retrouves}" if non_retrouves else "") + (f"  en trop {en_trop}" if en_trop else ""))
        (dossier / "segments.json").write_text(json.dumps(segs, ensure_ascii=False, indent=1), encoding="utf-8")
        bilan[v["id"]] = bv
    (travail / "controle.json").write_text(json.dumps(bilan, ensure_ascii=False, indent=1), encoding="utf-8")
    return bilan


# ================================================================ étape 5 : jeu de données

def phrases_du_segment(seg: dict, env: Enveloppe) -> list[dict]:
    """Découpe un segment final en phrases : indices de mots et limites sonores (attaque, fin, marges possibles)."""
    mots = seg["mots"]
    bornes, k0 = [], 0
    for k, m in enumerate(mots):
        if fin_de_phrase(m["mot"]) or k == len(mots) - 1:
            bornes.append((k0, k + 1))
            k0 = k + 1
    out = []
    for q, (a, b) in enumerate(bornes):
        if q == 0:
            runs = [r for r in env.silences(0.0, milieu(mots[a]), mini=0.04) if r[1] <= milieu(mots[a]) + 0.02]
            on, av = (runs[-1][1], runs[-1][1] - runs[-1][0]) if runs else (0.0, 0.0)
        else:
            on, av = out[-1]["_on_suiv"], out[-1]["_trou"] / 2
        if q + 1 < len(bornes):
            w1, w2 = mots[b - 1], mots[b]
            runs = env.silences(milieu(w1), max(milieu(w2), milieu(w1) + 0.02))
            if runs:
                t0, t1 = max(runs, key=lambda s: s[1] - s[0])
            else:
                t0 = t1 = env.creux(w1["fin"] - 0.05, w2["debut"] + 0.05)
            off, ap, on_suiv, trou = t0, (t1 - t0) / 2, t1, t1 - t0
        else:
            runs = env.silences(milieu(mots[b - 1]), env.duree, mini=0.04)
            off = runs[-1][0] if runs and runs[-1][1] >= env.duree - 0.02 else env.duree
            ap, on_suiv, trou = env.duree - off, None, 0.0
        out.append({"a": a, "b": b, "on": on, "off": off, "av": av, "ap": ap, "_on_suiv": on_suiv, "_trou": trou,
                    "texte": " ".join(m["mot"] for m in mots[a:b])})
    return out


def grouper(phs: list[dict], mini: float = 3.0, maxi: float = 12.0) -> list[list[int]]:
    """Regroupe les phrases courtes voisines pour obtenir des extraits de 3 à 12 s."""
    groupes: list[list[int]] = []
    k = 0
    while k < len(phs):
        g = [k]
        while phs[g[-1]]["off"] - phs[g[0]]["on"] < mini and g[-1] + 1 < len(phs) and phs[g[-1] + 1]["off"] - phs[g[0]]["on"] <= maxi:
            g.append(g[-1] + 1)
        groupes.append(g)
        k = g[-1] + 1
    if len(groupes) >= 2:
        d = phs[groupes[-1][-1]]["off"] - phs[groupes[-1][0]]["on"]
        if d < mini and phs[groupes[-1][-1]]["off"] - phs[groupes[-2][0]]["on"] <= maxi:
            groupes[-2] += groupes.pop()
    return groupes


def extraire(x: np.ndarray, on: float, off: float, av: float, ap: float) -> np.ndarray:
    a = int(round((on - min(0.10, av)) * SR))
    b = int(round((off + min(0.12, ap)) * SR))
    return fondus(x[max(0, a):min(len(x), b)], 0.01, 0.02)


COLONNES = ["fichier", "texte", "duree", "type", "marques", "video", "para", "f0_mediane", "f0_ecart_demitons", "rms_db",
            "mots_par_s", "syllabes_par_s", "part_pauses", "raccord", "verifie", "mots_hors_texte"]


def ecrire_extrait(dataset: Path, nom: str, x: np.ndarray) -> None:
    import librosa
    ecrire_wav(dataset / "wav" / f"{nom}.wav", x)
    ecrire_wav(dataset / "wav24" / f"{nom}.wav", librosa.resample(x, orig_sr=SR, target_sr=24000, res_type="soxr_hq"), 24000)


def etape_dataset(ali: dict, bilan: dict, seuil_origine: float, voix_off: Path, dataset: Path, travail: Path) -> list[dict]:
    lignes = []
    cache = travail / "cache"
    for v in ali["videos"]:
        segs = json.loads((voix_off / v["id"] / "segments.json").read_text(encoding="utf-8"))
        n_paras = len(v["paragraphes"])
        for seg in segs:
            pi = int(seg["id"][1:]) - 1
            b = next(q for q in bilan[v["id"]] if q["id"] == seg["id"])
            f = voix_off / v["id"] / seg["fichier"]
            x = charger_audio(f)
            seuil = seuil_origine + b["gain_db"]
            env = Enveloppe(x, seuil=seuil)
            _, f0 = piste_f0(f, cache)
            phs = phrases_du_segment(seg, env)
            seg["_phrases"] = phs
            for n, g in enumerate(grouper(phs), 1):
                p0, p1 = phs[g[0]], phs[g[-1]]
                clip = extraire(x, p0["on"], p1["off"], p0["av"], p1["ap"])
                texte = " ".join(phs[q]["texte"] for q in g)
                typ, marques = type_de(texte, pi, n_paras)
                nom = f"{v['id']}_{seg['id']}_{n}"
                ecrire_extrait(dataset, nom, clip)
                m = mesurer(clip, texte, seuil, f0[int(p0["on"] * 100):int(p1["off"] * 100) + 1])
                a, z = p0["a"], p1["b"]
                lignes.append({"fichier": f"wav/{nom}.wav", "texte": texte, "type": typ, "marques": marques, "video": v["id"], "para": seg["id"],
                               "raccord": int(any(p0["on"] < t < p1["off"] for t in seg["raccords"])),
                               "verifie": int(all(b["retrouve"][a:z])), "mots_hors_texte": sum(1 for s in b["statuts"][a:z] if s != "texte"), **m})
    return lignes


def etape_libre(fichiers: list[Path], plages: list, x_lecture: np.ndarray, W: list[dict], dataset: Path, travail: Path) -> list[dict]:
    """Parole libre (autre enregistrement, ou début/fin de la lecture) : phrases propres seulement, type « libre »."""
    sources = []
    for f in fichiers:
        t = travail / f"transcription-{f.stem}.json"
        if not t.exists():
            dire(f"• transcription de {f.name}…")
            t.write_text(json.dumps(transcrire(f, vad=True), ensure_ascii=False, indent=1), encoding="utf-8")
        y = passe_haut(charger_audio(f))
        sources.append((f.stem, y, mots_whisper(json.loads(t.read_text(encoding="utf-8")))))
    for a, b, ka, kb in plages:
        if kb - ka >= 12:
            sources.append((f"lecture-{int(a)}s", x_lecture, W[ka:kb]))
    lignes = []
    cache = travail / "cache"
    for nom_src, y, mots in sources:
        if not mots:
            continue
        env = Enveloppe(y)
        attenuer_clics(y, env)
        seg = {"mots": [dict(m) for m in mots]}
        # phrases d'après la ponctuation de Whisper ET les pauses nettes
        for k, m in enumerate(seg["mots"][:-1]):
            if not fin_de_phrase(m["mot"]) and seg["mots"][k + 1]["debut"] - m["fin"] > 0.8:
                m["mot"] += "."
        t0 = max(0.0, seg["mots"][0]["debut"] - 1.0)
        dec = int(t0 * SR)
        z = y[dec:int(min(len(y) / SR, seg["mots"][-1]["fin"] + 1.0) * SR)]
        for m in seg["mots"]:
            m["debut"] -= t0
            m["fin"] -= t0
        envz = Enveloppe(z, seuil=env.seuil)
        phs = phrases_du_segment(seg, envz)
        n = 0
        for g in grouper(phs):
            p0, p1 = phs[g[0]], phs[g[-1]]
            ws = seg["mots"][p0["a"]:p1["b"]]
            texte = " ".join(phs[q]["texte"] for q in g)
            d = p1["off"] - p0["on"]
            trous = [b_["debut"] - a_["fin"] for a_, b_ in zip(ws, ws[1:])]
            if d < 2.0 or d > 14 or min(w["prob"] for w in ws) < 0.35 or (trous and max(trous) > 1.2) or re.search(r"\b(euh|hum|bah|ben)\b", texte, re.I):
                continue
            clip, niv = niveler(extraire(z, p0["on"], p1["off"], p0["av"], p1["ap"]))
            n += 1
            nom = f"libre-{nom_src}_{n}"
            ecrire_extrait(dataset, nom, clip)
            f = dataset / "wav" / f"{nom}.wav"
            # contre-vérification : Whisper relit l'extrait seul ; on ne garde que si les deux lectures concordent
            relu = mots_whisper(transcrire_cache(f, cache))
            al = Alignement([w["mot"] for w in ws], [w["mot"] for w in relu])
            if al.fidelite < 0.9 or abs(len(al.V) - len(al.T)) > 2:
                f.unlink()
                (dataset / "wav24" / f"{nom}.wav").unlink()
                n -= 1
                continue
            _, f0 = piste_f0(f, cache)
            typ_marques = type_de(texte, 1, 3)[1]
            lignes.append({"fichier": f"wav/{nom}.wav", "texte": texte, "type": "libre", "marques": typ_marques, "video": f"libre-{nom_src}", "para": "",
                           "raccord": 0, "verifie": int(al.fidelite >= 0.999), "mots_hors_texte": len(ws),
                           **mesurer(clip, texte, env.seuil + niv["gain_db"], f0)})
        dire(f"  parole libre « {nom_src} » : {n} extraits gardés")
    return lignes


def ecrire_metadata(dataset: Path, lignes: list[dict]) -> None:
    with open(dataset / "metadata.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="|", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writerow(COLONNES)
        for l in lignes:
            w.writerow([str(l.get(c, "")).replace("|", "/") for c in COLONNES])


# ================================================================ étape 6 : références de ton

def etape_references(ali: dict, bilan: dict, lignes: list[dict], seuil_origine: float, voix_off: Path, references: Path, travail: Path) -> dict:
    """Pour chaque ton, l'extrait de 10 à 20 s le plus représentatif et le plus propre, coupé sur des limites de phrases."""
    import librosa
    cache = travail / "cache"
    ref_type = {}
    for t in ("accroche", "explication", "chute", "question", "chiffre"):
        ls = [l for l in lignes if l["type"] == t and l["f0_mediane"] > 0]
        if ls:
            ref_type[t] = {k: float(np.median([l[k] for l in ls])) for k in ("f0_mediane", "syllabes_par_s", "f0_ecart_demitons")}
    cands: dict[str, list] = {t: [] for t in ("accroche", "explication", "chute", "question", "chiffre")}
    for v in ali["videos"]:
        segs = json.loads((voix_off / v["id"] / "segments.json").read_text(encoding="utf-8"))
        n_paras = len(v["paragraphes"])
        for seg in segs:
            pi = int(seg["id"][1:]) - 1
            b = next(q for q in bilan[v["id"]] if q["id"] == seg["id"])
            f = voix_off / v["id"] / seg["fichier"]
            x = charger_audio(f)
            seuil = seuil_origine + b["gain_db"]
            phs = phrases_du_segment(seg, Enveloppe(x, seuil=seuil))
            _, f0 = piste_f0(f, cache)
            for i in range(len(phs)):
                for j in range(i, len(phs)):
                    on, off = phs[i]["on"], phs[j]["off"]
                    d = off - on
                    if d > 20:
                        break
                    if d < 10:
                        continue
                    a, z = phs[i]["a"], phs[j]["b"]
                    if any(on - 0.3 < t < off + 0.3 for t in seg["raccords"]) or not all(b["retrouve"][a:z]):
                        continue  # « sans raté » : aucun raccord dedans, tous les mots relus par Whisper
                    textes = [phs[q]["texte"] for q in range(i, j + 1)]
                    texte = " ".join(textes)
                    hors = sum(1 for s in b["statuts"][a:z] if s != "texte")
                    types = [type_de(t, pi, n_paras) for t in textes]
                    part_q = sum(len(mots_de(t)) for t, ty in zip(textes, types) if "question" in ty[1]) / len(mots_de(texte))
                    part_c = sum(len(mots_de(t)) for t, ty in zip(textes, types) if "chiffre" in ty[1]) / len(mots_de(texte))
                    pour = []
                    if pi == 0 and i == 0:
                        pour.append("accroche")
                    if pi == n_paras - 1 and j == len(phs) - 1:
                        pour.append("chute")
                    if 0 < pi < n_paras - 1 and part_q == 0 and part_c <= 0.35:
                        pour.append("explication")
                    if part_q >= 0.25 and textes[-1].rstrip(" »\" ").endswith("?"):
                        pour.append("question")
                    if part_c >= 0.6:
                        pour.append("chiffre")
                    if not pour:
                        continue
                    clip = extraire(x, on, off, phs[i]["av"], phs[j]["ap"])
                    m = mesurer(clip, texte, seuil, f0[int(on * 100):int(off * 100) + 1])
                    for t in pour:
                        r = ref_type.get(t) or ref_type.get("explication")
                        ecart = abs(12 * np.log2(max(1, m["f0_mediane"]) / r["f0_mediane"])) / 2 + abs(m["syllabes_par_s"] - r["syllabes_par_s"]) / 0.8 \
                            + abs(m["f0_ecart_demitons"] - r["f0_ecart_demitons"]) / 1.5
                        score = -ecart - abs(d - 15) / 10 - 0.15 * hors - (0.5 if b["fidelite_coupe"] < 1 else 0) \
                            + (part_q * 2 if t == "question" else 0) + (part_c if t == "chiffre" else 0)
                        cands[t].append((score, {"video": v["id"], "para": seg["id"], "phrases": [i + 1, j + 1], "texte": texte, "duree": round(len(clip) / SR, 2),
                                                 "mots_hors_texte": hors, **{k: m[k] for k in ("f0_mediane", "f0_ecart_demitons", "syllabes_par_s", "mots_par_s", "rms_db", "part_pauses")},
                                                 "score": round(score, 2)}, clip))
    verifier_sortie(references)
    references.mkdir(parents=True, exist_ok=True)
    out = {}
    for t, cs in cands.items():
        if not cs:
            dire(f"  référence « {t} » : aucun candidat propre")
            continue
        cs.sort(key=lambda c: -c[0])
        score, meta, clip = cs[0]
        clip, niv = niveler(clip)
        ecrire_wav(references / f"{t}.wav", librosa.resample(clip, orig_sr=SR, target_sr=24000, res_type="soxr_hq"), 24000)
        ecrire_wav(references / f"{t}_48k.wav", clip)
        meta.update({"fichier": f"{t}.wav", "fichier_48k": f"{t}_48k.wav", "lufs": niv["lufs"], "crete_dbtp": niv["crete_dbtp"],
                     "candidats": len(cs), "reference_du_type": {k: round(val, 2) for k, val in (ref_type.get(t) or {}).items()},
                     "suivants": [{k: c[1][k] for k in ("video", "para", "phrases", "duree", "score")} for c in cs[1:4]]})
        out[t] = meta
        dire(f"  référence « {t} » : {meta['video']} {meta['para']} phrases {meta['phrases']} ({meta['duree']} s, score {meta['score']}, {len(cs)} candidats)")
    (references / "references.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


# ================================================================ résumé

def douteux(ali: dict, montage: dict, bilan: dict) -> list[str]:
    """Liste des passages à réécouter, du plus sérieux au plus bénin."""
    L = []
    for v in ali["videos"]:
        for p in v["paragraphes"]:
            if p.get("absent"):
                L.append(f"{v['id']} {p['id']} : paragraphe ABSENT de l'enregistrement")
                continue
            m = montage["videos"][v["id"]][p["id"]]
            b = next(q for q in bilan[v["id"]] if q["id"] == p["id"])
            ou = f"{v['id']} {p['id']}"
            if b["non_retrouves"]:
                L.append(f"{ou} : mots attendus non relus par Whisper sur le fichier final : {' '.join(b['non_retrouves'])}")
            if b["unites_entendues"] > b["unites_attendues"] * 1.04 + 1:
                L.append(f"{ou} : plus de mots entendus ({b['unites_entendues']}) qu'attendus ({b['unites_attendues']}) : {' '.join(b['en_trop'])}")
            for j in m["journal"]:
                if j["type"] == "raccord" and (j["serre"] or j["dans_phrase"]):
                    quoi = "serré (pas de silence où couper)" if j["serre"] else "au milieu d'une phrase"
                    t = vers_final(m["carte"], j["reprise"])
                    L.append(f"{ou} : raccord {quoi} entre « {j['apres']} » et « {j['avant']} » (vers {t:.1f} s du fichier)" if t is not None else
                             f"{ou} : raccord {quoi} entre « {j['apres']} » et « {j['avant']} »")
                elif j["type"] == "son_non_transcrit":
                    L.append(f"{ou} : son non transcrit retiré ({j['duree']} s, {j['niveau_db']} dB) entre « {j['apres']} » et « {j['avant']} » (original {j['t']} s)")
                elif j["type"] == "hesitation":
                    L.append(f"{ou} : hésitation de {j['duree']} s raccourcie à {PAUSE_MAX_INTERNE} s entre « {j['apres']} » et « {j['avant']} »")
            for a in p["alertes"]:
                L.append(f"{ou} : {a['note']} — « {a['texte']} » (original {a['t']:.1f} s)")
            if m.get("reduction_max_db", 0) > 3:
                L.append(f"{ou} : limiteur sollicité ({m['reduction_max_db']} dB sur {m['part_limitee'] * 100:.2f} % du temps)")
    return L


def ecrire_resume(dataset: Path, lignes: list[dict], refs: dict, bruit: dict, liste_douteux: list[str], bilan: dict) -> None:
    types = ["accroche", "explication", "chiffre", "question", "chute", "libre"]
    tot = sum(l["duree"] for l in lignes)
    L = ["# Jeu de données « voix de Paolo » — résumé", "",
         f"- Durée totale de parole utile : **{tot / 60:.1f} min** ({tot:.0f} s) en {len(lignes)} extraits (`wav/` 48 kHz 16 bits, `wav24/` 24 kHz).",
         f"- Bruit de fond de l'enregistrement : **{bruit['bruit_db']:.1f} dBFS** (après passe-haut 70 Hz : {bruit['bruit_hp_db']:.1f} dBFS) pour une parole à "
         f"{bruit['parole_db']:.1f} dBFS, soit un rapport signal/bruit d'environ {bruit['parole_db'] - bruit['bruit_hp_db']:.0f} dB. "
         f"Crête de l'original : {bruit['crete_db']:.1f} dBFS, aucun écrêtage. Aucune réduction de bruit appliquée.",
         f"- Niveau des extraits : chaque paragraphe est ramené à {CIBLE_LUFS:.0f} LUFS, crête ≤ {PLAFOND_DBTP} dBTP.", "",
         "## Par type de ton", "", "| type | extraits | durée | débit (mots/s) | débit (syll./s) | f0 médiane (Hz) | écart f0 (demi-tons) | niveau parlé (dBFS) |", "|---|---|---|---|---|---|---|---|"]
    for t in types:
        ls = [l for l in lignes if l["type"] == t]
        if not ls:
            continue
        d = sum(l["duree"] for l in ls)
        moy = lambda k: sum(l[k] * l["duree"] for l in ls) / d  # noqa: E731
        f0s = [l for l in ls if l["f0_mediane"] > 0]
        L.append(f"| {t} | {len(ls)} | {d:.0f} s | {sum(len(mots_de(l['texte'])) for l in ls) / d:.2f} | {moy('syllabes_par_s'):.2f} | "
                 f"{np.mean([l['f0_mediane'] for l in f0s]):.0f} | {np.mean([l['f0_ecart_demitons'] for l in f0s]):.2f} | {moy('rms_db'):.1f} |")
    f0s = [l for l in lignes if l["f0_mediane"] > 0]
    d = sum(l["duree"] for l in lignes)
    L += ["", f"Ensemble : {sum(len(mots_de(l['texte'])) for l in lignes) / d:.2f} mots/s, f0 moyenne **{np.mean([l['f0_mediane'] for l in f0s]):.0f} Hz** "
              f"(médianes par extrait de {min(l['f0_mediane'] for l in f0s):.0f} à {max(l['f0_mediane'] for l in f0s):.0f} Hz).", "",
          "Colonnes de `metadata.csv` (séparateur `|`) : " + ", ".join(f"`{c}`" for c in COLONNES) + ".",
          "`marques` signale une question ou des chiffres dans un extrait classé par sa place (accroche, chute) ; `raccord` = 1 si une coupe de montage "
          "tombe dans l'extrait ; `verifie` = 1 si Whisper a relu tous les mots sur le fichier final ; `mots_hors_texte` = mots dits par Paolo "
          "qui ne sont pas dans le texte à lire (leur orthographe vient de Whisper seul).", "",
          "## Références de ton", "",
          "Critères : 10 à 20 s, limites de phrases, aucun raccord de montage dans l'extrait ni à moins de 0,3 s, tous les mots relus par Whisper, "
          "puis le plus proche du ton médian de son type (f0 médiane, débit en syllabes/s, ampleur de l'intonation), durée proche de 15 s, "
          "le moins possible de mots hors texte. L'accroche commence au premier mot d'une vidéo, la chute finit sur le dernier.", ""]
    for t, r in refs.items():
        L.append(f"- **{t}** : `references/{r['fichier']}` ({r['duree']} s, {r['video']} {r['para']}, phrases {r['phrases'][0]} à {r['phrases'][1]}, "
                 f"f0 {r['f0_mediane']:.0f} Hz, {r['syllabes_par_s']} syll./s) — « {r['texte']} »")
    L += ["", "## Passages douteux à réécouter", ""]
    L += [f"- {x}" for x in liste_douteux] or ["- aucun"]
    (dataset / "RESUME.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def tableau_videos(ali: dict, bilan: dict) -> str:
    L = ["| vidéo | scènes | durée | débit (mots/s) | fidélité au texte (min) | fidélité de coupe (min) | reprises coupées | autres coupes |", "|---|---|---|---|---|---|---|---|"]
    for v in ali["videos"]:
        b = bilan.get(v["id"], [])
        if not b:
            continue
        d = sum(q["duree"] for q in b)
        nm = sum(len(q["statuts"]) for q in b)
        L.append(f"| {v['id']} | {len(b)} | {d:.1f} s | {nm / d:.2f} | {min(q['fidelite'] for q in b):.2f} | {min(q['fidelite_coupe'] for q in b):.2f} | "
                 f"{sum(q['reprises'] for q in b)} | {sum(q['coupes'] - q['reprises'] for q in b)} |")
    return "\n".join(L)


# ================================================================ programme

def mesurer_bruit(brut: np.ndarray, x: np.ndarray, env: Enveloppe) -> dict:
    tons = env.longs_silences(0.4)
    s = lambda t: int(t * SR)  # noqa: E731
    b0 = np.concatenate([brut[s(a):s(b)] for a, b in tons]) if tons else brut[:SR]
    b1 = np.concatenate([x[s(a):s(b)] for a, b in tons]) if tons else x[:SR]
    parle = env.db[env.db > env.seuil + 5]
    return {"bruit_db": float(20 * np.log10(np.sqrt(np.mean(b0 ** 2)) + 1e-12)), "bruit_hp_db": float(20 * np.log10(np.sqrt(np.mean(b1 ** 2)) + 1e-12)),
            "parole_db": float(10 * np.log10(np.mean(10 ** (parle / 10)))), "crete_db": float(20 * np.log10(np.abs(brut).max() + 1e-12)),
            "echantillons_satures": int((np.abs(brut) >= 0.999).sum()), "seuil_db": env.seuil, "plages_de_silence": len(tons)}


def main() -> None:
    ap = argparse.ArgumentParser(description="Vraie voix : enregistrement brut → voix off par scène + jeu de données de clonage.")
    ap.add_argument("enregistrement", type=Path)
    ap.add_argument("texte", type=Path, help="texte lu (.md) : « ## titre » par vidéo, un paragraphe par scène")
    ap.add_argument("--ids", help="identifiants des vidéos, dans l'ordre des sections, séparés par des virgules")
    ap.add_argument("--travail", type=Path, help="dossier de travail (défaut : <dossier de l'enregistrement>/lecture)")
    ap.add_argument("--voix-off", type=Path, default=ROOT / "motion" / "public" / "voix-vraie")
    ap.add_argument("--dataset", type=Path, help="défaut : <dossier de l'enregistrement>/dataset")
    ap.add_argument("--references", type=Path, help="défaut : <dossier de l'enregistrement>/references")
    ap.add_argument("--libre", type=Path, action="append", default=[], help="autre enregistrement de parole libre à verser au jeu de données")
    ap.add_argument("--etapes", default="transcrire,aligner,monter,verifier,dataset,references",
                    help="étapes à jouer (les précédentes sont relues depuis le dossier de travail)")
    a = ap.parse_args()
    base = a.enregistrement.resolve().parent
    travail = a.travail or base / "lecture"
    dataset = a.dataset or base / "dataset"
    references = a.references or base / "references"
    for d in (travail, dataset, references):
        verifier_sortie(d)
    travail.mkdir(parents=True, exist_ok=True)
    etapes = set(a.etapes.split(","))
    videos = lire_texte(a.texte, a.ids.split(",") if a.ids else None)
    dire(f"• texte : {len(videos)} vidéos, " + ", ".join(f"{v['id']} ({len(v['paragraphes'])})" for v in videos))

    f_trans = travail / "transcription.json"
    if "transcrire" in etapes and not f_trans.exists():
        dire("• transcription de l'enregistrement (Whisper large-v3, plusieurs dizaines de minutes sur CPU)…")
        f_trans.write_text(json.dumps(transcrire(a.enregistrement, vad=True, bavard=True), ensure_ascii=False, indent=1), encoding="utf-8")
    W = mots_whisper(json.loads(f_trans.read_text(encoding="utf-8")))

    brut = charger_audio(a.enregistrement)
    x = passe_haut(brut)
    env = Enveloppe(x)
    bruit = mesurer_bruit(brut, x, env)
    del brut
    nb_clics = attenuer_clics(x, env)
    bruit["clics_attenues"] = nb_clics
    dire(f"• original : crête {bruit['crete_db']:.1f} dBFS, {bruit['echantillons_satures']} échantillon saturé, bruit de fond {bruit['bruit_db']:.1f} dBFS "
         f"({bruit['bruit_hp_db']:.1f} après passe-haut), parole {bruit['parole_db']:.1f} dBFS, seuil de silence {env.seuil:.1f} dBFS, {nb_clics} clics atténués")
    (travail / "bruit.json").write_text(json.dumps(bruit, indent=1), encoding="utf-8")
    lec = Lecture(W, env)

    f_corr = travail / "corrections.json"
    corrections = json.loads(f_corr.read_text(encoding="utf-8")) if f_corr.exists() else {}
    garder = [(float(q[0]), float(q[1])) for q in corrections.get("garder", [])]
    proteges = {w["k"] for w in W if any(g0 <= milieu(w) <= g1 for g0, g1 in garder)}
    f_ali = travail / "alignement.json"
    if "aligner" in etapes or not f_ali.exists():
        ali = etape_aligner(videos, W, lec, corrections)
        f_ali.write_text(json.dumps(ali, ensure_ascii=False, indent=1), encoding="utf-8")
        ecrire_decisions(ali, W, travail / "decisions.md")
        n_rep = sum(1 for v in ali["videos"] for p in v["paragraphes"] for c in p.get("coupes", []) if c["raison"] == "reprise")
        dire(f"• alignement : {n_rep} reprises coupées, {len(ali['coupes_hors'])} coupes hors paragraphes, {len(ali['libres'])} plages de parole libre → {travail / 'decisions.md'}")
    ali = json.loads(f_ali.read_text(encoding="utf-8"))

    if "monter" in etapes:
        montage = etape_monter(ali, x, lec, a.voix_off, travail, proteges)
    montage = json.loads((travail / "montage.json").read_text(encoding="utf-8"))
    if "verifier" in etapes:
        dire("• vérification : Whisper relit chaque scène finale…")
        etape_verifier(ali, montage, a.voix_off, travail)
    f_bilan = travail / "controle.json"
    if not f_bilan.exists():
        return
    bilan = json.loads(f_bilan.read_text(encoding="utf-8"))
    dire(tableau_videos(ali, bilan))
    lignes = None
    if "dataset" in etapes:
        dire("• jeu de données…")
        for d in ("wav", "wav24"):
            if (dataset / d).exists():
                for f in (dataset / d).glob("*.wav"):
                    f.unlink()
        lignes = etape_dataset(ali, bilan, env.seuil, a.voix_off, dataset, travail)
        lignes += etape_libre(a.libre, ali["libres"], x, W, dataset, travail)
        ecrire_metadata(dataset, lignes)
        (travail / "dataset.json").write_text(json.dumps(lignes, ensure_ascii=False, indent=1), encoding="utf-8")
    if "references" in etapes:
        lignes = lignes or json.loads((travail / "dataset.json").read_text(encoding="utf-8"))
        dire("• références de ton…")
        refs = etape_references(ali, bilan, lignes, env.seuil, a.voix_off, references, travail)
        ecrire_resume(dataset, lignes, refs, bruit, douteux(ali, montage, bilan), bilan)
        dire(f"• résumé → {dataset / 'RESUME.md'}")


if __name__ == "__main__":
    main()
