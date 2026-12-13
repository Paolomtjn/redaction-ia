import React from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {E, prog} from '../lib/anim';
import {useTheme} from './base';
import {ZONE} from '../theme';

export type MotT = {mot: string; debut: number; fin: number};
type Page = {lignes: MotT[][]; debut: number; fin: number};

// Découpe : 1 à 2 lignes, 3 à 7 mots par ligne. On coupe d'abord aux fins de phrase et aux virgules,
// puis on équilibre les deux lignes (jamais un mot isolé, jamais « de / questions »).
const len = (ws: MotT[]) => ws.map((w) => w.mot).join(' ').length;
const PETITS = /^(de|du|des|à|au|aux|la|le|les|l'|d'|un|une|et|en|par|pour|sur|ce|ces|sa|son|ses|qui|que|ne|n'|a)$/i;
const deuxLignes = (ws: MotT[], maxCar: number): MotT[][] => {
  if ((len(ws) <= maxCar + 3 && ws.length <= 7) || ws.length < 4) return [ws];
  let best = 1, score = 1e9;
  for (let i = 2; i <= ws.length - 2; i++) {
    const a = len(ws.slice(0, i)), b = len(ws.slice(i));
    let sc = Math.abs(a - b) + (Math.max(a, b) > maxCar + 4 ? 40 : 0);
    if (/[,;:]$/.test(ws[i - 1].mot)) sc -= 10;
    if (PETITS.test(ws[i - 1].mot)) sc += 25; // ne pas finir une ligne sur un petit mot
    if (sc < score) { score = sc; best = i; }
  }
  return [ws.slice(0, best), ws.slice(best)];
};
export const paginer = (brut: MotT[], maxCar = 24): Page[] => {
  // guillemet ouvrant collé au mot précédent (« part.« ») : on le rattache au mot suivant
  const mots = brut.map((m) => ({...m}));
  for (let i = 0; i < mots.length - 1; i++) {
    const k = mots[i].mot.match(/\s*«\s*$/);
    if (k && mots[i].mot.length > k[0].length) { mots[i].mot = mots[i].mot.slice(0, -k[0].length); mots[i + 1].mot = '«\u00a0' + mots[i + 1].mot; }
    else if (mots[i].mot.trim() === '«') { mots[i + 1].mot = '«\u00a0' + mots[i + 1].mot; mots.splice(i, 1); }
  }
  // 1. groupes de sens
  const groupes: MotT[][] = [];
  let g: MotT[] = [];
  mots.forEach((m, i) => {
    g.push(m);
    const pause = i + 1 < mots.length && mots[i + 1].debut - m.fin > 0.3;
    if (/[.!?:;,»]$/.test(m.mot) || pause) { groupes.push(g); g = []; }
  });
  if (g.length) groupes.push(g);
  // 2. pages : on réunit les petits groupes, on coupe les trop longs
  const pages: MotT[][] = [];
  let cur: MotT[] = [];
  const max = maxCar * 2;
  for (const gr of groupes) {
    if (len(gr) > max || gr.length > 12) {
      if (cur.length) { pages.push(cur); cur = []; }
      const couper = (ws: MotT[]) => {
        if (len(ws) <= max && ws.length <= 11) { pages.push(ws); return; }
        const [a, b] = deuxLignes(ws, Math.ceil(len(ws) / 2));
        if (!b) { pages.push(a); return; }
        couper(a); couper(b);
      };
      couper(gr);
      continue;
    }
    const finPhrase = cur.length && /[.!?]$/.test(cur[cur.length - 1].mot);
    const silence = cur.length && gr[0].debut - cur[cur.length - 1].fin > 0.43; // jamais deux scènes (ou deux phrases séparées par un vrai silence) sur la même page
    if (cur.length && (silence || len(cur) + len(gr) + 1 > max || cur.length + gr.length > 11 || (finPhrase && len(cur) + len(gr) > 30))) { pages.push(cur); cur = []; }
    cur = cur.concat(gr);
  }
  if (cur.length) pages.push(cur);
  // 3. pas de page d'un ou deux mots : on la colle à sa voisine
  for (let i = pages.length - 1; i > 0; i--) if (pages[i].length <= 2 && len(pages[i - 1]) + len(pages[i]) <= max + 6) { pages[i - 1] = pages[i - 1].concat(pages[i]); pages.splice(i, 1); }
  return pages.map((ws) => ({lignes: deuxLignes(ws, maxCar), debut: ws[0].debut, fin: ws[ws.length - 1].fin}));
};

const norm = (s: string) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]/g, '');

export const SousTitres: React.FC<{mots: MotT[]; motsCles?: string[]; masque?: [number, number][]}> = ({mots, motsCles = [], masque = []}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = f / fps;
  const pages = React.useMemo(() => paginer(mots), [mots]);
  const cles = new Set(motsCles.map(norm));
  const pi = pages.findIndex((p, i) => s >= p.debut - 0.08 && s < (pages[i + 1]?.debut ?? p.fin + 0.6) - 0.08);
  if (pi < 0) return null;
  if (masque.some(([a, b]) => s >= a && s < b)) return null;
  const page = pages[pi];
  // un seul mot actif : le dernier mot commencé (et pas encore loin derrière nous)
  const tousMots = page.lignes.flat();
  const actifMot = [...tousMots].reverse().find((m) => s >= m.debut - 0.04 && s < m.fin + 0.3);
  const entree = prog(f, page.debut * fps - 3, 6, E.sortie);
  return (
    <div style={{position: 'absolute', left: ZONE.gauche + 10, right: ZONE.droite, bottom: ZONE.sousTitresBas, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 4, isolation: 'isolate',
      transform: `translateY(${(1 - entree) * 18}px)`, opacity: entree}}>
      {/* ombre portée diffuse (pas une boîte) : garde la lisibilité sur un document clair */}
      <div style={{position: 'absolute', left: '-6%', right: '-6%', top: '-30%', bottom: '-30%', zIndex: -1, background: 'radial-gradient(ellipse 60% 55% at 50% 50%, rgba(6,14,28,0.78) 0%, rgba(6,14,28,0.5) 45%, rgba(6,14,28,0) 100%)', filter: 'blur(6px)'}} />
      {page.lignes.map((l, li) => (
        <div key={li} style={{display: 'flex', gap: '0 14px', flexWrap: 'wrap', justifyContent: 'center', fontFamily: t.texte, fontWeight: 600, fontSize: 56, lineHeight: 1.22, letterSpacing: '-0.01em'}}>
          {l.map((m, i) => {
            const actif = m === actifMot;
            const dit = s >= m.debut - 0.05;
            const cle = cles.has(norm(m.mot));
            // trait de feutre sous le mot actif : il se trace pendant que le mot est dit
            const trace = actif ? Math.min(1, Math.max(0.15, (s - m.debut + 0.05) / Math.max(0.12, m.fin - m.debut))) : 0;
            return (
              <span key={i} style={{position: 'relative', zIndex: 0, color: cle ? t.accent : '#F2F1EC', opacity: dit ? 1 : 0.55,
                textShadow: '0 2px 10px rgba(5,12,24,0.85), 0 1px 2px rgba(5,12,24,0.9)'}}>
                {actif && <svg viewBox="0 0 100 10" preserveAspectRatio="none" style={{position: 'absolute', left: '-3%', bottom: -4, width: '106%', height: 12, zIndex: -1, overflow: 'visible'}}>
                  <path d="M2 6 C 25 4.2, 60 7.4, 98 5" stroke={cle ? '#FF5B3A' : t.accent} strokeWidth={5} strokeLinecap="round" fill="none" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - trace} />
                </svg>}
                {m.mot}
              </span>
            );
          })}
        </div>
      ))}
    </div>
  );
};
