import { Scene } from "./scene.js";
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const nb = (v, d = 0) => v.toLocaleString("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d });
const R = (v, d = 3) => (v < 0 ? "−" : "+") + nb(Math.abs(v), d);
const fam = e => D.familles.find(f => f.id === e.exp).nom;
const calme = matchMedia("(prefers-reduced-motion: reduce)").matches;
const glisse = () => (calme ? "auto" : "smooth");
const ORDRE = ["candidate", "testee", "rejetee_avant_experience", "exclue"];
const NIV = ["Jamais regardé", "Corrélé à un marché déjà regardé", "Chargé ou mesuré, sans sens", "A servi de variable", "Déjà utilisé pour juger des règles"];
const AMBRE = [1, .64, .18], BLEU = [.34, .44, .98];
// Chaque section du site commande la scène : forme, couleurs, cadrage (o : décalage, e : échelle ; m : mobile).
const SC = {
  labo: { k: "labo", f: 0, c: [AMBRE, BLEU], o: [0, .24], e: .84, m: { o: [0, .3], e: .8 } },
  fil: { k: "labo", f: 0, c: [AMBRE, BLEU], o: [.3, 0], e: 1.3, m: { o: [0, .3], e: 1.05 } },
  avant: { k: "essais", f: 1, c: [AMBRE, BLEU], fr: 0, o: [.31, -.06], e: .64, m: { o: [0, .3], e: .8 } },
  apres: { k: "essais", f: 1, c: [AMBRE, BLEU], fr: 1, o: [.31, -.06], e: .64, m: { o: [0, .3], e: .8 } },
  equipe: { k: "agents", f: 7, c: [[.9, .9, .95], [.5, .5, .6]], o: [.34, .02], e: .74, m: { o: [0, .38], e: .56 } },
  chemin: { k: "parcours", f: 6, c: [AMBRE, [.34, .24, .7]], o: [0, .12], e: 1, m: { o: [0, .22], e: .9 } },
  essais: { k: "essais", f: 1, c: [AMBRE, BLEU], fr: 1, o: [-.27, -.2], e: .66, m: { o: [0, 0], e: .95 } },
  marches: { k: "marches", f: 2, c: [[.24, .95, .55], [.45, .50, .62]], o: [-.27, -.16], e: .66, m: { o: [0, -.1], e: 1 } },
  idees: { k: "idees", f: 4, c: [AMBRE, BLEU], o: [-.27, -.18], e: .68, m: { o: [0, 0], e: .9 } },
  agents: { k: "agents", f: 7, c: [[.9, .9, .95], [.5, .5, .6]], o: [-.26, -.18], e: .7, m: { o: [0, .1], e: .64 } },
  methode: { k: "methode", f: 3, c: [AMBRE, BLEU], o: [-.27, -.16], e: .7, m: { o: [0, -.08], e: .95 } },
  prop: { k: "prop", f: 5, c: [[.24, .95, .55], [.42, .46, .52]], o: [-.27, -.2], e: .68, m: { o: [0, -.06], e: 1 } },
  parcours: { k: "parcours", f: 6, c: [AMBRE, [.34, .24, .7]], o: [-.24, -.14], e: .7, m: { o: [0, 0], e: 1 } },
};
const DEF = {
  R: ["R", "Le risque pris sur un trade. Gagner 1 R, c'est gagner autant que ce qu'on acceptait de perdre."],
  registre: ["Registre", "Un journal où chaque ligne contient l'empreinte de la précédente. Modifier une ancienne ligne se voit tout de suite."],
  figee: ["Règle figée", "La règle complète est écrite et datée avant d'ouvrir les données. On ne peut plus l'arranger après avoir vu le résultat."],
  effet: ["Effet réel", "Un gain trop régulier pour que le hasard suffise à l'expliquer, même en comptant tous les autres essais tentés."],
  frais: ["Frais", "Ce que coûte chaque trade : l'écart entre prix d'achat et de vente, et la commission."],
  prop: ["Prop firm", "Une société qui prête un compte à un trader après une évaluation payante, avec une perte maximale à respecter."],
  forward: ["Forward", "Faire tourner la règle en direct sur un compte de démonstration, sans argent réel, pour vérifier qu'elle tient."],
  contamination: ["Période contaminée", "Des données déjà regardées. Une idée testée dessus paraît meilleure qu'elle n'est, car on a déjà vu la réponse."],
  futures: ["Futures", "Des contrats négociés en Bourse. Les données du labo viennent de CFD, un produit proche mais pas identique."],
};
const def = (k, t) => `<button type="button" class="def" data-def="${k}">${t}</button>`;
const COUL = ["#ffffff", "#c7cce0", "#2edbf2", "#ffa82e", "#9e6bff", "#ff4d9c"], AVIS = { non: "Refusé", reserve: "Accepté sous réserve", attente: "En attente de Gabin" };
const STATUT = { candidate: "En cours, privée", testee: "Testée, rejetée", rejetee_avant_experience: "Rejetée avant test", exclue: "Hors cadre" };
const usd = v => nb(v) + " $", dateFr = j => new Date(j + "T12:00").toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" }), jourFr = j => new Date(j + "T12:00").toLocaleDateString("fr-FR", { day: "numeric", month: "long" });
let hov = null, compte = 0, risque = 1, pas = 0, epingle = null, tri = ["net", -1], filtre = "tous", frais = true;
let D, S, V, scn = "", sel = 0, vedette = 0, auto = !calme, survol = false, temps = 0, frappe = false, tete = .02, ordre = [], rang = 0, reperes = [], pics = [], page = "", zones = [];

const bloc = (n, titre, droite, corps, k = 0) => `<section class="bloc d${n}" style="--k:${k}"><h2>${titre}${droite ? `<small>${droite}</small>` : ""}</h2>${corps}</section>`;
const segs = n => `<div class="segs" style="--n:${D.essais.length}">${Array.from({ length: D.essais.length }, (_, k) => `<i class="${k < n ? "p" : ""}" style="--k:${k}"></i>`).join("")}</div>`;
const B = {
  essais() {
    const m = Math.max(...D.essais.map(e => -e.net));
    const p1 = V.P; return `<div class="rang">${bloc(5, "Où les essais s'arrêtent", "un trait = un essai", `<div class="entonnoir"><div><em>Règle figée</em>${segs(V.N)}<b>${V.N}</b></div><div><em>Effet réel</em>${segs(p1)}<b>${p1}</b></div><div><em>Après frais</em>${segs(0)}<b>0</b></div><div><em>Prop firm</em>${segs(0)}<b>0</b></div></div>`)}
      ${bloc(7, `${D.familles.length} familles d'idées testées`, "2010 à 2019", `<ul class="lignes">${D.familles.map(f => `<li><div><b>${f.nom}</b><br><small>${f.n} essais sur ${f.marches}</small></div><span>${f.verdict}</span></li>`).join("")}</ul>`, 1)}</div><div class="rang">
      ${bloc(7, `Les ${D.essais.length} essais`, "résultat après frais, en R par date", D.familles.map(f => `<div class="fam"><p><b>${f.nom}</b><span>${f.verdict}</span></p><div class="cases">${D.essais.map((e, i) => {
        if (e.exp !== f.id) return ""; const p = Math.round(100 * Math.min(1, Math.max(0, 1 + e.net / m)) ** 1.2);
        return `<button class="case ${p < 52 ? "sombre" : ""} ${e.porte === 2 ? "reel" : ""}" data-i="${i}" aria-pressed="false" aria-label="${e.nom} : ${R(e.net)} R après frais" style="--p:${p}%">${R(e.net, 2)}</button>`;
      }).join("")}</div></div>`).join("") + `<p class="cle">Plus la case est vive, moins l'essai perd. Trait blanc : effet réel avant frais. R = le risque pris sur un trade.</p>`)}
      ${bloc(5, "Comparer deux essais", "", `<div id="compare"></div>`, 1)}</div>
      <div class="rang">${bloc(12, "Tous les résultats", "", `<div class="outils"><div class="deroule"><button class="second" id="filtrer" aria-haspopup="true" aria-expanded="false"><span id="filtre-nom"></span><svg class="fl" viewBox="0 0 16 16" aria-hidden="true"><path d="m4.5 6.5 3.5 3.5 3.5-3.5"/></svg></button><div class="volet" role="menu">${FILTRES().map(([k, t], n) => `<button role="menuitemradio" data-filtre="${k}" style="--k:${n}">${t}</button>`).join("")}</div></div><span id="compte-l"></span><button class="lien-b" id="csv">Télécharger en CSV</button></div><div class="defile" id="cahier"></div><p class="cle">Clique une ligne pour ouvrir l'essai dans la scène. « p » mesure la part de chance : plus il est petit, moins le hasard explique le résultat.</p>`)}</div>`;
  },
  marches() {
    let k = 0; const st = { "phénomène réel, stratégie rejetée": ["tue", "réel, tué"], "stratégie rejetée": ["rej", "rejetée"], "phénomène non détecté": ["rej", "non détecté"], "archivée": ["tem", "archivée"] };
    const F = [["orb", "Cassure de l'ouverture"], ["cassure_boite", "Cassure de 10:00"], ["periodicite", "Périodicité"], ["nuit", "Dérive de nuit"], ["retour", "Retour après excès"], ["momentum", "Momentum de fin de séance"], ["cycle_fomc", "Cycle FOMC"]], M = ["NQ", "ES", "GC", "6E"];
    return `<div class="rang">${bloc(12, "Ce qui a déjà été regardé", "par marché et par année", `<div class="carte">${Object.entries(D.contamination).map(([m, l]) => `<b>${m}</b>${l.map((n, x) => `<i class="n${n}" title="${m} ${D.ans[x]} : ${NIV[n].toLowerCase()}" style="--k:${k++}"></i>`).join("")}`).join("")}<b></b>${D.ans.map(a => `<span>${String(a).slice(2)}</span>`).join("")}</div>
      <p class="cle">Une période déjà utilisée doit être déclarée avant tout nouvel essai. Aucune donnée futures n'est encore dans le laboratoire : cette carte dit ce qui resterait propre.</p>`)}</div>
    <div class="rang">${bloc(8, "Quelle idée sur quel marché", "statut au registre", `<div class="defile"><table><tr><th>Idée</th>${M.map(m => `<th>${m}</th>`).join("")}</tr>${F.map(([c, n]) => `<tr><td>${n}</td>${M.map(m => { const v = D.etat_familles[`${c} × ${m}`]; const [cl, t] = !v ? ["non", "non testée"] : st[v] || ["tem", "contrôle"]; return `<td><i class="pt ${cl}"></i>${t}</td>`; }).join("")}</tr>`).join("")}</table></div>`)}
      ${bloc(4, "Ce que ça implique", "", `<ul class="lignes"><li><div><b>NQ, ES, GC, 6E</b><br>Plus aucune période indépendante. Un résultat y reste une piste, pas une preuve.</div></li><li><div><b>RTY, YM</b><br>Jamais ouverts, mais ils bougent avec NQ et ES.</div></li><li><div><b>CL, ZN</b><br>Les années 2010 sont les plus propres.</div></li></ul>`, 1)}</div>`;
  },
  agents() {
    const A = D.agents, dr = v => `<td class="num"><span class="${["sans", "oui", "avec"][v]}" role="img" aria-label="${["non", "oui", "avec accord"][v]}"></span></td>`;
    return `<div class="rang">${bloc(12, "Ce que l'audit a trouvé dans le juge final", "mission 9.4-B, 22 décembre", `<div class="defile"><table><tr><th>Défaut</th><th>Gravité</th><th>Ce qui n'allait pas</th><th>Ce qui a changé</th><th>État</th></tr>${A.defauts.map(([n, g, a, b, e]) => `<tr><td>${n}</td><td><span class="puce ${g === "Bloquant" ? "grave" : "moyen"}">${g}</span></td><td style="font-family:var(--sans);min-width:240px">${a}</td><td style="font-family:var(--sans);min-width:240px">${b}</td><td><span class="puce ${e}">${e}</span></td></tr>`).join("")}</table></div>`)}</div>
    <div class="rang">${bloc(7, "Qui a le droit de faire quoi", "règles du dépôt et de la mission", `<div class="defile"><table><tr><th></th>${["Gabin", "Coord.", "Engin.", "Quant", "Valid.", "Code"].map(t => `<th class="num">${t}</th>`).join("")}</tr>${A.droits.map(([t, ...v]) => `<tr><td>${t}</td>${v.map(dr).join("")}</tr>`).join("")}</table></div><p class="cle">Rond vide : seulement avec l'accord de Gabin. Aucun agent ne peut déclarer une stratégie gagnante.</p>`)}
      ${bloc(5, "La limite de ce système", "écrite dans chaque audit", `<ul class="lignes"><li><div><b>Agents distincts, pas indépendants</b><br>Même modèle, même machine, même coordinateur. Leurs angles morts sont sans doute communs.</div></li><li><div><b>Ce qui aide vraiment</b><br>Des critères d'échec scellés d'avance, des calculs refaits et des attaques rejouables sur le code.</div></li><li><div><b>Ceci est un rejeu</b><br>Les agents ne tournent pas en direct. L'ordre et les heures viennent de leurs documents.</div></li></ul>`, 1)}</div>`;
  },
  idees() {
    const ordre = ["candidate", "testee", "rejetee_avant_experience", "exclue"], L = [...D.idees].sort((a, b) => ordre.indexOf(a.statut) - ordre.indexOf(b.statut));
    const src = (l, t) => l.length ? `<div><h3>${t}</h3><ul>${l.map(k => { const x = D.sources[k]; return `<li><a href="https://doi.org/${x.doi}" target="_blank" rel="noopener">${x.titre}</a><br><span class="mono" style="font-size:12.5px;color:var(--gris)">${x.auteurs.split(",")[0]}${x.auteurs.includes(",") ? " et al." : ""}, ${x.annee} · ${x.revue}</span></li>`; }).join("")}</ul></div>` : "";
    const P = D.idees.filter(i => i.attendu > 0 && i.detectable), mx = Math.max(...P.map(i => i.detectable));
    return `<div class="rang">${bloc(12, `Les ${D.idees.length} hypothèses`, `${Object.keys(D.sources).length} sources vérifiées par DOI`, `<div class="liste-idees">${L.map(i => i.statut === "candidate" ? `<div class="idee cachee" id="${i.id}"><span class="rond candidate"></span><b>${i.titre}</b><span>Son contenu reste privé tant qu'elle n'est pas jugée</span></div>` : `<details class="idee" id="${i.id}"><summary><span class="rond ${i.statut}"></span><b>${i.titre}</b><span>${STATUT[i.statut]}</span><span class="det">${new Set([...i.sources, ...i.contraires]).size} source${new Set([...i.sources, ...i.contraires]).size > 1 ? "s" : ""}${i.contraires.length ? `, ${i.contraires.length} contre` : ""}</span><span class="plus" aria-hidden="true">+</span></summary>
      <div class="fond"><div><h3>Pourquoi ça marcherait</h3><p>${i.mecanisme}</p></div>${i.contre.length > 2 ? `<div><h3>Pourquoi ça ne marcherait pas</h3><p>${i.contre}</p></div>` : ""}${src(i.sources, "Sources")}${src(i.contraires, "Sources contraires")}</div></details>`).join("")}</div>`)}</div>
    <div class="rang">${bloc(7, "L'effet espéré est-il mesurable ?", "en R par date", `<div class="duo">${P.map(i => `<div><p>${i.titre}<span>${nb(i.attendu, 2)} espéré · ${nb(i.detectable, 2)} visible</span></p><div class="piste" style="--w:${i.attendu / mx * 98}"><i></i><u style="left:${i.detectable / mx * 98}%"></u></div></div>`).join("")}</div>`)}
      ${bloc(5, "Comment lire", "", `<p style="color:#b4b7c0">La barre est l'effet qu'on peut raisonnablement espérer, estimé avant le test. Le trait blanc est le plus petit effet que nos données permettent de voir.</p><p class="cle">Quand la barre n'atteint pas le trait, tester ne servirait à rien : même un effet réel passerait inaperçu. Sur les ${P.length} idées affichées ici, ${P.filter(i => i.attendu < i.detectable).length} étaient dans ce cas.</p>`, 1)}</div>`;
  },
  prop() {
    return `<div class="rang">${bloc(12, "Ce que ça veut dire", "", `<ul class="trio"><li><div><b>Le retrait médian est de 0 $</b><br>Dans les 16 cas, le trader typique ne touche rien.</div></li><li><div><b>Changer la mise ne crée pas d'avantage</b><br>La réussite va de 1 à 12 % selon le réglage, jamais plus.</div></li><li><div><b>D'où l'ordre des portes</b><br>On ne règle la prop firm qu'après avoir trouvé un avantage réel.</div></li></ul>`, 1)}</div>
    <div class="rang">${bloc(7, "Les règles LucidFlex", "relevées le 2 décembre 2026", `<div class="defile"><table><tr><th>Compte</th><th>Objectif</th><th>Perte maximale</th><th>Contrats</th><th>Meilleur jour</th></tr>${D.comptes.map(c => `<tr><td>${c.taille}K</td><td>${usd(c.cible)}</td><td>${usd(c.perte)}</td><td>${c.minis} minis</td><td>≤ ${nb(c.consistance * 100)} % du gain</td></tr>`).join("")}</table></div><p class="cle">La perte maximale suit le plus haut solde de clôture, puis se fige.</p>`)}
      ${bloc(5, "Trois inconnues", "verrouillent le simulateur", `<ol class="choix"><li><div><b>Le prix de l'évaluation</b><span>Non affiché sur les pages consultées.</span></div></li><li><div><b>Le déclenchement de la perte</b><span>En pleine séance, ou seulement à la clôture ?</span></div></li><li><div><b>Le compte visé</b><span>Programme et taille restent à choisir.</span></div></li></ol>`, 1)}</div>`;
  },
  parcours() {
    const t = D.taille;
    return `<div class="gros-chiffres rang"><div><b>${nb(t.commits)}</b><span>modifications enregistrées</span></div><div><b>${nb(t.lignes)}</b><span>lignes de Python, tests compris</span></div><div><b>${nb(D.tests.at(-1)[1])}</b><span>tests automatiques</span></div><div><b>${nb(t.audits)}</b><span>documents d'audit</span></div></div>
    <div class="rang">${bloc(7, "Ce qui a été fait", `${jourFr(D.debut)} au ${jourFr(D.maj)}`, `<ol class="frise">${D.etapes.map(([d, a, b]) => `<li><time>${d}</time><i></i><div><b>${a}</b>${b}</div></li>`).join("")}</ol>`)}
      ${bloc(5, "Ce qui reste avant le réel", "dans cet ordre", `<ol class="frise suite">${D.suite.map(([a, b, c]) => `<li class="${c}"><i></i><div><b>${a}</b>${b}</div></li>`).join("")}</ol>`, 1)}</div>`;
  },
  methode() {
    const j = D.juge, cent = v => `<div class="cent">${Array.from({ length: 100 }, (_, k) => `<i class="${k < Math.round(v * 100) ? "p" : ""}"></i>`).join("")}</div>`, mx = Math.max(...D.tests.map(t => t[1]));
    return `<div class="rang valid">
      <section class="bloc d4"><b>Le phénomène existe-t-il ?</b><span>L'effet est mesuré avant frais, puis corrigé du nombre d'essais tentés.</span><p class="res">${D.essais.filter(e => e.porte === 2).length} essais sur ${D.essais.length}</p></section>
      <section class="bloc d4" style="--k:1"><b>Reste-t-il quelque chose après les frais ?</b><span>Au moins 0,08 R avec des frais majorés de moitié, et deux années positives sur trois.</span><p class="res">0 essai sur ${D.essais.length}</p></section>
      <section class="bloc d4" style="--k:2"><b>Est-ce jouable dans une prop firm ?</b><span>Perte maximale, contrats, retraits. Calculé seulement si les deux premières portes sont passées.</span><p class="res">Jamais atteint</p></section></div>
    <div class="rang">
      ${bloc(5, "Le juge se trompe-t-il ?", `${j.familles} familles au hasard`, `<div class="duel"><div class="bon"><p>Avec le juge du labo <b>${nb(j.juge * 100)} %</b></p>${cent(j.juge)}</div><div><p>Sans correction <b>${nb(j.naif * 100)} %</b></p>${cent(j.naif)}</div></div><p class="cle">Part des stratégies tirées au hasard qui auraient été retenues à tort.</p>`)}
      ${bloc(7, "Tests automatiques du logiciel", "décembre 2026", `<div class="monte">${D.tests.map(([d, v], k) => `<div><b>${nb(v)}</b><i style="--h:${(v / mx * 74).toFixed(1)};--k:${k}"></i>${d}</div>`).join("")}</div>`, 1)}
    </div><div class="rang">
      ${bloc(6, "Derniers lots", "vérifiés par un agent distinct", `<ul class="lots">${D.lots.map(([d, n, t]) => `<li><span>${d}</span><b>${n}</b><div>${t}</div></li>`).join("")}</ul>`)}
      ${bloc(6, "Registre", `${D.registre.length} lignes chaînées`, `<div class="defile"><table><tr><th>Ligne</th><th>Essai</th><th>Verdict</th><th>Empreinte</th></tr>${D.registre.map(r => `<tr data-r="${r.n}"><td class="mono">${r.n}</td><td>${r.id}</td><td>${r.type === "prereg" ? "règle figée" : r.verdict || ""}</td><td>${r.sha.slice(0, 7)}</td></tr>`).join("")}</table></div>`, 1)}</div>`;
  },
};
function detail() {
  $$(".case").forEach(c => c.setAttribute("aria-pressed", +c.dataset.i === sel)); $$("#cahier tr[data-i]").forEach(t => t.classList.toggle("sel", +t.dataset.i === sel)); compare();
  const el = $("#detail"); if (!el) return; const e = D.essais[sel], a = Object.entries(e.annees), m = Math.max(...a.map(x => Math.abs(x[1])), .05);
  const X = v => ((Math.max(-.65, Math.min(.35, v)) + .65) * 100).toFixed(1);
  el.innerHTML = `<small class="sur">${e.id}, ${fam(e)}</small><h3>${e.nom[0].toUpperCase() + e.nom.slice(1)}</h3><p>${e.regle}.</p>
    <div class="trois"><div><span>Avant frais</span><b>${R(e.brut)}</b></div><div><span>Après frais</span><b>${R(e.net)}</b></div><div><span>Frais × 1,5</span><b>${R(e.stress)}</b></div></div>
    <h2>Marge d'erreur<small>le trait gris est à zéro</small></h2><div class="icbar"><u style="left:${X(0)}%"></u><i style="left:${X(e.ic[0])}%;width:${X(e.ic[1]) - X(e.ic[0])}%"></i><b style="left:${X(e.net)}%"></b></div>
    <h2>Année par année<small>après frais</small></h2><div class="anneesbar">${a.map(([y, v]) => { const h = Math.abs(v) / m * 42; return `<div title="${y} : ${R(v)} R"><i class="${v < 0 ? "neg" : ""}" style="top:${v < 0 ? 44 : 44 - h}%;height:${h}%"></i><span>${y.slice(2)}</span></div>`; }).join("")}</div>
    <p class="arret-txt" style="margin-top:16px">${e.cause}</p>
    <dl class="releve"><div><dt>Trades</dt><dd>${nb(e.trades)}</dd></div><div><dt>Dates distinctes</dt><dd>${nb(e.dates)}</dd></div>${e.p_brut == null ? "" : `<div><dt>p corrigé, avant frais</dt><dd>${nb(e.p_brut, 3)}</dd></div>`}${e.p_net == null ? "" : `<div><dt>p corrigé, après frais</dt><dd>${nb(e.p_net, 3)}</dd></div>`}</dl>`;
}
const sec = (t, d, c) => `<section><h2>${t}${d ? `<small>${d}</small>` : ""}</h2>${c}</section>`;
const releve = l => `<dl class="releve">${l.map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`).join("")}</dl>`;
/* ---------- Pages ---------- */
const FL = `<svg class="fl" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8h9M8.5 4.5 12 8l-3.5 3.5"/></svg>`;
const vers = (h, t) => `<a class="vers" href="${h}">${t}${FL}</a>`;
const zone = (scene, id, tete, panneau, bas = "") => `<section class="zone" data-scene="${scene}" id="z-${id}"><div class="zone-tete">${tete}</div><div class="zone-vide" aria-hidden="true"></div><aside class="panneau">${panneau}</aside><div class="zone-bas">${bas}</div></section>`;
const plein = c => `<div class="plein-fond">${c}</div>`;
const sous = l => `<nav class="sous" aria-label="Dans cette page">${l.map(([h, t]) => `<a href="#${h}" data-sous="${h.split("/")[1]}">${t}</a>`).join("")}<i class="pastille-g" aria-hidden="true"></i></nav>`;
const legende = l => `<ul class="legende">${l.map(([c, t]) => `<li><i style="background:${c}"></i>${t}</li>`).join("")}</ul>`;
const lecteur = () => `<div class="lecteur"><button class="icone" id="precedent" aria-label="Étape précédente"><svg viewBox="0 0 20 20"><path d="m12 5-5 5 5 5"/></svg></button><button class="icone" id="auto"></button><button class="icone" id="suivant" aria-label="Étape suivante"><svg viewBox="0 0 20 20"><path d="m8 5 5 5-5 5"/></svg></button><input type="range" id="temps" min="0" max="${D.agents.rejeu.length - 1}" value="${pas}" aria-label="Étape du rejeu"></div>`;
const suite = () => `<ol class="frise suite">${D.suite.map(([a, b, c]) => `<li class="${c}"><i></i><div><b>${a}</b>${b}</div></li>`).join("")}</ol>`;
const SITE = {
  accueil() {
    const e = D.essais[vedette], P = [
      ["La règle est écrite d'abord", `Prenons un vrai essai, le ${e.id}. Sa règle : ${e.regle[0].toLowerCase() + e.regle.slice(1)}. Cette ${def("figee", "règle est figée")} avant d'ouvrir les données, puis inscrite au ${def("registre", "registre")}. Impossible de l'arranger après coup.`, ""],
      ["L'effet existe-t-il ?", `Sans compter les frais, elle gagne. C'est un ${def("effet", "effet réel")} : trop régulier pour que la chance suffise. ${V.P} essais sur ${V.N} arrivent jusqu'ici.`, `<b>${R(e.brut)}</b> ${def("R", "R")} par date, avant frais`],
      ["Et après les frais ?", `Chaque trade paie des ${def("frais", "frais")}. Une fois déduits, le gain disparaît et la règle perd de l'argent.`, `<b class="neg">${R(e.net)}</b> ${def("R", "R")} par date, après frais`],
      ["Rejeté, et publié quand même", `Il fallait garder au moins 0,08 R. L'essai s'arrête là, mais il reste compté. Les portes suivantes, la ${def("prop", "prop firm")} puis le ${def("forward", "forward")}, n'ont encore jamais été atteintes.`, ""]];
    return `<section class="hero" data-scene="labo"><div class="hero-bas"><h1>On teste des idées de trading. On&nbsp;publie aussi celles qui échouent.</h1><div><p>Prop Desk est un laboratoire de recherche. Chaque idée devient une règle précise, testée sur dix ans de prix, puis jugée par du code. À ce jour, aucune n'a survécu.</p><div class="actions"><a class="principal" href="#accueil/fil"><span>Suivre un essai</span></a>${vers("#resultats", `Voir les ${V.N} résultats`)}</div></div></div></section>
    <section class="recit" data-scene="fil" id="z-fil">${P.map(([t, p, c], k) => `<div class="pas"><div class="texte"><span class="porte">Porte ${k + 1} sur 4</span><h2>${t}</h2><p>${p}</p>${c ? `<p class="mesure">${c}</p>` : ""}</div></div>`).join("").replace("Porte 4 sur 4", "Verdict").replace("Porte 1 sur 4", "Départ").replace("Porte 2 sur 4", "Première porte").replace("Porte 3 sur 4", "Deuxième porte")}</section>
    <section class="recit"><div class="pas" data-scene="avant"><div class="texte"><h2>Les ${V.N} essais, avant les frais</h2><p>Chaque colonne est un essai. Vers le haut, il gagne ; vers le bas, il perd. Vu comme ça, ${V.HAUT} d'entre eux ont l'air de fonctionner.</p></div></div>
      <div class="pas" data-scene="apres"><div class="texte"><h2>Les mêmes, après les frais</h2><p>${V.Z} sur ${V.N} passent sous zéro. Aucun n'atteint la ligne des 0,08 R qu'on exige.</p><dl class="bilan"><div><dt>essais comptés</dt><dd data-v="${V.N}">${V.N}</dd></div><div><dt>effets réels avant frais</dt><dd data-v="${V.P}">${V.P}</dd></div><div><dt>stratégie validée</dt><dd>0</dd></div></dl>${vers("#resultats", "Ouvrir les résultats détaillés")}</div></div></section>
    <section class="recit"><div class="pas" data-scene="equipe"><div class="texte"><h2>Des agents IA qui se contrôlent</h2><p>Un agent construit, un autre cherche, un troisième essaie de casser leur travail. Leur dernier audit a refusé le code du juge, puis l'a accepté sous réserve une fois corrigé.</p><div class="direct" id="direct"></div>${vers("#agents", "Revoir leur travail étape par étape")}</div></div></section>
    <section class="recit"><div class="pas bas" data-scene="chemin"><div class="texte large"><h2>Où on en est</h2><p>${V.COM} modifications du code depuis le ${jourFr(D.debut)}, jour par jour. L'outil est construit. L'avantage, lui, reste à trouver.</p></div></div></section>
    ${plein(`<section class="qui" id="z-qui"><h2>Qui est derrière</h2><div class="qui-g"><p class="intro">Je m'appelle Gabin Eby Klein. Je suis en première année de gestion à l'iaelyon, à Lyon, et je vise les marchés financiers.</p>
      <dl><div><dt>Ce que je fais</dt><dd>Je choisis la direction, j'autorise chaque expérience et chaque dépense, et je tranche quand les audits se contredisent.</dd></div><div><dt>Ce que fait l'IA</dt><dd>Des agents Claude écrivent le code et les tests, lisent les articles et se relisent entre eux. Ils ne peuvent pas changer un verdict.</dd></div><div><dt>Ce que j'en retiens</dt><dd>Trouver un effet est possible. En trouver un qui paie ses frais est bien plus rare.</dd></div><div><dt>Ce qui reste privé</dt><dd>Les idées en cours, les réglages, et toute règle qui passerait les tests.</dd></div></dl>
      <div class="actions"><a class="second" href="https://www.linkedin.com/in/gabin-eby-klein/" target="_blank" rel="noopener">LinkedIn</a><a class="second" href="https://github.com/gabinebyklein" target="_blank" rel="noopener">GitHub</a></div></div></section>
      <div class="rang">${bloc(5, "Aujourd'hui", dateFr(D.maj), `<ul class="lignes">${D.situation.map(([a, b, c]) => `<li class="${c}"><b>${a}</b><span>${b}</span></li>`).join("")}</ul>`)}${bloc(7, "Ce qui reste avant l'argent réel", "dans cet ordre", suite(), 1)}</div>
      <nav class="portes" aria-label="Pour creuser">${[["resultats", "Résultats", `Les ${V.N} essais un par un, et les marchés déjà regardés`], ["recherche", "Recherche", `${V.I} idées, leurs ${V.S} articles et un calculateur`], ["agents", "Agents", "Qui fait quoi, et ce que l'audit a trouvé"], ["methode", "Méthode", "Le juge, le registre, la prop firm et le chantier"]].map(([h, t, p]) => `<a href="#${h}"><b>${t}</b><span>${p}</span>${FL}</a>`).join("")}</nav>`)}`;
  },
  resultats: () => zone("essais", "essais", `${sous([["resultats/essais", "Essais"], ["resultats/marches", "Marchés"]])}<h1>${V.N} essais, aucun ne survit aux frais</h1><p>Chaque colonne est un essai. Retire les ${def("frais", "frais")} pour voir ce qu'il aurait gagné sans eux, ou clique une colonne pour l'ouvrir. Résultats en ${def("R", "R")} par date.</p>`,
      `<div class="detail" id="detail" aria-live="polite"></div>`, `<button class="inter" id="frais" role="switch" aria-checked="${frais}"><i></i><span>Frais déduits</span></button>${legende([["#cfd9ea", "Sans frais"], ["var(--accent)", "Après frais, positif"], ["#ff7d4e", "Après frais, négatif"]])}`)
    + plein(B.essais()) + zone("marches", "marches", `<h2 class="t1">Presque tout a déjà été regardé</h2><p>Une idée testée sur des données déjà vues ne prouve plus rien : c'est une ${def("contamination", "période contaminée")}. Il ne reste d'années vierges que sur ${V.MV}, soit ${V.V} cases sur ${V.VT}.</p>`,
      sec("Années vierges", "2010 à 2026", `<ul class="file simple marches">${Object.entries(D.contamination).map(([m, l]) => { const n = l.filter(x => !x).length; return `<li><span>${m}</span><span class="fil" style="--w:${n / 17 * 100}"><i></i></span><em>${n} / 17</em></li>`; }).join("")}</ul>`) + `<div id="cellule"><p class="cle">Survole une case pour lire ce qui en a déjà été fait.</p></div>`,
      legende([["#eafff2", "Jamais regardé, en colonnes"], ["#2fa864", "Corrélé à un marché déjà vu"], ["#6d7280", "A servi de variable"], ["#a5321f", "Déjà jugé"]])) + plein(B.marches()),
  recherche: () => zone("idees", "idees", `<h1>${V.I} idées à l'étude, ${V.C}\u00a0encore en cours</h1><p>Chaque idée vient d'articles de recherche, qui tournent autour d'elle. Clique une idée pour lire le pour, le contre et les sources.</p>`,
      sec("Ce test vaut-il le coup ?", "", `<p class="intro">Avant de tester, on vérifie que l'effet espéré serait visible dans nos données.</p><div id="calc">${[["effet", `Effet espéré, en R par date`, .02, .6, .01, .1], ["dates", "Nombre de dates", 100, 2500, 10, 1250], ["sigma", "Dispersion d'une date, en R", .5, 2, .05, 1.25], ["k", "Essais tentés, celui-ci compris", 1, 100, 1, V.N + 1]].map(([i, t, a, b, c, v]) => `<label class="reglage"><span>${t}</span><output id="o-${i}"></output><input type="range" id="c-${i}" min="${a}" max="${b}" step="${c}" value="${v}"></label>`).join("")}</div><div class="verdict-calc" id="puissance"></div><p id="lecture"></p><p class="cle">Calcul simplifié. Le vrai juge du labo est plus exigeant.</p>`),
      legende([["#fff", "En cours, privée"], ["var(--accent)", "Testée, rejetée"], ["var(--rouge)", "Rejetée avant test"], ["#6a707d", "Hors cadre"]])) + plein(B.idees()),
  agents: () => zone("agents", "agents", `<h1>Des agents IA qui cherchent l'erreur des autres</h1><p>Rejeu de leurs deux dernières missions, d'après leurs documents datés. Ce n'est pas du direct.</p>`,
      `<ol class="journal" id="journal">${(() => { let m = ""; return D.agents.rejeu.map((e, k) => `<li>${e.m !== m ? `<h3>Mission ${m = e.m}, ${e.j}</h3>` : ""}<button data-pas="${k}" style="--c:${COUL[e.de]}"><time>${e.h}</time><span><b>${e.t}</b><small>${D.agents.noeuds[e.de][0]} vers ${e.vers}</small><span class="txt">${e.txt}</span>${e.etat ? `<span class="avis ${e.etat}">${AVIS[e.etat]}</span>` : ""}</span></button></li>`).join(""); })()}</ol>`, lecteur())
    + plein(`<div class="rang">${bloc(12, "L'équipe", "", `<ul class="equipe">${D.agents.noeuds.map(([n, v, t], k) => `<li data-agent="${k}" style="--c:${COUL[k]}"><i></i><b>${n}</b><p>${t}</p></li>`).join("")}</ul>`)}</div>` + B.agents()),
  methode: () => zone("methode", "registre", `${sous([["methode/registre", "Juge et registre"], ["methode/prop", "Prop firm"], ["methode/parcours", "Chantier"]])}<h1>Comment ne pas croire à un coup de chance</h1><p>Chaque règle est scellée avant les données, puis du code la juge. Chaque perle est une ligne du ${def("registre", "registre")}, liée à la précédente.</p>`,
      sec("Vérifie toi-même", `${V.R} lignes`, `<p>Chaque ligne cite l'empreinte de la précédente. Si quelqu'un en retire ou en modifie une, la chaîne casse.</p><button class="principal barrable" id="verifier"><span>Vérifier la chaîne</span></button><p id="sceau" class="sceau" aria-live="polite"></p>`) + sec("Le juge se trompe-t-il ?", "", releve([["Fausses découvertes, notre juge", nb(D.juge.juge * 100) + "\u00a0%"], ["Sans correction", nb(D.juge.naif * 100) + "\u00a0%"]]) + `<p class="cle">Mesuré sur ${D.juge.familles} familles de stratégies tirées au hasard.</p>`)) + plein(B.methode())
    + zone("prop", "prop", `<h2 class="t1">Réussir une évaluation par hasard</h2><p id="prop-texte" aria-live="polite"></p>`, (() => { const mx = Math.max(...D.comptes.flatMap(c => c.cas.map(x => x.reussite))); return sec("Compte et risque", "", `<div class="matrice"><span></span>${D.comptes[0].cas.map(x => `<span class="c">${(x.risque * 100).toLocaleString("fr-FR")} %</span>`).join("")}${D.comptes.map((c, a) => `<span>${c.taille}K</span>${c.cas.map((x, b) => { const p = Math.round(6 + 80 * x.reussite / mx); return `<button data-c="${a}" data-q="${b}" class="${p < 48 ? "sombre" : ""}" aria-label="Compte ${c.taille}K, risque ${x.risque * 100} %" style="--p:${p}%">${nb(x.reussite * 100, 0)}</button>`; }).join("")}`).join("")}</div><p class="cle">Réussites sur 100 tentatives, sans aucun avantage. Clique une case pour rejouer la scène.</p>`); })() + `<div id="cas"></div>`,
      legende([["var(--vert)", "Objectif atteint"], ["var(--rouge)", "Perte maximale touchée"]]) + `<p class="cle">Trajets illustrés, proportions simulées.</p>`) + plein(B.prop())
    + zone("parcours", "parcours", `<h2 class="t1">Le chantier, jour par jour</h2><p>Chaque crête est une journée de travail sur le code, du ${jourFr(D.debut)} au ${jourFr(D.maj)}.</p>`, sec("Ce qui attend une décision", "", `<ol class="choix">${D.decisions.map(([a, b]) => `<li><div><b>${a}</b><span>${b}</span></div></li>`).join("")}</ol>`)) + plein(B.parcours()),
};

/* ---------- Outils ---------- */
const COL = [["id", "Essai"], ["nom", "Variante"], ["brut", "Avant frais"], ["net", "Après frais"], ["stress", "Frais × 1,5"], ["p_brut", "p avant frais"], ["trades", "Trades"], ["dates", "Dates"]];
const FILTRES = () => [["tous", "Tous les essais"], ["reel", "Effet réel avant frais"], ["positif", "Encore positifs après frais"], ...D.familles.map(f => [f.id, f.nom])];
function lignes() { return D.essais.map((e, i) => [e, i]).filter(([e]) => filtre === "tous" || (filtre === "reel" ? e.porte === 2 : filtre === "positif" ? e.net >= 0 : e.exp === filtre)).sort(([a], [b]) => { const x = a[tri[0]], y = b[tri[0]]; return (x == null) - (y == null) || (typeof x === "string" ? -x.localeCompare(y, "fr", { numeric: true }) : x - y) * tri[1]; }); }
function cahier() {
  if (!$("#cahier")) return; const L = lignes(); $("#filtre-nom").textContent = FILTRES().find(f => f[0] === filtre)[1]; $("#compte-l").textContent = `${L.length} essai${L.length > 1 ? "s" : ""}`;
  $$("[data-filtre]").forEach(b => b.setAttribute("aria-checked", b.dataset.filtre === filtre));
  $("#cahier").innerHTML = `<table><thead><tr>${COL.map(([k, t]) => `<th class="${k === "id" || k === "nom" ? "" : "num"}" ${tri[0] === k ? `aria-sort="${tri[1] < 0 ? "descending" : "ascending"}"` : ""}><button data-tri="${k}">${t}${tri[0] === k ? (tri[1] < 0 ? " ↓" : " ↑") : ""}</button></th>`).join("")}</tr></thead><tbody>${lignes().map(([e, i]) => `<tr data-i="${i}" class="${i === sel ? "sel" : ""}"><td>${e.id}</td><td>${fam(e)}, ${e.nom}</td>${["brut", "net", "stress"].map(k => `<td class="num ${e[k] < 0 ? "neg" : ""}">${R(e[k])}</td>`).join("")}<td class="num">${e.p_brut == null ? "" : nb(e.p_brut, 3)}</td><td class="num">${nb(e.trades)}</td><td class="num">${nb(e.dates)}</td></tr>`).join("")}</tbody></table>`;
}
function exporte() {
  const t = ["essai;famille;variante;avant_frais_R;apres_frais_R;frais_x1_5_R;ic95_bas;ic95_haut;p_avant_frais;p_apres_frais;trades;dates", ...lignes().map(([e]) => [e.id, fam(e), e.nom, ...[e.brut, e.net, e.stress, ...e.ic, e.p_brut, e.p_net].map(v => v == null ? "" : String(v).replace(".", ",")), e.trades, e.dates].map(v => /[;"]/.test(v) ? `"${String(v).replaceAll('"', '""')}"` : v).join(";"))].join("\n");
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob(["\ufeff" + t], { type: "text/csv" })), download: "prop-desk-essais.csv" }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
function compare() {
  const el = $("#compare"); if (!el) return; const b = D.essais[sel], a = epingle == null ? null : D.essais[epingle];
  const L = [["Avant frais", "brut"], ["Après frais", "net"], ["Frais × 1,5", "stress"]], c = (e, k) => e ? R(e[k]) : "";
  el.innerHTML = `<div class="defile"><table><tr><th></th><th class="num">A</th><th class="num">B</th><th class="num">Écart</th></tr><tr><td>Essai</td><td class="num">${a ? a.id : "à figer"}</td><td class="num">${b.id}</td><td></td></tr>${L.map(([t, k]) => `<tr><td>${t}</td><td class="num">${c(a, k)}</td><td class="num">${c(b, k)}</td><td class="num">${a ? R(b[k] - a[k]) : ""}</td></tr>`).join("")}<tr><td>Dates</td><td class="num">${a ? nb(a.dates) : ""}</td><td class="num">${nb(b.dates)}</td><td></td></tr></table></div>
    <button class="second" id="epingler" aria-pressed="${epingle === sel}" style="margin-top:16px">${epingle === sel ? "Libérer A" : `Figer ${b.id} en A`}</button><p class="cle">Comparer sert à comprendre, pas à choisir le meilleur après coup : les ${D.essais.length} essais restent comptés.</p>`;
}
function etape(n) {
  pas = n; temps = 0; const L = D.agents.rejeu, e = L[n], T = $("#temps"); if (T) { T.value = n; T.style.setProperty("--p", n / (L.length - 1) * 100 + "%"); T.setAttribute("aria-valuetext", `${e.j} ${e.h}, ${e.t}`); }
  if (S && SC[scn]?.k === "agents" && !calme && e.etat === "non") { const p = S.projette(S.agent(e.de)); S.onde([((p[0] / S.w) * 2 - 1) * S.demi[0], 1 - p[1] / S.h * 2, 0]); }
  $$("#journal button").forEach((b, k) => { b.className = k < n ? "passe" : ""; b.setAttribute("aria-current", k === n); });
  $$("[data-agent]").forEach((li, k) => li.classList.toggle("actif", k === e.de));
  const b = $(`[data-pas="${n}"]`), g = $("#journal"); if (b && !g.matches(":hover")) { const h = b.getBoundingClientRect(), k = g.getBoundingClientRect(); g.scrollTo({ top: g.scrollTop + h.top - k.top - k.height * .3, behavior: glisse() }); }
  const d = $("#direct"); if (d) d.innerHTML = `<div style="--c:${COUL[e.de]}"><i></i><b>${e.t}</b><span>${D.agents.noeuds[e.de][0]} vers ${e.vers}, ${e.j} à ${e.h}</span>${e.etat ? `<span class="avis ${e.etat}">${AVIS[e.etat]}</span>` : ""}</div>`;
}
function joue() { const b = $("#auto"); if (!b) return; b.setAttribute("aria-label", auto ? "Mettre en pause" : "Lire"); b.innerHTML = `<svg viewBox="0 0 20 20">${auto ? '<path d="M7 5v10M13 5v10"/>' : '<path d="M7 4.8v10.4l8-5.2z" fill="currentColor"/>'}</svg>`; }
const PHI = z => { const t = 1 / (1 + .2316419 * Math.abs(z)), d = .3989423 * Math.exp(-z * z / 2), p = d * t * (.3193815 + t * (-.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274)))); return z > 0 ? 1 - p : p; };
const quantile = p => { let a = -8, b = 8; for (let k = 0; k < 60; k++) { const m = (a + b) / 2; PHI(m) < p ? a = m : b = m; } return a; };
function calcule(effet) {
  if (!$("#calc")) return; if (effet) $("#c-effet").value = effet;
  const v = k => +$("#c-" + k).value, e = v("effet"), n = v("dates"), s = v("sigma"), k = v("k"), z = quantile(1 - .05 / k), p = PHI(e * Math.sqrt(n) / s - z), d = (z + .8416) * s / Math.sqrt(n);
  $("#o-effet").textContent = nb(e, 2) + " R"; $("#o-dates").textContent = nb(n); $("#o-sigma").textContent = nb(s, 2); $("#o-k").textContent = k;
  $("#puissance").textContent = `${p > .99 ? "> 99" : p < .01 ? "< 1" : nb(p * 100)} %`;
  $("#lecture").textContent = `de chances de détecter cet effet s'il existe. Il faudrait ${nb(d, 2)} R pour atteindre 80 %. ${p >= .8 ? "Le test vaut le coup." : "En l'état, un échec ne dirait rien."}`;
}
function ouvreIdee(i, defile) {
  const e = D.idees[i], d = document.getElementById(e.id); if (!d) return; if (e.attendu != null) calcule(e.attendu); $$(".idee").forEach(x => { x.open = x === d; });
  if (defile) d.scrollIntoView({ behavior: glisse(), block: "center" });
}
// Le bouton devient la barre de progression du contrôle, puis redevient un bouton avec le résultat.
async function verifie(b) {
  if (b.classList.contains("barre")) return; const el = $("#sceau"), t = $("span", b), N = D.registre.length; el.className = "sceau"; el.textContent = ""; b.classList.remove("bon"); b.classList.add("barre"); b.style.setProperty("--p", 0);
  if (!calme) await new Promise(f => setTimeout(f, 420));
  for (const [k, e] of D.registre.entries()) {
    const ok = e.precedent === (k ? D.registre[k - 1].sha : "0000000000"); if (S) S.cell = [k, 0]; b.style.setProperty("--p", (k + 1) / N);
    el.textContent = `Ligne ${e.n} : ${e.precedent.slice(0, 7)} ${ok ? "=" : "≠"} ${k ? "ligne " + D.registre[k - 1].n : "origine"}`;
    if (!ok) { b.classList.remove("barre"); t.textContent = "Chaîne cassée"; el.className = "sceau casse"; return; }
    if (!calme) await new Promise(f => setTimeout(f, 100)); if (!b.isConnected) return;
  }
  b.classList.remove("barre"); b.classList.add("bon"); t.textContent = "Chaîne intacte"; el.className = "sceau bon"; el.textContent = `${N} liens sur ${N} concordent. Contrôle fait dans ton navigateur, sur les empreintes publiées ici.`;
}
const casProp = (C, x) => releve([["Compte", C.taille + "K"], ["Risque par trade", (x.risque * 100).toLocaleString("fr-FR") + " %"], ["Objectif", usd(C.cible)], ["Perte maximale", usd(C.perte)], ["Évaluations réussies", nb(x.reussite * 100, 1) + " %"], ["Au moins un retrait", nb(x.retrait * 100, 1) + " %"], ["Retrait médian", usd(x.mediane)]]) + `<p class="cle">Le retrait est mesuré sur dix évaluations par trader. Les trajets dessinés sont illustrés, leur proportion est simulée.</p>`;
function choisirCompte(c, q) {
  compte = c; risque = q; const C = D.comptes[c], x = C.cas[q], n = Math.round(x.reussite * 100);
  if (S) { S.vTaux = n / 100; S.vLim = [1, C.perte / C.cible]; }
  $$(".matrice button").forEach(b => b.setAttribute("aria-pressed", +b.dataset.c === c && +b.dataset.q === q));
  $("#cas").innerHTML = casProp(C, x);
  $("#prop-texte").innerHTML = `${n} tentative${n > 1 ? "s" : ""} sur 100 réussi${n > 1 ? "ssent" : "t"} sans aucun avantage, avec un compte ${C.taille}K et ${(x.risque * 100).toLocaleString("fr-FR")} % de risque par trade. Une évaluation de ${def("prop", "prop firm")} réussie ne prouve donc rien.`;
}

/* ---------- Étiquettes accrochées à la scène ---------- */
function poseReperes() {
  const h = $("#reperes"), P = {
    labo: [[() => S.axe(.36, S.haut ? 1.02 : .62, 0), "Effet réel", `${V.P} passent`], [() => S.axe(.64, S.haut ? .82 : .62, 0), "Frais", "0 passe"], [() => S.axe(.88, S.haut ? .82 : .62, 0), "Prop firm", "jamais atteint"]],
    essais: [[() => S.colonne(D.essais.length + .2, 0), "0", ""], [() => S.colonne(D.essais.length + .2, .08), "0,08 R", ""]],
    marches: [...Object.keys(D.contamination).map((m, z) => [() => S.cellule(-1, z), m, ""]), ...[0, 5, 10, 16].map(x => [() => S.cellule(x, -1), String(D.ans[x]), ""])],
    prop: [[() => S.ligne(S.haut ? .72 : .93, S.lim[0]), "Objectif", ""], [() => S.ligne(S.haut ? .72 : .93, 0), "Départ", ""], [() => S.ligne(S.haut ? .72 : .93, -S.lim[1]), "Perte max", ""]],
    parcours: D.jours.map(([j, n], k) => [j, n, k]).filter(x => S.haut ? pics.slice(1, 3).includes(x[2]) : pics.includes(x[2])).map(([j, n, k]) => [() => S.crete(k), jourFr(j).replace("novembre", "nov.").replace("décembre", "déc."), `${n} modif${n > 1 ? "s" : ""}.`]),
    agents: D.agents.noeuds.map(([n, v], k) => [() => { const q = S.agent(k); if (k === 4) return [q[0] - (S.haut ? .26 : .3), q[1] + .03, 0]; return [q[0], q[1] - (S.haut ? .12 : .17) * (k === 5 ? 1.2 : 1), 0]; }, n, v]),
    idees: [], methode: [],
  }[SC[scn].k];
  h.innerHTML = P.map(([, a, b]) => `<span style="opacity:0">${a}${b ? `<i>${b}</i>` : ""}</span>`).join("");
  reperes = P.map(([f], k) => [f, h.children[k]]);
}
function etiquette(p, html, fini) {
  const n = $("#note"), sc = $("#scene"); sc.classList.toggle("sans-cible", !p); if (!p) { n._x = null; return; }
  const [x, y] = S.projette(p); $("#mire").style.transform = `translate(${x}px,${y}px)`;
  if (n._h !== html) { n.innerHTML = n._h = html; n._w = n.offsetWidth; n._t = n.offsetHeight; }
  n.classList.toggle("fini", !!fini);
  const lim = !S.haut && page !== "accueil" ? S.w - 440 : S.w - 12, d = x + n._w + 46 > lim, X = Math.max(12, Math.min(lim - n._w, d ? x - n._w - 46 : x + 46)), Y = Math.max(76, Math.min(S.h - n._t - 80, y - n._t - 22));
  const ax = n._x ?? X; n._x = ax + (X - ax) * .16; n._y = n._x === X && n._y == null ? Y : (n._y ?? Y) + (Y - (n._y ?? Y)) * .16;
  // La bulle penche selon sa vitesse, puis se redresse.
  n._a = (n._a || 0) + (Math.max(-9, Math.min(9, (n._x - ax) * .9)) - (n._a || 0)) * .14;
  n.style.transform = `translate(${n._x.toFixed(1)}px,${n._y.toFixed(1)}px) rotate(${calme ? 0 : n._a.toFixed(2)}deg)`;
  const l = $("#lien line"), droite = n._x + n._w / 2 < x; l.setAttribute("x1", x); l.setAttribute("y1", y); l.setAttribute("x2", droite ? n._x + n._w : n._x); l.setAttribute("y2", n._y + n._t / 2);
}
function coup(e) { $("#coup").innerHTML = `<div class="gros">${[...(R(e.net) + " R")].map((c, k) => `<span style="--k:${k}">${c === " " ? "&nbsp;" : c}</span>`).join("")}</div><div class="arret">${e.porte === 2 ? "Arrêté par les frais" : "Aucun effet réel"}</div>`; }

/* ---------- La scène suit la section à l'écran ---------- */
function choisir(i) { sel = i; detail(); }
function cadre(c) { const m = S.haut ? { ...c, ...c.m } : c; const serre = !S.haut && page !== "accueil" && S.w < 1200; S.vOff = [(m.o[0] - (serre ? .06 : 0)) * S.demi[0], m.o[1]]; S.vEch = m.e * (serre ? .84 : 1); }
function passe(k) {
  scn = k; const c = SC[k]; S.vers(c.f, ...c.c); S.vFr = k === "essais" ? +frais : c.fr ?? 1; S.cell = [-1, -1]; S.hov = -1; S.pulse = -1; S.sel = -1; hov = null; survol = false; temps = 0; frappe = false; tete = .02;
  S.vFlux.fill(0); S.vFeu.fill(0); $("#coup").innerHTML = ""; etiquette(null); $("#scene").dataset.scn = k; cadre(c); poseReperes(); if (c.k === "agents") etape(pas);
  const a = $(".sous"); if (a) glisseSous({ essais: "essais", marches: "marches", methode: "registre", prop: "prop", parcours: "parcours" }[k]);
}
let zoneVue = null, visible = true;
function regarde() {
  let b = null; visible = false; const H = innerHeight;
  for (const z of zones) { const r = z.getBoundingClientRect(); if (r.bottom > 0 && r.top < H) visible = true; if (r.top < H * .62 && r.bottom > H * .2) b = [z, r]; }
  if (!b) return; zoneVue = b; if (b[0].dataset.scene !== scn) passe(b[0].dataset.scene);
}
const douce = x => x * x * (3 - 2 * x);
function cycle(dt) {
  const k = SC[scn]?.k;
  if (scn === "labo") {
    const i = ordre[rang], e = D.essais[i], mort = e.porte === 2 ? .64 : .36, d = 2.5 * (e.porte === 2 ? 1.35 : 1), P = 2.7;
    if (auto || temps < d + P) temps += dt;
    const x = calme ? 1 : Math.min(1, temps / d), s = mort * (1 - (1 - x) ** 1.6); S.sel = i; S.pulse = s;
    if (x >= 1 && !frappe && !calme) { frappe = true; ondeSur(S.fil(i, mort)); coup(e); }
    S.hov = hov ? hov[0] : -1;
    if (hov) { const [j, u] = hov, h = D.essais[j]; etiquette(S.fil(j, u), `<b>${fam(h)}</b><span>${h.nom}<br>${R(h.brut)} puis ${R(h.net)} R après frais</span>`); }
    else if (x < 1 && !S.haut) etiquette(S.fil(i, Math.max(.02, s)), `<b>${fam(e)}</b><span>${e.nom}<br>${R(e.brut)} R avant frais</span>`); else etiquette(null);
    if (auto && temps > d + P) { rang = (rang + 1) % ordre.length; temps = 0; frappe = false; }
  } else if (scn === "fil") {
    const r = zoneVue[1], p = Math.max(0, Math.min(1, (innerHeight * .5 - r.top) / r.height)) * 4 - .5, A = [.1, .355, .64, .64], n = Math.max(0, Math.min(2.999, p)), j = Math.floor(n), v = A[j] + (A[j + 1] - A[j]) * douce(Math.max(0, Math.min(1, (n - j - .2) / .6)));
    tete += (v - tete) * (1 - Math.exp(-dt * 6)); S.sel = vedette; S.pulse = tete;
    // La caméra accompagne la tête du filament.
    const q = S.projette(S.fil(vedette, tete)), c = S.haut ? SC.fil.m : SC.fil, bx = (q[0] / S.w * 2 - 1) * S.demi[0] - S.off[0], by = 1 - q[1] / S.h * 2 - S.off[1]; S.vOff = [c.o[0] * S.demi[0] - bx, c.o[1] - by * .8];
    const fini = p > 2.35; if (fini && !frappe && tete > .62) { frappe = true; if (!calme) ondeSur(S.fil(vedette, .64)); coup(D.essais[vedette]); } if (!fini && frappe) { frappe = false; $("#coup").innerHTML = ""; }
    etiquette(S.haut || frappe ? null : S.fil(vedette, tete), `<b>Essai ${D.essais[vedette].id}</b><span>${tete < .3 ? "règle figée" : tete < .6 ? R(D.essais[vedette].brut) + " R avant frais" : R(D.essais[vedette].net) + " R après frais"}</span>`);
  } else if (k === "agents") {
    const L = D.agents.rejeu; if (auto) { temps += dt; if (temps > 3.6) etape((pas + 1) % L.length); }
    S.vFlux.fill(0); S.vFeu.fill(0); const e = L[pas], a = temps < 3 || !auto ? 1 : 0; e.liens.forEach(l => { S.vFlux[l] = a; }); S.vFeu[e.de] = a;
    survol ? survol() : etiquette(null);
  } else if (k === "essais") {
    const seul = scn === "essais" && !survol; S.sel = seul ? sel : survol === false ? -1 : hov ?? -1; const i = S.sel, e = D.essais[i];
    e ? etiquette(S.colonne(i, S.vFr ? e.net : e.brut), `<b>${fam(e)}</b><span>${e.nom}<br>${S.vFr ? R(e.net) + " R après frais" : R(e.brut) + " R avant frais"}</span>`) : etiquette(null);
  } else if (!survol) { if (!$(".barre")) S.cell = [-1, -1]; etiquette(null); } else survol();
}
function ondeSur(p) { const q = S.projette(p); S.onde([((q[0] / S.w) * 2 - 1) * S.demi[0], 1 - q[1] / S.h * 2, 0]); }
function pointe(x, y) {
  const pres = (l, r) => { let b = null, m = r * r; l.forEach(([p, v]) => { const q = S.projette(p), d = (q[0] - x) ** 2 + (q[1] - y) ** 2; if (d < m) { m = d; b = v; } }); return b; }, k = SC[scn]?.k;
  if (scn === "fil") return null;
  if (k === "labo") { const l = []; D.essais.forEach((e, i) => { const f = e.porte === 2 ? .64 : .36; for (let s = .03; s <= f; s += .02) l.push([S.fil(i, s), [i, s]]); }); return pres(l, 24); }
  if (k === "essais") { let b = null, m = 1e9; D.essais.forEach((e, i) => { const d = Math.abs(S.projette(S.colonne(i, 0))[0] - x); if (d < m) { m = d; b = i; } }); const h = S.projette(S.colonne(0, .28))[1], z = S.projette(S.colonne(0, -.6))[1]; return m < 16 && y > h && y < z ? b : null; }
  if (k === "marches") { const l = []; Object.keys(D.contamination).forEach((m, z) => D.ans.forEach((a, j) => l.push([S.cellule(j, z), [j, z]]))); return pres(l, 34); }
  if (k === "idees") return pres(D.idees.map((e, i) => [S.noeud(i), i]), 60);
  if (k === "parcours") { let b = null, m = 30; D.jours.forEach((j, i) => { const q = S.projette(S.crete(i)), d = Math.abs(q[0] - x); if (d < m && y > q[1] - 60 && y < S.h * .85) { m = d; b = i; } }); return b; }
  if (k === "agents") return pres(D.agents.noeuds.map((n, i) => [S.agent(i), i]), 70);
  if (k === "methode") return pres(D.registre.map((r, n) => [S.perle(n), n]), 40);
  return null;
}
function bouge(ev) {
  const x = ev.clientX, y = ev.clientY; if (ev.pointerType !== "touch") S.vise = [(x / S.w - .5) * 2, (y / S.h - .5) * 2];
  const libre = ev.target.closest?.("[data-scene]") && !ev.target.closest("a,button,input,.panneau,.texte,.zone-tete,.legende"); const v = libre && S.mix >= .9 ? pointe(x, y) : null, clic = ev.type === "click", k = SC[scn]?.k;
  document.body.style.cursor = v == null ? "" : "pointer";
  if (v == null) { hov = null; survol = false; return; }
  if (k === "labo") { hov = v; if (clic) { rang = ordre.indexOf(v[0]); temps = 0; frappe = false; hov = null; $("#coup").innerHTML = ""; } }
  else if (k === "essais") { hov = v; survol = true; if (clic && scn === "essais") choisir(v); }
  else if (k === "agents") { const [n, , t] = D.agents.noeuds[v]; survol = () => etiquette(S.agent(v), `<b>${n}</b><span>${t}</span>`); }
  else if (k === "idees") { const e = D.idees[v]; survol = () => { S.cell = [v, 0]; etiquette(S.noeud(v), `<b>${e.titre}</b><span>${STATUT[e.statut]}</span>`); }; if (clic) ouvreIdee(v, true); }
  else if (k === "parcours") { const [j, n] = D.jours[v]; survol = () => { S.cell = [v, 0]; etiquette(S.crete(v), `<b>${jourFr(j)}</b><span>${n} modification${n > 1 ? "s" : ""}</span>`); }; }
  else if (k === "marches") { const [a, z] = v, m = Object.keys(D.contamination)[z], l = D.contamination[m]; survol = () => { S.cell = v; etiquette(S.cellule(a, z), `<b>${m}, ${D.ans[a]}</b><span>${NIV[l[a]]}</span>`); }; const c = $("#cellule"); if (c && c.dataset.q !== m + a) { c.dataset.q = m + a; c.innerHTML = releve([["Marché", m], ["Année", D.ans[a]], ["Statut", NIV[l[a]]]]); } }
  else if (k === "methode") { const e = D.registre[v]; survol = () => { S.cell = [v, 0]; etiquette(S.perle(v), `<b>Ligne ${e.n}, ${e.id}</b><span>${e.type === "prereg" ? "règle figée" : e.verdict}</span>`); }; }
}

/* ---------- Boucle ---------- */
let dernier = 0, lents = 0, vues = 0;
function boucle(t) {
  requestAnimationFrame(boucle); const ecart = t - dernier; dernier = t; if (document.hidden) return; regarde(); if (!visible) return;
  // Appareil lent : on allège la scène plutôt que de saccader.
  if (ecart < 200) { vues++; if (ecart > 24) lents++; if (vues >= 90) { if (lents > 45 && S.lent < 3) S.ralentit(); vues = lents = 0; } }
  const dt = Math.min(.05, ecart / 1000); S.image(dt); cycle(dt); dessineReperes();
}
function dessineReperes() {
  const vu = Math.max(0, (S.mix - .75) * 4), k = SC[scn]?.k, recit = !S.haut && ["fil", "avant", "apres", "equipe"].includes(scn);
  reperes.forEach(([f, el]) => { const [x, y] = S.projette(f()); el.style.opacity = x > S.w - 24 || x < 0 ? 0 : recit && x < S.w * .44 ? 0 : vu; el.style.transform = `translate(${Math.min(x, S.w - 70)}px,${y}px) translate(${{ parcours: "-50%,-125%", prop: "-50%,-120%", labo: "-50%,-100%", marches: "-50%,-50%", agents: "-50%,0", essais: S.haut ? "-60%,-118%" : 0 }[k] || "10px,-50%"})`; });
}

/* ---------- Navigation ---------- */
const ANCIENS = { labo: "accueil", essais: "resultats/essais", marches: "resultats/marches", idees: "recherche", prop: "methode/prop", parcours: "methode/parcours" };
const oeil = new IntersectionObserver(l => l.forEach(e => { if (e.isIntersecting) { e.target.classList.add("vu"); oeil.unobserve(e.target); if (e.target.matches(".bilan")) compteurs(e.target); } }), { threshold: .12 });
function compteurs(el) { if (!calme) $$("[data-v]", el).forEach(d => { const v = +d.dataset.v, t0 = performance.now(), f = t => { const x = Math.max(0, Math.min(1, (t - t0) / 1200)); d.textContent = nb(Math.round(v * (1 - (1 - x) ** 4))); if (x < 1) requestAnimationFrame(f); }; f(t0); }); }
// Le trait part devant, l'arrière rattrape : les deux bords ont des durées différentes selon le sens.
function tend(i, a, boite) {
  if (!a) { i.style.opacity = 0; i._l = null; return; } const g = a.offsetLeft, d = boite.offsetWidth - g - a.offsetWidth, neuf = i._l == null, droite = g > i._l; i._l = g;
  i.style.transition = neuf ? "opacity .3s" : `left ${droite ? ".55s" : ".26s"} var(--sort), right ${droite ? ".26s" : ".55s"} var(--sort), opacity .3s`; i.style.left = g + "px"; i.style.right = d + "px"; i.style.opacity = 1;
}
function glisseSous(k) { const n = $(".sous"); if (!n || !k) return; $$("a", n).forEach(a => a.setAttribute("aria-current", a.dataset.sous === k)); tend($("i", n), $(`[data-sous="${k}"]`, n), n); }
function menuFerme() { $("#menu").classList.remove("ouvert"); $("#ouvre").setAttribute("aria-expanded", false); }
function afficher(premiere) {
  let h = location.hash.slice(1); h = ANCIENS[h] || h || "accueil"; let [p, a] = h.split("/"); if (!SITE[p]) p = "accueil"; menuFerme(); chercheFerme(); $("#bulle").classList.remove("on");
  if (p !== page) {
    page = p; $("#page").innerHTML = SITE[p](); zones = $$("[data-scene]"); scn = ""; $$(".bloc, .bilan, .texte, .portes").forEach(b => oeil.observe(b));
    document.title = { accueil: "Prop Desk · laboratoire de recherche en trading", resultats: "Résultats · Prop Desk", recherche: "Recherche · Prop Desk", agents: "Agents · Prop Desk", methode: "Méthode · Prop Desk" }[p];
    $$("#menu a").forEach(x => x.setAttribute("aria-current", x.hash === "#" + p ? "page" : "false")); tend($("#menu .trait"), $("#menu [aria-current=page]"), $("#menu"));
    if (p === "resultats") { detail(); cahier(); } if (p === "recherche") calcule(); if (p === "methode") choisirCompte(compte, risque); joue(); if (p === "agents" || p === "accueil") etape(pas);
    if (!a) scrollTo({ top: 0, behavior: "instant" }); if (!premiere && !a) $("#page").focus({ preventScroll: true });
    $("#page").classList.remove("lumiere"); void $("#page").offsetWidth; $("#page").classList.add("lumiere"); if (S) regarde();
    if (a) document.getElementById("z-" + a)?.scrollIntoView({ behavior: "instant" });
  } else if (a) document.getElementById("z-" + a)?.scrollIntoView({ behavior: glisse() }); else scrollTo({ top: 0, behavior: glisse() });
}
/* Recherche : la loupe se déroule en champ. */
let index = [];
const plat = s => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
function chercheOuvre() { $("#cherche").classList.add("ouvert"); $("#loupe").setAttribute("aria-expanded", true); $("#requete").tabIndex = 0; $("#requete").focus(); trouve(); }
function chercheFerme() { $("#cherche").classList.remove("ouvert"); $("#loupe").setAttribute("aria-expanded", false); $("#requete").tabIndex = -1; $("#requete").value = ""; $("#trouve").innerHTML = ""; }
function trouve() {
  const q = plat($("#requete").value.trim()), m = q.split(/\s+/), L = q ? index.filter(x => m.every(w => x.q.includes(w))).slice(0, 7) : index.filter(x => x.g === "Page");
  $("#trouve").innerHTML = L.map(x => `<button type="button" data-tr="${index.indexOf(x)}"><b>${x.t}</b><span>${x.g === "Définition" ? x.s : x.g + (x.s ? ", " + x.s : "")}</span></button>`).join("") || `<p>Rien pour « ${$("#requete").value.replace(/[<>&]/g, "")} ». Essaie un nom d'essai comme D5, ou un mot comme « registre ».</p>`;
}
function prepare() {
  const e = D.essais, c = Object.entries(D.contamination), n = (l, f) => l.filter(f).length, m = c.filter(([, l]) => l.includes(0)).map(([k]) => k);
  V = { N: e.length, P: n(e, x => x.porte === 2), Z: n(e, x => x.net < 0), HAUT: n(e, x => x.brut > 0), R: D.registre.length, I: D.idees.length, C: n(D.idees, i => i.statut === "candidate"), S: Object.keys(D.sources).length, COM: D.taille.commits, V: n(c.flatMap(([, l]) => l), x => x === 0), VT: c.length * D.ans.length, MV: m.length > 1 ? m.slice(0, -1).join(", ") + " et " + m.at(-1) : m[0] || "aucun marché" };
  const f = D.jours.length - 1, L = []; [...D.jours.keys()].sort((a, b) => D.jours[b][1] - D.jours[a][1]).forEach(k => { if (L.length < 3 && k > 3 && k < f - 3 && L.every(x => Math.abs(x - k) > (L.length < 2 ? 1 : 4))) L.push(k); }); pics = [0, ...L, f];
  // L'ordre du cycle alterne : un essai qui passe la première porte, puis des essais arrêtés avant.
  const a = e.map((x, i) => [x, i]), p2 = a.filter(x => x[0].porte === 2).map(x => x[1]), p1 = a.filter(x => x[0].porte === 1).map(x => x[1]); p2.sort((x, y) => e[y].brut - e[x].brut); sel = vedette = p2[0] ?? 0;
  while (p1.length || p2.length) { if (p2.length) ordre.push(p2.shift()); for (let k = 0; k < 4 && p1.length; k++) ordre.push(p1.splice((k * 11 + 5) % p1.length, 1)[0]); }
  index = [...[["Accueil", "accueil"], ["Résultats", "resultats"], ["Recherche", "recherche"], ["Agents", "agents"], ["Méthode", "methode"]].map(([t, h]) => ({ t, g: "Page", s: "", va: () => { location.hash = h; } })), ...Object.entries(DEF).map(([, [t, s]]) => ({ t, g: "Définition", s, va: null })),
    ...e.map((x, i) => ({ t: `${x.id}, ${x.nom}`, g: "Essai", s: fam(x), va: () => { va("resultats"); choisir(i); } })), ...D.idees.map((x, i) => ({ t: x.titre, g: "Idée", s: STATUT[x.statut].toLowerCase(), va: () => { va("recherche"); ouvreIdee(i, true); } }))].map(x => ({ ...x, q: plat(`${x.t} ${x.g} ${x.s}`) }));
}
function va(h) { if (location.hash !== "#" + h) { history.pushState(null, "", "#" + h); afficher(); } else scrollTo({ top: 0, behavior: glisse() }); }
/* Définitions au survol, au clavier et au doigt. */
function bulle(b) {
  const t = $("#bulle"); if (!b) return t.classList.remove("on"); const [n, d] = DEF[b.dataset.def]; t.innerHTML = `<b>${n}</b>${d}`; const r = b.getBoundingClientRect(), w = t.offsetWidth, h = t.offsetHeight, x = Math.max(12, Math.min(innerWidth - w - 12, r.left + r.width / 2 - w / 2)), haut = r.top > h + 90;
  t.style.left = x + "px"; t.style.top = (haut ? r.top - h - 10 : r.bottom + 10) + "px"; t.style.transformOrigin = `${r.left + r.width / 2 - x}px ${haut ? "100%" : "0"}`; t.classList.add("on");
}
function ecoute() {
  addEventListener("hashchange", () => afficher()); addEventListener("popstate", () => afficher()); addEventListener("scroll", () => bulle(null), { passive: true });
  document.addEventListener("input", e => { if (e.target.closest("#calc")) calcule(); if (e.target.id === "requete") trouve(); if (e.target.id === "temps") { auto = false; joue(); etape(+e.target.value); } });
  document.addEventListener("pointerover", e => { const b = e.target.closest?.(".def"); if (e.pointerType !== "touch") bulle(b); }); document.addEventListener("focusin", e => bulle(e.target.closest(".def")));
  document.addEventListener("keydown", e => {
    if (e.key === "/" && !/INPUT/.test(document.activeElement.tagName)) { e.preventDefault(); chercheOuvre(); }
    if (e.key === "Escape") { if ($("#cherche.ouvert")) { chercheFerme(); $("#loupe").focus(); } menuFerme(); $(".deroule.ouvert")?.classList.remove("ouvert"); bulle(null); }
    if (e.key === "Enter" && e.target.id === "requete") $("#trouve button")?.click();
    if (["ArrowDown", "ArrowUp"].includes(e.key) && e.target.closest("#cherche, .deroule.ouvert")) { const l = $$("#trouve button, .deroule.ouvert .volet button"), k = l.indexOf(document.activeElement) + (e.key === "ArrowDown" ? 1 : -1); if (l.length) { e.preventDefault(); k < 0 && $("#cherche.ouvert") ? $("#requete").focus() : l[Math.max(0, Math.min(l.length - 1, k))].focus(); } } });
  document.addEventListener("click", e => { const q = s => e.target.closest?.(s); let x;
    if (x = q(".def")) return bulle(x);
    if ((x = q('a[href^="#"]')) && x.hash === location.hash && !x.matches(".saut")) { e.preventDefault(); return afficher(); }
    if (q(".saut")) { e.preventDefault(); return $("#page").focus(); }
    if (q("#loupe")) return $("#cherche.ouvert") ? chercheFerme() : chercheOuvre();
    if (x = q("[data-tr]")) { const y = index[+x.dataset.tr]; if (y.va) { chercheFerme(); y.va(); } return; }
    if (!q("#cherche") && $("#cherche.ouvert")) chercheFerme();
    if (q("#ouvre")) { const o = $("#menu").classList.toggle("ouvert"); return $("#ouvre").setAttribute("aria-expanded", o); } if (!q("#menu")) menuFerme();
    if (x = q("#filtrer")) { const o = x.parentNode.classList.toggle("ouvert"); return x.setAttribute("aria-expanded", o); }
    if (x = q("[data-filtre]")) { filtre = x.dataset.filtre; cahier(); } if ($(".deroule.ouvert")) { $(".deroule.ouvert").classList.remove("ouvert"); $("#filtrer").setAttribute("aria-expanded", false); }
    if (x = q("tr[data-i], .case")) choisir(+x.dataset.i); if (x = q("[data-tri]")) { tri = [x.dataset.tri, tri[0] === x.dataset.tri ? -tri[1] : -1]; cahier(); $(`[data-tri="${tri[0]}"]`).focus(); }
    if (x = q("#frais")) { frais = !frais; x.setAttribute("aria-checked", frais); if (S) S.vFr = +frais; }
    if (x = q("[data-pas]")) { auto = false; joue(); etape(+x.dataset.pas); } const N = D.agents.rejeu.length;
    if (q("#auto")) { auto = !auto; joue(); } if (q("#suivant")) etape((pas + 1) % N); if (q("#precedent")) etape((pas + N - 1) % N);
    if (q("#epingler")) { epingle = epingle === sel ? null : sel; compare(); $("#epingler").focus(); } if (q("#csv")) exporte(); if (x = q("#verifier")) verifie(x);
    if (x = q(".matrice button")) choisirCompte(+x.dataset.c, +x.dataset.q); });
  // Bouton magnétique : il se penche vers la souris, son texte un peu plus.
  if (matchMedia("(hover: hover)").matches && !calme) addEventListener("pointermove", e => { for (const b of $$(".principal:not(.barre)")) { const r = b.getBoundingClientRect(), dx = e.clientX - r.left - r.width / 2, dy = e.clientY - r.top - r.height / 2, p = Math.abs(dx) < r.width / 2 + 46 && Math.abs(dy) < r.height / 2 + 46; b.style.setProperty("--x", p ? (dx * .16).toFixed(1) + "px" : "0px"); b.style.setProperty("--y", p ? (dy * .22).toFixed(1) + "px" : "0px"); } }, { passive: true });
  addEventListener("resize", () => { tend($("#menu .trait"), $("#menu [aria-current=page]"), $("#menu")); });
}
async function lance() {
  D = await (await fetch("data/labo.json")).json(); D.essais.forEach(e => { for (const k of ["nom", "regle"]) e[k] = e[k].replaceAll("≥ ", "≥\u00a0"); }); prepare();
  // Le labo privé n'existe que sur le Mac : le lien n'apparaît jamais en ligne.
  if (/^(127\.0\.0\.1|localhost)$/.test(location.hostname)) $("#cherche").insertAdjacentHTML("beforebegin", `<a class="entree" href="poste/">Entrer dans le labo</a>`);
  $("#pied").innerHTML = `<p>Données : HistData, prix à la minute de 2010 à 2019. Ce sont des CFD, pas des ${def("futures", "futures")}.</p><p>Projet de recherche, pas un conseil en investissement. Mis à jour le ${dateFr(D.vu)}. <a href="https://github.com/gabinebyklein/prop-desk" target="_blank" rel="noopener">Code sur GitHub</a></p>`;
  try { S = new Scene($("#toile"), D.essais, D.contamination, D.idees, D.jours, D.registre.length); } catch (e) { console.error(e); document.body.classList.add("sans-scene"); }
  ecoute(); afficher(true); if (!S) return;
  for (const t of ["pointermove", "pointerdown", "click"]) addEventListener(t, bouge, { passive: true }); document.documentElement.addEventListener("pointerleave", () => { survol = false; hov = null; S.vise = [0, 0]; });
  new ResizeObserver(() => { S.taille(); if (scn) { cadre(SC[scn]); poseReperes(); } }).observe($("#toile"));
  window.__labo = { S, pas: d => { regarde(); for (let k = 0; k < d * 20; k++) { S.image(1 / 20); cycle(1 / 20); } dessineReperes(); }, etat: () => ({ page, scn, sel, temps, tete, part: S.part, lent: S.lent, visible }) };
  requestAnimationFrame(t => { dernier = t; boucle(t); });
}
lance().catch(e => { console.error(e); $("#page").innerHTML = `<p class="vide">Les données n'ont pas pu être chargées. Recharge la page pour réessayer.</p>`; });
