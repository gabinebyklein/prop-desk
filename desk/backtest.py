"""Étape 2 de la vidéo : un backtest qui paie les frais et le glissement.

Règles qui ne se négocient pas :
- on entre à l'OUVERTURE de la barre qui suit le signal, jamais au prix qui a produit le signal ;
- si le stop et la cible sont touchés dans la même barre, on compte le stop ;
- chaque trade paie COUT points aller-retour (écart achat/vente + glissement), et on vérifie
  que le résultat tient à 2 × COUT ;
- un stop plus serré que STOP_MIN points n'est pas pris : les frais le mangeraient.

Chaque trade garde aussi son pire et son meilleur moment (en R) : les règles des prop firms
se jugent sur le solde flottant, pas seulement à la sortie.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .donnees import Jour

COUT = 2.0          # points par aller-retour sur le Nasdaq 100 (CFD ou contrat micro, frais compris)
STOP_MIN = 10.0     # points


@dataclass
class Trade:
    date: np.datetime64
    sens: int            # +1 achat, -1 vente
    m_in: int            # minute NY d'entrée
    p_in: float
    risque: float        # distance au stop, en points
    sortie: str          # stop | cible | heure
    brut: float          # gain en points, sans frais
    mae: float           # pire moment, en points (≤ 0)
    mfe: float           # meilleur moment, en points (≥ 0)
    dd: float            # plus forte rechute depuis le meilleur moment du trade, en points (≥ 0)
    brut_inverse: float  # le même trade pris dans l'autre sens (pour le test du pile ou face)
    mae_i: float = 0.0   # pire moment, meilleur moment et rechute du trade inverse
    mfe_i: float = 0.0
    dd_i: float = 0.0
    m_out: int = 0

    def r(self, cout=COUT):
        return (self.brut - cout) / self.risque

    def r_inverse(self, cout=COUT):
        return (self.brut_inverse - cout) / self.risque


def _deroule(J: Jour, i, f, sens, p_in, stop, cible):
    """Rejoue le trade barre par barre. Renvoie (sortie, prix, k, mae, mfe, dd) en points."""
    h, l = J.h[i:f], J.l[i:f]
    if sens > 0:
        defav, fav = l - p_in, h - p_in
        touche_s, touche_c = l <= stop, (h >= cible) if cible is not None else None
    else:
        defav, fav = p_in - h, p_in - l
        touche_s, touche_c = h >= stop, (l <= cible) if cible is not None else None
    ks = int(np.argmax(touche_s)) if touche_s.any() else 10**9
    kc = int(np.argmax(touche_c)) if touche_c is not None and touche_c.any() else 10**9
    if ks == kc == 10**9:
        sortie, k, prix = "heure", len(h) - 1, J.c[f - 1]
    elif ks <= kc:                                   # même barre : le stop d'abord
        sortie, k, prix = "stop", ks, stop
    else:
        sortie, k, prix = "cible", kc, cible
    risque = abs(p_in - stop)
    d = np.maximum(defav[:k + 1], -risque)
    v = fav[:k + 1].copy()
    if sortie == "cible":
        v[-1] = min(v[-1], abs(cible - p_in))
    pic = np.maximum.accumulate(np.maximum(v, 0.0))
    dd = float(np.max(pic - d)) if len(d) else 0.0
    return sortie, prix, k, float(min(0.0, d.min())), float(max(0.0, v.max())), dd


def resout(J: Jour, sig: dict) -> Trade | None:
    """Exécute un signal : entrée à l'ouverture de la barre sig["i"], stop (sig["stop_pts"] points ou niveau
    sig["stop_niveau"], porté au moins à sig["stop_min_pts"] points de l'entrée s'il est donné), cible (sig["cible_r"] × risque, ou niveau sig["cible_niveau"], ou aucune), sortie
    forcée à la clôture de la dernière barre avant sig["fin"] (minute NY)."""
    i, sens = sig["i"], sig["sens"]
    f = J.i(sig["fin"])
    if i >= f:
        return None
    p_in = J.o[i]
    stop_pts = sig["stop_pts"] if sig.get("stop_pts") is not None else sens * (p_in - sig["stop_niveau"])
    stop_pts = max(stop_pts, sig.get("stop_min_pts") or 0.0)   # stop élargi au besoin (connu à l'entrée)
    if stop_pts < STOP_MIN:
        return None
    if sig.get("cible_niveau") is not None:
        cible_r = sens * (sig["cible_niveau"] - p_in) / stop_pts
        if cible_r <= 0:
            return None
    else:
        cible_r = sig.get("cible_r")
    out = []
    for s in (sens, -sens):
        stop = p_in - s * stop_pts
        cible = None if cible_r is None else p_in + s * cible_r * stop_pts
        out.append(_deroule(J, i, f, s, p_in, stop, cible))
    (so, px, k, mae, mfe, dd), inv = out[0], out[1]
    return Trade(J.date, sens, int(J.m[i]), p_in, stop_pts, so, sens * (px - p_in), mae, mfe, dd,
                 -sens * (inv[1] - p_in), inv[3], inv[4], inv[5], m_out=int(J.m[i + k]))


def tableau(trades, cout=COUT) -> pd.DataFrame:
    cols = ["date", "sens", "m_in", "m_out", "risque", "sortie", "R", "R_inverse", "mae_R", "mfe_R", "dd_R",
            "mae_R_inverse", "mfe_R_inverse", "dd_R_inverse"]
    if not trades:
        return pd.DataFrame(columns=cols)
    return pd.DataFrame([dict(date=pd.Timestamp(t.date), sens=t.sens, m_in=t.m_in, m_out=t.m_out, risque=t.risque,
                              sortie=t.sortie, R=t.r(cout), R_inverse=t.r_inverse(cout),
                              mae_R=(t.mae - cout / 2) / t.risque, mfe_R=t.mfe / t.risque, dd_R=t.dd / t.risque,
                              mae_R_inverse=(t.mae_i - cout / 2) / t.risque, mfe_R_inverse=t.mfe_i / t.risque,
                              dd_R_inverse=t.dd_i / t.risque)
                         for t in trades])


def stats(df: pd.DataFrame) -> dict:
    if len(df) == 0:
        return dict(n=0, gagnants=0, espR=0.0, totR=0.0, pf=0.0, pire_baisseR=0.0, par_an=0, t=0.0)
    r = df["R"].to_numpy()
    eq = np.cumsum(r)
    baisse = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min())
    g, p = r[r > 0].sum(), -r[r < 0].sum()
    ans = max(1.0, (df["date"].max() - df["date"].min()).days / 365.25)
    t = float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))) if len(r) > 1 and r.std() > 0 else 0.0
    return dict(n=len(r), gagnants=round(float((r > 0).mean()) * 100), espR=round(float(r.mean()), 3),
                totR=round(float(r.sum()), 1), pf=round(float(g / p), 2) if p else 99.0,
                pire_baisseR=round(baisse, 1), par_an=int(len(r) / ans), t=round(t, 2))


def pile_ou_face(df: pd.DataFrame, n=10000, graine=7) -> dict:
    """Le test de la vidéo : « les résultats doivent battre un pile ou face ».
    Mêmes jours, mêmes heures, même stop, même cible, mêmes frais : seul le sens est tiré au hasard.
    p = part des tirages qui font au moins aussi bien que la stratégie."""
    if len(df) == 0:
        return dict(p=1.0, hasard_moyR=0.0, hasard_p95R=0.0)
    rng = np.random.default_rng(graine)
    a, b = df["R"].to_numpy(), df["R_inverse"].to_numpy()
    tot = np.empty(n)
    for k in range(0, n, 1000):
        choix = rng.random((min(1000, n - k), len(a))) < 0.5
        tot[k:k + len(choix)] = np.where(choix, a, b).sum(axis=1)
    reel = a.sum()
    return dict(p=round(float((tot >= reel).mean()), 4), hasard_moyR=round(float(tot.mean()), 1),
                hasard_p95R=round(float(np.percentile(tot, 95)), 1))
