// Point d'entrée de test de la bibliothèque de personnages (ne touche pas à Root.tsx).
import React from 'react';
import {AbsoluteFill, Composition} from 'remotion';
import {PISTES} from './theme';
import {ThemeCtx, Grain} from './components/base';
import {chargerPolices} from './polices';
import {PersoPlanche, PersoActions, PersoEssai, DecorsPlanche} from './personnages/planches';
import {EauIngenieur, EauRiverains} from './personnages/scenes_eau';
import eau from '../props/chatgpt-eau-electricite.json';

const seg = (id: string) => (eau as any).segments.find((s: any) => s.id === id);
const dureeDe = (id: string) => (eau as any).plan.find((s: any) => s.id === id).duree;

chargerPolices();

const Cadre: React.FC<{children: React.ReactNode}> = ({children}) => (
  <ThemeCtx.Provider value={PISTES.rotative}>
    <AbsoluteFill style={{background: PISTES.rotative.fond}}>
      {children}
      <Grain />
    </AbsoluteFill>
  </ThemeCtx.Provider>
);
const avec = (C: React.FC<any>) => (props: any) => <Cadre><C {...props} /></Cadre>;
const scene = (C: React.FC<any>, id: string, g: number) => () => <Cadre><C duree={dureeDe(id)} mots={seg(id).mots} g={g} p={{}} /></Cadre>;

export const RootPerso: React.FC = () => (
  <>
    <Composition id="PersoEssai" component={avec(PersoEssai)} width={1080} height={1920} fps={30} durationInFrames={120} />
    <Composition id="PersoPlanche" component={avec(PersoPlanche)} width={1080} height={1920} fps={30} durationInFrames={150} />
    <Composition id="PersoActions" component={avec(PersoActions)} width={1080} height={1920} fps={30} durationInFrames={600} />
    <Composition id="DecorsPlanche" component={avec(DecorsPlanche)} width={2160} height={1920} fps={30} durationInFrames={90} />
    <Composition id="EauIngenieurTest" component={scene(EauIngenieur, 's5', 31)} width={1080} height={1920} fps={30} durationInFrames={dureeDe('s5')} />
    <Composition id="EauRiverainsTest" component={scene(EauRiverains, 's7', 45)} width={1080} height={1920} fps={30} durationInFrames={dureeDe('s7')} />
  </>
);
