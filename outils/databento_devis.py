"""Devis Databento SANS achat : demande le coût exact des données d'O1 (et des autres marchés du plan).

  DATABENTO_API_KEY=db-... .venv/bin/python outils/databento_devis.py

N'achète rien : seule l'API `metadata.get_cost` est appelée. La clé se met dans la variable d'environnement
(jamais dans un fichier du Bureau, synchronisé sur iCloud).
"""
import base64
import sys
import json
import os
import urllib.error
import urllib.parse
import urllib.request

CLE = os.environ.get("DATABENTO_API_KEY")
BASE = "https://hist.databento.com/v0/metadata.get_cost"
# O1 : 2010 → fin 2023 seulement (le test final n'est acheté qu'après autorisation)
DEMANDES = {
    "O1 (RTY, YM, ZN, 6E)": ["RTY.v.0", "YM.v.0", "ZN.v.0", "6E.v.0"],
    "reste du plan (NQ, ES, GC, CL)": ["NQ.v.0", "ES.v.0", "GC.v.0", "CL.v.0"],
}


def cout(symboles, debut="2010-06-06", fin="2024-01-01", schema="ohlcv-1m"):
    q = urllib.parse.urlencode(dict(dataset="GLBX.MDP3", symbols=",".join(symboles), schema=schema,
                                    start=debut, end=fin, stype_in="continuous", mode="historical-streaming"))
    req = urllib.request.Request(f"{BASE}?{q}")
    req.add_header("Authorization", "Basic " + base64.b64encode(f"{CLE}:".encode()).decode())
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:300]
        if e.code == 401:
            raise SystemExit("Clé refusée par Databento (401) : vérifier la clé copiée depuis databento.com › API Keys.")
        raise SystemExit(f"Databento a répondu {e.code} : {detail}")


# Mesure des VRAIS frais : meilleure offre et meilleure demande chaque minute (schéma bbo-1m), années de
# construction seulement, sur les marchés où un phénomène a été détecté (D3 nuit, D5 momentum).
COUTS = {"cotations ES, NQ (bbo-1m, 2015-2019)": ["ES.v.0", "NQ.v.0"],
         "cotations GC, 6E (bbo-1m, 2015-2019)": ["GC.v.0", "6E.v.0"]}


if __name__ == "__main__" and "--couts" in sys.argv:
    if not CLE:
        raise SystemExit("Mettre la clé : DATABENTO_API_KEY=db-...")
    for nom, sy in COUTS.items():
        print(f"{nom} : {cout(sy, '2015-01-01', '2020-01-01', schema='bbo-1m')} $")
    raise SystemExit(0)


if __name__ == "__main__":
    if not CLE:
        raise SystemExit("Mettre la clé : DATABENTO_API_KEY=db-... (créer le compte sur databento.com, rien à payer pour un devis)")
    for nom, sy in DEMANDES.items():
        print(f"{nom} : {cout(sy)} $ (ohlcv-1m, 2010-06 → 2023-12)")
