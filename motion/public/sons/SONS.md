# Banque de sons de Machinal

Créations originales, générées par `motion/outils/sons.py` (synthèse numpy/scipy, graines fixes : relancer le script redonne exactement les mêmes fichiers). Licence : création originale du média, usage libre.

Format : WAV 48 kHz, stéréo, 16 bits. Crête normalisée à **-6 dBFS** (room-tone : -36 dBFS RMS). Fondu de 5 ms en entrée et 20 ms en sortie, aucun écrêtage. Tous les sons passent par la **même petite pièce** (réverbération courte, RT60 ≈ 0,4 s) : ils sonnent comme un seul lieu.

Plusieurs variantes par catégorie : les tirer au hasard ou en rotation pour qu'aucun son ne revienne à l'identique dans une vidéo. Varier aussi le volume de ±2 dB.

## Volume conseillé

Les valeurs sont un **gain à appliquer au fichier** (dans Remotion, `volume = 10 ** (dB / 20)`), en supposant une voix mixée vers -16 LUFS avec des crêtes vers -3 dBFS. Règle générale : on doit sentir les sons, pas les entendre. Sous la voix, rester sur la valeur « sous la voix » ; dans les silences, on peut remonter de 4 à 6 dB.

| Catégorie | Fichiers | Durée | Usage conseillé | Gain sous la voix | Gain hors voix |
|---|---|---|---|---|---|
| Souffle | `whoosh-1` … `whoosh-5` | 0,60 à 0,87 s | Transition entre deux plans, entrée d'une carte ou d'un titre. Pic d'énergie au milieu du son : caler ce pic sur la coupe (démarrer environ 0,3 s avant). Panoramique léger (gauche→droite pour 1, 3, 5 ; droite→gauche pour 2, 4). | -20 dB | -14 dB |
| Clic | `clic-1` … `clic-6` | 0,22 à 0,25 s | Apparition d'un mot, d'un chiffre, d'une puce. 1 à 4 : tick de bois ; 5 et 6 : pichenette papier/carton, plus mats. Pas plus d'un clic toutes les 0,3 s. | -24 dB | -18 dB |
| Feutre | `feutre-1` … `feutre-4` | 0,60 à 1,10 s | Trait, soulignement, entourage, flèche qui se dessine. 1 et 3 : un trait ; 2 : deux traits ; 4 : trois traits courts (hachures, coche). Caler le début sur le premier pixel du trait. | -22 dB | -16 dB |
| Papier | `papier-1` … `papier-4` | 0,39 à 0,90 s | 1 : feuille posée à plat ; 2 : feuille glissée sur la table ; 3 : page qui tourne ; 4 : petite liasse posée (plus mat). Entrée d'un document, d'une citation, d'une coupure de presse. | -20 dB | -14 dB |
| Montée | `riser-1` … `riser-3` | 1,6 / 2,0 / 2,8 s | Montée de tension avant une révélation. S'arrête net : caler la fin exactement sur la coupe ou sur l'impact. À utiliser au plus une fois par vidéo. | -22 dB | -15 dB |
| Impact | `impact-1` … `impact-3` | 1,8 à 2,8 s (énergie utile ≈ 0,6 s) | Chiffre fort, phrase choc, fin de montée. Surtout du grave (40-80 Hz) : peu audible sur un téléphone, il se sent plus qu'il ne s'entend. Une à deux fois par vidéo maximum. | -16 dB | -10 dB |
| Machine à écrire | `machine-1` (7 frappes), `machine-2` (10 frappes + clochette + retour chariot), `machine-3` (12 frappes + clochette + retour chariot) | 1,3 / 2,4 / 2,4 s | Texte qui s'écrit, citation, date, nom d'un document officiel. Sur un texte court, couper le fichier après les frappes (avant la clochette, vers 1,5 s). | -24 dB | -18 dB |
| Compteur | `compteur-1`, `compteur-2` | 1,5 / 2,1 s | Chiffre qui défile (de 0 à N). Défile vite puis ralentit et se pose sur un dernier cran. Caler le dernier cran sur l'arrivée du chiffre final (1,22 s pour le 1, 1,86 s pour le 2). | -26 dB | -20 dB |
| Tampon | `tampon-1`, `tampon-2` | 0,33 / 0,58 s | Tampon « VRAI », « FAUX », « SOURCE », sceau, verdict. 2 : encreur puis papier (le coup principal arrive à 0,26 s). | -20 dB | -14 dB |
| Ambiance | `room-tone` | 10 s, boucle parfaite | Pièce calme, très légère, sous toute la vidéo : évite le « vide numérique » entre les phrases. Boucle sans couture (pas de fondu dans le fichier : faire le fondu d'entrée et de sortie dans le montage, 0,5 s). | -6 dB (fichier déjà à -36 dBFS RMS) | -6 dB |

## Repères de mixage

- Musique sous la voix : environ -24 à -28 dB sous la voix (ducking), remonter de 6 dB dans les respirations.
- Ne jamais empiler plus de deux effets à la fois. Souffle + papier ou feutre + clic, oui ; souffle + montée + impact + clic, non.
- Le grave des impacts et de la montée s'additionne avec la basse de la musique : baisser la musique de 3 dB pendant 0,5 s autour d'un impact.
- Régénérer la banque : `uv run --with numpy --with scipy --with matplotlib python motion/outils/sons.py --controle ../travail/sons` (le second argument produit un spectrogramme PNG par catégorie).
