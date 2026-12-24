# STATUS — 2026-12-02

> **Document d'archive.** Il décrit l'état du 2 décembre 2026. L'état actuel est dans le [README](README.fr.md). La phrase « sans avantage, Lucid perd quel que soit son prix » n'est plus défendue : deux mesures se contredisent et l'écart n'est pas expliqué.

Branche de travail : `labo` (locale, rien poussé). Tests : 113 verts. Registre : 3 lignes, chaîne intacte.

## État
- Laboratoire en place : pré-enregistrement figé, garde des périodes, registre chaîné, portes déterministes,
  statistiques (bootstrap par blocs, Romano-Wolf, BY, DSR, PBO, K effectif).
- Données : NQ (NSXUSD) 2010-2026 ; ES (SPXUSD), GC (XAUUSD), 6E (EURUSD) 2010-2019, contrôle E0 passé.
- D1 terminé : ORB jours calmes et cassure 10:00 NON répliquées (labo/resultats/D1.json).
  Il ne reste aucun candidat issu des recherches précédentes.
- Lucid : règles LucidFlex relevées sur les sources officielles (voir DECISIONS.md) ; prix inconnus ; plan exact de Gabin inconnu.

- T3 fait : firmes/lucid-flex-{25,50,100,150}k.toml (sources officielles), VERROUILLÉES par `inconnus`
  (prix ; perte max déclenchée en séance ou à la clôture ; programme choisi). 5 retraits max, plancher figé après retrait.

- C0 / C1 (étalonnage du juge) : calibré sur un vrai zéro en données réelles (3 % de faux positifs par famille).
- O1 (ORB sur RTY, YM, ZN, 6E) : pré-enregistré et figé avant les données ; code et chargeur futures prêts ;
  devis Databento prêt (outils/databento_devis.py, n'achète rien).

- D2 (périodicité intrajournalière) : rejetée en construction ; effet quasi nul même sans coût.
- Devis Databento : O1 57,09 $, reste du plan 68,14 $ ; achat NON fait (Gabin préfère tester le gratuit d'abord).

- Moteur générique en place (desk/moteur.py, desk/familles/) : juge à trois niveaux.
- D3 (dérive de nuit, moteur) : phénomène DÉTECTÉ (niveau 1), stratégie REJETÉE (niveau 2, frais).

- Simulateur du cycle prop (desk/cycle.py) + L1 : sans avantage, Lucid perd quel que soit son prix.
- Séance du dimanche branchée sur le laboratoire (desk/autonome.py via outils/seance.sh) ; prochaine : dimanche 6 déc, 9 h.
- Essais de recherche comptés : 20.

- Catalogue : nuit, retour, momentum, orb ; archives des familles rejetées appliquées par le code.
- D4 (retour) rejetée ; D5 (momentum) : phénomène détecté en régime agité, stratégie rejetée par les frais.
- Démo papier des règles rejetées arrêtée et archivée.
- Tests : 69 verts, dont un test qui prouve que le contrôle anti-futur attrape une famille tricheuse.

- Filtre de viabilité économique intégré au moteur (desk/couts.py, labo/contrats.toml) ; rejet précoce ; 84 tests.
- Interdiction de Gabin : aucun achat, crédit, abonnement ni dépense sans son autorisation explicite.

- V2 (préfiltre d'amplitude) et RD1 (base de connaissances : labo/connaissances.md) faits ; journal des décisions,
  indicateurs de qualité et modes d'autonomie en place (labo/mode.toml = autonome_encadre, autorisé le 2 déc).
- Protocole du test d'autonomie de 4 semaines prêt (docs/RESEARCH-DIRECTOR.md), NON lancé.

- RD2 : bibliothèque (labo/bibliotheque/INDEX.md) : 20 sources vérifiées, 13 hypothèses (3 candidates, 1 rejetée avant
  expérience : pré-FOMC, 4 testées, 5 exclues). Limite : pour les 3 candidates, l'effet attendu est sous l'effet détectable
  avec 5 ans de données gratuites.

- RD2b : famille cycle_fomc codée et testée (113 tests) ; V2 « à lancer » ; pré-enregistrement D6 prêt, NON figé, NON
  lancé : le quota d'une expérience par semaine est déjà consommé cette semaine, et la puissance attendue est faible.

- Extension internationale de D6 étudiée (2 déc, docs/D6-INTERNATIONAL.md, 131 tests) : DAX, FTSE, Nikkei gratuits,
  horloge New York testée, protocole t+1 codé (desk/international.py). Puissance au niveau 1 : 39 % → 58 % au mieux
  (effet détectable 0,126 → 0,101 R), jamais 80 % ; niveau 2 inchangé (0,08 R attendu < 0,118 R requis).
  **D6 ABANDONNÉE DÉFINITIVEMENT par Gabin (2 déc)** : jamais figée ni lancée ; cycle_fomc archivée sur ES et NQ ;
  HYP-002 « rejetée avant expérience ».

## Prochaine tâche
Prochaine session : RD2c (familles des deux idées candidates, privées), sans aucune expérience.
Meme Desk : projet SÉPARÉ, à ouvrir dans une session dédiée (rien ici). En attendant : RD2c sans aucune expérience.

## En attente de Gabin
- Programme et taille Lucid ; prix affiché au paiement.
- Compte Databento (estimation de coût gratuite) avant tout achat.
- Publication GitHub : réglages exacts des règles rejetées publiés ou masqués ?
