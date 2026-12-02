# R1 — Protocole de rejugement à coûts MESURÉS (BROUILLON, non figé, non exécuté)

Statut au 2026-12-02 : préparé à la demande de Gabin. **Aucun achat n'est autorisé** ; ce protocole ne sera figé
(labo/prereg/R1.toml) puis exécuté qu'après son autorisation explicite, dans une conversation ultérieure.

## 0. Test de nécessité, fait SANS nouvelle donnée (outils/plafond_couts.py)
L'espérance nette moyenne est exactement linéaire dans le coût. Avec les résultats déjà inscrits :
- D3 (nuit), meilleure variante : la condition d'espérance de la porte E2 exige un coût aller-retour ≤ **0,97 tick** ;
- D5 (momentum, régime agité), meilleure variante : ≤ **1,07 tick**.
Coût PLANCHER physique avec des ordres au marché (1 tick d'écart achat/vente + commissions Lucid officielles,
glissement supplémentaire nul) : ES 1,28 ; NQ 1,70 ; GC 1,46 ; 6E 1,77 ; MES 1,80 ; MGC 2,60 ; MNQ 3,00 ticks.
→ **Même avec une exécution parfaite, aucune variante de D3 ou D5 ne peut tenir la condition d'espérance d'E2.**
Des cotations mesurées affineraient l'espérance nette, mais ne peuvent pas changer le verdict sous les seuils figés.

## 1. Modèle de coûts (à figer AVANT toute lecture de cotations)
Pour chaque trade, en ticks, aller-retour :
  coût = ½ écart(entrée) + ½ écart(sortie) + commission aller-retour / valeur du tick + glissement
- écart(t) = médiane de (ask - bid) de la minute t, mesurée sur les cotations bbo-1m du contrat actif, même marché,
  même heure, même année ; minimum 1 tick ;
- commissions : table officielle Lucid (Help Center, « Approved Products and Commissions », lue le 2 déc 2026) ;
  frais de bourse : inconnus (la page ne dit pas s'ils sont inclus) → scénario « inclus » et scénario « + frais CME publiés » ;
- glissement au-delà de l'écart : non mesurable par les cotations (dépend de NOS ordres) → 0,5 tick (base) et 1 tick (stress).
Le contrat simulé est le mini (ES, NQ, GC, 6E) : le moins coûteux en ticks (règle fixée d'avance, pas choisie après coup).

## 2. Règles du rejugement
- S'applique à l'identique à TOUTES les expériences du moteur (D3, D4, D5, et suivantes) et à D2 ; aucune exception.
- Aucune modification des stratégies, des grilles, des marchés de décision ni des seuils du plan.
- Le rejugement est un NOUVEL essai par expérience, inscrit au registre (DSR mis à jour).
- Aucune sélection a posteriori d'un marché (par exemple « NQ seul », qui supporte plus de coût dans D3) : ce serait une
  nouvelle hypothèse, à tester sur des données jamais vues.

## 3. Ce que ce protocole NE peut PAS mesurer
- le glissement réel de nos ordres (taille, latence, file d'attente) : seulement par un test en démo ou en réel ;
- l'exécution par ordres limites (gagner l'écart au lieu de le payer) : dépend de la file d'attente → données de carnet
  complètes (MBO) ou test en conditions réelles ; ce serait une NOUVELLE hypothèse d'exécution, pas un rejugement ;
- l'écart entre les prix des proxies HistData et ceux des futures.

## 4. Limites statistiques
- Les espérances nettes restent estimées sur 2015-2019 seulement (construction) : intervalle de confiance large.
- Coûts mesurés 2015-2019 ≠ coûts d'aujourd'hui (liquidité, micro-contrats lancés en 2019).
- Un rejugement qui « passe » serait encore une construction : validation sur données jamais vues obligatoire ensuite.
