"""Le moteur de règles des prop firms : un compte qui vit ou qui meurt, trade par trade.

Trois façons de calculer la perte maximale, et c'est là que les firmes diffèrent vraiment :
- statique      : le plancher ne bouge jamais (FTMO : solde de départ − 10 %) ;
- fin_de_jour   : le plancher suit le plus haut solde de CLÔTURE (Topstep, comptes « EOD ») ;
- intraday      : le plancher suit le plus haut solde FLOTTANT, même pendant un trade (Apex « intraday
                  trailing ») : un trade qui monte de 1 000 $ puis revient à zéro a fait monter le plancher.
Le plancher peut s'arrêter de monter (`dd_blocage`, en dollars au-dessus du solde de départ).

Chaque trade arrive avec son pire moment, son meilleur moment et sa plus forte rechute depuis son
meilleur moment, en dollars : on juge le compte sur le flottant, comme les firmes.
Les règles de chaque firme sont dans firmes/*.toml, avec la page officielle et la date de lecture.
"""
from __future__ import annotations

import glob
import math
import os
import tomllib
from dataclasses import dataclass, field

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@dataclass
class Compte:
    taille: float
    perte_max: float
    dd: str = "statique"                 # statique | fin_de_jour | intraday
    dd_blocage: float | None = None      # le plancher s'arrête à taille + dd_blocage (0 = au solde de départ)
    perte_jour: float | None = None      # perte maximale sur une journée, flottant compris
    perte_jour_eliminatoire: bool = True # False : la firme coupe la journée sans faire échouer le compte (Topstep)


@dataclass
class Paiement:
    partage: float = 0.8                 # part des gains pour le trader
    cycle: int = 10                      # séances minimum entre deux demandes
    jours_gagnants_min: int = 0          # nombre de jours à au moins `gain_min_jour` depuis la dernière demande
    gain_min_jour: float = 0.0
    retrait_min: float = 0.0
    retrait_max: float = math.inf
    coussin: float = 0.0                 # gain qui doit rester sur le compte après le retrait
    consistance: float | None = None     # meilleur jour ≤ consistance × gains du cycle
    part_max: float = 1.0                # un retrait ≤ part_max × gain du compte (Topstep, Tradeify : 50 %)
    plancher_apres: str | None = None    # "depart" : après un retrait, le plancher remonte au solde de départ
    rembourse: bool = False              # frais d'évaluation remboursés avec le premier paiement (FTMO 2-Step)
    paiements_max: int | None = None     # au-delà, le compte quitte la simulation (Lucid : passage en live après 5)


@dataclass
class Firme:
    id: str
    nom: str
    plan: str
    marche: str                          # futures | cfd
    prix: float                          # dollars (converti au taux du jour si la firme facture en euros)
    prix_mensuel: bool
    activation: float
    cibles: list                         # objectif de gain de chaque phase, en dollars
    evaluation: Compte
    finance: Compte
    paiement: Paiement
    jours_min: int = 0
    duree_max: int | None = None         # séances
    consistance: float | None = None     # pendant l'évaluation : meilleur jour ≤ consistance × gain total
    contrats_max: int | None = None      # en contrats mini (NQ) ; None = pas de plafond
    unite_par_point: float = 2.0         # dollars par point pour la plus petite taille (MNQ = 2 $ ; CFD 0,01 lot)
    unites_max: int | None = None        # plafond en plus petites unités (micros, ou centièmes de lot)
    sources: list = field(default_factory=list)
    verifie_le: str = ""
    notes: str = ""
    prix_affiche: str = ""
    inconnus: list = field(default_factory=list)   # règles non vérifiées : la firme ne se simule pas tant qu'il en reste

    def cout_evaluation(self, seances: int) -> float:
        if self.prix_mensuel:
            return self.prix * max(1, math.ceil(seances / 21))
        return self.prix


def _compte(d):
    return Compte(**d)


def charge_firme(chemin) -> Firme:
    with open(chemin, "rb") as f:
        d = tomllib.load(f)
    return Firme(evaluation=_compte(d.pop("evaluation")), finance=_compte(d.pop("finance")),
                 paiement=Paiement(**{k: (math.inf if v == "aucun" else v) for k, v in d.pop("paiement").items()}), **d)


def firmes(inclure_incompletes: bool = False) -> dict[str, Firme]:
    """Les firmes simulables. Une firme dont une règle reste inconnue (`inconnus`) est écartée, sauf demande
    explicite : on ne remplace jamais une règle non vérifiée par une supposition."""
    tout = (charge_firme(p) for p in sorted(glob.glob(os.path.join(RACINE, "firmes", "*.toml"))))
    return {f.id: f for f in tout if inclure_incompletes or not f.inconnus}


class Etat:
    """Un compte en cours. `trade` renvoie False dès qu'une règle est enfreinte."""

    def __init__(self, c: Compte):
        self.c = c
        self.solde = c.taille
        self.haut = c.taille                     # plus haut suivi par le plancher (clôture ou flottant)
        self.plancher = c.taille - c.perte_max
        self.debut_jour = c.taille
        self.mort, self.raison = False, ""
        self.coupe_jour = False                  # la firme a coupé la journée (perte du jour non éliminatoire)

    @property
    def blocage(self):
        return math.inf if self.c.dd_blocage is None else self.c.taille + self.c.dd_blocage

    def nouvelle_journee(self):
        self.debut_jour = self.solde
        self.coupe_jour = False

    def marge(self) -> float:
        """Combien on peut encore perdre, flottant compris, avant d'enfreindre une règle."""
        m = self.solde - self.plancher
        if self.c.perte_jour is not None:
            m = min(m, self.solde - (self.debut_jour - self.c.perte_jour))
        return m

    def _meurt(self, raison):
        self.mort, self.raison = True, raison
        return False

    def trade(self, gain, pire, meilleur, rechute) -> bool:
        """gain, pire (≤ 0), meilleur (≥ 0), rechute (≥ 0) : en dollars."""
        bas = self.solde + pire
        if bas <= self.plancher:
            return self._meurt("perte maximale")
        if self.c.perte_jour is not None and bas <= self.debut_jour - self.c.perte_jour:
            if self.c.perte_jour_eliminatoire:
                return self._meurt("perte maximale du jour")
            self.solde = self.debut_jour - self.c.perte_jour      # positions soldées à la limite, journée finie
            self.coupe_jour = True
            return True
        if self.c.dd == "intraday":
            pic = self.solde + meilleur
            if pic > self.haut:
                self.haut = pic
                nouveau = min(pic - self.c.perte_max, self.blocage)
                if nouveau > self.plancher:
                    self.plancher = nouveau
                    if pic - rechute <= self.plancher:          # la rechute après le pic touche le plancher remonté
                        return self._meurt("perte maximale (suivi intraday)")
        self.solde += gain
        if self.c.dd == "intraday" and self.solde > self.haut:
            self.haut = self.solde
            self.plancher = max(self.plancher, min(self.haut - self.c.perte_max, self.blocage))
        return True

    def fin_journee(self):
        if self.c.dd == "fin_de_jour" and self.solde > self.haut:
            self.haut = self.solde
            self.plancher = max(self.plancher, min(self.haut - self.c.perte_max, self.blocage))
