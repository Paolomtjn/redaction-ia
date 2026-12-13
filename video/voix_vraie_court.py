"""
Montage court de la vraie voix : à partir de la lecture longue de Paolo (alignée par video/voix_vraie.py),
on choisit, scène par scène, les phrases qui correspondent à la vidéo courte, comme un monteur coupe une voix off.

    ~/media-ia/travail/venv-voix/bin/python video/voix_vraie_court.py [video ...]

Lit   : ~/media-ia/voix/lecture/alignement.json + transcription.json, l'enregistrement d'origine,
        ~/media-ia/voix/lecture/plan-court.json (le choix des phrases : aucun son, seulement des repères)
Écrit : motion/public/voix-vraie/<video>/sN.wav + segments.json (même format que la voix reconstruite ; dossier ignoré par git)

Plan : {"<video>": {"s1": [extrait, ...], ...}, "_corrections": {"mot entendu": "mot affiché"}}
Un extrait : {"p": 4, "s": [0, 2]}   phrases 0 à 2 du paragraphe 4 (numérotation de `--lister`)
  options  : "de": "mais"     commence au premier mot qui débute ainsi
             "a": "micro."    finit sur ce mot (inclus)
             "sauf": "d 'heure"  retire cette suite de mots au milieu
Deux extraits qui se suivent dans l'enregistrement sont recollés sans pause ajoutée.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import voix_vraie as vv  # noqa: E402

SR = vv.SR
MEDIA = Path.home() / "media-ia"
LECTURE = MEDIA / "voix" / "lecture"
BRUT = MEDIA / "voix" / "lecture-scripts.aifc"
PLAN = LECTURE / "plan-court.json"  # hors du dépôt public : il décrit la lecture privée de Paolo
SORTIE = vv.ROOT / "motion" / "public" / "voix-vraie"


def norm(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def phrases(par: dict) -> list[list[dict]]:
    ws = [e for e in par["dits"] if e.get("w")]
    out, cur = [], []
    for e in ws:
        cur.append(e)
        if re.search(r"[.?!:»]$", e["mot"]):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def lister(ali: dict) -> None:
    for v in ali["videos"]:
        print("\n##", v["id"])
        for n, p in enumerate(v["paragraphes"], 1):
            if p.get("absent"):
                continue
            print(f"p{n}", " | ".join(f"[{i}] " + " ".join(e["mot"] for e in ph) for i, ph in enumerate(phrases(p))))


def rms_db(x: np.ndarray, pas: int = 480) -> np.ndarray:
    n = len(x) // pas
    r = np.sqrt((x[: n * pas].reshape(n, pas) ** 2).mean(axis=1) + 1e-12)
    return 20 * np.log10(r + 1e-9)


class Coupeur:
    def __init__(self, x: np.ndarray, W: list[dict]):
        self.x, self.W = x, W
        self.env = rms_db(x)  # pas de 10 ms
        self.seuil = float(np.percentile(self.env, 12)) + 9.0  # un peu au-dessus du bruit de la pièce
        # bruit de pièce : la seconde la plus calme de l'enregistrement
        fen = 100
        moy = np.convolve(self.env, np.ones(fen) / fen, mode="valid")
        i = int(np.argmin(moy[500:-500])) + 500
        self.piece = x[i * 480: (i + fen) * 480].copy()

    def debut_son(self, t: float, plancher: float) -> float:
        """Début réel du mot autour de t (Whisper est approximatif) : premier pas sonore, avec 50 ms d'avance."""
        a, b = max(int(plancher * 100), int((t - 0.25) * 100)), int((t + 0.12) * 100)
        seg = self.env[a:b]
        if len(seg) == 0:
            return t
        calme = np.where(seg < self.seuil)[0]
        if len(calme) == 0:
            return t  # parole continue : on coupe au temps de Whisper
        k = calme[-1] + 1  # premier pas sonore après le dernier pas calme
        return max(plancher, (a + k) / 100 - 0.05)

    def fin_son(self, t: float, plafond: float) -> float:
        a, b = int((t - 0.12) * 100), min(int(plafond * 100), int((t + 0.45) * 100))
        seg = self.env[a:b]
        if len(seg) == 0:
            return t
        calme = np.where(seg < self.seuil)[0]
        if len(calme) == 0:
            return min(t, plafond)
        # fin du son : premier pas calme suivi de 60 ms calmes
        for k in calme:
            if np.all(seg[k:k + 6] < self.seuil):
                return min(plafond, (a + k) / 100 + 0.09)
        return min(plafond, (a + calme[0]) / 100 + 0.06)

    def bruit(self, duree: float, rng: np.random.Generator) -> np.ndarray:
        n = int(duree * SR)
        d = int(rng.integers(0, len(self.piece) - n - 1)) if n < len(self.piece) - 1 else 0
        return self.piece[d:d + n].copy()


def fondu(x: np.ndarray, entree: float, sortie: float) -> np.ndarray:
    x = x.copy()
    a, b = int(entree * SR), int(sortie * SR)
    if a and len(x) > a:
        x[:a] *= np.linspace(0, 1, a) ** 0.5
    if b and len(x) > b:
        x[-b:] *= np.linspace(1, 0, b) ** 0.5
    return x


def choisir(par: dict, ex: dict) -> list[list[dict]]:
    """Les mots de l'extrait, en un ou plusieurs blocs continus (plusieurs si « sauf » retire un morceau)."""
    ph = phrases(par)
    a, b = ex["s"] if isinstance(ex["s"], list) else (ex["s"], ex["s"])
    mots = [e for p in ph[a:b + 1] for e in p]
    if ex.get("de"):
        k = next(i for i, e in enumerate(mots) if norm(e["mot"]).startswith(norm(ex["de"])))
        mots = mots[k:]
    if ex.get("a"):
        k = max(i for i, e in enumerate(mots) if norm(e["mot"]).startswith(norm(ex["a"])))
        mots = mots[:k + 1]
    blocs = [mots]
    if ex.get("sauf"):
        cible = [norm(m) for m in ex["sauf"].split()]
        ns = [norm(e["mot"]) for e in mots]
        k = next(i for i in range(len(ns)) if ns[i:i + len(cible)] == cible)
        blocs = [mots[:k], mots[k + len(cible):]]
        blocs = [bl for bl in blocs if bl]
    return blocs


def monter_video(vid: str, plan: dict, ali: dict, cp: Coupeur, corr: dict) -> None:
    v = next(x for x in ali["videos"] if x["id"] == vid)
    W = cp.W
    dossier = SORTIE / vid
    dossier.mkdir(parents=True, exist_ok=True)
    for f in dossier.glob("s*.wav"):
        f.unlink()
    rng = np.random.default_rng(abs(hash(vid)) % 2**32)
    segments = []
    for sid, extraits in plan.items():
        blocs: list[tuple[list[dict], bool]] = []  # (mots, collé au précédent sans pause)
        for ex in extraits:
            bl = choisir(v["paragraphes"][ex["p"] - 1], ex)
            for j, mots in enumerate(bl):
                blocs.append((mots, j > 0))
        # recoller ce qui se suit dans l'enregistrement
        fus: list[tuple[list[dict], bool]] = []
        for mots, colle in blocs:
            if fus and not colle and mots[0]["w"][0] == fus[-1][0][-1]["w"][-1] + 1:
                fus[-1] = (fus[-1][0] + mots, fus[-1][1])
            else:
                fus.append((mots, colle))
        morceaux, mots_out, t = [], [], 0.06
        prec = None
        morceaux.append(cp.bruit(0.06, rng))
        for n, (mots, colle) in enumerate(fus):
            k0, k1 = mots[0]["w"][0], mots[-1]["w"][-1]
            if colle:  # raccord dans la parole : coupe sèche au début du mot, fondu très court
                d = W[k0]["debut"]
            else:
                d = cp.debut_son(W[k0]["debut"], W[k0 - 1]["fin"] - 0.02 if k0 else 0)
            suite_coupee = n + 1 < len(fus) and fus[n + 1][1]
            if suite_coupee:
                f = W[k1 + 1]["debut"] if k1 + 1 < len(W) else W[k1]["fin"]
            else:
                f = cp.fin_son(W[k1]["fin"], W[k1 + 1]["debut"] + 0.03 if k1 + 1 < len(W) else W[k1]["fin"] + 0.3)
            son = cp.x[int(d * SR): int(f * SR)]
            son = fondu(son, 0.006 if colle else 0.02, 0.006 if suite_coupee else 0.05)
            if n and not colle:  # respiration entre deux phrases choisies : jamais deux fois la même durée
                pause = float(rng.uniform(0.24, 0.42))
                morceaux.append(cp.bruit(pause, rng))
                t += pause
            for e in mots:
                w0, w1 = W[e["w"][0]], W[e["w"][-1]]
                mot = e["mot"]
                # un mot ajouté par Paolo devant une phrase du texte (« En fait, Le 9 décembre ») : la majuscule du texte tombe
                if prec is not None and prec.get("statut") != "texte" and not re.search(r"[.?!:»]$", prec["mot"]) \
                        and len(mot) > 1 and mot[0].isupper() and (mot[1].islower() or mot[1] in "'’"):
                    mot = mot[0].lower() + mot[1:]
                prec = e
                mot = corr.get(mot, mot)
                mots_out.append({"mot": mot, "debut": round(max(0, w0["debut"] - d) + t, 3), "fin": round(min(f, w1["fin"]) - d + t, 3)})
            morceaux.append(son)
            t += len(son) / SR
        morceaux.append(cp.bruit(0.12, rng))
        y = np.concatenate(morceaux).astype(np.float32)
        y, _ = vv.niveler(y)
        y, _ = vv.limiter(y)
        vv.ecrire_wav(dossier / f"{sid}.wav", y)
        # « c » + « 'est » → « c'est » ; pas d'espace avant une apostrophe
        propres = []
        for m in mots_out:
            if propres and m["mot"].startswith("-"):  # « est » + « -ce »
                propres[-1]["mot"] += m["mot"]
                propres[-1]["fin"] = m["fin"]
            elif propres and m["mot"].startswith("'"):
                if "'" not in propres[-1]["mot"]:  # « n'est » + « 'a » (bafouillage) : on n'affiche pas le second
                    propres[-1]["mot"] += m["mot"]
                propres[-1]["fin"] = m["fin"]
            else:
                propres.append(m)
        if propres:
            propres[0]["mot"] = propres[0]["mot"][:1].upper() + propres[0]["mot"][1:]
        segments.append({"id": sid, "fichier": f"{sid}.wav", "duree": round(len(y) / SR, 2), "mots": propres})
        print(f"  {vid} {sid} : {len(y) / SR:5.1f} s  {' '.join(m['mot'] for m in propres)[:110]}")
    (dossier / "segments.json").write_text(json.dumps(segments, ensure_ascii=False), encoding="utf-8")
    print(f"{vid} : {sum(s['duree'] for s in segments):.1f} s de vraie voix en {len(segments)} scènes")


def main() -> None:
    ali = json.loads((LECTURE / "alignement.json").read_text(encoding="utf-8"))
    if "--lister" in sys.argv:
        lister(ali)
        return
    assert vv.subprocess.run(["git", "-C", str(vv.ROOT), "check-ignore", "-q", str(SORTIE / "x")]).returncode == 0, "voix-vraie doit être ignoré par git"
    plans = json.loads(PLAN.read_text(encoding="utf-8"))
    corr = plans.get("_corrections", {})
    W = vv.mots_whisper(json.loads((LECTURE / "transcription.json").read_text(encoding="utf-8")))
    x = vv.passe_haut(vv.charger_audio(BRUT))
    cp = Coupeur(x, W)
    for vid in [a for a in sys.argv[1:] if not a.startswith("-")] or [k for k in plans if not k.startswith("_")]:
        monter_video(vid, plans[vid], ali, cp, corr)


if __name__ == "__main__":
    main()
