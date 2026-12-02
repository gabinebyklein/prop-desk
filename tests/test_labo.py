"""Le laboratoire refuse ce qu'il doit refuser : pré-enregistrement modifié, test final sans autorisation,
deuxième ouverture de la validation, contamination non déclarée, registre trafiqué, verdict écrit à la main."""
import json
import shutil
from pathlib import Path

import pytest

from desk import labo, portes

RACINE = Path(__file__).resolve().parent.parent

PREREG = """
titre = "test"
hypothese = "h"
decision = "d"
[marches.ES]
periode = ["2010-01-01", "2026-12-31"]
contamination_declaree = ["direct:2020-01-01", "indirect:1993-01-01", "direct:2010-11-15"]
[marches.NQ]
periode = ["2010-01-01", "2019-12-31"]
contamination_declaree = ["direct:2010-11-15"]
"""


@pytest.fixture
def lab(tmp_path, monkeypatch):
    for f in ("plan.toml", "contamination.toml"):
        shutil.copy(RACINE / "labo" / f, tmp_path / f)
    (tmp_path / "prereg").mkdir()
    (tmp_path / "prereg" / "T1.toml").write_text(PREREG)
    monkeypatch.setenv("LABO_DIR", str(tmp_path))
    return tmp_path


def test_prereg_doit_etre_fige_et_intact(lab):
    with pytest.raises(labo.AccesRefuse, match="pas figé"):
        labo.acces("T1", "ES", "2010-01-01", "2014-12-31")
    labo.fige("T1")
    with pytest.raises(labo.AccesRefuse, match="déjà figé"):
        labo.fige("T1")
    assert labo.acces("T1", "ES", "2010-01-01", "2014-12-31")["etapes"] == ["exploration"]
    (lab / "prereg" / "T1.toml").write_text(PREREG + "\n# retouche\n")
    with pytest.raises(labo.AccesRefuse, match="modifié"):
        labo.acces("T1", "ES", "2010-01-01", "2014-12-31")


def test_final_exige_l_autorisation_de_gabin(lab):
    sha = labo.fige("T1")["sha_prereg"]
    with pytest.raises(labo.AccesRefuse, match="test final"):
        labo.acces("T1", "ES", "2024-01-01", "2024-06-30")
    (lab / "autorisations").mkdir()
    (lab / "autorisations" / "T1.txt").write_text(f"J'autorise l'ouverture du test final pour {sha}\n")
    assert "final" in labo.acces("T1", "ES", "2024-01-01", "2024-06-30")["etapes"]


def test_validation_une_seule_fois(lab):
    labo.fige("T1")
    labo.acces("T1", "ES", "2020-01-01", "2020-12-31")
    with pytest.raises(labo.AccesRefuse, match="déjà été ouverte"):
        labo.acces("T1", "ES", "2021-01-01", "2021-12-31")


def test_contamination_doit_etre_declaree(lab):
    (lab / "prereg" / "T1.toml").write_text(PREREG.replace('contamination_declaree = ["direct:2010-11-15"]',
                                                           "contamination_declaree = []"))
    labo.fige("T1")
    with pytest.raises(labo.AccesRefuse, match="contamination non déclarée"):
        labo.acces("T1", "NQ", "2012-01-01", "2012-12-31")


def test_periode_hors_declaration_refusee(lab):
    labo.fige("T1")
    with pytest.raises(labo.AccesRefuse, match="sort de la période"):
        labo.acces("T1", "NQ", "2019-06-01", "2020-06-30")


def test_registre_chaine_et_verdict_des_portes(lab):
    labo.fige("T1")
    with pytest.raises(labo.AccesRefuse, match="desk/portes.py"):
        labo.enregistre_experience("T1", {}, {}, {}, dict(verdict="validée"))
    v = portes.replication(dict(esperance_R=0.1, p_rw=0.01, esperance_R_stress=0.05, part_annees_positives=0.8),
                           dict(p_max=0.05, part_annees_min=0.6))
    assert v["passe"] and v["source"] == "desk.portes"
    labo.enregistre_experience("T1", {}, {}, {}, v)
    assert labo.verifie_registre()[0]
    lignes = (lab / "registre.jsonl").read_text().splitlines()
    e = json.loads(lignes[0])
    e["titre"] = "retouché"
    lignes[0] = json.dumps(e)
    (lab / "registre.jsonl").write_text("\n".join(lignes) + "\n")
    assert not labo.verifie_registre()[0]


def test_porte_rejette_un_negatif(lab):
    v = portes.replication(dict(esperance_R=-0.02, p_rw=0.4, esperance_R_stress=-0.1, part_annees_positives=0.3),
                           dict(p_max=0.05, part_annees_min=0.6))
    assert not v["passe"] and len(v["raisons"]) == 4


def test_registres_du_laboratoire_bien_formes():
    """Le vrai registre de contamination et les archives : chaque entrée nomme un marché du plan et des dates
    valides, sinon la garde l'ignorerait en silence (bug du 2 déc 2026 : 7 entrées « ES 2010-11-15 » / debut vide)."""
    import datetime as dt
    import tomllib
    plan = tomllib.load(open(RACINE / "labo" / "plan.toml", "rb"))
    for c in tomllib.load(open(RACINE / "labo" / "contamination.toml", "rb"))["entree"]:
        assert c["marche"] in plan["marches"], c
        assert dt.date.fromisoformat(c["debut"]) <= dt.date.fromisoformat(c["fin"]), c
        assert c["niveau"] in ("direct", "indirect", "correle"), c
    for a in tomllib.load(open(RACINE / "labo" / "archives.toml", "rb"))["archive"]:
        assert set(a["marches"]) <= set(plan["marches"]), a
