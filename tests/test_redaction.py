"""
Tests automatiques de la Rédaction. Rapides (quelques secondes), sans réseau, sans Chrome.

    ../.venv/bin/python -m unittest discover tests -v      (depuis redaction-ia/)
    ou : ./tests.sh

Ce qu'ils vérifient : la sécurité du dépôt (aucune voix, aucun rush, aucune clé), la validité des
données de la plateforme, les règles éditoriales (2 sources par fait, durée des scripts), et les
petites fonctions délicates (sous-titres, traduction, classement par domaine).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for d in ("outils", "video", "veille"):
    sys.path.insert(0, str(ROOT / d))


class Securite(unittest.TestCase):
    """Ce qui ne doit JAMAIS être dans le dépôt public."""

    def fichiers_suivis(self) -> list[str]:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        return out.splitlines()

    def test_aucune_voix_ni_rush(self):
        interdits = re.compile(r"(\.wav|\.m4a|\.flac|\.aac|voix-vraie|voix_|^voix/|rushes/|\.pt$|\.safetensors$|\.onnx$)", re.I)
        # exceptions : les effets sonores synthétisés (aucune voix) et le code des outils
        fautifs = [f for f in self.fichiers_suivis() if interdits.search(f) and not f.startswith("motion/public/sons/") and not f.endswith(".py")]
        self.assertEqual(fautifs, [], f"Fichiers de voix/rush/modèle suivis par git : {fautifs}")

    def test_aucun_secret(self):
        motif = re.compile(r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN (RSA|OPENSSH) PRIVATE KEY)")
        for f in self.fichiers_suivis():
            p = ROOT / f
            if p.suffix in (".mp4", ".jpg", ".png", ".mp3", ".zip", ".ttf", ".pdf") or not p.is_file():
                continue
            try:
                texte = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            self.assertIsNone(motif.search(texte), f"Ce qui ressemble à une clé secrète dans {f}")

    def test_gitignore_protege_les_voix(self):
        gi = (ROOT / ".gitignore").read_text(encoding="utf-8")
        for motif in ("*.wav", "*.m4a", "rushes/", "voix"):
            self.assertIn(motif, gi)

    def test_pages_non_indexees(self):
        for page in list((ROOT / "docs").glob("*.html")) + list((ROOT / "docs" / "da").glob("*.html")):
            self.assertIn('name="robots"', page.read_text(encoding="utf-8"), f"{page.name} sans noindex")


class Donnees(unittest.TestCase):
    def test_json_valides(self):
        for f in (ROOT / "docs" / "data").glob("*.json"):
            with self.subTest(fichier=f.name):
                json.loads(f.read_text(encoding="utf-8"))

    def test_videos_existent(self):
        sujets = json.loads((ROOT / "docs" / "data" / "sujets.json").read_text(encoding="utf-8"))["sujets"]
        for s in sujets:
            v = s.get("video")
            if not v:
                continue
            with self.subTest(sujet=s["slug"]):
                if not v["mp4"].startswith(("http://", "https://")):  # vidéos publiées en release GitHub : pas de fichier local
                    f = ROOT / "docs" / v["mp4"].split("?")[0]  # version web servie par GitHub Pages
                    self.assertTrue(f.exists())
                    self.assertLess(f.stat().st_size, 26_000_000, "version web trop lourde")
                    self.assertNotIn("vraie", v["mp4"])  # jamais la vraie voix en ligne
                self.assertTrue((ROOT / "docs" / v["cover"]).exists())
                for c in v.get("carrousel", []):
                    self.assertTrue((ROOT / "docs" / c).exists())


class Editorial(unittest.TestCase):
    """Les règles du média, vérifiées sur chaque sujet."""

    def sujets(self):
        for d in sorted((ROOT / "sujets").iterdir()):
            if (d / "sujet.json").exists():
                yield d, json.loads((d / "sujet.json").read_text(encoding="utf-8"))

    def test_faits_verifies_ont_deux_sources(self):
        for d, s in self.sujets():
            for fa in s.get("faits", []):
                if fa.get("verifie"):
                    with self.subTest(sujet=d.name, fait=fa["fait"][:60]):
                        self.assertGreaterEqual(len(set(fa.get("sources", []))), 2)

    def test_au_moins_deux_medias(self):
        for d, s in self.sujets():
            if s.get("origine") in ("essai", "facecam", "presentation") or s.get("statut") == "idee":
                continue
            with self.subTest(sujet=d.name):
                self.assertGreaterEqual(len({x.get("media") for x in s.get("sources", [])}), 2)

    def test_durees_des_scripts(self):
        import script_md
        for d, s in self.sujets():
            sc = d / "script.md"
            if not sc.exists():
                continue
            p = script_md.lire(sc)
            with self.subTest(sujet=d.name):
                if p["meta"].get("format") == "breaking":
                    self.assertLessEqual(p["mots"], 60)
                elif s.get("origine") == "presentation":
                    self.assertLessEqual(p["mots"], 200)
                else:
                    self.assertTrue(200 <= p["mots"] <= 420, f"{p['mots']} mots")
                for b in p["blocs"]:
                    self.assertTrue(b["voix"], f"bloc {b['partie']} sans texte")
                    self.assertNotIn("À ÉCRIRE", b["voix"])


class SousTitres(unittest.TestCase):
    def test_ponctuation_collee(self):
        import monter
        mots = [m["mot"] for m in monter.mots_de("Il a dit « bonjour » : **vraiment** ?")]
        self.assertIn("« bonjour » :", mots)
        self.assertEqual(mots[-1], "vraiment ?")

    def test_mot_cle_sans_ponctuation(self):
        import monter
        m = monter.mots_de("rien n'est **prouvé** :")[-1]
        self.assertTrue(m["cle"])
        self.assertIn('<span class="kk">prouvé</span>', monter.mot_html(m))
        self.assertNotIn(":</span>", monter.mot_html(m))

    def test_morceaux_courts_et_sans_petit_mot_final(self):
        import monter
        texte = ("Entre septembre 2025 et septembre 2026, les appels au 15 ont nettement augmenté dans de nombreux Samu. "
                 "Deux d'entre eux ont ouvert des enquêtes internes. Et le ministère de la Santé a contacté Google pour qu'il ne renvoie plus vers le 15.")
        mots = monter.mots_de(texte)
        for g in monter.morceaux(mots):
            ligne = " ".join(mots[i]["mot"] for i in g)
            self.assertLessEqual(len(ligne), 40, ligne)
            if len(g) > 1:
                self.assertNotIn(mots[g[-1]]["mot"].lower(), monter.PETITS, ligne)


class Facecam(unittest.TestCase):
    def test_prises_ratees(self):
        import facecam
        def w(t, a):
            return {"mot": t, "debut": a, "fin": a + 0.3}
        mots = [w("Aujourd'hui", 0), w("on", 0.4), w("parle", 0.8),                       # prise ratée…
                w("Aujourd'hui", 3), w("on", 3.4), w("parle", 3.8), w("d'IA.", 4.2),      # …reprise juste après
                w("Ça", 8), w("change", 8.4), w("tout.", 8.8), w("Je", 10), w("recommence.", 10.4),
                w("Ça", 12), w("change", 12.4), w("beaucoup.", 12.8)]
        segs = facecam.segments_a_garder(mots, 20)
        self.assertEqual(len(segs), 2)
        self.assertTrue(segs[0][0] > 2.5 and segs[1][0] > 11.5)

    def test_apostrophes_recollees(self):
        import facecam
        r = facecam.recoller([{"mot": "l", "debut": 0, "fin": .1}, {"mot": "'école", "debut": .1, "fin": .5}, {"mot": "peut", "debut": .6, "fin": .8}, {"mot": "-être", "debut": .8, "fin": 1}])
        self.assertEqual([m["mot"] for m in r], ["l’école", "peut-être"])


class Veille(unittest.TestCase):
    def test_detection_anglais(self):
        from traduction import est_anglais
        self.assertTrue(est_anglais("OpenAI releases a new model for schools"))
        self.assertFalse(est_anglais("L'IA arrive à l'école"))

    def test_casse_des_titres(self):
        from traduction import phrase_normale
        r = phrase_normale("Teachers Struggle As Students Use AI").split()
        self.assertEqual((r[0], r[2], r[4], r[5]), ("Teachers", "as", "use", "AI"))  # mots courants en minuscules, sigles intacts

    def test_noms_de_marque(self):
        from traduction import corriger
        self.assertEqual(corriger("Getty perd contre Stabilité IA ; Caractère.IA et Anthropique"), "Getty perd contre Stability AI ; Character.AI et Anthropic")

    def test_classement(self):
        import run
        def dom(titre, resume=""):
            return run.classify({"titre": titre, "resume": resume, "type": "presse"})[0]
        self.assertEqual(dom("AI tutors arrive in French schools", "Teachers and students use chatbots in class"), "ecole")
        self.assertEqual(dom("Data centers drain water and electricity", "The carbon emissions of AI"), "planete")
        self.assertNotEqual(dom("L'émission de télévision parle d'IA"), "planete")


class Outils(unittest.TestCase):
    def test_sujet_depuis_issue(self):
        """Un sujet proposé depuis le téléphone (issue GitHub) devient une fiche, sans réseau."""
        import os
        import tempfile
        import nouveau_sujet
        avant = nouveau_sujet.SUJETS
        with tempfile.TemporaryDirectory() as tmp:
            nouveau_sujet.SUJETS = Path(tmp)
            try:
                os.environ.update({"ISSUE_TITLE": "[Sujet] Les profs face aux devoirs écrits par l'IA", "ISSUE_NUMBER": "12",
                                   "ISSUE_BODY": "Titre, lien(s), angle :\nhttps://www.lemonde.fr/pixels/article/x.html\nAngle : ce que ça change pour les notes"})
                slug = nouveau_sujet.depuis_issue()
                fiche = json.loads((Path(tmp) / slug / "sujet.json").read_text(encoding="utf-8"))
            finally:
                nouveau_sujet.SUJETS = avant
        self.assertEqual(fiche["titre"], "Les profs face aux devoirs écrits par l'IA")
        self.assertEqual(fiche["statut"], "idee")
        self.assertIn("lemonde.fr", json.dumps(fiche["sources"]))

    def test_slug(self):
        from nouveau_sujet import slugifier
        self.assertEqual(slugifier("L'IA de Google fait-elle déborder le Samu ?"), "ia-google-fait-elle-deborder-samu")


if __name__ == "__main__":
    unittest.main(verbosity=2)


class Vrac(unittest.TestCase):
    """Le Vrac (outils/vrac.py) : noms sûrs, étiquettes proposées, accès confiné."""

    def test_noms_surs(self):
        import vrac
        self.assertEqual(vrac.nettoyer_nom("../../etc/passwd"), "passwd")
        self.assertEqual(vrac.nettoyer_nom("..\\..\\x.mp4"), "x.mp4")
        self.assertFalse(vrac.nettoyer_nom(".hidden.JPG").startswith("."))
        self.assertTrue(vrac.nettoyer_nom("photo é 1.JPG").endswith(".jpg"))

    def test_acces_confine(self):
        import vrac
        for mauvais in ("../studio.sh", "a/b.txt", "", ".rangement.json", "x\x00"):
            with self.assertRaises(ValueError):
                vrac.fichier_vrac(mauvais)

    def test_etiquettes(self):
        import vrac
        self.assertEqual(vrac.proposer(Path("IMG_1.jpg"), 10), ("matière", "matieres"))
        self.assertEqual(vrac.proposer(Path("plan.mp4"), 10), ("b-roll", "broll"))
        self.assertEqual(vrac.proposer(Path("rush-facecam.mov"), 10), ("rush", "rushes"))
        self.assertEqual(vrac.proposer(Path("Nouvel enregistrement.m4a"), 10), ("voix", "voix"))
        self.assertEqual(vrac.proposer(Path("bruit-papier.wav"), 10), ("son", "sons"))
        self.assertEqual(vrac.proposer(Path("lien.url"), 10), ("idée", "idees"))
        self.assertEqual(vrac.proposer(Path("rapport.pdf"), 10), ("document", "documents"))

    def test_destinations_sous_media_ia(self):
        import vrac
        for sous, _ in vrac.DESTINATIONS.values():
            self.assertNotIn("..", sous)
            self.assertFalse(sous.startswith("/"))

    def test_vrac_hors_du_depot(self):
        import vrac
        self.assertNotIn(vrac.ROOT, vrac.VRAC.resolve().parents)
        self.assertIn("vrac/", (ROOT / ".gitignore").read_text().splitlines())
