import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, interpolate, Img} from 'remotion';
import {PISTES, ZONE} from './theme';
import {ThemeCtx, Fond, Grain, useTheme, Camera} from './components/base';
import {SousTitres, MotT} from './components/soustitres';
import {E, prog} from './lib/anim';
import {quand} from './lib/temps';
import {SceneProps} from './scenes/communs';
import {SCENES_EAU} from './scenes/eau';
import {SCENES_GENERIQUES} from './scenes/generiques';
import {Titre} from './components/texte';
import {Souligne} from './components/main';
import {Son} from './components/objets';
import {chargerPolices} from './polices';
import {Poussieres, sonsReels, plan} from './components/matiere';
import {InsertFilme} from './components/photo';
import {PhotoT, PhotosCtx} from './components/photo';

chargerPolices();

export type Segment = {id: string; fichier?: string; duree: number; mots: MotT[]};
export type PlanScene = {id: string; debut: number; duree: number; transition?: Transition};
export type Transition = 'zoom' | 'balayage' | 'poussee' | 'page' | 'coupe';
export type VideoProps = {
  piste: string;
  scenesDe: string; // jeu de scènes (ex. "eau")
  segments: Segment[];
  plan: PlanScene[]; // calculé par outils/preparer.mjs
  total: number;
  musique?: {fichier: string; volume: number; sousVoix: number; debut?: number};
  motsCles?: string[];
  silences?: number[]; // frames où la musique se tait une demi-seconde (avant un chiffre fort)
  sources: string;
  mentionVoix?: boolean;
  finDuree: number;
  donnees?: Record<string, any>;
  photos?: Record<string, PhotoT>;
  creditsPhotos?: string[];
  voix?: string; // données de chaque scène (scènes génériques)
};

export const SCENES: Record<string, Record<string, React.FC<SceneProps>>> = {eau: SCENES_EAU, generique: {}};
export const T = 12; // frames de transition

// Enveloppe de transition autour d'une scène
const Transit: React.FC<{children: React.ReactNode; type: Transition; duree: number; entre: boolean; sort?: Transition}> = ({children, type, duree, entre, sort}) => {
  const f = useCurrentFrame();
  const t = useTheme();
  const pin = entre ? prog(f, 0, T, E.es) : 1;
  const pout = sort ? prog(f, duree - T, T, E.entree) : 0;
  let style: React.CSSProperties = {};
  let bande: React.ReactNode = null;
  if (entre && pin < 1) {
    if (type === 'zoom') style = {transform: `scale(${0.82 + 0.18 * pin})`, opacity: pin};
    else if (type === 'poussee') style = {transform: `translateY(${(1 - pin) * 1920}px)`};
    else if (type === 'page') style = {transform: `perspective(2400px) translateX(${(1 - pin) * 1100}px) rotateY(${-(1 - pin) * 35}deg)`, transformOrigin: 'left center', boxShadow: '-40px 0 80px rgba(0,0,0,0.5)'};
    else if (type === 'balayage') {
      style = {clipPath: `inset(${(1 - pin) * 100}% 0 0 0)`};
      bande = <div style={{position: 'absolute', left: 0, right: 0, top: (1 - pin) * 1920 - 26, height: 52, background: t.accent, transform: 'skewY(-2deg)'}} />;
    }
  }
  if (sort && pout > 0) {
    if (sort === 'zoom') style = {...style, transform: `${style.transform || ''} scale(${1 + pout * 0.9})`, opacity: 1 - pout, filter: `blur(${pout * 10}px)`};
    else if (sort === 'poussee') style = {...style, transform: `${style.transform || ''} translateY(${-pout * 700}px)`, filter: `brightness(${1 - pout * 0.5})`};
    else if (sort === 'page') style = {...style, transform: `${style.transform || ''} scale(${1 - pout * 0.08})`, filter: `brightness(${1 - pout * 0.45})`};
  }
  return (
    <AbsoluteFill style={style}>
      {children}
      {bande}
    </AbsoluteFill>
  );
};

const SONS_TRANSITION: Record<Transition, string | null> = {zoom: 'whoosh', poussee: 'whoosh', page: 'papier', balayage: 'whoosh', coupe: null};

// Carton de fin : logo + sources
const Fin: React.FC<{sources: string; mentionVoix?: boolean}> = ({sources, mentionVoix}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  return (
    <AbsoluteFill>
      <Fond />
      {/* la signature : une vraie rotative tourne derrière le nom (archive du domaine public) */}
      {plan('rotative', 'rotative-bobine') && <AbsoluteFill style={{opacity: 0.34 * prog(f, 0, 20)}}><InsertFilme fichier={plan('rotative', 'rotative-bobine')!} debut={0} duree={400} cadre="tirage" /></AbsoluteFill>}
      <Camera duree={90} poussee={0.03}>
        <div style={{position: 'absolute', left: 0, right: 0, top: 640, textAlign: 'center'}}>
          <div style={{position: 'relative', display: 'inline-block'}}>
            <Titre texte="Machinal" debut={2} ecart={0} taille={210} alignement="center" />
            <Souligne w={560} x={20} y={196} debut={12} duree={14} epaisseur={12} />
          </div>
          <div style={{fontFamily: t.texte, fontSize: 40, color: t.attenue, marginTop: 50, opacity: prog(f, 16, 12)}}>Ce que l'IA fait à la société.</div>
        </div>
        <div style={{position: 'absolute', left: 80, right: 80, top: 1120, textAlign: 'center', fontFamily: t.doc, fontSize: 24, lineHeight: 1.5, color: t.attenue, opacity: prog(f, 22, 12)}}>
          SOURCES : {sources}
          {mentionVoix && <div style={{marginTop: 10}}>VOIX RECONSTRUITE PAR IA À PARTIR DE CELLE DE L'AUTEUR</div>}
        </div>
      </Camera>
    </AbsoluteFill>
  );
};

export const MachinalVideo: React.FC<VideoProps> = (p) => {
  const theme = PISTES[p.piste] || PISTES.rotative;
  const f = useCurrentFrame();
  const jeu = SCENES[p.scenesDe];
  const segs = Object.fromEntries(p.segments.map((s) => [s.id, s]));
  // mots absolus pour les sous-titres
  const tous: MotT[] = [];
  p.plan.forEach((sc) => {
    const s = segs[sc.id];
    if (!s) return;
    s.mots.forEach((m) => tous.push({mot: m.mot, debut: m.debut + sc.debut / 30, fin: m.fin + sc.debut / 30}));
  });
  // musique : baisse sous la voix (lissée), silences ponctuels, fondu de fin
  const voixA = (fr: number) => p.plan.some((sc) => { const s = segs[sc.id]; return s && fr >= sc.debut - 4 && fr <= sc.debut + s.duree * 30 + 6; });
  const volMusique = (fr: number) => {
    if (!p.musique) return 0;
    let acc = 0;
    for (let k = -6; k <= 6; k++) acc += voixA(fr + k) ? p.musique.sousVoix : p.musique.volume;
    let v = acc / 13;
    for (const s of p.silences || []) v *= 1 - 0.85 * (prog(fr, s - 10, 6) - prog(fr, s + 2, 14));
    v *= interpolate(fr, [0, 20], [0.35, 1], {extrapolateRight: 'clamp'});
    v *= interpolate(fr, [p.total - 75, p.total - 4], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: E.es});
    return v;
  };
  const finDebut = p.total - p.finDuree;
  return (
    <ThemeCtx.Provider value={theme}>
    <PhotosCtx.Provider value={p.photos || {}}>
      <AbsoluteFill style={{background: theme.fond, overflow: 'hidden'}}>
        {p.plan.map((sc, i) => {
          const d = p.donnees?.[sc.id];
          const Comp = jeu[sc.id] || SCENES_GENERIQUES[d?.ecran] || SCENES_GENERIQUES.texte;
          const s = segs[sc.id];
          const entre = i > 0;
          const suivant = p.plan[i + 1];
          const from = sc.debut - (entre ? T : 0);
          const dur = sc.duree + (entre ? T : 0);
          const decal = entre ? T / 30 : 0;
          const mots = s ? s.mots.map((m) => ({...m, debut: m.debut + decal, fin: m.fin + decal})) : undefined;
          return (
            <Sequence key={sc.id} from={from} durationInFrames={dur + (suivant ? 0 : 0)}>
              <Transit type={sc.transition || 'coupe'} duree={dur} entre={entre} sort={suivant?.transition && suivant.transition !== 'coupe' && suivant.transition !== 'balayage' ? suivant.transition : undefined}>
                <Comp duree={dur} mots={mots} g={i * 7 + 3} p={d || {}} />
                {/* insert filmé d'une à deux secondes (donnees.<scene>.insert = {plans: [...], mot, duree}) : les plans de Paolo (broll/) passent avant les archives */}
                {d?.insert && plan(...d.insert.plans) && <InsertFilme fichier={plan(...d.insert.plans)!} debut={quand(mots, d.insert.mot, d.insert.a ?? 2) + (d.insert.decalage ?? 2)} duree={d.insert.duree ?? 36} depart={d.insert.depart ?? 0.4} />}
              </Transit>
            </Sequence>
          );
        })}
        <Sequence from={finDebut - T} durationInFrames={p.finDuree + T}>
          <Transit type="balayage" duree={p.finDuree + T} entre>
            <Fin sources={p.sources} mentionVoix={p.mentionVoix} />
          </Transit>
        </Sequence>
        <SousTitres mots={tous} motsCles={p.motsCles} />
        <Grain />
        <Poussieres />
        {/* voix */}
        {p.plan.map((sc) => {
          const s = segs[sc.id];
          if (!s?.fichier) return null;
          return (
            <Sequence key={'v' + sc.id} from={sc.debut} layout="none">
              <Audio src={staticFile(s.fichier)} volume={1} />
            </Sequence>
          );
        })}
        {/* sons de transition */}
        {p.plan.map((sc, i) => {
          const n = sc.transition ? SONS_TRANSITION[sc.transition] : null;
          return i > 0 && n ? <Son key={'t' + i} nom={n} a={sc.debut - T - 4} graine={i * 5} volume={0.32} /> : null;
        })}
        <Son nom="whoosh" a={finDebut - T - 4} graine={99} volume={0.3} />
        <Son nom="feutre" a={finDebut + 12} graine={98} volume={0.4} />
        {p.musique && <Audio src={staticFile(p.musique.fichier)} startFrom={p.musique.debut || 0} volume={volMusique} />}
        {/* bruit de pièce : un vrai (enregistré) s'il existe, sous toute la vidéo ; la voix ne flotte jamais dans le vide numérique */}
        <Audio src={staticFile(sonsReels('piece')[0] || 'sons/room-tone.wav')} volume={(fr) => (sonsReels('piece').length ? 0.9 : 0.5) * interpolate(fr, [0, 15, p.total - 15, p.total], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})} loop />
      </AbsoluteFill>
    </PhotosCtx.Provider>
    </ThemeCtx.Provider>
  );
};
