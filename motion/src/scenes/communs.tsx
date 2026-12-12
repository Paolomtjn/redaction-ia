import React from 'react';
import {useCurrentFrame} from 'remotion';
import {evolvePath} from '@remotion/paths';
import {E, prog, rnd} from '../lib/anim';
import {useTheme} from '../components/base';
import {MotT} from '../components/soustitres';

export type SceneProps = {duree: number; mots?: MotT[]; g: number; p?: any};

// Pictogramme dessiné : un trait qui se trace (contour main levée)
export const Picto: React.FC<{d: string; debut: number; duree?: number; couleur?: string; ep?: number; w: number; h: number; x: number; y: number; vb?: string}> = ({d, debut, duree = 26, couleur, ep = 5, w, h, x, y, vb}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const p = prog(f, debut, duree, E.feutre);
  if (p <= 0) return null;
  const ev = evolvePath(p, d);
  return (
    <svg width={w} height={h} viewBox={vb} style={{position: 'absolute', left: x, top: y, overflow: 'visible'}}>
      <path d={d} fill="none" stroke={couleur || t.texteFond} strokeWidth={ep} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={ev.strokeDasharray} strokeDashoffset={ev.strokeDashoffset} />
    </svg>
  );
};

// Goutte (forme) remplie progressivement
export const cheminGoutte = (w: number, h: number) => `M ${w / 2},0 C ${w * 0.55},${h * 0.18} ${w},${h * 0.45} ${w},${h * 0.66} A ${w / 2},${w / 2} 0 0 1 0,${h * 0.66} C 0,${h * 0.45} ${w * 0.45},${h * 0.18} ${w / 2},0 Z`;
export const Goutte: React.FC<{x: number; y: number; w: number; debut: number; remplissage?: number; couleur?: string; contour?: string}> = ({x, y, w, debut, remplissage = 1, couleur, contour}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const h = w * 1.35;
  const p = prog(f, debut, 16, E.ressort);
  const fill = prog(f, debut + 6, 30, E.es) * remplissage;
  const id = 'gt' + Math.round(x) + Math.round(y);
  const vague = Math.sin(f / 6) * w * 0.03;
  return (
    <svg width={w} height={h} style={{position: 'absolute', left: x - w / 2, top: y - h / 2, overflow: 'visible', transform: `scale(${p})`, transformOrigin: '50% 70%'}}>
      <defs><clipPath id={id}><path d={cheminGoutte(w, h)} /></clipPath></defs>
      <g clipPath={`url(#${id})`}>
        <path d={`M 0,${h * (1 - fill) + vague} Q ${w / 2},${h * (1 - fill) - vague * 2} ${w},${h * (1 - fill) + vague} L ${w},${h} L 0,${h} Z`} fill={couleur || t.accent} />
      </g>
      <path d={cheminGoutte(w, h)} fill="none" stroke={contour || t.texteFond} strokeWidth={Math.max(3, w / 40)} strokeLinejoin="round" />
    </svg>
  );
};
