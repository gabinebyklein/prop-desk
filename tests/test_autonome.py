"""La séance autonome : une proposition hors cadre est refusée ; une bonne passe par le moteur ;
une deuxième séance la même semaine ne fait rien ; une proposition déjà testée est refusée."""
import numpy as np
import pandas as pd

from desk import autonome, ia, labo
from tests.test_moteur_generique import lab  # noqa: F401  (laboratoire temporaire + famille de test)

BONNE = dict(famille="test_vrai", titre="t", hypothese="h", mecanisme="m", grille={"x": [1, 2]},
             marches=["GC", "6E"], marches_decision=["GC"],
             justification="Le phénomène X est documenté (source) et n'a jamais été mesuré sur ce marché ; il découle de la question Q1.",
             derive_de=[], nouveaute="Autre mécanisme et autre horizon que les familles archivées sur ce marché.")


def _propose(monkeypatch, p, mode="autonome_encadre", prefiltre="à lancer"):
    monkeypatch.setattr(ia, "mode", lambda: "demo")
    monkeypatch.setitem(ia._DEMO, "chercheur_labo", [dict(p)])
    monkeypatch.setattr(autonome, "_prefiltre", lambda id_, q: dict(decision=prefiltre, variantes={"x=1": dict(verdict=prefiltre)}))
    (labo.dossier() / "mode.toml").write_text(f'mode = "{mode}"\n')


def test_hors_cadre_refusee(lab, monkeypatch):  # noqa: F811
    _propose(monkeypatch, {**BONNE, "marches": ["RTY"], "marches_decision": ["RTY"]})
    assert "REFUSÉE" in autonome.seance()


def test_bonne_proposition_puis_limite_hebdo_et_doublon(lab, monkeypatch):  # noqa: F811
    _propose(monkeypatch, BONNE)
    txt = autonome.seance()
    assert "Phénomène" in txt and labo.verifie_registre()[0]
    assert "déjà faite (" in autonome.seance()
    _propose(monkeypatch, BONNE)
    assert "déjà faite" in autonome.seance(force=True)


def test_pas_de_sauvetage_d_une_famille_rejetee(lab, monkeypatch):  # noqa: F811
    nul = dict(BONNE, famille="test_nul", grille={"x": [1, 2]})
    _propose(monkeypatch, nul)
    autonome.seance()                                   # rejetée en construction sur GC
    _propose(monkeypatch, dict(nul, grille={"x": [3]}))
    assert "sauvetage" in autonome.seance(force=True)


def test_mode_supervise_propose_sans_executer(lab, monkeypatch):  # noqa: F811
    from desk.directeur import journal
    _propose(monkeypatch, BONNE, mode="supervise")
    assert "SUPERVISÉ" in autonome.seance()
    assert not labo.entrees("experience") and journal.decisions()[-1]["etape_atteinte"] == "propose_seulement"


def test_prefiltre_arrete_avant_le_moteur_et_indicateurs(lab, monkeypatch):  # noqa: F811
    from desk.directeur import journal
    _propose(monkeypatch, BONNE, prefiltre="ne pas lancer")
    assert "préfiltre" in autonome.seance()
    assert not labo.entrees("experience")
    _propose(monkeypatch, {**BONNE, "marches": ["RTY"], "marches_decision": ["RTY"]})
    autonome.seance(force=True)                          # refus du cadre
    ind = journal.indicateurs()
    assert ind["propositions"] == 2 and ind["rejet_avant_moteur"] == 1.0 and ind["pertinence"] == 0.0


def test_mode_audit_hors_periode_retombe_en_supervise(lab):  # noqa: F811
    (labo.dossier() / "mode.toml").write_text('mode = "audit"\ndebut = "2020-01-01"\nfin = "2020-02-01"\n')
    assert autonome.mode()["mode"] == "supervise"
