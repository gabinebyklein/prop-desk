"""Le moteur générique de bout en bout, sur des marchés fabriqués et un laboratoire temporaire :
une famille avec un vrai avantage passe les niveaux 1 et 2 ; une famille au hasard est rejetée ; le registre
compte chaque variante comme un essai ; une grille hors bornes ou trop grande est refusée."""
import shutil
import types
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from desk import donnees as D
from desk import familles as FAM
from desk import labo, moteur

RACINE = Path(__file__).resolve().parent.parent

PREREG = """
titre = "test moteur"
hypothese = "h"
decision = "d"
[experience]
famille = "{fam}"
etape = "construction"
source_donnees = "proxies"
[grille]
x = {grille}
[couts]
base_ticks = 1
stress_ticks = 2
ticks = {{ GC = 0.001, 6E = 0.001 }}
[marches.GC]
periode = ["2010-01-01", "2019-12-31"]
contamination_declaree = []
[marches.6E]
periode = ["2010-01-01", "2019-12-31"]
contamination_declaree = []
"""


def _seances():
    jours = pd.bdate_range("2010-01-04", "2019-12-31").to_numpy().astype("datetime64[D]")
    n = len(jours)
    return D.Seances(jours, np.arange(n), np.full(n, 600, np.int16), *(np.ones(n) for _ in range(4)))


def _famille(nom, moyenne):
    def trades(s, p):
        rng = np.random.default_rng(int(p["x"]) * 7 + (0 if nom.endswith("vrai") else 1))
        r = rng.normal(moyenne, 1.0, len(s))
        return [dict(date=pd.Timestamp(d), sens=1, entree=100.0, sortie=100.0 + 100.0 * x, risque=100.0, issue="heure")
                for d, x in zip(s.jours, r)]
    return types.SimpleNamespace(NOM=nom, BORNES={"x": [1, 2, 3]}, trades=trades)


@pytest.fixture
def lab(tmp_path, monkeypatch):
    shutil.copy(RACINE / "labo" / "plan.toml", tmp_path / "plan.toml")
    shutil.copy(RACINE / "labo" / "contrats.toml", tmp_path / "contrats.toml")
    (tmp_path / "contamination.toml").write_text("")          # laboratoire de test : rien n'a été lu
    (tmp_path / "prereg").mkdir()
    monkeypatch.setenv("LABO_DIR", str(tmp_path))
    s = _seances()

    def donnees(id_, code, d0, d1, source):
        labo.acces(id_, code, d0, d1)
        return s, dict(seances=len(s))
    monkeypatch.setattr(moteur, "_donnees", donnees)
    monkeypatch.setitem(FAM.CATALOGUE, "test_vrai", _famille("test_vrai", 0.15))
    monkeypatch.setitem(FAM.CATALOGUE, "test_nul", _famille("test_nul", 0.0))
    return tmp_path


def _ecrit(lab, id_, fam, grille="[1, 2, 3]"):
    (lab / "prereg" / f"{id_}.toml").write_text(PREREG.format(fam=fam, grille=grille))


def test_vrai_avantage_detecte_aux_niveaux_1_et_2(lab):
    _ecrit(lab, "T_VRAI", "test_vrai")
    r = moteur.lance("T_VRAI")
    assert r["construction"]["niveau1"]["passe"] and r["construction"]["niveau2"]["passe"]
    assert labo.essais_total() == 3 and labo.verifie_registre()[0]
    assert (lab / "resultats" / "T_VRAI.md").exists()


def test_hasard_rejete(lab):
    _ecrit(lab, "T_NUL", "test_nul")
    r = moteur.lance("T_NUL")
    assert not r["construction"]["niveau2"]["passe"]


def test_grille_hors_bornes_et_trop_grande(lab):
    _ecrit(lab, "T_HORS", "test_vrai", grille="[1, 99]")
    with pytest.raises(ValueError, match="hors des bornes"):
        moteur.lance("T_HORS")
    FAM.CATALOGUE["test_vrai"].BORNES["x"] = list(range(20))
    _ecrit(lab, "T_GROS", "test_vrai", grille=str(list(range(12))))
    with pytest.raises(labo.AccesRefuse, match="variantes"):
        moteur.lance("T_GROS")


def test_rejet_precoce_si_les_couts_minimaux_sont_impossibles(lab, monkeypatch):
    """Un avantage réel (+0,15 R) mais un risque minuscule face au tick (le coût minimal vaut des R entiers) :
    le moteur rejette au filtre de viabilité, sans calculer le niveau 2."""
    fam = _famille("test_vrai", 0.15)
    base = fam.trades
    fam.trades = lambda s, p: [dict(t, risque=0.01, sortie=100.0 + (t["sortie"] - 100.0) / 10000) for t in base(s, p)]
    monkeypatch.setitem(FAM.CATALOGUE, "test_cher", fam)
    _ecrit(lab, "T_CHER", "test_cher")
    r = moteur.lance("T_CHER")
    c = r["construction"]
    assert c["rejet_precoce"] and c["niveau2"]["porte"] == "viabilite" and not c["niveau2"]["passe"]
    assert c["niveau1"]["passe"]                           # le phénomène existe : seul le coût le rend inexploitable
    assert "rejet précoce" in (lab / "resultats" / "T_CHER.md").read_text()


def test_base_de_connaissances_regeneree_apres_chaque_experience(lab):
    _ecrit(lab, "T_K", "test_vrai")
    moteur.lance("T_K")
    import json
    k = json.loads((lab / "connaissances.json").read_text())
    assert "test_vrai × GC" in k["etat"] and k["essais_de_recherche"] == 3
    assert any(q["regle"] == "Q2" for q in k["questions_ouvertes"])       # familles du catalogue jamais testées
    assert (lab / "connaissances.md").exists()
