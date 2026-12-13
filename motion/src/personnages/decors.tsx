// Les décors : simples, en aplats, par plans de profondeur (arrière / milieu / avant).
// Chaque décor accepte couche="arriere" | "milieu" | "avant" | "tout" : la scène glisse ses personnages entre deux couches.
// cam = décalage d'une caméra virtuelle (px) : l'arrière bouge moins, l'avant bouge plus (parallaxe).
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {rnd} from '../lib/anim';
import {K} from './squelette';
import {Trame, trame, melange} from './pieces';

export type Couche = 'arriere' | 'milieu' | 'avant' | 'tout';
export type DecorProps = {couche?: Couche; cam?: {x: number; y: number}; x?: number; y?: number; echelle?: number; miroir?: boolean; debut?: number};
const PARALLAXE = {arriere: 0.35, milieu: 1, avant: 1.6};

const TRAMES = [K.nuit, K.profond, K.moyen, K.clair, K.pale, K.papierOmbre, K.kraftOmbre, K.encre];
// Un plan : un SVG plein écran, décalé selon sa profondeur
const Plan: React.FC<DecorProps & {plan: 'arriere' | 'milieu' | 'avant'; children: React.ReactNode}> = ({plan, couche = 'tout', cam, x = 0, y = 0, echelle = 1, miroir, children}) => {
  if (couche !== 'tout' && couche !== plan) return null;
  const k = PARALLAXE[plan];
  const dx = x - (cam?.x || 0) * k, dy = y - (cam?.y || 0) * k;
  return (
    <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', pointerEvents: 'none'}}>
      <defs>{TRAMES.map((c) => <Trame key={c} couleur={c} />)}<Trame couleur={K.papier} /></defs>
      <g transform={`translate(${dx} ${dy}) translate(540 960) scale(${miroir ? -echelle : echelle} ${echelle}) translate(-540 -960)`}>{children}</g>
    </svg>
  );
};
const poly = (pts: number[][]) => 'M ' + pts.map((p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' L ') + ' Z';
// voyant qui clignote irrégulièrement : allumé ou non selon une graine et une période propres
const allume = (f: number, graine: number) => {
  const per = 9 + Math.floor(rnd(graine) * 34);
  return rnd(graine * 3.3 + Math.floor((f + rnd(graine + 5) * 40) / per)) > 0.38;
};

// ================================================================ DATA CENTER (allée de baies en perspective)
const VP = {x: 560, y: 850}, AV = {g: 40, d: 1040, h: 520, b: 1250};
const pp = (x: number, y: number, t: number) => [x + (VP.x - x) * t, y + (VP.y - y) * t];
const PROFS = [-0.12, 0.17, 0.36, 0.5, 0.6, 0.67, 0.72]; // profondeur des montants de baies
export const BAIES_DATA_CENTER = (PROFS.length - 1) * 2;

// Compteur d'eau : cadran à aiguille + totalisateur. (x, y) = centre du cadran.
export const CompteurEau: React.FC<{x: number; y: number; r?: number; debut?: number; valeur?: string}> = ({x, y, r = 54, valeur}) => {
  const f = useCurrentFrame();
  const a = -40 + Math.sin(f / 23) * 14 + Math.sin(f / 7.3) * 5 + rnd(Math.floor(f / 5)) * 4;
  const litres = valeur ?? String(48210 + Math.floor(f * 1.7)).padStart(6, '0');
  return (
    <g>
      <circle cx={x + 5} cy={y + 6} r={r + 9} fill={K.profond} opacity={0.4} />
      <circle cx={x} cy={y} r={r + 9} fill={K.encre} />
      <circle cx={x} cy={y} r={r} fill={K.papier} />
      <path d={`M ${x - r},${y} A ${r},${r} 0 0 1 ${x},${y - r} L ${x},${y} Z`} fill={trame(K.papierOmbre)} />
      {Array.from({length: 9}).map((_, i) => { const t = ((-120 + i * 30) * Math.PI) / 180; return <path key={i} d={`M ${x + Math.sin(t) * (r - 5)},${y - Math.cos(t) * (r - 5)} L ${x + Math.sin(t) * (r - 15)},${y - Math.cos(t) * (r - 15)}`} stroke={K.encre} strokeWidth={i % 2 ? 2.5 : 4.5} />; })}
      <g transform={`rotate(${a} ${x} ${y})`}><path d={`M ${x - 4},${y + 8} L ${x},${y - r + 14} L ${x + 4},${y + 8} Z`} fill={K.rouge} /></g>
      <circle cx={x} cy={y} r={6} fill={K.encre} />
      <rect x={x - 34} y={y + 16} width={68} height={20} fill={K.encre} />
      <text x={x} y={y + 32} textAnchor="middle" fontFamily="Machinal Doc A" fontSize={15} fontWeight={600} fill={K.papier} letterSpacing="0.1em">{litres}</text>
    </g>
  );
};

// Tuyau horizontal où l'eau circule (tirets qui avancent)
export const Tuyau: React.FC<{x1: number; x2: number; y: number; ep?: number; vitesse?: number; couleur?: string}> = ({x1, x2, y, ep = 34, vitesse = 5, couleur = K.clair}) => {
  const f = useCurrentFrame();
  const id = 'tuy' + Math.round(x1 + y);
  return (
    <g>
      <clipPath id={id}><rect x={x1} y={y} width={x2 - x1} height={ep} /></clipPath>
      <rect x={x1} y={y + 8} width={x2 - x1} height={ep} fill={K.profond} opacity={0.35} />
      <rect x={x1} y={y} width={x2 - x1} height={ep} fill={couleur} />
      <rect x={x1} y={y + ep * 0.62} width={x2 - x1} height={ep * 0.38} fill={trame(K.moyen)} />
      <g clipPath={`url(#${id})`}>
        {Array.from({length: Math.ceil((x2 - x1) / 90) + 2}).map((_, i) => {
          const xx = x1 - 90 + ((i * 90 + f * vitesse) % (x2 - x1 + 180));
          return <rect key={i} x={xx} y={y + ep * 0.26 + (i % 2) * 5} width={34 + (i % 3) * 12} height={5} rx={2.5} fill={K.papier} opacity={0.9} />;
        })}
      </g>
      {Array.from({length: Math.floor((x2 - x1) / 260) + 1}).map((_, i) => <rect key={i} x={x1 + 60 + i * 260} y={y - 5} width={16} height={ep + 10} rx={2} fill={melange(couleur, K.nuit, 0.45)} />)}
    </g>
  );
};

// eteint : 0…1, part des baies qui s'éteignent (toutes sauf « allumees ») ; compteur : position du compteur d'eau sur le tuyau avant
export const DataCenter: React.FC<DecorProps & {eteint?: number; allumees?: number[]; compteur?: {x: number; y: number} | false; tuyauY?: number}> = ({eteint = 0, allumees = [1, 6, 9], compteur = {x: 810, y: 640}, tuyauY = 528, ...d}) => {
  const f = useCurrentFrame();
  const haut = AV.h + 34;
  const baie = (cote: 'g' | 'd', i: number) => {
    const x0 = cote === 'g' ? AV.g : AV.d, t0 = PROFS[i], t1 = PROFS[i + 1];
    const q = (u: number, v: number) => { const t = t0 + (t1 - t0) * u; return pp(x0, haut + (AV.b - haut) * v, t); };
    const n = (cote === 'g' ? 0 : PROFS.length - 1) + i;
    const ech = 1 - (t0 + t1) / 2;
    const off = allumees.includes(n) ? 0 : eteint;
    const rangs = Math.max(4, Math.round(13 * ech));
    return (
      <g key={cote + i}>
        <path d={poly([q(0, 0), q(1, 0), q(1, 1), q(0, 1)])} fill={i % 2 ? K.moyen : melange(K.moyen, K.nuit, 0.18)} />
        <path d={poly([q(0.1, 0.05), q(0.92, 0.05), q(0.92, 0.965), q(0.1, 0.965)])} fill={allumees.includes(n) ? melange(K.nuit, K.clair, eteint * 0.75) : K.nuit} />
        <path d={poly([q(0.1, 0.05), q(0.92, 0.05), q(0.92, 0.2), q(0.1, 0.32)])} fill={trame(K.moyen)} opacity={0.7} />
        {Array.from({length: rangs}).map((_, r) => {
          const v = 0.1 + (r / rangs) * 0.84;
          const a = q(0.36, v), b = q(0.86, v), l1 = q(0.18, v), l2 = q(0.27, v);
          const g = n * 31 + r;
          const on1 = allume(f, g + 0.3) && off < 0.5, on2 = allume(f, g + 0.7) && off < 0.5;
          return <g key={r}>
            <path d={`M ${a[0]},${a[1]} L ${b[0]},${b[1]}`} stroke={K.moyen} strokeWidth={Math.max(1.5, 5 * ech)} />
            <circle cx={l1[0]} cy={l1[1]} r={Math.max(1.6, 4.6 * ech)} fill={on1 ? K.papier : K.moyen} />
            <circle cx={l2[0]} cy={l2[1]} r={Math.max(1.6, 4.6 * ech)} fill={on2 ? (rnd(g) > 0.9 ? K.rouge : K.pale) : K.moyen} />
          </g>;
        })}
        {off > 0 && <path d={poly([q(0, 0), q(1, 0), q(1, 1), q(0, 1)])} fill={K.profond} opacity={0.62 * off} />}
        {off > 0 && <path d={poly([q(0, 0), q(1, 0), q(1, 1), q(0, 1)])} fill={trame(K.profond)} opacity={off} />}
      </g>
    );
  };
  const fond = pp(AV.g, AV.h, 0.72), fond2 = pp(AV.d, AV.b, 0.72);
  return (
    <>
      <Plan plan="arriere" {...d}>
        {/* plafond */}
        <path d={poly([[-200, AV.h - 60], [1280, AV.h - 60], pp(AV.d, AV.h, 0.72), pp(AV.g, AV.h, 0.72)])} fill={K.profond} />
        {[0.3, 0.7].map((u) => { const xa = AV.g + (AV.d - AV.g) * u; return <path key={u} d={poly([pp(xa - 46, AV.h, 0.04), pp(xa + 46, AV.h, 0.04), pp(xa + 46, AV.h, 0.7), pp(xa - 46, AV.h, 0.7)])} fill={K.pale} />; })}
        {[0.22, 0.42, 0.56, 0.66].map((t) => { const a = pp(AV.g, AV.h, t), b = pp(AV.d, AV.h, t); return <path key={t} d={`M ${a[0]},${a[1]} L ${b[0]},${b[1]}`} stroke={K.profond} strokeWidth={10 * (1 - t)} />; })}
        {/* sol */}
        <path d={poly([[-1400, 1920], [2480, 1920], pp(AV.d, AV.b, 0.72), pp(AV.g, AV.b, 0.72)])} fill={K.clair} />
        {[-3, -2, -1, 0, 1, 2, 3, 4].map((i) => { const xa = 540 + i * 250, a = pp(xa, AV.b, -1.6), b = pp(xa, AV.b, 0.72); return <path key={i} d={`M ${a[0]},${a[1]} L ${b[0]},${b[1]}`} stroke={K.pale} strokeWidth={3} />; })}
        {[-0.5, -0.12, 0.17, 0.36, 0.5, 0.6, 0.67].map((t) => { const a = pp(-900, AV.b, t), b = pp(2000, AV.b, t); return <path key={t} d={`M ${a[0]},${a[1]} L ${b[0]},${b[1]}`} stroke={K.pale} strokeWidth={Math.max(1.5, 3.5 * (1 - t))} />; })}
        {/* reflet des néons au sol */}
        <path d={poly([pp(470, AV.b, 0.05), pp(610, AV.b, 0.05), pp(610, AV.b, 0.7), pp(470, AV.b, 0.7)])} fill={trame(K.papier)} opacity={0.9} />
        {/* mur du fond et porte */}
        <rect x={fond[0]} y={fond[1]} width={fond2[0] - fond[0]} height={fond2[1] - fond[1]} fill={K.pale} />
        <rect x={fond[0]} y={fond[1]} width={fond2[0] - fond[0]} height={(fond2[1] - fond[1]) * 0.3} fill={trame(K.clair)} />
        <rect x={VP.x - 40} y={fond2[1] - 150} width={80} height={150} fill={K.moyen} />
        <rect x={VP.x - 28} y={fond2[1] - 138} width={24} height={40} fill={K.pale} />
        <circle cx={VP.x + 26} cy={fond2[1] - 70} r={4} fill={K.papier} />
      </Plan>
      <Plan plan="milieu" {...d}>
        {/* les baies, des plus lointaines aux plus proches */}
        {[5, 4, 3, 2, 1, 0].map((i) => <React.Fragment key={i}>{baie('g', i)}{baie('d', i)}</React.Fragment>)}
        {/* chemins de câbles au-dessus des baies */}
        {(['g', 'd'] as const).map((c) => { const x0 = c === 'g' ? AV.g : AV.d; return <g key={c}>
          <path d={poly([pp(x0, haut, -0.12), pp(x0, haut, 0.72), pp(x0, AV.h + 6, 0.72), pp(x0, AV.h + 6, -0.12)])} fill={K.encre} />
          <path d={poly([pp(x0, haut - 9, -0.12), pp(x0, haut - 9, 0.72), pp(x0, haut - 17, 0.72), pp(x0, haut - 17, -0.12)])} fill={K.clair} />
        </g>; })}
        {/* ombre du premier plan au sol : garde les sous-titres lisibles */}
        <rect x={-300} y={1296} width={1680} height={700} fill={K.nuit} opacity={0.5} />
        <rect x={-300} y={1296} width={1680} height={46} fill={trame(K.nuit)} transform="translate(0 -46)" />
      </Plan>
      <Plan plan="avant" {...d}>
        {/* linteau sombre : la zone du titre */}
        <rect x={-300} y={-200} width={1680} height={tuyauY + 200} fill={K.nuit} />
        <rect x={-300} y={tuyauY - 26} width={1680} height={26} fill={trame(K.profond)} />
        <Tuyau x1={-300} x2={1380} y={tuyauY} />
        {compteur && <>
          <rect x={compteur.x - 13} y={tuyauY + 30} width={26} height={compteur.y - tuyauY - 60} fill={melange(K.clair, K.nuit, 0.35)} />
          <CompteurEau x={compteur.x} y={compteur.y} />
        </>}
      </Plan>
    </>
  );
};

// ================================================================ EXTÉRIEUR : le data center à l'horizon, la rivière, la berge
// niveau : 1 = rivière pleine, 0 = presque à sec. Horizon à y = 700 ; rivière de 760 à 950 ; berge proche en dessous.
export const Panache: React.FC<{x: number; y: number; graine?: number; taille?: number}> = ({x, y, graine = 1, taille = 1}) => {
  const f = useCurrentFrame();
  const N = 7, per = 150;
  return (
    <g>
      {Array.from({length: N}).map((_, i) => {
        const t = (((f + rnd(graine) * per) / per + i / N) % 1);
        const r = (12 + t * 30) * taille * (t > 0.8 ? (1 - t) / 0.2 : 1);
        const px = x + Math.sin(t * 5 + i * 2.1 + graine) * 10 * t + t * t * 110 * taille, py = y - t * 96 * taille;
        return <g key={i}>
          <circle cx={px + 4} cy={py + 5} r={r} fill={K.clair} />
          <circle cx={px} cy={py} r={r} fill={i % 3 ? K.papier : K.pale} />
        </g>;
      })}
    </g>
  );
};

export const ExterieurDataCenter: React.FC<DecorProps & {niveau?: number; jauge?: {x: number} | false}> = ({niveau = 1, jauge = {x: 660}, ...d}) => {
  const f = useCurrentFrame();
  const n = Math.max(0, Math.min(1, niveau));
  // l'eau : une bande qui se resserre vers son lit quand le niveau baisse
  const hautEau = 770 + (1 - n) * 74, basEau = 944 - (1 - n) * 78;
  return (
    <>
      <Plan plan="arriere" {...d}>
        {/* ciel : aplat nuit + trame vers l'horizon */}
        <rect x={-300} y={-200} width={1680} height={910} fill={K.nuit} />
        <rect x={-300} y={560} width={1680} height={150} fill={trame(K.moyen)} opacity={0.8} />
        <rect x={-300} y={640} width={1680} height={70} fill={K.moyen} opacity={0.55} />
        {/* collines lointaines */}
        <path d="M -300,700 L -300,668 C -120,640 40,650 180,664 C 300,676 380,690 470,700 Z" fill={K.moyen} />
        {/* le hangar, bas et long */}
        <path d="M 356,700 L 356,622 L 1010,612 L 1010,700 Z" fill={K.clair} />
        <path d="M 356,622 L 1010,612 L 1010,626 L 356,636 Z" fill={K.pale} />
        <path d="M 356,660 L 1010,654 L 1010,700 L 356,700 Z" fill={trame(K.moyen)} />
        {Array.from({length: 13}).map((_, i) => <path key={i} d={`M ${400 + i * 48},${636 - i * 0.7} L ${400 + i * 48},700`} stroke={K.moyen} strokeWidth={3} />)}
        {Array.from({length: 9}).map((_, i) => <rect key={i} x={380 + i * 70} y={672} width={22} height={9} fill={allume(f, i + 50) ? K.papier : K.pale} />)}
        {/* groupes froids sur le toit */}
        {[420, 500, 580].map((x, i) => <g key={x}><rect x={x} y={604 - i * 1.2} width={54} height={20} fill={K.moyen} /><rect x={x + 6} y={598 - i * 1.2} width={42} height={7} fill={K.pale} /></g>)}
        {/* tours de refroidissement et panaches */}
        {[{x: 720, h: 74, w: 74}, {x: 826, h: 86, w: 82}, {x: 930, h: 70, w: 70}].map((t, i) => <g key={i}>
          <Panache x={t.x} y={612 - t.h} graine={i + 1} taille={0.8 + i * 0.12} />
          <path d={`M ${t.x - t.w / 2},614 C ${t.x - t.w / 2 + 8},${614 - t.h * 0.5} ${t.x - t.w * 0.32},${614 - t.h * 0.8} ${t.x - t.w * 0.36},${614 - t.h} L ${t.x + t.w * 0.36},${614 - t.h} C ${t.x + t.w * 0.32},${614 - t.h * 0.8} ${t.x + t.w / 2 - 8},${614 - t.h * 0.5} ${t.x + t.w / 2},614 Z`} fill={K.pale} />
          <path d={`M ${t.x},614 L ${t.x},${614 - t.h} L ${t.x + t.w * 0.36},${614 - t.h} C ${t.x + t.w * 0.32},${614 - t.h * 0.8} ${t.x + t.w / 2 - 8},${614 - t.h * 0.5} ${t.x + t.w / 2},614 Z`} fill={trame(K.clair)} />
          <rect x={t.x - t.w * 0.36} y={614 - t.h - 5} width={t.w * 0.72} height={7} fill={K.moyen} />
        </g>)}
      </Plan>
      <Plan plan="milieu" {...d}>
        {/* berge d'en face + clôture */}
        <path d="M -300,700 L 1380,700 L 1380,772 C 1000,764 500,778 -300,766 Z" fill={melange(K.moyen, K.nuit, 0.45)} />
        <path d="M -300,716 L 1380,712 M -300,728 L 1380,724" stroke={K.clair} strokeWidth={2} opacity={0.8} />
        {Array.from({length: 24}).map((_, i) => <path key={i} d={`M ${-40 + i * 50},706 L ${-40 + i * 50},742`} stroke={K.clair} strokeWidth={3.5} />)}
        {/* le lit de la rivière (à découvert quand le niveau baisse) */}
        <path d="M -300,766 C 500,778 1000,764 1380,772 L 1380,950 C 900,940 400,962 -300,948 Z" fill={K.kraft} />
        <path d="M -300,766 C 500,778 1000,764 1380,772 L 1380,800 C 900,792 400,806 -300,794 Z" fill={trame(K.kraftOmbre)} />
        {[[120, 800, 60], [330, 916, 50], [560, 812, 70], [760, 922, 56], [930, 806, 48], [40, 910, 44], [470, 900, 40], [860, 846, 30]].map(([x, y, l], i) => <path key={i} d={`M ${x},${y} l ${l * 0.4},9 l ${l * 0.3},-7 l ${l * 0.3},8 M ${x + l * 0.4},${y + 9} l -6,14`} stroke={K.kraftOmbre} strokeWidth={3} fill="none" strokeLinecap="round" strokeLinejoin="round" />)}
        {[[220, 860], [640, 880], [900, 890], [420, 838]].map(([x, y], i) => <ellipse key={i} cx={x} cy={y} rx={17 + i * 3} ry={7} fill={K.kraftOmbre} />)}
        {/* échelle de niveau plantée dans le lit : l'eau en cache le pied */}
        {jauge && <g><rect x={jauge.x - 3} y={756} width={20} height={112} fill={K.profond} opacity={0.3} /><rect x={jauge.x - 10} y={750} width={20} height={112} fill={K.papier} />{Array.from({length: 8}).map((_, i) => <rect key={i} x={jauge.x - 10} y={750 + i * 14} width={i % 2 ? 10 : 20} height={7} fill={i < 3 ? K.rouge : K.encre} />)}</g>}
        {/* l'eau */}
        <path d={`M -300,${hautEau} C 300,${hautEau + 12} 760,${hautEau - 6} 1380,${hautEau + 4} L 1380,${basEau} C 800,${basEau - 10} 300,${basEau + 12} -300,${basEau} Z`} fill={K.clair} />
        <path d={`M -300,${hautEau} C 300,${hautEau + 12} 760,${hautEau - 6} 1380,${hautEau + 4} L 1380,${hautEau + 14} C 760,${hautEau + 4} 300,${hautEau + 22} -300,${hautEau + 10} Z`} fill={trame(K.moyen)} />
        {Array.from({length: 12}).map((_, i) => {
          const yy = hautEau + 16 + (rnd(i + 3) * 0.9 + 0.05) * Math.max(4, basEau - hautEau - 26);
          const xx = -200 + ((i * 131 + f * (1.6 + rnd(i) * 1.4)) % 1500);
          if (basEau - hautEau < 30 && i % 2) return null;
          return <rect key={i} x={xx} y={yy} width={40 + rnd(i + 9) * 60} height={4.5} rx={2} fill={K.papier} opacity={0.95} />;
        })}
        {/* berge proche */}
        <path d="M -300,948 C 400,962 900,940 1380,950 L 1380,2100 L -300,2100 Z" fill={K.moyen} />
        <path d="M -300,948 C 400,962 900,940 1380,950 L 1380,984 C 900,972 400,996 -300,980 Z" fill={trame(K.nuit)} />
        <path d="M -300,1300 C 300,1288 800,1306 1380,1292 L 1380,2100 L -300,2100 Z" fill={K.nuit} />
        <path d="M -300,1300 C 300,1288 800,1306 1380,1292 L 1380,1262 C 800,1276 300,1258 -300,1270 Z" fill={trame(K.nuit)} />
        {/* herbes sèches */}
        {[[70, 1010], [300, 1076], [470, 990], [700, 1050], [960, 1004], [880, 1130], [160, 1180], [600, 1200]].map(([x, y], i) => <path key={i} d={`M ${x},${y} l -8,-30 M ${x + 4},${y} l 2,-38 M ${x + 8},${y} l 12,-28`} stroke={i % 3 ? K.clair : K.kraft} strokeWidth={3.5} strokeLinecap="round" />)}
      </Plan>
      <Plan plan="avant" {...d}>
        {/* roseaux secs au tout premier plan */}
        {[[30, 1330], [1010, 1310]].map(([x, y], i) => <g key={i}>
          {[-26, -8, 12, 30].map((dx, j) => <path key={j} d={`M ${x + dx},${y + 80} C ${x + dx + (j - 1.5) * 6},${y - 40} ${x + dx + (j - 1.5) * 14 + Math.sin(f / 30 + j + i) * 6},${y - 120} ${x + dx + (j - 1.5) * 22 + Math.sin(f / 30 + j + i) * 12},${y - 170 - j * 14}`} stroke={K.kraft} strokeWidth={6} fill="none" strokeLinecap="round" />)}
        </g>)}
      </Plan>
    </>
  );
};


// ================================================================ SALLE DE CLASSE
export const SalleDeClasse: React.FC<DecorProps & {tableau?: React.ReactNode}> = ({tableau, ...d}) => {
  const f = useCurrentFrame();
  return (
    <>
      <Plan plan="arriere" {...d}>
        <rect x={-300} y={-200} width={1680} height={1340} fill={K.pale} />
        <rect x={-300} y={420} width={1680} height={120} fill={trame(K.clair)} opacity={0.7} />
        {/* plinthe et sol */}
        <rect x={-300} y={1080} width={1680} height={60} fill={K.clair} />
        <path d="M -300,1140 L 1380,1140 L 1380,2100 L -300,2100 Z" fill={K.kraft} />
        {[-2, -1, 0, 1, 2, 3, 4, 5].map((i) => <path key={i} d={`M ${i * 260},1140 L ${i * 260 - 300 + (i - 2) * 160},2100`} stroke={K.kraftOmbre} strokeWidth={3} />)}
        <rect x={-300} y={1140} width={1680} height={34} fill={trame(K.kraftOmbre)} />
        {/* le tableau */}
        <path d="M 96,560 L 706,552 L 712,912 L 90,918 Z" fill={K.kraftOmbre} />
        <path d="M 112,574 L 692,567 L 697,896 L 106,902 Z" fill={K.nuit} />
        <path d="M 112,574 L 692,567 L 694,640 L 110,660 Z" fill={trame(K.moyen)} opacity={0.6} />
        <path d="M 150,640 L 420,636 M 150,690 L 520,684 M 150,740 L 360,738" stroke={K.papier} strokeWidth={6} strokeLinecap="round" opacity={0.85} />
        <path d="M 470,800 C 520,740 560,860 620,780" stroke={K.papier} strokeWidth={5} fill="none" strokeLinecap="round" opacity={0.85} />
        <rect x={90} y={914} width={622} height={16} fill={K.kraft} />
        <rect x={560} y={902} width={46} height={12} fill={K.papier} />
        {/* la fenêtre */}
        <rect x={790} y={520} width={330} height={420} fill={K.papier} />
        <rect x={806} y={536} width={300} height={388} fill={K.clair} />
        <path d="M 806,790 C 880,740 960,800 1106,750 L 1106,924 L 806,924 Z" fill={K.moyen} />
        <path d="M 806,536 L 1106,536 L 1106,600 L 806,640 Z" fill={trame(K.papier)} />
        <path d="M 956,536 L 956,924 M 806,720 L 1106,720" stroke={K.papier} strokeWidth={12} />
        {/* l'horloge */}
        <circle cx={420} cy={470} r={44} fill={K.encre} /><circle cx={420} cy={470} r={36} fill={K.papier} />
        <path d="M 420,470 L 420,444" stroke={K.encre} strokeWidth={5} strokeLinecap="round" />
        <path d="M 420,470 L 420,440" stroke={K.rouge} strokeWidth={3} strokeLinecap="round" transform={`rotate(${Math.floor(f / 30) * 6 + 90} 420 470)`} />
      </Plan>
      <Plan plan="milieu" {...d}>{tableau}</Plan>
      <Plan plan="avant" {...d}>
        {/* pupitres au premier plan */}
        {[[40, 1330], [600, 1350]].map(([x, y], i) => <g key={i}>
          <path d={`M ${x + 20},${y + 60} L ${x + 446},${y + 46} L ${x + 446},${y + 700} L ${x + 20},${y + 700} Z`} fill={K.nuit} />
          <path d={`M ${x + 20},${y + 60} L ${x + 446},${y + 46} L ${x + 446},${y + 110} L ${x + 20},${y + 124} Z`} fill={trame(K.profond)} />
          <path d={`M ${x},${y} L ${x + 460},${y - 14} L ${x + 474},${y + 28} L ${x - 10},${y + 44} Z`} fill={K.moyen} />
          <path d={`M ${x - 10},${y + 44} L ${x + 474},${y + 28} L ${x + 474},${y + 50} L ${x - 10},${y + 66} Z`} fill={K.nuit} />
          <path d={`M ${x + 120},${y - 30} l 130,-6 l 6,34 l -130,6 Z`} fill={K.papier} transform={`rotate(${i ? 6 : -5} ${x + 180} ${y})`} />
        </g>)}
      </Plan>
    </>
  );
};

// ================================================================ COULOIR D'HÔPITAL (perspective) et SALLE DE RÉGULATION (Samu)
export const CouloirHopital: React.FC<DecorProps> = (d) => {
  const f = useCurrentFrame();
  const V = {x: 520, y: 820};
  const q = (x: number, y: number, t: number) => [x + (V.x - x) * t, y + (V.y - y) * t];
  const G = -40, D = 1120, H = 380, B = 1250;
  return (
    <>
      <Plan plan="arriere" {...d}>
        <rect x={-300} y={-200} width={1680} height={2300} fill={K.pale} />
        <path d={poly([[G, H], [D, H], q(D, H, 0.78), q(G, H, 0.78)])} fill={K.papier} />
        {[0.1, 0.4, 0.6, 0.72].map((t, i) => <path key={i} d={poly([q(380, H, t), q(700, H, t), q(700, H, t + 0.07 * (1 - t)), q(380, H, t + 0.07 * (1 - t))])} fill={allume(f, 77 + i) || i !== 2 ? K.clair : K.pale} />)}
        <path d={poly([[-1500, 2100], [2600, 2100], q(D, B, 0.78), q(G, B, 0.78)])} fill={K.clair} />
        <path d={poly([q(430, B, -2), q(650, B, -2), q(650, B, 0.78), q(430, B, 0.78)])} fill={K.pale} />
        <rect x={q(G, H, 0.78)[0]} y={q(G, H, 0.78)[1]} width={q(D, H, 0.78)[0] - q(G, H, 0.78)[0]} height={q(G, B, 0.78)[1] - q(G, H, 0.78)[1]} fill={K.moyen} />
        <rect x={V.x - 52} y={q(G, B, 0.78)[1] - 150} width={50} height={150} fill={K.clair} /><rect x={V.x + 2} y={q(G, B, 0.78)[1] - 150} width={50} height={150} fill={K.clair} />
        <circle cx={V.x - 26} cy={q(G, B, 0.78)[1] - 100} r={11} fill={K.pale} /><circle cx={V.x + 28} cy={q(G, B, 0.78)[1] - 100} r={11} fill={K.pale} />
      </Plan>
      <Plan plan="milieu" {...d}>
        {(['g', 'd'] as const).map((c) => { const x0 = c === 'g' ? G : D; return <g key={c}>
          <path d={poly([q(x0, H, -0.3), q(x0, H, 0.78), q(x0, B, 0.78), q(x0, B, -0.3)])} fill={c === 'g' ? K.pale : K.papier} />
          <path d={poly([q(x0, H + (B - H) * 0.62, -0.3), q(x0, H + (B - H) * 0.62, 0.78), q(x0, B, 0.78), q(x0, B, -0.3)])} fill={K.clair} />
          <path d={poly([q(x0, H + (B - H) * 0.6, -0.3), q(x0, H + (B - H) * 0.6, 0.78), q(x0, H + (B - H) * 0.635, 0.78), q(x0, H + (B - H) * 0.635, -0.3)])} fill={K.moyen} />
          {[[0.12, 0.3], [0.44, 0.56], [0.64, 0.71]].map(([a, b], i) => <g key={i}>
            <path d={poly([q(x0, H + (B - H) * 0.2, a), q(x0, H + (B - H) * 0.2, b), q(x0, B, b), q(x0, B, a)])} fill={K.moyen} />
            <path d={poly([q(x0, H + (B - H) * 0.28, a + (b - a) * 0.2), q(x0, H + (B - H) * 0.28, a + (b - a) * 0.55), q(x0, H + (B - H) * 0.48, a + (b - a) * 0.55), q(x0, H + (B - H) * 0.48, a + (b - a) * 0.2)])} fill={K.pale} />
            <path d={poly([q(x0, H + (B - H) * 0.1, a + (b - a) * 0.3), q(x0, H + (B - H) * 0.1, a + (b - a) * 0.7), q(x0, H + (B - H) * 0.16, a + (b - a) * 0.7), q(x0, H + (B - H) * 0.16, a + (b - a) * 0.3)])} fill={K.encre} />
          </g>)}
        </g>; })}
        <rect x={-300} y={1300} width={1680} height={800} fill={K.nuit} opacity={0.45} />
      </Plan>
      <Plan plan="avant" {...d}>
        {/* chariot au premier plan */}
        <path d="M 900,1180 L 1140,1172 L 1140,1196 L 900,1204 Z" fill={K.papier} />
        <path d="M 920,1204 L 920,1400 M 1120,1196 L 1120,1400" stroke={K.encre} strokeWidth={10} />
        <path d="M 900,1300 L 1140,1292 L 1140,1312 L 900,1320 Z" fill={K.clair} />
        <circle cx={920} cy={1410} r={16} fill={K.encre} />
      </Plan>
    </>
  );
};

export const Ecran: React.FC<{x: number; y: number; w?: number; h?: number; graine?: number; onde?: boolean}> = ({x, y, w = 200, h = 130, graine = 1, onde}) => {
  const f = useCurrentFrame();
  return (
    <g>
      <rect x={x + 7} y={y + 8} width={w} height={h} fill={K.profond} opacity={0.35} />
      <rect x={x} y={y} width={w} height={h} rx={5} fill={K.encre} />
      <rect x={x + 8} y={y + 8} width={w - 16} height={h - 16} fill={K.nuit} />
      {onde
        ? <path d={'M ' + Array.from({length: 24}).map((_, i) => `${x + 14 + (i * (w - 28)) / 23},${y + h / 2 + Math.sin(i * 1.3 + f / 3 + graine) * Math.sin(i * 0.4 + f / 17) * h * 0.26}`).join(' L ')} stroke={K.papier} strokeWidth={4} fill="none" strokeLinejoin="round" />
        : Array.from({length: Math.floor((h - 30) / 16)}).map((_, i) => <rect key={i} x={x + 18} y={y + 18 + i * 16} width={(w - 40) * (0.35 + rnd(graine * 7 + i + Math.floor((f + i * 9) / 50)) * 0.6)} height={6} fill={i === (Math.floor(f / 40) + graine) % 5 ? K.papier : K.clair} />)}
      <rect x={x + w / 2 - 8} y={y + h} width={16} height={26} fill={K.encre} /><rect x={x + w / 2 - 40} y={y + h + 24} width={80} height={8} fill={K.encre} />
    </g>
  );
};
export const SalleRegulation: React.FC<DecorProps> = (d) => {
  const f = useCurrentFrame();
  return (
    <>
      <Plan plan="arriere" {...d}>
        <rect x={-300} y={-200} width={1680} height={1360} fill={K.moyen} />
        <rect x={-300} y={420} width={1680} height={140} fill={trame(K.nuit)} opacity={0.7} />
        {/* mur d'écrans : la carte du département, des lignes d'appels */}
        <rect x={110} y={520} width={860} height={330} fill={K.encre} />
        <rect x={124} y={534} width={410} height={302} fill={K.nuit} />
        <path d="M 200,600 C 260,560 360,580 420,620 C 480,660 470,740 410,780 C 340,820 240,800 200,740 C 170,690 170,640 200,600 Z" fill={K.moyen} />
        {[[260, 640], [380, 700], [300, 750], [420, 640]].map(([x, y], i) => <circle key={i} cx={x} cy={y} r={7 + ((f + i * 13) % 40 < 8 ? 5 : 0)} fill={i === 1 ? K.rouge : K.papier} />)}
        <rect x={546} y={534} width={410} height={302} fill={K.nuit} />
        {Array.from({length: 8}).map((_, i) => <g key={i}><rect x={566} y={556 + i * 34} width={16} height={16} fill={allume(f, 120 + i) ? K.papier : K.moyen} /><rect x={596} y={560 + i * 34} width={150 + rnd(i + 2) * 180} height={8} fill={K.clair} /></g>)}
        <rect x={-300} y={1100} width={1680} height={60} fill={K.nuit} />
        <rect x={-300} y={1160} width={1680} height={940} fill={K.clair} />
        <rect x={-300} y={1160} width={1680} height={40} fill={trame(K.moyen)} />
      </Plan>
      <Plan plan="milieu" {...d}>
        {/* un poste de régulation : bureau, deux écrans */}
        <Ecran x={560} y={930} graine={3} /><Ecran x={780} y={910} w={220} h={150} graine={5} onde />
        <path d="M 470,1096 L 1130,1084 L 1140,1124 L 460,1136 Z" fill={K.papier} />
        <path d="M 460,1136 L 1140,1124 L 1140,1150 L 460,1162 Z" fill={K.papierOmbre} />
        <path d="M 500,1160 L 500,1290 M 1100,1150 L 1100,1290" stroke={K.encre} strokeWidth={14} />
        <rect x={600} y={1078} width={130} height={14} rx={3} fill={K.encre} transform="rotate(-1 660 1084)" />
        <rect x={-300} y={1300} width={1680} height={800} fill={K.nuit} opacity={0.45} />
      </Plan>
      <Plan plan="avant" {...d}>
        <Ecran x={-70} y={1210} w={260} h={170} graine={9} />
      </Plan>
    </>
  );
};

// ================================================================ TRIBUNAL
export const Tribunal: React.FC<DecorProps> = (d) => (
  <>
    <Plan plan="arriere" {...d}>
      <rect x={-300} y={-200} width={1680} height={1400} fill={K.moyen} />
      {/* boiseries */}
      <rect x={-300} y={640} width={1680} height={560} fill={K.brun} />
      {Array.from({length: 9}).map((_, i) => <g key={i}><rect x={-80 + i * 150} y={676} width={118} height={300} fill={K.brunOmbre} /><rect x={-80 + i * 150} y={676} width={118} height={70} fill={trame(K.encre)} opacity={0.5} /></g>)}
      <rect x={-300} y={628} width={1680} height={18} fill={K.kraft} />
      {/* la balance, symbole générique */}
      <g stroke={K.papier} strokeWidth={8} fill="none" strokeLinecap="round">
        <path d="M 540,400 L 540,570 M 440,430 L 640,430 M 500,574 L 580,574" />
        <path d="M 440,430 L 408,506 M 440,430 L 472,506 M 640,430 L 608,506 M 640,430 L 672,506" strokeWidth={4} />
      </g>
      <path d="M 398,506 C 410,536 470,536 482,506 Z M 598,506 C 610,536 670,536 682,506 Z" fill={K.papier} />
      <circle cx={540} cy={396} r={12} fill={K.papier} />
      <rect x={-300} y={1200} width={1680} height={900} fill={K.clair} />
    </Plan>
    <Plan plan="milieu" {...d}>
      {/* l'estrade et le bureau du juge */}
      <path d="M 120,1010 L 960,1010 L 990,1060 L 90,1060 Z" fill={K.kraft} />
      <rect x={90} y={1060} width={900} height={210} fill={K.brun} />
      <rect x={90} y={1060} width={900} height={30} fill={K.brunOmbre} />
      {[150, 440, 730].map((x) => <rect key={x} x={x} y={1112} width={200} height={130} fill={K.brunOmbre} />)}
      <rect x={90} y={1112} width={900} height={50} fill={trame(K.encre)} opacity={0.35} />
      <rect x={40} y={1270} width={1000} height={34} fill={K.kraft} />
      <rect x={-300} y={1304} width={1680} height={800} fill={K.nuit} opacity={0.5} />
    </Plan>
    <Plan plan="avant" {...d}>
      {/* la barre, au premier plan */}
      <rect x={-300} y={1250} width={560} height={26} fill={K.kraft} />
      {[-60, 60, 180].map((x) => <rect key={x} x={x} y={1276} width={22} height={300} fill={K.brun} />)}
      <rect x={-300} y={1276} width={560} height={12} fill={K.brunOmbre} />
    </Plan>
  </>
);

// ================================================================ CHAMBRE D'ENFANT
export const Chambre: React.FC<DecorProps> = (d) => {
  const f = useCurrentFrame();
  return (
    <>
      <Plan plan="arriere" {...d}>
        <rect x={-300} y={-200} width={1680} height={1360} fill={K.moyen} />
        <rect x={-300} y={-200} width={1680} height={1360} fill={trame(K.clair)} opacity={0.35} />
        {/* fenêtre : la nuit, la lune */}
        <rect x={610} y={480} width={330} height={380} fill={K.papier} />
        <rect x={626} y={496} width={298} height={348} fill={K.nuit} />
        <circle cx={850} cy={580} r={38} fill={K.papier} /><circle cx={866} cy={570} r={34} fill={K.nuit} />
        {[[680, 560], [740, 700], [700, 780], [880, 760], [790, 520]].map(([x, y], i) => <circle key={i} cx={x} cy={y} r={(f + i * 17) % 70 < 10 ? 5 : 3} fill={K.pale} />)}
        <path d="M 775,496 L 775,844 M 626,670 L 924,670" stroke={K.papier} strokeWidth={12} />
        <path d="M 590,470 L 660,470 L 640,880 L 590,880 Z M 960,470 L 890,470 L 910,880 L 960,880 Z" fill={K.clair} />
        {/* étagère et jouets */}
        <rect x={90} y={720} width={380} height={16} fill={K.kraft} />
        <rect x={120} y={664} width={56} height={56} fill={K.papier} /><rect x={150} y={612} width={52} height={52} fill={K.clair} />
        <circle cx={260} cy={690} r={30} fill={K.rouge} /><path d="M 232,690 C 250,676 270,676 288,690" stroke={K.papier} strokeWidth={5} fill="none" />
        <path d="M 340,720 L 360,640 L 420,640 L 440,720 Z" fill={K.nuit} /><circle cx={390} cy={626} r={22} fill={K.nuit} />
        <rect x={-300} y={1110} width={1680} height={50} fill={K.nuit} />
        <rect x={-300} y={1160} width={1680} height={940} fill={K.kraft} />
        <rect x={-300} y={1160} width={1680} height={40} fill={trame(K.kraftOmbre)} />
      </Plan>
      <Plan plan="milieu" {...d}>
        {/* le lit */}
        <path d="M -60,960 L -20,960 L -20,1290 L -60,1290 Z" fill={K.brun} />
        <path d="M -20,1090 L 420,1090 L 420,1250 L -20,1250 Z" fill={K.papier} />
        <path d="M 110,1076 C 200,1060 330,1066 430,1084 L 430,1250 L 110,1250 Z" fill={K.clair} />
        <path d="M 110,1076 C 200,1060 330,1066 430,1084 L 430,1120 C 330,1100 200,1096 110,1112 Z" fill={trame(K.moyen)} />
        <path d="M -8,1050 C 30,1034 80,1036 104,1056 L 100,1094 L -8,1094 Z" fill={K.pale} />
        <rect x={-20} y={1250} width={470} height={34} fill={K.brun} />
        <rect x={420} y={1040} width={30} height={250} fill={K.brun} />
        {/* tapis */}
        <ellipse cx={700} cy={1300} rx={300} ry={46} fill={K.clair} /><ellipse cx={700} cy={1300} rx={230} ry={30} fill="none" stroke={K.papier} strokeWidth={8} />
        <rect x={-300} y={1340} width={1680} height={800} fill={K.brun} /><rect x={-300} y={1340} width={1680} height={40} fill={trame(K.brunOmbre)} />
      </Plan>
      <Plan plan="avant" {...d}>
        {/* cubes au premier plan */}
        <rect x={900} y={1330} width={90} height={90} fill={K.papier} transform="rotate(8 945 1375)" /><rect x={990} y={1360} width={80} height={80} fill={K.moyen} transform="rotate(-6 1030 1400)" />
      </Plan>
    </>
  );
};

// ================================================================ BUREAU DE VOTE
export const BureauDeVote: React.FC<DecorProps & {bulletins?: number}> = ({bulletins = 5, ...d}) => (
  <>
    <Plan plan="arriere" {...d}>
      <rect x={-300} y={-200} width={1680} height={1360} fill={K.pale} />
      <rect x={-300} y={430} width={1680} height={120} fill={trame(K.clair)} opacity={0.7} />
      <rect x={-300} y={980} width={1680} height={180} fill={K.clair} />
      {/* panneau d'affichage */}
      <rect x={560} y={520} width={420} height={250} fill={K.kraft} />
      {[[584, 544, 110, 150], [712, 548, 110, 130], [840, 542, 116, 160]].map(([x, y, w, h], i) => <g key={i}><rect x={x} y={y} width={w} height={h} fill={K.papier} transform={`rotate(${[-2, 1.5, -1][i]} ${x + w / 2} ${y + h / 2})`} /><path d={`M ${x + 14},${y + 26} l ${w - 30},0 M ${x + 14},${y + 46} l ${w - 44},0 M ${x + 14},${y + 66} l ${w - 34},0`} stroke={K.clair} strokeWidth={5} /></g>)}
      <rect x={-300} y={1160} width={1680} height={940} fill={K.moyen} />
      <rect x={-300} y={1160} width={1680} height={40} fill={trame(K.nuit)} />
    </Plan>
    <Plan plan="milieu" {...d}>
      {/* deux isoloirs */}
      {[60, 290].map((x, i) => <g key={x}>
        <rect x={x} y={640} width={210} height={20} fill={K.encre} />
        <path d={`M ${x + 8},660 L ${x + 8},1250 M ${x + 202},660 L ${x + 202},1250`} stroke={K.encre} strokeWidth={10} />
        <path d={`M ${x + 14},660 L ${x + 196},660 L ${x + 196},1160 C ${x + 150},1176 ${x + 60},1150 ${x + 14},1168 Z`} fill={i ? K.nuit : K.moyen} />
        {[40, 80, 120, 160].map((dx) => <path key={dx} d={`M ${x + dx},664 C ${x + dx + 6},820 ${x + dx - 6},1000 ${x + dx + 2},1160`} stroke={i ? K.moyen : K.nuit} strokeWidth={4} fill="none" />)}
        <path d={`M ${x + 14},660 L ${x + 196},660 L ${x + 196},720 L ${x + 14},740 Z`} fill={trame(K.profond)} opacity={0.6} />
      </g>)}
      {/* la table et l'urne transparente */}
      <path d="M 560,1080 L 1060,1072 L 1076,1112 L 546,1120 Z" fill={K.papier} />
      <path d="M 546,1120 L 1076,1112 L 1076,1260 L 546,1260 Z" fill={K.papierOmbre} />
      <path d="M 546,1120 L 1076,1112 L 1076,1150 L 546,1158 Z" fill={trame(K.clair)} />
      <rect x={700} y={900} width={220} height={178} fill={K.clair} opacity={0.55} />
      <rect x={700} y={900} width={220} height={178} fill="none" stroke={K.encre} strokeWidth={7} />
      {Array.from({length: bulletins}).map((_, i) => <rect key={i} x={716 + (i * 37) % 130} y={1056 - Math.floor(i / 4) * 14 - (i % 4) * 5} width={66} height={12} fill={K.papier} transform={`rotate(${(i * 23) % 17 - 8} ${750 + (i * 37) % 130} 1056)`} />)}
      <rect x={690} y={884} width={240} height={20} fill={K.encre} /><rect x={770} y={888} width={80} height={8} fill={K.papier} />
      <rect x={-300} y={1300} width={1680} height={800} fill={K.nuit} opacity={0.45} />
    </Plan>
    <Plan plan="avant" {...d}>
      {/* poteau de file d'attente */}
      <rect x={980} y={1180} width={16} height={300} fill={K.encre} /><circle cx={988} cy={1176} r={16} fill={K.encre} />
      <path d="M 988,1200 C 1040,1250 1100,1250 1200,1210" stroke={K.rouge} strokeWidth={10} fill="none" />
    </Plan>
  </>
);
