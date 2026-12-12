"""Convertit sujets/<sujet>/script.md en réglages Remotion (videos/<sujet>.json + .narration.json).
Usage : python3 outils/depuis_script.py <sujet> [--musique cap-tenu]
Le texte lu (narration) = le paragraphe de chaque section, sans le balisage ; les mots en **gras** deviennent des mots-clés des sous-titres."""
import json, re, sys, os
ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.join(ici, '..')
sujet = sys.argv[1]
musique = sys.argv[sys.argv.index('--musique') + 1] if '--musique' in sys.argv else 'cap-tenu'
import unicodedata
src = unicodedata.normalize('NFC', open(os.path.join(racine, '..', 'sujets', sujet, 'script.md'), encoding='utf-8').read())
_, entete, corps = src.split('---', 2)
meta = dict(l.split(':', 1) for l in entete.strip().splitlines() if ':' in l)
meta = {k.strip(): v.strip() for k, v in meta.items()}
sections = re.split(r'^## ', corps, flags=re.M)[1:]
narr, donnees, cles = [], {}, set()
TRANS = ['zoom', 'poussee', 'page', 'balayage', 'zoom', 'poussee', 'page', 'zoom', 'poussee', 'page']
for i, sec in enumerate(sections):
    lignes = sec.strip().splitlines()[1:]
    d, texte = {}, []
    for l in lignes:
        m = re.match(r'^([a-z_]+):\s*(.*)$', l)
        if m and not texte: d[m.group(1)] = m.group(2)
        elif l.strip(): texte.append(l.strip())
    t = ' '.join(texte)
    cles.update(re.findall(r'\*\*([^*]+)\*\*', t))
    t = re.sub(r'\*\*([^*]+)\*\*', r'\1', t)
    sid = f's{i+1}'
    narr.append({'id': sid, 'texte': t})
    donnees[sid] = d
reglages = {
    'scenesDe': 'generique', 'piste': 'rotative', 'musique': musique,
    'sources': meta.get('sources_ecran', ''),
    'transitions': {f's{i+1}': TRANS[i % len(TRANS)] for i in range(1, len(sections))},
    'motsCles': sorted({w for c in cles for w in c.split()}),
    'respiration': 0.45, 'finDuree': 2.8, 'donnees': donnees,
}
json.dump(reglages, open(os.path.join(racine, 'videos', sujet + '.json'), 'w'), ensure_ascii=False, indent=1)
json.dump(narr, open(os.path.join(racine, 'videos', sujet + '.narration.json'), 'w'), ensure_ascii=False, indent=1)
print(sujet, len(narr), 'scènes,', sum(len(n['texte'].split()) for n in narr), 'mots')
