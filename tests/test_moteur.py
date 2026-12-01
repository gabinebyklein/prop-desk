"""Le moteur JavaScript de « Mon challenge » (web/moteur.js) doit juger un compte exactement comme desk/regles.py."""
import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from desk.regles import Compte, Etat

RACINE = Path(__file__).resolve().parent.parent
COMPTES = [
    dict(taille=10000, perte_max=1000, dd="statique", perte_jour=500),
    dict(taille=50000, perte_max=2000, dd="fin_de_jour", dd_blocage=0, perte_jour=None),
    dict(taille=50000, perte_max=2500, dd="intraday", dd_blocage=100, perte_jour=1000, perte_jour_eliminatoire=False),
]


def _suite(graine):
    r = random.Random(graine)
    jours = []
    for _ in range(40):
        jour = []
        for _ in range(r.randint(1, 4)):
            gain = round(r.gauss(20, 260), 2)
            pire = round(min(0.0, gain) - abs(r.gauss(0, 120)), 2)
            meilleur = round(max(0.0, gain) + abs(r.gauss(0, 150)), 2)
            jour.append([gain, pire, meilleur, round(abs(r.gauss(0, 90)), 2)])
        jours.append(jour)
    return jours


def _python(c, jours):
    e, traces = Etat(Compte(**c)), []
    for jour in jours:
        e.nouvelle_journee()
        for t in jour:
            vivant = e.trade(*t)
            traces.append([round(e.solde, 4), round(e.plancher, 4), e.mort, e.raison])
            if not vivant:
                return traces
        e.fin_journee()
    return traces


NODE = """
const M = require(process.argv[1]); const [c, jours] = JSON.parse(process.argv[2]);
const e = new M.Etat(c), traces = [];
fin: for (const jour of jours) { e.nouvelle_journee();
  for (const t of jour) { const v = e.trade(...t); traces.push([Math.round(e.solde * 1e4) / 1e4, Math.round(e.plancher * 1e4) / 1e4, e.mort, e.raison]); if (!v) break fin; }
  e.fin_journee(); }
console.log(JSON.stringify(traces));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node absent")
@pytest.mark.parametrize("k", range(len(COMPTES)))
@pytest.mark.parametrize("graine", [1, 2, 3])
def test_meme_verdict_que_python(k, graine):
    c, jours = COMPTES[k], _suite(graine * 10 + k)
    sortie = subprocess.run(["node", "-e", NODE, str(RACINE / "web" / "moteur.js"), json.dumps([c, jours])],
                            capture_output=True, text=True, check=True).stdout
    assert json.loads(sortie) == _python(c, jours)
