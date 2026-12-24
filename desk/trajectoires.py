"""Trajectoires ENTIÈREMENT INVENTÉES pour le simulateur de challenges (lot 9.6-A). Aucun prix de marché, aucun accès
au laboratoire, aucun alpha : ce module ne dit jamais si une stratégie marche, seulement ce que donnent des hypothèses.

Il fabrique des séances au format de desk/challenge.py ([R, pire, meilleur, rechute, risque en points]) et laisse
`challenge.tentative` appliquer les règles : il n'y a pas de second simulateur.

Un trade inventé : un prix au hasard, avec dérive, entre un stop à -1 R et une cible à +`cible` R. Le pire moment d'un
trade gagnant et le meilleur d'un trade perdant suivent la loi exacte de ce modèle : une règle vérifiée EN SÉANCE voit
donc un chemin en séance, pas seulement un résultat de clôture. Pas de sortie à l'heure ; un trade à la fois.
"""
from __future__ import annotations

import dataclasses
import hashlib
import math
from collections import Counter
from dataclasses import dataclass

import numpy as np

from . import challenge as C
from . import cycle as Y
from .regles import Firme
from .taille import Taille

SEANCES_AN = 252


@dataclass(frozen=True)
class Scenario:
    """Hypothèses d'une stratégie inventée. `net` : gain moyen par trade APRÈS frais, en R (R = risque du trade)."""
    nom: str
    net: float
    cible: float = 2.0                  # gain d'un trade gagnant, en R (0,5 = petits gains fréquents ; 5 = rares et gros)
    trades_jour: int = 1
    stop_points: float = 20.0           # stop inventé ; MNQ : 2 $ par point
    cout_points: float = 1.0            # 1 $ de commission aller-retour (0,5 pt) + 2 ticks de glissement (0,5 pt)
    ecart_regime: float = 0.0           # bonnes et mauvaises périodes : net ± écart (séries de pertes, dépendance)
    persistance: float = 0.0            # chance de rester dans la même période d'une séance à l'autre (0,5 = hasard)
    rupture: int | None = None          # séance à partir de laquelle la performance change
    net_apres: float = 0.0              # net après la rupture
    saut_p: float = 0.0                 # part des trades perdants qui dépassent le stop
    saut_R: float = 0.0                 # perte supplémentaire de ces trades, en R

    def __post_init__(self):
        if min(self.cible, self.stop_points) <= 0 or min(self.cout_points, self.saut_R, self.ecart_regime) < 0:
            raise ValueError(f"{self.nom} : cible et stop > 0, coût, saut et écart ≥ 0")
        if type(self.trades_jour) is not int or self.trades_jour < 1:
            raise ValueError(f"{self.nom} : trades_jour entier ≥ 1")
        if not (0 <= self.persistance <= 1 and 0 <= self.saut_p <= 1):
            raise ValueError(f"{self.nom} : persistance et saut_p entre 0 et 1")
        for n in self.nets():
            if not 0 < self.p_gagnant(n) < 1:
                raise ValueError(f"{self.nom} : net {n:+.3f} R impossible avec cette cible et ces frais")

    @property
    def cout(self) -> float:
        return self.cout_points / self.stop_points

    @property
    def perte(self) -> float:
        """Perte moyenne d'un trade perdant avant frais, en R."""
        return 1.0 + self.saut_p * self.saut_R

    def nets(self) -> list[float]:
        base = [self.net] + ([] if self.rupture is None else [self.net_apres])
        return [n + s for n in base for s in ((-self.ecart_regime, self.ecart_regime) if self.ecart_regime else (0.0,))]

    def p_gagnant(self, net: float) -> float:
        return (net + self.cout + self.perte) / (self.cible + self.perte)

    def ecart_type(self) -> float:
        """Écart-type d'un trade au net moyen, sans les périodes ni la rupture."""
        p = self.p_gagnant(self.net)
        carre = p * self.cible**2 + (1 - p) * (1 + 2 * self.saut_p * self.saut_R + self.saut_p * self.saut_R**2)
        return math.sqrt(carre - (self.net + self.cout)**2)

    def sharpe(self) -> float:
        """Sharpe annuel net du modèle, trades supposés indépendants, avant toute règle de la firme."""
        return self.net / self.ecart_type() * math.sqrt(SEANCES_AN * self.trades_jour)


def pour_sharpe(nom: str, sharpe: float, **k) -> Scenario:
    """Scénario dont le net par trade donne ce Sharpe annuel net."""
    s = Scenario(nom, 0.0, **k)
    for _ in range(60):
        s = dataclasses.replace(s, net=sharpe * s.ecart_type() / math.sqrt(SEANCES_AN * s.trades_jour))
    return s


def _atteint(lam: float, haut, bas):
    """Chance d'atteindre +haut avant -bas, pour un prix au hasard de dérive `lam` (0 : bas / (haut + bas))."""
    if abs(lam) < 1e-9:
        return bas / (haut + bas)
    return np.expm1(-lam * bas) / np.expm1(-lam * (haut + bas))


def _derive(p: float, cible: float) -> float:
    """Dérive qui donne la chance p d'atteindre la cible avant le stop (dichotomie)."""
    a, b = -60.0, 60.0
    for _ in range(100):
        m = (a + b) / 2
        a, b = (m, b) if _atteint(m, cible, 1.0) < p else (a, m)
    return (a + b) / 2


def _lois(p: float, cible: float, n=801):
    """Tables de tirage : pire moment d'un gagnant (0 à 1 R) et meilleur moment d'un perdant (0 à cible)."""
    lam = _derive(p, cible)
    x, y = np.linspace(0, 1, n), np.linspace(0, cible, n)
    g = _atteint(lam, cible, np.maximum(x, 1e-12)) / p
    m = (1 - _atteint(lam, np.maximum(y, 1e-12), 1.0)) / (1 - p)
    return (np.clip(g, 0, 1), x), (np.clip(m, 0, 1), y)


def chemin(s: Scenario, seances: int, rng) -> list[np.ndarray]:
    """Une histoire inventée de `seances` séances, au format de `challenge.jours_de`."""
    net = np.full(seances, s.net)
    if s.rupture is not None:
        net[s.rupture:] = s.net_apres
    if s.ecart_regime:
        change = rng.random(seances) >= s.persistance
        change[0] = rng.random() < 0.5                      # première période tirée à pile ou face
        net = net + s.ecart_regime * np.where(np.cumsum(change) % 2 == 0, 1.0, -1.0)
    k = s.trades_jour
    net = np.repeat(net, k)
    p = (net + s.cout + s.perte) / (s.cible + s.perte)
    gagne = rng.random(seances * k) < p
    u, saut = rng.random(seances * k), (rng.random(seances * k) < s.saut_p) * s.saut_R
    pire, mieux = np.empty(seances * k), np.empty(seances * k)
    for v in np.unique(p):
        (fg, x), (fm, y) = _tables(float(v), s.cible)
        i = p == v
        pire[i], mieux[i] = np.interp(u[i], fg, x), np.interp(u[i], fm, y)
    R = np.where(gagne, s.cible, -1.0 - saut) - s.cout
    mae = np.where(gagne, -pire - s.cout / 2, R)            # frais d'entrée déjà payés au pire moment
    mfe = np.where(gagne, s.cible, mieux)
    dd = np.where(gagne, 0.0, mieux + 1.0 + saut)
    m = np.column_stack([R, mae, mfe, dd, np.full(seances * k, s.stop_points)])
    return list(m.reshape(seances, k, 5))


_CACHE: dict = {}


def _tables(p, cible):
    if (p, cible) not in _CACHE:
        _CACHE[p, cible] = _lois(p, cible)
    return _CACHE[p, cible]


def graine_de(*cle) -> int:
    """Graine stable tirée du contenu du cas : l'ordre et le nombre de processus ne changent aucun résultat."""
    return int(hashlib.sha256("|".join(map(str, cle)).encode()).hexdigest()[:15], 16)


def intervalle(k: int, n: int, z=1.959964) -> tuple[float, float]:
    """Intervalle de Wilson à 95 % d'une proportion : erreur de simulation seulement, pas l'erreur des hypothèses."""
    if n == 0:
        return (0.0, 1.0)
    p, d = k / n, 1 + z * z / n
    c, e = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - e), min(1.0, c + e))


def tentatives(s: Scenario, f: Firme, t: Taille, n=2000, rupture="seance", horizon=63, graine=960) -> list[dict]:
    """`n` tentatives indépendantes, chacune sur sa propre histoire inventée, jugées par `challenge.tentative`.
    Les règles inconnues de la firme restent des scénarios explicites (`cycle.scenario`)."""
    g = Y.scenario(f, rupture)
    longueur = C.MAX_SEANCES * len(f.cibles) + horizon + 1
    # la graine ignore `rupture` : les deux scénarios jugent les MÊMES histoires
    rng = np.random.default_rng(graine_de(graine, s, f.id, t, "seance", horizon))
    out = []
    for _ in range(n):
        trace: list = []
        r = C.tentative(Y._jours_scenario(chemin(s, longueur, rng), rupture), 0, g, t, horizon, trace=trace)
        out.append(dict(r, repli=trace[-1][2]))             # pire baisse pendant l'évaluation, latent compris
    return out


def bilan(res: list[dict]) -> dict:
    """Résumé d'une liste de tentatives. Une tentative arrêtée à la limite technique compte comme non réussie."""
    n = len(res)
    ok = [r for r in res if r["statut"] == "reussie"]
    rates = [r for r in res if r["statut"] == "ratee"]
    payes = np.array([r.get("paye", 0.0) for r in res])
    med = lambda v: float(np.median(v)) if len(v) else None
    return dict(n=n, reussite=len(ok) / n, reussite_ic=intervalle(len(ok), n), echec=len(rates) / n,
                inachevee=sum(map(C.limite_technique, res)) / n,
                raisons={k: v / n for k, v in Counter(r["raison"] for r in rates).most_common()},
                retrait=float((payes > 0).mean()), retrait_ic=intervalle(int((payes > 0).sum()), n),
                paye_moyen=float(payes.mean()), paye_erreur=float(payes.std(ddof=1) / math.sqrt(n)) if n > 1 else None,
                paye_si_retrait=float(payes[payes > 0].mean()) if (payes > 0).any() else 0.0,
                seances_reussite=med([r["seances"] for r in ok]), seances_echec=med([r["seances"] for r in rates]),
                repli_median=med([r["repli"] for r in res]))


def apres_reussite(part: float, avec: float, sans: float) -> float:
    """Part de vraies stratégies parmi celles qui réussissent, si `part` d'entre elles sont vraies au départ."""
    return part * avec / (part * avec + (1 - part) * sans)


def economie(res: list[dict], prix: float, essais: int, tirages=20000, graine=961) -> dict:
    """Une personne achète des évaluations au prix `prix`, s'arrête à la première réussite, `essais` au plus. Compte
    financé compris. Tentatives supposées indépendantes, même prix à chaque fois, avant impôts et frais de retrait."""
    if prix < 0 or type(essais) is not int or essais < 1:
        raise ValueError("prix ≥ 0 et essais entier ≥ 1")
    ok = np.array([r["statut"] == "reussie" for r in res])
    paye = np.array([r.get("paye", 0.0) for r in res])
    p = float(ok.mean())
    i = np.random.default_rng(graine_de(graine, essais)).integers(0, len(res), (tirages, essais))
    gagne = ok[i]
    reussi = gagne.any(1)
    achats = np.where(reussi, gagne.argmax(1) + 1, essais)
    recu = np.where(reussi, paye[i][np.arange(tirages), achats - 1], 0.0)
    net = recu - prix * achats
    return dict(prix=prix, essais=essais, au_moins_une_reussite=1 - (1 - p)**essais,
                au_moins_un_retrait=float((recu > 0).mean()), achats_moyens=float(achats.mean()),
                depense_moyenne=float(prix * achats.mean()), depense_max=prix * essais,
                cout_par_reussite=prix / p if p else None, recu_moyen=float(recu.mean()), net_moyen=float(net.mean()),
                net_median=float(np.median(net)), net_p05=float(np.quantile(net, .05)),
                net_p95=float(np.quantile(net, .95)), finit_en_gain=float((net > 0).mean()),
                prix_equilibre=float(paye.mean()))
