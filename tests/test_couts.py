"""Conversions ticks ↔ prix ↔ dollars ↔ R et filtre de viabilité : valeurs calculées à la main."""
import math

import pandas as pd
import pytest

from desk import couts as K


@pytest.fixture
def cs():
    return K.contrats()


@pytest.mark.parametrize("code, attendu", [
    ("ES", 1 + 3.50 / 12.50),     # 1,28 tick
    ("MES", 1 + 1.00 / 1.25),     # 1,80
    ("NQ", 1 + 3.50 / 5.00),      # 1,70
    ("MNQ", 1 + 1.00 / 0.50),     # 3,00 : la commission d'un micro pèse 2 ticks
    ("GC", 1 + 4.60 / 10.00),     # 1,46
    ("MGC", 1 + 1.60 / 1.00),     # 2,60
    ("6E", 1 + 4.80 / 6.25),      # 1,768
    ("YM", 1 + 3.50 / 5.00),
    ("RTY", 1 + 3.50 / 5.00),
])
def test_plancher_en_ticks(cs, code, attendu):
    assert math.isclose(K.plancher_ticks(cs[code]), attendu, rel_tol=1e-12)


def test_conversions_une_a_une(cs):
    nq, mnq = cs["NQ"], cs["MNQ"]
    assert math.isclose(K.dollars_en_ticks(nq, 1.75), 0.35)
    assert math.isclose(K.ticks_en_prix(nq, 1.7), 0.425)
    assert math.isclose(float(K.cout_R(nq, 10.0, 1.7)), 0.0425)          # 0,425 pt / 10 pts de risque
    # même risque en points, même coût en points pour MNQ et NQ si les ticks sont égaux…
    assert math.isclose(float(K.cout_R(mnq, 10.0, 1.0)), float(K.cout_R(nq, 10.0, 1.0)))
    # …mais le plancher du micro est plus lourd (commission 2 ticks contre 0,7)
    assert K.plancher_ticks(mnq) > K.plancher_ticks(nq)
    e6 = cs["6E"]
    assert math.isclose(K.ticks_en_prix(e6, 2), 0.0001)                  # 2 ticks de 0,00005


def test_commission_inconnue_jamais_supposee(cs):
    assert K.commission_ticks(cs["ZN"]) is None and K.plancher_ticks(cs["M6E"]) is None


def _tr(brut, risque, marche="NQ", n=200):
    d = pd.bdate_range("2016-01-04", periods=n)
    return pd.DataFrame(dict(date=d, marche=marche, variante="v", brut_R=brut, risque=risque))


def test_verdicts_de_viabilite():
    # NQ, risque 10 pts : plancher 1,7 tick = 0,0425 R ; porte : brut ≥ 0,08 + 1,5 × 0,0425 = 0,14375
    assert K.viabilite(_tr(0.10, 10.0), {"NQ": "NQ"})["v"]["verdict"] == "impossible"
    # robuste si brut ≥ 0,08 + 1,5 × (2,7 ticks = 0,0675 R) = 0,18125
    assert K.viabilite(_tr(0.16, 10.0), {"NQ": "NQ"})["v"]["verdict"] == "potentiellement viable"
    assert K.viabilite(_tr(0.20, 10.0), {"NQ": "NQ"})["v"]["verdict"] == "robuste aux coûts"
    # le même brut sur MNQ (plancher 3 ticks = 0,075 R) devient impossible : 0,16 < 0,08 + 0,1125
    assert K.viabilite(_tr(0.16, 10.0), {"NQ": "MNQ"})["v"]["verdict"] == "impossible"
    v = K.viabilite(_tr(0.16, 10.0), {"NQ": "NQ"})["v"]
    assert math.isclose(v["cout_plancher_R"], 0.0425) and math.isclose(v["par_marche"]["NQ"]["plancher_ticks"], 1.7)
    assert math.isclose(v["par_marche"]["NQ"]["equilibre_ticks"], 0.16 / 0.025, rel_tol=1e-3)   # 6,4 ticks


def test_plancher_inconnu_ne_rejette_pas():
    assert K.viabilite(_tr(0.5, 1.0, marche="ZN"), {"ZN": "ZN"})["v"]["verdict"] == "plancher inconnu"
