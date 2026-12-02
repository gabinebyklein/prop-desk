"""D2 : périodicité intrajournalière (labo/prereg/D2.toml).

  python -m desk.experiences.d2
"""
from __future__ import annotations

import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .. import donnees as D
from .. import labo, marches as M, portes, simulation as S, stats as T

ID = "D2"
RACINE = Path(__file__).resolve().parents[2]
L_JOURS = (20, 60, 250)
FILTRES = (0.0, 1.0, 2.0)
VARIANTES = [f"L{L}-t{int(f)}" for L, f in itertools.product(L_JOURS, FILTRES)]


def _hm(x):
    h, m = x.split(":")
    return int(h) * 60 + int(m)


def rendements_tranches(s, debut, fin):
    """Matrice séances × tranches de 30 min : clôture de la dernière barre - ouverture de la première ;
    NaN s'il manque plus de 20 % des barres de la tranche."""
    bornes = list(range(debut, fin, 30))
    R = np.full((len(s), len(bornes)), np.nan)
    for d in range(len(s)):
        J = s.jour(d)
        for j, a in enumerate(bornes):
            i0, i1 = int(np.searchsorted(J.m, a)), int(np.searchsorted(J.m, a + 30))
            if i1 - i0 >= 24:
                R[d, j] = J.c[i1 - 1] - J.o[i0]
    return R, bornes


def trades_marche(R, cout, cout_stress):
    """Pour chaque variante : R nets des trades (séance, tranche). Tout est calculé avec le passé seulement."""
    n, k = R.shape
    unite = np.full_like(R, np.nan)
    for d in range(60, n):
        fen = np.abs(R[d - 60:d])
        ok = np.isfinite(fen).sum(axis=0) >= 40
        unite[d] = np.where(ok, np.nanmean(fen, axis=0), np.nan)
    out = {}
    for L, f in itertools.product(L_JOURS, FILTRES):
        sig = np.full_like(R, np.nan)
        for d in range(L, n):
            fen = R[d - L:d]
            nv = np.isfinite(fen).sum(axis=0)
            m = np.nanmean(fen, axis=0)
            sd = np.nanstd(fen, axis=0, ddof=1)
            t = m / (sd / np.sqrt(np.maximum(nv, 1)))
            garde = (nv >= 0.8 * L) & (np.abs(t) >= f)
            sig[d] = np.where(garde, np.sign(m), np.nan)
        ok = np.isfinite(sig) & np.isfinite(R) & np.isfinite(unite) & (unite > 0) & (sig != 0)
        brut = np.where(ok, sig * R / unite, np.nan)
        out[f"L{L}-t{int(f)}"] = dict(brut=brut, cout=np.where(ok, cout / unite, np.nan),
                                      stress=np.where(ok, cout_stress / unite, np.nan))
    return out


def lance():
    pr = labo.lit_prereg(ID)
    if not any(e["id"] == ID for e in labo.entrees("prereg")):
        labo.fige(ID)
    labo.verifie_prereg(ID)
    lignes, fiches, expl = [], {}, {}
    for code in ("NQ", "ES", "GC", "6E"):
        d0, d1 = pr["marches"][code]["periode"]
        if code == "NQ":
            o = labo.acces(ID, "NQ", d0, d1)
            s = M.tranche(D.charge(), d0, d1)
            fiches[code] = dict(ouverture=o["t"], seances=len(s))
        else:
            s, f = M.pour_experience(ID, code, d0, d1)
            fiches[code] = dict(ouverture=f["ouverture"]["t"], seances=len(s), empreinte=f["e0"]["empreinte"])
        a, b = pr["regles"]["tranches"][code].split("-")
        R, bornes = rendements_tranches(s, _hm(a), _hm(b))
        jours = pd.DatetimeIndex(s.jours)
        tick = pr["couts"]["ticks"][code]
        tr = trades_marche(R, pr["couts"]["base_ticks"] * tick, pr["couts"]["stress_ticks"] * tick)
        # exploration (descriptif) : corrélation tranche du jour / moyenne des 20 mêmes tranches précédentes
        ex = jours.year <= 2014
        moy20 = pd.DataFrame(R).rolling(20, min_periods=16).mean().shift(1).to_numpy()
        x, y = moy20[ex].ravel(), R[ex].ravel()
        okx = np.isfinite(x) & np.isfinite(y)
        expl[code] = round(float(np.corrcoef(x[okx], y[okx])[0, 1]), 4) if okx.sum() > 100 else None
        for v, m in tr.items():
            dd, jj = np.nonzero(np.isfinite(m["brut"]))
            lignes.append(pd.DataFrame(dict(date=jours[dd], marche=code, variante=v, tranche=[bornes[j] for j in jj],
                                            brut_R=m["brut"][dd, jj], cout_R=m["cout"][dd, jj],
                                            cout_stress_R=m["stress"][dd, jj])))
    tr = pd.concat(lignes, ignore_index=True)
    tr["R"], tr["R15"], tr["R2"] = tr.brut_R - tr.cout_R, tr.brut_R - 1.5 * tr.cout_R, tr.brut_R - tr.cout_stress_R
    cons = tr[(tr.date.dt.year >= 2015) & (tr.date.dt.year <= 2019)]
    X = cons.pivot_table(index="date", columns="variante", values="R", aggfunc="mean").reindex(columns=VARIANTES).fillna(0.0)
    p_rw = T.romano_wolf(X.to_numpy(), B=5000)
    pbo = T.pbo_cscv(X.to_numpy(), S=10)["pbo"]
    par_var = {}
    for i, v in enumerate(VARIANTES):
        g = cons[cons.variante == v]
        par_var[v] = dict(principal=S.resume(g, "R"), couts_x1_5=S.resume(g, "R15")["esperance_date"],
                          couts_x2=S.resume(g, "R2")["esperance_date"],
                          sans_cout=S.resume(g.assign(R0=g.brut_R), "R0"), p_rw=round(float(p_rw[i]), 4),
                          par_marche={m: S.resume(x, "R")["esperance_date"] for m, x in g.groupby("marche")},
                          sans_cout_par_marche={m: round(float(x.brut_R.mean()), 4) for m, x in g.groupby("marche")},
                          par_tranche_sans_cout={f"{t // 60:02d}:{t % 60:02d}": round(float(x.brut_R.mean()), 4)
                                                 for t, x in g.groupby("tranche")},
                          marches_effectifs=T.marches_effectifs(g.assign(R=g.R)))
    meilleure = min(VARIANTES, key=lambda v: (par_var[v]["p_rw"], -par_var[v]["principal"]["esperance_date"]))
    b = par_var[meilleure]
    verdict = portes.e2(dict(p_rw=b["p_rw"], esperance_R_stress=b["couts_x1_5"], pbo=pbo,
                             part_annees_positives=b["principal"]["part_annees_positives"]))
    res = dict(exploration_correlation_20j=expl, construction=par_var, meilleure=meilleure, pbo=pbo)
    labo.enregistre_experience(ID, donnees=fiches, parametres=dict(etape="construction", variantes=VARIANTES),
                               resultats=res, verdict=verdict)
    (RACINE / "labo" / "resultats" / "D2.json").write_text(json.dumps(dict(resultats=res, verdict=verdict),
                                                                     ensure_ascii=False, indent=1, default=str))
    return res, verdict


if __name__ == "__main__":
    r, v = lance()
    print(v["verdict"], "|", "; ".join(v["raisons"]) or "conditions tenues", "| meilleure :", r["meilleure"])
