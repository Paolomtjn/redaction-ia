// Prépare les « props » d'une vidéo : plan des scènes calé sur la voix et sur les temps de la musique.
// Usage : node outils/preparer.mjs <video> [--piste rotative] [--sans-voix]
// Lit : videos/<video>.json (réglages), videos/<video>.narration.json, public/voix/<video>/segments.json (si la voix existe), public/musique/musique.json
// Écrit : props/<video>.json
import fs from 'node:fs';
import path from 'node:path';

const ici = path.dirname(new URL(import.meta.url).pathname);
const racine = path.join(ici, '..');
const nom = process.argv[2];
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const sansVoix = process.argv.includes('--sans-voix');
const FPS = 30;
const reglages = JSON.parse(fs.readFileSync(path.join(racine, 'videos', nom + '.json'), 'utf8'));
const narration = JSON.parse(fs.readFileSync(path.join(racine, 'videos', nom + '.narration.json'), 'utf8'));
// --voix vraie : la vraie voix de Paolo (public/voix-vraie/<video>/, découpée par video/voix_vraie.py), montée exactement comme la voix reconstruite
const vraie = arg('--voix') === 'vraie';
const variante = arg('--voix'); // vraie | tons (voix reconstruite réglée phrase par phrase)
const dossierVoix = variante ? 'voix-' + variante : 'voix';
const fSeg = path.join(racine, 'public', dossierVoix, nom, 'segments.json');
await import('./inventaire.mjs');
let segments;
const avecVoix = !sansVoix && fs.existsSync(fSeg);
if (avecVoix) {
  segments = JSON.parse(fs.readFileSync(fSeg, 'utf8')).map((s) => ({...s, fichier: `${dossierVoix}/${nom}/${path.basename(s.fichier)}`}));
} else {
  // Sans voix : durée estimée à 2,4 mots/s, mots répartis régulièrement (le texte à l'écran porte le récit)
  segments = narration.map((n) => {
    const mots = n.texte.split(/\s+/);
    const duree = mots.length / 2.4;
    return {id: n.id, duree, mots: mots.map((m, i) => ({mot: m, debut: (i * duree) / mots.length, fin: ((i + 0.9) * duree) / mots.length}))};
  });
}
// Musique
const musiques = fs.existsSync(path.join(racine, 'public/musique/musique.json')) ? JSON.parse(fs.readFileSync(path.join(racine, 'public/musique/musique.json'), 'utf8')) : [];
const mus = musiques.find((m) => m.fichier.includes(arg('--musique', reglages.musique || ''))) || musiques[0];
const beats = mus?.beats || [];
// chaque musique ramenée à -25 LUFS avant le mixage (le piano est très doux, « Stay the Course » plus fort)
const gainMus = mus?.lufs ? Math.min(2.5, Math.pow(10, (-25 - mus.lufs) / 20)) : 1;
const debutMusique = reglages.musiqueDebut || 0;
// Plan : chaque scène = sa voix + une respiration ; la scène suivante démarre sur un temps de la musique (si proche)
const respiration = reglages.respiration ?? 0.5;
let t = reglages.attaque ?? 0.25; // la voix démarre presque tout de suite (les 3 premières secondes décident de tout)
const plan = [];
segments.forEach((s, i) => {
  const debut = Math.round(t * FPS);
  let fin = t + s.duree + respiration + (reglages.pauses?.[s.id] || 0);
  if (beats.length && i < segments.length - 1) {
    const bt = beats.map((b) => b - debutMusique).find((b) => b >= fin - 0.12 && b <= fin + 0.45);
    if (bt) fin = bt;
  }
  plan.push({id: s.id, debut, duree: Math.round(fin * FPS) - debut, transition: reglages.transitions?.[s.id] || (i ? 'zoom' : 'coupe')});
  t = fin;
});
const finDuree = Math.round((reglages.finDuree || 2.6) * FPS);
const total = Math.round(t * FPS) + finDuree;
// Silences : une demi-seconde de musique coupée avant les chiffres forts
const silences = [];
for (const [sid, mot] of reglages.silences || []) {
  const sc = plan.find((p) => p.id === sid), s = segments.find((x) => x.id === sid);
  const m = s?.mots.find((w) => w.mot.toLowerCase().startsWith(mot));
  if (sc && m) silences.push(sc.debut + Math.round(m.debut * FPS));
}
// Photos libres de droits : videos/<video>.json → "photos": {"cle": "s2-a"} ; métadonnées et crédits lus dans public/photos/<video>/photos.json (outils/photos.py)
const photos = {}; const creditsPhotos = [];
const fPhotos = path.join(racine, 'public', 'photos', nom, 'photos.json');
if (reglages.photos && fs.existsSync(fPhotos)) {
  const {execFileSync} = await import('node:child_process');
  const cands = Object.values(JSON.parse(fs.readFileSync(fPhotos, 'utf8')).scenes).flatMap((sc) => sc.candidats || []);
  for (const [cle, base] of Object.entries(reglages.photos)) {
    const c = cands.find((x) => path.basename(x.fichier).replace(/\.[a-z]+$/, '') === base);
    if (!c) { console.warn('photo introuvable : ' + base); continue; }
    const dossier = path.join(racine, 'public', 'photos', nom);
    const bichro = path.join(dossier, base + '-bichro.jpg');
    if (!fs.existsSync(bichro)) execFileSync(path.join(process.env.HOME, 'media-ia/.venv/bin/python'), [path.join(racine, 'outils/bichromie.py'), path.join(racine, 'public', c.fichier), bichro]);
    const ex = (suf) => (fs.existsSync(path.join(dossier, base + suf)) ? `photos/${nom}/${base}${suf}` : undefined);
    photos[cle] = {fichier: c.fichier, bichro: `photos/${nom}/${base}-bichro.jpg`, sujet: ex('-sujet.png'), fond: ex('-fond.jpg'), credit: c.attribution_requise ? c.credit_court : undefined, l: c.largeur_fichier, h: c.hauteur_fichier};
    creditsPhotos.push(`${c.credit_court}${c.famille === 'by-sa' || c.famille === 'by' ? ' (recadrée et retraitée)' : ''}`);
  }
}
const props = {
  piste: arg('--piste', reglages.piste || 'rotative'),
  scenesDe: reglages.scenesDe,
  segments: segments.map((s) => (avecVoix ? s : {...s, fichier: undefined, mots: []})),
  plan, total, finDuree,
  musique: mus ? {fichier: 'musique/' + mus.fichier, volume: gainMus * (avecVoix ? reglages.musiqueVolume ?? 0.26 : 0.5), sousVoix: gainMus * (reglages.musiqueSousVoix ?? 0.07), debut: Math.round(debutMusique * FPS)} : undefined,
  motsCles: reglages.motsCles || [],
  silences,
  sources: reglages.sources,
  mentionVoix: avecVoix && !vraie,
  voix: avecVoix ? (vraie ? 'vraie' : 'reconstruite') : 'aucune',
  donnees: reglages.donnees,
  photos, creditsPhotos: [...new Set(creditsPhotos)],
};
fs.mkdirSync(path.join(racine, 'props'), {recursive: true});
const sortie = path.join(racine, 'props', `${nom}${arg('--piste') ? '-' + arg('--piste') : ''}${variante ? '-' + variante : ''}.json`);
fs.writeFileSync(sortie, JSON.stringify(props, null, 1));
console.log(`${sortie} : ${(total / FPS).toFixed(1)} s, ${plan.length} scènes, voix=${avecVoix}, musique=${mus?.fichier || 'aucune'}`);
