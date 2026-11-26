"""Le bot fait ce que le backtest a mesuré, et le bouton d'arrêt arrête tout."""
import numpy as np
import pytest

from desk import backtest as B
from desk import donnees as D
from desk import strategies as S
from desk.bot import alertes, arret, flux
from desk.bot.bot import Bot
from desk.regles import firmes

try:
    SE = D.charge()
    CTX = D.contexte(SE)
except SystemExit:
    SE = None

CFG = dict(idee="test", valide=False, famille="orb", firme="ftmo-2step", mode_taille="fixe", risque=0.002,
           reglages=dict(minutes=15, cible=2.0, stop="oppose", limite=11 * 60), garde_fous={"arret_objectif": False})


@pytest.mark.skipif(SE is None, reason="données absentes")
def test_papier_egal_backtest():
    k0 = SE.indice("2025-03-03")
    bot = Bot(dict(CFG), firmes()["ftmo-2step"])
    attendu = B.tableau(S.trades(SE, CTX, "orb", CFG["reglages"], SE.jours[k0], SE.jours[k0 + 29]))
    for k in range(k0, k0 + 30):
        bot.seance(flux.rejeu(SE.jour(k)), CTX.iloc[k], SE.jours[k])
    assert len(bot.trades) == len(attendu) > 10
    assert np.allclose([t["R"] for t in bot.trades], attendu.R.to_numpy(), atol=1e-9)


@pytest.mark.skipif(SE is None, reason="données absentes")
def test_bouton_arret():
    k = SE.indice("2025-03-04")
    J = SE.jour(k)
    bot = Bot(dict(CFG), firmes()["ftmo-2step"])
    arret.effacer()

    def flux_avec_arret():
        for barre in flux.rejeu(J):
            if bot.papier.position is not None:      # dès qu'une position est ouverte, on appuie sur le bouton
                arret.demander("test")
            yield barre
    try:
        bot.seance(flux_avec_arret(), CTX.iloc[k], J.date)
    finally:
        arret.effacer()
    assert bot.fini.startswith("bouton d'arrêt")
    assert bot.papier.position is None and bot.papier.attente is None
    assert any("ARRÊT D'URGENCE" in m for m in alertes.envoyes)


def test_refuse_le_reel_sans_validation():
    with pytest.raises(SystemExit):
        Bot(dict(CFG), firmes()["ftmo-2step"], reel=object())
