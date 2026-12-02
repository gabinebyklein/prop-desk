"""O1 : famille ORB sur RTY, YM, ZN, 6E (labo/prereg/O1.toml, figé le 2026-12-02 avant l'achat des données).

  python -m desk.experiences.o1 construction     # exploration (descriptif) + porte E2 sur 2015-2019
  python -m desk.experiences.o1 validation       # porte E3 sur 2020-2023, UNE fois, si E2 est passée
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .. import futures as F
from .. import labo, portes, simulation as S, stats as T

ID = "O1"
RACINE = Path(__file__).resolve().parents[2]
MARCHES = ("RTY", "YM", "ZN", "6E")
RANGES = (5, 15, 30)
SORTIES = ("1R", "2R", "fin")
VARIANTES = [f"{r}min-{x}" for r, x in itertools.product(RANGES, SORTIES)]


def _hm(x: str) -> int:
    h, m = x.split(":")
    return int(h) * 60 + int(m)


def trade(J, ouverture: int, n_min: int, sortie: str, stop_min: float):
    """Une cassure du range [ouverture, ouverture + n_min). Renvoie (sens, p_in, risque, prix, issue) ou None."""
    rg = np.nonzero((J.m >= ouverture) & (J.m < ouverture + n_min))[0]
    fen = np.nonzero((J.m >= ouverture + n_min) & (J.m < ouverture + 120) & (J.m < S.H1600))[0]
    if len(rg) < max(3, int(0.8 * n_min)) or not len(fen):
        return None
    H, L = J.h[rg].max(), J.l[rg].min()
    if H - L < stop_min:
        return None
    for k in fen:
        up, dn = J.h[k] > H, J.l[k] < L
        if up and dn:
            return 0, H, H - L, None, "deux côtés"
        if up or dn:
            s = 1 if up else -1
            p_in = max(H, J.o[k]) if s > 0 else min(L, J.o[k])
            stop = L if s > 0 else H
            risque = s * (p_in - stop)
            cible = None if sortie == "fin" else p_in + s * float(sortie[0]) * risque
            px, issue = S.sortie(J, k, s, p_in, stop, cible)
            return s, p_in, risque, px, issue
    return None


def trades(code, s, roll, pr):
    ouv = _hm(pr["regles"]["ouverture"][code])
    tick = pr["couts"]["ticks"][code]
    base, stress = pr["couts"]["base_ticks"] * tick, pr["couts"]["stress_ticks"] * tick
    atr = S.atr14(s)
    lignes = []
    for d in range(len(s)):
        jour = pd.Timestamp(s.jours[d])
        if jour in roll:
            continue
        J = s.jour(d)
        for (n_min, sortie), nom in zip(itertools.product(RANGES, SORTIES), VARIANTES):
            t = trade(J, ouv, n_min, sortie, 5 * base)
            if t is None:
                continue
            sens, p_in, risque, px, issue = t
            brut = -1.0 if issue == "deux côtés" else sens * (px - p_in) / risque
            lignes.append(dict(date=jour, marche=code, variante=nom, issue=issue, brut_R=brut,
                               cout_R=base / risque, cout_stress_R=stress / risque, atr=atr[d]))
    return pd.DataFrame(lignes)


def _regime(t: pd.DataFrame) -> pd.Series:
    """Tercile de volatilité : ATR14 du jour / sa médiane des 250 séances précédentes (connu avant l'ouverture)."""
    out = pd.Series(index=t.index, dtype=object)
    for m, g in t.groupby("marche"):
        a = g.drop_duplicates("date").set_index("date").atr
        rel = a / a.rolling(250, min_periods=120).median().shift(1)
        q = pd.cut(rel, [-np.inf, 0.9, 1.1, np.inf], labels=["calme", "normal", "agite"])
        out.loc[g.index] = g.date.map(q).astype(object).to_numpy()
    return out


def construction():
    pr = labo.lit_prereg(ID)
    labo.verifie_prereg(ID)
    tout, fiches = [], {}
    for code in MARCHES:
        s, roll, f = F.pour_experience(ID, code, "2010-01-01", "2019-12-31", _hm(pr["regles"]["ouverture"][code]))
        fiches[code] = dict(empreinte=f["e0"]["empreinte"], seances=f["e0"]["seances"], rolls=f["e0"]["jours_de_roll"])
        tout.append(trades(code, s, roll, pr))
    tr = pd.concat(tout, ignore_index=True)
    tr["R"], tr["R_stress15"] = tr.brut_R - tr.cout_R, tr.brut_R - 1.5 * tr.cout_R
    tr["regime"] = _regime(tr)
    expl = tr[tr.date.dt.year <= 2014]
    cons = tr[(tr.date.dt.year >= 2015) & (tr.date.dt.year <= 2019)]
    descriptif = {v: dict(trades=int(len(g)), part_cible_ou_gain=round(float((g.brut_R > 0).mean()), 3),
                          brut_moyen_R=round(float(g.brut_R.mean()), 4)) for v, g in expl.groupby("variante")}
    X = cons.pivot_table(index="date", columns="variante", values="R", aggfunc="mean").reindex(columns=VARIANTES).fillna(0.0)
    p_rw = T.romano_wolf(X.to_numpy(), B=5000)
    pbo = T.pbo_cscv(X.to_numpy(), S=10)["pbo"]
    par_var = {}
    for i, v in enumerate(VARIANTES):
        g = cons[cons.variante == v]
        r = S.resume(g, "R")
        par_var[v] = dict(principal=r, stress15=S.resume(g, "R_stress15")["esperance_date"],
                          sans_cout=S.resume(g.assign(R0=g.brut_R), "R0")["esperance_date"],
                          p_rw=round(float(p_rw[i]), 4),
                          par_marche={m: S.resume(x, "R")["esperance_date"] for m, x in g.groupby("marche")},
                          par_regime={str(k): S.resume(x, "R")["esperance_date"] for k, x in g.groupby("regime")},
                          marches_effectifs=T.marches_effectifs(g))
    meilleure = min(VARIANTES, key=lambda v: (par_var[v]["p_rw"], -par_var[v]["principal"]["esperance_date"]))
    b = par_var[meilleure]
    verdict = portes.e2(dict(p_rw=b["p_rw"], esperance_R_stress=b["stress15"], pbo=pbo,
                             part_annees_positives=b["principal"]["part_annees_positives"]))
    res = dict(exploration_descriptif=descriptif, construction=par_var, meilleure=meilleure, pbo=pbo)
    labo.enregistre_experience(ID, donnees=fiches, parametres=dict(etape="construction", variantes=VARIANTES),
                               resultats=res, verdict=verdict)
    (RACINE / "labo" / "resultats" / "O1_construction.json").write_text(
        json.dumps(dict(resultats=res, verdict=verdict), ensure_ascii=False, indent=1, default=str))
    return res, verdict


if __name__ == "__main__":
    if sys.argv[1:] == ["construction"]:
        r, v = construction()
        print(v["verdict"], "|", "; ".join(v["raisons"]) or "conditions tenues", "| meilleure :", r["meilleure"])
    else:
        print("usage : python -m desk.experiences.o1 construction  (la validation viendra après une E2 passée)")
