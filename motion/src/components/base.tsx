import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig, interpolate} from 'remotion';
import {noise2D} from '@remotion/noise';
import {Piste} from '../theme';
import {E, prog, rnd} from '../lib/anim';

export const ThemeCtx = React.createContext<Piste>(null as any);
export const useTheme = () => React.useContext(ThemeCtx);

// Fond plein + trame d'impression + vignettage. Jamais de dégradé lisse "IA" : la profondeur vient de la trame.
export const Fond: React.FC<{couleur?: string}> = ({couleur}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{background: couleur || t.fond}}>
      <AbsoluteFill style={{backgroundImage: `url(${staticFile('textures/trame.png')})`, backgroundSize: '512px', opacity: 0.07, mixBlendMode: 'overlay',
        backgroundPosition: `${Math.sin(f / 90) * 6}px ${f * 0.15}px`}} />
      <AbsoluteFill style={{boxShadow: `inset 0 0 360px 60px ${t.fondProfond}`}} />
    </AbsoluteFill>
  );
};

// Grain argentique qui bouge (8 images, changées toutes les 2 frames, décalage aléatoire)
export const Grain: React.FC<{force?: number}> = ({force = 0.16}) => {
  const f = useCurrentFrame();
  const i = Math.floor(f / 2) % 8;
  const dx = Math.floor(rnd(Math.floor(f / 2)) * 200), dy = Math.floor(rnd(Math.floor(f / 2) + 99) * 300);
  return (
    <AbsoluteFill style={{pointerEvents: 'none', mixBlendMode: 'overlay', opacity: force}}>
      <Img src={staticFile(`textures/grain-${i}.png`)} style={{position: 'absolute', left: -dx, top: -dy, width: 1080 + 300, height: 1920 + 400, imageRendering: 'auto'}} />
    </AbsoluteFill>
  );
};

// Caméra : poussée lente continue + petit flottement "à l'épaule" + cadrages (keyframes) sur des points d'intérêt.
// Centre de cadrage par défaut : 40 px au-dessus du centre, pour descendre la composition et occuper la hauteur utile (les sous-titres prennent la bande 1320-1450)
const Y0 = 920;
export type Cadre = {f: number; x?: number; y?: number; z?: number; r?: number};
export const Camera: React.FC<{children: React.ReactNode; duree: number; poussee?: number; cadres?: Cadre[]; flottement?: number; graine?: number}> = ({children, duree, poussee = 0.05, cadres = [], flottement = 1, graine = 1}) => {
  const f = useCurrentFrame();
  let x = 540, y = Y0, z = 1, r = 0;
  if (cadres.length) {
    const tri = [...cadres].sort((a, b) => a.f - b.f);
    let prev: Cadre = {f: 0, x: 540, y: Y0, z: 1, r: 0};
    x = prev.x!; y = prev.y!; z = prev.z!; r = prev.r!;
    for (const c of tri) {
      const cur = {x: c.x ?? prev.x, y: c.y ?? prev.y, z: c.z ?? prev.z, r: c.r ?? prev.r, f: c.f};
      const d = Math.max(1, (c as any).d ?? 24);
      const p = prog(f, c.f, d, E.es);
      x = x + (cur.x! - x) * p; y = y + (cur.y! - y) * p; z = z + (cur.z! - z) * p; r = r + (cur.r! - r) * p;
      prev = cur as Cadre;
    }
  }
  const pz = 1 + poussee * interpolate(f, [0, duree], [0, 1], {extrapolateRight: 'clamp', easing: E.doux});
  const nx = noise2D('x' + graine, f / 70, 0) * 7 * flottement;
  const ny = noise2D('y' + graine, f / 80, 3) * 9 * flottement;
  const nr = noise2D('r' + graine, f / 110, 7) * 0.18 * flottement;
  const zz = z * pz;
  return (
    <AbsoluteFill style={{transform: `translate(${540 - x * zz + nx + (zz - 1) * 0}px, ${960 - y * zz + ny}px) scale(${zz}) rotate(${r + nr}deg)`, transformOrigin: '0 0'}}>
      <AbsoluteFill style={{transform: `translate(${0}px,${0}px)`}}>{children}</AbsoluteFill>
    </AbsoluteFill>
  );
};

// Couche de parallaxe : se déplace plus ou moins vite que la caméra
export const Couche: React.FC<{children: React.ReactNode; profondeur?: number; style?: React.CSSProperties}> = ({children, profondeur = 1, style}) => {
  const f = useCurrentFrame();
  const dy = -f * 0.25 * (profondeur - 1);
  const s = 1 + (profondeur - 1) * 0.0006 * f;
  return <AbsoluteFill style={{transform: `translateY(${dy}px) scale(${s})`, ...style}}>{children}</AbsoluteFill>;
};

// Petite ligne de source, style document, en haut de l'écran
export const Source: React.FC<{texte: string; debut?: number}> = ({texte, debut = 8}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const p = prog(f, debut, 16);
  const n = Math.floor(texte.length * prog(f, debut, 22, E.doux));
  return (
    <div style={{position: 'absolute', left: 72, right: 140, top: 178, lineHeight: 1.3, fontFamily: t.doc, fontSize: texte.length > 52 ? 19 : texte.length > 44 ? 22 : 25, whiteSpace: 'nowrap', letterSpacing: '0.04em', color: t.attenue, opacity: p, textTransform: 'uppercase'}}>
      ▸ {texte.slice(0, n)}
    </div>
  );
};
