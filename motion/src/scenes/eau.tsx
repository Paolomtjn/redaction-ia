// Scènes de la vidéo de référence : « ChatGPT, l'eau et l'électricité »
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {E, prog, rnd} from '../lib/anim';
import {quand, finDe} from '../lib/temps';
import {Camera, Couche, Fond, Source, useTheme} from '../components/base';
import {Titre, Frappe, Compteur} from '../components/texte';
import {Entourage, Souligne, Barre, Fleche, Tampon, Surligneur} from '../components/main';
import {Papier, Son, Scotch, Bande} from '../components/objets';
import {encre, plan} from '../components/matiere';
import {EauIngenieur, EauRiverains} from '../personnages/scenes_eau';
import {PhotoCollage, PhotoPleinCadre, Credit, usePhotos, Bandes, InsertFilme} from '../components/photo';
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
      <Fond graine={g} />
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
      {/* un vrai plan filmé, une seconde : l'eau qui coule (archive du domaine public, ou un plan de Paolo) */}
      {plan('eau', 'douche', 'eau-robinet') && <InsertFilme fichier={plan('eau', 'douche', 'eau-robinet')!} debut={tDouche + 9} duree={Math.max(22, Math.min(36, tCalc - tDouche - 12))} depart={0.6} />}
      <Son nom="compteur" a={0} graine={g} volume={0.35} />
      <Son nom="impact" a={tMil} graine={g} volume={0.55} />
      <Son nom="feutre" a={tDouche - 8} graine={g} volume={0.4} />
      <Son nom="clic" a={tExact} graine={g} volume={0.45} />
      <Son nom="feutre" a={tTromp + 8} graine={g + 1} volume={0.55} />
    </AbsoluteFill>
  );
};

// 2. LE DOCUMENT — un tirage des data centers se pose, la coupure de presse arrive par-dessus, la caméra plonge sur la phrase clé ; puis la fiche « juillet 2026 »
export const S2Document: React.FC<SceneProps> = ({duree, mots, g}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const ph = usePhotos();
  const tChif = quand(mots, 'chiffres', 2.0);
  const tEau = quand(mots, 'eau', 3.2);
  const tJuil = quand(mots, 'juillet', 6.2);
  const tMois = quand(mots, 'mois', 5.6);
  const tCoup = Math.max(16, tChif - 22);
  return (
    <AbsoluteFill>
      <Fond graine={g} />
      <Camera duree={duree} poussee={0.02} graine={g} cadres={[{f: 0, x: 540, y: 700, z: 1.06}, {f: tCoup - 4, x: 540, y: 860, z: 1.0}, {f: tEau - 8, x: 500, y: 930, z: 1.2}, {f: tMois - 10, x: 560, y: 900, z: 0.98}]}>
        <Source texte="franceinfo · AFP · 10 déc. 2026" debut={4} />
        {/* le tirage : de vrais data centers, en trame d'impression */}
        {ph.ashburn && <PhotoCollage photo={ph.ashburn} x={70} y={262} w={900} h={560} rot={1.6} debut={0} depuis="haut" bichro legende="Data centers à Ashburn (Virginie, États-Unis) · photo d'illustration" />}
        {/* raccord avec l'accroche : les dernières gouttes de la douche tombent sur le tirage */}
        {[0, 1, 2, 3, 4, 5, 6].map((i) => {
          const d0 = i * 2.4, ff = f - d0;
          if (ff < 0 || ff > 13) return null;
          const x = 260 + rnd(i + 40) * 560, y = -40 + ff * ff * 2.6 + ff * 8;
          return <div key={'g' + i} style={{position: 'absolute', left: x, top: y, width: 8, height: 30, borderRadius: 6, background: t.accent, opacity: 0.85}} />;
        })}
        {/* la coupure de presse, déchirée à la main sous le titre */}
        <Papier x={90} y={690} w={880} h={452} rot={-2.2} debut={tCoup} depuis="bas" dechire scotch={false} matiere="papier-journal">
          <div style={{padding: '40px 54px'}}>
            <div style={{fontFamily: t.texte, fontWeight: 800, fontSize: 28, letterSpacing: '0.02em', color: '#1F5FD1'}}>franceinfo<span style={{color: '#777', fontWeight: 500}}> · avec AFP · 10/12/2026</span></div>
            <div style={{height: 2, background: '#1113', margin: '16px 0 22px'}} />
            <div style={{fontFamily: t.texte, fontWeight: 700, fontSize: 54, lineHeight: 1.13, color: t.encre}}>
              OpenAI dévoile des chiffres inédits sur la consommation{' '}
              <span style={{backgroundImage: `linear-gradient(${t.accent}, ${t.accent})`, backgroundRepeat: 'no-repeat', backgroundPosition: '0 70%', backgroundSize: `${prog(f, tEau, 18, E.feutre) * 100}% 78%`, WebkitBoxDecorationBreak: 'clone', boxDecorationBreak: 'clone', padding: '0 6px', borderRadius: '9px 3px 11px 4px / 5px 12px 4px 10px', ...encre(g + 5, false, 600)}}>d'eau et d'électricité</span>{' '}
              de ChatGPT
            </div>
          </div>
        </Papier>
        <Scotch x={120} y={672} rot={-38} w={150} graine={g + 2} debut={tCoup + 16} />
        {/* fiche « période mesurée » posée par-dessus */}
        <Papier x={520} y={1030} w={450} h={226} rot={3.4} debut={tMois - 8} depuis="droite" scotch>
          <div style={{padding: '30px 34px', fontFamily: t.doc}}>
            <div style={{fontSize: 22, color: '#666', textTransform: 'uppercase', letterSpacing: '0.06em'}}>période mesurée</div>
            <div style={{fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 92, lineHeight: 1, marginTop: 8, textTransform: t.titreCasse === 'upper' ? 'uppercase' : 'none', ...encre(g, false, 700)}}>Juillet 2026</div>
          </div>
        </Papier>
        <Tampon texte="1 seul mois" debut={tJuil + 14} x={290} y={1225} rot={-7} taille={36} seed={g} />
      </Camera>
      <Son nom="papier" a={0} graine={g} volume={0.6} />
      <Son nom="papier" a={tCoup} graine={g + 6} volume={0.6} />
      <Son nom="scotch" a={tCoup + 16} graine={g} volume={0.4} />
      <Son nom="feutre" a={tEau} graine={g} volume={0.5} />
      <Son nom="papier" a={tMois - 8} graine={g + 3} volume={0.5} />
      <Son nom="tampon" a={tJuil + 14} graine={g} volume={0.55} />
    </AbsoluteFill>
  );
};

// 3. MÉDIANE / MOYENNE — les requêtes rangées de la plus légère à la plus lourde (bandes de papier) : celle du milieu, c'est la médiane ;
// quelques requêtes énormes tirent la moyenne neuf fois plus haut. Répartition illustrative (indiquée à l'écran), calée sur les deux vrais chiffres.
const REQ = [0.08, 0.1, 0.12, 0.15, 0.18, 0.2, 0.22, 0.26, 0.29, 0.31, 0.33, 0.36, 0.4, 0.45, 0.5, 0.56, 0.62, 6.0, 10.2, 16.4, 23.2]; // médiane 0,33 · moyenne 2,9
export const S3Mediane: React.FC<SceneProps> = ({duree, mots, g}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const tMed = quand(mots, 'mediane', 1.8);
  const tMil = quand(mots, 'milieu', 3.0);
  const tZero = quand(mots, 'zero', 3.4);
  const tMoy = quand(mots, 'moyenne', 6.2);
  const tNeuf = quand(mots, 'neuf', 7.2);
  const tLourd = quand(mots, 'lourdes', 8.6);
  const tCode = quand(mots, 'code', 9.6);
  const base = 1130, H = 520, x0 = 84, pas = 44, lb = 34;
  // l'échelle se resserre quand les requêtes géantes arrivent : ce qui paraissait grand devient minuscule
  const pEch = prog(f, tMoy - 10, 26, E.es);
  const max = 0.8 + (23.2 - 0.8) * pEch;
  const n = REQ.length, mil = 10;
  const yMoy = base - (2.9 / max) * H;
  const pMoy = prog(f, tMoy - 2, 26, E.es);
  return (
    <AbsoluteFill>
      <Fond graine={g} />
      <Camera duree={duree} poussee={0.03} graine={g} cadres={[{f: 0, x: 520, y: 900, z: 1.04}, {f: tMoy - 12, x: 548, y: 912, z: 1.0}]}>
        <Source texte="OpenAI · juillet 2026 · Wh par requête" debut={3} />
        <div style={{position: 'absolute', left: 68, top: 250, right: 70}}>
          <Titre texte="Premier piège" debut={0} taille={66} police="doc" casse={false} couleur={t.attenue} graisse={600} interligne={1.2} style={{marginBottom: 18}} />
          <Titre texte="la *médiane*" debut={tMed - 4} taille={150} />
        </div>
        {/* sol tracé à la main */}
        <Souligne w={930} x={70} y={base + 2} debut={2} duree={18} seed={g} couleur={t.texteFond} epaisseur={4} />
        {/* les requêtes, de la plus légère à la plus lourde */}
        {REQ.map((v, i) => {
          const lourde = i >= 17;
          const d = lourde ? tMoy - 6 + (i - 17) * 5 : 8 + i * 1.6 + rnd(i + g) * 3;
          const h = Math.max(7, (v / max) * H) * prog(f, d, lourde ? 20 : 12, E.ressort);
          const tremble = lourde && f > tLourd - 4 ? Math.sin((f - tLourd) / 2.2 + i) * Math.exp(-Math.max(0, f - tLourd) / 16) * 1.6 : 0;
          return <Bande key={i} x={x0 + i * pas} y={base - h} w={lb} h={h} couleur={i === mil && f >= tMil - 2 ? t.accent : lourde ? '#C9CDD4' : t.papier} graine={g + i} rot={(rnd(i + g + 9) - 0.5) * 1.4 + tremble} />;
        })}
        {/* la requête du milieu */}
        {f >= tMil - 2 && pEch < 0.3 && <Fleche x1={x0 + mil * pas + 130} y1={base - 400} x2={x0 + mil * pas + lb / 2 + 8} y2={base - 240} debut={tMil - 2} duree={12} seed={g + 2} couleur={t.accent} epaisseur={5} />}
        <div style={{position: 'absolute', left: x0 + mil * pas + 60, top: base - 560, opacity: prog(f, tZero - 2, 8) * (1 - pEch)}}>
          <Compteur a={0.33} decimales={2} debut={tZero - 2} duree={16} style={{fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 96, color: t.accent, lineHeight: 1}} />
          <span style={{fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 50, color: t.accent}}> Wh</span>
          <div style={{fontFamily: t.doc, fontSize: 24, color: t.attenue, marginTop: 2}}>LA REQUÊTE DU MILIEU</div>
        </div>
        <div style={{position: 'absolute', left: x0 + mil * pas - 96, top: base - 58, width: 230, textAlign: 'center', fontFamily: t.doc, fontSize: 24, color: t.accent, opacity: prog(f, tMoy + 14, 10)}}>MÉDIANE 0,33</div>
        {/* la moyenne : un trait tiré à la main, bien au-dessus */}
        {pMoy > 0 && <svg width={1080} height={1920} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
          <path d={`M 70,${yMoy + 3} C 300,${yMoy - 5} 620,${yMoy + 6} 1010,${yMoy - 2}`} fill="none" stroke={t.accent2} strokeWidth={7} strokeLinecap="round" strokeDasharray="26 16" pathLength={1000} strokeDashoffset={0} style={{clipPath: `inset(0 ${(1 - pMoy) * 100}% 0 0)`}} />
        </svg>}
        <div style={{position: 'absolute', left: 84, top: yMoy - 290, opacity: prog(f, tMoy, 8)}}>
          <div style={{fontFamily: t.doc, fontSize: 28, color: t.accent2, letterSpacing: '0.04em'}}>MOYENNE</div>
          <Compteur a={2.9} decimales={1} debut={tMoy} duree={24} style={{fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 150, color: t.texteFond, lineHeight: 1}} />
          <span style={{fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 64, color: t.texteFond}}> Wh</span>
        </div>
        <div style={{position: 'absolute', left: 500, top: yMoy - 280, fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 150, color: t.accent, transform: `rotate(-7deg) scale(${prog(f, tNeuf + 2, 12, E.ressort)})`, ...encre(g + 3, false, 700)}}>×9</div>
        {/* les quelques tâches lourdes qui tirent tout vers le haut */}
        <Entourage w={236} h={H + 70} x={x0 + 17 * pas - 30} y={base - H - 40} debut={tLourd - 2} duree={20} seed={g + 5} couleur={t.texteFond} epaisseur={5} />
        <div style={{position: 'absolute', left: 470, top: base - H - 20, width: 330, fontFamily: t.doc, fontSize: 28, lineHeight: 1.25, color: t.texteFond, opacity: prog(f, tCode - 8, 10), textAlign: 'right'}}>quelques tâches lourdes :<br />écrire du code</div>
        <div style={{position: 'absolute', left: 84, top: base + 26, right: 80, fontFamily: t.doc, fontSize: 19, color: t.attenue, opacity: 0.8 * prog(f, 30, 12), letterSpacing: '0.03em'}}>SCHÉMA : RÉPARTITION ILLUSTRATIVE, CALÉE SUR LES 2 CHIFFRES D'OPENAI</div>
      </Camera>
      {[0, 1, 2, 3].map((k) => <Son key={k} nom="papier" a={8 + k * 9} graine={g + k} volume={0.22} />)}
      <Son nom="feutre" a={tMil - 2} graine={g} volume={0.4} />
      <Son nom="clic" a={tZero} graine={g} volume={0.4} />
      <Son nom="papier" a={tMoy - 8} graine={g + 7} volume={0.45} />
      <Son nom="feutre" a={tMoy - 2} graine={g + 2} volume={0.45} />
      <Son nom="clic" a={tNeuf + 2} graine={g + 4} volume={0.5} />
      <Son nom="feutre" a={tLourd - 2} graine={g + 6} volume={0.4} />
    </AbsoluteFill>
  );
};

// 4. L'EAU — deux gouttes, puis la douche : 30 000 000 barré → 5 000
export const S4Eau: React.FC<SceneProps> = ({duree, mots, g}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const tRefr = quand(mots, 'refroidit', 2.4);
  const tProd = quand(mots, 'produire', 4.6);
  const tElec = quand(mots, 'electricite', 5.2);
  const tMoy = quand(mots, 'moyenne', 6.4);
  const tTrente = quand(mots, 'trente', 8.2);
  const tCinq = quand(mots, 'cinq', 10.6);
  const bascule = tTrente - 14;
  const pB = prog(f, bascule, 22, E.es);
  const ph = usePhotos();
  return (
    <AbsoluteFill>
      <Fond graine={g} />
      <Camera duree={duree} poussee={0.03} graine={g}>
        <Source texte="OpenAI · AFP · calcul Machinal" debut={3} />
        {/* partie 1 : les gouttes (glisse vers le haut au moment de la bascule) */}
        <AbsoluteFill style={{transform: `translateY(${-pB * 1600}px)`}}>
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
          {/* ce que ces deux eaux désignent, en vrai : le refroidissement sur le toit d'un data center, les tours d'une centrale */}
          {ph.toit && <PhotoCollage photo={{...ph.toit, point: [40, 45]}} x={84} y={1062} w={370} h={228} rot={-2.6} debut={tRefr + 10} depuis="gauche" marge={14} bichro scotch={false} />}
          {ph.tours && <PhotoCollage photo={{...ph.tours, point: [62, 40]}} x={590} y={1082} w={390} h={214} rot={2.2} debut={tProd + 12} depuis="droite" marge={14} bichro scotch={false} />}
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
      {plan('electricite', 'lignes-electriques') && <InsertFilme fichier={plan('electricite', 'lignes-electriques')!} debut={tElec - 4} duree={30} depart={0.4} />}
      <Son nom="clic" a={tRefr} graine={g} volume={0.4} />
      <Son nom="papier" a={tRefr + 10} graine={g + 8} volume={0.4} />
      <Son nom="papier" a={tProd + 12} graine={g + 9} volume={0.4} />
      <Son nom="feutre" a={tProd - 6} graine={g} volume={0.35} />
      <Son nom="whoosh" a={bascule} graine={g} volume={0.4} />
      <Son nom="riser" a={Math.max(0, tCinq - 60)} graine={g + 1} volume={0.28} />
      <Son nom="feutre" a={tCinq - 12} graine={g + 3} volume={0.5} />
      <Son nom="impact" a={tCinq} graine={g + 1} volume={0.6} />
      <Son nom="feutre" a={tCinq + 14} graine={g + 5} volume={0.4} />
    </AbsoluteFill>
  );
};

// 5. HORS DU CALCUL — trois tirages légendés reçoivent chacun leur tampon « non compté » ; puis tout glisse et l'anneau « un quart » se trace
export const S5HorsCalcul: React.FC<SceneProps> = ({duree, mots, g}) => {
  const t = useTheme();
  const f = useCurrentFrame();
  const ph = usePhotos();
  const items = [
    {txt: "L'entraînement des modèles", m: 'entrainement', d: 2.6, photo: ph.eemshaven, pt: [45, 55] as [number, number]},
    {txt: 'La fabrication des puces', m: 'fabrication', d: 4.0, photo: ph.wafer, pt: [55, 50] as [number, number]},
    {txt: 'La construction des data centers', m: 'construction', d: 5.4, photo: ph.ashburn, pt: [40, 60] as [number, number]},
  ];
  const tQuart = quand(mots, 'quart', 8.2);
  const tEtude = quand(mots, 'etude', 7.0);
  const pB = prog(f, tEtude - 10, 24, E.es);
  const pr = prog(f, tQuart - 4, 30, E.es) * 0.27;
  const R = 200, C = 2 * Math.PI * R;
  return (
    <AbsoluteFill>
      <Fond graine={g} />
      <Camera duree={duree} poussee={0.03} graine={g}>
        <Source texte="OpenAI · AFP · Next" debut={3} />
        <div style={{position: 'absolute', left: 68, top: 250}}>
          <Titre texte="Deuxième piège" debut={0} taille={66} police="doc" casse={false} couleur={t.attenue} graisse={600} interligne={1.2} style={{marginBottom: 18}} />
          <Titre texte="Hors du *calcul*" debut={6} taille={150} />
        </div>
        {/* partie 1 : les trois oublis, chacun avec sa photo */}
        <AbsoluteFill style={{transform: `translate(${-pB * 1150}px, ${pB * 40}px) rotate(${-pB * 5}deg)`}}>
          {items.map((it, i) => {
            const d = quand(mots, it.m, it.d) - 4;
            const gauche = i % 2 === 0;
            const y = 545 + i * 222;
            return (
              <React.Fragment key={i}>
                {it.photo && <PhotoCollage photo={{...it.photo, point: it.pt}} x={gauche ? 64 : 676} y={y} w={340} h={220} rot={[-3, 2.4, -1.8][i]} debut={d - 4} depuis={gauche ? 'gauche' : 'droite'} marge={13} bichro scotch={i === 1} />}
                <Papier x={gauche ? 350 : 80} y={y + 50} w={gauche ? 640 : 640} h={120} rot={[1.4, -1.6, 0.8][i]} debut={d} depuis={gauche ? 'droite' : 'gauche'} scotch={false}>
                  <div style={{padding: '0 34px', height: '100%', display: 'flex', alignItems: 'center', fontFamily: t.texte, fontWeight: 700, fontSize: 43, lineHeight: 1.08}}>{it.txt}</div>
                </Papier>
              </React.Fragment>
            );
          })}
          {/* les tampons, par-dessus tout */}
          {items.map((it, i) => <Tampon key={'t' + i} texte="non compté" debut={quand(mots, it.m, it.d) + 12} x={i % 2 === 0 ? 820 : 250} y={545 + i * 222 + 186} rot={-9 + i * 6} taille={30} seed={g + i} />)}
        </AbsoluteFill>
        {/* partie 2 : l'étude ne couvre qu'un peu plus d'un quart de la capacité de calcul */}
        <AbsoluteFill style={{transform: `translateX(${(1 - pB) * 1200}px)`}}>
          <svg width={2 * R + 80} height={2 * R + 80} style={{position: 'absolute', left: 540 - R - 40, top: 530, overflow: 'visible'}}>
            <circle cx={R + 40} cy={R + 40} r={R} fill="none" stroke={t.texteFond} strokeOpacity={0.16} strokeWidth={70} />
            <circle cx={R + 40} cy={R + 40} r={R} fill="none" stroke={t.accent} strokeWidth={70} strokeDasharray={`${C * pr} ${C}`} transform={`rotate(-90 ${R + 40} ${R + 40})`} />
          </svg>
          <div style={{position: 'absolute', left: 0, right: 0, top: 700, textAlign: 'center', opacity: prog(f, tQuart, 10)}}>
            <div style={{fontFamily: t.titre, fontWeight: t.titreGraisse, fontSize: 150, color: t.accent, lineHeight: 0.95, ...encre(g, false, 800)}}>≈ 1/4</div>
          </div>
          <div style={{position: 'absolute', left: 150, right: 150, top: 1050, textAlign: 'center', fontFamily: t.texte, fontWeight: 600, fontSize: 44, color: t.texteFond, lineHeight: 1.18, opacity: prog(f, tQuart + 6, 12)}}>de sa capacité de calcul couverte par l'étude</div>
        </AbsoluteFill>
      </Camera>
      {items.map((it, i) => {
        const d = quand(mots, it.m, it.d) - 4;
        return (
          <React.Fragment key={i}>
            <Son nom="papier" a={d - 4} graine={g + i} volume={0.45} />
            <Son nom="tampon" a={d + 16} graine={g + i} volume={0.5} />
          </React.Fragment>
        );
      })}
      <Son nom="whoosh" a={tEtude - 10} graine={g} volume={0.3} />
      <Son nom="compteur" a={tQuart - 4} graine={g} volume={0.25} />
      {ph.wafer?.credit && pB < 0.5 && <Credit texte={ph.wafer.credit} x={70} y={1500} debut={quand(mots, 'fabrication', 4.0)} />}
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
      <Fond graine={g} />
      <Camera duree={duree} poussee={0.0} graine={g} cadres={[{f: 0, z: 1.08}, {f: tMult - 4, z: 0.92}]}>
        <Source texte="OpenAI, 2025 · via Axios" debut={3} />
        <svg width={1080} height={1920} style={{position: 'absolute', inset: 0}}>
          {Array.from({length: N}).map((_, i) => {
            const cx = 40 + (i % 22) * 47 + ((Math.floor(i / 22) % 2) * 23), cy = 200 + Math.floor(i / 22) * 47;
            const dist = Math.hypot(cx - 540, cy - 1000) / 1100;
            const a = prog(f, tMult - 2 + dist * 22 + rnd(i) * 6, 10, E.sortie);
            if (a <= 0 || (cx < 760 && cy > 270 && cy < 760)) return null; // les gouttes contournent le chiffre
            return <circle key={i} cx={cx} cy={cy} r={6 * a} fill={t.accent} opacity={0.35 + 0.4 * rnd(i + 3)} />;
          })}
        </svg>
        <div style={{position: 'absolute', left: 64, top: 300, right: 60, padding: '10px 0'}}>
          <div style={{display: 'inline-block', padding: '0 16px 10px 4px'}}>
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
      <Fond graine={g} />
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
      <Fond graine={g} />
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

// Scènes 5 et 7 : version avec personnages dessinés (src/personnages/scenes_eau.tsx) ; S5HorsCalcul et S7Nuance restent disponibles.
export const SCENES_EAU: Record<string, React.FC<SceneProps>> = {s1: S1Accroche, s2: S2Document, s3: S3Mediane, s4: S4Eau, s5: EauIngenieur, s6: S6Echelle, s7: EauRiverains, s8: S8Chute};
