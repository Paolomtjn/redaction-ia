import {MotT} from '../components/soustitres';
const norm = (s: string) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]/g, '');
// La vraie voix est transcrite avec des chiffres (« 5 000 », « 0,33 ») là où la narration les écrit en lettres : on accepte les deux.
const ALIAS: Record<string, string[]> = {cinq: ['5'], trente: ['30'], zero: ['0'], neuf: ['9'], quinze: ['15'], seize: ['16'], quarante: ['42', '41'], cinquante: ['56'], quatre: ['4'], sept: ['7'], dix: ['10'],};
const colle = (mot: string, cible: string) => { const m = norm(mot); return m.startsWith(cible) || (ALIAS[cible] || []).some((a) => m.startsWith(a)); };
// Frame (dans la scène) où un mot est prononcé ; sinon la valeur par défaut (en secondes)
export const quand = (mots: MotT[] | undefined, motif: string, defautS: number, fps = 30, n = 1) => {
  if (mots) {
    const cible = norm(motif);
    let k = 0;
    for (const m of mots) if (colle(m.mot, cible) && ++k === n) return Math.round(m.debut * fps);
  }
  return Math.round(defautS * fps);
};
export const finDe = (mots: MotT[] | undefined, motif: string, defautS: number, fps = 30) => {
  if (mots) { const cible = norm(motif); for (const m of mots) if (colle(m.mot, cible)) return Math.round(m.fin * fps); }
  return Math.round(defautS * fps);
};
