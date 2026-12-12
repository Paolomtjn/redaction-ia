# Charte graphique : Contrecoup.

> Version visuelle : `docs/da/charte.html` (en ligne : https://paolomtjn.github.io/redaction-ia/da/charte.html)

## L'idée
**Une page de journal qu'on aurait posée dans le fil TikTok.** Le fil est sombre, saturé, rapide. Contrecoup arrive sur du **papier** (un blanc chaud, pas un blanc d'écran), avec de l'**encre** noire et un seul **vermillon**, la couleur du tampon, du stylo de correction, du « coup ». Rien d'autre. Ce contraste se reconnaît en une demi-seconde, sans cerveau lumineux ni circuit imprimé.

Les références : la sobriété d'Arte (*Le Dessous des cartes*), la hiérarchie typographique de la grande presse (*Le Monde*, *Libération*), les cartes et schémas plats, très lisibles.

## Le logo
- Le nom en **Fraunces** (empattements, contrastes marqués : l'élégance de la presse), suivi d'un **carré vermillon** : le point final, le coup porté, la signature.
- Le carré est le signe de reconnaissance du média : il termine les titres, sert de puce, marque le progrès de la vidéo.
- **Photo de profil** : la lettre C et son carré, papier sur encre (`avatar.png`) ou encre sur papier (`avatar-clair.png`).
- Changer de nom : modifier `docs/data/media.json` puis lancer `python da/outils/logo.py` : tous les logos, la plateforme, les vidéos et les covers suivent.

## Les couleurs
| Nom | Code | Rôle |
|---|---|---|
| Papier | `#F4EFE6` | Fond principal (vidéos, covers, plateforme) |
| Encre | `#16130F` | Texte, fonds sombres (accroche et chute des vidéos) |
| Vermillon | `#D7381B` | **La seule couleur vive.** Chiffres clés, mots-clés, carré, pays sur les cartes. Jamais plus d'un élément vermillon dominant par plan |
| Gris chaud | `#7C7366` | Sources, mentions, textes secondaires |
| Filet | `#D8CFBF` | Lignes, séparateurs, pays non mis en avant (`#E2D9C8`) |
| Bleu de Prusse | `#1F3B5C` | Réservé aux schémas complexes (deux séries de données) |

Pas de dégradé, pas de violet, pas de néon. Un léger grain de papier sur les fonds vidéo (évite l'aplat numérique et les bandes de compression).

## Les polices (gratuites, licence SIL OFL : usage commercial autorisé)
- **Fraunces** (Undercase Type, Google Fonts) : titres, chiffres, citations, légendes. Graisse 600-800 pour les titres, axe « SOFT » et « WONK » à 0 (sobre).
- **Schibsted Grotesk** (dessinée pour le groupe de presse norvégien Schibsted) : sous-titres, interface, sources. Graisse 800 pour les sous-titres.
- Fichiers : `docs/assets/fonts/` (variables) et `video/polices/` (instances fixes).

**Règles d'écriture** : jamais de petites étiquettes en majuscules espacées ; les surtitres sont en casse normale, en vermillon gras. Titres en casse de phrase. Apostrophes et espaces insécables à la française.

## Le système vidéo (1080 × 1920)
- **Zones de sécurité TikTok** : rien d'important au-dessus de y = 180 (onglets), sous y = 1450 (légende, musique, barre) ni à droite de x = 936 (boutons). Le contenu vit dans la colonne x = 72 → 936.
- **Bandeau** (y = 190-265) : le nom du média à gauche, le domaine en vermillon à droite, et un filet qui se remplit de vermillon à mesure que la vidéo avance (une barre de progression discrète).
- **Zone visuelle** (y = 330-1075) : titre, chiffre, carte, schéma, capture d'article, citation.
- **Sous-titres** (y = 1150-1420) : Schibsted Grotesk 800, 66 px, mot par mot (chaque mot apparaît quand il est dit), 1 à 2 lignes, les **mots-clés** sur fond vermillon.
- **Rythme des fonds** : l'accroche et la chute sur encre, le développement sur papier ; le passage se fait par un volet vertical.
- **Titres animés** : les lignes montent depuis un cache (comme une composition au plomb qu'on dévoile).
- **Chiffres clés** : énormes (180-300 px), en vermillon, avec une légende en Fraunces.
- **Sources et captures d'articles** : la carte de l'article est recomposée (nom du média, date, vrai titre avec un passage surligné, image d'illustration, adresse du site), légèrement inclinée comme une coupure de presse. Une ligne « Source » en gris sous chaque visuel factuel.
- **Citations** : grand guillemet français « en vermillon, texte en Fraunces italique, nom et fonction en dessous.
- **Cartes** : fond de carte Natural Earth (domaine public), pays en papier foncé, pays concernés en vermillon (apparition un par un), villes en points vermillon.
- **Schémas** : étapes numérotées dans des pastilles, la dernière en vermillon.
- **Générique de début** : 0,5 s (le nom du média sur encre), puis l'accroche tout de suite.
- **Générique de fin** : 3 s, papier, nom en grand, devise, sources, @pseudo, et la mention « Voix reconstruite par IA » quand c'est le cas.

## L'habillage facecam
- Recadrage 9:16, sous-titres identiques au format 1 (même police, mêmes mots-clés vermillon), placés en bas du cadre utile.
- **Bandeau de titre** au début (3 s) : un bloc papier en haut avec le domaine en vermillon et le titre en Fraunces.
- **Rappel du nom** : le nom du média et son carré, en petit, en haut à gauche, tout du long.
- Zooms lents (×1,08) sur les mots-clés, coupe des blancs.

## Les covers
Toutes construites pareil, pour une grille de profil cohérente : papier, filet noir, domaine en vermillon à gauche, nom du média à droite, **un chiffre énorme en vermillon** (facultatif), **un titre court en Fraunces** (6 mots max). Tout l'essentiel tient dans la zone centrale 3:4 que TikTok affiche sur le profil.

## L'identité sonore
Composée par code pour le média (`video/musique.py`) : aucune licence à gérer, usage commercial libre.
- `fond-veille.mp3` : nappe en ré mineur, piano feutré, tic d'horloge discret (le temps de l'info). Pour la plupart des sujets.
- `fond-tension.mp3` : même famille, plus grave. Pour politique, guerre, justice.
- `transition.mp3` : un tic de papier aux changements de plan.
- `generique.mp3` : deux notes de piano (quinte descendante), la signature sonore.
La musique baisse automatiquement quand la voix parle. Le son final est réglé à **-15 LUFS** avec voix (-16 sans voix), crêtes sous -1,5 dB : le niveau attendu par TikTok, Instagram et YouTube.

## Ce qu'on ne fait jamais
Cerveaux lumineux, circuits imprimés, robots, mains qui se touchent, dégradés violets, néons, « Matrix », bonshommes 3D, emojis dans la vidéo, effets « glitch », zooms brutaux, sons « whoosh ».
