"""
Voix reconstruite par IA (Chatterbox Multilingual, licence MIT), en local.

    ~/media-ia/travail/venv-voix/bin/python video/voix_clone.py entree.json dossier_sortie/

entree.json = [{"id": "s1", "texte": "..."}, ...]

Pour chaque segment :
  1. les nombres sont écrits en toutes lettres (« 0,33 » → « zéro virgule trente-trois ») ;
  2. le texte est découpé en phrases (Chatterbox dérape sur les textes longs), chaque phrase est
     générée en français avec la voix de référence, puis les phrases sont recollées avec un court silence ;
  3. le résultat est nettoyé (blancs de début/fin coupés, léger fondu, niveau régulier) et écrit
     en <id>.wav (48 kHz, mono) ;
  4. Whisper (faster-whisper, en local) retranscrit le wav : les horodatages par mot sont recalés
     sur les mots du TEXTE D'ORIGINE (orthographe exacte), et la transcription sert de contrôle de fidélité.

Sortie : <dossier_sortie>/<id>.wav + segments.json
    [{"id", "fichier", "duree", "mots": [{"mot", "debut", "fin"}], "fidelite", "transcription"}]

Garde-fous : la voix de référence et tous les fichiers audio restent hors du dépôt public
(le dossier de sortie doit être hors du dépôt, ou ignoré par git).
Chatterbox ajoute un filigrane audio inaudible (PerTh) à tout ce qu'il génère.

Dépendances (venv ~/media-ia/travail/venv-voix) : chatterbox-tts, faster-whisper, num2words (LGPL), soundfile.
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import random
import re
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

import numpy as np

ICI = Path(__file__).resolve().parent
ROOT = ICI.parent
REFERENCE = Path.home() / "media-ia" / "travail" / "voix-clone" / "reference.wav"
SR_SORTIE = 48000


# ---------------------------------------------------------------- nombres en toutes lettres

def _entier(n: int) -> str:
    from num2words import num2words
    return num2words(n, lang="fr")


def _decimal(entier: str, decimales: str) -> str:
    """« 0,33 » → « zéro virgule trente-trois » ; « 2,05 » → « deux virgule zéro cinq »."""
    zeros = len(decimales) - len(decimales.lstrip("0"))
    reste = decimales.lstrip("0")
    mots = [_entier(int(entier)), "virgule"] + ["zéro"] * zeros
    if reste:
        mots.append(_entier(int(reste)))
    return " ".join(mots)


UNITES = {"%": "pour cent", "€": "euros", "$": "dollars", "Wh": "wattheures", "kWh": "kilowattheures",
          "MWh": "mégawattheures", "GWh": "gigawattheures", "TWh": "térawattheures", "km": "kilomètres",
          "kg": "kilos", "Md€": "milliards d'euros", "M€": "millions d'euros"}
_NOMBRE = re.compile(r"(?<![\w,])(\d{1,3}(?:[ \u00a0\u202f]\d{3})+|\d+)(?:,(\d+))?(?:[ \u00a0\u202f]?(%|€|\$|kWh|MWh|GWh|TWh|Wh|km|kg|Md€|M€)(?!\w))?")


def nombres_en_lettres(texte: str) -> str:
    """Écrit les nombres en toutes lettres (et quelques unités courantes)."""
    def rempl(m: re.Match) -> str:
        entier = re.sub(r"[ \u00a0\u202f]", "", m.group(1))
        dec, unite = m.group(2), m.group(3)
        if dec:
            mots = _decimal(entier, dec)
        elif len(entier) == 4 and 1000 <= int(entier) <= 2100 and not unite:
            mots = _entier(int(entier))  # année : « deux mille vingt-cinq »
        else:
            mots = _entier(int(entier))
        if unite:
            u = UNITES[unite]
            if float(entier + "." + (dec or "0")) < 2 and u.endswith("s") and " " not in u:  # accord : < 2 → singulier
                u = u[:-1]
            mots += " " + u
        return mots
    return _NOMBRE.sub(rempl, texte)


# ---------------------------------------------------------------- mots, découpage

# Prononciation : réécritures appliquées au seul texte envoyé à la synthèse (les sous-titres gardent
# l'orthographe d'origine). Vérifiées à l'oreille de Whisper : « ChatGPT » tel quel donne « chaque GPT ».
PRONONCIATION = {
    "ChatGPT": "tchat-gé-pé-té",
    "OpenAI": "Opène-aï",
}


def prononcer(texte: str, lexique: dict[str, str]) -> str:
    for mot, dit in lexique.items():
        texte = re.sub(rf"(?<!\w){re.escape(mot)}(?!\w)", dit, texte)
    return texte


def normaliser_whisper(mots: list[dict]) -> list[dict]:
    """Whisper écrit les nombres en chiffres (« 0 » + « ,33Wh ») : on recolle puis on écrit en lettres,
    pour comparer à armes égales avec le texte."""
    out: list[dict] = []
    for w in mots:
        if out and re.match(r"^[,.]?\d", w["mot"]) and re.search(r"\d$", out[-1]["mot"]):
            out[-1] = {**out[-1], "mot": out[-1]["mot"] + w["mot"], "fin": w["fin"]}
        else:
            out.append(dict(w))
    for w in out:
        w["mot"] = nombres_en_lettres(re.sub(r"(\d)\.(\d)", r"\1,\2", w["mot"]))
        nu = re.sub(r"[^\w%€$]", "", w["mot"])
        if nu in UNITES:  # unité isolée : « Wh » → « wattheures »
            w["mot"] = UNITES[nu]
    return out


_MOT = re.compile(r"\S+")


def mots_origine(texte: str) -> list[str]:
    """Les mots tels qu'ils seront affichés en sous-titre (ponctuation collée au mot conservée)."""
    out: list[str] = []
    for w in _MOT.findall(texte):
        if out and re.fullmatch(r"\d{1,3}(?:\u00a0\d{3})*", out[-1]) and re.fullmatch(r"\d{3}\W*", w):
            out[-1] += "\u00a0" + w  # « 30 000 » reste un seul mot
        elif out and re.sub(r"[^\w%€$]", "", w) in ("%", "€", "$", "Wh", "kWh", "MWh", "GWh", "TWh") and re.search(r"\d$", out[-1]):
            out[-1] += "\u00a0" + w
        elif re.search(r"\w", w):
            out.append(w)
        elif out:  # ponctuation isolée (« : », « ? » en typo française) : on la colle au mot d'avant
            out[-1] += ("\u00a0" + w) if w in ":;?!»" else w
        # ponctuation en tête de texte : ignorée
    return out


def unites(texte: str) -> list[str]:
    """Unités de comparaison : minuscules, sans accents, découpées sur tout ce qui n'est pas lettre/chiffre."""
    t = unicodedata.normalize("NFD", texte.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    # le pluriel ne s'entend pas : « wattheure » = « wattheures »
    return [re.sub(r"(?<=\w\w\w)[sx]$", "", u) for u in re.findall(r"[a-z0-9]+", t)]


def phrases(texte: str, max_car: int = 220) -> list[str]:
    """Découpe en phrases ; une phrase trop longue est recoupée sur ; : puis ,"""
    morceaux = [p.strip() for p in re.split(r"(?<=[.!?…])\s+", texte.strip()) if p.strip()]
    out: list[str] = []
    for p in morceaux:
        if len(p) <= max_car:
            out.append(p)
            continue
        for sep in (r"(?<=[;:])\s+", r"(?<=,)\s+"):
            bouts = re.split(sep, p)
            if max(len(b) for b in bouts) <= max_car or sep.endswith(r",)\s+"):
                break
        cour = ""
        for b in bouts:
            if cour and len(cour) + 1 + len(b) > max_car:
                out.append(cour)
                cour = b
            else:
                cour = (cour + " " + b).strip()
        if cour:
            out.append(cour)
    return out


# ---------------------------------------------------------------- audio

def couper_blancs(wav: np.ndarray, sr: int, seuil_db: float = -40.0, marge: float = 0.03) -> np.ndarray:
    """Coupe les blancs de début et de fin (seuil relatif au pic, fenêtres de 10 ms)."""
    if wav.size == 0:
        return wav
    f = max(1, int(sr * 0.01))
    n = len(wav) // f
    if n == 0:
        return wav
    rms = np.sqrt(np.mean(wav[: n * f].reshape(n, f) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms / (np.max(rms) + 1e-12))
    actif = np.where(db > seuil_db)[0]
    if actif.size == 0:
        return wav
    a = max(0, actif[0] * f - int(marge * sr))
    b = min(len(wav), (actif[-1] + 1) * f + int(marge * sr))
    return wav[a:b]


def fondu(wav: np.ndarray, sr: int, entree: float = 0.01, sortie: float = 0.04) -> np.ndarray:
    wav = wav.copy()
    ni, no = min(len(wav), int(sr * entree)), min(len(wav), int(sr * sortie))
    if ni:
        wav[:ni] *= np.linspace(0, 1, ni)
    if no:
        wav[-no:] *= np.linspace(1, 0, no)
    return wav


def niveler(wav: np.ndarray, rms_db: float = -20.0, pic_db: float = -1.0) -> np.ndarray:
    """Niveau régulier d'un segment à l'autre : RMS des passages parlés à -20 dBFS, pic plafonné à -1 dBFS."""
    f = 480
    n = len(wav) // f
    if n == 0:
        return wav
    r = np.sqrt(np.mean(wav[: n * f].reshape(n, f) ** 2, axis=1) + 1e-12)
    parle = r[r > np.max(r) * 0.1]
    rms = np.sqrt(np.mean(parle ** 2)) if parle.size else np.max(r)
    g = 10 ** (rms_db / 20) / (rms + 1e-12)
    pic = np.max(np.abs(wav)) * g
    if pic > 10 ** (pic_db / 20):
        g *= 10 ** (pic_db / 20) / pic
    return wav * g


def reechantillonner(wav: np.ndarray, sr: int, sr2: int) -> np.ndarray:
    if sr == sr2:
        return wav
    import librosa
    return librosa.resample(wav, orig_sr=sr, target_sr=sr2, res_type="soxr_hq")


# ---------------------------------------------------------------- synthèse

def graine(seed: int) -> None:
    import torch
    random.seed(seed)
    np.random.seed(seed % (2 ** 32))
    torch.manual_seed(seed)


def charger_modele(device: str):
    import torch
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS

    if device == "auto":
        device = "mps" if torch.backends.mps.is_available() else "cpu"
    try:
        return ChatterboxMultilingualTTS.from_pretrained(device=device), device
    except Exception as e:  # noqa: BLE001
        if device == "cpu":
            raise
        print(f"  ! échec sur {device} ({e}) : repli sur cpu")
        return ChatterboxMultilingualTTS.from_pretrained(device="cpu"), "cpu"


def generer_phrase(m, texte: str, seed: int, exaggeration: float, cfg: float, temperature: float, essais: int = 3) -> np.ndarray:
    """Génère une phrase ; si la durée est aberrante (dérapage : boucle, bafouillage, coupure), on retente."""
    car = len(texte)
    meilleur = None
    for k in range(essais):
        graine(seed + 1000 * k)
        w = m.generate(texte, language_id="fr", exaggeration=exaggeration, cfg_weight=cfg, temperature=temperature)
        w = couper_blancs(w.squeeze(0).numpy().astype(np.float32), m.sr)
        d = len(w) / m.sr
        # français posé : ~13-16 caractères/s ; on tolère large
        if car * 0.035 <= d <= car * 0.11 + 1.0:
            return w
        print(f"    ! durée suspecte ({d:.1f} s pour {car} caractères), nouvel essai")
        if meilleur is None or abs(d - car / 14) < abs(len(meilleur) / m.sr - car / 14):
            meilleur = w
    return meilleur


# ---------------------------------------------------------------- le ton, phrase par phrase
# (expressivité, cfg_weight, pause avant la phrase en secondes) : réglages par ton
TONS = {"accroche": (0.62, 0.42, 0.0), "explication": (0.42, 0.5, 0.30), "chiffre": (0.48, 0.4, 0.42),
        "question": (0.58, 0.45, 0.34), "chute": (0.36, 0.38, 0.50)}
_TON_NOMBRE = re.compile(r"\d|\b(z[ée]ro|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|treize|quatorze|quinze|seize|vingt|trente|quarante|cinquante|soixante|cent|mille|millions?|milliards?|quart|moiti[ée]|pour cent)\b", re.I)


def ton_de(phrase: str, n_seg: int, k: int, n_segs: int, n_phr: int) -> str:
    """Accroche = première phrase de la vidéo ; chute = dernière phrase ; question ; chiffre ; sinon explication."""
    if n_seg == 0 and k == 0:
        return "accroche"
    if n_seg == n_segs - 1 and k == n_phr - 1:
        return "chute"
    if phrase.rstrip().endswith("?"):
        return "question"
    if _TON_NOMBRE.search(phrase) and len(phrase) < 140:
        return "chiffre"
    return "explication"


# ---------------------------------------------------------------- transcription et alignement

def charger_whisper(nom: str):
    from faster_whisper import WhisperModel
    return WhisperModel(nom, device="cpu", compute_type="int8")


def transcrire(wm, chemin: Path) -> list[dict]:
    """Même approche que facecam.py : faster-whisper, horodatage par mot (sans VAD : l'audio est propre)."""
    segs, _ = wm.transcribe(str(chemin), language="fr", word_timestamps=True, vad_filter=False, beam_size=5)
    return [{"mot": w.word.strip(), "debut": float(w.start), "fin": float(w.end)} for s in segs for w in (s.words or [])]


def aligner(origine: list[str], parle: list[str], whisper: list[dict], duree: float) -> tuple[list[dict], float]:
    """Recale les temps de Whisper sur les mots d'origine.

    origine[i] = mot affiché ; parle[i] = sa forme prononcée (« 0,33 » → « zéro virgule trente-trois »).
    On compare unité par unité (minuscules, sans accents, découpé sur apostrophes et traits d'union)
    avec difflib ; les mots non retrouvés sont interpolés entre leurs voisins.
    Renvoie (mots horodatés, fidélité = part des unités du texte retrouvées dans la transcription)."""
    u_txt, idx_txt = [], []
    for i, p in enumerate(parle):
        for u in unites(p):
            u_txt.append(u)
            idx_txt.append(i)
    u_wh, t_wh = [], []
    for w in whisper:
        us = unites(w["mot"])
        if not us:
            continue
        lg = sum(len(u) for u in us)
        t, pas = w["debut"], (w["fin"] - w["debut"]) / max(1, lg)
        for u in us:
            u_wh.append(u)
            t_wh.append((t, t + pas * len(u)))
            t += pas * len(u)

    debut = [None] * len(origine)
    fin = [None] * len(origine)
    sm = difflib.SequenceMatcher(a=u_txt, b=u_wh, autojunk=False)
    trouve = 0
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            i = idx_txt[a + k]
            d, f = t_wh[b + k]
            debut[i] = d if debut[i] is None else min(debut[i], d)
            fin[i] = f if fin[i] is None else max(fin[i], f)
            trouve += 1
    fidelite = trouve / max(1, len(u_txt))

    # interpolation des trous (au prorata du nombre de caractères)
    n = len(origine)
    i = 0
    while i < n:
        if debut[i] is not None:
            i += 1
            continue
        j = i
        while j < n and debut[j] is None:
            j += 1
        t0 = fin[i - 1] if i > 0 else 0.0
        t1 = debut[j] if j < n else duree
        poids = [max(1, len("".join(unites(parle[k])))) for k in range(i, j)]
        tot = sum(poids)
        t = t0
        for k, p in zip(range(i, j), poids):
            d = (t1 - t0) * p / tot
            debut[k], fin[k] = t, t + d
            t += d
        i = j
    mots = []
    for k in range(n):
        d = min(max(0.0, debut[k]), max(0.0, duree - 0.05))
        f = max(d + 0.05, fin[k])
        if mots and d < mots[-1]["debut"]:
            d = mots[-1]["debut"]
        if mots and mots[-1]["fin"] > d:  # pas de chevauchement entre deux mots
            mots[-1]["fin"] = round(max(mots[-1]["debut"], d), 3)
        mots.append({"mot": origine[k], "debut": round(d, 3), "fin": round(min(f, duree), 3)})
    return mots, fidelite


# ---------------------------------------------------------------- programme

def verifier_sortie(sortie: Path) -> None:
    """Aucun fichier audio de voix ne doit pouvoir entrer dans le dépôt public."""
    try:
        sortie.resolve().relative_to(ROOT)
    except ValueError:
        return
    test = sortie.resolve() / "x.wav"
    r = subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", str(test)], capture_output=True)
    if r.returncode != 0:
        sys.exit(f"Refus : {sortie} est dans le dépôt public et les .wav n'y sont pas ignorés par git.")


def main() -> None:
    ap = argparse.ArgumentParser(description="Voix reconstruite par IA (Chatterbox) + horodatage par mot (Whisper).")
    ap.add_argument("entree", type=Path, help='JSON : [{"id": "s1", "texte": "..."}, ...]')
    ap.add_argument("sortie", type=Path, help="dossier de sortie (hors du dépôt public)")
    ap.add_argument("--reference", type=Path, default=REFERENCE, help="voix de référence (wav propre de 10 à 20 s)")
    ap.add_argument("--exaggeration", type=float, default=0.45, help="expressivité (0.25 = très posé, 0.7 = enjoué)")
    ap.add_argument("--cfg", type=float, default=0.5, help="cfg_weight : plus bas = débit plus lent")
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--seed", type=int, default=42, help="graine fixe (reproductibilité)")
    ap.add_argument("--pause", type=float, default=0.12, help="silence entre deux phrases, en secondes")
    ap.add_argument("--device", default="auto", help="auto | mps | cpu")
    ap.add_argument("--whisper", default="small", help="modèle faster-whisper : small (rapide) ou large-v3 (plus fidèle)")
    ap.add_argument("--sans-whisper", action="store_true", help="ne pas transcrire (pas d'horodatage par mot)")
    ap.add_argument("--lexique", type=Path, help='JSON {"mot écrit": "façon de le dire"} ajouté au lexique intégré')
    ap.add_argument("--en-ligne", action="store_true", help="autoriser le téléchargement des modèles absents du cache")
    ap.add_argument("--tons", type=Path, help="dossier de références par ton (accroche-1.wav, explication-1.wav, chiffre-1.wav, question-1.wav, chute-1.wav) : "
                    "chaque phrase est dite avec la référence et l'expressivité de son ton, et les pauses varient")
    ap.add_argument("--decalage", type=int, default=0, help="rang du premier segment dans la vidéo entière (génération par lots)")
    ap.add_argument("--total", type=int, default=0, help="nombre de segments de la vidéo entière (génération par lots)")
    a = ap.parse_args()

    if not a.en_ligne:
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
    if not a.reference.exists():
        sys.exit(f"Voix de référence introuvable : {a.reference}")
    segments = json.loads(a.entree.read_text(encoding="utf-8"))
    lexique = dict(PRONONCIATION)
    if a.lexique:
        lexique.update(json.loads(a.lexique.read_text(encoding="utf-8")))
    verifier_sortie(a.sortie)
    a.sortie.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    m, device = charger_modele(a.device)
    m.prepare_conditionals(str(a.reference), exaggeration=a.exaggeration)
    print(f"• Chatterbox prêt sur {device} ({time.time() - t0:.0f} s) ; exaggeration={a.exaggeration} cfg={a.cfg} seed={a.seed}")

    resultats, t_gen, d_tot = [], 0.0, 0.0
    conds: dict = {}
    for n_seg, seg in enumerate(segments):
        sid, texte = str(seg["id"]), seg["texte"].strip()
        origine = mots_origine(texte)
        parle = [nombres_en_lettres(w) for w in origine]  # ce que Whisper doit entendre
        texte_parle = prononcer(" ".join(parle).replace("\u00a0", " "), lexique)  # ce qu'on fait dire
        print(f"• {sid} : {texte_parle}")
        t1 = time.time()
        morceaux = []
        phs = phrases(texte_parle)
        for k, ph in enumerate(phs):
            ex, cfg, pause = a.exaggeration, a.cfg, a.pause
            if a.tons:
                ton = ton_de(ph, n_seg + a.decalage, k, a.total or len(segments), len(phs))
                ex, cfg, pause = TONS[ton]
                if ton not in conds:  # une référence par ton, prise dans la vraie voix (la 1re qui existe)
                    ref = next((f for f in sorted(a.tons.glob(f"{ton}-*.wav"))), a.reference)
                    m.prepare_conditionals(str(ref), exaggeration=ex)
                    conds[ton] = m.conds
                m.conds = conds[ton]
                # respiration : jamais deux silences identiques (± 30 %), plus longue avant un chiffre ou la chute
                pause = max(0.16, pause * (0.7 + 0.6 * ((hash((sid, k)) % 1000) / 1000)))
                print(f"    [{ton}] {ph[:70]}")
            w = generer_phrase(m, ph, a.seed + 97 * n_seg + k, ex, cfg, a.temperature)
            if morceaux:
                morceaux.append(np.zeros(int(m.sr * pause), dtype=np.float32))
            morceaux.append(w)
        wav = np.concatenate(morceaux)
        wav = reechantillonner(wav, m.sr, SR_SORTIE)
        wav = fondu(niveler(couper_blancs(wav, SR_SORTIE, marge=0.02)), SR_SORTIE)
        dt = time.time() - t1
        duree = len(wav) / SR_SORTIE
        t_gen, d_tot = t_gen + dt, d_tot + duree
        fichier = a.sortie / f"{sid}.wav"
        import soundfile as sf
        sf.write(str(fichier), wav, SR_SORTIE, subtype="PCM_16")
        print(f"  {duree:.1f} s d'audio en {dt:.0f} s ({dt / duree:.1f} s de calcul par seconde d'audio), "
              f"{len(origine) / duree:.2f} mots/s")
        resultats.append({"id": sid, "fichier": fichier.name, "duree": round(duree, 3), "texte": texte,
                          "texte_prononce": texte_parle, "_origine": origine, "_parle": parle})

    if not a.sans_whisper:
        del m
        print(f"• Transcription de contrôle (faster-whisper {a.whisper})…")
        wm = charger_whisper(a.whisper)
        for r in resultats:
            wh = normaliser_whisper(transcrire(wm, a.sortie / r["fichier"]))
            r["transcription"] = " ".join(w["mot"] for w in wh)
            r["mots"], r["fidelite"] = aligner(r["_origine"], r["_parle"], wh, r["duree"])
            r["fidelite"] = round(r["fidelite"], 3)
            print(f"  {r['id']} fidélité {r['fidelite']:.0%} : {r['transcription']}")
    for r in resultats:
        r.pop("_origine")
        r.pop("_parle")
        r.setdefault("mots", [])
        r["mots_par_seconde"] = round(len(r["texte"].split()) / r["duree"], 2) if r["duree"] else 0
    ordre = ["id", "fichier", "duree", "mots", "fidelite", "mots_par_seconde", "texte", "texte_prononce", "transcription"]
    resultats = [{k: r[k] for k in ordre if k in r} for r in resultats]
    (a.sortie / "segments.json").write_text(json.dumps(resultats, ensure_ascii=False, indent=1), encoding="utf-8")
    if d_tot:
        print(f"• Total : {d_tot:.1f} s d'audio, {t_gen:.0f} s de génération ({t_gen / d_tot:.1f} s/s). "
              f"→ {a.sortie / 'segments.json'}")


if __name__ == "__main__":
    main()
