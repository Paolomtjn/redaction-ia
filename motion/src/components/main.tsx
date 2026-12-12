// Gestes "faits main" : surligneur, entourage, soulignement, flèche, croix. Tracés avec une variation d'épaisseur et de petites irrégularités.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {evolvePath} from '@remotion/paths';
import {E, prog, rnd} from '../lib/anim';
import {useTheme} from './base';

const j = (seed: number, amp: number) => (rnd(seed) - 0.5) * 2 * amp;

// Bande de surligneur : forme irrégulière (bords qui tremblent, extrémités arrondies et inégales)
export const cheminSurligneur = (w: number, h: number, seed: number) => {
  const n = Math.max(6, Math.round(w / 60));
  const haut: string[] = [], bas: string[] = [];
  for (let i = 0; i <= n; i++) {
    const x = (w * i) / n;
    haut.push(`${x + j(seed + i, 4)},${h * 0.08 + j(seed + i * 3, h * 0.06) - (i / n) * h * 0.05}`);
    bas.push(`${x + j(seed + i * 7, 4)},${h * 0.94 + j(seed + i * 5, h * 0.05) - (i / n) * h * 0.04}`);
  }
  return `M ${-h * 0.12},${h * 0.5} L ${haut.join(' L ')} Q ${w + h * 0.22},${h * 0.5} ${bas[bas.length - 1]} L ${bas.reverse().join(' L ')} Z`;
};

export const Surligneur: React.FC<{w: number; h: number; debut: number; duree?: number; seed?: number; couleur?: string; opacite?: number}> = ({w, h, debut, duree = 14, seed = 3, couleur, opacite = 0.92}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const p = prog(f, debut, duree, E.feutre);
  const id = `cs${seed}${Math.round(w)}`;
  return (
    <svg width={w + h} height={h * 1.3} style={{position: 'absolute', left: -h * 0.3, top: -h * 0.12, overflow: 'visible', mixBlendMode: t.surligneurMelange as any, pointerEvents: 'none'}}>
      <defs>
        <clipPath id={id}><rect x={-h} y={-h} width={(w + h * 2) * p} height={h * 3} /></clipPath>
        <filter id={id + 'f'}><feTurbulence type="fractalNoise" baseFrequency="0.9 0.05" numOctaves={2} seed={seed} /><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -0.6 1" /><feComposite in="SourceGraphic" operator="in" /></filter>
      </defs>
      <g clipPath={`url(#${id})`} transform={`translate(${h * 0.3},${h * 0.12}) rotate(${j(seed, 0.8)})`}>
        <path d={cheminSurligneur(w, h, seed)} fill={couleur || t.accent} opacity={opacite} filter={`url(#${id}f)`} />
      </g>
    </svg>
  );
};

// Trait à la main générique (évolution du tracé)
const Trace: React.FC<{d: string; debut: number; duree: number; couleur: string; epaisseur: number; w: number; h: number; style?: React.CSSProperties}> = ({d, debut, duree, couleur, epaisseur, w, h, style}) => {
  const f = useCurrentFrame();
  const p = prog(f, debut, duree, E.feutre);
  if (p <= 0) return null;
  const ev = evolvePath(p, d);
  return (
    <svg width={w} height={h} style={{position: 'absolute', overflow: 'visible', pointerEvents: 'none', ...style}}>
      <path d={d} fill="none" stroke={couleur} strokeWidth={epaisseur} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={ev.strokeDasharray} strokeDashoffset={ev.strokeDashoffset} />
      <path d={d} fill="none" stroke={couleur} strokeWidth={epaisseur * 0.45} strokeLinecap="round" opacity={0.5} strokeDasharray={ev.strokeDasharray} strokeDashoffset={ev.strokeDashoffset} transform="translate(1.5,1)" />
    </svg>
  );
};

// Entourage : ellipse qui ne se referme pas parfaitement (dépasse comme un vrai geste)
export const Entourage: React.FC<{w: number; h: number; debut: number; duree?: number; seed?: number; couleur?: string; epaisseur?: number; x?: number; y?: number}> = ({w, h, debut, duree = 18, seed = 5, couleur, epaisseur = 7, x = 0, y = 0}) => {
  const t = useTheme();
  const pts: string[] = [];
  const N = 40, tours = 1.12;
  for (let i = 0; i <= N; i++) {
    const a = -Math.PI * 0.6 + (i / N) * Math.PI * 2 * tours;
    const rr = 1 + j(seed + Math.floor(i / 6), 0.05) + (i / N) * 0.06;
    pts.push(`${w / 2 + Math.cos(a) * (w / 2) * rr},${h / 2 + Math.sin(a) * (h / 2) * rr}`);
  }
  return <Trace d={`M ${pts.join(' L ')}`} debut={debut} duree={duree} couleur={couleur || t.accent} epaisseur={epaisseur} w={w} h={h} style={{left: x, top: y}} />;
};

export const Souligne: React.FC<{w: number; debut: number; duree?: number; seed?: number; couleur?: string; epaisseur?: number; x?: number; y?: number; double?: boolean}> = ({w, debut, duree = 12, seed = 9, couleur, epaisseur = 8, x = 0, y = 0, double}) => {
  const t = useTheme();
  let d = `M 0,${j(seed, 3)} Q ${w * 0.5},${8 + j(seed + 1, 5)} ${w},${j(seed + 2, 4) - 4}`;
  if (double) d += ` M ${w * 0.08},${16 + j(seed + 3, 3)} Q ${w * 0.55},${22 + j(seed + 4, 4)} ${w * 0.95},${12}`;
  return <Trace d={d} debut={debut} duree={duree} couleur={couleur || t.accent} epaisseur={epaisseur} w={w} h={30} style={{left: x, top: y}} />;
};

export const Barre: React.FC<{w: number; h?: number; debut: number; duree?: number; seed?: number; couleur?: string; epaisseur?: number; x?: number; y?: number}> = ({w, h = 0, debut, duree = 10, seed = 11, couleur, epaisseur = 9, x = 0, y = 0}) => {
  const t = useTheme();
  const d = `M ${-10},${h * 0.6 + j(seed, 4)} Q ${w * 0.5},${h * 0.45 + j(seed + 1, 6)} ${w + 12},${h * 0.35 + j(seed + 2, 5)}`;
  return <Trace d={d} debut={debut} duree={duree} couleur={couleur || t.accent2} epaisseur={epaisseur} w={w} h={Math.max(h, 30)} style={{left: x, top: y}} />;
};

export const Fleche: React.FC<{x1: number; y1: number; x2: number; y2: number; debut: number; duree?: number; seed?: number; couleur?: string; epaisseur?: number}> = ({x1, y1, x2, y2, debut, duree = 16, seed = 13, couleur, epaisseur = 7}) => {
  const t = useTheme();
  const mx = (x1 + x2) / 2 + j(seed, 40) + (y2 - y1) * 0.18, my = (y1 + y2) / 2 + j(seed + 1, 40) - (x2 - x1) * 0.18;
  const a = Math.atan2(y2 - my, x2 - mx);
  const L = 34;
  const p1 = `${x2 - L * Math.cos(a - 0.45)},${y2 - L * Math.sin(a - 0.45)}`;
  const p2 = `${x2 - L * Math.cos(a + 0.5)},${y2 - L * Math.sin(a + 0.5)}`;
  const d = `M ${x1},${y1} Q ${mx},${my} ${x2},${y2} M ${p1} L ${x2},${y2} L ${p2}`;
  return <Trace d={d} debut={debut} duree={duree} couleur={couleur || t.accent} epaisseur={epaisseur} w={1080} h={1920} style={{left: 0, top: 0}} />;
};

// Tampon encreur : arrive vite, léger rebond, encre irrégulière
export const Tampon: React.FC<{texte: string; debut: number; x: number; y: number; rot?: number; couleur?: string; taille?: number; seed?: number}> = ({texte, debut, x, y, rot = -8, couleur, taille = 44, seed = 2}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  if (f < debut) return null;
  const p = prog(f, debut, 7, E.entree);
  const s = 1.6 - 0.6 * p + (f > debut + 7 ? Math.max(0, 0.04 * (1 - (f - debut - 7) / 5)) : 0);
  const id = 'tp' + seed;
  return (
    <div style={{position: 'absolute', left: x, top: y, transform: `translate(-50%,-50%) rotate(${rot}deg) scale(${s})`, opacity: Math.min(1, p * 1.5)}}>
      <svg width={0} height={0} style={{position: 'absolute'}}><filter id={id}><feTurbulence type="fractalNoise" baseFrequency="0.7" numOctaves={3} seed={seed} /><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.4 1.25" /><feComposite in="SourceGraphic" operator="in" /></filter></svg>
      <div style={{filter: `url(#${id})`, border: `6px solid ${couleur || t.accent2}`, borderRadius: 8, padding: '8px 22px 4px', color: couleur || t.accent2, fontFamily: t.doc, fontWeight: 700, fontSize: taille, letterSpacing: '0.08em', textTransform: 'uppercase', whiteSpace: 'nowrap', outline: `2px solid ${couleur || t.accent2}`, outlineOffset: 5}}>
        {texte}
      </div>
    </div>
  );
};
