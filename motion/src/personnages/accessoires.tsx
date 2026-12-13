// Les accessoires : objets tenus dans une main (dessinés autour de la paume, bras pendant vers le bas)
// et objets tenus à deux mains (pancarte, dans le repère du buste).
import React from 'react';
import {K, ObjetDeuxMains} from './squelette';
import {ombreDe} from './pieces';

// Tablette tenue par le bord : elle dépasse de la main vers l'avant
export const Tablette: React.FC<{couleur?: string; ecran?: string}> = ({couleur = K.encre, ecran = K.pale}) => (
  <g transform="rotate(-78) translate(-12 -40)">
    <rect x={-6} y={-6} width={62} height={84} rx={6} fill={couleur} />
    <rect x={0} y={0} width={50} height={72} rx={2} fill={ecran} />
    <path d="M 6,12 L 34,12 M 6,24 L 42,24 M 6,36 L 28,36" stroke={K.moyen} strokeWidth={4} strokeLinecap="round" />
    <rect x={6} y={48} width={38} height={16} fill={K.jaune} />
  </g>
);
export const Telephone: React.FC<{couleur?: string; ecran?: string}> = ({couleur = K.encre, ecran = K.pale}) => (
  <g transform="rotate(-70) translate(-10 -30)">
    <rect x={-4} y={-4} width={32} height={58} rx={6} fill={couleur} />
    <rect x={0} y={1} width={24} height={46} rx={2} fill={ecran} />
  </g>
);
export const Enveloppe: React.FC<{couleur?: string}> = ({couleur = K.jaune}) => (
  <g transform="rotate(-60) translate(-18 -22)">
    <rect x={0} y={0} width={70} height={46} rx={2} fill={couleur} />
    <path d="M 0,0 L 35,26 L 70,0" fill="none" stroke={ombreDe(couleur, 0.35)} strokeWidth={3} strokeLinejoin="round" />
  </g>
);
// Ordinateur portable fermé, porté à bout de bras
export const Portable: React.FC<{couleur?: string}> = ({couleur = K.clair}) => (
  <g transform="rotate(-6) translate(-34 -12)">
    <rect x={0} y={0} width={68} height={50} rx={4} fill={couleur} />
    <rect x={0} y={40} width={68} height={10} rx={3} fill={ombreDe(couleur, 0.35)} />
    <circle cx={34} cy={20} r={5} fill={K.papier} />
  </g>
);
export const Dossier: React.FC<{couleur?: string}> = ({couleur = K.kraft}) => (
  <g transform="rotate(-8) translate(-30 -34)">
    <rect x={0} y={0} width={58} height={76} rx={2} fill={couleur} />
    <rect x={5} y={-4} width={50} height={74} fill={K.papier} />
    <rect x={0} y={4} width={58} height={72} rx={2} fill={couleur} />
    <path d="M 8,18 L 40,18" stroke={ombreDe(couleur, 0.4)} strokeWidth={3} />
  </g>
);

// Pancarte : un panneau sur un manche, tenue à deux mains. texte court (2 lignes au plus).
export const pancarte = (lignes: string[], {couleur = K.jaune, largeur = 210, hauteur = 130, police = 'Machinal Titre A', taille = 54, manche = 250}: {couleur?: string; largeur?: number; hauteur?: number; police?: string; taille?: number; manche?: number} = {}): ObjetDeuxMains => ({
  prises: [{x: -3, y: 96}, {x: 3, y: 40}],
  noeud: (
    <g>
      <path d={`M -6,-20 L 6,-20 L 5,${manche - 110} L -5,${manche - 110} Z`} fill={K.kraft} />
      <path d={`M 1,-20 L 6,-20 L 5,${manche - 110} L 1,${manche - 110} Z`} fill={K.kraftOmbre} />
      <g transform={`translate(0 ${-hauteur / 2 - 30})`}>
        <path d={`M ${-largeur / 2},${-hauteur / 2 + 3} L ${largeur / 2 - 4},${-hauteur / 2} L ${largeur / 2},${hauteur / 2 - 4} L ${-largeur / 2 + 5},${hauteur / 2} Z`} fill={couleur} />
        {lignes.map((l, i) => (
          <text key={i} x={0} y={(i - (lignes.length - 1) / 2) * taille * 0.98 + taille * 0.36} textAnchor="middle" fontFamily={police} fontWeight={850} fontSize={taille} fill={K.encre} style={{textTransform: 'uppercase'}}>{l}</text>
        ))}
      </g>
    </g>
  ),
});
