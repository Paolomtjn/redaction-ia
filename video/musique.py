"""
Compose l'identité sonore du média, par calcul (aucun échantillon extérieur) :
  - fond-veille.mp3   : nappe calme + piano feutré + tic d'horloge discret (sujets de fond)
  - fond-tension.mp3  : même famille, plus grave et plus resserré (sujets politiques, guerre, justice)
  - transition.wav    : petit « tic » papier pour les changements de plan
  - generique.wav     : signature sonore d'une seconde (deux notes)
Tout est original (composé par ce script) : libre de droits, usage commercial OK.
    python video/musique.py
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

SR = 44100
ICI = Path(__file__).resolve().parent
OUT = ICI / "sons"
rng = np.random.default_rng(7)


def hz(note: float) -> float:
    return 440.0 * 2 ** ((note - 69) / 12)


def env_adsr(n, a=0.01, d=0.3, s=0.0, r=0.5, dur=None):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4))
    e = np.where(t > a, np.exp(-(t - a) / d) * (1 - s) + s, e)
    if dur is not None:
        e = np.where(t > dur, e * np.exp(-(t - dur) / r), e)
    return e


def piano(note, dur, vel=0.5):
    """Piano feutré : partiels harmoniques légèrement inharmoniques, attaque douce."""
    n = int((dur + 1.8) * SR)
    t = np.arange(n) / SR
    f = hz(note)
    x = np.zeros(n)
    for k, amp in enumerate([1, 0.42, 0.2, 0.11, 0.06, 0.03], start=1):
        fk = f * k * (1 + 0.0004 * k * k)
        x += amp * np.sin(2 * np.pi * fk * t + rng.uniform(0, 6.28)) * np.exp(-t * (0.9 + 0.7 * k))
    att = np.minimum(1, t / 0.012)
    x *= att * vel
    # feutre : petit coup de marteau étouffé
    x[: int(0.02 * SR)] += rng.normal(0, 0.02, int(0.02 * SR)) * vel * np.linspace(1, 0, int(0.02 * SR))
    return x


def nappe(notes, dur, vol=0.12):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for note in notes:
        for det in (-0.06, 0.0, 0.07):
            f = hz(note + det)
            # dent de scie douce (somme de 8 harmoniques décroissants)
            for k in range(1, 9):
                x += np.sin(2 * np.pi * f * k * t + rng.uniform(0, 6.28)) / (k ** 1.6)
    x /= np.max(np.abs(x)) + 1e-9
    lfo = 0.75 + 0.25 * np.sin(2 * np.pi * t / 9.0)
    fade = np.minimum(1, t / 2.5) * np.minimum(1, (dur - t) / 2.5)
    return lowpass(x, 900) * lfo * fade * vol


def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x)
    acc = 0.0
    # filtre du 1er ordre appliqué 2 fois (vectorisation par blocs impossible simplement : on utilise lfilter maison)
    from numpy.lib.stride_tricks import sliding_window_view  # noqa: F401
    for _ in range(2):
        acc = 0.0
        for i in range(0, len(x), 4096):
            blk = x[i:i + 4096]
            out = np.empty_like(blk)
            for j, v in enumerate(blk):
                acc = (1 - a) * v + a * acc
                out[j] = acc
            y[i:i + 4096] = out
        x = y.copy()
    return y


def reverb(x, duree=2.2, mix=0.28):
    n = int(duree * SR)
    t = np.arange(n) / SR
    ir = rng.normal(0, 1, n) * np.exp(-t * 3.2)
    ir = lowpass(ir, 3500)
    ir /= np.sqrt(np.sum(ir ** 2))
    m = len(x) + n - 1
    N = 1 << (m - 1).bit_length()
    w = np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[:m]
    return (1 - mix) * np.pad(x, (0, n - 1)) + mix * w * 0.9


def tic(vol=0.08):
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    bruit = rng.normal(0, 1, n)
    hp = bruit - lowpass(bruit, 2500)
    return hp * np.exp(-t * 160) * vol


def composer(nom, tempo, progression, duree, grave=False, tic_vol=0.05):
    beat = 60 / tempo
    total = int(duree * SR)
    x = np.zeros(total + SR * 4)
    mesure = beat * 4
    t0 = 0.0
    i = 0
    while t0 < duree:
        accord = progression[i % len(progression)]
        # nappe sur 2 mesures
        nap = nappe([n - 12 for n in accord[:3]] if grave else accord[:3], mesure * 2 + 0.5, vol=0.10 if not grave else 0.12)
        s = int(t0 * SR)
        x[s:s + len(nap)] += nap[: len(x) - s]
        # piano : arpège lent, une note par temps, mélodie discrète
        motif = [accord[0] + 12, accord[2] + 12, accord[1] + 12, accord[2] + 12, accord[0] + 24, accord[2] + 12, accord[1] + 12, accord[3] + 12]
        for k, note in enumerate(motif):
            if grave and k % 2 == 1:
                continue
            p = piano(note - (12 if grave else 0), beat * 0.9, vel=0.16 if k % 4 else 0.22)
            s = int((t0 + k * beat) * SR)
            if s < len(x):
                x[s:s + len(p)] += p[: len(x) - s]
        # basse
        b = piano(accord[0] - 12 - (12 if grave else 0), mesure, vel=0.2)
        s = int(t0 * SR)
        x[s:s + len(b)] += b[: len(x) - s]
        # tic d'horloge sur chaque temps (rappel « temps de l'info », très discret)
        for k in range(8):
            s = int((t0 + k * beat) * SR)
            tt = tic(tic_vol if k % 2 == 0 else tic_vol * 0.5)
            x[s:s + len(tt)] += tt[: len(x) - s]
        t0 += mesure * 2
        i += 1
    x = x[:total]
    x = reverb(x)[:total]
    fade = np.minimum(1, np.arange(total) / (SR * 1.5)) * np.minimum(1, (total - np.arange(total)) / (SR * 3))
    x *= fade
    x /= np.max(np.abs(x)) + 1e-9
    x *= 0.7
    ecrire(OUT / nom, np.stack([x, x * 0.98 + np.roll(x, 300) * 0.02], axis=1))


def ecrire(chemin: Path, x: np.ndarray) -> None:
    wav = chemin.with_suffix(".wav")
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    import wave
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(2 if x.ndim == 2 else 1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    if chemin.suffix == ".mp3":
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-b:a", "192k", str(chemin)], check=True)
        wav.unlink()


def main():
    OUT.mkdir(exist_ok=True)
    # Ré mineur – Si♭ – Fa – Do (i–VI–III–VII), voicings ouverts. Notes MIDI.
    prog = [[62, 65, 69, 72], [58, 62, 65, 69], [65, 69, 72, 76], [60, 64, 67, 71]]
    composer("fond-veille.mp3", 84, prog, 200)
    prog2 = [[57, 60, 64, 67], [53, 57, 60, 64], [55, 58, 62, 65], [52, 56, 59, 62]]
    composer("fond-tension.mp3", 92, prog2, 200, grave=True, tic_vol=0.07)
    # transition : tic papier + souffle très court
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    tr = np.zeros(n)
    tt = tic(0.5)
    tr[: len(tt)] += tt
    souffle = rng.normal(0, 1, n)
    souffle = (souffle - lowpass(souffle, 1200)) * np.exp(-((t - 0.06) ** 2) / 0.002) * 0.05
    tr = tr + souffle
    ecrire(OUT / "transition.mp3", tr / np.max(np.abs(tr)) * 0.5)
    # générique : deux notes de piano (quinte descendante), 1 s
    g = np.zeros(int(1.6 * SR))
    for k, (note, d) in enumerate([(74, 0.0), (67, 0.16)]):
        p = piano(note, 0.6, vel=0.5)
        s = int(d * SR)
        g[s:s + len(p)] += p[: len(g) - s]
    g = reverb(g, 1.5, 0.3)[: len(g)]
    g /= np.max(np.abs(g))
    ecrire(OUT / "generique.mp3", g * 0.8)
    print("Sons générés dans", OUT)


if __name__ == "__main__":
    main()
