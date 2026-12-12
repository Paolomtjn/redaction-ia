"""
Traduction automatique anglais -> français, gratuite et hors ligne.

On utilise le modèle anglais→français d'Argos Translate (licence MIT / CC0),
chargé directement avec CTranslate2 + SentencePiece (c'est ce qu'Argos fait
en interne), ce qui évite d'installer PyTorch : l'installation prend quelques
secondes dans GitHub Actions.

- Seuls les textes en anglais sont traduits (détection simple par mots courants).
- Chaque traduction est gardée en mémoire dans state/traductions.json :
  un texte déjà traduit n'est jamais retraduit.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
import zipfile
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
MEMOIRE = ROOT / "state" / "traductions.json"
MODELE_URL = "https://argos-net.com/v1/translate-en_fr-1_9.argosmodel"
# Où chercher le modèle (cache GitHub Actions, ou dossier modeles/ sur le Mac)
MODELE_DIRS = [
    Path(os.environ.get("ARGOS_MODELE", "")) if os.environ.get("ARGOS_MODELE") else None,
    ROOT / ".cache" / "translate-en_fr-1_9",
    ROOT.parent / "modeles" / "translate-en_fr-1_9",
]

EN_MOTS = set("the of and to in is for on with that are as by from at this will its has have be was says said after over new how why what their it an or not can more than into about who".split())
FR_MOTS = set("le la les des du de un une et est pour sur dans avec que qui pas plus par au aux ce cette son ses sont été être il elle ils nous vous mais comme selon après".split())
MOT_RE = re.compile(r"[a-zA-Zàâäéèêëîïôöùûüç']+")


def est_anglais(texte: str) -> bool:
    if not texte:
        return False
    if re.search(r"[éèêàùçôî]", texte):
        return False
    mots = [m.lower() for m in MOT_RE.findall(texte)]
    if len(mots) < 3:
        return False
    en = sum(m in EN_MOTS for m in mots)
    fr = sum(m in FR_MOTS or m.startswith(("l'", "d'", "qu'", "n'", "s'")) for m in mots)
    if fr > en:
        return False
    return en > 0 or len(mots) >= 4


COURANTS = EN_MOTS | set("""a all also amid any back bad become becomes best better big billion bill board boss can't case change changes claims could cut cuts data day deal did do does don't down during each even every far few find finds first for get gets give go going good great growing guide help here high his how if just know large last less like long look made make makes making many may me might million more most much must my need needs never next no now old one only other our out over own part people plan plans power pressure real report right rise risk risks road rules say school schools see shows so some still study such support take takes tech than them then there these they think those through time top under up us use used uses using very want wants warns way we well were when where which while why win with without work works world would year years you your""".split())


def phrase_normale(t: str) -> str:
    """« Teachers Struggle As Students Use AI » -> « Teachers struggle as students use AI »
    (le modèle traduit beaucoup mieux une phrase normale qu'un titre tout en majuscules)."""
    mots = t.split()
    caps = sum(1 for m in mots if m[:1].isupper())
    if len(mots) < 4 or caps < 0.7 * len(mots):
        return t
    out = [mots[0]]
    for m in mots[1:]:
        coeur = m.strip(":,;.!?\"'“”‘’()").lower()
        if coeur in COURANTS and m[1:].islower():
            m = m[0].lower() + m[1:]
        out.append(m)
    return " ".join(out)


def _cle(texte: str) -> str:
    return hashlib.sha1(texte.encode("utf-8")).hexdigest()[:16]


def _trouver_modele() -> Path | None:
    for d in MODELE_DIRS:
        if d and (d / "model" / "model.bin").exists():
            return d
    return None


def _telecharger_modele() -> Path:
    cible = ROOT / ".cache"
    cible.mkdir(parents=True, exist_ok=True)
    zip_path = cible / "en_fr.argosmodel"
    print("Téléchargement du modèle de traduction Argos (une seule fois)…")
    with requests.get(MODELE_URL, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(zip_path, "wb") as f:
            for bloc in r.iter_content(1 << 20):
                f.write(bloc)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(cible)
    zip_path.unlink()
    return cible / "translate-en_fr-1_9"


PHRASE_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"“])")
CORRECTIONS: list = []
CORRECTIONS_FR = [
    (re.compile(r"\bl'AI\b"), "l'IA"),
    (re.compile(r"\bAI\b"), "IA"),
    (re.compile(r"\bl'IV\b"), "l'IA"),
    # noms de marque abîmés par la traduction
    (re.compile(r"\b(Caractère|Character)\.IA\b"), "Character.AI"),
    (re.compile(r"\b(Stabilité|Stability) IA\b"), "Stability AI"),
    (re.compile(r"\bAnthropique\b"), "Anthropic"),
    (re.compile(r"\bVisage étreignant\b", re.I), "Hugging Face"),
    (re.compile(r"\bPerplexité IA\b"), "Perplexity AI"),
    (re.compile(r"\bSeuls les fans\b"), "OnlyFans"),
    (re.compile(r"\bVisage câlin\b", re.I), "Hugging Face"),
    (re.compile(r"\s+([,.])"), r"\1"),
    (re.compile(r"\s{2,}"), " "),
]


def corriger(fr: str) -> str:
    """Corrections appliquées aussi aux traductions déjà en mémoire (quand on ajoute une règle)."""
    for rx, rep in CORRECTIONS_FR[:-2]:
        fr = rx.sub(rep, fr)
    return fr


class Traducteur:
    def __init__(self) -> None:
        self.memoire: dict[str, str] = {}
        if MEMOIRE.exists():
            try:
                self.memoire = json.loads(MEMOIRE.read_text(encoding="utf-8"))
            except Exception:
                self.memoire = {}
        self._tr = None
        self._sp = None
        self.nouvelles = 0
        self.indispo = False

    def _charger(self) -> bool:
        if self._tr is not None:
            return True
        if self.indispo:
            return False
        try:
            import ctranslate2
            import sentencepiece as spm

            d = _trouver_modele() or _telecharger_modele()
            self._sp = spm.SentencePieceProcessor(model_file=str(d / "sentencepiece.model"))
            self._tr = ctranslate2.Translator(str(d / "model"), device="cpu", compute_type="int8")
            return True
        except Exception as e:  # pas de modèle, pas de réseau… la veille continue en VO
            print("Traduction indisponible :", e)
            self.indispo = True
            return False

    def traduire_lot(self, textes: list[str]) -> dict[str, str]:
        """Renvoie {texte_anglais: traduction} pour les textes en anglais."""
        a_faire = []
        for t in dict.fromkeys(textes):
            if t and est_anglais(t) and _cle(t) not in self.memoire:
                a_faire.append(t)
        if a_faire and self._charger():
            debut = time.time()
            # on découpe en phrases (le modèle traduit mieux phrase par phrase)
            morceaux, plan = [], []
            for t in a_faire:
                phrases = [p for p in PHRASE_RE.split(t) if p.strip()] or [t]
                plan.append((t, len(morceaux), len(phrases)))
                for p in phrases:
                    p = phrase_normale(p)
                    morceaux.append(p)
            toks = [self._sp.encode(m, out_type=str) for m in morceaux]
            res = self._tr.translate_batch(toks, beam_size=2, max_batch_size=48, max_decoding_length=256)
            sorties = ["".join(r.hypotheses[0]).replace("\u2581", " ").strip() for r in res]
            for t, i, n in plan:
                fr = " ".join(sorties[i : i + n]).strip()
                for rx, rep in CORRECTIONS_FR:
                    fr = rx.sub(rep, fr)
                self.memoire[_cle(t)] = fr
                self.nouvelles += 1
            print(f"Traduction : {len(a_faire)} textes en {time.time() - debut:.0f} s")
        return {t: corriger(self.memoire[_cle(t)]) for t in textes if t and _cle(t) in self.memoire}

    def enregistrer(self, garder: set[str] | None = None) -> None:
        mem = self.memoire
        if garder is not None:
            cles = {_cle(t) for t in garder}
            mem = {k: v for k, v in mem.items() if k in cles}
        MEMOIRE.parent.mkdir(parents=True, exist_ok=True)
        MEMOIRE.write_text(json.dumps(mem, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
