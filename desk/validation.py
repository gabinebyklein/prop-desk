"""Étape 3 de la vidéo : construire sur 2010-2019 sans regarder la suite, puis tester sur 2020 → aujourd'hui,
des années que la stratégie n'a jamais vues. Et battre un pile ou face.

Le « coffre » (2020 → aujourd'hui) ne s'ouvre qu'une fois par idée, et seulement si l'idée a passé la
construction. Chaque ouverture est comptée : plus on ouvre le coffre, plus il devient facile de trouver
un gagnant par chance, donc le seuil se durcit (correction de Bonferroni sur le nombre d'ouvertures).

Pourquoi la construction juge le SENS du signal et pas le gain net : les frais sont fixes en points
(≈ 2 points par aller-retour) alors que le Nasdaq bouge plus de 10 fois plus en points en 2026 qu'en 2012.
Un même signal paie donc plus de 10 fois plus de frais, en R, sur 2010-2019. Le pile ou face, lui, ne dépend pas des
frais (les deux sens les paient) : c'est le bon juge sur la construction. Le gain net, frais doublés
compris, se juge sur le coffre, c'est-à-dire sur les années qu'on tradera vraiment.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import backtest as B
from . import strategies as S

CONSTRUCTION = ("2010-11-15", "2019-12-31")
COFFRE = ("2020-01-01", None)
N_MIN = 150                 # trades minimum sur la construction
SEUIL = 0.05                # avant correction
ANNEES_POSITIVES = 4        # sur les années du coffre (2020 → 2026)


def construire(seances, ctx, famille, choix) -> dict:
    """Essaie toute la grille sur 2010-2019 ; garde la meilleure combinaison (plus petit p du pile ou face)."""
    combos = S.grille(famille, choix)
    lignes = []
    for p in combos:
        tr = S.trades(seances, ctx, famille, p, *CONSTRUCTION)
        df = B.tableau(tr)
        st, brut = B.stats(df), B.stats(B.tableau(tr, cout=0.0))
        pf = B.pile_ou_face(df, n=4000)
        lignes.append(dict(reglages=p, n=st["n"], espR=st["espR"], espR_brut=brut["espR"], p=pf["p"]))
    ok = [x for x in lignes if x["n"] >= N_MIN]
    meilleur = min(ok, key=lambda x: (x["p"], -x["espR_brut"])) if ok else max(lignes, key=lambda x: x["n"])
    seuil = SEUIL / len(combos)
    raisons = []
    if meilleur["n"] < N_MIN:
        raisons.append(f"trop peu de trades sur 2010-2019 ({meilleur['n']} < {N_MIN})")
    if meilleur["p"] >= seuil:
        raisons.append(f"ne bat pas le pile ou face sur 2010-2019 (p = {meilleur['p']:.3f}, il faut < {seuil:.4f} "
                       f"pour {len(combos)} combinaisons essayées)")
    if meilleur["espR_brut"] <= 0:
        raisons.append("perd même avant frais sur 2010-2019")
    return dict(combinaisons=len(combos), seuil=seuil, meilleur=meilleur, essais=lignes,
                passe=not raisons, raisons=raisons)


def ouvrir_coffre(seances, ctx, famille, reglages, ouvertures_avant: int) -> dict:
    """Le test sur les années jamais vues. Une seule fois par idée."""
    tr = S.trades(seances, ctx, famille, reglages, *COFFRE)
    df, df4 = B.tableau(tr), B.tableau(tr, cout=2 * B.COUT)
    st, st4 = B.stats(df), B.stats(df4)
    pf = B.pile_ou_face(df)
    n_ouv = ouvertures_avant + 1
    seuil = SEUIL / n_ouv
    par_an = df.groupby(df.date.dt.year).R.agg(["size", "sum", "mean"]).round(3) if len(df) else pd.DataFrame()
    annees = {int(a): dict(n=int(r["size"]), totR=round(float(r["sum"]), 1), espR=round(float(r["mean"]), 3))
              for a, r in par_an.iterrows()}
    positives = sum(1 for v in annees.values() if v["totR"] > 0)
    raisons = []
    if st["espR"] <= 0:
        raisons.append(f"perd sur 2020 → aujourd'hui, frais compris ({st['espR']:+.3f} R par trade)")
    if st4["espR"] <= 0:
        raisons.append(f"ne tient pas avec des frais doublés ({st4['espR']:+.3f} R par trade)")
    if pf["p"] >= seuil:
        raisons.append(f"ne bat pas le pile ou face sur les années jamais vues (p = {pf['p']:.3f}, il faut < {seuil:.4f} "
                       f"après {n_ouv} ouvertures du coffre)")
    if positives < ANNEES_POSITIVES:
        raisons.append(f"seulement {positives} années positives sur {len(annees)}")
    courbe = df[["date", "R"]].assign(cumul=df.R.cumsum().round(2))
    return dict(ouverture=n_ouv, seuil=seuil, stats=st, stats_frais_doubles=st4, pile_ou_face=pf, annees=annees,
                passe=not raisons, raisons=raisons,
                courbe=[[str(d.date()), float(c)] for d, c in zip(courbe.date, courbe.cumul)])
