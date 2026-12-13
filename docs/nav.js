/* =========================================================
   Barre de navigation du haut — commune à toutes les pages.
   Usage dans une page :
     <header class="barre-haut" id="barre-haut" data-base="" data-actif="veille"></header>
     <script src="nav.js"></script>
   data-base  : chemin vers le dossier docs/ ("" ou "../" depuis da/).
   data-actif : identifiant du lien à marquer au chargement.
   data-app   : présent sur index.html (les liens restent des ancres « #/… »
                et c'est app.js qui tient à jour le mode, la veille et les compteurs).
   Aucune dépendance.
   ========================================================= */
"use strict";
(function () {
  // Les dix liens de la barre, dans l'ordre voulu par Paolo.
  const LIENS = [
    { id: "", nom: "Accueil" },
    { id: "veille", nom: "Veille" },
    { id: "conference", nom: "Conférence de rédaction" },
    { id: "scripts", nom: "Scripts" },
    { id: "videos", nom: "Vidéos" },
    { id: "calendrier", nom: "Calendrier" },
    { id: "identite", nom: "Identité" },
    { id: "outils", nom: "Outils" },
    { id: "vrac", nom: "Vrac" },
    { id: "rapport", nom: "Rapport" },
  ];
  const barre = document.getElementById("barre-haut");
  if (!barre) return;
  const base = barre.dataset.base || "";
  const dansApp = barre.hasAttribute("data-app");
  const vers = (id) => (dansApp ? "" : base + "index.html") + "#/" + id;

  barre.innerHTML =
    `<a class="bh-marque" href="${vers("")}" aria-label="Machinal, accueil"><span class="bh-nom" data-media-nom>Machinal</span></a>` +
    `<nav class="bh-liens" id="bh-liens" aria-label="Navigation principale">` +
    LIENS.map((l) => `<a href="${vers(l.id)}" data-id="${l.id}">${l.nom}<span class="bh-compte" hidden></span></a>`).join("") +
    `</nav>` +
    `<div class="bh-droite">` +
    `<a class="bh-aide" href="${vers("mode-emploi")}" data-id="mode-emploi" title="Mode d'emploi"><span class="bh-aide-long">Mode d'emploi</span><span class="bh-aide-court" aria-hidden="true">?</span></a>` +
    `<span class="bh-mode" id="mode-badge">En ligne</span>` +
    `<span class="bh-maj" id="maj-veille"></span>` +
    `</div>`;

  const liens = barre.querySelector(".bh-liens");

  /* Marque la page active et l'amène dans le champ si la barre défile (téléphone). */
  function marquer(actif, comptes) {
    let courant = null;
    barre.querySelectorAll("a[data-id]").forEach((a) => {
      const oui = a.dataset.id === actif;
      a.classList.toggle("actif", oui);
      if (oui) { a.setAttribute("aria-current", "page"); if (a.parentNode === liens) courant = a; } else a.removeAttribute("aria-current");
      const c = a.querySelector(".bh-compte");
      if (c && comptes) { const n = comptes[a.dataset.id]; c.textContent = n || ""; c.hidden = !n; }
    });
    if (courant && liens.scrollWidth > liens.clientWidth) {
      // On ne déplace que la rangée de liens, jamais la page.
      const cible = courant.offsetLeft - liens.offsetLeft - (liens.clientWidth - courant.offsetWidth) / 2;
      liens.scrollTo({ left: Math.max(0, cible), behavior: marquer._deja ? "smooth" : "auto" });
    }
    marquer._deja = true;
  }
  function mode(studio) {
    const b = document.getElementById("mode-badge");
    b.textContent = studio ? "Mode studio (Mac)" : "En ligne";
    b.classList.toggle("bh-studio", !!studio);
  }
  function maj(texte, detail) {
    const m = document.getElementById("maj-veille");
    m.textContent = texte || ""; m.title = detail || "";
  }
  window.BARRE = { marquer, mode, maj, LIENS };

  marquer(barre.dataset.actif || "");
  // Quand les polices sont chargées, les largeurs changent : on recentre le lien actif.
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { marquer._deja = false; marquer(barre.querySelector("a.actif")?.dataset.id ?? barre.dataset.actif ?? ""); });

  // Hors de l'application (charte, studio d'enregistrement) : la barre détecte seule le mode studio.
  if (!dansApp) {
    fetch(base + "api/etat", { cache: "no-store" })
      .then((r) => (r.ok ? r.json() : {}))
      .then((d) => mode(d.studio === true))
      .catch(() => {});
  }
})();
