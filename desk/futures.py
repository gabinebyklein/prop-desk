"""Données futures (Databento, GLBX.MDP3, schéma ohlcv-1m, symbologie continue par volume) → séances au
format de desk/donnees.py, avec contrôle E0. Attendu : un fichier par marché dans donnees/futures/<CODE>.csv
(ou .parquet) avec au moins les colonnes ts_event (UTC), open, high, low, close, volume, instrument_id.

Jours de changement d'échéance : un jour où instrument_id change est marqué `roll` et exclu par les
expériences intrajournalières (pré-enregistrement O1).
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from . import donnees as D
from . import labo, marches as M

DOSSIER = os.path.join(D.RACINE, "donnees", "futures")
PIC = {"RTY": D.OUVERTURE, "YM": D.OUVERTURE, "ES": D.OUVERTURE, "NQ": D.OUVERTURE,
       "ZN": 8 * 60 + 30, "6E": 8 * 60 + 30, "GC": 8 * 60 + 30, "CL": 8 * 60 + 30}


def lit(code: str) -> pd.DataFrame:
    base = os.path.join(DOSSIER, code)
    if os.path.exists(base + ".parquet"):
        d = pd.read_parquet(base + ".parquet")
    elif os.path.exists(base + ".csv"):
        d = pd.read_csv(base + ".csv")
    else:
        raise FileNotFoundError(f"pas de données futures pour {code} dans {DOSSIER} (achat Databento en attente)")
    t = pd.to_datetime(d["ts_event"], utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    return pd.DataFrame({"t": t, "o": d["open"].astype(float), "h": d["high"].astype(float),
                         "l": d["low"].astype(float), "c": d["close"].astype(float),
                         "v": d.get("volume", pd.Series(np.nan, index=d.index)).astype(float),
                         "inst": d.get("instrument_id", pd.Series(0, index=d.index))}).sort_values("t")


def seances(code: str, debut: str, fin: str, min_part: float = 0.85, ouverture: int = D.OUVERTURE):
    """(Seances, jours de roll, fiche E0). Contrôle d'horloge sur tout le fichier, puis tranche [debut, fin]."""
    d = lit(code).drop_duplicates("t")
    t = pd.DatetimeIndex(d["t"])
    pic = PIC.get(code, D.OUVERTURE)
    horloge = M.verifie_horloge(t, d["c"].to_numpy(), pic)
    mn = (t.hour * 60 + t.minute).to_numpy()
    garde = ~((mn >= 17 * 60) & (mn < 18 * 60))
    d, t, mn = d[garde], t[garde], mn[garde]
    seance = (t + pd.to_timedelta(np.where(mn >= 18 * 60, 1, 0), unit="D")).normalize()
    d = d.assign(seance=seance.to_numpy().astype("datetime64[D]"), m=np.where(mn >= 18 * 60, mn - 1440, mn))
    d = d[pd.DatetimeIndex(d.seance).day_of_week < 5]
    d = d[(d.seance >= np.datetime64(debut)) & (d.seance <= np.datetime64(fin))]
    roll = set(d.groupby("seance").inst.nunique().loc[lambda x: x > 1].index)
    roll |= {j for j, a, b in zip(sorted(d.seance.unique())[1:],
                                  d.groupby("seance").inst.first().iloc[:-1].to_numpy(),
                                  d.groupby("seance").inst.first().iloc[1:].to_numpy()) if a != b}
    n_att = D.CLOTURE - ouverture
    jours, debuts, garder = [], [], []
    for j, g in d.groupby("seance", sort=True):
        if ((g.m >= ouverture) & (g.m < D.CLOTURE)).sum() >= min_part * n_att:
            garder.append(g)
    g = pd.concat(garder) if garder else d.iloc[:0]
    jours, debuts = np.unique(g.seance.to_numpy(), return_index=True)
    s = D.Seances(jours, debuts, g.m.to_numpy().astype(np.int16), *(g[k].to_numpy() for k in "ohlc"))
    e0 = dict(code=code, seances=len(s), premiere=str(jours[0]) if len(jours) else None,
              derniere=str(jours[-1]) if len(jours) else None, jours_de_roll=len(roll), horloge=horloge,
              empreinte=labo.sha_fichier(os.path.join(DOSSIER, code + (".parquet" if os.path.exists(os.path.join(DOSSIER, code + ".parquet")) else ".csv"))))
    return s, {pd.Timestamp(x) for x in roll}, e0


def pour_experience(id_prereg, code, debut, fin, ouverture):
    o = labo.acces(id_prereg, code, debut, fin)
    s, roll, e0 = seances(code, debut, fin, ouverture=ouverture)
    return s, roll, dict(e0=e0, ouverture=o)
