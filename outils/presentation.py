#!/usr/bin/env python3
"""Vidéo de présentation : pose le texte de Paolo (sujets/presentation-machinal/script-paolo.md) sur le gabarit de montage.
Le texte n'est jamais réécrit : chaque paragraphe est repris tel quel. Écrit script.md et texte-a-lire.txt."""
import re, sys
from pathlib import Path
D = Path(__file__).resolve().parent.parent / "sujets" / "presentation-machinal"
src = D / "script-paolo.md"
if not src.exists():
    sys.exit("script-paolo.md n'existe pas encore : rien à faire (le texte est celui de Paolo).")
brut = src.read_text(encoding="utf-8")
paras = [p.strip() for p in re.split(r"\n\s*\n", brut) if p.strip() and not p.strip().startswith("#")]
gab = (D / "gabarit.md").read_text(encoding="utf-8")
tete, *sections = re.split(r"(?m)^(?=## )", gab)
out = [tete]
for i, sec in enumerate(sections):
    if i < len(paras):
        out.append(sec.replace("{{%d}}" % (i + 1), paras[i]))
for j, p in enumerate(paras[len(sections):], 1):  # paragraphes en plus : avant la chute, en écrans de texte
    out.insert(-1, f"## suite{j}\necran: texte\ntexte: (phrase clé de ce paragraphe)\n\n{p}\n\n")
(D / "script.md").write_text("".join(out), encoding="utf-8")
(D / "texte-a-lire.txt").write_text("\n\n".join(paras) + "\n", encoding="utf-8")
mots = sum(len(p.split()) for p in paras)
print(f"{len(paras)} paragraphes, {mots} mots (environ {mots / 2.6:.0f} s). Relis script.md : les titres entre parenthèses sont à remplacer.")
