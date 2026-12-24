[English version](README.md)

# Prop Desk

**Un laboratoire qui teste des stratégies de trading et refuse celles qui ne tiennent pas.**

> **Résultat à ce jour : aucune stratégie rentable démontrée.** 18 stratégies publiques, puis 38 variantes en laboratoire : aucune n'est validée une fois les frais comptés.

Projet personnel de Gabin Eby Klein, étudiant en première année de gestion à l'iaelyon. Commencé en novembre 2026.

Page du projet : https://prop-desk-drab.vercel.app

## Le problème

Quand on essaie assez de réglages, on finit toujours par trouver une belle courbe. Elle ne prouve rien. Prop Desk sépare deux questions que l'on confond souvent :

1. **Cette stratégie a-t-elle un avantage réel ?** Le laboratoire répond, avec des règles écrites avant le test.
2. **Que donnerait-elle face aux règles d'une prop firm ?** Le simulateur répond. Une prop firm vend une évaluation : atteindre un gain sans dépasser une perte maximale.

## Comment ça marche

```mermaid
flowchart LR
  A[Règle écrite et figée] --> B[Contrôle des données et des périodes]
  B --> C[Backtest, frais compris]
  C --> D[Tests statistiques]
  D --> E{Verdict par le code}
  E --> F[Registre des essais, échecs compris]
  G[Trajectoires inventées] --> H[Simulateur de challenges]
  R[Règles officielles datées] --> H
  H --> I[Chances, pertes, coûts]
```

| Partie | Rôle | Code |
|---|---|---|
| Laboratoire | fige la règle, protège les périodes, compte chaque essai | `desk/labo.py` |
| Statistiques | sépare un effet réel de la chance | `desk/stats.py` |
| Portes | rend le verdict ; un verdict écrit à la main est refusé | `desk/portes.py` |
| Règles des firmes | perte maximale, régularité, retraits, contrats | `desk/regles.py`, `firmes/` |
| Simulateur | rejoue des milliers de tentatives | `desk/challenge.py`, `desk/trajectoires.py` |

## Essayer la démonstration

Python 3.11 ou plus. Aucune donnée de marché à télécharger.

```bash
git clone https://github.com/gabinebyklein/prop-desk.git && cd prop-desk
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m desk.demo_challenge
```

Une à deux minutes plus tard, `demo/challenge/` contient un rapport, un graphique et les résultats bruts. La même graine redonne les mêmes fichiers.

![Trajectoires inventées d'un compte](demo/challenge/trajectoires.svg)

**Ces trajectoires sont inventées.** Ce ne sont ni des prix réels ni des performances.

## Résultats

**Recherche, sur données réelles 2010-2019**

| Étape | Résultat |
|---|---|
| 18 stratégies publiques (Nasdaq), avec une première version plus simple du protocole | 18 rejetées |
| 38 variantes au laboratoire (Nasdaq, S&P 500, or, euro-dollar) | 7 montrent un effet avant frais, 0 validée |

Ces 7 variantes viennent de deux effets seulement : une hausse de nuit sur les indices américains et une tendance de fin de séance les jours agités. Les frais les effacent.

**Simulation, sur trajectoires inventées** (compte LucidFlex 50K, 0,5 % de risque par trade, 10 000 tentatives par cas)

| | Sans avantage | Sharpe de 1 |
|---|---|---|
| Réussit l'évaluation | 16 % | 39 % |
| Obtient au moins un retrait | 7 % | 26 % |

Une personne sans avantage réussit au moins une fois en dix essais indépendants dans 83 % des cas. **Réussir une évaluation prouve donc très peu.**

## Qui fait quoi

- **Moi** : les objectifs, les règles du projet, les expériences permises et les décisions.
- **Des agents d'IA (Claude)** : l'essentiel du code et des tests, et la relecture. Un agent distinct de l'auteur relit les lots importants. Ce n'est pas un audit indépendant.
- **Le code** : le verdict.

## Ce qui est public, ce qui ne l'est pas

Le moteur de test, le juge, le simulateur, les essais rejetés et une partie des tests automatiques sont publics. Les idées en cours, les réglages sensibles et le registre complet sont privés. Le code le plus récent du laboratoire, avec environ 2 750 tests automatiques, reste sur une branche de travail privée.

## Limites

- **Essais antérieurs.** Une recherche automatique séparée avait déjà essayé plus de 1,6 million de règles sur le Nasdaq de 2020 à 2026. Ses deux seules candidates, rejouées ici, ne se sont pas répliquées. Ces règles ne sont pas dans les 38 variantes, et ces années ne sont donc plus neuves pour le Nasdaq.
- **Peu de puissance.** Avec les règles du projet, il faudrait environ 23 ans de résultats, dans le cas le plus favorable, pour avoir 80 % de chances de confirmer un Sharpe de 1.
- Données gratuites (indices, or, devises), pas de vrais contrats à terme. Les frais sont estimés, pas mesurés.
- Le simulateur est simple : volatilité constante, frais fixes, un trade par jour en général. Le prix officiel de l'évaluation et le moment exact où la perte maximale se déclenche restent à confirmer.
- Une mesure plus ancienne, sur données historiques, donnait 1 à 12 % de réussite sans avantage, contre 10 à 20 % ici selon le risque. L'écart n'est pas expliqué. L'ancienne phrase disant que LucidFlex n'a aucune « valeur de loterie » est donc retirée.
- Le registre rend visibles les changements une fois enregistrés dans git. Avant, une ligne peut encore être modifiée.
- Aucun argent réel n'a été engagé. Rien ici n'est un conseil d'investissement. Projet sans lien avec les firmes citées.

Pour aller plus loin : [étude de cas](ETUDE-DE-CAS.md) · [expériences](EXPERIMENTS.md) · [décisions](DECISIONS.md)

Conçu avec Claude (Claude Code). Tous droits réservés, lecture libre : voir [LICENSE](LICENSE).
