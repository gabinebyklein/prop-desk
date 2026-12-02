# STATUS — 2026-12-02

Branche de travail : `labo` (locale, rien poussé). Tests : 53 verts. Registre : 3 lignes, chaîne intacte.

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

## Prochaine tâche
T4 : pré-enregistrer D2 (périodicité intrajournalière) ; dès réception des données : `python -m desk.experiences.o1 construction`.

## En attente de Gabin
- Programme et taille Lucid ; prix affiché au paiement.
- Compte Databento (estimation de coût gratuite) avant tout achat.
- Publication GitHub : réglages exacts des règles rejetées publiés ou masqués ?
