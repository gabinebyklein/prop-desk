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
| C0 | 2026-12-02 | Étalonnage du juge : stratégies à sens aléatoire (stop 1 R, cible 2 R) | synthétique + NQ 2010-2019 | **juge déclaré « non calibré »** : synthétique nul 0 % de familles retenues (naïf 4 %), témoin +0,10 R détecté 65 % ; réel sans coût **22 %** (naïf 78 %) ; réel avec coût 0 % |
| C1 | 2026-12-02 | Étalonnage sur un VRAI zéro réel (sens aléatoire, sortie 15:59, gain symétrique) | NQ 2010-2019 | **juge calibré** : 3 % des familles retenues (naïf 38 %), espérance mesurée +0,0007 R |
| D2 | 2026-12-02 | Périodicité intrajournalière (même tranche de 30 min, jours précédents), 9 variantes | NQ, ES, GC, 6E 2010-2019 | **rejetée en construction** : net −0,17 à −0,25 R par trade ; SANS coût ≈ 0 (meilleure variante non filtrée +0,0008 R, IC [−0,014 ; +0,015]) ; seule L250-t2 +0,055 R brut (p non corrigée 0,04, NQ négatif) ; PBO 0,14 |
| D3 | 2026-12-02 | Dérive de nuit (achat à heure fixe la nuit, 9 fenêtres) — moteur générique | NQ, ES (décision) ; or, euro (contrôles) 2010-2019 | **Niveau 1 : phénomène DÉTECTÉ** (00:00→03:00 : +0,186 R avant frais, IC [+0,08 ; +0,31], p RW 0,004, 5/5 années, exploration +0,12 R ; contrôles or/euro ≤ 0). **Niveau 2 : stratégie REJETÉE** (meilleure nette +0,036 R, ≈ 0 à frais × 1,5 ; PBO 0,38). NQ et ES ≈ 1 seul marché (ρ 0,96) |
| L1 | 2026-12-02 | Référence : LucidFlex pour un trader SANS avantage (pile ou face, MNQ), 4 tailles × 4 mises × 2 scénarios de rupture | NQ 2015-2019, 400 trajectoires par cas | **référence** : réussite 1-12 % par évaluation ; au plus 4 % des trajectoires obtiennent un retrait ; prix d'équilibre 0-6 $ → sans avantage, Lucid perd de l'argent quel que soit son prix (contrairement au FTMO 2-Step) |
| D4 | 2026-12-02 | Retour après excès (fourniture de liquidité), conditionné au régime de volatilité — moteur | ES, or, euro 2010-2019 | **Niveau 1 : non détecté** (meilleure +0,04 R avant frais, IC [−0,20 ; +0,29]) ; **niveau 2 : rejetée** (PBO 0,74). Archivée sur ES, or, euro |
| D5 | 2026-12-02 | Momentum de fin de séance (Gao ; Baltussen), conditionné au régime — moteur | ES, or, euro 2010-2019 | **Niveau 1 : DÉTECTÉ** en régime agité (+0,195 R avant frais, IC [+0,05 ; +0,35], p RW 0,045 ; positif sur les 3 marchés ; 4/5 années ; exploration +0,25 R) ; prédiction « agité > calme » confirmée (calme négatif). **Niveau 2 : rejetée** (meilleure nette −0,05 R : frais d'une demi-heure) |
| O1 | 2026-12-02 | Famille ORB sur RTY, YM, ZN, 6E (9 variantes) | futures Databento 2010-2023 | **pré-enregistré et figé AVANT l'achat des données** ; code prêt (desk/experiences/o1.py) ; en attente des données |

Lecture de C0 + C1 : C0 ne mesurait pas des zéros. Avec un stop à 1 R et une cible à 2 R, l'espérance d'un sens tiré
au hasard dépend de la façon dont le marché bouge (+0,011 R brut en moyenne sur NQ 2010-2019) : le juge a retenu
certaines de ces structures sans coût, et les a toutes rejetées une fois les coûts comptés (−0,078 R). Sur un vrai
zéro (C1), son taux de faux positifs est de 3 %, sous les 5 % nominaux.

Lecture de D2 : le phénomène n'existe pratiquement pas à 30 minutes sur ces marchés (effet brut ≤ 0,015 R),
et de toute façon 3 ticks coûtent environ 0,24 R sur un trade de 30 min (R = mouvement habituel de la tranche) :
toute stratégie à détention très courte devrait avoir un avantage brut de plus de 0,25 R par trade pour survivre.

Lecture de D3 : premier phénomène réel du laboratoire, cohérent avec la littérature (rendement gagné la nuit
autour de l'ouverture européenne, propre aux indices actions). Mais les fenêtres courtes bougent peu : 3 ticks
de frais en mangent l'essentiel. Archivé comme stratégie sur ces marchés (pas de variante de sauvetage) ; seule
suite permise par le pré-enregistrement : une confirmation sur futures jamais vus (YM, RTY), avec l'accord de Gabin.

Lecture de D3 + D5 : deux phénomènes réels, cohérents avec la littérature et avec des prédictions écrites
d'avance, tous deux tués par l'hypothèse de frais (3 ticks aller-retour). Les frais deviennent l'incertitude
qui décide : ils doivent être MESURÉS (cotations réelles), pas supposés — voir DECISIONS.md, critères d'achat.

Détail : labo/resultats/*.json ; registre : labo/registre.jsonl.
