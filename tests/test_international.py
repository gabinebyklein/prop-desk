"""Extension internationale de D6 : horloge des fichiers (fuseau testé sur des ancres), clôtures locales avec les
décalages d'heure d'été Europe / États-Unis et l'absence d'heure d'été au Japon, règle t+1, parité de semaine
d'événement, trous de données, jours figés, K effectif, garde d'accès (exploration seulement), jamais tradés."""
import datetime as dt
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import pytest

from desk import couts as K
from desk import international as I
from desk import labo
from desk.familles import cycle_fomc as C
from tests.test_moteur_generique import lab  # noqa: F401

NY = ZoneInfo("America/New_York")


def _fichier(tz_vrai, code="DAX", agite=True, graine=0):
    """Barres minute (horodatage NAÏF dans tz_vrai) ; agitation ×4 pendant 30 min après 08:30 et 09:30 New York et
    après l'ouverture locale, si `agite`."""
    _, tz_loc, (oh, om), _ = I.MARCHES[code]
    rng = np.random.default_rng(graine)
    jours = [d for m in ("2012-01", "2012-02", "2012-06", "2012-07") for d in pd.bdate_range(f"{m}-02", f"{m}-27")]
    t = pd.DatetimeIndex(np.concatenate([pd.date_range(j, periods=1440, freq="min").values for j in jours]))
    inst = t.tz_localize(ZoneInfo(tz_vrai), ambiguous="NaT", nonexistent="NaT")
    ok = ~inst.isna()
    t, inst = t[ok], inst[ok]
    vol = np.ones(len(t))
    if agite:
        ny = inst.tz_convert(NY)
        mny = np.asarray(ny.hour * 60 + ny.minute)
        loc = inst.tz_convert(ZoneInfo(tz_loc))
        mlo = np.asarray(loc.hour * 60 + loc.minute)
        for a in (8 * 60 + 30, 9 * 60 + 30):
            vol[(mny >= a) & (mny < a + 30)] = 4
        vol[(mlo >= oh * 60 + om) & (mlo < oh * 60 + om + 30)] = 4
    c = 1000 * np.exp(np.cumsum(rng.normal(0, 1e-4, len(t)) * vol))
    return pd.DataFrame(dict(t=t, o=c, h=c * 1.0001, l=c * 0.9999, c=c))


@pytest.mark.parametrize("tz_vrai, nom", [("America/New_York", "New York (heure d'été)"), ("UTC", "UTC"),
                                          ("Etc/GMT+5", "Est fixe UTC-5")])
def test_fuseau_retrouve_sur_les_ancres(tz_vrai, nom):
    f = I.fuseau_du_fichier(_fichier(tz_vrai), "DAX")
    assert f["retenu"] == nom and f["net"]


def test_fuseau_refuse_sans_ancre():
    assert not I.fuseau_du_fichier(_fichier("America/New_York", agite=False), "DAX")["net"]


def test_tokyo_sans_heure_d_ete_et_nikkei_retrouve():
    f = I.fuseau_du_fichier(_fichier("America/New_York", code="NKY"), "NKY")
    assert f["retenu"] == "New York (heure d'été)" and f["net"]
    # l'ouverture de Tokyo (09:00) tombe à 19:00 à New York l'hiver et à 20:00 l'été
    s = f["candidats"]["New York (heure d'été)"]["sauts"]
    assert any(k.startswith("hiver · ouverture locale → 19:00") for k in s)
    assert any(k.startswith("ete · ouverture locale → 20:00") for k in s)


def _barres(debut_ny, fin_ny):
    t = pd.date_range(debut_ny, fin_ny, freq="min")
    c = np.arange(len(t), dtype=float) + 100
    return pd.DataFrame(dict(t=t, o=c, h=c, l=c, c=c))


@pytest.mark.parametrize("jour, derniere_barre_ny", [
    ("2015-03-10", "12:29"),   # États-Unis déjà en heure d'été, Allemagne pas encore : 17:30 CET = 12:30 New York
    ("2015-03-31", "11:29"),   # les deux en heure d'été : 17:30 CEST = 11:30 New York
    ("2015-01-15", "11:29"),   # les deux en heure d'hiver
])
def test_cloture_xetra_suit_les_heures_d_ete(jour, derniere_barre_ny):
    d = _barres(f"{jour} 02:00", f"{jour} 16:00")
    j = I.jours_locaux(d, "DAX", "America/New_York")
    attendu = d.c[d.t == pd.Timestamp(f"{jour} {derniere_barre_ny}")].iloc[0]
    assert j.loc[pd.Timestamp(jour), "cloture"] == attendu


@pytest.mark.parametrize("jour, veille, derniere_barre_ny", [
    ("2015-01-15", "2015-01-14", "2015-01-15 00:59"),   # 15:00 JST = 01:00 EST
    ("2015-07-15", "2015-07-14", "2015-07-15 01:59"),   # 15:00 JST = 02:00 EDT (Tokyo ne change pas d'heure)
])
def test_cloture_tokyo_seance_a_cheval_sur_deux_dates_new_york(jour, veille, derniere_barre_ny):
    d = _barres(f"{veille} 18:00", f"{jour} 03:00")
    j = I.jours_locaux(d, "NKY", "America/New_York")
    assert list(j.index) == [pd.Timestamp(jour)]                  # date de TOKYO, pas date de New York
    assert j.cloture.iloc[0] == d.c[d.t == pd.Timestamp(derniere_barre_ny)].iloc[0]


def test_regle_t_plus_1():
    assert I.jour_us(["2015-02-02"])[0] == np.datetime64("2015-01-30")    # lundi local → vendredi américain
    assert I.jour_us(["2015-02-03"])[0] == np.datetime64("2015-02-02")


def test_parite_de_semaine_d_evenement_et_non_de_jour():
    R = C.reunions_programmees()
    # rendement local du mardi 3 février 2015 → jour américain lundi 2 = jour 3 du cycle = semaine 0 (paire),
    # alors que le 3 février lui-même est en semaine 1 : c'est bien la semaine de t qui compte
    assert C.semaine(dt.date(2015, 2, 3), R) == 1
    assert I.semaine_etrangere("2015-02-03", R) == 0
    # jeudi 12 février 2015 → t = mercredi 11 = jour 10 = semaine 2 (paire) alors que le 11 est un jour IMPAIR
    assert I.semaine_etrangere("2015-02-12", R) == 2 and 11 % 2 == 1


def test_calendrier_non_publie_ignore_par_la_regle_etrangere():
    R = [dt.date(2015, 12, 16)]
    fictive = dt.date(2016, 1, 5)                       # publiée le 1er janvier 2016 seulement
    assert I.semaine_etrangere("2015-12-31", R) == I.semaine_etrangere("2015-12-31", sorted(R + [fictive]))


def test_trou_de_donnees_ecarte_ferie_garde():
    idx = pd.DatetimeIndex(["2017-02-16", "2017-02-17", "2017-02-27", "2017-04-13", "2017-04-18"])
    r = I.rendements_locaux(pd.Series([100.0, 101, 103, 104, 105], index=idx))
    assert pd.Timestamp("2017-02-27") not in r.index          # enjambe 6 jours ouvrés : trou HistData
    assert pd.Timestamp("2017-04-18") in r.index              # Pâques : 2 jours fériés, gardé


def test_jour_fige_ou_incomplet_invalide():
    idx = pd.bdate_range("2012-01-02", periods=80)
    j = pd.DataFrame(dict(barres=510, cloture=100.0, etendue=0.01), index=idx)
    j.attrs["minutes_seance"] = 510
    j.loc[idx[70], "etendue"] = 0.0005                         # prix figé
    j.loc[idx[71], "barres"] = 100                            # séance incomplète
    j.loc[idx[72], "cloture"] = np.nan                        # pas de clôture
    v = I.jours_valides(j)
    assert not v[idx[70]] and not v[idx[71]] and not v[idx[72]] and v[idx[73]]


def test_k_effectif_et_inflation():
    rng = np.random.default_rng(3)
    idx = pd.bdate_range("2011-01-03", "2014-12-31")
    a = rng.normal(size=len(idx))
    X = pd.DataFrame(dict(A=a, B=a, C=rng.normal(size=len(idx))), index=idx)
    ds = I.dates_de_cycle("2011-01-03", "2014-12-31")["incluse"]
    assert I.observations(X, ["A", "B"], ds)["k_eff_moyen"] == pytest.approx(1.0, abs=0.01)   # copies : 1 marché
    assert I.observations(X, ["A", "C"], ds)["k_eff_moyen"] == pytest.approx(2.0, abs=0.15)   # indépendants : 2
    assert I.observations(X, ["A"], ds)["vif"] >= 1.0
    p = I.detectable_et_puissance(1000, 0.0)
    assert p["puissance"] < 0.02                               # effet nul : la puissance tombe au seuil


def test_acces_exploration_seulement(lab):  # noqa: F811
    with pytest.raises(labo.AccesRefuse):
        labo.acces_amplitude("DAX", "2015-01-01", "2015-12-31", "t", granularite="rendements non conditionnés")
    o = labo.acces_amplitude("DAX", "2010-11-15", "2014-12-31", "t", granularite="rendements non conditionnés")
    assert o["granularite"] == "rendements non conditionnés"


def test_marches_etrangers_jamais_tradables():
    plan, cs = labo.plan(), K.contrats()
    for m in I.MARCHES:
        assert m not in plan["marches"] and m not in cs
