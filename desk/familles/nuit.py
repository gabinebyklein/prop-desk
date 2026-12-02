"""Famille « nuit » : acheter à une heure fixe de la nuit, revendre à une heure fixe avant l'ouverture américaine.
Hypothèse (Boyarchenko, Larsen & Whelan, 2023, Review of Financial Studies, cité de mémoire) : sur les futures
d'indices américains, une part importante du rendement est gagnée la nuit, autour de l'ouverture européenne,
comme rémunération des teneurs de marché qui portent les déséquilibres de la séance précédente.

Unité de risque R : moyenne des |rendements| de la même fenêtre sur les 60 séances précédentes (au moins 40) ;
pas de stop (le phénomène se mesure d'abord tel quel ; la protection relève du niveau « prop »).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

NOM = "nuit"
DESCRIPTION = "achat à heure fixe la nuit, sortie à heure fixe avant 09:30 NY"
HEURES = ["18:00", "19:00", "20:00", "21:00", "22:00", "23:00", "00:00", "01:00", "02:00", "03:00",
          "04:00", "05:00", "06:00", "07:00", "08:00", "09:00", "09:25"]
BORNES = {"entree": HEURES[:-1], "sortie": HEURES[1:], "sens": [1, -1]}


def _prix_fenetre(J, a, b):
    """Ouverture de la première barre dans [a, a+10) et clôture de la dernière dans [b-10, b), sinon None."""
    i = np.nonzero((J.m >= a) & (J.m < a + 10))[0]
    j = np.nonzero((J.m >= b - 10) & (J.m < b))[0]
    if not len(i) or not len(j) or j[-1] < i[0]:
        return None
    return J.o[i[0]], J.c[j[-1]]


def trades(s, p) -> list[dict]:
    from . import minute_seance
    a, b = minute_seance(p["entree"]), minute_seance(p["sortie"])
    if not a < b:
        return []
    sens = int(p.get("sens", 1))
    px = [_prix_fenetre(s.jour(k), a, b) for k in range(len(s))]
    ret = np.array([np.nan if x is None else x[1] - x[0] for x in px])
    unite = pd.Series(np.abs(ret)).rolling(60, min_periods=40).mean().shift(1).to_numpy()
    out = []
    for k, x in enumerate(px):
        if x is None or not np.isfinite(unite[k]) or unite[k] <= 0:
            continue
        out.append(dict(date=pd.Timestamp(s.jours[k]), sens=sens, entree=x[0], sortie=x[1], risque=unite[k], issue="heure"))
    return out
