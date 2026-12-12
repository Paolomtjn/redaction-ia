#!/usr/bin/env python3
"""Banque de design sonore de Machinal : synthèse numpy/scipy, création originale.

Usage :
    uv run --with numpy --with scipy --with matplotlib python motion/outils/sons.py \
        [--sortie motion/public/sons] [--controle ../travail/sons]

Tous les sons sont fabriqués ici (aucun échantillon externe) : bruit rose filtré,
modes résonants amortis, enveloppes, granulaire, puis passage dans UNE même
réverbération de pièce (réponse impulsionnelle générée, graine fixe) pour que la
banque sonne comme un seul lieu. Chaque son est normalisé à -6 dBFS crête
(room-tone : -36 dBFS RMS), avec fondus (5 ms en entrée, 20 ms en sortie), puis écrit en WAV 48 kHz
stéréo 16 bits (dither TPDF). Résultat déterministe (graines fixes).
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48_000
CRETE_DB = -6.0
FONDU_S = 0.005


# ---------------------------------------------------------------- outils de base
def secondes(n: float) -> int:
    return int(round(n * SR))


def bruit_rose(n: int, rng: np.random.Generator) -> np.ndarray:
    """Bruit rose (1/f) par mise en forme spectrale. Circulaire : boucle sans couture."""
    spec = rng.normal(size=n // 2 + 1) + 1j * rng.normal(size=n // 2 + 1)
    f = np.fft.rfftfreq(n, 1 / SR)
    f[0] = f[1]
    spec /= np.sqrt(f)
    x = np.fft.irfft(spec, n)
    return x / (np.std(x) + 1e-12)


def bruit_blanc(n: int, rng: np.random.Generator) -> np.ndarray:
    return rng.normal(size=n)


def passe_bande(x, lo, hi, ordre=2):
    sos = signal.butter(ordre, [lo, hi], btype="bandpass", fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=-1)


def passe_bas(x, fc, ordre=2):
    sos = signal.butter(ordre, fc, btype="lowpass", fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=-1)


def passe_haut(x, fc, ordre=2):
    sos = signal.butter(ordre, fc, btype="highpass", fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=-1)


def filtre_glissant(x: np.ndarray, fc: np.ndarray, largeur_oct: float, plafond=6000.0) -> np.ndarray:
    """Passe-bande gaussien (en octaves) dont la fréquence centrale suit fc(t), via STFT."""
    nper = 1024
    f, t, Z = signal.stft(x, fs=SR, nperseg=nper, noverlap=nper * 3 // 4, boundary="even")
    idx = np.clip((t * SR).astype(int), 0, len(fc) - 1)
    centres = fc[idx]
    ff = np.maximum(f, 1.0)[:, None]
    g = np.exp(-0.5 * (np.log2(ff / centres[None, :]) / largeur_oct) ** 2)
    g *= 1.0 / (1.0 + (ff / plafond) ** 4)  # pente douce au-dessus du plafond : pas de sifflement
    _, y = signal.istft(Z * g, fs=SR, nperseg=nper, noverlap=nper * 3 // 4, boundary=True)
    return y[: len(x)] if len(y) >= len(x) else np.pad(y, (0, len(x) - len(y)))


def modes(n: int, freqs, decs, gains, rng, jitter=0.0) -> np.ndarray:
    """Somme de sinusoïdes amorties (résonances d'un objet frappé)."""
    t = np.arange(n) / SR
    y = np.zeros(n)
    for f, d, g in zip(freqs, decs, gains):
        f = f * (1 + jitter * rng.uniform(-1, 1))
        y += g * np.sin(2 * np.pi * f * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t / d)
    return y


def env_cloche(n: int, pic: float = 0.5, raideur: float = 2.0) -> np.ndarray:
    """Enveloppe en cloche asymétrique (pic = position relative du maximum)."""
    u = np.linspace(0, 1, n)
    a = np.where(u < pic, (u / pic), ((1 - u) / (1 - pic)))
    return np.sin(np.clip(a, 0, 1) * np.pi / 2) ** raideur


def env_perc(n: int, attaque: float, dec: float) -> np.ndarray:
    t = np.arange(n) / SR
    att = np.clip(t / max(attaque, 1e-5), 0, 1)
    return att * np.exp(-np.maximum(t - attaque, 0) / dec)


def place(dest: np.ndarray, src: np.ndarray, debut: int, gain=1.0):
    """Ajoute src (mono ou stéréo) dans dest (stéréo 2×N) à l'échantillon debut."""
    if src.ndim == 1:
        src = np.vstack([src, src])
    fin = min(dest.shape[1], debut + src.shape[1])
    if fin > debut:
        dest[:, debut:fin] += gain * src[:, : fin - debut]


def panoramique(x: np.ndarray, pan) -> np.ndarray:
    """pan scalaire ou tableau dans [-1, 1], loi à puissance constante."""
    p = (np.asarray(pan) + 1) * np.pi / 4
    return np.vstack([x * np.cos(p), x * np.sin(p)])


# ---------------------------------------------------------------- la pièce
def reponse_piece(rng_seed=7, rt60=0.42, duree=0.9) -> np.ndarray:
    """Petite pièce boisée : premières réflexions + queue diffuse amortie dans les aigus."""
    rng = np.random.default_rng(rng_seed)
    n = secondes(duree)
    t = np.arange(n) / SR
    ir = np.zeros((2, n))
    for c in range(2):
        queue = rng.normal(size=n) * np.exp(-6.91 * t / rt60)
        # amortissement des aigus qui augmente avec le temps (pièce chaude)
        aigu = passe_haut(queue, 3000)
        queue = queue - aigu * (1 - np.exp(-t / 0.05))
        queue = passe_bas(queue, 7000)
        debut = secondes(0.012)
        queue[:debut] *= np.linspace(0, 1, debut)
        ir[c] = queue * 0.25
        for _ in range(9):  # premières réflexions
            d = secondes(rng.uniform(0.003, 0.03))
            ir[c, d] += rng.uniform(0.15, 0.4) * rng.choice([-1, 1]) * np.exp(-d / SR / 0.03)
    ir /= np.sqrt(np.sum(ir**2, axis=1, keepdims=True))
    return ir


IR = None


def piece(x: np.ndarray, mouille=0.18, queue_s=0.6) -> np.ndarray:
    """Passe le son stéréo dans la pièce commune. mouille = proportion de réverbération."""
    global IR
    if IR is None:
        IR = reponse_piece()
    if x.ndim == 1:
        x = np.vstack([x, x])
    x = np.pad(x, ((0, 0), (0, secondes(queue_s))))
    wet = np.vstack([signal.fftconvolve(x[c], IR[c])[: x.shape[1]] for c in range(2)])
    wet *= np.max(np.abs(x)) / (np.max(np.abs(wet)) + 1e-12)
    return (1 - mouille) * x + mouille * wet


def finir(x: np.ndarray, seuil_db=-48.0, fondu=True) -> np.ndarray:
    """Coupe la fin sous -48 dB, fondu 5 ms en entrée et 20 ms en sortie, normalise à -6 dBFS crête."""
    if x.ndim == 1:
        x = np.vstack([x, x])
    x = passe_haut(x, 22)  # retire continu et dérive infra-grave
    crete = np.max(np.abs(x))
    seuil = crete * 10 ** (seuil_db / 20)
    actifs = np.where(np.max(np.abs(x), axis=0) > seuil)[0]
    x = x[:, : actifs[-1] + secondes(0.02)] if len(actifs) else x
    if fondu:
        nf = secondes(FONDU_S)
        r = np.sin(np.linspace(0, np.pi / 2, nf)) ** 2
        x[:, :nf] *= r
        nf2 = 4 * nf  # fondu de sortie de 20 ms : la queue de réverbération s'éteint sans coupure
        r2 = np.sin(np.linspace(0, np.pi / 2, nf2)) ** 2
        x[:, -nf2:] *= r2[::-1]
    return x / np.max(np.abs(x)) * 10 ** (CRETE_DB / 20)


# ---------------------------------------------------------------- catégories
def whoosh(v: int) -> np.ndarray:
    rng = np.random.default_rng(100 + v)
    duree = [0.55, 0.7, 0.45, 0.75, 0.62][v]
    n = secondes(duree)
    pic = [0.55, 0.6, 0.5, 0.65, 0.58][v]
    u = np.linspace(0, 1, n)
    f0, f1, f2 = [(260, 1100, 420), (200, 850, 300), (380, 1500, 600), (160, 700, 260), (300, 1250, 380)][v]
    fc = np.where(u < pic, f0 * (f1 / f0) ** (u / pic), f1 * (f2 / f1) ** ((u - pic) / (1 - pic)))
    L = filtre_glissant(bruit_rose(n, rng), fc, 0.9 + 0.1 * v % 3, plafond=4500)
    R = filtre_glissant(bruit_rose(n, rng), fc * 1.03, 0.9 + 0.1 * v % 3, plafond=4500)
    # corps grave (déplacement d'air)
    corps = passe_bas(bruit_rose(n, rng), 220) * 0.6
    e = env_cloche(n, pic, 1.6 + 0.3 * (v % 2))
    pan = np.linspace(-0.45, 0.45, n) * (1 if v % 2 == 0 else -1)
    p = (pan + 1) * np.pi / 4
    x = np.vstack([(L + corps) * e * np.cos(p), (R + corps) * e * np.sin(p)])
    return finir(piece(x, 0.2, 0.5))


def clic(v: int) -> np.ndarray:
    rng = np.random.default_rng(200 + v)
    n = secondes(0.12)
    t = np.arange(n) / SR
    if v < 4:  # tick de bois (petit crayon, règle, bloc de bois)
        base = [1650, 1900, 1400, 2200][v]
        f = [base, base * 2.31, base * 3.9, base * 0.62]
        d = [0.007, 0.004, 0.002, 0.009]
        g = [1.0, 0.45, 0.2, 0.35]
        corps = modes(n, f, d, g, rng, 0.02)
        exc = passe_bande(bruit_blanc(n, rng), 800, 6000) * np.exp(-t / 0.0012)
        y = corps * 0.6 + exc * 0.5
    else:  # tick papier/carton : petite pichenette sur une carte
        exc = passe_bande(bruit_blanc(n, rng), 1200, 5500) * np.exp(-t / 0.0025)
        carte = modes(n, [900 + 150 * v, 2600], [0.008, 0.003], [0.5, 0.25], rng, 0.03)
        y = exc + carte * 0.5
    y = passe_bas(y, 6500)
    y *= np.clip(t / 0.0004, 0, 1)
    return finir(piece(panoramique(y, rng.uniform(-0.15, 0.15)), 0.08, 0.2))


def feutre(v: int) -> np.ndarray:
    rng = np.random.default_rng(300 + v)
    duree = [0.55, 0.8, 0.42, 0.9][v]
    n = secondes(duree)
    t = np.arange(n) / SR
    # vitesse du trait : lent au départ, accélère, ralentit à la levée
    traits = [[(0.0, 1.0)], [(0.0, 0.55), (0.62, 1.0)], [(0.0, 1.0)], [(0.0, 0.3), (0.36, 0.7), (0.76, 1.0)]][v]
    sortie = np.zeros(n)
    for a, b in traits:
        i0, i1 = int(a * n), int(b * n)
        m = i1 - i0
        u = np.linspace(0, 1, m)
        vitesse = np.sin(np.pi * u) ** 0.6
        # grain du papier : rugosité aléatoire filtrée (fibres), dont la cadence suit la vitesse
        rug = np.abs(passe_bas(bruit_blanc(m, rng), 60 + 40 * rng.random())) * 6
        rug = 0.45 + np.clip(rug, 0, 1.6)
        frott = passe_bande(bruit_rose(m, rng), 1400, 5200, 2)
        frott += 0.35 * passe_bande(bruit_rose(m, rng), 450, 1400, 2)  # corps du feutre
        seg = frott * rug * vitesse
        # attaque : la pointe touche le papier
        tt = np.arange(m) / SR
        seg += 1.8 * passe_bande(bruit_blanc(m, rng), 700, 4000) * np.exp(-tt / 0.004)
        f = np.ones(m)
        k = secondes(0.012)
        f[:k] = np.linspace(0, 1, k)
        f[-k:] = np.linspace(1, 0, k)
        sortie[i0:i1] += seg * f
    sortie = passe_bas(sortie, 6000)
    pan = np.linspace(-0.2, 0.2, n) * rng.choice([-1, 1])
    return finir(piece(panoramique(sortie, pan), 0.12, 0.4))


def craquements(n, densite, rng, lo=1800, hi=6500, dec=0.0015):
    """Crépitements : impulsions éparses filtrées (fibres du papier qui plient)."""
    x = np.zeros(n)
    k = rng.poisson(densite * n / SR)
    pos = rng.integers(0, n, k)
    x[pos] = rng.normal(size=k) * rng.uniform(0.2, 1, k)
    noyau = np.exp(-np.arange(secondes(0.01)) / SR / dec)
    return passe_bande(np.convolve(x, noyau)[:n], lo, hi)


def papier(v: int) -> np.ndarray:
    rng = np.random.default_rng(400 + v)
    if v == 0:  # feuille posée à plat : souffle d'air + petit claquement
        n = secondes(0.5)
        t = np.arange(n) / SR
        air = passe_bas(bruit_rose(n, rng), 700) * np.exp(-((t - 0.07) / 0.05) ** 2)
        tap = passe_bande(bruit_blanc(n, rng), 300, 2500) * np.exp(-np.maximum(t - 0.11, 0) / 0.012) * (t > 0.11)
        cr = craquements(n, 180, rng) * np.exp(-t / 0.15) * 0.5
        y = air * 0.9 + tap * 1.3 + cr
    elif v == 1:  # feuille glissée sur la table
        n = secondes(0.75)
        u = np.linspace(0, 1, n)
        fr = passe_bande(bruit_rose(n, rng), 900, 4500) * env_cloche(n, 0.35, 1.2)
        cr = craquements(n, 260, rng) * env_cloche(n, 0.4, 1.0) * 0.6
        y = fr + cr + 0.4 * passe_bas(bruit_rose(n, rng), 300) * env_cloche(n, 0.3, 2)
    elif v == 2:  # page qui tourne : souffle + froissement + retombée
        n = secondes(0.8)
        t = np.arange(n) / SR
        fc = 500 * (1800 / 500) ** np.clip(np.linspace(0, 1.4, n), 0, 1)
        souffle = filtre_glissant(bruit_rose(n, rng), fc, 1.1, 5000) * env_cloche(n, 0.45, 1.5)
        cr = craquements(n, 420, rng) * env_cloche(n, 0.4, 0.8) * 0.8
        flap_t = 0.62
        flap = passe_bande(bruit_blanc(n, rng), 250, 2000) * np.exp(-np.maximum(t - flap_t, 0) / 0.02) * (t > flap_t)
        y = souffle + cr + flap * 0.9
    else:  # petite liasse posée : choc mat plus lourd
        n = secondes(0.45)
        t = np.arange(n) / SR
        choc = passe_bas(bruit_blanc(n, rng), 900) * np.exp(-t / 0.025)
        corps = modes(n, [140, 260], [0.03, 0.015], [0.6, 0.3], rng)
        cr = craquements(n, 300, rng) * np.exp(-t / 0.08) * 0.6
        y = choc * 1.2 + corps * 0.5 + cr
    y = passe_bas(y, 6500)
    return finir(piece(panoramique(y, rng.uniform(-0.2, 0.2)), 0.15, 0.45))


def riser(v: int) -> np.ndarray:
    rng = np.random.default_rng(500 + v)
    duree = [2.0, 2.8, 1.6][v]
    n = secondes(duree)
    t = np.arange(n) / SR
    u = t / duree
    crescendo = u ** [2.2, 2.6, 1.8][v]
    fc = 180 * (2600 / 180) ** (u ** 1.3)
    nL = filtre_glissant(bruit_rose(n, rng), fc, 0.7, 4500)
    nR = filtre_glissant(bruit_rose(n, rng), fc * 1.02, 0.7, 4500)
    # nappe tonale qui monte d'une quinte, très douce, légèrement désaccordée
    f0 = [98.0, 87.3, 110.0][v]
    glis = f0 * 2 ** (7 / 12 * u**1.5)
    ph = 2 * np.pi * np.cumsum(glis) / SR
    ton = np.sin(ph) + 0.5 * np.sin(1.5 * ph * 1.003) + 0.25 * np.sin(2 * ph * 0.997)
    # trémolo qui accélère : tension
    trem = 1 - 0.25 * (0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(2 + 10 * u**2) / SR))
    ton = passe_bas(ton, 1200) * trem
    x = np.vstack([nL * 0.8 + ton * 0.55, nR * 0.8 + ton * 0.55]) * crescendo
    x = piece(x, 0.15, 0.0)  # pas de queue : le son s'arrête net
    return finir(x, seuil_db=-120)


def impact(v: int) -> np.ndarray:
    rng = np.random.default_rng(600 + v)
    n = secondes(2.8)  # assez long pour que le sub s'éteigne seul (pas de coupure)
    t = np.arange(n) / SR
    f_haut, f_bas = [(72, 42), (64, 38), (80, 46)][v]
    f = f_bas + (f_haut - f_bas) * np.exp(-t / 0.06)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_perc(n, 0.004, [0.45, 0.6, 0.35][v])
    sub += 0.25 * np.sin(2 * 2 * np.pi * np.cumsum(f) / SR) * env_perc(n, 0.004, 0.15)
    texture = passe_bas(bruit_rose(n, rng), [500, 380, 650][v]) * env_perc(n, 0.002, 0.07)
    peau = passe_bande(bruit_blanc(n, rng), 600, 3000) * np.exp(-t / 0.004) * 0.25  # légère attaque
    y = sub * 1.0 + texture * 0.7 + peau
    x = np.vstack([y + 0.1 * passe_bas(bruit_rose(n, rng), 400) * env_perc(n, 0.002, 0.2), y])
    return finir(piece(x, 0.16, 0.7))


def frappe(rng, force=1.0, pan=0.0) -> np.ndarray:
    """Une frappe de machine à écrire : bascule de la touche + barre sur le rouleau + ressort."""
    n = secondes(0.14)
    t = np.arange(n) / SR
    touche = passe_bande(bruit_blanc(n, rng), 1500, 7000) * np.exp(-t / 0.0015) * 0.6
    metal = modes(n, [2150, 3420, 5030, 6100], [0.03, 0.02, 0.012, 0.008], [0.5, 0.35, 0.2, 0.1], rng, 0.04)
    d = secondes(0.006 + 0.004 * rng.random())  # la barre frappe le rouleau quelques ms plus tard
    rouleau = np.zeros(n)
    m = n - d
    tt = np.arange(m) / SR
    rouleau[d:] = (
        passe_bande(bruit_blanc(m, rng), 300, 4000) * np.exp(-tt / 0.004) * 1.4
        + modes(m, [180, 410], [0.03, 0.015], [0.8, 0.4], rng, 0.05)
    )
    y = touche + metal * 0.35 * np.exp(-t / 0.02) + rouleau
    return panoramique(passe_bas(y, 6500) * force, pan)


def machine(v: int) -> np.ndarray:
    rng = np.random.default_rng(700 + v)
    nb = [7, 10, 12][v]
    retour = v in (1, 2)
    total = secondes(nb * 0.2 + (1.8 if retour else 0.4))
    x = np.zeros((2, total))
    pos = secondes(0.02)
    pan = -0.3
    for i in range(nb):
        place(x, frappe(rng, rng.uniform(0.6, 1.0), pan), pos)
        pan += 0.6 / nb  # le chariot avance
        pos += secondes(rng.uniform(0.085, 0.21) * (1.5 if rng.random() < 0.12 else 1))
    if retour:
        # cloche de fin de ligne, douce
        n = secondes(1.0)
        tt = np.arange(n) / SR
        cloche = modes(n, [1568, 1568 * 2.76, 1568 * 4.1], [0.3, 0.12, 0.05], [1.0, 0.25, 0.06], rng)
        cloche = passe_bas(cloche * np.clip(tt / 0.001, 0, 1) * np.exp(-tt / 0.5), 6000)
        place(x, panoramique(cloche * 0.22, 0.3), pos)
        pos += secondes(0.25)
        # retour chariot : cliquet + glissement
        n = secondes(0.45)
        tt = np.arange(n) / SR
        gl = passe_bande(bruit_rose(n, rng), 400, 3000) * env_cloche(n, 0.3, 1.0) * 0.35
        cl = np.zeros(n)
        for k in np.cumsum(rng.uniform(0.018, 0.03, 14)):
            if k < 0.4:
                place_i = secondes(k)
                m = n - place_i
                cl[place_i:] += modes(m, [3100, 4700], [0.006, 0.004], [0.5, 0.3], rng, 0.05)
        fin = passe_bas(bruit_blanc(n, rng), 1500) * np.exp(-np.maximum(tt - 0.42, 0) / 0.02) * (tt > 0.42) * 1.5
        place(x, panoramique(gl + cl * 0.5 + fin, np.linspace(0.3, -0.3, n)), pos)
        pos += n
    return finir(piece(x[:, : pos + secondes(0.3)], 0.14, 0.4))


def compteur(v: int) -> np.ndarray:
    rng = np.random.default_rng(800 + v)
    duree = [1.2, 1.8][v]
    n = secondes(duree + 0.2)
    x = np.zeros((2, n))
    t = 0.01
    while t < duree:
        u = t / duree
        cadence = 22 * (1 - 0.75 * u**3)  # défile vite puis ralentit et se pose
        m = secondes(0.04)
        tt = np.arange(m) / SR
        tick = modes(m, [2900 + 300 * v, 4300], [0.004, 0.002], [0.6, 0.25], rng, 0.03)
        tick += passe_bande(bruit_blanc(m, rng), 2000, 6000) * np.exp(-tt / 0.0008) * 0.4
        place(x, panoramique(passe_bas(tick, 6500) * rng.uniform(0.6, 1.0), rng.uniform(-0.1, 0.1)), secondes(t))
        t += 1 / cadence
    # dernier cran un peu plus marqué
    m = secondes(0.06)
    tt = np.arange(m) / SR
    der = modes(m, [2400, 3700], [0.008, 0.004], [0.8, 0.3], rng) + passe_bande(bruit_blanc(m, rng), 600, 3000) * np.exp(-tt / 0.002)
    place(x, der * 0.4, secondes(t))
    return finir(piece(x, 0.12, 0.3))


def tampon(v: int) -> np.ndarray:
    rng = np.random.default_rng(900 + v)
    n = secondes(0.9)
    x = np.zeros((2, n))
    coups = [(0.03, 1.0)] if v == 0 else [(0.03, 0.45), (0.26, 1.0)]  # v2 : encreur puis papier
    for debut, g in coups:
        m = secondes(0.5)
        t = np.arange(m) / SR
        bois = modes(m, [165, 340, 720], [0.05, 0.025, 0.012], [1.0, 0.5, 0.25], rng, 0.05)  # manche
        caout = passe_bande(bruit_blanc(m, rng), 200, 1800) * np.exp(-t / 0.008) * 1.2  # caoutchouc mat
        table = passe_bas(bruit_rose(m, rng), 250) * np.exp(-t / 0.04) * 0.8
        # décollement de l'encre (petit "tchk" collant) 120 ms après
        dec = secondes(0.12)
        coll = np.zeros(m)
        coll[dec:] = craquements(m - dec, 900, rng, 1500, 5000, 0.001) * np.exp(-np.arange(m - dec) / SR / 0.03) * 0.7
        y = bois * 0.7 + caout + table + coll
        place(x, panoramique(passe_bas(y, 5500) * g, rng.uniform(-0.1, 0.1)), secondes(debut))
    return finir(piece(x, 0.16, 0.45))


def room_tone() -> np.ndarray:
    """10 s, boucle parfaite (bruit circulaire), RMS -36 dBFS, sans fondu."""
    rng = np.random.default_rng(1000)
    n = secondes(10.0)
    f = np.fft.rfftfreq(n, 1 / SR)
    canaux = []
    commun = rng.normal(size=f.size) + 1j * rng.normal(size=f.size)
    for c in range(2):
        spec = 0.6 * commun + 0.8 * (rng.normal(size=f.size) + 1j * rng.normal(size=f.size))
        ff = np.maximum(f, 1)
        forme = 1 / np.sqrt(ff)  # rose
        forme *= 1 / (1 + (ff / 350) ** 2)  # pièce calme : surtout du grave diffus
        forme *= 1 / (1 + (30 / ff) ** 4)  # pas de sub-grave
        forme += 0.02 * np.exp(-0.5 * ((ff - 2500) / 1500) ** 2) / np.sqrt(ff)  # léger air
        canaux.append(np.fft.irfft(spec * forme, n))
    x = np.vstack(canaux)
    x -= x.mean(axis=1, keepdims=True)
    rms = np.sqrt(np.mean(x**2))
    return x / rms * 10 ** (-36 / 20)


CATEGORIES = {
    "whoosh": (whoosh, 5),
    "clic": (clic, 6),
    "feutre": (feutre, 4),
    "papier": (papier, 4),
    "riser": (riser, 3),
    "impact": (impact, 3),
    "machine": (machine, 3),
    "compteur": (compteur, 2),
    "tampon": (tampon, 2),
}


def ecrire_wav(chemin: Path, x: np.ndarray, rng) -> None:
    dither = (rng.random(x.shape) - rng.random(x.shape)) / 32768
    y = np.clip(np.round((x + dither) * 32767), -32768, 32767).astype(np.int16)
    wavfile.write(chemin, SR, y.T.copy())


def spectrogrammes(sons: dict[str, list[np.ndarray]], dossier: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    for cat, liste in sons.items():
        fig, axes = plt.subplots(len(liste), 2, figsize=(12, 2.2 * len(liste)), squeeze=False,
                                 gridspec_kw={"width_ratios": [3, 1]})
        for i, x in enumerate(liste):
            mono = x.mean(axis=0)
            ax = axes[i][0]
            Pxx, _, _, _ = ax.specgram(mono + 1e-9, NFFT=1024, Fs=SR, noverlap=768, cmap="magma")
            ref = 10 * np.log10(Pxx.max())
            ax.images[-1].set_clim(ref - 75, ref)
            ax.set_ylim(0, 12000)
            ax.set_ylabel(f"{cat}-{i + 1}\nHz")
            ax2 = axes[i][1]
            tt = np.arange(len(mono)) / SR
            ax2.plot(tt, x[0], lw=0.4)
            ax2.plot(tt, x[1], lw=0.4, alpha=0.6)
            ax2.set_ylim(-1, 1)
            ax2.axhline(10 ** (CRETE_DB / 20), color="r", lw=0.5)
            ax2.axhline(-(10 ** (CRETE_DB / 20)), color="r", lw=0.5)
        axes[-1][0].set_xlabel("s")
        fig.tight_layout()
        fig.savefig(dossier / f"{cat}.png", dpi=80)
        plt.close(fig)


def main() -> None:
    racine = Path(__file__).resolve().parents[1]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sortie", type=Path, default=racine / "public" / "sons")
    ap.add_argument("--controle", type=Path, default=None, help="dossier des spectrogrammes PNG")
    args = ap.parse_args()
    args.sortie.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1)
    tous: dict[str, list[np.ndarray]] = {}
    print(f"{'fichier':<16}{'durée':>8}{'crête dBFS':>12}{'RMS dBFS':>10}{'début':>9}{'fin':>9}")
    for cat, (fn, nb) in CATEGORIES.items():
        tous[cat] = [fn(v) for v in range(nb)]
    tous["room-tone"] = [room_tone()]
    for cat, liste in tous.items():
        for i, x in enumerate(liste):
            nom = cat if cat == "room-tone" else f"{cat}-{i + 1}"
            assert np.max(np.abs(x)) <= 10 ** (CRETE_DB / 20) + 1e-6, nom
            ecrire_wav(args.sortie / f"{nom}.wav", x, rng)
            crete = 20 * np.log10(np.max(np.abs(x)))
            rms = 20 * np.log10(np.sqrt(np.mean(x**2)))
            print(f"{nom:<16}{x.shape[1] / SR:>7.2f}s{crete:>12.1f}{rms:>10.1f}"
                  f"{np.max(np.abs(x[:, 0])):>9.4f}{np.max(np.abs(x[:, -1])):>9.4f}")
    if args.controle:
        args.controle.mkdir(parents=True, exist_ok=True)
        spectrogrammes(tous, args.controle)


if __name__ == "__main__":
    main()
