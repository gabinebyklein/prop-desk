# Démonstration : challenge LucidFlex 50K simulé

**Toutes les données sont inventées.** Ces chiffres disent ce que donnent des hypothèses. Ils ne disent pas si une stratégie marche, ni quelle est la chance réelle de réussir.

Objectif 3 000 $, perte maximale 2 000 $ suivie en fin de séance, meilleur jour ≤ 40 % du gain. Risque de base : 0,5 % du compte par trade. 10000 tentatives par case, graine 960.

![Trajectoires](trajectoires.svg)

## 1. Chance de réussir l'évaluation, selon le risque par trade

| Hypothèse | Net par trade | 0,25 % | 0,5 % | 1,0 % | 2,0 % |
|---|---|---|---|---|---|
| Stratégie perdante | -0,150 R | 1 % | 7 % | 13 % | 9 % |
| Aucun edge, frais payés | -0,050 R | 10 % | 16 % | 20 % | 12 % |
| Edge brut juste égal aux frais | +0,000 R | 21 % | 24 % | 24 % | 15 % |
| Edge faible (Sharpe 0,5) | +0,045 R | 35 % | 32 % | 28 % | 16 % |
| Edge modéré (Sharpe 1) | +0,092 R | 51 % | 39 % | 33 % | 19 % |
| Edge fort (Sharpe 2) | +0,186 R | 80 % | 57 % | 41 % | 25 % |
| Sharpe 1 qui disparaît après 20 séances | +0,092 R | 13 % | 27 % | 31 % | 19 % |
| Sharpe 1, longues séries de pertes | +0,092 R | 48 % | 41 % | 35 % | 21 % |
| Sharpe 1 prévu, stops dépassés non prévus | +0,030 R | 30 % | 27 % | 27 % | 19 % |
| Sharpe 1, petits gains fréquents (cible 0,5 R) | +0,042 R | 13 % | 48 % | 37 % | 29 % |
| Sharpe 1, gros gains rares (cible 5 R) | +0,151 R | 45 % | 36 % | 20 % | 12 % |
| Sharpe 1, trois trades par jour | +0,053 R | 43 % | 31 % | 22 % | 16 % |

Erreur de simulation : ± 1,0 point au plus (95 %). Elle ne couvre pas l'erreur des hypothèses, bien plus grande.

## 2. Détail au risque de 0,5 %

| Hypothèse | Réussit | Échoue | dont plancher touché | Inachevée | Au moins un retrait | Séances si réussite | Séances si échec | Pire baisse médiane |
|---|---|---|---|---|---|---|---|---|
| Stratégie perdante | 7 % | 93 % | 0 % | 0 % | 2 % | 32 | 21 | 1 932 $ |
| Aucun edge, frais payés | 16 % | 84 % | 0 % | 0 % | 7 % | 35 | 24 | 1 932 $ |
| Edge brut juste égal aux frais | 24 % | 76 % | 0 % | 0 % | 13 % | 33 | 24 | 1 932 $ |
| Edge faible (Sharpe 0,5) | 32 % | 68 % | 0 % | 0 % | 19 % | 35 | 26 | 1 932 $ |
| Edge modéré (Sharpe 1) | 39 % | 61 % | 0 % | 0 % | 26 % | 33 | 26 | 1 914 $ |
| Edge fort (Sharpe 2) | 57 % | 43 % | 0 % | 0 % | 43 % | 32 | 25 | 1 814 $ |
| Sharpe 1 qui disparaît après 20 séances | 27 % | 73 % | 0 % | 0 % | 13 % | 28 | 27 | 1 932 $ |
| Sharpe 1, longues séries de pertes | 41 % | 59 % | 0 % | 0 % | 29 % | 27 | 22 | 1 914 $ |
| Sharpe 1 prévu, stops dépassés non prévus | 27 % | 73 % | 10 % | 0 % | 16 % | 30 | 22 | 1 932 $ |
| Sharpe 1, petits gains fréquents (cible 0,5 R) | 48 % | 44 % | 0 % | 8 % | 0 % | 128 | 86 | 1 861 $ |
| Sharpe 1, gros gains rares (cible 5 R) | 36 % | 64 % | 0 % | 0 % | 14 % | 14 | 14 | 1 932 $ |
| Sharpe 1, trois trades par jour | 31 % | 69 % | 0 % | 0 % | 14 % | 15 | 11 | 1 968 $ |

Compte financé suivi 63 séances. Inachevée : ni réussie ni ratée après 250 séances. Les autres échecs sont des arrêts volontaires : il ne reste plus assez de marge pour trader.

## 3. Taille du compte et règle inconnue

| Compte | Sans edge : réussit | Retrait | Sharpe 1 : réussit | Retrait |
|---|---|---|---|---|
| 25K | 20 % | 6 % | 44 % | 21 % |
| 50K | 16 % | 7 % | 39 % | 26 % |
| 100K | 13 % | 6 % | 30 % | 18 % |
| 150K | 13 % | 6 % | 30 % | 18 % |

Lucid n'écrit pas si la perte maximale se déclenche en séance ou à la clôture. Les deux cas, sur les mêmes histoires :

| Hypothèse | En séance | À la clôture |
|---|---|---|
| Aucun edge, frais payés | 16,4 % | 16,4 % |
| Edge modéré (Sharpe 1) | 39,1 % | 39,1 % |
| Sharpe 1, trois trades par jour | 31,1 % | 31,1 % |

Aucun effet ici, par construction : la politique de taille ne risque jamais plus de 80 % de la marge restante.

## 4. Argent reçu par évaluation achetée

| Hypothèse | compte financé suivi 63 séances | compte financé suivi 126 séances | compte financé suivi 252 séances |
|---|---|---|---|
| Aucun edge, frais payés | 61 $ (± 6) | 64 $ (± 5) | 71 $ (± 6) |
| Edge brut juste égal aux frais | 127 $ (± 9) | 133 $ (± 9) | 118 $ (± 8) |
| Edge modéré (Sharpe 1) | 303 $ (± 15) | 318 $ (± 15) | 305 $ (± 15) |

Selon le risque par trade, compte financé suivi 63 séances :

| Hypothèse | 0,25 % | 0,5 % | 1,0 % | 2,0 % |
|---|---|---|---|---|
| Stratégie perdante | 1 $ (± 1) | 18 $ (± 3) | 42 $ (± 6) | 16 $ (± 5) |
| Aucun edge, frais payés | 24 $ (± 3) | 61 $ (± 6) | 103 $ (± 11) | 43 $ (± 9) |
| Edge brut juste égal aux frais | 67 $ (± 5) | 127 $ (± 9) | 147 $ (± 14) | 82 $ (± 13) |
| Edge faible (Sharpe 0,5) | 146 $ (± 8) | 206 $ (± 12) | 211 $ (± 17) | 101 $ (± 15) |
| Edge modéré (Sharpe 1) | 270 $ (± 10) | 303 $ (± 15) | 317 $ (± 22) | 143 $ (± 19) |
| Edge fort (Sharpe 2) | 652 $ (± 15) | 635 $ (± 23) | 564 $ (± 32) | 297 $ (± 28) |

C'est aussi le prix d'équilibre : au-dessus, l'achat perd de l'argent en moyenne. Avant impôts et frais de retrait.

## 5. Tentatives répétées, arrêt à la première réussite

Prix **supposés** : aucun prix officiel n'a pu être lu. Compte financé suivi 63 séances. Tentatives indépendantes à hypothèse fixée : une vraie personne ignore sa ligne, et ses échecs doivent la faire douter.

### Évaluation à 125 $

| Hypothèse | Essais au plus | Au moins une réussite | Au moins un retrait | Dépense moyenne | Coût par réussite | Résultat moyen | Résultat médian | Finit en gain |
|---|---|---|---|---|---|---|---|---|
| Aucun edge, frais payés | 1 | 16 % | 7 % | 125 $ | 765 $ | −64 $ | −125 $ | 7 % |
| Aucun edge, frais payés | 3 | 41 % | 18 % | 318 $ | 765 $ | −160 $ | −375 $ | 18 % |
| Aucun edge, frais payés | 10 | 83 % | 35 % | 635 $ | 765 $ | −329 $ | −375 $ | 24 % |
| Edge brut juste égal aux frais | 1 | 24 % | 13 % | 125 $ | 525 $ | 2 $ | −125 $ | 13 % |
| Edge brut juste égal aux frais | 3 | 56 % | 31 % | 293 $ | 525 $ | −3 $ | −375 $ | 31 % |
| Edge brut juste égal aux frais | 10 | 93 % | 52 % | 492 $ | 525 $ | 7 $ | −125 $ | 40 % |
| Edge faible (Sharpe 0,5) | 1 | 32 % | 19 % | 125 $ | 389 $ | 80 $ | −125 $ | 19 % |
| Edge faible (Sharpe 0,5) | 3 | 69 % | 41 % | 266 $ | 389 $ | 178 $ | −125 $ | 41 % |
| Edge faible (Sharpe 0,5) | 10 | 98 % | 59 % | 385 $ | 389 $ | 248 $ | −14 $ | 49 % |
| Edge modéré (Sharpe 1) | 1 | 39 % | 26 % | 125 $ | 320 $ | 166 $ | −125 $ | 26 % |
| Edge modéré (Sharpe 1) | 3 | 77 % | 51 % | 249 $ | 320 $ | 351 $ | 95 $ | 51 % |
| Edge modéré (Sharpe 1) | 10 | 99 % | 65 % | 316 $ | 320 $ | 460 $ | 220 $ | 59 % |
| Edge fort (Sharpe 2) | 1 | 57 % | 43 % | 125 $ | 221 $ | 492 $ | −125 $ | 43 % |
| Edge fort (Sharpe 2) | 3 | 92 % | 70 % | 203 $ | 221 $ | 831 $ | 361 $ | 70 % |
| Edge fort (Sharpe 2) | 10 | 100 % | 76 % | 220 $ | 221 $ | 890 $ | 366 $ | 74 % |
| Sharpe 1 qui disparaît après 20 séances | 1 | 27 % | 13 % | 125 $ | 468 $ | −6 $ | −125 $ | 13 % |
| Sharpe 1 qui disparaît après 20 séances | 3 | 61 % | 30 % | 283 $ | 468 $ | −11 $ | −250 $ | 30 % |
| Sharpe 1 qui disparaît après 20 séances | 10 | 96 % | 46 % | 451 $ | 468 $ | −35 $ | −125 $ | 36 % |

### Évaluation à 175 $

| Hypothèse | Essais au plus | Au moins une réussite | Au moins un retrait | Dépense moyenne | Coût par réussite | Résultat moyen | Résultat médian | Finit en gain |
|---|---|---|---|---|---|---|---|---|
| Aucun edge, frais payés | 1 | 16 % | 7 % | 175 $ | 1 070 $ | −114 $ | −175 $ | 7 % |
| Aucun edge, frais payés | 3 | 41 % | 18 % | 446 $ | 1 070 $ | −288 $ | −525 $ | 16 % |
| Aucun edge, frais payés | 10 | 83 % | 35 % | 889 $ | 1 070 $ | −583 $ | −525 $ | 20 % |
| Edge brut juste égal aux frais | 1 | 24 % | 13 % | 175 $ | 735 $ | −48 $ | −175 $ | 13 % |
| Edge brut juste égal aux frais | 3 | 56 % | 31 % | 410 $ | 735 $ | −120 $ | −525 $ | 28 % |
| Edge brut juste égal aux frais | 10 | 93 % | 52 % | 688 $ | 735 $ | −190 $ | −214 $ | 34 % |
| Edge faible (Sharpe 0,5) | 1 | 32 % | 19 % | 175 $ | 545 $ | 30 $ | −175 $ | 19 % |
| Edge faible (Sharpe 0,5) | 3 | 69 % | 41 % | 372 $ | 545 $ | 72 $ | −175 $ | 38 % |
| Edge faible (Sharpe 0,5) | 10 | 98 % | 59 % | 539 $ | 545 $ | 94 $ | −175 $ | 43 % |
| Edge modéré (Sharpe 1) | 1 | 39 % | 26 % | 175 $ | 447 $ | 116 $ | −175 $ | 26 % |
| Edge modéré (Sharpe 1) | 3 | 77 % | 51 % | 349 $ | 447 $ | 251 $ | −55 $ | 48 % |
| Edge modéré (Sharpe 1) | 10 | 99 % | 65 % | 443 $ | 447 $ | 333 $ | 117 $ | 53 % |
| Edge fort (Sharpe 2) | 1 | 57 % | 43 % | 175 $ | 309 $ | 442 $ | −175 $ | 43 % |
| Edge fort (Sharpe 2) | 3 | 92 % | 70 % | 284 $ | 309 $ | 750 $ | 311 $ | 68 % |
| Edge fort (Sharpe 2) | 10 | 100 % | 76 % | 308 $ | 309 $ | 802 $ | 311 $ | 71 % |
| Sharpe 1 qui disparaît après 20 séances | 1 | 27 % | 13 % | 175 $ | 655 $ | −56 $ | −175 $ | 13 % |
| Sharpe 1 qui disparaît après 20 séances | 3 | 61 % | 30 % | 397 $ | 655 $ | −125 $ | −350 $ | 27 % |
| Sharpe 1 qui disparaît après 20 séances | 10 | 96 % | 46 % | 632 $ | 655 $ | −215 $ | −230 $ | 31 % |

## 6. Chance ou edge ?

Une réussite arrive dans 16 % des cas sans edge et 39 % avec un Sharpe de 1. Elle change donc peu ce que l'on sait :

| Part de vraies stratégies au départ (hypothèse) | Après une réussite |
|---|---|
| 1 % | 2 % |
| 5 % | 11 % |
| 10 % | 21 % |
| 20 % | 37 % |

## Règles encore inconnues

- prix de l'évaluation
- perte max : déclenchée en séance (flottant) ou seulement à la clôture ?
- programme et taille choisis par Gabin
