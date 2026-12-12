"""
Moteur de la veille IA / tech.

A chaque passage (toutes les 30 min via GitHub Actions) :
  1. lit toutes les sources de sources.yml
  2. garde les infos des 7 derniers jours
  3. classe chaque info par thème
  4. regroupe les articles qui parlent du même sujet
  5. calcule l'importance de chaque sujet
  6. écrit docs/data.json (lu par le site)
  7. envoie une alerte sur le téléphone pour les gros sujets (ntfy)
"""

from __future__ import annotations

import calendar
import hashlib
import html
import json
import os
import re
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import feedparser
import requests
import yaml

try:
    from traduction import Traducteur, est_anglais
except ImportError:  # lancé depuis un autre dossier
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from traduction import Traducteur, est_anglais

ROOT = Path(__file__).resolve().parent.parent
SOURCES_FILE = ROOT / "sources.yml"
STORE_FILE = ROOT / "state" / "items.json"
ALERTED_FILE = ROOT / "state" / "alerted.json"
OUTPUT_FILE = ROOT / "docs" / "data" / "veille.json"

KEEP_DAYS = 7
CLUSTER_WINDOW_H = 72
MAX_ALERTS_PER_RUN = 3
ALERT_MAX_AGE_H = 8
USER_AGENT = "Mozilla/5.0 (compatible; VeilleIA/1.0; +https://github.com)"

NOW = time.time()

# ------------------------------------------------------------------
# Domaines de la société touchés par l'IA
# (mots-clés cherchés dans le titre + le résumé, sans accents, FR + EN)
# ------------------------------------------------------------------
THEMES = {
    "travail": {
        "label": "Travail & emploi",
        "motifs": r"\bemplois?\b|\bjobs?\b|\btravail|travailleu|\bworkers?\b|workforce|workplace|salari|licenci|layoffs?|chomage|unemploy|recrut|hiring|\bmetiers?\b|professions?\b|automatis|syndicat|\bunions?\b|freelance|productivit|cadres?\b|employ",
    },
    "ecole": {
        "label": "École & éducation",
        "motifs": r"\becoles?\b|\beleves?\b|enseignant|professeur|\bprofs?\b|education|\bstudents?\b|etudiant|universit|lycee|college|\bschools?\b|teachers?|classroom|triche|cheating|devoirs|homework|\bbac\b|examen|\bexams?\b|apprentissage|learning",
    },
    "sante": {
        "label": "Santé & médecine",
        "motifs": r"\bsante\b|health|medic|medecin|doctors?|hopita|hospital|patients?|cancer|diagnos|\bsoins?\b|therap|psychiatr|pharma|drug discovery|medicament|clinique|clinical|maladie|disease|alphafold",
    },
    "culture": {
        "label": "Culture & création",
        "motifs": r"artistes?\b|\bartists?\b|musique|\bmusic|cinema|\bfilms?\b|hollywood|acteurs?\b|actors?\b|ecrivain|writers?|\blivres?\b|\bbooks?\b|editeur|publishers?|droit d.auteur|copyright|createur|creators?|illustrat|doublage|dubbing|jeux? video|video games?|\bart\b|photograph|chanteu|singer|spotify|netflix",
    },
    "info": {
        "label": "Info & médias",
        "motifs": r"journalis|\bpresse\b|\bmedias?\b|\bnews(rooms?|papers?)?\b|deepfake|desinformation|disinformation|misinformation|fake news|infox|fact.?check|propagand|reseaux sociaux|social media|tiktok|youtube|\bmeta\b|facebook|instagram|moteur de recherche|google search|wikipedia|slop",
    },
    "politique": {
        "label": "Politique & démocratie",
        "motifs": r"regulat|reglement|ai act|\bloi\b|\blaws?\b|legislat|congress|senat|parlement|parliament|gouvernement|government|white house|maison.blanche|trump|macron|commission europ|bruxelles|brussels|election|\bvotes?\b|democra|souverain|sovereign|geopoli|\bchin|beijing|pekin|etats.unis|export|sanction|ministre|minister|\beu\b|\bue\b|europe|policy|politi",
    },
    "justice": {
        "label": "Justice & libertés",
        "motifs": r"lawsuit|\bproces\b|tribunal|\bcourts?\b|\bjuges?\b|\bjudges?\b|plainte|\bsues?\b|\bsued\b|condamn|police|surveillance|reconnaissance faciale|facial recognition|vie privee|privacy|donnees personnelles|personal data|rgpd|gdpr|\bcnil\b|discrimin|\bbiais\b|\bbias|human rights|droits de l.homme|libertes?\b|civil liberties|avocat|lawyer",
    },
    "planete": {
        "label": "Planète & énergie",
        "motifs": r"climat|climate|energie|energy|electricit|electric|nucleaire|nuclear|\beau\b|\bwater\b|data ?cent|datacenter|centres? de donnees|emissions?\b|carbone|carbon|environnement|environment|ecolog|sobriete|consommation",
    },
    "guerre": {
        "label": "Guerre & sécurité",
        "motifs": r"\barmees?\b|\barmy\b|militai|military|defense|pentagon|guerre|\bwars?\b|warfare|\bdrones?\b|\barmes?\b|weapon|cyber|hack|attaque|attack|ukraine|israel|gaza|\botan\b|\bnato\b|renseignement|espionn|terror|bioweapon|securite nationale|national security",
    },
    "economie": {
        "label": "Économie & argent",
        "motifs": r"\bbulle\b|bubble|investi|milliards?|billions?|valorisation|valuation|bourse|stocks?\b|\bmarches?\b|\bmarkets?\b|levee de fonds|funding|\braises?\b|\bipo\b|inegalit|inequalit|\bpib\b|\bgdp\b|croissance|economi|revenue|chiffre d.affaires|rentab|profit",
    },
    "quotidien": {
        "label": "Vie quotidienne & relations",
        "motifs": r"compagnon|companion|relation|\bcouples?\b|\bamour|\blove\b|solitude|lonel|\bados?\b|adolescen|\bteens?\b|teenager|\benfants?\b|children|\bkids\b|\bparents?\b|sante mentale|mental health|suicide|addiction|dependan|famille|family|vie quotidienne|daily life|assistant vocal|amitie|friendship|girlfriend|boyfriend|seniors?\b|personnes agees|elderly",
    },
    "sport": {
        "label": "Sport",
        "motifs": r"\bsports?\b|football|\bfoot\b|soccer|\bligue\b|\bfifa\b|\buefa\b|athlet|arbitr|referee|\bvar\b|\bclubs?\b|entraineur|\bcoachs?\b|olymp|\bnba\b|\bnfl\b|tennis|cyclisme|\bf1\b|formula 1|rugby",
    },
    "tech": {
        "label": "Modèles & tech",
        "motifs": r"chatgpt|\bgpt|openai|\bclaude\b|anthropic|gemini|\bllama|mistral|deepseek|\bqwen|\bgrok\b|\bxai\b|\bllms?\b|language model|modele de langage|\bmodeles?\b|\bmodels?\b|chatbot|copilot|perplexity|\bagents?\b|robot|humano|nvidia|\bpuces?\b|\bchips?\b|\bgpus?\b|semiconduct|tsmc|\bsora\b|midjourney|benchmark|reasoning|raisonnement",
    },
}
THEME_ORDER = ["travail", "ecole", "sante", "culture", "info", "politique", "justice", "planete", "guerre", "economie", "quotidien", "sport", "tech"]
SOCIETE = set(THEME_ORDER) - {"tech"}
THEME_RE = {k: re.compile(v["motifs"]) for k, v in THEMES.items()}

# Pour les sources généralistes : on ne garde que ce qui touche à l'IA / tech de pointe
AI_FILTER_RE = re.compile(
    r"\bia\b|intelligence artificielle|artificial intelligence|chatgpt|openai|anthropic|\bclaude\b|gemini|\bllms?\b|mistral ai|deepseek|robot|humano|nvidia|machine learning|deep learning|neural|neurone|copilot|\bgrok\b|\bllama|agent ia|ai agent|data ?cent|centre de donnees|generati|\bgpt"
)
AI_UPPER_RE = re.compile(r"\bAI\b|\bIA\b")

# Mots qui signalent une annonce / un lancement
LAUNCH_RE = re.compile(
    r"launch|unveil|introduc|announc|releas|rolls? out|now available|debuts?|\blance\b|lancement|devoile|presente|annonce|sortie|disponible|nouveau modele|new model"
)
MODEL_NAME_RE = re.compile(
    r"\bgpt|\bclaude\b|gemini|\bllama|mistral|\bgrok\b|deepseek|\bqwen|\bo\d\b|sora|\bveo\b|\bmodels?\b|\bmodele"
)

STOPWORDS = set(
    """
    the a an and or of to in on for with by at from as is are was were be been it its this that these those
    new news says said will can could would after before over into about how why what who when where than
    more most just now amid up out off not no yes you your our their his her they we us has have had
    report reports reportedly week today year years first latest live update updates via vs
    le la les un une des du de d l et ou en au aux pour par sur dans avec sans sous chez est sont ete etre
    ce cet cette ces son sa ses leur leurs qui que quoi dont plus moins tres tout tous toute toutes
    nouveau nouvelle nouveaux nouvelles selon apres avant face contre comme fait faire va vont peut
    ai ia intelligence artificielle artificial launches launch launched lance lancement unveils unveil
    announces announce annonce introduces introducing releases release presente devoile
    """.split()
)


# ------------------------------------------------------------------
# Outils texte
# ------------------------------------------------------------------
TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")


def clean_text(s: str | None) -> str:
    if not s:
        return ""
    s = TAG_RE.sub(" ", s)
    s = html.unescape(s)
    return SPACE_RE.sub(" ", s).strip()


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s.replace("’", "'").replace("'", " ")


BIGRAMS = [(re.compile(r"\bAI Act\b", re.I), "AIAct"), (re.compile(r"\bdata cent(er|re)s?\b", re.I), "Datacenter")]


def tokens(title: str) -> tuple[set[str], set[str], set[str]]:
    """Mots utiles d'un titre, mots « forts » (noms propres) et « très forts » (GPT-6, AI Act…)."""
    for rx, rep in BIGRAMS:
        title = rx.sub(rep, title)
    words = re.findall(r"[\w][\w\-\.]*[\w]|\w", title)
    all_t, strong, very = set(), set(), set()
    for i, w in enumerate(words):
        n = norm(w).replace("-", "").replace(".", "")
        if not n or n in STOPWORDS:
            continue
        has_digit = any(ch.isdigit() for ch in n)
        if len(n) < 3 and not has_digit:
            continue
        if len(n) > 4 and n.endswith("s") and not n.endswith("ss") and not has_digit:
            n = n[:-1]  # pluriels : delays -> delay
        all_t.add(n)
        inner_caps = any(ch.isupper() for ch in w[1:])
        if (has_digit and any(ch.isalpha() for ch in n)) or w in ("AIAct", "Datacenter"):
            very.add(n)
            strong.add(n)
        elif inner_caps or (i > 0 and w[:1].isupper()):
            strong.add(n)
    return all_t, strong, very


def item_id(link: str, title: str) -> str:
    return hashlib.sha1((link or title).encode("utf-8")).hexdigest()[:12]


# ------------------------------------------------------------------
# Lecture des sources
# ------------------------------------------------------------------
def load_sources() -> list[dict]:
    data = yaml.safe_load(SOURCES_FILE.read_text(encoding="utf-8"))
    return [s for s in data.get("sources", []) if s and s.get("url")]


def fetch_source(src: dict) -> tuple[dict, list[dict]]:
    status = {"nom": src["nom"], "type": src.get("type", "presse"), "ok": False, "nb": 0, "erreur": None}
    try:
        r = requests.get(src["url"], headers={"User-Agent": USER_AGENT}, timeout=25)
        if r.status_code != 200:
            status["erreur"] = f"HTTP {r.status_code}"
            return status, []
        feed = feedparser.parse(r.content)
        if not feed.entries:
            status["erreur"] = "flux vide ou illisible"
            return status, []
    except Exception as e:  # réseau, timeout…
        status["erreur"] = type(e).__name__
        return status, []

    items = []
    for e in feed.entries[:80]:
        title = clean_text(e.get("title"))
        link = e.get("link") or ""
        if not title:
            continue
        ts = None
        for key in ("published_parsed", "updated_parsed", "created_parsed"):
            if e.get(key):
                try:
                    ts = calendar.timegm(e[key])
                    break
                except Exception:
                    pass
        summary = clean_text(e.get("summary") or e.get("description"))
        source_name = src["nom"]
        if src.get("agregateur"):
            # Google News : "Titre - Média"
            pub = (e.get("source") or {}).get("title") if isinstance(e.get("source"), dict) else None
            m = re.match(r"^(.*)\s[-–]\s([^-–]+)$", title)
            if m:
                title = m.group(1).strip()
                pub = pub or m.group(2).strip()
            if pub:
                source_name = pub
            # pages de rubrique (« Hacking », « Technology + Computing ») : pas des articles
            if len(title.split()) < 4 or re.search(r"\w \+ \w", title):
                continue
            summary = ""  # le résumé Google News ne fait que répéter le titre
        if src.get("filtre_ia"):
            blob = title + " " + summary[:600]
            if not (AI_FILTER_RE.search(norm(blob)) or AI_UPPER_RE.search(blob)):
                continue
        items.append(
            {
                "id": item_id(link, title),
                "titre": title,
                "lien": link,
                "source": source_name,
                "flux": src["nom"],
                "type": src.get("type", "presse"),
                "fiabilite": int(src.get("fiabilite", 2)),
                "date": ts,
                "resume": summary[:320],
                "domaine": src.get("domaine"),
            }
        )
    status["ok"] = True
    status["nb"] = len(items)
    return status, items


# ------------------------------------------------------------------
# Tri par thème
# ------------------------------------------------------------------
def classify(item: dict) -> list[str]:
    blob_title = norm(item["titre"])
    blob_all = blob_title + " " + norm(item.get("resume", ""))[:400]
    scores = {}
    for k, rx in THEME_RE.items():
        n = 2 * len(rx.findall(blob_title)) + len(rx.findall(blob_all))
        if n:
            scores[k] = n
    dom = item.get("domaine")
    if dom in THEMES:
        scores[dom] = scores.get(dom, 0) + 3
    elif item["type"] == "politique":
        scores["politique"] = scores.get("politique", 0) + 2
    if not scores:
        return ["autre"]
    return sorted(scores, key=lambda k: (-scores[k], THEME_ORDER.index(k)))


# ------------------------------------------------------------------
# Regroupement des articles qui parlent du même sujet
# ------------------------------------------------------------------
def same_story(a: dict, b: dict) -> bool:
    A, B = a["_tok"], b["_tok"]
    if not A or not B:
        return False
    inter = A & B
    if not inter:
        return False
    overlap = len(inter) / min(len(A), len(B))
    very = inter & a["_very"] & b["_very"]
    strong = inter & a["_strong"] & b["_strong"]
    sim = sum(3 if t in very else 2 if t in strong else 1 for t in inter)
    if len(inter) >= 3 and overlap >= 0.5:
        return True
    if sim >= 4 and overlap >= 0.34:
        return True
    if very and sim >= 4 and abs(a["_t"] - b["_t"]) <= 36 * 3600:
        return True
    return False


def build_clusters(items: list[dict]) -> list[list[dict]]:
    items = sorted(items, key=lambda x: x["_t"])
    clusters: list[list[dict]] = []
    window = CLUSTER_WINDOW_H * 3600
    for it in items:
        placed = False
        for cl in reversed(clusters):
            if it["_t"] - cl[-1]["_t"] > window and it["_t"] - cl[0]["_t"] > window:
                continue
            if any(same_story(it, other) for other in cl if abs(it["_t"] - other["_t"]) <= window):
                cl.append(it)
                placed = True
                break
        if not placed:
            clusters.append([it])
    return clusters


# ------------------------------------------------------------------
# Importance
# ------------------------------------------------------------------
TIER_WEIGHT = {1: 3, 2: 2, 3: 1}


def score_cluster(cl: list[dict]) -> dict:
    by_source: dict[str, int] = {}
    for it in cl:
        w = TIER_WEIGHT.get(it["fiabilite"], 1)
        by_source[it["source"]] = max(by_source.get(it["source"], 0), w)
    n_sources = len(by_source)
    base = sum(by_source.values())

    # Titre de référence : source la plus fiable, puis la plus ancienne
    rep = sorted(cl, key=lambda x: (x["fiabilite"], est_anglais(x["titre"]), x["_t"]))[0]  # à fiabilité égale, un titre en français
    rep_norm = norm(rep["titre"])
    launch = bool(LAUNCH_RE.search(rep_norm))
    official_launch = any(
        it["type"] == "labo" and it["fiabilite"] == 1
        and LAUNCH_RE.search(norm(it["titre"])) and MODEL_NAME_RE.search(norm(it["titre"]))
        for it in cl
    )
    themes_vus = {t for it in cl for t in it.get("themes", [])[:2]}
    angle_societe = bool(themes_vus & SOCIETE)
    simple_produit = (not angle_societe) and all(it["type"] == "labo" for it in cl) and not official_launch
    score = base + (2 if launch else 0) + (4 if official_launch else 0) + (3 if angle_societe else 0) - (3 if simple_produit else 0)

    latest = max(it["_t"] for it in cl)
    age_h = (NOW - latest) / 3600
    fraicheur = 1.0 if age_h < 12 else 0.8 if age_h < 24 else 0.6 if age_h < 48 else 0.4

    hot = n_sources >= 4 or score >= 12 or official_launch
    niveau = 3 if hot else 1 if simple_produit else 2 if (n_sources >= 2 or score >= 7) else 1
    return {
        "rep": rep,
        "n_sources": n_sources,
        "score": round(score * fraicheur, 1),
        "score_brut": score,
        "niveau": niveau,
        "lancement_officiel": official_launch,
        "angle_societe": angle_societe,
        "latest": latest,
        "earliest": min(it["_t"] for it in cl),
    }


# ------------------------------------------------------------------
# Alertes téléphone (ntfy.sh, gratuit, sans compte)
# ------------------------------------------------------------------
def send_alerts(clusters_out: list[dict]) -> int:
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    first_run = not ALERTED_FILE.exists()
    alerted = set(json.loads(ALERTED_FILE.read_text())) if not first_run else set()
    site = os.environ.get("SITE_URL", "").strip()

    candidates = [
        c for c in clusters_out
        if c["niveau"] == 3 and c["id"] not in alerted and (NOW - c["derniere_maj"]) / 3600 <= ALERT_MAX_AGE_H
    ]
    candidates.sort(key=lambda c: -c["score"])
    sent = 0
    for c in candidates:
        alerted.add(c["id"])
        if first_run or not topic or sent >= MAX_ALERTS_PER_RUN:
            continue  # 1er passage : on mémorise sans spammer
        n = c["nb_sources"]
        msg = f"{c['source']} · {n} source{'s' if n > 1 else ''} en parle{'nt' if n > 1 else ''}"
        try:
            requests.post(
                "https://ntfy.sh/",
                json={
                    "topic": topic,
                    "title": c["titre"][:200],  # déjà traduit en français
                    "message": msg,
                    "click": c["lien"] or site,
                    "tags": ["rotating_light"],
                    "priority": 4,
                    "actions": ([{"action": "view", "label": "Ouvrir la veille", "url": site}] if site else []),
                },
                timeout=15,
            )
            sent += 1
        except Exception as e:
            print("alerte non envoyée :", e, file=sys.stderr)

    # on ne garde que les 2000 derniers identifiants
    ALERTED_FILE.parent.mkdir(parents=True, exist_ok=True)
    ALERTED_FILE.write_text(json.dumps(sorted(alerted)[-2000:]))
    return sent


# ------------------------------------------------------------------
# Programme principal
# ------------------------------------------------------------------
def main() -> None:
    sources = load_sources()
    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(fetch_source, sources))

    statuses = [s for s, _ in results]
    fresh = [it for _, items in results for it in items]

    # Mémoire des passages précédents (les flux ne gardent pas tout)
    store: dict[str, dict] = {}
    if STORE_FILE.exists():
        try:
            store = {it["id"]: it for it in json.loads(STORE_FILE.read_text())}
        except Exception:
            store = {}

    for it in fresh:
        old = store.get(it["id"])
        it["vu_le"] = old["vu_le"] if old else NOW
        store[it["id"]] = it

    limit = NOW - KEEP_DAYS * 86400
    kept = []
    for it in store.values():
        t = it.get("date") or it["vu_le"]
        t = min(t, NOW)  # dates dans le futur = erreur du flux
        if t < limit:
            continue
        kept.append(it)

    # dédoublonnage : même titre chez la même source
    seen, items = set(), []
    for it in sorted(kept, key=lambda x: x.get("date") or x["vu_le"]):
        key = (it["source"], norm(it["titre"]))
        if key in seen:
            continue
        seen.add(key)
        items.append(it)

    STORE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STORE_FILE.write_text(json.dumps(items, ensure_ascii=False))

    for it in items:
        it["_t"] = min(it.get("date") or it["vu_le"], NOW)
        it["_tok"], it["_strong"], it["_very"] = tokens(it["titre"])
        it["themes"] = classify(it)

    clusters = build_clusters(items)

    # Traduction en français de tout ce qui est en anglais (titres + résumés)
    trad = Traducteur()
    textes = [it["titre"] for it in items] + [it.get("resume", "") for it in items if it.get("resume")]
    fr = trad.traduire_lot(textes)
    trad.enregistrer(garder=set(textes))

    def en_fr(t: str) -> str:
        return fr.get(t, t) if t else t

    out = []
    for cl in clusters:
        info = score_cluster(cl)
        rep = info["rep"]
        themes_count: dict[str, int] = {}
        for it in cl:
            for i, th in enumerate(it["themes"][:2]):
                themes_count[th] = themes_count.get(th, 0) + (2 if i == 0 else 1)
        themes = sorted(themes_count, key=lambda k: (-themes_count[k], (THEME_ORDER + ["autre"]).index(k)))
        members = sorted(cl, key=lambda x: (x["fiabilite"], -x["_t"]))
        out.append(
            {
                "id": cl[0]["id"],
                "titre": en_fr(rep["titre"]),
                "titre_vo": rep["titre"] if rep["titre"] in fr else None,
                "lien": rep["lien"],
                "source": rep["source"],
                "resume": en_fr(rep.get("resume", "")),
                "theme": themes[0],
                "themes": themes[:3],
                "types": sorted({it["type"] for it in cl}),
                "nb_sources": info["n_sources"],
                "score": info["score"],
                "niveau": info["niveau"],
                "lancement_officiel": info["lancement_officiel"],
                "societe": info["angle_societe"],
                "derniere_maj": info["latest"],
                "premiere_vue": info["earliest"],
                "articles": [
                    {
                        "titre": en_fr(it["titre"]),
                        "titre_vo": it["titre"] if it["titre"] in fr else None,
                        "lien": it["lien"],
                        "source": it["source"],
                        "fiabilite": it["fiabilite"],
                        "type": it["type"],
                        "date": it["_t"],
                    }
                    for it in members[:25]
                ],
            }
        )

    out.sort(key=lambda c: -c["derniere_maj"])
    nb_alertes = send_alerts(out)

    data = {
        "genere_le": NOW,
        "themes": {k: THEMES[k]["label"] for k in THEME_ORDER} | {"autre": "Autre"},
        "stats": {
            "articles": len(items),
            "sujets": len(out),
            "gros_sujets": sum(1 for c in out if c["niveau"] == 3),
            "sources_ok": sum(1 for s in statuses if s["ok"]),
            "sources_total": len(statuses),
            "alertes_envoyees": nb_alertes,
            "traductions_nouvelles": trad.nouvelles,
        },
        "sources": sorted(statuses, key=lambda s: (s["ok"], s["nom"])),
        "sujets": out,
    }
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print(
        f"{data['stats']['sources_ok']}/{len(statuses)} sources OK · {len(items)} articles · "
        f"{len(out)} sujets · {data['stats']['gros_sujets']} gros sujets · {nb_alertes} alertes"
    )


if __name__ == "__main__":
    main()
