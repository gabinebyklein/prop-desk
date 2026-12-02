"""C1 : étalonnage du juge sur un vrai zéro en données réelles (labo/prereg/C1.toml).

  python -m desk.experiences.c1
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from .. import donnees as D
from .. import labo, marches as M, simulation as S
from .c0 import _juge_famille

ID = "C1"
RACINE = Path(__file__).resolve().parents[2]


def lance(familles=100, K=10, B=1000, graine=11):
    if not any(e["id"] == ID for e in labo.entrees("prereg")):
        labo.fige(ID)
    labo.verifie_prereg(ID)
    labo.acces(ID, "NQ", "2010-11-15", "2019-12-31")
    s = M.tranche(D.charge(), "2010-11-15", "2019-12-31")
    atr = S.atr14(s)
    annees = pd.DatetimeIndex(s.jours).year.to_numpy()
    # clôture avant 16:00 et ouvertures par minute, une fois pour toutes
    fin, jours = [], []
    for d in range(len(s)):
        J = s.jour(d)
        jours.append(J)
        fin.append(J.c[int(np.searchsorted(J.m, S.H1600)) - 1])
    rng = np.random.default_rng(graine)
    res, moy = [], []
    for f in range(familles):
        X = np.zeros((len(s), K))
        for k in range(K):
            minute = int(rng.integers(575, 896))
            kstop = float(rng.choice([0.10, 0.20, 0.30]))
            sens = rng.choice([-1, 1], size=len(s))
            for d, J in enumerate(jours):
                if not np.isfinite(atr[d]):
                    continue
                i = int(np.searchsorted(J.m, minute))
                if i >= len(J.m) or J.m[i] >= S.H1600:
                    continue
                X[d, k] = sens[d] * (fin[d] - J.o[i]) / (kstop * atr[d])
        moy.append(float(X[X != 0].mean()))
        res.append(_juge_famille(X, annees, B, graine + 1000 * f))
    r = pd.DataFrame(res)
    out = dict(familles=familles, K=K, esperance_moyenne_R=round(float(np.mean(moy)), 4),
               taux_famille_juge=round(float((r.retenues > 0).mean()), 3),
               taux_famille_naif=round(float((r.naives > 0).mean()), 3))
    passe = out["taux_famille_juge"] <= 0.08
    verdict = dict(source="desk.portes", porte="etalonnage", passe=passe,
                   verdict="juge calibré" if passe else "juge NON calibré",
                   raisons=[] if passe else ["trop de faux positifs (> 8 % des familles) sur un vrai zéro"], mesures=out)
    labo.enregistre_experience(ID, donnees=dict(NQ=labo.sha_donnees(sorted(Path(M.SOURCES["NQ"][0]).glob("*.csv")))["global_"]),
                               parametres=labo.lit_prereg(ID), resultats=out, verdict=verdict)
    (RACINE / "labo" / "resultats" / "C1.json").write_text(json.dumps(dict(resultats=out, verdict=verdict), ensure_ascii=False, indent=1))
    return out, verdict


if __name__ == "__main__":
    o, v = lance()
    print(json.dumps(o, ensure_ascii=False))
    print(v["verdict"])
