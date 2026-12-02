"""Famille « retour » : fourniture de liquidité après un excès de la matinée.

Mécanisme (Grossman & Miller 1988 ; Nagel 2012, Review of Financial Studies, « Evaporating Liquidity », cités de
mémoire) : un mouvement brutal causé par une demande de liquidité (et non par une information) se retourne en
partie, car ceux qui fournissent la liquidité exigent une prime ; cette prime est PLUS FORTE quand la volatilité
est élevée (moins de capital disponible pour la porter). Prédiction écrite d'avance : régime « agite » > « calme ».

Règle : mouvement de 09:30 à 11:00 NY ; s'il dépasse `seuil` × son ampleur habituelle (60 séances précédentes),
on prend le sens CONTRAIRE à 11:00 et on sort à 15:55. Pas de stop (niveau 1 : mesurer le phénomène) ;
unité R = ampleur habituelle de la fenêtre 11:00 → 15:55.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import simulation as S

NOM = "retour"
DESCRIPTION = "contre-tendance à 11:00 après un mouvement 09:30→11:00 excessif, sortie 15:55, conditionnable au régime de volatilité"
BORNES = {"seuil": [1.0, 1.5, 2.0, 2.5, 3.0], "regime": ["tous", "agite", "normal", "calme"]}


def trades(s, p) -> list[dict]:
    reg = S.regime_vol(s)
    mvt, fen, px = [], [], []
    for k in range(len(s)):
        J = s.jour(k)
        a, b, e, f = S.px_debut(J, 570), S.px_fin(J, 660), S.px_debut(J, 660), S.px_fin(J, 955)
        ok = None not in (a, b, e, f)
        mvt.append(b - a if ok else np.nan)
        fen.append(f - e if ok else np.nan)
        px.append((e, f) if ok else None)
    u_mvt, u_fen = S.moyenne_passee_abs(mvt), S.moyenne_passee_abs(fen)
    out = []
    for k in range(len(s)):
        if px[k] is None or not (np.isfinite(u_mvt[k]) and np.isfinite(u_fen[k]) and u_fen[k] > 0):
            continue
        if abs(mvt[k]) < p["seuil"] * u_mvt[k] or (p["regime"] != "tous" and reg[k] != p["regime"]):
            continue
        out.append(dict(date=pd.Timestamp(s.jours[k]), sens=-int(np.sign(mvt[k])), entree=px[k][0], sortie=px[k][1],
                        risque=u_fen[k], issue="heure"))
    return out
