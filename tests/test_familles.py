"""Protections du laboratoire qui n'étaient pas couvertes (audit du 2 déc 2026) :
- aucune famille du catalogue ne lit le futur (séances suivantes, ni barres après sa sortie dans la séance) ;
- le contrôle d'horloge détecte une heure d'été mal gérée ;
- le moteur refuse une période qui dépasse la construction ;
- la séance autonome refuse une famille archivée."""
import numpy as np
import pandas as pd
import pytest

from desk import autonome, ia, labo, moteur
from desk import donnees as D
from desk import familles as FAM
from desk import marches as M
from tests.test_moteur_generique import _ecrit, lab  # noqa: F401

MINUTES = np.r_[np.arange(-360, 0), np.arange(0, 1020)].astype(np.int16)   # 18:00 → 16:59


def _seances(n=420, graine=0):
    rng = np.random.default_rng(graine)
    jours = pd.bdate_range("2014-01-02", periods=n).to_numpy().astype("datetime64[D]")
    k = len(MINUTES)
    c = 100 + np.cumsum(rng.normal(0, 0.05, n * k))
    o = np.r_[100.0, c[:-1]]
    h, l = np.maximum(o, c) + 0.02, np.minimum(o, c) - 0.02
    return D.Seances(jours, np.arange(n) * k, np.tile(MINUTES, n), o, h, l, c)


def _copie(s):
    return D.Seances(s.jours.copy(), s.debut.copy(), s.m.copy(), s.o.copy(), s.h.copy(), s.l.copy(), s.c.copy())


PARAMS = {"nuit": dict(entree="21:00", sortie="22:00", sens=1), "retour": dict(seuil=1.0, regime="tous"),
          "momentum": dict(seuil=0.0, regime="tous"), "orb": dict(ouverture="09:30", minutes=15, sortie="2R"),
          "cycle_fomc": dict(regle="pairs_longs_impairs_vendus", semaine0="incluse")}
FIN = {"nuit": -120, "retour": 955, "momentum": 960, "orb": 960, "cycle_fomc": 1000}


@pytest.mark.parametrize("nom", sorted(FAM.CATALOGUE))
def test_aucune_famille_ne_lit_le_futur(nom):
    f, p = FAM.CATALOGUE[nom], PARAMS[nom]
    s = _seances()
    avant = [t for t in f.trades(s, p)]
    assert avant, f"{nom} : aucun trade sur les données de test"
    d0 = 300
    s2 = _copie(s)                                            # 1. on change toutes les séances après d0
    a = s.debut[d0 + 1]
    s2.o[a:] *= 1.5; s2.h[a:] *= 1.5; s2.l[a:] *= 1.5; s2.c[a:] *= 1.5
    jour0 = pd.Timestamp(s.jours[d0])
    garde = lambda tr: [(t["date"], t["sens"], round(t["entree"], 9), round(t["sortie"], 9), round(t["risque"], 9))
                        for t in tr if t["date"] <= jour0]
    assert garde(avant) == garde(f.trades(s2, p))
    s3 = _copie(s)                                            # 2. on change, dans la séance d0, les barres après la sortie
    a, b = s.debut[d0], s.debut[d0 + 1]
    apres = a + np.nonzero(s.m[a:b] >= FIN[nom])[0]
    s3.h[apres] += 50; s3.l[apres] -= 50; s3.c[apres] += 7
    assert garde(avant) == garde(f.trades(s3, p))


def test_horloge_detecte_une_heure_d_ete_decalee():
    rng = np.random.default_rng(3)
    t = pd.date_range("2015-01-01", "2017-12-31 23:59", freq="1min")
    t = t[(t.day_of_week < 5)]
    m = t.hour * 60 + t.minute
    r = rng.normal(0, 1e-4, len(t)) * np.where((m >= 510) & (m < 515), 8, 1)   # pic aux chiffres de 08:30
    c = 100 * np.exp(np.cumsum(r))
    M.horloge_profils(t, c)                                   # horloge juste : passe
    ete = t.month.isin(range(4, 11))
    t2 = pd.DatetimeIndex(np.where(ete, t - pd.Timedelta(hours=1), t))   # heure fixe : l'été recule d'une heure
    with pytest.raises(RuntimeError, match="heure d'été"):
        M.horloge_profils(t2, c)


def test_moteur_refuse_une_periode_au_dela_de_la_construction(lab):  # noqa: F811
    _ecrit(lab, "T_LOIN", "test_vrai")
    p = lab / "prereg" / "T_LOIN.toml"
    p.write_text(p.read_text().replace('["2010-01-01", "2019-12-31"]', '["2010-01-01", "2020-06-30"]'))
    with pytest.raises(labo.AccesRefuse, match="au-delà de la construction"):
        moteur.lance("T_LOIN")


def test_famille_archivee_refusee(lab, monkeypatch):  # noqa: F811
    (lab / "archives.toml").write_text('[[archive]]\nfamille = "test_vrai"\nmarches = ["GC"]\npar = "test"\n')
    monkeypatch.setattr(ia, "mode", lambda: "demo")
    monkeypatch.setitem(ia._DEMO, "chercheur_labo", [dict(famille="test_vrai", titre="t", hypothese="h", mecanisme="m",
                                                          grille={"x": [1]}, marches=["GC"], marches_decision=["GC"])])
    assert "archivée" in autonome.seance()


def test_le_controle_attrape_une_famille_tricheuse(monkeypatch):
    """Garde-fou du garde-fou : une famille qui décide à 10:00 en lisant la clôture de 16:00 doit être prise."""
    import types

    from desk import simulation as S

    def tricheuse(s, p):
        out = []
        for k in range(len(s)):
            J = s.jour(k)
            e, f = S.px_debut(J, 600), S.px_fin(J, 960)
            if e is None or f is None:
                continue
            out.append(dict(date=pd.Timestamp(s.jours[k]), sens=1 if f > e else -1, entree=e, sortie=S.px_fin(J, 660),
                            risque=1.0, issue="heure"))
        return out
    monkeypatch.setitem(FAM.CATALOGUE, "tricheuse", types.SimpleNamespace(NOM="tricheuse", BORNES={}, trades=tricheuse))
    monkeypatch.setitem(PARAMS, "tricheuse", {})
    monkeypatch.setitem(FIN, "tricheuse", 660)                 # elle prétend sortir à 11:00…
    with pytest.raises(AssertionError):
        test_aucune_famille_ne_lit_le_futur("tricheuse")      # …mais lit 16:00 : le contrôle doit échouer
