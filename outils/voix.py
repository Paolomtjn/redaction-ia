"""
« Générer la voix » d'un sujet.

    python outils/voix.py sujets/<slug>

Règle absolue du média : JAMAIS de voix de synthèse générique. Deux cas seulement :

1. Ta vraie voix (recommandé, meilleure qualité) : enregistre-toi en lisant le texte
   (sujets/<slug>/texte-a-lire.txt, créé par cet outil), avec le Dictaphone de l'iPhone ou du Mac,
   puis dépose le fichier dans  ~/media-ia/voix/<slug>.m4a  (ou .wav / .mp3).
   L'outil le nettoie (coupe les bruits graves, réduit le souffle, égalise le volume à -16 LUFS,
   enlève les blancs au début et à la fin) et le range en  sujets/<slug>/voix-vraie.wav.
   Le montage cale alors les sous-titres sur ta voix (Whisper).

2. Ta voix reconstruite par IA (clonage) : seulement si un modèle de TA voix existe dans
   ~/media-ia/modeles/voix/ (il faut 1 à 3 min d'enregistrement propre dans ~/media-ia/voix/echantillons/
   et environ 10 Go libres sur le disque). La vidéo porte alors la mention « voix reconstruite par IA ».

Sans l'un ou l'autre : la vidéo se monte sans voix (texte à l'écran + musique), ce qui est très bien.
Les fichiers de voix ne vont JAMAIS en ligne (.gitignore).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOIX = ROOT.parent / "voix"
MODELES = ROOT.parent / "modeles" / "voix"
sys.path.insert(0, str(ROOT / "outils"))


def texte_a_lire(dossier: Path) -> Path | None:
    import script_md
    sc = dossier / "script.md"
    if not sc.exists():
        return None
    p = script_md.lire(sc)
    lignes = [f"À lire à voix haute — {p['meta'].get('titre', dossier.name)}",
              f"({p['mots']} mots, environ {p['duree']:.0f} s. Ton posé, phrases courtes, souris un peu. Une respiration entre chaque bloc.)", ""]
    for b in p["blocs"]:
        lignes += [f"[{b['partie']}]", b["voix"].replace("**", "").replace("==", ""), ""]
    out = dossier / "texte-a-lire.txt"
    out.write_text("\n".join(lignes), encoding="utf-8")
    return out


def nettoyer(brut: Path, sortie: Path) -> None:
    filtre = ("highpass=f=75,lowpass=f=15000,afftdn=nf=-25,"
              "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.15,"
              "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.3,areverse,"
              "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,loudnorm=I=-16:TP=-1.5:LRA=9")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(brut), "-af", filtre, "-ar", "44100", "-ac", "1", str(sortie)], check=True)


def main(dossier: Path) -> int:
    dossier = dossier.resolve()
    slug = dossier.name
    t = texte_a_lire(dossier)
    if t:
        print(f"Texte à lire prêt : sujets/{slug}/texte-a-lire.txt\n")
    bruts = [p for ext in ("m4a", "wav", "mp3", "aac", "flac", "ogg") for p in (VOIX / f"{slug}.{ext}", dossier / f"voix-brute.{ext}") if p.exists()]
    if bruts:
        print(f"• Enregistrement trouvé : {bruts[0].name} → nettoyage…")
        nettoyer(bruts[0], dossier / "voix-vraie.wav")
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(dossier / "voix-vraie.wav")],
                                 capture_output=True, text=True).stdout or 0)
        print(f"✓ Ta voix est prête ({d:.0f} s) : sujets/{slug}/voix-vraie.wav (reste sur le Mac, jamais en ligne).")
        print("  Étape suivante : « Monter la vidéo ».")
        return 0
    if MODELES.exists() and any(MODELES.iterdir()):
        print("Un modèle de voix existe dans modeles/voix/, mais aucun moteur de clonage n'est installé sur ce Mac")
        print("(disque trop plein cette nuit). Voir MODE_EMPLOI.md, rubrique « La voix ».")
        return 0
    print("Pas encore de voix pour ce sujet. Deux possibilités :")
    print(f"  1. Le plus simple et le plus beau : lis le texte (sujets/{slug}/texte-a-lire.txt) dans le Dictaphone,")
    print(f"     dépose le fichier dans ~/media-ia/voix/{slug}.m4a, puis reclique sur « Générer la voix ».")
    print("  2. Sinon, la vidéo se monte sans voix (texte + musique) : clique directement sur « Monter la vidéo ».")
    print("Jamais de voix de synthèse générique : c'est la règle du média.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    sys.exit(main(Path(sys.argv[1])))
