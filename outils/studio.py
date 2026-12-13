"""
Le studio : la plateforme en local sur le Mac, avec les boutons qui lancent les outils.
Lancement : ./studio.sh   (ouvre http://localhost:8765)
"""

from __future__ import annotations

import http.server
import json
import re
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

ICI = Path(__file__).resolve().parent
ROOT = ICI.parent
DOCS = ROOT / "docs"
PY = sys.executable
sys.path.insert(0, str(ICI))
import construire  # noqa: E402
import nouveau_sujet  # noqa: E402
import voix_studio  # noqa: E402
import vrac  # noqa: E402

RUSHES = ROOT.parent / "rushes"
RUSH_MAX = 8 * 1024**3          # 8 Go : ~1 h 20 à 12 Mb/s
RUSH_EXT = {".mp4", ".webm", ".mov", ".m4v"}

JOBS: dict[str, dict] = {}
ACTIONS = {
    # action : commande (liste) ; {slug} remplacé par le sujet
    "preparer": [PY, str(ICI / "preparer.py"), "sujets/{slug}"],
    "voix": [PY, str(ICI / "voix.py"), "sujets/{slug}"],
    "monter": ["bash", str(ROOT / "video.sh"), "sujets/{slug}"],
    "facecam": ["bash", str(ROOT / "facecam.sh")],
    "publier": ["bash", str(ROOT / "publier.sh"), "{slug}"],
    "veille": [PY, str(ROOT / "veille" / "run.py")],
    "construire": [PY, str(ICI / "construire.py")],
    "recuperer": ["bash", "-c", "git pull --rebase --autostash && " + PY + " outils/construire.py"],
    # La vraie voix (page docs/voix.html) : {slug} = une vidéo du moteur, {import} = un dossier de ~/media-ia/voix/imports/
    "monter-vraie-voix": [voix_studio.PY_VOIX, str(ICI / "voix_studio.py"), "monter", "{slug}"],
    "decouper-enregistrement": [voix_studio.PY_VOIX, str(ICI / "voix_studio.py"), "decouper", "{import}"],
}


def nom_rush(nom: str, ext: str) -> str:
    """Nom de fichier sûr et horodaté : facecam-2026-12-12_14h05-mon-sujet.mp4 (jamais de chemin)."""
    import unicodedata
    base = unicodedata.normalize("NFKD", Path(nom or "").stem).encode("ascii", "ignore").decode()
    base = re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")[:60] or "prise"
    ext = ext.lower() if ext.lower() in RUSH_EXT else ".webm"
    return f"facecam-{time.strftime('%Y-%m-%d_%Hh%Mm%S')}-{base}{ext}"


def recevoir_rush(flux, taille: int, nom: str, ext: str) -> Path:
    """Écrit le corps de la requête dans ~/media-ia/rushes/ (fichier temporaire puis renommage)."""
    if taille <= 0:
        raise ValueError("fichier vide")
    if taille > RUSH_MAX:
        raise ValueError("fichier trop gros (8 Go maximum)")
    RUSHES.mkdir(parents=True, exist_ok=True)
    dest = (RUSHES / nom_rush(nom, ext)).resolve()
    origine, i = dest, 2
    while dest.exists():   # jamais d'écrasement
        dest = origine.with_name(f"{origine.stem}-{i}{origine.suffix}")
        i += 1
    if dest.parent != RUSHES.resolve():
        raise ValueError("chemin refusé")
    tmp = dest.with_name("." + dest.name + ".part")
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


def lancer_job(cmd: list[str]) -> str:
    jid = uuid.uuid4().hex[:8]
    job = {"journal": "$ " + " ".join(Path(c).name if "/" in c and i == 1 else c for i, c in enumerate(cmd)) + "\n", "fini": False, "ok": False}
    JOBS[jid] = job

    def run() -> None:
        try:
            p = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
            for ligne in p.stdout:  # type: ignore[union-attr]
                job["journal"] += ligne
                job["journal"] = job["journal"][-20000:]
            p.wait()
            job["ok"] = p.returncode == 0
            construire.construire()
        except Exception as e:
            job["journal"] += f"\nErreur : {e}\n"
        job["journal"] += "\n✓ Terminé\n" if job["ok"] else "\n✗ Échec\n"
        job["fini"] = True

    threading.Thread(target=run, daemon=True).start()
    return jid


class Gestion(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(DOCS), **k)

    def log_message(self, fmt, *args):  # silencieux
        pass

    def _json(self, code: int, data: dict) -> None:
        b = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        chemin = self.path.split("?")[0]
        if chemin.startswith("/api/vrac/"):
            return vrac.gerer(self, "GET", chemin)
        if chemin == "/api/etat":
            return self._json(200, {"studio": True})
        if chemin == "/api/voix/etat":
            return self._json(200, voix_studio.etat())
        if chemin == "/api/rushes":
            d = ROOT.parent / "rushes"
            L = sorted(p.name for p in d.iterdir() if p.suffix.lower() in (".mp4", ".mov", ".m4v", ".webm")) if d.exists() else []
            return self._json(200, {"rushes": L})
        if chemin.startswith("/api/job/"):
            j = JOBS.get(chemin.rsplit("/", 1)[1])
            return self._json(200 if j else 404, j or {"erreur": "inconnu"})
        return super().do_GET()

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        if self.path.split("?")[0].startswith("/api/vrac/"):
            return vrac.gerer(self, "POST", self.path.split("?")[0], n)
        if self.path.split("?")[0] == "/api/rush":
            # Vidéo envoyée par la page « Studio d'enregistrement » (docs/enregistrer.html).
            # L'en-tête personnalisé oblige un site tiers à passer par une requête CORS préalable, que le studio refuse.
            if self.headers.get("X-Machinal") != "rush":
                return self._json(403, {"erreur": "en-tête X-Machinal manquant"})
            from urllib.parse import parse_qs, urlsplit
            try:   # http.server décode l'adresse en latin-1 : on récupère l'UTF-8 d'origine
                brut = self.path.encode("latin-1").decode("utf-8")
            except UnicodeError:
                brut = self.path
            q = parse_qs(urlsplit(brut).query)
            ext = (q.get("ext") or [""])[0]
            ext = ext if ext.startswith(".") else "." + ext
            try:
                f = recevoir_rush(self.rfile, n, (q.get("nom") or [""])[0], ext)
            except ValueError as e:
                self.close_connection = True
                return self._json(400, {"erreur": str(e)})
            return self._json(200, {"ok": True, "fichier": f.name, "taille": f.stat().st_size, "dossier": "~/media-ia/rushes/"})
        if self.path.split("?")[0] in ("/api/voix/prise", "/api/voix/scene", "/api/voix/import"):
            return self._voix_binaire(self.path.split("?")[0], n)
        try:
            corps = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            corps = {}
        chemin = self.path.split("?")[0]
        try:
            if chemin == "/api/sujet":
                slug = nouveau_sujet.creer(titre=corps.get("titre", ""), lien=corps.get("lien", ""), veille_id=corps.get("veille_id", ""))
                construire.construire()
                return self._json(200, {"slug": slug})
            if chemin == "/api/statut":
                if "/" in corps.get("slug", "/") or ".." in corps.get("slug", ""):
                    return self._json(400, {"erreur": "sujet invalide"})
                f = ROOT / "sujets" / corps["slug"] / "sujet.json"
                s = json.loads(f.read_text(encoding="utf-8"))
                s["statut"] = corps["statut"]
                f.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
                construire.construire()
                return self._json(200, {"ok": True})
            if chemin == "/api/action":
                a = corps.get("action")
                if a not in ACTIONS:
                    return self._json(400, {"erreur": "action inconnue"})
                slug = corps.get("slug", "")
                if "/" in slug or ".." in slug:
                    return self._json(400, {"erreur": "sujet invalide"})
                cmd = [c.replace("{slug}", slug) for c in ACTIONS[a]]
                if a == "monter-vraie-voix":
                    voix_studio.id_video(slug)   # ValueError si ce n'est pas une vidéo du moteur
                if a == "decouper-enregistrement":
                    voix_studio.preparer_import(corps.get("import", ""), corps.get("texte", ""))   # valide l'identifiant
                    cmd = [c.replace("{import}", corps["import"]) for c in cmd]
                if a == "facecam":
                    rush = Path(corps.get("rush", "")).name   # uniquement un fichier du dossier rushes/
                    if not rush or not (ROOT.parent / "rushes" / rush).exists():
                        return self._json(400, {"erreur": "rush introuvable dans ~/media-ia/rushes/"})
                    cmd += [str(ROOT.parent / "rushes" / rush), corps.get("titre", ""), corps.get("domaine", "")]
                return self._json(200, {"job": lancer_job(cmd)})
            if chemin == "/api/voix/voixoff":
                # Range et cale les prises d'une vidéo (segments.json), sans lancer le montage.
                video = voix_studio.id_video(corps.get("video", ""))
                return self._json(200, {"job": lancer_job([voix_studio.PY_VOIX, str(ICI / "voix_studio.py"), "voixoff", video])})
        except ValueError as e:
            return self._json(400, {"erreur": str(e)})
        except Exception as e:
            return self._json(500, {"erreur": str(e)})
        return self._json(404, {"erreur": "inconnu"})

    def _voix_binaire(self, chemin: str, n: int):
        """Son envoyé par la page « Enregistrer ma voix » : une prise du corpus, une scène de voix off, ou un long
        enregistrement déjà fait. Tout est rangé sous ~/media-ia/voix/ par outils/voix_studio.py (chemins confinés)."""
        if self.headers.get("X-Machinal") != "voix":   # même garde que /api/rush : un site tiers ne peut pas l'envoyer
            return self._json(403, {"erreur": "en-tête X-Machinal manquant"})
        from urllib.parse import parse_qs, urlsplit
        q = {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
        maxi = {"/api/voix/prise": voix_studio.PRISE_MAX, "/api/voix/scene": voix_studio.SCENE_MAX, "/api/voix/import": voix_studio.IMPORT_MAX}[chemin]
        try:
            if n <= 0 or n > maxi:
                raise ValueError("fichier vide ou trop gros")
            if chemin == "/api/voix/import":
                return self._json(200, {"ok": True, "import": voix_studio.recevoir_import(self.rfile, n, q.get("nom", ""), q.get("ext", ""))})
            octets = self.rfile.read(n)
            if len(octets) != n:
                raise ValueError("envoi interrompu")
            if chemin == "/api/voix/prise":
                return self._json(200, voix_studio.ranger_prise(octets, q.get("id", ""), essai=q.get("essai") == "1"))
            return self._json(200, voix_studio.ranger_scene(octets, q.get("video", ""), q.get("scene", "")))
        except ValueError as e:
            self.close_connection = True
            return self._json(400, {"erreur": str(e)})
        except Exception as e:
            self.close_connection = True
            return self._json(500, {"erreur": str(e)})


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    construire.construire()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), Gestion)
    print(f"Studio ouvert : http://localhost:{port}   (ctrl + C pour fermer)")
    srv.serve_forever()


if __name__ == "__main__":
    main()
