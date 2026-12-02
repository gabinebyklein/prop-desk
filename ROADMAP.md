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
| T4 | D2 : périodicité intrajournalière (Heston, Korajczyk, Sadka 2010) — pré-enregistrement + calcul de puissance | T1 | prereg figé | ✅ |
| T5 | D2 exécuté sur proxies 2010-2014 (exploration) puis 2015-2019 (construction) | T4 | porte E2 | ✅ rejetée |
| T5b | Moteur d'expérience générique (cœur) : familles en plugins, juge à 3 niveaux | T1 | tests de bout en bout | ✅ |
| T6 | Dérive de nuit (D3, moteur) | T5b | niveaux 1 et 2 | ✅ phénomène oui, stratégie non |
| T6b | Séance autonome encadrée du dimanche | T5b | doublons et sauvetages refusés (tests) | ✅ |
| T6c | Catalogue élargi : retour (D4), momentum (D5), orb ; archives par le code | T5b | niveaux 1 et 2 | ✅ D4 rejetée ; D5 phénomène oui, stratégie non |
| T6d | Mesurer les vrais frais (cotations bbo-1m) puis rejuger TOUT avec un modèle de coûts figé d'avance | critère B (DECISIONS) + accord | rejugement compté | ⛔ accord + devis |
| V1 | Filtre de viabilité économique dans le moteur (coût physique minimal par contrat, rejet précoce) | T5b | conversions testées à la main ; rejet précoce testé | ✅ |
| V2 | Préfiltre d'amplitude AVANT le moteur : sur l'exploration (descriptif), l'effet brut minimal requis par les coûts vs le plus grand effet plausible | V1 | une hypothèse au seuil irréaliste n'est jamais lancée (test) | ✅ (rétro-test : D5 écartée, D4 sous-puissante) |
| RD1 | Research Director — base de connaissances automatique (labo/connaissances.json + .md) : statut famille × marché, effets, plafonds de coût, questions ouvertes déduites par règles | V1 | régénérée après chaque expérience (test) | ✅ |
| RD1b | Journal des décisions + indicateurs de qualité + modes (supervisé / autonome encadré / audit) ; préfiltre branché devant le moteur | RD1, V2 | refus et modes testés | ✅ |
| RDT | Test d'autonomie de 4 semaines (protocole : docs/RESEARCH-DIRECTOR.md §4) | RD2-RD5 + autorisation | évaluation sur la qualité des décisions | protocole prêt, NON lancé |
| RD2 | Bibliothèque d'hypothèses (labo/bibliotheque/) : 20 sources vérifiées par API, 13 fiches standard, doublons, puissance, priorités, index, rapport | RD1 | contrôles testés | ✅ |
| RD2b | Famille cycle_fomc (HYP-002) : audit de l'article, module, 16 tests dont fuite de calendrier, V2 | RD2 | V2 rendu | ✅ V2 « à lancer » ; D6 jamais lancée, abandonnée (voir RD2d) |
| RD2d | Extension internationale de D6 (DAX, FTSE, Nikkei) : E0, protocole t+1, corrélations, puissance avant/après, V2 étendue | RD2b | rapport docs/D6-INTERNATIONAL.md | ✅ gain modeste (39 → 58 % au mieux) ; ⛔ D6 abandonnée définitivement par Gabin (2 déc) |
| V2b | V2 : remplacer le √K des marchés liés par le K effectif mesuré (ES+NQ : 1,04, pas 1,41) ; correction d'estimateur, pas de seuil | RD2d | rétro-test sur les préfiltres existants | à faire (accord de Gabin) |
| RD2c | Familles jours_annonces (HYP-003), tournant_mois (HYP-004) | RD2b | V2 rendu | à faire |
| RD3 | Évaluation déterministe avant moteur : distinction (archives, voisins), viabilité (V2), puissance, compatibilité Lucid, budget d'essais | RD1, RD2, V2 | classement reproductible (test) | à faire |
| RD4 | Séance autonome branchée sur RD3 : l'IA choisit dans le classement ou ajoute une hypothèse « à coder » (jamais exécutée sans famille testée) | RD3 | refus testés | à faire |
| RD5 | Budget global de tests multiples (plafond d'essais par trimestre, DSR à jour) | RD3 | compteur testé | à faire |
| M1 | Mesure des coûts en démo (architecture seulement) : collecteur de cotations, journal prix voulu / prix exécuté, analyse mini / micro par heure | compte Lucid démo (Gabin) | aucune création de compte, aucun ordre | à faire |
| T7 | Volatilité conditionnelle pour la mise (levier prop, pas un avantage) | T3 | espérance du cycle Lucid au bootstrap par blocs vs mise fixe | à faire |
| T8 | Données futures (RTY, YM, ZN + 6E, GC, CL, ES, NQ) | accord + achat | contrôle E0 passé | ⛔ compte Databento / achat (Gabin) |
| T9 | Validation (2020-2023) des familles passées en E2, sur futures non vus | T5-T8 | porte E3 | ⛔ T8 |
| T10 | Simulation du cycle Lucid complet (bootstrap par blocs de jours) | T3 | médiane, P10, retraits, prix d'équilibre | ✅ (L1 : référence sans avantage) |
| T11 | Test final 2024-2026 | T9, autorisation écrite de Gabin | porte E4 | ⛔ autorisation |
| T12 | Forward en démo : exécution, coûts, écarts au rejeu | T11 | coût réalisé ≤ P75 du modèle, ≥ 95 % des trades identiques | à faire |
| T13 | Exécution automatisée (pont vers Lucid/Tradovate) | T12 + accord | — | ⛔ accord |

Rejeté définitivement (voir DECISIONS.md) : recherche massive de règles, programmation génétique, RL,
ML directement sur les prix, avance d'un marché sur l'autre à la minute, annonces macro comme stratégie,
carnet d'ordres à la seconde, retour après excès sur indices actions (6 rejets sur NQ).
