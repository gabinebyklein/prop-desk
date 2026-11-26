"""Exporte tout ce que montre la page web dans web/data/desk.json (aucun calcul dans la page)."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import agence, backtest as B, donnees as D, strategies as S, validation as V
from .bot import alertes, flux
from .bot.bot import Bot, charge_config
from .regles import firmes

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "web" / "data" / "desk.json"


def _frais_par_annee(s, ctx):
    """Le piège des frais : 2 points pèsent combien de R sur un stop de 0,15 ATR, année par année ?"""
    a = ctx.assign(an=ctx.index.year).dropna()
    g = a.groupby("an").agg(atr=("atr", "median"), prix=("ouv", "median"))
    return [dict(an=int(k), atr=round(float(r.atr), 1), prix=round(float(r.prix)),
                 frais_R=round(B.COUT / (0.15 * r.atr), 3)) for k, r in g.iterrows()]


def _regles():
    out = []
    for f in firmes().values():
        e = f.evaluation
        out.append(dict(id=f.id, nom=f.nom, plan=f.plan, marche=f.marche, prix=f.prix, prix_affiche=f.prix_affiche,
                        cibles=f.cibles, taille=e.taille, perte_max=e.perte_max, dd=e.dd, dd_blocage=e.dd_blocage,
                        perte_jour=e.perte_jour, consistance=f.consistance, jours_min=f.jours_min,
                        contrats_max=f.contrats_max, partage=f.paiement.partage, retrait_max=None
                        if f.paiement.retrait_max == float("inf") else f.paiement.retrait_max,
                        sources=f.sources, verifie_le=f.verifie_le, notes=f.notes))
    return out


def _journal_bot(s, ctx, n=10):
    """Rejoue les n dernières séances avec le bot d'exemple : ce que Discord aurait reçu."""
    cfg = charge_config(RACINE / "bots" / "exemple" / "bot.toml")
    bot = Bot(cfg, firmes()[cfg["firme"]])
    jours = []
    for k in range(len(s) - n, len(s)):
        alertes.envoyes.clear()
        bot.seance(flux.rejeu(s.jour(k)), ctx.iloc[k], s.jours[k])
        jours.append(dict(date=str(s.jours[k]), messages=list(alertes.envoyes)))
        if bot.fini:
            break
    return dict(config={k: v for k, v in cfg.items()}, jours=jours, gain=round(bot.gain()), fini=bot.fini)


def _nb_tests() -> int:
    import subprocess
    import sys
    r = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", str(RACINE / "tests")],
                       capture_output=True, text=True, cwd=RACINE)
    return sum("::" in l for l in r.stdout.splitlines())


def exporter():
    s = D.charge()
    ctx = D.contexte(s)
    reg = agence.registre()
    seances = [json.loads(p.read_text()) for p in sorted((agence.REG / "seances").glob("*.json"))] \
        if (agence.REG / "seances").exists() else []
    contrat = json.loads((agence.REG / "contrat_seul.json").read_text())
    data = dict(
        maj=dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        donnees=dict(debut=str(s.jours[0]), fin=str(s.jours[-1]), seances=len(s), barres=int(len(s.m)),
                     construction=list(V.CONSTRUCTION), coffre=[V.COFFRE[0], str(s.jours[-1])]),
        seuils=dict(n_min=V.N_MIN, seuil=V.SEUIL, annees_positives=V.ANNEES_POSITIVES, cout=B.COUT),
        familles={k: " ".join(v[2].split()) for k, v in S.FAMILLES.items()},
        idees=reg, seances=seances, contrat=contrat, regles=_regles(),
        frais=_frais_par_annee(s, ctx), bot=_journal_bot(s, ctx),
        tests=_nb_tests())
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(json.dumps(data, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    print(f"{SORTIE.relative_to(RACINE)} : {len(reg)} idées, {len(seances)} séances, {SORTIE.stat().st_size // 1024} Ko")
