/* =========================================================
   Module « Vrac » : le fourre-tout de la rédaction, façon petit drive.
   - Mode studio : dépôt (glisser-déposer, plusieurs fichiers, gros fichiers en flux), notes et liens,
     grille d'aperçus, étiquette proposée, bouton « Ranger » (copie, ne supprime jamais).
   - En ligne : seulement la liste de ce qui a été rangé ET marqué public (data/vrac.json).
   Utilise les outils d'app.js ($, esc, ETAT, toast, plur, heure) ; chargé avant lui, appelé après.
   ========================================================= */
"use strict";

const VRAC = { elements: [], destinations: {} };

function tailleLisible(o) {
  if (o < 1024) return o + " o";
  const u = ["Ko", "Mo", "Go"]; let i = -1;
  do { o /= 1024; i++; } while (o >= 1024 && i < 2);
  return (o >= 100 ? o.toFixed(0) : o.toFixed(1)).replace(".", ",") + " " + u[i];
}
const ICONES_VRAC = { image: "IMG", video: "VID", son: "SON", lien: "LIEN", note: "NOTE", pdf: "PDF", autre: "?" };
const TYPES_VRAC = { image: "image", video: "vidéo", son: "son", lien: "lien", note: "note", pdf: "PDF", autre: "fichier" };
const urlVrac = (nom) => "api/vrac/fichier?nom=" + encodeURIComponent(nom);

/* ---------- Page ---------- */
async function pageVrac() {
  const entete = (chapo, actions) => `<div class="entete"><div><h1>Vrac</h1><p class="chapo">${chapo}</p></div>${actions || ""}</div>`;
  if (!ETAT.studio) {
    let d = { elements: [] };
    try { const r = await fetch("data/vrac.json?v=" + Math.floor(Date.now() / 60000), { cache: "no-store" }); if (r.ok) d = await r.json(); } catch (e) { /* liste vide */ }
    const L = d.elements || [];
    return entete("Ce qui a été rangé et peut être montré. Les fichiers eux-mêmes ne sont jamais en ligne : ils restent sur le Mac de Paolo.") +
      (L.length ? `<div class="vrac-public">${L.map((e) => `<div class="vrac-ligne"><span class="vrac-type">${esc(ICONES_VRAC[e.type] || "?")}</span>
        <div class="vrac-nom">${esc(e.nom)}<small>${esc(e.destination || "")}</small></div>
        <span class="pastille bleu">${esc(e.etiquette)}</span><time>${esc(new Date(e.date + "T12:00:00").toLocaleDateString("fr-FR", { day: "numeric", month: "short", year: "numeric" }))}</time></div>`).join("")}</div>`
        : `<div class="vide">Rien de public pour l'instant.<br><span class="petit">Le Vrac complet (photos, vidéos, notes) vit sur le Mac, en mode studio.</span></div>`);
  }
  await vracRecharger(false);
  apres(vracBrancher);
  return entete("Jette ici n'importe quoi : photos, vidéos, rushes, sons, captures, PDF, liens, idées. Rien n'est jamais supprimé ; « Ranger » copie au bon endroit.") +
    `<div class="vrac-depot" id="vrac-depot" tabindex="0">
       <div><b>Glisse tes fichiers ici</b><span class="petit muet"> (plusieurs à la fois, vidéos comprises)</span></div>
       <button class="btn plein" id="vrac-choisir" type="button">Choisir des fichiers</button>
       <input type="file" id="vrac-fichiers" multiple hidden>
     </div>
     <form class="vrac-note" id="vrac-note"><textarea id="vrac-texte" rows="2" placeholder="Colle un lien, ou écris une idée, une note…" aria-label="Lien ou note"></textarea>
       <button class="btn" type="submit">Enregistrer</button></form>
     <div class="vrac-envois" id="vrac-envois"></div>
     <h2 class="rubrique" id="vrac-titre"></h2><div class="vrac-grille" id="vrac-grille"></div>`;
}

async function vracRecharger(dessiner = true) {
  try {
    const r = await fetch("api/vrac/liste", { cache: "no-store" });
    if (!r.ok) throw new Error(r.status);
    const d = await r.json(); VRAC.elements = d.elements; VRAC.destinations = d.destinations;
  } catch (e) { toast("Vrac illisible : " + e.message); }
  if (dessiner) vracDessiner();
}

function vracCarte(e) {
  const apercu = e.type === "image" && e.apercu ? `<img src="${urlVrac(e.nom)}" alt="" loading="lazy">`
    : e.type === "video" ? `<video src="${urlVrac(e.nom)}#t=0.1" controls preload="metadata" playsinline></video>`
    : e.type === "son" ? `<div class="vrac-icone"><span>${ICONES_VRAC.son}</span><audio src="${urlVrac(e.nom)}" controls preload="none"></audio></div>`
    : e.type === "note" || e.type === "lien" ? `<div class="vrac-icone texte"><span>${ICONES_VRAC[e.type]}</span><p>${esc((e.texte || "").slice(0, 220))}</p></div>`
    : `<div class="vrac-icone"><span>${ICONES_VRAC[e.type] || "?"}</span>${e.apercu ? `<a class="btn mini discret" href="${urlVrac(e.nom)}" target="_blank" rel="noopener">Ouvrir</a>` : ""}</div>`;
  const opts = Object.entries(VRAC.destinations).map(([k, v]) => `<option value="${k}" ${k === e.destination ? "selected" : ""}>${esc(v)}</option>`).join("");
  const pris = e.range
    ? `<p class="vrac-range">Copié : ${esc((VRAC.destinations[e.range.destination] || e.range.destination).replace(/ \(.*/, ""))}${e.range.public ? " · <b>public</b>" : ""}</p>` : "";
  return `<article class="vrac-carte${e.range ? " range" : ""}" data-nom="${esc(e.nom)}">
    <div class="vrac-apercu">${apercu}</div>
    <div class="vrac-corps">
      <h3 title="${esc(e.nom)}">${esc(e.nom)}</h3>
      <p class="petit muet vrac-meta">${esc(TYPES_VRAC[e.type] || "")} · ${tailleLisible(e.taille)} · ${esc(heure(e.date))}</p>
      <p class="vrac-propose"><span class="pastille bleu">${esc(e.etiquette)}</span><span class="petit muet">proposé</span></p>
      ${pris}
      <select class="champ vrac-dest" aria-label="Destination">${opts}</select>
      <label class="vrac-pub petit"><input type="checkbox" class="vrac-public" ${e.range && e.range.public ? "checked" : ""}> peut être public</label>
      <button class="btn rouge vrac-ranger" type="button">${e.range ? "Ranger ailleurs" : "Ranger"}</button>
    </div></article>`;
}

function vracDessiner() {
  const g = $("#vrac-grille"); if (!g) return;
  const n = VRAC.elements.length, r = VRAC.elements.filter((e) => e.range).length;
  $("#vrac-titre").innerHTML = `Dans le vrac <small>${plur(n, "élément")}${r ? ` · ${r} déjà rangé${r > 1 ? "s" : ""}` : ""}</small>`;
  // On ne touche pas à un lecteur en cours de lecture : on redessine seulement si la liste a changé.
  const html = n ? VRAC.elements.map(vracCarte).join("") : `<div class="vide" style="grid-column:1/-1">Le vrac est vide. Glisse un fichier ci-dessus.</div>`;
  g.innerHTML = html;
}

async function vracRanger(carte) {
  const nom = carte.dataset.nom, btn = $(".vrac-ranger", carte);
  btn.disabled = true;
  try {
    const r = await fetch("api/vrac/ranger", { method: "POST", headers: { "Content-Type": "application/json", "X-Machinal": "vrac" },
      body: JSON.stringify({ nom, destination: $(".vrac-dest", carte).value, public: $(".vrac-public", carte).checked }) });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.erreur || "Erreur " + r.status);
    toast("Copié dans " + d.range.dossier + d.range.fichier);
    await vracRecharger();
  } catch (e) { toast("Rangement impossible : " + e.message); btn.disabled = false; }
}

function vracEnvoyer(fichier, ligne) {
  return new Promise((ok) => {
    const x = new XMLHttpRequest();   // XHR : progression de l'envoi ; le fichier part en flux, sans être relu en mémoire
    x.open("POST", "api/vrac/depot?nom=" + encodeURIComponent(fichier.name));
    x.setRequestHeader("X-Machinal", "vrac");
    const barre = $("i", ligne), etat = $("em", ligne);
    x.upload.onprogress = (ev) => { if (ev.lengthComputable) { barre.style.width = (100 * ev.loaded / ev.total) + "%"; etat.textContent = Math.round(100 * ev.loaded / ev.total) + " %"; } };
    x.onload = () => { const bon = x.status === 200; ligne.classList.add(bon ? "fini" : "echec"); barre.style.width = "100%";
      let msg = ""; try { msg = JSON.parse(x.responseText).erreur || ""; } catch (e) { /* rien */ }
      etat.textContent = bon ? "déposé" : "échec : " + msg; ok(bon); };
    x.onerror = () => { ligne.classList.add("echec"); etat.textContent = "échec : connexion"; ok(false); };
    x.send(fichier);
  });
}
async function vracDeposer(fichiers) {
  const zone = $("#vrac-envois"); if (!zone || !fichiers.length) return;
  for (const f of fichiers) {   // un par un : gros rushes sans saturer le Mac
    const ligne = document.createElement("div"); ligne.className = "vrac-envoi";
    ligne.innerHTML = `<span>${esc(f.name)} <small>${tailleLisible(f.size)}</small></span><b><i></i></b><em>en attente</em>`;
    zone.prepend(ligne);
    await vracEnvoyer(f, ligne);
    await vracRecharger();
  }
  setTimeout(() => vracNettoyer(), 4000);
}
function vracNettoyer() { document.querySelectorAll(".vrac-envoi.fini").forEach((l) => l.remove()); }

function vracBrancher() {
  const zone = $("#vrac-depot"), input = $("#vrac-fichiers");
  $("#vrac-choisir").onclick = () => input.click();
  input.onchange = () => { vracDeposer([...input.files]); input.value = ""; };
  ["dragenter", "dragover"].forEach((t) => zone.addEventListener(t, (ev) => { ev.preventDefault(); zone.classList.add("survol"); }));
  ["dragleave", "drop"].forEach((t) => zone.addEventListener(t, (ev) => { ev.preventDefault(); zone.classList.remove("survol"); }));
  zone.addEventListener("drop", (ev) => vracDeposer([...ev.dataTransfer.files]));
  // Lâcher un fichier à côté de la zone ne doit pas ouvrir le fichier dans l'onglet.
  window.ondragover = (ev) => ev.preventDefault(); window.ondrop = (ev) => { ev.preventDefault(); if (ev.dataTransfer.files.length) vracDeposer([...ev.dataTransfer.files]); };
  $("#vrac-note").onsubmit = async (ev) => {
    ev.preventDefault();
    const t = $("#vrac-texte").value.trim(); if (!t) return;
    try {
      const r = await fetch("api/vrac/note", { method: "POST", headers: { "Content-Type": "application/json", "X-Machinal": "vrac" }, body: JSON.stringify({ texte: t }) });
      const d = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(d.erreur || "Erreur " + r.status);
      $("#vrac-texte").value = ""; toast("Enregistré : " + d.nom); await vracRecharger();
    } catch (e) { toast("Enregistrement impossible : " + e.message); }
  };
  $("#vrac-grille").addEventListener("click", (ev) => { const b = ev.target.closest(".vrac-ranger"); if (b) vracRanger(b.closest(".vrac-carte")); });
  vracDessiner();
}
