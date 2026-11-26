"use strict";
// Prop Desk : la page ne calcule rien, elle affiche web/data/desk.json (écrit par `python -m desk site`).

const $ = (s, r = document) => r.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const nb = (x, d = 0) => Number(x).toLocaleString("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d });
const signe = (x, d = 0) => (x > 0 ? "+" : x < 0 ? "−" : "") + nb(Math.abs(x), d);
const usd = (x, s = false) => (s ? signe(x) : nb(x)) + " $";
const pct = (x, d = 1) => nb(x, d) + " %";
const ton = x => (x > 0 ? "hausse" : x < 0 ? "baisse" : "");
const dateFr = j => new Date(j + "T12:00:00").toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" });
const COULEURS = ["var(--s1)", "var(--s2)", "var(--s3)", "var(--s4)", "var(--s5)"];
const DD = { statique: "fixe", fin_de_jour: "suit la clôture", intraday: "suit le flottant" };
let D = null;

const panneau = (num, titre, sous, corps, cls = "l12") =>
  `<section class="panneau ${cls}"><div class="ph"><h2><span class="num">${num}</span>${esc(titre)}</h2>${sous ? `<p>${sous}</p>` : ""}</div>${corps}</section>`;

function graphe(series, { h = 220, fmtY = v => nb(v), zero = true, xs = null } = {}) {
  // series : [{nom, couleur, points: [[x, y], ...]}] ; x numérique
  const W = 760, H = h, g = 62, b = 24, hm = 10;
  const tous = series.flatMap(s => s.points);
  if (!tous.length) return `<p class="vide">Rien à tracer.</p>`;
  let x0 = Math.min(...tous.map(p => p[0])), x1 = Math.max(...tous.map(p => p[0]));
  let y0 = Math.min(...tous.map(p => p[1])), y1 = Math.max(...tous.map(p => p[1]));
  if (zero) { y0 = Math.min(y0, 0); y1 = Math.max(y1, 0); }
  if (y1 === y0) y1 = y0 + 1;
  if (x1 === x0) x1 = x0 + 1;
  const X = x => g + (x - x0) / (x1 - x0) * (W - g - hm), Y = y => hm + (1 - (y - y0) / (y1 - y0)) * (H - hm - b);
  const pas = (y1 - y0) / 4;
  let s = `<svg viewBox="0 0 ${W} ${H}" role="img">`;
  for (let k = 0; k <= 4; k++) {
    const v = y0 + k * pas;
    s += `<line class="grille" x1="${g}" x2="${W - hm}" y1="${Y(v)}" y2="${Y(v)}"/><text x="${g - 6}" y="${Y(v) + 3}" text-anchor="end">${esc(fmtY(v))}</text>`;
  }
  if (zero && y0 < 0 && y1 > 0) s += `<line class="zero" x1="${g}" x2="${W - hm}" y1="${Y(0)}" y2="${Y(0)}"/>`;
  (xs || []).forEach(([x, lib]) => { s += `<text x="${X(x)}" y="${H - 6}" text-anchor="middle">${esc(lib)}</text>`; });
  series.forEach(se => {
    const d = se.points.map((p, i) => `${i ? "L" : "M"}${X(p[0]).toFixed(1)},${Y(p[1]).toFixed(1)}`).join("");
    s += `<path d="${d}" fill="none" stroke="${se.couleur}" stroke-width="${se.epais || 1.8}" ${se.pointille ? 'stroke-dasharray="4 4"' : ""} stroke-linejoin="round"/>`;
    if (se.points.length < 12) se.points.forEach(p => { s += `<circle cx="${X(p[0])}" cy="${Y(p[1])}" r="3" fill="${se.couleur}"/>`; });
  });
  s += `</svg>`;
  const leg = series.length > 1 ? `<div class="legende">${series.map(se => `<span><i style="background:${se.couleur}"></i>${esc(se.nom)}</span>`).join("")}</div>` : "";
  return `<div class="graphe">${s}${leg}</div>`;
}

function chiffres() {
  const v = D.idees.filter(i => i.verdict === "validée").length;
  const ouv = D.idees.filter(i => i.coffre).length;
  const ftmo = D.contrat.par_firme.find(f => f.firme === "ftmo-2step")?.meilleure;
  return { n: D.idees.length, v, ouv, ftmo };
}

function bandeau() {
  const c = chiffres();
  const items = [
    ["DONNÉES", `${nb(D.donnees.barres)} barres d'une minute, ${D.donnees.debut.slice(0, 4)} → ${D.donnees.fin.slice(0, 4)}`],
    ["IDÉES TESTÉES", nb(c.n)], ["VALIDÉES", nb(c.v)], ["OUVERTURES DU COFFRE", nb(c.ouv)],
    ...D.contrat.par_firme.map(f => [f.nom.toUpperCase(), `pile ou face : ${pct(f.meilleure.taux)} de réussite`]),
    ["FRAIS", `${nb(D.seuils.cout)} points par aller-retour, testé à ${nb(2 * D.seuils.cout)}`],
  ];
  const t = items.map(([k, v]) => `<span><b>${esc(k)}</b> ${esc(v)}</span>`).join("");
  $("#bandeau").innerHTML = t + t;
  $("#maj").textContent = "MAJ " + D.maj.replace(" ", " · ");
}

function comprendre(p) {
  const c = chiffres();
  const ftmo = c.ftmo;
  const frais = D.frais;
  const premier = frais.find(f => f.an === 2012) || frais[0], dernier = frais[frais.length - 1];
  p.innerHTML = `
  <h1 class="titre-page">Une agence d'agents IA qui construit<br>un bot pour les challenges de prop firm.</h1>
  <p class="chapo">Des agents Claude proposent des stratégies. Du code Python les teste sur ${nb(D.donnees.seances)} séances du Nasdaq à la minute, frais compris et contre un pile ou face. Les survivantes sont réglées sur les règles exactes de FTMO, Topstep et Tradeify, puis confiées à un bot qui trade, prévient sur Discord et s'arrête au bouton. Aucun agent ne peut changer un verdict ni passer un ordre.</p>
  <div class="grille">
    ${panneau("00", "Chiffres clés", "", `<div class="kpis">
      <div class="kpi"><span class="lib">Données</span><span class="val">16 ans</span><span class="note">${nb(D.donnees.barres)} barres d'une minute</span></div>
      <div class="kpi"><span class="lib">Idées testées</span><span class="val">${c.n}</span><span class="note">par l'agence, toutes au registre</span></div>
      <div class="kpi"><span class="lib">Validées</span><span class="val ${c.v ? "hausse" : ""}">${c.v}</span><span class="note">après le coffre 2020 → 2026</span></div>
      <div class="kpi"><span class="lib">Ouvertures du coffre</span><span class="val">${c.ouv}</span><span class="note">le seuil se durcit à chaque fois</span></div>
      <div class="kpi"><span class="lib">Pile ou face, FTMO 2-Step</span><span class="val">${pct(ftmo.taux, 0)}</span><span class="note">sans aucun avantage</span></div>
      <div class="kpi"><span class="lib">Tests automatiques</span><span class="val">${D.tests}</span><span class="note">dont « le bot = le backtest »</span></div>
    </div>`)}
    ${panneau("01", "Les 4 étapes d'un bot de trading, faites sérieusement", "La méthode virale « construis ton bot avec Claude », et ce qu'il a fallu ajouter pour qu'elle ne mente pas.", `<div class="etapes4">
      <div class="etape"><span class="n">ÉTAPE 1</span><h3>16 ans de données à la minute</h3><p>Nasdaq 100, novembre 2010 → ${dateFr(D.donnees.fin)}. Piège trouvé : la doc annonce une heure fixe, les fichiers suivent l'heure d'été. Un contrôle le vérifie année par année.</p><span class="preuve">${nb(D.donnees.seances)} séances complètes</span></div>
      <div class="etape"><span class="n">ÉTAPE 2</span><h3>Un backtest qui paie</h3><p>Entrée à la barre suivante, stop compté d'abord si stop et cible tombent dans la même minute, ${nb(D.seuils.cout)} points de frais par aller-retour, puis le double.</p><span class="preuve">même code dans le bot : vérifié par un test</span></div>
      <div class="etape"><span class="n">ÉTAPE 3</span><h3>Construire, puis tester à l'aveugle</h3><p>Réglages choisis sur 2010-2019 seulement. 2020 → aujourd'hui reste dans un coffre ouvert une fois par idée. Il faut battre un pile ou face, sur les deux périodes.</p><span class="preuve">${c.ouv} ouverture${c.ouv > 1 ? "s" : ""} du coffre, ${c.v} validée${c.v > 1 ? "s" : ""}</span></div>
      <div class="etape"><span class="n">ÉTAPE 4</span><h3>Courtier, Discord, bouton d'arrêt</h3><p>Ordres avec stop et cible (papier, Tradovate ou MT5), un message Discord à chaque événement, et un arrêt d'urgence qui solde tout.</p><span class="preuve">réel refusé sans validation</span></div>
    </div>`)}
    ${panneau("02", "L'agence", "Trois agents IA écrivent, trois blocs de code décident. Les rôles IA ne voient jamais le coffre.", `<div class="chaine">
      <div class="role"><span class="tag claude">IA</span><b>Chercheur</b><p>Choisit une famille de stratégie et écrit pourquoi elle devrait marcher, avant tout test.</p></div>
      <div class="role"><span class="tag code">Code</span><b>Testeur</b><p>Construction 2010-2019, puis coffre 2020 → aujourd'hui. Seuils écrits d'avance.</p></div>
      <div class="role"><span class="tag claude">IA</span><b>Avocat du diable</b><p>Cherche l'accident. Peut retirer sa confiance, jamais repêcher une idée.</p></div>
      <div class="role"><span class="tag code">Code</span><b>Risque &amp; prop</b><p>Rejoue des centaines de challenges par firme et par mise.</p></div>
      <div class="role"><span class="tag code">Code</span><b>Ingénieur</b><p>Écrit la configuration du bot pour la firme choisie.</p></div>
      <div class="role"><span class="tag claude">IA</span><b>Directeur</b><p>Écrit le mémo de séance et oriente la suivante.</p></div>
    </div>`)}
    ${panneau("03", "Ce que l'agence a appris", "", `<div class="constats">
      <div class="constat"><div class="gros">${pct(ftmo.taux, 0)}</div><h3>Un pile ou face passe le FTMO 2-Step</h3><p>Sans aucun avantage, avec ${pct(ftmo.risque * 100, 1)} de risque par trade, sur ${nb(ftmo.n)} tentatives décalées de 2020 à 2026. Les règles d'un challenge se passent souvent par chance : toute stratégie doit être jugée contre ce chiffre, pas contre zéro.</p></div>
      <div class="constat"><div class="gros">×${nb(premier.frais_R / dernier.frais_R, 0)}</div><h3>Les mêmes frais pèsent bien plus lourd avant 2020</h3><p>${nb(D.seuils.cout)} points de frais valaient ${nb(premier.frais_R, 2)} R par trade en ${premier.an} (Nasdaq à ${nb(premier.prix)}) contre ${nb(dernier.frais_R, 2)} R en ${dernier.an}. Une stratégie « qui marche depuis 2020 » peut juste profiter de frais devenus négligeables.</p></div>
      <div class="constat"><div class="gros">${usd(ftmo.cout_par_compte)}</div><h3>Le vrai prix d'un compte FTMO 2-Step</h3><p>Le prix affiché est de 540 €, mais à pile ou face il faut en moyenne ${nb(100 / ftmo.taux, 1)} tentatives pour obtenir un compte. Frais moyens divisés par le taux de réussite : c'est ce chiffre qu'une stratégie doit faire baisser, pas le prix de la carte.</p></div>
    </div>`)}
  </div>`;
}

const verdictHtml = v => `<span class="verdict ${v === "validée" ? "ok" : "non"}">${esc(v)}</span>`;

function agence(p) {
  const s = [...D.seances].reverse();
  p.innerHTML = `<h1 class="titre-page">Registre de l'agence</h1>
  <p class="chapo">Chaque idée proposée par un agent est écrite ici, gagnante ou non. Une idée rejetée reste au registre : c'est ce qui empêche de tester cent variantes et de ne montrer que la meilleure.</p>
  <div class="grille">
    ${panneau("01", "Idées testées", `${D.idees.length} idées · cliquez une ligne pour le détail`, D.idees.length ? `<table class="tableau">
      <thead><tr><th>Idée</th><th>Famille</th><th class="num cache-mobile">Construction (p / seuil)</th><th class="num cache-mobile">Coffre (R par trade)</th><th>Verdict</th></tr></thead>
      <tbody>${D.idees.map((i, k) => {
        const m = i.construction.meilleur, c = i.coffre;
        return `<tr class="ligne-idee" tabindex="0" data-k="${k}"><td><span class="mono sourd">${esc(i.id)}</span> ${esc(i.titre)}</td><td>${esc(i.famille)}</td>
        <td class="num mono cache-mobile">${nb(m.p, 3)} / ${nb(i.construction.seuil, 4)}</td>
        <td class="num mono cache-mobile ${c ? ton(c.stats.espR) : ""}">${c ? signe(c.stats.espR, 3) : "fermé"}</td>
        <td>${verdictHtml(i.verdict)} <span class="sourd">${esc(i.etape)}</span></td></tr>`;
      }).join("")}</tbody></table>` : `<p class="vide pc">Aucune idée pour l'instant.</p>`, "l8")}
    ${panneau("02", "Mémos du directeur", "", s.length ? s.map(x => `<div class="memo"><span class="t">${esc(x.date)} · ${x.idees.length} idées · IA : ${esc(x.ia)}</span><p>${esc(x.directeur.memo)}</p><p class="consigne">→ ${esc(x.directeur.consigne)}</p></div>`).join("") : `<p class="vide pc">Aucune séance.</p>`, "l4")}
  </div>`;
  p.querySelectorAll(".ligne-idee").forEach(tr => {
    const ouvre = () => fiche(D.idees[+tr.dataset.k]);
    tr.addEventListener("click", ouvre);
    tr.addEventListener("keydown", e => { if (e.key === "Enter") ouvre(); });
  });
}

function fiche(i) {
  const m = i.construction.meilleur, c = i.coffre;
  const regl = Object.entries(m.reglages).map(([k, v]) => `${k} = ${v ?? "aucune"}`).join(" · ");
  let h = `<span class="mono sourd">${esc(i.id)} · ${esc(i.famille)} · ${esc(i.date)}</span><h3>${esc(i.titre)}</h3>${verdictHtml(i.verdict)} <span class="sourd">à l'étape ${esc(i.etape)}</span>
  <h4>Mécanisme (écrit par le chercheur avant le test)</h4><p>${esc(i.mecanisme)}</p><p class="doux">${esc(i.pourquoi_pas_hasard)}</p>
  <h4>Construction 2010-2019</h4><p>${i.construction.combinaisons} combinaisons essayées · meilleure : ${esc(regl)}<br>${nb(m.n)} trades · ${signe(m.espR, 3)} R par trade frais compris (${signe(m.espR_brut, 3)} avant frais) · pile ou face p = ${nb(m.p, 4)} pour un seuil de ${nb(i.construction.seuil, 4)}</p>`;
  if (c) {
    const pts = c.courbe.map(([d, v]) => [new Date(d).getTime(), v]);
    const ans = Object.keys(c.annees).map(a => [new Date(`${a}-01-01`).getTime(), a]);
    h += `<h4>Coffre 2020 → aujourd'hui (ouverture n° ${c.ouverture})</h4><p>${nb(c.stats.n)} trades · ${signe(c.stats.espR, 3)} R par trade · frais doublés : ${signe(c.stats_frais_doubles.espR, 3)} R · pile ou face p = ${nb(c.pile_ou_face.p, 4)} (seuil ${nb(c.seuil, 4)}) · années positives : ${Object.values(c.annees).filter(a => a.totR > 0).length}/${Object.keys(c.annees).length}</p>
    ${graphe([{ nom: "R cumulés", couleur: "var(--ambre)", points: pts }], { h: 200, fmtY: v => signe(v) + " R", xs: ans })}`;
  }
  if (i.raisons?.length) h += `<h4>Raisons du verdict</h4><ul class="raisons">${i.raisons.map(r => `<li>${esc(r)}</li>`).join("")}</ul>`;
  h += `<h4>Avocat du diable${i.avocat.veto ? " · VETO" : ""}</h4><ul class="raisons">${i.avocat.risques.map(r => `<li>${esc(r)}</li>`).join("")}</ul>`;
  if (i.prop) h += `<h4>Risque &amp; prop</h4><p>${esc(i.prop.choix.firme)} à ${pct(i.prop.choix.risque * 100, 2)} par trade : ${pct(i.prop.choix.taux)} de réussite, espérance ${usd(i.prop.choix.esperance, true)} par tentative. Bot : <span class="mono">${esc(i.bot)}</span></p>`;
  $("#fiche-corps").innerHTML = h;
  $("#fiche").showModal();
}

function challenges(p) {
  const pf = D.contrat.par_firme;
  const series = pf.map((f, k) => ({ nom: f.nom, couleur: COULEURS[k], points: f.toutes.slice().sort((a, b) => a.risque - b.risque).map(l => [l.risque * 100, l.esperance]) }));
  const taux = pf.map((f, k) => ({ nom: f.nom, couleur: COULEURS[k], points: f.toutes.slice().sort((a, b) => a.risque - b.risque).map(l => [l.risque * 100, l.taux]) }));
  const risques = [...new Set(pf.flatMap(f => f.toutes.map(l => l.risque)))].sort((a, b) => a - b).map(r => [r * 100, pct(r * 100, 2)]);
  p.innerHTML = `<h1 class="titre-page">Ce que vaut un challenge, sans avantage</h1>
  <p class="chapo">Un trader qui joue à pile ou face (un trade par jour à 10:00, sens tiré au hasard, stop à 0,15 × l'ATR quotidien, cible à 2 R), rejoué sur des centaines de tentatives décalées de 2020 à 2026 avec les règles exactes de chaque firme, puis ${63} séances de compte financé et ses retraits. C'est la barre que toute stratégie doit dépasser.</p>
  <div class="grille">
    ${panneau("01", "Réussite selon la mise", "part des tentatives qui passent, par risque par trade", graphe(taux, { h: 240, fmtY: v => nb(v) + " %", xs: risques, zero: true }), "l6")}
    ${panneau("02", "Espérance par tentative", "retraits moyens − frais moyens, en dollars", graphe(series, { h: 240, fmtY: v => signe(v) + " $", xs: risques }), "l6")}
    ${panneau("03", "Meilleure mise par firme", "classées par espérance ; « sautés » = trades impossibles (moins d'un micro), « plafonnés » = bloqués par le plafond de contrats", `<table class="tableau">
      <thead><tr><th>Firme</th><th class="num">Risque</th><th class="num">Réussite</th><th class="num cache-mobile">Séances (médiane)</th><th class="num cache-mobile">Frais moyens</th><th class="num cache-mobile">Coût d'un compte</th><th class="num">Espérance</th><th class="num cache-mobile">Sautés / plafonnés</th></tr></thead>
      <tbody>${pf.slice().sort((a, b) => b.meilleure.esperance - a.meilleure.esperance).map(f => { const m = f.meilleure; return `<tr><td>${esc(f.nom)}</td><td class="num mono">${pct(m.risque * 100, 2)}</td><td class="num mono">${pct(m.taux)}</td><td class="num mono cache-mobile">${m.seances_med ?? "—"}</td><td class="num mono cache-mobile">${usd(m.cout_moyen)}</td><td class="num mono cache-mobile">${m.cout_par_compte ? usd(m.cout_par_compte) : "—"}</td><td class="num mono ${ton(m.esperance)}">${usd(m.esperance, true)}</td><td class="num mono cache-mobile">${pct(m.sautes)} / ${pct(m.plafonnes)}</td></tr>`; }).join("")}</tbody></table>
      <p class="note pc">Lecture : l'espérance positive ne vient pas d'un talent mais de l'asymétrie du contrat (la firme encaisse les pertes au-delà du plancher, le trader garde ${"80 à 90"} % des gains). Hypothèses : retraits au plus tôt selon les règles de paiement, 63 séances de compte financé, aucun impôt. Ce n'est pas un conseil d'achat.</p>`)}
    ${panneau("04", "Les règles simulées", "lues sur les sites officiels ; Apex et Lucid sont écartés (pages officielles inaccessibles ou prix non publiés)", `<div class="firmes">${D.regles.map(r => `<div class="firme"><h3>${esc(r.nom)} <span class="sourd">${esc(r.plan)}</span></h3>
      <div class="l">Prix<b>${esc(r.prix_affiche)}</b></div>
      <div class="l">Objectif<b>${r.cibles.map(c => usd(c)).join(" puis ")}</b></div>
      <div class="l">Perte maximale<b>${usd(r.perte_max)} · ${DD[r.dd]}${r.dd_blocage != null ? ", bloquée" : ""}</b></div>
      <div class="l">Perte du jour<b>${r.perte_jour ? usd(r.perte_jour) : "aucune"}</b></div>
      <div class="l">Consistance<b>${r.consistance ? "meilleur jour ≤ " + pct(r.consistance * 100, 0) : "aucune"}</b></div>
      <div class="l">Jours minimum<b>${r.jours_min || "aucun"}</b></div>
      <div class="l">Contrats max<b>${r.contrats_max ? r.contrats_max + " minis" : "non publié"}</b></div>
      <div class="l">Part du trader<b>${pct(r.partage * 100, 0)}</b></div>
      <p class="src">Lu le ${esc(r.verifie_le)} · ${r.sources.map(u => u.startsWith("http") ? `<a href="${esc(u.split(" ")[0])}" rel="noopener">${esc(u.replace(/^https?:\/\//, "").split("/")[0])}</a>` : esc(u)).join(" · ")}</p>
      ${r.notes ? `<p class="src">${esc(r.notes)}</p>` : ""}</div>`).join("")}</div>`)}
  </div>`;
}

function bot(p) {
  const b = D.bot, c = b.config;
  const msgs = b.jours.map(j => `<div class="jour">${dateFr(j.date)}</div>${j.messages.length ? j.messages.map(m => `<div class="msg"><span class="ava">PD</span><div><div class="nom">Prop Desk Bot<span>#trades</span></div><div class="txt">${esc(m)}</div></div></div>`).join("") : `<div class="msg"><span class="ava">PD</span><div><div class="txt sourd">Aucun signal.</div></div></div>`}`).join("");
  p.innerHTML = `<h1 class="titre-page">Le bot</h1>
  <p class="chapo">Il lit une barre par minute, demande le signal à la stratégie, calcule le nombre de contrats avec les règles de la firme, envoie l'ordre avec son stop et sa cible, et prévient sur Discord. Le bot ci-dessous trade à pile ou face, exprès : il montre la mécanique, pas un gain.</p>
  <div class="grille">
    ${panneau("01", "Ce que Discord a reçu", `rejeu des ${b.jours.length} dernières séances · ${esc(c.firme)} · risque ${pct(c.risque * 100, 2)} · gain du challenge ${usd(b.gain, true)}`, `<div class="pc"><div class="discord">${msgs}</div></div>`, "l7")}
    ${panneau("02", "Garde-fous", "vérifiés avant chaque barre, dans cet ordre", `<div class="pc"><ol class="garde">
      <li><span><b>Bouton d'arrêt.</b> Ordres annulés, position soldée, message Discord, bot arrêté. Il ne repart pas seul.</span></li>
      <li><span><b>Règle de la firme enfreinte.</b> Le bot tient le compte avec le même moteur que le simulateur : flottant compris.</span></li>
      <li><span><b>Objectif atteint.</b> Plus aucun trade : on ne risque pas un challenge gagné.</span></li>
      <li><span><b>Journée coupée.</b> Après 50 % de la perte maximale du jour, ou après un jour assez gros pour casser la règle de consistance.</span></li>
      <li><span><b>Compte au bord du plancher.</b> Si l'on ne peut plus risquer la moitié de la mise normale, le bot s'arrête au lieu de rétrécir sans fin.</span></li>
      <li><span><b>Pas de réel sans validation.</b> Un bot dont la stratégie n'a pas passé le coffre ne tourne qu'en papier.</span></li>
    </ol></div>
    <div class="arret"><span class="rond" aria-hidden="true">STOP</span><p>Le bouton d'arrêt : <code>python -m desk stop</code> (ou Ctrl+C). C'est l'étape la plus importante de la vidéo, et la seule qui protège le compte quand tout le reste a raté.</p></div>`, "l5")}
    ${panneau("03", "Lancer le bot", "", `<div class="pc"><pre class="bloc-code"><span class="c"># rejouer les 5 dernières séances, en papier</span>
python -m desk bot --jours 5

<span class="c"># en direct, en papier (flux Yahoo retardé)</span>
python -m desk bot --direct

<span class="c"># en réel : seulement une stratégie validée par l'agence</span>
python -m desk bot --config bots/&lt;idée&gt;/bot.toml --reel tradovate

<span class="c"># le bouton d'arrêt</span>
python -m desk stop</pre>
    <p class="note">Les branchements Tradovate (Topstep, Tradeify) et MT5 (FTMO) suivent la documentation officielle mais n'ont pas été testés avec un vrai compte. En réel, le papier tourne en parallèle et tient le compte des règles.</p></div>`)}
  </div>`;
}

function methode(p) {
  const f = D.frais;
  const pts = f.map(x => [x.an, x.frais_R]);
  const s = D.seuils;
  p.innerHTML = `<h1 class="titre-page">Méthode et limites</h1>
  <p class="chapo">Les seuils sont écrits dans le code avant les tests (desk/validation.py). Ni un agent, ni le directeur, ni moi ne pouvons les changer après coup.</p>
  <div class="grille">
    ${panneau("01", "Ce qu'une idée doit passer", "", `<div class="pc texte">
      <p><b>Construction, ${D.donnees.construction[0].slice(0, 4)}-${D.donnees.construction[1].slice(0, 4)}.</b> Au moins ${s.n_min} trades. Battre le pile ou face (mêmes trades, sens tiré au hasard, 4 000 tirages) avec p &lt; ${nb(s.seuil, 2)} divisé par le nombre de combinaisons essayées. Gagner avant frais.</p>
      <p><b>Coffre, ${D.donnees.coffre[0].slice(0, 4)} → ${D.donnees.coffre[1].slice(0, 4)}.</b> Ouvert une fois par idée, et seulement après la construction. Gain par trade positif avec ${nb(s.cout)} points de frais, et encore avec ${nb(2 * s.cout)}. Battre le pile ou face avec p &lt; ${nb(s.seuil, 2)} divisé par le nombre d'ouvertures du coffre depuis le début. Au moins ${s.annees_positives} années positives.</p>
      <p><b>Pourquoi le pile ou face ne dépend pas des frais.</b> Chaque tirage paie les mêmes frais que la stratégie : seul le sens change. C'est le bon juge sur 2010-2019, où les frais écrasent tout.</p>
      <p><b>Le bot = le backtest.</b> Un test rejoue 30 séances avec le bot en papier et vérifie que chaque trade donne exactement le même résultat que le backtest. Un autre vérifie qu'aucune stratégie ne lit une barre qu'elle n'aurait pas encore vue en direct.</p>
    </div>`, "l7")}
    ${panneau("02", "Le piège des frais", "2 points de frais, exprimés en R sur un stop de 0,15 × ATR, année par année", `<div class="pc">${graphe([{ nom: "frais en R", couleur: "var(--ambre)", points: pts }], { h: 230, fmtY: v => nb(v, 2) + " R", xs: f.filter(x => x.an % 2 === 0).map(x => [x.an, String(x.an)]) })}</div>`, "l5")}
    ${panneau("03", "Limites, dites franchement", "", `<div class="pc texte">
      <p>Les données gratuites (HistData, indice Nasdaq 100 en CFD) ne sont pas celles d'un contrat à terme : écart achat/vente et glissement sont des hypothèses (${nb(s.cout)} points, testées à ${nb(2 * s.cout)}).</p>
      <p>Les retraits du compte financé sont modélisés d'après les règles publiées (cycles, plafonds, part du trader) sur 63 séances ; les firmes changent leurs règles souvent : chaque fichier de règles porte sa date de lecture et ses sources.</p>
      <p>Apex et Lucid ne sont pas simulés : pages officielles inaccessibles ou prix non publiés. Plutôt rien qu'un chiffre inventé.</p>
      <p>Les branchements MT5 et Tradovate n'ont pas été testés avec un vrai compte. Rien ici n'est un conseil d'investissement.</p>
    </div>`)}
  </div>`;
}

const VUES = { comprendre, agence, challenges, bot, methode };

function afficher() {
  const id = (location.hash.slice(1) || "comprendre");
  const vue = VUES[id] || comprendre;
  document.querySelectorAll(".onglets a").forEach(a => a.setAttribute("aria-current", a.getAttribute("href") === "#" + id ? "page" : "false"));
  vue($("#page"));
  window.scrollTo(0, 0);
}

$("#fiche .fermer").addEventListener("click", () => $("#fiche").close());
$("#fiche").addEventListener("click", e => { if (e.target === e.currentTarget) e.currentTarget.close(); });

fetch("data/desk.json").then(r => r.json()).then(d => {
  D = d;
  bandeau();
  afficher();
  addEventListener("hashchange", afficher);
}).catch(() => { $("#page").innerHTML = `<p class="vide">Données introuvables : lancez <code>python -m desk site</code>.</p>`; });
