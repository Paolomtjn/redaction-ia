import {loadFont} from '@remotion/fonts';
import {staticFile} from 'remotion';
// Polices des 3 pistes (toutes SIL OFL 1.1, voir video/polices/machinal/POLICES.md et CREDITS.md)
const P: [string, string, string?][] = [
  ['Machinal Titre A', 'BigShoulders-VF.ttf', '100 900'],
  ['Machinal Texte A', 'FamiljenGrotesk-VF.ttf', '400 700'],
  ['Machinal Doc A', 'MartianMono-VF.ttf', '100 800'],
  ['Machinal Titre B', 'Gloock-Regular.ttf'],
  ['Machinal Texte B', 'Newsreader-VF.ttf', '200 800'],
  ['Machinal Doc B', 'Compagnon-Roman.otf'],
  ['Machinal Titre C', 'LeMurmure-Regular.otf'],
  ['Machinal Texte C', 'AtkinsonHyperlegibleNext-VF.ttf', '200 800'],
  ['Machinal Doc C', 'NectoMono-Regular.otf'],
];
let fait = false;
export const chargerPolices = () => {
  if (fait) return; fait = true;
  for (const [family, f, weight] of P) loadFont({family, url: staticFile('polices/' + f), weight: weight || '400'}).catch(() => {});
};
