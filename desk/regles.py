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

Paliers (« scaling plan », LucidFlex en financé) : la taille permise dépend du profit simulé. Les paliers sont lus
dans le fichier de la firme (`[finance] paliers`, avec leur source datée) et appliqués par `plafond_unites`,
seul calcul du plafond de taille. Le palier est fixé à l'ouverture de chaque séance (`nouvelle_journee`), sur le
solde de clôture précédent, retraits déduits, et ne bouge plus de la séance. Hors d'une séance ouverte, un compte à
paliers n'a droit à aucun contrat. La firme `lucid` (programme LucidFlex) doit avoir des paliers en financé et aucun
en évaluation ; elle est reconnue par le champ canonique `firme`, jamais par le nom du plan (lot 7b.3). Au
chargement, un fichier mal formé, à clé inconnue, sans `firme` valide ou (firme lucid) à clé absente est refusé
(lots 7b.1 et 7b.3), ainsi
qu'une valeur présente hors du schéma et les seules relations entre champs que contrôle le lot 7b.2 : leur liste
fermée, et ce que ce contrôle ne garantit pas, sont dans la docstring de `charge_firme`.
"""
from __future__ import annotations

import dataclasses
import glob
import math
import os
import tomllib
from dataclasses import dataclass, field
from fractions import Fraction

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@dataclass(frozen=True)
class Palier:
    """Un palier de taille : à partir de `profit_min` dollars de profit simulé, `minis` contrats mini ou `micros`."""
    profit_min: float
    minis: int
    micros: int


def _entier(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _montre(v) -> str:
    """repr() de la valeur pour un message de refus ; un entier de plus de 4 300 chiffres, que Python refuse d'écrire
    en décimal, devient « <entier de N bits> » (audit ciblé, N3-A), y compris dans une liste ou une table."""
    try:
        return repr(v)
    except ValueError:
        if isinstance(v, int):
            return f"<entier de {v.bit_length()} bits>"
        if isinstance(v, (list, tuple)):
            return "[" + ", ".join(_montre(x) for x in v) + "]"
        if isinstance(v, dict):
            return "{" + ", ".join(f"{k!r}: {_montre(x)}" for k, x in v.items()) + "}"
        return f"<{type(v).__name__} non affichable>"


def _paliers(brut) -> tuple[Palier, ...]:
    """Valide les paliers d'un fichier de règles. Toute incohérence REFUSE la firme : jamais de palier deviné."""
    if not isinstance(brut, (list, tuple)) or not brut:
        raise ValueError("paliers : liste vide ou invalide")
    out = []
    for p in brut:
        if isinstance(p, Palier):
            p = dict(profit_min=p.profit_min, minis=p.minis, micros=p.micros)
        if not isinstance(p, dict) or set(p) != {"profit_min", "minis", "micros"}:
            raise ValueError(f"palier invalide : {_montre(p)} (attendu : profit_min, minis, micros)")
        pm, mi, mc = p["profit_min"], p["minis"], p["micros"]
        if isinstance(pm, bool) or not isinstance(pm, (int, float)) or not math.isfinite(pm) or pm < 0:
            raise ValueError(f"palier invalide : profit_min = {_montre(pm)}")
        if not (_entier(mi) and _entier(mc) and mi > 0 and mc > 0):
            raise ValueError(f"palier invalide : minis = {_montre(mi)}, micros = {_montre(mc)} (entiers > 0)")
        out.append(Palier(float(pm), mi, mc))
    if out[0].profit_min != 0:
        raise ValueError("paliers : le premier palier doit partir d'un profit de 0")
    for a, b in zip(out, out[1:]):
        if not (b.profit_min > a.profit_min and b.minis >= a.minis and b.micros >= a.micros):
            raise ValueError("paliers : seuils strictement croissants et tailles croissantes attendus")
    return tuple(out)


def palier_unites(paliers, profit) -> int:
    """Plafond, en plus petites unités, du palier atteint par ce profit simulé. Profit invalide : 0, aucun contrat.
    Choix prudents, non fixés par la source (docs/LOT7B-LUCIDFLEX.md, §6) : un profit négatif reste au premier palier ;
    entre deux seuils en dollars entiers (999,50 $), on reste au palier inférieur."""
    if isinstance(profit, bool) or not isinstance(profit, (int, float)) or not math.isfinite(profit):
        return 0
    n = paliers[0].micros
    for p in paliers:
        if profit >= p.profit_min:
            n = p.micros
    return n


@dataclass
class Compte:
    taille: float
    perte_max: float
    dd: str = "statique"                 # statique | fin_de_jour | intraday
    dd_blocage: float | None = None      # le plancher s'arrête à taille + dd_blocage (0 = au solde de départ)
    perte_jour: float | None = None      # perte maximale sur une journée, flottant compris
    perte_jour_eliminatoire: bool = True # False : la firme coupe la journée sans faire échouer le compte (Topstep)
    paliers: tuple | None = None         # scaling plan : taille permise selon le profit simulé ; None = aucun palier
    paliers_source: str = ""             # page officielle des paliers (obligatoire avec des paliers)
    paliers_date: str = ""               # date affichée par cette page (obligatoire avec des paliers)
    paliers_releve_le: str = ""          # date de la lecture

    def __post_init__(self):
        if self.paliers is not None:
            self.paliers = _paliers(self.paliers)
            if not self.paliers_source or not self.paliers_date:
                raise ValueError("paliers sans source officielle ou sans date")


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


FIRMES_CONNUES = ("ftmo", "lucid", "topstep", "tradeify")   # identités canoniques des sociétés (lot 7b.3, défaut D-E)
FIRME_LUCID = "lucid"                   # Lucid (programme LucidFlex) : paliers en financé, aucun en évaluation, toutes
                                        # les clés déclarées. Le champ `firme` seul en décide, jamais le nom du plan.


@dataclass
class Firme:
    id: str
    firme: str                           # identité canonique de la société, parmi FIRMES_CONNUES (lot 7b.3)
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

    def __post_init__(self):
        if not isinstance(self.plan, str):
            raise ValueError(f"{self.id} : plan invalide ({self.plan!r})")
        if self.firme == FIRME_LUCID:                      # critère indépendant des paliers et du nom du plan
            if self.finance.paliers is None:
                raise ValueError(f"{self.id} : plan LucidFlex sans paliers en financé (scaling plan obligatoire)")
            if self.evaluation.paliers is not None:
                raise ValueError(f"{self.id} : plan LucidFlex avec des paliers en évaluation (aucun scaling plan "
                                 "en évaluation)")
        for phase, c in (("evaluation", self.evaluation), ("finance", self.finance)):
            for p in c.paliers or ():
                if self.unites_max is not None and p.micros > self.unites_max:
                    raise ValueError(f"{self.id} : palier {phase} de {_montre(p.micros)} au-delà de unites_max "
                                     f"({_montre(self.unites_max)})")
                if self.contrats_max and self.unites_max and p.micros * self.contrats_max != p.minis * self.unites_max:
                    raise ValueError(f"{self.id} : palier {phase} : {_montre(p.minis)} minis et {_montre(p.micros)} "
                                     f"micros incohérents avec contrats_max = {_montre(self.contrats_max)} et "
                                     f"unites_max = {_montre(self.unites_max)}")

    def cout_evaluation(self, seances: int) -> float:
        if self.prix_mensuel:
            return self.prix * max(1, math.ceil(seances / 21))
        return self.prix


def _compte(d):
    return Compte(**d)


_SECTIONS = ("evaluation", "finance", "paiement")

# Lot 7b.1 (constat D-1) : la firme lucid (LucidFlex) déclare explicitement TOUTES ces clés (lot 7b.3 : reconnue par
# `firme`, plus par le plan). Une clé retirée ne prend jamais
# sa valeur par défaut (sans `unites_max`, l'évaluation n'aurait plus de plafond ; sans `inconnus`, la firme
# deviendrait simulable). Ce sont des noms de clés, pas des valeurs : les règles restent dans les fichiers.
_CLES_LUCIDFLEX = {
    "racine": frozenset({"id", "firme", "nom", "plan", "marche", "prix", "prix_affiche", "prix_mensuel", "activation", "cibles",
                         "jours_min", "consistance", "contrats_max", "unite_par_point", "unites_max", "verifie_le",
                         "sources", "notes", "inconnus"}),
    "evaluation": frozenset({"taille", "perte_max", "dd", "dd_blocage"}),
    "finance": frozenset({"taille", "perte_max", "dd", "dd_blocage", "paliers", "paliers_source", "paliers_date",
                          "paliers_releve_le"}),
    "paiement": frozenset({"partage", "cycle", "jours_gagnants_min", "gain_min_jour", "retrait_min", "retrait_max",
                           "part_max", "plancher_apres", "paiements_max"}),
}


def _cles_connues(section: str, d: dict, classe) -> None:
    inconnues = sorted(set(d) - {c.name for c in dataclasses.fields(classe)} - set(_SECTIONS))
    if inconnues:
        raise ValueError(f"clé inconnue dans [{section}] : {', '.join(inconnues)}")


# Lot 7b.2 (défaut D-1b) : la VALEUR de chaque clé présente est contrôlée avant de construire la firme (type,
# énumération, bornes, puis relations entre champs). Une valeur invalide est refusée, jamais remplacée par un défaut.
# La présence des clés ne change pas (lot 7b.1) : LucidFlex les déclare toutes ; ailleurs, une clé absente garde la
# valeur par défaut de sa classe. Source de ces contraintes : le schéma interne du projet (les classes ci-dessus et
# leurs consommateurs : Etat, plafond_unites, challenge, taille). Ce n'est pas une vérification des règles officielles
# des firmes (docs/LOT7B2-VALIDATION-SEMANTIQUE.md).
DD_VALEURS = ("statique", "fin_de_jour", "intraday")       # Etat.trade, Etat.fin_journee
PLANCHER_APRES_VALEURS = ("depart", "verrou")               # challenge._finance
MARCHES = ("futures", "cfd")                                # bot (unités), site
MICROS_PAR_MINI = 10       # futures seulement (lot 7b.3, P-1) : contrats_max en minis, unites_max en micros :
                           # « N minis or 10N micros » (source archivée
                           # firmes/sources/2026-12-05-lucidflex-scaling-plan.md ; fichiers Topstep et Tradeify)
SANS_PLAFOND = "aucun"     # seule orthographe d'un retrait sans maximum (`retrait_max`), lue comme math.inf
CONSISTANCE_BRUIT = Fraction(1, 10 ** 15)  # marge d'arrondi, exacte, de la relation consistance × duree_max ≥ 1 :
                                           # le flottant le plus proche de 1/n s'en écarte de 1,2e-16 au plus


def _nombre(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _au_moins(mini, strict=False):
    return lambda v: _nombre(v) and (v > mini if strict else v >= mini)


def _entier_des(mini):
    return lambda v: _entier(v) and v >= mini


def _parmi(valeurs):
    return lambda v: isinstance(v, str) and v in valeurs


def _texte(v) -> bool:
    return isinstance(v, str)


def _texte_plein(v) -> bool:
    return isinstance(v, str) and v.strip() != ""


def _textes(v) -> bool:
    return isinstance(v, list) and all(_texte_plein(x) for x in v)


def _booleen(v) -> bool:
    return isinstance(v, bool)


def _part(v) -> bool:
    return _nombre(v) and 0 < v <= 1


def _consistance(v) -> bool:
    return v is False or _part(v)                       # false = aucune règle (FTMO 2-Step) ; true n'est pas 1


_POSITIF, _POSITIF_OU_NUL = (_au_moins(0, strict=True), "un nombre fini > 0"), (_au_moins(0), "un nombre fini ≥ 0")
_TEXTE, _BOOLEEN = (_texte, "un texte"), (_booleen, "true ou false")
_CONSISTANCE = (_consistance, "false (aucune règle) ou un nombre dans ]0 ; 1] (true n'est pas 1)")

SCHEMA_VALEURS = {
    "racine": {
        "id": (_texte_plein, "un texte non vide"),
        "firme": (_parmi(FIRMES_CONNUES), " | ".join(FIRMES_CONNUES) + " (identité canonique, écrite exactement)"),
        "nom": (_texte_plein, "un texte non vide"),
        "plan": (_texte_plein, "un texte non vide"),
        "marche": (_parmi(MARCHES), " | ".join(MARCHES)),
        "prix": _POSITIF_OU_NUL,
        "prix_mensuel": _BOOLEEN,
        "activation": _POSITIF_OU_NUL,
        "cibles": (lambda v: isinstance(v, list) and len(v) > 0 and all(_au_moins(0, strict=True)(x) for x in v),
                   "une liste non vide de nombres finis > 0 (un objectif par phase)"),
        "jours_min": (_entier_des(0), "un entier ≥ 0"),
        "duree_max": (_entier_des(1), "un entier > 0"),
        "consistance": _CONSISTANCE,
        "contrats_max": (_entier_des(1), "un entier > 0"),
        "unite_par_point": _POSITIF,
        "unites_max": (_entier_des(1), "un entier > 0"),
        "sources": (_textes, "une liste de textes non vides"),
        "verifie_le": _TEXTE,
        "notes": _TEXTE,
        "prix_affiche": _TEXTE,
        "inconnus": (_textes, "une liste de textes non vides (liste vide : aucune règle inconnue)"),
    },
    "compte": {
        "taille": _POSITIF,
        "perte_max": _POSITIF,
        "dd": (_parmi(DD_VALEURS), " | ".join(DD_VALEURS)),
        "dd_blocage": _POSITIF_OU_NUL,
        "perte_jour": _POSITIF,
        "perte_jour_eliminatoire": _BOOLEEN,
        "paliers": (lambda v: bool(_paliers(v)), "une liste de paliers valides"),
        "paliers_source": _TEXTE,
        "paliers_date": _TEXTE,
        "paliers_releve_le": _TEXTE,
    },
    "paiement": {
        "partage": (_part, "un nombre dans ]0 ; 1]"),
        "cycle": (_entier_des(0), "un entier ≥ 0"),
        "jours_gagnants_min": (_entier_des(0), "un entier ≥ 0"),
        "gain_min_jour": _POSITIF_OU_NUL,
        "retrait_min": _POSITIF_OU_NUL,
        "retrait_max": (lambda v: v == SANS_PLAFOND or _au_moins(1)(v),         # constat D-B : _finance ne paie
                        f'un nombre fini ≥ 1 ou "{SANS_PLAFOND}"'),                # jamais moins de 1 $
        "coussin": _POSITIF_OU_NUL,
        "consistance": _CONSISTANCE,
        "part_max": (_part, "un nombre dans ]0 ; 1]"),
        "plancher_apres": (_parmi(PLANCHER_APRES_VALEURS), " | ".join(PLANCHER_APRES_VALEURS)),
        "rembourse": _BOOLEEN,
        "paiements_max": (_entier_des(1), "un entier > 0"),
    },
}


def _valide_valeurs(d: dict) -> None:
    """Refuse toute valeur présente invalide (§ ci-dessus), puis toute relation incohérente entre champs."""
    blocs = [("racine", "racine", {k: v for k, v in d.items() if k not in _SECTIONS}),
             ("evaluation", "compte", d["evaluation"]), ("finance", "compte", d["finance"]),
             ("paiement", "paiement", d["paiement"])]
    for section, schema, valeurs in blocs:
        for cle, v in valeurs.items():
            test, attendu = SCHEMA_VALEURS[schema][cle]
            try:
                ok, detail = test(v), ""
            except (ValueError, ArithmeticError) as e:     # `_paliers` dit lui-même ce qui ne va pas ; un entier
                ok, detail = False, f" ({e})"              # hors de la plage des flottants déborde (audit, N2-A)
            if not ok:
                raise ValueError(f"[{section}] {cle} = {_montre(v)} : attendu {attendu}{detail}")
    for section in ("evaluation", "finance"):
        c = d[section]
        if "taille" in c and "perte_max" in c and not c["perte_max"] < c["taille"]:
            raise ValueError(f"[{section}] perte_max = {_montre(c['perte_max'])} : doit rester sous taille = "
                             f"{_montre(c['taille'])}")
    p = d["paiement"]
    rmax = math.inf if p.get("retrait_max", SANS_PLAFOND) == SANS_PLAFOND else p["retrait_max"]
    if p.get("retrait_min", 0) > rmax:
        raise ValueError(f"[paiement] retrait_min = {_montre(p['retrait_min'])} : au-dessus de retrait_max = "
                         f"{_montre(rmax)}")
    for section in ("evaluation", "finance"):              # constat D-D de l'audit : la section et le champ
        c = d[section]
        for cle in ("paliers_source", "paliers_date") if "paliers" in c else ():
            if not _texte_plein(c.get(cle)):
                valeur = _montre(c[cle]) if cle in c else "absent"
                raise ValueError(f"[{section}] {cle} = {valeur} : attendu un texte non vide avec des paliers (page "
                                 "officielle et date)")
    if "duree_max" in d:                                   # constat D-A : `tentative` arrête une phase après
        dm, jm, cons = d["duree_max"], d.get("jours_min", 0), d.get("consistance")   # duree_max séances
        if jm > dm:
            raise ValueError(f"[racine] jours_min = {_montre(jm)} : au-dessus de duree_max = {_montre(dm)} (phase "
                             "impossible : "
                             "elle s'arrête après duree_max séances)")
        # En N ≤ duree_max séances, meilleur jour ≥ gain ÷ N : la règle « meilleur ≤ c × gain » exige c × N ≥ 1.
        # Calcul exact (Fraction) : ni arrondi ni débordement, pour une consistance infime (audit ciblé, N-2) comme
        # pour une duree_max immense (N2-B). Marge CONSISTANCE_BRUIT : le seul écart du flottant 1/n (1/49 × 49 =
        # 0,99999999999999992…), pas plus (N-1).
        if cons is not None and cons is not False and Fraction(cons) * dm < 1 - CONSISTANCE_BRUIT:
            raise ValueError(f"[racine] consistance = {_montre(cons)} : consistance × duree_max = "
                             f"{_montre(float(Fraction(cons) * dm))} < 1, "
                             f"évaluation impossible en duree_max = {_montre(dm)} séances (meilleur jour ≥ gain ÷ "
                             "séances)")
    if p.get("plancher_apres") == "verrou" and "dd_blocage" not in d["finance"]:
        raise ValueError("[paiement] plancher_apres = 'verrou' : exige [finance] dd_blocage (solde de verrouillage), "
                         "absent")
    if "contrats_max" in d:
        if "unites_max" not in d:
            raise ValueError(f"[racine] contrats_max = {_montre(d['contrats_max'])} : unites_max absent ; c'est le "
                             "seul plafond appliqué à la simulation (plafond_unites), contrats_max ne sert qu'à "
                             "l'affichage (décision O-1, lot 7b.3)")
        if d.get("marche") == "futures" and d["unites_max"] != MICROS_PAR_MINI * d["contrats_max"]:   # P-1 : pas CFD
            raise ValueError(f"[racine] unites_max = {_montre(d['unites_max'])} : incohérent avec contrats_max = "
                             f"{_montre(d['contrats_max'])} (attendu {_montre(MICROS_PAR_MINI * d['contrats_max'])} : "
                             f"1 mini = {MICROS_PAR_MINI} micros)")
    if d.get("marche") == "futures" and "unites_max" not in d:   # lot 7b.4 (O1-1) : jamais de plafond inventé
        raise ValueError("[racine] unites_max absent : une firme futures doit déclarer son plafond de taille en "
                         "micros, seul plafond appliqué à chaque trade (plafond_unites)")


def charge_firme(chemin) -> Firme:
    """Charge un fichier de règles, ou le refuse (ValueError : « <fichier> (firme '<id>') : configuration refusée :
    … ») avant toute simulation, dans ces cas et seulement ceux-là :
    - TOML mal formé, section [evaluation], [finance] ou [paiement] absente, clé inconnue (lot 7b.1) ;
    - `firme` absente, ou hors de FIRMES_CONNUES (lot 7b.3) : l'identité n'est jamais déduite du plan ni du nom ;
    - clé obligatoire absente : pour la firme lucid, toutes celles de `_CLES_LUCIDFLEX` (lot 7b.1) ; pour
      toute firme, celles qui n'ont pas de valeur par défaut dans les classes (id, firme, nom, plan, marche, prix,
      prix_mensuel, activation, cibles ; taille et perte_max de chaque compte) ;
    - valeur présente hors de `SCHEMA_VALEURS` (type, énumération, bornes ; lot 7b.2) ;
    - l'une de ces relations (lot 7b.2), et d'elles seules : perte_max ≥ taille ; retrait_min > retrait_max ;
      plancher_apres = "verrou" sans [finance] dd_blocage ; contrats_max sans unites_max ; pour les futures
      seulement, unites_max ≠ 10 × contrats_max (lot 7b.3) ; firme futures sans unites_max (lot 7b.4) ; paliers sans paliers_source ou paliers_date non vides ; avec duree_max, jours_min > duree_max
      ou consistance × duree_max < 1 − 10⁻¹⁵, calculé en valeur exacte du flottant lu (marge d'arrondi : une
      consistance à 10⁻¹⁵ près au plus, en relatif, sous 1/duree_max reste acceptée, même si l'évaluation y est
      impossible) ;
    - contrôle des classes (paliers, firme lucid, paliers au-delà de unites_max).
    Une erreur arithmétique imprévue pendant ces contrôles devient elle aussi ce refus, jamais une autre exception.
    Un entier trop long pour s'écrire en décimal (plus de 4 300 chiffres) y est affiché « <entier de N bits> ».
    Hors firme lucid, une clé ABSENTE (autre que firme) prend en silence la valeur par défaut de sa classe : c'est voulu (lot 7b.1).
    Ne garantit PAS : qu'une autre combinaison de valeurs soit cohérente ; qu'une valeur bien formée soit la bonne
    (perte_max = 20000 au lieu de 2000, consistance = false pour une firme qui en a une, `inconnus = []`
    déverrouille, `firme` d'une autre société écrite correctement) ; que `firme` et `plan` soient cohérents (aucun
    contrôle entre eux) ; la conformité aux règles officielles (seuls
    les paliers LucidFlex ont une source archivée, vérifiée par les tests du lot 7b) ; ni le contrôle d'un objet
    construit ou copié en Python sans passer par ce fichier (`dataclasses.replace`, `cycle.scenario`)."""
    nom = os.path.basename(str(chemin))
    ident = None
    try:
        with open(chemin, "rb") as f:
            d = tomllib.load(f)
        ident = d.get("id")
        for s in _SECTIONS:
            if not isinstance(d.get(s), dict):
                raise ValueError(f"section [{s}] absente")
        _cles_connues("racine", d, Firme)
        _cles_connues("evaluation", d["evaluation"], Compte)
        _cles_connues("finance", d["finance"], Compte)
        _cles_connues("paiement", d["paiement"], Paiement)
        if "firme" not in d:                               # lot 7b.3 (D-E) : jamais déduite du plan ni du nom
            raise ValueError("[racine] firme absente : identité canonique de la société obligatoire, parmi "
                             f"{' | '.join(FIRMES_CONNUES)} (le nom du plan ne la remplace jamais)")
        if d["firme"] == FIRME_LUCID:
            for s in ("racine",) + _SECTIONS:
                presentes = set(d) - set(_SECTIONS) if s == "racine" else set(d[s])
                manquantes = sorted(_CLES_LUCIDFLEX[s] - presentes)
                if manquantes:
                    raise ValueError(f"plan LucidFlex : clé obligatoire absente dans [{s}] : {', '.join(manquantes)}")
        _valide_valeurs(d)
        paiement = d.pop("paiement")
        if paiement.get("retrait_max") == SANS_PLAFOND:
            paiement["retrait_max"] = math.inf
        return Firme(evaluation=_compte(d.pop("evaluation")), finance=_compte(d.pop("finance")),
                     paiement=Paiement(**paiement), **d)
    except (ValueError, TypeError, ArithmeticError) as e:  # TOMLDecodeError est une ValueError ; ArithmeticError :
                                                           # tout débordement devient un refus nommant le fichier
        qui = f"firme {ident!r}" if isinstance(ident, str) and ident.strip() else "firme non identifiée"
        raise ValueError(f"{nom} ({qui}) : configuration refusée : {e}") from e


class FirmeInconnue(KeyError):
    """Identifiant de firme absent : refus explicite, jamais de firme par défaut."""


class _Firmes(dict):
    def __init__(self, simulables: dict, ecartees: dict):
        super().__init__(simulables)
        self.ecartees = ecartees

    def __missing__(self, cle):
        if cle in self.ecartees:
            raise FirmeInconnue(f"{cle} : firme écartée, règles non vérifiées ({', '.join(self.ecartees[cle])})")
        raise FirmeInconnue(f"firme inconnue : {cle!r} (connues : {', '.join(sorted(self))})")


def firmes(inclure_incompletes: bool = False) -> dict[str, Firme]:
    """Les firmes simulables. Une firme dont une règle reste inconnue (`inconnus`) est écartée, sauf demande
    explicite : on ne remplace jamais une règle non vérifiée par une supposition. Un identifiant absent lève
    `FirmeInconnue` (une `KeyError`), avec la raison. Chaque fichier passe par `charge_firme` ; deux fichiers au
    même identifiant sont refusés (lot 7b.2)."""
    tout, fichier_de = [], {}
    for p in sorted(glob.glob(os.path.join(RACINE, "firmes", "*.toml"))):
        f, nom = charge_firme(p), os.path.basename(p)
        if f.id in fichier_de:                             # lot 7b.2 : un fichier n'en remplace jamais un autre
            raise ValueError(f"{nom} (firme {f.id!r}) : configuration refusée : [racine] id = {f.id!r} : déjà "
                             f"utilisé par {fichier_de[f.id]}")
        fichier_de[f.id] = nom
        tout.append(f)
    return _Firmes({f.id: f for f in tout if inclure_incompletes or not f.inconnus},
                   {f.id: f.inconnus for f in tout if f.inconnus and not inclure_incompletes})


class Etat:
    """Un compte en cours. `trade` renvoie False dès qu'une règle est enfreinte."""

    def __init__(self, c: Compte):
        self.c = c
        self.solde = c.taille
        self.haut = c.taille                     # plus haut suivi par le plancher (clôture ou flottant)
        self.plancher = c.taille - c.perte_max
        self.debut_jour = c.taille
        self.mort, self.raison = False, ""
        self.sommet, self.repli_max = c.taille, 0.0   # mesure seule (lot 9.6-A) : aucune règle ne les lit
        self.coupe_jour = False                  # la firme a coupé la journée (perte du jour non éliminatoire)
        self.palier = None                       # plafond du palier de la séance ouverte (scaling plan) ; None = aucun
        self.seance_ouverte = False              # vraie de `nouvelle_journee` à `fin_journee`

    @property
    def blocage(self):
        return math.inf if self.c.dd_blocage is None else self.c.taille + self.c.dd_blocage

    def nouvelle_journee(self):
        """Ouvre la séance. Le palier se fixe ICI, avant tout trade, sur le solde de clôture précédent, retraits
        déduits, et ne bouge plus de la séance. Page officielle : « updates at the end of each session » ; « payouts
        reduce your simulated balance, your scaling tier may adjust downward ». Hypothèses prudentes : effet dès la
        séance suivante, y compris après un retrait (docs/LOT7B-LUCIDFLEX.md)."""
        self.debut_jour = self.solde
        self.coupe_jour = False
        if self.c.paliers is not None:
            if self.seance_ouverte:              # ouverture sans clôture (constat D-2) : séance mal ouverte,
                self.palier = None               # aucun contrat jusqu'à une clôture puis une vraie ouverture
            else:
                self.palier = palier_unites(self.c.paliers, self.solde - self.c.taille)
        self.seance_ouverte = True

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
        self.repli_max = max(self.repli_max, self.sommet - min(bas, self.solde + gain))
        self.sommet = max(self.sommet, self.solde + gain)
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
        """Clôt la séance : le palier de cette séance n'a plus cours. Sans nouvelle ouverture, aucun contrat."""
        if self.c.dd == "fin_de_jour" and self.solde > self.haut:
            self.haut = self.solde
            self.plancher = max(self.plancher, min(self.haut - self.c.perte_max, self.blocage))
        self.seance_ouverte = False
        if self.c.paliers is not None:
            self.palier = None


def plafond_unites(f: Firme, e: Etat) -> int | None:
    """LE plafond de taille d'un trade, en plus petites unités (appelé par `Taille.unites`, qui décide de chaque
    trade) : le maximum de la firme et, si le compte a des paliers, celui de la séance. None = aucun plafond.
    Refus sûrs (0 contrat) : séance non ouverte, palier inconnu ou invalide, et compte de la firme lucid autre que
    son évaluation mais sans paliers (jamais de repli sur le maximum).
    Refus explicite (ValueError, lot 7b.4, O1-1) : toute firme qui n'est pas un CFD sans unites_max entier ≥ 1,
    même construite ou modifiée en Python après le chargement ; aucun trade, simulé ou réel, ne reçoit de taille.
    Seul un CFD peut n'avoir aucun plafond (FTMO n'en publie pas)."""
    if f.marche != "cfd" and not (_entier(f.unites_max) and f.unites_max >= 1):
        raise ValueError(f"{f.id} : firme futures sans plafond de taille valide (marche = {_montre(f.marche)}, "
                         f"unites_max = {_montre(f.unites_max)}) : aucun trade (lot 7b.4)")
    plafonds = [] if f.unites_max is None else [f.unites_max]
    if e.c.paliers is not None:
        p = e.palier
        plafonds.append(p if e.seance_ouverte and _entier(p) and p >= 0 else 0)
    elif f.firme == FIRME_LUCID and e.c is not f.evaluation:
        plafonds.append(0)
    return min(plafonds) if plafonds else None
