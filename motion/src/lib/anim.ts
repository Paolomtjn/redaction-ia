import {Easing, interpolate} from 'remotion';

// Courbes : jamais linéaires. "sortie" = décélération douce, "entree" = accélération, "es" = les deux.
export const E = {
  sortie: Easing.bezier(0.16, 1, 0.3, 1), // expo-out
  doux: Easing.bezier(0.33, 1, 0.68, 1), // cubic-out
  es: Easing.bezier(0.65, 0, 0.35, 1), // cubic-in-out
  entree: Easing.bezier(0.32, 0, 0.67, 0),
  ressort: Easing.bezier(0.34, 1.56, 0.64, 1), // léger dépassement
  feutre: Easing.bezier(0.45, 0.05, 0.25, 1), // geste de la main : départ hésitant, fin franche
};

export const prog = (f: number, debut: number, duree: number, ease = E.sortie) =>
  interpolate(f, [debut, debut + duree], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});

export const mix = (a: number, b: number, t: number) => a + (b - a) * t;

// Aléatoire déterministe (même rendu à chaque fois)
export const rnd = (seed: number) => {
  let s = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
  return s - Math.floor(s);
};

export const formatNombre = (n: number, decimales = 0) =>
  n.toLocaleString('fr-FR', {minimumFractionDigits: decimales, maximumFractionDigits: decimales}).replace(/ | /g, ' ');
