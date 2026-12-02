"""V2 — Préfiltre d'amplitude : faut-il seulement lancer cette expérience ?

AVANT tout pré-enregistrement et tout jugement, on mesure sur la période d'EXPLORATION (2010-2014), pour chaque
variante et chaque marché, la TAILLE habituelle du risque des trades de la famille (son unité R), jamais leur sens
ni leur résultat. On en déduit :
  cout_min_R   coût physique minimal d'un aller-retour, en R (desk/couts.py : 1 tick d'écart + commissions Lucid) ;
  brut_requis  effet avant frais qu'il FAUDRAIT pour tenir la condition d'espérance de la porte E2 au coût minimal :
               seuil E2 + multiplicateur × cout_min_R ;
  effet_detectable  plus petit effet que la construction pourrait voir (puissance 80 %, Bonferroni sur les variantes,
               σ du plan de préfiltre), à partir du nombre de trades projeté.
Verdict par variante :
  « irréaliste »     brut_requis > effet plausible maximal (labo/prefiltre.toml) : ne pas lancer ;
  « indétectable »   brut_requis ≤ plausible, mais effet_detectable > effet plausible maximal : trop peu de trades ;
  « à lancer »       sinon.
Une hypothèse n'est envoyée au moteur que si au moins une variante est « à lancer ».

Garantie : ce module ne lit que les dates et le `risque` des trades (jamais `sens`, `entree`, `sortie`) ; l'accès aux
données passe par labo.acces_amplitude, limité à l'exploration et journalisé.
"""
from __future__ import annotations

import json
import tomllib

import numpy as np
import pandas as pd

from . import couts as K
from . import donnees as D
from . import familles as FAM
from . import labo, marches as M, moteur
from . import stats as T

CHAMPS_LUS = ("date", "risque")


def _parametres():
    with open(labo.dossier() / "prefiltre.toml", "rb") as f:
        return tomllib.load(f)


def _seances_exploration(marche, motif):
    P = labo.plan()["periodes"]["exploration"]
    debut = "2010-11-15" if marche in ("NQ", "ES") else P[0]
    labo.acces_amplitude(marche, debut, P[1], motif)
    s = D.charge() if marche == "NQ" else M.charge(marche)[0]
    return M.tranche(s, debut, P[1])


def amplitudes(famille, grille: dict, seances_par_marche: dict) -> pd.DataFrame:
    """Une ligne par trade : variante, marche, date, risque. RIEN d'autre n'est gardé du trade."""
    lignes = []
    for p in moteur.variantes(grille):
        nom = moteur.nom_variante(p)
        for m, s in seances_par_marche.items():
            for t in famille.trades(s, p):
                lignes.append(dict(variante=nom, marche=m, **{k: t[k] for k in CHAMPS_LUS}))
    return pd.DataFrame(lignes, columns=["variante", "marche", *CHAMPS_LUS])


def juge(amp: pd.DataFrame, contrats: dict, n_variantes: int) -> dict:
    prm = _parametres()
    E2 = labo.plan()["portes"]["E2"]
    cs = K.contrats()
    out = {}
    for v, g in amp.groupby("variante"):
        pl = {m: K.plancher_ticks(cs[contrats[m]]) for m in g.marche.unique()}
        if any(x is None for x in pl.values()):
            out[v] = dict(verdict="plancher inconnu")
            continue
        c = np.array([float(K.cout_R(cs[contrats[m]], r, pl[m])) for m, r in zip(g.marche, g.risque)])
        cout_min = float(pd.Series(c, index=g.date.to_numpy()).groupby(level=0).mean().mean())
        requis = E2["esperance_min_R"] + E2["cout_stress"] * cout_min
        n_dates = int(g.date.nunique() * prm["projection_construction"])
        k_eff = max(1.0, g.marche.nunique() ** 0.5)           # prudence : marchés liés comptés comme √K marchés
        n_eff = int(n_dates * k_eff)
        z = T.puissance_trades(1.0, 1.0, n_variantes)           # (z_seuil + z_puissance)² pour μ = σ = 1
        detectable = prm["sigma_R"] * (z / max(n_eff, 1)) ** 0.5
        verdict = ("irréaliste" if requis > prm["effet_plausible_max_R"] else
                   "indétectable" if detectable > prm["effet_plausible_max_R"] else "à lancer")
        out[v] = dict(verdict=verdict, cout_min_R=round(cout_min, 4), brut_requis_R=round(requis, 4),
                      effet_detectable_R=round(detectable, 4), trades_exploration=int(len(g)), dates_exploration=n_dates)
    lancer = [v for v, x in out.items() if x["verdict"] == "à lancer"]
    return dict(variantes=out, decision="à lancer" if lancer else "ne pas lancer", variantes_a_lancer=lancer,
                parametres=prm)


def evalue(nom: str, famille_nom: str, grille: dict, marches: list[str], contrats: dict | None = None) -> dict:
    """Préfiltre complet d'une hypothèse (accès journalisé, exploration seulement). Écrit labo/prefiltres/<nom>.json."""
    fam = FAM.CATALOGUE[famille_nom]
    FAM.verifie_grille(fam, grille)
    contrats = contrats or {m: m for m in marches}
    seances = {m: _seances_exploration(m, nom) for m in marches}
    res = juge(amplitudes(fam, grille, seances), contrats, len(moteur.variantes(grille)))
    res.update(nom=nom, famille=famille_nom, grille=grille, marches=marches, contrats=contrats)
    d = labo.dossier() / "prefiltres"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{nom}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str))
    return res
