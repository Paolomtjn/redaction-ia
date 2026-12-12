"""
Montage automatique d'une vidéo « facecam + incrustations » (format 2).

    ./facecam.sh rushes/ma-video.mp4 "Titre de la vidéo" [domaine]

Ce que fait l'outil, tout seul :
  1. transcrit ta voix mot par mot (Whisper, en local, gratuit) ;
  2. coupe les blancs, les « euh » isolés et les prises ratées (phrase recommencée, « je recommence ») ;
  3. recadre en 9:16 en suivant ton visage (détection de visage OpenCV) ;
  4. ajoute les sous-titres mot par mot dans la charte (mots-clés en jaune surligneur),
     le bandeau de titre au début, le nom du média, des zooms lents sur les mots forts ;
  5. ajoute la musique (très bas, sous ta voix) et le générique de fin.

Fichier facultatif à côté du rush (même nom, extension .txt) pour piloter les incrustations :
    titre: Le titre
    domaine: travail
    mots_cles: IA, emplois, 30 %
    incruste 00:12 chiffre: 1 sur 4 | des emplois exposés | OIT, 2025
    incruste 00:25 texte: La phrase clé
Sans fichier, l'outil choisit seul les mots-clés (chiffres, noms propres, mots longs).

Sortie : docs/videos/<nom>/video.mp4 + cover.jpg + description.txt (+ le rush ne sort jamais du Mac).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image

ICI = Path(__file__).resolve().parent
ROOT = ICI.parent
sys.path.insert(0, str(ICI))
sys.path.insert(0, str(ROOT / "outils"))
import calques as C  # noqa: E402
import monter as M  # noqa: E402

W, H, FPS, SR = 1080, 1920, 30, 44100
REMPLISSAGE = {"euh", "heu", "hum", "bah", "ben", "hein", "euhm"}


def sonde(chemin: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height,codec_type,r_frame_rate:format=duration", "-of", "json", str(chemin)],
                         capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    return {"w": int(v["width"]), "h": int(v["height"]), "duree": float(d["format"]["duration"])}


def transcrire(chemin: Path) -> list[dict]:
    from faster_whisper import WhisperModel

    print("• Transcription (Whisper, en local)…")
    m = WhisperModel("small", device="cpu", compute_type="int8", download_root=str(ROOT.parent / "modeles" / "whisper"))
    segs, _ = m.transcribe(str(chemin), language="fr", word_timestamps=True, vad_filter=True)
    mots = []
    for s in segs:
        for w in s.words or []:
            mots.append({"mot": w.word.strip(), "debut": float(w.start), "fin": float(w.end), "p": float(w.probability)})
    return mots


def recoller(mots: list[dict]) -> list[dict]:
    """Whisper coupe « l'école » en « l » + « 'école » et « peut-être » en « peut » + « -être » : on recolle."""
    out: list[dict] = []
    for m in mots:
        w = m["mot"].replace("’", "'")
        if out and (w[:1] in "'-" or out[-1]["mot"].endswith(("'", "-"))):
            out[-1] = {**out[-1], "mot": out[-1]["mot"] + w, "fin": m["fin"]}
        else:
            out.append({**m, "mot": w})
    for m in out:
        m["mot"] = m["mot"].replace("'", "’")
    return out


RECOMMENCE = re.compile(r"\b(je|on) (recommence|reprends|la refais|refais)\b|\bcoupez\b|\bpardon,? je\b", re.I)


def _norm(w: str) -> str:
    return re.sub(r"[^\wà-ÿ]", "", w.lower())


def enlever_rates(prises: list[list[dict]]) -> list[list[dict]]:
    """Une « prise » = un morceau de parole entre deux silences.
    - si la prise suivante recommence par les mêmes 3 mots, la prise en cours était ratée : on l'enlève ;
    - si une prise contient « je recommence », « je reprends », « coupez »… : on l'enlève, avec la prise d'avant."""
    garde = [True] * len(prises)
    for i, p in enumerate(prises):
        texte = " ".join(m["mot"] for m in p)
        if RECOMMENCE.search(texte):
            garde[i] = False
            if i > 0:
                garde[i - 1] = False
    debut = [[_norm(m["mot"]) for m in p[:3]] for p in prises]
    for i in range(len(prises) - 1):
        if len(debut[i]) == 3 and debut[i] == debut[i + 1]:
            garde[i] = False
    return [p for p, g in zip(prises, garde) if g]


def segments_a_garder(mots: list[dict], duree: float, marge=0.12, blanc_max=0.45) -> list[tuple[float, float]]:
    """Garde la parole ; coupe les blancs de plus de 0,45 s, les « euh » isolés et les prises ratées."""
    utiles = [m for m in mots if _norm(m["mot"]) not in REMPLISSAGE]
    prises: list[list[dict]] = []
    for m in utiles:
        if prises and m["debut"] - prises[-1][-1]["fin"] <= blanc_max + 2 * marge:
            prises[-1].append(m)
        else:
            prises.append([m])
    avant = len(prises)
    prises = enlever_rates(prises)
    if len(prises) < avant:
        print(f"  {avant - len(prises)} prise(s) ratée(s) coupée(s)")
    segs = [[max(0.0, p[0]["debut"] - marge), min(duree, p[-1]["fin"] + marge)] for p in prises]
    return [(a, b) for a, b in segs if b - a > 0.25]


def suivre_visage(chemin: Path, info: dict, pas=1.0) -> list[tuple[float, float]]:
    """Position horizontale du visage (0-1) toutes les secondes, lissée."""
    import cv2

    casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    cap = cv2.VideoCapture(str(chemin))
    pts = []
    t = 0.0
    while t < info["duree"]:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(cv2.resize(fr, (fr.shape[1] // 2, fr.shape[0] // 2)), cv2.COLOR_BGR2GRAY)
        faces = casc.detectMultiScale(g, 1.1, 5, minSize=(40, 40))
        if len(faces):
            x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
            pts.append((t, (x + w / 2) / g.shape[1]))
        t += pas
    cap.release()
    if not pts:
        return [(0.0, 0.5)]
    # lissage (médiane glissante) : le cadre ne doit pas trembler
    xs = np.array([p[1] for p in pts])
    lis = [float(np.median(xs[max(0, i - 3): i + 4])) for i in range(len(xs))]
    return [(p[0], x) for p, x in zip(pts, lis)]


def centre_a(t: float, piste: list[tuple[float, float]]) -> float:
    if len(piste) == 1:
        return piste[0][1]
    ts = [p[0] for p in piste]
    return float(np.interp(t, ts, [p[1] for p in piste]))


def mots_cles_auto(mots: list[dict], imposes: list[str]) -> set[int]:
    """Choisit les mots mis en avant : ceux imposés, sinon chiffres, noms propres, mots longs (≈ 1 tous les 6 mots)."""
    imposes_n = {x.strip().lower() for x in imposes if x.strip()}
    choix = set()
    dernier = -10
    for i, m in enumerate(mots):
        brut = m["mot"].strip(",.;:!?«»\"'")
        n = brut.lower()
        score = 0
        if n in imposes_n:
            score = 10
        elif re.search(r"\d", brut):
            score = 6
        elif brut[:1].isupper() and i > 0 and not re.search(r"[.!?]$", mots[i - 1]["mot"]):
            score = 4
        elif len(brut) >= 9:
            score = 3
        if score >= 10 or (score >= 3 and i - dernier >= 6):
            choix.add(i)
            dernier = i
    return choix


def lire_consignes(rush: Path) -> dict:
    f = rush.with_suffix(".txt")
    c = {"incrustes": []}
    if not f.exists():
        return c
    for l in f.read_text(encoding="utf-8").splitlines():
        l = l.strip()
        m = re.match(r"incruste\s+(\d+):(\d+)\s+(\w+)\s*:\s*(.+)", l)
        if m:
            c["incrustes"].append({"t": int(m.group(1)) * 60 + int(m.group(2)), "type": m.group(3), "valeurs": [x.strip() for x in m.group(4).split("|")]})
            continue
        m = re.match(r"(\w+)\s*:\s*(.+)", l)
        if m:
            c[m.group(1)] = m.group(2).strip()
    return c


def monter_facecam(rush: Path, titre: str = "", domaine: str = "", sortie_nom: str = "") -> Path:
    t_debut = time.time()
    nom_rush = rush.stem
    rush = rush.resolve()
    info = sonde(rush)
    cons = lire_consignes(rush)
    titre = titre or cons.get("titre", "")
    domaine = domaine or cons.get("domaine", "tech")
    nom = sortie_nom or re.sub(r"[^a-z0-9]+", "-", nom_rush.lower()).strip("-")
    travail = ROOT.parent / "travail" / "facecam" / nom
    travail.mkdir(parents=True, exist_ok=True)

    cache_tr = travail / "transcription.json"
    if cache_tr.exists() and cache_tr.stat().st_mtime > rush.stat().st_mtime:
        mots = json.loads(cache_tr.read_text())
    else:
        mots = transcrire(rush)
        cache_tr.write_text(json.dumps(mots, ensure_ascii=False))
    mots = recoller(mots)
    print(f"  {len(mots)} mots reconnus")
    segs = segments_a_garder(mots, info["duree"])
    garde = sum(b - a for a, b in segs)
    print(f"• Coupe des blancs : {info['duree']:.1f} s → {garde:.1f} s ({len(segs)} morceaux)")

    print("• Suivi du visage…")
    piste = suivre_visage(rush, info)

    # 1) vidéo coupée + recadrée 9:16 (ffmpeg), un recadrage fixe par morceau, centré sur le visage
    larg_src = min(info["w"], int(info["h"] * 9 / 16))
    filtres, conc = [], []
    for k, (a, b) in enumerate(segs):
        cx = centre_a((a + b) / 2, piste) * info["w"]
        x = int(min(max(0, cx - larg_src / 2), info["w"] - larg_src))
        filtres.append(f"[0:v]trim={a:.3f}:{b:.3f},setpts=PTS-STARTPTS,crop={larg_src}:{info['h']}:{x}:0,scale={W}:{H}:flags=lanczos,fps={FPS}[v{k}]")
        filtres.append(f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={max(0, b - a - 0.03):.3f}:d=0.03[a{k}]")
        conc.append(f"[v{k}][a{k}]")
    filtres.append("".join(conc) + f"concat=n={len(segs)}:v=1:a=1[v][a]")
    coupe = travail / "coupe.mp4"
    (travail / "filtre.txt").write_text(";\n".join(filtres))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(rush), "-/filter_complex", str(travail / "filtre.txt"),
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-c:a", "pcm_s16le", str(coupe).replace(".mp4", ".mov")], check=True)
    coupe = coupe.with_suffix(".mov")

    # 2) les mots, recalés sur la nouvelle chronologie
    def nouveau_t(t):
        acc = 0.0
        for a, b in segs:
            if a <= t <= b:
                return acc + (t - a)
            acc += b - a
        return None

    mots_c = []
    for m in mots:
        nt = nouveau_t((m["debut"] + m["fin"]) / 2)
        if nt is None or re.sub(r"[^\wà-ÿ]", "", m["mot"].lower()) in REMPLISSAGE:
            continue
        d0 = nouveau_t(m["debut"])
        mots_c.append({"mot": m["mot"], "t": d0 if d0 is not None else nt, "d": max(0.08, m["fin"] - m["debut"])})
    cles = mots_cles_auto(mots_c, (cons.get("mots_cles") or "").split(","))
    duree_parole = garde
    outro = M.OUTRO
    duree = duree_parole + outro

    # 3) calques : sous-titres (par phrases), bandeau, nom du média, incrustations
    print("• Dessin des incrustations (Chrome)…")
    for i, m in enumerate(mots_c):
        m["cle"] = i in cles
    # on découpe en « blocs » à chaque fin de phrase pour réutiliser le moteur du format 1
    blocs, cur = [], []
    for m in mots_c:
        cur.append(m)
        if re.search(r"[.!?]$", m["mot"]) and len(cur) >= 4:
            blocs.append(cur)
            cur = []
    if cur:
        blocs.append(cur)
    atelier = C.Atelier()
    calques = []
    try:
        for k, bm in enumerate(blocs):
            t1 = blocs[k + 1][0]["t"] - 0.05 if k + 1 < len(blocs) else duree_parole
            b = {"mots": bm, "fond": "encre", "t0": bm[0]["t"], "t1": t1, "ecran": {}}
            for c in M.construire_sous_titres(atelier, b, sur_video=True):
                c.y -= 40
                calques.append(c)
        lab = M.THEMES.get(domaine, "")
        bandeau = atelier.rendre(
            f'<div class="calque c bandeau-fc" data-id="b" style="top:170px"><div class="kicker">{C.esc(lab)}</div>'
            f'<div class="titre-fc">{C.inline(titre)}</div></div>')
        marque = atelier.rendre(f'<div class="calque marque sur-video" data-id="m" style="position:absolute;left:72px;top:190px;color:var(--papier)">{C.esc(M.MEDIA["nom"])}<i></i></div>', sombre=True)
        for r in bandeau:
            calques.append(M.Calque(r["img"], r["x"], r["y"], 0.15, 3.6, "masque", d_in=0.5, d_out=0.3))
        for r in marque:
            calques.append(M.Calque(r["img"], r["x"], r["y"], 3.7, duree_parole, "fondu", d_in=0.4, d_out=0.2))
        for inc in cons.get("incrustes", []):
            nt = nouveau_t(inc["t"]) or 0
            v = inc["valeurs"]
            e = {"type": inc["type"]}
            if inc["type"] == "chiffre":
                e.update(valeur=v[0], legende=v[1] if len(v) > 1 else "", source=v[2] if len(v) > 2 else "")
            else:
                e.update(texte=v[0], source=v[1] if len(v) > 1 else "")
            if inc["type"] == "chiffre":
                html = (f'<div class="chiffre" style="font-size:150px;color:var(--accent)">{C.esc(e["valeur"])}</div>'
                        f'<div class="legende" style="font-size:46px;margin-top:18px">{C.inline(e["legende"])}</div>')
            else:
                html = f'<div class="texte-cle" style="font-size:62px">{C.inline(e["texte"])}</div>'
            if e.get("source"):
                html += f'<div class="source" style="margin-top:18px">{C.inline(e["source"])}</div>'
            rs = atelier.rendre(f'<div class="calque c carte-incruste" data-id="inc" style="top:330px">{html}</div>')
            for r in rs:
                calques.append(M.Calque(r["img"], r["x"], r["y"], nt, nt + 4.0, "monte", d_in=0.45, d_out=0.25))
        io = M.construire_intro_outro(atelier, ["Interview filmée"], "vraie")
    finally:
        atelier.fermer()
    fin = io["fin"]
    for k, a, d in [("t", "masque", 0.15), ("b", "monte", 0.45), ("s", "monte", 0.7), ("suivre", "monte", 1.0)]:
        if k in fin:
            r = fin[k]
            calques.append(M.Calque(r["img"], r["x"], r["y"], duree_parole + d, duree + 1, a, d_in=0.55, d_out=0))

    # zooms lents sur les mots-clés
    zooms = [m["t"] for m in mots_c if m.get("cle")]

    def zoom_a(t):
        z = 1.0
        for tz in zooms:
            if tz - 0.1 <= t <= tz + 2.2:
                p = M.ease((t - tz + 0.1) / 0.5)
                q = M.ease((tz + 2.2 - t) / 0.6)
                z = max(z, 1 + 0.08 * min(p, q))
        return z

    # 4) audio : voix + musique très basse + générique
    wav = travail / "mix.wav"
    voix = M.lire_audio(coupe, duree)
    # voix ramenée à un niveau standard avant le mixage (un rush peut être très faible)
    parle = np.abs(voix).mean(axis=1) > 0.005
    rms = float(np.sqrt((voix[parle] ** 2).mean())) if parle.any() else 0.0
    if rms > 0:
        voix = voix * min(12.0, 0.1 / rms)
    mus = M.lire_audio(ICI / "sons" / ("fond-tension.mp3" if domaine in ("politique", "guerre", "justice") else "fond-veille.mp3"), duree)
    n = len(voix)
    env = np.convolve(np.abs(voix).mean(axis=1), np.ones(int(0.3 * SR)) / int(0.3 * SR), mode="same")
    g = 0.16 - 0.10 * np.clip(env / 0.02, 0, 1)
    g[int(duree_parole * SR):] = 0.55
    mix = voix + mus * g[:, None]
    f = int(2.5 * SR)
    mix[-f:] *= np.linspace(1, 0, f)[:, None]
    gen = M.lire_audio(ICI / "sons" / "generique.mp3", 2.0)
    i0 = int((duree_parole + 0.1) * SR)
    mix[i0:i0 + len(gen)] += gen[: max(0, n - i0)] * 0.45
    pic = np.abs(mix).max()
    if pic > 0.95:
        mix *= 0.95 / pic
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype("<i2").tobytes())
    M.normaliser(wav, -15.0)

    # 5) image par image : vidéo + zoom + incrustations
    sortie = ROOT / "docs" / "videos" / nom
    sortie.mkdir(parents=True, exist_ok=True)
    mp4 = sortie / "video.mp4"
    dec = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", str(coupe), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-i", str(wav), "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                            "-movflags", "+faststart", "-shortest", str(mp4)], stdin=subprocess.PIPE)
    papier = M.fond("papier")
    taille = W * H * 3
    n_img = int(duree * FPS)
    tri = sorted(calques, key=lambda c: c.t_in)
    derniere = None
    print(f"• Rendu de {n_img} images…")
    for k in range(n_img):
        t = k / FPS
        if t < duree_parole:
            brut = dec.stdout.read(taille)
            if len(brut) == taille:
                derniere = Image.frombytes("RGB", (W, H), brut)
            img = derniere.copy() if derniere else Image.new("RGB", (W, H))
            z = zoom_a(t)
            if z > 1.001:
                cw, ch = int(W / z), int(H / z)
                x0, y0 = (W - cw) // 2, int((H - ch) * 0.4)
                img = img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BILINEAR)
            frame = img.convert("RGBA")
            # léger voile en bas pour la lisibilité des sous-titres
            frame.alpha_composite(VOILE)
        else:
            p = M.ease_io((t - duree_parole) / 0.4)
            frame = (derniere.convert("RGBA") if derniere else papier.copy())
            if p < 1:
                frame = frame.copy()
                hh = int(H * p)
                frame.paste(papier.crop((0, H - hh, W, H)), (0, H - hh))
            else:
                frame = papier.copy()
        for c in tri:
            if c.t_in > t:
                break
            if c.actif(t):
                c.dessiner(frame, t)
        enc.stdin.write(frame.convert("RGB").tobytes())
    dec.stdout.close()
    enc.stdin.close()
    enc.wait()
    dec.wait()

    # cover + description + méta
    cover_facecam(coupe, titre, domaine, sortie / "cover.jpg", t=min(2.0, duree_parole / 3))
    texte = " ".join(m["mot"] for m in mots_c)
    credit = cons.get("credit", "")
    desc = f"{titre}\n\n" + (cons.get("description", "") + "\n\n" if cons.get("description") else "") + (f"Images : {credit}\n\n" if credit else "") + \
        f"{M.MEDIA['nom']} · {M.MEDIA.get('baseline', '')}\n\n#IA #intelligenceartificielle #apprendresurtiktok\n"
    (sortie / "description.txt").write_text(desc, encoding="utf-8")
    (sortie / "transcription.txt").write_text(texte + "\n", encoding="utf-8")
    (sortie / "meta.json").write_text(json.dumps({"duree": round(duree, 1), "voix": "vraie", "format": "facecam", "rendu_le": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
                                                  "temps_de_rendu_s": round(time.time() - t_debut), "duree_rush": round(info["duree"], 1)}, ensure_ascii=False), encoding="utf-8")
    # fiche du sujet (pour la plateforme), créée si elle n'existe pas encore
    fiche = ROOT / "sujets" / nom / "sujet.json"
    if not fiche.exists():
        fiche.parent.mkdir(parents=True, exist_ok=True)
        fiche.write_text(json.dumps({"titre": titre or nom, "statut": "montage", "domaine": domaine, "format": "facecam", "origine": "facecam",
                                     "angle": "", "resume": "", "cree_le": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "sources": [], "faits": []},
                                    ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✓ Facecam prête : {mp4.relative_to(ROOT)} ({duree:.0f} s, rendu en {time.time() - t_debut:.0f} s)")
    return mp4


def cover_facecam(video: Path, titre: str, domaine: str, sortie: Path, t: float = 2.0) -> None:
    """Cover d'une facecam : une image de la vidéo, voile encre en bas, domaine + titre en Big Shoulders, nom du média."""
    brut = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                          capture_output=True, check=True).stdout
    img = Image.frombytes("RGB", (W, H), brut[: W * H * 3]).convert("RGBA")
    a = np.clip((np.arange(H) - 900) / 700, 0, 1) ** 1.3 * 0.88
    voile = Image.new("RGBA", (W, H), (10, 23, 41, 0))
    voile.putalpha(Image.fromarray((np.repeat(a[:, None], W, axis=1) * 255).astype(np.uint8)))
    img.alpha_composite(voile)
    atelier = C.Atelier()
    try:
        rs = atelier.rendre(
            f'<div class="calque marque sur-video" data-id="m" style="position:absolute;left:72px;top:190px;color:var(--papier)">{C.esc(M.MEDIA["nom"])}<i></i></div>'
            f'<div class="calque c bandeau-fc" data-id="t" style="top:1040px"><div class="kicker">{C.esc(M.THEMES.get(domaine, ""))}</div>'
            f'<div class="titre-fc" style="font-size:80px">{C.inline(titre)}</div></div>', sombre=True)
    finally:
        atelier.fermer()
    for r in rs:
        y = r["y"] if r["id"] == "m" else min(r["y"], 1440 - r["h"])
        img.alpha_composite(r["img"], (int(r["x"]), int(y)))
    img.convert("RGB").save(sortie, quality=90)


def _voile() -> Image.Image:
    a = np.zeros((H, W), np.float32)
    y = np.arange(H)
    prof = np.clip((y - 1000) / 600, 0, 1) ** 1.5 * 0.55
    a[:] = prof[:, None]
    im = Image.new("RGBA", (W, H), (10, 23, 41, 0))
    im.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    return im


VOILE = _voile()

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("rush")
    ap.add_argument("titre", nargs="?", default="")
    ap.add_argument("domaine", nargs="?", default="")
    ap.add_argument("--nom", default="")
    a = ap.parse_args()
    monter_facecam(Path(a.rush), a.titre, a.domaine, a.nom)
