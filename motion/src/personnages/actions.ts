// Les actions prêtes à l'emploi : chacune renvoie une pose (partielle) selon le nombre d'images écoulées depuis son début.
// On les enchaîne dans le « jeu » d'un personnage : jeu={[{a: 0, action: marche()}, {a: 60, action: pointe(800, 700)}]}.
import {Action, Ctx, Pose, flotte, doux} from './squelette';
import {rnd} from '../lib/anim';

type Mot = {mot: string; debut: number; fin: number};
const TAU = Math.PI * 2;
const borne = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));

// Debout, détendu. variante : 0 bras le long du corps, 1 mains jointes devant, 2 une main sur la hanche
export const repos = (variante = 0): Action => () =>
  variante === 1 ? {ikG: 1, ikGx: 6, ikGy: -300, ikD: 1, ikDx: 14, ikDy: -296, devantD: true}
  : variante === 2 ? {ikG: 1, ikGx: -52, ikGy: -318, formeG: 'prise'}
  : {};

// Cycle de marche. cycle = nombre d'images pour deux pas ; amplitude = ouverture des cuisses en degrés.
// Le déplacement est donné par la scène (prop x) : voir trajetMarche() pour une vitesse sans patinage.
export const marche = ({cycle = 22, amplitude = 21, phase = 0}: {cycle?: number; amplitude?: number; phase?: number} = {}): Action => (f) => {
  const ph = (f / cycle) * TAU + phase, s = Math.sin(ph), c = Math.cos(ph);
  const flexG = 6 + 46 * Math.pow(Math.max(0, c), 1.3), flexD = 6 + 46 * Math.pow(Math.max(0, -c), 1.3);
  const cuG = amplitude * s + 4, cuD = -amplitude * s + 4;
  return {
    py: Math.abs(s) * 8 - 5,
    cuisseG: cuG, jambeG: flexG, piedG: (cuG - flexG) * 0.7 - Math.max(0, -s) * 10,
    cuisseD: cuD, jambeD: flexD, piedD: (cuD - flexD) * 0.7 - Math.max(0, s) * 10,
    brasG: -amplitude * 0.95 * s - 2, avantBrasG: 16 + 12 * Math.max(0, -s),
    brasD: amplitude * 0.95 * s + 2, avantBrasD: 16 + 12 * Math.max(0, s),
    buste: 3.5 + 1.3 * Math.cos(2 * ph), bassin: 0.8 * s, tete: -2 - 1.2 * Math.cos(2 * ph - 0.6), epaules: 1.5 * Math.cos(2 * ph),
  };
};
// Vitesse (pixels d'écran par image) à laquelle les pieds ne patinent pas, pour une échelle donnée
export const vitesseMarche = (echelle: number, cycle = 22, amplitude = 21) => (2 * 268 * Math.sin((amplitude * Math.PI) / 180) * echelle) / (cycle / 2);
// Trajet : renvoie la position x à l'image f et l'image d'arrivée
export const trajetMarche = (de: number, a: number, debut: number, echelle: number, cycle = 22, amplitude = 21) => {
  const v = vitesseMarche(echelle, cycle, amplitude), duree = Math.abs(a - de) / v;
  return {fin: Math.round(debut + duree), x: (f: number) => de + (a - de) * borne((f - debut) / duree, 0, 1)};
};

const versLocal = (x: number, y: number, ctx: Ctx) => ({x: (x - ctx.x) / (ctx.echelle * (ctx.miroir ? -1 : 1)), y: (y - ctx.y) / ctx.echelle});

// Pointe un point de l'écran (coordonnées 1080×1920) : le bras se tend, l'index vise, la tête et le regard suivent.
export const pointe = (x: number, y: number, {bras = 'D', insiste = true}: {bras?: 'G' | 'D'; insiste?: boolean} = {}): Action => (f, ctx) => {
  const t = versLocal(x, y, ctx), ep = bras === 'G' ? ctx.m.epG : ctx.m.epD;
  const dx = t.x - ep.x, dy = t.y - ep.y, d = Math.hypot(dx, dy) || 1;
  // bras presque tendu ; un petit « coup » vers la cible qui revient (on insiste), puis un flottement léger
  const coup = insiste ? Math.max(0, Math.sin(((f - 16) / 9) * Math.PI)) * (f > 16 && f < 25 ? 1 : 0) + Math.max(0, Math.sin(((f - 52) / 9) * Math.PI)) * (f > 52 && f < 61 ? 0.7 : 0) : 0;
  const portee = Math.min(d, (ctx.m.L1 + ctx.m.L2 + ctx.m.LM) * (0.93 + 0.06 * coup));
  const tx = ep.x + (dx / d) * portee + flotte(f, ctx.graine + 20, 70) * 3, ty = ep.y + (dy / d) * portee + flotte(f, ctx.graine + 21, 90) * 3;
  const elev = Math.atan2(-dy, Math.abs(dx)); // > 0 : la cible est plus haut que l'épaule
  const avant = dx >= 0;
  const p: Partial<Pose> = {
    tourne: avant ? 0.7 : -0.6, regardX: avant ? 0.8 : -0.8, regardY: -elev * 0.9, tete: -elev * 9 + coup * 2, penche: -elev * 0.6,
    buste: (avant ? 3 : -3) + coup * 2.5, sourcils: 0.25, bassin: avant ? 1 : -1,
  };
  if (bras === 'G') Object.assign(p, {ikG: 1, ikGx: tx, ikGy: ty, formeG: 'index', mainG: 0});
  else Object.assign(p, {ikD: 1, ikDx: tx, ikDy: ty, formeD: 'index', mainD: 0, devantD: !avant});
  return p;
};

// Tourne la tête vers un point de l'écran (sans le bras)
export const regarde = (x: number, y: number): Action => (f, ctx) => {
  const t = versLocal(x, y, ctx), dx = t.x - 10, dy = t.y + 550;
  const elev = Math.atan2(-dy, Math.abs(dx));
  return {tourne: dx >= 0 ? 0.65 : -0.6, regardX: dx >= 0 ? 0.8 : -0.8, regardY: -elev * 0.9, tete: -elev * 12, penche: -elev * 0.7};
};

// Surprise : recul, sourcils hauts, bouche en « o », mains qui s'écartent. À lancer avec courbe: rebond.
export const surprise = (): Action => (f) => {
  const saut = Math.exp(-f / 5) * Math.sin(Math.min(f, 9) / 9 * Math.PI);
  return {
    py: -18 * saut, bassin: -5, buste: -8, tete: -6, epaules: 8,
    sourcils: 1, boucheO: 1, bouche: 0.55, sourire: 0,
    brasG: 8, avantBrasG: 122, mainG: 12, brasD: 44, avantBrasD: 104, mainD: 10, formeG: 'moufle', formeD: 'moufle',
    cuisseG: -5, cuisseD: 7,
  };
};

// Doute : tête penchée, un sourcil levé, main au menton, l'autre bras replié.
export const doute = (): Action => (f, ctx) => ({
  tete: -7 + flotte(f, ctx.graine + 30, 80) * 2.5, tourne: -0.15, penche: 0.2,
  sourcilAsym: 1, froncement: 0.5, sourire: -0.55, regardX: 0.5, regardY: -0.7 + flotte(f, ctx.graine + 31, 50) * 0.3,
  ikG: 1, ikGx: 26, ikGy: -482 + flotte(f, ctx.graine + 32, 60) * 2, mainG: 24, formeG: 'index',
  ikD: 1, ikDx: -24, ikDy: -368, devantD: true, mainD: 30,
  buste: -2.5, bassin: -1,
});

// Se penche pour regarder en bas (le niveau de l'eau, un écran posé)
export const sePenche = (angle = 22): Action => (f, ctx) => {
  const b = angle + flotte(f, ctx.graine + 40, 90) * 1.5;
  return {buste: b, tete: 10, penche: 1, regardY: 1, tourne: 0.2, brasG: b * 0.85, brasD: b * 0.85 + 6, avantBrasG: 8, avantBrasD: 10, bassin: -3, sourcils: -0.2, froncement: 0.4, sourire: -0.3, cuisseG: 4, cuisseD: -2};
};

// Tape au clavier (ou écrit) : mains devant, frappes irrégulières, regard vers le bas.
export const tape = ({x = 84, y = -318}: {x?: number; y?: number} = {}): Action => (f, ctx) => {
  const frappe = (g: number) => { const k = Math.floor(f / 3), on = rnd(k * 1.37 + g) > 0.45; return on ? Math.sin(((f % 3) / 3) * Math.PI) : 0; };
  const pause = rnd(Math.floor(f / 46) + ctx.graine) > 0.78 ? 0 : 1; // de temps en temps, les mains s'arrêtent
  return {
    ikG: 1, ikGx: x - 26, ikGy: y - frappe(1) * 5 * pause, ikD: 1, ikDx: x + 22, ikDy: y - 4 - frappe(9) * 5 * pause, devantD: false,
    mainG: 55, mainD: 55, formeG: 'moufle', formeD: 'moufle',
    buste: 5, tete: 7, penche: 0.7, regardY: 0.7, tourne: 0.25, regardX: flotte(f, ctx.graine + 50, 40) * 0.4,
  };
};
export const ecrit = tape;

// Brandit une pancarte à deux mains (prop objet du personnage) : elle monte, puis s'agite.
export const brandit = ({hauteur = -562, x = 54, agite = 1}: {hauteur?: number; x?: number; agite?: number} = {}): Action => (f, ctx) => {
  const a = Math.sin((f / 19) * TAU + rnd(ctx.graine) * 6) * agite, b = Math.sin((f / 31) * TAU + 1.3) * agite;
  return {
    prise: 1, devantD: true, objX: x + b * 5, objY: hauteur - Math.abs(a) * 12, objRot: a * 5 + b * 2.5,
    formeG: 'prise', formeD: 'prise', buste: -2 + a * 1.2, tete: -4, sourcils: -0.1, froncement: 0.5, sourire: -0.2,
    bouche: agite > 0.5 ? 0.35 + 0.3 * Math.max(0, Math.sin((f / 14) * TAU)) : 0, regardY: -0.3, py: -Math.abs(a) * 3,
  };
};
// Tient la pancarte baissée, contre soi
export const portePancarte = ({hauteur = -322, x = 86}: {hauteur?: number; x?: number} = {}): Action => (f, ctx) => ({
  prise: 1, devantD: true, objX: x, objY: hauteur + flotte(f, ctx.graine + 60, 80) * 2, objRot: 21 + flotte(f, ctx.graine + 61, 110) * 1.5, formeG: 'prise', formeD: 'prise', tourne: 0.1,
});

// Regarde un téléphone ou une tablette tenu dans la main G (prop tientG) ; le pouce fait défiler de temps en temps.
export const telephone = ({x = 52, y = -388}: {x?: number; y?: number} = {}): Action => (f, ctx) => {
  const defile = Math.max(0, Math.sin(((f % 50) / 12) * Math.PI)) * (f % 50 < 12 ? 1 : 0);
  return {
    ikG: 1, ikGx: x, ikGy: y + flotte(f, ctx.graine + 70, 70) * 2, mainG: 58 + defile * 5, formeG: 'prise',
    tete: 11, penche: 0.9, regardY: 0.85, regardX: 0.2 + flotte(f, ctx.graine + 71, 36) * 0.25, tourne: 0.2, buste: 3,
    brasD: 6, avantBrasD: 12,
  };
};
export const consulte = telephone;

// Hoche la tête (oui). n = nombre de hochements.
export const hoche = (n = 3): Action => (f) => {
  const d = n * 11, k = f < d ? Math.sin((f / 11) * TAU - 1.2) * (1 - (f / d) * 0.5) : 0;
  return {tete: 4 + k * 7, penche: 0.2 + k * 0.5, sourire: 0.5, paupieres: k > 0.7 ? 0.5 : 0, sourcils: 0.2};
};

// Non de la tête
export const refuse = (n = 3): Action => (f) => {
  const d = n * 12, k = f < d ? Math.sin((f / 12) * TAU) * (1 - (f / d) * 0.4) : 0;
  return {tourne: k * 0.55, tete: -1, froncement: 0.5, sourire: -0.4, regardX: k * 0.3};
};

// Parle : la bouche suit les mots (voyelles ouvertes, m/b/p fermés, silence = bouche close) ; petits gestes sur les mots longs.
const sansAccent = (s: string) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z]/g, '');
const VOY: Record<string, [number, number]> = {a: [1, 0], e: [0.55, 0], i: [0.32, 0], y: [0.32, 0], o: [0.75, 0.85], u: [0.42, 0.9]};
const forme = (mot: string, p: number): [number, number] => {
  const m = sansAccent(mot);
  if (!m.length) return [0, 0];
  const ch = m[Math.min(m.length - 1, Math.floor(p * m.length))];
  if (VOY[ch]) return VOY[ch];
  if ('mbp'.includes(ch)) return [0, 0];
  if ('fv'.includes(ch)) return [0.12, 0];
  return [0.24, 0];
};
export const boucheAuTemps = (mots: Mot[], t: number): [number, number] => {
  for (const m of mots) if (t >= m.debut && t < m.fin) return forme(m.mot, (t - m.debut) / Math.max(0.05, m.fin - m.debut));
  return [0, 0];
};
// mots : temps en secondes depuis le début de la scène. decalage : secondes à ajouter (si le personnage n'est pas calé sur la scène).
export const parle = (mots: Mot[], {decalage = 0, gestes = true}: {decalage?: number; gestes?: boolean} = {}): Action => (f, ctx) => {
  const t = ctx.fScene / ctx.fps - decalage;
  // lissage : moyenne de trois instants (la bouche ne claque pas d'une forme à l'autre)
  const a = boucheAuTemps(mots, t), b = boucheAuTemps(mots, t - 0.035), c = boucheAuTemps(mots, t + 0.035);
  const ouv = (a[0] * 2 + b[0] + c[0]) / 4, rond = (a[1] * 2 + b[1] + c[1]) / 4;
  // geste : sur les mots accentués (longs, ou premiers d'une phrase), l'avant-bras G se lève puis retombe
  let geste = 0, hausse = 0;
  if (gestes) mots.forEach((m, i) => {
    const fort = sansAccent(m.mot).length >= 7 || i === 0 || /[.!?:]$/.test(mots[i - 1]?.mot || '');
    if (!fort) return;
    const d = t - m.debut + 0.1;
    if (d > 0 && d < 0.9) { const k = Math.sin(Math.min(1, d / 0.9) * Math.PI) * (d < 0.25 ? doux(d / 0.25) : 1); geste = Math.max(geste, k); hausse = Math.max(hausse, d < 0.4 ? Math.sin((d / 0.4) * Math.PI) : 0); }
  });
  const enParole = mots.some((m) => t >= m.debut - 0.15 && t < m.fin + 0.15) ? 1 : 0;
  return {
    bouche: ouv, boucheO: rond, sourire: 0.1,
    brasG: -3 + geste * 16, avantBrasG: 6 + geste * 78, mainG: geste * -18, formeG: 'moufle',
    avantBrasD: 8 + geste * 14,
    sourcils: hausse * 0.6, tete: -hausse * 3 + enParole * Math.sin(f / 7) * 1.2, tourne: 0.1 * enParole, buste: geste * 1.5,
  };
};
