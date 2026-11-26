"""La bibliothèque de stratégies que l'agence a le droit d'essayer.

Que des familles PUBLIQUES et connues (cassure de range d'ouverture, canal de Donchian, momentum
intrajournalier, comblement de gap, retour à la moyenne, et un pile ou face de référence). Le travail
de l'agence n'est pas d'inventer une formule secrète : c'est de choisir une famille, d'écrire AVANT
de regarder les données pourquoi elle devrait marcher, puis de la soumettre aux tests.

Chaque famille est une fonction `signaux(J, ctx, p)` qui ne lit que les barres déjà terminées :
elle renvoie des signaux : indice de la barre d'entrée (la barre qui suit la dernière barre lue), sens,
stop (en points ou en niveau de prix), cible (en R, en niveau, ou aucune), minute de sortie forcée. Le même code tourne en backtest et dans le bot en direct (voir tests/test_futur.py,
qui vérifie qu'aucune famille ne regarde vers le futur).
"""
from __future__ import annotations

import hashlib
import itertools

import numpy as np

from .backtest import resout
from .donnees import CLOTURE, OUVERTURE, Jour

FIN = CLOTURE - 5            # sortie forcée 15:55 : à plat avant la clôture (règle de toutes les prop firms futures)


def _premier(cond, debut):
    k = np.flatnonzero(cond[debut:])
    return int(debut + k[0]) if len(k) else None


def orb(J: Jour, ctx, p):
    """Cassure du range d'ouverture : le plus haut et le plus bas des `minutes` premières minutes,
    puis la première clôture au-delà avant `limite`. Stop de l'autre côté du range (ou au milieu)."""
    a, b = J.i(OUVERTURE), J.i(OUVERTURE + p["minutes"])
    fin_signal = J.i(p["limite"])
    if b >= len(J.c) or b - a < p["minutes"] * 0.8 or J.m[a] != OUVERTURE:
        return []
    hi, lo = J.h[a:b].max(), J.l[a:b].min()
    c = J.c[:fin_signal]
    k = _premier((c > hi) | (c < lo), b)
    if k is None:
        return []
    sens = 1 if J.c[k] > hi else -1
    niveau = (hi + lo) / 2 if p["stop"] == "milieu" else (lo if sens > 0 else hi)
    return [dict(i=k + 1, sens=sens, stop_niveau=niveau, cible_r=p["cible"], fin=FIN)]


def donchian(J: Jour, ctx, p):
    """Canal de Donchian intrajournalier : clôture au-dessus du plus haut (ou sous le plus bas) des
    `fenetre` dernières minutes, entre 10:00 et 14:00. Stop = `stop_atr` × ATR quotidien."""
    w = p["fenetre"]
    a, z = J.i(10 * 60), J.i(14 * 60)
    if a < w or ctx["atr"] != ctx["atr"]:
        return []
    for k in range(a, min(z, len(J.c))):
        hi, lo = J.h[k - w:k].max(), J.l[k - w:k].min()
        if J.c[k] > hi or J.c[k] < lo:
            return [dict(i=k + 1, sens=1 if J.c[k] > hi else -1, stop_pts=p["stop_atr"] * ctx["atr"],
                         cible_r=p["cible"], fin=FIN)]
    return []


def momentum(J: Jour, ctx, p):
    """Momentum intrajournalier (Gao, Han, Li et Zhou, Journal of Financial Economics, 2018) : le
    rendement de la première demi-heure (clôture de la veille → 10:00) annonce celui de la dernière.
    Entrée à 15:30 dans le même sens si le mouvement dépasse `seuil` × ATR, sortie à la clôture."""
    k10, k15 = J.i(10 * 60) - 1, J.i(15 * 60 + 30) - 1
    if k10 < 0 or k15 < 0 or k15 >= len(J.c) or J.m[k15] != 15 * 60 + 29 or ctx["atr"] != ctx["atr"]:
        return []
    r = J.c[k10] - ctx["clot_veille"]
    if abs(r) < p["seuil"] * ctx["atr"]:
        return []
    return [dict(i=k15 + 1, sens=1 if r > 0 else -1, stop_pts=p["stop_atr"] * ctx["atr"], cible_r=None, fin=CLOTURE)]


def gap(J: Jour, ctx, p):
    """Comblement de gap : si l'ouverture s'écarte de la clôture de la veille de plus de `seuil` × ATR,
    on parie sur le retour vers la clôture de la veille (cible = gap comblé). Stop = `stop_gap` × gap."""
    a = J.i(OUVERTURE)
    if a >= len(J.o) or J.m[a] != OUVERTURE or ctx["atr"] != ctx["atr"]:
        return []
    g = J.o[a] - ctx["clot_veille"]                  # connu dès la fin de la barre de 09:30 : entrée à 09:31
    if abs(g) < p["seuil"] * ctx["atr"]:
        return []
    return [dict(i=a + 1, sens=-1 if g > 0 else 1, stop_pts=p["stop_gap"] * abs(g),
                 cible_niveau=ctx["clot_veille"], fin=p["sortie"])]


def retour(J: Jour, ctx, p):
    """Retour à la moyenne : quand le prix s'écarte de `z` écarts-types de sa moyenne des `fenetre`
    dernières minutes (entre 10:00 et 15:00), on parie sur le retour. Stop = `stop_atr` × ATR,
    cible = `cible` R. Au plus un trade par jour."""
    w = p["fenetre"]
    a, z = J.i(10 * 60), min(J.i(15 * 60), len(J.c))
    if a < w or ctx["atr"] != ctx["atr"]:
        return []
    c = J.c
    cs = np.cumsum(np.r_[0.0, c]); cs2 = np.cumsum(np.r_[0.0, c * c])
    for k in range(a, z):
        moy = (cs[k + 1] - cs[k + 1 - w]) / w
        et = np.sqrt(max((cs2[k + 1] - cs2[k + 1 - w]) / w - moy * moy, 1e-9))
        e = (c[k] - moy) / et
        if abs(e) >= p["z"]:
            return [dict(i=k + 1, sens=-1 if e > 0 else 1, stop_pts=p["stop_atr"] * ctx["atr"],
                         cible_r=p["cible"], fin=FIN)]
    return []


def pile(J: Jour, ctx, p):
    """La référence sans aucun avantage : un sens tiré à pile ou face (graine = la date) à `heure`.
    Sert à mesurer ce que vaut le contrat d'une prop firm à lui seul."""
    k = J.i(p["heure"])
    if ctx["atr"] != ctx["atr"] or k == 0 or J.m[k - 1] != p["heure"] - 1:
        return []
    graine = int(hashlib.sha256(str(J.date).encode()).hexdigest()[:8], 16)
    return [dict(i=k, sens=1 if graine % 2 else -1, stop_pts=p["stop_atr"] * ctx["atr"], cible_r=p["cible"], fin=FIN)]


# nom : (fonction, valeurs permises pour chaque réglage, description pour les agents)
FAMILLES = {
    "orb": (orb, {"minutes": [5, 15, 30, 60], "cible": [1.0, 1.5, 2.0, 3.0], "stop": ["oppose", "milieu"],
                  "limite": [11 * 60, 12 * 60]}, orb.__doc__),
    "donchian": (donchian, {"fenetre": [30, 60, 120, 240], "stop_atr": [0.1, 0.15, 0.25],
                            "cible": [None, 1.5, 2.0, 3.0]}, donchian.__doc__),
    "momentum": (momentum, {"seuil": [0.0, 0.1, 0.2, 0.3], "stop_atr": [0.1, 0.15, 0.25]}, momentum.__doc__),
    "gap": (gap, {"seuil": [0.1, 0.2, 0.3, 0.5], "stop_gap": [0.5, 1.0, 1.5], "sortie": [11 * 60, 12 * 60, FIN]},
            gap.__doc__),
    "retour": (retour, {"fenetre": [30, 60, 120], "z": [2.0, 2.5, 3.0], "stop_atr": [0.1, 0.15, 0.25],
                        "cible": [1.0, 1.5, 2.0]}, retour.__doc__),
    "pile": (pile, {"heure": [10 * 60, 11 * 60], "stop_atr": [0.1, 0.15, 0.25], "cible": [1.0, 2.0]}, pile.__doc__),
}


def grille(famille, choix: dict) -> list[dict]:
    """Toutes les combinaisons demandées, en refusant toute valeur hors de la bibliothèque."""
    dom = FAMILLES[famille][1]
    for k, v in choix.items():
        if k not in dom:
            raise ValueError(f"{famille} : réglage inconnu {k}")
        for x in v:
            if x not in dom[k]:
                raise ValueError(f"{famille} : {k}={x} hors des valeurs permises {dom[k]}")
    cles = list(dom)
    vals = [choix.get(k, [dom[k][0]]) for k in cles]
    return [dict(zip(cles, c)) for c in itertools.product(*vals)]


def trades(seances, ctx, famille, p, debut=None, fin=None):
    """Lance une famille sur toutes les séances entre debut et fin (dates incluses)."""
    f = FAMILLES[famille][0]
    k0 = 0 if debut is None else seances.indice(debut)
    k1 = len(seances) if fin is None else seances.indice(np.datetime64(fin, "D") + np.timedelta64(1, "D"))
    out = []
    for k in range(max(k0, 15), k1):
        J = seances.jour(k)
        c = ctx.iloc[k]
        for sig in f(J, c, p):
            if sig["i"] < len(J.o):
                t = resout(J, sig)
                if t is not None:
                    out.append(t)
    return out
