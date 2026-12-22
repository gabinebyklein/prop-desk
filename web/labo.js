import { Scene } from "./scene.js";
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const nb = (v, d = 0) => v.toLocaleString("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d });
const R = (v, d = 3) => (v < 0 ? "−" : "+") + nb(Math.abs(v), d);
const fam = e => D.familles.find(f => f.id === e.exp).nom;
const calme = matchMedia("(prefers-reduced-motion: reduce)").matches;
const ORDRE = ["candidate", "testee", "rejetee_avant_experience", "exclue"];
const NIV = ["Jamais regardé", "Corrélé à un marché déjà regardé", "Chargé ou mesuré, sans sens", "A servi de variable", "Déjà utilisé pour juger des règles"];
const VUES = {
  labo: { f: 0, c: [[1, .24, .60], [.36, .24, 1]], h: "Une règle simple gagne-t-elle encore après les frais ?", p: "Non. {N} essais, {P} effets réels avant frais, aucun ne passe le seuil après.", s: "{R} lignes au registre chaîné, {F} familles d'idées" },
  agents: { f: 7, c: [[.9, .9, .95], [.5, .5, .6]], o: [0, .1], h: "Des agents qui se contredisent font-ils moins d'erreurs ?", p: "Au moins une de moins : l'audit a arrêté une faille bloquante du juge avant son entrée au dépôt.", s: "Rejeu de {J} étapes datées, tirées des documents" },
  essais: { f: 1, c: [[1, .58, .16], [.30, .85, 1]], h: "Combien reste-t-il d'un effet une fois les frais payés ?", p: "{Z} essais sur {N} passent sous zéro. Aucun n'atteint le seuil exigé de 0,08 R.", s: "Résultats 2010-2019, en R par date" },
  idees: { f: 4, c: [[.16, .90, .86], [.30, .45, 1]], o: [0, -.02], h: "Quelles idées publiées méritent un test ?", p: "{C} candidates sur {I}. Les autres sont testées, rejetées ou hors cadre.", s: "{S} articles, chacun vérifié par son DOI" },
  marches: { f: 2, c: [[.20, 1, .44], [.45, .50, .62]], h: "Où reste-t-il des données que personne n'a regardées ici ?", p: "Seulement sur {MV} : {V} cases sur {VT}. Ailleurs, un résultat ne prouve plus rien.", s: "Registre de contamination, 8 marchés, 17 ans" },
  prop: { f: 5, c: [[.88, 1, .24], [.42, .48, .40]], o: [0, -.08], h: "Peut-on réussir une évaluation sans aucun avantage ?", p: "", s: "Référence L1, séances 2015-2019, sens tiré au hasard" },
  methode: { f: 3, c: [[.45, .66, 1], [.62, .36, 1]], h: "Comment s'empêcher de croire à un coup de chance ?", p: "La règle est scellée avant les données, puis du code juge. Aucun verdict ne s'écrit à la main.", s: "100 familles tirées au hasard pour étalonner le juge" },
  parcours: { f: 6, c: [[1, .44, .26], [.55, .16, .42]], h: "Où en est la construction du laboratoire ?", p: "L'outil est là, l'avantage non. {E} étapes restent avant l'argent réel.", s: "Historique git, {D0} au {D1}" },
};
const ETAPES = ["Règle figée", "Phénomène", "Frais", "Prop firm", "Forward"];
const COUL = ["#ffffff", "#c7cce0", "#2edbf2", "#ffa82e", "#9e6bff", "#ff4d9c"], AVIS = { non: "Refusé", reserve: "Accepté sous réserve", attente: "En attente de Gabin" };
const STATUT = { candidate: "Candidate, non lancée", testee: "Testée, rejetée", rejetee_avant_experience: "Rejetée avant test", exclue: "Hors cadre" };
const usd = v => nb(v) + " $", dateFr = j => new Date(j + "T12:00").toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" }), jourFr = j => new Date(j + "T12:00").toLocaleDateString("fr-FR", { day: "numeric", month: "long" });
let hov = null, compte = 0, risque = 1;
let pas = 0, epingle = null, tri = ["net", -1], filtre = "tous";
let D, S, vue = "labo", sel = 0, auto = !calme, survol = false, temps = 0, frappe = false, ordre = [], rang = 0, reperes = [];

/* ---------- Pages ---------- */
const bloc = (n, titre, droite, corps, k = 0) => `<section class="bloc d${n}" style="--k:${k}"><h2>${titre}${droite ? `<small>${droite}</small>` : ""}</h2>${corps}</section>`;
const segs = n => `<div class="segs" style="--n:${D.essais.length}">${Array.from({ length: D.essais.length }, (_, k) => `<i class="${k < n ? "p" : ""}" style="--k:${k}"></i>`).join("")}</div>`;
const PAGES = {
  labo() {
    const p1 = D.essais.filter(e => e.porte === 2).length;
    return `<div class="rang">
      ${bloc(5, "Où on en est", dateFr(D.maj), `<ul class="lignes">${D.situation.map(([a, b, c]) => `<li class="${c}"><b>${a}</b><span>${b}</span></li>`).join("")}</ul>`)}
      ${bloc(7, "Où les essais s'arrêtent", "un trait = un essai", `<div class="entonnoir">
        <div><em>Règle figée</em>${segs(D.essais.length)}<b>${D.essais.length}</b></div><div><em>Phénomène</em>${segs(p1)}<b>${p1}</b></div><div><em>Frais</em>${segs(0)}<b>0</b></div><div><em>Prop firm</em>${segs(0)}<b>0</b></div></div>
        <p class="cle">Combien passent chaque porte. ${p1} essais montrent un effet réel avant frais ; aucun n'y survit après.</p>`, 1)}
    </div><div class="rang">
      ${bloc(6, "Ce qui attend une décision", "mission 9.4-B", `<ol class="choix">${D.decisions.map(([a, b]) => `<li><div><b>${a}</b><span>${b}</span></div></li>`).join("")}</ol>`)}
      ${bloc(6, "Cinq familles d'idées testées", "2010-2019", `<ul class="lignes">${D.familles.map(f => `<li><div><b>${f.nom}</b><br><span class="mono" style="font-size:13px">${f.n} essais · ${f.marches}</span></div><span>${f.verdict}</span></li>`).join("")}</ul>`, 1)}
    </div>`;
  },
  essais() {
    const m = Math.max(...D.essais.map(e => -e.net));
    return `<div class="rang">
      ${bloc(7, `Les ${D.essais.length} essais`, "résultat après frais, en R par date", D.familles.map(f => `<div class="fam"><p><b>${f.nom}</b><span>${f.verdict}</span></p><div class="cases">${D.essais.map((e, i) => {
        if (e.exp !== f.id) return ""; const p = Math.round(100 * Math.min(1, Math.max(0, 1 + e.net / m)) ** 1.2);
        return `<button class="case ${p < 52 ? "sombre" : ""} ${e.porte === 2 ? "reel" : ""}" data-i="${i}" aria-pressed="false" aria-label="${e.nom} : ${R(e.net)} R après frais" style="--p:${p}%">${R(e.net, 2)}</button>`;
      }).join("")}</div></div>`).join("") + `<p class="cle">Plus la case est vive, moins l'essai perd. Trait blanc : effet réel avant frais. R = le risque pris sur un trade.</p>`)}
      ${bloc(5, "Comparer deux essais", "A figé, B suit la sélection", `<div id="compare"></div>`, 1)}</div>
      <div class="rang">${bloc(12, "Cahier de résultats", "clique une ligne pour l'observer", `<div class="outils" id="filtres">${[["tous", "Tous"], ["reel", "Effet réel avant frais"], ["positif", "Encore positifs"], ...D.familles.map(f => [f.id, f.nom])].map(([k, t]) => `<button class="bouton" data-filtre="${k}">${t}</button>`).join("")}<button class="bouton fin" id="csv">Exporter en CSV</button></div><div class="defile" id="cahier"></div>`)}</div>`;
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
    <div class="rang">${bloc(7, "Qui a le droit de faire quoi", "règles du dépôt et de la mission", `<div class="defile"><table><tr><th></th>${["Gabin", "Coord.", "Engin.", "Quant", "Valid.", "Code"].map(t => `<th class="num">${t}</th>`).join("")}</tr>${A.droits.map(([t, ...v]) => `<tr><td>${t}</td>${v.map(dr).join("")}</tr>`).join("")}</table></div><p class="cle">Carré vide : seulement avec l'accord de Gabin. Aucun agent ne peut déclarer une stratégie gagnante.</p>`)}
      ${bloc(5, "La limite de ce système", "écrite dans chaque audit", `<ul class="lignes"><li><div><b>Agents distincts, pas indépendants</b><br>Même modèle, même machine, même coordinateur. Leurs angles morts sont sans doute communs.</div></li><li><div><b>Ce qui aide vraiment</b><br>Des critères d'échec scellés d'avance, des calculs refaits et des attaques rejouables sur le code.</div></li><li><div><b>Ceci est un rejeu</b><br>Les agents ne tournent pas en direct. L'ordre et les heures viennent de leurs documents.</div></li></ul>`, 1)}</div>`;
  },
  idees() {
    const ordre = ["candidate", "testee", "rejetee_avant_experience", "exclue"], L = [...D.idees].sort((a, b) => ordre.indexOf(a.statut) - ordre.indexOf(b.statut));
    const src = (l, t) => l.length ? `<div><h3>${t}</h3><ul>${l.map(k => { const x = D.sources[k]; return `<li><a href="https://doi.org/${x.doi}" target="_blank" rel="noopener">${x.titre}</a><br><span class="mono" style="font-size:12.5px;color:var(--gris)">${x.auteurs.split(",")[0]}${x.auteurs.includes(",") ? " et al." : ""}, ${x.annee} · ${x.revue}</span></li>`; }).join("")}</ul></div>` : "";
    const P = D.idees.filter(i => i.attendu > 0 && i.detectable), mx = Math.max(...P.map(i => i.detectable));
    return `<div class="rang">${bloc(12, `Les ${D.idees.length} hypothèses`, `${Object.keys(D.sources).length} sources vérifiées par DOI`, `<div class="liste-idees">${L.map(i => `<details class="idee" id="${i.id}"><summary><span class="rond ${i.statut}"></span><b>${i.titre}</b><span>${STATUT[i.statut]}</span><span class="det">${new Set([...i.sources, ...i.contraires]).size} source${new Set([...i.sources, ...i.contraires]).size > 1 ? "s" : ""}${i.contraires.length ? `, ${i.contraires.length} contre` : ""}</span><span class="plus" aria-hidden="true">+</span></summary>
      <div class="fond"><div><h3>Pourquoi ça marcherait</h3><p>${i.mecanisme}</p></div>${i.contre.length > 2 ? `<div><h3>Pourquoi ça ne marcherait pas</h3><p>${i.contre}</p></div>` : ""}${src(i.sources, "Sources")}${src(i.contraires, "Sources contraires")}</div></details>`).join("")}</div>`)}</div>
    <div class="rang">${bloc(7, "L'effet espéré est-il mesurable ?", "en R par date", `<div class="duo">${P.map(i => `<div><p>${i.titre}<span>${nb(i.attendu, 2)} espéré · ${nb(i.detectable, 2)} visible</span></p><div class="piste" style="--w:${i.attendu / mx * 98}"><i></i><u style="left:${i.detectable / mx * 98}%"></u></div></div>`).join("")}</div>`)}
      ${bloc(5, "Comment lire", "", `<p style="color:#b4b7c0">La barre est l'effet qu'on peut raisonnablement espérer, estimé avant le test. Le trait blanc est le plus petit effet que nos données permettent de voir.</p><p class="cle">Quand la barre n'atteint pas le trait, tester ne servirait à rien : même un effet réel passerait inaperçu. C'est le cas des quatre premières. Les deux dernières étaient mesurables : elles ont été testées.</p>`, 1)}</div>`;
  },
  prop() {
    const mx = Math.max(...D.comptes.flatMap(c => c.cas.map(x => x.reussite)));
    return `<div class="rang">${bloc(7, "Réussir l'évaluation sans aucun avantage", "clique pour rejouer la scène", `<div class="matrice"><span></span>${D.comptes[0].cas.map(x => `<span style="text-align:center">${(x.risque * 100).toLocaleString("fr-FR")} %</span>`).join("")}${D.comptes.map((c, a) => `<span>${c.taille}K</span>${c.cas.map((x, b) => { const p = Math.round(12 + 88 * x.reussite / mx); return `<button data-c="${a}" data-q="${b}" class="${p < 50 ? "sombre" : ""}" aria-pressed="false" style="--p:${p}%">${nb(x.reussite * 100, 1)} %<small>${nb(x.retrait * 100, 1)} %</small></button>`; }).join("")}`).join("")}</div>
        <p class="cle">En ligne, la taille du compte. En colonne, le risque par trade. En grand, la part d'évaluations réussies ; en petit, la part de traders qui obtiennent au moins un retrait en dix évaluations.</p>`)}
      ${bloc(5, "Ce que ça veut dire", "référence L1", `<ul class="lignes"><li><div><b>Le retrait médian est de 0 $</b><br>Dans les 16 cas, le trader typique ne touche rien.</div></li><li><div><b>Changer la mise ne crée pas d'avantage</b><br>La réussite va de 1 à 12 % selon le réglage, jamais plus.</div></li><li><div><b>D'où l'ordre des portes</b><br>On ne règle la prop firm qu'après avoir trouvé un avantage réel.</div></li></ul>`, 1)}</div>
    <div class="rang">${bloc(7, "Les règles LucidFlex", "relevées le 2 décembre 2026", `<div class="defile"><table><tr><th>Compte</th><th>Objectif</th><th>Perte maximale</th><th>Contrats</th><th>Meilleur jour</th></tr>${D.comptes.map(c => `<tr><td>${c.taille}K</td><td>${usd(c.cible)}</td><td>${usd(c.perte)}</td><td>${c.minis} minis</td><td>≤ ${nb(c.consistance * 100)} % du gain</td></tr>`).join("")}</table></div><p class="cle">La perte maximale suit le plus haut solde de clôture, puis se fige.</p>`)}
      ${bloc(5, "Trois inconnues", "verrouillent le simulateur", `<ol class="choix"><li><div><b>Le prix de l'évaluation</b><span>Non affiché sur les pages consultées.</span></div></li><li><div><b>Le déclenchement de la perte</b><span>En pleine séance, ou seulement à la clôture ?</span></div></li><li><div><b>Le compte visé</b><span>Programme et taille restent à choisir.</span></div></li></ol>`, 1)}</div>`;
  },
  parcours() {
    const t = D.taille;
    return `<div class="gros-chiffres rang"><div><b>${nb(t.commits)}</b><span>commits</span></div><div><b>${nb(t.lignes)}</b><span>lignes de Python, tests compris</span></div><div><b>${nb(D.tests.at(-1)[1])}</b><span>tests automatiques</span></div><div><b>${nb(t.audits)}</b><span>documents d'audit</span></div></div>
    <div class="rang">${bloc(7, "Ce qui a été fait", `${jourFr(D.debut)} au ${jourFr(D.maj)}`, `<ol class="frise">${D.etapes.map(([d, a, b]) => `<li><time>${d}</time><i></i><div><b>${a}</b>${b}</div></li>`).join("")}</ol>`)}
      ${bloc(5, "Ce qui reste avant le réel", "dans cet ordre", `<ol class="frise suite">${D.suite.map(([a, b, c]) => `<li class="${c}"><i></i><div><b>${a}</b>${b}</div></li>`).join("")}</ol>`, 1)}</div>`;
  },
  methode() {
    const j = D.juge, cent = v => `<div class="cent">${Array.from({ length: 100 }, (_, k) => `<i class="${k < Math.round(v * 100) ? "p" : ""}"></i>`).join("")}</div>`, mx = Math.max(...D.tests.map(t => t[1]));
    return `<div class="rang valid">
      <section class="bloc d4"><b>Le phénomène existe-t-il ?</b><span>L'effet est mesuré avant frais, puis corrigé du nombre d'essais tentés.</span><p class="res">${D.essais.filter(e => e.porte === 2).length} essais sur ${D.essais.length}</p></section>
      <section class="bloc d4" style="--k:1"><b>Reste-t-il quelque chose après les frais ?</b><span>Au moins 0,08 R avec des frais majorés de moitié, et deux années positives sur trois.</span><p class="res">0 essai sur ${D.essais.length}</p></section>
      <section class="bloc d4" style="--k:2"><b>Est-ce jouable dans une prop firm ?</b><span>Perte maximale, contrats, retraits. Calculé seulement si les deux premières portes sont passées.</span><p class="res">Jamais atteint</p></section></div>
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
  el.innerHTML = `<h3>${e.nom[0].toUpperCase() + e.nom.slice(1)}</h3><p>${e.regle}.</p>
    <div class="trois"><div><span>Avant frais</span><b>${R(e.brut)}</b></div><div><span>Après frais</span><b>${R(e.net)}</b></div><div><span>Frais × 1,5</span><b>${R(e.stress)}</b></div></div>
    <h2>Incertitude à 95 %<small>après frais, trait gris = 0</small></h2><div class="icbar"><u style="left:${X(0)}%"></u><i style="left:${X(e.ic[0])}%;width:${X(e.ic[1]) - X(e.ic[0])}%"></i><b style="left:${X(e.net)}%"></b></div>
    <h2>Année par année<small>en R</small></h2><div class="anneesbar">${a.map(([y, v]) => { const h = Math.abs(v) / m * 42; return `<div title="${y} : ${R(v)} R"><i class="${v < 0 ? "neg" : ""}" style="top:${v < 0 ? 44 : 44 - h}%;height:${h}%"></i><span>${y.slice(2)}</span></div>`; }).join("")}</div>
    <p class="arret-txt" style="margin-top:16px">${e.cause}</p>
    <dl class="releve"><div><dt>Référence</dt><dd>${e.id}</dd></div><div><dt>Trades</dt><dd>${nb(e.trades)}</dd></div><div><dt>Dates distinctes</dt><dd>${nb(e.dates)}</dd></div>${e.p_brut == null ? "" : `<div><dt>p corrigé, avant frais</dt><dd>${nb(e.p_brut, 3)}</dd></div>`}${e.p_net == null ? "" : `<div><dt>p corrigé, après frais</dt><dd>${nb(e.p_net, 3)}</dd></div>`}</dl>`;
}

/* ---------- Postes : ce qui entoure l'instrument ---------- */
const sec = (t, d, c) => `<section><h2>${t}${d ? `<small>${d}</small>` : ""}</h2>${c}</section>`;
const releve = l => `<dl class="releve">${l.map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`).join("")}</dl>`;
const fileEssais = () => sec("File des essais", D.essais.length, `<ul class="file" id="file">${D.familles.map(f => `<li><h3>${f.nom}</h3></li>` + D.essais.map((e, i) => e.exp !== f.id ? "" : `<li><button data-essai="${i}"><span>${e.nom}</span><span class="fil ${e.net >= 0 ? "haut" : ""}" style="--w:${Math.max(4, Math.min(100, Math.abs(e.net) / .5 * 100)).toFixed(0)}"><i></i></span><em>${R(e.net, 2)}</em></button></li>`).join("")).join("")}</ul>`);
const RAILS = {
  labo: [fileEssais, () => `<div class="detail" id="detail"></div>`],
  essais: [fileEssais, () => `<div class="detail" id="detail"></div>`],
  agents: [
    () => sec("L'équipe", "mission 9.4", `<ul class="equipe">${D.agents.noeuds.map(([n, v, t], k) => `<li data-agent="${k}" style="--c:${COUL[k]}"><i></i><div><b>${n}<small>${v}</small></b><p>${t}</p><div class="dernier"></div></div></li>`).join("")}</ul>`),
    () => { let m = ""; return sec("Journal", "heures de dernière écriture", `<ol class="journal">${D.agents.rejeu.map((e, k) => `<li>${e.m !== m ? `<h3>Mission ${m = e.m}, ${e.j}</h3>` : ""}<button data-pas="${k}" style="--c:${COUL[e.de]}"><time>${e.h}</time><span><b><span>${D.agents.noeuds[e.de][0]}</span> → ${e.vers}</b>${e.t}. ${e.txt}${e.etat ? `<br><span class="avis ${e.etat}">${AVIS[e.etat]}</span>` : ""}</span></button></li>`).join("")}</ol>`); }],
  idees: [
    () => sec("Bibliothèque", `${D.idees.length} hypothèses`, `<ul class="file simple">${D.idees.map((x, i) => [x, i]).sort((a, b) => ORDRE.indexOf(a[0].statut) - ORDRE.indexOf(b[0].statut)).map(([x, i]) => `<li><button data-idee="${i}"><span class="rond ${x.statut}"></span><span>${x.titre}</span><em>${new Set([...x.sources, ...x.contraires]).size}</em></button></li>`).join("")}</ul>`),
    () => sec("Mon idée est-elle mesurable ?", "calculateur", `<div id="calc">${[["effet", "Effet espéré, R par date", .02, .6, .01, .1], ["dates", "Nombre de dates", 100, 2500, 10, 1250], ["sigma", "Dispersion d'une date, en R", .5, 2, .05, 1.25], ["k", "Essais tentés, celui-ci compris", 1, 100, 1, 39]].map(([i, t, a, b, c, v]) => `<label class="reglage"><span>${t}</span><output id="o-${i}"></output><input type="range" id="c-${i}" min="${a}" max="${b}" step="${c}" value="${v}"></label>`).join("")}</div><div class="verdict-calc" id="puissance"></div><p id="lecture"></p>`) + `<section><p>Calcul simplifié : test unilatéral à 5 %, divisé par le nombre d'essais. Le vrai juge du labo est plus exigeant. Clique une idée pour charger son effet espéré.</p></section>`],
  marches: [
    () => sec("Années encore vierges", "2010-2026", `<ul class="file">${Object.entries(D.contamination).map(([m, l]) => { const v = l.filter(x => x === 0).length; return `<li><button tabindex="-1"><span>${m}</span><span class="fil" style="--w:${v / 17 * 100}"><i></i></span><em>${v}/17</em></button></li>`; }).join("")}</ul>`) + sec("Lecture", "", releve(NIV.map((n, k) => [n, Object.values(D.contamination).flat().filter(x => x === k).length]))),
    () => sec("Case observée", "survole l'instrument", `<div id="cellule"><p>Passe sur une case pour lire ce que le laboratoire en a déjà vu.</p></div>`) + sec("Règle du labo", "", `<p>Toute période déjà utilisée doit être déclarée avant un nouvel essai. Après chaque expérience, ce qui vient d'être lu s'ajoute à ce registre.</p>`)],
  prop: [
    () => { const mx = Math.max(...D.comptes.flatMap(c => c.cas.map(x => x.reussite))); return sec("Réglage", "compte × risque", `<div class="matrice"><span></span>${D.comptes[0].cas.map(x => `<span style="text-align:center">${(x.risque * 100).toLocaleString("fr-FR")}%</span>`).join("")}${D.comptes.map((c, a) => `<span>${c.taille}K</span>${c.cas.map((x, b) => { const p = Math.round(12 + 88 * x.reussite / mx); return `<button data-c="${a}" data-q="${b}" class="${p < 50 ? "sombre" : ""}" aria-label="Compte ${c.taille}K, risque ${x.risque * 100} %" style="--p:${p}%">${nb(x.reussite * 100, 0)}</button>`; }).join("")}`).join("")}</div><p class="cle">Évaluations réussies sur 100, sans aucun avantage. Clique pour rejouer.</p>`); },
    () => sec("Cas simulé", "", `<div id="cas"></div>`)],
  methode: [
    () => sec("Registre", `${D.registre.length} lignes`, `<ul class="file simple" id="chaine">${D.registre.map(e => `<li><button tabindex="-1"><span>${e.n}</span><span>${e.id} · ${e.type === "prereg" ? "règle figée" : e.verdict}</span><em>${e.sha.slice(0, 6)}</em></button></li>`).join("")}</ul>`),
    () => sec("Contrôle d'intégrité", "", `<p>Chaque ligne cite l'empreinte de la précédente. Une ligne retirée ou déplacée casse la chaîne.</p><button class="bouton" id="verifier" style="margin-top:14px">Vérifier la chaîne</button><div id="sceau"></div>`) + sec("Le juge", "étalonnage", releve([["Fausses découvertes, juge du labo", nb(D.juge.juge * 100) + "\u00a0%"], ["Fausses découvertes, juge naïf", nb(D.juge.naif * 100) + "\u00a0%"], ["Familles au hasard", D.juge.familles]]))],
  parcours: [
    () => { const m = Math.max(...D.jours.map(j => j[1])); return sec("Activité", "commits par jour", `<ul class="file">${D.jours.map(([j, n]) => `<li><button tabindex="-1"><span>${jourFr(j)}</span><span class="fil" style="--w:${n / m * 100}"><i></i></span><em>${n}</em></button></li>`).join("")}</ul>`); },
    () => sec("État du chantier", jourFr(D.maj), releve(D.situation.map(([a, b]) => [a, b]))) + sec("Prochaine étape", "", `<p><b style="color:var(--blanc);font-weight:600">${D.suite[0][0]}</b>, ${D.suite[0][1]}.</p>`)],
};
const casProp = (C, x) => releve([["Compte", C.taille + "K"], ["Risque par trade", (x.risque * 100).toLocaleString("fr-FR") + " %"], ["Objectif", usd(C.cible)], ["Perte maximale", usd(C.perte)], ["Évaluations réussies", nb(x.reussite * 100, 1) + " %"], ["Au moins un retrait", nb(x.retrait * 100, 1) + " %"], ["Retrait médian", usd(x.mediane)]]) + `<p class="cle">Le retrait est mesuré sur dix évaluations par trader. Les trajets dessinés sont illustrés, leur proportion est simulée.</p>`;
function suisListe() {
  const b = $(`[data-essai="${sel}"]`); if (!b) return; $$("[data-essai]").forEach(x => x.setAttribute("aria-current", x === b));
  const g = $("#gauche"), h = b.getBoundingClientRect(), k = g.getBoundingClientRect(); if ((h.top < k.top || h.bottom > k.bottom) && !g.matches(":hover")) g.scrollTo({ top: g.scrollTop + h.top - k.top - k.height / 2, behavior: calme ? "auto" : "smooth" });
}
function etape(n) {
  pas = n; temps = 0; const L = D.agents.rejeu, e = L[n]; $("#temps").value = n; $("#temps").setAttribute("aria-valuetext", `${e.j} ${e.h}, ${e.t}`);
  if (S && vue === "agents" && !calme && e.etat === "non") { const p = S.agent(e.de); S.onde([p[0], p[1], 0]); }
  $$(".journal button").forEach((b, k) => { b.className = k < n ? "passe" : ""; b.setAttribute("aria-current", k === n); });
  $$("[data-agent]").forEach((li, k) => { li.classList.toggle("actif", k === e.de); const d = L.slice(0, n + 1).filter(x => x.de === k).at(-1); $(".dernier", li).textContent = d ? `${d.h} ${d.t}` : ""; });
  const b = $(`[data-pas="${n}"]`), g = $("#droite"); if (b && !g.matches(":hover")) { const h = b.getBoundingClientRect(), k = g.getBoundingClientRect(); g.scrollTo({ top: g.scrollTop + h.top - k.top - k.height * .4, behavior: calme ? "auto" : "smooth" }); }
}
function compare() {
  const el = $("#compare"); if (!el) return; const b = D.essais[sel], a = epingle == null ? null : D.essais[epingle];
  const L = [["Avant frais", "brut"], ["Après frais", "net"], ["Frais × 1,5", "stress"]], c = (e, k) => e ? R(e[k]) : "";
  el.innerHTML = `<div class="defile"><table><tr><th></th><th class="num">A</th><th class="num">B</th><th class="num">Écart</th></tr><tr><td>Essai</td><td class="num">${a ? a.id : "à figer"}</td><td class="num">${b.id}</td><td></td></tr>${L.map(([t, k]) => `<tr><td>${t}</td><td class="num">${c(a, k)}</td><td class="num">${c(b, k)}</td><td class="num">${a ? R(b[k] - a[k]) : ""}</td></tr>`).join("")}<tr><td>Dates</td><td class="num">${a ? nb(a.dates) : ""}</td><td class="num">${nb(b.dates)}</td><td></td></tr></table></div>
    <button class="bouton" id="epingler" aria-pressed="${epingle === sel}" style="margin-top:16px">${epingle === sel ? "Libérer A" : `Figer ${b.id} en A`}</button><p class="cle">Comparer sert à comprendre, pas à choisir le meilleur après coup : les ${D.essais.length} essais restent comptés.</p>`;
}
const COL = [["id", "Essai"], ["nom", "Variante"], ["brut", "Avant frais"], ["net", "Après frais"], ["stress", "Frais × 1,5"], ["p_brut", "p avant frais"], ["trades", "Trades"], ["dates", "Dates"]];
function lignes() { return D.essais.map((e, i) => [e, i]).filter(([e]) => filtre === "tous" || (filtre === "reel" ? e.porte === 2 : filtre === "positif" ? e.net >= 0 : e.exp === filtre)).sort(([a], [b]) => { const x = a[tri[0]], y = b[tri[0]]; return (x == null) - (y == null) || (typeof x === "string" ? -x.localeCompare(y, "fr", { numeric: true }) : x - y) * tri[1]; }); }
function cahier() {
  $$("[data-filtre]").forEach(b => b.setAttribute("aria-pressed", b.dataset.filtre === filtre));
  $("#cahier").innerHTML = `<table><thead><tr>${COL.map(([k, t]) => `<th class="${k === "id" || k === "nom" ? "" : "num"}" ${tri[0] === k ? `aria-sort="${tri[1] < 0 ? "descending" : "ascending"}"` : ""}><button data-tri="${k}">${t}${tri[0] === k ? (tri[1] < 0 ? " ↓" : " ↑") : ""}</button></th>`).join("")}</tr></thead><tbody>${lignes().map(([e, i]) => `<tr data-i="${i}" class="${i === sel ? "sel" : ""}"><td>${e.id}</td><td>${fam(e)}, ${e.nom}</td>${["brut", "net", "stress"].map(k => `<td class="num ${e[k] < 0 ? "neg" : ""}">${R(e[k])}</td>`).join("")}<td class="num">${e.p_brut == null ? "" : nb(e.p_brut, 3)}</td><td class="num">${nb(e.trades)}</td><td class="num">${nb(e.dates)}</td></tr>`).join("")}</tbody></table>`;
}
function exporte() {
  const t = ["essai;famille;variante;avant_frais_R;apres_frais_R;frais_x1_5_R;ic95_bas;ic95_haut;p_avant_frais;p_apres_frais;trades;dates", ...lignes().map(([e]) => [e.id, fam(e), e.nom, ...[e.brut, e.net, e.stress, ...e.ic, e.p_brut, e.p_net].map(v => v == null ? "" : String(v).replace(".", ",")), e.trades, e.dates].map(v => /[;"]/.test(v) ? `"${String(v).replaceAll('"', '""')}"` : v).join(";"))].join("\n");
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob(["\ufeff" + t], { type: "text/csv" })), download: "prop-desk-essais.csv" }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
const PHI = z => { const t = 1 / (1 + .2316419 * Math.abs(z)), d = .3989423 * Math.exp(-z * z / 2), p = d * t * (.3193815 + t * (-.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274)))); return z > 0 ? 1 - p : p; };
const quantile = p => { let a = -8, b = 8; for (let k = 0; k < 60; k++) { const m = (a + b) / 2; PHI(m) < p ? a = m : b = m; } return a; };
function calcule(effet) {
  if (!$("#calc")) return; if (effet) $("#c-effet").value = effet;
  const v = k => +$("#c-" + k).value, e = v("effet"), n = v("dates"), s = v("sigma"), k = v("k"), z = quantile(1 - .05 / k), p = PHI(e * Math.sqrt(n) / s - z), d = (z + .8416) * s / Math.sqrt(n);
  $("#o-effet").textContent = nb(e, 2) + " R"; $("#o-dates").textContent = nb(n); $("#o-sigma").textContent = nb(s, 2); $("#o-k").textContent = k;
  $("#puissance").textContent = `${p > .99 ? "> 99" : p < .01 ? "< 1" : nb(p * 100)} %`;
  $("#lecture").textContent = `de chances de détecter cet effet s'il existe. Il faudrait ${nb(d, 2)} R pour atteindre 80 %. ${p >= .8 ? "Le test vaut le coup." : "En l'état, un échec ne dirait rien."}`;
}
function ouvreIdee(i) {
  const e = D.idees[i], d = $("#" + e.id); calcule(e.attendu); if (S) { survol = () => { S.cell = [i, 0]; etiquette(S.noeud(i), `<b>${e.titre}</b><span>${STATUT[e.statut]}</span>`); }; }
  $$("[data-idee]").forEach(b => b.setAttribute("aria-current", +b.dataset.idee === i)); $$(".idee").forEach(x => { x.open = x === d; });
}
async function verifie() {
  const L = $$("#chaine button"), el = $("#sceau"); el.className = "sceau"; let n = 0;
  for (const [k, e] of D.registre.entries()) {
    const ok = e.precedent === (k ? D.registre[k - 1].sha : "0000000000"); L.forEach((b, j) => b.setAttribute("aria-current", j === k)); el.textContent = `Ligne ${e.n} : ${e.precedent} ${ok ? "=" : "≠"} ${k ? "ligne " + D.registre[k - 1].n : "origine"}`;
    if (S) S.cell = [k, 0]; if (!ok) { el.className = "sceau casse"; return; } n++; if (!calme) await new Promise(f => setTimeout(f, 110)); if (!el.isConnected) return;
  }
  el.className = "sceau bon"; el.textContent = `${n} liens sur ${n} intacts. Contrôle fait dans ton navigateur, sur les empreintes publiées ici.`;
}

/* ---------- Bande du bas ---------- */
function bande() {
  const b = $("#bande");
  if (vue === "labo") b.innerHTML = ETAPES.map(t => `<div><i class="jauge"></i><span>${t}</span></div>`).join("");
  else b.innerHTML = ({ essais: [["#6fd3e8", "Avant frais"], ["var(--accent)", "Après frais"], ["", "Seuil exigé : 0,08 R"]],
    marches: [["var(--accent)", "Jamais regardé"], ["color-mix(in oklab, var(--accent) 45%, #0a0b0d)", "Corrélé"], ["#5a5f6b", "Variable"], ["#a5321f", "Déjà jugé"]],
    idees: [["#fff", "Candidate"], ["var(--accent)", "Testée"], ["var(--rouge)", "Rejetée avant"], ["#6a707d", "Hors cadre"]],
    prop: [["var(--accent)", "Objectif atteint"], ["var(--rouge)", "Perte maximale"], ["", innerWidth < 900 ? "Trajets illustrés" : "Trajets illustrés, proportions simulées"]], parcours: [["", jourFr(D.jours[0][0])], ["", `${D.taille.commits} commits`], ["", jourFr(D.jours.at(-1)[0])]],
    agents: D.agents.noeuds.slice(1).map(([n], k) => [COUL[k + 1], n]),
    methode: [["", "1. Phénomène"], ["", "2. Frais"], ["", "3. Prop firm"]] })[vue].map(([c, t]) => `<div class="on">${c ? `<i class="carre" style="background:${c}"></i>` : ""}<span>${t}</span></div>`).join("");
}
function avance(s, mort) {
  const g = [0, .1, .36, .64], n = s < g[1] ? s / .1 : s < g[2] ? 1 + (s - .1) / .26 : 2 + (s - .36) / .28, fin = mort && s >= mort - .001;
  $$("#bande > div").forEach((d, k) => { const f = Math.max(0, Math.min(1, n - k)), j = d.firstChild; j.style.setProperty("--f", f.toFixed(3)); d.classList.toggle("on", f > 0); d.classList.toggle("arret", !!fin && k === (mort > .5 ? 2 : 1)); });
}

/* ---------- Étiquettes accrochées à la scène ---------- */
function poseReperes() {
  const h = $("#reperes"), P = {
    labo: [[() => S.axe(.36, S.haut ? 1.02 : .62, 0), "Phénomène", `${D.essais.filter(e => e.porte === 2).length} passent`], [() => S.axe(.64, S.haut ? .82 : .62, 0), "Frais", "0 passe"], [() => S.axe(.88, S.haut ? .82 : .62, 0), "Prop firm", "jamais atteint"]],
    essais: [[() => S.colonne(D.essais.length + .2, 0), "0", ""], [() => S.colonne(D.essais.length + .2, .08), "0,08 R", ""]],
    marches: [...Object.keys(D.contamination).map((m, z) => [() => S.cellule(-1, z), m, ""]), ...[0, 5, 10, 16].map(x => [() => S.cellule(x, -1), String(D.ans[x]), ""])],
    prop: [[() => S.ligne(S.haut ? .72 : .93, S.lim[0]), "Objectif", ""], [() => S.ligne(S.haut ? .72 : .93, 0), "Départ", ""], [() => S.ligne(S.haut ? .72 : .93, -S.lim[1]), "Perte max", ""]],
    parcours: D.jours.map(([j, n], k) => [j, n, k]).filter(x => S.haut ? pics.slice(1, 3).includes(x[2]) : pics.includes(x[2])).map(([j, n, k]) => [() => S.crete(k), jourFr(j).replace("novembre", "nov.").replace("décembre", "déc."), `${n} commit${n > 1 ? "s" : ""}`]),
    agents: D.agents.noeuds.map(([n, v], k) => [() => { const q = S.agent(k); if (k === 4) return [q[0] - (S.haut ? .26 : .3), q[1] + .03, 0]; return [q[0], q[1] - (S.haut ? .12 : .17) * (k === 5 ? 1.2 : 1), 0]; }, n, v]),
    idees: [], methode: [],
  }[vue];
  h.innerHTML = P.map(([, a, b]) => `<span style="opacity:0">${a}${b ? `<i>${b}</i>` : ""}</span>`).join("");
  reperes = P.map(([f], k) => [f, h.children[k], vue]);
}
function etiquette(p, html, fini) {
  const n = $("#note"), sc = $("#scene"); sc.classList.toggle("sans-cible", !p); if (!p) return;
  const [x, y] = S.projette(p); $("#mire").style.transform = `translate(${x}px,${y}px)`;
  if (n._h !== html) { n.innerHTML = n._h = html; n._w = n.offsetWidth; n._t = n.offsetHeight; }
  n.classList.toggle("fini", !!fini);
  const d = x > S.w * .62, X = Math.max(12, Math.min(S.w - n._w - 12, d ? x - n._w - 54 : x + 54)), Y = Math.max(12, Math.min(S.h - n._t - 80, y - n._t - 22));
  n._x = n._x == null ? X : n._x + (X - n._x) * .16; n._y = n._y == null ? Y : n._y + (Y - n._y) * .16;
  n.style.transform = `translate(${n._x}px,${n._y}px)`;
  const l = $("#lien line"), droite = n._x + n._w / 2 < x; l.setAttribute("x1", x); l.setAttribute("y1", y); l.setAttribute("x2", droite ? n._x + n._w : n._x); l.setAttribute("y2", n._y + n._t / 2);
}
function coup(e) {
  $("#coup").innerHTML = `<div class="gros">${[...(R(e.net) + " R")].map((c, k) => `<span style="--k:${k}">${c === " " ? "&nbsp;" : c}</span>`).join("")}</div><div class="pastille">après frais · arrêté ${e.porte === 2 ? "par les frais" : "au phénomène"}</div>`;
}

/* ---------- Sélection et cycle automatique ---------- */
function choisir(i, relance = true) { sel = i; if (relance) { temps = 0; frappe = false; $("#coup").innerHTML = ""; } detail(); suisListe(); }
function suivant() { rang = (rang + 1) % ordre.length; choisir(ordre[rang]); }
const DUREE = 2.5, PAUSE = 2.7;
function cycle(dt) {
  if (vue === "labo") {
    const e = D.essais[sel], mort = e.porte === 2 ? .64 : .36, d = DUREE * (e.porte === 2 ? 1.35 : 1);
    if (auto || temps < d + PAUSE) temps += dt;
    const x = Math.min(1, temps / d), s = mort * (1 - (1 - x) ** 1.6);
    S.sel = sel; S.pulse = s; avance(s, mort);
    if (x >= 1 && !frappe) { frappe = true; const p = S.fil(sel, mort), q = S.projette(p); S.onde([((q[0] / S.w) * 2 - 1) * S.demi[0], 1 - q[1] / S.h * 2, 0]); coup(e); }
    S.hov = hov ? hov[0] : -1;
    if (hov) { const [i, u] = hov, h = D.essais[i]; etiquette(S.fil(i, u), `<b>${fam(h)}</b><span>${h.nom}<br>${R(h.brut)} → ${R(h.net)} R</span>`); }
    else { etiquette(S.fil(sel, Math.max(.02, s)), `<b>${fam(e)}</b><span>${e.nom}<br>${x < 1 ? `avant frais ${R(e.brut)} R` : `après frais ${R(e.net)} R`}</span>`, x >= 1);
    $("#scene").classList.toggle("sans-cible", x >= 1 && temps < d + 2.3); }
    if (auto && temps > d + PAUSE) suivant();
  } else if (vue === "agents") {
    const L = D.agents.rejeu; if (auto) { temps += dt; if (temps > 3.4) etape((pas + 1) % L.length); }
    S.vFlux.fill(0); S.vFeu.fill(0); const e = L[pas], k = temps < 2.9 || !auto ? 1 : 0; e.liens.forEach(l => { S.vFlux[l] = k; }); S.vFeu[e.de] = k;
    survol ? survol() : etiquette(null);
  } else if (vue === "essais") {
    if (auto && !survol) { temps += dt; if (temps > 3) suivant(); }
    const e = D.essais[sel]; S.sel = sel; S.pulse = -1; etiquette(S.colonne(sel, e.net), `<b>${fam(e)}</b><span>${e.nom}<br>${R(e.brut)} → ${R(e.net)} R</span>`);
  } else { S.sel = -1; if (!survol) { S.cell = [-1, -1]; etiquette(null); } else survol(); }
}
function pointe(x, y) {
  const pres = (l, r) => { let b = null, m = r * r; l.forEach(([p, v]) => { const q = S.projette(p), d = (q[0] - x) ** 2 + (q[1] - y) ** 2; if (d < m) { m = d; b = v; } }); return b; };
  if (vue === "labo") { const l = []; D.essais.forEach((e, i) => { const f = e.porte === 2 ? .64 : .36; for (let s = .03; s <= f; s += .02) l.push([S.fil(i, s), [i, s]]); }); return pres(l, 26); }
  if (vue === "essais") { const i = Math.round((x / S.w * 2 - 1) / (2 * .88 / D.essais.length) + (D.essais.length - 1) / 2); return i >= 0 && i < D.essais.length && y > S.h * .2 && y < S.h * .82 ? i : null; }
  if (vue === "marches") { const l = []; Object.keys(D.contamination).forEach((m, z) => D.ans.forEach((a, k) => l.push([S.cellule(k, z), [k, z]]))); return pres(l, 40); }
  if (vue === "idees") return pres(D.idees.map((e, i) => [S.noeud(i), i]), 70);
  if (vue === "parcours") { let b = null, m = 40; D.jours.forEach((j, k) => { const d = Math.abs(S.projette(S.crete(k))[0] - x); if (d < m) { m = d; b = k; } }); return y > S.h * .15 && y < S.h * .8 ? b : null; }
  if (vue === "agents") return pres(D.agents.noeuds.map((n, i) => [S.agent(i), i]), 80);
  if (vue === "prop") return null;
  return pres(D.registre.map((r, n) => [S.perle(n), n]), 44);
}
function bouge(ev) {
  const r = S.c.getBoundingClientRect(), x = ev.clientX - r.left, y = ev.clientY - r.top;
  if (ev.pointerType !== "touch") S.vise = [(x / S.w - .5) * 2, (y / S.h - .5) * 2];
  if (S.mix < 1) return; const v = pointe(x, y); S.c.style.cursor = v == null ? "" : "crosshair";
  if (vue === "labo") { hov = v; if (v && ev.type === "click") { choisir(v[0]); hov = null; } return; }
  if (v == null) { survol = false; return; }
  if (vue === "agents") { const [n, , t] = D.agents.noeuds[v]; survol = () => etiquette(S.agent(v), `<b>${n}</b><span>${t}</span>`); return; }
  if (vue === "idees") { const e = D.idees[v]; if (ev.type === "click") calcule(e.attendu); S.cell = [v, 0]; survol = () => etiquette(S.noeud(v), `<b>${e.titre}</b><span>${STATUT[e.statut]}</span>`); if (ev.type === "click") { const d = $("#" + e.id); d.open = true; d.scrollIntoView({ behavior: calme ? "auto" : "smooth", block: "center" }); } return; }
  if (vue === "parcours") { const [j, n] = D.jours[v]; S.cell = [v, 0]; survol = () => etiquette(S.crete(v), `<b>${jourFr(j)}</b><span>${n} commit${n > 1 ? "s" : ""}</span>`); return; }
  if (vue === "essais") { survol = true; if (v !== sel) choisir(v); }
  else if (vue === "marches") { const [k, z] = v, m = Object.keys(D.contamination)[z]; S.cell = v; survol = () => etiquette(S.cellule(k, z), `<b>${m} ${D.ans[k]}</b><span>${NIV[D.contamination[m][k]].toLowerCase()}</span>`); const c = $("#cellule"), q = m + k; if (c && c.dataset.q !== q) { c.dataset.q = q; const l = D.contamination[m]; c.innerHTML = releve([["Marché", m], ["Année", D.ans[k]], ["Statut", NIV[l[k]]], ["Années vierges sur ce marché", l.filter(x => x === 0).length + " / 17"]]); } }
  else { const e = D.registre[v]; S.cell = [v, 0]; survol = () => etiquette(S.perle(v), `<b>Ligne ${e.n} · ${e.id}</b><span>${e.type === "prereg" ? "règle figée" : e.verdict} · ${e.sha.slice(0, 7)}</span>`); }
}

/* ---------- Prop firm : la scène rejoue le cas choisi ---------- */
function choisirCompte(c, q) {
  compte = c; risque = q; const C = D.comptes[c], x = C.cas[q], n = Math.round(x.reussite * 100);
  if (S) { S.vTaux = n / 100; S.vLim = [1, C.perte / C.cible]; }
  $$(".matrice button").forEach(b => b.setAttribute("aria-pressed", +b.dataset.c === c && +b.dataset.q === q));
  const el = $("#cas"); if (el) el.innerHTML = casProp(C, x);
  return [VUES.prop.h, `Parfois : ${n} tentative${n > 1 ? "s" : ""} sur 100 réussi${n > 1 ? "ssent" : "t"} par hasard. Compte ${C.taille}K, ${(x.risque * 100).toLocaleString("fr-FR")} % de risque par trade.`];
}
function titrer(h, p, q) {
  [["#titre", h], ["#chapo", p], ["#preuve", q]].forEach(([k, t]) => { const e = $(k); if (t == null || e.textContent === t) return; e.textContent = t; e.classList.remove("neuf"); void e.offsetWidth; e.classList.add("neuf"); });
}

/* ---------- Vues ---------- */
const oeil = new IntersectionObserver(l => l.forEach(e => { if (e.isIntersecting) { e.target.classList.add("vu"); oeil.unobserve(e.target); } }), { threshold: .12 });
function afficher() {
  const h = location.hash.slice(1); vue = VUES[h] ? h : "labo"; const V = VUES[vue];
  document.documentElement.dataset.vue = vue; survol = false; temps = 0; frappe = false; $("#coup").innerHTML = "";
  $$(".onglets a").forEach(a => a.setAttribute("aria-current", a.hash === "#" + vue ? "page" : "false"));
  hov = null; if (S) S.hov = -1; titrer(V.h, V.p || null, V.s); $("#gauche").innerHTML = RAILS[vue][0](); $("#droite").innerHTML = RAILS[vue][1]();
  const on = $(".onglets a[aria-current=page]"); on.parentNode.scrollLeft = on.offsetLeft - (innerWidth - on.offsetWidth) / 2;
  $("#commandes").classList.toggle("cache", V.f > 1 && V.f !== 7);
  if (S) { S.vers(V.f, V.c[0], V.c[1]); S.cell = [-1, -1]; S.vOff = V.o || [0, 0]; S.vFlux.fill(0); S.vFeu.fill(0); poseReperes(); }
  bande(); $("#page").innerHTML = PAGES[vue](); detail(); suisListe(); if (vue === "agents") etape(pas); if (vue === "essais") cahier(); if (vue === "idees") calcule(); if (vue === "prop") titrer(...choisirCompte(compte, risque)); $$(".bloc").forEach(b => oeil.observe(b));
}
let dernier = 0, visible = true, lents = 0, vues = 0;
function boucle(t) {
  requestAnimationFrame(boucle);
  const ecart = t - dernier; dernier = t; if (!visible || document.hidden) return;
  // Appareil lent : on allège la scène plutôt que de saccader.
  if (ecart < 200) { vues++; if (ecart > 24) lents++; if (vues >= 90) { if (lents > 45 && S.lent < 3) S.ralentit(); vues = lents = 0; } }
  const dt = Math.min(.05, ecart / 1000); S.image(dt); cycle(dt);
  dessineReperes();
}
function dessineReperes() {
  const vu = Math.max(0, (S.mix - .75) * 4);
  reperes.forEach(([f, el]) => { const [x, y] = S.projette(f()); el.style.opacity = vu; el.style.transform = `translate(${Math.min(x, S.w - 70)}px,${y}px) translate(${vue === "parcours" ? "-50%,-125%" : vue === "prop" ? "-50%,-120%" : vue === "labo" ? "-50%,-100%" : vue === "marches" ? "-50%,-50%" : vue === "agents" ? "-50%,0" : "-30%,-50%"})`; });
}
// Les phrases d'en-tête suivent les données : rien n'est écrit en dur.
let pics = [];
function phrases() {
  const n = (l, f) => l.filter(f).length, c = Object.entries(D.contamination), E = ["Zéro", "Une", "Deux", "Trois", "Quatre", "Cinq", "Six", "Sept", "Huit", "Neuf", "Dix"];
  const m = c.filter(([, l]) => l.includes(0)).map(([k]) => k), v = { N: D.essais.length, P: n(D.essais, e => e.porte === 2), Z: n(D.essais, e => e.net < 0), R: D.registre.length, F: D.familles.length, J: D.agents.rejeu.length, I: D.idees.length, C: n(D.idees, i => i.statut === "candidate"), S: Object.keys(D.sources).length,
    V: n(c.flatMap(([, l]) => l), x => x === 0), VT: c.length * D.ans.length, MV: m.length > 1 ? m.slice(0, -1).join(", ") + " et " + m.at(-1) : m[0] || "aucun marché", E: E[D.suite.length] || D.suite.length, D0: jourFr(D.debut), D1: jourFr(D.maj) };
  for (const V of Object.values(VUES)) for (const k of ["p", "s"]) V[k] = V[k].replace(/\{(\w+)\}/g, (t, x) => v[x] ?? t);
  // Repères du relief : premier jour, trois sommets assez espacés, dernier jour.
  const f = D.jours.length - 1, L = []; [...D.jours.keys()].sort((a, b) => D.jours[b][1] - D.jours[a][1]).forEach(k => { if (L.length < 3 && k > 3 && k < f - 3 && L.every(x => Math.abs(x - k) > (L.length < 2 ? 1 : 4))) L.push(k); }); pics = [0, ...L, f];
}
async function lance() {
  D = await (await fetch("data/labo.json")).json(); D.essais.forEach(e => { for (const k of ["nom", "regle"]) e[k] = e[k].replaceAll("≥ ", "≥\u00a0"); });
  phrases();
  // L'ordre du cycle alterne : un essai qui passe la première porte, puis des essais arrêtés avant.
  const a = D.essais.map((e, i) => [e, i]), p2 = a.filter(x => x[0].porte === 2).map(x => x[1]), p1 = a.filter(x => x[0].porte === 1).map(x => x[1]);
  p2.sort((x, y) => D.essais[y].brut - D.essais[x].brut); while (p1.length || p2.length) { if (p2.length) ordre.push(p2.shift()); for (let k = 0; k < 4 && p1.length; k++) ordre.push(p1.splice((k * 11 + 5) % p1.length, 1)[0]); }
  sel = ordre[0];
  $("#chiffres").innerHTML = [["Essais comptés", D.essais.length], ["Effets réels avant frais", D.essais.filter(e => e.porte === 2).length], ["Validés", 0], ["Tests du logiciel", D.tests.at(-1)[1]]].map(([t, v]) => `<div><dt>${t}</dt><dd data-v="${v}">${nb(v)}</dd></div>`).join("");
  if (!calme) $$("#chiffres dd").forEach(d => { const v = +d.dataset.v, t0 = performance.now(), f = t => { const x = Math.min(1, (t - t0) / 1300); d.textContent = nb(Math.round(v * (1 - (1 - x) ** 4))); if (x < 1) requestAnimationFrame(f); }; f(t0); });
  $("#pied").innerHTML = `<span>Données : HistData, barres d'une minute, 2010-2019. Ce sont des CFD, pas des futures.</span><span>Projet de recherche, pas un conseil en investissement. Mis à jour le ${dateFr(D.vu)}.</span>`;
  try { S = new Scene($("#toile"), D.essais, D.contamination, D.idees, D.jours, D.registre.length); } catch (e) { console.error(e); $("#scene").classList.add("sans-cible"); $("#commandes").hidden = true; }
  document.addEventListener("input", e => { if (e.target.closest("#calc")) calcule(); });
  addEventListener("hashchange", () => { afficher(); scrollTo({ top: 0, behavior: calme ? "auto" : "smooth" }); });
  const etatAuto = () => { $("#auto").textContent = auto ? "Pause" : "Lecture"; $("#auto").setAttribute("aria-pressed", auto); }; etatAuto();
  document.addEventListener("click", e => { const q = s => e.target.closest(s); let x;
    if (x = q("[data-essai]")) { choisir(+x.dataset.essai); auto = vue === "labo" ? auto : false; etatAuto(); }
    if (x = q("tr[data-i]")) { choisir(+x.dataset.i); auto = false; etatAuto(); }
    if (x = q("[data-pas]")) { auto = false; etatAuto(); etape(+x.dataset.pas); }
    if (x = q("[data-idee]")) ouvreIdee(+x.dataset.idee);
    if (x = q("[data-filtre]")) { filtre = x.dataset.filtre; cahier(); }
    if (x = q("[data-tri]")) { tri = [x.dataset.tri, tri[0] === x.dataset.tri ? -tri[1] : -1]; cahier(); }
    if (q("#epingler")) { epingle = epingle === sel ? null : sel; compare(); }
    if (q("#csv")) exporte(); if (q("#verifier")) verifie();
    const c = e.target.closest(".case"); if (c) { choisir(+c.dataset.i); auto = false; etatAuto(); }
    const m = e.target.closest(".matrice button"); if (m) { titrer(...choisirCompte(+m.dataset.c, +m.dataset.q)); if (S) scrollTo({ top: 0, behavior: calme ? "auto" : "smooth" }); } });
  afficher(); if (!S) return;
  $("#auto").onclick = () => { auto = !auto; etatAuto(); }; $("#suivant").onclick = () => { survol = false; hov = null; vue === "agents" ? etape((pas + 1) % D.agents.rejeu.length) : suivant(); };
  $("#precedent").onclick = () => etape((pas + D.agents.rejeu.length - 1) % D.agents.rejeu.length);
  $("#temps").max = D.agents.rejeu.length - 1; $("#temps").oninput = e => { auto = false; etatAuto(); etape(+e.target.value); };
  const sc = $("#scene"); sc.addEventListener("pointermove", bouge); sc.addEventListener("pointerdown", bouge); S.c.addEventListener("click", bouge); sc.addEventListener("pointerleave", () => { survol = false; hov = null; S.vise = [0, 0]; });
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; }).observe(sc);
  new ResizeObserver(() => S.taille()).observe(sc);
  window.__labo = { S, pas: d => { for (let k = 0; k < d * 20; k++) { S.image(1 / 20); cycle(1 / 20); } dessineReperes(); }, etat: () => ({ vue, sel, temps, part: S.part, lent: S.lent }) };
  requestAnimationFrame(t => { dernier = t; boucle(t); });
}
lance().catch(e => { console.error(e); $("#page").innerHTML = `<p class="vide">Les données n'ont pas pu être chargées.</p>`; });
