"""Lot 9.6-A : trajectoires inventées, mesures ajoutées au simulateur, économie des tentatives, démonstration."""
import ast
import dataclasses
import math
from pathlib import Path

import numpy as np
import pytest

from desk import challenge as C
from desk import demo_challenge as D
from desk import trajectoires as T
from desk.regles import firmes
from desk.taille import Taille

F50 = firmes(inclure_incompletes=True)["lucidflex-50k"]
LIBRE = dict(marge_securite=1.0, mise_min=0.0)


def _long(s, n=200000, graine=1):
    return np.concatenate(T.chemin(s, n, np.random.default_rng(graine)))


@pytest.mark.parametrize("s", [T.Scenario("a", -0.05), T.Scenario("b", 0.1, cible=0.5), T.Scenario("c", 0.1, cible=5.0),
                               T.Scenario("d", 0.05, saut_p=0.1, saut_R=2.0)], ids=lambda s: s.nom)
def test_moyenne_et_ecart_type_du_modele(s):
    R = _long(s)[:, 0]
    assert abs(R.mean() - s.net) < 4 * s.ecart_type() / math.sqrt(len(R))
    assert R.std() == pytest.approx(s.ecart_type(), rel=0.02)


@pytest.mark.parametrize("k", [{}, dict(cible=0.5), dict(cible=5.0), dict(trades_jour=3), dict(saut_p=.05, saut_R=2.)])
def test_pour_sharpe(k):
    s = T.pour_sharpe("x", 1.0, **k)
    assert s.sharpe() == pytest.approx(1.0, abs=1e-6)
    x = _long(s, 300000 // s.trades_jour)[:, 0].reshape(-1, s.trades_jour).sum(1)
    assert x.mean() / x.std() * math.sqrt(252) == pytest.approx(1.0, abs=0.13)


def test_pire_moment_egal_a_une_marche_pas_a_pas():
    """La loi du pire moment d'un gagnant et du meilleur d'un perdant est comparée à une marche simulée pas à pas."""
    s = T.Scenario("x", 0.1, cout_points=0.0)
    p, h, rng = s.p_gagnant(0.1), 0.02, np.random.default_rng(3)
    q = 0.5 * (1 + math.tanh(T._derive(p, 2.0) * h / 2))
    x, bas, haut = np.zeros(20000), np.zeros(20000), np.zeros(20000)
    vif = np.ones(20000, bool)
    while vif.any():
        x[vif] += np.where(rng.random(vif.sum()) < q, h, -h)
        bas, haut = np.minimum(bas, x), np.maximum(haut, x)
        vif &= (x > -1 + h / 2) & (x < 2 - h / 2)
    m = _long(s)
    g = m[:, 0] > 0
    assert (x > 0).mean() == pytest.approx(g.mean(), abs=0.015)
    for v in (.25, .5, .75):
        assert (bas[x > 0] <= -v + 1e-9).mean() == pytest.approx((m[g, 1] <= -v).mean(), abs=0.03)
        assert (haut[x < 0] >= 2 * v - 1e-9).mean() == pytest.approx((m[~g, 2] >= 2 * v).mean(), abs=0.03)


def test_bornes_et_ordre_des_colonnes():
    s = T.Scenario("x", 0.0, saut_p=0.2, saut_R=1.5)
    R, mae, mfe, dd, risque = _long(s, 20000).T
    assert (mae <= np.minimum(R, 0)).all() and (mfe >= 0).all() and (dd >= 0).all() and (risque == s.stop_points).all()
    assert (mae[R > 0] > -1 - s.cout).all() and R.min() == pytest.approx(-1 - 1.5 - s.cout)


def test_periodes_rupture_et_dependance():
    s = T.Scenario("x", 0.1, ecart_regime=0.4, persistance=0.95)
    R = _long(s)[:, 0]
    c = np.corrcoef(R[:-1], R[1:])[0, 1]
    assert abs(R.mean() - 0.1) < 0.03 and 0.03 < c < 0.12           # théorie : 0,4² × 0,9 / variance ≈ 0,07
    d = T.Scenario("y", 0.3, rupture=50, net_apres=-0.3)
    m = np.mean([[j[0, 0] for j in T.chemin(d, 100, np.random.default_rng(i))] for i in range(1500)], axis=0)
    assert abs(m[:50].mean() - 0.3) < 0.03 and abs(m[50:].mean() + 0.3) < 0.03


def _marche(**compte):
    """Compte où le solde est une marche ±200 $ : chance de réussite calculable exactement."""
    e = dataclasses.replace(F50.evaluation, **compte)
    f = dataclasses.replace(F50, evaluation=e, consistance=None, cibles=[3000])
    return f, T.Scenario("m", 0.0, cible=1.0, cout_points=0.0), Taille(risque=200 / 50000, **LIBRE)


def test_ruine_du_joueur_plancher_statique():
    f, s, t = _marche(dd="statique", dd_blocage=None)
    b = T.bilan(T.tentatives(s, f, t, 6000))
    # plancher à -2 000 $ (10 pertes), objectif à +3 000 $ (15 gains) : 10 / 25, et presque aucune inachevée... à 250 séances
    P = _exacte(lambda haut: -10)
    assert b["reussite"] == pytest.approx(P, abs=0.02) and P < 10 / 25


def _exacte(plancher, but=15, n=C.MAX_SEANCES):
    """Chaîne de Markov exacte (position, plus haut) sur n séances."""
    etats, ok = {(0, 0): 1.0}, 0.0
    for _ in range(n):
        suite = {}
        for (x, h), p in etats.items():
            for d in (-1, 1):
                y = x + d
                if y >= but:
                    ok += p / 2
                elif y > plancher(h):
                    k = (y, max(h, y))
                    suite[k] = suite.get(k, 0.0) + p / 2
        etats = suite
    return ok


def test_plancher_suiveur_de_cloture_exact():
    f, s, t = _marche(dd="fin_de_jour", dd_blocage=0)
    P = _exacte(lambda haut: min(haut - 10, 0))
    assert T.bilan(T.tentatives(s, f, t, 6000))["reussite"] == pytest.approx(P, abs=0.02)


def test_mesures_sans_effet_sur_le_resultat():
    s, t, g = T.Scenario("x", 0.0), Taille(risque=0.01), T.Y.scenario(F50, "seance")
    for i in range(60):
        j = T.chemin(s, 320, np.random.default_rng(i))
        trace = []
        a, b = C.tentative(j, 0, g, t), C.tentative(j, 0, g, t, trace=trace)
        assert a == b and len(trace) == a["seances"]
        soldes = np.array([50000.0] + [x for x, _, _ in trace])
        baisse = (np.maximum.accumulate(soldes) - soldes).max()
        assert trace[-1][2] >= baisse - 1e-6                        # latent compris : jamais moins que les clôtures
        assert all(q <= 50100 for _, q, _ in trace)                    # plancher figé à départ + 100 $


def test_repli_calcule_a_la_main():
    g = T.Y.scenario(F50, "seance")
    un = lambda R, mae: np.array([[R, mae, max(R, 0), 0, 10.0]])   # 500 $ par R à 1 % : 25 micros × 20 $
    j = [un(2.0, -0.4), un(-1.0, -1.0), un(0.5, -0.8)] + [un(-1.0, -1.0)] * 40
    trace = []
    r = C.tentative(j, 0, g, Taille(risque=0.01), trace=trace)
    # +1000, +500, +750 après un creux à +100 ; puis -500 par séance jusqu'à l'arrêt volontaire
    assert r["statut"] == "ratee" and r["raison"] == "marge épuisée" and trace[-1][2] == pytest.approx(1750)


def test_rupture_en_seance_ou_a_la_cloture():
    """Un trade gagnant dont le creux traverse le plancher : perdu en séance, gardé à la clôture."""
    j = np.array([[1.0, -5.0, 1.0, 0.0, 10.0]])
    t = Taille(risque=0.01, **LIBRE)
    for q, vivant in (("seance", False), ("cloture", True)):
        g = T.Y.scenario(F50, q)
        r = C.tentative(T.Y._jours_scenario([j] * 10, q), 0, g, t)
        assert (r["statut"] == "reussie") is vivant


def test_reproductible_et_independant_de_l_ordre():
    s, t = T.Scenario("x", 0.0), Taille(risque=0.01)
    a = T.tentatives(s, F50, t, 50)
    T.tentatives(T.Scenario("autre", 0.1), F50, t, 5)
    assert a == T.tentatives(s, F50, t, 50) and a != T.tentatives(s, F50, t, 50, graine=1)


def test_firme_verrouillee_reste_refusee():
    with pytest.raises(ValueError, match="simulation refusée"):
        C.tentative(T.chemin(T.Scenario("x", 0.0), 5, np.random.default_rng(0)), 0, F50, Taille())


def test_intervalle_et_bilan():
    bas, haut = T.intervalle(50, 100)
    assert bas == pytest.approx(0.4038, abs=1e-3) and haut == pytest.approx(0.5962, abs=1e-3)
    assert T.intervalle(0, 0) == (0.0, 1.0) and T.intervalle(0, 50)[0] == 0.0
    b = T.bilan([dict(statut="reussie", paye=900.0, seances=10, repli=5.0), dict(statut="reussie", paye=0.0, seances=20, repli=5.0),
                 dict(statut="ratee", raison="marge épuisée", seances=4, repli=9.0),
                 dict(statut="inachevee", raison=C.RAISON_LIMITE, seances=250, repli=1.0)])
    assert (b["reussite"], b["echec"], b["inachevee"], b["retrait"], b["paye_moyen"]) == (.5, .25, .25, .25, 225.0)
    assert b["seances_reussite"] == 15 and b["raisons"] == {"marge épuisée": .25}


def test_apres_reussite_et_horizon_du_finance():
    assert T.apres_reussite(.05, .39, .16) == pytest.approx(.0195 / .1715) and T.apres_reussite(.2, .3, .3) == pytest.approx(.2)
    s, t = T.pour_sharpe("x", 2.0), Taille(risque=0.005)
    court, long = (T.bilan(T.tentatives(s, F50, t, 300, horizon=h)) for h in (4, 63))
    assert court["reussite"] > .4 and court["retrait"] == 0 and long["retrait"] > .3      # 5 jours gagnants exigés


def test_seance_et_cloture_sur_les_memes_histoires():
    # sans la prudence habituelle (80 % de la marge au plus) : un trade peut risquer plus que la marge restante
    s, t = T.Scenario("x", 0.0), Taille(risque=0.02, marge_securite=3.0, mise_min=0.0)
    a, b = (T.tentatives(s, F50, t, 300, rupture=q) for q in ("seance", "cloture"))
    ok = [(x["statut"] == "reussie", y["statut"] == "reussie") for x, y in zip(a, b)]
    assert (False, True) in ok and (True, False) not in ok           # la clôture n'est jamais moins favorable


def test_economie_exacte():
    res = [dict(statut="reussie", paye=1000.0)] + [dict(statut="ratee")] * 3          # réussite 25 %, reçu 1 000 $
    e = T.economie(res, 100.0, 3, tirages=200000)
    P = 1 - .75**3
    assert e["au_moins_une_reussite"] == pytest.approx(P) and e["cout_par_reussite"] == 400 and e["depense_max"] == 300
    assert e["achats_moyens"] == pytest.approx(P / .25, abs=.01) and e["prix_equilibre"] == 250
    assert e["net_moyen"] == pytest.approx(1000 * P - 100 * P / .25, abs=6) and e["finit_en_gain"] == pytest.approx(P, abs=.01)
    assert e["depense_moyenne"] == pytest.approx(100 * e["achats_moyens"]) and e["net_median"] == 700   # 25, 19, 14 %, puis 42 % de -300
    assert T.economie([dict(statut="ratee")] * 4, 100.0, 2)["cout_par_reussite"] is None
    for prix, n in ((-1.0, 1), (1.0, 0), (1.0, True), (1.0, 2.0)):
        with pytest.raises(ValueError):
            T.economie(res, prix, n)


@pytest.mark.parametrize("k", [dict(net=5.0), dict(cible=0.0), dict(stop_points=0.0), dict(cout_points=-1.0), dict(trades_jour=0),
                               dict(trades_jour=True), dict(persistance=1.2), dict(saut_p=-.1), dict(ecart_regime=3.0),
                               dict(rupture=5, net_apres=9.0)])
def test_hypotheses_impossibles_refusees(k):
    with pytest.raises(ValueError):
        T.Scenario(**{"nom": "x", "net": 0.0, **k})


def test_aucun_acces_au_laboratoire_ni_aux_prix():
    for m in (T, D):
        noms = {a.name for n in ast.walk(ast.parse(Path(m.__file__).read_text())) if isinstance(n, (ast.Import, ast.ImportFrom))
                for a in n.names} | {n.module for n in ast.walk(ast.parse(Path(m.__file__).read_text())) if isinstance(n, ast.ImportFrom)}
        assert not noms & {"labo", "donnees", "marches", "backtest", "moteur", "strategies"}


def test_demonstration_identique_a_graine_egale(tmp_path):
    """Un seul processus : la garde d'isolation des tests interdit d'en lancer d'autres."""
    def lance(nom):
        D.main(["--n", "8", "--compte", "25k", "--prix", "90", "--processus", "1", "--sortie", str(tmp_path / nom)])
        return {p.name: p.read_bytes() for p in sorted((tmp_path / nom).iterdir())}
    a, b = lance("a"), lance("b")
    assert a == b and set(a) == {"RAPPORT.md", "resultats.json", "trajectoires.svg"}
    t = a["RAPPORT.md"].decode()
    assert "Toutes les données sont inventées" in t and "Règles encore inconnues" in t
    assert "données inventées" in a["trajectoires.svg"].decode()
