"""Les messages Discord : à chaque ordre, chaque stop, chaque cible, chaque arrêt.
Mettre l'adresse d'un webhook Discord dans DISCORD_WEBHOOK (fichier .env). Sans adresse, on affiche seulement."""
from __future__ import annotations

import json
import os
import urllib.request

envoyes: list[str] = []          # gardés pour les tests et pour le journal du bot


def envoie(texte: str):
    envoyes.append(texte)
    print("  [discord]", texte, flush=True)
    url = os.environ.get("DISCORD_WEBHOOK")
    if not url:
        return
    req = urllib.request.Request(url, data=json.dumps({"content": texte[:1900]}).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": "prop-desk"})
    try:
        urllib.request.urlopen(req, timeout=10).read()
    except Exception as e:                       # une alerte ratée ne doit jamais arrêter le bot
        print("  [discord] échec de l'envoi :", e, flush=True)
