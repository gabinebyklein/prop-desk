"""Famille « orb » : cassure du range d'ouverture (même logique que l'expérience O1).

Mécanisme (Crabel 1990 ; Holmberg, Lönnbark & Lundström 2013, Finance Research Letters ; Zarattini & Aziz 2023,
cités de mémoire) : à l'ouverture de la séance principale, le déséquilibre d'ordres se prolonge dans le sens de
la sortie du range. ARCHIVÉE sur NQ, ES, GC, 6E (labo/archives.toml) : cette famille ne sert qu'aux marchés
futures jamais vus (O1 : RTY, YM, ZN, 6E en futures).

Règle : range [ouverture, ouverture + minutes) ; ordre stop des deux côtés jusqu'à ouverture + 120 min ; stop
de l'autre côté ; cible 1 R, 2 R ou fin de séance (15:59) ; deux côtés dans la même barre = -1 R ; range
inférieur à 0,05 × ATR14 → pas de trade. Unité R = largeur du range (le vrai risque du trade).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import simulation as S
from . import minute_seance

NOM = "orb"
DESCRIPTION = "cassure du range d'ouverture (5/15/30 min), stop de l'autre côté, cible 1 R / 2 R / fin de séance"
BORNES = {"ouverture": ["08:00", "08:20", "09:30"], "minutes": [5, 15, 30], "sortie": ["1R", "2R", "fin"]}


def trades(s, p) -> list[dict]:
    atr = S.atr14(s)
    ouv, n = minute_seance(p["ouverture"]), int(p["minutes"])
    out = []
    for k in range(len(s)):
        J = s.jour(k)
        rg = np.nonzero((J.m >= ouv) & (J.m < ouv + n))[0]
        fen = np.nonzero((J.m >= ouv + n) & (J.m < ouv + 120) & (J.m < S.H1600))[0]
        if not np.isfinite(atr[k]) or len(rg) < max(3, int(0.8 * n)) or not len(fen):
            continue
        H, L = J.h[rg].max(), J.l[rg].min()
        if H - L < 0.05 * atr[k]:
            continue
        for i in fen:
            up, dn = J.h[i] > H, J.l[i] < L
            if up and dn:
                out.append(dict(date=pd.Timestamp(s.jours[k]), sens=1, entree=H, sortie=L, risque=H - L, issue="deux côtés"))
                break
            if up or dn:
                sg = 1 if up else -1
                p_in = max(H, J.o[i]) if sg > 0 else min(L, J.o[i])
                stop = L if sg > 0 else H
                risque = sg * (p_in - stop)
                cible = None if p["sortie"] == "fin" else p_in + sg * float(p["sortie"][0]) * risque
                px, issue = S.sortie(J, i, sg, p_in, stop, cible)
                out.append(dict(date=pd.Timestamp(s.jours[k]), sens=sg, entree=p_in, sortie=px, risque=risque, issue=issue))
                break
    return out
