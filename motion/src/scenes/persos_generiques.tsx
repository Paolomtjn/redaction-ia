// Écran générique « personnages » : un décor dessiné, un à trois personnages en papier découpé qui jouent
// (actions calées sur les mots de la voix), un titre, et des étiquettes de papier qui se posent sur les mots clés.
// Réglages (videos/<video>.json → donnees.<scene>) :
//   {"ecran": "personnages", "decor": "tribunal", "source": "…", "surtitre": "…", "titre": "…",
//    "persos": [{"qui": "jugeUK", "x": 540, "y": 1160, "echelle": 0.95, "plan": "fond", "tient": "dossier", "miroir": true,
//                "jeu": [{"a": 0, "action": "repos"}, {"a": "non", "action": "refuse", "args": [3]}]}],
//    "etiquettes": [{"texte": "Une copie doit contenir l'œuvre", "mot": "contenir"}], "tampon": {"texte": "Rejeté", "mot": "non"}}
// « a » : un nombre (secondes) ou un mot de la narration (l'action part quand le mot est dit).
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {useTheme, Fond, Camera, Source} from '../components/base';
import {Titre} from '../components/texte';
import {Papier} from '../components/objets';
import {Tampon} from '../components/main';
import {Son} from '../components/objets';
import {SceneProps} from './communs';
import {quand} from '../lib/temps';
import {rnd} from '../lib/anim';
import {Perso, repos, pointe, regarde, surprise, doute, sePenche, tape, telephone, consulte, hoche, refuse, parle, rebond,
  Tablette, Telephone, Enveloppe, Portable, Dossier,
  DataCenter, ExterieurDataCenter, SalleDeClasse, CouloirHopital, SalleRegulation, Tribunal, Chambre, BureauDeVote} from '../personnages';

const DECORS: Record<string, React.FC<any>> = {
  dataCenter: DataCenter, exterieur: ExterieurDataCenter, classe: SalleDeClasse, hopital: CouloirHopital,
  regulation: SalleRegulation, tribunal: Tribunal, chambre: Chambre, vote: BureauDeVote,
};
const OBJETS: Record<string, React.ReactNode> = {tablette: <Tablette />, telephone: <Telephone />, enveloppe: <Enveloppe />, portable: <Portable />, dossier: <Dossier />};

const md = (s: string) => (s || '').replace(/\*([^*]+)\*/g, '*$1*');

export const GPersonnages: React.FC<SceneProps> = ({duree, mots, g, p}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const Decor = DECORS[p.decor] || CouloirHopital;
  const temps = (a: number | string, defaut = 0) => (typeof a === 'number' ? Math.round(a * 30) : quand(mots, a, defaut));
  const fabrique = (nom: string, args: any[] = []) => {
    switch (nom) {
      case 'pointe': return pointe(args[0] ?? 760, args[1] ?? 700, {bras: args[2] || 'D'});
      case 'regarde': return regarde(args[0] ?? 540, args[1] ?? 600);
      case 'surprise': return surprise();
      case 'doute': return doute();
      case 'sePenche': return sePenche(args[0] ?? 20);
      case 'tape': return tape({x: args[0] ?? 120, y: args[1] ?? -330});
      case 'telephone': case 'consulte': return telephone({x: args[0] ?? 60, y: args[1] ?? -380});
      case 'hoche': return hoche(args[0] ?? 3);
      case 'refuse': return refuse(args[0] ?? 3);
      case 'parle': return parle(mots || []);
      default: return repos(args[0] ?? 0);
    }
  };
  const cam = {x: Math.sin(f / 150 + g) * 16, y: 0}; // très légère dérive, décor et personnages ensemble
  const dessine = (pe: any, i: number) => (
    <Perso key={i} qui={pe.qui} x={pe.x} y={pe.y} echelle={pe.echelle ?? 1} miroir={pe.miroir} graine={g + 3 + i * 4} variante={pe.variante}
      tientG={pe.tient ? OBJETS[pe.tient] : undefined}
      jeu={(pe.jeu || [{a: 0, action: 'repos'}]).map((j: any, k: number) => ({a: k === 0 ? 0 : temps(j.a, 2 + k * 2.2) + (j.decalage ?? 0), action: fabrique(j.action, j.args), trans: j.trans ?? 14, courbe: j.action === 'surprise' ? rebond : undefined}))} />
  );
  const persos: any[] = p.persos || [];
  const etiquettes: any[] = (p.etiquettes || []).map((e: any, i: number) => ({...e, f: temps(e.mot ?? e.a ?? 2 + i * 2, 2 + i * 2.2) - 3}));
  const tTampon = p.tampon ? temps(p.tampon.mot ?? p.tampon.a ?? duree / 30 - 3, duree / 30 - 3) : 0;
  const tailleT = (p.titre || '').length > 26 ? 78 : 96;
  const basTitre = 236 + (p.surtitre ? 70 : 0) + Math.ceil((p.titre || '').replace(/\*/g, '').length / (tailleT > 90 ? 17 : 21)) * tailleT + 40;
  const couche = (c: string) => <Decor couche={c} cam={cam} {...(p.decorProps || {})} />;
  return (
    <AbsoluteFill>
      <Fond graine={g} />
      <Camera duree={duree} poussee={0.045} graine={g}>
        {/* décor et personnages remontés : les pieds restent au-dessus de la bande des sous-titres */}
        <AbsoluteFill style={{transform: `translateY(${p.monte ?? -70}px)`}}>
          {couche('arriere')}
          <AbsoluteFill style={{transform: `translate(${-cam.x}px, 0)`}}>{persos.filter((x) => x.plan === 'fond').map(dessine)}</AbsoluteFill>
          {couche('milieu')}
          <AbsoluteFill style={{transform: `translate(${-cam.x}px, 0)`}}>{persos.filter((x) => x.plan !== 'fond').map(dessine)}</AbsoluteFill>
          {couche('avant')}
        </AbsoluteFill>
        {/* le sol s'éteint vers le bas : les sous-titres restent sur le bleu nuit */}
        <AbsoluteFill style={{background: `linear-gradient(180deg, ${t.fond}00 0px, ${t.fond}00 1190px, ${t.fond}D4 1275px, ${t.fond}F6 1345px, ${t.fond} 1460px)`}} />
        {/* bandeau sombre derrière le titre, pour les décors clairs */}
        <AbsoluteFill style={{background: `linear-gradient(180deg, ${t.fond} 0px, ${t.fond}F2 ${basTitre}px, ${t.fond}00 ${basTitre + 120}px)`}} />
        {p.source && <Source texte={p.source} />}
        <div style={{position: 'absolute', left: 68, right: 60, top: 236}}>
          {p.surtitre && <Titre texte={p.surtitre} debut={2} taille={52} police="doc" casse={false} couleur={t.attenue} />}
          <Titre texte={md(p.titre || '')} debut={6} ecart={4} taille={tailleT} />
        </div>
        {etiquettes.map((e, i) => {
          if (f < e.f - 1) return null; // pas de papier en attente hors champ : il se verrait pendant la transition d'entrée
          const lignes = String(e.texte).split('|');
          const w = e.w ?? 470, h = 64 + lignes.length * 52;
          const yPile = etiquettes.slice(0, i).reduce((a, x) => a + 64 + String(x.texte).split('|').length * 52 + 22, p.yEtiquettes ?? 600);
          return (
            <Papier key={i} x={e.x ?? 540 + (i % 2) * 26} y={e.y ?? yPile} w={w} h={h} rot={(rnd(g + i * 7) - 0.5) * 5} debut={e.f} depuis={i % 2 ? 'droite' : 'haut'}>
              <div style={{padding: '26px 30px', fontFamily: t.texte, fontWeight: 600, fontSize: 40, lineHeight: 1.22, color: t.encre}}>
                {lignes.map((l, k) => <div key={k} style={{whiteSpace: 'nowrap'}}>{l}</div>)}
              </div>
            </Papier>
          );
        })}
        {p.tampon && <Tampon texte={p.tampon.texte} debut={tTampon} x={p.tampon.x ?? 700} y={p.tampon.y ?? 520} rot={-7} taille={p.tampon.taille ?? 40} seed={g + 5} />}
      </Camera>
      {etiquettes.map((e, i) => <Son key={i} nom="papier" a={e.f} graine={g + i} volume={0.45} />)}
      {p.tampon && <Son nom="tampon" a={tTampon} graine={g} volume={0.5} />}
    </AbsoluteFill>
  );
};
