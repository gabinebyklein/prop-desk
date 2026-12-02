"""La cassure d'O1 sur des séances fabriquées (aucune donnée réelle)."""
import numpy as np

from desk import donnees as D
from desk.experiences import o1


def _jour(b):
    m = np.array(sorted(b), dtype=np.int16)
    return D.Jour(np.datetime64("2016-03-01"), m, *(np.array([b[k][i] for k in m], float) for i in range(4)))


def _plat(p=100.0):
    return {m: (p, p, p, p) for m in range(480, 960)}


def test_cassure_haussiere_cible_2R():
    b = _plat()
    for m in range(570, 575):
        b[m] = (100, 101, 99, 100)                        # range 5 min : 99-101
    b[580] = (100.5, 101.5, 100.5, 101.5)                 # cassure à 101
    b[600] = (101.5, 105.5, 101.5, 105.0)                 # cible 2 R = 101 + 2 × 2 = 105
    s, p_in, risque, px, issue = o1.trade(_jour(b), 570, 5, "2R", stop_min=0.5)
    assert (s, p_in, risque, issue, px) == (1, 101, 2, "cible", 105)


def test_range_trop_etroit_et_pas_de_cassure():
    b = _plat()
    assert o1.trade(_jour(b), 570, 5, "fin", stop_min=0.5) is None    # range nul < stop_min
    for m in range(570, 575):
        b[m] = (100, 101, 99, 100)
    assert o1.trade(_jour(b), 570, 5, "fin", stop_min=0.5) is None    # jamais cassé


def test_sortie_fin_de_seance_et_fenetre_de_120_min():
    b = _plat()
    for m in range(500, 530):
        b[m] = (100, 101, 99, 100)                        # range 30 min à 08:20 (500)
    b[700] = (99, 99, 90, 90)                             # 11:40 : hors fenêtre (500 + 120 = 620)
    assert o1.trade(_jour(b), 500, 30, "fin", stop_min=0.5) is None
    b[600] = (99.5, 99.5, 98.5, 98.5)                     # 10:00 : cassure baissière à 99
    s, p_in, risque, px, issue = o1.trade(_jour(b), 500, 30, "fin", stop_min=0.5)
    assert s == -1 and p_in == 99 and issue == "heure" and px == 100     # les barres reviennent à 100 jusqu à 16:00
