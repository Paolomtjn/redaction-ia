// Les 3 pistes de direction artistique de Machinal.
// Chaque piste = polices + couleurs + élément signature. La piste choisie est "rotative".
export type Piste = {
  id: string;
  nom: string;
  fond: string;        // fond principal (plein écran)
  fondProfond: string; // vignettage / dégradé de profondeur
  papier: string;      // couleur des documents
  encre: string;       // texte sur papier
  texteFond: string;   // texte sur le fond
  accent: string;      // couleur signature (surligneur, mots-clés)
  accent2: string;     // seconde couleur (alertes, tampons)
  attenue: string;     // texte secondaire
  titre: string;       // famille de titre
  texte: string;       // famille de texte
  doc: string;         // famille document
  titreCasse: 'upper' | 'none';
  titreInterlettre: number; // em
  titreInterligne: number;
  titreGraisse: number;
  signature: 'surligneur' | 'tampon' | 'trait';
  surligneurMelange: 'multiply' | 'normal' | 'screen';
};

export const PISTES: Record<string, Piste> = {
  rotative: {
    id: 'rotative', nom: 'A · Rotative',
    fond: '#10243F', fondProfond: '#0A1729', papier: '#F2F1EC', encre: '#14181F', texteFond: '#F2F1EC',
    accent: '#EEFF41', accent2: '#FF5B3A', attenue: '#8FA3BF',
    titre: 'Machinal Titre A', texte: 'Machinal Texte A', doc: 'Machinal Doc A',
    titreCasse: 'upper', titreInterlettre: 0.005, titreInterligne: 0.86, titreGraisse: 850,
    signature: 'surligneur', surligneurMelange: 'multiply',
  },
  archive: {
    id: 'archive', nom: 'B · Archive',
    fond: '#1C2B24', fondProfond: '#111C17', papier: '#E4DDCB', encre: '#1A1A17', texteFond: '#E9E4D6',
    accent: '#FF6A13', accent2: '#2F6BFF', attenue: '#93A39A',
    titre: 'Machinal Titre B', texte: 'Machinal Texte B', doc: 'Machinal Doc B',
    titreCasse: 'none', titreInterlettre: -0.02, titreInterligne: 0.95, titreGraisse: 400,
    signature: 'tampon', surligneurMelange: 'multiply',
  },
  labo: {
    id: 'labo', nom: 'C · Labo',
    fond: '#EDEEF0', fondProfond: '#D9DBDF', papier: '#FFFFFF', encre: '#0B0B0C', texteFond: '#0B0B0C',
    accent: '#5A2EFF', accent2: '#00C27A', attenue: '#6B6F78',
    titre: 'Machinal Titre C', texte: 'Machinal Texte C', doc: 'Machinal Doc C',
    titreCasse: 'upper', titreInterlettre: 0.0, titreInterligne: 0.9, titreGraisse: 400,
    signature: 'trait', surligneurMelange: 'normal',
  },
};

// Zones de sécurité TikTok / Reels (1080×1920)
export const ZONE = {haut: 170, bas: 430, droite: 130, gauche: 64, sousTitresBas: 470};
