// Le squelette « cut-out » de Machinal : un personnage = un arbre de pièces SVG qui pivotent.
// Tout est déterministe (même image à chaque rendu) : pas de Math.random, seulement des graines.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {rnd} from '../lib/anim';

// ---------------------------------------------------------------- palette
export const K = {
  nuit: '#10243F', profond: '#0A1729', moyen: '#2B4A75', clair: '#8FA3BF', pale: '#C5CFDD',
  papier: '#F2F1EC', papierOmbre: '#D3D2CA', encre: '#14181F', jaune: '#EEFF41', rouge: '#FF5B3A',
  kraft: '#D9C7A8', kraftOmbre: '#B9A583', brun: '#8A6A4F', brunOmbre: '#6B4F39',
};
export const PEAUX = {
  clair: {ton: K.papier, ombre: K.papierOmbre},
  kraft: {ton: K.kraft, ombre: K.kraftOmbre},
  brun: {ton: K.brun, ombre: K.brunOmbre},
};

// ---------------------------------------------------------------- la pose
// Angles en degrés. Positif = « vers l'avant » (le personnage regarde vers la droite de l'écran, sauf miroir).
// G = le bras/la jambe du côté gauche de l'écran (le plus proche de nous, dessiné devant) ; D = l'autre (derrière).
export type FormeMain = 'moufle' | 'index' | 'prise' | 'plat';
export type Pose = {
  px: number; py: number;          // déplacement de tout le corps (unités du personnage : il mesure 600)
  bassin: number;                  // tout le corps penche (pivot : les pieds)
  buste: number; epaules: number;  // buste penché ; épaules levées (unités)
  tete: number; tourne: number; penche: number; // tête : inclinaison, rotation feinte (-1 dos … 1 face avant), menton baissé (-1…1)
  brasG: number; avantBrasG: number; mainG: number;
  brasD: number; avantBrasD: number; mainD: number;
  cuisseG: number; jambeG: number; piedG: number;
  cuisseD: number; jambeD: number; piedD: number;
  regardX: number; regardY: number;
  sourcils: number; sourcilAsym: number; froncement: number; // hauteur (-1…1), un seul sourcil levé, sourcils froncés
  paupieres: number;               // 0 ouvert … 1 fermé
  bouche: number; sourire: number; boucheO: number; // ouverture 0…1, sourire -1…1, bouche en « o » 0…1
  // cinématique inverse : la main vise un point (coordonnées du personnage, repère du buste), poids 0…1
  ikG: number; ikGx: number; ikGy: number;
  ikD: number; ikDx: number; ikDy: number;
  // objet tenu à deux mains (pancarte) : position et angle dans le repère du buste, poids de la prise
  objX: number; objY: number; objRot: number; prise: number;
  // valeurs discrètes (non interpolées)
  formeG: FormeMain; formeD: FormeMain; devantD: boolean;
};
export const REPOS: Pose = {
  px: 0, py: 0, bassin: 0, buste: 0, epaules: 0, tete: 0, tourne: 0, penche: 0,
  brasG: -5, avantBrasG: 14, mainG: 6, brasD: 7, avantBrasD: 10, mainD: 0,
  cuisseG: -3, jambeG: 0, piedG: -3, cuisseD: 5, jambeD: 0, piedD: 5,
  regardX: 0, regardY: 0, sourcils: 0, sourcilAsym: 0, froncement: 0, paupieres: 0,
  bouche: 0, sourire: 0.15, boucheO: 0,
  ikG: 0, ikGx: 0, ikGy: -380, ikD: 0, ikDx: 60, ikDy: -380,
  objX: 30, objY: -380, objRot: 0, prise: 0,
  formeG: 'moufle', formeD: 'moufle', devantD: false,
};
const DISCRETS = ['formeG', 'formeD', 'devantD'] as const;
export const mixPose = (a: Pose, b: Pose, t: number): Pose => {
  const o: any = {};
  for (const k in a) {
    const va = (a as any)[k], vb = (b as any)[k];
    o[k] = typeof va === 'number' ? va + (vb - va) * t : t >= 0.4 ? vb : va;
  }
  // une cible d'IK qui apparaît ne doit pas « voyager » depuis une ancienne cible : on prend celle de la pose qui en a une
  if (a.ikG < 0.01) { o.ikGx = b.ikGx; o.ikGy = b.ikGy; } else if (b.ikG < 0.01) { o.ikGx = a.ikGx; o.ikGy = a.ikGy; }
  if (a.ikD < 0.01) { o.ikDx = b.ikDx; o.ikDy = b.ikDy; } else if (b.ikD < 0.01) { o.ikDx = a.ikDx; o.ikDy = a.ikDy; }
  if (a.prise < 0.01) { o.objX = b.objX; o.objY = b.objY; o.objRot = b.objRot; } else if (b.prise < 0.01) { o.objX = a.objX; o.objY = a.objY; o.objRot = a.objRot; }
  return o as Pose;
};
export const pose = (p: Partial<Pose>): Pose => ({...REPOS, ...p});

// ---------------------------------------------------------------- courbes
const clamp01 = (t: number) => Math.max(0, Math.min(1, t));
// Élan : petite anticipation (on recule avant d'y aller), puis dépassement et retour (rebond amorti)
export const elan = (t: number) => {
  t = clamp01(t);
  if (t < 0.14) return -0.06 * Math.sin((Math.PI * t) / 0.14);
  const u = (t - 0.14) / 0.86;
  return 1 - Math.exp(-5.2 * u) * Math.cos(u * Math.PI * 2.1);
};
// Rebond sans anticipation (réactions vives : surprise)
export const rebond = (t: number) => { t = clamp01(t); return 1 - Math.exp(-6 * t) * Math.cos(t * Math.PI * 2.6); };
export const doux = (t: number) => { t = clamp01(t); return t * t * (3 - 2 * t); };
// Bruit lisse déterministe (somme de sinus déphasés par la graine), entre -1 et 1
export const flotte = (f: number, graine: number, periode = 60) => {
  const a = rnd(graine) * 6.28, b = rnd(graine + 7.3) * 6.28, c = rnd(graine + 13.1) * 6.28;
  return (Math.sin((f / periode) * 6.28 + a) + 0.6 * Math.sin((f / (periode * 0.37)) * 6.28 + b) + 0.4 * Math.sin((f / (periode * 2.3)) * 6.28 + c)) / 2;
};

// ---------------------------------------------------------------- morphologie (coordonnées de repos, pieds en 0,0, tête vers -600)
export type Morpho = ReturnType<typeof morpho>;
export const morpho = (carrure = 1) => {
  const c = carrure;
  return {
    c, cw: 0.5 + 0.5 * c,
    taille: {x: -4, y: -312}, cou: {x: 2, y: -492},
    epG: {x: -62 * c, y: -458}, epD: {x: 44 * c, y: -458},
    yCoude: -356, yPoignet: -264, L1: 102, L2: 92, LM: 20,
    hG: {x: -28, y: -284}, hD: {x: 20, y: -284}, yGenou: -152, yCheville: -24,
  };
};

// Cinématique inverse à deux os. Renvoie (bras, avantBras) en degrés « vers l'avant ».
export const ik2 = (ex: number, ey: number, tx: number, ty: number, l1: number, l2: number, sens = 1) => {
  const dx = tx - ex, dy = ty - ey;
  const d = Math.max(Math.abs(l1 - l2) + 2, Math.min(l1 + l2 - 0.5, Math.hypot(dx, dy)));
  const base = Math.atan2(dx, dy);
  const alpha = Math.acos(Math.max(-1, Math.min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))));
  const beta = Math.acos(Math.max(-1, Math.min(1, (l1 * l1 + l2 * l2 - d * d) / (2 * l1 * l2))));
  const deg = 180 / Math.PI;
  return {bras: (base - sens * alpha) * deg, avantBras: sens * (Math.PI - beta) * deg};
};
// rapproche un angle d'un autre par le plus court chemin
const versAngle = (a: number, b: number, t: number) => { let d = ((b - a + 540) % 360) - 180; return a + d * t; };

// ---------------------------------------------------------------- le jeu (suite d'actions dans le temps)
export type Ctx = {x: number; y: number; echelle: number; miroir: boolean; graine: number; m: Morpho; fps: number; fScene: number};
export type Action = (f: number, ctx: Ctx) => Partial<Pose>;
// a : image de départ (relative au « debut » du personnage) ; trans : durée du passage depuis l'action précédente ; courbe : elan par défaut
export type Cle = {a: number; action: Action; trans?: number; courbe?: (t: number) => number};

export const evalJeu = (jeu: Cle[], f: number, ctx: Ctx): Pose => {
  let i = 0;
  for (let k = 0; k < jeu.length; k++) if (jeu[k].a <= f) i = k;
  const at = (k: number, ff: number) => pose(jeu[k].action(Math.max(0, ff - jeu[k].a), {...ctx, fScene: ctx.fScene - (f - ff)}));
  let p = at(i, f);
  // on remonte la chaîne des transitions encore en cours (au plus 2 niveaux)
  const tr = jeu[i].trans ?? 14;
  if (i > 0 && f - jeu[i].a < tr) {
    let prec = at(i - 1, f);
    const tr0 = jeu[i - 1].trans ?? 14;
    if (i > 1 && f - jeu[i - 1].a < tr0) prec = mixPose(at(i - 2, f), prec, (jeu[i - 1].courbe || elan)((f - jeu[i - 1].a) / tr0));
    p = mixPose(prec, p, (jeu[i].courbe || elan)((f - jeu[i].a) / tr));
  }
  return p;
};

// Résout l'IK et la prise à deux mains : renvoie une pose où les angles des bras sont définitifs.
export const resoudre = (p: Pose, m: Morpho, prises?: {x: number; y: number}[]): Pose => {
  const o = {...p};
  const L2 = m.L2 + m.LM;
  let gx = p.ikGx, gy = p.ikGy, gw = p.ikG, dx = p.ikDx, dy = p.ikDy, dw = p.ikD;
  if (p.prise > 0.01 && prises && prises.length) {
    const r = (p.objRot * Math.PI) / 180, co = Math.cos(r), si = Math.sin(r);
    const pt = (q: {x: number; y: number}) => ({x: p.objX + q.x * co - q.y * si, y: p.objY + q.x * si + q.y * co});
    const a = pt(prises[0]); gx = a.x; gy = a.y; gw = Math.max(gw, p.prise);
    if (prises[1]) { const b = pt(prises[1]); dx = b.x; dy = b.y; dw = Math.max(dw, p.prise); }
  }
  if (gw > 0.001) {
    const s = ik2(m.epG.x, m.epG.y - p.epaules, gx, gy, m.L1, L2);
    o.brasG = versAngle(p.brasG, s.bras, gw); o.avantBrasG = versAngle(p.avantBrasG, s.avantBras, gw);
  }
  if (dw > 0.001) {
    const s = ik2(m.epD.x, m.epD.y - p.epaules, dx, dy, m.L1, L2);
    o.brasD = versAngle(p.brasD, s.bras, dw); o.avantBrasD = versAngle(p.avantBrasD, s.avantBras, dw);
  }
  return o;
};

// Clignements : instants irréguliers mais déterministes. Renvoie la fermeture des paupières (0…1).
export const clignement = (f: number, graine: number) => {
  // on découpe le temps en tranches de ~70 images ; dans chaque tranche, un clignement à un instant tiré au sort (parfois deux)
  const T = 64 + Math.floor(rnd(graine + 0.5) * 30);
  let v = 0;
  for (const k of [Math.floor(f / T), Math.floor(f / T) - 1]) {
    if (k < 0) continue;
    const t0 = k * T + 8 + rnd(graine * 3.7 + k * 1.31) * (T - 20);
    const double = rnd(graine * 5.1 + k * 2.17) > 0.72;
    for (const t of double ? [t0, t0 + 9] : [t0]) {
      const d = f - t;
      if (d >= 0 && d < 6) v = Math.max(v, d < 2 ? (d + 1) / 2 : 1 - (d - 1) / 5);
    }
  }
  return Math.min(1, v);
};

// La vie permanente : respiration, poids qui passe d'une jambe à l'autre, micro-mouvements de tête, regard, clignements.
// Chaque personnage a sa graine : périodes et phases différentes, jamais deux personnages en phase.
export const vivre = (p: Pose, f: number, graine: number, force = 1): Pose => {
  const per = 76 + rnd(graine + 1) * 34; // période de respiration, en images
  const ph = rnd(graine + 2) * 6.28;
  const resp = Math.sin((f / per) * 6.28 + ph);
  const o = {...p};
  o.buste += (resp * 0.9 + flotte(f, graine + 3, 210) * 0.8) * force;
  o.epaules += (resp * 1.6 + 1.2) * force;
  o.bassin += flotte(f, graine + 4, 260) * 0.7 * force;
  o.tete += (flotte(f, graine + 5, 130) * 1.8 - resp * 0.5) * force;
  o.tourne += flotte(f, graine + 6, 170) * 0.09 * force;
  o.brasG += (Math.sin((f / per) * 6.28 + ph - 0.9) * 1.3 + flotte(f, graine + 8, 150) * 1.2) * force * (1 - p.ikG);
  o.brasD += (Math.sin((f / per) * 6.28 + ph - 1.2) * 1.1 + flotte(f, graine + 9, 180) * 1.2) * force * (1 - p.ikD);
  o.avantBrasG += flotte(f, graine + 10, 120) * 1.5 * force;
  o.avantBrasD += flotte(f, graine + 11, 140) * 1.5 * force;
  // le regard : petites saccades tenues (toutes les 40 à 90 images)
  const S = 46 + Math.floor(rnd(graine + 12) * 40), k = Math.floor(f / S);
  const sac = (kk: number) => ({x: (rnd(graine * 2.3 + kk * 1.7) - 0.5) * 0.5, y: (rnd(graine * 4.1 + kk * 0.9) - 0.5) * 0.3});
  const a = sac(k - 1), b = sac(k), t = doux(Math.min(1, (f - k * S) / 4));
  o.regardX += (a.x + (b.x - a.x) * t) * force;
  o.regardY += (a.y + (b.y - a.y) * t) * force;
  o.paupieres = Math.max(o.paupieres, clignement(f, graine));
  return o;
};

// Suivi secondaire : la tête et les avant-bras arrivent après le buste, les mains encore après.
export const suivre = (P: (f: number) => Pose, f: number): Pose => {
  const p0 = P(f), p2 = P(f - 2), p3 = P(f - 3), p5 = P(f - 5);
  return {...p0,
    tete: p2.tete + (p0.buste - p2.buste) * -0.6, tourne: p2.tourne, penche: p2.penche,
    avantBrasG: p0.ikG > 0.5 ? p0.avantBrasG : p3.avantBrasG, avantBrasD: p0.ikD > 0.5 ? p0.avantBrasD : p3.avantBrasD,
    mainG: p5.mainG + (p0.avantBrasG - p5.avantBrasG) * -0.25, mainD: p5.mainD + (p0.avantBrasD - p5.avantBrasD) * -0.25,
    sourcils: p2.sourcils,
  };
};

// ---------------------------------------------------------------- le rendu
// Les pièces dessinées (voir pieces.tsx) : chaque fonction rend la pièce dans sa position de repos.
export type Pieces = {
  m: Morpho;
  teteArriere?: React.ReactNode;         // cheveux longs, capuche… derrière le corps
  busteArriere?: React.ReactNode;        // sac à dos…
  buste: React.ReactNode;
  bassin: React.ReactNode;
  pan?: React.ReactNode;                 // bas de manteau, jupe, robe (fixé au bassin, par-dessus les jambes)
  tete: (p: Pose) => React.ReactNode;    // crâne, visage, cheveux, coiffe
  bras: (cote: 'G' | 'D') => React.ReactNode;
  avantBras: (cote: 'G' | 'D') => React.ReactNode;
  main: (cote: 'G' | 'D', forme: FormeMain) => React.ReactNode;
  cuisse: (cote: 'G' | 'D') => React.ReactNode;
  jambe: (cote: 'G' | 'D') => React.ReactNode;
  pied: (cote: 'G' | 'D') => React.ReactNode;
  defs?: React.ReactNode;
};
// Un objet tenu dans une main : dessiné autour du point de la paume (0,0), le bras pendant vers le bas.
// Un objet à deux mains (pancarte) : dessiné autour de (0,0) dans le repère du buste, avec ses deux points de prise.
export type ObjetDeuxMains = {noeud: React.ReactNode; prises: {x: number; y: number}[]; derriere?: boolean};

export type PersonnageProps = {
  pieces: Pieces;
  x: number; y: number;            // position des pieds à l'écran (1080×1920)
  echelle?: number; miroir?: boolean;
  debut?: number;                  // image où commence le jeu
  jeu?: Cle[]; poseFixe?: Partial<Pose>;
  graine?: number;
  vie?: number;                    // force de la vie permanente (1 par défaut ; 0 = figé)
  tientG?: React.ReactNode; tientD?: React.ReactNode; objet?: ObjetDeuxMains;
  ombre?: boolean | number;        // ombre dure décalée (papier sur papier) ; nombre = opacité
  cerne?: string | false;          // liseré clair autour de la silhouette (sur fond sombre)
  ombreSol?: boolean; opacite?: number;
  vibration?: boolean;             // le bord découpé change de graine toutes les 6 images (façon animation tenue à la main)
};

const R = (a: number, p: {x: number; y: number}) => `rotate(${a.toFixed(2)} ${p.x} ${p.y})`;

export const Personnage: React.FC<PersonnageProps> = ({pieces, x, y, echelle = 1, miroir = false, debut = 0, jeu, poseFixe, graine = 1, vie = 1, tientG, tientD, objet, ombre = true, cerne = false, ombreSol = true, opacite = 1, vibration = false}) => {
  const frame = useCurrentFrame();
  const m = pieces.m;
  const f = frame - debut;
  const ctx: Ctx = {x, y, echelle, miroir, graine, m, fps: 30, fScene: frame};
  const brute = (ff: number): Pose => {
    const p = jeu && jeu.length ? evalJeu(jeu, Math.max(0, ff), {...ctx, fScene: frame - (f - ff)}) : pose(poseFixe || {});
    return resoudre(p, m, objet?.prises);
  };
  let p = suivre(brute, f);
  p = vivre(p, frame, graine, vie);
  // la prise à deux mains et le pointage doivent rester exacts malgré la respiration : on résout une seconde fois
  p = resoudre(p, m, objet?.prises);

  const s = echelle, sx = miroir ? -s : s;
  const id = 'p' + Math.round(graine * 1000);
  const seed = vibration ? 3 + (Math.floor(frame / 6) % 3) : 3;
  const tBuste = `${R(p.buste, m.taille)}`;
  const tTete = `${tBuste} translate(0 ${(-p.epaules * 0.6).toFixed(2)}) ${R(p.tete, m.cou)}`;
  const coude = (c: 'G' | 'D') => ({x: (c === 'G' ? m.epG : m.epD).x, y: m.yCoude});
  const poignet = (c: 'G' | 'D') => ({x: (c === 'G' ? m.epG : m.epD).x, y: m.yPoignet});
  const bras = (c: 'G' | 'D') => {
    const ep = c === 'G' ? m.epG : m.epD;
    const a1 = c === 'G' ? p.brasG : p.brasD, a2 = c === 'G' ? p.avantBrasG : p.avantBrasD, a3 = c === 'G' ? p.mainG : p.mainD;
    const forme = c === 'G' ? p.formeG : p.formeD, tient = c === 'G' ? tientG : tientD;
    return (
      <g key={'bras' + c} transform={`${tBuste} translate(0 ${(-p.epaules).toFixed(2)}) ${R(-a1, ep)}`}>
        <g transform={R(-a2, coude(c))}>
          {pieces.avantBras(c)}
          <g transform={R(-a3, poignet(c))}>
            {tient && <g transform={`translate(${ep.x} ${m.yPoignet + m.LM})`}>{tient}</g>}
            {pieces.main(c, tient ? 'prise' : forme)}
          </g>
        </g>
        {pieces.bras(c)}
      </g>
    );
  };
  const jambe = (c: 'G' | 'D') => {
    const h = c === 'G' ? m.hG : m.hD;
    const a1 = c === 'G' ? p.cuisseG : p.cuisseD, a2 = c === 'G' ? p.jambeG : p.jambeD, a3 = c === 'G' ? p.piedG : p.piedD;
    return (
      <g key={'jambe' + c} transform={R(-a1, h)}>
        <g transform={R(a2, {x: h.x, y: m.yGenou})}>
          <g transform={R(a3, {x: h.x, y: m.yCheville})}>{pieces.pied(c)}</g>
          {pieces.jambe(c)}
        </g>
        {pieces.cuisse(c)}
      </g>
    );
  };
  const objetNoeud = objet && p.prise > 0.3 && <g transform={`${tBuste} translate(${p.objX.toFixed(2)} ${p.objY.toFixed(2)}) rotate(${p.objRot.toFixed(2)})`}>{objet.noeud}</g>;
  const op = typeof ombre === 'number' ? ombre : 0.32;
  return (
    <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', opacity: opacite, pointerEvents: 'none'}}>
      <defs>
        {pieces.defs}
        <filter id={id} filterUnits="userSpaceOnUse" x={x - 520 * s} y={y - 900 * s} width={1040 * s} height={1000 * s} colorInterpolationFilters="sRGB">
          {/* bord découpé aux ciseaux : léger déplacement, graine fixe */}
          <feTurbulence type="fractalNoise" baseFrequency={0.02 / Math.max(0.5, s)} numOctaves={2} seed={seed} result="bruit" />
          <feDisplacementMap in="SourceGraphic" in2="bruit" scale={3.2 * s} xChannelSelector="R" yChannelSelector="G" result="decoupe" />
          {cerne && <><feMorphology in="decoupe" operator="dilate" radius={3.2 * s} result="gras" /><feFlood floodColor={cerne} /><feComposite in2="gras" operator="in" result="cerne0" /><feMerge result="base"><feMergeNode in="cerne0" /><feMergeNode in="decoupe" /></feMerge></>}
          {/* repérage imparfait : un liseré de couleur déborde à gauche */}
          <feOffset in="decoupe" dx={-3.2 * s} dy={1.2 * s} result="dec" />
          <feFlood floodColor={K.clair} floodOpacity={0.85} /><feComposite in2="dec" operator="in" result="lisere" />
          {/* ombre dure décalée : papier posé sur papier */}
          <feOffset in={cerne ? 'base' : 'decoupe'} dx={9 * s} dy={11 * s} result="omb" />
          <feFlood floodColor={K.profond} floodOpacity={ombre ? op : 0} /><feComposite in2="omb" operator="in" result="ombre" />
          <feMerge><feMergeNode in="ombre" /><feMergeNode in="lisere" /><feMergeNode in={cerne ? 'base' : 'decoupe'} /></feMerge>
        </filter>
      </defs>
      {ombreSol && <ellipse cx={x + p.px * sx + 6 * s} cy={y + 3 * s} rx={(96 + Math.abs(p.cuisseG - p.cuisseD) * 0.9) * s} ry={13 * s} fill={K.profond} opacity={0.3 * (1 + p.py / 80)} />}
      <g filter={`url(#${id})`}>
        <g transform={`translate(${x} ${y}) scale(${sx} ${s}) translate(${p.px.toFixed(2)} ${p.py.toFixed(2)}) rotate(${p.bassin.toFixed(2)})`}>
          {pieces.teteArriere && <g transform={tTete}>{pieces.teteArriere}</g>}
          {!p.devantD && bras('D')}
          {pieces.busteArriere && <g transform={tBuste}>{pieces.busteArriere}</g>}
          {objet?.derriere && objetNoeud}
          {jambe('D')}
          {jambe('G')}
          {pieces.bassin}
          {pieces.pan}
          <g transform={tBuste}>{pieces.buste}</g>
          <g transform={tTete}>{pieces.tete(p)}</g>
          {!objet?.derriere && objetNoeud}
          {p.devantD && bras('D')}
          {bras('G')}
        </g>
      </g>
    </svg>
  );
};
