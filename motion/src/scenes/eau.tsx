// Scènes de la vidéo de référence : « ChatGPT, l'eau et l'électricité »
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {E, prog, rnd} from '../lib/anim';
import {quand, finDe} from '../lib/temps';
import {Camera, Couche, Fond, Source, useTheme} from '../components/base';
import {Titre, Frappe, Compteur} from '../components/texte';
import {Entourage, Souligne, Barre, Fleche, Tampon, Surligneur} from '../components/main';
import {Papier, Son, Scotch} from '../components/objets';
import {Goutte, Picto, SceneProps} from './communs';

const DOUCHE = 'M 40,20 L 40,70 Q 40,95 70,95 L 170,95 M 170,80 L 170,110 M 120,118 Q 170,100 220,118 L 230,128 L 110,128 Z';

// 1. ACCROCHE — le compteur se construit, la douche se dessine, « trompeur » se surligne
export const S1Accroche: React.FC<SceneProps> = ({duree, mots, g}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const tMil = finDe(mots, 'millions', 1.1);
  const tQ = quand(mots, 'questions', 1.2);
  const tDouche = quand(mots, 'douche', 2.6);
  const tCalc = quand(mots, 'calcul', 3.8);
  const tExact = quand(mots, 'exact', 4.9);
  const tTromp = quand(mots, 'trompeur', 6.1);
  const chute = Array.from({length: 26});
  return (
    <AbsoluteFill>
      <Fond />
      <Camera duree={duree} poussee={0.04} graine={g} cadres={[{f: tExact - 4, y: 970, z: 1.04}]}>
        <Source texte="OpenAI · étude du 9 déc. 2026" debut={2} />
        <div style={{position: 'absolute', left: 64, top: 250, right: 60}}>
          <Compteur a={30000000} debut={0} duree={Math.max(18, tMil)} style={{fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 212, lineHeight: 0.9, color: t.accent, letterSpacing: '-0.01em', whiteSpace: 'nowrap'}} />
        </div>
        <div style={{position: 'absolute', left: 68, top: 490, right: 80}}>
          <Titre texte="questions à ChatGPT" debut={tQ} ecart={3} taille={92} police="titre" />
          <Titre texte="pour *une* seule douche" debut={tDouche - 6} ecart={3} taille={92} police="titre" />
        </div>
        {/* douche dessinée à la main + gouttes qui tombent */}
        <Couche profondeur={1.4}>
          <Picto d={DOUCHE} debut={tDouche - 8} duree={22} w={260} h={140} x={690} y={700} vb="0 0 260 140" ep={7} couleur={t.texteFond} />
          {chute.map((_, i) => {
            const d0 = tDouche + 8 + (i % 13) * 3 + Math.floor(i / 13) * 20;
            const ff = f - d0;
            if (ff < 0) return null;
            const y = 850 + ((ff * 22 + i * 37) % 340);
            const x = 835 + (rnd(i + g) - 0.5) * 100;
            return <div key={i} style={{position: 'absolute', left: x, top: y, width: 7, height: 26, borderRadius: 6, background: t.accent, opacity: 0.85 * prog(f, d0, 6)}} />;
          })}
          <div style={{position: 'absolute', left: 740, top: 1200, fontFamily: t.doc, color: t.attenue, fontSize: 30, opacity: prog(f, tDouche + 14, 12)}}>= 60 litres</div>
        </Couche>
        <div style={{position: 'absolute', left: 68, top: 790, width: 560}}>
          <Titre texte="Le calcul d'OpenAI." debut={tCalc} ecart={2} taille={58} police="texte" graisse={600} couleur={t.attenue} />
        </div>
        <div style={{position: 'absolute', left: 64, top: 940, width: 620}}>
          <Titre texte="Exact." debut={tExact} taille={150} />
          <div style={{position: 'relative', display: 'inline-block'}}>
            <Titre texte="==Trompeur.==" debut={tTromp} taille={150} couleurSurligne={t.accent} />
          </div>
        </div>
        {f > tExact && <Picto d="M 0,30 L 22,52 L 70,0" debut={tExact + 6} duree={10} w={80} h={60} x={410} y={985} ep={12} couleur={t.accent} />}
      </Camera>
      <Son nom="compteur" a={0} graine={g} volume={0.35} />
      <Son nom="impact" a={tMil} graine={g} volume={0.55} />
      <Son nom="feutre" a={tDouche - 8} graine={g} volume={0.4} />
      <Son nom="clic" a={tExact} graine={g} volume={0.45} />
      <Son nom="feutre" a={tTromp + 8} graine={g + 1} volume={0.55} />
    </AbsoluteFill>
  );
};

// 2. LE DOCUMENT — la page arrive, la caméra plonge sur la phrase clé, surligneur ; puis l'étiquette « juillet 2026 »
export const S2Document: React.FC<SceneProps> = ({duree, mots, g}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const tEau = quand(mots, 'eau', 2.2);
  const tJuil = quand(mots, 'juillet', 6.2);
  const tMois = quand(mots, 'mois', 5.6);
  const lignes = [0.92, 0.97, 0.88, 0.95, 0.7, 0.93, 0.85, 0.96, 0.6];
  return (
    <AbsoluteFill>
      <Fond />
      <Camera duree={duree} poussee={0.02} graine={g} cadres={[{f: 4, x: 540, y: 780, z: 1.0}, {f: tEau - 6, x: 520, y: 600, z: 1.22}, {f: tMois - 10, x: 560, y: 840, z: 0.98}]}>
        <Source texte="franceinfo · AFP · 10 déc. 2026" debut={4} />
        {/* raccord avec l'accroche : les dernières gouttes de la douche tombent sur la feuille qui entre */}
        {[0, 1, 2, 3, 4, 5, 6].map((i) => {
          const d0 = i * 2.4, ff = f - d0;
          if (ff < 0 || ff > 13) return null;
          const x = 260 + rnd(i + 40) * 560, y = -40 + ff * ff * 2.6 + ff * 8;
          return <div key={'g' + i} style={{position: 'absolute', left: x, top: y, width: 8, height: 30, borderRadius: 6, background: t.accent, opacity: 0.85}} />;
        })}
        <Papier x={90} y={280} w={900} h={770} rot={-2.2} debut={0} depuis="bas">
          <div style={{padding: '56px 64px'}}>
          {[0, 1, 2, 3, 4, 5, 6].map((i) => {
            const a = prog(f, i * 2.4 + 12, 8, E.sortie);
            if (a <= 0) return null;
            const r = 14 + rnd(i + 50) * 14;
            return <div key={'t' + i} style={{position: 'absolute', left: 170 + rnd(i + 40) * 560 - r, top: 60 + rnd(i + 60) * 300, width: r * 2 * a, height: r * 1.7 * a, borderRadius: '50%', background: 'rgba(60,80,110,0.13)', boxShadow: 'inset 0 0 6px rgba(40,55,80,0.25)', pointerEvents: 'none'}} />;
          })}
            <div style={{fontFamily: t.texte, fontWeight: 800, fontSize: 30, letterSpacing: '0.02em', color: '#1F5FD1'}}>franceinfo<span style={{color: '#888', fontWeight: 500}}> · avec AFP</span></div>
            <div style={{height: 2, background: '#1112', margin: '22px 0 30px'}} />
            <div style={{fontFamily: t.texte, fontWeight: 700, fontSize: 56, lineHeight: 1.12, color: t.encre}}>
              OpenAI dévoile des chiffres inédits sur la consommation{' '}
              <span style={{backgroundImage: `linear-gradient(${t.accent}, ${t.accent})`, backgroundRepeat: 'no-repeat', backgroundPosition: '0 70%', backgroundSize: `${prog(f, tEau, 18, E.feutre) * 100}% 78%`, WebkitBoxDecorationBreak: 'clone', boxDecorationBreak: 'clone', padding: '0 4px', borderRadius: 6}}>d'eau et d'électricité</span>{' '}
              de ChatGPT
            </div>
            <div style={{fontFamily: t.doc, fontSize: 22, color: '#777', margin: '26px 0 34px'}}>Publié le 10/12/2026</div>
            {lignes.map((l, i) => (
              <div key={i} style={{height: 16, width: `${l * 100}%`, background: '#14181F', opacity: 0.13, borderRadius: 3, marginBottom: 22}} />
            ))}
          </div>
        </Papier>
        {/* fiche « période mesurée » posée par-dessus */}
        <Papier x={470} y={830} w={470} h={250} rot={4} debut={tMois - 8} depuis="droite" scotch>
          <div style={{padding: '34px 36px', fontFamily: t.doc}}>
            <div style={{fontSize: 22, color: '#666', textTransform: 'uppercase', letterSpacing: '0.06em'}}>période mesurée</div>
            <div style={{fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 92, lineHeight: 1, marginTop: 10, textTransform: t.titreCasse === 'upper' ? 'uppercase' : 'none'}}>Juillet 2026</div>
          </div>
        </Papier>
        <Tampon texte="1 seul mois" debut={tJuil + 14} x={720} y={1190} rot={-9} taille={38} seed={g} />
      </Camera>
      <Son nom="papier" a={0} graine={g} volume={0.6} />
      <Son nom="whoosh" a={tEau - 8} graine={g} volume={0.25} />
      <Son nom="feutre" a={tEau} graine={g} volume={0.5} />
      <Son nom="papier" a={tMois - 8} graine={g + 3} volume={0.5} />
      <Son nom="tampon" a={tJuil + 14} graine={g} volume={0.55} />
    </AbsoluteFill>
  );
};

// 3. MÉDIANE / MOYENNE — deux barres qui poussent, « ×9 » écrit à la main
export const S3Mediane: React.FC<SceneProps> = ({duree, mots, g}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const tMed = quand(mots, 'mediane', 1.8);
  const tZero = quand(mots, 'zero', 3.4);
  const tMoy = quand(mots, 'moyenne', 6.2);
  const tNeuf = quand(mots, 'neuf', 7.2);
  const tCode = quand(mots, 'code', 9.6);
  const base = 1170, H = 560, max = 3.2;
  const hMed = (0.33 / max) * H * prog(f, tZero - 4, 26, E.sortie);
  const hMoy = (2.9 / max) * H * prog(f, tMoy, 34, E.es);
  return (
    <AbsoluteFill>
      <Fond />
      <Camera duree={duree} poussee={0.035} graine={g} cadres={[{f: tMoy, y: 840, z: 1.02}]}>
        <Source texte="OpenAI · juillet 2026 · Wh par requête" debut={3} />
        <div style={{position: 'absolute', left: 68, top: 250, right: 70}}>
          <Titre texte="Premier piège" debut={0} taille={66} police="doc" casse={false} couleur={t.attenue} graisse={600} interligne={1.2} style={{marginBottom: 18}} />
          <Titre texte="la *médiane*" debut={tMed - 4} taille={150} />
        </div>
        {/* sol */}
        <div style={{position: 'absolute', left: 80, width: 920, top: base, height: 4, background: t.texteFond, opacity: 0.5, transformOrigin: 'left', transform: `scaleX(${prog(f, 4, 20)})`}} />
        {/* barre médiane */}
        <div style={{position: 'absolute', left: 140, width: 300, top: base - hMed, height: hMed, background: t.papier}} />
        <div style={{position: 'absolute', left: 140, width: 300, top: base - hMed - 120, textAlign: 'center', opacity: prog(f, tZero, 10)}}>
          <Compteur a={0.33} decimales={2} debut={tZero} duree={22} style={{fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 104, color: t.texteFond}} />
        </div>
        <div style={{position: 'absolute', left: 140, width: 300, top: base + 18, textAlign: 'center', fontFamily: t.doc, fontSize: 28, color: t.attenue, opacity: prog(f, tZero, 10)}}>MÉDIANE</div>
        {/* barre moyenne */}
        <div style={{position: 'absolute', left: 620, width: 300, top: base - hMoy, height: hMoy, background: t.accent}} />
        <div style={{position: 'absolute', left: 620, width: 300, top: base - hMoy - 120, textAlign: 'center', opacity: prog(f, tMoy, 10)}}>
          <Compteur a={2.9} decimales={1} debut={tMoy} duree={34} style={{fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 104, color: t.accent}} />
        </div>
        <div style={{position: 'absolute', left: 620, width: 300, top: base + 18, textAlign: 'center', fontFamily: t.doc, fontSize: 28, color: t.attenue, opacity: prog(f, tMoy, 10)}}>MOYENNE</div>
        <Fleche x1={330} y1={base - hMed - 150} x2={600} y2={base - (2.9 / max) * H + 80} debut={tNeuf - 2} duree={16} seed={g} couleur={t.texteFond} epaisseur={6} />
        <div style={{position: 'absolute', left: 300, top: base - 560, fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 130, color: t.texteFond, transform: `rotate(-8deg) scale(${prog(f, tNeuf + 6, 12, E.ressort)})`}}>×9</div>
        <div style={{position: 'absolute', left: 620, width: 340, top: base - hMoy + 30, opacity: prog(f, tCode - 6, 12)}}>
          <div style={{fontFamily: t.doc, fontSize: 26, color: t.encre, padding: '0 22px', lineHeight: 1.3}}>tirée par les tâches lourdes : le code</div>
        </div>
      </Camera>
      <Son nom="clic" a={tZero} graine={g} volume={0.4} />
      <Son nom="compteur" a={tMoy} graine={g + 1} volume={0.3} />
      <Son nom="feutre" a={tNeuf - 2} graine={g + 2} volume={0.45} />
      <Son nom="clic" a={tNeuf + 6} graine={g + 4} volume={0.5} />
    </AbsoluteFill>
  );
};

// 4. L'EAU — deux gouttes, puis la douche : 30 000 000 barré → 5 000
export const S4Eau: React.FC<SceneProps> = ({duree, mots, g}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const tRefr = quand(mots, 'refroidit', 2.4);
  const tProd = quand(mots, 'produire', 4.6);
  const tMoy = quand(mots, 'moyenne', 6.4);
  const tTrente = quand(mots, 'trente', 8.2);
  const tCinq = quand(mots, 'cinq', 10.6);
  const bascule = tTrente - 14;
  const pB = prog(f, bascule, 22, E.es);
  return (
    <AbsoluteFill>
      <Fond />
      <Camera duree={duree} poussee={0.03} graine={g}>
        <Source texte="OpenAI · AFP · calcul Machinal" debut={3} />
        {/* partie 1 : les gouttes (glisse vers le haut au moment de la bascule) */}
        <AbsoluteFill style={{transform: `translateY(${-pB * 1200}px)`}}>
          <div style={{position: 'absolute', left: 68, top: 250, right: 70}}>
            <Titre texte="L'eau *comptée*" debut={0} taille={120} />
          </div>
          <Goutte x={270} y={640} w={40} debut={tRefr - 4} />
          <div style={{position: 'absolute', left: 120, top: 760, width: 330, textAlign: 'center', opacity: prog(f, tRefr, 12)}}>
            <div style={{fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 84, color: t.texteFond}}>0,002 mL</div>
            <div style={{fontFamily: t.texte, fontSize: 32, color: t.attenue, lineHeight: 1.2, marginTop: 8}}>refroidir les serveurs, requête médiane</div>
          </div>
          <Goutte x={770} y={650} w={250} debut={tProd - 2} />
          <div style={{position: 'absolute', left: 590, top: 860, width: 380, textAlign: 'center', opacity: prog(f, tProd + 4, 12)}}>
            <div style={{fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 84, color: t.accent}}>12 mL</div>
            <div style={{fontFamily: t.texte, fontSize: 32, color: t.attenue, lineHeight: 1.2, marginTop: 8}}>+ l'eau pour produire l'électricité, requête moyenne</div>
          </div>
          <Fleche x1={360} y1={650} x2={600} y2={640} debut={tProd - 6} duree={14} seed={g + 4} couleur={t.texteFond} epaisseur={5} />
        </AbsoluteFill>
        {/* partie 2 : la douche */}
        <AbsoluteFill style={{transform: `translateY(${(1 - pB) * 1300}px)`}}>
          <div style={{position: 'absolute', left: 68, top: 260}}>
            <Titre texte="1 douche de 60 L =" debut={bascule + 8} taille={96} police="titre" />
          </div>
          <div style={{position: 'absolute', left: 64, top: 420, width: 960}}>
            <div style={{position: 'relative', display: 'inline-block', opacity: prog(f, tTrente - 4, 8), fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 190, color: t.attenue, lineHeight: 1}}>
              30 000 000
              <Barre w={880} h={190} x={0} y={0} debut={tCinq - 12} duree={10} seed={g} epaisseur={16} />
            </div>
            <div style={{fontFamily: t.texte, fontSize: 40, color: t.attenue, marginTop: 6, opacity: prog(f, tTrente, 10)}}>requêtes, avec le calcul d'OpenAI</div>
          </div>
          <div style={{position: 'absolute', left: 60, top: 760, opacity: prog(f, tCinq - 2, 4)}}>
            <div style={{position: 'relative', display: 'inline-block'}}>
              <Compteur de={30000000} a={5000} debut={tCinq - 2} duree={16} ease={E.sortie} style={{fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 330, color: t.accent, lineHeight: 1}} />
            </div>
            <div style={{fontFamily: t.texte, fontSize: 40, color: t.texteFond, marginTop: 6}}>requêtes, avec la moyenne et toute l'eau</div>
          </div>
          <Entourage w={760} h={400} x={20} y={700} debut={tCinq + 14} duree={18} seed={g + 7} />
        </AbsoluteFill>
      </Camera>
      <Son nom="clic" a={tRefr} graine={g} volume={0.4} />
      <Son nom="feutre" a={tProd - 6} graine={g} volume={0.35} />
      <Son nom="whoosh" a={bascule} graine={g} volume={0.4} />
      <Son nom="riser" a={Math.max(0, tCinq - 60)} graine={g + 1} volume={0.28} />
      <Son nom="feutre" a={tCinq - 12} graine={g + 3} volume={0.5} />
      <Son nom="impact" a={tCinq} graine={g + 1} volume={0.6} />
      <Son nom="feutre" a={tCinq + 14} graine={g + 5} volume={0.4} />
    </AbsoluteFill>
  );
};

// 5. HORS DU CALCUL — étiquettes scotchées + tampons « non compté », puis l'anneau « un quart »
export const S5HorsCalcul: React.FC<SceneProps> = ({duree, mots, g}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const items = [
    {txt: "L'entraînement des modèles", m: 'entrainement', d: 2.6},
    {txt: 'La fabrication des puces', m: 'fabrication', d: 4.0},
    {txt: 'La construction des data centers', m: 'construction', d: 5.4},
  ];
  const tQuart = quand(mots, 'quart', 8.2);
  const tEtude = quand(mots, 'etude', 7.0);
  const pr = prog(f, tQuart - 4, 30, E.es) * 0.27;
  const R = 150, C = 2 * Math.PI * R;
  return (
    <AbsoluteFill>
      <Fond />
      <Camera duree={duree} poussee={0.03} graine={g} cadres={[{f: tEtude - 6, y: 1020, z: 1.05}]}>
        <Source texte="OpenAI · AFP · Next" debut={3} />
        <div style={{position: 'absolute', left: 68, top: 250}}>
          <Titre texte="Deuxième piège" debut={0} taille={66} police="doc" casse={false} couleur={t.attenue} graisse={600} interligne={1.2} style={{marginBottom: 18}} />
          <Titre texte="Hors du *calcul*" debut={6} taille={150} />
        </div>
        {items.map((it, i) => {
          const d = quand(mots, it.m, it.d) - 4;
          return (
            <React.Fragment key={i}>
              <Papier x={80 + (i % 2) * 40} y={560 + i * 150} w={760} h={116} rot={[-1.5, 1.2, -0.6][i]} debut={d} depuis={i % 2 ? 'droite' : 'gauche'} scotch={false}>
                <div style={{padding: '32px 34px', fontFamily: t.texte, fontWeight: 700, fontSize: 42}}>{it.txt}</div>
              </Papier>
              <Tampon texte="non compté" debut={d + 16} x={900 - (i % 2) * 20} y={620 + i * 150} rot={-10 + i * 5} taille={30} seed={g + i} />
            </React.Fragment>
          );
        })}
        {/* anneau : un peu plus d'un quart de la capacité de calcul couverte */}
        <div style={{position: 'absolute', left: 90, top: 985, opacity: prog(f, tEtude - 4, 12)}}>
          <svg width={2 * R + 40} height={2 * R + 40} style={{overflow: 'visible', transform: 'scale(0.78)', transformOrigin: '0 0'}}>
            <circle cx={R + 20} cy={R + 20} r={R} fill="none" stroke={t.texteFond} strokeOpacity={0.18} strokeWidth={46} />
            <circle cx={R + 20} cy={R + 20} r={R} fill="none" stroke={t.accent} strokeWidth={46} strokeDasharray={`${C * pr} ${C}`} transform={`rotate(-90 ${R + 20} ${R + 20})`} />
          </svg>
        </div>
        <div style={{position: 'absolute', left: 400, top: 1010, width: 560, opacity: prog(f, tQuart, 12)}}>
          <div style={{fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 96, color: t.accent, lineHeight: 0.95, textTransform: t.titreCasse === 'upper' ? 'uppercase' : 'none'}}>≈ 1/4</div>
          <div style={{fontFamily: t.texte, fontSize: 36, color: t.texteFond, lineHeight: 1.2, marginTop: 6}}>de sa capacité de calcul couverte par l'étude</div>
        </div>
      </Camera>
      {items.map((it, i) => {
        const d = quand(mots, it.m, it.d) - 4;
        return (
          <React.Fragment key={i}>
            <Son nom="papier" a={d} graine={g + i} volume={0.45} />
            <Son nom="tampon" a={d + 16} graine={g + i} volume={0.5} />
          </React.Fragment>
        );
      })}
      <Son nom="compteur" a={tQuart - 4} graine={g} volume={0.25} />
    </AbsoluteFill>
  );
};

// 6. L'ÉCHELLE — une goutte, puis des milliers
export const S6Echelle: React.FC<SceneProps> = ({duree, mots, g}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const tDeux = quand(mots, 'deux', 1.6, 30, 3);
  const tGoutte = quand(mots, 'goutte', 5.2);
  const tMult = quand(mots, 'milliards', 6.6, 30, 2);
  const N = 22 * 34;
  return (
    <AbsoluteFill>
      <Fond />
      <Camera duree={duree} poussee={0.0} graine={g} cadres={[{f: 0, z: 1.08}, {f: tMult - 4, z: 0.92}]}>
        <Source texte="OpenAI, 2025 · via Axios" debut={3} />
        <svg width={1080} height={1920} style={{position: 'absolute', inset: 0}}>
          {Array.from({length: N}).map((_, i) => {
            const cx = 40 + (i % 22) * 47 + ((Math.floor(i / 22) % 2) * 23), cy = 200 + Math.floor(i / 22) * 47;
            const dist = Math.hypot(cx - 540, cy - 1000) / 1100;
            const a = prog(f, tMult - 2 + dist * 22 + rnd(i) * 6, 10, E.sortie);
            if (a <= 0) return null;
            return <circle key={i} cx={cx} cy={cy} r={6 * a} fill={t.accent} opacity={0.35 + 0.4 * rnd(i + 3)} />;
          })}
        </svg>
        <div style={{position: 'absolute', left: 64, top: 300, right: 60, padding: '10px 0'}}>
          <div style={{display: 'inline-block', background: t.fond, padding: '0 16px 10px 4px'}}>
            <Compteur a={2.5} decimales={1} debut={tDeux - 4} duree={26} style={{fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 250, color: t.texteFond, lineHeight: 0.9}} />
            <Titre texte="milliards" debut={tDeux + 6} taille={150} />
            <Titre texte="de messages par jour" debut={tDeux + 14} taille={56} police="texte" graisse={600} couleur={t.attenue} />
          </div>
        </div>
        {/* bulles de messages qui s'empilent à droite : l'échelle avant le champ de gouttes */}
        {Array.from({length: 9}).map((_, i) => {
          const d = tDeux + 8 + i * 3;
          const a = prog(f, d, 9, E.sortie);
          const out = prog(f, tMult - 6, 10, E.entree);
          if (a <= 0 || out >= 1) return null;
          const droite = i % 2 === 0;
          const w = 150 + rnd(i + 11) * 120;
          return <div key={'b' + i} style={{position: 'absolute', top: 330 + i * 62, left: droite ? 1010 - w : 700, width: w, height: 44, borderRadius: 22,
            borderBottomRightRadius: droite ? 6 : 22, borderBottomLeftRadius: droite ? 22 : 6, background: droite ? t.papier : 'rgba(242,241,236,0.18)',
            opacity: a * (1 - out), transform: `scale(${0.6 + 0.4 * a}) translateY(${(1 - a) * 20}px)`, transformOrigin: droite ? 'right bottom' : 'left bottom'}}>
            <div style={{margin: '17px 18px', height: 10, width: '62%', borderRadius: 5, background: droite ? '#14181F' : t.papier, opacity: 0.25}} />
          </div>;
        })}
        <Goutte x={540} y={1060} w={120} debut={tGoutte - 4} />
      </Camera>
      <Son nom="compteur" a={tDeux - 4} graine={g} volume={0.3} />
      <Son nom="clic" a={tGoutte} graine={g} volume={0.45} />
      <Son nom="whoosh" a={tMult - 4} graine={g + 2} volume={0.45} />
    </AbsoluteFill>
  );
};

// 7. LA NUANCE — « en moyenne » barré → « quelque part » ; citation tapée à la machine ; tampon AFP
export const S7Nuance: React.FC<SceneProps> = ({duree, mots, g}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const tMoy = quand(mots, 'moyenne', 1.4);
  const tPart = quand(mots, 'part', 2.6);
  const tCit = quand(mots, 'leau', 3.4, 30, 2) - 6;
  const tAfp = quand(mots, 'afp', 9.0);
  const tVer = quand(mots, 'verifies', 10.6);
  const cit = "« L'eau est par nature une ressource locale et saisonnière. »";
  const glisse = prog(f, tCit - 14, 20, E.es);
  return (
    <AbsoluteFill>
      <Fond />
      <Camera duree={duree} poussee={0.03} graine={g} cadres={[{f: tAfp - 10, y: 960, z: 1.03}]}>
        <AbsoluteFill style={{transform: `translateY(${-glisse * 140}px)`, opacity: 1 - glisse}}>
          <div style={{position: 'absolute', left: 68, top: 250}}>
            <Titre texte="L'eau ne manque pas" debut={0} taille={80} police="titre" />
            <div style={{position: 'relative', display: 'inline-block'}}>
              <Titre texte="~~en moyenne~~" debut={tMoy - 4} taille={80} police="titre" couleur={t.attenue} />
            </div>
            <Titre texte="Elle manque *quelque part.*" debut={tPart - 8} taille={80} police="titre" />
          </div>
        </AbsoluteFill>
        <Papier x={70} y={560} w={940} h={560} rot={-1.4} debut={tCit - 10} depuis="bas">
          <div style={{padding: '58px 60px'}}>
            <Frappe texte={cit} debut={tCit} vitesse={1.6} style={{fontSize: 52, lineHeight: 1.32, color: t.encre}} />
            <div style={{fontFamily: t.texte, fontSize: 30, color: '#555', marginTop: 34, opacity: prog(f, tCit + 40, 12)}}>
              <b style={{color: t.encre}}>Shaolei Ren</b>, chercheur, université de Californie à Riverside <i>(traduit de l'anglais)</i>
            </div>
          </div>
        </Papier>
        <Tampon texte="Non vérifié de façon indépendante" debut={tVer - 4} x={540} y={1150} rot={-5} taille={34} seed={g + 9} />
        <div style={{position: 'absolute', left: 0, right: 0, top: 1215, textAlign: 'center', fontFamily: t.doc, fontSize: 24, color: t.attenue, opacity: prog(f, tVer + 6, 10)}}>SELON L'AFP</div>
      </Camera>
      <Son nom="feutre" a={tMoy + 10} graine={g} volume={0.4} />
      <Son nom="papier" a={tCit - 10} graine={g} volume={0.5} />
      <Son nom="machine" a={tCit} graine={g} volume={0.32} />
      <Son nom="tampon" a={tVer - 4} graine={g + 1} volume={0.6} />
    </AbsoluteFill>
  );
};

// 8. LA CHUTE — une goutte tombe, des ronds dans l'eau ; « combien de gouttes ? »
export const S8Chute: React.FC<SceneProps> = ({duree, mots, g}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const tGoutte = quand(mots, 'goutte', 1.4);
  const tQuest = quand(mots, 'question', 2.6);
  const tNombre = quand(mots, 'nombre', 3.4);
  const tDonne = quand(mots, 'donne', 6.2);
  const yG = 380 + 640 * prog(f, tGoutte - 10, 16, E.entree);
  const impact = tGoutte + 6;
  return (
    <AbsoluteFill>
      <Fond />
      <Camera duree={duree} poussee={0.05} graine={g}>
        <div style={{position: 'absolute', left: 68, top: 230}}>
          <Titre texte="1 requête = *1 goutte*" debut={0} taille={104} />
        </div>
        {f < impact && <Goutte x={540} y={yG} w={70} debut={tGoutte - 12} />}
        {[0, 1, 2, 3].map((k) => {
          const p = prog(f, impact + k * 8, 60, E.sortie);
          if (p <= 0) return null;
          return <div key={k} style={{position: 'absolute', left: 540 - 320 * p, top: 1040 - 70 * p, width: 640 * p, height: 140 * p, borderRadius: '50%', border: `${4 - k * 0.6}px solid ${t.accent}`, opacity: 1 - p}} />;
        })}
        <div style={{position: 'absolute', left: 68, top: 520, right: 60}}>
          <Titre texte="Combien de" debut={tNombre - 6} taille={150} />
          <div style={{position: 'relative', display: 'inline-block'}}>
            <Titre texte="==gouttes ?==" debut={tNombre} taille={150} />
          </div>
        </div>
        <div style={{position: 'absolute', left: 68, top: 960, right: 80}}>
          <Titre texte="OpenAI ne le *donne pas.*" debut={tDonne - 10} taille={62} police="texte" graisse={700} />
        </div>
      </Camera>
      <Son nom="clic" a={impact} graine={g} volume={0.55} />
      <Son nom="feutre" a={tNombre + 8} graine={g} volume={0.5} />
    </AbsoluteFill>
  );
};

export const SCENES_EAU: Record<string, React.FC<SceneProps>> = {s1: S1Accroche, s2: S2Document, s3: S3Mediane, s4: S4Eau, s5: S5HorsCalcul, s6: S6Echelle, s7: S7Nuance, s8: S8Chute};
