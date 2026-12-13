// Deux scènes à personnages pour la vidéo « ChatGPT, l'eau et l'électricité ».
// EauIngenieur remplace s5 (« hors du calcul ») ; EauRiverains remplace s7 (« elle manque quelque part »).
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {E, prog} from '../lib/anim';
import {quand} from '../lib/temps';
import {Camera, Fond, Source, useTheme} from '../components/base';
import {Titre, Frappe} from '../components/texte';
import {Tampon} from '../components/main';
import {Papier, Son} from '../components/objets';
import {SceneProps} from '../scenes/communs';
import {K, rebond, doux} from './squelette';
import {Perso} from './personnages';
import {marche, trajetMarche, consulte, pointe, regarde, repos, brandit, portePancarte, sePenche, hoche, refuse, surprise} from './actions';
import {Tablette, Telephone, pancarte} from './accessoires';
import {DataCenter, ExterieurDataCenter} from './decors';

// Le plan des personnages suit la caméra virtuelle des décors (parallaxe 1)
const PlanPersos: React.FC<{cam: {x: number; y: number}; children: React.ReactNode}> = ({cam, children}) => (
  <AbsoluteFill style={{transform: `translate(${-cam.x}px, ${-cam.y}px)`}}>{children}</AbsoluteFill>
);

// ---------------------------------------------------------------- 1. L'INGÉNIEURE DANS LE DATA CENTER (s5)
// Elle entre, vérifie le compteur d'eau (la seule chose comptée), puis pointe une à une les trois étiquettes
// « non compté » ; à la fin, les baies s'éteignent sauf un quart.
export const EauIngenieur: React.FC<SceneProps> = ({duree, mots, g}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const items = [
    {l: ["L'entraînement", 'des modèles'], m: 'entrainement', d: 2.6},
    {l: ['La fabrication', 'des puces'], m: 'fabrication', d: 4.2},
    {l: ['La construction', 'des data centers'], m: 'construction', d: 5.9},
  ].map((it, i) => ({...it, f: quand(mots, it.m, it.d) - 3, y: 722 + i * 146, x: 452 + (i % 2) * 22}));
  const tReste = quand(mots, 'reste', 1.4);
  const tEt = quand(mots, 'etude', 7.8) - 8;
  const tQuart = quand(mots, 'quart', 9.8);
  const ECH = 1.12, SOL = 1262, XI = 262;
  const trajet = trajetMarche(-150, XI, 0, ECH, 24, 20);
  const arrive = trajet.fin;
  const cam = {x: (f / duree - 0.5) * 46, y: 0};
  const sortie = prog(f, tEt, 16, E.entree);
  const eteint = prog(f, tEt + 14, 44, E.es);
  const cible = (i: number) => ({x: items[i].x + 6, y: items[i].y + 66});
  return (
    <AbsoluteFill>
      <Fond />
      <Camera duree={duree} poussee={0.03} graine={g} cadres={[{f: 0, x: 500, y: 940, z: 1.06}, {f: items[0].f - 8, x: 560, y: 930, z: 1.0}, {f: tEt, x: 540, y: 950, z: 1.03}]}>
        <DataCenter couche="arriere" cam={cam} />
        <DataCenter couche="milieu" cam={cam} eteint={eteint} />
        {/* l'étiquette du compteur : la seule eau comptée */}
        <AbsoluteFill style={{transform: `translateX(${sortie * 900}px)`}}>
          <Papier x={508} y={580} w={206} h={92} rot={-3} debut={Math.max(arrive + 14, tReste)} depuis="haut" scotch={false}>
            <div style={{padding: '12px 16px', fontFamily: t.doc, fontSize: 17, lineHeight: 1.25, letterSpacing: '0.03em', textTransform: 'uppercase', color: '#555'}}>eau de refroidissement
              <div style={{fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 40, lineHeight: 1, color: t.encre, marginTop: 4}}>comptée</div>
            </div>
          </Papier>
          {items.map((it, i) => (
            <React.Fragment key={i}>
              <Papier x={it.x} y={it.y} w={450} h={124} rot={[-1.6, 1.3, -0.8][i]} debut={it.f} depuis="droite" scotch={false}>
                <div style={{padding: '17px 26px', fontFamily: t.texte, fontWeight: 700, fontSize: 38, lineHeight: 1.14}}>{it.l[0]}<br />{it.l[1]}</div>
              </Papier>
              <Tampon texte="non compté" debut={it.f + 17} x={it.x + 368} y={it.y + 64} rot={-13 + i * 4} taille={25} seed={g + i} />
            </React.Fragment>
          ))}
        </AbsoluteFill>
        {/* le quart : une baie allumée sur quatre */}
        <Papier x={486} y={726} w={440} h={372} rot={1.6} debut={tQuart - 8} depuis="droite" scotch>
          <div style={{padding: '30px 34px'}}>
            <svg width={372} height={92} viewBox="0 0 372 92" style={{display: 'block', marginBottom: 14}}>
              {[0, 1, 2, 3].map((i) => {
                const on = i === 0, p = prog(f, tQuart + 2 + i * 4, 10, E.ressort);
                return <g key={i} transform={`translate(${i * 96 + 36} 92) scale(${p}) translate(-36 -92)`}>
                  <rect x={0} y={0} width={72} height={92} fill={on ? K.nuit : 'none'} stroke={K.nuit} strokeWidth={on ? 0 : 4} strokeDasharray={on ? undefined : '7 6'} />
                  {on && [0, 1, 2, 3, 4].map((r) => <g key={r}><rect x={30} y={12 + r * 15} width={32} height={5} fill={K.moyen} /><circle cx={14} cy={14.5 + r * 15} r={4} fill={(Math.floor(f / (5 + r)) + r) % 3 ? K.jaune : K.moyen} /></g>)}
                </g>;
              })}
            </svg>
            <div style={{fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 132, lineHeight: 0.92, color: t.encre}}>≈ 1/4</div>
            <div style={{fontFamily: t.texte, fontWeight: 600, fontSize: 32, lineHeight: 1.18, marginTop: 12, color: t.encre}}>de sa capacité de calcul couverte par l'étude</div>
          </div>
        </Papier>
        <PlanPersos cam={cam}>
          <Perso qui="ingenieure" x={trajet.x(f)} y={SOL} echelle={ECH} graine={g + 2} tientG={<Tablette />}
            jeu={[
              {a: 0, action: marche({cycle: 24, amplitude: 20})},
              {a: arrive, action: consulte(), trans: 13},
              {a: Math.max(arrive + 10, tReste - 6), action: pointe(800, 640), trans: 13},
              {a: items[0].f - 12, action: consulte(), trans: 9},
              {a: items[0].f + 5, action: pointe(cible(0).x, cible(0).y), trans: 11},
              {a: items[1].f - 12, action: consulte(), trans: 9},
              {a: items[1].f + 5, action: pointe(cible(1).x, cible(1).y), trans: 11},
              {a: items[2].f - 12, action: consulte(), trans: 9},
              {a: items[2].f + 5, action: pointe(cible(2).x, cible(2).y), trans: 11},
              {a: tEt + 6, action: regarde(60, 700), trans: 14},
              {a: tEt + 44, action: regarde(1000, 660), trans: 16},
              {a: tQuart + 6, action: consulte(), trans: 14},
              {a: tQuart + 34, action: hoche(2), trans: 10},
            ]} />
        </PlanPersos>
        <DataCenter couche="avant" cam={{x: cam.x * 0.4, y: 0}} />
        <Source texte="OpenAI · AFP · Next" debut={3} />
        <div style={{position: 'absolute', left: 68, top: 236}}>
          <Titre texte="Deuxième piège" debut={0} taille={60} police="doc" casse={false} couleur={t.attenue} graisse={600} interligne={1.2} style={{marginBottom: 12}} />
          <Titre texte="Hors du *calcul*" debut={6} taille={140} />
        </div>
      </Camera>
      <Son nom="clic" a={Math.max(arrive + 14, tReste)} graine={g} volume={0.4} />
      {items.map((it, i) => (
        <React.Fragment key={i}>
          <Son nom="papier" a={it.f} graine={g + i} volume={0.45} />
          <Son nom="tampon" a={it.f + 17} graine={g + i} volume={0.5} />
        </React.Fragment>
      ))}
      {/* le sol s'éteint vers le bas : les sous-titres restent sur le bleu nuit */}
      <AbsoluteFill style={{background: `linear-gradient(180deg, ${t.fond}00 0px, ${t.fond}00 1285px, ${t.fond}E8 1400px, ${t.fond} 1560px)`, pointerEvents: 'none'}} />
      <Son nom="whoosh" a={tEt} graine={g} volume={0.35} />
      <Son nom="impact" a={tEt + 22} graine={g + 2} volume={0.3} />
      <Son nom="papier" a={tQuart - 8} graine={g + 5} volume={0.5} />
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- 2. LES RIVERAINS DEVANT LE DATA CENTER (s7)
// « Elle manque quelque part » : le niveau de la rivière baisse sous leurs yeux, la pancarte se lève ;
// puis la citation de Shaolei Ren sur un papier ; enfin le tampon « non vérifié » frappe au-dessus du data center.
const PANCARTE = pancarte(['Notre', 'eau']);
export const EauRiverains: React.FC<SceneProps> = ({duree, mots, g}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const tMoy = quand(mots, 'moyenne', 1.8);
  const tElle = quand(mots, 'elle', 3.2);
  const tPart = quand(mots, 'part', 4.1);
  const tCit = quand(mots, 'leau', 5.1, 30, 2) - 6;
  const tAfp = quand(mots, 'lafp', 10.2);
  const tVer = quand(mots, 'verifies', 12.2);
  const cit = "« L'eau est par nature une ressource locale et saisonnière. »";
  // le niveau : plein « en moyenne », il chute sur « elle manque quelque part »
  const niveau = 1 - 0.9 * prog(f, tElle - 6, tPart - tElle + 34, E.es) + Math.sin(f / 26) * 0.015;
  const cam = {x: Math.sin(f / 140) * 22, y: 0};
  const sortCit = prog(f, tAfp - 12, 16, E.entree);
  return (
    <AbsoluteFill>
      <Fond />
      <Camera duree={duree} poussee={0.03} graine={g} cadres={[{f: 0, x: 540, y: 900, z: 1.05}, {f: tElle - 10, x: 560, y: 960, z: 1.1}, {f: tCit - 12, x: 540, y: 920, z: 1.0}, {f: tAfp - 6, x: 560, y: 900, z: 1.04}]}>
        <ExterieurDataCenter couche="arriere" cam={cam} />
        <ExterieurDataCenter couche="milieu" cam={cam} niveau={niveau} />
        <PlanPersos cam={cam}>
          {/* le riverain au bord de l'eau, de dos : il se penche sur le niveau, puis montre l'échelle */}
          <Perso qui="riverain" variante={{vue: 'dos', couleurHaut: K.kraft, echarpe: K.nuit, couleurCheveux: K.encre, cheveux: 'court'}} x={560} y={1082} echelle={0.6} graine={g + 11} miroir
            jeu={[
              {a: 0, action: repos(2)},
              {a: tMoy + 6, action: sePenche(20), trans: 22},
              {a: tPart + 8, action: pointe(668, 880, {bras: 'G'}), trans: 14},
              {a: tCit + 40, action: repos(2), trans: 20},
              {a: tAfp, action: regarde(800, 560), trans: 16},
            ]} />
          {/* la riveraine à la pancarte */}
          <Perso qui="riveraine" x={262} y={1276} echelle={0.76} graine={g + 5} objet={PANCARTE}
            jeu={[
              {a: 0, action: portePancarte()},
              {a: tPart - 6, action: brandit(), trans: 15},
              {a: tCit + 36, action: portePancarte(), trans: 26},
              {a: tAfp + 4, action: brandit({agite: 0.9}), trans: 16},
            ]} />
          {/* le jeune : lève les yeux de son téléphone, n'en revient pas, fait non de la tête */}
          <Perso qui="riverainJeune" variante={{couleurHaut: K.pale, couleurBas: K.nuit}} x={830} y={1290} echelle={0.74} graine={g + 8} miroir tientG={<Telephone />}
            jeu={[
              {a: 0, action: consulte()},
              {a: tElle + 4, action: regarde(560, 860), trans: 12},
              {a: tPart + 2, action: surprise(), trans: 12, courbe: rebond},
              {a: tPart + 40, action: refuse(3), trans: 16},
              {a: tCit + 30, action: regarde(500, 700), trans: 18},
              {a: tAfp + 20, action: regarde(300, 560), trans: 14},
              {a: tVer + 10, action: refuse(2), trans: 12},
            ]} />
        </PlanPersos>
        <ExterieurDataCenter couche="avant" cam={cam} />
        <div style={{position: 'absolute', left: 68, top: 240}}>
          <Titre texte="L'eau ne manque pas" debut={0} taille={74} police="titre" sortie={tAfp - 8} />
          <div style={{position: 'relative', display: 'inline-block'}}>
            <Titre texte="~~en moyenne~~" debut={tMoy - 4} taille={74} police="titre" couleur={t.attenue} sortie={tAfp - 6} />
          </div>
          <Titre texte="Elle manque *quelque part.*" debut={tPart - 8} taille={74} police="titre" sortie={tAfp - 4} />
        </div>
        <AbsoluteFill style={{transform: `translateY(${-sortCit * 1300}px) rotate(${sortCit * -5}deg)`}}>
          <Papier x={76} y={524} w={880} h={282} rot={-1.4} debut={tCit - 10} depuis="droite">
            <div style={{padding: '34px 46px'}}>
              <Frappe texte={cit} debut={tCit} vitesse={1.6} style={{fontSize: 43, lineHeight: 1.3, color: t.encre}} />
              <div style={{fontFamily: t.texte, fontSize: 26, color: '#555', marginTop: 16, whiteSpace: 'nowrap', opacity: prog(f, tCit + 40, 12)}}>
                <b style={{color: t.encre}}>Shaolei Ren</b>, chercheur, univ. de Californie à Riverside <i>(traduit de l'anglais)</i>
              </div>
            </div>
          </Papier>
        </AbsoluteFill>
        <div style={{position: 'absolute', left: 0, right: 0, top: 286, textAlign: 'center', fontFamily: t.doc, fontSize: 27, letterSpacing: '0.06em', color: t.texteFond, opacity: prog(f, tVer + 6, 10)}}>LES CHIFFRES D'OPENAI · SELON L'AFP</div>
        <Tampon texte="Non vérifié de façon indépendante" debut={tVer - 4} x={540} y={400} rot={-4} taille={28} seed={g + 9} />
      </Camera>
      <Son nom="feutre" a={tMoy + 10} graine={g} volume={0.4} />
      <Son nom="whoosh" a={tPart - 6} graine={g + 2} volume={0.3} />
      <Son nom="papier" a={tCit - 10} graine={g} volume={0.5} />
      <Son nom="machine" a={tCit} graine={g} volume={0.32} />
      <Son nom="papier" a={tAfp - 12} graine={g + 4} volume={0.35} />
      <Son nom="tampon" a={tVer - 4} graine={g + 1} volume={0.6} />
    </AbsoluteFill>
  );
};
