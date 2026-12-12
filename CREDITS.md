# Crédits et licences

Tout ce qui est utilisé est gratuit et autorise un usage commercial.

| Élément | Auteur / origine | Licence |
|---|---|---|
| Police **Fraunces** | Undercase Type (Phaedra Charles, Flavia Zimbardi), via Google Fonts | SIL Open Font License 1.1 (`docs/assets/fonts/OFL-Fraunces.txt`) |
| Police **Schibsted Grotesk** | Schibsted Media Group / Bakken & Bæck, via Google Fonts | SIL Open Font License 1.1 (`docs/assets/fonts/OFL-Schibsted.txt`) |
| Fonds de carte (pays) | Natural Earth, 1:50m Admin 0 Countries | Domaine public |
| Musiques `fond-veille`, `fond-tension`, sons `transition`, `generique` | Composés par code pour le média (`video/musique.py`) | Création originale : libre, usage commercial |
| Modèle de traduction anglais → français | Argos Translate (Argos Open Technologies), modèle OPUS-MT | MIT / CC0 (modèle téléchargé à la volée, non redistribué) |
| CTranslate2, SentencePiece | OpenNMT, Google | MIT, Apache 2.0 |
| Reconnaissance vocale (sous-titres, facecam) | faster-whisper (SYSTRAN) + modèle Whisper (OpenAI) | MIT |
| Playwright | Microsoft | Apache 2.0 |
| FFmpeg | FFmpeg | LGPL/GPL (outil utilisé en local, non redistribué) |
| Cartes d'articles | Titre et chapô publics des articles cités, recomposés, avec la source visible | Courte citation (droit de citation). Les photos de presse ne sont PAS utilisées (option `image: oui` à n'utiliser qu'avec une image libre) |
| Vidéo de test facecam | voir `travail/facecam-test/SOURCE.txt` | voir ce fichier |

## Moteur vidéo `motion/` : design sonore et musiques

### Effets sonores (`motion/public/sons/`)

Tous les effets sont des créations originales : **synthèse numpy, outil `motion/outils/sons.py`** (aucun échantillon externe, aucune bibliothèque tierce). Libres pour tout usage, y compris commercial et réseaux sociaux.

| Fichiers | Origine | Licence |
|---|---|---|
| `whoosh-1` à `whoosh-5` | Création originale, synthèse numpy, outil `motion/outils/sons.py` | Création originale du média |
| `clic-1` à `clic-6` | Création originale, synthèse numpy, outil `motion/outils/sons.py` | Création originale du média |
| `feutre-1` à `feutre-4` | Création originale, synthèse numpy, outil `motion/outils/sons.py` | Création originale du média |
| `papier-1` à `papier-4` | Création originale, synthèse numpy, outil `motion/outils/sons.py` | Création originale du média |
| `riser-1` à `riser-3` | Création originale, synthèse numpy, outil `motion/outils/sons.py` | Création originale du média |
| `impact-1` à `impact-3` | Création originale, synthèse numpy, outil `motion/outils/sons.py` | Création originale du média |
| `machine-1` à `machine-3` | Création originale, synthèse numpy, outil `motion/outils/sons.py` | Création originale du média |
| `compteur-1`, `compteur-2` | Création originale, synthèse numpy, outil `motion/outils/sons.py` | Création originale du média |
| `tampon-1`, `tampon-2` | Création originale, synthèse numpy, outil `motion/outils/sons.py` | Création originale du média |
| `room-tone` | Création originale, synthèse numpy, outil `motion/outils/sons.py` | Création originale du média |

### Musiques (`motion/public/musique/`)

Fichiers MP3 originaux, non modifiés (seulement renommés). Licence vérifiée le 12/12/2026 sur https://incompetech.com/music/royalty-free/licenses/ et https://incompetech.com/music/royalty-free/faq.html : CC BY 4.0, usage commercial et monétisation autorisés **à condition de créditer**. Le crédit doit figurer **dans la description de chaque vidéo** qui utilise le morceau (TikTok, Instagram, YouTube).

| Fichier | Titre | Auteur | Licence | Source |
|---|---|---|---|---|
| `demi-mystere.mp3` | Half Mystery | Kevin MacLeod (incompetech.com) | CC BY 4.0 | https://incompetech.com/music/royalty-free/mp3-royaltyfree/Half%20Mystery.mp3 |
| `cap-tenu.mp3` | Stay the Course | Kevin MacLeod (incompetech.com) | CC BY 4.0 | https://incompetech.com/music/royalty-free/mp3-royaltyfree/Stay%20the%20Course.mp3 |
| `piano-brady.mp3` | A Very Brady Special | Kevin MacLeod (incompetech.com) | CC BY 4.0 | https://incompetech.com/music/royalty-free/mp3-royaltyfree/A%20Very%20Brady%20Special.mp3 |

Attribution exacte à copier dans la description (exemple pour Half Mystery, remplacer le titre) :

```
"Half Mystery" Kevin MacLeod (incompetech.com)
Licensed under Creative Commons: By Attribution 4.0 License
https://creativecommons.org/licenses/by/4.0/
```

Content ID : Kevin MacLeod pré-enregistre sa musique pour bloquer les fausses revendications (https://incompetech.com/music/royalty-free/youtube-contentid.html). En cas de réclamation, vérifier que le crédit est bien dans la description, puis contester ; recours : help@incompetech.com.

## Moteur vidéo et voix (session du 12 décembre 2026)

| Élément | Auteur / origine | Licence |
|---|---|---|
| **Remotion** 4.0 (moteur de motion design, `motion/`) | Remotion AG | Remotion License : gratuite pour un particulier et pour les entreprises de 3 personnes au plus (https://www.remotion.dev/license). Au-delà, une licence entreprise payante est nécessaire. |
| React, @remotion/paths, @remotion/noise, @remotion/fonts | Meta, Remotion AG | MIT / Remotion License |
| **Chatterbox Multilingual** (voix reconstruite) | Resemble AI | MIT. Filigrane inaudible (PerTh) conservé dans chaque voix générée. Mention « voix reconstruite par IA » sur le carton de fin et en description. |
| num2words (nombres en toutes lettres pour la voix) | Virgil Dupras et contributeurs | LGPL 2.1 (bibliothèque importée, non modifiée) |
| faster-whisper + modèles Whisper small / large-v3 (horodatage des mots) | SYSTRAN, OpenAI | MIT |
| Carte de France et pays voisins (scène « carte ») | Natural Earth, 1:50m Admin 0 Countries, projetée par `motion/src/data/france.json` | Domaine public |
| Textures (grain, papier, trame d'impression) | Fabriquées par code (`motion/outils/textures.py`) | Création originale |
| Pictogrammes (douche, gouttes, flèches, entourages, tampons) | Dessinés par code dans le moteur | Création originale |
