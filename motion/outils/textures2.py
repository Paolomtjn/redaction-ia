"""Matières d'impression de la DA Rotative (session 3) : trame de demi-teintes en vignette, masque d'encre
(manques et picots des aplats), poussières. Complète les vraies matières photographiées de public/matieres/."""
import numpy as np, os
from PIL import Image, ImageFilter
D = os.path.join(os.path.dirname(__file__), '..', 'public', 'textures')
rng = np.random.default_rng(11)

def bruit(h, w, echelle):
    p = rng.normal(0, 1, (h // echelle + 2, w // echelle + 2)).astype(np.float32)
    im = Image.fromarray(p).resize((w, h), Image.BICUBIC)
    a = np.asarray(im); return (a - a.min()) / (a.max() - a.min())

# 1. Trame en vignette : vraie demi-teinte (points à 45°, plus gros vers les bords), à la place d'un dégradé lisse
S = 2; W, H = 1080 * S, 1920 * S
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
cx, cy = W / 2, H * 0.46
dist = np.hypot((xx - cx) / (W * 0.62), (yy - cy) / (H * 0.60))
ton = np.clip((dist - 0.55) / 0.75, 0, 1) ** 1.25 * 0.78          # densité d'encre voulue (0 au centre)
ton += (bruit(H, W, 240 * S) - 0.5) * 0.10 * (ton > 0.01)          # la limite n'est pas un cercle parfait
pas = 9.0 * S
a = np.pi / 4
u = (xx * np.cos(a) + yy * np.sin(a)) / pas; v = (-xx * np.sin(a) + yy * np.cos(a)) / pas
d = np.hypot(u - np.round(u), v - np.round(v))                     # distance au centre du point (0..0.707)
rayon = np.sqrt(np.clip(ton, 0, 1) / np.pi) * 1.08                 # aire du point = ton
alpha = np.clip((rayon - d) * pas / 1.5, 0, 1)
alpha = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).resize((1080, 1920), Image.LANCZOS))
rgba = np.zeros((1920, 1080, 4), np.uint8); rgba[..., :3] = (7, 17, 32); rgba[..., 3] = alpha
Image.fromarray(rgba).save(f'{D}/trame-vignette.png', optimize=True)

# 2. Masque d'encre : aplat imprimé imparfait (densité inégale, picots sans encre, pétouilles)
T = 1024
dens = 0.90 + 0.10 * bruit(T, T, 90)                                # nuages de densité
fin = bruit(T, T, 2) * 0.6 + bruit(T, T, 5) * 0.4
picots = (fin > 0.80).astype(np.float32)                           # petits manques
picots = np.asarray(Image.fromarray((picots * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255
m = np.clip(dens - picots * 0.55 - (bruit(T, T, 1) - 0.5) * 0.10, 0, 1)
rgba = np.zeros((T, T, 4), np.uint8); rgba[..., :3] = 255; rgba[..., 3] = (m * 255).astype(np.uint8)
Image.fromarray(rgba).save(f'{D}/encre-masque.png', optimize=True)
# version « encre sèche » plus marquée (tampons, gros chiffres)
m2 = np.clip(dens - picots * 0.9 - (bruit(T, T, 3) > 0.9) * 0.5, 0, 1)
rgba[..., 3] = (m2 * 255).astype(np.uint8)
Image.fromarray(rgba).save(f'{D}/encre-seche.png', optimize=True)

# 3. Trame de points régulière fine, en alpha (ombres des aplats, photos) : 3 densités
for nom, ton_c in (('trame-20', 0.20), ('trame-40', 0.40), ('trame-60', 0.60)):
    T2 = 360; S2 = 4; n = T2 * S2
    y2, x2 = np.mgrid[0:n, 0:n].astype(np.float32)
    p2 = n / 30.0 / np.sqrt(2)                                      # raccordable : 30 cellules en diagonale
    u = (x2 + y2) / (p2 * np.sqrt(2)); v = (y2 - x2) / (p2 * np.sqrt(2))
    d2 = np.hypot(u - np.round(u), v - np.round(v))
    al = np.clip((np.sqrt(ton_c / np.pi) - d2) * p2 / 1.5, 0, 1)
    al = np.asarray(Image.fromarray((al * 255).astype(np.uint8)).resize((T2, T2), Image.LANCZOS))
    r = np.zeros((T2, T2, 4), np.uint8); r[..., 3] = al
    Image.fromarray(r).save(f'{D}/{nom}.png', optimize=True)

# 4. Poussières et poils (8 images, quelques éclats par image : passent une fraction de seconde, comme sur une pellicule ou un banc-titre)
for i in range(8):
    im = np.zeros((960, 540), np.float32)
    for _ in range(rng.integers(1, 5)):
        x, y = rng.integers(0, 540), rng.integers(0, 960)
        r = rng.uniform(0.6, 1.8)
        y0, x0 = np.mgrid[0:960, 0:540]
        im += np.clip(1.2 - np.hypot(x0 - x, y0 - y) / r, 0, 1)
    if rng.random() < 0.5:                                          # un poil courbe
        x, y, ang = rng.uniform(40, 500), rng.uniform(40, 920), rng.uniform(0, 6.28)
        for t in range(rng.integers(18, 60)):
            ang += rng.normal(0, 0.12); x += np.cos(ang) * 0.8; y += np.sin(ang) * 0.8
            if 1 < x < 538 and 1 < y < 958: im[int(y), int(x)] = 1
    al = np.asarray(Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5)))
    r = np.zeros((960, 540, 4), np.uint8); r[..., :3] = 235 if i % 3 else 10; r[..., 3] = al
    Image.fromarray(r).save(f'{D}/poussiere-{i}.png', optimize=True)
print('ok')
