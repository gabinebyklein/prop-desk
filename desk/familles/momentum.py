"""Famille « momentum » : la dernière demi-heure prolonge le reste de la journée.

Mécanisme (Gao, Han, Li & Zhou 2018, Journal of Financial Economics ; Baltussen, Da, Lammers & Martens 2021,
Journal of Financial Economics, cités de mémoire) : les teneurs de marché vendeurs d'options (gamma négatif) et
les fonds à levier doivent couvrir en fin de séance DANS LE SENS du mouvement du jour ; l'effet est documenté sur
plus de 60 contrats à terme de toutes classes d'actifs, et plus fort les jours agités.
Prédiction écrite d'avance : régime « agite » > « calme ». Leçon D2 : une détention de 30 min paie lourdement les
frais ; le niveau 2 risque d'échouer même si le niveau 1 réussit.

Règle : r = clôture de 15:29 - clôture de 15:59 de la veille ; si |r| ≥ `seuil` × son ampleur habituelle,
entrée à 15:30 dans le sens de r, sortie à 15:59. Unité R = ampleur habituelle de la fenêtre 15:30 → 16:00.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import simulation as S

NOM = "momentum"
DESCRIPTION = "à 15:30, dans le sens du mouvement depuis la clôture de la veille, sortie 16:00 ; conditionnable au régime de volatilité"
BORNES = {"seuil": [0.0, 0.5, 1.0, 1.5], "regime": ["tous", "agite", "normal", "calme"]}


def trades(s, p) -> list[dict]:
    reg = S.regime_vol(s)
    clo = [S.px_fin(s.jour(k), 960) for k in range(len(s))]
    r, fen, px = [], [], []
    for k in range(len(s)):
        J = s.jour(k)
        c1529, e, f = S.px_fin(J, 930), S.px_debut(J, 930), S.px_fin(J, 960)
        prev = clo[k - 1] if k > 0 else None
        ok = None not in (c1529, e, f, prev)
        r.append(c1529 - prev if ok else np.nan)
        fen.append(f - e if ok else np.nan)
        px.append((e, f) if ok else None)
    u_r, u_fen = S.moyenne_passee_abs(r), S.moyenne_passee_abs(fen)
    out = []
    for k in range(len(s)):
        if px[k] is None or not (np.isfinite(u_r[k]) and np.isfinite(u_fen[k]) and u_fen[k] > 0) or r[k] == 0:
            continue
        if abs(r[k]) < p["seuil"] * u_r[k] or (p["regime"] != "tous" and reg[k] != p["regime"]):
            continue
        out.append(dict(date=pd.Timestamp(s.jours[k]), sens=int(np.sign(r[k])), entree=px[k][0], sortie=px[k][1],
                        risque=u_fen[k], issue="heure"))
    return out
