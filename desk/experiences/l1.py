"""L1 : ligne de base LucidFlex sans avantage (labo/prereg/L1.toml).

  python -m desk.experiences.l1
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from .. import backtest as B
from .. import challenge as C
from .. import cycle as Y
from .. import donnees as D
from .. import labo, marches as M, portes
from .. import strategies as S
from ..regles import firmes
from ..taille import Taille

ID = "L1"


def lance(n_chemins=400):
    if not any(e["id"] == ID for e in labo.entrees("prereg")):
        labo.fige(ID)
    labo.verifie_prereg(ID)
    o = labo.acces(ID, "NQ", "2015-01-01", "2019-12-31")
    s = M.tranche(D.charge(), "2015-01-01", "2019-12-31")
    ctx = D.contexte(s)
    tr = S.trades(s, ctx, "pile", dict(heure=600, stop_atr=0.15, cible=2.0), "2015-01-01", "2019-12-31")
    df = B.tableau(tr, cout=0.75)
    dates = [pd.Timestamp(d) for d in s.jours]
    jours = C.jours_de(df, dates, graine=7)            # sens tiré au hasard, trade par trade
    res = {}
    for fid, f in firmes(inclure_incompletes=True).items():
        if not fid.startswith("lucidflex"):
            continue
        for r in (0.005, 0.01, 0.015, 0.02):
            for rupture in ("seance", "cloture"):
                res[f"{fid} risque={r} rupture={rupture}"] = Y.cycle(jours, f, Taille(risque=r), rupture=rupture,
                                                                    n_chemins=n_chemins)
    verdict = portes.reference(dict(cas=len(res)))
    labo.enregistre_experience(ID, donnees=dict(NQ=o["t"]), parametres=dict(n_variantes=0, cas=list(res)),
                               resultats=res, verdict=verdict)
    (labo.dossier() / "resultats").mkdir(parents=True, exist_ok=True)
    (labo.dossier() / "resultats" / "L1.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    return res


if __name__ == "__main__":
    r = lance()
    for k, v in r.items():
        print(f"{k:45s} réussite {v['reussite_par_evaluation']:.0%} | chemins avec retrait {v['part_chemins_avec_retrait']:.0%} "
              f"| retraits médiane {v['retraits_totaux']['mediane']} $ P10 {v['retraits_totaux']['p10']} $ "
              f"| prix d'équilibre {v['prix_equilibre_par_evaluation']} $")
