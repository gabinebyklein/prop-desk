"""Le cycle prop firm complet (niveau 3), sur des trajectoires fabriquées par blocs de vraies journées :
achat d'une évaluation → réussite ou échec → compte financé → retraits → perte du compte → tentative suivante,
dans la limite d'un budget de N évaluations.

Règles inconnues (champ `inconnus` d'une firme) : jamais supposées. On les traite en SCÉNARIOS explicites :
  rupture = "seance"  : la perte maximale se déclenche sur le flottant (moteur desk/regles.py tel quel) ;
  rupture = "cloture" : seulement sur le résultat à la clôture du trade (pire moment ramené au résultat final).
Le prix inconnu n'est pas inventé : on donne les retraits par évaluation achetée, donc le PRIX D'ÉQUILIBRE
au-delà duquel le contrat perd de l'argent en moyenne.
"""
from __future__ import annotations

import dataclasses

import numpy as np

from . import challenge as C
from . import stats as T
from .regles import Firme
from .taille import Taille


def scenario(f: Firme, rupture: str) -> Firme:
    """Copie de la firme avec ses inconnus levés PAR SCÉNARIO (le scénario est inscrit dans le résultat)."""
    if rupture not in ("seance", "cloture"):
        raise ValueError("rupture = seance | cloture")
    return dataclasses.replace(f, inconnus=[])


def _jours_scenario(jours, rupture):
    if rupture == "seance":
        return jours
    out = []
    for j in jours:
        j = j.copy()
        if len(j):
            j[:, 1] = np.minimum(j[:, 0], 0.0)      # pire moment = résultat final s'il est négatif
            j[:, 3] = 0.0                            # pas de rechute intrajournalière comptée
        out.append(j)
    return out


def cycle(jours, f: Firme, t: Taille, rupture="seance", budget=10, n_chemins=1000, longueur=1500,
          horizon=63, graine=2026) -> dict:
    """`jours` : une entrée par séance historique (format challenge.jours_de). Renvoie, pour un trader qui
    achète jusqu'à `budget` évaluations : réussite par évaluation, part des chemins avec au moins un retrait,
    retraits totaux (moyenne, médiane, P10, P90), évaluations utilisées, prix d'équilibre par évaluation."""
    g = scenario(f, rupture)
    J = _jours_scenario(jours, rupture)
    rng = np.random.default_rng(graine)
    n = len(J)
    I = T._matrice_indices(n, T.longueur_bloc(n) * 3, n_chemins, rng)[:, :min(longueur, n)]
    retraits, achats, reussites, avec_retrait, limites = [], [], [], 0, 0
    for c in range(n_chemins):
        chemin = [J[i] for i in I[c]]
        k, payes, nb, ok = 0, 0.0, 0, 0
        while nb < budget and k < len(chemin) - 5:
            r = C.tentative(chemin, k, g, t, horizon)
            if r["statut"] == "inachevee" and not C.limite_technique(r):
                break                                       # fin du chemin
            nb += 1                                         # 7b.3.1 : une limite technique est une évaluation
            limites += C.limite_technique(r)                # achetée, non réussie, et le cycle continue
            payes += r.get("paye", 0.0)
            ok += r["statut"] == "reussie"
            k += r["seances"] + (horizon if r["statut"] == "reussie" else 0)
        retraits.append(payes)
        achats.append(nb)
        reussites.append(ok / nb if nb else np.nan)
        avec_retrait += payes > 0
    R, A = np.array(retraits), np.array(achats)
    par_eval = float(R.sum() / max(A.sum(), 1))
    return dict(scenario=dict(rupture=rupture), budget=budget, chemins=n_chemins,
                reussite_par_evaluation=round(float(np.nanmean(reussites)), 3),
                part_chemins_avec_retrait=round(avec_retrait / n_chemins, 3),
                retraits_totaux=dict(moyenne=round(float(R.mean())), mediane=round(float(np.median(R))),
                                     p10=round(float(np.percentile(R, 10))), p90=round(float(np.percentile(R, 90)))),
                evaluations_utilisees_moy=round(float(A.mean()), 2), limite_technique=limites,
                prix_equilibre_par_evaluation=round(par_eval),
                lecture="le contrat rapporte en moyenne si le prix d'une évaluation est SOUS le prix d'équilibre ; "
                        "la médiane et le P10 disent ce que vit un trader typique")
