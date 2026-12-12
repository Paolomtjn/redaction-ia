# La Rédaction est en ligne, avec 5 vidéos prêtes à relire

> Plateforme en ligne, veille traduite en français (74 sources), nom proposé (Contrecoup), charte complète, 5 vidéos d'environ 2 min à 2 min 40 sur 5 sujets vérifiés, un format court « breaking », des carrousels Instagram, et le format facecam testé. Pas de voix : le dossier voix/ était vide.

## En 5 lignes

1. **La plateforme** est en ligne : [paolomtjn.github.io/redaction-ia](https://paolomtjn.github.io/redaction-ia/). Sur ton Mac, `./studio.sh` ouvre la même interface avec les boutons qui fabriquent les vidéos.
2. **La veille** lit 74 sources (dont Le Monde, Le Figaro, Libé, Les Échos, franceinfo, Arte), traduit tout en français et classe par domaine. Elle s'est mise à jour toute la nuit depuis ton Mac (dernier passage à 8h20 : 2 530 articles, 64 gros sujets) et continue jusqu'à midi ; pour qu'elle tourne toute seule en ligne, lance `./activer-robots.sh` (voir plus bas).
3. **Nom proposé : Contrecoup** (« ce que l'IA fait à la société »). Charte complète : [la charte](https://paolomtjn.github.io/redaction-ia/da/charte.html).
4. **5 vidéos finies**, une par domaine (santé, planète, vie quotidienne, politique, culture), sans voix, faits vérifiés sur au moins 2 sources : onglet [Vidéos](https://paolomtjn.github.io/redaction-ia/#/videos). Plus une version « breaking » de 22 s (Samu), un carrousel Instagram par sujet, et une proposition de vidéo épinglée de présentation.
5. **Le format facecam** est prêt (`./facecam.sh`) et testé sur une interview libre de droits, faute de rush de toi.

## Les liens

- La plateforme : [paolomtjn.github.io/redaction-ia/](https://paolomtjn.github.io/redaction-ia/)
- Les vidéos : [paolomtjn.github.io/redaction-ia/#/videos](https://paolomtjn.github.io/redaction-ia/#/videos)
- La charte graphique : [paolomtjn.github.io/redaction-ia/da/charte.html](https://paolomtjn.github.io/redaction-ia/da/charte.html)
- Le mode d'emploi : [paolomtjn.github.io/redaction-ia/#/mode-emploi](https://paolomtjn.github.io/redaction-ia/#/mode-emploi)
- Le code (public) : [github.com/Paolomtjn/redaction-ia](https://github.com/Paolomtjn/redaction-ia)

## Le nom : 3 propositions, un favori

- **Contrecoup** (favori). Le contrecoup, c'est la conséquence indirecte d'un choc : l'IA est le choc, on raconte ses contrecoups. Le pseudo exact est pris, mais **@contrecoup.media** est libre sur TikTok et Instagram, et contrecoupmedia.fr / .com sont libres.
- **Machinal**. Ce que les machines font, et ce qu'on finit par faire machinalement avec elles. @lemachinal libre sur TikTok et Instagram, lemachinal.fr et .com libres.
- **Retombées**. Le plus disponible (TikTok exact, .fr, .com), mais plus long, avec un accent, et « retombées médiatiques » brouille un peu.

La charte ne dépend pas du nom : si tu en choisis un autre, une commande refait les logos, la plateforme, les vidéos et les covers. Avant de créer les comptes, vérifie le nom sur la base des marques de l'INPI (gratuit, data.inpi.fr).

## La voix : mon avis honnête

**Il n'y a aucun extrait de voix reconstruite : le dossier `voix/` était vide, donc je n'ai rien cloné.** C'était la règle : jamais une voix de synthèse générique. Les 5 vidéos sont donc sans voix (texte à l'écran mot par mot + musique), et ça tient très bien : beaucoup regardent TikTok sans le son.

Mon conseil : **enregistre-toi pour de vrai** avant de cloner. Pour chaque sujet, le texte à lire est prêt (`sujets/<nom>/texte-a-lire.txt`, sur ton Mac). Lis-le dans le Dictaphone, dépose le fichier dans `~/media-ia/voix/<nom>.m4a`, clique sur « Générer la voix » puis « Monter la vidéo » : le son est nettoyé et les sous-titres se calent sur ta voix. Ta vraie voix sera toujours meilleure et plus crédible qu'un clone.

Pour le clonage plus tard : il faut 2 à 3 min de lecture propre dans `~/media-ia/voix/echantillons/` et **environ 10 Go libres** (ton disque n'a qu'environ 2 Go libres). Outil recommandé : **Chatterbox Multilingual** (licence MIT, français, filigrane audio invisible) ; F5-TTS est écarté (poids du modèle interdits en usage commercial). Détails dans le mode d'emploi. Tes enregistrements ne partent jamais en ligne : c'est bloqué à trois endroits (.gitignore, script de publication, test automatique).

## La relecture des scripts

Après l'écriture, une relecture indépendante a revérifié chaque chiffre, date et citation sur les sources (sauf Le Monde et le site de l'autorité néerlandaise, illisibles automatiquement). Tout le reste est confirmé. Corrigé avant montage :

- **Samu** : « +25 % » devient « +20 à 25 % » (les sources donnent une fourchette).
- **Présidentielle** : « départager *deux* candidats » devient « des candidats » (texte exact de Terra Nova) ; le chiffre de 17 %, non publié dans le texte de la note, est retiré du graphique.
- **Jouets** : citation correctement attribuée à ICI (avec AFP) ; « en quelques minutes » retiré (les sources divergent).
- **Getty** : l'accroche généralisait trop (« pas de contrefaçon ») : elle dit maintenant ce que la cour a jugé, dans ce dossier précis.
- **ChatGPT** : « questions *médianes* », « l'étude la plus complète à ce jour » (pas « la première »), et la limite : les chiffres ne couvrent qu'un peu plus d'un quart de la capacité de calcul d'OpenAI.

**À trancher par toi** : dans la vidéo Présidentielle, le bloc « concrètement » parle des Pays-Bas plus que du spectateur ; dans Getty, « paires image-texte » simplifie « paires lien-texte » du jugement. Rien de faux, mais tu peux préférer reformuler.

## Faire une vidéo en 3 étapes

1. **Choisir** : dans la Veille, « En faire une vidéo ».
2. **Écrire** : « Préparer le sujet » contrôle les sources et écrit le plan du script ; tu écris le texte (ou tu demandes à Claude, puis tu relis) en suivant le guide d'écriture.
3. **Monter** : « Monter la vidéo » (environ 1 min). Relis-la, puis « Mettre en ligne sur la plateforme ». Rien n'est publié sur tes réseaux : c'est toi qui postes.

## Ce que tu dois faire

1. **Regarder les 5 vidéos** et me dire ce qui ne va pas (ton, rythme, faits). Rien n'a été publié sur tes réseaux.
2. **Activer les robots** (2 min, une seule fois) : dans le Terminal, `cd ~/media-ia/redaction-ia && ./activer-robots.sh`, puis autoriser dans le navigateur. Sans ça, la veille en ligne s'arrête à midi.
3. **Valider la vidéo épinglée** de présentation (« Contrecoup, c'est quoi ? », dans Vidéos) : elle parle à la première personne, en ton nom, donc c'est à toi de dire si le texte te va (`sujets/presentation-contrecoup/script.md`).
4. **Choisir le nom** dans la short-list, vérifier l'INPI, puis créer les comptes toi-même.
5. **T'enregistrer** sur un des sujets (le texte est prêt) pour tester ta vraie voix.
6. **Filmer un vrai rush** facecam et le déposer dans `~/media-ia/rushes/`.
7. Si tu veux le clonage : libérer de la place sur le disque.

## Les vidéos, une par une

- **L'IA de Google fait-elle déborder le Samu ?** (santé, 2 min 26) + version breaking (22 s)
- **ChatGPT, l'eau et l'électricité : ce que les chiffres d'OpenAI ne disent pas** (planète, 2 min 36)
- **Peluches à IA : ce qu'elles entendent, ce qu'elles répondent, ce que dit la loi** (vie quotidienne, 2 min 38)
- **Présidentielle 2027 : 42 % ou un quart ? Ce que dit vraiment le sondage** (politique, 2 min 08)
- **Getty perd contre Stability AI : entraîner une IA ailleurs, ça change tout ?** (culture, 2 min 28)
- **Contrecoup, c'est quoi ?** (vidéo épinglée, 57 s, à valider)
- **Essai facecam** (53 s) : test technique sur une interview libre de droits, pas à publier.

Toutes sans voix, son réglé au niveau des réseaux, sources en description.

## Problèmes rencontrés

- **Les robots GitHub** (veille automatique en ligne) n'ont pas pu être installés : ta connexion GitHub n'a pas le droit « workflow ». Je n'ai pas contourné cette protection. En attendant, la veille tourne depuis ton Mac.
- **Disque presque plein** (environ 2 Go libres) : pas de gros modèles (pas de clonage, pas de Remotion). Le moteur vidéo utilise Chrome, déjà installé.
- **Pas de voix ni de rush** : vidéos sans voix ; facecam testé sur une interview libre de droits (Cornilleau, CC BY 3.0).
- **Photos de presse** retirées des cartes d'articles (droits d'auteur) : titre et chapô à la place.
- Petits pièges techniques réglés au passage (ffmpeg 8, OpenCV 5, découpage des mots par Whisper) : détails dans le journal (`~/media-ia/JOURNAL.md`).

- **Taille du dépôt** : chaque remontage des vidéos alourdit l'historique (environ 200 Mo aujourd'hui, la limite pratique est 1 Go). À surveiller ; je pourrai faire le ménage si besoin.

## La suite

- Ta voix sur les 5 sujets (le montage se refait en 1 min par vidéo).
- Un vrai rush facecam.
- Choisir le rythme de publication (proposé dans le Calendrier : 3 vidéos par semaine).
