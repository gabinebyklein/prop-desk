"""Coût réel d'exécution du US100.cash (FTMO, MT5) et effet sur l'espérance du challenge sans avantage.

Lit les fichiers écrits par le script MT5 en lecture seule web/telechargements/PropDeskCouts.mq5
(dossier commun MT5), puis :
  1. vérifie le fuseau serveur → New York jour par jour (en recalant les minutes sur NSXUSD) ;
  2. compare US100.cash et les données du backtest (NSXUSD HistData) : écart de prix, corrélation ;
  3. mesure le spread à 10:00 NY et sur la séance, le glissement d'un ordre au marché (latence)
     et le dépassement d'un stop, en séance normale et en forte volatilité ;
  4. rejoue le pile ou face FTMO 2-Step avec ces coûts (scénarios favorable / médian / défavorable).

Modèle de coût (barres NSXUSD = prix bid, hypothèse vérifiée au point 2) :
  achat  : paie le spread à l'entrée (achat à l'ask) ; stop et cible déclenchés sur le bid.
  vente  : paie le spread à la sortie (rachat à l'ask).
  + glissement d'entrée (marché à 10:00) + dépassement du stop si la sortie est un stop.

  .venv/bin/python outils/couts_reels.py [dossier_des_fichiers]
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from desk import agence as A, backtest as B, challenge as C, donnees as D, strategies as S, validation as V  # noqa: E402
from desk.regles import firmes  # noqa: E402
from desk.taille import Taille  # noqa: E402

COMMUN = os.path.expanduser("~/Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/users/"
                            "gabineby/AppData/Roaming/MetaQuotes/Terminal/Common/Files")
DOSSIER = sys.argv[1] if len(sys.argv) > 1 else COMMUN
LATENCE_MS = 250          # délai supposé entre la décision et l'exécution (Mac + Wine + réseau)
GRAINES = int(os.environ.get("GRAINES", 40))
VOL_Q = 0.80              # forte volatilité = amplitude 09:58-10:03 NY au-dessus du 80e centile


def q(x, *p):
    x = np.asarray(x, float)
    return {f"p{k}": round(float(np.percentile(x, k)), 2) for k in p} | {"moy": round(float(x.mean()), 2), "n": int(len(x))}


# ---------- 1. lecture et fuseau ----------
sym = json.load(open(os.path.join(DOSSIER, "propdesk_symbole.json")))
mn = pd.read_csv(os.path.join(DOSSIER, "propdesk_minutes.csv"))
tk = pd.read_csv(os.path.join(DOSSIER, "propdesk_ticks.csv"))
od = pd.read_csv(os.path.join(DOSSIER, "propdesk_ordres.csv"))
mn["jour"] = pd.to_datetime(mn["jour"])
tk["jour"] = pd.to_datetime(tk["jour"])

seances = D.charge()
ctx = D.contexte(seances)
idx = {pd.Timestamp(d): k for k, d in enumerate(seances.jours)}


def nsx(jour):
    k = idx.get(pd.Timestamp(jour))
    if k is None:
        return None
    J = seances.jour(k)
    return pd.Series(J.c, index=J.m)


decalage, ecarts, correl = {}, [], []
for jour, g in mn.groupby("jour"):
    ref = nsx(jour)
    if ref is None:
        continue
    best = None
    for h in (6, 7, 8):
        cfd = pd.Series(g["bid_c"].to_numpy(), index=g["minute_serveur"].to_numpy() - h * 60)
        com = ref.index.intersection(cfd.index)
        com = com[(com >= D.OUVERTURE) & (com < D.CLOTURE)]
        if len(com) < 100:
            continue
        r1, r2 = ref[com].diff().dropna(), cfd[com].diff().dropna()
        c = float(np.corrcoef(r1, r2)[0, 1])
        if best is None or c > best[1]:
            best = (h, c, float((cfd[com] - ref[com]).median()), float((cfd[com] - ref[com]).std()))
    if best:
        decalage[jour] = best[0]
        correl.append(best[1])
        ecarts.append((best[2], best[3]))
dec_usuel = int(pd.Series(decalage).mode()[0]) if decalage else 7


def h_ny(jour):
    return decalage.get(jour, dec_usuel)


mn["m_ny"] = mn["minute_serveur"] - mn["jour"].map(h_ny) * 60
tk["ms_ny"] = tk["ms_serveur"] - tk["jour"].map(h_ny) * 3_600_000
tk["spread"] = tk["ask"] - tk["bid"]

# ---------- 2. régimes ----------
amp = mn[(mn.m_ny >= 9 * 60 + 58) & (mn.m_ny < 10 * 60 + 3)].groupby("jour").apply(
    lambda g: g.bid_h.max() - g.bid_l.min())
seuil_cfd = float(amp.quantile(VOL_Q))
regime = (amp > seuil_cfd).map({True: "forte", False: "normale"})

# ---------- 3. mesures ----------
e10 = mn[mn.m_ny == 600].set_index("jour")["spread_moy"]
sess = mn[(mn.m_ny >= 600) & (mn.m_ny < D.CLOTURE - 5)].copy()
sess["regime"] = sess["jour"].map(regime)

# glissement d'un ordre au marché envoyé à 10:00:00.000 : ask (achat) ou bid (vente) LATENCE_MS plus tard
gl = {"normale": [], "forte": []}
for jour, g in tk.groupby("jour"):
    t0 = 600 * 60_000
    g = g.sort_values("ms_ny")
    avant, apres = g[g.ms_ny <= t0], g[g.ms_ny <= t0 + LATENCE_MS]
    if not len(avant) or not len(apres) or jour not in regime:
        continue
    a0, a1 = avant.iloc[-1], apres.iloc[-1]
    gl[regime[jour]] += [a1.ask - a0.ask, -(a1.bid - a0.bid)]   # >0 = défavorable (achat puis vente)

# dépassement d'un stop : niveau tiré au hasard, premier tick qui le franchit, écart au niveau
rng = np.random.default_rng(11)
dep = {"normale": [], "forte": []}
for jour, g in tk.groupby("jour"):
    g = g[(g.ms_ny >= 600 * 60_000) & (g.ms_ny < 620 * 60_000)].sort_values("ms_ny")
    if len(g) < 50 or jour not in regime:
        continue
    b = g.bid.to_numpy()
    for _ in range(40):
        i = int(rng.integers(0, len(b) - 10))
        d = float(rng.uniform(5, 60))
        sens = 1 if rng.random() < 0.5 else -1          # 1 : stop d'un achat (sous le prix)
        niv = b[i] - sens * d
        x = np.nonzero((b[i:] <= niv) if sens == 1 else (b[i:] >= niv))[0]
        if len(x):
            dep[regime[jour]].append(abs(b[i + x[0]] - niv))

# glissement réel de tes ordres passés (si l'historique en contient)
o = od[od.genre == "ordre"].set_index("ticket")
tx = od[(od.genre == "transaction") & od.symbole.astype(str).str.startswith("US100")]
reel = []
for _, d in tx.iterrows():
    if d.ordre in o.index and o.loc[d.ordre, "prix_demande"] > 0:
        achat = int(d.type) == 0
        reel.append((d.prix - o.loc[d.ordre, "prix_demande"]) * (1 if achat else -1))

mesures = dict(
    symbole={k: sym[k] for k in ("symbole", "description", "chiffres", "point", "taille_contrat", "valeur_tick",
                                 "taille_tick", "lot_min", "lot_pas", "spread_flottant", "swap_long", "swap_short",
                                 "devise_profit", "serveur_moins_gmt_s", "sessions")},
    seances=int(mn.jour.nunique()), periode=[str(mn.jour.min().date()), str(mn.jour.max().date())],
    fuseau={"serveur_moins_NY_h": dict(pd.Series(decalage).value_counts().items()), "jours_recales": len(decalage)},
    comparabilite={"corr_rendements_1min": q(correl, 5, 50) if correl else None,
                   "ecart_prix_US100_moins_NSX": q([e[0] for e in ecarts], 5, 50, 95) if ecarts else None,
                   "derive_intrajour_ecart": q([e[1] for e in ecarts], 50, 95) if ecarts else None},
    seuil_forte_vol_pts=round(seuil_cfd, 1),
    spread_10h=q(e10, 50, 90, 95),
    spread_10h_par_regime={r: q(e10[e10.index.map(regime) == r], 50, 90, 95) for r in ("normale", "forte")},
    spread_seance=q(sess.spread_moy, 50, 90, 95),
    glissement_entree={r: q(v, 5, 50, 90, 95) for r, v in gl.items() if v},
    depassement_stop={r: q(v, 50, 90, 95) for r, v in dep.items() if v},
    glissement_tes_ordres=q(reel, 5, 50, 95) if reel else "aucun ordre US100 avec prix demandé dans l'historique",
)

# ---------- 4. espérance avec les coûts réels ----------
p = dict(heure=600, stop_atr=0.15, cible=2.0)
tr = S.trades(seances, ctx, "pile", p, *V.COFFRE)
dates = [pd.Timestamp(d) for d in seances.jours if d >= np.datetime64(V.COFFRE[0])]
f = [x for x in firmes().values() if x.id == "ftmo-2step"][0]

amp_nsx = {}
for t in tr:
    J = seances.jour(idx[pd.Timestamp(t.date)])
    sel = (J.m >= 9 * 60 + 58) & (J.m < 10 * 60 + 3)
    amp_nsx[pd.Timestamp(t.date)] = float(J.h[sel].max() - J.l[sel].min()) if sel.any() else 0.0
seuil_nsx = float(np.quantile(list(amp_nsx.values()), VOL_Q))

pools = {r: dict(e=e10[e10.index.map(regime) == r].to_numpy(),
                 s=sess[sess.regime == r].spread_moy.to_numpy(),
                 g=np.array(gl.get(r) or [0.0]), d=np.array(dep.get(r) or [0.0])) for r in ("normale", "forte")}


def sortie_inverse(t):
    if abs(t.brut_inverse + t.risque) < 1e-6:
        return "stop"
    if abs(t.brut_inverse - p["cible"] * t.risque) < 1e-6:
        return "cible"
    return "heure"


def tableau_couts(scenario, graine):
    r_ = np.random.default_rng(graine)
    lignes = []
    for t in tr:
        reg = "forte" if (scenario == "defavorable" or amp_nsx[pd.Timestamp(t.date)] > seuil_nsx) else "normale"
        P = pools[reg] if len(pools[reg]["e"]) else pools["normale"]

        def tire(x):
            if scenario == "favorable":
                return float(np.percentile(x, 25))
            if scenario == "defavorable":
                return float(np.percentile(x, 90))
            return float(r_.choice(x))
        couts = []
        for sens, sortie in ((t.sens, t.sortie), (-t.sens, sortie_inverse(t))):
            c = tire(P["g"])
            c += tire(P["e"]) if sens > 0 else tire(P["s"])
            if sortie == "stop":
                c += tire(P["d"])
            couts.append(c)
        lignes.append((couts[0], couts[1]))
    df = B.tableau(tr, cout=0.0)
    cs = np.array(lignes)
    df["R"] = df["R"] - cs[:, 0] / df["risque"]
    df["R_inverse"] = df["R_inverse"] - cs[:, 1] / df["risque"]
    return df, float(np.median(cs))


resultats = {}
for sc in ("favorable", "median", "defavorable"):
    res, cmed = [], []
    for g in range(1, GRAINES + 1):
        df, c = tableau_couts(sc, 100 + g)
        cmed.append(c)
        x = C.simule(C.jours_de(df, dates, graine=1000 + g), f, Taille(risque=0.015), pas=2)
        res.append((x["taux"], x["esperance"]))
    a = np.array(res)
    resultats[sc] = dict(cout_median_pts=round(float(np.median(cmed)), 2),
                         reussite=q(a[:, 0], 5, 50, 95), esperance_usd=q(a[:, 1], 5, 50, 95),
                         part_esperance_positive=round(float(np.mean(a[:, 1] > 0)) * 100))

sortie = dict(mesures=mesures, scenarios_ftmo_2step_1_5pc=resultats)
chemin = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "registre", "couts_reels.json")
json.dump(sortie, open(chemin, "w"), ensure_ascii=False, indent=1, default=str)
print(json.dumps(sortie, ensure_ascii=False, indent=1, default=str))
