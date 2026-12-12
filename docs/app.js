/* =========================================================
   Rédaction — la plateforme du média (application d'une page)
   - En ligne (GitHub Pages) : on consulte tout.
   - Mode studio (./studio.sh sur le Mac) : les boutons lancent les outils.
   Aucune dépendance, aucun outil de construction : ce fichier suffit.
   ========================================================= */
"use strict";

const REPO = "Paolomtjn/redaction-ia";
const ETAT = { media: null, veille: null, sujets: null, calendrier: null, noms: null, studio: false, cache: {} };

const MODULES = [
  { id: "", nom: "Accueil", ico: "◐", court: "Accueil" },
  { id: "veille", nom: "Veille", ico: "◉", court: "Veille" },
  { id: "conference", nom: "Conférence de rédaction", ico: "▦", court: "Sujets" },
  { id: "scripts", nom: "Scripts", ico: "¶", court: "Scripts" },
  { id: "videos", nom: "Vidéos", ico: "▶", court: "Vidéos" },
  { id: "calendrier", nom: "Calendrier", ico: "▤" },
  { sep: true },
  { id: "identite", nom: "Identité", ico: "◆" },
  { id: "outils", nom: "Outils du studio", ico: "⌘" },
  { id: "mode-emploi", nom: "Mode d'emploi", ico: "?" },
  { id: "rapport", nom: "Rapport de la nuit", ico: "☾" },
];
const ONGLETS = ["", "veille", "conference", "videos"];

const STATUTS = [
  { id: "idee", nom: "Idée", couleur: "#A89F90" },
  { id: "verifier", nom: "À vérifier", couleur: "#B7791F" },
  { id: "script", nom: "Script", couleur: "#1F3B5C" },
  { id: "montage", nom: "Montage", couleur: "#6B4E8A" },
  { id: "pret", nom: "Prêt", couleur: "#FF5B3A" },
  { id: "publie", nom: "Publié", couleur: "#2E6A4B" },
];
const COULEURS_DOMAINES = {
  travail: "#B7791F", ecole: "#2F7A8C", sante: "#B04A5A", culture: "#8A5A9E", info: "#FF5B3A",
  politique: "#1F3B5C", justice: "#5B6770", planete: "#2E6A4B", guerre: "#6B3A2E", economie: "#C29A2E",
  quotidien: "#C2665A", sport: "#3C7D5A", tech: "#3B352D", autre: "#A89F90",
};
const FORMATS = { motion: "Voix off + motion design", facecam: "Facecam + incrustations", breaking: "Breaking (20 s)", carrousel: "Carrousel" };

/* ---------- Outils ---------- */
const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const plur = (n, s, p) => `${n} ${n > 1 ? (p || s + "s") : s}`;

function depuis(ts) {
  const d = (Date.now() / 1000 - ts) / 60;
  if (d < 1) return "à l'instant";
  if (d < 60) return `il y a ${Math.round(d)} min`;
  if (d < 60 * 24) return `il y a ${Math.round(d / 60)} h`;
  const j = Math.round(d / 1440);
  return j === 1 ? "hier" : `il y a ${j} j`;
}
function heure(ts) {
  const d = new Date(ts * 1000), auj = new Date();
  if (d.toDateString() === auj.toDateString()) return d.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
  return d.toLocaleDateString("fr-FR", { day: "numeric", month: "short" });
}
function dateLongue(iso) {
  return new Date(iso + (iso.length === 10 ? "T12:00:00" : "")).toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" });
}
function toast(msg) {
  const t = $("#toast");
  t.textContent = msg; t.classList.add("visible");
  clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove("visible"), 2600);
}
async function json(url, defaut = null) {
  if (ETAT.cache[url]) return ETAT.cache[url];
  try {
    const r = await fetch(url + (url.includes("?") ? "&" : "?") + "v=" + Math.floor(Date.now() / 60000), { cache: "no-store" });
    if (!r.ok) throw new Error(r.status);
    const ct = r.headers.get("content-type") || "";
    const d = url.endsWith(".md") || ct.includes("text/markdown") || ct.includes("text/plain") ? await r.text() : await r.json();
    ETAT.cache[url] = d;
    return d;
  } catch (e) {
    return defaut;
  }
}
function domaineTag(k) {
  const lab = (ETAT.veille && ETAT.veille.themes[k]) || k;
  return `<span class="tag"><i style="background:${COULEURS_DOMAINES[k] || "#999"}"></i>${esc(lab)}</span>`;
}
function copier(txt, bouton) {
  navigator.clipboard.writeText(txt).then(() => {
    toast("Copié dans le presse-papiers");
    if (bouton) { const a = bouton.textContent; bouton.textContent = "Copié ✓"; setTimeout(() => (bouton.textContent = a), 1600); }
  });
}
window.copier = copier;

/* Mini-moteur Markdown (titres, listes, tableaux, code, citations, liens) */
function md(src) {
  const inline = (s) => esc(s)
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>")
    .replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (m, t, u) => `<a href="${u}"${u.startsWith("http") ? ' target="_blank" rel="noopener"' : ""}>${t}</a>`);
  const lignes = src.replace(/\r/g, "").split("\n");
  let out = "", i = 0;
  while (i < lignes.length) {
    let l = lignes[i];
    if (/^```/.test(l)) {
      const buf = []; i++;
      while (i < lignes.length && !/^```/.test(lignes[i])) buf.push(lignes[i++]);
      i++; out += `<pre><code>${esc(buf.join("\n"))}</code></pre>`; continue;
    }
    const h = l.match(/^(#{1,4})\s+(.*)/);
    if (h) { const n = Math.min(h[1].length + 1, 4); out += `<h${n}>${inline(h[2])}</h${n}>`; i++; continue; }
    if (/^>\s?/.test(l)) {
      const buf = []; while (i < lignes.length && /^>\s?/.test(lignes[i])) buf.push(lignes[i++].replace(/^>\s?/, ""));
      out += `<blockquote>${inline(buf.join(" "))}</blockquote>`; continue;
    }
    if (/^\|/.test(l)) {
      const rows = []; while (i < lignes.length && /^\|/.test(lignes[i])) rows.push(lignes[i++]);
      const cells = (r) => r.replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
      const corps = rows.filter((r, k) => !(k === 1 && /^\|[\s:|-]+\|?$/.test(r)));
      out += "<table>" + corps.map((r, k) => `<tr>${cells(r).map((c) => (k === 0 ? `<th>${inline(c)}</th>` : `<td>${inline(c)}</td>`)).join("")}</tr>`).join("") + "</table>";
      continue;
    }
    if (/^\s*([-*]|\d+\.)\s+/.test(l)) {
      const ordonnee = /^\s*\d+\./.test(l); const buf = [];
      while (i < lignes.length && /^\s*([-*]|\d+\.)\s+/.test(lignes[i])) buf.push(lignes[i++].replace(/^\s*([-*]|\d+\.)\s+/, ""));
      const tag = ordonnee ? "ol" : "ul";
      out += `<${tag}>${buf.map((b) => `<li>${inline(b.replace(/^\[x\]\s*/i, "✅ ").replace(/^\[ \]\s*/, "⬜ "))}</li>`).join("")}</${tag}>`; continue;
    }
    if (!l.trim()) { i++; continue; }
    const buf = []; while (i < lignes.length && lignes[i].trim() && !/^(#|```|>|\||\s*([-*]|\d+\.)\s)/.test(lignes[i])) buf.push(lignes[i++]);
    out += `<p>${inline(buf.join(" "))}</p>`;
  }
  return out;
}

/* ---------- Studio (Mac) ---------- */
async function detecterStudio() {
  try {
    const r = await fetch("api/etat", { cache: "no-store" });
    if (r.ok) { const d = await r.json(); ETAT.studio = !!d.studio; }
  } catch (e) { /* en ligne */ }
  document.body.classList.toggle("studio", ETAT.studio);
  const b = $("#mode-badge");
  b.textContent = ETAT.studio ? "Mode studio (Mac)" : "En ligne";
  b.classList.toggle("studio", ETAT.studio);
}
async function api(chemin, corps) {
  const r = await fetch("api/" + chemin, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corps || {}) });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.erreur || "Erreur " + r.status);
  return d;
}
/* Lance une action du studio et affiche son journal en direct */
async function lancer(action, params, boite) {
  if (!ETAT.studio) { toast("Ce bouton marche en mode studio : lance ./studio.sh sur le Mac"); return; }
  const j = typeof boite === "string" ? $(boite) : boite;
  if (j) { j.classList.add("visible"); j.textContent = "Lancement…\n"; }
  try {
    const { job } = await api("action", { action, ...params });
    let fini = false;
    while (!fini) {
      await new Promise((r) => setTimeout(r, 1200));
      const r = await fetch("api/job/" + job, { cache: "no-store" }).then((x) => x.json());
      if (j) { j.textContent = r.journal || "…"; j.scrollTop = j.scrollHeight; }
      fini = r.fini;
      if (fini) {
        toast(r.ok ? "Terminé ✓" : "Échec : regarde le journal");
        ETAT.cache = {}; await chargerDonnees();
        if (r.ok && j && j.dataset.recharger !== "non") setTimeout(route, 800);
      }
    }
  } catch (e) {
    if (j) j.textContent += "\n" + e.message;
    toast(e.message);
  }
}
window.lancer = lancer;

/* Lien d'issue GitHub pré-remplie (pour proposer un sujet depuis le téléphone) */
function lienIssue(titre, corps) {
  return `https://github.com/${REPO}/issues/new?labels=sujet&title=${encodeURIComponent("[Sujet] " + titre)}&body=${encodeURIComponent(corps)}`;
}
async function enFaireUneVideo(id) {
  const s = ETAT.veille.sujets.find((x) => x.id === id);
  if (!s) return;
  if (ETAT.studio) {
    try {
      const d = await api("sujet", { veille_id: id });
      toast("Fiche créée : " + d.slug);
      ETAT.cache = {}; await chargerDonnees();
      location.hash = "#/sujet/" + d.slug;
    } catch (e) { toast(e.message); }
    return;
  }
  const corps = [
    `veille_id: ${s.id}`, "", `**${s.titre}**`, s.titre_vo ? `(${s.titre_vo})` : "", "",
    "Sources :", ...s.articles.slice(0, 8).map((a) => `- [${a.source}] ${a.titre} — ${a.lien}`), "",
    "Angle proposé (facultatif) : ", "",
    "_Envoie cette issue telle quelle : la plateforme crée la fiche du sujet toute seule (colonne « Idée »)._",
  ].join("\n");
  window.open(lienIssue(s.titre, corps), "_blank", "noopener");
}
window.enFaireUneVideo = enFaireUneVideo;

/* ---------- Chargement ---------- */
async function chargerDonnees() {
  const [media, veille, sujets, calendrier] = await Promise.all([
    json("data/media.json", { nom: "Machinal" }),
    json("data/veille.json", null),
    json("data/sujets.json", { sujets: [] }),
    json("data/calendrier.json", { creneaux: [] }),
  ]);
  Object.assign(ETAT, { media, veille, sujets: sujets.sujets || [], calendrier });
  document.querySelectorAll("[data-media-nom]").forEach((e) => (e.textContent = media.nom));
  document.title = "Rédaction · " + media.nom;
  if (veille) $("#maj-veille").textContent = "Veille mise à jour " + depuis(veille.genere_le);
}

/* ---------- Navigation ---------- */
function dessinerNav(actif) {
  const n = ETAT.sujets.length, v = ETAT.sujets.filter((s) => s.video).length;
  const comptes = { conference: n, videos: v, veille: ETAT.veille ? ETAT.veille.stats.gros_sujets : "" };
  $("#nav-liens").innerHTML = MODULES.map((m) =>
    m.sep ? '<div class="sep"></div>' :
    `<a href="#/${m.id}" class="${m.id === actif ? "actif" : ""}"><span class="ico">${m.ico}</span>${m.nom}${comptes[m.id] ? `<span class="compte">${comptes[m.id]}</span>` : ""}</a>`
  ).join("");
  $("#onglets").innerHTML = ONGLETS.map((id) => { const m = MODULES.find((x) => x.id === id);
    return `<a href="#/${id}" class="${id === actif ? "actif" : ""}"><span>${m.ico}</span>${m.court || m.nom}</a>`; }).join("") +
    `<a href="#" onclick="document.getElementById('nav').classList.add('ouverte');return false"><span>☰</span>Plus</a>`;
  const m = MODULES.find((x) => x.id === actif);
  $("#barre-titre").textContent = m && m.id ? m.nom : "";
}

async function route() {
  const h = location.hash.replace(/^#\/?/, "");
  const [page, arg] = h.split("/");
  $("#nav").classList.remove("ouverte");
  const actif = page === "sujet" ? "conference" : page === "script" ? "scripts" : page || "";
  dessinerNav(actif);
  const vue = $("#vue");
  const pages = { "": pageAccueil, veille: pageVeille, conference: pageConference, sujet: pageSujet, scripts: pageScripts, script: pageScript,
    videos: pageVideos, calendrier: pageCalendrier, identite: pageIdentite, outils: pageOutils, "mode-emploi": pageModeEmploi, rapport: pageRapport };
  const f = pages[page] || pageAccueil;
  try { vue.innerHTML = await f(arg ? decodeURIComponent(arg) : undefined); }
  catch (e) { console.error(e); vue.innerHTML = `<div class="vide">Erreur d'affichage : ${esc(e.message)}</div>`; }
  if (vue._apres) { vue._apres(); vue._apres = null; }
  if (!route._premier) route._premier = true; else window.scrollTo(0, 0);
}
function apres(fn) { $("#vue")._apres = fn; }

/* ========================================================= */
/*  ACCUEIL                                                   */
/* ========================================================= */
async function pageAccueil() {
  const v = ETAT.veille, S = ETAT.sujets;
  const rapport = await json("data/rapport.json", null);
  const prets = S.filter((s) => s.statut === "pret");
  const enCours = S.filter((s) => ["verifier", "script", "montage"].includes(s.statut));
  const gros = v ? v.sujets.filter((s) => s.niveau === 3).sort((a, b) => b.score - a.score).slice(0, 6) : [];
  const auj = new Date().toISOString().slice(0, 10);
  const prochains = (ETAT.calendrier.creneaux || []).filter((c) => c.date >= auj).slice(0, 4);
  const taches = aFaire();
  const salut = (() => { const h = new Date().getHours(); return h < 5 ? "Bonne nuit" : h < 12 ? "Bonjour" : h < 18 ? "Bon après-midi" : "Bonsoir"; })();
  return `
  ${rapport ? `<a class="bandeau-rapport" href="#/rapport">
    <div><div class="surtitre">Rapport de la nuit · ${esc(rapport.date || "")}</div>
    <h2>${esc(rapport.titre)}</h2><p>${esc(rapport.resume_court || "")}</p></div><span class="fleche">→</span></a>` : ""}
  <div class="entete"><div><h1>${salut} Paolo.</h1>
    <p class="chapo">${new Date().toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" })} · ${v ? `${v.stats.articles} articles lus dans ${v.stats.sources_ok} sources, ${v.stats.gros_sujets} gros sujets cette semaine.` : "La veille n'a pas encore tourné."}</p></div>
    <div class="actions"><a class="btn plein" href="#/veille">Ouvrir la veille</a>
    <a class="btn en-ligne-seul" target="_blank" rel="noopener" href="${lienIssue("", "Titre, lien(s), angle :\n\n")}">+ Proposer un sujet</a>
    <button class="btn studio-seul" onclick="nouveauSujetLibre()">+ Nouveau sujet</button></div></div>

  <div class="grille g4">
    <a class="kpi" href="#/veille"><b>${v ? v.stats.gros_sujets : "–"}</b><span>gros sujets dans la veille</span></a>
    <a class="kpi" href="#/conference"><b>${enCours.length}</b><span>sujets en préparation</span></a>
    <a class="kpi" href="#/videos"><b>${prets.length}</b><span>vidéos prêtes à publier</span></a>
    <a class="kpi" href="#/calendrier"><b>${S.filter((s) => s.statut === "publie").length}</b><span>publiées</span></a>
  </div>

  <div class="grille g2" style="margin-top:8px">
    <section><h2 class="rubrique">À faire aujourd'hui</h2>
      <div class="panneau"><ul style="margin:0;padding-left:18px">${taches.map((t) => `<li style="margin:6px 0">${t}</li>`).join("")}</ul></div>
    </section>
    <section><h2 class="rubrique">Prochaines publications <small><a href="#/calendrier">calendrier →</a></small></h2>
      ${prochains.length ? `<div class="panneau" style="padding:6px 16px">${prochains.map((c) => { const s = S.find((x) => x.slug === c.sujet);
        return `<div style="display:flex;gap:12px;padding:10px 0;border-bottom:1px solid var(--filet);align-items:baseline">
        <span class="muet petit" style="width:92px;flex:none">${dateLongue(c.date).replace(/^(\w+) /, "$1<br>")}</span>
        <span><b style="font-family:var(--serif);font-weight:600">${esc(s ? s.titre : c.titre || c.sujet)}</b><br><span class="petit muet">${esc(c.heure || "")} · ${esc((c.reseaux || []).join(", "))}</span></span></div>`; }).join("")}</div>` : `<div class="vide">Rien de programmé.</div>`}
    </section>
  </div>

  <h2 class="rubrique">Ça tombe <small>les gros sujets du moment · <a href="#/veille">toute la veille →</a></small></h2>
  <div class="une">${gros.map(carteUne).join("") || '<div class="vide">Pas de gros sujet pour l\'instant.</div>'}</div>

  <h2 class="rubrique">Vidéos prêtes <small><a href="#/videos">toutes les vidéos →</a></small></h2>
  ${S.filter((s) => s.video).length ? `<div class="videos">${S.filter((s) => s.video).slice(0, 3).map(carteVideo).join("")}</div>` : '<div class="vide">Aucune vidéo finie pour l\'instant.</div>'}
  `;
}
function aFaire() {
  const S = ETAT.sujets, t = [];
  const prets = S.filter((s) => s.statut === "pret");
  if (prets.length) t.push(`Relire et publier ${plur(prets.length, "vidéo prête")} : <a href="#/videos">ouvrir les vidéos</a>`);
  S.filter((s) => s.statut === "verifier").forEach((s) => t.push(`Vérifier les faits de « <a href="#/sujet/${s.slug}">${esc(s.titre)}</a> »`));
  S.filter((s) => s.statut === "script").forEach((s) => t.push(`Relire le script « <a href="#/script/${s.slug}">${esc(s.titre)}</a> »`));
  const idees = S.filter((s) => s.statut === "idee").length;
  if (idees) t.push(`Trier ${plur(idees, "idée")} dans la <a href="#/conference">conférence de rédaction</a>`);
  (ETAT.media.a_faire || []).forEach((x) => t.push(esc(x)));
  if (!t.length) t.push("Choisir un sujet dans la veille et cliquer sur « En faire une vidéo ».");
  return t.slice(0, 8);
}
function carteUne(s) {
  return `<article class="une-carte">
    <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">${domaineTag(s.theme)}<span class="pastille rouge">${plur(s.nb_sources, "source")}</span><span class="muet petit">${depuis(s.derniere_maj)}</span></div>
    <h3><a href="${esc(s.lien)}" target="_blank" rel="noopener">${esc(s.titre)}</a></h3>
    ${s.titre_vo ? `<div class="muet petit" style="font-style:italic">${esc(s.titre_vo)}</div>` : ""}
    <div class="pied"><span class="petit muet">${esc(s.source)}</span>
      <button class="btn mini plein" style="margin-left:auto" onclick="enFaireUneVideo('${s.id}')">En faire une vidéo</button></div>
  </article>`;
}

/* ========================================================= */
/*  VEILLE                                                    */
/* ========================================================= */
const FV = { theme: "tous", q: "", tri: "recent", societe: false, limite: 60, gardes: false };
function gardes() { try { return new Set(JSON.parse(localStorage.getItem("gardes") || "[]")); } catch (e) { return new Set(); } }
window.garder = (id, b) => { const g = gardes(); g.has(id) ? g.delete(id) : g.add(id); localStorage.setItem("gardes", JSON.stringify([...g])); b.classList.toggle("on"); b.textContent = g.has(id) ? "★" : "☆"; };
window.basculer = (id) => $("#art-" + id).classList.toggle("ouvert");
window.filtreVeille = (k, v) => { FV[k] = v; FV.limite = 60; dessinerFil(); };

async function pageVeille() {
  const v = ETAT.veille;
  if (!v) return `<div class="entete"><div><h1>Veille</h1></div></div><div class="vide">La veille n'a pas encore tourné. Elle se met à jour toute seule toutes les 30 minutes.</div>`;
  const compte = {};
  v.sujets.forEach((s) => (compte[s.theme] = (compte[s.theme] || 0) + 1));
  const gros = v.sujets.filter((s) => s.niveau === 3).sort((a, b) => b.derniere_maj - a.derniere_maj).slice(0, 9);
  const ko = v.sources.filter((s) => !s.ok);
  apres(dessinerFil);
  return `
  <div class="entete"><div><h1>Veille</h1>
    <p class="chapo">${v.stats.articles} articles de ${v.stats.sources_ok} sources sur 7 jours, regroupés en ${v.stats.sujets} sujets. Titres traduits en français (titre d'origine en dessous). Mise à jour ${depuis(v.genere_le)}.</p></div></div>
  <h2 class="rubrique" style="margin-top:0">Ça tombe <small>repris par 4 sources ou plus, ou annonce officielle</small></h2>
  <div class="une">${gros.map(carteUne).join("")}</div>
  <h2 class="rubrique">Le fil</h2>
  <div class="filtres">
    <button class="filtre ${FV.theme === "tous" ? "actif" : ""}" onclick="filtreVeille('theme','tous');majFiltres(this)">Tout <span class="n">${v.sujets.length}</span></button>
    ${Object.keys(v.themes).filter((k) => compte[k]).map((k) => `<button class="filtre ${FV.theme === k ? "actif" : ""}" onclick="filtreVeille('theme','${k}');majFiltres(this)"><i style="background:${COULEURS_DOMAINES[k]}"></i>${esc(v.themes[k])} <span class="n">${compte[k]}</span></button>`).join("")}
  </div>
  <div class="outils-veille">
    <input class="recherche" type="search" placeholder="Chercher (ex. : AI Act, Mistral, école…)" value="${esc(FV.q)}" oninput="filtreVeille('q', this.value)">
    <select onchange="filtreVeille('tri', this.value)"><option value="recent">Plus récents</option><option value="important" ${FV.tri === "important" ? "selected" : ""}>Plus importants</option></select>
    <label class="petit"><input type="checkbox" ${FV.societe ? "checked" : ""} onchange="filtreVeille('societe', this.checked)"> Angle société seulement</label>
    <label class="petit"><input type="checkbox" ${FV.gardes ? "checked" : ""} onchange="filtreVeille('gardes', this.checked)"> ★ Mis de côté</label>
  </div>
  <div class="fil" id="fil"></div>
  <details style="margin-top:30px"><summary class="petit" style="cursor:pointer"><b>État des sources</b> : ${v.stats.sources_ok}/${v.stats.sources_total} en marche${ko.length ? ` · ${ko.length} en panne` : ""}</summary>
    <div class="sources-etat">${v.sources.map((s) => `<div><span class="${s.ok ? "ok" : "ko"}">${s.ok ? "●" : "○"}</span> ${esc(s.nom)} <span class="muet">${s.ok ? s.nb : esc(s.erreur)}</span></div>`).join("")}</div></details>`;
}
window.majFiltres = (b) => { b.parentNode.querySelectorAll(".filtre").forEach((x) => x.classList.remove("actif")); b.classList.add("actif"); };
window.plusFil = () => { FV.limite += 60; dessinerFil(); };
function dessinerFil() {
  const el = $("#fil"); if (!el) return;
  const v = ETAT.veille, g = gardes();
  const q = FV.q.trim().toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
  let L = v.sujets.filter((s) =>
    (FV.theme === "tous" || s.themes.includes(FV.theme)) && (!FV.societe || s.societe) && (!FV.gardes || g.has(s.id)) &&
    (!q || (s.titre + " " + (s.titre_vo || "") + " " + s.source + " " + s.resume).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").includes(q)));
  L.sort(FV.tri === "important" ? (a, b) => b.score - a.score : (a, b) => b.derniere_maj - a.derniere_maj);
  const total = L.length; L = L.slice(0, FV.limite);
  el.innerHTML = L.map((s) => `
    <div class="sujet ${s.niveau === 3 ? "chaud" : ""}">
      <div class="heure">${heure(s.derniere_maj)}</div>
      <div>
        <a class="titre" href="${esc(s.lien)}" target="_blank" rel="noopener">${esc(s.titre)}</a>
        ${s.titre_vo ? `<div class="vo">${esc(s.titre_vo)}</div>` : ""}
        <div class="meta">${s.themes.slice(0, 2).map(domaineTag).join("")}<span>${esc(s.source)}</span>
          ${s.nb_sources > 1 ? `<button class="lien-sources" onclick="basculer('${s.id}')">${s.nb_sources} sources ▾</button>` : ""}
          ${s.lancement_officiel ? '<span class="pastille ocre">annonce officielle</span>' : ""}</div>
        ${s.nb_sources > 1 ? `<div class="articles" id="art-${s.id}"><ul>${s.articles.map((a) => `<li><a href="${esc(a.lien)}" target="_blank" rel="noopener">${esc(a.titre)}</a> <span class="muet">· ${esc(a.source)}</span></li>`).join("")}</ul></div>` : ""}
      </div>
      <div class="actions"><button class="btn mini" onclick="enFaireUneVideo('${s.id}')">En faire une vidéo</button>
        <button class="etoile ${g.has(s.id) ? "on" : ""}" title="Mettre de côté" onclick="garder('${s.id}', this)">${g.has(s.id) ? "★" : "☆"}</button></div>
    </div>`).join("") + (total > L.length ? `<button class="btn discret plus" onclick="plusFil()">Afficher plus (${total - L.length} restants)</button>` : "")
    + (total ? "" : '<div class="vide">Aucun sujet ne correspond.</div>');
}

/* ========================================================= */
/*  CONFÉRENCE DE RÉDACTION                                   */
/* ========================================================= */
async function pageConference() {
  const S = ETAT.sujets;
  return `
  <div class="entete"><div><h1>Conférence de rédaction</h1>
    <p class="chapo">Chaque sujet avance de gauche à droite. Une fiche par sujet : sources, faits vérifiés, angle, script, vidéo.</p></div>
    <div class="actions">
      <a class="btn plein en-ligne-seul" target="_blank" rel="noopener" href="${lienIssue("", "Titre :\nLien(s) :\nAngle :\nDomaine :\n")}">+ Proposer un sujet</a>
      <button class="btn plein studio-seul" onclick="nouveauSujetLibre()">+ Nouveau sujet</button></div></div>
  <div class="kanban">${STATUTS.map((st) => { const L = S.filter((s) => s.statut === st.id);
    return `<div class="colonne"><h3><i style="background:${st.couleur}"></i>${st.nom}<span class="n">${L.length}</span></h3>
      ${L.map(carteFiche).join("") || '<div class="muet petit" style="padding:4px">—</div>'}</div>`; }).join("")}</div>
  <p class="petit muet">En ligne, « Proposer un sujet » ouvre une page GitHub déjà remplie : envoie-la, et la fiche apparaît toute seule dans « Idée » en moins d'une minute.</p>`;
}
function carteFiche(s) {
  return `<a class="fiche" href="#/sujet/${s.slug}">${domaineTag(s.domaine)}<h4>${esc(s.titre)}</h4>
    <div class="bas"><span>${esc(FORMATS[s.format] || s.format || "")}</span>${s.script ? `<span>· ${Math.round(s.script.duree)} s</span>` : ""}${s.sources ? `<span>· ${plur(s.sources.length, "source")}</span>` : ""}</div>
    ${s.video ? `<img loading="lazy" src="${esc(s.video.cover)}" alt="">` : ""}</a>`;
}
window.nouveauSujetLibre = async () => {
  const titre = prompt("Titre du sujet ?"); if (!titre) return;
  const lien = prompt("Lien d'un article (facultatif) :") || "";
  try { const d = await api("sujet", { titre, lien }); ETAT.cache = {}; await chargerDonnees(); location.hash = "#/sujet/" + d.slug; } catch (e) { toast(e.message); }
};
window.changerStatut = async (slug, statut) => {
  try { await api("statut", { slug, statut }); ETAT.cache = {}; await chargerDonnees(); route(); toast("Statut : " + STATUTS.find((s) => s.id === statut).nom); } catch (e) { toast(e.message); }
};

async function pageSujet(slug) {
  const s = ETAT.sujets.find((x) => x.slug === slug);
  if (!s) return `<div class="vide">Sujet introuvable.</div>`;
  const i = STATUTS.findIndex((x) => x.id === s.statut);
  return `
  <p class="petit"><a href="#/conference">← Conférence de rédaction</a></p>
  <div class="entete"><div>${domaineTag(s.domaine)}<h1 style="margin-top:6px">${esc(s.titre)}</h1>
    ${s.angle ? `<p class="chapo"><b>Angle :</b> ${esc(s.angle)}</p>` : ""}</div>
    <div class="actions">
      ${s.script ? `<a class="btn" href="#/script/${s.slug}">Lire le script</a>` : ""}
      <button class="btn studio-seul" onclick="lancer('preparer',{slug:'${s.slug}'},'#jf')">Préparer le sujet</button>
      <button class="btn studio-seul" onclick="lancer('voix',{slug:'${s.slug}'},'#jf')">Générer la voix</button>
      <button class="btn rouge studio-seul" onclick="lancer('monter',{slug:'${s.slug}'},'#jf')">Monter la vidéo</button>
      ${s.video ? `<button class="btn studio-seul" onclick="lancer('publier',{slug:'${s.slug}'},'#jf')">Mettre en ligne sur la plateforme</button>` : ""}
    </div></div>
  <div class="etapes">${STATUTS.map((x, k) => `<span class="${k < i ? "fait" : k === i ? "ici" : ""}" ${ETAT.studio ? `style="cursor:pointer" onclick="changerStatut('${s.slug}','${x.id}')"` : ""}>${x.nom}</span>`).join("")}</div>
  <pre class="journal-studio" id="jf"></pre>
  <div class="fiche-detail">
    <div>
      ${s.resume ? `<div class="panneau" style="margin-bottom:16px"><h3>Résumé</h3><div class="texte" style="font-size:15px">${md(s.resume)}</div></div>` : ""}
      <div class="panneau" style="margin-bottom:16px"><h3>Faits vérifiés</h3>
        ${(s.faits || []).length ? `<ol class="faits">${s.faits.map((f) => `<li>${f.verifie ? '<span class="v">✓</span> ' : '<span class="pastille ocre">à vérifier</span> '}${esc(f.fait)} <span class="muet petit">${(f.sources || []).map((k) => `[${k + 1}]`).join(" ")}</span></li>`).join("")}</ol>` : '<p class="muet">Pas encore de faits vérifiés.</p>'}</div>
      ${s.script ? `<div class="panneau"><h3>Script · ${s.script.mots} mots · ≈ ${Math.round(s.script.duree)} s</h3>
        <div class="script">${s.script.blocs.slice(0, 3).map(blocScript).join("")}</div>
        <p><a class="btn discret" href="#/script/${s.slug}">Script complet →</a></p></div>` : ""}
    </div>
    <div>
      ${s.video ? `<div class="video-carte" style="margin-bottom:16px"><video controls playsinline preload="metadata" poster="${esc(s.video.cover)}" src="${esc(s.video.mp4)}"></video></div>` : ""}
      <div class="panneau" style="margin-bottom:16px"><dl class="infos">
        <dt>Statut</dt><dd>${STATUTS[i] ? STATUTS[i].nom : s.statut}</dd>
        <dt>Format</dt><dd>${esc(FORMATS[s.format] || s.format)}</dd>
        <dt>Domaine</dt><dd>${domaineTag(s.domaine)}</dd>
        ${s.publication && s.publication.date ? `<dt>Publication</dt><dd>${dateLongue(s.publication.date)} · ${esc((s.publication.reseaux || []).join(", "))}</dd>` : ""}
        <dt>Créé le</dt><dd>${esc(s.cree_le || "")}</dd>
        <dt>Dossier</dt><dd><code>sujets/${esc(s.slug)}/</code></dd></dl></div>
      <div class="panneau"><h3>Sources (${(s.sources || []).length})</h3>
        <ol class="liste-sources">${(s.sources || []).map((a) => `<li><a href="${esc(a.lien)}" target="_blank" rel="noopener">${esc(a.titre)}</a> <span class="muet">· ${esc(a.media || "")}${a.date ? " · " + esc(a.date) : ""}</span></li>`).join("")}</ol></div>
    </div>
  </div>`;
}

/* ========================================================= */
/*  SCRIPTS                                                   */
/* ========================================================= */
const PARTIES = { accroche: "Accroche", fait: "Le fait", contexte: "Le contexte", explication: "L'explication", concret: "Ce que ça change", nuance: "La nuance", chute: "La chute", generique: "Générique" };
function blocScript(b) {
  const e = b.ecran || {};
  const desc = Object.entries(e).filter(([k]) => k !== "type").map(([k, v]) => `${esc(k)} : ${esc(Array.isArray(v) ? v.join(" → ") : v)}`).join("<br>");
  return `<div class="bloc"><div class="partie">${esc(PARTIES[b.partie] || b.partie || "")}<span>${b.debut != null ? `${Math.floor(b.debut / 60)}:${String(Math.round(b.debut % 60)).padStart(2, "0")}` : ""} · ${Math.round(b.duree)} s</span></div>
    <div class="voix">${esc(b.voix) || '<span class="muet">(pas de voix)</span>'}</div>
    <div class="ecran"><b>À l'écran : ${esc(e.type || "—")}</b>${desc}</div></div>`;
}
async function pageScripts() {
  const L = ETAT.sujets.filter((s) => s.script);
  const guide = await json("data/guide-ecriture.md", "");
  return `
  <div class="entete"><div><h1>Scripts</h1><p class="chapo">Chaque script suit le guide d'écriture : accroche, fait, contexte, explication, ce que ça change, nuance, chute.</p></div></div>
  ${L.length ? `<div class="grille g2">${L.map((s) => `<a class="panneau" style="text-decoration:none;display:block" href="#/script/${s.slug}">
    ${domaineTag(s.domaine)}<h3 style="margin-top:6px;font-size:20px">${esc(s.titre)}</h3>
    <p class="muet petit" style="margin:4px 0 10px">${s.script.mots} mots · ≈ ${Math.floor(s.script.duree / 60)} min ${String(Math.round(s.script.duree % 60)).padStart(2, "0")} s · ${s.script.blocs.length} blocs · ${STATUTS.find((x) => x.id === s.statut)?.nom || ""}</p>
    <div class="jauge"><i style="width:${Math.min(100, (s.script.mots / 500) * 100)}%"></i></div>
    <p class="petit muet" style="margin:6px 0 0">« ${esc((s.script.blocs[0] || {}).voix || "").slice(0, 140)}… »</p></a>`).join("")}</div>` : '<div class="vide">Aucun script pour l\'instant.</div>'}
  <details style="margin-top:30px" class="panneau"><summary style="cursor:pointer"><b>Le guide d'écriture</b></summary><div class="texte">${md(guide || "")}</div></details>`;
}
async function pageScript(slug) {
  const s = ETAT.sujets.find((x) => x.slug === slug);
  if (!s || !s.script) return `<div class="vide">Script introuvable.</div>`;
  return `<p class="petit"><a href="#/sujet/${s.slug}">← Fiche du sujet</a> · <a href="#/scripts">Tous les scripts</a></p>
  <div class="entete"><div>${domaineTag(s.domaine)}<h1 style="margin-top:6px">${esc(s.titre)}</h1>
    <p class="chapo">${s.script.mots} mots · durée estimée ≈ ${Math.floor(s.script.duree / 60)} min ${String(Math.round(s.script.duree % 60)).padStart(2, "0")} s (au rythme de 2,6 mots par seconde, pauses comprises) · fichier <code>sujets/${esc(s.slug)}/script.md</code></p></div>
    <div class="actions"><button class="btn discret" onclick="copier(ETAT_SCRIPT, this)">Copier le texte à lire</button>
    <button class="btn rouge studio-seul" onclick="lancer('monter',{slug:'${s.slug}'},'#js')">Monter la vidéo</button></div></div>
  <pre class="journal-studio" id="js"></pre>
  <div class="script">${s.script.blocs.map(blocScript).join("")}</div>
  ${s.script.sources_ecran ? `<p class="petit muet">Sources affichées : ${esc(s.script.sources_ecran)}</p>` : ""}`;
}
Object.defineProperty(window, "ETAT_SCRIPT", { get() { const s = ETAT.sujets.find((x) => x.slug === location.hash.split("/")[2]); return s && s.script ? s.script.blocs.map((b) => b.voix).filter(Boolean).join("\n\n") : ""; } });

/* ========================================================= */
/*  VIDÉOS                                                    */
/* ========================================================= */
function carteVideo(s) {
  const v = s.video;
  return `<article class="video-carte">
    <video controls playsinline preload="none" poster="${esc(v.cover)}" src="${esc(v.mp4)}"></video>
    <div class="corps">
      <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">${domaineTag(s.domaine)}<span class="pastille ${s.statut === "publie" ? "vert" : "rouge"}">${s.statut === "publie" ? "Publiée" : s.origine === "essai" ? "Essai" : "Prête"}</span><span class="muet petit">${Math.round(v.duree)} s</span></div>
      <h3 style="font-size:19px"><a href="#/sujet/${s.slug}" style="text-decoration:none">${esc(s.titre)}</a></h3>
      <div class="description" id="desc-${s.slug}">${esc(v.description)}</div>
      <div style="display:flex;gap:6px;flex-wrap:wrap">
        <button class="btn mini plein" onclick="copier(document.getElementById('desc-${s.slug}').textContent, this)">Copier la description</button>
        <a class="btn mini" href="${esc(v.mp4)}" download>Télécharger la vidéo</a>
        <a class="btn mini discret" href="${esc(v.cover)}" download>Cover</a>
        ${v.carrousel_zip ? `<a class="btn mini discret" href="${esc(v.carrousel_zip)}" download>Carrousel Instagram (${v.carrousel.length} images)</a>` : ""}
      </div>
      ${v.carrousel ? `<div class="carrousel-apercu">${v.carrousel.map((c) => `<a href="${esc(c)}" target="_blank"><img loading="lazy" src="${esc(c)}" alt=""></a>`).join("")}</div>` : ""}
      ${v.voix === "aucune" ? '<p class="petit muet" style="margin:0">Sans voix (texte à l\'écran + musique) : en attente de la voix de Paolo.</p>' : v.voix === "clone" ? '<p class="petit muet" style="margin:0">Voix reconstruite par IA : coche l\'étiquette « contenu IA » sur TikTok.</p>' : ""}
    </div></article>`;
}
const ANGLES_DOM = { travail: "Travail", ecole: "École", sante: "Santé", culture: "Culture", info: "Info & médias", politique: "Politique", justice: "Justice & libertés", planete: "Planète", guerre: "Guerre & sécurité", economie: "Économie", quotidien: "Vie quotidienne", sport: "Sport", tech: "Tech" };
async function remplirRushes() {
  const sel = $("#fc-rush"); if (!sel || !ETAT.studio) return;
  try {
    const d = await fetch("api/rushes", { cache: "no-store" }).then((r) => r.json());
    sel.innerHTML = d.rushes.length ? d.rushes.map((r) => `<option>${esc(r)}</option>`).join("") : '<option value="">Aucun rush dans ~/media-ia/rushes/</option>';
  } catch (e) { sel.innerHTML = '<option value="">Studio injoignable</option>'; }
}
async function pageVideos() {
  setTimeout(remplirRushes, 50);
  const L = ETAT.sujets.filter((s) => s.video);
  return `<div class="entete"><div><h1>Vidéos</h1><p class="chapo">Les vidéos finies, prêtes à publier : lecteur, cover, description à copier (sources et mentions comprises), téléchargement.</p></div></div>
  ${L.length ? `<div class="videos">${L.map(carteVideo).join("")}</div>` : '<div class="vide">Aucune vidéo finie pour l\'instant.</div>'}
  <div class="panneau studio-seul" style="margin-top:26px"><h3>Monter ma facecam</h3>
  <p class="petit"><a href="enregistrer.html"><b>Filmer une facecam avec le prompteur</b></a> (elle arrive toute seule dans <code>~/media-ia/rushes/</code>), ou dépose ta vidéo dans <code>~/media-ia/rushes/</code> (elle ne part jamais en ligne), puis choisis-la ici. Coupe des blancs, recadrage sur ton visage, sous-titres, bandeau, musique : tout est automatique.</p>
  <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center">
    <select id="fc-rush" class="champ"><option value="">Chargement des rushes…</option></select>
    <input id="fc-titre" class="champ" placeholder="Titre affiché au début" style="flex:1;min-width:220px">
    <select id="fc-dom" class="champ">${Object.keys(ANGLES_DOM).map((k) => `<option value="${k}">${ANGLES_DOM[k]}</option>`).join("")}</select>
    <button class="btn rouge" onclick="lancer('facecam',{rush:$('#fc-rush').value,titre:$('#fc-titre').value,domaine:$('#fc-dom').value},'#jfc')">Monter ma facecam</button>
  </div><pre class="journal-studio" id="jfc"></pre></div>
  <div class="panneau" style="margin-top:26px"><h3>Avant de publier</h3><ul class="petit" style="margin:0;padding-left:18px">
  <li>Sur TikTok : active l'étiquette <b>« Contenu généré par IA »</b> si la voix est reconstruite par IA.</li>
  <li>Colle la description : les sources y sont déjà.</li>
  <li>Choisis la cover (TikTok permet d'importer une image).</li>
  <li>Une fois publiée, passe le sujet en « Publié » dans la conférence de rédaction.</li></ul></div>`;
}

/* ========================================================= */
/*  CALENDRIER                                                */
/* ========================================================= */
async function pageCalendrier() {
  const C = ETAT.calendrier, cr = C.creneaux || [];
  const lundi = new Date(); lundi.setHours(12, 0, 0, 0); lundi.setDate(lundi.getDate() - ((lundi.getDay() + 6) % 7));
  const semaines = [0, 1, 2].map((w) => Array.from({ length: 7 }, (_, d) => { const x = new Date(lundi); x.setDate(lundi.getDate() + w * 7 + d); return x; }));
  const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const auj = iso(new Date());
  return `<div class="entete"><div><h1>Calendrier</h1><p class="chapo">${esc(C.rythme_resume || "")}</p></div></div>
  ${semaines.map((sem, w) => `<h2 class="rubrique" ${w === 0 ? 'style="margin-top:0"' : ""}>${w === 0 ? "Cette semaine" : w === 1 ? "Semaine prochaine" : "Dans deux semaines"}</h2>
  <div class="semaine">${sem.map((d) => { const k = iso(d), L = cr.filter((c) => c.date === k), r = (C.rythme || {})[["dim", "lun", "mar", "mer", "jeu", "ven", "sam"][d.getDay()]];
    return `<div class="jour ${k === auj ? "aujourdhui" : ""}"><div class="date">${d.toLocaleDateString("fr-FR", { weekday: "short", day: "numeric" })}<small>${k === auj ? "aujourd'hui" : ""}</small></div>
    ${L.map((c) => { const s = ETAT.sujets.find((x) => x.slug === c.sujet);
      return `<a href="${s ? "#/sujet/" + s.slug : "#/calendrier"}" style="text-decoration:none;display:block" class="creneau ${s ? s.statut : ""}"><span class="muet">${esc(c.heure || "")} · ${esc((c.reseaux || []).join(", "))}</span><b>${esc(s ? s.titre : c.titre || "")}</b>${esc(c.note || "")}</a>`; }).join("")}
    ${!L.length && r ? `<div class="creneau" style="border-left-style:dashed;background:transparent"><span class="muet">${esc(r)}</span></div>` : ""}</div>`; }).join("")}</div>`).join("")}
  ${C.explication ? `<div class="panneau texte" style="margin-top:26px;max-width:none">${md(C.explication)}</div>` : ""}`;
}

/* ========================================================= */
/*  IDENTITÉ                                                  */
/* ========================================================= */
async function pageIdentite() {
  const noms = await json("data/noms.json", null);
  const da = await json("data/identite.json", null);
  return `<div class="entete"><div><h1>Identité</h1><p class="chapo">La charte du média : nom, logo, couleurs, polices, système vidéo, covers, son, bio.</p></div>
    <div class="actions"><a class="btn plein" href="da/charte.html" target="_blank">Ouvrir la charte complète →</a></div></div>
  ${da ? `
  <div class="grille g3">${(da.logos || []).map((l) => `<div class="panneau" style="text-align:center"><img src="${esc(l.src)}" alt="${esc(l.nom)}" style="margin:0 auto;max-height:150px;${l.fond ? `background:${l.fond};padding:16px;border-radius:8px` : ""}"><p class="petit muet" style="margin:8px 0 0">${esc(l.nom)} · <a href="${esc(l.src)}" download>télécharger</a></p></div>`).join("")}</div>
  <h2 class="rubrique">Couleurs</h2>
  <div class="nuancier">${(da.couleurs || []).map((c) => `<div class="nuance"><div style="background:${c.hex}"></div><p><b>${esc(c.nom)}</b>${c.hex} · ${esc(c.role)}</p></div>`).join("")}</div>
  <h2 class="rubrique">Polices</h2>
  <div class="grille g2">${(da.polices || []).map((p) => `<div class="panneau"><div style="font-family:${p.css};font-size:34px;line-height:1.1;${p.style || ""}">${esc(p.exemple)}</div><p class="petit muet" style="margin:10px 0 0"><b>${esc(p.nom)}</b> · ${esc(p.role)} · ${esc(p.licence)}</p></div>`).join("")}</div>
  ${da.images ? `<h2 class="rubrique">Système vidéo et covers</h2><div class="grille g4">${da.images.map((im) => `<figure style="margin:0"><img src="${esc(im.src)}" alt="" style="border-radius:8px;border:1px solid var(--filet)"><figcaption class="petit muet" style="margin-top:6px">${esc(im.legende)}</figcaption></figure>`).join("")}</div>` : ""}
  ${da.bio ? `<h2 class="rubrique">Bio des réseaux</h2><div class="grille g2">${da.bio.map((b) => `<div class="panneau"><h3>${esc(b.reseau)}</h3><div class="description" id="bio-${esc(b.reseau)}">${esc(b.texte)}</div><button class="btn mini" style="margin-top:8px" onclick="copier(document.getElementById('bio-${esc(b.reseau)}').textContent,this)">Copier</button></div>`).join("")}</div>` : ""}
  ` : '<div class="vide">La charte arrive (chantier 3).</div>'}
  <h2 class="rubrique">Le nom du média</h2>
  ${noms ? `${noms.decision ? `<p class="chapo" style="margin-top:0"><b>${esc(noms.decision)}</b></p>` : ""}<p class="chapo" style="margin-top:0">${esc(noms.intro || "")}</p>
  <div class="noms">${noms.shortlist.map((n) => carteNom(n, n.nom === (noms.choisi || noms.favori), n.nom === noms.ancien_favori)).join("")}</div>
  <details style="margin-top:16px"><summary style="cursor:pointer"><b>Les ${noms.tous.length} propositions</b></summary>
  <div class="texte" style="max-width:none"><table><tr><th>Nom</th><th>Sens</th><th>Disponibilité</th></tr>${noms.tous.map((n) => `<tr><td><b>${esc(n.nom)}</b></td><td>${esc(n.sens)}</td><td class="petit">${esc(n.dispo_resume || "")}</td></tr>`).join("")}</table></div></details>` : '<div class="vide">Propositions en cours (chantier 2).</div>'}`;
}
function carteNom(n, fav, ancien) {
  const p = (k, v) => `<span class="pastille ${v === "libre" ? "vert" : v === "pris" ? "rouge" : ""}">${k} : ${v || "?"}</span>`;
  return `<div class="nom-carte ${fav ? "favori" : ""}"><div><div class="nom">${esc(n.nom)}</div>${fav ? '<p class="petit" style="color:var(--rouge-texte);font-weight:700;margin:6px 0 0">Choisi par Paolo</p>' : ""}${ancien ? '<p class="petit muet" style="margin:6px 0 0">Ancien favori</p>' : ""}<p class="petit muet" style="margin:4px 0 0">@${esc(n.pseudo)}</p></div>
  <div><p style="margin:0 0 6px"><b>Le sens.</b> ${esc(n.sens)}</p><p style="margin:0 0 6px"><b>Pourquoi il marche.</b> ${esc(n.pourquoi)}</p>
  <div class="dispo">${p("TikTok", n.tiktok)}${p("Instagram", n.instagram)}${p(".fr", n.fr)}${p(".com", n.com)}</div>${n.note ? `<p class="petit muet" style="margin:8px 0 0">${esc(n.note)}</p>` : ""}</div></div>`;
}

/* ========================================================= */
/*  OUTILS, MODE D'EMPLOI, RAPPORT                            */
/* ========================================================= */
async function pageOutils() {
  const o = await json("data/outils.json", { commandes: [] });
  return `<div class="entete"><div><h1>Outils du studio</h1><p class="chapo">Les commandes à taper dans le Terminal du Mac, dans le dossier <code>~/media-ia/redaction-ia</code>. ${ETAT.studio ? "Tu es en mode studio : les boutons lancent directement les outils." : "En mode studio (<code>./studio.sh</code>), ces boutons lancent les outils sans taper de commande."}</p></div></div>
  ${o.commandes.map((c) => `<div class="commande"><div><h3>${esc(c.titre)}</h3><p style="margin:0" class="muet">${esc(c.explication)}</p><pre class="cmd">${esc(c.commande)}</pre></div>
  ${c.action ? `<button class="btn studio-seul" onclick="lancer('${c.action}',{},'#jo')">Lancer</button>` : "<span></span>"}</div>`).join("")}
  <pre class="journal-studio" id="jo" data-recharger="non"></pre>`;
}
async function pageModeEmploi() {
  const t = await json("data/mode-emploi.md", "");
  return `<div class="entete"><div><h1>Mode d'emploi</h1><p class="chapo">Faire une vidéo de A à Z, sans jamais avoir codé.</p></div></div><div class="texte">${md((t || "Bientôt.").replace(/^# .*\n/, ""))}</div>`;
}
async function pageRapport() {
  const r = await json("data/rapport.json", null);
  const t = await json("data/rapport.md", "");
  const vids = ETAT.sujets.filter((s) => s.video);
  return `<div class="entete"><div><h1>Rapport de la nuit</h1><p class="chapo">${esc(r ? r.date : "")}</p></div></div>
  <div class="texte">${md(t || "Le rapport arrive à 8 h 30.")}</div>
  ${vids.length ? `<h2 class="rubrique">Les vidéos de la nuit</h2><div class="videos">${vids.map(carteVideo).join("")}</div>` : ""}`;
}

/* ---------- Démarrage ---------- */
$("#menu-btn").addEventListener("click", () => $("#nav").classList.toggle("ouverte"));
$("#nav").addEventListener("click", (e) => { if (e.target === $("#nav")) $("#nav").classList.remove("ouverte"); });
window.addEventListener("hashchange", route);
(async () => {
  await Promise.all([detecterStudio(), chargerDonnees()]);
  route();
  // rafraîchit la veille toutes les 10 minutes si la page reste ouverte
  setInterval(async () => { delete ETAT.cache["data/veille.json"]; await chargerDonnees(); }, 600000);
})();
