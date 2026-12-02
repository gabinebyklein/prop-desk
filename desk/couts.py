"""Le filtre de viabilité économique : une stratégie peut-elle, MATHÉMATIQUEMENT, supporter les coûts minimaux ?

Conversions (toutes testées dans tests/test_couts.py) :
  ticks   = dollars / valeur_tick                      (ex. 1,75 $ sur NQ = 0,35 tick)
  prix    = ticks × taille_tick                        (ex. 1,7 tick sur NQ = 0,425 point)
  R       = prix / risque_du_trade (en prix)           (ex. 0,425 point pour un risque de 10 points = 0,0425 R)
Coût physique minimal d'un aller-retour (ordres au marché) = 1 tick d'écart + commissions aller-retour (en ticks).
C'est un MINIMUM : frais de bourse peut-être non inclus, glissement au-delà de l'écart non compté.

Pour chaque variante, sur la période jugée (valeurs regroupées par date, comme le moteur) :
  brut              espérance avant frais (R)
  cout_plancher     coût minimal moyen (R) ;  net_plancher = brut - cout_plancher
  marge_porte       brut - (multiplicateur de la porte E2) × cout_plancher - seuil E2   (≥ 0 nécessaire pour passer E2)
  par marché        coût d'équilibre et coût maximal pour la porte, en TICKS DU CONTRAT étudié
Verdict :
  « impossible »               même au coût minimal, la condition d'espérance de la porte E2 ne peut pas tenir → rejet immédiat
  « potentiellement viable »   tient au coût minimal, mais plus avec 1 tick de glissement en plus
  « robuste aux coûts »        tient encore avec 1 tick de glissement en plus
  « plancher inconnu »         une commission manque : on ne suppose rien, pas de rejet par ce filtre
"""
from __future__ import annotations

import tomllib
from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import labo

ECART_MIN_TICKS = 1.0          # règle du CME : un écart achat/vente ne peut pas être inférieur à 1 tick
GLISSEMENT_ROBUSTE_TICKS = 1.0  # marge de sécurité pour le verdict « robuste »


@dataclass(frozen=True)
class Contrat:
    code: str
    marche: str
    tick: float
    valeur_tick: float
    commission_cote: float | None


def contrats() -> dict[str, Contrat]:
    with open(labo.dossier() / "contrats.toml", "rb") as f:
        d = tomllib.load(f)
    return {k: Contrat(k, v["marche"], float(v["tick"]), float(v["valeur_tick"]), v.get("commission_cote"))
            for k, v in d.items()}


def dollars_en_ticks(c: Contrat, dollars: float) -> float:
    return dollars / c.valeur_tick


def ticks_en_prix(c: Contrat, ticks: float) -> float:
    return ticks * c.tick


def prix_en_R(prix, risque):
    return np.asarray(prix, float) / np.asarray(risque, float)


def commission_ticks(c: Contrat) -> float | None:
    """Commissions ALLER-RETOUR exprimées en ticks du contrat (deux côtés)."""
    return None if c.commission_cote is None else dollars_en_ticks(c, 2 * c.commission_cote)


def plancher_ticks(c: Contrat, glissement: float = 0.0) -> float | None:
    com = commission_ticks(c)
    return None if com is None else ECART_MIN_TICKS + com + glissement


def cout_R(c: Contrat, risque_prix, ticks: float):
    """Coût de `ticks` ticks, en R, pour des trades de risque `risque_prix` (en unités de prix)."""
    return prix_en_R(ticks_en_prix(c, ticks), risque_prix)


def _par_date(t, col):
    return t.groupby("date")[col].mean()


def viabilite(tr: pd.DataFrame, contrat_par_marche: dict, seuil: float = 0.08, mult: float = 1.5) -> dict:
    """`tr` : date, marche, variante, brut_R, risque (prix). Renvoie le diagnostic par variante."""
    cs = contrats()
    out = {}
    for v, g in tr.groupby("variante"):
        g = g.copy()
        inconnus = sorted({m for m in g.marche.unique() if plancher_ticks(cs[contrat_par_marche[m]]) is None})
        if inconnus:
            out[v] = dict(verdict="plancher inconnu", raison=f"commission inconnue pour {inconnus}")
            continue
        pl = {m: plancher_ticks(cs[contrat_par_marche[m]]) for m in g.marche.unique()}
        g["c_plancher"] = [float(cout_R(cs[contrat_par_marche[m]], r, pl[m])) for m, r in zip(g.marche, g.risque)]
        g["c_robuste"] = [float(cout_R(cs[contrat_par_marche[m]], r, pl[m] + GLISSEMENT_ROBUSTE_TICKS))
                          for m, r in zip(g.marche, g.risque)]
        g["r_tick"] = [float(cout_R(cs[contrat_par_marche[m]], r, 1.0)) for m, r in zip(g.marche, g.risque)]
        brut = float(_par_date(g, "brut_R").mean())
        cp, cr = float(_par_date(g, "c_plancher").mean()), float(_par_date(g, "c_robuste").mean())
        marge = brut - mult * cp - seuil
        verdict = ("impossible" if marge < 0 else
                   "potentiellement viable" if brut - mult * cr - seuil < 0 else "robuste aux coûts")
        marches = {}
        for m, x in g.groupby("marche"):
            b, k = float(x.brut_R.mean()), float(x.r_tick.mean())
            marches[m] = dict(contrat=contrat_par_marche[m], brut_R=round(b, 4), un_tick_en_R=round(k, 4),
                              plancher_ticks=round(pl[m], 2), equilibre_ticks=round(b / k, 2) if k > 0 else None,
                              porte_ticks=round((b - seuil) / (mult * k), 2) if k > 0 else None)
        out[v] = dict(verdict=verdict, brut_R=round(brut, 4), cout_plancher_R=round(cp, 4), net_plancher_R=round(brut - cp, 4),
                      marge_porte_R=round(marge, 4), cout_robuste_R=round(cr, 4), par_marche=marches)
    return out
