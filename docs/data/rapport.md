# Machinal : nouvelle identité, nouveau moteur, 5 vidéos avec ta voix, dont ton sujet sur l'IA et la police

> Soirée du 12 décembre. Le média s'appelle Machinal partout. Nouvelle DA « Rotative » (bleu de Prusse, surligneur jaune, Big Shoulders), nouveau moteur de motion design (Remotion), effets sonores faits maison, vraies musiques libres, sous-titres synchronisés au mot près, et ta voix reconstruite par IA. 5 vidéos publiées : eau/électricité de ChatGPT, Samu, Getty, jouets connectés, et une nouvelle, « Quand l'IA prévient la police ».

## En 5 lignes

1. **La DA** : 3 pistes complètes testées sur la même scène ; la piste A « Rotative » est retenue (validée par Claude). Les 3 pistes restent dans [la charte](https://paolomtjn.github.io/redaction-ia/da/charte.html). Polices de vraies fonderies, sous licence OFL : Big Shoulders, Familjen Grotesk, Martian Mono.
2. **Le moteur** : Remotion, dans `motion/`. La caméra bouge toujours, les documents sont de vrais papiers scotchés avec une ombre. Il y a aussi un surligneur dessiné, des entourages et des ratures à la main, des tampons, des compteurs, des barres qui se construisent, une carte de France animée, 5 transitions et du grain. Mode d'emploi : `MODE_EMPLOI.md`, section « Le moteur motion design ».
3. **Le son** : 33 effets fabriqués par code, avec des variantes (souffles, papier, feutre, machine à écrire, tampon…). La musique est de Kevin MacLeod (CC BY 4.0, le crédit est dans la description). Elle baisse sous la voix et les fins de scène tombent sur ses temps. Niveau final -14 LUFS, sans saturation.
4. **Les vidéos** : les 5 ont ta voix clonée (Chatterbox Multilingual), avec la mention « voix reconstruite par IA » dans la description. Les sous-titres tiennent sur 2 lignes et suivent le mot en cours avec un trait de feutre ; les mots-clés sont en jaune.
5. **Le nom** : machinal.fr et machinal.com sont pris. Je conseille le pseudo **machinal.media** : il est libre sur TikTok, et le domaine machinal.media aussi.

## Les vidéos (à relire)

- **ChatGPT, l'eau et l'électricité** (101 s) : [regarder](https://github.com/Paolomtjn/redaction-ia/releases/download/videos-machinal/chatgpt-eau-electricite.mp4)
- **Le Samu et l'IA de Google** (106 s) : [regarder](https://github.com/Paolomtjn/redaction-ia/releases/download/videos-machinal/samu-ia-google.mp4)
- **Getty contre Stability AI** (106 s) : [regarder](https://github.com/Paolomtjn/redaction-ia/releases/download/videos-machinal/getty-stability-droit-auteur.mp4)
- **Les jouets IA qui écoutent tes enfants** (108 s) : [regarder](https://github.com/Paolomtjn/redaction-ia/releases/download/videos-machinal/jouets-ia-enfants.mp4)
- **Nouveau : Quand l'IA prévient la police** (114 s), ton sujet, avec 2 sources par fait et la présomption d'innocence rappelée : [regarder](https://github.com/Paolomtjn/redaction-ia/releases/download/videos-machinal/ia-previent-police.mp4)
- **Avant / après** (ancienne et nouvelle version côte à côte) : [regarder](https://github.com/Paolomtjn/redaction-ia/releases/download/videos-machinal/avant-apres-chatgpt-eau.mp4)
- Toutes les vidéos sont aussi dans l'onglet [Vidéos](https://paolomtjn.github.io/redaction-ia/#/videos) de la plateforme.

J'ai préféré soigner 5 vidéos plutôt que de les faire toutes. La voix de « Présidentielle » se génère encore : la vidéo sera la première de la prochaine session.

## Ce que tu dois faire

1. **Écouter ta voix** sur les 5 vidéos. J'ai corrigé les accidents de voix que j'ai repérés : « L'IA » entendu « Yann » dans Samu, « requête » et « AFP » dans l'eau, une répétition parasite dans la vidéo police. Dis-moi si le timbre te va. Sinon, enregistre 1 à 2 minutes de plus dans le Studio.
2. **Réserver le domaine machinal.media** et le pseudo TikTok **machinal.media**. Je n'ai pas pu vérifier Instagram : fais-le à la main.
3. **Rechercher la marque** « Machinal » à l'INPI (data.inpi.fr) et à l'EUIPO avant de créer les comptes.
4. **Activer les robots** : lance `./activer-robots.sh` (ton jeton GitHub n'a pas le droit `workflow`).
5. **Le dépôt git pèse 446 Mo**, à cause des anciens MP4. Les nouvelles vidéos sont publiées en release, plus dans git. Je te propose de nettoyer l'historique (git filter-repo) ; je ne le fais **qu'avec ton accord**.
6. **Pour la musique** : le crédit « Kevin MacLeod (incompetech.com), CC BY 4.0 » doit rester dans chaque description. Il y est déjà.
7. **Pour le moteur** : la licence Remotion est gratuite pour un particulier ou une structure de 3 personnes au plus. Au-delà, il faut une licence entreprise.

## Les autres nouveautés

- **Le Studio d'enregistrement** (`enregistrer.html`, via `./studio.sh`) a ce que tu as demandé : il gère ta Brio 100 tournée à 90°, le miroir, et un prompteur en haut de l'écran sous la caméra. Tes prises sont enregistrées sur le Mac, dans `~/media-ia/rushes/`.
- **Ton sujet « Quand l'IA prévient la police »** est enquêté, avec 2 sources par fait : `sujets/ia-previent-police/`. Sa vidéo est faite (voir plus haut).
- **Les carrousels Instagram et les covers** sont passés à la DA Machinal (6 carrousels régénérés). Il ne reste plus aucune police interdite dans le site ni dans les outils.
- **Les retours de Claude** (4 passages ce soir) sont appliqués. Sous-titres sans boîtes, avec un trait de feutre sous le mot dit. Jaune rationné, un seul élément jaune par plan. Titres plus aérés, texte des cartes agrandi, aucun élément dans la bande des sous-titres. Les gouttes de la douche tombent sur la feuille de l'AFP (raccord), et des bulles de messages montrent l'échelle des « 2,5 milliards ».
- **Le disque** : j'ai supprimé MusicGen (18,5 Go, licence non commerciale), comme Claude l'avait conseillé. Whisper et Chatterbox sont gardés.
- **Toutes les sources** (polices, sons, musique, cartes Natural Earth, moteur, voix) sont dans `CREDITS.md`.

## Pour la prochaine session

- **Présidentielle et IA** : la voix se génère encore à minuit ; la vidéo sera montée en premier.
- Quand la caméra zoome sur un article (Samu, Getty, jouets), le bas de la feuille passe un instant sous les sous-titres. Ils restent lisibles grâce au halo, mais il faut limiter ce zoom.
- Resserrer l'accroche des 10 premières secondes (conseil de Claude) et remplir le bas de l'écran sur les plans « chiffre ».
- Les fichiers des anciennes polices (Fraunces, Schibsted) sont encore dans `docs/assets/fonts/`, mais plus rien ne les utilise. Je ne les ai pas supprimés : à toi de dire si je peux le faire.

## Les liens

- La plateforme : [paolomtjn.github.io/redaction-ia/](https://paolomtjn.github.io/redaction-ia/)
- La charte et les 3 pistes : [paolomtjn.github.io/redaction-ia/da/charte.html](https://paolomtjn.github.io/redaction-ia/da/charte.html)
- Le mode d'emploi : [paolomtjn.github.io/redaction-ia/#/mode-emploi](https://paolomtjn.github.io/redaction-ia/#/mode-emploi)
- Les vidéos (release GitHub) : [github.com/Paolomtjn/redaction-ia/releases/tag/videos-machinal](https://github.com/Paolomtjn/redaction-ia/releases/tag/videos-machinal)
