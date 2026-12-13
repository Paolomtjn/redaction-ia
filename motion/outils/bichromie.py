"""Bichromie tramée Machinal : transforme une photo en impression deux couleurs (encre bleu nuit sur papier blanc cassé,
ou encre bleu nuit + aplat jaune), avec une vraie trame de demi-teintes à 45° et un léger défaut de repérage.

    python outils/bichromie.py photo.jpg [sortie.jpg] [--pas 7] [--jaune] [--largeur 1400]
"""
import sys, numpy as np
from PIL import Image, ImageOps, ImageFilter, ImageChops

def trame(gris: np.ndarray, pas: float, angle: float) -> np.ndarray:
    """gris : 0 (noir) → 1 (blanc). Renvoie la couverture d'encre (0..1) en points ronds."""
    h, w = gris.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = np.deg2rad(angle)
    u = (xx * np.cos(a) + yy * np.sin(a)) / pas; v = (-xx * np.sin(a) + yy * np.cos(a)) / pas
    d = np.hypot(u - np.round(u), v - np.round(v))
    ton = 1 - gris
    rayon = np.sqrt(np.clip(ton, 0, 1) / np.pi) * 1.12
    return np.clip((rayon - d) * pas / 1.3, 0, 1)

def bichromie(src, dst, pas=7.0, jaune=False, largeur=1400):
    im = Image.open(src).convert('RGB')
    if im.width > largeur: im = im.resize((largeur, round(im.height * largeur / im.width)), Image.LANCZOS)
    S = 2
    g = ImageOps.autocontrast(ImageOps.grayscale(im), cutoff=1).resize((im.width * S, im.height * S), Image.BICUBIC)
    gris = np.asarray(g, np.float32) / 255
    gris = np.clip((gris - 0.5) * 1.15 + 0.52, 0, 1) ** 0.9
    rng = np.random.default_rng(3)
    papier = np.array([242, 241, 236], np.float32); bleu = np.array([16, 36, 63], np.float32); jau = np.array([238, 255, 65], np.float32)
    out = np.ones(gris.shape + (3,), np.float32) * papier
    if jaune:  # aplat jaune sur les lumières moyennes, décalé (repérage)
        cj = ((gris > 0.40) & (gris < 0.93)).astype(np.float32) * 0.92
        cj = np.asarray(Image.fromarray((cj * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2 * S)), np.float32) / 255
        cj = (cj > 0.5).astype(np.float32) * 0.92
        cj = np.roll(cj, (3 * S, 2 * S), (0, 1))
        out = out * (1 - cj[..., None]) + jau * cj[..., None]
    cb = trame(gris, pas * S, 45)
    cb *= 0.93 + 0.07 * rng.random(gris.shape, dtype=np.float32)            # encre un peu inégale
    out = out * (1 - cb[..., None]) + bleu * cb[..., None]
    res = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((im.width, im.height), Image.LANCZOS)
    res.save(dst, quality=90)
    return dst

if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    opt = sys.argv[1:]
    pas = float(opt[opt.index('--pas') + 1]) if '--pas' in opt else 7.0
    larg = int(opt[opt.index('--largeur') + 1]) if '--largeur' in opt else 1400
    dst = a[1] if len(a) > 1 else a[0].rsplit('.', 1)[0] + '-bichro.jpg'
    print(bichromie(a[0], dst, pas, '--jaune' in opt, larg))
