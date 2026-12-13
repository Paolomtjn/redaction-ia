# Ta vraie voix sur les 6 vidéos, la matière d'impression, des personnages dessinés, et un test à l'aveugle à écouter

> Nuit du 12 au 13 décembre. Deux reproches hier soir : la voix qui n'a pas tes tons, et un fond qui fait encore « IA ». Ce matin : les 6 vidéos existent avec **ta vraie voix** (sur ton Mac seulement), elles ont du papier, de la trame, de vraies photos, des plans d'archives et des personnages dessinés, et un test à l'aveugle de 30 paires t'attend. Une chose à savoir d'abord : la nuit a été coupée de 01h28 à 05h50 par la limite d'utilisation de Claude. Tout n'est pas fait.

## En 6 lignes

1. **Ta vraie voix** : ta lecture de 23 minutes est découpée par vidéo et par scène. Les 6 vidéos sont montées avec elle, dans `~/media-ia/videos-vraie-voix/` (jamais en ligne). C'est la référence pour juger tout le reste.
2. **La voix reconstruite** : j'ai mesuré trois méthodes sur 10 de tes phrases. Ton diagnostic est confirmé : le timbre y est, pas les tons. Choisir une référence par ton **ne règle pas** le problème. La seule méthode qui garde tes intonations est celle où tu parles toi-même (conversion de voix).
3. **Le test à l'aveugle** : 30 paires « ta vraie voix / voix reconstruite » dans `~/media-ia/voix/test-aveugle/`. Dis laquelle est la vraie.
4. **La texture** : fond en vrai papier photographié, trame d'impression, encre inégale, défaut de repérage, feuilles déchirées à la main, vrais bruitages (papier, feutre, scotch, tampon), bruit de pièce sous la voix.
5. **Du vrai dans l'image** : photos libres de droits créditées, plans filmés d'archives du domaine public en inserts d'une seconde, et des **personnages dessinés** en papier découpé (20 personnages, 8 décors), animés par le moteur.
6. **La plateforme** : navigation en haut, page **« Enregistrer ma voix »**, module **« Vrac »**.

## Les vidéos (à regarder)

Versions en ligne, avec la voix reconstruite, la nouvelle matière, les photos et les personnages :

- **ChatGPT, l'eau et l'électricité** (la vidéo poussée au maximum : ingénieure dans le data center, riverains devant la rivière) : [regarder](https://github.com/Paolomtjn/redaction-ia/releases/download/videos-machinal/chatgpt-eau-electricite.mp4)
- **Le Samu et l'IA de Google** (salle de régulation) : [regarder](https://github.com/Paolomtjn/redaction-ia/releases/download/videos-machinal/samu-ia-google.mp4)
- **Getty contre Stability AI** (le juge au tribunal) : [regarder](https://github.com/Paolomtjn/redaction-ia/releases/download/videos-machinal/getty-stability-droit-auteur.mp4)
- **Quand l'IA prévient la police** : [regarder](https://github.com/Paolomtjn/redaction-ia/releases/download/videos-machinal/ia-previent-police.mp4)
- **Les jouets IA** (la mère dans la chambre) : [regarder](https://github.com/Paolomtjn/redaction-ia/releases/download/videos-machinal/jouets-ia-enfants.mp4)
- **Présidentielle : 42 % ou un quart ?** (nouvelle, restée en plan hier soir ; le bureau de vote) : [regarder](https://github.com/Paolomtjn/redaction-ia/releases/download/videos-machinal/presidentielle-ia-electeurs.mp4)

Sur ton Mac seulement :

- **Les 6 vidéos avec ta vraie voix** : dossier `~/media-ia/videos-vraie-voix/` (fichiers `…-vraie.mp4`).
- **L'avant / après texture** (3 plans de l'eau) : `~/media-ia/revue-claude/avant-apres-texture-eau.jpg`.
- **L'eau avec la voix reconstruite « réglée par ton »** : `~/media-ia/travail/rendus-motion/chatgpt-eau-electricite-tons.mp4`, à comparer avec la version en ligne et avec ta vraie voix. C'est un essai brut : il y a au moins un raté (un « Euh… » ajouté par la machine dans la première scène).

## Ta voix : ce que j'ai trouvé

**Ta lecture.** Tu as lu les textes longs (2 300 mots) en improvisant, et c'est ce qui rend ta voix vivante. Mais monté tel quel, ça donnait des vidéos de 2 min 10 à 3 min 20, et quelques phrases improvisées étaient fausses ou risquées. J'ai donc fait un **montage court** : pour chaque scène, je garde tes phrases propres qui correspondent à la vidéo (98 à 139 secondes par vidéo). Le détail de ce que j'ai coupé, et pourquoi, est dans `JOURNAL.md` et dans `~/media-ia/voix/lecture/decisions.md`.

**Limite importante : je ne peux pas écouter.** Les raccords sont faits dans les silences et contrôlés par mesure, pas à l'oreille. Si une coupe s'entend, dis-moi dans quelle vidéo et à quel moment.

**Les trois méthodes, mesurées sur 10 phrases** (comparées à ta vraie prise de la même phrase) :

| Méthode | Timbre (0 à 1) | Intonation (ressemblance de la mélodie, 0 à 1) |
|---|---|---|
| Conversion de voix : ta vraie prise repassée dans le modèle | 0,91 | 0,94 |
| Voix reconstruite, une seule référence (hier soir) | 0,84 | 0,30 |
| Voix reconstruite, une référence par ton (accroche, explication, chiffre, question, chute) | 0,85 | 0,23 |
| Voix reconstruite, puis repassée dans un modèle entraîné sur ta voix (Seed-VC, essai de 07h30, 6 phrases seulement) | 0,89 | 0,44 |

Ce que ça veut dire : une machine qui lit un texte **invente** la mélodie de la phrase, quelle que soit la référence qu'on lui donne. Avec les outils gratuits qui tournent sur ton Mac, je n'ai pas trouvé de synthèse qui retrouve tes tons. La conversion de voix les garde, mais elle a besoin que tu lises : elle sert à nettoyer et homogénéiser une prise faite vite, pas à t'éviter de parler.

**Ma recommandation** : pour les vidéos qui comptent, **ta vraie voix**. La page « Enregistrer ma voix » est faite pour que ça prenne 5 minutes par vidéo. La voix reconstruite reste le plan B des jours sans temps, avec la mention à l'écran et en description.

**L'entraînement sur ta voix, essayé en fin de nuit** (Seed-VC, sur 15 minutes de ta lecture). Ton Mac n'a pas tenu : la mémoire a saturé au bout de dix minutes et j'ai arrêté au tiers de l'entraînement prévu. Le résultat partiel va dans le sens attendu : le timbre se rapproche du tien (0,89 contre 0,84), la mélodie reste celle de la machine. Les 6 phrases sont à écouter dans `~/media-ia/voix/essais/D-seed-vc/` ; elles ne sont pas dans le test à l'aveugle. Toutes les licences vérifiées (seuls les modèles autorisés en usage commercial sont utilisés) sont dans `~/media-ia/voix/METHODES.md`.

## Ce que tu dois faire

1. **Regarder l'eau avec ta vraie voix** (`videos-vraie-voix/chatgpt-eau-electricite-vraie.mp4`), puis la version en ligne. C'est la comparaison la plus parlante.
2. **Faire le test à l'aveugle** (10 minutes, au casque). Dans le Terminal : `cd ~/media-ia/voix/test-aveugle && python3 -m http.server 8777`, puis ouvre `http://localhost:8777/ecouter.html`. La page compte toute seule, méthode par méthode.
3. **Dire si les personnages te plaisent** (le style, pas seulement l'idée) avant que je les décline davantage. La planche : `~/media-ia/revue-claude/personnages-planche-0118.jpg`.
4. **Écrire ton script de présentation** dans `redaction-ia/sujets/presentation-machinal/script-paolo.md`. Je ne l'ai pas écrit à ta place, comme convenu ; le gabarit de montage (facecam et voix off) est prêt, le mode d'emploi est dans `LISEZMOI.md` du même dossier.
5. **Photographier tes matières** (10 minutes) : la liste est dans `~/media-ia/matieres/A_PHOTOGRAPHIER.md`. Tant que le dossier est vide, le papier vient d'une banque libre (CC0).
6. **Filmer quelques plans et enregistrer le bruit de ta chambre** : la liste est dans `~/media-ia/broll/A_FILMER.md`. Tes plans passeront avant les archives de 1950.
7. **Relancer le Studio** (`./studio.sh`) pour voir les pages « Enregistrer ma voix » et « Vrac » : celui qui tourne depuis hier ne les connaît pas.

## Ce qui a changé dans le moteur

- **Matière** : papier photographié sous l'encre bleu nuit, trame de demi-teintes à la place du dégradé, masque d'encre et défaut de repérage sur les gros caractères, poussières, exposition qui respire. Les coupures de presse sont déchirées à la main et se posent avec un léger dépassement, l'ombre suit.
- **Photos libres** : `outils/photos.py` cherche sur Wikimedia Commons, Openverse, la NASA et la Library of Congress, vérifie la licence, propose 2 ou 3 photos par scène, garde auteur, licence et lien. Le crédit s'affiche sur la photo quand la licence l'exige et figure toujours en description. Traitements : plein cadre en bandes, collage scotché, bichromie tramée, « photo d'illustration » quand la photo ne montre pas le lieu exact.
- **Plans filmés** : 14 archives du domaine public (collection Prelinger), en inserts d'une seconde, étalonnés en bichromie. Une vraie rotative tourne derrière le nom Machinal au carton de fin.
- **Personnages** : tout est dessiné et animé par le moteur (aucune image générée). Ils clignent des yeux, respirent, marchent, pointent, doutent, refusent. Un écran générique « personnages » permet d'en mettre dans n'importe quelle vidéo depuis les réglages. Ton dépôt Contre-pied a été consulté en lecture seule (rien modifié, copie supprimée) : les portraits des agents n'y sont pas, mais la méthode du « Dessinateur » (illustrations écrites par du code) est la même que la nôtre. Notes : `~/media-ia/matieres/illustrations/METHODE_CONTRE_PIED.md`.
- **Vraie voix dans le montage** : `motion/outils/rendre.sh <video> --voix vraie` monte ta voix exactement comme la voix reconstruite. Les animations se calent sur tes mots.
- **Sous-titres** : une page de sous-titres ne chevauche plus deux scènes.
- **Deux défauts corrigés en fin de nuit**, vus sur les planches : la coupure de presse qui descendait sur les sous-titres pendant la première seconde (le chevauchement que tu avais signalé), et sur la carte du Samu, les étiquettes de Toulouse et de Marseille qui se recouvraient. Samu, jouets, présidentielle, police et Getty ont été re-rendues et republiées avec ces corrections entre 08h30 et 08h53 ; j'ai contrôlé les images du Samu et des jouets, pas celles des trois dernières. L'eau en ligne date de 06h16, sans ce correctif.

## Ce qui a changé sur la plateforme

- **Navigation en haut**, fixée, sur toutes les pages, y compris en mode studio et sur téléphone.
- **« Enregistrer ma voix »** (Outils, en mode studio) : des textes à lire classés par ton avec leur consigne, un vumètre, un verdict après chaque prise (bruit, volume, saturation), une jauge vers 20 à 30 minutes. Et l'onglet « Voix off d'une vidéo » : une prise par scène, puis « Monter la vidéo avec ma voix ». Testée avec un faux micro, **pas encore avec ton Rode**.
- **« Vrac »** : tu glisses n'importe quoi, tu colles un lien ou une note ; chaque élément reçoit une étiquette et une destination proposées ; « Ranger » copie, rien n'est jamais supprimé. En ligne, seule la liste de ce que tu as marqué public apparaît. Ton dossier `vrac/` était vide ce matin.

## Ce qui n'est pas fait, ou pas vérifié

- **4 h 20 perdues cette nuit** : la première session avait lancé trop d'agents à la fois et a épuisé la limite d'utilisation à 01h28. Depuis 05h50, j'ai travaillé avec 2 agents au plus, sur un modèle moins coûteux.
- **Le test du doute** scène par scène n'a été mené à fond que sur la vidéo de l'eau. Les cinq autres ont reçu la matière, une scène à personnages, des photos et un insert filmé, mais leurs écrans « liste » et « chiffre » ressemblent encore à des gabarits.
- **La vidéo de présentation** attend ton texte.
- **Les voix reconstruites des 6 vidéos en ligne** sont celles d'hier soir (méthode à une référence). Seule la scène 6 de la présidentielle a été refaite ce matin (« aides au vote » était mal articulé) ; d'après la transcription automatique le passage est maintenant correct, à vérifier à l'oreille.
- **Sous-titres** : Getty, police, l'eau et le Samu (vraie voix) ont été re-rendues avec le réglage « une page par scène ». Les quatre autres vidéos en vraie voix ont l'ancien réglage : quelques pages de sous-titres restent à cheval sur deux scènes.
- **Le rendu en vraie voix** réutilise les images prévues pour le texte court : dans quelques scènes, un encadré montre une citation que tu ne lis pas.
- **Une erreur de ma part** : un fichier qui décrivait le découpage de ta lecture (des numéros de phrases et un bout de phrase transcrit, **aucun son**) est parti dans le dépôt public pendant un commit, et a été retiré au suivant. Il reste dans l'historique git. Dis-moi si tu veux que je nettoie l'historique.
- Le dépôt pèse toujours lourd à cause des anciens MP4 : nettoyage de l'historique seulement avec ton accord.

## Les liens

- La plateforme : [paolomtjn.github.io/redaction-ia/](https://paolomtjn.github.io/redaction-ia/)
- Les vidéos (release GitHub) : [github.com/Paolomtjn/redaction-ia/releases/tag/videos-machinal](https://github.com/Paolomtjn/redaction-ia/releases/tag/videos-machinal)
- Le mode d'emploi : [paolomtjn.github.io/redaction-ia/#/mode-emploi](https://paolomtjn.github.io/redaction-ia/#/mode-emploi)
