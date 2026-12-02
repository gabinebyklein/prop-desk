"""Achat + téléchargement des données d'O1 chez Databento (CE SCRIPT DÉPENSE DE L'ARGENT : environ 57 $ au devis
du 2 déc 2026). Il affiche d'abord le prix et ne télécharge qu'avec l'option --acheter.

  DATABENTO_API_KEY=db-... .venv/bin/python outils/databento_telecharge.py            # prix seulement
  DATABENTO_API_KEY=db-... .venv/bin/python outils/databento_telecharge.py --acheter  # achète et télécharge

Données : GLBX.MDP3, ohlcv-1m, contrat le plus échangé (symbologie continue .v.0), 2010-06-06 → 2023-12-31
(le test final 2024 → n'est PAS acheté : il ne s'achète qu'après l'autorisation de Gabin). Sortie :
donnees/futures/<CODE>.csv (dossier ignoré par git ; licence Databento : pas de redistribution).
"""
import base64
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))
from databento_devis import cout  # noqa: E402

CLE = os.environ.get("DATABENTO_API_KEY")
MARCHES = {"RTY": "RTY.v.0", "YM": "YM.v.0", "ZN": "ZN.v.0", "6E": "6E.v.0"}
DEBUT, FIN = "2010-06-06", "2024-01-01"
SORTIE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "donnees", "futures")


def telecharge(code, symbole):
    q = urllib.parse.urlencode(dict(dataset="GLBX.MDP3", symbols=symbole, schema="ohlcv-1m", start=DEBUT, end=FIN,
                                    stype_in="continuous", encoding="csv", pretty_px="true", pretty_ts="true",
                                    map_symbols="true", compression="none"))
    req = urllib.request.Request(f"https://hist.databento.com/v0/timeseries.get_range?{q}")
    req.add_header("Authorization", "Basic " + base64.b64encode(f"{CLE}:".encode()).decode())
    os.makedirs(SORTIE, exist_ok=True)
    chemin = os.path.join(SORTIE, f"{code}.csv")
    with urllib.request.urlopen(req, timeout=600) as r, open(chemin + ".partiel", "wb") as f:
        while bloc := r.read(1 << 20):
            f.write(bloc)
    os.replace(chemin + ".partiel", chemin)
    return chemin, os.path.getsize(chemin)


if __name__ == "__main__":
    if not CLE:
        raise SystemExit("Mettre la clé : DATABENTO_API_KEY=db-...")
    prix = cout(list(MARCHES.values()), DEBUT, FIN)
    print(f"Prix annoncé par Databento : {prix:.2f} $ (RTY, YM, ZN, 6E ; ohlcv-1m ; {DEBUT} → 2023-12-31)")
    if "--acheter" not in sys.argv:
        raise SystemExit("Rien acheté. Relancer avec --acheter pour acheter et télécharger.")
    for code, sy in MARCHES.items():
        try:
            chemin, taille = telecharge(code, sy)
            print(f"{code} : {taille / 1e6:.0f} Mo → {chemin}")
        except urllib.error.HTTPError as e:
            raise SystemExit(f"{code} : Databento a répondu {e.code} : {e.read().decode(errors='replace')[:300]}")
    print("Terminé. Prochaine étape (Claude) : contrôle E0 puis `python -m desk.experiences.o1 construction`.")
