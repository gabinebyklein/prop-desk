"""Aucune stratégie ne regarde vers le futur.

Pour chaque signal trouvé sur une séance entière, on relance la stratégie sur la séance COUPÉE juste
avant la barre d'entrée (ce que le bot voit en direct) : elle doit sortir exactement le même signal.
Et sur chaque coupe plus courte, elle ne doit rien sortir d'exécutable plus tôt.
Nécessite les données (outils/telecharger.sh) ; sinon le test est sauté.
"""
import numpy as np
import pytest

from desk import donnees as D
from desk import strategies as S

try:
    SE = D.charge()
    CTX = D.contexte(SE)
except SystemExit:
    SE = None

REGLAGES = {
    "orb": dict(minutes=15, cible=2.0, stop="oppose", limite=11 * 60),
    "donchian": dict(fenetre=60, stop_atr=0.15, cible=2.0),
    "momentum": dict(seuil=0.1, stop_atr=0.15),
    "gap": dict(seuil=0.2, stop_gap=1.0, sortie=12 * 60),
    "retour": dict(fenetre=60, z=2.5, stop_atr=0.15, cible=1.0),
    "stdv": dict(entree="cisd", cible=2.0, stop="extreme_min"),
    "pile": dict(heure=10 * 60, stop_atr=0.15, cible=2.0),
}


@pytest.mark.skipif(SE is None, reason="données absentes")
@pytest.mark.parametrize("famille", list(REGLAGES))
def test_meme_signal_en_direct(famille):
    f, p = S.FAMILLES[famille][0], REGLAGES[famille]
    rng = np.random.default_rng(1)
    vus = 0
    for k in rng.choice(np.arange(20, len(SE)), size=40, replace=False):
        J, c = SE.jour(int(k)), CTX.iloc[int(k)]
        complets = [s for s in f(J, c, p) if s["i"] < len(J.o)]
        for s in complets:
            direct = f(J.coupe(s["i"]), c, p)
            assert direct and direct[0] == s, (famille, J.date, s, direct)
            vus += 1
        premier = complets[0]["i"] if complets else len(J.o)
        a = J.i(9 * 60 + 30)
        for n in range(a, premier, 7):              # aucune coupe plus courte ne doit déclencher plus tôt
            assert not [s for s in f(J.coupe(n), c, p) if s["i"] == n], (famille, J.date, n)
    assert vus > 0
