# Étude de cas : comment ne pas se tromper soi-même en trading

## 1. Le problème

Des vidéos promettent de construire un robot de trading en quatre étapes. Le piège est toujours le même : on essaie beaucoup de réglages, on garde le meilleur, et on prend la chance pour du talent.

J'ai voulu répondre à deux questions, dans cet ordre :
- une stratégie simple a-t-elle un avantage réel, frais compris ?
- que prouve la réussite d'une évaluation de prop firm ?

## 2. Ce qui a été construit

**Un laboratoire.** Chaque règle est écrite et figée avant de toucher aux données. Les années sont séparées : 2010-2014 pour explorer, 2015-2019 pour construire, 2020-2023 pour valider une seule fois, la suite sous clé. Pour le Nasdaq, ces dernières années avaient déjà été regardées (voir §7). Aucune stratégie n'est arrivée jusqu'à la validation du laboratoire.

**Un juge.** Le verdict vient de seuils écrits d'avance. À la sortie de la construction, il faut les quatre conditions à la fois :

| Condition | Seuil |
|---|---|
| p-valeur : chance de voir un résultat au moins aussi bon sans avantage réel, corrigée du nombre de variantes | moins de 5 % |
| Gain moyen net, avec des frais augmentés de moitié | au moins 0,08 R |
| Risque de surajustement (PBO) | 30 % au plus |
| Années positives | au moins deux sur trois |

*R = le gain divisé par le risque pris sur le trade.*

**Un simulateur.** Il applique les règles d'une prop firm à des trajectoires inventées, trade par trade, jusqu'à la réussite, l'échec ou les retraits.

## 3. Vérifier le juge avec du hasard

Avant de juger 36 des 38 variantes, j'ai fait juger du hasard : des familles de stratégies au sens tiré à pile ou face.

- Une lecture naïve, qui garde la meilleure variante, en retient **38 %**.
- Le juge du laboratoire en retient **3 %**, sous les 5 % visés.

Un premier étalonnage avait échoué : le cas « sans avantage » choisi n'en était pas vraiment un. Il a été refait avec un cas correct, et l'échec est resté au registre.

## 4. Ce que la recherche a donné

| Idée testée | Avant frais | Après frais | Verdict |
|---|---|---|---|
| Hausse de nuit sur le Nasdaq et le S&P 500 | +0,19 R | −0,03 R | rejetée |
| Tendance de fin de séance, jours agités | +0,19 R | −0,08 R | rejetée |
| Retour après un excès | pas d'effet détecté | négatif | rejetée |
| Répétition d'un même horaire d'un jour à l'autre | pas d'effet | négatif | rejetée |
| Deux règles venues d'une autre recherche | non mesuré à part | nul ou négatif | non répliquées |

Gain moyen par jour de trading. Mesures sur 2015-2019, sauf les deux dernières règles, rejouées sur 2010-2019.

**La leçon** : trouver un effet est possible. En trouver un qui paie ses frais est beaucoup plus dur.

## 5. Que prouve un challenge réussi ?

L'évaluation étudiée demande 3 000 $ de gain sur un compte simulé de 50 000 $, avec 2 000 $ de perte maximale. Pour chaque hypothèse, 10 000 tentatives inventées, au risque de 0,5 % par trade.

| Hypothèse | Réussit | Au moins un retrait |
|---|---|---|
| Stratégie perdante | 7 % | 2 % |
| Aucun avantage, frais payés | 16 % | 7 % |
| Sharpe de 1 | 39 % | 26 % |
| Sharpe de 2 | 57 % | 43 % |

Trois conséquences :
- **La persévérance ressemble au talent.** Sans avantage, 83 % des personnes réussissent au moins une fois en dix essais indépendants.
- **Une réussite informe peu.** Si 5 % des stratégies essayées sont bonnes, cette part ne monte qu'à 11 % parmi celles qui réussissent.
- **Les surprises coûtent cher.** Si 5 % des pertes dépassent le stop de 2 R sans que ce soit prévu, un Sharpe de 1 passe de 39 à 27 % de réussite.

## 6. Contrôles

- Environ 2 750 tests automatiques. Trois fichiers de tests, liés aux données réelles, sont lancés à part.
- La perte maximale simulée est comparée à des cas dont la réponse exacte se calcule.
- Un agent distinct de l'auteur a refait les principaux chiffres du compte 50K avec son propre code : réussite à environ un point près.
- Des erreurs sont introduites volontairement dans le code pour vérifier que les tests les voient.

**Erreurs trouvées et corrigées**
- Un résultat publié annonçait 32 % de réussite à pile ou face sur un autre challenge (FTMO). Il reposait sur un seul tirage. Sur 50 tirages : environ 25 %.
- Une ligne du journal pouvait être retouchée avant son enregistrement pour baisser d'une unité le nombre d'essais. Cette retouche précise est maintenant refusée.

## 7. Limites

- **Peu de puissance.** Avec les règles du projet, il faudrait environ 23 ans de résultats, dans le cas le plus favorable, pour avoir 80 % de chances de confirmer un Sharpe de 1. Ne rien valider ne prouve donc pas qu'il n'existe rien.
- **Essais antérieurs.** Une recherche automatique séparée avait déjà essayé plus de 1,6 million de règles sur le Nasdaq de 2020 à 2026. Ses deux seules candidates, rejouées ici, ne se sont pas répliquées. Ces règles ne sont pas dans les 38 variantes, et ces années ne sont donc plus neuves pour le Nasdaq.
- **Données.** Indices, or et devises gratuits, sans volume, pas de vrais contrats à terme.
- **Simulateur.** Volatilité constante et frais fixes. Il ne dit pas la chance réelle d'une personne.
- **Écart ouvert.** Une ancienne mesure sur données historiques donnait 1 à 12 % de réussite sans avantage, contre 10 à 20 % ici selon le risque. La cause n'est pas établie.
- **Relecture.** Des agents d'IA relisent des agents d'IA. C'est utile, mais ce n'est pas un audit indépendant.

## 8. Ce que j'en retiens

Un bon protocole ne sert pas à trouver plus de stratégies. Il sert à savoir quand il faut s'arrêter.
