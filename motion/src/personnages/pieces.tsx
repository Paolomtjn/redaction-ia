// Le dessin des pièces : tête, coiffures, coiffes, tenues, membres. Tout est en aplats, chemins de Bézier dessinés à la main.
// Repère : pieds en (0,0), sommet du crâne vers y = -600, le personnage regarde vers la droite (trois quarts face).
import React from 'react';
import {K, PEAUX, Pieces, Pose, FormeMain, morpho, Morpho} from './squelette';

// ---------------------------------------------------------------- la fiche d'un personnage
export type Coiffure = 'court' | 'meche' | 'carre' | 'long' | 'chignon' | 'crepu' | 'degarni' | 'queue' | 'rase';
export type Coiffe = 'casque' | 'casquette' | 'perruque' | 'casque-micro' | 'bonnet';
export type Haut = 'veste' | 'blazer' | 'manteau' | 'pull' | 'sweat' | 'blouse' | 'robe' | 'uniforme';
export type Fiche = {
  nom: string;
  peau: keyof typeof PEAUX;
  carrure?: number;            // largeur d'épaules (0.86 fine … 1.14 large)
  stature?: number;            // multiplicateur de taille (0.82 ado … 1.05 grand)
  cheveux: Coiffure; couleurCheveux?: string;
  coiffe?: Coiffe; couleurCoiffe?: string;
  barbe?: boolean; lunettes?: boolean;
  haut: Haut; couleurHaut: string; couleurDetail?: string; manches?: 'longues' | 'courtes';
  bas?: 'pantalon' | 'jupe'; couleurBas?: string; couleurJambes?: string;
  chaussures?: string;
  badge?: boolean; echarpe?: string; sac?: string; cravate?: string;
  vue?: 'face' | 'dos';
};

// ---------------------------------------------------------------- couleurs
const hex = (c: string) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
export const melange = (a: string, b: string, t: number) => {
  const x = hex(a), y = hex(b);
  return '#' + x.map((v, i) => Math.round(v + (y[i] - v) * t).toString(16).padStart(2, '0')).join('');
};
const lum = (c: string) => { const [r, g, b] = hex(c); return (0.3 * r + 0.59 * g + 0.11 * b) / 255; };
// l'ombre d'un aplat : vers le bleu nuit (jamais vers le gris)
export const ombreDe = (c: string, t = 0.3) => (lum(c) < 0.16 ? melange(c, K.moyen, 0.35) : melange(c, K.nuit, t));
// trame de demi-teintes : motif de points, un par couleur
const idTrame = (c: string) => 'tr' + c.replace('#', '');
export const Trame: React.FC<{couleur: string; pas?: number; r?: number}> = ({couleur, pas = 6.4, r = 1.55}) => (
  <pattern id={idTrame(couleur)} width={pas} height={pas} patternUnits="userSpaceOnUse" patternTransform="rotate(38)">
    <circle cx={pas / 2} cy={pas / 2} r={r} fill={couleur} />
  </pattern>
);
export const trame = (c: string) => `url(#${idTrame(c)})`;

// ---------------------------------------------------------------- la tête
const CRANE = 'M 20,-495 C 33,-496 43,-508 45,-526 C 47,-540 47,-556 45,-568 C 41,-590 24,-602 2,-602 C -24,-602 -43,-585 -43,-561 C -43,-544 -38,-530 -30,-520 C -22,-510 -6,-495 20,-495 Z';

const coiffures = (s: Coiffure, col: string, om: string): {arriere?: React.ReactNode; avant?: React.ReactNode; couvreOreille?: boolean} => {
  switch (s) {
    case 'court': return {avant: <>
      <path d="M 46,-571 C 45,-596 27,-609 2,-609 C -28,-609 -50,-589 -50,-560 C -50,-545 -46,-532 -39,-521 L -31,-527 C -35,-538 -35,-549 -31,-557 L -15,-561 C -13,-573 -4,-581 10,-583 C 25,-585 37,-580 46,-571 Z" fill={col} />
      <path d="M -50,-560 C -50,-545 -46,-532 -39,-521 L -31,-527 C -35,-538 -35,-549 -31,-557 C -38,-566 -46,-566 -50,-560 Z" fill={om} />
    </>};
    case 'rase': return {avant: <path d="M 45,-572 C 42,-593 25,-604 2,-604 C -26,-604 -45,-587 -45,-561 C -45,-548 -42,-536 -36,-526 L -30,-531 C -33,-540 -33,-550 -29,-558 L -14,-562 C -10,-575 4,-582 18,-582 C 30,-582 39,-578 45,-572 Z" fill={col} opacity={0.92} />};
    case 'meche': return {avant: <>
      <path d="M 52,-560 C 54,-590 34,-612 4,-612 C -30,-613 -52,-592 -52,-562 C -52,-546 -48,-533 -41,-522 L -32,-528 C -36,-540 -35,-550 -31,-558 L -16,-560 C -12,-570 -6,-576 4,-578 C 14,-566 34,-558 52,-560 Z" fill={col} />
      <path d="M 4,-578 C 14,-566 34,-558 52,-560 C 40,-566 28,-574 22,-586 Z" fill={om} />
    </>};
    case 'carre': return {couvreOreille: true,
      arriere: <path d="M 4,-612 C -36,-614 -58,-590 -58,-556 C -58,-530 -57,-508 -50,-490 L -10,-492 L -8,-545 Z" fill={om} />,
      avant: <path d="M 48,-564 C 48,-596 28,-613 2,-613 C -32,-613 -55,-592 -55,-558 C -55,-534 -54,-512 -47,-494 L -22,-497 C -27,-518 -26,-544 -17,-561 C -8,-577 18,-590 48,-564 Z" fill={col} />};
    case 'long': return {couvreOreille: true,
      arriere: <path d="M 4,-612 C -38,-614 -60,-590 -60,-552 C -60,-516 -64,-480 -70,-446 L -8,-450 L -6,-545 Z" fill={om} />,
      avant: <path d="M 48,-562 C 49,-596 28,-613 2,-613 C -32,-613 -57,-592 -57,-556 C -57,-520 -60,-490 -66,-456 L -34,-460 C -28,-492 -27,-540 -17,-561 C -6,-580 20,-590 48,-562 Z" fill={col} />};
    case 'chignon': return {
      arriere: <path d="M -28,-618 C -44,-624 -60,-612 -58,-596 C -56,-582 -40,-578 -30,-586 Z" fill={col} />,
      avant: <>
        <path d="M 46,-570 C 45,-596 27,-609 2,-609 C -28,-609 -50,-589 -50,-560 C -50,-545 -46,-532 -39,-521 L -31,-527 C -35,-538 -35,-549 -31,-557 L -15,-561 C -8,-574 8,-588 46,-570 Z" fill={col} />
        <path d="M -44,-590 C -30,-602 -12,-608 4,-607" stroke={om} strokeWidth={3} fill="none" strokeLinecap="round" />
      </>};
    case 'crepu': return {avant: <path d="M 47,-570 C 54,-584 46,-600 34,-604 C 30,-616 14,-622 2,-616 C -10,-624 -30,-620 -36,-608 C -50,-606 -60,-592 -54,-578 C -60,-566 -56,-548 -46,-542 C -46,-534 -42,-526 -37,-521 L -30,-528 C -34,-540 -33,-550 -29,-558 L -14,-562 C -10,-574 0,-581 12,-582 C 26,-583 38,-578 47,-570 Z" fill={col} />};
    case 'degarni': return {avant: <path d="M -41,-578 C -47,-566 -47,-544 -38,-522 L -30,-528 C -34,-540 -33,-551 -29,-559 L -14,-563 C -18,-574 -30,-582 -41,-578 Z" fill={col} />};
    case 'queue': return {
      arriere: <path d="M -36,-592 C -62,-596 -72,-566 -68,-538 C -66,-520 -60,-506 -52,-498 C -56,-520 -54,-546 -40,-562 Z" fill={om} />,
      avant: <>
        <path d="M 46,-570 C 45,-596 27,-609 2,-609 C -28,-609 -50,-589 -50,-560 C -50,-545 -46,-532 -39,-521 L -31,-527 C -35,-538 -35,-549 -31,-557 L -15,-561 C -8,-574 8,-588 46,-570 Z" fill={col} />
        <circle cx={-44} cy={-580} r={5} fill={K.jaune} opacity={0} />
      </>};
  }
};

const coiffes = (s: Coiffe, col: string, tourne: number): {avant: React.ReactNode; arriere?: React.ReactNode} => {
  const om = ombreDe(col, 0.28);
  switch (s) {
    case 'casque': return {avant: <>
      <path d="M -50,-566 C -52,-600 -26,-622 4,-622 C 32,-622 51,-604 52,-574 Z" fill={col} />
      <path d="M -6,-622 C -4,-606 -2,-588 0,-571 L 12,-572 C 11,-590 9,-606 6,-622 Z" fill={om} opacity={0.55} />
      <path d="M -54,-569 L 53,-577 C 66,-578 74,-571 71,-565 L -54,-558 Z" fill={col} />
      <path d="M -54,-563 L 71,-568 L 71,-565 L -54,-558 Z" fill={om} opacity={0.6} />
    </>};
    case 'casquette': return {avant: <>
      <path d="M -50,-566 C -56,-592 -40,-612 -6,-614 C 26,-616 50,-604 50,-578 Z" fill={col} />
      <path d="M -50,-572 L 50,-580 L 50,-570 L -50,-562 Z" fill={K.encre} />
      <path d="M 28,-577 L 52,-578 C 66,-576 76,-568 74,-562 L 26,-566 Z" fill={K.encre} />
    </>};
    case 'perruque': return {
      arriere: <path d="M 2,-616 C -40,-618 -62,-592 -60,-556 C -58,-530 -66,-506 -72,-486 C -60,-478 -40,-476 -18,-480 L -8,-545 Z" fill={om} />,
      avant: <>
        <path d="M 49,-560 C 52,-596 30,-617 2,-617 C -34,-617 -58,-594 -57,-558 C -56,-530 -62,-508 -68,-488 C -56,-482 -42,-482 -30,-486 C -26,-510 -26,-540 -16,-560 C -6,-578 22,-588 49,-560 Z" fill={col} />
        {[[-48, -560], [-52, -536], [-56, -512], [-34, -596], [-12, -606], [14, -604]].map(([x, y], i) => <path key={i} d={`M ${x - 7},${y} c 2,-7 12,-7 14,0 c -2,6 -12,6 -14,0`} fill="none" stroke={om} strokeWidth={2.6} strokeLinecap="round" />)}
      </>};
    case 'casque-micro': return {avant: <>
      <path d="M -30,-548 C -40,-586 -18,-612 6,-612 C 20,-612 30,-606 36,-598" fill="none" stroke={K.encre} strokeWidth={6} strokeLinecap="round" />
      <rect x={-37 - tourne * 4} y={-562} width={18} height={30} rx={8} fill={col} />
      <path d={`M ${-28 - tourne * 4},-534 C -24,-512 -6,-506 ${10 + tourne * 8},-508`} fill="none" stroke={K.encre} strokeWidth={3.4} strokeLinecap="round" />
      <circle cx={12 + tourne * 8} cy={-508} r={4.6} fill={K.encre} />
    </>};
    case 'bonnet': return {avant: <>
      <path d="M -50,-562 C -54,-600 -28,-620 2,-620 C 30,-620 50,-604 49,-572 Z" fill={col} />
      <path d="M -53,-570 L 51,-579 L 51,-565 L -52,-555 Z" fill={om} />
    </>};
  }
};

const bouche = (x: number, y: number, p: Pose) => {
  const o = Math.max(0, Math.min(1, p.bouche)), O = Math.max(0, Math.min(1, p.boucheO));
  const w = 9.5 * (1 - 0.5 * O) * (1 + 0.12 * Math.max(0, p.sourire));
  const s = p.sourire * 3.4;
  if (o < 0.1 && O < 0.3) return <path d={`M ${x - w},${y - s * 0.6} Q ${x},${y + s} ${x + w},${y - s * 0.6}`} fill="none" stroke={K.encre} strokeWidth={3.1} strokeLinecap="round" />;
  const h = Math.max(2.2, o * 9 + O * 4);
  if (O > 0.55) return <ellipse cx={x} cy={y + 1} rx={w * 0.8} ry={h * 0.85} fill={K.encre} />;
  return <path d={`M ${x - w},${y - s * 0.5} Q ${x},${y - h * 0.3 + s * 0.2} ${x + w},${y - s * 0.5} Q ${x + 1},${y + h * 1.7} ${x - w},${y - s * 0.5} Z`} fill={K.encre} stroke={K.encre} strokeWidth={1.6} strokeLinejoin="round" />;
};

const tete = (f: Fiche) => {
  const peau = PEAUX[f.peau];
  const colCh = f.couleurCheveux || K.encre, omCh = ombreDe(colCh, 0.32);
  const coif = coiffures(f.cheveux, colCh, omCh)!;
  const trait = f.peau === 'brun' ? K.encre : K.encre;
  const arriere = (tourne: number) => <>
    {f.coiffe && coiffes(f.coiffe, f.couleurCoiffe || K.jaune, tourne).arriere}
    {!(f.coiffe === 'perruque') && coif.arriere}
  </>;
  const dos = f.vue === 'dos';
  const avant = (p: Pose) => {
    const t = Math.max(-0.7, Math.min(0.9, p.tourne));
    const dx = t * 9, dy = p.penche * 5;
    const ex = 8 + dx, ex2 = ex + 25 - t * 5, ey = -551 + dy;
    const ouv = (1 - p.paupieres) * (1 + Math.max(0, p.sourcils) * 0.22);
    const by = -566 + dy - p.sourcils * 5.5, fr = p.froncement * 2.6, as = p.sourcilAsym * 4.5;
    const nx = 23 + dx * 1.3;
    const oeil = (x: number, k: number) => ouv < 0.28
      ? <path key={k} d={`M ${x - 4.4},${ey + 1} Q ${x},${ey + 3.2} ${x + 4.4},${ey + 1}`} stroke={trait} strokeWidth={2.6} fill="none" strokeLinecap="round" />
      : <ellipse key={k} cx={x + p.regardX * 2.6} cy={ey + p.regardY * 2.2} rx={3.5} ry={5.3 * ouv} fill={trait} />;
    return <>
      <path d={CRANE} fill={peau.ton} />
      {dos ? <path d="M 45,-542 C 47,-582 24,-610 0,-610 C -30,-610 -50,-590 -50,-558 C -50,-540 -47,-524 -41,-514 C -20,-502 24,-506 44,-528 Z" fill={colCh} /> : <>
        {/* ombre sous les cheveux, côté nuque */}
        <path d="M -43,-561 C -43,-544 -38,-530 -30,-520 C -24,-512 -14,-503 0,-498 C -14,-512 -22,-530 -22,-556 Z" fill={peau.ombre} opacity={0.75} />
        {/* le nez : une ombre en coin, pas un trait */}
        <path d={`M ${nx},${-554 + dy} L ${nx + 9.5},${-533 + dy} C ${nx + 6},${-530 + dy} ${nx},${-530 + dy} ${nx - 2},${-532 + dy} Z`} fill={peau.ombre} />
        {oeil(ex, 0)}{oeil(ex2, 1)}
        <path d={`M ${ex - 7.5},${by - fr - as} L ${ex + 7},${by + fr - as - 1.5}`} stroke={trait} strokeWidth={3.6} strokeLinecap="round" />
        <path d={`M ${ex2 - 6},${by + fr - 1.5 + as * 0.3} L ${ex2 + 6.5},${by - fr + 1 + as * 0.3}`} stroke={trait} strokeWidth={3.6} strokeLinecap="round" />
        {f.barbe && <path d="M -24,-538 C -22,-512 -6,-492 20,-492 C 36,-493 46,-507 47,-527 C 41,-511 31,-505 18,-505 C 4,-505 -8,-515 -14,-540 Z" fill={colCh} />}
        {bouche(19 + dx, -515 + dy, p)}
        {f.lunettes && <g fill="none" stroke={K.encre} strokeWidth={2.6}>
          <rect x={ex - 10} y={ey - 9} width={20} height={17} rx={6} /><rect x={ex2 - 9} y={ey - 9} width={18} height={17} rx={6} />
          <path d={`M ${ex + 10},${ey - 2} L ${ex2 - 9},${ey - 2} M ${ex - 10},${ey - 3} L -24,${ey - 2}`} />
        </g>}
      </>}
      {!dos && (f.coiffe === 'perruque' ? null : coif.avant)}
      {!coif.couvreOreille && f.coiffe !== 'perruque' && <g transform={`translate(${-t * 4} 0)`}>
        <path d="M -22,-557 C -32,-560 -36,-548 -32,-540 C -29,-534 -22,-535 -21,-541 Z" fill={peau.ton} />
        <path d="M -24,-552 C -29,-552 -30,-546 -27,-542" stroke={peau.ombre} strokeWidth={2.4} fill="none" strokeLinecap="round" />
      </g>}
      {f.coiffe && coiffes(f.coiffe, f.couleurCoiffe || K.jaune, t).avant}
    </>;
  };
  return {arriere, avant};
};

// ---------------------------------------------------------------- le buste et les tenues
const torse = (m: Morpho, ourlet = -284) => {
  const nx = -72 * m.c, fx = 58 * m.c, w = m.cw;
  // dos (à gauche) presque droit, taille marquée ; devant (à droite) : le volume de la poitrine, puis le ventre rentre
  return `M -17,-486 C -36,-485 ${nx + 16},-484 ${nx + 2},-471 C ${nx - 8},-461 ${nx - 9},-442 ${nx - 6},-424 C ${nx - 2},-392 ${-55 * w},-362 ${-54 * w},-338 C ${-54 * w},-318 ${-59 * w},-302 ${-62 * w},${ourlet} L ${52 * w},${ourlet} C ${50 * w},-304 ${45 * w},-322 ${47 * w},-344 C ${50 * w},-372 ${fx + 12},-398 ${fx + 9},-426 C ${fx + 8},-446 ${fx + 5},-460 ${fx - 4},-471 C ${fx - 15},-483 32,-485 21,-486 Z`;
};
// bande d'ombre tramée le long du dos (côté gauche) et sous la poitrine
const ombreTorse = (m: Morpho, col: string, ourlet = -284) => {
  const nx = -72 * m.c, w = m.cw;
  return <path d={`M ${nx - 6},-424 C ${nx - 2},-392 ${-55 * w},-362 ${-54 * w},-338 C ${-54 * w},-318 ${-59 * w},-302 ${-62 * w},${ourlet} L ${-14 * w},${ourlet} C ${-22 * w},-322 ${-30 * w},-380 ${nx + 30},-440 Z`} fill={trame(col)} />;
};
const COU = 'M -15,-522 L 17,-522 L 22,-474 L -20,-474 Z';

const hauts = (f: Fiche, m: Morpho): {buste: React.ReactNode; pan?: React.ReactNode; arriere?: React.ReactNode; teteArriere?: React.ReactNode; largeurManche?: number; ourlet?: number} => {
  const peau = PEAUX[f.peau];
  const col = f.couleurHaut, om = ombreDe(col), det = f.couleurDetail || K.papier;
  const w = m.cw, nx = -72 * m.c, fx = 58 * m.c;
  const cou = <path d={COU} fill={peau.ombre} />;
  const badge = f.badge && <g>
    <path d="M 22,-470 L 30,-436" stroke={K.encre} strokeWidth={1.8} />
    <rect x={19} y={-438} width={22} height={28} rx={2} fill={K.papier} transform="rotate(5 30 -424)" />
    <rect x={23} y={-432} width={9} height={9} fill={K.clair} transform="rotate(5 30 -424)" />
    <path d="M 23,-418 L 37,-417" stroke={K.encre} strokeWidth={2} transform="rotate(5 30 -424)" />
  </g>;
  const echarpe = f.echarpe && <g>
    <path d="M -30,-492 C -14,-476 16,-474 34,-490 L 36,-470 C 18,-456 -16,-458 -34,-472 Z" fill={f.echarpe} />
    <path d="M -20,-466 L 2,-462 L -2,-384 L -26,-388 Z" fill={f.echarpe} />
    <path d="M -24,-400 L -3,-396 L -2,-384 L -26,-388 Z" fill={ombreDe(f.echarpe, 0.3)} />
    <path d="M -30,-492 C -14,-476 16,-474 34,-490 L 35,-482 C 16,-466 -14,-468 -31,-484 Z" fill={ombreDe(f.echarpe, 0.22)} />
  </g>;
  const sac = f.sac && {
    arriere: <path d={`M ${nx + 14},-462 C ${nx - 30},-460 ${nx - 40},-420 ${nx - 38},-380 C ${nx - 36},-340 ${nx - 20},-322 ${nx + 16},-322 Z`} fill={f.sac} />,
    sangle: <path d={`M ${nx + 26},-478 C ${nx + 18},-440 ${nx + 20},-400 ${nx + 30},-366 L ${nx + 42},-368 C ${nx + 33},-402 ${nx + 32},-440 ${nx + 40},-480 Z`} fill={ombreDe(f.sac, 0.35)} />,
  };
  switch (f.haut) {
    case 'veste': return {arriere: sac ? sac.arriere : undefined, buste: <>
      {cou}
      <path d={torse(m)} fill={col} />
      {ombreTorse(m, om)}
      <path d="M -13,-486 L 17,-486 L 3,-462 Z" fill={det} />
      <path d="M -19,-488 L 3,-464 L -10,-444 L -32,-476 Z" fill={om} />
      <path d="M 22,-488 L 3,-464 L 15,-446 L 33,-478 Z" fill={om} />
      <path d={`M 3,-464 C 2,-410 0,-340 ${-4 * w},-284`} stroke={om} strokeWidth={3} fill="none" />
      <path d={`M ${-52 * w},-424 l 24,2 l -1,24 l -24,-2 Z`} fill="none" stroke={om} strokeWidth={2.6} strokeLinejoin="round" />
      <path d={`M ${-63 * w},-296 L ${51 * w},-296`} stroke={om} strokeWidth={3} />
      {badge}{sac && sac.sangle}
    </>};
    case 'blazer': return {buste: <>
      {cou}
      <path d={torse(m)} fill={col} />
      {ombreTorse(m, om)}
      <path d={`M -14,-487 L 18,-487 L 14,-284 L -8,-284 Z`} fill={det} />
      {f.cravate && <path d="M -1,-474 L 7,-474 L 9,-400 L 3,-388 L -3,-400 Z" fill={f.cravate} />}
      <path d="M -18,-488 L 3,-470 L -3,-452 L -14,-460 L -10,-446 L -6,-380 L -22,-284 L -40,-284 L -36,-478 Z" fill={col} />
      <path d="M 22,-488 L 4,-470 L 10,-454 L 20,-460 L 17,-446 L 12,-380 L 22,-284 L 40,-284 L 38,-478 Z" fill={col} />
      <path d="M -18,-488 L 3,-470 L -3,-452 L -14,-460 L -10,-446 L -7,-392 L -28,-470 Z" fill={om} />
      <path d="M 22,-488 L 4,-470 L 10,-454 L 20,-460 L 17,-446 L 13,-392 L 31,-472 Z" fill={om} />
      <circle cx={-12 * w} cy={-352} r={3.4} fill={om} />
      {badge}
    </>};
    case 'manteau': return {ourlet: -190,
      pan: <>
        <path d={`M ${-63 * w},-318 L ${51 * w},-318 C ${56 * w},-270 ${60 * w},-230 ${62 * w},-188 L ${-70 * w},-184 C ${-68 * w},-230 ${-66 * w},-270 ${-63 * w},-318 Z`} fill={col} />
        <path d={`M ${-63 * w},-318 C ${-66 * w},-270 ${-68 * w},-230 ${-70 * w},-184 L ${-34 * w},-185 C ${-30 * w},-230 ${-26 * w},-270 ${-20 * w},-318 Z`} fill={trame(om)} />
        <path d={`M ${-2 * w},-318 L ${2 * w},-186`} stroke={om} strokeWidth={3} />
      </>,
      buste: <>
        {cou}
        <path d={torse(m, -300)} fill={col} />
        {ombreTorse(m, om, -300)}
        <path d="M -13,-486 L 17,-486 L 3,-456 Z" fill={det} />
        <path d="M -22,-496 L 2,-462 L -12,-424 L -38,-474 Z" fill={om} />
        <path d="M 25,-496 L 3,-462 L 17,-428 L 38,-476 Z" fill={om} />
        <path d={`M 2,-462 C 1,-410 -1,-350 ${-2 * w},-300`} stroke={om} strokeWidth={3} fill="none" />
        {[-420, -376, -332].map((y) => <circle key={y} cx={12} cy={y} r={3.6} fill={om} />)}
        {echarpe}{badge}
      </>};
    case 'pull': return {buste: <>
      {cou}
      <path d={torse(m)} fill={col} />
      {ombreTorse(m, om)}
      <path d="M -19,-489 C -10,-470 14,-470 23,-489 L 26,-480 C 16,-462 -12,-462 -22,-480 Z" fill={om} />
      <path d="M -12,-487 L 2,-474 L 16,-487 L 8,-492 L -5,-492 Z" fill={det} />
      <path d={`M ${-63 * w},-298 L ${51 * w},-298 L ${51 * w},-284 L ${-63 * w},-284 Z`} fill={om} />
      {echarpe}{badge}
    </>};
    case 'sweat': return {
      arriere: sac ? sac.arriere : undefined,
      teteArriere: <path d="M -46,-508 C -58,-496 -56,-470 -40,-462 L 20,-470 L 16,-500 Z" fill={om} />,
      buste: <>
        {cou}
        <path d={torse(m)} fill={col} />
        {ombreTorse(m, om)}
        <path d="M -30,-492 C -18,-466 20,-464 34,-490 L 38,-478 C 22,-452 -22,-454 -36,-478 Z" fill={om} />
        <path d="M -8,-466 L -10,-420 M 12,-466 L 13,-424" stroke={det} strokeWidth={2.6} strokeLinecap="round" />
        <path d={`M ${-36 * w},-352 L ${28 * w},-352 L ${38 * w},-302 L ${-46 * w},-302 Z`} fill={om} />
        <path d={`M ${-63 * w},-296 L ${51 * w},-296 L ${51 * w},-284 L ${-63 * w},-284 Z`} fill={om} />
        {sac && sac.sangle}{badge}
      </>};
    case 'blouse': return {ourlet: -262, buste: <>
      {cou}
      <path d={torse(m, -262)} fill={col} />
      {ombreTorse(m, om, -262)}
      <path d="M -16,-488 L 3,-446 L 21,-488 L 14,-490 L 3,-462 L -9,-490 Z" fill={det} />
      <path d="M -11,-487 L 3,-456 L 15,-487 Z" fill={peau.ombre} />
      <path d={`M ${14 * w},-430 l 24,-1 l 1,22 l -24,1 Z`} fill="none" stroke={det} strokeWidth={2.6} strokeLinejoin="round" />
      <path d={`M ${-48 * w},-330 l 30,1 l -1,30 l -30,-1 Z`} fill="none" stroke={det} strokeWidth={2.6} strokeLinejoin="round" />
      {badge}
    </>};
    case 'robe': return {largeurManche: 1.5, ourlet: -70,
      pan: <>
        <path d={`M ${-63 * w},-320 L ${51 * w},-320 C ${58 * w},-240 ${64 * w},-150 ${70 * w},-66 L ${-80 * w},-62 C ${-74 * w},-150 ${-68 * w},-240 ${-63 * w},-320 Z`} fill={col} />
        <path d={`M ${-63 * w},-320 C ${-68 * w},-240 ${-74 * w},-150 ${-80 * w},-62 L ${-40 * w},-63 C ${-34 * w},-150 ${-28 * w},-240 ${-22 * w},-320 Z`} fill={trame(om)} />
        <path d={`M ${6 * w},-320 L ${14 * w},-65 M ${30 * w},-320 L ${44 * w},-66`} stroke={om} strokeWidth={3} />
      </>,
      buste: <>
        {cou}
        <path d={torse(m, -300)} fill={col} />
        {ombreTorse(m, om, -300)}
        <path d="M -20,-490 C -10,-478 14,-478 24,-490 L 26,-476 C 14,-468 -10,-468 -22,-476 Z" fill={om} />
        {/* le rabat blanc */}
        <path d="M -9,-482 L 3,-478 L 0,-420 L -14,-418 Z" fill={det} />
        <path d="M 3,-478 L 15,-482 L 20,-418 L 6,-420 Z" fill={det} />
        <path d="M -14,-418 L 0,-420 L 0,-426 L -13,-424 Z M 6,-420 L 20,-418 L 19,-424 L 6,-426 Z" fill={K.papierOmbre} />
        <path d={`M ${fx - 6},-462 C ${fx - 20},-430 ${fx - 28},-380 ${fx - 30},-300`} stroke={om} strokeWidth={3} fill="none" />
      </>};
    case 'uniforme': return {buste: <>
      {cou}
      <path d={torse(m)} fill={col} />
      {ombreTorse(m, om)}
      <path d="M -13,-486 L 17,-486 L 3,-466 Z" fill={det} />
      <path d="M -19,-489 L 3,-466 L -8,-452 L -30,-478 Z" fill={om} />
      <path d="M 22,-489 L 3,-466 L 13,-453 L 32,-479 Z" fill={om} />
      <path d={`M 3,-466 L ${-2 * w},-300`} stroke={om} strokeWidth={3} />
      <path d={`M ${nx + 4},-473 L ${nx + 30},-482 L ${nx + 33},-474 L ${nx + 8},-464 Z`} fill={K.encre} />
      <path d={`M ${fx - 4},-473 L ${fx - 26},-482 L ${fx - 28},-474 L ${fx - 7},-465 Z`} fill={K.encre} />
      <path d={`M ${-50 * w},-432 l 26,1 l -1,26 l -12,5 l -13,-6 Z`} fill={om} />
      <path d={`M ${16 * w},-431 l 24,-1 l 1,25 l -12,6 l -12,-5 Z`} fill={om} />
      <path d={`M ${-63 * w},-304 L ${51 * w},-304 L ${51 * w},-286 L ${-63 * w},-286 Z`} fill={K.encre} />
      <rect x={-8} y={-306} width={20} height={22} rx={2} fill={K.clair} />
    </>};
  }
};

// ---------------------------------------------------------------- l'assemblage des pièces
export const construire = (f: Fiche): Pieces => {
  const m = morpho(f.carrure ?? 1);
  const peau = PEAUX[f.peau];
  const T = tete(f);
  const H = hauts(f, m)!;
  if (f.vue === 'dos') {
    // vue de dos : pas de col ni de boutons, une couture au milieu, l'écharpe fait le tour du cou
    const o = H.ourlet && H.ourlet < -290 ? -300 : H.ourlet === -262 ? -262 : f.haut === 'manteau' || f.haut === 'robe' ? -300 : -284;
    const omH = ombreDe(f.couleurHaut);
    H.buste = <>
      <path d={COU} fill={PEAUX[f.peau].ombre} />
      <path d={torse(m, o)} fill={f.couleurHaut} />
      {ombreTorse(m, omH, o)}
      <path d={`M -2,-484 C -6,-420 -8,-360 -6,${o}`} stroke={omH} strokeWidth={3} fill="none" />
      {f.echarpe && <path d="M -32,-494 C -14,-478 16,-476 36,-492 L 38,-470 C 18,-456 -16,-458 -36,-472 Z" fill={f.echarpe} />}
      {f.sac && <path d="M -46,-462 C -56,-420 -54,-360 -44,-326 L 34,-326 C 42,-360 44,-420 36,-462 Z" fill={f.sac} />}
    </>;
    H.arriere = undefined;
  }
  const col = f.couleurHaut, om = ombreDe(col);
  const colBas = f.couleurBas || K.nuit, omBas = ombreDe(colBas, 0.3);
  const jupe = f.bas === 'jupe';
  const colJambe = jupe ? f.couleurJambes || K.encre : colBas;
  const chauss = f.chaussures || K.encre;
  const courtes = f.manches === 'courtes';
  const lm = H.largeurManche || 1;
  const w = m.cw;
  const X = (c: 'G' | 'D') => (c === 'G' ? m.epG.x : m.epD.x);
  const ton = (c: 'G' | 'D', base: string) => (c === 'G' ? base : ombreDe(base, 0.22));
  const LX = (c: 'G' | 'D') => (c === 'G' ? m.hG.x : m.hD.x);
  const couleursTrame = Array.from(new Set([om, omBas, ombreDe(colJambe, 0.3), peau.ombre, ombreDe(om, 0.3)]));
  const pieces: Pieces = {
    m,
    defs: <>{couleursTrame.map((c) => <Trame key={c} couleur={c} />)}</>,
    teteArriere: <>{T.arriere(0)}{H.teteArriere}</>,
    busteArriere: H.arriere,
    buste: H.buste,
    bassin: jupe ? null : <>
      <path d={`M ${-61 * w},-316 L ${50 * w},-316 L ${48 * w},-262 L -4,-254 L ${-57 * w},-262 Z`} fill={colBas} />
    </>,
    pan: jupe ? <>
      <path d={`M ${-61 * w},-318 L ${50 * w},-318 C ${54 * w},-270 ${58 * w},-220 ${60 * w},-172 L ${-70 * w},-168 C ${-68 * w},-220 ${-64 * w},-270 ${-61 * w},-318 Z`} fill={colBas} />
      <path d={`M ${-61 * w},-318 C ${-64 * w},-270 ${-68 * w},-220 ${-70 * w},-168 L ${-36 * w},-169 C ${-32 * w},-220 ${-28 * w},-270 ${-24 * w},-318 Z`} fill={trame(omBas)} />
      {H.pan}
    </> : H.pan,
    tete: (p) => T.avant(p),
    bras: (c) => {
      const x = X(c), t = ton(c, col);
      return <>
        {c === 'G' && <path transform="translate(6 3)" d={`M ${x - 20},-456 C ${x - 21},-483 ${x + 21},-483 ${x + 20},-456 L ${x + 15 * lm},-354 C ${x + 15 * lm},-337 ${x - 15 * lm},-337 ${x - 15 * lm},-354 Z`} fill={ombreDe(col, 0.42)} />}
        <path d={`M ${x - 20},-456 C ${x - 21},-483 ${x + 21},-483 ${x + 20},-456 L ${x + 15 * lm},-354 C ${x + 15 * lm},-337 ${x - 15 * lm},-337 ${x - 15 * lm},-354 Z`} fill={t} />
        {c === 'G' && <path d={`M ${x - 20},-456 C ${x - 20},-470 ${x - 14},-478 ${x - 4},-480 C ${x - 10},-440 ${x - 8},-390 ${x - 2},-340 C ${x - 10},-340 ${x - 15 * lm},-346 ${x - 15 * lm},-354 Z`} fill={trame(om)} />}
      </>;
    },
    avantBras: (c) => {
      const x = X(c), t = ton(c, courtes ? peau.ton : col);
      const lw = courtes ? 1 : lm;
      return <>
        {c === 'G' && <path transform="translate(5 2)" d={`M ${x - 15 * lw},-358 C ${x - 15 * lw},-375 ${x + 15 * lw},-375 ${x + 15 * lw},-358 L ${x + 11.5 * (lw > 1 ? 1.9 : 1)},-270 L ${x - 11.5 * (lw > 1 ? 1.9 : 1)},-270 Z`} fill={ombreDe(courtes ? peau.ombre : col, 0.42)} />}
        <path d={`M ${x - 15 * lw},-358 C ${x - 15 * lw},-375 ${x + 15 * lw},-375 ${x + 15 * lw},-358 L ${x + 11.5 * (lw > 1 ? 1.9 : 1)},-270 L ${x - 11.5 * (lw > 1 ? 1.9 : 1)},-270 Z`} fill={t} />
        {!courtes && <path d={`M ${x - 12 * (lw > 1 ? 1.9 : 1)},-281 L ${x + 12 * (lw > 1 ? 1.9 : 1)},-281 L ${x + 11.5 * (lw > 1 ? 1.9 : 1)},-268 L ${x - 11.5 * (lw > 1 ? 1.9 : 1)},-268 Z`} fill={ombreDe(t, 0.3)} />}
      </>;
    },
    main: (c, forme: FormeMain) => {
      const x = X(c), t = c === 'G' ? peau.ton : melange(peau.ton, peau.ombre, 0.7);
      const o = peau.ombre;
      if (forme === 'index') return <>
        <path d={`M ${x - 2},-252 L ${x + 7},-252 L ${x + 6.5},-222 C ${x + 6},-217 ${x - 1},-217 ${x - 1.5},-222 Z`} fill={t} />
        <path d={`M ${x - 11},-271 C ${x - 14},-260 ${x - 14},-249 ${x - 9},-243 C ${x - 4},-239 ${x + 6},-240 ${x + 10},-245 C ${x + 13},-252 ${x + 12},-262 ${x + 11},-271 Z`} fill={t} />
        <path d={`M ${x + 8},-266 C ${x + 16},-262 ${x + 17},-252 ${x + 12},-247 L ${x + 8},-252 Z`} fill={t} />
        <path d={`M ${x - 9},-247 L ${x - 3},-246 M ${x - 9},-253 L ${x - 4},-252`} stroke={o} strokeWidth={2} strokeLinecap="round" />
      </>;
      if (forme === 'prise') return <>
        <path d={`M ${x - 11},-271 C ${x - 15},-260 ${x - 15},-246 ${x - 9},-239 C ${x - 3},-234 ${x + 7},-235 ${x + 11},-242 C ${x + 14},-250 ${x + 12},-262 ${x + 11},-271 Z`} fill={t} />
        <path d={`M ${x - 10},-252 L ${x + 9},-251 M ${x - 9},-245 L ${x + 8},-244`} stroke={o} strokeWidth={2} strokeLinecap="round" />
        <path d={`M ${x + 7},-266 C ${x + 16},-263 ${x + 18},-254 ${x + 13},-249 L ${x + 8},-254 Z`} fill={t} />
      </>;
      return <>
        <path d={`M ${x - 11},-271 C ${x - 15},-256 ${x - 14},-240 ${x - 8},-232 C ${x - 2},-225 ${x + 8},-227 ${x + 11},-237 C ${x + 13},-246 ${x + 12},-259 ${x + 11},-271 Z`} fill={t} />
        <path d={`M ${x + 8},-266 C ${x + 18},-263 ${x + 21},-251 ${x + 15},-243 C ${x + 12},-240 ${x + 8},-244 ${x + 9},-251 Z`} fill={t} />
        <path d={`M ${x + 9},-251 C ${x + 8},-246 ${x + 9},-243 ${x + 11},-241`} stroke={o} strokeWidth={2} fill="none" strokeLinecap="round" />
      </>;
    },
    cuisse: (c) => {
      const x = LX(c), t = ton(c, colJambe);
      return <>
        <path d={`M ${x - 27},-290 C ${x - 27},-306 ${x + 25},-306 ${x + 25},-290 L ${x + 19},-150 C ${x + 19},-133 ${x - 19},-133 ${x - 19},-150 Z`} fill={t} />
        {c === 'D' && <path d={`M ${x - 27},-290 L ${x + 25},-290 L ${x + 19},-150 L ${x - 19},-150 Z`} fill={trame(ombreDe(colJambe, 0.3))} opacity={0.8} />}
      </>;
    },
    jambe: (c) => {
      const x = LX(c), t = ton(c, colJambe);
      return <>
        <path d={`M ${x - 19},-154 C ${x - 19},-171 ${x + 19},-171 ${x + 19},-154 L ${x + 15},-26 L ${x - 15},-26 Z`} fill={t} />
        {c === 'D' && <path d={`M ${x - 19},-154 L ${x + 19},-154 L ${x + 15},-26 L ${x - 15},-26 Z`} fill={trame(ombreDe(colJambe, 0.3))} opacity={0.8} />}
      </>;
    },
    pied: (c) => {
      const x = LX(c), t = ton(c, chauss);
      return <>
        <path d={`M ${x - 15},-32 L ${x + 14},-32 C ${x + 16},-20 ${x + 36},-17 ${x + 42},-7 C ${x + 44},-2 ${x + 42},2 ${x + 38},2 L ${x - 14},2 C ${x - 19},2 ${x - 18},-14 ${x - 15},-32 Z`} fill={t} />
        <path d={`M ${x - 17},-3 L ${x + 43},-3 C ${x + 43},0 ${x + 41},2 ${x + 38},2 L ${x - 14},2 C ${x - 16},2 ${x - 17},0 ${x - 17},-3 Z`} fill={lum(chauss) < 0.3 ? K.clair : K.encre} />
      </>;
    },
  };
  return pieces;
};
