#!/bin/bash
# Voix reconstruite (Chatterbox Multilingual) pour une vidéo : motion/outils/voix.sh <video> [options de voix_clone.py]
# Entrée : motion/videos/<video>.narration.json ; sortie : motion/public/voix/<video>/ (exclu de git, jamais publié)
# Génère 2 scènes par processus : le modèle sur le GPU du Mac grossit en mémoire au fil des phrases,
# relancer le processus libère la mémoire (sinon le swap remplit le disque).
set -e
cd "$(dirname "$0")/.."
V="$1"; shift
PY="$HOME/media-ia/travail/venv-voix/bin/python"
# DOSSIER_VOIX=public/voix-tons pour un essai à côté de la voix en place
OUT="${DOSSIER_VOIX:-public/voix}/$V"; mkdir -p "$OUT"
TMP=$(mktemp -d "$OUT/lot.XXXX")
N=$(python3 -c "import json;print(len(json.load(open('videos/$V.narration.json'))))")
for ((i=0; i<N; i+=2)); do
  python3 -c "import json;d=json.load(open('videos/$V.narration.json'));json.dump(d[$i:$i+2],open('$TMP/entree.json','w'),ensure_ascii=False)"
  mkdir -p "$TMP/l$i"
  "$PY" ../video/voix_clone.py "$TMP/entree.json" "$TMP/l$i/" --decalage "$i" --total "$N" "$@"
done
python3 - "$TMP" "$OUT" <<'PY'
import json, sys, glob, os, shutil
tmp, out = sys.argv[1:]
segs = []
for d in sorted(glob.glob(f"{tmp}/l*"), key=lambda x: int(x.rsplit('l', 1)[1])):
    for s in json.load(open(f"{d}/segments.json")):
        f = os.path.basename(s["fichier"])
        shutil.move(f"{d}/{f}", f"{out}/{f}")
        s["fichier"] = f"{out}/{f}"
        segs.append(s)
json.dump(segs, open(f"{out}/segments.json", "w"), ensure_ascii=False, indent=1)
shutil.rmtree(tmp)
print(f"{len(segs)} segments, {sum(s['duree'] for s in segs):.1f} s de voix")
PY
