# Charte graphique : Machinal (version 2, piste A « Rotative »)

> Version visuelle : `docs/da/charte.html` (en ligne : https://paolomtjn.github.io/redaction-ia/da/charte.html)
> Remplace la version 1 (papier crème, Fraunces, vermillon), jugée « faite par IA ».

## L'idée
**La salle de rédaction, la nuit, quand la rotative tourne.** Des épreuves en papier posées sur un plan de travail bleu de Prusse, et un surligneur qui marque ce qui compte. Le rouge-orange corrige ce qui est faux, contesté ou non compté. Tout doit sembler posé sur une table et filmé, pas généré.

Références : *Le Dessous des cartes* (une couleur = une idée), Vox et Johnny Harris (le document comme preuve, la matière, les annotations à la main), *Le Monde* (sobriété, sources visibles), Bloomberg et *The Economist* (les données se construisent). Détail : `da/REFERENCES.md`.

## Le logo
- Le nom **MACHINAL** en **Big Shoulders**, capitales, graisse 880, barré d'un **trait de surligneur jaune dessiné** : bords qui ondulent, attaque arrondie, fin effilochée, légèrement penché. Jamais un rectangle parfait.
- Sur fond sombre, la moitié basse des lettres passe à l'encre sous le jaune (comme un mot surligné sur une épreuve). Sur papier, le texte reste à l'encre devant le trait.
- **Photo de profil** : le « M » surligné, sur bleu (`avatar.png`) ou sur papier (`avatar-clair.png`). Lisible à 110 px de diamètre (cercle TikTok).
- Fichiers (`docs/assets/logo/`) : `logo-sur-encre` (fond bleu de Prusse), `logo-sombre` (sans fond, pour fonds sombres), `logo-sur-papier`, `logo-clair` (sans fond, pour fonds clairs), `avatar`, `avatar-clair`, `favicon.svg`, `icone-512.png`, `apple-touch-icon.png`, et `trait.svg` (le trait seul, étirable, utilisé par le site).
- Les SVG sont vectorisés (texte converti en tracés) : ils s'affichent sans la police.
- Régénérer : `~/media-ia/.venv/bin/python da/outils/logo_machinal.py` (ou `da/outils/logo.py`, qui l'appelle). Le nom vient de `docs/data/media.json`.
- Zone de protection : la hauteur d'une capitale tout autour. Jamais de contour, d'ombre ni de dégradé sur le logo.

## Les couleurs
| Nom | Code | Rôle |
|---|---|---|
| Bleu de Prusse | `#10243F` | Fond de toutes les vidéos, des covers, de la navigation du site |
| Profondeur | `#0A1729` | Vignettage, ombres, plans de fond |
| Papier | `#F2F1EC` | Documents, texte sur bleu, fond du site |
| Encre | `#14181F` | Texte sur papier et sur jaune |
| **Jaune surligneur** | `#EEFF41` | **Ce qui compte** : chiffre clé, mot clé, trait de surligneur, entourage |
| **Rouge-orange** | `#FF5B3A` | **Ce qui est contesté, barré, non compté** : ratures, tampons |
| Texte atténué | `#8FA3BF` | Sources, légendes, chiffres barrés (sur bleu) |

**Règle de couleur** : le jaune = « ce qui compte » ; le rouge-orange = « ce qui est contesté / barré / non compté ». Un seul élément jaune dominant par plan. Pas de dégradé lisse, pas de violet, pas de néon.

Contrastes (WCAG) : papier sur bleu 13,8:1 ; jaune sur bleu 14,1:1 ; encre sur jaune 16,1:1 ; atténué sur bleu 6,1:1 ; rouge-orange sur bleu 5,1:1. Le rouge-orange sur papier ne fait que 2,7:1 : pour du texte sur fond clair, utiliser `#C63A1E` (4,6:1).

## Les polices (SIL Open Font License 1.1 : usage commercial, vidéo et site autorisés)
| Police | Fonderie | Rôle | Réglages |
|---|---|---|---|
| **Big Shoulders** | XO Type Co (Patric King) | Titres et chiffres, en capitales | Graisse 850-900, interligne 0,9, taille optique 72 |
| **Familjen Grotesk** | Familjen STHLM | Texte, sous-titres, légendes | 600-700 pour les sous-titres, 400-500 pour le texte ; casse de phrase |
| **Martian Mono** | Evil Martians (Roman Shamin) | Sources, documents, données | Ligne de source en capitales espacées, précédée de « ▸ » |

Fichiers : `video/polices/machinal/` (vidéos, avec `POLICES.md` et les licences) et `docs/assets/fonts/` (site, avec `OFL-*.txt`).

Espaces : ces polices n'ont pas toutes l'espace fine insécable (U+202F) ; dans les gabarits, coller le signe (« ; : ! ? ») avec une espace insécable ordinaire ou une marge CSS.

### Tailles minimales sur téléphone (vidéo 1080 × 1920)
| Élément | Police | Minimum | Courant |
|---|---|---|---|
| Chiffre clé | Big Shoulders 880 | 200 px | 260-420 px |
| Titre de plan | Big Shoulders 850 | 96 px | 110-160 px |
| Sous-titres (voix) | Familjen Grotesk 650 | 58 px | 64-72 px |
| Légende sous un chiffre | Familjen Grotesk 500 | 38 px | 40-46 px |
| Texte d'un document | Martian Mono 400 | 32 px | 34-40 px |
| Ligne de source | Martian Mono 500, capitales | 26 px | 26-30 px |

## La signature : le surligneur dessiné
- Une bande jaune aux bords irréguliers qui **se trace** sur les mots importants, de gauche à droite, en 0,35 à 0,5 s, au moment où le mot est prononcé (courbe en sortie exponentielle). Jamais posée d'un coup.
- Légèrement penchée (−1 à −4°), bords qui ondulent, attaque arrondie, fin effilochée. Chaque trait a sa propre forme.
- Derrière le texte. Sur le bleu, les lettres couvertes passent à l'encre. Sur le papier, elle couvre la moitié basse des minuscules ou les deux tiers des capitales.
- Un trait par plan, deux au maximum ; jamais plus de six mots surlignés.

## Les gestes faits main
- **Entourage** jaune, ouvert, qui dépasse un peu de son point de départ : le chiffre à retenir.
- **Flèche** tracée, courbe, la pointe dessinée en dernier : relie une source à un chiffre.
- **Rature** rouge-orange, d'un seul trait, sur un chiffre passé en texte atténué : ce qui est faux ou écarté.
- **Tampon** « NON COMPTÉ », « CONTESTÉ » : Martian Mono capitales, rouge-orange, cadre, penché (−6 à −8°), encre irrégulière ; il s'écrase en 0,12 s avec le son « tampon ».
- Chaque geste a son son (papier, feutre, tampon), mixé bas, jamais deux fois identique de suite.

## La matière
- **Documents** en papier `#F2F1EC`, légèrement penchés (±1 à 3°), **scotchés** (scotch translucide, bords dentelés).
- **Ombre réaliste** : une ombre de contact courte et sombre + une ombre ambiante large et douce, décalée vers le bas ; elle se resserre quand la feuille se pose.
- **Grain argentique** animé sur toute l'image (opacité 4 à 6 %), **trame d'impression** discrète sur le bleu, **vignettage** léger vers `#0A1729`.

## Le mouvement
- **Rien d'immobile plus de 2 à 3 s** : si rien n'entre, la caméra dérive (1 à 2 % de zoom ou de glissement), le grain vit, un geste se trace.
- **Courbes jamais linéaires** : entrées en sortie exponentielle, caméra en accélération-décélération, objets posés avec un léger ressort.
- **Transitions motivées** : zoom dans le document, poussée vers la suite, caméra qui glisse sur le plateau, page qui tourne. Pas de fondu gratuit, pas de glitch, pas de rotation 3D.
- **Calé sur la voix** : chaque apparition tombe sur le mot prononcé ; un élément nouveau toutes les 1 à 2 s.
- **Les chiffres se construisent** : le compteur défile, la barre pousse, la courbe se trace.

## Le cadre (1080 × 1920)
- **Zones de sécurité TikTok** : rien d'important dans les **170 px du haut** (onglets), les **430 px du bas** (légende, compte, musique : rien sous y = 1 490) ni les **130 px de droite** (boutons : rien à droite de x = 950).
- **Marge gauche** fixe de 64 à 70 px ; tout s'aligne dessus.
- **Ligne de source** en Martian Mono juste sous la zone haute.
- **Sous-titres** : Familjen Grotesk 600, 56 px, **1 à 2 lignes**, posés juste au-dessus de la zone basse (au-dessus de l'interface), **sans boîtes** : ombre portée et halo sombre diffus pour la lisibilité. Le mot en cours est souligné par un trait de feutre jaune qui se trace pendant qu'il est dit ; les mots-clés sont en jaune (avec un trait orange quand ils sont dits). Jamais une ligne qui finit sur « de » ou « la ».
- **Le jaune est rationné** : un seul élément jaune par plan (le chiffre clé **ou** le mot souligné). Les titres restent blanc cassé ; les mots forts d'un titre reçoivent un trait jaune dessous, pas une couleur.
- **Révélation des titres** : mot à mot, petite montée, fondu et flou qui se dissipe. Pas de masque en bandes.
- **Covers** : bleu de Prusse, source en Martian Mono, un chiffre ou un titre court en Big Shoulders, un seul trait jaune ; l'essentiel dans la zone 3:4 du centre (grille du profil).

## L'identité sonore
Composée par code pour le média : aucune licence à gérer. Fonds `fond-veille` et `fond-tension`, `transition`, `generique` (`video/musique.py`) et banque d'effets du moteur `motion/` (papier, feutre, tampon…, voir `CREDITS.md`). La musique baisse sous la voix et se tait une demi-seconde avant le chiffre le plus fort. Son final à −15 LUFS avec voix (−16 sans), crêtes sous −1,5 dB.

## Les 3 pistes testées
Même scène (le calcul de l'eau de ChatGPT), images à 0,19 s, 0,7 s et 1,5 s : `docs/da/pistes/` (réduites) et `~/media-ia/travail/pistes/` (originaux).

| Piste | Couleurs | Polices | Signature | Verdict |
|---|---|---|---|---|
| **A · Rotative** | bleu de Prusse `#10243F`, papier `#F2F1EC`, encre `#14181F`, jaune `#EEFF41`, rouge-orange `#FF5B3A` | Big Shoulders + Familjen Grotesk + Martian Mono | Surligneur | **Choisie** |
| B · Archive | vert encre `#1C2B24`, papier `#E4DDCB`, orange `#FF6A13`, bleu `#2F6BFF` | Gloock + Newsreader + Compagnon | Tampon | Écartée : Gloock trop large pour les grands chiffres |
| C · Labo | blanc froid `#EDEEF0`, encre `#0B0B0C`, violet `#5A2EFF`, vert `#00C27A` | Le Murmure + Atkinson Hyperlegible Next + Necto Mono | Traits à la main | Écartée : trop fragile en petit |

**Pourquoi A** : les gros chiffres tiennent sur une ligne et se lisent de loin ; le jaune sur bleu ressort dans un fil sombre sans faire néon ; les deux couleurs vives ont un sens fixe (compte / contesté), ce qui sert le propos de vérification ; le surligneur et les ratures donnent la sensation du travail à la main.

## Ce qu'on ne fait jamais
Cerveaux lumineux, circuits imprimés, robots, mains qui se touchent, dégradés lisses, néons, violet « IA », « Matrix », bonshommes 3D, emojis dans la vidéo, effets glitch, mouvements linéaires, plan figé plus de 3 s, surligneur rectangulaire, texte rouge-orange sur papier.

## Ancienne charte (version 1)
Papier `#F4EFE6`, encre `#16130F`, vermillon `#D7381B`, polices Fraunces et Schibsted Grotesk. Elle est remplacée. Les fichiers Fraunces et Schibsted restent dans `docs/assets/fonts/` et `video/polices/` tant que l'ancien moteur vidéo (`video/calques.py`) les utilise.
