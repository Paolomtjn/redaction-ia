"""
Le Vrac : le fourre-tout de la rédaction (~/media-ia/vrac/, hors du dépôt, jamais publié).

Paolo y jette n'importe quoi (photos, vidéos, sons, PDF, liens, notes). Ce module :
  - liste le contenu avec une étiquette et une destination PROPOSÉES (déduites du type et du nom) ;
  - reçoit les dépôts (en flux, sans tout charger en mémoire) et les notes / liens ;
  - range = COPIE vers un dossier de la liste blanche, et note l'opération dans vrac/.rangement.json.
    On ne supprime et on n'écrase jamais rien.
  - écrit docs/data/vrac.json : la seule chose qui part en ligne (nom, type, étiquette, date, destination)
    et seulement pour les éléments rangés ET cochés « peut être public ».

En ligne de commande :
    python outils/vrac.py inventaire     # affiche le contenu avec les étiquettes proposées
    python outils/vrac.py publiques      # régénère docs/data/vrac.json depuis le journal

Les routes /api/vrac/* sont branchées dans studio.py par une seule ligne : vrac.gerer(handler, methode, chemin, n).
"""
from __future__ import annotations

import json
import mimetypes
import re
import shutil
import sys
import time
import unicodedata
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ICI = Path(__file__).resolve().parent
ROOT = ICI.parent
BASE = ROOT.parent                      # ~/media-ia
VRAC = BASE / "vrac"
JOURNAL = VRAC / ".rangement.json"
PUBLIC = ROOT / "docs" / "data" / "vrac.json"
DEPOT_MAX = 16 * 1024**3                # 16 Go par fichier

# Liste blanche : identifiant -> (dossier sous ~/media-ia, libellé). Rien d'autre n'est jamais écrit ailleurs.
DESTINATIONS = {
    "matieres": ("matieres", "Matières (textures, papiers)"),
    "broll": ("broll", "B-roll (plans d'illustration)"),
    "sons": ("broll/sons", "Sons et bruitages"),
    "voix": ("voix", "Voix (notes vocales)"),
    "rushes": ("rushes", "Rushes (vidéos brutes)"),
    "idees": ("idees", "Idées pour la conférence de rédaction"),
    "documents": ("documents", "Documents (PDF, sources)"),
}

IMAGES = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic", ".heif", ".avif", ".tif", ".tiff", ".bmp"}
VIDEOS = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi"}
SONS = {".wav", ".mp3", ".m4a", ".aac", ".aiff", ".aif", ".flac", ".ogg", ".opus"}
TEXTES = {".md", ".txt"}
# Types qu'on peut afficher en ligne dans le navigateur (le reste est servi en téléchargement : jamais de HTML ni de SVG).
SERVIS = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".gif": "image/gif",
          ".avif": "image/avif", ".mp4": "video/mp4", ".m4v": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm",
          ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".aac": "audio/aac", ".wav": "audio/wav", ".ogg": "audio/ogg",
          ".opus": "audio/ogg", ".flac": "audio/flac", ".pdf": "application/pdf"}


def _sans_accent(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


# ---------------------------------------------------------------- noms et chemins sûrs
def nettoyer_nom(nom: str) -> str:
    """Nom de fichier sûr : jamais de chemin, de point initial, de caractère de contrôle. Garde accents et extension."""
    nom = unicodedata.normalize("NFC", (nom or "").replace("\\", "/").split("/")[-1])
    nom = re.sub(r"[^\w .()+\-]", "_", nom, flags=re.UNICODE).strip(" .")
    nom = re.sub(r"_{2,}", "_", nom)
    stem, ext = Path(nom).stem, Path(nom).suffix.lower()
    stem = stem.strip(" ._")[:100] or "sans-titre"
    return stem + ext[:12]


def nom_libre(dossier: Path, nom: str) -> Path:
    """Chemin libre dans `dossier` : on ajoute -2, -3… plutôt que d'écraser."""
    dest = dossier / nom
    p, i = Path(nom), 2
    while dest.exists():
        dest = dossier / f"{p.stem}-{i}{p.suffix}"
        i += 1
    return dest


def fichier_vrac(nom: str) -> Path:
    """Résout un nom reçu du navigateur vers un fichier de vrac/ ; ValueError sinon (pas de « .. », pas de sous-dossier)."""
    if not nom or "/" in nom or "\\" in nom or "\x00" in nom or nom.startswith("."):
        raise ValueError("nom refusé")
    p = (VRAC / nom).resolve()
    if p.parent != VRAC.resolve() or not p.is_file():
        raise ValueError("fichier introuvable")
    return p


# ---------------------------------------------------------------- étiquettes
def type_de(p: Path) -> str:
    e = p.suffix.lower()
    if e in IMAGES: return "image"
    if e in VIDEOS: return "video"
    if e in SONS: return "son"
    if e == ".url": return "lien"
    if e in TEXTES: return "note"
    if e == ".pdf": return "pdf"
    return "autre"


def proposer(p: Path, taille: int | None = None) -> tuple[str, str]:
    """(étiquette, destination) proposées d'après le type et le nom. Simple, prévisible, modifiable par Paolo."""
    n = _sans_accent(p.stem)
    t = type_de(p)
    taille = p.stat().st_size if taille is None else taille
    if t == "image":
        return "matière", "matieres"
    if t == "video":
        if re.search(r"rush|facecam|prise|tournage", n) or taille > 1.5 * 1024**3:
            return "rush", "rushes"
        return "b-roll", "broll"
    if t == "son":
        if re.search(r"voix|vocal|memo|dictaph|enregistrement|recording|note|^new recording", n) or p.suffix.lower() == ".m4a" and not re.search(r"bruit|son|sfx|ambiance", n):
            return "voix", "voix"
        return "son", "sons"
    if t in ("lien", "note"):
        return "idée", "idees"
    if t == "pdf":
        return "document", "documents"
    return "à classer", "idees"


# ---------------------------------------------------------------- journal du rangement
def lire_journal() -> list[dict]:
    try:
        d = json.loads(JOURNAL.read_text(encoding="utf-8"))
        return d if isinstance(d, list) else []
    except (OSError, ValueError):
        return []


def _ecrire_journal(L: list[dict]) -> None:
    tmp = JOURNAL.with_name(".rangement.json.tmp")
    tmp.write_text(json.dumps(L, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(JOURNAL)


def derniers_rangements() -> dict[str, dict]:
    return {e["nom"]: e for e in lire_journal() if "nom" in e}


# ---------------------------------------------------------------- liste
def extrait(p: Path) -> str:
    """Quelques mots d'une note ou d'un lien, pour la grille."""
    try:
        t = p.read_text(encoding="utf-8", errors="replace")[:600]
    except OSError:
        return ""
    if p.suffix.lower() == ".url":
        m = re.search(r"^URL=(.+)$", t, re.M)
        return m.group(1).strip() if m else t.strip()
    return t.strip()


def liste() -> dict:
    VRAC.mkdir(parents=True, exist_ok=True)
    rg = derniers_rangements()
    out = []
    for p in VRAC.iterdir():
        if p.name.startswith(".") or not p.is_file():
            continue
        st = p.stat()
        etiquette, dest = proposer(p, st.st_size)
        t = type_de(p)
        e = {"nom": p.name, "type": t, "taille": st.st_size, "date": int(st.st_mtime), "etiquette": etiquette, "destination": dest,
             "apercu": p.suffix.lower() in SERVIS}
        if t in ("note", "lien"):
            e["texte"] = extrait(p)
        if p.name in rg:
            r = rg[p.name]
            e["range"] = {"destination": r["destination"], "fichier": r["fichier"], "date": r["date"], "public": bool(r.get("public"))}
        out.append(e)
    out.sort(key=lambda e: -e["date"])
    return {"elements": out, "destinations": {k: v[1] for k, v in DESTINATIONS.items()}}


# ---------------------------------------------------------------- dépôt, note, rangement
def recevoir(flux, taille: int, nom: str) -> Path:
    """Écrit le corps de la requête dans vrac/ par blocs de 1 Mo (fichier .part puis renommage). N'écrase jamais."""
    if taille <= 0:
        raise ValueError("fichier vide")
    if taille > DEPOT_MAX:
        raise ValueError("fichier trop gros (16 Go maximum)")
    VRAC.mkdir(parents=True, exist_ok=True)
    dest = nom_libre(VRAC, nettoyer_nom(nom))
    tmp = VRAC / ("." + dest.name + ".part")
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
        tmp.unlink(missing_ok=True)
        raise
    return dest


def enregistrer_note(texte: str, titre: str = "") -> Path:
    """Un lien (une seule adresse) devient un .url, tout le reste une note .md."""
    texte = (texte or "").strip()
    if not texte:
        raise ValueError("rien à enregistrer")
    if len(texte) > 200_000:
        raise ValueError("note trop longue")
    VRAC.mkdir(parents=True, exist_ok=True)
    horo = time.strftime("%Y-%m-%d_%Hh%M")
    lien = re.fullmatch(r"https?://\S+", texte)
    base = _sans_accent(titre or "")
    if not base and lien:
        base = re.sub(r"^https?://(www\.)?", "", texte)
    if not base:
        base = texte.splitlines()[0]
    base = re.sub(r"[^a-z0-9]+", "-", _sans_accent(base)).strip("-")[:40] or ("lien" if lien else "note")
    if lien:
        dest = nom_libre(VRAC, f"{horo}-{base}.url")
        dest.write_text(f"[InternetShortcut]\nURL={texte}\n", encoding="utf-8")
    else:
        dest = nom_libre(VRAC, f"{horo}-{base}.md")
        dest.write_text(texte + "\n", encoding="utf-8")
    return dest


def ranger(nom: str, destination: str, public: bool = False) -> dict:
    """COPIE vrac/<nom> vers le dossier de la liste blanche, note l'opération, met à jour la liste publique."""
    src = fichier_vrac(nom)
    if destination not in DESTINATIONS:
        raise ValueError("destination refusée")
    sous, _ = DESTINATIONS[destination]
    dossier = (BASE / sous)
    dossier.mkdir(parents=True, exist_ok=True)
    if dossier.resolve().parent not in (BASE.resolve(), (BASE / "broll").resolve()):
        raise ValueError("destination refusée")
    dest = nom_libre(dossier, src.name)
    tmp = dossier / ("." + dest.name + ".part")
    try:
        shutil.copyfile(src, tmp)           # par blocs, sans tout charger en mémoire
        shutil.copystat(src, tmp)
        tmp.rename(dest)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    etiquette, _ = proposer(src)
    e = {"nom": src.name, "type": type_de(src), "etiquette": etiquette, "destination": destination,
         "dossier": f"~/media-ia/{sous}/", "fichier": dest.name, "date": time.strftime("%Y-%m-%dT%H:%M:%S"),
         "taille": src.stat().st_size, "public": bool(public)}
    L = lire_journal()
    L.append(e)
    _ecrire_journal(L)
    ecrire_publiques()
    return e


def ecrire_publiques() -> list[dict]:
    """docs/data/vrac.json : uniquement nom, type, étiquette, date, destination des éléments rangés ET cochés publics."""
    vus: dict[str, dict] = {}
    for e in lire_journal():
        vus[e["nom"]] = e       # le dernier rangement d'un nom l'emporte (il peut retirer le « public »)
    pub = [{"nom": e["nom"], "type": e["type"], "etiquette": e["etiquette"], "date": e["date"][:10], "destination": e["dossier"]}
           for e in vus.values() if e.get("public")]
    pub.sort(key=lambda e: e["date"], reverse=True)
    PUBLIC.parent.mkdir(parents=True, exist_ok=True)
    PUBLIC.write_text(json.dumps({"elements": pub}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return pub


# ---------------------------------------------------------------- routes HTTP (appelées par studio.py)
def _q(chemin_complet: str) -> dict:
    try:   # http.server décode l'adresse en latin-1 : on récupère l'UTF-8 d'origine
        brut = chemin_complet.encode("latin-1").decode("utf-8")
    except UnicodeError:
        brut = chemin_complet
    return {k: v[0] for k, v in parse_qs(urlsplit(brut).query).items()}


def gerer(h, methode: str, chemin: str, n: int = 0) -> None:
    """h = le gestionnaire HTTP de studio.py (a _json, rfile, wfile, headers, path)."""
    try:
        if methode == "GET" and chemin == "/api/vrac/liste":
            return h._json(200, liste())
        if methode == "GET" and chemin == "/api/vrac/fichier":
            return _servir(h, fichier_vrac(_q(h.path).get("nom", "")))
        if methode == "POST":
            if h.headers.get("X-Machinal") != "vrac":   # un site tiers ne peut pas envoyer cet en-tête sans autorisation CORS
                return h._json(403, {"erreur": "en-tête X-Machinal manquant"})
            if chemin == "/api/vrac/depot":
                f = recevoir(h.rfile, n, _q(h.path).get("nom", ""))
                return h._json(200, {"ok": True, "nom": f.name, "taille": f.stat().st_size})
            corps = json.loads(h.rfile.read(n) or b"{}")
            if chemin == "/api/vrac/note":
                f = enregistrer_note(corps.get("texte", ""), corps.get("titre", ""))
                return h._json(200, {"ok": True, "nom": f.name})
            if chemin == "/api/vrac/ranger":
                return h._json(200, {"ok": True, "range": ranger(corps.get("nom", ""), corps.get("destination", ""), bool(corps.get("public")))})
        return h._json(404, {"erreur": "inconnu"})
    except ValueError as e:
        h.close_connection = True
        return h._json(400, {"erreur": str(e)})
    except Exception as e:
        h.close_connection = True
        return h._json(500, {"erreur": str(e)})


def _servir(h, p: Path) -> None:
    """Sert un fichier avec prise en charge de Range (lecture vidéo / audio, avance rapide)."""
    ext = p.suffix.lower()
    mime = SERVIS.get(ext) or "application/octet-stream"
    total = p.stat().st_size
    debut, fin, code = 0, total - 1, 200
    m = re.fullmatch(r"bytes=(\d*)-(\d*)", h.headers.get("Range", "").strip())
    if m and (m.group(1) or m.group(2)):
        if m.group(1):
            debut = int(m.group(1))
            fin = int(m.group(2)) if m.group(2) else total - 1
        else:                       # « bytes=-N » : les N derniers octets
            debut = max(0, total - int(m.group(2)))
        fin = min(fin, total - 1)
        if debut > fin:
            h.send_response(416)
            h.send_header("Content-Range", f"bytes */{total}")
            h.send_header("Content-Length", "0")
            h.end_headers()
            return
        code = 206
    h.send_response(code)
    h.send_header("Content-Type", mime)
    h.send_header("Accept-Ranges", "bytes")
    h.send_header("Content-Length", str(fin - debut + 1))
    h.send_header("X-Content-Type-Options", "nosniff")
    if code == 206:
        h.send_header("Content-Range", f"bytes {debut}-{fin}/{total}")
    if ext not in SERVIS:
        h.send_header("Content-Disposition", "attachment")
    h.end_headers()
    reste = fin - debut + 1
    try:
        with open(p, "rb") as f:
            f.seek(debut)
            while reste > 0:
                bloc = f.read(min(reste, 1 << 20))
                if not bloc:
                    break
                h.wfile.write(bloc)
                reste -= len(bloc)
    except (BrokenPipeError, ConnectionResetError):
        h.close_connection = True


# ---------------------------------------------------------------- ligne de commande
def _taille(o: int) -> str:
    for u in ("o", "Ko", "Mo", "Go"):
        if o < 1024 or u == "Go":
            return f"{o:.0f} {u}" if u == "o" else f"{o:.1f} {u}"
        o /= 1024
    return ""


def inventaire() -> str:
    d = liste()
    if not d["elements"]:
        return "Le vrac est vide."
    lignes = [f"Vrac : {len(d['elements'])} élément(s) dans {VRAC}", ""]
    for e in d["elements"]:
        date = time.strftime("%d/%m %H:%M", time.localtime(e["date"]))
        sug = f"{e['etiquette']} -> {DESTINATIONS[e['destination']][0]}/"
        etat = ""
        if "range" in e:
            etat = f"  [rangé : {e['range']['destination']}{', public' if e['range']['public'] else ''}]"
        lignes.append(f"- {e['nom']}  ({e['type']}, {_taille(e['taille'])}, {date})  proposé : {sug}{etat}")
        if e.get("texte"):
            lignes.append("    " + e["texte"].replace("\n", " ")[:140])
    return "\n".join(lignes)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "inventaire"
    if cmd == "inventaire":
        print(inventaire())
    elif cmd == "publiques":
        print(f"{len(ecrire_publiques())} élément(s) public(s) écrit(s) dans {PUBLIC}")
    else:
        sys.exit("Usage : vrac.py inventaire | publiques")
