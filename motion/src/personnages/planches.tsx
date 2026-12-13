// Planches de contrôle : la distribution, les actions, les décors, un essai en gros plan.
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {K, rebond} from './squelette';
import {Perso, FICHES, NomPersonnage} from './personnages';
import {repos, marche, pointe, surprise, doute, tape, brandit, telephone, hoche, parle, sePenche, refuse} from './actions';
import {Tablette, Telephone, Enveloppe, Portable, Dossier, pancarte} from './accessoires';
import {DataCenter, ExterieurDataCenter, SalleDeClasse, CouloirHopital, SalleRegulation, Tribunal, Chambre, BureauDeVote} from './decors';

const Panneau: React.FC<{children?: React.ReactNode; couleur?: string}> = ({children, couleur = K.pale}) => (
  <AbsoluteFill style={{background: couleur}}>{children}</AbsoluteFill>
);
const Etiquette: React.FC<{x: number; y: number; texte: string; couleur?: string; taille?: number}> = ({x, y, texte, couleur = K.nuit, taille = 19}) => (
  <div style={{position: 'absolute', left: x - 150, width: 300, top: y, textAlign: 'center', fontFamily: 'Machinal Doc A', fontSize: taille, letterSpacing: '0.03em', textTransform: 'uppercase', color: couleur}}>{texte}</div>
);

// Essai : un personnage en grand, pour juger le dessin
export const PersoEssai: React.FC<{qui?: NomPersonnage}> = ({qui = 'ingenieur'}) => (
  <Panneau>
    <Perso qui={qui} x={330} y={1500} echelle={2.1} graine={3} tientG={<Tablette />} jeu={[{a: 0, action: telephone()}, {a: 50, action: pointe(900, 500)}]} />
    <Perso qui={qui} x={840} y={1700} echelle={0.9} graine={5} />
    <Perso qui={qui} x={820} y={1000} echelle={0.9} graine={8} jeu={[{a: 0, action: marche()}]} />
  </Panneau>
);

const PANC = pancarte(['Notre', 'eau']);
// Toute la distribution, chacun dans une pose qui lui va
export const PersoPlanche: React.FC = () => {
  const noms = Object.keys(FICHES) as NomPersonnage[];
  const mise: Partial<Record<NomPersonnage, any>> = {
    ingenieur: {tientG: <Tablette />, jeu: [{a: 0, action: telephone()}]},
    ingenieure: {jeu: [{a: 0, action: pointe(900, 200)}]},
    riveraine: {objet: PANC, jeu: [{a: 0, action: brandit({agite: 0.4})}]},
    riverain: {jeu: [{a: 0, action: repos(2)}]},
    riverainJeune: {tientG: <Telephone />, jeu: [{a: 0, action: telephone()}]},
    urgentiste: {jeu: [{a: 0, action: tape()}]},
    juge: {tientG: <Dossier />, jeu: [{a: 0, action: repos()}]},
    jugeUK: {jeu: [{a: 0, action: doute()}]},
    eleve: {jeu: [{a: 0, action: marche()}]},
    eleveF: {jeu: [{a: 0, action: surprise()}]},
    prof: {jeu: [{a: 0, action: pointe(1080, 900)}]},
    parent: {jeu: [{a: 0, action: hoche(9)}]},
    mere: {tientG: <Telephone />, jeu: [{a: 0, action: telephone()}]},
    developpeur: {tientG: <Portable />, jeu: [{a: 0, action: repos()}]},
    developpeuse: {jeu: [{a: 0, action: doute()}]},
    electrice: {tientG: <Enveloppe />, jeu: [{a: 0, action: telephone({x: 70, y: -360})}]},
    electeur: {jeu: [{a: 0, action: hoche(9)}]},
    policier: {jeu: [{a: 0, action: repos()}]},
    policiere: {jeu: [{a: 0, action: pointe(1080, 1500)}]},
  };
  return (
    <Panneau>
      <div style={{position: 'absolute', left: 60, top: 180, fontFamily: 'Machinal Titre A', fontWeight: 850, fontSize: 72, color: K.nuit, textTransform: 'uppercase'}}>La distribution</div>
      {noms.map((n, i) => {
        const col = i % 5, lig = Math.floor(i / 5);
        const x = 124 + col * 208, y = 650 + lig * 400;
        return <React.Fragment key={n}>
          <Perso qui={n} x={x} y={y} echelle={0.54} graine={i + 2} {...(mise[n] || {})} />
          <Etiquette x={x} y={y + 14} texte={FICHES[n].nom} />
        </React.Fragment>;
      })}
      <Perso qui="riveraine" variante={{vue: 'dos'}} x={956} y={1850} echelle={0.54} graine={40} />
      <Etiquette x={956} y={1864} texte="vue de dos" />
    </Panneau>
  );
};

// Un personnage enchaîne toutes les actions (60 images chacune)
const MOTS = [{mot: 'Bonjour', debut: 0.2, fin: 0.7}, {mot: 'voici', debut: 0.8, fin: 1.1}, {mot: 'la', debut: 1.1, fin: 1.2}, {mot: 'démonstration.', debut: 1.2, fin: 1.9}];
export const ACTIONS_DEMO = ['repos', 'marche', 'parle', 'pointe', 'surprise', 'doute', 'tape', 'téléphone', 'hoche', 'brandit'];
export const PersoActions: React.FC = () => {
  const f = useCurrentFrame();
  const D = 60, k = Math.min(ACTIONS_DEMO.length - 1, Math.floor(f / D));
  const tel = k === 7;
  return (
    <Panneau>
      <div style={{position: 'absolute', left: 60, top: 200, fontFamily: 'Machinal Titre A', fontWeight: 850, fontSize: 110, color: K.nuit, textTransform: 'uppercase'}}>{ACTIONS_DEMO[k]}</div>
      <Perso qui="developpeuse" x={460} y={1300} echelle={1.5} graine={4} tientG={tel ? <Telephone /> : undefined} objet={PANC}
        jeu={[
          {a: 0, action: repos()},
          {a: D, action: marche()},
          {a: 2 * D, action: parle(MOTS, {decalage: 4})},
          {a: 3 * D, action: pointe(950, 520)},
          {a: 4 * D, action: surprise(), courbe: rebond, trans: 12},
          {a: 5 * D, action: doute(), trans: 18},
          {a: 6 * D, action: tape()},
          {a: 7 * D, action: telephone()},
          {a: 8 * D, action: hoche(3)},
          {a: 9 * D, action: brandit()},
        ]} />
    </Panneau>
  );
};

// Les décors, un par vignette (planche fixe : 8 vignettes de 540×960)
export const DecorsPlanche: React.FC = () => {
  const D: [string, React.ReactNode][] = [
    ['Data center', <><DataCenter /><Perso qui="ingenieur" x={300} y={1262} echelle={1.05} graine={2} /></>],
    ['Extérieur du data center', <><ExterieurDataCenter niveau={0.3} /><Perso qui="riveraine" x={300} y={1270} echelle={0.75} graine={3} /></>],
    ['Salle de classe', <><SalleDeClasse couche="arriere" /><Perso qui="prof" x={760} y={1250} echelle={1} graine={4} miroir jeu={[{a: 0, action: pointe(400, 700)}]} /><Perso qui="eleve" x={300} y={1290} echelle={1} graine={5} /><SalleDeClasse couche="avant" /></>],
    ['Couloir d\'hôpital', <><CouloirHopital /><Perso qui="urgentiste" x={420} y={1250} echelle={1} graine={6} /></>],
    ['Salle de régulation', <><SalleRegulation couche="arriere" /><SalleRegulation couche="milieu" /><Perso qui="urgentiste" x={380} y={1262} echelle={1.05} graine={7} jeu={[{a: 0, action: tape({x: 120, y: -330})}]} /><SalleRegulation couche="avant" /></>],
    ['Tribunal', <><Tribunal couche="arriere" /><Perso qui="juge" x={540} y={1160} echelle={0.95} graine={8} /><Tribunal couche="milieu" /><Tribunal couche="avant" /></>],
    ['Chambre', <><Chambre /><Perso qui="mere" x={720} y={1290} echelle={1} graine={9} miroir /></>],
    ['Bureau de vote', <><BureauDeVote /><Perso qui="electrice" x={560} y={1270} echelle={1} graine={10} tientG={<Enveloppe />} jeu={[{a: 0, action: telephone({x: 80, y: -370})}]} /></>],
  ];
  return (
    <AbsoluteFill style={{background: K.papier}}>
      {D.map(([nom, n], i) => (
        <div key={i} style={{position: 'absolute', left: (i % 4) * 540, top: Math.floor(i / 4) * 960, width: 540, height: 960, overflow: 'hidden'}}>
          <div style={{position: 'absolute', width: 1080, height: 1920, transform: 'scale(0.5)', transformOrigin: '0 0', background: K.nuit}}>
            {n}
            <div style={{position: 'absolute', left: 60, top: 190, fontFamily: 'Machinal Titre A', fontWeight: 850, fontSize: 84, color: K.papier, textTransform: 'uppercase', textShadow: `0 0 18px ${K.nuit}`}}>{nom}</div>
          </div>
        </div>
      ))}
    </AbsoluteFill>
  );
};
