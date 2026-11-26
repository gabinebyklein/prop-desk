"""Une séance complète de l'agence sans IA (mode demo) : le code refuse les grilles hors bibliothèque,
teste, n'ouvre le coffre qu'après la construction, et l'avocat du diable ne peut pas repêcher une idée."""
import json

import pytest

from desk import agence, ia
from desk import donnees as D

try:
    D.charge()
    DONNEES = True
except SystemExit:
    DONNEES = False


def test_grille_refusee_hors_bibliotheque():
    with pytest.raises(ValueError):
        agence.grille_de("orb", [{"reglage": "minutes", "valeurs": ["7"]}])
    with pytest.raises(ValueError):
        agence.grille_de("orb", [{"reglage": "minutes", "valeurs": ["5", "15", "30", "60"]},
                                 {"reglage": "cible", "valeurs": ["1.0", "1.5", "2.0", "3.0"]},
                                 {"reglage": "stop", "valeurs": ["oppose", "milieu"]}])   # 32 > 24
    g = agence.grille_de("donchian", [{"reglage": "cible", "valeurs": ["aucune", "2.0"]}])
    assert g == {"cible": [2.0, None]}


@pytest.mark.skipif(not DONNEES, reason="données absentes")
def test_seance_demo(tmp_path, monkeypatch):
    monkeypatch.setenv("DESK_IA", "demo")
    monkeypatch.setattr(agence, "REG", tmp_path)
    monkeypatch.setattr(agence, "IDEES", tmp_path / "idees.jsonl")
    (tmp_path / "contrat_seul.json").write_text(json.dumps({"par_firme": []}))
    ia._DEMO.update(
        chercheur=[{"titre": "Momentum de fin de séance", "famille": "momentum", "mecanisme": "test",
                    "pourquoi_pas_hasard": "test", "grille": [{"reglage": "seuil", "valeurs": ["0.1"]}]}],
        avocat=[{"risques": ["test"], "veto": True, "raison": "veto de test"}],
        directeur=[{"memo": "mémo", "consigne": "suite"}])
    faites, d = agence.seance(1, "consigne de test")
    assert len(faites) == 1 and d["memo"] == "mémo"
    i = faites[0]
    assert i["verdict"] == "rejetée"                          # un veto ne peut que rejeter
    assert (i["etape"] == "construction") == (i["coffre"] is None)
    assert agence.registre() == faites
