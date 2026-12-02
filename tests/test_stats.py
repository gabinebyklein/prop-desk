"""Les outils statistiques font ce qu'on attend sur des cas où l'on connaît la réponse."""
import numpy as np
import pandas as pd

from desk import stats as T


def test_bootstrap_nul_et_positif():
    rng = np.random.default_rng(1)
    nul = T.ic_moyenne(rng.normal(0, 1, 2000), B=2000)
    assert nul["bas"] < 0 < nul["haut"] and nul["p"] > 0.05
    pos = T.ic_moyenne(rng.normal(0.15, 1, 2000), B=2000)
    assert pos["bas"] > 0 and pos["p"] < 0.01


def test_bootstrap_elargit_avec_la_dependance():
    rng = np.random.default_rng(2)
    e = rng.normal(0, 1, 3000)
    x = np.empty_like(e)
    x[0] = e[0]
    for t in range(1, len(e)):
        x[t] = 0.6 * x[t - 1] + e[t]                 # AR(1) : l'erreur type naïve est trop petite
    iid = x.std(ddof=1) / np.sqrt(len(x))
    b = T.ic_moyenne(x, B=2000, l_moy=30)
    assert (b["haut"] - b["bas"]) / 3.92 > 1.5 * iid


def test_romano_wolf():
    rng = np.random.default_rng(3)
    X = rng.normal(0, 1, (1500, 6))
    X[:, 0] += 0.2
    p = T.romano_wolf(X, B=1000)
    assert p[0] < 0.01 and (p[1:] > 0.05).all()


def test_benjamini_yekutieli():
    p = np.array([0.0001, 0.0004, 0.3, 0.6, 0.9])
    assert T.benjamini_yekutieli(p, q=0.10).tolist() == [True, True, False, False, False]


def test_dsr_baisse_avec_les_essais():
    rng = np.random.default_rng(4)
    r = rng.normal(0.05, 1, 2000)
    assert T.deflated_sharpe(r, 1)["dsr"] > T.deflated_sharpe(r, 1000)["dsr"]


def test_pbo_bruit_contre_vraie_variante():
    rng = np.random.default_rng(5)
    bruit = rng.normal(0, 1, (480, 9))
    assert 0.3 < T.pbo_cscv(bruit, S=10)["pbo"] < 0.8
    vrai = bruit.copy()
    vrai[:, 3] += 0.5
    assert T.pbo_cscv(vrai, S=10)["pbo"] < 0.1


def test_marches_effectifs():
    rng = np.random.default_rng(6)
    d = pd.date_range("2015-01-01", periods=500)
    commun = rng.normal(0, 1, 500)
    lignes = [dict(date=x, marche=m, R=commun[i] + 0.1 * rng.normal()) for i, x in enumerate(d) for m in "ABC"]
    k = T.marches_effectifs(pd.DataFrame(lignes))
    assert k["K"] == 3 and k["K_eff"] < 1.2


def test_puissance():
    assert 3000 < T.puissance_trades(0.05, 1, 1) < 3300
    assert T.puissance_trades(0.05, 1, 10) > T.puissance_trades(0.05, 1, 1)
