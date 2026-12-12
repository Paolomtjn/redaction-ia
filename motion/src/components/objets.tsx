import React from 'react';
import {AbsoluteFill, Audio, Img, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {E, prog, rnd} from '../lib/anim';
import {useTheme} from './base';

// Feuille de papier réaliste : texture, double ombre (contact + ambiante), légère rotation, entrée glissée
export const Papier: React.FC<{children: React.ReactNode; x: number; y: number; w: number; h: number; rot?: number; debut?: number; depuis?: 'bas' | 'droite' | 'gauche' | 'haut'; scotch?: boolean; couleur?: string; style?: React.CSSProperties}> = ({children, x, y, w, h, rot = -2, debut = 0, depuis = 'bas', scotch = true, couleur, style}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const p = prog(f, debut, 22, E.sortie);
  const dist = 1500 * (1 - p);
  const dx = depuis === 'droite' ? dist : depuis === 'gauche' ? -dist : 0;
  const dy = depuis === 'bas' ? dist : depuis === 'haut' ? -dist : 0;
  const r = rot + (1 - p) * (depuis === 'gauche' ? -14 : 14);
  // l'ombre est plus grande quand la feuille "vole", plus serrée quand elle se pose
  const lev = 1 - p;
  return (
    <div style={{position: 'absolute', left: x, top: y, width: w, height: h, transform: `translate(${dx}px,${dy}px) rotate(${r}deg)`, ...style}}>
      <div style={{position: 'absolute', inset: 0, background: couleur || t.papier, borderRadius: 3,
        boxShadow: `0 ${2 + lev * 30}px ${3 + lev * 40}px rgba(0,0,0,${0.35 - lev * 0.15}), 0 ${18 + lev * 60}px ${50 + lev * 80}px rgba(0,0,0,0.28)`}} />
      <div style={{position: 'absolute', inset: 0, backgroundImage: `url(${staticFile('textures/papier.png')})`, backgroundSize: '700px', mixBlendMode: 'multiply', opacity: 0.22, borderRadius: 3}} />
      <div style={{position: 'absolute', inset: 0, overflow: 'hidden', color: t.encre}}>{children}</div>
      {scotch && <Scotch x={w * 0.5 - 90} y={-26} rot={-3 + rnd(w) * 6} />}
    </div>
  );
};

export const Scotch: React.FC<{x: number; y: number; rot?: number; w?: number}> = ({x, y, rot = 0, w = 180}) => (
  <div style={{position: 'absolute', left: x, top: y, width: w, height: 52, transform: `rotate(${rot}deg)`, background: 'rgba(236,232,214,0.62)', boxShadow: '0 1px 2px rgba(0,0,0,0.15)',
    clipPath: 'polygon(0% 8%, 3% 0%, 6% 10%, 9% 2%, 12% 6%, 100% 0%, 97% 12%, 100% 25%, 96% 40%, 100% 58%, 97% 75%, 100% 92%, 96% 100%, 0% 100%, 3% 85%, 0% 70%, 4% 52%, 0% 35%, 3% 20%)'}} />
);

// Son ponctuel, avec variante choisie selon une graine (jamais 2 fois le même son à la suite)
export const NB_VARIANTES: Record<string, number> = {whoosh: 5, clic: 6, feutre: 4, papier: 4, riser: 3, impact: 3, machine: 3, compteur: 2, tampon: 2};
// Gain global des effets : -12 dB (les effets se sentent sous la voix, ils ne s'entendent pas) ; ±2 dB de variation aléatoire
export const GAIN_SONS = 0.25;
export const Son: React.FC<{nom: string; a: number; graine?: number; volume?: number; duree?: number}> = ({nom, a, graine = 0, volume = 0.5, duree}) => {
  const n = NB_VARIANTES[nom] || 1;
  const v = 1 + Math.floor(rnd(graine * 31 + a) * n);
  return (
    <Sequence from={Math.max(0, Math.round(a))} durationInFrames={duree} layout="none">
      <Audio src={staticFile(`sons/${nom}-${v}.wav`)} volume={volume * GAIN_SONS * Math.pow(10, ((rnd(graine * 17 + a) - 0.5) * 4) / 20)} />
    </Sequence>
  );
};
