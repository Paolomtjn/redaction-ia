# Mode d'emploi

La Rédaction existe en deux versions :

- **En ligne** : https://paolomtjn.github.io/redaction-ia/ (sur ton téléphone ou n'importe quel ordinateur). Tu y lis la veille, la conférence de rédaction, les scripts et les vidéos ; tu peux proposer un sujet. Tu ne peux rien monter en ligne.
- **Le studio, sur ton Mac** : dans le Terminal, `cd ~/media-ia/redaction-ia` puis `./studio.sh`. La même plateforme s'ouvre dans ton navigateur, avec en plus les boutons qui fabriquent les vidéos. Pour l'arrêter : `Ctrl + C` dans le Terminal.

## Le moteur motion design (nouveau, décembre 2026)

Les vidéos sont désormais faites avec **Remotion** (vidéo écrite en React, rendue par Chrome) dans le dossier `motion/`. L'ancien moteur (`video.sh`) reste disponible pour la facecam et les carrousels.

**Faire une vidéo :**
1. Le script : `sujets/<sujet>/script.md` (même format qu'avant). Puis `python3 motion/outils/depuis_script.py <sujet>` crée `motion/videos/<sujet>.json` (réglages : scènes, transitions, musique, mots-clés) et `motion/videos/<sujet>.narration.json` (le texte lu, une entrée par scène ; écris les nombres en toutes lettres).
2. La voix : `motion/outils/voix.sh <sujet>` fabrique la voix reconstruite (Chatterbox, à partir de `voix/ma-voix.aifc`) et les temps de chaque mot dans `motion/public/voix/<sujet>/` (jamais publié). Sans voix, la vidéo se fait quand même, texte à l'écran seul.
3. Le rendu : `motion/outils/rendre.sh <sujet>` → calcule le plan (scènes calées sur la voix et sur les temps de la musique), rend la vidéo, normalise le son à -14 LUFS, fabrique la planche de contrôle.
4. Pour voir et retoucher en direct : `cd motion && npx remotion studio`.

**La bibliothèque (dans `motion/src/`) :**
- `components/base.tsx` : `Camera` (poussée lente, flottement, cadrages sur un point), `Couche` (parallaxe), `Fond` (trame d'impression), `Grain` (grain argentique animé), `Source`.
- `components/main.tsx` : les gestes faits main : `Surligneur`, `Entourage`, `Souligne`, `Barre` (rature), `Fleche`, `Tampon`.
- `components/texte.tsx` : `Titre` (mots qui sortent d'un masque ; balisage `*accent*`, `==surligné==`, `~~barré~~`), `Frappe` (machine à écrire), `Compteur`.
- `components/objets.tsx` : `Papier` (document posé avec ombre réaliste), `Scotch`, `Son` (effet sonore à variantes).
- `components/soustitres.tsx` : sous-titres 1-2 lignes, 3-7 mots, sans boîtes : le mot prononcé est souligné par un trait de feutre qui se trace, mots-clés en jaune, halo sombre diffus pour la lisibilité, au-dessus de l'interface TikTok.
- `scenes/eau.tsx` : les 8 scènes sur mesure de la vidéo de référence ; `scenes/generiques.tsx` : chiffre, article, chronologie, comparaison, liste/étapes, citation, texte.
- Transitions (`Video.tsx`) : `zoom`, `poussee`, `page`, `balayage`, `coupe`, chacune avec son son.
- `theme.ts` : les 3 pistes de DA (A Rotative = choisie, B Archive, C Labo).

**Le son :** `motion/public/sons/` (33 sons fabriqués par `motion/outils/sons.py`, voir `SONS.md`), musiques dans `motion/public/musique/` (Kevin MacLeod, CC BY 4.0 : **crédit obligatoire en description**). La musique baisse sous la voix, se tait une demi-seconde avant le chiffre fort (`silences` dans les réglages), et les changements de scène tombent sur ses temps.

**Les vidéos finies** ne vont plus dans git : elles sont publiées comme fichiers d'une *release* GitHub (`gh release upload videos-machinal ...`) et la plateforme les lit depuis là.

## Faire une vidéo en 3 étapes

1. **Choisir le sujet.** Dans *Veille*, clique sur « En faire une vidéo » sous un sujet. Le studio crée la fiche (`sujets/<nom>/sujet.json`) avec toutes les sources qui en parlent, le domaine et un angle proposé. Le sujet apparaît dans la *Conférence de rédaction*, colonne « Idée ».
2. **Écrire le script.** Ouvre le sujet et clique sur **Préparer le sujet** : l'outil contrôle les faits (2 sources minimum), lit les articles et écrit un brouillon de `script.md` dans la bonne structure, faits en commentaires. Tu écris le texte en suivant le *Guide d'écriture* (onglet *Scripts*). Le plus rapide : demander à Claude « écris le script du sujet sujets/<nom> selon GUIDE_ECRITURE.md », puis relire et corriger toi-même.
3. **Monter.** Clique sur **Monter la vidéo** (2 minutes environ). La vidéo, la cover et la description apparaissent dans *Vidéos*. Regarde-la en entier. Si elle te va : **Mettre en ligne sur la plateforme** (rien n'est publié sur tes réseaux : c'est toi qui postes, à la main).

En ligne de commande, c'est la même chose : `python outils/preparer.py sujets/<nom>`, puis `./video.sh sujets/<nom>/`, puis `./publier.sh <nom>`.

## La voix

Règle du média : **jamais de voix de synthèse générique.** Trois possibilités :

- **Sans voix** (ce que tu as ce matin) : texte à l'écran mot par mot + musique. Ça marche très bien sur TikTok, beaucoup regardent sans le son.
- **Ta vraie voix** (le mieux) : bouton **Générer la voix** → il crée `sujets/<nom>/texte-a-lire.txt`. Lis-le dans le Dictaphone (iPhone ou Mac), au calme, téléphone à 20 cm. Dépose le fichier dans `~/media-ia/voix/<nom>.m4a`, reclique sur **Générer la voix** : le son est nettoyé (bruit, volume) et les sous-titres se caleront exactement sur ta voix au montage.
- **Ta voix reconstruite par IA** (clonage) : pas installé, faute de place sur le disque (il faut environ 10 Go libres) et faute d'enregistrement. Quand tu voudras : enregistre 2 à 3 minutes de lecture propre dans `~/media-ia/voix/echantillons/`, libère de la place, et demande à Claude d'installer le clonage. Les vidéos porteront alors la mention « Voix reconstruite par IA ».

**Quel outil de clonage, le jour venu ?** Vérifié le 12 décembre 2026 :
- **Chatterbox Multilingual** (Resemble AI) : licence MIT (usage commercial permis), parle français, clone à partir de quelques secondes d'enregistrement, et marque chaque fichier d'un filigrane audio invisible (PerTh) : cohérent avec la transparence du média. **C'est le choix recommandé.** Il demande PyTorch, d'où les ~10 Go.
- **F5-TTS** : le code est libre, mais les poids officiels du modèle sont sous licence CC BY-NC (pas d'usage commercial) : **à écarter** pour un média qui veut un jour se financer.
- Les voix « prêtes à l'emploi » des sites en ligne : exclues (voix génériques, comptes payants).

Les enregistrements de ta voix ne partent **jamais** en ligne : `voix/`, `*.wav`, `*.m4a` sont exclus du dépôt, et `publier.sh` refuse d'envoyer quoi que ce soit qui ressemble à une voix.

## Le format facecam

1. Filme-toi en vertical ou en horizontal (le recadrage suit ton visage), dépose la vidéo dans `~/media-ia/rushes/`.
2. Facultatif : un fichier texte du même nom (`rushes/ma-video.txt`) pour piloter le montage :
   ```
   titre: Le titre affiché au début
   domaine: travail
   mots_cles: IA, emplois, 30 %
   incruste 00:12 chiffre: 1 sur 4 | des emplois exposés | OIT, 2025
   incruste 00:25 texte: La phrase clé | Source
   credit: (si les images ne sont pas à toi)
   ```
3. Dans le studio : **Monter ma facecam**, ou dans le Terminal : `./facecam.sh ../rushes/ma-video.mp4 "Titre" travail`.

L'outil transcrit ta voix (Whisper, sur le Mac), coupe les blancs, les « euh » et les prises ratées (quand tu recommences une phrase, ou que tu dis « je recommence » : la prise d'avant saute), recadre en 9:16, ajoute les sous-titres mot par mot, le bandeau de titre, le nom du média, des zooms lents sur les mots forts, la musique sous ta voix et le générique. Les rushes ne partent jamais en ligne ; seule la vidéo finie est publiée.

## Proposer un sujet depuis ton téléphone

*Conférence de rédaction* → « Proposer un sujet » : ça ouvre une page GitHub pré-remplie, tu cliques sur « Submit ». Le sujet arrive dans la colonne « Idée » (en quelques minutes une fois les robots activés, sinon au prochain lancement du studio).

## Les robots (veille automatique en ligne)

Une seule fois, dans le Terminal : `cd ~/media-ia/redaction-ia && ./activer-robots.sh`. GitHub te demande d'autoriser l'accès « workflow » dans le navigateur. Ensuite, la veille se met à jour toute seule toutes les 30 minutes, même Mac éteint, et les sujets proposés depuis ton téléphone sont rangés automatiquement.

## Changer le nom du média

Modifie `docs/data/media.json` (nom, pseudo, devise), puis `python da/outils/logo.py`. Les logos, la plateforme, les vidéos et les covers suivent. Remonte les vidéos pour qu'elles portent le nouveau nom.

## En cas de problème

- Le studio ne s'ouvre pas : vérifie que tu es dans `~/media-ia/redaction-ia` et relance `./studio.sh`.
- Une vidéo a un défaut : corrige `script.md` et remonte (le montage est entièrement automatique, on peut le refaire autant de fois qu'on veut).
- Un article ne s'affiche pas dans la vidéo (site qui bloque) : la carte se fait quand même avec le titre que tu indiques (`titre:` sous `ecran: article`).
- Le disque est plein : supprime `~/media-ia/travail/` (fichiers de travail, tout se recrée).

## Enregistrer une facecam

1. Lance `./studio.sh`, puis *Vidéos* → « Filmer une facecam avec le prompteur » (ou directement http://localhost:8765/enregistrer.html). Safari ou Chrome.
2. « Activer la caméra et le micro » : la Brio et le NT-USB Mini sont choisis tout seuls (sinon, choisis-les dans les listes). Vérifie la ligne « Caméra : 1920 × 1080 ».
3. Image : si la webcam est tournée à 90°, choisis « À gauche » ou « À droite » (si l'image reste à l'envers, l'autre). Sinon, « Recadrer en 9:16 » donne directement du vertical. « Miroir » s'applique à l'aperçu et à la vidéo.
4. Texte : charge un sujet (le texte de la voix s'affiche) ou colle le tien. Le prompteur défile en haut, juste sous l'objectif : la ligne à lire reste au niveau de la flèche jaune. Règle la vitesse, la taille et la largeur à droite.
5. Parle quelques secondes : le vumètre doit rester dans le vert (pics vers −12 dB). S'il sature, baisse la molette du micro.
6. **R** pour enregistrer (3-2-1, puis le texte défile), **R** pour arrêter. **Espace** : pause du prompteur ; **↑ ↓** : vitesse ; **Début** : retour au début.
7. À l'arrêt, la prise est rangée dans `~/media-ia/rushes/` (nom horodaté). Elle apparaît ensuite dans « Monter ma facecam ».

Regarde l'objectif, pas l'aperçu. Hors studio (page en ligne), la prise est seulement téléchargée : range-la toi-même dans `~/media-ia/rushes/`.
