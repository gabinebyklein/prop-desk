"""Combien de contrats prendre. Le même code décide en backtest et dans le bot.

Trois idées simples :
- risque fixe : chaque trade risque `risque` × taille du compte ;
- mode « cible » : près de l'objectif, on réduit la mise pour ne risquer que ce qui manque ;
- garde-fous : jamais un trade qui pourrait à lui seul enfreindre une règle, arrêt de la journée après
  une perte de `arret_jour` × la perte maximale du jour, et arrêt après un gros jour si la firme a une
  règle de consistance.

Le nombre de contrats est un ENTIER, plafonné par la firme. Un stop de 60 points sur le Nasdaq coûte
120 $ par micro : sur un petit compte, la mise voulue tombe vite à 0 ou bute sur le plafond.
C'est ce qui limite la vitesse de passage, pas l'audace.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .regles import Etat, Firme, plafond_unites


@dataclass
class Taille:
    risque: float = 0.01            # part de la taille du compte risquée par trade
    mode: str = "fixe"              # fixe | cible
    arret_jour: float = 0.5         # on s'arrête pour la journée après cette part de la perte max du jour
    marge_securite: float = 0.8     # un trade ne risque jamais plus de 80 % de ce qu'il reste avant une règle
    mise_min: float = 0.5           # si l'on ne peut plus risquer la moitié de la mise normale, on arrête

    def base(self, e: Etat) -> float:
        return self.risque * e.c.taille

    def abandon(self, e: Etat) -> bool:
        """Le compte est trop près de sa perte maximale pour trader normalement : la tentative est perdue
        (sinon la mise rétrécirait à l'infini et le compte ne mourrait jamais, ce qui serait tricher)."""
        return self.marge_securite * (e.solde - e.plancher) < self.mise_min * self.base(e)

    def journee_ouverte(self, f: Firme, e: Etat, pnl_jour: float, cible: float | None) -> bool:
        if e.c.perte_jour is not None and pnl_jour <= -self.arret_jour * e.c.perte_jour:
            return False
        if e.coupe_jour or self.marge_securite * e.marge() < self.mise_min * self.base(e):
            return False
        if cible is not None and f.consistance and pnl_jour >= f.consistance * cible:
            return False            # ne pas faire un jour trop gros : il bloquerait la validation
        return True

    def unites(self, f: Firme, e: Etat, risque_pts: float, reste: float | None) -> int:
        """Nombre de plus petites unités (micros ou centièmes de lot) pour ce trade ; 0 = on ne le prend pas."""
        voulu = self.base(e)
        if self.mode == "cible" and reste is not None:
            voulu = min(voulu, max(reste, 0.25 * voulu))
        voulu = min(voulu, self.marge_securite * e.marge())
        if voulu <= 0:
            return 0
        n = math.floor(voulu / (risque_pts * f.unite_par_point))
        plafond = plafond_unites(f, e)          # maximum de la firme, et palier de la séance en financé
        if plafond is not None:
            n = min(n, plafond)
        return max(n, 0)
