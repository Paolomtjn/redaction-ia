# Vidéo de présentation de Machinal (la vidéo épinglée)

**Le texte est celui de Paolo.** Il le dépose ici sous le nom `script-paolo.md` (texte simple, un paragraphe par idée,
une ligne vide entre deux paragraphes). Rien n'est écrit à sa place : `gabarit.md` ne contient que la structure du montage.

## Quand `script-paolo.md` existe

```bash
cd ~/media-ia/redaction-ia
../.venv/bin/python outils/presentation.py          # → script.md + texte-a-lire.txt (le texte de Paolo, tel quel)
```

L'outil pose les paragraphes de Paolo, dans l'ordre, sur les sections du gabarit (accroche, qui, quoi, méthode,
transparence, chute ; les paragraphes en plus deviennent des écrans de texte, ceux qui manquent sont retirés).
Il faut ensuite relire `script.md` : les titres entre parenthèses sont à remplacer par les mots de Paolo.

## Version (a) : facecam (la meilleure pour une présentation)
1. Studio → « Enregistrer » (`./studio.sh`, page Studio d'enregistrement) : choisir le sujet « Vidéo épinglée », le prompteur
   affiche `texte-a-lire.txt` découpé par paragraphes. Le rush arrive dans `~/media-ia/rushes/`.
2. Bouton « Monter ma facecam » (ou `./facecam.sh <rush> presentation-machinal`) : coupe des blancs et des prises ratées,
   recadrage 9:16, sous-titres, bandeau « Paolo · Machinal », carton de fin.

## Version (b) : voix off + motion design
- Avec la vraie voix : page « Enregistrer ma voix » → onglet « Voix off d'une vidéo » → sujet « Vidéo épinglée »
  (une prise par scène, 5 minutes), puis « Monter la vidéo avec ma voix ».
- Sans enregistrement : `motion/outils/voix.sh presentation-machinal` (voix reconstruite), puis
  `python3 motion/outils/depuis_script.py presentation-machinal && motion/outils/rendre.sh presentation-machinal`.

## Ce que la vidéo doit dire (demande de Paolo)
Ce qu'est ce compte, pourquoi il existe, ce qu'on y trouve (les domaines, le ton, les sources vérifiées), et la
transparence sur l'IA : veille et montage automatisés, voix reconstruite par moments, mais un humain derrière,
Paolo, étudiant en journalisme, qui choisit, vérifie et signe. 45 à 75 secondes, accroche forte, chute qui donne envie de s'abonner.
