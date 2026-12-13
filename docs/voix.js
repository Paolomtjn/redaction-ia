/* =========================================================
   « Enregistrer ma voix » — côté navigateur (docs/voix.html).
   Le serveur (outils/voix_studio.py, routes /api/voix/*) mesure et range les prises.
   Ici : capture du micro SANS aucun traitement automatique, encodage WAV PCM 24 bits mono (48 kHz),
   vumètre, textes à lire, prompteur par scène, montage de la vidéo.
   Rien ne marche hors du Studio local (./studio.sh) : en ligne, la page l'explique.
   ========================================================= */
"use strict";
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const OBJECTIF_MIN = 20, OBJECTIF_MAX = 30;   // minutes de voix visées

const S = {
  studio: false, etat: null, corpus: null,
  micro: { ctx: null, flux: null, source: null, analyseur: null, noeud: null, worklet: false, enregistre: false, morceaux: [], fin: null },
  onglet: "a",
  a: { ordre: [], i: 0, faites: new Set(), blob: null, etat: "repos", debut: 0, essai: null, filtre: "" },
  b: { video: "", scenes: [], i: 0, faites: new Set(), blob: null, debut: 0, etat: "repos", envoi: false },
};

/* ---------------------------------------------------------------- Réseau */
async function lireJson(url, opt) {
  const r = await fetch(url, opt);
  let d = {};
  try { d = await r.json(); } catch (e) { /* réponse vide */ }
  if (!r.ok) throw new Error(d.erreur || `erreur ${r.status}`);
  return d;
}
const envoyerSon = (url, blob) => lireJson(url, { method: "POST", headers: { "X-Machinal": "voix", "Content-Type": "audio/wav" }, body: blob });
const action = (nom, params) => lireJson("api/action", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: nom, ...params }) });

/* ---------------------------------------------------------------- Micro : capture brute + WAV */
const CODE_WORKLET = `
class Capture extends AudioWorkletProcessor {
  constructor() { super(); this.on = false; this.tampon = new Float32Array(4096); this.n = 0;
    this.port.onmessage = (e) => { if (e.data.on) { this.on = true; this.n = 0; } else { this.vider(); this.on = false; this.port.postMessage({ fin: true }); } }; }
  vider() { if (this.n) { this.port.postMessage({ donnees: this.tampon.slice(0, this.n) }); this.n = 0; } }
  process(entrees) {
    const x = entrees[0] && entrees[0][0];
    if (this.on && x) { for (let i = 0; i < x.length; i++) { this.tampon[this.n++] = x[i]; if (this.n === 4096) this.vider(); } }
    return true;
  }
}
registerProcessor("capture-machinal", Capture);`;

async function preparerContexte() {
  const M = S.micro;
  if (M.ctx) return;
  M.ctx = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 48000, latencyHint: "interactive" });
  M.analyseur = M.ctx.createAnalyser(); M.analyseur.fftSize = 2048;
  M.muet = M.ctx.createGain(); M.muet.gain.value = 0; M.muet.connect(M.ctx.destination);   // le nœud de capture doit être branché pour tourner
  try {
    if (!M.ctx.audioWorklet) throw new Error("pas d'AudioWorklet");
    const url = URL.createObjectURL(new Blob([CODE_WORKLET], { type: "text/javascript" }));
    await M.ctx.audioWorklet.addModule(url);
    M.noeud = new AudioWorkletNode(M.ctx, "capture-machinal", { numberOfInputs: 1, numberOfOutputs: 1, channelCount: 1, channelCountMode: "explicit" });
    M.noeud.port.onmessage = (e) => { if (e.data.donnees) M.morceaux.push(e.data.donnees); if (e.data.fin && M.fin) { M.fin(); M.fin = null; } };
    M.worklet = true;
  } catch (e) {   // secours : ScriptProcessor (obsolète mais encore partout)
    M.noeud = M.ctx.createScriptProcessor(4096, 1, 1);
    M.noeud.onaudioprocess = (ev) => { if (M.enregistre) M.morceaux.push(new Float32Array(ev.inputBuffer.getChannelData(0))); };
    M.worklet = false;
  }
  M.noeud.connect(M.muet);
}

async function ouvrirMicro(idChoisi) {
  const M = S.micro;
  await preparerContexte();
  if (M.flux) M.flux.getTracks().forEach((t) => t.stop());
  M.source?.disconnect();
  const audio = { echoCancellation: false, noiseSuppression: false, autoGainControl: false, channelCount: 1, sampleRate: 48000 };
  if (idChoisi) audio.deviceId = { exact: idChoisi };
  try {
    M.flux = await navigator.mediaDevices.getUserMedia({ audio });
  } catch (e) {
    if (idChoisi) return ouvrirMicro("");   // l'ancien micro n'est plus branché : micro par défaut
    throw e;
  }
  await M.ctx.resume();
  M.source = M.ctx.createMediaStreamSource(M.flux);
  M.source.connect(M.analyseur);
  M.source.connect(M.noeud);
  await listerMicros();
  const id = M.flux.getAudioTracks()[0]?.getSettings().deviceId;
  if (id) $("#sel-micro").value = id;
  $("#btn-micro").hidden = true;
  majBoutons();
}

async function listerMicros() {
  const sel = $("#sel-micro");
  const L = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === "audioinput" && d.deviceId !== "communications");
  sel.innerHTML = L.map((d) => `<option value="${esc(d.deviceId)}">${esc(d.label || "Micro")}</option>`).join("") || '<option value="">Aucun micro</option>';
  return L;
}

async function activerMicro() {
  try {
    await preparerContexte();
    // première ouverture : sert à obtenir les noms des micros, puis on rouvre sur le bon
    let L = [];
    if (!S.micro.flux) {
      const tmp = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false } });
      tmp.getTracks().forEach((t) => t.stop());
      L = await listerMicros();
    }
    const gardé = localStorage.getItem("machinal-micro");
    const rode = L.find((d) => /rode/i.test(d.label));
    const choix = (gardé && L.find((d) => d.deviceId === gardé)) || rode || null;
    await ouvrirMicro(choix ? choix.deviceId : "");
    message("");
  } catch (e) {
    message(e.name === "NotAllowedError" ? "Le micro est refusé : autorise-le dans le navigateur (cadenas de la barre d'adresse), puis clique sur Activer le micro."
      : e.name === "NotFoundError" ? "Aucun micro trouvé : branche-le puis clique sur Activer le micro." : "Micro indisponible : " + e.message, true);
  }
}

function message(t, err) {
  const el = S.onglet === "a" ? $("#a-stat") : $("#b-stat");
  el.textContent = t; el.classList.toggle("err", !!err);
}

function demarrerCapture() {
  const M = S.micro;
  M.morceaux = []; M.enregistre = true;
  if (M.worklet) M.noeud.port.postMessage({ on: true });
}
function arreterCapture() {
  const M = S.micro;
  return new Promise((ok) => {
    const fini = () => {
      M.enregistre = false;
      const n = M.morceaux.reduce((t, m) => t + m.length, 0);
      const x = new Float32Array(n); let p = 0;
      M.morceaux.forEach((m) => { x.set(m, p); p += m.length; });
      M.morceaux = [];
      ok(encoderWav(x, M.ctx.sampleRate));
    };
    if (M.worklet) { M.fin = fini; M.noeud.port.postMessage({ on: false }); setTimeout(() => { if (M.fin) { M.fin(); M.fin = null; } }, 600); }
    else fini();
  });
}

/* WAV PCM 24 bits, mono. */
function encoderWav(x, sr) {
  const n = x.length, buf = new ArrayBuffer(44 + n * 3), v = new DataView(buf);
  const ecrire = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
  ecrire(0, "RIFF"); v.setUint32(4, 36 + n * 3, true); ecrire(8, "WAVEfmt ");
  v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true); v.setUint32(24, sr, true);
  v.setUint32(28, sr * 3, true); v.setUint16(32, 3, true); v.setUint16(34, 24, true); ecrire(36, "data"); v.setUint32(40, n * 3, true);
  let o = 44;
  for (let i = 0; i < n; i++) {
    const s = Math.max(-1, Math.min(1, x[i]));
    const k = Math.round(s * 8388607);
    v.setUint8(o++, k & 255); v.setUint8(o++, (k >> 8) & 255); v.setUint8(o++, (k >> 16) & 255);
  }
  return new Blob([buf], { type: "audio/wav" });
}

/* ---------------------------------------------------------------- Vumètre */
const bloc = new Float32Array(2048);
let crete = { db: -90, t: 0 };
function vumetre(t) {
  const an = S.micro.analyseur;
  if (an && S.micro.flux) {
    an.getFloatTimeDomainData(bloc);
    let max = 0;
    for (let i = 0; i < bloc.length; i++) { const a = Math.abs(bloc[i]); if (a > max) max = a; }
    const db = max > 0 ? 20 * Math.log10(max) : -90;
    const pct = (d) => Math.max(0, Math.min(100, (d + 60) / 60 * 100));
    if (db >= crete.db || t - crete.t > 1500) crete = { db, t };
    const b = $("#vu-barre");
    b.style.width = pct(db) + "%";
    b.style.background = db > -1 ? "var(--rouge)" : db > -6 ? "var(--orange)" : "var(--vert)";
    $("#vu-crete").style.left = `calc(${pct(crete.db)}% - 1px)`;
    $("#vu-db").textContent = (crete.db > -90 ? Math.round(crete.db) : "−∞") + " dB";
    const c = crete.db;
    $("#vu-conseil").textContent = c > -1 ? "Ça sature : baisse la molette du micro ou recule-toi."
      : c > -6 ? "Un peu fort : vise des pics entre −18 et −6 dB."
      : c > -18 ? "Bon niveau."
      : c > -90 ? "Niveau faible : rapproche-toi du micro." : "Parle normalement : les pics doivent rester entre −18 et −6 dB.";
  }
  const enCours = S.a.etat === "enreg" ? S.a : S.b.etat === "enreg" ? S.b : null;
  const id = S.a.etat === "enreg" ? "#a-chrono" : "#b-chrono";
  if (enCours) { $(id).textContent = fmtDuree((Date.now() - enCours.debut) / 1000); $(id).classList.add("vif"); }
  requestAnimationFrame(vumetre);
}
const fmtDuree = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

/* ---------------------------------------------------------------- Verdict de qualité */
const NOM_VOYANT = { bruit: "Bruit de fond", volume: "Volume", saturation: "Saturation" };
const ETAT_VOYANT = { vert: "bon", orange: "à surveiller", rouge: "à corriger" };
function afficherVerdict(el, r) {
  const v = r.verdict, m = r.mesures || {};
  el.hidden = false;
  el.className = "verdict " + v.niveau;
  const voyants = Object.entries(v.voyants || {}).map(([k, c]) => `<span class="voyant ${c}">${NOM_VOYANT[k] || k} : ${ETAT_VOYANT[c] || c}</span>`).join("");
  const mes = [m.duree_parole ? `parole ${m.duree_parole.toFixed(1)} s` : "", m.bruit_db > -120 ? `bruit ${Math.round(m.bruit_db)} dB` : "", m.crete_db > -120 ? `crête ${Math.round(m.crete_db)} dB` : ""].filter(Boolean).join(" · ");
  el.innerHTML = `<p>${esc(v.message)}</p><div class="voyants">${voyants}</div>${mes ? `<div class="mesures">${esc(mes)}</div>` : ""}`;
}

/* ---------------------------------------------------------------- Progression (état du serveur) */
const minutes = (s) => (s / 60).toFixed(1).replace(".", ",");
async function majEtat() {
  S.etat = await lireJson("api/voix/etat", { cache: "no-store" });
  S.a.faites = new Set(S.etat.faites || []);
  const pct = Math.min(100, (S.etat.total / 60) / OBJECTIF_MAX * 100);
  $("#p-rempli").style.width = pct + "%";
  $("#p-minutes").innerHTML = `${minutes(S.etat.total)} min<small>sur ${OBJECTIF_MIN} à ${OBJECTIF_MAX}</small>`;
  const reste = Math.max(0, OBJECTIF_MIN - S.etat.total / 60);
  $("#p-detail").textContent = reste > 0 ? `Encore ${minutes(reste * 60)} min pour atteindre le minimum. ${S.etat.seances.length ? `${S.etat.seances.length} séance${S.etat.seances.length > 1 ? "s" : ""} à ce jour.` : ""}`
    : "Le minimum est atteint : tout ce que tu ajoutes améliore encore la ressemblance.";
  const max = Math.max(1, ...Object.values(S.etat.par_type));
  const nomTon = (k) => S.corpus?.tons[k]?.nom || k[0].toUpperCase() + k.slice(1);
  $("#p-tons").innerHTML = Object.entries(S.etat.par_type).map(([k, s]) => `<li><span>${esc(nomTon(k))}</span><span class="m"><i style="width:${s / max * 100}%"></i></span><span>${minutes(s)}</span></li>`).join("");
}

/* ---------------------------------------------------------------- Onglet A : entraîner */
function construireOrdre() {
  const A = S.a, textes = S.corpus.textes.filter((t) => !A.filtre || t.ton === A.filtre);
  // alternance des tons (accroche, explication, chiffre…), les textes déjà faits passent à la fin
  const parTon = {};
  textes.forEach((t) => (parTon[t.ton] ||= []).push(t));
  const listes = Object.values(parTon).map((l) => [...l.filter((t) => !A.faites.has(t.id)), ...l.filter((t) => A.faites.has(t.id))]);
  const ordre = [];
  for (let k = 0; ordre.length < textes.length; k++) listes.forEach((l) => { if (l[k]) ordre.push(l[k]); });
  A.ordre = [...ordre.filter((t) => !A.faites.has(t.id)), ...ordre.filter((t) => A.faites.has(t.id))];
  A.i = 0;
}
function afficherA() {
  const A = S.a, t = A.ordre[A.i];
  if (!t) { $("#a-texte").textContent = "Plus aucun texte pour ce ton : choisis « Tous » ou un autre ton."; $("#a-ton").textContent = "—"; $("#a-consigne").textContent = ""; $("#a-compteur").textContent = ""; majBoutons(); return; }
  const ton = S.corpus.tons[t.ton] || { nom: t.ton, consigne: "" };
  $("#a-ton").textContent = ton.nom;
  $("#a-consigne").innerHTML = esc(ton.consigne).replace(/^([^:]+):/, "<b>$1</b> :");
  $("#a-texte").textContent = t.texte;
  const restants = A.ordre.filter((x) => !A.faites.has(x.id)).length;
  $("#a-compteur").textContent = (A.faites.has(t.id) ? "déjà enregistré · " : "") + `${restants} à lire`;
  A.blob = null; A.etat = "repos"; A.essai = null;
  $("#a-verdict").hidden = true; $("#a-apres").hidden = true; $("#a-chrono").textContent = "0:00"; $("#a-chrono").classList.remove("vif");
  majBoutons();
}
function suivantA(avance = 1) {
  const A = S.a;
  if (!A.ordre.length) return;
  A.i = (A.i + avance + A.ordre.length) % A.ordre.length;
  if (S.a.faites.has(A.ordre[A.i].id)) {   // saute les textes faits tant qu'il en reste
    for (let k = 0; k < A.ordre.length; k++) { const j = (A.i + k) % A.ordre.length; if (!A.faites.has(A.ordre[j].id)) { A.i = j; break; } }
  }
  afficherA();
}

async function basculerA() {
  const A = S.a;
  if (!S.micro.flux || !A.ordre[A.i] || S.b.etat === "enreg") return;
  if (A.etat === "enreg") {
    A.etat = "envoi"; majBoutons();
    A.blob = await arreterCapture();
    $("#a-chrono").classList.remove("vif");
    $("#a-audio").src = URL.createObjectURL(A.blob);
    $("#a-apres").hidden = false;
    message("Mesure de la prise…");
    try {
      A.essai = await envoyerSon(`api/voix/prise?id=${encodeURIComponent(A.ordre[A.i].id)}&essai=1`, A.blob);
      afficherVerdict($("#a-verdict"), A.essai);
      message("");
    } catch (e) { message("Mesure impossible : " + e.message, true); }
    A.etat = "verdict"; majBoutons();
    return;
  }
  if (A.etat === "envoi") return;
  message(""); $("#a-verdict").hidden = true; $("#a-apres").hidden = true;
  A.essai = null; A.etat = "enreg"; A.debut = Date.now(); demarrerCapture(); majBoutons();
}
async function garderA() {
  const A = S.a, t = A.ordre[A.i];
  if (A.etat !== "verdict" || !A.blob || !A.essai || A.essai.verdict.niveau === "refus") return;
  A.etat = "envoi"; majBoutons(); message("Rangement…");
  try {
    const r = await envoyerSon(`api/voix/prise?id=${encodeURIComponent(t.id)}`, A.blob);
    if (!r.ok) { afficherVerdict($("#a-verdict"), r); A.etat = "verdict"; majBoutons(); message("Prise refusée par le serveur : refais-la.", true); return; }
    A.faites.add(t.id);
    await majEtat();
    suivantA();
    message(`✓ Gardée (${r.duree.toFixed(1)} s) : ~/media-ia/${r.fichier}`);
  } catch (e) { A.etat = "verdict"; majBoutons(); message("Envoi impossible : " + e.message, true); }
}
function refaireA() {
  const A = S.a;
  if (A.etat !== "verdict") return;
  afficherA(); message("");
}

/* ---------------------------------------------------------------- Onglet B : voix off d'une vidéo */
function choisirVideo(id) {
  const B = S.b, sujet = S.etat.sujets.find((s) => s.id === id);
  B.video = id; B.scenes = sujet ? sujet.scenes : []; B.i = 0; B.blob = null; B.etat = "repos";
  B.faites = new Set(sujet ? sujet.prises.scenes : []);
  localStorage.setItem("machinal-voixoff-video", id);
  afficherB();
}
function afficherB() {
  const B = S.b, sc = B.scenes[B.i];
  $("#b-points").innerHTML = B.scenes.map((s, k) => `<button class="point ${B.faites.has(s.id) ? "faite" : ""} ${k === B.i ? "ici" : ""}" data-k="${k}" type="button" aria-label="Scène ${k + 1}${B.faites.has(s.id) ? ", enregistrée" : ""}">${k + 1}</button>`).join("");
  $("#b-points").querySelectorAll(".point").forEach((p) => { p.onclick = () => { if (B.etat !== "enreg") { B.i = +p.dataset.k; B.blob = null; afficherB(); } }; });
  if (!sc) { $("#b-texte").textContent = "Aucune vidéo avec narration."; majBoutons(); return; }
  $("#b-puce").textContent = `Scène ${B.i + 1} / ${B.scenes.length}`;
  $("#b-compteur").textContent = B.faites.has(sc.id) ? "enregistrée : tu peux la refaire" : "à enregistrer";
  $("#b-texte").textContent = sc.texte;
  $("#b-verdict").hidden = true; $("#b-chrono").textContent = "0:00"; $("#b-chrono").classList.remove("vif");
  if (B.etat !== "enreg") B.etat = "repos";
  message(""); majMontage(); majBoutons();
}
function majMontage() {
  const B = S.b, manque = B.scenes.filter((s) => !B.faites.has(s.id)).map((s) => B.scenes.indexOf(s) + 1);
  const pret = B.scenes.length > 0 && !manque.length;
  $("#b-monter").disabled = !pret || B.envoi; $("#b-caler").disabled = !B.faites.size || B.envoi;
  $("#b-aide-montage").textContent = !B.scenes.length ? "" : pret ? "Toutes les scènes sont enregistrées. Le montage prend quelques minutes (calage mot à mot, puis rendu)."
    : `Il manque ${manque.length > 1 ? "les scènes" : "la scène"} ${manque.join(", ")} avant de pouvoir monter la vidéo.`;
}
async function basculerB() {
  const B = S.b;
  if (!S.micro.flux || !B.scenes[B.i] || S.a.etat === "enreg" || B.envoi) return;
  if (B.etat === "enreg") {
    B.etat = "envoi"; majBoutons();
    B.blob = await arreterCapture();
    $("#b-chrono").classList.remove("vif");
    $("#b-audio").src = URL.createObjectURL(B.blob);
    message("Envoi de la scène…");
    const sc = B.scenes[B.i];
    try {
      const r = await envoyerSon(`api/voix/scene?video=${encodeURIComponent(B.video)}&scene=${encodeURIComponent(sc.id)}`, B.blob);
      afficherVerdict($("#b-verdict"), r);
      if (r.ok) { B.faites.add(sc.id); message(`✓ Scène ${B.i + 1} rangée. Entrée pour la suivante, ou Espace pour la refaire.`); }
      else message("Scène non gardée : refais-la (Espace).", true);
      const sujet = S.etat.sujets.find((s) => s.id === B.video);
      if (sujet && r.ok && !sujet.prises.scenes.includes(sc.id)) sujet.prises.scenes.push(sc.id);
    } catch (e) { message("Envoi impossible : " + e.message, true); }
    B.etat = "repos";
    $("#b-points").querySelectorAll(".point").forEach((p, k) => { p.classList.toggle("faite", B.faites.has(B.scenes[k].id)); });
    majMontage(); majBoutons();
    return;
  }
  if (B.etat === "envoi") return;
  message(""); $("#b-verdict").hidden = true;
  B.etat = "enreg"; B.debut = Date.now(); demarrerCapture(); majBoutons();
}
function sceneSuivante(d = 1) {
  const B = S.b;
  if (B.etat === "enreg" || B.etat === "envoi") return;
  const k = B.i + d;
  if (k < 0) return;
  if (k >= B.scenes.length) { $("#b-monter").scrollIntoView({ block: "center", behavior: "smooth" }); return; }
  B.i = k; B.blob = null; afficherB();
}
async function lancerJob(nom) {
  const B = S.b, j = $("#b-journal");
  B.envoi = true; majMontage();
  j.classList.add("visible"); j.textContent = "Lancement…\n";
  try {
    const { job } = nom === "voixoff" ? await lireJson("api/voix/voixoff", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ video: B.video }) })
      : await action("monter-vraie-voix", { slug: B.video });
    for (let fini = false; !fini;) {
      await new Promise((r) => setTimeout(r, 1200));
      const r = await lireJson("api/job/" + job, { cache: "no-store" });
      j.textContent = r.journal || "…"; j.scrollTop = j.scrollHeight; fini = r.fini;
    }
  } catch (e) { j.textContent += "\n" + e.message; }
  B.envoi = false; majMontage();
}

/* ---------------------------------------------------------------- Boutons, onglets, clavier */
function majBoutons() {
  const A = S.a, B = S.b, pret = !!S.micro.flux;
  const rec = (el, enCours, ok) => { el.textContent = enCours ? "Arrêter" : "Enregistrer"; el.classList.toggle("en-cours", enCours); el.disabled = !ok; };
  rec($("#a-rec"), A.etat === "enreg", pret && !!A.ordre[A.i] && A.etat !== "envoi");
  rec($("#b-rec"), B.etat === "enreg", pret && !!B.scenes[B.i] && B.etat !== "envoi" && !B.envoi);
  $("#a-passer").disabled = A.etat === "enreg" || A.etat === "envoi";
  $("#a-garder").disabled = !(A.etat === "verdict" && A.essai && A.essai.verdict.niveau !== "refus");
  $("#a-refaire").disabled = A.etat !== "verdict";
  $("#b-ecoute").disabled = !B.blob;
  $("#b-suite").disabled = B.etat === "enreg" || B.etat === "envoi";
  $("#sel-micro").disabled = A.etat === "enreg" || B.etat === "enreg";
  $("#a-filtre").disabled = A.etat === "enreg";
}
function placerMicro() { $(S.onglet === "a" ? "#a-micro-ici" : "#b-micro-ici").appendChild($("#bloc-micro")); }
function onglet(nom) {
  if (S.a.etat === "enreg" || S.b.etat === "enreg") return;
  S.onglet = nom;
  ["a", "b"].forEach((k) => { $("#v-" + k).hidden = k !== nom; $("#t-" + k).setAttribute("aria-selected", k === nom); });
  placerMicro(); message("");
  history.replaceState(null, "", nom === "b" ? "#voixoff" : "#entrainer");
}

document.addEventListener("keydown", (e) => {
  if (!S.studio || e.metaKey || e.ctrlKey || e.altKey || e.target.closest("select, input, textarea")) return;
  const a = S.onglet === "a";
  if (e.key === " ") { e.preventDefault(); a ? basculerA() : basculerB(); }
  else if (e.key === "Enter") { e.preventDefault(); a ? garderA() : sceneSuivante(1); }
  else if (!a && e.key === "ArrowLeft") { e.preventDefault(); sceneSuivante(-1); }
  else if (!a && e.key === "ArrowRight") { e.preventDefault(); sceneSuivante(1); }
  else if (a && (e.key === "r" || e.key === "R")) { e.preventDefault(); refaireA(); }
  else if (a && e.key === "ArrowRight") { e.preventDefault(); if (S.a.etat !== "enreg") suivantA(); }
});
document.addEventListener("keyup", (e) => { if (e.key === " " && S.studio && !e.target.closest("select, input, textarea")) e.preventDefault(); });
document.addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) setTimeout(() => b.blur(), 0); });
window.addEventListener("beforeunload", (e) => { if (S.a.etat === "enreg" || S.b.etat === "enreg") { e.preventDefault(); e.returnValue = ""; } });

/* ---------------------------------------------------------------- Démarrage */
async function init() {
  let studio = false;
  try { const r = await fetch("api/etat", { cache: "no-store" }); studio = r.ok && (await r.json()).studio === true; } catch (e) { /* en ligne */ }
  S.studio = studio;
  if (!studio) { $("#hors-studio").hidden = false; return; }
  $("#app").hidden = false;
  try {
    S.corpus = await lireJson("data/corpus-voix.json", { cache: "no-store" });
    await majEtat();
  } catch (e) { $("#a-texte").textContent = "Impossible de charger les textes : " + e.message; return; }

  // onglet A
  $("#a-filtre").innerHTML += Object.entries(S.corpus.tons).map(([k, t]) => `<option value="${esc(k)}">${esc(t.nom)}</option>`).join("");
  $("#a-filtre").onchange = (e) => { S.a.filtre = e.target.value; construireOrdre(); afficherA(); e.target.blur(); };
  construireOrdre(); afficherA();
  $("#a-rec").onclick = basculerA; $("#a-passer").onclick = () => suivantA(); $("#a-garder").onclick = garderA; $("#a-refaire").onclick = refaireA;

  // onglet B
  const sujets = S.etat.sujets.filter((s) => s.scenes.length);
  $("#b-video").innerHTML = sujets.map((s) => `<option value="${esc(s.id)}">${esc(s.titre)} (${s.scenes.length} scènes${s.prises.scenes.length ? `, ${s.prises.scenes.length} faites` : ""})</option>`).join("") || '<option value="">Aucune vidéo avec narration</option>';
  const memo = localStorage.getItem("machinal-voixoff-video");
  if (memo && sujets.some((s) => s.id === memo)) $("#b-video").value = memo;
  $("#b-video").onchange = (e) => { choisirVideo(e.target.value); e.target.blur(); };
  choisirVideo($("#b-video").value);
  $("#b-rec").onclick = basculerB; $("#b-suite").onclick = () => sceneSuivante(1);
  $("#b-ecoute").onclick = () => { const a = $("#b-audio"); a.currentTime = 0; a.play(); };
  $("#b-monter").onclick = () => lancerJob("monter"); $("#b-caler").onclick = () => lancerJob("voixoff");

  // micro et onglets
  $("#btn-micro").onclick = activerMicro;
  $("#sel-micro").onchange = (e) => { localStorage.setItem("machinal-micro", e.target.value); ouvrirMicro(e.target.value).catch((err) => message("Micro indisponible : " + err.message, true)); };
  navigator.mediaDevices?.addEventListener?.("devicechange", () => { if (S.micro.flux) listerMicros().then(() => { const id = S.micro.flux.getAudioTracks()[0]?.getSettings().deviceId; if (id) $("#sel-micro").value = id; }); });
  $("#t-a").onclick = () => onglet("a"); $("#t-b").onclick = () => onglet("b");
  onglet(location.hash === "#voixoff" ? "b" : "a");
  if (!navigator.mediaDevices?.getUserMedia) message("Ce navigateur ne peut pas utiliser le micro : ouvre le studio avec Chrome ou Safari.", true);
  navigator.permissions?.query({ name: "microphone" }).then((p) => { if (p.state === "granted") activerMicro(); }).catch(() => {});
  requestAnimationFrame(vumetre);
}
init();
