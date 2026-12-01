// Moteur de « Mon challenge » : lit l'export du pont MT5, mesure la façon de trader, et rejoue des milliers
// de suites possibles avec les règles exactes de la firme pour trouver la mise qui maximise la réussite.
// La classe Etat est le portage JavaScript de desk/regles.py : tests/test_moteur.py vérifie qu'elles
// donnent le même résultat, trade par trade. Tout tourne dans le navigateur : rien ne quitte l'ordinateur.
(function (racine) {
  "use strict";

  class Etat {
    constructor(c) {
      this.c = c;
      this.solde = c.taille; this.haut = c.taille; this.plancher = c.taille - c.perte_max; this.debut_jour = c.taille;
      this.mort = false; this.raison = ""; this.coupe_jour = false;
    }
    get blocage() { return this.c.dd_blocage == null ? Infinity : this.c.taille + this.c.dd_blocage; }
    depuis(solde, debutJour, haut) {          // reprendre un compte en cours
      this.solde = solde; this.debut_jour = debutJour ?? solde;
      if (this.c.dd !== "statique") { this.haut = Math.max(this.haut, haut ?? solde); this.plancher = Math.max(this.plancher, Math.min(this.haut - this.c.perte_max, this.blocage)); }
      return this;
    }
    nouvelle_journee() { this.debut_jour = this.solde; this.coupe_jour = false; }
    marge() {
      let m = this.solde - this.plancher;
      if (this.c.perte_jour != null) m = Math.min(m, this.solde - (this.debut_jour - this.c.perte_jour));
      return m;
    }
    _meurt(r) { this.mort = true; this.raison = r; return false; }
    trade(gain, pire, meilleur, rechute) {
      const bas = this.solde + pire, c = this.c;
      if (bas <= this.plancher) return this._meurt("perte maximale");
      if (c.perte_jour != null && bas <= this.debut_jour - c.perte_jour) {
        if (c.perte_jour_eliminatoire !== false) return this._meurt("perte maximale du jour");
        this.solde = this.debut_jour - c.perte_jour; this.coupe_jour = true; return true;
      }
      if (c.dd === "intraday") {
        const pic = this.solde + meilleur;
        if (pic > this.haut) {
          this.haut = pic;
          const nouveau = Math.min(pic - c.perte_max, this.blocage);
          if (nouveau > this.plancher) { this.plancher = nouveau; if (pic - rechute <= this.plancher) return this._meurt("perte maximale (suivi intraday)"); }
        }
      }
      this.solde += gain;
      if (c.dd === "intraday" && this.solde > this.haut) { this.haut = this.solde; this.plancher = Math.max(this.plancher, Math.min(this.haut - c.perte_max, this.blocage)); }
      return true;
    }
    fin_journee() {
      if (this.c.dd === "fin_de_jour" && this.solde > this.haut) { this.haut = this.solde; this.plancher = Math.max(this.plancher, Math.min(this.haut - this.c.perte_max, this.blocage)); }
    }
  }

  const mediane = a => { if (!a.length) return null; const s = [...a].sort((x, y) => x - y), k = s.length >> 1; return s.length % 2 ? s[k] : (s[k - 1] + s[k]) / 2; };
  const jourDe = t => String(t).slice(0, 10).replace(/\./g, "-");

  /* Export du pont MT5 → compte, trades fermés, jours */
  function lire(brut) {
    const ops = (brut.operations || []).slice().sort((a, b) => String(a.temps).localeCompare(String(b.temps)));
    const depots = ops.filter(o => o.genre === "solde");
    const taille = depots.length ? depots[0].profit : brut.solde;
    const ouvertes = new Set((brut.positions || []).map(p => p.id));
    const pos = new Map();
    const aujourdhui = jourDe(brut.genere);
    let bal = 0, debutJour = null;
    const courbe = [];
    ops.forEach(o => {
      if (debutJour == null && jourDe(o.temps) >= aujourdhui) debutJour = bal;
      const net = o.genre === "solde" ? o.profit : (o.profit || 0) + (o.commission || 0) + (o.swap || 0) + (o.frais || 0);
      bal += net;
      if (o.genre === "solde") { if (!courbe.length) courbe.push({ temps: o.temps, solde: bal }); return; }
      if (o.genre === "autre") return;
      let p = pos.get(o.position);
      if (!p) pos.set(o.position, p = { id: o.position, symbole: o.symbole, sens: 0, ouverture: null, fermeture: null, net: 0, risque: 0, volume: 0 });
      p.net += net;
      if (o.genre === "entree") { p.sens = p.sens || o.sens; p.ouverture = p.ouverture || o.temps; p.risque += o.risque || 0; p.volume += o.volume; }
      else { p.fermeture = o.temps; if (!ouvertes.has(o.position)) courbe.push({ temps: o.temps, solde: bal }); }
    });
    if (debutJour == null) debutJour = bal;
    const trades = [...pos.values()].filter(p => p.fermeture && !ouvertes.has(p.id)).sort((a, b) => String(a.fermeture).localeCompare(String(b.fermeture)));
    const joursTrades = new Set([...pos.values()].filter(p => p.ouverture).map(p => jourDe(p.ouverture)));
    return { brut, taille, solde: brut.solde, equity: brut.equity, devise: brut.devise, debutJour, trades, courbe, ouvertes: brut.positions || [],
      joursTrades: joursTrades.size, debut: depots.length ? depots[0].temps : (ops[0] || {}).temps, genere: brut.genere };
  }

  /* Façon de trader : chaque trade ramené à sa mise (R) */
  function mesurer(cpt) {
    const t = cpt.trades, n = t.length;
    const risques = t.filter(x => x.risque > 0).map(x => x.risque), pertes = t.filter(x => x.net < 0).map(x => -x.net);
    const base0 = mediane(risques) || mediane(pertes) || cpt.taille * 0.01;
    const xs = t.map(x => x.net / (x.risque > 0 ? x.risque : base0));
    const gains = t.filter(x => x.net > 0).map(x => x.net), perdus = t.filter(x => x.net < 0).map(x => x.net);
    const parJour = new Map();
    t.forEach((x, k) => { const j = jourDe(x.fermeture); if (!parJour.has(j)) parJour.set(j, []); parJour.get(j).push(xs[k]); });
    const netJour = new Map(); t.forEach(x => { const j = jourDe(x.fermeture); netJour.set(j, (netJour.get(j) || 0) + x.net); });
    let haut = -Infinity, pire = 0; cpt.courbe.forEach(p => { haut = Math.max(haut, p.solde); pire = Math.min(pire, p.solde - haut); });
    const recents = t.slice(-20).map(x => x.risque > 0 ? x.risque : base0);
    return {
      n, gagnants: n ? gains.length / n : 0, gainMoyen: gains.length ? gains.reduce((a, b) => a + b, 0) / gains.length : 0,
      perteMoyenne: perdus.length ? perdus.reduce((a, b) => a + b, 0) / perdus.length : 0,
      pf: perdus.length ? gains.reduce((a, b) => a + b, 0) / -perdus.reduce((a, b) => a + b, 0) : null,
      total: t.reduce((a, x) => a + x.net, 0), avecStop: n ? risques.length / n : 0, rMoyen: n ? xs.reduce((a, b) => a + b, 0) / n : 0, xs,
      jours: [...parJour.values()], parJour: parJour.size ? n / parJour.size : 0,
      meilleurJour: netJour.size ? Math.max(...netJour.values()) : 0, pireJour: netJour.size ? Math.min(...netJour.values()) : 0,
      pireBaisse: pire, risqueActuel: (mediane(recents) || base0) / cpt.taille,
      symboles: [...new Set(t.map(x => x.symbole))],
    };
  }

  function hasard(graine) { let a = graine >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

  /* Une configuration (mise, arrêt du jour) rejouée sur `n` suites de journées tirées dans l'historique */
  function simuler({ jours, regle, objectif, joursMin = 0, joursFaits = 0, solde, debutJour, haut, risque, arretJour = null, n = 2000, horizon = 120, graine = 7 }) {
    const alea = hasard(graine), taille = regle.taille, base = risque * taille;
    let ok = 0, ko = 0, dureeOk = [], finaux = [];
    const raisons = {};
    for (let k = 0; k < n; k++) {
      const e = new Etat(regle).depuis(solde, debutJour, haut);
      let jf = joursFaits, fin = null;
      for (let d = 0; d < horizon && !fin; d++) {
        if (objectif != null && e.solde >= objectif) { fin = "ok"; dureeOk.push(d + Math.max(0, joursMin - jf)); break; }
        e.nouvelle_journee();
        const jour = jours[Math.floor(alea() * jours.length)];
        let pnl = 0, trade = false;
        for (const x of jour) {
          if (arretJour != null && regle.perte_jour != null && pnl <= -arretJour * regle.perte_jour) break;
          if (e.coupe_jour) break;
          if (0.8 * (e.solde - e.plancher) < 0.5 * base) { fin = "abandon : trop près de la perte maximale"; break; }
          if (0.8 * e.marge() < 0.5 * base) break;
          const mise = Math.min(base, 0.8 * e.marge()), gain = x * mise;
          if (!e.trade(gain, Math.min(gain, 0), Math.max(gain, 0), 0)) { fin = e.raison; break; }
          pnl += gain; trade = true;
          if (objectif != null && e.solde >= objectif) break;
        }
        e.fin_journee(); if (trade) jf++;
      }
      if (!fin && objectif != null && e.solde >= objectif) { fin = "ok"; dureeOk.push(horizon); }
      if (fin === "ok") ok++; else if (fin) { ko++; raisons[fin] = (raisons[fin] || 0) + 1; }
      finaux.push(e.solde - solde);
    }
    return { risque, arretJour, reussite: ok / n, echec: ko / n, enCours: (n - ok - ko) / n, jours: mediane(dureeOk), gainMedian: mediane(finaux), raisons };
  }

  const RISQUES = [0.0025, 0.005, 0.0075, 0.01, 0.015, 0.02, 0.03];

  function optimiser(p) {
    const lignes = [];
    for (const arretJour of p.regle.perte_jour != null ? [0.5, null] : [null]) for (const risque of RISQUES) lignes.push(simuler({ ...p, risque, arretJour }));
    const actuelle = simuler({ ...p, risque: p.risqueActuel, arretJour: null });
    const cle = l => p.objectif != null ? l.reussite - 1e-6 * l.risque : -l.echec;
    const meilleure = lignes.reduce((a, b) => cle(b) > cle(a) ? b : a);
    return { lignes, actuelle, meilleure };
  }

  const API = { Etat, lire, mesurer, simuler, optimiser, RISQUES, mediane };
  racine.MOTEUR = API;
  if (typeof module !== "undefined" && module.exports) module.exports = API;
})(typeof window !== "undefined" ? window : globalThis);
