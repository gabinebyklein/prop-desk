"""Briques communes aux expériences du laboratoire : suivi d'un trade à la minute, ATR par séance,
résumé statistique regroupé par date. Mêmes conventions que l'expérience D1 :
- entrée connue à l'avance (ouverture d'une barre, ou niveau d'un ordre stop) ;
- stop compté d'abord si stop et cible tombent dans la même barre ;
- stop rempli au pire du niveau et de l'ouverture de la barre (trou franchi), cible au niveau exact ;
- sortie forcée à la clôture de la dernière barre avant `fin` (minute NY).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import stats as T

H1600 = 960


def sortie(J, k0, s, p_in, stop, cible, fin=H1600):
    """Suit le trade à partir de la barre k0 incluse. Renvoie (prix de sortie, issue)."""
    dernier = int(np.searchsorted(J.m, fin)) - 1
    for k in range(k0, dernier + 1):
        touche_stop = J.l[k] <= stop if s > 0 else J.h[k] >= stop
        touche_cible = cible is not None and (J.h[k] >= cible if s > 0 else J.l[k] <= cible)
        if touche_stop:
            return (min(stop, J.o[k]) if s > 0 else max(stop, J.o[k])) if k > k0 else stop, "stop"
        if touche_cible:
            return cible, "cible"
    return J.c[dernier], "heure"


def atr14(s) -> np.ndarray:
    """ATR des 14 séances PRÉCÉDENTES (plus haut - plus bas de toute la séance 18:00 → 17:00), NaN au début."""
    rng = np.array([s.jour(k).h.max() - s.jour(k).l.min() for k in range(len(s))])
    return pd.Series(rng).shift(1).rolling(14).mean().to_numpy()


def resume(t: pd.DataFrame, col="R", B=5000) -> dict:
    """Espérance par date (marchés regroupés), IC et p par bootstrap stationnaire, années, drawdown."""
    pdj = t.groupby("date")[col].mean()
    ic = T.ic_moyenne(pdj.to_numpy(), B=B)
    ans = pdj.groupby(pd.DatetimeIndex(pdj.index).year).mean()
    cum = t.groupby("date")[col].sum().cumsum()
    return dict(trades=int(len(t)), dates=int(len(pdj)), esperance_trade=round(float(t[col].mean()), 4),
                esperance_date=round(ic["moyenne"], 4), ic95=[round(ic["bas"], 4), round(ic["haut"], 4)],
                p_unilat=round(ic["p"], 4), t=round(ic["t"], 2),
                drawdown_R=round(float((cum - cum.cummax()).min()), 1) if len(cum) else float("nan"),
                annees={int(a): round(float(v), 3) for a, v in ans.items()},
                part_annees_positives=round(float((ans > 0).mean()), 3) if len(ans) else float("nan"))


def regime_vol(s) -> np.ndarray:
    """Régime de volatilité connu AVANT la séance : ATR14 (14 séances précédentes) rapporté à sa médiane des
    250 séances précédentes (au moins 120) ; « agite » > 1,1, « calme » < 0,9, sinon « normal » ; « inconnu » au début."""
    a = pd.Series(atr14(s))
    rel = (a / a.rolling(250, min_periods=120).median().shift(1)).to_numpy()
    return np.where(~np.isfinite(rel), "inconnu", np.where(rel > 1.1, "agite", np.where(rel < 0.9, "calme", "normal")))


def px_debut(J, minute, tol=10):
    """Ouverture de la première barre dans [minute, minute + tol), sinon None."""
    i = np.nonzero((J.m >= minute) & (J.m < minute + tol))[0]
    return J.o[i[0]] if len(i) else None


def px_fin(J, minute, tol=10):
    """Clôture de la dernière barre dans [minute - tol, minute), sinon None."""
    i = np.nonzero((J.m >= minute - tol) & (J.m < minute))[0]
    return J.c[i[-1]] if len(i) else None


def moyenne_passee_abs(x, n=60, mini=40) -> np.ndarray:
    """Moyenne des |x| des n séances PRÉCÉDENTES (au moins `mini` valides) : sert d'unité R ou de seuil."""
    return pd.Series(np.abs(np.asarray(x, float))).rolling(n, min_periods=mini).mean().shift(1).to_numpy()
