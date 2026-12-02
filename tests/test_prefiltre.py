"""V2 : le préfiltre ne lit que l'amplitude, refuse hors exploration, et rend des verdicts justes."""
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from desk import labo, prefiltre as PF

RACINE = Path(__file__).resolve().parent.parent


@pytest.fixture
def lab(tmp_path, monkeypatch):
    for f in ("plan.toml", "contrats.toml", "prefiltre.toml"):
        shutil.copy(RACINE / "labo" / f, tmp_path / f)
    monkeypatch.setenv("LABO_DIR", str(tmp_path))
    return tmp_path


def _amp(risque, n=1250, marche="NQ"):
    d = pd.bdate_range("2010-01-04", periods=n)
    return pd.DataFrame(dict(variante="v", marche=marche, date=d, risque=risque))


def test_verdicts(lab):
    # NQ, plancher 1,7 tick = 0,425 pt. Risque 2 pts → coût 0,2125 R → requis 0,08 + 0,319 = 0,40 R > 0,25 : irréaliste
    assert PF.juge(_amp(2.0), {"NQ": "NQ"}, 9)["variantes"]["v"]["verdict"] == "irréaliste"
    # risque 40 pts → coût 0,0106 R → requis 0,096 R ; 1 250 dates → détectable ≈ 0,13 R < 0,25 : à lancer
    r = PF.juge(_amp(40.0), {"NQ": "NQ"}, 9)
    assert r["variantes"]["v"]["verdict"] == "à lancer" and r["decision"] == "à lancer"
    # mêmes amplitudes, 20 dates seulement : indétectable
    assert PF.juge(_amp(40.0, n=20), {"NQ": "NQ"}, 9)["variantes"]["v"]["verdict"] == "indétectable"


def test_ne_garde_que_date_et_risque():
    import types
    fam = types.SimpleNamespace(trades=lambda s, p: [dict(date=pd.Timestamp("2011-01-03"), sens=1, entree=1.0,
                                                           sortie=9.0, risque=2.0, issue="x")])
    a = PF.amplitudes(fam, {"x": [1]}, {"NQ": None})
    assert list(a.columns) == ["variante", "marche", "date", "risque"]


def test_acces_amplitude_limite_a_l_exploration(lab):
    labo.acces_amplitude("NQ", "2011-01-01", "2014-12-31", "t")
    with pytest.raises(labo.AccesRefuse, match="exploration"):
        labo.acces_amplitude("NQ", "2014-01-01", "2015-06-30", "t")
