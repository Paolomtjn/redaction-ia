"""Fabrique les textures maison de Machinal (grain animé, papier, papier journal). Création originale."""
import numpy as np
from PIL import Image, ImageFilter
import os
D = os.path.join(os.path.dirname(__file__), '..', 'public', 'textures')
rng = np.random.default_rng(7)
# Grain : 8 images 540x960 (agrandies à l'écran), bruit gaussien légèrement flou (grain argentique, pas numérique)
for i in range(8):
    n = rng.normal(0.5, 0.22, (960, 540))
    im = Image.fromarray((np.clip(n, 0, 1) * 255).astype(np.uint8), 'L').filter(ImageFilter.GaussianBlur(0.6))
    im.save(f'{D}/grain-{i}.png')
# Papier : fibres + marbrure basse fréquence, 1024x1024
def bruit_bas(taille, echelle):
    p = rng.normal(0, 1, (taille // echelle + 2, taille // echelle + 2))
    im = Image.fromarray(((p - p.min()) / (p.max() - p.min()) * 255).astype(np.uint8)).resize((taille, taille), Image.BICUBIC)
    return np.asarray(im, dtype=np.float32) / 255
T = 1024
base = 0.55 * bruit_bas(T, 64) + 0.3 * bruit_bas(T, 16) + 0.15 * bruit_bas(T, 4)
fib = np.zeros((T, T), np.float32)
for _ in range(2600):  # fibres
    x, y = rng.integers(0, T, 2); L = rng.integers(8, 40); a = rng.uniform(0, np.pi)
    for t in range(L):
        xx = int(x + t * np.cos(a)) % T; yy = int(y + t * np.sin(a)) % T
        fib[yy, xx] += rng.uniform(0.2, 0.6)
fib = np.asarray(Image.fromarray((np.clip(fib, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255
grain = rng.normal(0, 1, (T, T)) * 0.5
v = 0.5 + (base - 0.5) * 0.5 - fib * 0.35 + grain * 0.08
Image.fromarray((np.clip(v, 0, 1) * 255).astype(np.uint8), 'L').save(f'{D}/papier.png')
# Trame d'impression (points de demi-teinte) pour les fonds pleins
T2 = 512
yy, xx = np.mgrid[0:T2, 0:T2]
pas = 6
d = np.hypot((xx % pas) - pas / 2, (yy % pas) - pas / 2)
tr = (d < 1.1).astype(np.float32) * 0.6 + bruit_bas(T2, 32) * 0.4
Image.fromarray((np.clip(tr, 0, 1) * 255).astype(np.uint8), 'L').save(f'{D}/trame.png')
print('ok')
