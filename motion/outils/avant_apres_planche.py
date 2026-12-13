"""Planche « avant / après » : mêmes instants de deux rendus, côte à côte.
    python outils/avant_apres_planche.py avant.mp4 apres.mp4 sortie.jpg 7.2 16.0 56.5 [--titres "Avant" "Après"]"""
import subprocess, sys, tempfile, os
from PIL import Image, ImageDraw, ImageFont
a = [x for x in sys.argv[1:]]
tit = ['AVANT', 'APRÈS']
if '--titres' in a: i = a.index('--titres'); tit = a[i + 1:i + 3]; a = a[:i]
avant, apres, sortie, *temps = a
L = 540; H = 960; M = 14; BANDE = 64
pl = Image.new('RGB', (M + len(temps) * (L + M), 2 * (H + BANDE) + M), '#0A1729')
d = ImageDraw.Draw(pl)
pol = os.path.join(os.path.dirname(__file__), '..', 'public', 'polices')
f = None
for nom in os.listdir(pol) if os.path.isdir(pol) else []:
    if 'BigShoulders' in nom.replace(' ', '') or 'Big' in nom:
        try: f = ImageFont.truetype(os.path.join(pol, nom), 44); break
        except Exception: pass
f = f or ImageFont.load_default()
for r, (video, titre) in enumerate(((avant, tit[0]), (apres, tit[1]))):
    y0 = r * (H + BANDE)
    d.text((M + 6, y0 + 8), titre, fill='#EEFF41' if r else '#8FA3BF', font=f)
    for c, t in enumerate(temps):
        tmp = tempfile.mktemp(suffix='.png')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', t, '-i', video, '-frames:v', '1', '-vf', f'scale={L}:{H}', tmp], check=True)
        pl.paste(Image.open(tmp), (M + c * (L + M), y0 + BANDE)); os.remove(tmp)
pl.save(sortie, quality=88)
print(sortie, pl.size)
