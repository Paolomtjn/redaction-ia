// Vraies photos (libres de droits) dans la DA Rotative. Plusieurs traitements, à varier d'un plan à l'autre :
//  - PhotoPleinCadre : plein cadre, lent mouvement de caméra, étalonnage Machinal (ombres bleu nuit), trame légère
//  - PhotoCollage    : tirage imprimé, bord blanc, scotché sur le fond, ombre réelle, il se pose et glisse un peu
//  - PhotoBichromie  : passage en trame d'impression deux couleurs (fichier préparé par outils/bichromie.py)
//  - PhotoParallaxe  : sujet détouré (fichier -sujet.png) qui se détache du fond (-fond.jpg), profondeur 2,5D
//  - Bandes          : révélation par bandes de papier (enveloppe n'importe quel contenu)
// Le crédit s'affiche en petit quand la licence l'exige (CC BY, CC BY-SA) ; il figure toujours dans la description.
import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame, interpolate} from 'remotion';
import {E, prog, rnd} from '../lib/anim';
import {useTheme} from './base';
import {Papier} from './objets';

export type PhotoT = {fichier: string; credit?: string; sujet?: string; fond?: string; bichro?: string; point?: [number, number]; l?: number; h?: number};
const url = (f: string) => staticFile(f);
export const PhotosCtx = React.createContext<Record<string, PhotoT>>({});
export const usePhotos = () => React.useContext(PhotosCtx);

export const Credit: React.FC<{texte?: string; x?: number; y?: number; debut?: number; clair?: boolean}> = ({texte, x = 70, y = 1250, debut = 10, clair = true}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  if (!texte) return null;
  return <div style={{position: 'absolute', left: x, top: y, maxWidth: 860, fontFamily: t.doc, fontSize: 19, letterSpacing: '0.03em', lineHeight: 1.3, color: clair ? 'rgba(242,241,236,0.82)' : 'rgba(20,24,31,0.7)', textShadow: clair ? '0 1px 3px rgba(0,0,0,0.8)' : undefined, opacity: prog(f, debut, 12), textTransform: 'uppercase'}}>{texte}</div>;
};

// Étalonnage commun : la photo garde ses valeurs, mais ses ombres tirent vers le bleu nuit et ses lumières vers le papier
const Etalonnee: React.FC<{src: string; style?: React.CSSProperties; force?: number}> = ({src, style, force = 1}) => {
  const t = useTheme();
  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', isolation: 'isolate', ...style}}>
      <Img src={src} style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover', filter: `grayscale(${0.55 * force}) contrast(1.12) brightness(0.96)`}} />
      <div style={{position: 'absolute', inset: 0, background: t.fond, mixBlendMode: 'lighten', opacity: 0.55 * force}} />
      <div style={{position: 'absolute', inset: 0, background: t.papier, mixBlendMode: 'darken', opacity: 0.5 * force}} />
      <div style={{position: 'absolute', inset: 0, backgroundImage: `url(${staticFile('textures/trame-20.png')})`, backgroundSize: '150px', mixBlendMode: 'multiply', opacity: 0.35 * force}} />
    </div>
  );
};

export const PhotoPleinCadre: React.FC<{photo: PhotoT; duree: number; graine?: number; de?: {x: number; y: number; z: number}; a?: {x: number; y: number; z: number}; assombrir?: number; debut?: number}> = ({photo, duree, graine = 0, de, a, assombrir = 0.25, debut = 0}) => {
  const f = useCurrentFrame();
  const sens = rnd(graine + 4) > 0.5 ? 1 : -1;
  const A = de || {x: 50 - sens * 3, y: 48, z: 1.06}, B = a || {x: 50 + sens * 3, y: 52, z: 1.2};
  const p = interpolate(f, [debut, debut + duree], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: E.doux});
  const z = A.z + (B.z - A.z) * p, x = A.x + (B.x - A.x) * p, y = A.y + (B.y - A.y) * p;
  return (
    <AbsoluteFill style={{overflow: 'hidden', background: '#0A1729'}}>
      <AbsoluteFill style={{transform: `scale(${z})`, transformOrigin: `${x}% ${y}%`}}>
        <Etalonnee src={url(photo.fichier)} />
      </AbsoluteFill>
      <AbsoluteFill style={{background: '#07111F', opacity: assombrir}} />
      <Img src={staticFile('textures/trame-vignette.png')} style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, opacity: 0.95}} />
    </AbsoluteFill>
  );
};

// Tirage scotché : la photo est un objet posé sur la table
export const PhotoCollage: React.FC<{photo: PhotoT; x: number; y: number; w: number; h: number; rot?: number; debut?: number; depuis?: 'bas' | 'droite' | 'gauche' | 'haut'; marge?: number; legende?: string; zoom?: number; scotch?: boolean; bichro?: boolean}> = ({photo, x, y, w, h, rot = 2, debut = 0, depuis = 'droite', marge = 22, legende, zoom = 0.06, scotch = true, bichro}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const z = 1.02 + zoom * prog(f, debut, 160, E.doux);
  const pt = photo.point || [50, 50];
  return (
    <Papier x={x} y={y} w={w} h={h} rot={rot} debut={debut} depuis={depuis} scotch={scotch} couleur="#F6F5F0">
      <div style={{position: 'absolute', left: marge, top: marge, right: marge, bottom: legende ? marge + 54 : marge, overflow: 'hidden', background: '#111'}}>
        <div style={{position: 'absolute', inset: 0, transform: `scale(${z})`, transformOrigin: `${pt[0]}% ${pt[1]}%`}}>
          {bichro && photo.bichro ? <Img src={url(photo.bichro)} style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover', objectPosition: `${pt[0]}% ${pt[1]}%`}} />
            : <Etalonnee src={url(photo.fichier)} force={0.8} style={{}} />}
        </div>
        {/* le tirage n'est pas parfaitement uniforme : léger reflet satiné */}
        <div style={{position: 'absolute', inset: 0, boxShadow: 'inset 0 0 0 1px rgba(20,24,31,0.25), inset 0 0 60px rgba(10,23,41,0.25)'}} />
      </div>
      {legende && <div style={{position: 'absolute', left: marge + 4, right: marge, bottom: marge - 2, height: 44, fontFamily: t.doc, fontSize: 17, lineHeight: 1.25, color: '#555', display: 'flex', alignItems: 'center', textTransform: 'uppercase', letterSpacing: '0.02em'}}>{legende}</div>}
    </Papier>
  );
};

// Sujet détouré qui se détache du fond : profondeur 2,5D. Le sujet a un liseré de papier découpé et une ombre dure.
export const PhotoParallaxe: React.FC<{photo: PhotoT; duree: number; graine?: number; force?: number; bichroFond?: boolean}> = ({photo, duree, graine = 0, force = 1, bichroFond}) => {
  const f = useCurrentFrame();
  const p = interpolate(f, [0, duree], [0, 1], {extrapolateRight: 'clamp', easing: E.doux});
  const sens = rnd(graine + 9) > 0.5 ? 1 : -1;
  const detache = prog(f, 6, 26, E.ressort);
  return (
    <AbsoluteFill style={{overflow: 'hidden', background: '#0A1729'}}>
      <AbsoluteFill style={{transform: `scale(${1.1 + 0.03 * p}) translate(${sens * (-12 + 24 * p) * force}px, ${-6 * p}px)`}}>
        <Etalonnee src={url(bichroFond && photo.bichro ? photo.bichro : photo.fond || photo.fichier)} force={1.15} style={{filter: 'blur(1.5px) brightness(0.72)'}} />
      </AbsoluteFill>
      {photo.sujet && (
        <AbsoluteFill style={{transform: `scale(${1.1 + 0.02 * detache + 0.09 * p}) translate(${sens * (16 - 40 * p) * force}px, ${(1 - detache) * 14 - 16 * p}px)`,
          filter: `drop-shadow(${5 * detache}px 0 0 #F2F1EC) drop-shadow(${-5 * detache}px 0 0 #F2F1EC) drop-shadow(0 ${5 * detache}px 0 #F2F1EC) drop-shadow(0 ${-5 * detache}px 0 #F2F1EC) drop-shadow(${14 * detache}px ${20 * detache}px ${6 + 10 * detache}px rgba(3,9,20,0.6))`}}>
          <Img src={url(photo.sujet)} style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover', filter: 'contrast(1.08) saturate(0.75)'}} />
        </AbsoluteFill>
      )}
      <Img src={staticFile('textures/trame-vignette.png')} style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, opacity: 0.9}} />
    </AbsoluteFill>
  );
};

// Révélation par bandes de papier : le contenu arrive en bandes horizontales qui glissent, jamais au même rythme
export const Bandes: React.FC<{children: React.ReactNode; debut?: number; n?: number; graine?: number; h?: number}> = ({children, debut = 0, n = 6, graine = 0, h = 1920}) => {
  const f = useCurrentFrame();
  if (f > debut + 40) return <AbsoluteFill>{children}</AbsoluteFill>;
  // hauteurs inégales
  const coupes = [0];
  for (let i = 1; i < n; i++) coupes.push(((i + (rnd(graine + i) - 0.5) * 0.5) / n) * 100);
  coupes.push(100);
  return (
    <AbsoluteFill>
      {coupes.slice(0, -1).map((c, i) => {
        const d = debut + Math.round(rnd(graine + i * 3 + 1) * 9) + i;
        const p = prog(f, d, 15 + Math.round(rnd(graine + i) * 6), E.sortie);
        if (p <= 0) return null;
        const sens = i % 2 ? 1 : -1;
        return <AbsoluteFill key={i} style={{clipPath: `inset(${c}% 0 ${100 - coupes[i + 1]}% 0)`, transform: `translateX(${sens * (1 - p) * 1100}px)`}}>{children}</AbsoluteFill>;
      })}
    </AbsoluteFill>
  );
};

// Vraie bichromie : chaque niveau de gris devient un mélange d'encre bleu nuit (ombres) et de papier (lumières)
export const Bichrome: React.FC = () => (
  <svg width={0} height={0} style={{position: 'absolute'}}>
    <filter id="machinal-duo" colorInterpolationFilters="sRGB">
      <feColorMatrix type="saturate" values="0" />
      <feComponentTransfer>
        <feFuncR type="table" tableValues="0.05 0.16 0.52 0.95" />
        <feFuncG type="table" tableValues="0.11 0.25 0.60 0.945" />
        <feFuncB type="table" tableValues="0.20 0.40 0.70 0.925" />
      </feComponentTransfer>
    </filter>
  </svg>
);

// Insert filmé (b-roll) : un vrai plan de 1 à 2 secondes, étalonné dans la DA (ombres bleu nuit, lumières papier, trame, bord de tirage).
// Les plans de Paolo (~/media-ia/broll/) passent avant les archives du domaine public (public/broll/archives).
import {OffthreadVideo, Sequence} from 'remotion';
export const InsertFilme: React.FC<{fichier: string; debut: number; duree?: number; depart?: number; cadre?: 'plein' | 'tirage'; point?: [number, number]; credit?: string; vitesse?: number}> = ({fichier, debut, duree = 45, depart = 0, cadre = 'plein', point = [50, 50], credit, vitesse = 1}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  if (f < debut || f >= debut + duree) return null;
  const k = f - debut;
  const ent = prog(k, 0, 5, E.sortie), sor = prog(k, duree - 4, 4, E.entree);
  const z = 1.04 + 0.05 * (k / duree);
  const film = (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', isolation: 'isolate', background: '#0A1729'}}>
      <Sequence from={debut} layout="none">
        <OffthreadVideo src={staticFile(fichier)} startFrom={Math.round(depart * 30)} playbackRate={vitesse} muted style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover', objectPosition: `${point[0]}% ${point[1]}%`, transform: `scale(${z})`, filter: 'contrast(1.2) url(#machinal-duo)'}} />
      </Sequence>
      <Bichrome />
      <div style={{position: 'absolute', inset: 0, backgroundImage: `url(${staticFile('textures/trame-40.png')})`, backgroundSize: '130px', mixBlendMode: 'multiply', opacity: 0.35}} />
    </div>
  );
  if (cadre === 'plein') return (
    <AbsoluteFill style={{clipPath: `inset(${(1 - ent) * 50}% 0 ${(1 - ent) * 50 + sor * 100}% 0)`}}>
      {film}
      <Img src={staticFile('textures/trame-vignette.png')} style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920}} />
      <Credit texte={credit} y={1500} debut={debut + 3} />
    </AbsoluteFill>
  );
  return film;
};
