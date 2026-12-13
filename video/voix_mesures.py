"""
Mesures objectives d'une voix reconstruite, comparée à la vraie prise (code seul, aucun audio dans le dépôt).

    ~/media-ia/travail/venv-voix/bin/python video/voix_mesures.py essais.json [--whisper small|large-v3] [--refaire]

essais.json = {"phrases": [{"id", "texte", "type", "vrai": "chemin.wav"}],
               "essais":  [{"methode", "id", "fichier": "chemin.wav", ...}]}
Le script ajoute à chaque essai un champ "mesures" et écrit le fichier en place ; il affiche un
tableau par méthode (moyennes). Les chemins relatifs sont résolus depuis le dossier du fichier json.

Mesures (toutes par rapport à la vraie prise de la même phrase) :
  1. locuteur   : cosinus entre empreintes de voix (encodeur VoiceEncoder de Chatterbox, MIT) ;
  2. intonation : courbes de f0 (pYIN) alignées par DTW (sur MFCC) → corrélation, écart en demi-tons
                  (courbes centrées sur leur médiane), étendue (écart-type en demi-tons), pente finale ;
  3. rythme     : durée, débit (syllabes/s), part et nombre de pauses ;
  4. énergie    : dynamique (écart-type du niveau des trames parlées, en dB) ;
  5. intelligibilité : taux d'erreur de mots (Whisper) par rapport au texte ;
  6. qualité    : rapport signal/bruit estimé, part d'énergie au-dessus de 8 kHz, fréquence de coupure.

Utilisable aussi comme module : mesurer(chemin, vrai=..., texte=...), empreinte(...), similarite(...).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

import numpy as np

SR_ANALYSE = 16000
F0_MIN, F0_MAX = 60.0, 400.0
_CACHE: dict = {}


# ---------------------------------------------------------------- lecture

def lire(chemin, sr: int | None = None) -> tuple[np.ndarray, int]:
    """Lit un fichier audio en mono float32 ; rééchantillonne si sr est donné."""
    import soundfile as sf
    w, s = sf.read(str(chemin), dtype="float32", always_2d=True)
    w = w.mean(axis=1)
    if sr and s != sr:
        import librosa
        w = librosa.resample(w, orig_sr=s, target_sr=sr, res_type="soxr_hq")
        s = sr
    return w, s


def trames_db(w: np.ndarray, sr: int, pas: float = 0.01) -> np.ndarray:
    f = max(1, int(sr * pas))
    n = len(w) // f
    if n == 0:
        return np.array([-120.0])
    r = np.sqrt(np.mean(w[: n * f].reshape(n, f) ** 2, axis=1) + 1e-12)
    return 20 * np.log10(r + 1e-9)


def bornes_parole(w: np.ndarray, sr: int, seuil_rel: float = -40.0) -> tuple[int, int]:
    db = trames_db(w, sr)
    actif = np.where(db > db.max() + seuil_rel)[0]
    if actif.size == 0:
        return 0, len(w)
    f = int(sr * 0.01)
    return actif[0] * f, min(len(w), (actif[-1] + 1) * f)


# ---------------------------------------------------------------- 1. locuteur

def _encodeur():
    """VoiceEncoder de Chatterbox (LSTM, ~6 Mo), chargé sur CPU depuis le cache Hugging Face."""
    if "ve" not in _CACHE:
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        import torch
        from huggingface_hub import hf_hub_download
        from chatterbox.models.voice_encoder import VoiceEncoder
        ve = VoiceEncoder()
        ve.load_state_dict(torch.load(hf_hub_download("ResembleAI/chatterbox", "ve.pt"), map_location="cpu", weights_only=True))
        _CACHE["ve"] = ve.eval()
    return _CACHE["ve"]


def empreinte(chemin_ou_wav, sr: int | None = None) -> np.ndarray:
    """Empreinte de locuteur (vecteur normé de 256 valeurs)."""
    if isinstance(chemin_ou_wav, (str, Path)):
        w, _ = lire(chemin_ou_wav, SR_ANALYSE)
    else:
        w = chemin_ou_wav
        if sr and sr != SR_ANALYSE:
            import librosa
            w = librosa.resample(w, orig_sr=sr, target_sr=SR_ANALYSE)
    e = _encodeur().embeds_from_wavs([w.astype(np.float32)], sample_rate=SR_ANALYSE)
    e = np.asarray(e).mean(axis=0)
    return e / (np.linalg.norm(e) + 1e-9)


def similarite(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))


# ---------------------------------------------------------------- 2. intonation

def courbe_f0(w: np.ndarray, sr: int = SR_ANALYSE) -> np.ndarray:
    """f0 en Hz toutes les 10 ms (NaN = non voisé)."""
    import librosa
    f0, voise, _ = librosa.pyin(w, fmin=F0_MIN, fmax=F0_MAX, sr=sr, frame_length=1024, hop_length=160)
    f0 = np.where(voise, f0, np.nan)
    return f0


def demi_tons(f0: np.ndarray, ref: float | None = None) -> np.ndarray:
    ref = ref or float(np.nanmedian(f0))
    return 12 * np.log2(f0 / ref)


def stats_f0(f0: np.ndarray) -> dict:
    v = f0[~np.isnan(f0)]
    if v.size < 10:
        return {"f0_mediane": None, "f0_etendue_dt": None, "pente_finale": None}
    st = demi_tons(v)
    # pente finale : droite ajustée sur les 500 dernières ms voisées (demi-tons par seconde)
    idx = np.where(~np.isnan(f0))[0]
    fin = idx[idx >= idx[-1] - 60][-50:]
    pente = None
    if fin.size >= 8:
        pente = float(np.polyfit(fin * 0.01, demi_tons(f0[fin], float(np.median(v))), 1)[0])
    return {"f0_mediane": round(float(np.median(v)), 1),
            "f0_etendue_dt": round(float(np.std(st)), 2),
            "f0_p5_p95_dt": round(float(np.percentile(st, 95) - np.percentile(st, 5)), 2),
            "pente_finale": None if pente is None else round(pente, 1)}


def comparer_f0(w: np.ndarray, w_vrai: np.ndarray, f0: np.ndarray, f0_vrai: np.ndarray, sr: int = SR_ANALYSE) -> dict:
    """Aligne les deux prises par DTW (MFCC), puis compare les f0 là où les deux sont voisées."""
    import librosa
    m1 = librosa.feature.mfcc(y=w, sr=sr, n_mfcc=13, hop_length=160, n_fft=1024)[1:]
    m2 = librosa.feature.mfcc(y=w_vrai, sr=sr, n_mfcc=13, hop_length=160, n_fft=1024)[1:]
    _, chemin = librosa.sequence.dtw(X=m1 + 1e-6, Y=m2 + 1e-6, metric="euclidean")  # « cosine » donne des NaN sur les trames de silence complet
    chemin = chemin[::-1]
    i = np.clip(chemin[:, 0], 0, len(f0) - 1)
    j = np.clip(chemin[:, 1], 0, len(f0_vrai) - 1)
    a, b = f0[i], f0_vrai[j]
    ok = ~np.isnan(a) & ~np.isnan(b)
    if ok.sum() < 20:
        return {"f0_correlation": None, "f0_ecart_dt": None, "f0_decalage_dt": None}
    sa = demi_tons(a[ok], float(np.nanmedian(f0)))
    sb = demi_tons(b[ok], float(np.nanmedian(f0_vrai)))
    # déformation temporelle : écart moyen du chemin à la diagonale (0 = même rythme interne)
    diag = np.abs(chemin[:, 0] / max(1, len(f0) - 1) - chemin[:, 1] / max(1, len(f0_vrai) - 1)).mean()
    return {"f0_correlation": round(float(np.corrcoef(sa, sb)[0, 1]), 3),
            "f0_ecart_dt": round(float(np.sqrt(np.mean((sa - sb) ** 2))), 2),
            "f0_decalage_dt": round(float(12 * np.log2(np.nanmedian(f0) / np.nanmedian(f0_vrai))), 2),
            "rythme_deformation": round(float(diag), 3)}


# ---------------------------------------------------------------- 3. rythme, 4. énergie

_VOY = "aeiouyàâäéèêëîïôöùûüœæ"


def syllabes(texte: str) -> int:
    """Estimation du nombre de syllabes prononcées en français (groupes de voyelles, e muet final retiré)."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from voix_clone import nombres_en_lettres
        texte = nombres_en_lettres(texte)
    except Exception:  # noqa: BLE001
        pass
    n = 0
    for mot in re.findall(r"[a-zàâäéèêëîïôöùûüœæç]+", texte.lower()):
        g = re.findall(rf"[{_VOY}]+", mot)
        k = len(g)
        if k > 1 and re.search(r"(e|es|ent)$", mot) and not re.search(r"(é|ée|ées|ment)$", mot):
            k -= 1
        n += max(1, k)
    return n


def rythme(w: np.ndarray, sr: int, texte: str | None) -> dict:
    a, b = bornes_parole(w, sr)
    w = w[a:b]
    duree = len(w) / sr
    db = trames_db(w, sr)
    silence = db < db.max() - 35
    pauses, cour = [], 0
    for s in silence:
        if s:
            cour += 1
        else:
            if cour >= 15:
                pauses.append(cour * 0.01)
            cour = 0
    out = {"duree": round(duree, 2), "pauses_nb": len(pauses), "pauses_part": round(sum(pauses) / max(duree, 1e-6), 3),
           "pause_max": round(max(pauses), 2) if pauses else 0.0}
    if texte:
        ns = syllabes(texte)
        out["debit_syl_s"] = round(ns / max(duree, 1e-6), 2)
        out["debit_articule_syl_s"] = round(ns / max(duree - sum(pauses), 1e-6), 2)
    parle = db[~silence]
    out["energie_dynamique_db"] = round(float(np.std(parle)), 2) if parle.size else None
    return out


# ---------------------------------------------------------------- 5. intelligibilité

def _unites(texte: str) -> list[str]:
    t = unicodedata.normalize("NFD", texte.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return [re.sub(r"(?<=\w\w\w)[sx]$", "", u) for u in re.findall(r"[a-z0-9]+", t)]


def _lettres(texte: str) -> str:
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from voix_clone import nombres_en_lettres
        return nombres_en_lettres(re.sub(r"(\d)\.(\d)", r"\1,\2", texte))
    except Exception:  # noqa: BLE001
        return texte


def taux_erreur_mots(reference: str, hypothese: str) -> float:
    """Distance d'édition mot à mot / nombre de mots de la référence (nombres écrits en lettres des deux côtés)."""
    r, h = _unites(_lettres(reference)), _unites(_lettres(hypothese))
    d = np.arange(len(h) + 1)
    for i in range(1, len(r) + 1):
        prec, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            cour = d[j]
            d[j] = min(d[j] + 1, d[j - 1] + 1, prec + (r[i - 1] != h[j - 1]))
            prec = cour
    return float(d[len(h)]) / max(1, len(r))


def transcrire(chemin, modele: str = "small") -> str:
    if ("wh", modele) not in _CACHE:
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        from faster_whisper import WhisperModel
        _CACHE[("wh", modele)] = WhisperModel(modele, device="cpu", compute_type="int8", cpu_threads=4)
    segs, _ = _CACHE[("wh", modele)].transcribe(str(chemin), language="fr", beam_size=5, vad_filter=False,
                                                condition_on_previous_text=False)
    return " ".join(s.text.strip() for s in segs)


# ---------------------------------------------------------------- 6. qualité

def qualite(chemin) -> dict:
    """Mesurée sur le fichier tel quel (à sa fréquence d'origine)."""
    w, sr = lire(chemin)
    a, b = bornes_parole(w, sr)
    db = trames_db(w, sr)
    bruit = float(np.percentile(db, 3))
    parole = float(np.percentile(db, 90))
    import scipy.signal as ss
    f, p = ss.welch(w[a:b], fs=sr, nperseg=4096)
    tot = p.sum() + 1e-20
    cum = np.cumsum(p) / tot
    haut = p[f >= 8000].sum() / tot
    return {"sr": sr, "snr_db": round(parole - bruit, 1), "bruit_db": round(bruit, 1),
            "aigus_8k_db": round(float(10 * np.log10(haut + 1e-12)), 1),
            "coupure_hz": int(f[min(len(f) - 1, np.searchsorted(cum, 0.999))])}


# ---------------------------------------------------------------- tout ensemble

def analyser(chemin) -> dict:
    """Analyse coûteuse d'un fichier (mise en cache par chemin) : onde 16 kHz, f0, empreinte."""
    cle = ("an", str(chemin), os.path.getmtime(chemin))
    if cle not in _CACHE:
        w, _ = lire(chemin, SR_ANALYSE)
        a, b = bornes_parole(w, SR_ANALYSE)
        w = w[a:b]
        _CACHE[cle] = {"w": w, "f0": courbe_f0(w), "emp": empreinte(w)}
    return _CACHE[cle]


def mesurer(chemin, vrai=None, texte: str | None = None, whisper: str | None = "small", emp_ref: np.ndarray | None = None) -> dict:
    """Toutes les mesures d'un fichier ; `vrai` = vraie prise de la même phrase ; `emp_ref` = empreinte
    moyenne du locuteur (pour la similarité « à la voix de Paolo en général »)."""
    an = analyser(chemin)
    m: dict = {}
    m.update(stats_f0(an["f0"]))
    w48, sr48 = lire(chemin)
    m.update(rythme(w48, sr48, texte))
    m.update(qualite(chemin))
    if emp_ref is not None:
        m["sim_locuteur_moy"] = round(similarite(an["emp"], emp_ref), 3)
    if vrai is not None:
        av = analyser(vrai)
        m["sim_locuteur"] = round(similarite(an["emp"], av["emp"]), 3)
        m.update(comparer_f0(an["w"], av["w"], an["f0"], av["f0"]))
        sv = stats_f0(av["f0"])
        wv, srv = lire(vrai)
        rv = rythme(wv, srv, texte)
        if m.get("f0_etendue_dt") is not None and sv.get("f0_etendue_dt"):
            m["f0_etendue_ratio"] = round(m["f0_etendue_dt"] / sv["f0_etendue_dt"], 2)
        if m.get("pente_finale") is not None and sv.get("pente_finale") is not None:
            m["pente_meme_sens"] = bool(np.sign(m["pente_finale"]) == np.sign(sv["pente_finale"]))
        m["duree_ratio"] = round(m["duree"] / max(rv["duree"], 1e-6), 3)
        if rv.get("energie_dynamique_db"):
            m["energie_ratio"] = round((m["energie_dynamique_db"] or 0) / rv["energie_dynamique_db"], 2)
    if whisper and texte:
        hyp = transcrire(chemin, whisper)
        m["transcription"] = hyp
        m["wer"] = round(taux_erreur_mots(texte, hyp), 3)
    return m


def note(m: dict) -> float:
    """Note de synthèse 0-100 (plus haut = plus proche de la vraie prise). Pondération arbitraire mais fixe :
    locuteur 35, intonation 35 (corrélation 20, écart 10, étendue 5), rythme 10, intelligibilité 15, énergie 5."""
    def borne(x, a, b):
        return float(np.clip((x - a) / (b - a), 0, 1))
    s = 35 * borne(m.get("sim_locuteur") or 0, 0.5, 0.95)
    s += 20 * borne(m.get("f0_correlation") or 0, 0.0, 0.9)
    s += 10 * (1 - borne(m.get("f0_ecart_dt") if m.get("f0_ecart_dt") is not None else 6, 0.5, 5))
    s += 5 * (1 - borne(abs(np.log2(m.get("f0_etendue_ratio") or 0.25)), 0, 1))
    s += 10 * (1 - borne(abs(np.log2(m.get("duree_ratio") or 2)), 0, 0.4))
    s += 15 * (1 - borne(m.get("wer") if m.get("wer") is not None else 0.0, 0, 0.3))
    s += 5 * (1 - borne(abs(np.log2(m.get("energie_ratio") or 0.5)), 0, 1))
    return round(s, 1)


COLONNES = [("sim_locuteur", "locuteur"), ("f0_correlation", "f0 corr."), ("f0_ecart_dt", "f0 écart dt"),
            ("f0_etendue_ratio", "étendue ×"), ("duree_ratio", "durée ×"), ("debit_syl_s", "syl/s"),
            ("energie_ratio", "énergie ×"), ("wer", "WER"), ("snr_db", "S/B dB"), ("aigus_8k_db", ">8 kHz dB"), ("note", "note")]


def tableau(essais: list[dict]) -> str:
    par: dict[str, list[dict]] = {}
    for e in essais:
        if e.get("mesures"):
            par.setdefault(e["methode"], []).append(e["mesures"])
    lignes = ["| méthode | n | " + " | ".join(t for _, t in COLONNES) + " |", "|---|---|" + "---|" * len(COLONNES)]
    def moy(ms, k):
        v = [m[k] for m in ms if m.get(k) is not None]
        return float(np.mean(v)) if v else None
    ordre = sorted(par, key=lambda k: -(moy(par[k], "note") or 0))
    for k in ordre:
        ms = par[k]
        vals = []
        for c, _ in COLONNES:
            v = moy(ms, c)
            vals.append("—" if v is None else (f"{v:.0%}" if c == "wer" else f"{v:.2f}" if abs(v) < 10 else f"{v:.1f}"))
        lignes.append(f"| {k} | {len(ms)} | " + " | ".join(vals) + " |")
    return "\n".join(lignes)


def main() -> None:
    ap = argparse.ArgumentParser(description="Mesures objectives des essais de voix (comparaison à la vraie prise).")
    ap.add_argument("essais", type=Path)
    ap.add_argument("--whisper", default="small", help="small, large-v3, ou « non »")
    ap.add_argument("--refaire", action="store_true", help="recalculer même si les mesures existent")
    ap.add_argument("--methode", help="ne mesurer que cette méthode")
    a = ap.parse_args()
    base = a.essais.parent
    d = json.loads(a.essais.read_text(encoding="utf-8"))
    ph = {p["id"]: p for p in d["phrases"]}
    wh = None if a.whisper == "non" else a.whisper
    for e in d["essais"]:
        if a.methode and e["methode"] != a.methode:
            continue
        if e.get("mesures") and not a.refaire:
            continue
        f = base / e["fichier"]
        if not f.exists():
            continue
        p = ph[e["id"]]
        vrai = base / p["vrai"]
        m = mesurer(f, vrai=None if e["methode"] == "vraie" else vrai, texte=p["texte"], whisper=wh)
        if e["methode"] != "vraie":
            m["note"] = note(m)
        e["mesures"] = m
        print(f"{e['methode']:28s} {e['id']:10s} loc {m.get('sim_locuteur')}  f0r {m.get('f0_correlation')}  "
              f"écart {m.get('f0_ecart_dt')}  durée× {m.get('duree_ratio')}  WER {m.get('wer')}  note {m.get('note')}", flush=True)
        a.essais.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print(tableau(d["essais"]))


if __name__ == "__main__":
    main()
