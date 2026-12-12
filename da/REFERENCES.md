# Références motion design : ce que Machinal en retient

Analyse rédigée le 12 décembre 2026 (session du soir), à partir de ce que je connais de ces formats (je n'ai pas regardé de vidéo ce soir : aucun outil ne me permet de lire une vidéo, et je n'ai téléchargé aucun extrait protégé). Chaque point se traduit par une règle du moteur `motion/`.

## *Le Dessous des cartes* (Arte)
- **La carte est un plateau de jeu** : on part d'un plan large, puis on zoome sur la région dont on parle ; les flèches et les zones se dessinent sur la carte, jamais posées d'un coup.
- **Un seul fait par plan**, avec une légende courte écrite en gros. La voix ajoute la nuance, l'image donne le repère.
- **Palette restreinte, sens fixe des couleurs** : une couleur = une idée tout au long de l'épisode.
→ Machinal : le jaune signifie toujours « ce qui compte » (le chiffre, la phrase clé) ; le rouge-orange signifie toujours « ce qui est contesté / barré / non compté ». Composant `Camera` avec cadrages successifs.

## Vox (*Explained*, les explications de Johnny Harris à l'époque de Vox)
- **Le document comme preuve** : la capture d'un article, d'un rapport ou d'une loi apparaît comme un objet imprimé, la caméra plonge sur la phrase, et la phrase est surlignée. Le spectateur voit la source au lieu de la croire sur parole.
- **Matière physique** : papier, ombres, scotch, découpes, grain. C'est ce qui donne la sensation « fait à la main ».
- **Rythme** : un élément nouveau toutes les 1 à 2 secondes, calé sur la voix.
→ Machinal : composants `Papier` (ombre de contact + ombre ambiante, qui se resserre quand la feuille se pose), `Scotch`, surligneur au feutre, et les animations déclenchées sur le mot prononcé (fonction `quand()`).

## Johnny Harris (sa chaîne)
- **Cartes animées et caméra qui voyage** entre les échelles (le monde → le pays → la ville).
- **Annotations à la main** : entourages, flèches, ratures qui se tracent avec le geste.
- **Design sonore très présent** : chaque mouvement a son son (papier, feutre, souffle), mais mixé bas.
→ Machinal : `Entourage`, `Fleche`, `Barre` (ratures), `Tampon`, et une banque de sons à variantes (aucun son identique deux fois de suite).

## *Le Monde* (vidéos « décryptage »)
- **Sobriété** : typographie de presse, peu de couleurs, de l'espace autour du chiffre.
- **Sources visibles à l'écran** en permanence, discrètes.
- **Textes courts et exacts** : pas d'effet sans information.
→ Machinal : la ligne de source en police « document » en haut de chaque plan (`Source`), et la règle « 2 sources par fait » héritée de la rédaction.

## Bloomberg et *The Economist* (vidéo)
- **Les données se construisent** : la barre pousse, le compteur défile, la courbe se trace ; jamais de graphique qui apparaît fini.
- **Hiérarchie typographique stricte** : un très gros chiffre, une légende, une source.
- **Grille** : tout est aligné sur les mêmes marges.
→ Machinal : `Compteur` (avec un léger flou de vitesse pendant qu'il tourne), barres qui poussent avec une courbe accélération/ralentissement, marges fixes (64-70 px à gauche).

## Ce que je n'ai pas repris
- Les fonds en dégradé lisse et les ombres floues uniformes (la signature visuelle des contenus générés).
- Les transitions « gadget » (glitch, rotation 3D gratuite) : chaque transition de Machinal est motivée (zoom dans le document, page qui tourne, poussée vers la suite).
- La musique omniprésente : elle baisse sous la voix et se tait une demi-seconde avant le chiffre le plus fort.
