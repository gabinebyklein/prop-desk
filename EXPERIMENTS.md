# EXPERIMENTS — tout ce qui a été testé, y compris les échecs

## Avant le laboratoire (sources : registre/idees.jsonl, ~/bot-trading/quant/JOURNAL.md et HYPOTHESES.md)
| Quoi | Données | Résultat |
|---|---|---|
| Prop Desk I001-I018 (orb, momentum, gap, donchian, retour ×6, stdv ×3) | NQ 2010-2019 | 18/18 rejetées à la construction |
| quant : découverte, 1 603 560 règles | NQ 2020-2026 | 12 survivantes = niveau du hasard (placebos 9, 2, 7) ; coffre −25,8 R |
| quant : RR élevé, 1 885 464 règles | NQ 2020-2026 | 19 survivantes = hasard ; coffre non significatif |
| quant : H1-H20 (mécanismes écrits avant) | NQ, QQQ, SPY… | 20/20 rejetées |
| Méthode Dutchy (étude privée) | NQ 2020-2026 | +53,6 R en exploration, −17,6 R sur la réserve |
| Pile ou face aux règles FTMO (audit) | NQ 2020-2026 | ~25 % de réussite sur 50 tirages ; loterie (médiane négative sur 10 tentatives) |

## Laboratoire
| Id | Date | Hypothèse | Données | Verdict (desk/portes.py) |
|---|---|---|---|---|
| D1 | 2026-12-02 | ORB jours calmes, règle figée | NQ, ES, GC, 6E 2010-2019 | **non répliquée** : −0,001 R/date, IC [−0,16 ; +0,17], p RW 0,76 |
| D1 | 2026-12-02 | Cassure 10:00, règle figée | idem | **non répliquée** : −0,061 R/date, IC [−0,108 ; −0,013], p RW 0,995 |

Détail : labo/resultats/D1.json ; registre : labo/registre.jsonl (lignes 1-3).
