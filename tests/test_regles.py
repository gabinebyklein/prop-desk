"""Le moteur de règles, cas par cas, sur des comptes de 50 000 $ à 2 000 $ de perte maximale."""
import math

from desk.regles import Compte, Etat, Firme, Paiement
from desk.taille import Taille


def compte(dd, **k):
    return Etat(Compte(taille=50_000, perte_max=2_000, dd=dd, **k))


def test_statique_ne_bouge_pas():
    e = compte("statique")
    assert e.trade(3_000, 0, 3_000, 0)
    e.fin_journee()
    assert e.plancher == 48_000                      # 3 000 $ de gain : le plancher reste au départ − 2 000
    assert e.trade(-4_500, -4_500, 0, 0)             # retomber à 48 500 est permis
    assert not e.trade(-600, -600, 0, 0) and e.raison == "perte maximale"


def test_fin_de_jour_suit_la_cloture_et_se_bloque():
    e = compte("fin_de_jour", dd_blocage=0)
    e.trade(1_000, 0, 1_500, 0)
    assert e.plancher == 48_000                      # rien ne bouge avant la clôture
    e.fin_journee()
    assert e.plancher == 49_000
    e.trade(5_000, 0, 5_000, 0)
    e.fin_journee()
    assert e.plancher == 50_000                      # bloqué au solde de départ (dd_blocage = 0)


def test_intraday_le_flottant_fait_monter_le_plancher():
    # monte de 1 500 $ pendant le trade puis revient à 0 : le plancher est remonté à 49 500
    e = compte("intraday")
    assert e.trade(0, 0, 1_500, 1_500)
    assert e.plancher == 49_500 and e.solde == 50_000
    # même trade sur un compte fin de jour : rien ne bouge
    f = compte("fin_de_jour")
    f.trade(0, 0, 1_500, 1_500)
    f.fin_journee()
    assert f.plancher == 48_000


def test_intraday_rechute_dans_le_trade():
    # +2 500 $ de flottant puis rechute de 2 100 $ : le plancher (pic − 2 000) est touché pendant le trade
    e = compte("intraday")
    assert not e.trade(400, 0, 2_500, 2_100)
    assert "intraday" in e.raison


def test_perte_du_jour_au_flottant():
    e = compte("statique", perte_jour=1_000)
    e.nouvelle_journee()
    assert e.trade(-500, -500, 0, 0)
    assert not e.trade(200, -600, 300, 0)            # le flottant passe sous −1 000 $ dans la journée
    assert e.raison == "perte maximale du jour"


def test_marge_et_taille_entiere():
    f = Firme(id="x", firme="topstep", nom="x", plan="x", marche="futures", prix=100, prix_mensuel=True, activation=0,
              cibles=[3_000], evaluation=Compte(50_000, 2_000, "fin_de_jour", 0, 1_000),
              finance=Compte(50_000, 2_000, "fin_de_jour", 0, None), paiement=Paiement(),
              unite_par_point=2.0, unites_max=50)
    e = Etat(f.evaluation)
    t = Taille(risque=0.01)
    assert t.unites(f, e, 40.0, None) == 6           # 500 $ voulus / (40 pts × 2 $) = 6,25 → 6 micros
    assert Taille(risque=0.1).unites(f, e, 10.0, None) == 40  # 80 % de la marge du jour (800 $) / 20 $ = 40
    assert Taille(risque=0.01).unites(f, e, 400.0, None) == 0  # stop trop large : on ne prend pas le trade
    assert f.cout_evaluation(22) == 200              # abonnement : 2 mois


def test_cout_unique():
    f = Firme(id="x", firme="ftmo", nom="x", plan="x", marche="cfd", prix=540, prix_mensuel=False, activation=0, cibles=[1],
              evaluation=Compte(1, 1), finance=Compte(1, 1), paiement=Paiement(retrait_max=math.inf))
    assert f.cout_evaluation(300) == 540


def test_lucid_verrouillee_tant_que_des_regles_sont_inconnues():
    import pytest
    from desk.regles import firmes
    from desk import challenge as C
    from desk.taille import Taille
    assert not any(i.startswith("lucidflex") for i in firmes())
    f = firmes(inclure_incompletes=True)["lucidflex-50k"]
    assert f.inconnus and f.paiement.paiements_max == 5 and f.evaluation.dd_blocage == 100
    with pytest.raises(ValueError, match="non vérifiées"):
        C.simule([], f, Taille())


def test_lucid_cinq_retraits_puis_fin_et_plancher_verrouille():
    import dataclasses
    import numpy as np
    from desk.regles import firmes
    from desk import challenge as C
    from desk.taille import Taille
    f = dataclasses.replace(firmes(inclure_incompletes=True)["lucidflex-50k"], inconnus=[])
    jour = [np.array([[1.0, 0.0, 1.0, 0.0, 40.0]])]          # +1 R par jour, stop de 40 points
    jours = jour * 300
    stats = {"trades": 0, "sautes": 0, "plafonnes": 0}
    from collections import Counter
    paye5, _ = C._finance(jours, 0, f, Taille(risque=0.005), 300, Counter(stats))
    illimite = dataclasses.replace(f, paiement=dataclasses.replace(f.paiement, paiements_max=None))
    paye_inf, _ = C._finance(jours, 0, illimite, Taille(risque=0.005), 300, Counter(stats))
    assert 0 < paye5 <= 5 * 0.9 * 2000 < paye_inf
