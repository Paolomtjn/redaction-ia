# → https://paolomtjn.github.io/redaction-ia/

**Rédaction** : la plateforme du média (nom provisoire : *Contrecoup*), sur l'impact de l'IA dans la société.
Veille traduite en français, conférence de rédaction, scripts, montage vidéo automatique, calendrier, charte graphique.

- **En ligne** : ouvre le lien ci-dessus (ordi ou téléphone).
- **Studio sur le Mac** : `./studio.sh` ouvre la même plateforme avec les boutons qui lancent les outils.
- **Faire une vidéo** : `./video.sh sujets/mon-sujet/`
- **Monter une facecam** : `./facecam.sh ../rushes/ma-video.mp4 "Titre" domaine`
- **Mettre en ligne** : `./publier.sh mon-sujet` (le site uniquement, jamais les réseaux sociaux)
- **Vérifier que tout va bien** : `./tests.sh`
- **Activer la veille automatique en ligne** (une fois) : `./activer-robots.sh`

Le mode d'emploi complet est dans la plateforme (« Mode d'emploi ») et dans `MODE_EMPLOI.md`.

## Comment c'est rangé
```
docs/                 la plateforme (publiée par GitHub Pages)
  data/               les données lues par la plateforme (veille, sujets, calendrier…)
  videos/             les vidéos finies (mp4 + cover + description + carrousel Instagram)
  da/                 la charte graphique
sujets/<sujet>/       une fiche par sujet : sujet.json (sources, faits, statut) + script.md
veille/               le moteur de veille (lancé toutes les 30 min par GitHub Actions)
sources.yml           les sources de la veille
video/                l'outil de montage (motion design, breaking, facecam, carrousel, covers, musique)
da/                   la charte (CHARTE.md, BIO.md) et l'outil qui fabrique les logos
robots-github/        les robots GitHub Actions, à activer avec ./activer-robots.sh
tests/                les tests automatiques
outils/               le studio, la création de sujets, la construction des données
state/                la mémoire de la veille (articles vus, traductions)
```

Ce qui ne va **jamais** en ligne (voir `.gitignore`) : la voix de Paolo, les modèles de voix, les rushes, les fichiers de travail, les clés.
