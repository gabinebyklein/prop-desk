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


def _cisd(J: Jour, e, sens):
    """Niveau CISD : ouverture de la première bougie de la dernière suite de bougies 1 min de couleur
    opposée au trade (baissières pour un achat) qui se termine à la barre extrême e (ou juste avant)."""
    contre = (J.c < J.o) if sens > 0 else (J.c > J.o)
    q = e
    while q >= 0 and not contre[q]:
        q -= 1
    if q < 0:
        return None
    while q - 1 >= 0 and contre[q - 1]:
        q -= 1
    return J.o[q]


def stdv(J: Jour, ctx, p):
    """Déviation de minuit (version mécanique) : la première jambe d'au moins 3 bougies 5 min de même
    couleur après 00:00 (avant 07:30) est projetée à −2 / −2,5 fois son amplitude dans son sens ; on
    trade CONTRE la jambe au premier contact de N(2) entre 07:30 et 12:00. Filtre « power of three » :
    plage Asie (18:00 → 00:00) ≤ 0,4 × ATR et un seul bord de l'Asie dépassé entre 02:00 et 05:00.
    Entrée `entree` = au contact ou sur CISD 1 min ; stop = extrême depuis le contact ± 0,02 × ATR
    (`stop` = "extreme"), ou le plus éloigné de l'entrée entre ce niveau et entrée ∓ 10,5 points
    (`stop` = "extreme_min", pour ne pas tomber sous le stop minimum du protocole)."""
    atr = ctx["atr"]
    if atr != atr or J.i(7 * 60 + 30) >= len(J.m):        # tout ce qui précède 07:30 doit être lu
        return []
    a0, a1 = J.i(-6 * 60), J.i(0)
    b0, b1 = J.i(2 * 60), J.i(5 * 60)
    if a1 == a0 or b1 == b0:
        return []
    ah, al = J.h[a0:a1].max(), J.l[a0:a1].min()
    if ah - al > 0.4 * atr:
        return []
    if (J.h[b0:b1].max() > ah) == (J.l[b0:b1].min() < al):   # aucun ou les deux bords : pas de trade
        return []
    # bougies 5 min de 00:00 à 07:30
    z0, z1 = J.i(0), J.i(7 * 60 + 30)
    if z1 == z0:
        return []
    bk = J.m[z0:z1] // 5
    _, st = np.unique(bk, return_index=True)
    fi = np.r_[st[1:], len(bk)] - 1
    seau = bk[st]
    o5, c5 = J.o[z0:z1][st], J.c[z0:z1][fi]
    h5, l5 = np.maximum.reduceat(J.h[z0:z1], st), np.minimum.reduceat(J.l[z0:z1], st)
    col = np.sign(c5 - o5)
    n5, r, jambe = len(st), 0, None
    for j in range(1, n5 + 1):
        suite = j < n5 and col[j] != 0 and col[j] == col[j - 1] and seau[j] == seau[j - 1] + 1
        if not suite:
            if col[r] != 0 and j - r >= 3:
                jambe = (r, j - 1)
                break
            r = j
    if jambe is None:
        return []
    r, e = jambe
    H, L = h5[r:e + 1].max(), l5[r:e + 1].min()
    A = H - L
    if A < 0.05 * atr:
        return []
    sens = -int(col[r])                                     # contre la jambe
    n2 = L - 2 * A if sens > 0 else H + 2 * A
    fin_sig = min(J.i(12 * 60), len(J.c))
    k0 = _premier((J.l <= n2) if sens > 0 else (J.h >= n2), J.i(int(seau[e]) * 5 + 5)) \
        if fin_sig > 0 else None
    if k0 is None or k0 >= fin_sig or J.m[k0] < 7 * 60 + 30:
        return []
    marge = 0.02 * atr
    smin = 10.5 if p.get("stop", "extreme") == "extreme_min" else None
    if p["entree"] == "touche":
        stop = J.l[k0] - marge if sens > 0 else J.h[k0] + marge
        return [dict(i=k0 + 1, sens=sens, stop_niveau=stop, stop_min_pts=smin, cible_r=p["cible"], fin=FIN)]
    ext, niveau = None, None
    for j in range(k0, fin_sig):
        x = J.l[j] if sens > 0 else J.h[j]
        if ext is None or (x < ext if sens > 0 else x > ext):
            ext, niveau = x, _cisd(J, j, sens)
        if niveau is not None and (J.c[j] > niveau if sens > 0 else J.c[j] < niveau):
            stop = ext - marge if sens > 0 else ext + marge
            return [dict(i=j + 1, sens=sens, stop_niveau=stop, stop_min_pts=smin, cible_r=p["cible"], fin=FIN)]
    return []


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
    "stdv": (stdv, {"entree": ["touche", "cisd"], "cible": [2.0, 3.0, 5.0], "stop": ["extreme", "extreme_min"]},
             stdv.__doc__),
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
