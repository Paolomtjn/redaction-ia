// Scènes génériques, pilotées par les scripts (sujets/<sujet>/script.md → props). Même grammaire que la vidéo de référence.
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {E, prog, rnd} from '../lib/anim';
import {quand} from '../lib/temps';
import {Camera, Couche, Fond, Source, useTheme} from '../components/base';
import {Titre, Frappe, Compteur} from '../components/texte';
import {Entourage, Souligne, Fleche, Tampon} from '../components/main';
import {Papier, Son, Scotch, Bande} from '../components/objets';
import {PhotoCollage, PhotoPleinCadre, Credit, usePhotos, Bandes} from '../components/photo';
import {SceneProps} from './communs';
import {encre} from '../components/matiere';
import {evolvePath} from '@remotion/paths';
import FRANCE from '../data/france.json';

const md = (s = '') => s.replace(/\*\*([^*]+)\*\*/g, '*$1*');
// Moment où un élément doit apparaître : sur son premier mot s'il est prononcé, sinon réparti sur la scène
const moment = (mots: any, texte: string, i: number, n: number, duree: number) => {
  const premier = (texte || '').replace(/[«»"':,.]/g, ' ').split(/\s+/).filter((w) => w.length > 4).sort((a, b) => b.length - a.length)[0];
  const defaut = ((0.12 + (0.7 * i) / Math.max(1, n)) * duree) / 30;
  if (!premier || !mots) return Math.round(defaut * 30);
  const f = quand(mots, premier, -1);
  return f > 0 && f < duree ? f - 6 : Math.round(defaut * 30);
};

// Nombre affichable → valeur numérique pour le compteur (« 3 milliards » → 3 + suffixe)
const decouperNombre = (v: string) => {
  const m = v.match(/^([^\d]*)([\d\s.,]+)(.*)$/);
  if (!m) return null;
  const brut = m[2].trim();
  const dec = brut.includes(',') ? brut.split(',')[1].length : 0;
  const n = parseFloat(brut.replace(/\s/g, '').replace(',', '.'));
  if (isNaN(n)) return null;
  return {avant: m[1], n, dec, apres: (/\s$/.test(m[2]) && m[3] && !/^\s/.test(m[3]) ? '\u00a0' : '') + m[3]};
};

// Mur de « photos » (cadres vides, illustration) qui se remplit derrière le texte : l'idée de millions d'images
const MurPhotos: React.FC = () => {
  const t = useTheme();
  const f = useCurrentFrame();
  const cols = 9, rows = 16;
  return (
    <AbsoluteFill style={{opacity: 0.13}}>
      {Array.from({length: cols * rows}).map((_, i) => {
        const c = i % cols, r = Math.floor(i / cols);
        const a = prog(f, 2 + rnd(i) * 50, 12, E.sortie);
        if (a <= 0) return null;
        return <div key={i} style={{position: 'absolute', left: c * 122 - 10, top: r * 124 + 10, width: 104, height: 104, background: t.papier, padding: 7, transform: `rotate(${(rnd(i + 5) - 0.5) * 8}deg) scale(${0.6 + 0.4 * a})`, opacity: a}}>
          <div style={{width: '100%', height: '78%', background: rnd(i + 9) > 0.5 ? t.attenue : t.fondProfond}} />
        </div>;
      })}
    </AbsoluteFill>
  );
};

// Champ de points qui se remplit de plus en plus vite (« des millions de fois »)
const ChampPoints: React.FC<{duree: number}> = ({duree}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const N = 24 * 40;
  return (
    <svg width={1080} height={1920} style={{position: 'absolute', inset: 0, opacity: 0.5}}>
      {Array.from({length: N}).map((_, i) => {
        const cx = 22 + (i % 24) * 45, cy = 30 + Math.floor(i / 24) * 48;
        const ordre = rnd(i * 3 + 1);
        const a = prog(f, 10 + Math.pow(ordre, 0.5) * duree * 0.7, 8, E.sortie);
        if (a <= 0) return null;
        return <circle key={i} cx={cx} cy={cy} r={5 * a} fill={i % 7 ? t.attenue : t.accent} />;
      })}
    </svg>
  );
};

export const GTexte: React.FC<SceneProps> = ({duree, mots, g, p}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const txt = (p.texte || '').replace(/\*/g, '');
  const taille = txt.length > 70 ? 104 : txt.length > 40 ? 124 : 150;
  const parLigne = 900 / (taille * 0.5);
  const lignes = Math.ceil(txt.length / parLigne) + 1;
  const haut = Math.max(300, 760 - (lignes * taille * 0.9) / 2);
  const finTexte = 4 + txt.split(/\s+/).length * 4 + 14;
  const phT = usePhotos()[p.photo];
  return (
    <AbsoluteFill>
      <Fond graine={g} />
      {phT && <Bandes debut={0} graine={g}><PhotoPleinCadre photo={phT} duree={duree} graine={g} assombrir={0.5} /></Bandes>}
      {phT?.credit && <Credit texte={phT.credit} x={70} y={1500} />}
      <Camera duree={duree} poussee={0.06} graine={g}>
        {p.motif === 'photos' && <MurPhotos />}
        {p.motif && <AbsoluteFill style={{background: 'radial-gradient(ellipse 75% 45% at 40% 45%, rgba(8,18,34,0.85) 0%, rgba(8,18,34,0.45) 60%, rgba(8,18,34,0) 100%)'}} />}
        {p.motif === 'points' && <ChampPoints duree={duree} />}
        {p.source && <Source texte={p.source} />}
        <div style={{position: 'absolute', left: 68, right: 70, top: haut}}>
          <Titre texte={md(p.texte)} debut={4} ecart={4} taille={taille} />
          {!/\*/.test(md(p.texte)) && <div style={{position: 'relative', height: 60}}><Souligne w={420} x={4} y={30} debut={Math.min(duree - 30, finTexte)} seed={g} epaisseur={11} /></div>}
        </div>
      </Camera>
      <Son nom="feutre" a={Math.min(duree - 30, finTexte)} graine={g} volume={0.35} />
    </AbsoluteFill>
  );
};

export const GChiffre: React.FC<SceneProps> = ({duree, mots, g, p}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const nb = decouperNombre(p.valeur || '');
  const long = (p.valeur || '').length;
  const taille = long > 12 ? 150 : long > 8 ? 200 : 260;
  const fin = 34;
  const phC = usePhotos()[p.photo];
  return (
    <AbsoluteFill>
      <Fond graine={g} />
      <Camera duree={duree} poussee={0.05} graine={g} cadres={[{f: fin + 10, y: 860, z: 1.03}]}>
        {p.source && <Source texte={p.source} />}
        <div style={{position: 'absolute', left: 104, right: 60, top: 420, fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: taille, lineHeight: 0.9, color: t.accent, textTransform: 'uppercase', whiteSpace: long > 12 ? 'normal' : 'nowrap'}}>
          {nb ? <>{nb.avant}<Compteur a={nb.n} de={nb.n >= 1900 && nb.n <= 2100 && !nb.dec ? nb.n - 30 : 0} annee={nb.n >= 1900 && nb.n <= 2100 && !nb.dec} decimales={nb.dec} debut={2} duree={fin} />{nb.apres}</> : p.valeur}
        </div>
        <div style={{position: 'absolute', left: 68, right: 80, top: 420 + taille * (long > 12 ? 2 : 1) + 60}}>
          <Titre texte={md(p.legende || '')} debut={fin - 6} ecart={2} taille={56} police="texte" graisse={600} />
        </div>
        <Entourage w={Math.min(940, long * taille * 0.48 + 80)} h={taille * 1.25} x={62} y={420 - taille * 0.18} debut={fin + 14} seed={g} />
        {phC && <PhotoCollage photo={phC} x={470} y={960} w={500} h={330} rot={2.4} debut={fin + 20} depuis="droite" marge={15} bichro={p.photoTraitement !== 'couleur'} />}
      </Camera>
      {phC && <Son nom="papier" a={fin + 20} graine={g + 3} volume={0.45} />}
      {phC?.credit && <Credit texte={phC.credit} x={70} y={1500} debut={fin + 24} />}
      <Son nom="compteur" a={2} graine={g} volume={0.3} />
      <Son nom="impact" a={fin + 2} graine={g} volume={0.45} />
      <Son nom="feutre" a={fin + 14} graine={g} volume={0.35} />
    </AbsoluteFill>
  );
};

export const GArticle: React.FC<SceneProps> = ({duree, mots, g, p}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const ph = usePhotos()[p.photo];
  const titre: string = p.titre || '';
  const sl: string = p.surligne || '';
  const k = sl ? titre.toLowerCase().indexOf(sl.toLowerCase()) : -1;
  // coupure de presse : seulement l'en-tête et le titre, déchirée à la main dessous (plus de fausses lignes de texte)
  const corps = titre.length > 110 ? 44 : titre.length > 80 ? 50 : 58;
  const nLignes = Math.ceil(titre.length / ((880 - 108) / (corps * 0.5)));
  const hC = 150 + nLignes * corps * 1.14 + 70;
  const yC = ph ? 700 : Math.max(360, 760 - hC / 2);
  const tCoup = ph ? 18 : 0;
  const tSurl = tCoup + 34;
  const yZoom = Math.min(yC + hC * 0.55, 1300 - 320 / 1.12 - (yC + hC - 1300 > 0 ? 0 : 0));
  return (
    <AbsoluteFill>
      <Fond graine={g} />
      <Camera duree={duree} poussee={0.02} graine={g} cadres={[{f: 0, y: ph ? 860 : 800, z: ph ? 1.04 : 1}, {f: tSurl - 8, y: Math.max(yZoom, yC + hC - 285), z: 1.12}, {f: Math.max(tSurl + 50, duree * 0.6), y: ph ? 880 : 800, z: 1.0}]}>
        {p.source && <Source texte={p.source} />}
        {ph && <PhotoCollage photo={ph} x={76} y={262} w={900} h={540} rot={1.2 + rnd(g) * 1.2} debut={0} depuis="haut" bichro={p.photoTraitement !== 'couleur'} legende={p.photoLegende} />}
        <Papier x={96} y={yC} w={880} h={hC} rot={-1.8 + rnd(g) * 3} debut={tCoup} depuis={g % 2 ? 'droite' : 'bas'} dechire scotch={!ph} matiere="papier-journal">
          <div style={{padding: '42px 54px'}}>
            <div style={{fontFamily: t.texte, fontWeight: 800, fontSize: 28, letterSpacing: '0.02em', color: '#14181F'}}>{p.media}<span style={{color: '#777', fontWeight: 500}}>{p.date ? ` · ${p.date}` : ''}</span></div>
            <div style={{height: 2, background: '#1113', margin: '16px 0 22px'}} />
            <div style={{fontFamily: t.texte, fontWeight: 700, fontSize: corps, lineHeight: 1.13, color: t.encre}}>
              {k >= 0 ? (
                <>
                  {titre.slice(0, k)}
                  <span style={{backgroundImage: `linear-gradient(${t.accent}, ${t.accent})`, backgroundRepeat: 'no-repeat', backgroundPosition: '0 70%', backgroundSize: `${prog(f, tSurl, 22, E.feutre) * 100}% 78%`, WebkitBoxDecorationBreak: 'clone', boxDecorationBreak: 'clone', padding: '0 6px', borderRadius: '9px 3px 11px 4px / 5px 12px 4px 10px', ...encre(g + 5, false, 600)}}>{titre.slice(k, k + sl.length)}</span>
                  {titre.slice(k + sl.length)}
                </>
              ) : titre}
            </div>
          </div>
        </Papier>
        {ph && <Scotch x={130} y={yC - 18} rot={-36} w={150} graine={g + 2} debut={tCoup + 16} />}
      </Camera>
      <Son nom="papier" a={0} graine={g} volume={0.6} />
      {ph && <Son nom="papier" a={tCoup} graine={g + 4} volume={0.55} />}
      <Son nom="feutre" a={tSurl} graine={g} volume={0.45} />
      {ph?.credit && <Credit texte={ph.credit} x={70} y={1500} />}
    </AbsoluteFill>
  );
};

export const GChronologie: React.FC<SceneProps> = ({duree, mots, g, p}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const items: [string, string][] = (p.dates || '').split('|').map((x: string) => x.split('=').map((y) => y.trim()) as [string, string]);
  const n = items.length;
  const y0 = 520, pas = Math.min(200, 600 / Math.max(1, n - 1));
  const ligne = prog(f, 6, Math.max(30, duree * 0.6), E.es);
  return (
    <AbsoluteFill>
      <Fond graine={g} />
      <Camera duree={duree} poussee={0.03} graine={g} cadres={[{f: 0, y: 820}, {f: duree * 0.5, y: 960}]}>
        {p.source && <Source texte={p.source} />}
        <div style={{position: 'absolute', left: 68, right: 70, top: 260}}>
          <Titre texte={md(p.titre || 'Les dates')} taille={100} debut={0} />
        </div>
        <div style={{position: 'absolute', left: 140, top: y0, width: 5, height: pas * (n - 1) * ligne, background: t.texteFond, opacity: 0.6}} />
        {items.map(([d, txt], i) => {
          const a = 6 + Math.max(30, duree * 0.6) * (i / Math.max(1, n - 1)) * 0.95;
          const pp = prog(f, a, 14, E.ressort);
          return (
            <React.Fragment key={i}>
              <div style={{position: 'absolute', left: 142 - 18 * pp, top: y0 + i * pas - 18 * pp, width: 36 * pp, height: 36 * pp, borderRadius: '50%', background: i === n - 1 ? t.accent : t.texteFond}} />
              <div style={{position: 'absolute', left: 200, top: y0 + i * pas - 30, right: 70, opacity: prog(f, a, 10), transform: `translateX(${(1 - prog(f, a, 16)) * 40}px)`}}>
                <div style={{fontFamily: t.doc, fontSize: 30, color: i === n - 1 ? t.accent : t.attenue, textTransform: 'uppercase'}}>{d}</div>
                <div style={{fontFamily: t.texte, fontWeight: 700, fontSize: 48, color: t.texteFond, lineHeight: 1.1}}>{txt}</div>
              </div>
            </React.Fragment>
          );
        })}
      </Camera>
      {items.map((_, i) => <Son key={i} nom="clic" a={6 + Math.max(30, duree * 0.6) * (i / Math.max(1, n - 1)) * 0.95} graine={g + i} volume={0.4} />)}
    </AbsoluteFill>
  );
};

export const GComparaison: React.FC<SceneProps> = ({duree, mots, g, p}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const barres: [string, number, string][] = (p.barres || '').split('|').map((x: string) => {
    const [a, b] = x.split('=').map((y) => y.trim());
    return [a, parseFloat((b || '0').replace(/\s/g, '').replace(',', '.')), b];
  });
  const max = Math.max(...barres.map((b) => b[1])) || 1;
  const n = barres.length, base = 1160, H = 560, larg = Math.min(300, 820 / n - 40);
  return (
    <AbsoluteFill>
      <Fond graine={g} />
      <Camera duree={duree} poussee={0.035} graine={g}>
        {p.source && <Source texte={p.source} />}
        <div style={{position: 'absolute', left: 68, right: 70, top: 260}}>
          <Titre texte={md(p.titre || '')} taille={96} debut={0} />
          {p.unite && <div style={{fontFamily: t.doc, fontSize: 28, color: t.attenue, marginTop: 14, opacity: prog(f, 10, 10), textTransform: 'uppercase'}}>{p.unite}</div>}
        </div>
        <div style={{position: 'absolute', left: 80, width: 920, top: base, height: 4, background: t.texteFond, opacity: 0.5}} />
        {barres.map(([lab, v, brut], i) => {
          const a = moment(mots, lab, i, n, duree);
          const h = (v / max) * H * prog(f, a, 30, E.es);
          const x = 100 + i * (920 / n) + (920 / n - larg) / 2 - 20;
          const der = i === n - 1;
          return (
            <React.Fragment key={i}>
              <Bande x={x} y={base - h} w={larg} h={h} couleur={der ? t.accent : t.papier} graine={g + i} trame={der} />
              <div style={{position: 'absolute', left: x - 30, width: larg + 60, top: base - h - 110, textAlign: 'center', fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 92, color: der ? t.accent : t.texteFond, opacity: prog(f, a, 8)}}>{brut}</div>
              <div style={{position: 'absolute', left: x - 30, width: larg + 60, top: base + 18, textAlign: 'center', fontFamily: t.doc, fontSize: 26, color: t.attenue, textTransform: 'uppercase', opacity: prog(f, a, 10)}}>{lab}</div>
            </React.Fragment>
          );
        })}
      </Camera>
      {barres.map(([lab], i) => <Son key={i} nom="clic" a={moment(mots, lab, i, n, duree)} graine={g + i} volume={0.4} />)}
    </AbsoluteFill>
  );
};

export const GListe: React.FC<SceneProps> = ({duree, mots, g, p}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const pts: string[] = (p.points || p.etapes || '').split('|').map((x: string) => x.trim()).filter(Boolean);
  const n = pts.length;
  const pas = Math.min(200, 640 / n);
  const etapes = !!p.etapes;
  return (
    <AbsoluteFill>
      <Fond graine={g} />
      <Camera duree={duree} poussee={0.03} graine={g} cadres={[{f: 0, y: 860}, {f: duree * 0.7, y: 960, z: 1.03}]}>
        {p.source && <Source texte={p.source} />}
        <div style={{position: 'absolute', left: 68, right: 70, top: 250}}>
          <Titre texte={md(p.titre || '')} taille={(p.titre || '').length > 30 ? 88 : 110} debut={0} />
        </div>
        {pts.map((txt, i) => {
          const a = moment(mots, txt, i, n, duree);
          const y = 550 + i * pas;
          return (
            <React.Fragment key={i}>
              <Papier x={80 + (i % 2) * 30} y={y} w={860} h={pas - 30} rot={[-1.2, 0.9, -0.5, 1.4, -0.8][i % 5]} debut={a} depuis={i % 2 ? 'droite' : 'gauche'} scotch={false}>
                <div style={{display: 'flex', alignItems: 'center', height: '100%', padding: '0 34px', gap: 24}}>
                  <div style={{fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 64, color: t.encre, minWidth: 40}}>{etapes ? i + 1 : '·'}</div>
                  <div style={{fontFamily: t.texte, fontWeight: 700, fontSize: txt.length > 34 ? 40 : n <= 3 ? 52 : 46, lineHeight: 1.1}}>{txt}</div>
                </div>
              </Papier>
              {etapes && i < n - 1 && <Fleche x1={150} y1={y + pas - 36} x2={170} y2={y + pas + 4} debut={a + 14} duree={8} seed={g + i} epaisseur={5} />}
            </React.Fragment>
          );
        })}
      </Camera>
      {pts.map((txt, i) => <Son key={i} nom="papier" a={moment(mots, txt, i, n, duree)} graine={g + i} volume={0.45} />)}
    </AbsoluteFill>
  );
};

export const GCitation: React.FC<SceneProps> = ({duree, mots, g, p}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const cit = `« ${(p.texte || '').replace(/^«\s*|\s*»$/g, '')} »`;
  const a = 14;
  return (
    <AbsoluteFill>
      <Fond graine={g} />
      <Camera duree={duree} poussee={0.04} graine={g}>
        {p.source && <Source texte={p.source} />}
        <div style={{position: 'absolute', left: 60, top: 250, fontFamily: t.titre, fontSize: 380, lineHeight: 0.8, color: t.accent, opacity: 0.9 * prog(f, 0, 14)}}>«</div>
        <Papier x={70} y={520} w={940} h={Math.min(660, 260 + cit.length * 2.6)} rot={-1.2 + rnd(g) * 2} debut={2} depuis="bas">
          <div style={{padding: '58px 60px'}}>
            <Frappe texte={cit} debut={a} vitesse={Math.max(1.2, cit.length / Math.max(30, duree * 0.55))} style={{fontSize: cit.length > 110 ? 42 : 50, lineHeight: 1.32, color: t.encre}} />
            <div style={{fontFamily: t.texte, fontSize: 30, color: '#555', marginTop: 34, opacity: prog(f, a + cit.length / 1.4, 12)}}>
              <b style={{color: t.encre}}>{p.auteur}</b>{p.role ? `, ${p.role}` : ''}
            </div>
          </div>
        </Papier>
      </Camera>
      <Son nom="papier" a={2} graine={g} volume={0.5} />
      <Son nom="machine" a={a} graine={g} volume={0.3} />
    </AbsoluteFill>
  );
};


// Carte animée : la France se dessine, la caméra s'approche, les villes s'allument avec leur valeur
export const GCarte: React.FC<SceneProps> = ({duree, mots, g, p}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const F: any = FRANCE;
  const pts: [string, number, string][] = (p.barres || '').split('|').map((x: string) => {
    const [a, b] = x.split('=').map((y) => y.trim());
    return [a, parseFloat((b || '0').replace(',', '.')), b];
  });
  const max = Math.max(...pts.map((x) => x[1])) || 1;
  const X = 90, Y = 380;
  const trace = prog(f, 2, 40, E.feutre);
  const ev = evolvePath(trace, F.pays.FRA);
  const n = pts.length;
  // placement des étiquettes : côté habituel, sinon côté opposé, sinon au-dessus ou en dessous, pour ne recouvrir ni un autre point ni une autre étiquette
  const poses: {x: number; y: number; anc: 'start' | 'end' | 'middle'}[] = [];
  {
    const pris: [number, number, number, number][] = [];
    const geo = pts.map(([nom, v, brut]) => {
      const c = F.villes[nom];
      const r = 14 + 46 * Math.sqrt(v / max);
      const w = Math.max((('+' + brut + ' %').length) * (v === max ? 84 : 64) * 0.47, nom.length * 15.5);
      return {c, r, w};
    });
    const touche = (b: [number, number, number, number], i: number) =>
      pris.some((q) => b[0] < q[2] && q[0] < b[2] && b[1] < q[3] && q[1] < b[3]) ||
      geo.some((o, j) => j !== i && o.c && o.c[0] + o.r > b[0] && o.c[0] - o.r < b[2] && o.c[1] + o.r > b[1] && o.c[1] - o.r < b[3]) ||
      b[0] < -70 || b[2] > F.w + 70;
    geo.forEach((q, i) => {
      if (!q.c) { poses.push({x: 0, y: 0, anc: 'start'}); return; }
      const [cx, cy] = q.c;
      const dr = {x: cx + q.r + 14, y: cy + 4, anc: 'start' as const, b: [cx + q.r + 8, cy - 52, cx + q.r + 20 + q.w, cy + 48] as [number, number, number, number]};
      const ga = {x: cx - q.r - 14, y: cy + 4, anc: 'end' as const, b: [cx - q.r - 20 - q.w, cy - 52, cx - q.r - 8, cy + 48] as [number, number, number, number]};
      const ha = {x: cx, y: cy - q.r - 52, anc: 'middle' as const, b: [cx - q.w / 2, cy - q.r - 112, cx + q.w / 2, cy - q.r - 6] as [number, number, number, number]};
      const ba = {x: cx, y: cy + q.r + 62, anc: 'middle' as const, b: [cx - q.w / 2, cy + q.r + 6, cx + q.w / 2, cy + q.r + 108] as [number, number, number, number]};
      const ordre = cx > 560 ? [ga, dr, ba, ha] : [dr, ga, ba, ha];
      const choix = ordre.find((o) => !touche(o.b, i)) || ordre[0];
      pris.push(choix.b);
      poses.push({x: choix.x, y: choix.y, anc: choix.anc});
    });
  }
  return (
    <AbsoluteFill>
      <Fond graine={g} />
      <Camera duree={duree} poussee={0.0} graine={g} cadres={[{f: 0, z: 0.94, y: 830}, {f: 30, z: 1.04, y: 850, d: 60} as any]}>
        {p.source && <Source texte={p.source} />}
        <div style={{position: 'absolute', left: 68, right: 70, top: 250}}>
          <Titre texte={md(p.titre || '')} taille={84} debut={0} />
        </div>
        <svg width={F.w} height={F.h} style={{position: 'absolute', left: X, top: Y, overflow: 'visible'}}>
          {Object.entries(F.pays).filter(([k]) => k !== 'FRA').map(([k, d]: any) => (
            <path key={k} d={d} fill="none" stroke={t.texteFond} strokeOpacity={0.18 * prog(f, 0, 20)} strokeWidth={2} />
          ))}
          <path d={F.pays.FRA} fill={t.texteFond} fillOpacity={0.07 * prog(f, 30, 20)} stroke={t.texteFond} strokeWidth={3.5} strokeLinejoin="round" strokeDasharray={ev.strokeDasharray} strokeDashoffset={ev.strokeDashoffset} />
          {pts.map(([nom, v, brut], i) => {
            const c = F.villes[nom];
            if (!c) return null;
            const a = Math.max(36 + i * 10, moment(mots, nom, i, n, duree));
            const pp = prog(f, a, 16, E.ressort);
            const r = 14 + 46 * Math.sqrt(v / max);
            const der = v === max;
            const onde = prog(f, a, 40, E.sortie);
            return (
              <g key={i} opacity={pp > 0 ? 1 : 0}>
                <circle cx={c[0]} cy={c[1]} r={r * (1 + onde * 1.6)} fill="none" stroke={der ? t.accent : t.papier} strokeWidth={3} opacity={1 - onde} />
                <circle cx={c[0]} cy={c[1]} r={r * pp} fill={der ? t.accent : t.papier} opacity={0.92} />
                <text x={poses[i].x} y={poses[i].y} textAnchor={poses[i].anc} style={{fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: der ? 84 : 64, fill: der ? t.accent : t.texteFond}} opacity={pp}>+{brut} %</text>
                <text x={poses[i].x} y={poses[i].y + 36} textAnchor={poses[i].anc} style={{fontFamily: t.doc, fontSize: 24, fill: t.attenue, textTransform: 'uppercase'}} opacity={pp}>{nom}</text>
              </g>
            );
          })}
        </svg>
      </Camera>
      <Son nom="feutre" a={2} graine={g} volume={0.35} />
      {pts.map(([nom], i) => <Son key={i} nom="clic" a={Math.max(36 + i * 10, moment(mots, nom, i, n, duree))} graine={g + i} volume={0.42} />)}
    </AbsoluteFill>
  );
};

import {GPersonnages} from './persos_generiques';
export const SCENES_GENERIQUES: Record<string, React.FC<SceneProps>> = {
  personnages: GPersonnages,
  texte: GTexte, titre: GTexte, chiffre: GChiffre, article: GArticle, chronologie: GChronologie,
  comparaison: GComparaison, carte: GCarte, liste: GListe, etapes: GListe, schema: GListe, citation: GCitation,
};
