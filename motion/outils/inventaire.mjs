// Inventaire des vraies matières disponibles (textures photographiées, sons réels, plans filmés).
// Ordre de priorité : ce que Paolo dépose dans ~/media-ia/matieres et ~/media-ia/broll (copié dans public/paolo/, hors git)
// > bibliothèques libres de public/matieres, public/sons/reels, public/broll > matières fabriquées par code.
// Écrit src/inventaire.json, lu par les composants. Lancé par preparer.mjs avant chaque rendu.
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
const racine = path.join(path.dirname(new URL(import.meta.url).pathname), '..');
const pub = path.join(racine, 'public');
const IMG = /\.(jpe?g|png|webp)$/i, SON = /\.(wav|mp3|m4a|aif+c?)$/i, VID = /\.(mp4|mov|m4v|webm)$/i;
const lister = (d, re) => (fs.existsSync(d) ? fs.readdirSync(d).filter((f) => re.test(f) && !f.startsWith('.')).sort() : []);
// 1. copie des dépôts de Paolo (images redimensionnées plus tard par outils/matieres_paolo.py si besoin)
const copier = (src, dst, re) => {
  if (!fs.existsSync(src)) return;
  for (const f of lister(src, re)) {
    fs.mkdirSync(dst, {recursive: true});
    const a = path.join(src, f), b = path.join(dst, f.toLowerCase().replace(/\s+/g, '-'));
    if (!fs.existsSync(b) || fs.statSync(a).mtimeMs > fs.statSync(b).mtimeMs) fs.copyFileSync(a, b);
  }
};
const home = os.homedir();
copier(path.join(home, 'media-ia/matieres'), path.join(pub, 'paolo/matieres'), IMG);
copier(path.join(home, 'media-ia/broll/sons'), path.join(pub, 'paolo/sons'), /\.(wav|mp3|m4a)$/i);
copier(path.join(home, 'media-ia/broll'), path.join(pub, 'paolo/broll'), /\.(mp4|m4v)$/i);
// 2. classement par famille d'après le début du nom de fichier (papier-1.jpg, scotch-2.png, feutre-3.wav…)
const familles = (dossiers, re) => {
  const out = {};
  for (const rel of dossiers) { // du plus prioritaire au moins prioritaire : une famille déjà trouvée n'est pas remplacée
    const fam = {};
    for (const f of lister(path.join(pub, rel), re)) {
      const k = f.toLowerCase().replace(/\.[a-z0-9]+$/, '').replace(/[-_ ]?\d+$/, '');
      (fam[k] ||= []).push(`${rel}/${f}`);
    }
    for (const k of Object.keys(fam)) if (!out[k]) out[k] = fam[k];
  }
  return out;
};
const inv = {
  matieres: familles(['paolo/matieres', 'matieres'], IMG),
  sons: familles(['paolo/sons', 'sons/reels'], SON),
  broll: familles(['paolo/broll', 'broll/archives'], VID),
};
fs.writeFileSync(path.join(racine, 'src', 'inventaire.json'), JSON.stringify(inv, null, 1));
if (process.argv[1].endsWith('inventaire.mjs')) console.log(Object.entries(inv).map(([k, v]) => `${k} : ${Object.keys(v).length} familles (${Object.values(v).flat().length} fichiers)`).join(' · '));
