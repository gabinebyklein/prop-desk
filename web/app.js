"use strict";
// Prop Desk : la page ne calcule rien, elle affiche web/data/desk.json (écrit par `python -m desk site`).
// Même direction artistique que le terminal de données : barre de commande, bandeau, panneaux, graphiques canvas,
// et une salle des agents isométrique qui rejoue les vraies idées du registre.

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const MOINS = "−";
const nb = (x, d = 0) => x == null || isNaN(x) ? "–" : Number(x).toLocaleString("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d });
const signe = (x, d = 0) => (x > 0 ? "+" : x < 0 ? MOINS : "") + nb(Math.abs(x), d);
const usd = (x, s = false) => (s ? signe(x) : nb(x)) + " $";
const pct = (x, d = 1) => nb(x, d) + " %";
const ton = x => x > 0 ? "haut" : x < 0 ? "bas" : "";
const MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];
const dateFr = (j, court) => { const [y, m, d] = j.slice(0, 10).split("-").map(Number); return `${d}${d === 1 ? "er" : ""} ${MOIS[m - 1]}${court ? "" : " " + y}`; };
const court = (s, n) => (s = String(s ?? "")).length > n ? s.slice(0, n - 1).trimEnd() + "…" : s;
const clamp = (t, a = 0, b = 1) => Math.max(a, Math.min(b, t));
const ease = t => 1 - Math.pow(1 - clamp(t), 3);
const C = { gris: "#6b707a", gris2: "#9aa0aa", trait: "#16181d", trait2: "#22252c", trait3: "#33373f", blanc: "#f4f5f7", texte: "#d9dce1",
  vert: "#2fd18b", rouge: "#f2545b", cyan: "#3ee0ee", ambre: "#f5a524", orange: "#f08a4b", violet: "#c58cff" };
const SERIES = [C.cyan, C.orange, C.vert, C.violet, C.ambre];
const FAM = { orb: "range d'ouverture", donchian: "Donchian", momentum: "momentum", gap: "gap", retour: "retour à la moyenne", pile: "pile ou face" };
const DD = { statique: "fixe", fin_de_jour: "suit la clôture", intraday: "suit le flottant" };
const MONO = '"JetBrains Mono", ui-monospace, monospace';
const CODES = { CMP: "comprendre", AGC: "agence", CHL: "challenges", BOT: "bot", MET: "methode" };
const TITRES = { comprendre: "Comprendre", agence: "Agence", challenges: "Challenges", bot: "Bot", methode: "Méthode" };
let D = null, MINUTEURS = [];

/* ---------- Bulle ---------- */
const bulle = $("#bulle");
function montrer(x, y, html) {
  bulle.innerHTML = html; bulle.hidden = false;
  const r = bulle.getBoundingClientRect();
  let l = x + 14, t = y + 14;
  if (l + r.width > innerWidth - 6) l = x - r.width - 14;
  if (t + r.height > innerHeight - 6) t = y - r.height - 14;
  bulle.style.left = Math.max(6, l) + "px"; bulle.style.top = Math.max(6, t) + "px";
}
const cacher = () => { bulle.hidden = true; };

/* ---------- Scènes canvas : dessin à l'apparition, survol, redessin au redimensionnement ---------- */
let SCENES = [];
const io = new IntersectionObserver(es => es.forEach(e => { const s = e.target._scene; if (s && e.isIntersecting && s.t0 == null) s.t0 = performance.now(); }), { threshold: .15 });
function scene(c, draw, { continu = false, duree = 1100 } = {}) {
  const s = { c, draw, continu, duree, t0: null, sale: true, souris: null };
  c._scene = s; io.observe(c);
  const pos = e => { const r = c.getBoundingClientRect(); s.souris = { x: e.clientX - r.left, y: e.clientY - r.top, cx: e.clientX, cy: e.clientY }; s.sale = true; };
  c.addEventListener("pointermove", pos); c.addEventListener("pointerdown", pos);
  c.addEventListener("pointerleave", () => { s.souris = null; s.sale = true; cacher(); });
  SCENES.push(s); return s;
}
function boucle(t) {
  for (const s of SCENES) {
    if (!s.c.isConnected) continue;
    const u = s.t0 == null ? 0 : (t - s.t0) / s.duree;
    if (s.continu || s.sale || (s.t0 != null && u < 1.15)) { s.sale = false; s.draw(t, ease(u), s); }
  }
  requestAnimationFrame(boucle);
}
function toile(c) {
  const dpr = Math.min(2, devicePixelRatio || 1), w = c.clientWidth || 1, h = c.clientHeight || 1;
  if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
  const g = c.getContext("2d"); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, h);
  return { g, w, h };
}
const trait = (g, pts, coul, l = 1) => { g.beginPath(); pts.forEach(([x, y], k) => k ? g.lineTo(x, y) : g.moveTo(x, y)); g.strokeStyle = coul; g.lineWidth = l; g.stroke(); };
const joli = (y0, y1, n = 4) => { const brut = (y1 - y0) / n || 1, e = Math.pow(10, Math.floor(Math.log10(brut))), f = brut / e, pas = (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * e; return [Math.floor(y0 / pas + 1e-9) * pas, Math.ceil(y1 / pas - 1e-9) * pas, pas]; };
const echelle = (y0, y1, pas) => { const v = []; for (let y = y0; y <= y1 + pas / 2; y += pas) v.push(Math.abs(y) < pas / 1e6 ? 0 : y); return v; };

/* Courbes : séries [{nom, couleur, points: [[x, y]]}] */
function courbe(c, { series, fmtY = v => nb(v), fmtX = v => String(v), ticksX = null, zero = false, aire = false, refs = [], zones = [], limite = null, marche = false }) {
  return scene(c, (t, p, s) => {
    const { g, w, h } = toile(c);
    const M = { g: 50, d: 12, h: 12, b: 20 };
    const pts = series.flatMap(se => se.points);
    if (!pts.length) return;
    let x0 = Math.min(...pts.map(q => q[0])), x1 = Math.max(...pts.map(q => q[0]));
    let y0 = Math.min(...pts.map(q => q[1]), ...refs.map(r => r.y)), y1 = Math.max(...pts.map(q => q[1]), ...refs.map(r => r.y));
    if (zero) { y0 = Math.min(y0, 0); y1 = Math.max(y1, 0); }
    const [ya, yb, pas] = joli(y0, y1); y0 = ya; y1 = yb;
    if (x1 === x0) x1 = x0 + 1;
    const X = x => M.g + (x - x0) / (x1 - x0) * (w - M.g - M.d), Y = y => M.h + (1 - (y - y0) / (y1 - y0)) * (h - M.h - M.b);
    g.font = `9px ${MONO}`;
    zones.forEach(z => {
      const a = X(Math.max(x0, z.de)), b = X(Math.min(x1, z.a));
      g.fillStyle = z.couleur + "12"; g.fillRect(a, M.h, b - a, h - M.h - M.b);
      trait(g, [[a, M.h], [a, h - M.b]], z.couleur + "66");
      g.fillStyle = z.couleur; g.textAlign = "left"; g.fillText(z.lib, a + 6, M.h + 11);
      if (z.sous) { g.fillStyle = C.gris2; g.fillText(z.sous, a + 6, M.h + 23); }
    });
    echelle(y0, y1, pas).forEach(v => {
      g.setLineDash([2, 3]); trait(g, [[M.g, Y(v)], [w - M.d, Y(v)]], C.trait); g.setLineDash([]);
      g.fillStyle = C.gris; g.textAlign = "right"; g.fillText(fmtY(v), M.g - 6, Y(v) + 3);
    });
    if (y0 < 0 && y1 > 0) trait(g, [[M.g, Y(0)], [w - M.d, Y(0)]], C.trait3);
    g.textAlign = "center"; g.fillStyle = C.gris;
    (ticksX || [...new Set(pts.map(q => q[0]))].map(x => [x, fmtX(x)])).forEach(([x, lib]) => g.fillText(lib, X(x), h - 5));
    refs.forEach(r => {
      g.setLineDash([4, 4]); trait(g, [[M.g, Y(r.y)], [w - M.d, Y(r.y)]], r.couleur + "aa"); g.setLineDash([]);
      g.fillStyle = r.couleur; g.textAlign = "right"; g.fillText(r.lib, w - M.d - 2, Y(r.y) - 4);
    });
    g.save(); g.beginPath(); g.rect(0, 0, limite ? w : M.g + (w - M.g - M.d) * p, h); g.clip();
    series.forEach(se => {
      const q = limite ? se.points.slice(0, limite()) : se.points;
      if (!q.length) return;
      const chemin = [];
      q.forEach(([x, y], k) => { if (marche && k) chemin.push([X(x), Y(q[k - 1][1])]); chemin.push([X(x), Y(y)]); });
      if (aire || se.aire) {
        const gr = g.createLinearGradient(0, M.h, 0, h - M.b); gr.addColorStop(0, se.couleur + "40"); gr.addColorStop(1, se.couleur + "00");
        g.beginPath(); chemin.forEach(([x, y], k) => k ? g.lineTo(x, y) : g.moveTo(x, y));
        g.lineTo(chemin[chemin.length - 1][0], Y(Math.max(y0, 0))); g.lineTo(chemin[0][0], Y(Math.max(y0, 0))); g.closePath(); g.fillStyle = gr; g.fill();
      }
      if (se.pointille) g.setLineDash([4, 4]);
      trait(g, chemin, se.couleur, se.epais || 1.5); g.setLineDash([]);
      if (q.length < 20) q.forEach(([x, y]) => { g.fillStyle = "#000"; g.beginPath(); g.arc(X(x), Y(y), 3, 0, 7); g.fill(); g.strokeStyle = se.couleur; g.lineWidth = 1.4; g.stroke(); });
      if (limite) { const [x, y] = q[q.length - 1]; g.fillStyle = se.couleur; g.beginPath(); g.arc(X(x), Y(y), 4 + Math.sin(t / 200), 0, 7); g.fill(); g.font = `500 10px ${MONO}`; g.textAlign = "left"; g.fillText(fmtY(y), Math.min(X(x) + 8, w - 70), Y(y) - 8); }
    });
    g.restore();
    if (s.souris && s.souris.x > M.g - 10) {
      const xs = [...new Set(pts.map(q => q[0]))];
      let best = xs[0]; xs.forEach(x => { if (Math.abs(X(x) - s.souris.x) < Math.abs(X(best) - s.souris.x)) best = x; });
      trait(g, [[X(best), M.h], [X(best), h - M.b]], C.trait3);
      let html = `<b>${esc(fmtX(best))}</b>`;
      series.forEach(se => {
        const q = (limite ? se.points.slice(0, limite()) : se.points).find(q => q[0] === best); if (!q) return;
        g.fillStyle = se.couleur; g.beginPath(); g.arc(X(best), Y(q[1]), 3.5, 0, 7); g.fill();
        html += `<span><i style="color:${se.couleur};font-style:normal">■</i> ${esc(se.nom)} : <b style="display:inline">${esc(fmtY(q[1]))}</b></span>`;
      });
      montrer(s.souris.cx, s.souris.cy, html);
    }
  });
}

/* Barres groupées : items [{lib, titre, vals: [{nom, v, couleur}]}] */
function barres(c, { items, fmt = v => nb(v), surligne = null }) {
  return scene(c, (t, p, s) => {
    const { g, w, h } = toile(c);
    const M = { g: 50, d: 8, h: 12, b: 20 };
    const vals = items.flatMap(it => it.vals.map(v => v.v));
    const [y0, y1, pas] = joli(Math.min(0, ...vals), Math.max(0, ...vals));
    const Y = y => M.h + (1 - (y - y0) / (y1 - y0)) * (h - M.h - M.b);
    g.font = `9px ${MONO}`;
    echelle(y0, y1, pas).forEach(v => { g.setLineDash([2, 3]); trait(g, [[M.g, Y(v)], [w - M.d, Y(v)]], C.trait); g.setLineDash([]); g.fillStyle = C.gris; g.textAlign = "right"; g.fillText(fmt(v), M.g - 6, Y(v) + 3); });
    trait(g, [[M.g, Y(0)], [w - M.d, Y(0)]], C.trait3);
    const bw = (w - M.g - M.d) / items.length, k = items[0].vals.length, larg = Math.min(22, bw * .72 / k);
    const survol = s.souris ? Math.floor((s.souris.x - M.g) / bw) : null;
    items.forEach((it, i) => {
      const cx = M.g + bw * (i + .5), q = ease(clamp(p * 1.35 - i / items.length * .35));
      it.vals.forEach((v, j) => {
        const x = cx - larg * k / 2 + j * larg, ya = Y(0), yb = Y(v.v * q);
        g.globalAlpha = survol == null || survol === i ? 1 : .4;
        g.fillStyle = v.couleur; g.fillRect(x + 1, Math.min(ya, yb), larg - 2, Math.max(1, Math.abs(yb - ya)));
        g.globalAlpha = 1;
      });
      g.fillStyle = surligne === i ? C.ambre : C.gris; g.textAlign = "center";
      g.fillText(bw < 34 ? it.lib.replace(/^I0?/, "") : it.lib, cx, h - 5);
    });
    if (survol != null && items[survol]) {
      const it = items[survol];
      montrer(s.souris.cx, s.souris.cy, `<b>${esc(it.titre || it.lib)}</b>` + it.vals.map(v => `<span><i style="color:${v.couleur};font-style:normal">■</i> ${esc(v.nom)} : <b style="display:inline">${esc(fmt(v.v))}</b></span>`).join(""));
    }
  });
}

/* Petites courbes des tuiles */
function spark(c, vals, { couleur = C.cyan, type = "ligne", surligne = null } = {}) {
  return scene(c, (t, p) => {
    const { g, w, h } = toile(c);
    const lo = Math.min(...vals, type === "barres" ? 0 : Infinity), hi = Math.max(...vals);
    const Y = v => h - 2 - (v - lo) / (hi - lo || 1) * (h - 4);
    if (type === "barres") {
      const bw = w / vals.length;
      vals.forEach((v, k) => { const q = ease(clamp(p * 1.4 - k / vals.length * .4)); g.fillStyle = surligne === k ? C.ambre : couleur; g.globalAlpha = surligne == null || surligne === k ? .9 : .45; g.fillRect(k * bw + 1, Y(lo + (v - lo) * q), Math.max(1, bw - 2), h - 2 - Y(lo + (v - lo) * q)); });
      g.globalAlpha = 1; return;
    }
    const X = k => k / (vals.length - 1 || 1) * (w - 4) + 2, pts = vals.map((v, k) => [X(k), Y(v)]);
    g.save(); g.beginPath(); g.rect(0, 0, w * p, h); g.clip();
    const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, couleur + "38"); gr.addColorStop(1, couleur + "00");
    g.beginPath(); pts.forEach(([x, y], k) => k ? g.lineTo(x, y) : g.moveTo(x, y)); g.lineTo(pts[pts.length - 1][0], h); g.lineTo(pts[0][0], h); g.closePath(); g.fillStyle = gr; g.fill();
    trait(g, pts, couleur, 1.2); g.restore();
    if (p > .98) { const [x, y] = pts[pts.length - 1]; g.fillStyle = couleur; g.beginPath(); g.arc(x, y, 2, 0, 7); g.fill(); }
  });
}

/* Distance au seuil, échelle logarithmique : une ligne par idée */
function distance(c) {
  const ids = D.idees;
  return scene(c, (t, p, s) => {
    const { g, w, h } = toile(c);
    const M = { g: 42, d: 14, h: 8, b: 22 }, lx0 = -3, lx1 = 0;
    const X = v => M.g + (Math.log10(Math.max(v, 1e-3)) - lx0) / (lx1 - lx0) * (w - M.g - M.d), rh = (h - M.h - M.b) / ids.length;
    g.font = `9px ${MONO}`;
    [[.001, "0,001"], [.01, "0,01"], [.05, "0,05"], [.1, "0,1"], [1, "1"]].forEach(([v, lib]) => {
      g.setLineDash([2, 3]); trait(g, [[X(v), M.h], [X(v), h - M.b]], v === .05 ? C.trait3 : C.trait); g.setLineDash([]);
      g.fillStyle = C.gris; g.textAlign = "center"; g.fillText(lib, X(v), h - 6);
    });
    const survol = s.souris ? Math.floor((s.souris.y - M.h) / rh) : null;
    ids.forEach((i, k) => {
      const y = M.h + rh * (k + .5), m = i.construction.meilleur, sv = i.construction.seuil, q = ease(clamp(p * 1.4 - k * .03));
      const xs = X(sv), xp = xs + (X(m.p) - xs) * q, on = survol === k;
      g.fillStyle = on ? "#2fd18b26" : "#2fd18b12"; g.fillRect(M.g, y - rh * .3, xs - M.g, rh * .6);
      trait(g, [[xs, y], [xp, y]], on ? C.rouge : "#f2545b77", on ? 1.6 : 1);
      g.fillStyle = C.vert; g.fillRect(xs - 1, y - rh * .32, 2, rh * .64);
      g.fillStyle = C.rouge; g.beginPath(); g.arc(xp, y, on ? 4 : 3, 0, 7); g.fill();
      g.fillStyle = on ? C.blanc : C.gris2; g.textAlign = "right"; g.fillText(i.id, M.g - 6, y + 3);
    });
    if (survol != null && ids[survol]) {
      const i = ids[survol], m = i.construction.meilleur, sv = i.construction.seuil;
      montrer(s.souris.cx, s.souris.cy, `<b>${esc(i.id)} · ${esc(court(i.titre, 46))}</b><span>p = ${nb(m.p, 4)} · il fallait moins de ${nb(sv, 4)}</span><span>${i.construction.combinaisons} combinaisons : seuil = 5 % ÷ ${i.construction.combinaisons}</span><span>il aurait fallu un p ${nb(m.p / sv, 0)} fois plus petit</span>`);
    }
  });
}

/* ---------- Salle de l'agence : rejoue les vraies idées du registre ---------- */
function salle(c, lignes, etat, ctrl) {
  const ouv = D.idees.filter(i => i.coffre).length, nV = D.idees.filter(i => i.verdict === "validée").length;
  const BLOCS = {
    recherche: { n: "RECHERCHE", c: "RECH.", i: -1.75, j: 2.75, z: 2.6, txt: "Le chercheur (IA) choisit une famille de stratégie et écrit pourquoi elle devrait marcher, avant tout test." },
    donnees: { n: "DONNÉES 1 MIN", c: "DONNÉES", i: -1.5, j: 5.5, z: 3.2, txt: `${nb(D.donnees.barres)} barres d'une minute du Nasdaq 100, ${dateFr(D.donnees.debut)} → ${dateFr(D.donnees.fin)}.` },
    construction: { n: "CONSTRUCTION 2010-19", c: "CONSTR.", i: 2, j: 2, z: 3.2, txt: "Réglages choisis sur 2010-2019 seulement, frais compris. C'est du code : aucun agent ne peut changer un verdict." },
    hasard: { n: "PILE OU FACE", c: "HASARD", i: 1, j: -2, z: 1.8, txt: "Mêmes trades, sens tiré au hasard, 4 000 tirages. Seuil : 5 % divisé par le nombre de combinaisons essayées." },
    coffre: { n: "COFFRE 2020-26", c: "COFFRE", i: 4.75, j: -1.75, z: 2.6, coffre: true, txt: `2020 → aujourd'hui, ouvert une seule fois par idée, et seulement après la construction. Ouvertures : ${ouv}.` },
    avocat: { n: "AVOCAT", c: "AVOCAT", i: 2.5, j: 6.5, z: 2.2, txt: "L'avocat du diable (IA) cherche l'accident. Il peut retirer sa confiance, jamais repêcher une idée." },
    prop: { n: "PROP FIRMS", c: "PROP", i: 7, j: 1, z: 2, txt: "Risque & prop (code) rejoue des centaines de challenges par firme et par mise. En attente : aucune idée validée." },
    bot: { n: "BOT", c: "BOT", i: 7.25, j: -2.25, z: 1.4, txt: "L'ingénieur (code) écrit la configuration du bot pour la firme choisie. En attente : aucune idée validée." },
    memo: { n: "MÉMO", c: "MÉMO", i: 6, j: 6, z: 3, txt: "Le directeur (IA) écrit le mémo de séance et oriente la suivante." },
    registre: { n: "REGISTRE", c: "REG.", i: 7.75, j: 4.75, z: 1.2, txt: "Chaque idée y est écrite, gagnante ou non : impossible de ne montrer que la meilleure." },
  };
  const ROLES = {
    chercheur: { t: "Chercheur", coul: C.ambre, maison: "recherche" }, testeur: { t: "Testeur", coul: C.cyan, maison: "construction" },
    avocat: { t: "Avocat", coul: C.violet, maison: "avocat" }, risque: { t: "Risque", coul: C.rouge, maison: "prop", attente: true },
    ingenieur: { t: "Ingénieur", coul: C.vert, maison: "bot", attente: true }, directeur: { t: "Directeur", coul: C.orange, maison: "memo" },
  };
  const SPRITE = ["...aa...", "..aaaa..", ".bbbbbb.", ".bebbeb.", ".bbbbbb.", "..bbbb..", ".b.bb.b.", "..b..b.."];
  const SPRITE2 = ["...aa...", "..aaaa..", ".bbbbbb.", ".bebbeb.", ".bbbbbb.", "..bbbb..", "b..bb..b", ".b....b."];
  const F = 1.3, pied = b => [b.i + F + .5, b.j + F * .55];

  const seanceDe = new Map(); D.seances.forEach(s => s.idees.forEach(id => seanceDe.set(id, s)));
  const script = [];
  D.idees.forEach((i, k) => {
    const cs = i.construction, m = cs.meilleur, ok = i.verdict === "validée";
    script.push({ k, role: "chercheur", bloc: "recherche", bulle: `${i.id} · ${FAM[i.famille] || i.famille}`, log: ["ia", "CHERCHEUR", `propose ${i.id} : ${i.titre}`], d: 2400 });
    script.push({ k, role: "testeur", bloc: "construction", bulle: `${cs.combinaisons} combinaisons`, log: ["code", "TESTEUR", `${cs.combinaisons} combinaisons sur 2010-2019 · meilleure : ${nb(m.n)} trades, ${signe(m.espR, 3)} R par trade (${signe(m.espR_brut, 3)} avant frais)`], flux: "donnees", paquet: ["recherche", "construction"], d: 2700 });
    script.push({ k, role: "testeur", bloc: "hasard", bulle: `p = ${nb(m.p, 3)}`, log: ["code", "PILE OU FACE", `p = ${nb(m.p, 3)} ; il fallait moins de ${nb(cs.seuil, 4)}`], flux: "hasard", d: 2300 });
    script.push({ k, role: "testeur", bloc: "construction", bulle: ok ? "validée" : "rejetée", log: [ok ? "oui" : "non", "VERDICT", `${i.id} ${i.verdict} à l'étape « ${i.etape} »${i.coffre ? "" : " · le coffre reste fermé"}`], tampon: true, d: 2100 });
    script.push({ k, role: "avocat", bloc: "avocat", bulle: i.avocat.veto ? "veto" : "aucun veto", log: ["ia", "AVOCAT", court(i.avocat.risques[0] || i.avocat.raison, 160)], d: 2800 });
    script.push({ k, role: "testeur", bloc: "registre", bulle: `${k + 1}/${D.idees.length} au registre`, log: ["code", "REGISTRE", `${i.id} inscrite · ${k + 1} idée${k ? "s" : ""}, ${nV} validée`], paquet: ["construction", "registre"], registre: k + 1, d: 2000 });
    const s = seanceDe.get(i.id);
    if (s && s.idees[s.idees.length - 1] === i.id) {
      script.push({ k, role: "directeur", bloc: "memo", bulle: "mémo de séance", log: ["dir", "DIRECTEUR", court(s.directeur.memo.split(" : ")[0] + " : " + s.directeur.memo.split(" : ").slice(1).join(" : "), 190)], d: 3400 });
      script.push({ k, role: "directeur", bloc: "memo", bulle: "consigne suivante", log: ["dir", "DIRECTEUR", "→ " + court(s.directeur.consigne, 190)], d: 3400 });
    }
  });

  let pas = -1, tPas = 0, lecture = true, registre = 0, tampon = null, particules = [], tour = 0;
  const agents = {};
  Object.entries(ROLES).forEach(([r, o]) => { const [i, j] = pied(BLOCS[o.maison]); agents[r] = { i, j, de: null, vers: null, t0: 0 }; });
  const ecrire = a => {
    const [cls, qui, txt] = a.log, i = D.idees[a.k], div = document.createElement("div");
    div.className = cls; div.innerHTML = `<span class="gris">${esc(i.id)}</span> <b>${esc(qui)}</b> ${esc(txt)}`;
    lignes.append(div); while (lignes.children.length > 30) lignes.firstChild.remove();
  };
  function aller(k, t) {
    if (k >= script.length) { k = 0; tour++; registre = 0; const div = document.createElement("div"); div.className = "gris"; div.textContent = "— nouvelle lecture du registre —"; lignes.append(div); }
    pas = k; tPas = t; const a = script[k];
    if (a.role === "chercheur") tampon = null;
    if (a.tampon) tampon = { k: a.k, t0: t };
    if (k === 0) registre = 0;
    const ag = agents[a.role], cible = pied(BLOCS[a.bloc]);
    if (Math.hypot(ag.i - cible[0], ag.j - cible[1]) > .05) { ag.de = [ag.i, ag.j]; ag.vers = cible; ag.t0 = t; } else ag.vers = null;
    ecrire(a);
    etat.textContent = `IDÉE ${D.idees[a.k].id} · ${a.k + 1}/${D.idees.length} · ÉTAPE ${k + 1}/${script.length}`;
  }
  ctrl.pause = b => { lecture = !lecture; b.textContent = lecture ? "PAUSE" : "LECTURE"; };
  ctrl.suivante = () => { const t = performance.now(); let k = pas + 1; while (k < script.length && script[k].role !== "chercheur") k++; aller(k, t); };
  ctrl.zero = () => { lignes.innerHTML = ""; Object.entries(ROLES).forEach(([r, o]) => { const [i, j] = pied(BLOCS[o.maison]); Object.assign(agents[r], { i, j, vers: null }); }); aller(0, performance.now()); };

  return scene(c, (t, p, s) => {
    if (pas < 0) aller(0, t);
    const { g, w, h } = toile(c);
    const TW = Math.min(w / 9.9, (h - 56) / 5.5), TH = TW / 2, TZ = TH * .62, petit = TW < 56;
    const ox = w / 2 - .75 * TW, oy = (h - 5.5 * TW - 56) / 2 + 46 + 1.1 * TW;
    const iso = (i, j, z = 0) => [ox + (i - j) * TW / 2, oy + (i + j) * TH / 2 - z * TZ];
    const poly = (pts, fill, stroke) => { g.beginPath(); pts.forEach(([x, y], k) => k ? g.lineTo(x, y) : g.moveTo(x, y)); g.closePath(); g.fillStyle = fill; g.fill(); if (stroke) { g.strokeStyle = stroke; g.lineWidth = .8; g.stroke(); } };
    const a = script[pas], ag0 = agents[a.role], arrive = !ag0.vers || t - ag0.t0 > 1000;
    // sol
    poly([iso(-1.8, -2.6), iso(10, -2.6), iso(10, 7.6), iso(-1.8, 7.6)], "#0c0907", "#f08a4b22");
    for (let k = -1; k <= 10; k++) trait(g, [iso(k, -2.6), iso(k, 7.6)], "#f08a4b0f", .6);
    for (let k = -2; k <= 7; k++) trait(g, [iso(-1.8, k), iso(10, k)], "#f08a4b0f", .6);
    // parcours d'une idée
    const route = ["recherche", "construction", "hasard", "construction", "avocat", "registre", "memo"];
    g.setLineDash([3, 4]);
    for (let k = 1; k < route.length; k++) { const u = BLOCS[route[k - 1]], v = BLOCS[route[k]]; trait(g, [iso(u.i + .65, u.j + .65), iso(v.i + .65, v.j + .65)], "#f08a4b30", 1); }
    trait(g, [iso(BLOCS.construction.i + .65, BLOCS.construction.j + .65), iso(BLOCS.coffre.i + .65, BLOCS.coffre.j + .65)], "#f2545b40", 1);
    g.setLineDash([]);
    // blocs, de l'arrière vers l'avant
    const hauts = {};
    Object.entries(BLOCS).sort((x, y) => (x[1].i + x[1].j) - (y[1].i + y[1].j)).forEach(([id, b]) => {
      const z = id === "registre" ? b.z + registre * .14 : b.z, on = id === a.bloc && arrive, puls = on ? .5 + .5 * Math.sin(t / 220) : 0;
      if (on) { const [cx, cy] = iso(b.i + F / 2, b.j + F / 2, 0), gr = g.createRadialGradient(cx, cy, 0, cx, cy, TW * 1.6); gr.addColorStop(0, "#f08a4b44"); gr.addColorStop(1, "#f08a4b00"); g.fillStyle = gr; g.beginPath(); g.arc(cx, cy, TW * 1.6, 0, 7); g.fill(); }
      const pal = b.coffre ? ["#3a3f48", "#2a2e35", "#1e2127"] : on ? [`rgb(255,${200 + 30 * puls},${160 + 40 * puls})`, "#e8874e", "#c96a35"] : ["#f2a172", "#c76a36", "#9c4f26"];
      poly([iso(b.i, b.j + F), iso(b.i + F, b.j + F), iso(b.i + F, b.j + F, z), iso(b.i, b.j + F, z)], pal[1], "#00000055");
      poly([iso(b.i + F, b.j), iso(b.i + F, b.j + F), iso(b.i + F, b.j + F, z), iso(b.i + F, b.j, z)], pal[2], "#00000055");
      poly([iso(b.i, b.j, z), iso(b.i + F, b.j, z), iso(b.i + F, b.j + F, z), iso(b.i, b.j + F, z)], pal[0], "#00000044");
      for (let k = 1; k < z; k++) trait(g, [iso(b.i, b.j + F, k), iso(b.i + F, b.j + F, k), iso(b.i + F, b.j, k)], "#0000001f", .6);
      const [lx, ly] = iso(b.i + F / 2, b.j + F / 2, z); hauts[id] = [lx, ly];
      if (b.coffre) { // cadenas
        const cx = lx, cy = ly - 16, r = Math.max(4, TW * .09);
        g.strokeStyle = C.ambre; g.lineWidth = 2; g.beginPath(); g.arc(cx, cy - r * .2, r, Math.PI, 0); g.stroke();
        g.fillStyle = C.ambre; g.fillRect(cx - r * 1.3, cy - r * .2, r * 2.6, r * 2); g.fillStyle = "#000"; g.fillRect(cx - 1, cy + r * .4, 2, r * .8);
      }
      const nom = petit ? b.c : b.n;
      g.font = `600 ${petit ? 7.5 : 9}px ${MONO}`; const tw = g.measureText(nom).width + 10;
      g.fillStyle = "#0b0b0b"; g.fillRect(lx - tw / 2, ly - 7, tw, 14); g.fillStyle = b.coffre ? C.ambre : "#fff"; g.textAlign = "center"; g.fillText(nom, lx, ly + 3);
      if (b.coffre) { g.font = `${petit ? 7.5 : 8.5}px ${MONO}`; g.fillStyle = C.gris2; g.fillText(`${ouv} ouverture`, lx, ly + 18); }
      if (id === "registre") { g.font = `500 ${petit ? 8 : 9.5}px ${MONO}`; g.fillStyle = "#000"; g.fillText(`${registre}/${D.idees.length}`, lx, ly + (petit ? 14 : 17)); }
    });
    // tampon « rejetée » sur la construction
    if (tampon && D.idees[tampon.k]) {
      const u = ease((t - tampon.t0) / 280), [x, y] = hauts.construction, ok = D.idees[tampon.k].verdict === "validée";
      g.save(); g.translate(x, y - 36); g.rotate(-.18); g.scale(1.8 - .8 * u, 1.8 - .8 * u); g.globalAlpha = u;
      g.font = `700 ${petit ? 9 : 11}px ${MONO}`; const lib = ok ? "VALIDÉE" : "REJETÉE", tw = g.measureText(lib).width + 12;
      g.strokeStyle = ok ? C.vert : C.rouge; g.lineWidth = 2; g.strokeRect(-tw / 2, -9, tw, 18); g.fillStyle = ok ? C.vert : C.rouge; g.textAlign = "center"; g.fillText(lib, 0, 4);
      g.restore();
    }
    // paquet : l'idée voyage d'un bloc à l'autre
    if (a.paquet && t - tPas < 1100) {
      const u = ease((t - tPas) / 1100), [x0, y0] = hauts[a.paquet[0]], [x1, y1] = hauts[a.paquet[1]];
      const x = x0 + (x1 - x0) * u, y = y0 + (y1 - y0) * u - Math.sin(u * Math.PI) * 40;
      const gr = g.createRadialGradient(x, y, 0, x, y, 14); gr.addColorStop(0, "#ffd9bd"); gr.addColorStop(1, "#f08a4b00"); g.fillStyle = gr; g.beginPath(); g.arc(x, y, 14, 0, 7); g.fill();
      g.fillStyle = "#fff"; g.beginPath(); g.moveTo(x, y - 5); g.lineTo(x + 5, y); g.lineTo(x, y + 5); g.lineTo(x - 5, y); g.closePath(); g.fill();
      g.font = `500 9px ${MONO}`; g.fillStyle = "#ffd9bd"; g.textAlign = "center"; g.fillText(D.idees[a.k].id, x, y - 10);
    }
    if (a.paquet && a.registre && t - tPas > 1100) registre = a.registre;
    // particules : données ou tirages vers la construction
    if (a.flux && arrive && lecture && Math.random() < .45) {
      const src = BLOCS[a.flux], dst = BLOCS.construction;
      particules.push({ de: iso(src.i + .65, src.j + .65, src.z), vers: iso(dst.i + .65, dst.j + .65, dst.z), t0: t, d: 700 + Math.random() * 500, c: a.flux === "hasard" ? [62, 224, 238] : [255, 190, 140] });
    }
    particules = particules.filter(q => t - q.t0 < q.d);
    particules.forEach(q => { const u = (t - q.t0) / q.d, x = q.de[0] + (q.vers[0] - q.de[0]) * u, y = q.de[1] + (q.vers[1] - q.de[1]) * u - Math.sin(u * Math.PI) * 26; g.fillStyle = `rgba(${q.c},${1 - u})`; g.beginPath(); g.arc(x, y, 1.8, 0, 7); g.fill(); });
    // agents
    Object.entries(agents).sort((x, y) => (x[1].i + x[1].j) - (y[1].i + y[1].j)).forEach(([r, ag]) => {
      let marche = false;
      if (ag.vers) { const u = Math.min(1, (t - ag.t0) / 1000), e = ease(u); ag.i = ag.de[0] + (ag.vers[0] - ag.de[0]) * e; ag.j = ag.de[1] + (ag.vers[1] - ag.de[1]) * e; marche = u < 1; }
      const [x, y] = iso(ag.i, ag.j), px = Math.max(2, TW / 26), saut = marche ? Math.abs(Math.sin(t / 90)) * 4 : Math.sin(t / 500 + ag.i) * 1.2, coul = ROLES[r].coul;
      g.fillStyle = "#00000066"; g.beginPath(); g.ellipse(x, y, px * 4, px * 1.6, 0, 0, 7); g.fill();
      (marche && Math.floor(t / 140) % 2 ? SPRITE2 : SPRITE).forEach((ligne, l) => [...ligne].forEach((ch, k) => { if (ch === ".") return; g.fillStyle = ch === "a" ? "#fff" : ch === "e" ? "#0b0b0b" : coul; g.fillRect(x - 4 * px + k * px, y - 8 * px - saut + l * px, px, px); }));
      const actif = a.role === r;
      if (actif && !marche) {
        const txt = court(a.bulle, 30); g.font = `500 ${petit ? 9 : 10}px ${MONO}`;
        const bw = g.measureText(txt).width + 14, bx = clamp(x - bw / 2, 4, w - bw - 4), by = y - 8 * px - 30;
        g.fillStyle = "#0b0b0bdd"; g.strokeStyle = coul; g.lineWidth = 1; g.beginPath(); g.roundRect(bx, by, bw, 18, 3); g.fill(); g.stroke();
        g.fillStyle = "#fff"; g.textAlign = "center"; g.fillText(txt, bx + bw / 2, by + 12.5);
        for (let k = 0; k < 3; k++) { g.fillStyle = coul; g.globalAlpha = .3 + .7 * ((Math.floor(t / 250) % 3) === k); g.fillRect(x - 6 + k * 5, by - 7, 3, 3); } g.globalAlpha = 1;
      }
      g.font = `${petit ? 7.5 : 8.5}px Inter, sans-serif`; g.fillStyle = actif ? "#fff" : C.gris2; g.textAlign = "center"; g.fillText(ROLES[r].t, x, y + 10);
      if (ROLES[r].attente) { g.fillStyle = C.gris; g.font = `${petit ? 7 : 8}px ${MONO}`; g.fillText("en attente", x, y + 20); }
    });
    // progression
    g.fillStyle = C.trait; g.fillRect(0, h - 2, w, 2); g.fillStyle = C.ambre; g.fillRect(0, h - 2, w * (pas + clamp((t - tPas) / a.d)) / script.length, 2);
    // survol des blocs
    if (s.souris) {
      const f = Object.entries(hauts).find(([, [x, y]]) => Math.abs(s.souris.x - x) < TW * .6 && s.souris.y > y - 20 && s.souris.y < y + TZ * 4);
      if (f) montrer(s.souris.cx, s.souris.cy, `<b>${esc(BLOCS[f[0]].n)}</b><span style="white-space:normal;max-width:260px">${esc(BLOCS[f[0]].txt)}</span>`); else cacher();
    }
    if (lecture && t - tPas > a.d) aller(pas + 1, t);
  }, { continu: true });
}

/* ---------- Petits outils de page ---------- */
const compte = (v, d = 0, suf = "", pre = "") => `<span data-compte="${v}" data-dec="${d}" data-suf="${esc(suf)}" data-pre="${esc(pre)}">${pre}${nb(0, d)}${suf}</span>`;
function compteurs(r) {
  $$("[data-compte]", r).forEach(el => {
    const v = +el.dataset.compte, d = +el.dataset.dec, suf = el.dataset.suf, pre = el.dataset.pre, t0 = performance.now();
    const pas = t => { const u = ease((t - t0) / 1000); el.textContent = pre + (v < 0 ? MOINS : "") + nb(Math.abs(v) * u, d) + suf; if (u < 1 && el.isConnected) requestAnimationFrame(pas); };
    requestAnimationFrame(pas);
  });
}
function taper(el, texte, vitesse = 5) {
  let k = 0; el.classList.add("curseur");
  const pas = () => { if (!el.isConnected) return; k = Math.min(texte.length, k + vitesse); el.textContent = texte.slice(0, k); if (k < texte.length) MINUTEURS.push(setTimeout(pas, 16)); else el.classList.remove("curseur"); };
  pas();
}
const panneau = (titre, em, corps, cls = "c12", droite = "") => `<section class="panneau ${cls}"><h2><span>${titre}</span>${em ? `<em>${em}</em>` : ""}${droite ? `<b class="droite">${droite}</b>` : ""}</h2>${corps}</section>`;
const tuile = (lib, petit, val, sous, id = "") => `<div class="tuile"><div class="lib"><span>${esc(lib)}</span><small>${esc(petit)}</small></div><span class="val">${val}</span>${id ? `<canvas id="${id}"></canvas>` : ""}<span class="sous">${sous}</span></div>`;
const tete = (h1, p) => `<div class="tete"><h1>${h1}</h1><p>${p}</p></div>`;
const verdictHtml = v => `<span class="verdict ${v === "validée" ? "ok" : "non"}">${esc(v)}</span>`;
const nomCourt = n => n.startsWith("FTMO") ? n.split(" ").slice(0, 2).join(" ") : n.split(" ")[0];
const legende = series => `<div class="legende">${series.map(s => `<span><i style="background:${s.couleur}"></i>${esc(s.nom)}</span>`).join("")}</div>`;
const sources = html => { $("#sources").innerHTML = html; };

function chiffres() {
  const v = D.idees.filter(i => i.verdict === "validée").length, ouv = D.idees.filter(i => i.coffre).length;
  const ftmo = D.contrat.par_firme.find(f => f.firme === "ftmo-2step")?.meilleure;
  const frais = D.frais, premier = frais.find(f => f.an === 2012) || frais[0], dernier = frais[frais.length - 1];
  return { n: D.idees.length, v, ouv, ftmo, premier, dernier, x: premier.frais_R / dernier.frais_R };
}

function bandeau() {
  const c = chiffres(), st = D.contrat.stats;
  const items = [
    ["DONNÉES", `${nb(D.donnees.barres)} barres d'une minute · ${D.donnees.debut.slice(0, 4)} → ${D.donnees.fin.slice(0, 4)}`],
    ["IDÉES", nb(c.n)], ["VALIDÉES", nb(c.v)], ["COFFRE", `${c.ouv} ouverture`],
    ...D.contrat.par_firme.map(f => [f.nom.toUpperCase(), `pile ou face ${pct(f.meilleure.taux)} · <span class="${ton(f.meilleure.esperance)}">${usd(f.meilleure.esperance, true)}</span>`]),
    ["PILE OU FACE", `${nb(st.n)} trades · ${signe(st.espR, 3)} R par trade`],
    ["FRAIS", `${nb(D.seuils.cout)} points · ×${nb(c.x, 0)} en ${c.premier.an} vs ${c.dernier.an}`],
    ["TESTS", `${D.tests} automatiques`],
  ];
  const t = items.map(([k, v]) => `<span>${esc(k)}<b>${v}</b></span>`).join("");
  $("#bandeau").innerHTML = t + t;
  const [j, hm] = D.maj.split(" ");
  $("#maj").textContent = `MAJ ${dateFr(j, true)} · ${hm}`;
  $("#metas").innerHTML = `<b>${c.n}</b> idées <i>·</i> <b>${c.v}</b> validée <i>·</i> <b>${D.tests}</b> tests`;
}

/* ---------- Vues ---------- */
function comprendre(p) {
  const c = chiffres(), ftmo = c.ftmo, pf = D.contrat.par_firme;
  const fams = Object.keys(D.familles).filter(f => f !== "pile").map(f => D.idees.filter(i => i.famille === f).length);
  p.innerHTML = tete("Une agence d'agents IA qui construit <em>un bot pour les challenges</em> de prop firm.",
    `Des agents Claude proposent des stratégies. Du code Python les teste sur ${nb(D.donnees.seances)} séances du Nasdaq à la minute, frais compris et contre un pile ou face. Les survivantes sont réglées sur les règles exactes de FTMO, Topstep et Tradeify, puis confiées à un bot qui trade, prévient sur Discord et s'arrête au bouton. Aucun agent ne peut changer un verdict ni passer un ordre.`) + `
  <div class="grille">
    <div class="tuiles">
      ${tuile("Données", "1 min", compte(16, 0, " ans"), `${nb(D.donnees.barres)} barres · Nasdaq 100`, "s-don")}
      ${tuile("Idées testées", "registre", compte(c.n), "toutes écrites, gagnantes ou non", "s-fam")}
      ${tuile("Validées", "coffre", compte(c.v), "p de chaque idée, aucune sous son seuil", "s-p")}
      ${tuile("Ouvertures du coffre", "2020-26", compte(c.ouv), "le seuil se durcit à chaque fois", "s-seuil")}
      ${tuile("Pile ou face", "FTMO 2-Step", compte(ftmo.taux, 0, " %"), "de réussite, sans aucun avantage", "s-ftmo")}
      ${tuile("Poids des frais", `${c.premier.an} vs ${c.dernier.an}`, compte(Math.round(c.x), 0, "", "×"), "les mêmes 2 points, exprimés en R", "s-frais")}
    </div>
    ${panneau("Salle de l'agence", `rejoue les ${c.n} vraies idées du registre, dans l'ordre`, `<div class="salle"><canvas id="salle"></canvas>
      <div class="journal"><div class="jt"><span>JOURNAL</span><span id="etat" class="mono"></span></div><div class="lignes" id="lignes"></div>
      <div class="commandes"><button id="b-pause">PAUSE</button><button id="b-suiv">IDÉE SUIVANTE</button><button id="b-zero">RECOMMENCER</button></div></div></div>`, "c12", `<span class="ambre">■</span> IA <span class="cyan">■</span> code`)}
    ${panneau("Les 4 étapes d'un bot de trading, faites sérieusement", "la méthode virale « construis ton bot avec Claude », et ce qu'il a fallu ajouter pour qu'elle ne mente pas", `<div class="etapes">
      <div class="etape"><span class="n">ÉTAPE 1</span><h3>16 ans de données à la minute</h3><p>Nasdaq 100, novembre 2010 → ${dateFr(D.donnees.fin)}. Piège trouvé : la doc annonce une heure fixe, les fichiers suivent l'heure d'été. Un contrôle le vérifie année par année.</p><span class="preuve">${nb(D.donnees.seances)} séances complètes</span></div>
      <div class="etape"><span class="n">ÉTAPE 2</span><h3>Un backtest qui paie</h3><p>Entrée à la barre suivante, stop compté d'abord si stop et cible tombent dans la même minute, ${nb(D.seuils.cout)} points de frais par aller-retour, puis le double.</p><span class="preuve">même code dans le bot : vérifié par un test</span></div>
      <div class="etape"><span class="n">ÉTAPE 3</span><h3>Construire, puis tester à l'aveugle</h3><p>Réglages choisis sur 2010-2019 seulement. 2020 → aujourd'hui reste dans un coffre ouvert une fois par idée. Il faut battre un pile ou face, sur les deux périodes.</p><span class="preuve">${c.ouv} ouverture du coffre, ${c.v} validée</span></div>
      <div class="etape"><span class="n">ÉTAPE 4</span><h3>Courtier, Discord, bouton d'arrêt</h3><p>Ordres avec stop et cible (papier, Tradovate ou MT5), un message Discord à chaque événement, et un arrêt d'urgence qui solde tout.</p><span class="preuve">réel refusé sans validation</span></div>
    </div>`)}
    ${panneau("Les rôles", "trois agents IA écrivent, trois blocs de code décident ; les rôles IA ne voient jamais le coffre", `<div class="roles">
      <div class="role"><span class="tag ia">IA</span><b>Chercheur</b><p>Choisit une famille de stratégie et écrit pourquoi elle devrait marcher, avant tout test.</p></div>
      <div class="role"><span class="tag code">CODE</span><b>Testeur</b><p>Construction 2010-2019, puis coffre 2020 → aujourd'hui. Seuils écrits d'avance.</p></div>
      <div class="role"><span class="tag ia">IA</span><b>Avocat du diable</b><p>Cherche l'accident. Peut retirer sa confiance, jamais repêcher une idée.</p></div>
      <div class="role"><span class="tag code">CODE</span><b>Risque &amp; prop</b><p>Rejoue des centaines de challenges par firme et par mise.</p></div>
      <div class="role"><span class="tag code">CODE</span><b>Ingénieur</b><p>Écrit la configuration du bot pour la firme choisie.</p></div>
      <div class="role"><span class="tag ia">IA</span><b>Directeur</b><p>Écrit le mémo de séance et oriente la suivante.</p></div>
    </div>`)}
    ${panneau("Ce que l'agence a appris · 1", "", `<div class="constat"><div class="gros">${compte(ftmo.taux, 0, " %")}</div><h3>Un pile ou face passe le FTMO 2-Step</h3><p>Sans aucun avantage, avec ${pct(ftmo.risque * 100, 1)} de risque par trade, sur ${nb(ftmo.n)} tentatives décalées de 2020 à 2026. Toute stratégie doit être jugée contre ce chiffre, pas contre zéro.</p><canvas id="k-taux"></canvas></div>`, "c4")}
    ${panneau("Ce que l'agence a appris · 2", "", `<div class="constat"><div class="gros">×${compte(Math.round(c.x))}</div><h3>Les mêmes frais pèsent bien plus lourd avant 2020</h3><p>${nb(D.seuils.cout)} points valaient ${nb(c.premier.frais_R, 2)} R par trade en ${c.premier.an} (Nasdaq à ${nb(c.premier.prix)}) contre ${nb(c.dernier.frais_R, 2)} R en ${c.dernier.an}. Une stratégie « qui marche depuis 2020 » peut juste profiter de frais devenus négligeables.</p><canvas id="k-frais"></canvas></div>`, "c4")}
    ${panneau("Ce que l'agence a appris · 3", "", `<div class="constat"><div class="gros">${compte(ftmo.cout_par_compte, 0, " $")}</div><h3>Le vrai prix d'un compte FTMO 2-Step</h3><p>Le prix affiché est de 540 €, mais à pile ou face il faut en moyenne ${nb(100 / ftmo.taux, 1)} tentatives pour obtenir un compte. C'est ce chiffre qu'une stratégie doit faire baisser, pas le prix de la carte.</p><canvas id="k-cout"></canvas></div>`, "c4")}
  </div>`;
  spark($("#s-don"), D.frais.map(f => f.prix), { couleur: C.cyan });
  spark($("#s-fam"), fams, { type: "barres", couleur: C.ambre });
  spark($("#s-p"), D.idees.map(i => i.construction.meilleur.p), { type: "barres", couleur: C.rouge });
  spark($("#s-seuil"), D.idees.map(i => i.construction.seuil), { type: "barres", couleur: C.vert });
  spark($("#s-ftmo"), pf.find(f => f.firme === "ftmo-2step").toutes.slice().sort((a, b) => a.risque - b.risque).map(l => l.taux), { couleur: C.ambre });
  spark($("#s-frais"), D.frais.map(f => f.frais_R), { couleur: C.orange });
  const ctrl = {};
  salle($("#salle"), $("#lignes"), $("#etat"), ctrl);
  $("#b-pause").onclick = e => ctrl.pause(e.target); $("#b-suiv").onclick = () => ctrl.suivante(); $("#b-zero").onclick = () => ctrl.zero();
  const ix = pf.findIndex(f => f.firme === "ftmo-2step");
  barres($("#k-taux"), { items: pf.map((f, k) => ({ lib: nomCourt(f.nom), titre: f.nom, vals: [{ nom: "réussite à pile ou face", v: f.meilleure.taux, couleur: k === ix ? C.ambre : C.trait3 }] })), fmt: v => nb(v, 0) + " %", surligne: ix });
  courbe($("#k-frais"), { series: [{ nom: "frais en R", couleur: C.orange, points: D.frais.map(f => [f.an, f.frais_R]), aire: true }], fmtY: v => nb(v, 2) + " R", fmtX: v => String(v), ticksX: D.frais.filter(f => f.an % 4 === 2).map(f => [f.an, String(f.an)]) });
  barres($("#k-cout"), { items: pf.map((f, k) => ({ lib: nomCourt(f.nom), titre: f.nom, vals: [{ nom: "coût moyen d'un compte obtenu", v: f.meilleure.cout_par_compte || 0, couleur: k === ix ? C.ambre : C.trait3 }] })), fmt: v => nb(v) + " $", surligne: ix });
  sources(`<span>Données : <b>HistData</b> (Nasdaq 100 en CFD, barres d'une minute)</span><span>Règles : <b>sites officiels des firmes</b>, datés</span><span>Agents : <b>${esc(D.seances[0]?.ia || "Claude")}</b></span><span>Calculs : <b>desk/</b> (Python, ${D.tests} tests)</span><span>Ce n'est pas un conseil d'investissement.</span>`);
}

function agence(p) {
  const c = chiffres(), s = [...D.seances].reverse();
  const comb = D.idees.reduce((a, i) => a + i.construction.combinaisons, 0);
  const passe = D.idees.filter(i => i.construction.passe).length;
  p.innerHTML = tete("Registre de l'agence : <em>chaque idée, gagnante ou non</em>.",
    "Une idée rejetée reste au registre : c'est ce qui empêche de tester cent variantes et de ne montrer que la meilleure. Cliquez une ligne pour la fiche complète.") + `
  <div class="grille">
    <div class="tuiles">
      ${tuile("Idées proposées", "chercheur", compte(c.n), `${Object.keys(D.familles).length - 1} familles de stratégie`, "a-fam")}
      ${tuile("Combinaisons essayées", "construction", compte(comb), "le seuil se divise d'autant", "a-comb")}
      ${tuile("Construction passée", "2010-2019", compte(passe), `sur ${c.n} idées`)}
      ${tuile("Coffre ouvert", "2020-2026", compte(c.ouv), "jamais atteint")}
      ${tuile("Validées", "verdict", compte(c.v), "aucune ne bat le pile ou face")}
      ${tuile("Séances", "directeur", compte(D.seances.length), `coût API : ${usd(D.seances.reduce((a, x) => a + (x.cout_dollars || 0), 0))}`)}
    </div>
    ${panneau("Distance au seuil", "p de chaque idée (rouge) contre le seuil à battre (vert), échelle logarithmique", `<canvas id="g-dist" class="h280"></canvas><div class="legende"><span><i style="background:${C.vert}"></i>seuil = 5 % ÷ combinaisons</span><span><i style="background:${C.rouge}"></i>p du pile ou face</span></div>`, "c7")}
    ${panneau("Avant et après frais", "R par trade de la meilleure combinaison, 2010-2019", `<canvas id="g-frais" class="h280"></canvas>${legende([{ nom: "avant frais", couleur: C.gris2 }, { nom: "après frais", couleur: C.rouge }])}`, "c5")}
    ${panneau("Idées testées", `${c.n} idées`, `<table class="tableau"><thead><tr><th>Idée</th><th class="cache-mobile">Famille</th><th class="num cache-mobile">Combin.</th><th class="num cache-mobile">Trades</th><th class="num">R / trade</th><th>p contre seuil</th><th>Verdict</th></tr></thead>
      <tbody>${D.idees.map((i, k) => { const m = i.construction.meilleur, r = clamp(Math.log10(m.p / i.construction.seuil) / 3); return `<tr class="cliquable" tabindex="0" data-k="${k}"><td><span class="id">${esc(i.id)}</span>${esc(court(i.titre, 52))}</td><td class="cache-mobile gris2">${esc(FAM[i.famille] || i.famille)}</td><td class="num cache-mobile">${i.construction.combinaisons}</td><td class="num cache-mobile">${nb(m.n)}</td><td class="num ${ton(m.espR)}">${signe(m.espR, 3)}</td><td><span class="jauge" title="p = ${nb(m.p, 3)} · seuil ${nb(i.construction.seuil, 4)}"><i data-l="${(r * 100).toFixed(1)}"></i><u style="left:0"></u></span> <span class="mono gris">${nb(m.p, 2)}</span></td><td>${verdictHtml(i.verdict)}</td></tr>`; }).join("")}</tbody></table>
      <p class="note">Jauge : distance entre le p obtenu et le seuil, de 1 fois (à gauche) à 1 000 fois trop grand (à droite).</p>`, "c8")}
    ${panneau("Mémos du directeur", `${D.seances.length} séances`, s.map((x, k) => `<div class="memo"><span class="t">${dateFr(x.date)} · ${x.idees.join(", ")} · IA : ${esc(x.ia)}</span><p ${k === 0 ? 'id="memo0"' : ""}>${k === 0 ? "" : esc(x.directeur.memo)}</p><p class="consigne">→ ${esc(x.directeur.consigne)}</p></div>`).join(""), "c4")}
  </div>`;
  spark($("#a-fam"), Object.keys(D.familles).filter(f => f !== "pile").map(f => D.idees.filter(i => i.famille === f).length), { type: "barres", couleur: C.ambre });
  spark($("#a-comb"), D.idees.map(i => i.construction.combinaisons), { type: "barres", couleur: C.cyan });
  distance($("#g-dist"));
  barres($("#g-frais"), { items: D.idees.map(i => ({ lib: i.id, titre: `${i.id} · ${court(i.titre, 40)}`, vals: [{ nom: "avant frais", v: i.construction.meilleur.espR_brut, couleur: C.gris2 }, { nom: "après frais", v: i.construction.meilleur.espR, couleur: C.rouge }] })), fmt: v => signe(v, 2) + " R" });
  if (s[0]) taper($("#memo0"), s[0].directeur.memo, 6);
  MINUTEURS.push(setTimeout(() => $$(".jauge i", p).forEach(i => { i.style.width = i.dataset.l + "%"; }), 300));
  $$("tr.cliquable", p).forEach(tr => {
    const ouvre = () => fiche(D.idees[+tr.dataset.k]);
    tr.addEventListener("click", ouvre); tr.addEventListener("keydown", e => { if (e.key === "Enter") ouvre(); });
  });
  sources(`<span>Registre : <b>desk/registre</b></span><span>Seuils écrits avant les tests : <b>desk/validation.py</b></span><span>Pile ou face : <b>4 000 tirages</b>, mêmes trades et mêmes frais, sens au hasard</span>`);
}

function fiche(i) {
  const m = i.construction.meilleur, c = i.coffre;
  const regl = Object.entries(m.reglages).map(([k, v]) => `${k} = ${v ?? "aucune"}`).join(" · ");
  const grille = Object.entries(i.grille || {}).map(([k, v]) => `${k} : ${[].concat(v).join(", ")}`).join(" · ");
  let h = `<span class="ft">${esc(i.id)} · ${esc(FAM[i.famille] || i.famille)} · ${dateFr(i.date)}</span><h3>${esc(i.titre)}</h3>${verdictHtml(i.verdict)} <span class="ft">à l'étape ${esc(i.etape)}</span>
  <div class="kv"><div><small>Combinaisons</small><b>${i.construction.combinaisons}</b></div><div><small>Trades</small><b>${nb(m.n)}</b></div><div><small>R par trade</small><b class="${ton(m.espR)}">${signe(m.espR, 3)}</b></div>
  <div><small>Avant frais</small><b>${signe(m.espR_brut, 3)}</b></div><div><small>p pile ou face</small><b class="bas">${nb(m.p, 4)}</b></div><div><small>Seuil</small><b class="haut">${nb(i.construction.seuil, 4)}</b></div></div>
  <h4>Mécanisme · écrit avant le test</h4><p>${esc(i.mecanisme)}</p><p style="margin-top:6px">${esc(i.pourquoi_pas_hasard)}</p>
  <h4>Construction 2010-2019</h4><p>Grille : ${esc(grille)}<br>Meilleure : ${esc(regl)}</p>`;
  if (c) {
    h += `<h4>Coffre 2020 → aujourd'hui · ouverture n° ${c.ouverture}</h4><p>${nb(c.stats.n)} trades · ${signe(c.stats.espR, 3)} R par trade · frais doublés : ${signe(c.stats_frais_doubles.espR, 3)} R · p = ${nb(c.pile_ou_face.p, 4)} (seuil ${nb(c.seuil, 4)})</p><canvas id="f-coffre"></canvas>`;
  } else h += `<h4>Coffre 2020 → aujourd'hui</h4><p>Fermé : l'idée n'a pas passé la construction, donc ses résultats récents n'ont jamais été regardés.</p>`;
  if (i.raisons?.length) h += `<h4>Raisons du verdict</h4><ul>${i.raisons.map(r => `<li>${esc(r)}</li>`).join("")}</ul>`;
  h += `<h4>Avocat du diable${i.avocat.veto ? " · veto" : ""}</h4><ul>${i.avocat.risques.map(r => `<li>${esc(r)}</li>`).join("")}</ul><p style="margin-top:6px">${esc(i.avocat.raison)}</p>`;
  $("#fiche-corps").innerHTML = h;
  $("#fiche").classList.add("ouverte"); $("#fiche").setAttribute("aria-hidden", "false"); $("#voile").classList.add("on"); $("#fiche").scrollTop = 0;
  if (c) courbe($("#f-coffre"), { series: [{ nom: "R cumulés", couleur: C.ambre, points: c.courbe.map(([d, v], k) => [k, v]) }], fmtY: v => signe(v) + " R", ticksX: [] });
}
const fermerFiche = () => { $("#fiche").classList.remove("ouverte"); $("#fiche").setAttribute("aria-hidden", "true"); $("#voile").classList.remove("on"); };

function challenges(p) {
  const pf = D.contrat.par_firme, st = D.contrat.stats, rg = D.contrat.reglages;
  const tri = f => f.toutes.slice().sort((a, b) => a.risque - b.risque);
  const taux = pf.map((f, k) => ({ nom: f.nom, couleur: SERIES[k], points: tri(f).map(l => [l.risque * 100, l.taux]) }));
  const esp = pf.map((f, k) => ({ nom: f.nom, couleur: SERIES[k], points: tri(f).map(l => [l.risque * 100, l.esperance]) }));
  const ticks = [...new Set(pf.flatMap(f => f.toutes.map(l => l.risque)))].sort((a, b) => a - b).map(r => [r * 100, nb(r * 100, 2)]);
  p.innerHTML = tete("Ce que vaut un challenge, <em>sans aucun avantage</em>.",
    `Un trader qui joue à pile ou face (un trade par jour à ${String(Math.floor(rg.heure / 60)).padStart(2, "0")}:${String(rg.heure % 60).padStart(2, "0")}, sens tiré au hasard, stop à ${nb(rg.stop_atr, 2)} × l'ATR quotidien, cible à ${nb(rg.cible, 0)} R), rejoué sur des centaines de tentatives décalées de 2020 à 2026 avec les règles exactes de chaque firme, puis 63 séances de compte financé et ses retraits. C'est la barre que toute stratégie doit dépasser.`) + `
  <div class="grille">
    <div class="tuiles">
      ${pf.map((f, k) => tuile(f.nom, `${pct(f.meilleure.risque * 100, 2)} risque`, compte(f.meilleure.taux, 1, " %"), `espérance <span class="${ton(f.meilleure.esperance)}">${usd(f.meilleure.esperance, true)}</span> par tentative`, `c-f${k}`)).join("")}
      ${tuile("Le trader pile ou face", "contrat", compte(st.gagnants, 0, " %"), `de gagnants · ${nb(st.n)} trades, ${nb(st.par_an)} par an`)}
      ${tuile("Son avantage", "R par trade", `<span class="${ton(st.espR)}">${signe(st.espR, 3)}</span>`, `facteur de profit ${nb(st.pf, 2)} · t = ${nb(st.t, 1)}`)}
    </div>
    ${panneau("Réussite selon la mise", "part des tentatives qui passent, par risque par trade (%)", `<canvas id="g-taux" class="h280"></canvas>${legende(taux)}`, "c6")}
    ${panneau("Espérance par tentative", "retraits moyens − frais moyens, en dollars", `<canvas id="g-esp" class="h280"></canvas>${legende(esp)}`, "c6")}
    ${panneau("Meilleure mise par firme", "classées par espérance ; « sautés » = trades impossibles (moins d'un micro), « plafonnés » = bloqués par le plafond de contrats", `<table class="tableau">
      <thead><tr><th>Firme</th><th class="num">Risque</th><th class="num">Réussite</th><th class="num cache-mobile">Séances (méd.)</th><th class="num cache-mobile">Frais moyens</th><th class="num cache-mobile">Coût d'un compte</th><th class="num">Espérance</th><th class="num cache-mobile">Sautés / plafonnés</th></tr></thead>
      <tbody>${pf.slice().sort((a, b) => b.meilleure.esperance - a.meilleure.esperance).map(f => { const m = f.meilleure; return `<tr><td>${esc(f.nom)}</td><td class="num">${pct(m.risque * 100, 2)}</td><td class="num">${pct(m.taux)}</td><td class="num cache-mobile">${m.seances_med ?? "–"}</td><td class="num cache-mobile">${usd(m.cout_moyen)}</td><td class="num cache-mobile">${m.cout_par_compte ? usd(m.cout_par_compte) : "–"}</td><td class="num ${ton(m.esperance)}">${usd(m.esperance, true)}</td><td class="num cache-mobile">${pct(m.sautes)} / ${pct(m.plafonnes)}</td></tr>`; }).join("")}</tbody></table>
      <p class="note">Lecture : l'espérance positive ne vient pas d'un talent mais de l'asymétrie du contrat (la firme encaisse les pertes au-delà du plancher, le trader garde 80 à 90 % des gains). Hypothèses : retraits au plus tôt selon les règles de paiement, 63 séances de compte financé, aucun impôt. Ce n'est pas un conseil d'achat.</p>`)}
    ${panneau("Les règles simulées", "lues sur les sites officiels ; Apex et Lucid sont écartés (pages officielles inaccessibles ou prix non publiés)", `<div class="firmes">${D.regles.map(r => `<div class="firme"><h3>${esc(r.nom)} <small>${esc(r.plan)}</small></h3>
      <div class="l">Prix<b>${esc(r.prix_affiche)}</b></div>
      <div class="l">Objectif<b>${r.cibles.map(c => usd(c)).join(" puis ")}</b></div>
      <div class="l">Perte maximale<b>${usd(r.perte_max)} · ${DD[r.dd]}${r.dd_blocage != null ? ", bloquée" : ""}</b></div>
      <div class="l">Perte du jour<b>${r.perte_jour ? usd(r.perte_jour) : "aucune"}</b></div>
      <div class="l">Consistance<b>${r.consistance ? "meilleur jour ≤ " + pct(r.consistance * 100, 0) : "aucune"}</b></div>
      <div class="l">Jours minimum<b>${r.jours_min || "aucun"}</b></div>
      <div class="l">Contrats max<b>${r.contrats_max ? r.contrats_max + " minis" : "non publié"}</b></div>
      <div class="l">Part du trader<b>${pct(r.partage * 100, 0)}</b></div>
      <p class="src">Lu le ${esc(r.verifie_le)} · ${r.sources.map(u => u.startsWith("http") ? `<a href="${esc(u.split(" ")[0])}" rel="noopener" target="_blank">${esc(u.replace(/^https?:\/\//, "").split("/")[0])}</a>` : esc(u)).join(" · ")}</p>
      ${r.notes ? `<p class="src">${esc(r.notes)}</p>` : ""}</div>`).join("")}</div>`)}
  </div>`;
  pf.forEach((f, k) => spark($(`#c-f${k}`), tri(f).map(l => l.taux), { couleur: SERIES[k] }));
  courbe($("#g-taux"), { series: taux, fmtY: v => nb(v, 0) + " %", fmtX: v => pct(v, 2) + " de risque par trade", ticksX: ticks, zero: true });
  courbe($("#g-esp"), { series: esp, fmtY: v => signe(v) + " $", fmtX: v => pct(v, 2) + " de risque par trade", ticksX: ticks });
  sources(`<span>Simulation : <b>desk/prop</b>, ${nb(pf.reduce((a, f) => a + f.meilleure.n, 0))} tentatives pour les meilleures mises</span><span>Contrat du ${dateFr(D.contrat.date)}</span><span>Règles lues sur les <b>sites officiels</b></span><span>Ce n'est pas un conseil d'achat.</span>`);
}

function bot(p) {
  const b = D.bot, c = b.config, r = D.regles.find(x => x.id === c.firme) || D.regles[0];
  const flux = []; b.jours.forEach(j => { flux.push({ jour: j.date }); (j.messages.length ? j.messages : ["Aucun signal."]).forEach(m => flux.push({ m })); });
  const lire = s => { const x = /gain du challenge ([+−-]?)\s*([\d\s  ]+) \$/.exec(s); return x ? (x[1] === "−" || x[1] === "-" ? -1 : 1) * +x[2].replace(/\D/g, "") : null; };
  const gains = [[0, 0]]; flux.forEach(f => { const v = f.m && lire(f.m); if (v != null) gains.push([gains.length, v]); });
  const h = rg => `${String(Math.floor(rg / 60)).padStart(2, "0")}:${String(rg % 60).padStart(2, "0")}`;
  p.innerHTML = tete("Le bot : <em>la mécanique, pas un gain</em>.",
    "Il lit une barre par minute, demande le signal à la stratégie, calcule le nombre de contrats avec les règles de la firme, envoie l'ordre avec son stop et sa cible, et prévient sur Discord. Le bot ci-dessous trade à pile ou face, exprès.") + `
  <div class="grille">
    ${panneau("Ce que Discord a reçu", `rejeu des ${b.jours.length} dernières séances`, `<div class="discord"><div class="canal"><span class="gris">#</span><b>trades</b><span class="gris">· ${esc(r.nom)} ${esc(r.plan)} · ${esc(c.instrument)} · papier</span></div><div class="fil" id="fil"></div><div class="ecrit" id="ecrit"></div></div>
      <div class="commandes"><button id="b-rejouer">REJOUER</button><button id="b-tout">TOUT AFFICHER</button></div>`, "c7")}
    ${panneau("Le challenge, trade par trade", `gain du challenge ${usd(b.gain, true)} sur ${b.jours.length} séances`, `<canvas id="g-gain" class="h280"></canvas>
      <div class="config" style="margin-top:10px">
        <div>Firme<b>${esc(r.nom)} ${esc(r.plan)}</b></div><div>Instrument<b>${esc(c.instrument)}</b></div>
        <div>Stratégie<b>${esc(FAM[c.famille] || c.famille)}</b></div><div>Validée<b class="${c.valide ? "haut" : "bas"}">${c.valide ? "oui" : "non : papier seulement"}</b></div>
        <div>Risque par trade<b>${pct(c.risque * 100, 2)}</b></div><div>Taille<b>${esc(c.mode_taille)}</b></div>
        <div>Entrée<b>${h(c.reglages.heure)}</b></div><div>Stop · cible<b>${nb(c.reglages.stop_atr, 2)} × ATR · ${nb(c.reglages.cible, 0)} R</b></div>
        <div>Arrêt du jour<b>${pct(c.garde_fous.arret_jour * 100, 0)} de la perte du jour</b></div><div>Arrêt à l'objectif<b>${c.garde_fous.arret_objectif ? "oui" : "non"}</b></div>
      </div>`, "c5")}
    ${panneau("Garde-fous", "vérifiés avant chaque barre, dans cet ordre", `<ol class="garde">
      <li><span><b>Bouton d'arrêt.</b> Ordres annulés, position soldée, message Discord, bot arrêté. Il ne repart pas seul.</span><i class="voyant"></i></li>
      <li><span><b>Règle de la firme enfreinte.</b> Le bot tient le compte avec le même moteur que le simulateur : flottant compris.</span><i class="voyant"></i></li>
      <li><span><b>Objectif atteint.</b> Plus aucun trade : on ne risque pas un challenge gagné.</span><i class="voyant"></i></li>
      <li><span><b>Journée coupée.</b> Après 50 % de la perte maximale du jour, ou après un jour assez gros pour casser la règle de consistance.</span><i class="voyant"></i></li>
      <li><span><b>Compte au bord du plancher.</b> Si l'on ne peut plus risquer la moitié de la mise normale, le bot s'arrête au lieu de rétrécir sans fin.</span><i class="voyant"></i></li>
      <li><span><b>Pas de réel sans validation.</b> Un bot dont la stratégie n'a pas passé le coffre ne tourne qu'en papier.</span><i class="voyant"></i></li>
    </ol>
    <div class="arret"><span class="rond" aria-hidden="true">STOP</span><p>Le bouton d'arrêt : <code>python -m desk stop</code> (ou Ctrl+C). C'est la seule protection quand tout le reste a raté.</p></div>`, "c7")}
    ${panneau("Lancer le bot", "", `<pre class="bloc-code"><span class="c"># rejouer les 5 dernières séances, en papier</span>
python -m desk bot --jours 5

<span class="c"># en direct, en papier (flux Yahoo retardé)</span>
python -m desk bot --direct

<span class="c"># en réel : seulement une stratégie validée</span>
python -m desk bot --config bots/&lt;idée&gt;/bot.toml \\
  --reel tradovate

<span class="c"># le bouton d'arrêt</span>
python -m desk stop</pre>
    <p class="note">Les branchements Tradovate (Topstep, Tradeify) et MT5 (FTMO) suivent la documentation officielle mais n'ont pas été testés avec un vrai compte. En réel, le papier tourne en parallèle et tient le compte des règles.</p>`, "c5")}
  </div>`;
  let vus = 1;
  courbe($("#g-gain"), { series: [{ nom: "gain du challenge", couleur: C.ambre, points: gains, aire: true }], fmtY: v => signe(v) + " $", fmtX: v => v ? `après le trade ${v}` : "départ", ticksX: gains.filter(([x]) => x % 2 === 0).map(([x]) => [x, x ? "T" + x : "0"]), refs: [{ y: r.cibles[0], lib: `objectif ${usd(r.cibles[0], true)}`, couleur: C.vert }, { y: -r.perte_max, lib: `perte maximale de départ ${usd(-r.perte_max, true)}`, couleur: C.rouge }], limite: () => vus, marche: true });
  const fil = $("#fil"), ecrit = $("#ecrit"), g = $("#g-gain")._scene;
  let k = 0;
  const ajouter = f => {
    if (f.jour) { const d = document.createElement("div"); d.className = "jour"; d.textContent = dateFr(f.jour).toUpperCase(); fil.append(d); }
    else { const d = document.createElement("div"); d.className = "msg"; d.innerHTML = `<span class="ava">PD</span><div><div class="nom">Prop Desk Bot<span>#trades</span></div><div class="txt">${esc(f.m)}</div></div>`; fil.append(d); if (lire(f.m) != null) { vus++; g.sale = true; } }
    while (fil.children.length > 40) fil.firstChild.remove();
  };
  const suivant = () => {
    if (!fil.isConnected || k >= flux.length) { ecrit.innerHTML = ""; return; }
    const f = flux[k++];
    if (f.jour) { ajouter(f); MINUTEURS.push(setTimeout(suivant, 350)); return; }
    ecrit.innerHTML = "<span></span><span></span><span></span> Prop Desk Bot écrit…";
    MINUTEURS.push(setTimeout(() => { ecrit.innerHTML = ""; ajouter(f); MINUTEURS.push(setTimeout(suivant, 420)); }, 520));
  };
  const rejouer = () => { MINUTEURS.forEach(clearTimeout); MINUTEURS = []; fil.innerHTML = ""; k = 0; vus = 1; g.sale = true; suivant(); };
  $("#b-rejouer").onclick = rejouer;
  $("#b-tout").onclick = () => { MINUTEURS.forEach(clearTimeout); MINUTEURS = []; while (k < flux.length) ajouter(flux[k++]); ecrit.innerHTML = ""; g.sale = true; };
  MINUTEURS.push(setTimeout(suivant, 700));
  sources(`<span>Rejeu : <b>python -m desk bot --jours ${b.jours.length}</b></span><span>Règles : <b>${esc(r.nom)} ${esc(r.plan)}</b>, lues le ${esc(r.verifie_le)}</span><span>Stratégie : <b>pile ou face</b>, exprès</span>`);
}

function methode(p) {
  const f = D.frais, s = D.seuils, ouv = D.idees.filter(i => i.coffre).length;
  const c0 = +D.donnees.construction[0].slice(0, 4), c1 = +D.donnees.construction[1].slice(0, 4), k0 = +D.donnees.coffre[0].slice(0, 4), k1 = +D.donnees.coffre[1].slice(0, 4);
  p.innerHTML = tete("Méthode et limites : <em>les seuils sont écrits avant les tests</em>.",
    "Ils sont dans le code (desk/validation.py). Ni un agent, ni le directeur, ni moi ne pouvons les changer après coup.") + `
  <div class="grille">
    ${panneau("Deux périodes qui ne se touchent pas", `Nasdaq 100, ouverture médiane par année · ${nb(D.donnees.seances)} séances`, `<canvas id="g-chrono" class="h240"></canvas>`)}
    ${panneau("Ce qu'une idée doit passer", "", `<div class="portes">
      <div class="porte"><span class="n cyan">PORTE 1 · CONSTRUCTION ${c0}-${c1}</span><h3>Battre le hasard en cherchant</h3><ul>
        <li>Au moins ${s.n_min} trades.</li>
        <li>Battre le pile ou face (mêmes trades, sens tiré au hasard, 4 000 tirages) avec p &lt; ${nb(s.seuil, 2)} divisé par le nombre de combinaisons essayées.</li>
        <li>Gagner avant frais.</li></ul></div>
      <div class="porte"><span class="n ambre">PORTE 2 · COFFRE ${k0} → ${k1}</span><h3>Survivre à l'aveugle</h3><ul>
        <li>Ouvert une fois par idée, et seulement après la construction (${ouv} ouverture à ce jour).</li>
        <li>Gain par trade positif avec ${nb(s.cout)} points de frais, et encore avec ${nb(2 * s.cout)}.</li>
        <li>Battre le pile ou face avec p &lt; ${nb(s.seuil, 2)} divisé par le nombre d'ouvertures depuis le début.</li>
        <li>Au moins ${s.annees_positives} années positives.</li></ul></div>
    </div>
    <div class="texte" style="margin-top:10px"><p><b>Pourquoi le pile ou face ne dépend pas des frais.</b> Chaque tirage paie les mêmes frais que la stratégie : seul le sens change. C'est le bon juge sur ${c0}-${c1}, où les frais écrasent tout.</p>
    <p><b>Le bot = le backtest.</b> Un test rejoue 30 séances avec le bot en papier et vérifie que chaque trade donne exactement le même résultat que le backtest. Un autre vérifie qu'aucune stratégie ne lit une barre qu'elle n'aurait pas encore vue en direct.</p></div>`, "c7")}
    ${panneau("Le piège des frais", `${nb(s.cout)} points, exprimés en R sur un stop de 0,15 × ATR, année par année`, `<canvas id="g-frais" class="h280"></canvas>`, "c5")}
    ${panneau("Limites, dites franchement", "", `<div class="texte">
      <p>Les données gratuites (HistData, indice Nasdaq 100 en CFD) ne sont pas celles d'un contrat à terme : écart achat/vente et glissement sont des hypothèses (${nb(s.cout)} points, testées à ${nb(2 * s.cout)}).</p>
      <p>Les retraits du compte financé sont modélisés d'après les règles publiées (cycles, plafonds, part du trader) sur 63 séances ; les firmes changent leurs règles souvent : chaque fichier de règles porte sa date de lecture et ses sources.</p>
      <p>Apex et Lucid ne sont pas simulés : pages officielles inaccessibles ou prix non publiés. Plutôt rien qu'un chiffre inventé.</p>
      <p>Les branchements MT5 et Tradovate n'ont pas été testés avec un vrai compte. Rien ici n'est un conseil d'investissement.</p></div>`)}
  </div>`;
  courbe($("#g-chrono"), { series: [{ nom: "Nasdaq 100", couleur: C.blanc, points: f.map(x => [x.an, x.prix]), epais: 1.4 }], fmtY: v => nb(v), fmtX: v => String(v),
    ticksX: f.filter(x => x.an % 2 === 0).map(x => [x.an, String(x.an)]),
    zones: [{ de: c0, a: c1 + .5, couleur: C.cyan, lib: `CONSTRUCTION ${c0}-${c1}`, sous: "réglages choisis ici" }, { de: k0 - .5, a: k1 + .5, couleur: C.ambre, lib: `COFFRE ${k0}-${k1}`, sous: `${ouv} ouverture` }] });
  courbe($("#g-frais"), { series: [{ nom: "frais en R", couleur: C.orange, points: f.map(x => [x.an, x.frais_R]), aire: true }], fmtY: v => nb(v, 2) + " R", fmtX: v => String(v), ticksX: f.filter(x => x.an % 2 === 0).map(x => [x.an, String(x.an)]) });
  sources(`<span>Seuils : <b>desk/validation.py</b></span><span>Frais : <b>${nb(s.cout)} points</b> par aller-retour, testés à ${nb(2 * s.cout)}</span><span>Données : <b>HistData</b></span>`);
}

/* ---------- Navigation et barre de commande ---------- */
const VUES = { comprendre, agence, challenges, bot, methode };
function afficher() {
  const id = VUES[location.hash.slice(1)] ? location.hash.slice(1) : "comprendre";
  MINUTEURS.forEach(clearTimeout); MINUTEURS = []; SCENES = []; cacher();
  $$(".onglets a").forEach(a => a.setAttribute("aria-current", a.getAttribute("href") === "#" + id ? "page" : "false"));
  $("#section").textContent = TITRES[id];
  const page = $("#page");
  VUES[id](page);
  $$(".panneau, .tuile", page).forEach((el, k) => { el.style.animationDelay = Math.min(k * 45, 700) + "ms"; });
  compteurs(page);
  window.scrollTo(0, 0);
}
function commande(q) {
  q = q.trim().toUpperCase(); if (!q) return false;
  if (CODES[q]) { location.hash = CODES[q]; return true; }
  const v = Object.values(CODES).find(x => x.toUpperCase().startsWith(q) && q.length >= 3); if (v) { location.hash = v; return true; }
  const n = q.replace(/^I/, ""), idee = /^\d+$/.test(n) && D.idees.find(i => i.id === "I" + n.padStart(3, "0"));
  if (idee) { fiche(idee); return true; }
  if (/FTMO|TOPSTEP|TRADEIFY|PROP|FIRM/.test(q)) { location.hash = "challenges"; return true; }
  if (/DISCORD|STOP/.test(q)) { location.hash = "bot"; return true; }
  return false;
}
$("#cmd").addEventListener("keydown", e => {
  if (e.key !== "Enter") return;
  const ok = commande(e.target.value), cmd = e.target.closest(".cmd");
  if (ok) { e.target.value = ""; e.target.blur(); } else { cmd.classList.remove("erreur"); void cmd.offsetWidth; cmd.classList.add("erreur"); }
});
addEventListener("keydown", e => {
  if (e.key === "Escape") fermerFiche();
  if (e.key === "/" && document.activeElement !== $("#cmd")) { e.preventDefault(); $("#cmd").focus(); }
});
$("#fiche .fermer").addEventListener("click", fermerFiche);
$("#voile").addEventListener("click", fermerFiche);

function horloge() {
  const f = tz => new Date().toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit", second: "2-digit", timeZone: tz });
  $("#horloge").textContent = `NY ${f("America/New_York")} · PARIS ${f("Europe/Paris")}`;
}
const hauteur = () => document.documentElement.style.setProperty("--haut-barre", $(".barre").offsetHeight + "px");
let delai; addEventListener("resize", () => { hauteur(); clearTimeout(delai); delai = setTimeout(() => SCENES.forEach(s => { s.sale = true; }), 80); });

fetch("data/desk.json").then(r => r.json()).then(d => {
  D = d;
  bandeau(); hauteur(); horloge(); setInterval(horloge, 1000);
  afficher();
  addEventListener("hashchange", afficher);
  requestAnimationFrame(boucle);
}).catch(e => { console.error(e); $("#page").innerHTML = `<p class="vide">Données introuvables : lancez <code>python -m desk site</code>.</p>`; });
