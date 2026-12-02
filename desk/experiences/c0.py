"""C0 : étalonnage du juge sur des stratégies sans avantage (labo/prereg/C0.toml).

  python -m desk.experiences.c0
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from .. import donnees as D
from .. import labo, marches as M, portes, simulation as S, stats as T

ID = "C0"
RACINE = Path(__file__).resolve().parents[2]
SEUILS = dict(esperance_min_R=0.0, p_max=0.05, esperance_stress_min_R=-1e9, part_annees_min=0.6)


def _juge_famille(X: np.ndarray, annees: np.ndarray, B: int, graine: int) -> dict:
    """X : dates × K (R par date, 0 sans trade). Renvoie le nombre de stratégies retenues par le juge
    (Romano-Wolf + porte) et par un test naïf sans correction (p bootstrap < 0,05 + mêmes autres conditions)."""
    p_rw = T.romano_wolf(X, B=B, graine=graine)
    retenues, naives = 0, 0
    for k in range(X.shape[1]):
        x = X[:, k]
        ic = T.ic_moyenne(x[x != 0], B=B, graine=graine + k)
        par_an = pd.Series(x).groupby(annees).mean()
        m = dict(esperance_R=ic["moyenne"], p_rw=float(p_rw[k]), esperance_R_stress=ic["moyenne"],
                 part_annees_positives=float((par_an > 0).mean()))
        retenues += portes.replication(m, SEUILS)["passe"]
        naives += portes.replication({**m, "p_rw": ic["p"]}, SEUILS)["passe"]
    return dict(retenues=int(retenues), naives=int(naives))


def synthetique(familles=200, K=10, T_=2500, B=1000, decalage=0.0, graine=1):
    rng = np.random.default_rng(graine)
    annees = np.repeat(np.arange(10), T_ // 10)
    res = []
    for f in range(familles):
        commun = rng.normal(size=T_)
        ech = np.empty(T_)
        e = 0.0
        for t in range(T_):                                   # volatilité en grappes
            e = 0.97 * e + 0.25 * abs(rng.normal())
            ech[t] = 0.5 + e
        X = np.zeros((T_, K))
        for k in range(K):
            z = 0.7 * commun + 0.7 * rng.normal(size=T_)      # corrélation ~0,5 entre stratégies
            gagne = z > np.quantile(z, 2 / 3)                  # 1/3 de gagnants → espérance nulle (+2 / -1)
            r = np.where(gagne, 2.0, -1.0) * ech / ech.mean()
            r = r - r.mean() + (decalage if k == 0 else 0.0)   # nul exact, sauf le témoin
            X[:, k] = np.where(rng.random(T_) < 0.6, r, 0.0)
        res.append(_juge_famille(X, annees, B, graine + 1000 * f))
    r = pd.DataFrame(res)
    return dict(familles=familles, K=K, taux_famille_juge=round(float((r.retenues > 0).mean()), 3),
                taux_famille_naif=round(float((r.naives > 0).mean()), 3),
                retenues_par_famille_moy=round(float(r.retenues.mean()), 3))


def reel(familles=50, K=10, B=1000, cout=0.0, graine=7):
    labo.acces(ID, "NQ", "2010-11-15", "2019-12-31")
    s = M.tranche(D.charge(), "2010-11-15", "2019-12-31")
    atr = S.atr14(s)
    jours = pd.DatetimeIndex(s.jours)
    annees = jours.year.to_numpy()
    rng = np.random.default_rng(graine)
    res, moy = [], []
    for f in range(familles):
        X = np.zeros((len(s), K))
        for k in range(K):
            minute = int(rng.integers(575, 896))
            kstop = float(rng.choice([0.10, 0.20, 0.30]))
            sens_jour = rng.choice([-1, 1], size=len(s))
            for d in range(len(s)):
                if not np.isfinite(atr[d]):
                    continue
                J = s.jour(d)
                i = int(np.searchsorted(J.m, minute))
                if i >= len(J.m) or J.m[i] >= S.H1600:
                    continue
                sg, p_in = int(sens_jour[d]), J.o[i]
                risque = kstop * atr[d]
                px, _ = S.sortie(J, i, sg, p_in, p_in - sg * risque, p_in + sg * 2 * risque)
                X[d, k] = (sg * (px - p_in) - cout) / risque
        moy.append(float(X[X != 0].mean()))
        res.append(_juge_famille(X, annees, B, graine + 1000 * f))
    r = pd.DataFrame(res)
    return dict(familles=familles, K=K, cout_pts=cout, esperance_moyenne_R=round(float(np.mean(moy)), 4),
                taux_famille_juge=round(float((r.retenues > 0).mean()), 3),
                taux_famille_naif=round(float((r.naives > 0).mean()), 3))


def lance():
    if not any(e["id"] == ID for e in labo.entrees("prereg")):
        labo.fige(ID)
    labo.verifie_prereg(ID)
    out = dict(synthetique_nul=synthetique(), temoin_plus_0_10R=synthetique(decalage=0.10, graine=2),
               reel_sans_cout=reel(cout=0.0), reel_avec_cout=reel(cout=0.75, graine=8))
    calibre = (out["synthetique_nul"]["taux_famille_juge"] <= 0.08 and out["reel_sans_cout"]["taux_famille_juge"] <= 0.08)
    detecte = out["temoin_plus_0_10R"]["taux_famille_juge"] >= 0.5
    raisons = []
    if not calibre:
        raisons.append("trop de faux positifs (> 8 % des familles nulles)")
    if not detecte:
        raisons.append("ne détecte pas le témoin à +0,10 R dans au moins 50 % des familles")
    verdict = dict(source="desk.portes", porte="etalonnage", passe=not raisons,
                   verdict="juge calibré" if not raisons else "juge NON calibré", raisons=raisons, mesures=out)
    labo.enregistre_experience(ID, donnees=dict(NQ=labo.sha_donnees(sorted(Path(M.SOURCES["NQ"][0]).glob("*.csv")))["global_"]),
                               parametres=labo.lit_prereg(ID), resultats=out, verdict=verdict)
    (RACINE / "labo" / "resultats").mkdir(exist_ok=True)
    (RACINE / "labo" / "resultats" / "C0.json").write_text(json.dumps(dict(resultats=out, verdict=verdict),
                                                                     ensure_ascii=False, indent=1))
    return out, verdict


if __name__ == "__main__":
    o, v = lance()
    print(json.dumps(o, ensure_ascii=False, indent=1))
    print(v["verdict"], "|", "; ".join(v["raisons"]) or "conditions tenues")
