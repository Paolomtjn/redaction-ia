// Bibliothèque de personnages et de décors « cut-out » de Machinal. Mode d'emploi : LISEZMOI.md ; style : STYLE.md.
export {K, PEAUX, Personnage, REPOS, pose, mixPose, elan, rebond, doux, flotte, evalJeu, ik2, morpho} from './squelette';
export type {Pose, Action, Cle, Ctx, PersonnageProps, ObjetDeuxMains, FormeMain, Pieces} from './squelette';
export {construire, melange, ombreDe, Trame, trame} from './pieces';
export type {Fiche, Coiffure, Coiffe, Haut} from './pieces';
export {Perso, FICHES, piecesDe} from './personnages';
export type {NomPersonnage, PersoProps} from './personnages';
export {repos, marche, vitesseMarche, trajetMarche, pointe, regarde, surprise, doute, sePenche, tape, ecrit, brandit, portePancarte, telephone, consulte, hoche, refuse, parle, boucheAuTemps} from './actions';
export {Tablette, Telephone, Enveloppe, Portable, Dossier, pancarte} from './accessoires';
export {DataCenter, ExterieurDataCenter, SalleDeClasse, CouloirHopital, SalleRegulation, Tribunal, Chambre, BureauDeVote, CompteurEau, Tuyau, Panache, Ecran, BAIES_DATA_CENTER} from './decors';
export type {DecorProps, Couche} from './decors';
export {EauIngenieur, EauRiverains} from './scenes_eau';
