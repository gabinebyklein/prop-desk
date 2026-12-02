"""Famille cycle_fomc (HYP-002) : affectation des semaines (article de Cieslak et al.), frontières, années, fériés,
disponibilité du calendrier (test négatif de fuite), horaires Lucid, moteur sur calendrier synthétique, reproductibilité."""
import datetime as dt

import numpy as np
import pandas as pd
import pytest

from desk import donnees as D
from desk import familles as FAM
from desk import moteur
from desk.familles import cycle_fomc as C
from tests.test_moteur_generique import _ecrit, lab  # noqa: F401

d = dt.date
R = [d(2015, 1, 28), d(2015, 3, 18), d(2015, 12, 16), d(2016, 1, 27)]      # réunions programmées réelles (mercredis)


@pytest.mark.parametrize("jour, attendu", [
    (d(2015, 1, 27), 0),   # jour -1 → semaine 0
    (d(2015, 1, 28), 0),   # jour 0
    (d(2015, 2, 2), 0),    # jour 3 (lundi : le week-end ne compte pas)
    (d(2015, 2, 3), 1),    # jour 4
    (d(2015, 2, 10), 2),   # jour 9
    (d(2015, 2, 16), 2),   # jour 13 — lundi férié (Presidents Day) : compté comme dans l'article
    (d(2015, 2, 17), 3),   # jour 14
    (d(2015, 3, 9), 5),    # jour 28 depuis le 28 janvier (et jour -7 du 18 mars, hors semaine -1) : semaine 5
])
def test_affectation_des_semaines(jour, attendu):
    assert C.semaine(jour, R) == attendu


def test_frontiere_entre_deux_cycles():
    assert C.jours_ouvres(d(2015, 1, 28), d(2015, 3, 10)) == 29        # jour 29 du cycle précédent…
    assert C.semaine(d(2015, 3, 10), R) == -1   # …mais jour -6 du 18 mars : la réunion suivante l'emporte (règle de l'article)
    assert C.semaine(d(2015, 3, 16), R) == -1   # jour -2
    assert C.semaine(d(2015, 3, 17), R) == 0    # jour -1 : nouveau cycle
    assert C.semaine(d(2015, 3, 18), R) == 0


def test_hors_cycle_au_dela_du_jour_33():
    # cycle long : réunion du 16 déc. 2015 puis 27 janv. 2016 (29 jours ouvrés) : rien entre le jour 34 et le jour -7
    reunions = [d(2015, 6, 17), d(2015, 9, 17)]                    # 66 jours ouvrés d'écart
    assert C.semaine(d(2015, 6, 17) + dt.timedelta(days=50), reunions) is None


def test_changement_d_annee():
    assert C.semaine(d(2015, 12, 31), R) == 2   # jour 11 depuis le 16 décembre
    assert C.semaine(d(2016, 1, 4), R) == 2     # jour 13
    assert C.semaine(d(2016, 1, 19), R) == -1   # jour -6 de la réunion du 27 janvier 2016


def test_calendrier_non_publie_jamais_utilise():
    """Test NÉGATIF de fuite : une réunion pas encore publiée à la date d ne doit rien changer."""
    fictive = d(2016, 1, 5)                        # réunion d'une année dont le calendrier n'est connu qu'au 1/1/2016
    assert C.publiee_le(fictive) == d(2016, 1, 1)
    avant = C.semaine(d(2015, 12, 30), R)
    apres = C.semaine(d(2015, 12, 30), sorted(R + [fictive]))   # à 4 jours de la fictive : elle ferait « -1 » si elle fuyait
    assert avant == apres == 2
    # et une fonction qui ignorerait la publication se ferait prendre : elle donnerait -1
    k = C.jours_ouvres(d(2015, 12, 30), fictive)
    assert 2 <= k <= 6 and avant != -1


def test_reunions_programmees_seulement():
    r = C.reunions_programmees()
    assert d(2010, 5, 9) not in r and d(2019, 10, 11) not in r and d(2015, 1, 28) in r


MIN = np.r_[np.arange(-360, 0), np.arange(0, 1020)].astype(np.int16)


def _seances(n=500, effet=0.0, graine=0):
    rng = np.random.default_rng(graine)
    jours = pd.bdate_range("2014-06-02", periods=n).to_numpy().astype("datetime64[D]")
    reunions = C.reunions_programmees()
    k, o, h, l, c = len(MIN), [], [], [], []
    for j in jours:
        w = C.semaine(pd.Timestamp(j).date(), reunions)
        derive = (effet if w is not None and w % 2 == 0 else -effet if w is not None else 0.0) / k
        x = 100 + np.cumsum(rng.normal(derive, 0.02, k))
        oo = np.r_[x[0], x[:-1]]
        o.append(oo); c.append(x); h.append(np.maximum(oo, x) + 0.01); l.append(np.minimum(oo, x) - 0.01)
    return D.Seances(jours, np.arange(n) * k, np.tile(MIN, n), *(np.concatenate(a) for a in (o, h, l, c)))


def test_horaires_lucid_et_aucune_position_interdite():
    s = _seances(200)
    tr = C.trades(s, dict(regle="pairs_longs_impairs_vendus", semaine0="incluse"))
    assert tr
    J = s.jour(100)
    assert C.ENTREE == -360 and C.SORTIE == 1000 < 16 * 60 + 45      # entrée 18:00, sortie 16:40 < 16:45
    for t in tr:                                                      # un trade = une séance, jamais la pause 16:45-18:00
        k = int(np.searchsorted(s.jours, np.datetime64(t["date"].date())))
        Jk = s.jour(k)
        assert Jk.o[np.searchsorted(Jk.m, -360)] == t["entree"]


def test_reproductibilite():
    s = _seances(200)
    p = dict(regle="pairs_longs_impairs_vendus", semaine0="exclue")
    assert C.trades(s, p) == C.trades(s, p)


def test_moteur_sur_calendrier_synthetique(lab, monkeypatch):  # noqa: F811
    """Un effet planté (hausse les semaines paires, baisse les impaires) est détecté au niveau 1 ; sans effet, non."""
    import desk.familles.cycle_fomc as mod
    (lab / "calendriers").mkdir(exist_ok=True)
    (lab / "calendriers" / "fomc.toml").write_text((C.labo.RACINE / "labo" / "calendriers" / "fomc.toml").read_text())
    vrai = _seances(1500, effet=0.6, graine=1)
    nul = _seances(1500, effet=0.0, graine=2)
    for nom, s in (("T_CYC_VRAI", vrai), ("T_CYC_NUL", nul)):
        monkeypatch.setattr(moteur, "_donnees", lambda id_, code, d0, d1, src, s=s: (moteur.labo.acces(id_, code, d0, d1), (s, {}))[1])
        (lab / "prereg" / f"{nom}.toml").write_text(
            'titre = "t"\nhypothese = "h"\ndecision = "d"\n[experience]\nfamille = "cycle_fomc"\netape = "construction"\n'
            'source_donnees = "proxies"\n[grille]\nregle = ["pairs_longs_impairs_vendus"]\nsemaine0 = ["incluse"]\n'
            '[couts]\nbase_ticks = 1\nstress_ticks = 2\nticks = { GC = 0.001 }\n'
            '[marches.GC]\nperiode = ["2010-01-01", "2019-12-31"]\ncontamination_declaree = []\n')
        r = moteur.lance(nom)
        if nom == "T_CYC_VRAI":
            assert r["construction"]["niveau1"]["passe"]
        else:
            assert not r["construction"]["niveau1"]["passe"]
