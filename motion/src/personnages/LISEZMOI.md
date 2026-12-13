# Personnages et décors « cut-out » : mode d'emploi

Tout est du SVG construit et animé par le moteur (aucune image). Fichiers : `squelette.tsx` (rig, poses, vie permanente),
`pieces.tsx` (dessin), `personnages.tsx` (distribution), `actions.ts`, `accessoires.tsx`, `decors.tsx`, `scenes_eau.tsx`, `planches.tsx`.

## Mettre un personnage dans une scène
```tsx
import {Perso, marche, trajetMarche, consulte, pointe, Tablette, DataCenter} from '../personnages';
const trajet = trajetMarche(-150, 260, 0, 1.1);          // x de départ, x d'arrivée, image de départ, échelle
<DataCenter couche="arriere" /><DataCenter couche="milieu" />
<Perso qui="ingenieure" x={trajet.x(f)} y={1262} echelle={1.1} graine={7} tientG={<Tablette />}
  jeu={[{a: 0, action: marche()}, {a: trajet.fin, action: consulte()}, {a: 90, action: pointe(800, 640), trans: 12}]} />
<DataCenter couche="avant" />
```
- `x, y` : position des **pieds** à l'écran (1080×1920). `echelle` 1 = 600 px de haut. `miroir` : regarde à gauche. `debut` : image zéro du jeu.
- `jeu` : liste de `{a, action, trans?, courbe?}` ; `a` = image de départ, `trans` = durée du passage (14 par défaut), `courbe` = `elan` (anticipation + dépassement) ou `rebond`.
- `graine` : **une graine différente par personnage** (respiration, clignements et regard décalés).
- `tientG` / `tientD` : objet dans une main (`Tablette`, `Telephone`, `Enveloppe`, `Portable`, `Dossier`). `objet={pancarte(['Notre', 'eau'])}` : objet à deux mains, visible pendant `brandit()` ou `portePancarte()`.
- `variante={{…}}` : change une teinte, une coiffure, `vue: 'dos'`. `cerne={K.papier}` : liseré clair sur fond sombre. `vie={0}` : fige.
- G / D = côté gauche / droit **de l'écran** (sans miroir) : G est le bras de devant, D celui de derrière.

## Les personnages (`FICHES`)
ingenieur, ingenieure, riverain, riveraine, riverainJeune, urgentiste, juge, jugeUK (perruque), eleve, eleveF, prof, parent, mere,
developpeur, developpeuse, electrice, electeur, policier, policiere (uniforme générique, sans insigne).

## Les actions
`repos(0|1|2)`, `marche({cycle, amplitude})` + `trajetMarche`, `parle(mots)` (bouche calée sur les mots `{mot, debut, fin}` de la scène, gestes sur les mots longs),
`pointe(x, y, {bras})` (coordonnées d'écran), `regarde(x, y)`, `surprise()` (avec `courbe: rebond`), `doute()`, `sePenche()`, `tape()` / `ecrit()`,
`brandit()`, `portePancarte()`, `telephone()` / `consulte()`, `hoche(n)`, `refuse(n)`.
Une action est une fonction `(image, ctx) => pose partielle` : pour en créer une, renvoyer les angles voulus (voir le type `Pose`).

## Les décors
`DataCenter` (`eteint`, `allumees`, `compteur`), `ExterieurDataCenter` (`niveau` de la rivière, `jauge`), `SalleDeClasse`, `CouloirHopital`,
`SalleRegulation`, `Tribunal`, `Chambre`, `BureauDeVote`. Props communes : `couche` (`arriere` | `milieu` | `avant` | `tout`), `cam={{x, y}}` (parallaxe), `x, y, echelle, miroir`.
Sol des personnages : y ≈ 1250 à 1290. Objets isolés : `CompteurEau`, `Tuyau`, `Panache`, `Ecran` (à placer dans un `<svg>`).

## Créer un personnage
Ajouter une fiche dans `FICHES` (`personnages.tsx`) : peau (`clair` | `kraft` | `brun`), `carrure`, `stature`, `cheveux`, `coiffe`, `haut`
(`veste`, `blazer`, `manteau`, `pull`, `sweat`, `blouse`, `robe`, `uniforme`), couleurs, `bas: 'jupe'`, `badge`, `echarpe`, `sac`, `lunettes`, `barbe`.
Une nouvelle coiffure ou tenue se dessine dans `pieces.tsx` (`coiffures`, `coiffes`, `hauts`), dans le repère : pieds en (0,0), crâne vers y = −600.

## Contrôler
`npx remotion still src/indexPerso.ts PersoPlanche /tmp/perso/planche.png --frame=40 --scale=0.5` ; compositions : `PersoPlanche`, `PersoActions`,
`DecorsPlanche`, `EauIngenieurTest`, `EauRiverainsTest`, `PersoEssai`.
