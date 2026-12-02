"""Le catalogue des familles de stratégies. Une famille = un module qui expose :

  NOM, DESCRIPTION, BORNES      BORNES : {paramètre: valeurs permises} (une proposition autonome hors bornes est refusée)
  trades(s, p) -> list[dict]    pour des séances `s` (format desk/donnees.Seances) et un jeu de paramètres `p` :
                                chaque trade = dict(date, sens (+1/-1), entree, sortie, risque (> 0, en prix), issue)

Le moteur (desk/moteur.py) fait tout le reste : données sous garde, frais, statistiques, juge, registre, rapport.
Une famille ne lit jamais une barre qu'elle n'aurait pas vue en direct (tests/test_familles.py).
"""
from __future__ import annotations


def minute_seance(hhmm: str) -> int:
    """« 18:00 » → -360 (la soirée de la veille est négative dans une séance 18:00 → 17:00), « 02:00 » → 120."""
    h, m = (int(x) for x in hhmm.split(":"))
    v = h * 60 + m
    return v - 1440 if h >= 17 else v


from . import cycle_fomc, momentum, nuit, orb, retour  # noqa: E402  (après minute_seance, utilisé par les familles)

CATALOGUE = {f.NOM: f for f in (nuit, retour, momentum, orb, cycle_fomc)}




def verifie_grille(famille, grille: dict) -> None:
    for k, vals in grille.items():
        if k not in famille.BORNES:
            raise ValueError(f"paramètre inconnu de la famille {famille.NOM} : {k}")
        hors = [v for v in vals if v not in famille.BORNES[k]]
        if hors:
            raise ValueError(f"{famille.NOM}.{k} : valeurs hors des bornes permises : {hors}")
