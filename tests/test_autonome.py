"""La séance autonome : une proposition hors cadre est refusée ; une bonne passe par le moteur ;
une deuxième séance la même semaine ne fait rien ; une proposition déjà testée est refusée."""
import numpy as np
import pandas as pd

from desk import autonome, ia, labo
from tests.test_moteur_generique import lab  # noqa: F401  (laboratoire temporaire + famille de test)

BONNE = dict(famille="test_vrai", titre="t", hypothese="h", mecanisme="m", grille={"x": [1, 2]},
             marches=["GC", "6E"], marches_decision=["GC"])


def _propose(monkeypatch, p):
    monkeypatch.setattr(ia, "mode", lambda: "demo")
    monkeypatch.setitem(ia._DEMO, "chercheur_labo", [dict(p)])


def test_hors_cadre_refusee(lab, monkeypatch):  # noqa: F811
    _propose(monkeypatch, {**BONNE, "marches": ["RTY"], "marches_decision": ["RTY"]})
    assert "REFUSÉE" in autonome.seance()


def test_bonne_proposition_puis_limite_hebdo_et_doublon(lab, monkeypatch):  # noqa: F811
    _propose(monkeypatch, BONNE)
    txt = autonome.seance()
    assert "Phénomène" in txt and labo.verifie_registre()[0]
    assert "déjà faite cette semaine" in autonome.seance()
    _propose(monkeypatch, BONNE)
    assert "déjà faite" in autonome.seance(force=True)


def test_pas_de_sauvetage_d_une_famille_rejetee(lab, monkeypatch):  # noqa: F811
    nul = dict(BONNE, famille="test_nul", grille={"x": [1, 2]})
    _propose(monkeypatch, nul)
    autonome.seance()                                   # rejetée en construction sur GC
    _propose(monkeypatch, dict(nul, grille={"x": [3]}))
    assert "sauvetage" in autonome.seance(force=True)
