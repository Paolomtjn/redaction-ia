"""
La voix de Paolo dans le studio : mesures de qualité, rangement des prises, voix off d'une vidéo.

Ce module sert la page « Enregistrer ma voix » (docs/voix.html) par l'intermédiaire de outils/studio.py.

    Rangement (tout reste sur le Mac, hors du dépôt public) :
      ~/media-ia/voix/seances/<AAAA-MM-JJ>/<ton>_<id>.wav   une prise du corpus (48 kHz mono 24 bits)
      ~/media-ia/voix/seances/<date>/metadata.csv            fichier|texte|durée|type|bruit_dB|crête_dB
      ~/media-ia/voix/dataset/                               jeu de données commun (lignes AJOUTÉES, jamais réécrit)
      ~/media-ia/voix/voix-off/<video>/prises/sN.wav         prises brutes de la voix off d'une vidéo
      ~/media-ia/voix/imports/<id>/                          « J'ai déjà un enregistrement »
      motion/public/voix-vraie/<video>/sN.wav + segments.json   ce que lit le montage (--voix vraie)

    Variable d'environnement MACHINAL_VOIX_DIR : redirige TOUT le rangement (y compris voix-vraie/) vers un
    dossier d'essai ; le rendu vidéo n'est alors pas lancé. Sert aux tests.

En ligne de commande (lancé par le studio, avec le Python du venv voix quand il existe) :
    voix_studio.py voixoff <video>      nettoie les prises, les cale mot à mot (Whisper), écrit segments.json
    voix_studio.py monter <video>       voixoff, puis motion/outils/rendre.sh <video> --voix vraie
    voix_studio.py decouper <import>    découpe un long enregistrement avec video/voix_vraie.py, verse au jeu de données
    voix_studio.py reverser             rajoute au jeu de données commun les prises des séances qui n'y sont plus

Le serveur n'a besoin que de numpy (scipy s'il est là). Le calage mot à mot a besoin du venv voix (faster-whisper).
"""
from __future__ import annotations

import csv
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

import numpy as np

ICI = Path(__file__).resolve().parent
ROOT = ICI.parent
SR = 48000

EN_TEST = bool(os.environ.get("MACHINAL_VOIX_DIR"))
VOIX = Path(os.environ.get("MACHINAL_VOIX_DIR") or ROOT.parent / "voix").expanduser().resolve()
VOIX_VRAIE = (VOIX / "voix-vraie") if EN_TEST else (ROOT / "motion" / "public" / "voix-vraie")
VOIX_RECONSTRUITE = ROOT / "motion" / "public" / "voix"
VIDEOS = ROOT / "motion" / "videos"
CORPUS = ROOT / "docs" / "data" / "corpus-voix.json"
RENDUS = ROOT.parent / "travail" / "rendus-motion"
_PY_VOIX = ROOT.parent / "travail" / "venv-voix" / "bin" / "python"
PY_VOIX = str(_PY_VOIX) if _PY_VOIX.exists() else sys.executable

PRISE_MAX = 30 * 1024**2        # une phrase du corpus : 30 Mo (plus de 3 minutes en 24 bits)
SCENE_MAX = 200 * 1024**2       # une scène, ou toute la voix off d'une traite : 200 Mo (~23 minutes)
IMPORT_MAX = 2 * 1024**3        # un long enregistrement déjà fait : 2 Go
IMPORT_EXT = {".wav", ".aif", ".aiff", ".aifc", ".m4a", ".mp3", ".flac", ".caf"}
MOTS_PAR_S = 2.8                # débit de lecture visé

# Seuils des voyants (dBFS). Les mêmes valeurs sont dans docs/voix.js.
BRUIT_VERT, BRUIT_ORANGE = -55.0, -45.0
CRETE_BASSE, CRETE_HAUTE = -18.0, -6.0
SATURE = 0.99
SATURE_MIN = 3                  # en dessous de 3 échantillons, on ne refuse pas (un clic isolé)

# Colonnes du jeu de données commun (celles de video/voix_vraie.py ; si le fichier existe, c'est son en-tête qui fait foi).
COLONNES_DATASET = ["fichier", "texte", "duree", "type", "marques", "video", "para", "f0_mediane", "f0_ecart_demitons", "rms_db",
                    "mots_par_s", "syllabes_par_s", "part_pauses", "raccord", "verifie", "mots_hors_texte"]
COLONNES_SEANCE = ["fichier", "texte", "durée", "type", "bruit_dB", "crête_dB"]
TYPES_DATASET = {"accroche", "explication", "chiffre", "question", "chute", "libre"}


def dire(*a) -> None:
    print(*a, flush=True)


# ================================================================ chemins sûrs

def nom_sur(nom: str, longueur: int = 60) -> str:
    """Un nom de fichier sans accent, sans espace, sans point ni barre : jamais un chemin."""
    base = unicodedata.normalize("NFKD", str(nom or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")[:longueur]


def confiner(base: Path, *morceaux: str) -> Path:
    """Chemin sous « base », ou ValueError : aucune remontée (« ../ »), aucun chemin absolu, aucun lien qui sort."""
    base = Path(base).resolve()
    for m in morceaux:
        m = str(m)
        if not m or m in (".", "..") or "/" in m or "\\" in m or "\x00" in m or m.startswith("~"):
            raise ValueError("chemin refusé")
    dest = base.joinpath(*map(str, morceaux)).resolve()
    if dest != base and base not in dest.parents:
        raise ValueError("chemin refusé")
    return dest


def id_video(video: str) -> str:
    """Identifiant d'une vidéo du moteur : il doit exister dans motion/videos/ (rien d'autre n'est accepté)."""
    video = str(video or "")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,80}", video) or not (VIDEOS / f"{video}.narration.json").is_file():
        raise ValueError("vidéo inconnue")
    return video


def id_scene(scene: str) -> str:
    scene = str(scene or "")
    if scene != "tout" and not re.fullmatch(r"s[0-9]{1,2}", scene):
        raise ValueError("scène inconnue")
    return scene


# ================================================================ WAV (lecture et écriture, sans dépendance)

def lire_wav(octets: bytes) -> tuple[np.ndarray, int]:
    """WAV PCM 16/24/32 bits ou flottant 32 bits → (signal mono float32 entre -1 et 1, fréquence)."""
    if len(octets) < 44 or octets[:4] != b"RIFF" or octets[8:12] != b"WAVE":
        raise ValueError("ce n'est pas un fichier WAV")
    pos, fmt, data = 12, None, None
    while pos + 8 <= len(octets):
        ident, taille = octets[pos:pos + 4], struct.unpack("<I", octets[pos + 4:pos + 8])[0]
        corps = octets[pos + 8:pos + 8 + taille]
        if ident == b"fmt ":
            fmt = corps
        elif ident == b"data":
            data = corps
            break
        pos += 8 + taille + (taille & 1)
    if fmt is None or data is None or len(fmt) < 16:
        raise ValueError("WAV incomplet")
    code, canaux, sr, _, _, bits = struct.unpack("<HHIIHH", fmt[:16])
    if code == 0xFFFE and len(fmt) >= 26:
        code = struct.unpack("<H", fmt[24:26])[0]
    if canaux < 1 or canaux > 8 or not 8000 <= sr <= 192000:
        raise ValueError("format WAV inattendu")
    if code == 3 and bits == 32:
        x = np.frombuffer(data[:len(data) // 4 * 4], dtype="<f4").astype(np.float32)
    elif code == 1 and bits == 16:
        x = np.frombuffer(data[:len(data) // 2 * 2], dtype="<i2").astype(np.float32) / 32768.0
    elif code == 1 and bits == 24:
        b = np.frombuffer(data[:len(data) // 3 * 3], dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        v = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
        x = (np.where(v >= 1 << 23, v - (1 << 24), v)).astype(np.float32) / 8388608.0
    elif code == 1 and bits == 32:
        x = np.frombuffer(data[:len(data) // 4 * 4], dtype="<i4").astype(np.float32) / 2147483648.0
    else:
        raise ValueError("format WAV non pris en charge (il faut du PCM 16 ou 24 bits)")
    if canaux > 1:
        x = x[:len(x) // canaux * canaux].reshape(-1, canaux).mean(axis=1)
    return np.ascontiguousarray(x, dtype=np.float32), int(sr)


def octets_wav(x: np.ndarray, sr: int = SR, bits: int = 24) -> bytes:
    x = np.clip(np.asarray(x, dtype=np.float64), -1.0, 1.0)
    if bits == 24:
        v = np.round(x * 8388607.0).astype("<i4")
        pcm = v.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    else:
        bits = 16
        pcm = np.round(x * 32767.0).astype("<i2").tobytes()
    oct_ech = bits // 8
    entete = b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, sr, sr * oct_ech, oct_ech, bits)
    return entete + b"data" + struct.pack("<I", len(pcm)) + pcm


def ecrire_wav(chemin: Path, x: np.ndarray, sr: int = SR, bits: int = 24) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    tmp = chemin.with_name("." + chemin.name + ".part")
    tmp.write_bytes(octets_wav(x, sr, bits))
    tmp.replace(chemin)


def reechantillonner(x: np.ndarray, sr: int, cible: int) -> np.ndarray:
    if sr == cible:
        return x
    from math import gcd
    from scipy import signal   # présent dans les deux venv
    g = gcd(sr, cible)
    return signal.resample_poly(x, cible // g, sr // g).astype(np.float32)


# ================================================================ mesures de qualité

def db(v: float) -> float:
    return float(20 * np.log10(max(float(v), 1e-7)))


def mesurer(x: np.ndarray, sr: int = SR) -> dict:
    """Mesures d'une prise : crête, saturation, bruit de fond, niveau de la parole, limites de la parole, résonance.

    Fenêtres de 20 ms. Le bruit de fond est le niveau des fenêtres les plus calmes (les blancs avant et après la
    phrase) ; la parole, ce qui dépasse nettement ce bruit."""
    x = np.asarray(x, dtype=np.float32)
    n = int(sr * 0.02)
    duree = len(x) / sr
    vide = {"duree": round(duree, 3), "crete_db": -120.0, "satures": 0, "bruit_db": -120.0, "parole_db": None, "snr_db": None,
            "debut": None, "fin": None, "duree_parole": 0.0, "resonance_ms": None}
    if len(x) < n * 5:
        return vide
    crete = float(np.max(np.abs(x)))
    satures = int(np.sum(np.abs(x) >= SATURE))
    f = x[:len(x) // n * n].reshape(-1, n).astype(np.float64)
    p = np.mean(f * f, axis=1) + 1e-14
    niv = 10 * np.log10(p)
    calmes = np.sort(p)[:max(5, len(p) // 10)]
    bruit = float(10 * np.log10(np.mean(calmes)))
    seuil = min(max(bruit + 12.0, -52.0), -22.0)
    haut = niv > seuil
    # parole = au moins 3 fenêtres de suite (60 ms) au-dessus du seuil : un clic de souris n'est pas une voix
    suite = haut[:-2] & haut[1:-1] & haut[2:] if len(haut) >= 3 else np.zeros(0, dtype=bool)
    idx = np.flatnonzero(suite)
    m = dict(vide, crete_db=round(db(crete), 1), satures=satures, bruit_db=round(max(bruit, -120.0), 1))
    if len(idx) == 0:
        return m
    a, b = int(idx[0]), int(idx[-1]) + 3
    parole = float(10 * np.log10(np.mean(p[a:b][haut[a:b]])))
    m.update(debut=round(a * 0.02, 3), fin=round(b * 0.02, 3), duree_parole=round((b - a) * 0.02, 3),
             parole_db=round(parole, 1), snr_db=round(parole - bruit, 1))
    # Résonance : temps que met le son à retomber de 30 dB après la dernière syllabe forte (indicatif).
    if bruit < parole - 34 and len(niv) - b >= 5:
        fortes = np.flatnonzero(niv[:b] > parole - 6)
        if len(fortes):
            k0 = int(fortes[-1])
            bas = np.flatnonzero(niv[k0:] < parole - 30)
            if len(bas):
                m["resonance_ms"] = int(bas[0] * 20)
    return m


def nb_mots(texte: str) -> int:
    return len(re.findall(r"\w+(?:['’-]\w+)*", texte or ""))


def verdict(m: dict, texte: str | None = None) -> dict:
    """Mesures → verdict lisible. niveau : « ok », « attention » (gardée, avec un conseil) ou « refus » (à refaire)."""
    voyants = {"bruit": "vert", "volume": "vert", "saturation": "vert"}
    conseils: list[str] = []
    refus = None
    if m["satures"] >= SATURE_MIN:   # la saturation passe avant « rien entendu » : un signal écrasé n'est pas du silence
        voyants["saturation"] = "rouge"
        refus = "Ça sature : recule-toi d'une main ou baisse la molette du micro, puis refais la prise."
    elif m.get("parole_db") is None:
        refus = "Je n'ai rien entendu : vérifie que le bon micro est choisi, puis refais la prise."
    if m.get("parole_db") is None:
        voyants["volume"] = "rouge"
    if m["bruit_db"] >= BRUIT_ORANGE:
        voyants["bruit"] = "rouge"
        conseils.append("beaucoup de bruit de fond : éloigne l'ordinateur, ferme la fenêtre")
    elif m["bruit_db"] >= BRUIT_VERT:
        voyants["bruit"] = "orange"
        conseils.append("un peu de bruit de fond : éloigne l'ordinateur, ferme la fenêtre")
    if not refus:
        if m["crete_db"] < CRETE_BASSE:
            voyants["volume"] = "orange"
            conseils.append("voix trop faible : rapproche-toi du micro")
        elif m["crete_db"] > CRETE_HAUTE:
            voyants["volume"] = "orange"
            conseils.append("voix un peu forte : recule-toi légèrement")
        if m.get("snr_db") is not None and m["snr_db"] < 25 and voyants["bruit"] == "vert" and voyants["volume"] == "vert":
            conseils.append("la voix ressort peu du fond : rapproche-toi du micro")
        if texte:
            attendu = nb_mots(texte) / MOTS_PAR_S
            dp = m["duree_parole"]
            if dp < 0.45 * attendu - 0.15:
                conseils.append("prise très courte : la phrase est peut-être coupée, refais-la au besoin")
            elif dp > 2.2 * attendu + 2.0:
                conseils.append("prise très longue : si tu as buté, refais-la")
        if m.get("resonance_ms") is not None and m["resonance_ms"] > 450:
            conseils.append("la pièce résonne : rapproche-toi du micro, ajoute du tissu autour (couette, rideaux)")
    if refus:
        return {"niveau": "refus", "message": refus, "voyants": voyants}
    if conseils:
        txt = " ; ".join(conseils)
        return {"niveau": "attention", "message": "Gardée, mais " + txt + ".", "voyants": voyants}
    return {"niveau": "ok", "message": "Bonne prise : voix nette, niveau correct, pièce calme.", "voyants": voyants}


def decouper_parole(x: np.ndarray, m: dict, sr: int = SR, avant: float = 0.15, apres: float = 0.25) -> np.ndarray:
    """Garde la parole avec un peu d'air autour (les blancs en trop sont retirés)."""
    if m.get("debut") is None:
        return x
    a = max(0, int((m["debut"] - avant) * sr))
    b = min(len(x), int((m["fin"] + apres) * sr))
    return x[a:b]


# ================================================================ corpus et fichiers csv

def lire_corpus() -> dict:
    return json.loads(CORPUS.read_text(encoding="utf-8"))


def _lire_csv(f: Path) -> list[dict]:
    if not f.is_file():
        return []
    with open(f, encoding="utf-8", newline="") as h:
        lignes = list(csv.reader(h, delimiter="|", quoting=csv.QUOTE_NONE, escapechar="\\"))
    if not lignes:
        return []
    tete = lignes[0]
    return [dict(zip(tete, l)) for l in lignes[1:] if l]


def _ajouter_csv(f: Path, colonnes: list[str], ligne: dict) -> None:
    """Ajoute UNE ligne en fin de fichier (l'en-tête existant fait foi) ; ne réécrit jamais ce qui est déjà là."""
    f.parent.mkdir(parents=True, exist_ok=True)
    nouveau = not f.is_file() or f.stat().st_size == 0
    if not nouveau:
        with open(f, encoding="utf-8", newline="") as h:
            colonnes = next(csv.reader(h, delimiter="|", quoting=csv.QUOTE_NONE, escapechar="\\"), colonnes)
        with open(f, "rb") as h:   # une fin de fichier sans retour à la ligne collerait deux lignes
            h.seek(-1, 2)
            besoin_retour = h.read(1) not in (b"\n", b"\r")
    with open(f, "a", encoding="utf-8", newline="") as h:
        w = csv.writer(h, delimiter="|", quoting=csv.QUOTE_NONE, escapechar="\\", lineterminator="\n")
        if nouveau:
            w.writerow(colonnes)
        elif besoin_retour:
            h.write("\n")
        w.writerow([str(ligne.get(c, "")).replace("|", "/").replace("\n", " ") for c in colonnes])


def _duree(l: dict) -> float:
    try:
        return float(l.get("duree") or l.get("durée") or 0)
    except ValueError:
        return 0.0


# ================================================================ mode A : une prise du corpus

def ajouter_au_dataset(x: np.ndarray, nom: str, ligne: dict) -> bool:
    """Verse un extrait au jeu de données commun (48 kHz et 24 kHz, 16 bits). → False s'il y est déjà (ligne non doublée)."""
    dataset = confiner(VOIX, "dataset")
    ecrire_wav(confiner(dataset, "wav", f"{nom}.wav"), x, SR, 16)
    try:
        ecrire_wav(confiner(dataset, "wav24", f"{nom}.wav"), reechantillonner(x, SR, 24000), 24000, 16)
    except ImportError:
        pass
    meta = dataset / "metadata.csv"
    fichier = f"wav/{nom}.wav"
    if any(l.get("fichier") == fichier for l in _lire_csv(meta)):
        return False
    _ajouter_csv(meta, COLONNES_DATASET, dict(ligne, fichier=fichier))
    return True


def _ligne_dataset(texte: str, ton: str, duree: float, m: dict, origine: str, ident: str) -> dict:
    return {"texte": texte, "duree": f"{duree:.2f}", "type": ton if ton in TYPES_DATASET else "explication",
            "marques": "" if ton in TYPES_DATASET else ton, "video": origine, "para": ident,
            "rms_db": m.get("parole_db") if m.get("parole_db") is not None else "",
            "mots_par_s": round(nb_mots(texte) / max(0.3, m.get("duree_parole") or duree), 2), "raccord": 0, "verifie": 0}


def ranger_prise(octets: bytes, ident: str, essai: bool = False, date: str | None = None) -> dict:
    """Reçoit le WAV d'une phrase du corpus : refait les mesures, et si la prise est bonne, la découpe et la range.

    « ident » doit être un identifiant du corpus (le texte et le ton viennent du corpus, pas de la requête).
    essai=True : mesures seulement, rien n'est écrit."""
    if len(octets) > PRISE_MAX:
        raise ValueError("prise trop longue")
    x, sr = lire_wav(octets)
    x = reechantillonner(x, sr, SR)
    m = mesurer(x)
    if essai:
        return {"ok": True, "mesures": m, "verdict": verdict(m), "range": False}
    t = next((t for t in lire_corpus()["textes"] if t["id"] == ident), None)
    if t is None:
        raise ValueError("texte inconnu")
    v = verdict(m, t["texte"])
    if v["niveau"] == "refus":
        return {"ok": False, "mesures": m, "verdict": v, "range": False}
    clip = decouper_parole(x, m)
    duree = len(clip) / SR
    date = date or time.strftime("%Y-%m-%d")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        raise ValueError("date invalide")
    seance = confiner(VOIX, "seances", date)
    nom = f"{nom_sur(t['ton'])}_{nom_sur(t['id'])}.wav"
    ecrire_wav(confiner(seance, nom), clip, SR, 24)
    # metadata.csv de la séance : c'est notre fichier, une phrase refaite remplace sa ligne
    meta = seance / "metadata.csv"
    lignes = [l for l in _lire_csv(meta) if l.get("fichier") != nom]
    lignes.append({"fichier": nom, "texte": t["texte"], "durée": f"{duree:.2f}", "type": t["ton"],
                   "bruit_dB": f"{m['bruit_db']:.1f}", "crête_dB": f"{m['crete_db']:.1f}"})
    tmp = meta.with_name(".metadata.csv.part")
    with open(tmp, "w", encoding="utf-8", newline="") as h:
        w = csv.writer(h, delimiter="|", quoting=csv.QUOTE_NONE, escapechar="\\", lineterminator="\n")
        w.writerow(COLONNES_SEANCE)
        for l in lignes:
            w.writerow([str(l.get(c, "")).replace("|", "/") for c in COLONNES_SEANCE])
    tmp.replace(meta)
    ajouter_au_dataset(clip, f"seance-{date}_{nom[:-4]}", _ligne_dataset(t["texte"], t["ton"], duree, m, f"seance-{date}", t["id"]))
    return {"ok": True, "mesures": m, "verdict": v, "range": True, "duree": round(duree, 2),
            "fichier": f"voix/seances/{date}/{nom}"}


def reverser() -> int:
    """Rajoute au jeu de données commun les prises des séances qui n'y figurent pas (après une reconstruction du jeu)."""
    n = 0
    racine = VOIX / "seances"
    for seance in sorted(racine.iterdir()) if racine.is_dir() else []:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", seance.name):
            continue
        for l in _lire_csv(seance / "metadata.csv"):
            f = seance / Path(l.get("fichier", "")).name
            if not f.is_file():
                continue
            x, sr = lire_wav(f.read_bytes())
            ident = f.stem.split("_", 1)[-1]
            m = mesurer(x)
            n += ajouter_au_dataset(x, f"seance-{seance.name}_{f.stem}",
                                    _ligne_dataset(l.get("texte", ""), l.get("type", ""), len(x) / sr, m, f"seance-{seance.name}", ident))
    return n


# ================================================================ mode B : la voix off d'une vidéo

def narration(video: str) -> list[dict]:
    return json.loads((VIDEOS / f"{id_video(video)}.narration.json").read_text(encoding="utf-8"))


def dossier_prises(video: str) -> Path:
    return confiner(VOIX, "voix-off", id_video(video), "prises")


def ranger_scene(octets: bytes, video: str, scene: str) -> dict:
    """Reçoit la prise brute d'une scène (ou « tout » : toute la voix off d'une traite). Rangée telle quelle."""
    if len(octets) > SCENE_MAX:
        raise ValueError("prise trop longue")
    video, scene = id_video(video), id_scene(scene)
    scenes = narration(video)
    texte = " ".join(s["texte"] for s in scenes) if scene == "tout" else next((s["texte"] for s in scenes if s["id"] == scene), None)
    if texte is None:
        raise ValueError("scène inconnue")
    x, sr = lire_wav(octets)
    x = reechantillonner(x, sr, SR)
    m = mesurer(x)
    v = verdict(m, texte)
    if v["niveau"] == "refus":
        return {"ok": False, "mesures": m, "verdict": v, "range": False}
    ecrire_wav(confiner(dossier_prises(video), f"{scene}.wav"), x, SR, 24)
    return {"ok": True, "mesures": m, "verdict": v, "range": True, "duree": m["duree_parole"],
            "fichier": f"voix/voix-off/{video}/prises/{scene}.wav"}


def prises_de(video: str) -> dict:
    """Ce qui est déjà enregistré pour une vidéo : {"scenes": ["s1", …], "tout": bool, "mode": "scenes" | "traite" | None}."""
    d = VOIX / "voix-off" / video / "prises"
    fichiers = {f.stem: f.stat().st_mtime for f in d.glob("*.wav")} if d.is_dir() else {}
    scenes = sorted((k for k in fichiers if k != "tout"), key=lambda k: int(k[1:]))
    tout = "tout" in fichiers
    mode = None
    if tout and (not scenes or fichiers["tout"] > max(fichiers[k] for k in scenes)):
        mode = "traite"
    elif scenes:
        mode = "scenes"
    return {"scenes": scenes, "tout": tout, "mode": mode}


def nettoyer(x: np.ndarray) -> tuple[np.ndarray, dict]:
    """Nettoyage sobre d'une prise : passe-haut 70 Hz, blancs coupés (80 ms de marge), fondus, -18 LUFS, crête ≤ -1,5 dB."""
    from scipy import signal
    sos = signal.butter(2, 70.0 / (SR / 2), "highpass", output="sos")
    x = signal.sosfiltfilt(sos, x).astype(np.float32)
    m = mesurer(x)
    x = decouper_parole(x, m, avant=0.08, apres=0.08)
    n_in, n_out = int(0.012 * SR), int(0.03 * SR)
    if len(x) > n_in + n_out:
        x = x.copy()
        x[:n_in] *= np.linspace(0, 1, n_in, dtype=np.float32)
        x[-n_out:] *= np.linspace(1, 0, n_out, dtype=np.float32)
    try:
        import pyloudnorm
        lufs = float(pyloudnorm.Meter(SR).integrated_loudness(x.astype(np.float64))) if len(x) > SR * 0.5 else float("-inf")
    except Exception:  # noqa: BLE001
        lufs = float("-inf")
    if not np.isfinite(lufs):   # prise trop courte pour la mesure normalisée : niveau moyen de la parole
        lufs = (mesurer(x).get("parole_db") or -30.0) - 1.0
    gain = 10 ** ((-18.0 - lufs) / 20)
    x = x * gain
    crete = float(np.max(np.abs(x))) if len(x) else 0.0
    plafond = 10 ** (-1.5 / 20)
    if crete > plafond:   # limiteur doux : seules les crêtes sont arrondies
        x = np.where(np.abs(x) > 0.6, np.sign(x) * (0.6 + (plafond - 0.6) * np.tanh((np.abs(x) - 0.6) / (plafond - 0.6))), x)
    return x.astype(np.float32), {"lufs_avant": round(lufs, 1), "gain_db": round(db(gain), 1), "duree": round(len(x) / SR, 3)}


def aligner_scene(wav: Path, texte: str, duree: float) -> tuple[list[dict], float | None, str]:
    """Horodatage mot à mot d'une scène → (mots [{"mot", "debut", "fin"}], fidélité 0-1, transcription).

    POINT D'ACCROCHE UNIQUE avec video/voix_vraie.py : on réutilise sa transcription Whisper et sa fonction de calage
    (`transcrire`, `mots_whisper`, `mots_affiches`, `horodater`). Si cet outil change, c'est ici qu'on s'adapte.
    Sans lui (ou sans Whisper), les mots sont répartis au prorata de leur longueur : le montage marche, moins précis."""
    try:
        sys.path.insert(0, str(ROOT / "video"))
        import voix_vraie as vv
        wh = vv.mots_whisper(vv.transcrire(wav, vad=False))
        affiches = vv.mots_affiches(texte)
        mots, fidelite, _ = vv.horodater(affiches, wh, duree)
        return mots, float(fidelite), " ".join(w["mot"] for w in wh)
    except Exception as e:  # noqa: BLE001
        dire(f"  ! calage mot à mot indisponible ({type(e).__name__} : {e}) → mots répartis régulièrement")
        mots_txt = texte.split()
        poids = [max(1, len(re.sub(r"\W", "", w))) + (4 if re.search(r"[.!?…:]$", w) else 0) for w in mots_txt]
        tot, t, out = sum(poids) or 1, 0.05, []
        for w, p in zip(mots_txt, poids):
            d = (duree - 0.1) * p / tot
            out.append({"mot": w, "debut": round(t, 3), "fin": round(t + d * (0.75 if p > len(w) else 1), 3)})
            t += d
        return out, None, ""


def _archiver(dossier: Path, video: str) -> None:
    """Avant de remplacer la voix off d'une vidéo, l'ancienne est mise de côté dans ~/media-ia/voix/voix-off/<video>/."""
    if dossier.is_dir() and any(dossier.iterdir()):
        dest = confiner(VOIX, "voix-off", video, "avant-" + time.strftime("%Y-%m-%d_%Hh%Mm%S"))
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(dossier), str(dest))
        dire(f"• ancienne voix off mise de côté : {dest}")


def _verifier_hors_depot(dossier: Path) -> None:
    """Garde-fou : dans le dépôt public, on n'écrit de la voix que dans un dossier ignoré par git."""
    d = dossier.resolve()
    if ROOT.resolve() in d.parents:
        r = subprocess.run(["git", "check-ignore", "-q", str(d / "x.wav")], cwd=ROOT)
        if r.returncode != 0:
            raise SystemExit(f"Refus : {d} est dans le dépôt public et n'est pas ignoré par git.")


def voixoff(video: str, complet: bool = False) -> Path:
    """Prises brutes → motion/public/voix-vraie/<video>/sN.wav + segments.json (format du moteur)."""
    video = id_video(video)
    scenes = narration(video)
    p = prises_de(video)
    dest = confiner(VOIX_VRAIE, video)
    _verifier_hors_depot(dest)
    if p["mode"] is None:
        raise SystemExit("Aucune prise enregistrée pour cette vidéo.")
    if p["mode"] == "traite":
        return _voixoff_traite(video, scenes, dest)
    manquantes = [s["id"] for s in scenes if s["id"] not in p["scenes"]]
    if manquantes and complet:
        raise SystemExit("Il manque des scènes : " + ", ".join(manquantes) + ". Enregistre-les, puis relance.")
    if manquantes:
        dire("• scènes pas encore enregistrées (laissées de côté) : " + ", ".join(manquantes))
    _archiver(dest, video)
    dest.mkdir(parents=True, exist_ok=True)
    segs = []
    for s in scenes:
        if s["id"] in manquantes:
            continue
        x, sr = lire_wav((dossier_prises(video) / f"{s['id']}.wav").read_bytes())
        x, info = nettoyer(reechantillonner(x, sr, SR))
        f = dest / f"{s['id']}.wav"
        ecrire_wav(f, x, SR, 16)
        mots, fid, trans = aligner_scene(f, s["texte"], info["duree"])
        seg = {"id": s["id"], "fichier": f.name, "duree": info["duree"], "mots": mots, "texte": s["texte"],
               "mots_par_seconde": round(len(mots) / max(0.3, info["duree"]), 2), "transcription": trans, "source": "prompteur"}
        if fid is not None:
            seg["fidelite"] = round(fid, 3)
        segs.append(seg)
        alerte = "" if fid is None or fid >= 0.9 else "   <-- le texte dit s'écarte du texte prévu : réécoute"
        dire(f"  {s['id']} : {info['duree']:5.1f} s, gain {info['gain_db']:+.1f} dB" + (f", fidélité {fid:.2f}" if fid is not None else "") + alerte)
    (dest / "segments.json").write_text(json.dumps(segs, ensure_ascii=False, indent=1), encoding="utf-8")
    dire(f"• voix off prête : {dest}/segments.json ({len(segs)} scènes, {sum(s['duree'] for s in segs):.1f} s)")
    return dest


def _voixoff_traite(video: str, scenes: list[dict], dest: Path) -> Path:
    """Toute la voix off d'une traite : c'est video/voix_vraie.py qui retrouve les scènes et coupe les ratés."""
    base = confiner(VOIX, "voix-off", video)
    travail = base / "travail"
    shutil.rmtree(travail, ignore_errors=True)   # notre dossier : la transcription d'une ancienne prise ne doit pas resservir
    travail.mkdir(parents=True)
    texte = travail / "texte.md"
    texte.write_text(f"## {video}\n\n" + "\n\n".join(s["texte"] for s in scenes) + "\n", encoding="utf-8")
    _archiver(dest, video)
    cmd = [PY_VOIX, str(ROOT / "video" / "voix_vraie.py"), str(base / "prises" / "tout.wav"), str(texte), "--ids", video,
           "--travail", str(travail), "--voix-off", str(dest.parent), "--dataset", str(travail / "dataset"),
           "--references", str(travail / "references"), "--etapes", "transcrire,aligner,monter,verifier"]
    dire("• découpage de la prise d'une traite (video/voix_vraie.py)…")
    if subprocess.run(cmd, cwd=ROOT).returncode != 0 or not (dest / "segments.json").is_file():
        raise SystemExit("Le découpage a échoué : regarde le journal ci-dessus, ou enregistre scène par scène.")
    return dest


def monter(video: str) -> None:
    video = id_video(video)
    voixoff(video, complet=True)
    if EN_TEST:
        dire("• mode essai (MACHINAL_VOIX_DIR) : le rendu vidéo n'est pas lancé.")
        return
    dire("• montage de la vidéo avec ta vraie voix (quelques minutes)…")
    env = dict(os.environ, CONCURRENCE=os.environ.get("CONCURRENCE", "2"))
    r = subprocess.run(["bash", str(ROOT / "motion" / "outils" / "rendre.sh"), video, "--voix", "vraie"], cwd=ROOT, env=env)
    if r.returncode != 0:
        raise SystemExit("Le montage a échoué.")
    dire(f"• vidéo : ~/media-ia/travail/rendus-motion/{video}-vraie.mp4")


# ================================================================ « J'ai déjà un enregistrement »

def recevoir_import(flux, taille: int, nom: str, ext: str) -> str:
    """Écrit un long enregistrement dans ~/media-ia/voix/imports/<id>/ et renvoie l'identifiant de l'import."""
    if taille <= 0:
        raise ValueError("fichier vide")
    if taille > IMPORT_MAX:
        raise ValueError("fichier trop gros (2 Go maximum)")
    ext = ext.lower() if ext.startswith(".") else "." + ext.lower()
    if ext not in IMPORT_EXT:
        raise ValueError("format non pris en charge (wav, aiff, m4a, mp3, flac)")
    ident = time.strftime("%Y-%m-%d_%Hh%Mm%S") + "-" + (nom_sur(Path(nom or "").stem, 40) or "enregistrement")
    dossier = confiner(VOIX, "imports", ident)
    dossier.mkdir(parents=True, exist_ok=False)
    dest = dossier / f"enregistrement{ext}"
    tmp = dossier / ".enregistrement.part"
    reste = taille
    try:
        with open(tmp, "wb") as f:
            while reste > 0:
                bloc = flux.read(min(reste, 1 << 20))
                if not bloc:
                    raise ValueError("envoi interrompu")
                f.write(bloc)
                reste -= len(bloc)
        tmp.rename(dest)
    except BaseException:
        shutil.rmtree(dossier, ignore_errors=True)
        raise
    return ident


def dossier_import(ident: str) -> Path:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}_\d{2}h\d{2}m\d{2}-[a-z0-9-]{1,40}", str(ident or "")):
        raise ValueError("import inconnu")
    d = confiner(VOIX, "imports", ident)
    if not d.is_dir():
        raise ValueError("import inconnu")
    return d


def preparer_import(ident: str, texte: str) -> None:
    """Range le texte lu à côté de l'enregistrement (un titre « ## … » est ajouté s'il n'y en a pas)."""
    d = dossier_import(ident)
    texte = (texte or "").replace("\r\n", "\n").strip()
    if len(texte) < 20:
        raise ValueError("colle le texte que tu as lu (au moins une phrase)")
    if len(texte) > 400_000:
        raise ValueError("texte trop long")
    if not re.search(r"^## ", texte, flags=re.M):
        texte = "## lecture\n\n" + texte
    (d / "texte.md").write_text(texte + "\n", encoding="utf-8")


def decouper(ident: str) -> None:
    """Découpe un long enregistrement (video/voix_vraie.py, tout reste dans le dossier de l'import), puis verse
    ses extraits au jeu de données commun."""
    d = dossier_import(ident)
    audio = next((f for f in d.iterdir() if f.stem == "enregistrement" and f.suffix.lower() in IMPORT_EXT), None)
    if audio is None or not (d / "texte.md").is_file():
        raise SystemExit("Import incomplet (il faut l'enregistrement et le texte lu).")
    cmd = [PY_VOIX, str(ROOT / "video" / "voix_vraie.py"), str(audio), str(d / "texte.md"), "--travail", str(d / "lecture"),
           "--voix-off", str(d / "voix-off"), "--dataset", str(d / "dataset"), "--references", str(d / "references")]
    dire(f"• découpage de {audio.name} (Whisper : compte à peu près la durée de l'enregistrement)…")
    if subprocess.run(cmd, cwd=ROOT).returncode != 0:
        raise SystemExit("Le découpage a échoué : regarde le journal ci-dessus.")
    lignes = _lire_csv(d / "dataset" / "metadata.csv")
    n, total = 0, 0.0
    for l in lignes:
        src = d / "dataset" / l.get("fichier", "")
        if not src.is_file() or (d / "dataset").resolve() not in src.resolve().parents:
            continue
        x, sr = lire_wav(src.read_bytes())
        nom = f"import-{ident[:10]}-{nom_sur(ident[20:], 20)}_{nom_sur(src.stem, 50)}"
        n += ajouter_au_dataset(reechantillonner(x, sr, SR), nom, l)
        total += _duree(l)
    dire(f"• {n} extraits versés au jeu de données commun ({total / 60:.1f} min) : ~/media-ia/voix/dataset/")


# ================================================================ état (pour la page)

def etat() -> dict:
    """Où j'en suis : minutes de voix disponibles par ton, séances, vidéos et leurs voix."""
    par_type: dict[str, float] = {}
    sources = {"lectures": 0.0, "seances": 0.0}
    for l in _lire_csv(VOIX / "dataset" / "metadata.csv"):
        if l.get("fichier", "").startswith("wav/seance-"):
            continue   # compté plus bas, depuis les séances elles-mêmes (qui font foi)
        t = l.get("type") or "libre"
        par_type[t] = par_type.get(t, 0.0) + _duree(l)
        sources["lectures"] += _duree(l)
    seances, faites = [], set()
    racine = VOIX / "seances"
    for d in sorted(racine.iterdir()) if racine.is_dir() else []:
        if not d.is_dir() or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d.name):
            continue
        lignes = [l for l in _lire_csv(d / "metadata.csv") if (d / Path(l.get("fichier", "")).name).is_file()]
        for l in lignes:
            t = l.get("type") or "libre"
            par_type[t] = par_type.get(t, 0.0) + _duree(l)
            faites.add(Path(l["fichier"]).stem.split("_", 1)[-1])
        tot = sum(_duree(l) for l in lignes)
        sources["seances"] += tot
        seances.append({"date": d.name, "prises": len(lignes), "duree": round(tot, 1)})
    sujets = []
    for f in sorted(VIDEOS.glob("*.narration.json")):
        vid = f.name[:-len(".narration.json")]
        try:
            scenes = [{"id": s["id"], "texte": s["texte"]} for s in json.loads(f.read_text(encoding="utf-8"))]
        except Exception:  # noqa: BLE001
            continue
        titre = vid.replace("-", " ")
        fs = ROOT / "sujets" / vid / "sujet.json"
        if fs.is_file():
            try:
                titre = json.loads(fs.read_text(encoding="utf-8")).get("titre") or titre
            except Exception:  # noqa: BLE001
                pass
        sujets.append({"id": vid, "titre": titre, "scenes": scenes, "prises": prises_de(vid),
                       "vraie": (VOIX_VRAIE / vid / "segments.json").is_file(),
                       "reconstruite": (VOIX_RECONSTRUITE / vid / "segments.json").is_file(),
                       "video": (RENDUS / f"{vid}-vraie.mp4").is_file() and not EN_TEST})
    total = sum(par_type.values())
    return {"studio": True, "essai": EN_TEST, "dossier": "~/media-ia/voix/" if not EN_TEST else str(VOIX),
            "total": round(total, 1), "par_type": {k: round(v, 1) for k, v in sorted(par_type.items())},
            "sources": {k: round(v, 1) for k, v in sources.items()}, "seances": seances, "faites": sorted(faites), "sujets": sujets}


# ================================================================ ligne de commande

def main() -> None:
    if len(sys.argv) == 3 and sys.argv[1] == "voixoff":
        voixoff(sys.argv[2])
    elif len(sys.argv) == 3 and sys.argv[1] == "monter":
        monter(sys.argv[2])
    elif len(sys.argv) == 3 and sys.argv[1] == "decouper":
        decouper(sys.argv[2])
    elif len(sys.argv) == 2 and sys.argv[1] == "reverser":
        dire(f"{reverser()} prises rajoutées au jeu de données commun.")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    try:
        main()
    except ValueError as e:
        raise SystemExit(f"Erreur : {e}")
