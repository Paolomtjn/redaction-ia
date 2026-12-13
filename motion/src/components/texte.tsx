import React from 'react';
import {useCurrentFrame} from 'remotion';
import {E, prog, rnd} from '../lib/anim';
import {useTheme} from './base';
import {cheminSurligneur} from './main';
import {encre, reperage} from './matiere';

// Surligneur étiré sur un mot (s'adapte à la taille du mot)
export const SurligneurBloc: React.FC<{debut: number; duree?: number; seed?: number; couleur?: string}> = ({debut, duree = 12, seed = 4, couleur}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const p = prog(f, debut, duree, E.feutre);
  const W = 400, H = 100, id = 'sb' + seed + debut;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" style={{position: 'absolute', left: '-5%', right: '-5%', top: '-16%', bottom: '-6%', width: '110%', height: '122%', zIndex: -1, overflow: 'visible', mixBlendMode: t.surligneurMelange as any}}>
      <defs><clipPath id={id}><rect x={-40} y={-40} width={(W + 80) * p} height={H + 80} /></clipPath></defs>
      <path clipPath={`url(#${id})`} d={cheminSurligneur(W, H, seed)} fill={couleur || t.accent} opacity={0.95} />
    </svg>
  );
};

type Mot = {t: string; accent?: boolean; surligne?: boolean; barre?: boolean; br?: boolean};
// Mini-balisage : *mot* = couleur d'accent ; ==mot== = surligné ; ~~mot~~ = barré ; | = retour à la ligne
export const parse = (s: string): Mot[] => {
  const out: Mot[] = [];
  s = s.normalize('NFC');
  const re = /(==[^=]+==[.,;:!?…»]*|\*[^*]+\*[.,;:!?…»]*|~~[^~]+~~[.,;:!?…»]*|\||[^\s|]+)/g;
  let m;
  while ((m = re.exec(s))) {
    let x = m[0];
    const ponct = x.match(/^(==|\*|~~).*?(==|\*|~~)([.,;:!?…»]+)$/);
    if (ponct) x = x.slice(0, x.length - ponct[3].length);
    if (x === '|') { out.push({t: '', br: true}); continue; }
    const mk = (inner: string, k: Partial<Mot>) => inner.split(/\s+/).forEach((w) => out.push({t: w, ...k}));
    if (x.startsWith('==')) mk(x.slice(2, -2), {surligne: true});
    else if (x.startsWith('*')) mk(x.slice(1, -1), {accent: true});
    else if (x.startsWith('~~')) mk(x.slice(2, -2), {barre: true});
    else out.push({t: x});
    if (ponct) out[out.length - 1].t += ponct[3];
  }
  return out;
};

// Titre qui apparaît mot par mot, chaque mot sort d'un masque (monte), avec léger décalage
export const Titre: React.FC<{texte: string; debut?: number; ecart?: number; taille?: number; couleur?: string; police?: 'titre' | 'texte' | 'doc'; casse?: boolean; style?: React.CSSProperties; alignement?: 'left' | 'center'; couleurSurligne?: string; graisse?: number; interligne?: number; sortie?: number}> = ({texte, debut = 0, ecart = 3, taille = 120, couleur, police = 'titre', casse, style, alignement = 'left', couleurSurligne, graisse, interligne, sortie}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const mots = parse(texte);
  let k = 0;
  const fam = police === 'titre' ? t.titre : police === 'doc' ? t.doc : t.texte;
  const upper = (casse ?? police === 'titre') && t.titreCasse === 'upper';
  const so = sortie !== undefined ? prog(f, sortie, 12, E.entree) : 0;
  const gros = police === 'titre' && taille >= 70; // caractères d'affiche : encre imparfaite + repérage décalé
  return (
    <div style={{fontFamily: fam, fontSize: taille, lineHeight: interligne ?? (police === 'titre' ? t.titreInterligne : 1.15), letterSpacing: police === 'titre' ? `${t.titreInterlettre}em` : undefined, fontWeight: graisse ?? (police === 'titre' ? t.titreGraisse : 500), color: couleur || t.texteFond, textTransform: upper ? 'uppercase' : 'none', textAlign: alignement, ...style}}>
      {mots.map((m, i) => {
        if (m.br) return <br key={i} />;
        // rythme légèrement irrégulier : une main ne pose jamais deux mots au même intervalle
        const gi = texte.length * 7 + i * 13;
        const d = debut + k++ * ecart + (k > 1 ? Math.round((rnd(gi) - 0.4) * Math.min(3, ecart)) : 0);
        const p = prog(f, d, 14, E.sortie);
        const pr = prog(f, d, 17, E.ressort); // la montée dépasse un peu, puis se cale
        const y = (1 - pr) * 42 + so * -38;
        const op = Math.min(1, p * 1.6) * (1 - so);
        const trait = m.accent ? prog(f, d + 12, 12, E.feutre) : 0;
        return (
          <span key={i} style={{display: 'inline-block', verticalAlign: 'top', margin: '0 0.2em 0 -0.02em'}}>
            <span style={{display: 'inline-block', transform: `translateY(${y}%)`, opacity: op, filter: p < 0.98 ? `blur(${(1 - p) * 6}px)` : undefined, position: 'relative', zIndex: 0, color: m.surligne && f > d + 10 ? t.encre : undefined, textDecoration: 'none'}}>
              {m.accent && <svg viewBox="0 0 100 10" preserveAspectRatio="none" style={{position: 'absolute', left: '-2%', bottom: '0.03em', width: '104%', height: '0.1em', overflow: 'visible', zIndex: -1}}>
                <path d="M1 6 C 30 3.6, 62 7.6, 99 4.6" stroke={t.accent} strokeWidth={7} strokeLinecap="round" fill="none" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - trait} />
              </svg>}
              {m.surligne && <SurligneurBloc debut={d + 8} seed={i + 2} couleur={couleurSurligne} />}
              {gros ? <span style={{display: 'inline-block', ...encre(gi, false, 900), textShadow: m.surligne && f > d + 10 ? undefined : reperage(gi)}}>{m.t}</span> : m.t}
              {m.barre && <span style={{position: 'absolute', left: '-4%', right: '-4%', top: '52%', height: '0.09em', background: t.accent2, transformOrigin: 'left', transform: `scaleX(${prog(f, d + 14, 10, E.feutre)}) rotate(-2deg)`}} />}
            </span>
          </span>
        );
      })}
    </div>
  );
};

// Machine à écrire (citations, sources)
export const Frappe: React.FC<{texte: string; debut: number; vitesse?: number; style?: React.CSSProperties; curseur?: boolean}> = ({texte, debut, vitesse = 1.4, style, curseur = true}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const n = Math.max(0, Math.floor((f - debut) * vitesse));
  const fini = n >= texte.length;
  return (
    <div style={{fontFamily: t.doc, ...style}}>
      {texte.slice(0, n)}
      {curseur && <span style={{opacity: fini ? (Math.floor(f / 15) % 2 ? 0 : 1) : 1}}>▌</span>}
    </div>
  );
};

// Compteur qui défile (chiffres tabulaires) ; "flou" pendant la course
export const Compteur: React.FC<{de?: number; a: number; debut: number; duree: number; decimales?: number; style?: React.CSSProperties; suffixe?: string; ease?: (t: number) => number; annee?: boolean}> = ({de = 0, a, debut, duree, decimales = 0, style, suffixe = '', ease = E.es, annee}) => {
  const f = useCurrentFrame();
  const p = prog(f, debut, duree, ease);
  const v = de + (a - de) * p;
  const vitesse = Math.abs(prog(f, debut, duree, ease) - prog(f - 1, debut, duree, ease));
  const txt = v.toLocaleString('fr-FR', {minimumFractionDigits: decimales, maximumFractionDigits: decimales, useGrouping: !annee}).replace(/[  ]/g, ' ');
  const gros = Number((style as any)?.fontSize || 0) >= 90;
  return <span style={{fontVariantNumeric: 'tabular-nums', filter: vitesse > 0.02 ? `blur(${Math.min(3, vitesse * 60)}px)` : undefined, ...(gros ? {display: 'inline-block', ...encre(a, false, 900), textShadow: reperage(Math.round(a))} : {}), ...style}}>{txt}{suffixe}</span>;
};
