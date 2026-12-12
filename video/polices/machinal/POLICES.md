# Polices candidates pour Machinal

Vérifié le 12 décembre 2026. Les 13 familles de ce dossier sont sous **SIL Open Font License 1.1** (OFL), ce qui autorise l'usage commercial, l'incrustation dans des vidéos, des images ou des PDF, et l'intégration dans un site. La seule obligation est de ne pas revendre la police seule. Si on modifie un fichier (sous-ensemble, conversion), il faut aussi le renommer quand la licence déclare un « Reserved Font Name » ; c'est le cas de Le Murmure. Chaque licence a été lue dans le fichier fourni par le dépôt officiel et elle est recopiée à côté de la police (`<Police>-LICENCE.txt`).

Contrôle des glyphes avec fontTools (`travail/polices/scripts/glyphes.py`) sur é è ê ë à â ç ô î ï ù û œ Œ É È À Ç « » ’ : **toutes les polices sont OK**. L'espace fine insécable (U+202F) n'est présente que dans **Ronzino**. Compagnon et Le Murmure n'ont pas non plus l'espace insécable classique (U+00A0). Dans les gabarits, il faut donc remplacer U+202F/U+00A0 par une espace ordinaire collée au signe (ou une marge CSS) avant « ; : ! ? » et à l'intérieur des guillemets, sinon le navigateur prendra le caractère dans une police de secours.

Planches 1080×1920 : `~/media-ia/travail/polices/*.png`. Planche réduite : `~/media-ia/revue-claude/polices-candidates-2100.jpg`.

## Titres

| Police | Fichiers | Fonderie / dessin | Source officielle | FR |
|---|---|---|---|---|
| **Big Shoulders** | `BigShoulders-VF.ttf` (variable : graisse 100–900, taille optique 10–72) | XO Type Co, Patric King (2019, inspirée de la signalétique de Chicago) | https://github.com/google/fonts/tree/main/ofl/bigshoulders (amont : github.com/xotypeco/big_shoulders) | OK |
| **Gloock** | `Gloock-Regular.ttf` (une seule graisse) | Duarte Pinto | https://github.com/google/fonts/tree/main/ofl/gloock (amont : github.com/duartp/gloock) | OK |
| **Le Murmure** | `LeMurmure-Regular.otf` (une seule graisse) | Velvetyne, Jérémy Landes (Studio Triple), licence 2020. Nom réservé : « Murmure », « Le Murmure » | https://gitlab.com/velvetyne/murmure | OK (pas de U+00A0) |
| **Apfel Grotezk** | `ApfelGrotezk-Regular/Mittel/Satt/Fett.otf` | Collletttivo, Luigi Gorlero | https://github.com/collletttivo/apfel-grotezk | OK |
| **Anybody** | `Anybody-VF.ttf` (variable : chasse 50–150 %, graisse 100–900) | Etcetera Type Co, Tyler Finck | https://github.com/google/fonts/tree/main/ofl/anybody (amont : github.com/Etcetera-Type-Co/Anybody) | OK |

- **Big Shoulders** : grotesque très condensée, droite, au ton « affiche de service public ». En Black, « 30 MILLIONS » occupe tout l'écran et se lit de loin. Les chiffres sont excellents : étroits, d'aplomb, faits pour les gros nombres. Avec la taille optique, on peut aussi l'employer en petit. Risque « déjà vu » : moyen. On la croise sur des affiches sportives et événementielles, rarement dans les vidéos IA. C'est la plus sûre des cinq.
- **Gloock** : didone très contrastée, dans la lignée des titres de magazine. Elle a de la tenue et de l'élégance, et ses chiffres elzéviriens sont beaux en gros. Les déliés sont fins : il faut 80 px minimum et un fond uni. Une seule graisse. Risque « déjà vu » : faible à moyen. Elle est moins vue que Playfair ou Instrument Serif, mais elle joue dans la même famille de goût.
- **Le Murmure** : condensée et étrange, avec des terminaisons coupées et des formes de lettres inattendues (le 3, le S, les accents). C'est la plus singulière, une vraie signature visuelle de fonderie française. En titre de 200 px et plus, elle est très forte. En dessous de 60 px, elle devient difficile : titre uniquement. Une seule graisse, et pas d'espace insécable. Risque « déjà vu » : faible dans la vidéo sociale. Elle a beaucoup circulé en 2018-2021 dans les affiches d'écoles d'art.
- **Apfel Grotezk** : grotesque large au caractère « fait main » (R, a, chiffres ronds). Elle est chaleureuse et lisible, avec 4 graisses. En gros, « MILLIONS » prend beaucoup de largeur, donc il faut couper les titres courts. Risque « déjà vu » : moyen. Elle est appréciée des studios graphiques depuis 2020, donc un peu « tendance design ».
- **Anybody** : variable en chasse et en graisse, très utile pour faire tenir un mot sur une ligne. En condensée Black, elle est plus serrée et plus « tech » que Big Shoulders. Ses accents sont petits et collés en gras, donc moins lisible au téléphone. Risque « déjà vu » : faible. Elle reste en réserve.

## Texte (sous-titres, légendes)

| Police | Fichiers | Fonderie / dessin | Source officielle | FR |
|---|---|---|---|---|
| **Familjen Grotesk** | `FamiljenGrotesk-VF.ttf`, `-Italic-VF.ttf` (graisse 400–700) | Familjen STHLM (Anders Wikström, Jonas Bäckman, Matilda Gysing, Kristian Möller) | https://github.com/google/fonts/tree/main/ofl/familjengrotesk | OK |
| **Newsreader** | `Newsreader-VF.ttf`, `-Italic-VF.ttf` (graisse 200–800, taille optique 6–72) | Production Type, Hugues Gentile | https://github.com/google/fonts/tree/main/ofl/newsreader | OK |
| **Atkinson Hyperlegible Next** | `AtkinsonHyperlegibleNext-VF.ttf` (graisse 200–800) | Braille Institute / Applied Design Works (Elliott Scott, Megan Eiswerth), Letters from Sweden | https://github.com/google/fonts/tree/main/ofl/atkinsonhyperlegiblenext | OK |
| **Ronzino** | `Ronzino-Regular/Medium/Bold/Oblique.otf` | Collletttivo, Nunzio Mazzaferro | https://github.com/collletttivo/ronzino | OK, avec U+202F |

- **Familjen Grotesk** : grotesque un peu étroite, avec des détails à l'encre (a, g). Elle est compacte, donc beaucoup de texte tient sur une ligne de sous-titre, et elle reste nette à 34 px. Elle a du caractère sans faire de bruit. Risque « déjà vu » : faible.
- **Newsreader** : serif de presse dessinée pour l'écran, par une fonderie française. Les tailles optiques gardent le texte lisible à 26 px. C'est le ton le plus « Le Monde / Le Figaro ». Risque « déjà vu » : moyen. Elle est utilisée par quelques newsletters, mais rarement en vidéo.
- **Atkinson Hyperlegible Next** : conçue pour les malvoyants, avec des formes très distinctes (I/l/1, 0/O). C'est la meilleure en petit, sur un écran qui bouge. Son ton est neutre et un peu « institutionnel ». Risque « déjà vu » : faible. C'est le choix accessibilité.
- **Ronzino** : grotesque sobre et un peu géométrique, avec 3 graisses et l'oblique. Elle est propre et lisible, mais c'est la moins personnelle des quatre. Elle a cependant le jeu de caractères français le plus complet, avec l'espace fine.

## Document (citations, sources)

| Police | Fichiers | Fonderie / dessin | Source officielle | FR |
|---|---|---|---|---|
| **Courier Prime** | `CourierPrime-Regular/Bold/Italic.ttf` | Quote-Unquote Apps, Alan Dague-Greene | https://github.com/google/fonts/tree/main/ofl/courierprime | OK |
| **Martian Mono** | `MartianMono-VF.ttf` (graisse 100–800, chasse 75–112,5) | Evil Martians, Roman Shamin | https://github.com/google/fonts/tree/main/ofl/martianmono | OK |
| **Compagnon** | `Compagnon-Light/Roman/Medium/Bold.otf` | Velvetyne. Collectif d'étudiants : Juliette Duhé, Léa Pradine, Sébastien Riollier, Chloé Lozano (selon les métadonnées des fichiers). Le fichier de licence du dépôt n'a pas de ligne de copyright, mais l'en-tête OFL 1.1 est présent. | https://gitlab.com/velvetyne/compagnon | OK (pas de U+00A0) |
| **Necto Mono** | `NectoMono-Regular.otf` (une graisse) | Collletttivo, Marco Condello | https://github.com/collletttivo/necto-mono | OK |

- **Courier Prime** : la machine à écrire « propre », sans surprise. Elle évoque parfaitement le document ou la pièce versée au dossier. Risque « déjà vu » : élevé, c'est le cliché du « dossier secret ».
- **Martian Mono** : monospace large et technique, au ton terminal ou code, qui reste lisible petit. Elle convient aux sorties de modèle, aux requêtes et aux données. Risque « déjà vu » : faible à moyen.
- **Compagnon** : machine à écrire irrégulière, chaque graisse ayant été dessinée par une personne différente. Elle a plus d'âme que Courier, avec un aspect archive ou rapport tapé. Elle est lisible à 34 px et plus. Risque « déjà vu » : faible.
- **Necto Mono** : monospace sobre aux formes douces. C'est une alternative calme à Martian.

## Trois systèmes recommandés

1. **« Dossier » (presse d'enquête, Arte / Le Monde)** : **Gloock** (titres) + **Newsreader** (sous-titres et légendes) + **Courier Prime** ou, mieux, **Compagnon** (pièces et sources). C'est l'option la plus « rédaction » et la plus élégante. Prévoir des titres courts et un fond uni à cause des déliés de Gloock. Couleurs suggérées : noir encre, papier, un rouge.
2. **« Affiche » (civique, direct, chiffres en avant)** : **Big Shoulders** Black (titres et gros chiffres) + **Familjen Grotesk** (texte) + **Martian Mono** (données, requêtes, sources). C'est l'option la plus lisible au téléphone et la plus efficace pour des formats bâtis sur un chiffre (« 30 MILLIONS »). Je la recommande par défaut pour démarrer.
3. **« Atelier » (indépendant, français, singulier)** : **Le Murmure** (titres en gros seulement) + **Atkinson Hyperlegible Next** (texte, pour compenser l'étrangeté du titre) + **Compagnon** (citations). C'est l'option la plus reconnaissable et la plus éloignée de l'esthétique IA générique. Le risque : Le Murmure fatigue si on en abuse, donc il faut le réserver au mot-choc de chaque vidéo.

En réserve : Apfel Grotezk pour un ton plus chaleureux ou pop, à la place de Big Shoulders ; Ronzino quand on a besoin de l'espace fine ; Anybody pour les titres très longs grâce à sa chasse variable.
