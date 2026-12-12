# Guide d'écriture d'un script

> La question à se poser avant de monter : **est-ce qu'une journaliste de la rubrique IA du *Monde* signerait ce texte, et est-ce qu'Arte pourrait le diffuser ?** Si non, on réécrit.

## Le ton
Celui d'Arte (*Le Dessous des cartes*, les formats courts) et des rubriques IA du *Monde* ou du *Figaro*. **Dense, précis, élégant.** On vulgarise sans être vulgaire. Jamais « youtubeur qui crie », jamais de mème, jamais d'effet gratuit. Ni peur, ni pub.

## La structure (dans cet ordre)
1. **Accroche (0-3 s)** : un fait fort et précis, ou une question qui concerne le spectateur. Jamais « Salut tout le monde », jamais « Aujourd'hui on va parler de ». Intelligente, pas putaclic.
2. **Le fait** : quoi, qui, quand, où, avec la source.
3. **Le contexte** : pourquoi maintenant, d'où ça vient (un peu d'histoire si ça éclaire).
4. **L'explication** : la notion compliquée, pas à pas, avec une image ou une comparaison juste. On prend le temps qu'il faut : si on doit « perdre » 20 secondes pour qu'une notion soit comprise, on les perd.
5. **Ce que ça change concrètement** : pour les gens, pour toi.
6. **La nuance** : ce qu'on ne sait pas encore, les autres points de vue, les limites des chiffres.
7. **La chute** : une phrase qui reste, ou une vraie question ouverte.

## Les règles
- **Densité** : chaque phrase apporte une information. On coupe ce qui ne sert pas, mais **jamais une explication nécessaire**.
- **Longueur** : en général 250 à 400 mots (1 à 2 minutes) ; jusqu'à 500 mots pour un sujet de fond. Le sujet décide, pas l'algorithme.
- **À l'oral** : des phrases qu'on peut dire d'une traite. Sujet, verbe, complément. Le vocabulaire juste.
- **Mots techniques** : chacun est expliqué la première fois (« un modèle de langage, c'est-à-dire… »).
- **Chiffres** : arrondis et parlants (« 1 emploi sur 4 » plutôt que « 24,7 % »), toujours avec leur source. On dit d'où vient le chiffre et qui l'a produit.
- **Sources** : au moins 2 sources fiables pour chaque information importante. Elles apparaissent à l'écran (ligne « Source ») et en description.
- **L'écran ne répète pas la voix** : il montre l'essentiel (le chiffre, le nom, la citation, la carte, le schéma).
- **Tutoiement** : on s'adresse au spectateur (« pour toi »), sans familiarité.
- **La question qui guide tout** : *et concrètement, pour toi, ça change quoi ?*

## Le format du fichier `script.md`

```
---
titre: Titre de la vidéo (pour la plateforme et la description)
cover: Titre court de la cover (6 mots max)
cover_chiffre: 0,3 ml           (facultatif : un chiffre fort sur la cover)
domaine: planete               (travail, ecole, sante, culture, info, politique, justice, planete, guerre, economie, quotidien, sport, tech)
description: Deux phrases qui résument la vidéo pour la description TikTok.
hashtags: #IA #ChatGPT #climat #apprendresurtiktok
sources_ecran: Le Monde, OpenAI, Next
---

## accroche
ecran: chiffre
valeur: 0,3 ml
legende: d'eau pour **une** question posée à ChatGPT, selon OpenAI
source: OpenAI, 10 déc. 2026

Le texte dit par la voix. Les **mots-clés** entre deux astérisques
sont mis en avant dans les sous-titres (fond vermillon).

## fait
ecran: article
url: https://www.lemonde.fr/...
surligne: un demi-litre d'eau

Texte…
```

**Les éléments d'écran possibles** (ligne `ecran:`) :

| Élément | Clés | À quoi ça sert |
|---|---|---|
| `titre` | `texte`, `surtitre` | Un titre fort (accroche, changement de partie) |
| `chiffre` | `valeur`, `legende`, `surtitre`, `source` | Un chiffre clé, énorme, en vermillon |
| `citation` | `texte`, `auteur`, `role`, `source` | Une phrase citée mot pour mot |
| `article` | `url`, `surligne`, `titre`, `media`, `date` | La « capture » d'un article (recomposée dans la charte) |
| `carte` | `zone` (monde, europe, france, usa, asie, afrique, moyen-orient, amerique), `pays` (codes ISO : FRA \| DEU), `pays_noirs`, `points` (Paris(2.35,48.85) \| …), `titre`, `legende` | Une carte |
| `schema` | `etapes` (A \| B \| C), `details`, `titre` | Expliquer un mécanisme pas à pas |
| `liste` | `points` (A \| B \| C), `titre` | Énumérer |
| `comparaison` | `barres` (Libellé=12 \| Autre=48), `unite`, `titre` | Comparer des quantités |
| `chronologie` | `dates` (2017=… \| 2022=…), `titre` | Remettre en perspective |
| `texte` | `texte` (*italique* = mot en vermillon) | Une phrase clé, en grand |
| `image` | `fichier`, `credit` | Une image libre de droits (dans le dossier du sujet) |

Toutes acceptent `source:` (affichée en petit sous le visuel), `fond: encre` ou `fond: papier` (par défaut : encre pour l'accroche et la chute, papier pour le reste), et `duree:` (durée minimale du bloc en secondes).

## Le format « breaking » (15 à 20 s)

Pour une info chaude, le jour même. Ajoute `format: breaking` dans l'en-tête du script : toute la vidéo passe sur fond encre, le bandeau affiche « ● Dernière minute », et il n'y a pas de carrousel.

- **3 blocs, 45 mots maximum** : `accroche` (le fait en un chiffre ou une phrase), `fait` (la source, en carte d'article), `chute` (ce qu'on ne sait pas encore).
- Les mêmes règles que pour une vidéo longue : deux sources, pas de conditionnel qui fait peur, et toujours **ce qui n'est pas encore établi**.
- Renvoie vers la version longue si elle existe (« le décryptage complet est sur le compte »), en description plutôt qu'à l'oral.
- Exemple : `sujets/samu-ia-google-breaking/script.md`.

## Le carrousel Instagram

Il est fabriqué tout seul à chaque montage (`./video.sh`), à partir du même script : une image de titre, une image par bloc (le visuel + le texte), une image de sources. Format 4:5 (1080 × 1350). À la main : `python video/carrousel.py sujets/<nom>`. Conseil : un carrousel se lit, la vidéo s'écoute ; si un bloc est très long, coupe-le en deux blocs.
