"""D2 sur des tranches fabriquées : une tranche qui monte toujours doit donner des achats gagnants,
et le signal n'utilise que le passé."""
import numpy as np

from desk.experiences import d2


def test_signal_du_passe_et_gain_sur_tranche_reguliere():
    rng = np.random.default_rng(0)
    R = rng.normal(0, 1, (3000, 3))
    R[:, 1] += 1.0                                    # la tranche 1 monte en moyenne
    tr = d2.trades_marche(R, cout=0.0, cout_stress=0.0)
    v = tr["L20-t0"]["brut"]
    assert np.nanmean(v[:, 1]) > 0.3                  # on achète la tranche 1 et on gagne
    assert abs(np.nanmean(v[:, 0])) < 0.08            # tranche sans effet : rien de systématique
    assert np.isnan(v[:60]).all()                     # pas de trade avant 60 séances (unité R) ni 20 (signal)


def test_pas_de_regard_vers_le_futur():
    rng = np.random.default_rng(1)
    R = rng.normal(0, 1, (300, 2))
    a = d2.trades_marche(R, 0.0, 0.0)["L60-t1"]["brut"]
    R2 = R.copy()
    R2[200:] = rng.normal(5, 1, (100, 2))             # changer le futur ne change pas les trades passés
    b = d2.trades_marche(R2, 0.0, 0.0)["L60-t1"]["brut"]
    np.testing.assert_array_equal(a[:200], b[:200])
