// La matière de la DA « Rotative » : tout ce qui fait « imprimé, posé, fabriqué à la main » plutôt que « généré ».
// - vraies matières photographiées (public/matieres, ou celles de Paolo en priorité : voir outils/inventaire.mjs)
// - encre imparfaite sur les aplats et les gros caractères, repérage légèrement décalé (offset mal calé)
// - trame de demi-teintes à la place des dégradés lisses, poussières, papillotement d'exposition
// Règle : on doit le sentir, pas le remarquer.
import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame} from 'remotion';
import INV from '../inventaire.json';
import {rnd} from '../lib/anim';

const inv = INV as {matieres: Record<string, string[]>; sons: Record<string, string[]>; broll: Record<string, string[]>};
// Une matière réelle par famille (« papier », « scotch »…), choisie selon une graine ; null s'il n'y en a pas
export const matiere = (famille: string, graine = 0): string | null => {
  const l = inv.matieres[famille];
  return l?.length ? staticFile(l[Math.floor(rnd(graine * 13 + 5) * l.length) % l.length]) : null;
};
export const sonsReels = (famille: string): string[] => inv.sons[famille] || [];
export const plansBroll = (famille: string): string[] => inv.broll[famille] || [];
// Premier plan filmé disponible parmi plusieurs familles (celles de Paolo d'abord : « eau », puis les archives : « eau-robinet »)
export const plan = (...familles: string[]): string | null => { for (const k of familles) { const l = inv.broll[k]; if (l?.length) return l[0]; } return null; };

// Encre : masque à appliquer sur un aplat ou un gros caractère (manques, picots, densité inégale)
export const encre = (graine = 0, seche = false, taille = 760): React.CSSProperties => {
  const u = `url(${staticFile(seche ? 'textures/encre-seche.png' : 'textures/encre-masque.png')})`;
  return {WebkitMaskImage: u, maskImage: u, WebkitMaskSize: `${taille}px`, maskSize: `${taille}px`,
    WebkitMaskPosition: `${Math.floor(rnd(graine + 1) * 700)}px ${Math.floor(rnd(graine + 2) * 700)}px`, maskPosition: `${Math.floor(rnd(graine + 1) * 700)}px ${Math.floor(rnd(graine + 2) * 700)}px`};
};

// Repérage : les couleurs d'une impression offset ne tombent jamais exactement l'une sur l'autre.
// Liseré chaud d'un côté, froid de l'autre, 1 à 2 px, différent pour chaque élément (graine), fixe dans le temps.
export const reperage = (graine = 0, force = 1): string => {
  const a = rnd(graine * 7 + 3) * Math.PI * 2, d = (1.1 + rnd(graine * 3 + 1) * 1.3) * force;
  const x = Math.cos(a) * d, y = Math.sin(a) * d * 0.6;
  return `${x.toFixed(2)}px ${y.toFixed(2)}px 0 rgba(255,91,58,0.30), ${(-x * 0.8).toFixed(2)}px ${(-y * 0.8).toFixed(2)}px 0 rgba(70,170,255,0.26)`;
};

// Bord de papier découpé aux ciseaux ou au cutter : pas un rectangle parfait (quelques dixièmes de pour cent d'écart)
export const bordDecoupe = (graine = 0, amp = 0.35): string => {
  const j = (k: number) => (rnd(graine * 5 + k) - 0.5) * 2 * amp;
  const pts: string[] = [];
  const cote = (n: number, f: (t: number, e: number) => string, k0: number) => { for (let i = 0; i < n; i++) pts.push(f(i / n, j(k0 + i))); };
  cote(5, (t, e) => `${(t * 100).toFixed(2)}% ${Math.max(0, e + amp * 0.5).toFixed(2)}%`, 0);
  cote(7, (t, e) => `${(100 - Math.max(0, e + amp * 0.5)).toFixed(2)}% ${(t * 100).toFixed(2)}%`, 10);
  cote(5, (t, e) => `${(100 - t * 100).toFixed(2)}% ${(100 - Math.max(0, e + amp * 0.5)).toFixed(2)}%`, 20);
  cote(7, (t, e) => `${Math.max(0, e + amp * 0.5).toFixed(2)}% ${(100 - t * 100).toFixed(2)}%`, 30);
  return `polygon(${pts.join(', ')})`;
};

// Bord inférieur déchiré à la main (coupure de presse) : dents irrégulières, quelques grands accrocs
export const bordDechire = (graine: number, w: number, h: number, prof = 16): string => {
  const pts: string[] = ['0px 0px', `${w}px 0px`];
  const n = Math.round(w / 9);
  let d = 0;
  for (let i = n; i >= 0; i--) {
    d = d * 0.72 + (rnd(graine * 3 + i) - 0.5) * prof * 0.9;
    const accroc = rnd(graine + i * 7) > 0.93 ? rnd(graine + i) * prof * 0.8 : 0;
    pts.push(`${((i / n) * w).toFixed(1)}px ${(h - prof * 0.6 + d - accroc).toFixed(1)}px`);
  }
  return `polygon(${pts.join(', ')})`;
};

// Fond imprimé : encre bleu nuit sur un vrai papier (fibres), densité d'encre inégale, trame de demi-teintes vers les bords.
// Le papier dérive très lentement (la caméra n'est jamais posée sur un pied), et chaque scène en montre un autre morceau.
export const FondImprime: React.FC<{couleur: string; profond: string; graine?: number; trame?: number}> = ({couleur, graine = 0, trame = 1}) => {
  const f = useCurrentFrame();
  const papier = matiere('papier', graine) || staticFile('textures/papier.png');
  const aplat = matiere('aplat-encre', graine);
  const ox = Math.floor(rnd(graine + 21) * 900), oy = Math.floor(rnd(graine + 22) * 900);
  const dx = Math.sin(f / 140 + graine) * 9 + f * 0.05, dy = f * 0.11 + Math.cos(f / 170 + graine) * 6;
  return (
    <AbsoluteFill style={{background: couleur, overflow: 'hidden'}}>
      <div style={{position: 'absolute', left: -60, top: -60, width: 1200, height: 2040, background: couleur, transform: `translate(${dx}px, ${dy - 30}px)`}}>
        {/* fibres du papier sous l'encre */}
        <AbsoluteFill style={{backgroundImage: `url(${papier})`, backgroundSize: '1500px', backgroundPosition: `${-ox}px ${-oy}px`, mixBlendMode: 'soft-light', opacity: 0.9, filter: 'grayscale(1) brightness(0.53) contrast(2.8)'}} />
        <AbsoluteFill style={{backgroundImage: `url(${papier})`, backgroundSize: '2600px', backgroundPosition: `${-oy}px ${-ox}px`, mixBlendMode: 'overlay', opacity: 0.35, filter: 'grayscale(1) brightness(0.53) contrast(5) blur(14px)'}} />
        {/* densité d'encre inégale (nuages) */}
        <AbsoluteFill style={{backgroundImage: `url(${aplat || staticFile('textures/papier.png')})`, backgroundSize: aplat ? '1800px' : '2300px', backgroundPosition: `${ox}px ${oy}px`, mixBlendMode: aplat ? 'overlay' : 'overlay', opacity: aplat ? 0.32 : 0.28, filter: 'grayscale(1)'}} />
      </div>
      {/* trame de demi-teintes : la profondeur vient des points, jamais d'un dégradé lisse */}
      <Img src={staticFile('textures/trame-vignette.png')} style={{position: 'absolute', left: -20 + dx * 0.4, top: -20 + (dy % 40) * 0.2, width: 1120, height: 1960, opacity: 0.9 * trame}} />
    </AbsoluteFill>
  );
};

// Poussières, poils et papillotement : ce qui traîne sur un banc-titre ou une pellicule. Très discret.
export const Poussieres: React.FC = () => {
  const f = useCurrentFrame();
  const k = Math.floor(f / 2);
  const visible = rnd(k * 3 + 1) < 0.34; // une image sur trois environ
  const i = Math.floor(rnd(k + 7) * 8);
  const flick = (rnd(Math.floor(f / 3) + 400) - 0.5) * 0.035; // exposition qui respire d'un ou deux pour cent
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {visible && <Img src={staticFile(`textures/poussiere-${i}.png`)} style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, opacity: 0.5, transform: `scale(${rnd(k) > 0.5 ? -1 : 1}, ${rnd(k + 2) > 0.5 ? -1 : 1})`}} />}
      <AbsoluteFill style={{background: flick > 0 ? '#fff' : '#000', opacity: Math.abs(flick)}} />
    </AbsoluteFill>
  );
};
