// La distribution : les figures types de Machinal. Une fiche = des paramètres ; le dessin est fait par pieces.tsx.
// Une seule touche de jaune par personnage (casque, sac, écouteurs, pancarte, enveloppe…).
import React from 'react';
import {K, Personnage, PersonnageProps} from './squelette';
import {Fiche, construire} from './pieces';

export const FICHES = {
  // Data center : veste de travail, casque de chantier jaune, badge
  ingenieur: {nom: 'ingénieur', peau: 'kraft', carrure: 1.04, cheveux: 'court', couleurCheveux: K.encre, coiffe: 'casque', couleurCoiffe: K.jaune, haut: 'veste', couleurHaut: K.moyen, couleurDetail: K.papier, couleurBas: K.nuit, badge: true, barbe: true},
  ingenieure: {nom: 'ingénieure', peau: 'brun', carrure: 0.92, stature: 0.96, cheveux: 'queue', couleurCheveux: K.encre, coiffe: 'casque', couleurCoiffe: K.jaune, haut: 'veste', couleurHaut: K.papier, couleurDetail: K.clair, couleurBas: K.moyen, badge: true},
  // Riverains : manteau, écharpe ; la pancarte (jaune) se passe par la prop « objet »
  riverain: {nom: 'riverain', peau: 'clair', carrure: 1.1, cheveux: 'degarni', couleurCheveux: K.clair, haut: 'manteau', couleurHaut: K.moyen, couleurDetail: K.papier, echarpe: K.papier, couleurBas: K.encre, lunettes: true},
  riveraine: {nom: 'riveraine', peau: 'kraft', carrure: 0.9, stature: 0.95, cheveux: 'carre', couleurCheveux: K.encre, haut: 'manteau', couleurHaut: K.papier, couleurDetail: K.clair, echarpe: K.rouge, couleurBas: K.nuit},
  riverainJeune: {nom: 'riverain (jeune)', peau: 'brun', carrure: 0.98, cheveux: 'crepu', couleurCheveux: K.encre, coiffe: 'bonnet', couleurCoiffe: K.clair, haut: 'sweat', couleurHaut: K.nuit, couleurDetail: K.papier, couleurBas: K.moyen, chaussures: K.papier},
  // Régulation du Samu : blouse blanche à manches courtes, casque-micro (touche jaune)
  urgentiste: {nom: 'urgentiste', peau: 'brun', carrure: 0.94, stature: 0.97, cheveux: 'chignon', couleurCheveux: K.encre, coiffe: 'casque-micro', couleurCoiffe: K.jaune, haut: 'blouse', couleurHaut: K.papier, couleurDetail: K.moyen, manches: 'courtes', couleurBas: K.moyen, chaussures: K.papier},
  // Juge : robe noire, rabat blanc ; version britannique avec perruque
  juge: {nom: 'juge', peau: 'clair', carrure: 1.0, cheveux: 'carre', couleurCheveux: K.clair, haut: 'robe', couleurHaut: K.encre, couleurDetail: K.papier, couleurBas: K.encre, lunettes: true},
  jugeUK: {nom: 'juge (Royaume-Uni)', peau: 'kraft', carrure: 1.06, cheveux: 'court', couleurCheveux: K.encre, coiffe: 'perruque', couleurCoiffe: K.papier, haut: 'robe', couleurHaut: K.encre, couleurDetail: K.papier, couleurBas: K.encre},
  // Élève : sweat, sac à dos jaune
  eleve: {nom: 'élève', peau: 'kraft', carrure: 0.86, stature: 0.84, cheveux: 'meche', couleurCheveux: K.brun, haut: 'sweat', couleurHaut: K.clair, couleurDetail: K.papier, sac: K.jaune, couleurBas: K.nuit, chaussures: K.papier},
  eleveF: {nom: 'élève (fille)', peau: 'brun', carrure: 0.84, stature: 0.82, cheveux: 'queue', couleurCheveux: K.encre, haut: 'pull', couleurHaut: K.papier, couleurDetail: K.rouge, sac: K.jaune, couleurBas: K.moyen, chaussures: K.papier},
  prof: {nom: 'prof', peau: 'clair', carrure: 0.92, stature: 0.97, cheveux: 'chignon', couleurCheveux: K.brun, haut: 'blazer', couleurHaut: K.moyen, couleurDetail: K.papier, bas: 'jupe', couleurBas: K.nuit, couleurJambes: K.encre, lunettes: true},
  parent: {nom: 'parent', peau: 'brun', carrure: 1.06, cheveux: 'rase', couleurCheveux: K.encre, barbe: true, haut: 'pull', couleurHaut: K.clair, couleurDetail: K.papier, couleurBas: K.nuit},
  mere: {nom: 'parent (mère)', peau: 'clair', carrure: 0.9, stature: 0.95, cheveux: 'long', couleurCheveux: K.brun, haut: 'pull', couleurHaut: K.moyen, couleurDetail: K.papier, couleurBas: K.encre},
  // Développeur : hoodie, ordinateur portable (prop tientG) ; écouteurs jaunes
  developpeur: {nom: 'développeur', peau: 'clair', carrure: 1.0, cheveux: 'meche', couleurCheveux: K.encre, coiffe: 'casque-micro', couleurCoiffe: K.jaune, haut: 'sweat', couleurHaut: K.nuit, couleurDetail: K.papier, couleurBas: K.moyen, chaussures: K.papier, lunettes: true},
  developpeuse: {nom: 'développeuse', peau: 'kraft', carrure: 0.9, stature: 0.95, cheveux: 'carre', couleurCheveux: K.encre, haut: 'sweat', couleurHaut: K.moyen, couleurDetail: K.jaune, couleurBas: K.nuit, chaussures: K.papier},
  // Électrice : manteau court (blazer), jupe ; l'enveloppe jaune se passe par tientG
  electrice: {nom: 'électrice', peau: 'kraft', carrure: 0.9, stature: 0.94, cheveux: 'long', couleurCheveux: K.encre, haut: 'blazer', couleurHaut: K.clair, couleurDetail: K.papier, bas: 'jupe', couleurBas: K.moyen, couleurJambes: K.nuit},
  electeur: {nom: 'électeur', peau: 'clair', carrure: 1.08, cheveux: 'degarni', couleurCheveux: K.clair, haut: 'manteau', couleurHaut: K.nuit, couleurDetail: K.papier, echarpe: K.clair, couleurBas: K.moyen},
  // Policier : uniforme générique, sans insigne réel
  policier: {nom: 'policier', peau: 'clair', carrure: 1.12, cheveux: 'court', couleurCheveux: K.brun, coiffe: 'casquette', couleurCoiffe: K.nuit, haut: 'uniforme', couleurHaut: K.nuit, couleurDetail: K.pale, couleurBas: K.nuit},
  policiere: {nom: 'policière', peau: 'brun', carrure: 0.96, stature: 0.96, cheveux: 'chignon', couleurCheveux: K.encre, coiffe: 'casquette', couleurCoiffe: K.nuit, haut: 'uniforme', couleurHaut: K.nuit, couleurDetail: K.pale, couleurBas: K.nuit},
} satisfies Record<string, Fiche>;
export type NomPersonnage = keyof typeof FICHES;

const cache = new Map<string, ReturnType<typeof construire>>();
export const piecesDe = (nom: NomPersonnage | Fiche, variante?: Partial<Fiche>) => {
  const fiche: Fiche = {...(typeof nom === 'string' ? (FICHES[nom] as Fiche) : nom), ...variante};
  const cle = JSON.stringify(fiche);
  if (!cache.has(cle)) cache.set(cle, construire(fiche));
  return {pieces: cache.get(cle)!, fiche};
};

// <Perso qui="ingenieur" x={540} y={1300} echelle={1.2} jeu={[…]} />
// variante : pour changer une teinte, une coiffure, ou passer en vue de dos ({vue: 'dos'})
export type PersoProps = Omit<PersonnageProps, 'pieces'> & {qui: NomPersonnage | Fiche; variante?: Partial<Fiche>};
export const Perso: React.FC<PersoProps> = ({qui, variante, echelle = 1, ...reste}) => {
  const {pieces, fiche} = piecesDe(qui, variante);
  return <Personnage pieces={pieces} echelle={echelle * (fiche.stature ?? 1)} {...reste} />;
};
