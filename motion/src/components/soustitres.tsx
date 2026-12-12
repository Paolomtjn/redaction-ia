import React from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {E, prog} from '../lib/anim';
import {useTheme} from './base';
import {ZONE} from '../theme';

export type MotT = {mot: string; debut: number; fin: number};
type Page = {lignes: MotT[][]; debut: number; fin: number};

// Découpe : 1 à 2 lignes, 3 à 7 mots par ligne, coupe sur la ponctuation, jamais un mot isolé
export const paginer = (mots: MotT[], maxCar = 26): Page[] => {
  const pages: Page[] = [];
  let lignes: MotT[][] = [], ligne: MotT[] = [];
  const fermerPage = () => {
    if (ligne.length) lignes.push(ligne);
    if (lignes.length) pages.push({lignes, debut: lignes[0][0].debut, fin: lignes[lignes.length - 1].slice(-1)[0].fin});
    lignes = []; ligne = [];
  };
  mots.forEach((m, i) => {
    const long = ligne.map((x) => x.mot).join(' ').length + m.mot.length + 1;
    if (ligne.length >= 3 && (long > maxCar || ligne.length >= 7)) {
      lignes.push(ligne); ligne = [];
      if (lignes.length >= 2) { const l = lignes; lignes = []; pages.push({lignes: l, debut: l[0][0].debut, fin: l[1].slice(-1)[0].fin}); }
    }
    ligne.push(m);
    const fort = /[.!?»:]$/.test(m.mot);
    const reste = mots.length - i - 1;
    const pause = i + 1 < mots.length && mots[i + 1].debut - m.fin > 0.35;
    if ((fort || pause) && ligne.length >= 2 && reste !== 1) fermerPage();
  });
  fermerPage();
  // fusion des pages d'un seul mot avec la précédente
  for (let i = pages.length - 1; i > 0; i--) {
    const n = pages[i].lignes.flat().length;
    if (n === 1) { const p = pages[i - 1]; p.lignes[p.lignes.length - 1].push(...pages[i].lignes[0]); p.fin = pages[i].fin; pages.splice(i, 1); }
  }
  return pages;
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
  const entree = prog(f, page.debut * fps - 3, 6, E.sortie);
  return (
    <div style={{position: 'absolute', left: ZONE.gauche + 10, right: ZONE.droite, bottom: ZONE.sousTitresBas, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 4,
      transform: `translateY(${(1 - entree) * 18}px)`, opacity: entree}}>
      {page.lignes.map((l, li) => (
        <div key={li} style={{display: 'flex', gap: '0 14px', flexWrap: 'wrap', justifyContent: 'center', fontFamily: t.texte, fontWeight: 700, fontSize: 54, lineHeight: 1.18, letterSpacing: '-0.005em'}}>
          {l.map((m, i) => {
            const actif = s >= m.debut - 0.05 && s < m.fin + 0.05;
            const dit = s >= m.debut - 0.05;
            const cle = cles.has(norm(m.mot));
            return (
              <span key={i} style={{position: 'relative', zIndex: 0, padding: '2px 8px', color: actif ? t.encre : cle ? t.accent : t.texteFond === '#0B0B0C' ? '#0B0B0C' : '#FFFFFF', opacity: dit ? 1 : 0.62,
                textShadow: actif ? 'none' : '0 2px 14px rgba(0,0,0,0.55), 0 1px 2px rgba(0,0,0,0.6)'}}>
                {actif && <span style={{position: 'absolute', inset: '4px 0 2px', background: cle ? t.accent : t.papier, borderRadius: 6, zIndex: -1, transform: 'rotate(-1deg)'}} />}
                {m.mot}
              </span>
            );
          })}
        </div>
      ))}
    </div>
  );
};
