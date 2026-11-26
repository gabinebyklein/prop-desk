"""Étape 4 de la vidéo, la plus importante : le bouton d'arrêt.

`python -m desk stop` crée le fichier ARRET. Le bot le regarde avant chaque barre : s'il existe, il annule
les ordres en attente, solde la position, prévient sur Discord et s'arrête. Ctrl+C fait la même chose.
Le fichier reste là tant qu'on ne relance pas le bot avec --repartir : un bot arrêté ne redémarre pas seul.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

FICHIER = Path(__file__).resolve().parent.parent.parent / "ARRET"


def demander(raison="arrêt manuel"):
    FICHIER.write_text(f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} {raison}\n")


def demande() -> str | None:
    return FICHIER.read_text().strip() if FICHIER.exists() else None


def effacer():
    FICHIER.unlink(missing_ok=True)
