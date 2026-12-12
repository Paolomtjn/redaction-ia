/* Studio d'enregistrement : prompteur sous l'objectif + enregistrement de la facecam sur le Mac.
   Aucune dépendance. Les prises sont envoyées au studio local (POST /api/rush → ~/media-ia/rushes/),
   ou téléchargées si la page est ouverte hors studio. */
"use strict";

const $ = (s) => document.querySelector(s);
const MEMO = "machinal-enregistrer";
const reglages = Object.assign({
  camera: "", micro: "", rotation: 0, miroir: true, recadrer: false,
  vitesse: 5, taille: 40, largeur: 420, auto: true, texte: "", nom: "",
}, (() => { try { return JSON.parse(localStorage.getItem(MEMO)) || {}; } catch (e) { return {}; } })());
const memoriser = () => { try { localStorage.setItem(MEMO, JSON.stringify(reglages)); } catch (e) { /* stockage plein ou interdit */ } };

const etat = {
  studio: false, fluxVideo: null, fluxAudio: null, audioCtx: null, analyseur: null,
  enregistreur: null, morceaux: [], debut: 0, compte: null, verrou: null, envois: 0,
  defile: false, y: 0, dernierT: 0,
};

/* ---------------------------------------------------------------- Studio ou en ligne ? */
async function detecterStudio() {
  try {
    const r = await fetch("api/etat", { cache: "no-store" });
    etat.studio = r.ok && (await r.json()).studio === true;
  } catch (e) { etat.studio = false; }
  $("#hors-studio").hidden = etat.studio;
  $("#info-destination").textContent = etat.studio
    ? "Destination : ~/media-ia/rushes/ sur le Mac (rien ne part en ligne)."
    : "Hors studio : chaque prise sera téléchargée par le navigateur. Pour l'envoi direct dans ~/media-ia/rushes/, lance ./studio.sh.";
  $("#info-destination").classList.toggle("alerte", !etat.studio);
}

/* ---------------------------------------------------------------- Caméra et micro */
const CONTRAINTES_VIDEO = { width: { ideal: 1920 }, height: { ideal: 1080 }, frameRate: { ideal: 30 } };
const CONTRAINTES_AUDIO = { sampleRate: { ideal: 48000 }, echoCancellation: false, noiseSuppression: false, autoGainControl: false };

async function activer() {
  if (!navigator.mediaDevices?.getUserMedia) {
    return info("#info-flux", "Ce navigateur ne donne pas accès à la caméra (il faut Safari ou Chrome, en http://localhost ou https).", true);
  }
  $("#activer").disabled = true;
  try {
    // Première demande : déclenche l'autorisation et donne accès aux noms des appareils.
    const tmp = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
    tmp.getTracks().forEach((t) => t.stop());
  } catch (e) {
    $("#activer").disabled = false;
    return info("#info-flux", "Accès refusé à la caméra ou au micro : autorise-les dans les réglages du navigateur (icône à gauche de l'adresse), puis recommence. (" + e.name + ")", true);
  }
  if (!etat.audioCtx) {
    const AC = window.AudioContext || window.webkitAudioContext;
    etat.audioCtx = new AC();
  }
  await listerAppareils();
  await ouvrirCamera();
  await ouvrirMicro();
  $("#activer").textContent = "Caméra et micro actifs";
}

async function listerAppareils() {
  const L = await navigator.mediaDevices.enumerateDevices();
  const remplir = (sel, type, motif, memo) => {
    const app = L.filter((d) => d.kind === type);
    sel.innerHTML = app.map((d, i) => `<option value="${d.deviceId}">${echapper(d.label || (type === "videoinput" ? "Caméra " : "Micro ") + (i + 1))}</option>`).join("")
      || '<option value="">Aucun appareil trouvé</option>';
    const choisi = app.find((d) => d.deviceId === reglages[memo]) || app.find((d) => motif.test(d.label)) || app[0];
    if (choisi) sel.value = choisi.deviceId;
    reglages[memo] = sel.value;
  };
  remplir($("#sel-camera"), "videoinput", /brio/i, "camera");
  remplir($("#sel-micro"), "audioinput", /nt-usb|rode|røde/i, "micro");
  memoriser();
}

async function ouvrirCamera() {
  etat.fluxVideo?.getTracks().forEach((t) => t.stop());
  etat.fluxVideo = null;
  try {
    const id = $("#sel-camera").value;
    etat.fluxVideo = await navigator.mediaDevices.getUserMedia({ video: Object.assign(id ? { deviceId: { exact: id } } : {}, CONTRAINTES_VIDEO) });
  } catch (e) {
    return info("#info-flux", "Impossible d'ouvrir la caméra (" + e.name + "). Est-elle utilisée par une autre application (FaceTime, Zoom, Photo Booth) ?", true);
  }
  const v = $("#video");
  v.srcObject = etat.fluxVideo;
  await v.play().catch(() => {});
  $("#apercu-vide").hidden = true;
  majInfos();
  majBoutonRec();
}

async function ouvrirMicro() {
  etat.fluxAudio?.getTracks().forEach((t) => t.stop());
  etat.fluxAudio = null;
  try {
    const id = $("#sel-micro").value;
    etat.fluxAudio = await navigator.mediaDevices.getUserMedia({ audio: Object.assign(id ? { deviceId: { exact: id } } : {}, CONTRAINTES_AUDIO) });
  } catch (e) {
    return info("#info-flux", "Impossible d'ouvrir le micro (" + e.name + ").", true);
  }
  if (etat.audioCtx) {
    const src = etat.audioCtx.createMediaStreamSource(etat.fluxAudio);
    etat.analyseur = etat.audioCtx.createAnalyser();
    etat.analyseur.fftSize = 2048;
    src.connect(etat.analyseur);   // pas relié aux haut-parleurs : pas d'écho
  }
  majInfos();
  majBoutonRec();
}

function majInfos() {
  const lignes = [];
  let alerte = false;
  const tv = etat.fluxVideo?.getVideoTracks()[0];
  if (tv) {
    const s = tv.getSettings();
    const w = s.width || $("#video").videoWidth, h = s.height || $("#video").videoHeight;
    lignes.push(`Caméra : ${w || "?"} × ${h || "?"}${s.frameRate ? " à " + Math.round(s.frameRate) + " i/s" : ""}`);
    if (h && Math.min(w, h) < 1080) { lignes.push("⚠ La caméra ne donne pas le 1080p : essaie un autre port USB ou ferme les autres applis vidéo."); alerte = true; }
  }
  const ta = etat.fluxAudio?.getAudioTracks()[0];
  if (ta) {
    const s = ta.getSettings();
    lignes.push(`Micro : ${s.sampleRate ? (s.sampleRate / 1000) + " kHz" : "48 kHz demandés"}${s.channelCount ? ", " + (s.channelCount > 1 ? "stéréo" : "mono") : ""}`);
  }
  info("#info-flux", lignes.join("\n") || "Caméra et micro inactifs.", alerte);
  info("#info-sortie", "Vidéo : " + (dimensions().W ? `${dimensions().W} × ${dimensions().H}` : "—") + " · " + formatLisible());
}

function info(sel, texte, alerte = false) {
  const el = $(sel);
  el.textContent = texte;
  el.style.whiteSpace = "pre-line";
  el.classList.toggle("alerte", alerte);
}

/* ---------------------------------------------------------------- Image : rotation, miroir, recadrage */
const sortie = $("#sortie");
const ctx = sortie.getContext("2d", { alpha: false });

function dimensions() {
  const v = $("#video"), vw = v.videoWidth, vh = v.videoHeight;
  if (!vw || !vh) return { W: 0, H: 0, vw, vh };
  if (reglages.rotation) return { W: vh, H: vw, vw, vh };                      // 1080 × 1920 avec la Brio tournée
  if (reglages.recadrer) { const W = Math.round((vh * 9 / 16) / 2) * 2; return { W, H: vh, vw, vh }; }  // 608 × 1080
  return { W: vw, H: vh, vw, vh };
}

function dessiner() {
  const v = $("#video");
  const { W, H, vw, vh } = dimensions();
  if (W && v.readyState >= 2) {
    if (sortie.width !== W || sortie.height !== H) {
      if (etat.enregistreur) { /* jamais pendant une prise : les options sont verrouillées */ } else { sortie.width = W; sortie.height = H; majInfos(); }
    }
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.translate(sortie.width / 2, sortie.height / 2);
    if (reglages.miroir) ctx.scale(-1, 1);
    if (reglages.rotation) {
      ctx.rotate(reglages.rotation * Math.PI / 180);
      ctx.drawImage(v, -vw / 2, -vh / 2, vw, vh);
    } else if (reglages.recadrer) {
      ctx.drawImage(v, (vw - W) / 2, 0, W, H, -W / 2, -H / 2, W, H);
    } else {
      ctx.drawImage(v, -vw / 2, -vh / 2, vw, vh);
    }
  }
}

/* ---------------------------------------------------------------- Vumètre */
const echantillons = new Float32Array(2048);
let crete = { db: -90, t: 0 };
function vumetre(t) {
  if (!etat.analyseur) return;
  etat.analyseur.getFloatTimeDomainData(echantillons);
  let max = 0;
  for (let i = 0; i < echantillons.length; i++) { const a = Math.abs(echantillons[i]); if (a > max) max = a; }
  const db = max > 0 ? 20 * Math.log10(max) : -90;
  const pct = (d) => Math.max(0, Math.min(100, (d + 60) / 60 * 100));
  if (db >= crete.db || t - crete.t > 1500) crete = { db, t };
  const barre = $("#vu-barre");
  barre.style.width = pct(db) + "%";
  barre.style.background = db > -1 ? "var(--rouge)" : db > -6 ? "var(--accent)" : "var(--vert)";
  $("#vu-crete").style.left = pct(crete.db) + "%";
  $("#vu-db").textContent = (crete.db > -90 ? Math.round(crete.db) : "−∞") + " dB";
  const c = crete.db;
  $("#vu-conseil").textContent = c > -1 ? "Ça sature : baisse le gain du micro (molette du NT-USB Mini)."
    : c > -6 ? "Un peu fort : vise des pics vers −12 dB."
    : c > -30 ? "Bon niveau." : "Niveau faible : parle plus près du micro ou monte le gain.";
}

/* ---------------------------------------------------------------- Prompteur */
const boite = $("#prompteur"), zoneTexte = $("#prompteur-texte");

function echapper(s) { return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }

function rendreTexte() {
  const t = reglages.texte.trim();
  const paras = t ? t.split(/\n\s*\n/).map((p) => `<p>${echapper(p.trim()).replace(/\n/g, "<br>")}</p>`).join("") : '<p class="vide">Colle ton texte à droite, ou charge un sujet.</p>';
  zoneTexte.innerHTML = paras + '<div class="fin">— fin —</div>';
  limiterY();
  placer();
  majEtatPrompteur();
}

const ligne = () => reglages.taille * 1.35;
const pxParSeconde = () => reglages.vitesse * 0.15 * reglages.taille;   // ≈ 150 mots/min à 5, à 40 px, colonne de 420 px
function finY() { const fin = zoneTexte.querySelector(".fin"); return fin ? Math.max(0, fin.offsetTop) : 0; }
function limiterY() { etat.y = Math.max(0, Math.min(etat.y, finY())); }
function placer() { zoneTexte.style.transform = `translateY(${-etat.y}px)`; }

function defiler(on) {
  etat.defile = on && reglages.texte.trim() !== "";
  $("#btn-pause").textContent = etat.defile ? "❚❚ Pause" : "▶ Défiler";
  $("#btn-pause").classList.toggle("actif", etat.defile);
  majEtatPrompteur();
}
function deplacer(dy) { etat.y += dy; limiterY(); placer(); }
function vitesse(dv) {
  reglages.vitesse = Math.max(1, Math.min(20, reglages.vitesse + dv));
  $("#reg-vitesse").value = reglages.vitesse;
  $("#val-vitesse").textContent = reglages.vitesse;
  memoriser();
  majEtatPrompteur();
}

function majEtatPrompteur() {
  const mots = (reglages.texte.match(/\S+/g) || []).length;
  if (!mots) { $("#etat-prompteur").textContent = ""; return; }
  const restant = Math.max(0, finY() - etat.y) / pxParSeconde();
  const fmt = (s) => `${Math.floor(s / 60)} min ${String(Math.round(s % 60)).padStart(2, "0")}`;
  $("#etat-prompteur").innerHTML = `${etat.defile ? "<b>Défilement</b>" : "En pause"} · vitesse ${reglages.vitesse} · ${mots} mots · reste ≈ ${fmt(restant)}`;
}

function appliquerMiseEnPage() {
  document.documentElement.style.setProperty("--taille", reglages.taille + "px");
  document.documentElement.style.setProperty("--largeur", reglages.largeur + "px");
  $("#val-taille").textContent = reglages.taille;
  $("#val-largeur").textContent = reglages.largeur;
  requestAnimationFrame(() => { limiterY(); placer(); majEtatPrompteur(); });
}

async function chargerSujets() {
  const sel = $("#sel-sujet");
  try {
    const d = await fetch("data/sujets.json", { cache: "no-store" }).then((r) => r.json());
    const L = (d.sujets || []).filter((s) => s.script?.blocs?.some((b) => b.voix));
    sel.innerHTML = '<option value="">— Choisir un sujet —</option>' + L.map((s, i) => `<option value="${i}">${echapper(s.titre)}</option>`).join("");
    sel.onchange = () => {
      const s = L[sel.value];
      if (!s) return;
      if (reglages.texte.trim() && !confirm("Remplacer le texte actuel par celui du sujet ?")) { sel.value = ""; return; }
      reglages.texte = s.script.blocs.map((b) => (b.voix || "").replace(/\*\*/g, "").trim()).filter(Boolean).join("\n\n");
      $("#texte").value = reglages.texte;
      if (!$("#nom-prise").value) { $("#nom-prise").value = s.slug; reglages.nom = s.slug; }
      memoriser();
      etat.y = 0; defiler(false); rendreTexte();
    };
  } catch (e) {
    sel.innerHTML = '<option value="">Sujets indisponibles</option>';
  }
}

/* ---------------------------------------------------------------- Enregistrement */
const FORMATS = [
  "video/mp4;codecs=avc1.640028,mp4a.40.2",
  "video/mp4;codecs=avc1,mp4a",
  "video/mp4;codecs=avc1.42E01E,mp4a.40.2",
  "video/mp4",
  "video/webm;codecs=vp9,opus",
  "video/webm;codecs=vp8,opus",
  "video/webm",
];
function choisirFormat() {
  if (!window.MediaRecorder) return null;
  return FORMATS.find((f) => { try { return MediaRecorder.isTypeSupported(f); } catch (e) { return false; } }) || "";
}
function formatLisible() {
  const f = choisirFormat();
  if (f === null) return "enregistrement impossible dans ce navigateur";
  return f.startsWith("video/mp4") ? "MP4 (H.264 / AAC)" : "WebM (" + (f.includes("vp9") ? "VP9" : "VP8") + " / Opus)";
}

function majBoutonRec() {
  const pret = !!(etat.fluxVideo && etat.fluxAudio && choisirFormat() !== null);
  $("#btn-rec").disabled = !pret && !etat.enregistreur;
  $("#btn-rec").textContent = etat.enregistreur ? "Arrêter" : etat.compte ? "Annuler" : "Enregistrer";
  const verrou = !!(etat.enregistreur || etat.compte);
  ["#sel-camera", "#sel-micro", "#opt-recadrer"].forEach((s) => { $(s).disabled = verrou; });
  document.querySelectorAll("#choix-rotation button").forEach((b) => { b.disabled = verrou; });
  $("#opt-recadrer").disabled = verrou || !!reglages.rotation;
}

function basculerEnregistrement() {
  if (etat.enregistreur) return arreter();
  if (etat.compte) { clearInterval(etat.compte); etat.compte = null; $("#compte").style.display = "none"; return majBoutonRec(); }
  if ($("#btn-rec").disabled) return;
  etat.audioCtx?.resume();
  let n = 3;
  const c = $("#compte");
  c.textContent = n; c.style.display = "block";
  etat.compte = setInterval(() => {
    n -= 1;
    if (n > 0) { c.textContent = n; return; }
    clearInterval(etat.compte); etat.compte = null; c.style.display = "none";
    demarrer();
  }, 1000);
  majBoutonRec();
}

function demarrer() {
  const format = choisirFormat();
  const flux = new MediaStream([...sortie.captureStream(30).getVideoTracks(), ...etat.fluxAudio.getAudioTracks()]);
  let rec;
  try {
    rec = new MediaRecorder(flux, Object.assign(format ? { mimeType: format } : {}, { videoBitsPerSecond: 12_000_000, audioBitsPerSecond: 192_000 }));
  } catch (e) {
    alert("Le navigateur refuse d'enregistrer (" + e.message + ").");
    return majBoutonRec();
  }
  etat.morceaux = [];
  rec.ondataavailable = (e) => { if (e.data && e.data.size) etat.morceaux.push(e.data); };
  rec.onstop = () => {
    flux.getVideoTracks().forEach((t) => t.stop());
    const type = (rec.mimeType || format || "video/webm").split(";")[0];
    traiterPrise(new Blob(etat.morceaux, { type }), type, Date.now() - etat.debut);
    etat.morceaux = [];
  };
  rec.start(1000);
  etat.enregistreur = rec;
  etat.debut = Date.now();
  document.body.classList.add("enregistre");
  if (reglages.auto) defiler(true);
  navigator.wakeLock?.request("screen").then((v) => { etat.verrou = v; }).catch(() => {});
  majBoutonRec();
}

function arreter() {
  const rec = etat.enregistreur;
  etat.enregistreur = null;
  if (rec && rec.state !== "inactive") rec.stop();
  document.body.classList.remove("enregistre");
  defiler(false);
  etat.verrou?.release().catch(() => {}); etat.verrou = null;
  majBoutonRec();
}

function horodatage() {
  const d = new Date(), p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}_${p(d.getHours())}h${p(d.getMinutes())}${p(d.getSeconds())}`;
}
const taille = (o) => o > 1e9 ? (o / 1e9).toFixed(2) + " Go" : (o / 1e6).toFixed(1) + " Mo";
const duree = (ms) => { const s = Math.round(ms / 1000); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; };

function traiterPrise(blob, type, ms) {
  const ext = type.includes("mp4") ? "mp4" : "webm";
  const nom = (reglages.nom || "prise").trim() || "prise";
  const ul = $("#prises");
  if (ul.querySelector(".statut:only-child")) ul.innerHTML = "";
  const li = document.createElement("li");
  li.innerHTML = `<div class="nom">${echapper(nom)} · ${duree(ms)} · ${taille(blob.size)}</div><div class="statut"></div><div class="actions"></div>`;
  ul.prepend(li);
  const statut = li.querySelector(".statut"), actions = li.querySelector(".actions");
  const url = URL.createObjectURL(blob);
  const nomFichier = `facecam-${horodatage()}-${nom.replace(/[^\w-]+/g, "-")}.${ext}`;
  const lienTelecharger = () => `<a href="${url}" download="${echapper(nomFichier)}">Télécharger</a>`;

  if (!etat.studio) {
    const a = document.createElement("a"); a.href = url; a.download = nomFichier; document.body.appendChild(a); a.click(); a.remove();
    statut.textContent = "Téléchargée (dossier Téléchargements). Range-la dans ~/media-ia/rushes/.";
    actions.innerHTML = lienTelecharger();
    return;
  }
  const envoyer = () => {
    statut.className = "statut"; statut.textContent = "Envoi au studio… 0 %"; actions.innerHTML = "";
    etat.envois += 1;
    const x = new XMLHttpRequest();
    x.open("POST", `api/rush?nom=${encodeURIComponent(nom)}&ext=${ext}`);
    x.setRequestHeader("X-Machinal", "rush");
    x.setRequestHeader("Content-Type", type);
    x.upload.onprogress = (e) => { if (e.lengthComputable) statut.textContent = `Envoi au studio… ${Math.round(e.loaded / e.total * 100)} %`; };
    x.onloadend = () => {
      etat.envois -= 1;
      let r = {}; try { r = JSON.parse(x.responseText); } catch (e) { /* réponse vide */ }
      if (x.status === 200 && r.ok) {
        statut.className = "statut ok";
        statut.textContent = "✓ Enregistrée : ~/media-ia/rushes/" + r.fichier;
        URL.revokeObjectURL(url);   // libère la mémoire : le fichier est sur le disque
      } else {
        statut.className = "statut err";
        statut.textContent = "✗ Envoi impossible" + (r.erreur ? " : " + r.erreur : x.status ? " (code " + x.status + ")" : " (studio fermé ?)") + ". La prise est gardée ici : réessaie ou télécharge-la.";
        actions.innerHTML = `<button type="button">Réessayer</button>` + lienTelecharger();
        actions.querySelector("button").onclick = envoyer;
      }
    };
    x.send(blob);
  };
  envoyer();
}

/* ---------------------------------------------------------------- Boucle d'animation */
function boucle(t) {
  dessiner();
  vumetre(t);
  const dt = etat.dernierT ? Math.min(0.1, (t - etat.dernierT) / 1000) : 0;
  etat.dernierT = t;
  if (etat.defile) {
    etat.y += pxParSeconde() * dt;
    if (etat.y >= finY()) { etat.y = finY(); defiler(false); }
    placer();
    if (Math.floor(t / 500) !== Math.floor((t - dt * 1000) / 500)) majEtatPrompteur();
  }
  if (etat.enregistreur) $("#chrono").textContent = duree(Date.now() - etat.debut).padStart(5, "0");
  requestAnimationFrame(boucle);
}

/* ---------------------------------------------------------------- Branchements */
function init() {
  // Valeurs mémorisées
  $("#texte").value = reglages.texte;
  $("#nom-prise").value = reglages.nom;
  $("#opt-miroir").checked = reglages.miroir;
  $("#opt-recadrer").checked = reglages.recadrer;
  $("#opt-auto").checked = reglages.auto;
  $("#reg-vitesse").value = reglages.vitesse; $("#val-vitesse").textContent = reglages.vitesse;
  $("#reg-taille").value = reglages.taille;
  $("#reg-largeur").value = reglages.largeur;
  const majRotation = () => {
    document.querySelectorAll("#choix-rotation button").forEach((b) => b.classList.toggle("actif", +b.dataset.rot === reglages.rotation));
    $("#aide-recadrer").style.opacity = reglages.rotation ? .45 : 1;
    majBoutonRec(); majInfos();
  };
  majRotation();

  $("#activer").onclick = activer;
  $("#sel-camera").onchange = () => { reglages.camera = $("#sel-camera").value; memoriser(); ouvrirCamera(); };
  $("#sel-micro").onchange = () => { reglages.micro = $("#sel-micro").value; memoriser(); ouvrirMicro(); };
  document.querySelectorAll("#choix-rotation button").forEach((b) => {
    b.onclick = () => { reglages.rotation = +b.dataset.rot; memoriser(); majRotation(); };
  });
  $("#opt-miroir").onchange = (e) => { reglages.miroir = e.target.checked; memoriser(); };
  $("#opt-recadrer").onchange = (e) => { reglages.recadrer = e.target.checked; memoriser(); majInfos(); };
  $("#opt-auto").onchange = (e) => { reglages.auto = e.target.checked; memoriser(); };
  $("#nom-prise").oninput = (e) => { reglages.nom = e.target.value; memoriser(); };
  $("#texte").oninput = (e) => { reglages.texte = e.target.value; memoriser(); rendreTexte(); };
  $("#reg-vitesse").oninput = (e) => vitesse(+e.target.value - reglages.vitesse);
  $("#reg-taille").oninput = (e) => { reglages.taille = +e.target.value; memoriser(); appliquerMiseEnPage(); };
  $("#reg-largeur").oninput = (e) => { reglages.largeur = +e.target.value; memoriser(); appliquerMiseEnPage(); };
  $("#btn-pause").onclick = () => defiler(!etat.defile);
  $("#btn-plus").onclick = () => vitesse(1);
  $("#btn-moins").onclick = () => vitesse(-1);
  $("#btn-debut").onclick = () => { etat.y = 0; placer(); majEtatPrompteur(); };
  $("#btn-rec").onclick = basculerEnregistrement;
  boite.addEventListener("wheel", (e) => { e.preventDefault(); deplacer(e.deltaY); majEtatPrompteur(); }, { passive: false });

  document.addEventListener("keydown", (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.target.closest("textarea, input[type=text], select")) return;
    const k = e.key;
    if (k === "r" || k === "R") { e.preventDefault(); basculerEnregistrement(); }
    else if (k === " ") { e.preventDefault(); defiler(!etat.defile); }
    else if (k === "ArrowUp" || k === "+") { e.preventDefault(); vitesse(1); }
    else if (k === "ArrowDown" || k === "-") { e.preventDefault(); vitesse(-1); }
    else if (k === "ArrowLeft") { e.preventDefault(); deplacer(-ligne()); majEtatPrompteur(); }
    else if (k === "ArrowRight") { e.preventDefault(); deplacer(ligne()); majEtatPrompteur(); }
    else if (k === "Home") { e.preventDefault(); etat.y = 0; placer(); majEtatPrompteur(); }
  });
  // Un AudioContext créé sans clic reste suspendu : le premier geste le réveille.
  ["click", "keydown"].forEach((ev) => document.addEventListener(ev, () => { if (etat.audioCtx?.state === "suspended") etat.audioCtx.resume(); }));
  navigator.mediaDevices?.addEventListener?.("devicechange", () => { if (etat.fluxVideo || etat.fluxAudio) listerAppareils(); });
  $("#video").addEventListener("resize", majInfos);
  $("#video").addEventListener("loadedmetadata", majInfos);
  window.addEventListener("beforeunload", (e) => {
    if (etat.enregistreur || etat.envois > 0) { e.preventDefault(); e.returnValue = ""; }
  });

  appliquerMiseEnPage();
  rendreTexte();
  chargerSujets();
  detecterStudio();
  requestAnimationFrame(boucle);

  // Autorisation déjà donnée lors d'une séance précédente : on rallume tout seul.
  navigator.permissions?.query({ name: "camera" }).then((p) => { if (p.state === "granted") activer(); }).catch(() => {});
}

init();
