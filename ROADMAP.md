# ROADMAP — laboratoire Prop Desk

Chaque tâche a ses dépendances et un critère de sortie mesurable. ✅ = fait, ⏳ = en cours, ⛔ = bloqué (raison).

| # | Tâche | Dépend de | Sortie | État |
|---|---|---|---|---|
| T0 | Audit du dépôt, point de sauvegarde | — | tests verts, branche `labo` | ✅ 2026-12-02 |
| T1 | Laboratoire : prereg, garde, registre, portes, stats | T0 | tests test_labo / test_stats verts | ✅ |
| T2 | D1 : réplication des 2 candidats NQ (proxies gratuits 2010-2019) | T1 | verdict des portes inscrit | ✅ non répliqués |
| T3 | Configuration Lucid (inconnus verrouillés), `paiements_max`, plancher verrouillé après retrait | — | le simulateur refuse une firme incomplète (test) | ✅ verrouillée (3 inconnus) |
| T3b | Étalonnage du juge (C0, C1) | T1 | faux positifs ≤ 8 % sur un vrai zéro | ✅ 3 % |
| T3c | O1 : ORB sur RTY, YM, ZN, 6E, pré-enregistré avant les données | T3b | porte E2 | ⛔ données futures (Gabin) |
| T4 | D2 : périodicité intrajournalière (Heston, Korajczyk, Sadka 2010) — pré-enregistrement + calcul de puissance | T1 | prereg figé | à faire |
| T5 | D2 exécuté sur proxies 2010-2014 (exploration) puis 2015-2019 (construction) | T4 | porte E2 | à faire |
| T6 | Dérive de nuit hors NQ (trading de nuit autorisé chez Lucid, à plat à 16:45) | T1, coûts Lucid | prereg + E2 | à faire |
| T7 | Volatilité conditionnelle pour la mise (levier prop, pas un avantage) | T3 | espérance du cycle Lucid au bootstrap par blocs vs mise fixe | à faire |
| T8 | Données futures (RTY, YM, ZN + 6E, GC, CL, ES, NQ) | accord + achat | contrôle E0 passé | ⛔ compte Databento / achat (Gabin) |
| T9 | Validation (2020-2023) des familles passées en E2, sur futures non vus | T5-T8 | porte E3 | ⛔ T8 |
| T10 | Simulation du cycle Lucid complet (bootstrap par blocs de jours) | T3, T9 | médiane, P10, ruine, retraits | à faire |
| T11 | Test final 2024-2026 | T9, autorisation écrite de Gabin | porte E4 | ⛔ autorisation |
| T12 | Forward en démo : exécution, coûts, écarts au rejeu | T11 | coût réalisé ≤ P75 du modèle, ≥ 95 % des trades identiques | à faire |
| T13 | Exécution automatisée (pont vers Lucid/Tradovate) | T12 + accord | — | ⛔ accord |

Rejeté définitivement (voir DECISIONS.md) : recherche massive de règles, programmation génétique, RL,
ML directement sur les prix, avance d'un marché sur l'autre à la minute, annonces macro comme stratégie,
carnet d'ordres à la seconde, retour après excès sur indices actions (6 rejets sur NQ).
