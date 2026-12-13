import React from 'react';
import {AbsoluteFill, Audio, Img, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {E, prog, rnd} from '../lib/anim';
import {useTheme} from './base';
import {matiere, bordDecoupe, bordDechire, sonsReels} from './matiere';

// Feuille de papier : vraie matière photographiée, bord découpé, double ombre (contact + ambiante) qui suit le mouvement.
// Elle arrive, dépasse un peu sa place, glisse et se cale (jamais un arrêt net), puis continue de « respirer » d'un rien.
export const Papier: React.FC<{children: React.ReactNode; x: number; y: number; w: number; h: number; rot?: number; debut?: number; depuis?: 'bas' | 'droite' | 'gauche' | 'haut'; scotch?: boolean; couleur?: string; style?: React.CSSProperties; matiere?: string; dechire?: boolean}> = ({children, x, y, w, h, rot = -2, debut = 0, depuis = 'bas', scotch = true, couleur, style, matiere: fam = 'papier', dechire}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const g = Math.round(x * 3 + y * 7 + w);
  const dureeVol = 17 + Math.floor(rnd(g) * 7); // jamais deux feuilles au même rythme
  const p = prog(f, debut, dureeVol, E.sortie);
  const dist = 1500 * (1 - p);
  // après l'atterrissage : petit dépassement amorti (glisse + rotation), comme une feuille lâchée sur une table
  const ta = f - (debut + dureeVol * 0.62);
  const amorti = ta > 0 ? Math.exp(-ta / 6.5) * Math.cos(ta / 2.9) : 0;
  const glisse = amorti * (10 + rnd(g + 1) * 10);
  const ax = depuis === 'droite' ? -1 : depuis === 'gauche' ? 1 : 0, ay = depuis === 'bas' ? -1 : depuis === 'haut' ? 1 : 0;
  const dx = (depuis === 'droite' ? dist : depuis === 'gauche' ? -dist : 0) + ax * glisse + (ay !== 0 ? glisse * 0.3 : 0);
  const dy = (depuis === 'bas' ? dist : depuis === 'haut' ? -dist : 0) + ay * glisse;
  const vie = Math.sin(f / 47 + g) * 0.12; // la feuille n'est jamais parfaitement immobile
  const r = rot + (1 - p) * (depuis === 'gauche' ? -14 : 14) + amorti * (1.4 + rnd(g + 2)) * (g % 2 ? 1 : -1) + vie;
  const lev = Math.min(1, (1 - p) + Math.abs(amorti) * 0.25); // hauteur au-dessus de la table → taille de l'ombre
  const tex = matiere(fam, g) || matiere('papier', g);
  const bord = dechire ? bordDechire(g, w, h) : bordDecoupe(g, Math.min(0.5, 260 / Math.max(w, h) * 0.5));
  return (
    <div style={{position: 'absolute', left: x, top: y, width: w, height: h, transform: `translate(${dx}px,${dy}px) rotate(${r}deg)`, ...style}}>
      {/* ombres : elles se décalent et s'élargissent quand la feuille est en l'air */}
      <div style={{position: 'absolute', inset: 0, transform: `translate(${6 + lev * 46}px, ${14 + lev * 70}px) scale(${1 + lev * 0.03})`, background: 'rgba(3,9,20,0.55)', filter: `blur(${22 + lev * 34}px)`, opacity: 0.75 - lev * 0.3}} />
      <div style={{position: 'absolute', inset: 0, transform: `translate(${1.5 + lev * 14}px, ${3 + lev * 20}px)`, background: 'rgba(3,9,20,0.6)', filter: `blur(${2.5 + lev * 8}px)`, clipPath: bord}} />
      <div style={{position: 'absolute', inset: 0, clipPath: bord, background: couleur || t.papier}}>
        {tex
          ? <div style={{position: 'absolute', inset: 0, backgroundImage: `url(${tex})`, backgroundSize: '1100px', backgroundPosition: `${-Math.floor(rnd(g + 3) * 600)}px ${-Math.floor(rnd(g + 4) * 600)}px`, mixBlendMode: 'multiply', opacity: 0.9, filter: 'grayscale(0.55) contrast(1.25) brightness(1.06)'}} />
          : <div style={{position: 'absolute', inset: 0, backgroundImage: `url(${staticFile('textures/papier.png')})`, backgroundSize: '700px', mixBlendMode: 'multiply', opacity: 0.22}} />}
        {/* lumière rasante : un bord un peu plus clair, l'autre un peu plus sombre (épaisseur du papier) */}
        <div style={{position: 'absolute', inset: 0, boxShadow: 'inset 2px 2px 0 rgba(255,255,255,0.55), inset -2px -3px 0 rgba(20,24,31,0.10)'}} />
        <div style={{position: 'absolute', inset: 0, overflow: 'hidden', color: t.encre}}>{children}</div>
      </div>
      {scotch && <Scotch x={w * 0.5 - 90} y={-26} rot={-3 + rnd(w) * 6} graine={g} debut={debut + dureeVol - 4} />}
    </div>
  );
};

// Bande de papier découpé (barres de graphique, étiquettes) : matière, bord aux ciseaux, petite ombre dure, trame dans l'ombre
export const Bande: React.FC<{x: number; y: number; w: number; h: number; couleur: string; graine?: number; trame?: boolean; rot?: number}> = ({x, y, w, h, couleur, graine = 0, trame, rot}) => {
  if (h < 1 || w < 1) return null;
  const tex = matiere('papier', graine + 3);
  const bord = bordDecoupe(graine + 2, 0.9);
  const r = rot ?? (rnd(graine + 8) - 0.5) * 1.2;
  return (
    <div style={{position: 'absolute', left: x, top: y, width: w, height: h, transform: `rotate(${r}deg)`, transformOrigin: '50% 100%'}}>
      <div style={{position: 'absolute', inset: 0, transform: 'translate(7px, 9px)', background: 'rgba(3,9,20,0.5)', filter: 'blur(5px)', clipPath: bord}} />
      <div style={{position: 'absolute', inset: 0, background: couleur, clipPath: bord}}>
        {tex && <div style={{position: 'absolute', inset: 0, backgroundImage: `url(${tex})`, backgroundSize: '900px', backgroundPosition: `${-Math.floor(rnd(graine) * 500)}px 0`, mixBlendMode: 'multiply', opacity: 0.85, filter: 'grayscale(0.6) contrast(1.2) brightness(1.05)'}} />}
        {trame && <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: '45%', backgroundImage: `url(${staticFile('textures/trame-20.png')})`, backgroundSize: '120px', opacity: 0.5, WebkitMaskImage: 'linear-gradient(transparent, #000)', maskImage: 'linear-gradient(transparent, #000)'}} />}
        <div style={{position: 'absolute', inset: 0, boxShadow: 'inset 2px 2px 0 rgba(255,255,255,0.4), inset -2px -2px 0 rgba(20,24,31,0.12)'}} />
      </div>
    </div>
  );
};

// Ruban adhésif : vrai scotch photographié s'il y en a un (matieres/scotch-N.png), sinon ruban dessiné. Il se pose juste après la feuille.
export const Scotch: React.FC<{x: number; y: number; rot?: number; w?: number; graine?: number; debut?: number}> = ({x, y, rot = 0, w = 180, graine = 0, debut}) => {
  const f = useCurrentFrame();
  const p = debut === undefined ? 1 : prog(f, debut, 7, E.ressort);
  if (p <= 0) return null;
  const tex = matiere('scotch', graine);
  const st: React.CSSProperties = {position: 'absolute', left: x, top: y, width: w, transform: `rotate(${rot}deg) scale(${0.85 + 0.15 * p}, ${p})`, transformOrigin: '50% 0%', opacity: Math.min(1, p * 1.4)};
  if (tex) return <Img src={tex} style={{...st, height: 'auto', filter: 'drop-shadow(0 2px 2px rgba(0,0,0,0.25))'}} />;
  return (
    <div style={{...st, height: 52, background: 'rgba(236,232,214,0.62)', boxShadow: '0 1px 2px rgba(0,0,0,0.15)',
      clipPath: 'polygon(0% 8%, 3% 0%, 6% 10%, 9% 2%, 12% 6%, 100% 0%, 97% 12%, 100% 25%, 96% 40%, 100% 58%, 97% 75%, 100% 92%, 96% 100%, 0% 100%, 3% 85%, 0% 70%, 4% 52%, 0% 35%, 3% 20%)'}} />
  );
};

// Son ponctuel, avec variante choisie selon une graine (jamais 2 fois le même son à la suite)
export const NB_VARIANTES: Record<string, number> = {whoosh: 5, clic: 6, feutre: 4, papier: 4, riser: 3, impact: 3, machine: 3, compteur: 2, tampon: 2};
// Gain global des effets : -12 dB (les effets se sentent sous la voix, ils ne s'entendent pas) ; ±2 dB de variation aléatoire
export const GAIN_SONS = 0.25;
// Correspondance entre les sons du moteur et les familles de vrais bruitages (public/sons/reels ou ~/media-ia/broll/sons)
const REELS: Record<string, string[]> = {papier: ['papier', 'page'], feutre: ['feutre', 'crayon'], tampon: ['tampon'], machine: ['machine'], scotch: ['scotch'], dechirure: ['dechirure'], clavier: ['clavier'], declic: ['declic'], froisse: ['froisse'], ciseaux: ['ciseaux']};
const GAIN_REELS = 0.75; // les vrais bruitages sont normalisés 3 dB plus haut que les sons de synthèse
export const Son: React.FC<{nom: string; a: number; graine?: number; volume?: number; duree?: number}> = ({nom, a, graine = 0, volume = 0.5, duree}) => {
  const reels = (REELS[nom] || [nom]).flatMap((fam) => sonsReels(fam));
  const gain = volume * GAIN_SONS * Math.pow(10, ((rnd(graine * 17 + a) - 0.5) * 4) / 20);
  if (reels.length && nom === 'machine') {
    // vraie machine à écrire : une rafale de touches isolées, jamais régulière (une phrase tapée ≈ 1,3 s)
    const touches = reels.filter((x) => !x.includes('retour'));
    let tps = Math.max(0, Math.round(a));
    return <>{Array.from({length: 11}).map((_, k) => {
      const de = tps; tps += 3 + Math.floor(rnd(graine * 3 + a + k) * 4) + (rnd(graine + k * 7) > 0.85 ? 5 : 0);
      return <Sequence key={k} from={de} layout="none"><Audio src={staticFile(touches[Math.floor(rnd(graine + a + k * 5) * touches.length) % touches.length])} volume={gain * GAIN_REELS * (0.7 + rnd(k + a) * 0.5)} /></Sequence>;
    })}</>;
  }
  if (reels.length) {
    const fichier = reels[Math.floor(rnd(graine * 31 + a) * reels.length) % reels.length];
    return (
      <Sequence from={Math.max(0, Math.round(a))} durationInFrames={duree} layout="none">
        <Audio src={staticFile(fichier)} volume={gain * GAIN_REELS} playbackRate={0.94 + rnd(graine * 5 + a) * 0.12} />
      </Sequence>
    );
  }
  if (!NB_VARIANTES[nom]) return null;
  const n = NB_VARIANTES[nom] || 1;
  const v = 1 + Math.floor(rnd(graine * 31 + a) * n);
  return (
    <Sequence from={Math.max(0, Math.round(a))} durationInFrames={duree} layout="none">
      <Audio src={staticFile(`sons/${nom}-${v}.wav`)} volume={gain} />
    </Sequence>
  );
};
