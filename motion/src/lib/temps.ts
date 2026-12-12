import {MotT} from '../components/soustitres';
const norm = (s: string) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]/g, '');
// Frame (dans la scène) où un mot est prononcé ; sinon la valeur par défaut (en secondes)
export const quand = (mots: MotT[] | undefined, motif: string, defautS: number, fps = 30, n = 1) => {
  if (mots) {
    const cible = norm(motif);
    let k = 0;
    for (const m of mots) if (norm(m.mot).startsWith(cible) && ++k === n) return Math.round(m.debut * fps);
  }
  return Math.round(defautS * fps);
};
export const finDe = (mots: MotT[] | undefined, motif: string, defautS: number, fps = 30) => {
  if (mots) { const cible = norm(motif); for (const m of mots) if (norm(m.mot).startsWith(cible)) return Math.round(m.fin * fps); }
  return Math.round(defautS * fps);
};
