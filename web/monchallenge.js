"use strict";
// « Mon challenge » : le compte du trader, lu par le pont MT5 (en direct avec `python -m desk compte`,
// ou par fichier déposé), ses statistiques, et la mise qui maximise ses chances avec les règles de sa firme.
// Calcul dans le navigateur (web/moteur.js) : aucune donnée de compte ne quitte l'ordinateur.

(() => {
  const CLE_REGL = "pd-reglages", CLE_FICHIER = "pd-compte";
  const SYMB = { EUR: "€", USD: "$", GBP: "£", CHF: "CHF", CZK: "Kč" };
  let devise = "$";
  const argent = (x, s = false, d = 0) => (s ? signe(x, d) : (x < 0 ? MOINS : "") + nb(Math.abs(x), d)) + " " + devise;
  const reglages = () => { try { return JSON.parse(localStorage.getItem(CLE_REGL)) || {}; } catch { return {}; } };
  const garder = r => localStorage.setItem(CLE_REGL, JSON.stringify({ ...reglages(), ...r }));

  async function source() {
    try {
      const r = await fetch("compte.json", { cache: "no-store" });
      if (r.ok) return { brut: await r.json(), direct: true };
    } catch { /* pas de serveur local : la page est en ligne */ }
    try { const s = localStorage.getItem(CLE_FICHIER); if (s) return { brut: JSON.parse(s), direct: false }; } catch { /* fichier abîmé */ }
    return null;
  }

  function regleDe(r, taille) {
    const k = taille / r.taille;
    return { taille, perte_max: r.perte_max * k, dd: r.dd, dd_blocage: r.dd_blocage != null ? r.dd_blocage * k : null, perte_jour: r.perte_jour != null ? r.perte_jour * k : null };
  }

  function barreReglages(src, cpt) {
    const rg = reglages(), firmes = D.regles;
    const devinee = cpt && /ftmo/i.test(`${cpt.brut.societe} ${cpt.brut.serveur}`) ? "ftmo-2step" : firmes[0].id;
    const fid = firmes.some(f => f.id === rg.firme) ? rg.firme : devinee, r = firmes.find(f => f.id === fid);
    const phases = r.cibles.map((c, k) => [String(k), `Phase ${k + 1} : +${nb(c / r.taille * 100, 0)} %`]).concat([["finance", "Compte financé"]]);
    const ph = phases.some(p => p[0] === rg.phase) ? rg.phase : "0";
    const etat = !src ? `<span class="pastille"><i class="eteint"></i>aucun compte branché</span>`
      : src.direct ? `<span class="pastille"><i></i>en direct · lu ${esc(cpt.genere)} (heure du serveur)</span>`
      : `<span class="pastille"><i class="fichier"></i>fichier du ${esc(cpt.genere)} · gardé dans ce navigateur</span>`;
    return { fid, r, ph, html: `<div class="reglages">${etat}
      <label>Firme <select id="mc-firme">${firmes.map(f => `<option value="${f.id}" ${f.id === fid ? "selected" : ""}>${esc(f.nom)} ${esc(f.plan)}</option>`).join("")}</select></label>
      <label>Étape <select id="mc-phase">${phases.map(([v, l]) => `<option value="${v}" ${v === ph ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></label>
      ${cpt ? `<span class="gris">compte de ${argent(cpt.taille)} détecté · règles ramenées à cette taille</span>` : ""}
      <span class="espace"></span>
      <label class="bouton">DÉPOSER UN FICHIER<input type="file" id="mc-fichier" accept=".json,application/json" hidden></label>
      ${src && !src.direct ? `<button class="bouton" id="mc-oublier">OUBLIER CE FICHIER</button>` : ""}
    </div>` };
  }

  function brancher(p) {
    const fin = (brut) => { localStorage.setItem(CLE_FICHIER, JSON.stringify(brut)); monchallenge(p); };
    const lireFichier = f => f && f.text().then(t => { const b = JSON.parse(t); if (!Array.isArray(b.operations)) throw new Error("format"); fin(b); })
      .catch(() => { const z = $("#mc-depot"); if (z) { z.classList.add("erreur"); z.querySelector("b").textContent = "Ce fichier n'est pas un export du pont Prop Desk."; } });
    $("#mc-fichier")?.addEventListener("change", e => lireFichier(e.target.files[0]));
    $("#mc-oublier")?.addEventListener("click", () => { localStorage.removeItem(CLE_FICHIER); monchallenge(p); });
    $("#mc-firme")?.addEventListener("change", e => { garder({ firme: e.target.value, phase: "0" }); monchallenge(p); });
    $("#mc-phase")?.addEventListener("change", e => { garder({ phase: e.target.value }); monchallenge(p); });
    const z = $("#mc-depot");
    if (z) {
      z.addEventListener("dragover", e => { e.preventDefault(); z.classList.add("survol"); });
      z.addEventListener("dragleave", () => z.classList.remove("survol"));
      z.addEventListener("drop", e => { e.preventDefault(); z.classList.remove("survol"); lireFichier(e.dataTransfer.files[0]); });
      z.addEventListener("click", () => $("#mc-fichier").click());
    }
  }

  function vide(p, b) {
    p.innerHTML = tete("Mon challenge : <em>ton compte, lu en direct</em>.",
      "Branche ton compte MT5 : la page lit ton solde et tes trades, mesure ta façon de trader, puis rejoue des milliers de suites possibles avec les règles exactes de ta firme pour trouver la mise qui maximise tes chances. Tout est calculé dans ton navigateur.") + `
    <div class="grille">
      ${panneau("Réglages", "", b.html)}
      ${panneau("Brancher ton compte MT5", "une fois, en 3 minutes ; le pont est en lecture seule : il ne passe aucun ordre", `<ol class="pont">
        <li><b>Télécharge le pont.</b> <a class="bouton" href="telechargements/PropDeskPont.mq5" download>PropDeskPont.mq5</a></li>
        <li><b>Installe-le dans MT5.</b> Fichier › Ouvrir le dossier des données › MQL5 › Experts : copie le fichier. Ouvre-le dans MetaEditor, Compiler (F7), puis glisse « PropDeskPont » sur n'importe quel graphique. Le trading algorithmique peut rester désactivé.</li>
        <li><b>Laisse-le tourner.</b> Toutes les 30 secondes, il écrit <code>propdesk_compte.json</code> dans les fichiers communs de MT5 (Terminal › Common › Files ; sur Mac, ce dossier est dans <code>~/Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/users/user/AppData/Roaming/MetaQuotes</code>).</li>
        <li><b>Branche la page.</b> En direct : <code>python -m desk compte</code> depuis le dépôt Prop Desk, puis ouvre <code>http://127.0.0.1:4430/#monchallenge</code>, la page se met à jour seule. Sans rien installer : dépose le fichier ci-contre.</li>
      </ol><p class="note">Rien n'est envoyé sur Internet : le fichier reste sur ton ordinateur et le calcul se fait dans le navigateur. Aucun mot de passe n'est demandé.</p>`, "c7")}
      ${panneau("Déposer l'export", "", `<div class="depot" id="mc-depot" tabindex="0"><b>Glisse ici propdesk_compte.json</b><span>ou clique pour le choisir</span></div>
        <ul class="obtiens"><li>ton solde, ton objectif et tes marges avant chaque règle</li><li>ta façon de trader : réussite, gain moyen, trades par jour, R par trade</li><li>ta chance de réussir le challenge à ta mise actuelle</li><li>la mise par trade et l'arrêt du jour qui maximisent cette chance</li></ul>`, "c5")}
    </div>`;
    brancher(p);
  }

  async function monchallenge(p) {
    const src = await source();
    if (!p.isConnected) return;
    if (!src) { vide(p, barreReglages(null, null)); sources(`<span>Pont MT5 : <b>lecture seule</b></span><span>Calcul : <b>dans ton navigateur</b>, rien n'est envoyé</span>`); return; }
    const cpt = MOTEUR.lire(src.brut), m = MOTEUR.mesurer(cpt);
    devise = SYMB[cpt.devise] || cpt.devise || "$";
    const b = barreReglages(src, cpt);
    const regle = regleDe(b.r, cpt.taille), plancher = new MOTEUR.Etat(regle).depuis(cpt.solde, cpt.debutJour, Math.max(...cpt.courbe.map(x => x.solde), cpt.solde)).plancher;
    const objectif = b.ph === "finance" ? null : cpt.taille + b.r.cibles[+b.ph] * (cpt.taille / b.r.taille);
    const margeJour = regle.perte_jour != null ? Math.min(cpt.solde, cpt.equity) - (cpt.debutJour - regle.perte_jour) : null;
    const atteint = objectif != null && cpt.solde >= objectif, valide = atteint && cpt.joursTrades >= (b.r.jours_min || 0);
    const assez = m.n >= 10 && m.jours.length >= 3 && !atteint;
    const valides = D.idees.filter(i => i.verdict === "validée").length;
    const symb = m.symboles.join(", ") || "–";
    const consigne = `Trader sur ${symb} : ${nb(m.parJour, 1)} trade par jour en moyenne, ${pct(m.gagnants * 100, 0)} de gagnants, ${signe(m.rMoyen, 2)} R par trade. Cherche des stratégies compatibles avec ce rythme, qui gardent le risque d'un trade sous ${nb(m.risqueActuel * 100, 2)} % du compte.`;
    p.innerHTML = tete("Mon challenge : <em>ton compte, lu en direct</em>.",
      `${esc(b.r.nom)} ${esc(b.r.plan)}, ${b.ph === "finance" ? "compte financé" : `phase ${+b.ph + 1}`}. Les règles officielles sont ramenées à la taille de ton compte. Tes trades servent de modèle : la simulation tire au hasard des journées de ton propre historique.`) + `
    <div class="grille">
      ${panneau("Réglages", "", b.html)}
      <div class="tuiles">
        ${tuile("Solde", esc(cpt.devise || ""), argent(cpt.solde), `<span class="${ton(cpt.solde - cpt.taille)}">${signe((cpt.solde - cpt.taille) / cpt.taille * 100, 2)} %</span> depuis le départ`, "mc-s-solde")}
        ${tuile(objectif ? "Reste à faire" : "Gain du compte", objectif ? `objectif ${argent(objectif)}` : "financé", objectif ? argent(Math.max(0, objectif - cpt.solde)) : argent(cpt.solde - cpt.taille, true), objectif ? `${pct(clamp((cpt.solde - cpt.taille) / (objectif - cpt.taille)) * 100, 0)} du chemin parcouru` : "depuis le départ")}
        ${tuile("Marge avant la perte max", `plancher ${argent(plancher)}`, argent(cpt.solde - plancher), `soit ${pct((cpt.solde - plancher) / cpt.solde * 100, 1)} du solde`)}
        ${tuile("Marge du jour", regle.perte_jour != null ? `limite ${argent(regle.perte_jour)}` : "aucune règle", margeJour != null ? argent(margeJour) : "–", margeJour != null ? `depuis le solde de minuit, ${argent(cpt.debutJour)}` : "pas de perte du jour chez cette firme")}
        ${tuile("Jours tradés", `${b.r.jours_min || 0} minimum`, `${cpt.joursTrades}`, cpt.joursTrades >= (b.r.jours_min || 0) ? "minimum atteint" : `encore ${(b.r.jours_min || 0) - cpt.joursTrades} jour(s)`)}
        ${tuile(objectif ? "Chance de réussir" : "Risque de perdre le compte", "à ta mise actuelle", `<span id="mc-chance">${atteint ? `<span class="haut">${valide ? "validée" : "objectif atteint"}</span>` : assez ? "…" : "–"}</span>`, atteint ? "selon les règles de la firme" : assez ? `sur 2 000 suites tirées de tes journées` : "il faut au moins 10 trades sur 3 jours")}
      </div>
      ${panneau("Ton compte", `solde après chaque trade fermé · ${m.n} trades depuis le ${esc(String(cpt.debut || "").slice(0, 10))}`, `<canvas id="mc-courbe" class="h280"></canvas>`, "c8")}
      ${panneau("Ta façon de trader", symb, `<div class="config une">
        <div>Trades fermés<b>${m.n}</b></div><div>Gagnants<b>${pct(m.gagnants * 100, 0)}</b></div>
        <div>Gain moyen<b class="haut">${argent(m.gainMoyen, true)}</b></div><div>Perte moyenne<b class="bas">${argent(m.perteMoyenne, true)}</b></div>
        <div>Facteur de profit<b>${m.pf == null ? "–" : nb(m.pf, 2)}</b></div><div>R moyen par trade<b class="${ton(m.rMoyen)}">${signe(m.rMoyen, 2)} R</b></div>
        <div>Trades avec un stop<b>${pct(m.avecStop * 100, 0)}</b></div><div>Trades par jour tradé<b>${nb(m.parJour, 1)}</b></div>
        <div>Meilleur jour<b class="haut">${argent(m.meilleurJour, true)}</b></div><div>Pire jour<b class="bas">${argent(m.pireJour, true)}</b></div>
        <div>Pire baisse du solde<b class="bas">${argent(m.pireBaisse, true)}</b></div><div>Mise récente<b>${pct(m.risqueActuel * 100, 2)} du compte</b></div>
      </div>${m.avecStop < .7 ? `<p class="note">${pct((1 - m.avecStop) * 100, 0)} des trades n'ont pas de stop : pour eux, la mise est estimée par ta perte médiane.</p>` : ""}`, "c4")}
      ${assez ? panneau("La mise qui maximise tes chances", objectif ? "part des suites qui réussissent (vert) ou perdent le compte (rouge), selon le risque par trade" : "part des suites qui perdent le compte en 60 séances, selon le risque par trade", `<canvas id="mc-opti" class="h280"></canvas><div class="legende"><span><i style="background:${C.vert}"></i>réussite, arrêt du jour à 50 %</span><span><i style="background:${C.vert};opacity:.5"></i>réussite, sans arrêt</span><span><i style="background:${C.rouge}"></i>échec, arrêt du jour à 50 %</span><span><i style="background:${C.rouge};opacity:.5"></i>échec, sans arrêt</span></div>`, "c8")
        + panneau("Recommandation", "calculée sur tes propres journées", `<div class="reco" id="mc-reco"><p class="gris">Calcul de 30 000 suites…</p></div>`, "c4")
        : atteint ? panneau(valide ? "Objectif atteint" : "Objectif atteint, jours minimum à faire", "", `<div class="reco"><span class="ft">${valide ? "PHASE VALIDÉE SELON LES RÈGLES" : "IL RESTE DES JOURS À TRADER"}</span><div class="gros haut">${argent(cpt.solde - cpt.taille, true)}</div><p>${valide ? "Le solde dépasse l'objectif et les jours minimum sont faits : <b>ne plus prendre de risque</b>, la firme valide la phase." : `Le solde dépasse l'objectif. Il manque ${(b.r.jours_min || 0) - cpt.joursTrades} jour(s) de trading : la mise la plus petite possible suffit, pour ne pas reperdre ce qui est gagné.`}</p></div>`, "c12")
        : panneau("Pas encore assez de trades", "", `<p class="texte">Il faut au moins 10 trades fermés sur 3 jours pour que la simulation ait un sens. Pour l'instant : ${m.n} trade(s) sur ${m.jours.length} jour(s).</p>`, "c12")}
      ${panneau("Tes trades, en R", "résultat de chaque trade divisé par sa mise ; à droite de 0 = gagnant", `<canvas id="mc-hist" class="h200"></canvas>`, "c6")}
      ${panneau("Ce que fait le bot", "", `<ol class="garde">
        <li><span><b>Lire ton compte.</b> ${src.direct ? "En direct, toutes les 30 secondes, par le pont MT5." : "À partir du fichier déposé. En direct avec <code>python -m desk compte</code>."}</span><i class="voyant"></i></li>
        <li><span><b>Conseiller la mise.</b> Recalculée à chaque nouveau trade fermé.</span><i class="voyant"></i></li>
        <li><span><b>Protéger le compte.</b> <a href="telechargements/PropDeskGardeFou.mq5" download>PropDeskGardeFou.mq5</a> ferme tes positions et bloque les nouvelles avant la perte du jour ou la perte maximale. Il ne prend jamais de position.</span><i class="voyant"></i></li>
        <li><span><b>Trader à ta place.</b> Verrouillé : ${valides} stratégie validée par l'agence. Dès qu'une idée passe le coffre, le bot pourra trader ton compte en papier, puis en réel si tu l'actives, avec la mise recommandée ici.</span><i class="voyant ${valides ? "" : "rouge"}"></i></li>
        <li><span><b>Chercher pour ton style.</b> Une séance de l'agence orientée sur ta façon de trader :</span><i class="voyant"></i></li>
      </ol><pre class="bloc-code enroule">python -m desk agence --idees 3 --consigne "${esc(consigne)}"</pre>`, "c6")}
    </div>`;
    brancher(p);
    // graphiques
    spark($("#mc-s-solde"), cpt.courbe.map(x => x.solde), { couleur: C.ambre });
    const refs = [{ y: plancher, lib: `perte maximale ${argent(plancher)}`, couleur: C.rouge }];
    if (objectif) refs.unshift({ y: objectif, lib: `objectif ${argent(objectif)}`, couleur: C.vert });
    courbe($("#mc-courbe"), { series: [{ nom: "solde", couleur: C.ambre, points: cpt.courbe.map((x, k) => [k, x.solde]), aire: true }], fmtY: v => argent(v), fmtX: v => v ? `après le trade ${v} · ${cpt.courbe[v]?.temps || ""}` : "départ", ticksX: [], refs });
    const bins = []; for (let x = -3; x <= 5; x += .5) bins.push(x);
    const compteBins = bins.map((x, k) => m.xs.filter(v => (k === 0 ? v < x + .5 : k === bins.length - 1 ? v >= x : v >= x && v < x + .5)).length);
    barres($("#mc-hist"), { items: bins.map((x, k) => ({ lib: Number.isInteger(x) ? signe(x) : "", titre: k === 0 ? "moins de −2,5 R" : k === bins.length - 1 ? "5 R et plus" : `de ${signe(x, 1)} à ${signe(x + .5, 1)} R`, vals: [{ nom: "trades", v: compteBins[k], couleur: x < 0 ? C.rouge : C.vert }] })), fmt: v => nb(v) });
    if (!assez) return;
    const lancer = () => {
      if (!p.isConnected) return;
      const res = MOTEUR.optimiser({ jours: m.jours, regle, objectif, joursMin: b.r.jours_min || 0, joursFaits: cpt.joursTrades, solde: cpt.solde, debutJour: cpt.solde,
        haut: Math.max(...cpt.courbe.map(x => x.solde), cpt.solde), risqueActuel: m.risqueActuel, n: 2000, horizon: objectif ? 120 : 60 });
      const a = res.actuelle, best = res.meilleure, ch = $("#mc-chance");
      if (ch) ch.innerHTML = objectif ? `<span class="${a.reussite >= .5 ? "haut" : ""}">${pct(a.reussite * 100, 0)}</span>` : `<span class="bas">${pct(a.echec * 100, 0)}</span>`;
      const serie = (arret, champ) => res.lignes.filter(l => l.arretJour === arret).map(l => [l.risque * 100, l[champ] * 100]);
      const series = objectif ? [{ nom: "réussite, arrêt 50 %", couleur: C.vert, points: serie(.5, "reussite") }, { nom: "réussite, sans arrêt", couleur: C.vert + "88", points: serie(null, "reussite"), pointille: true },
        { nom: "échec, arrêt 50 %", couleur: C.rouge, points: serie(.5, "echec") }, { nom: "échec, sans arrêt", couleur: C.rouge + "88", points: serie(null, "echec"), pointille: true }]
        : [{ nom: "compte perdu, arrêt 50 %", couleur: C.rouge, points: serie(.5, "echec") }, { nom: "compte perdu, sans arrêt", couleur: C.rouge + "88", points: serie(null, "echec"), pointille: true }];
      courbe($("#mc-opti"), { series, fmtY: v => nb(v, 0) + " %", fmtX: v => pct(v, 2) + " de risque par trade", ticksX: MOTEUR.RISQUES.map(r => [r * 100, nb(r * 100, 2)]), zero: true,
        refs: [{ y: (objectif ? a.reussite : a.echec) * 100, lib: `ta mise actuelle (${pct(a.risque * 100, 2)}) : ${pct((objectif ? a.reussite : a.echec) * 100, 0)}`, couleur: C.ambre }] });
      const gainPts = objectif ? (best.reussite - a.reussite) * 100 : (a.echec - best.echec) * 100;
      const marge = cpt.solde - plancher, pertes = Math.floor(marge / (m.risqueActuel * cpt.taille));
      if (objectif && (m.rMoyen <= 0 || best.reussite < .15)) {
        $("#mc-reco").innerHTML = `<span class="ft bas">AUCUNE MISE NE DONNE UNE VRAIE CHANCE</span><div class="gros bas">${pct(best.reussite * 100, 0)}</div>
        <p>C'est la meilleure chance de réussir, et elle demande de risquer <b>${pct(best.risque * 100, 2)} par trade</b> (${argent(best.risque * cpt.taille)}) : un quitte ou double, pas un plan. À ta mise actuelle : <b>${pct(a.reussite * 100, 0)}</b>.</p>
        <p style="margin-top:6px">Tes trades perdent en moyenne <b>${signe(m.rMoyen, 2)} R</b> (facteur de profit ${m.pf == null ? "–" : nb(m.pf, 2)}) : le problème n'est pas la mise, c'est la façon de trader. Il reste <b>${argent(marge)}</b> avant la perte maximale, soit ${pertes} perte${pertes > 1 ? "s" : ""} à ta mise actuelle.</p>
        <p class="note">Calcul sur ${m.n} trades : ${m.n < 30 ? "<b>échantillon court, résultat fragile</b>." : "un ordre de grandeur."} Ce n'est pas un conseil d'investissement.</p>`;
        return;
      }
      $("#mc-reco").innerHTML = `<span class="ft">RISQUE PAR TRADE CONSEILLÉ</span><div class="gros">${pct(best.risque * 100, 2)}</div>
        <p>${best.arretJour ? `et <b>arrêt de la journée après ${pct(best.arretJour * 100, 0)} de la perte du jour</b> (${argent(best.arretJour * regle.perte_jour)})` : "<b>sans arrêt de la journée</b>"}, soit environ <b>${argent(best.risque * cpt.taille)}</b> de risque par trade.</p>
        <div class="kv"><div><small>${objectif ? "Réussite" : "Compte perdu"}</small><b class="${objectif ? "haut" : "bas"}">${pct((objectif ? best.reussite : best.echec) * 100, 0)}</b></div><div><small>À ta mise actuelle</small><b>${pct((objectif ? a.reussite : a.echec) * 100, 0)}</b></div><div><small>${objectif ? "Jours (médiane)" : "Gain médian"}</small><b>${objectif ? (best.jours ?? "–") : argent(best.gainMedian, true)}</b></div></div>
        <p class="note">${gainPts >= 3 ? `Soit ${nb(gainPts, 0)} points de mieux qu'à ta mise actuelle.` : "Ta mise actuelle fait presque aussi bien : l'écart est dans la marge d'erreur de la simulation (environ 2 points)."} Calcul sur ${m.n} trades : ${m.n < 30 ? "<b>échantillon court, résultat fragile</b>." : "assez pour un ordre de grandeur, pas pour une certitude."} Le flottant pendant un trade n'est pas dans l'historique MT5 : la simulation juge sur les résultats fermés, avec une marge de sécurité de 20 %. Ce n'est pas un conseil d'investissement.</p>`;
    };
    MINUTEURS.push(setTimeout(lancer, 60));
    sources(`<span>Pont MT5 : <b>lecture seule</b>${src.direct ? ", en direct" : ", fichier déposé"}</span><span>Règles : <b>${esc(b.r.nom)} ${esc(b.r.plan)}</b>, lues le ${esc(b.r.verifie_le)}, ramenées à ${argent(cpt.taille)}</span><span>Calcul : <b>dans ton navigateur</b>, rien n'est envoyé</span><span>Ce n'est pas un conseil d'investissement.</span>`);
    if (src.direct) {
      const signature = `${cpt.trades.length}|${cpt.solde}|${cpt.ouvertes.length}`;
      MINUTEURS.push(setTimeout(async function suivre() {
        if (!p.isConnected) return;
        const s = await source();
        if (s && s.direct) {
          const c2 = MOTEUR.lire(s.brut);
          if (`${c2.trades.length}|${c2.solde}|${c2.ouvertes.length}` !== signature) { SCENES = SCENES.filter(x => x.c.isConnected); return monchallenge(p); }
          const pas = $(".pastille"); if (pas) pas.innerHTML = `<i></i>en direct · lu ${esc(c2.genere)} (heure du serveur)`;
        }
        MINUTEURS.push(setTimeout(suivre, 30000));
      }, 30000));
    }
  }

  VUES.monchallenge = p => { monchallenge(p); };
  TITRES.monchallenge = "Mon challenge";
  CODES.MCH = "monchallenge";
})();
