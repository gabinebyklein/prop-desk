# Bibliothèque d'hypothèses (RD2) — méthode

## Ce qu'on y met
Des phénomènes économiquement explicables, testables sur nos marchés, compatibles avec Lucid (à plat avant 16:45,
pas de HFT), et assez amples pour couvrir des frais de futures. Pas de « stratégies trouvées sur Internet ».

## Vérification des sources (obligatoire)
1. Aucune référence n'entre de mémoire : DOI interrogé sur **Crossref** (revue, année de publication, volume, pages)
   et **OpenAlex / Semantic Scholar** (titre, auteurs, résumé).
2. L'année retenue est celle de la revue (Crossref), pas celle du document de travail (OpenAlex la confond parfois).
3. `resultat_publie` résume EN NOS MOTS le résumé de l'article ; si le résumé n'a pas pu être récupéré, c'est écrit
   et aucun résultat n'est affirmé (S01, S05). Une réplication peut décrire l'original : c'est alors précisé.
4. Le 2 déc 2026, deux DOI proposés de mémoire étaient faux : la vérification les a corrigés.

## Fiche standard (labo/bibliotheque/hypotheses.toml)
Identifiant, famille, mécanisme (et clé de mécanisme pour les doublons), catégorie, sources et sources CONTRAIRES,
limites de l'étude, transposabilité, marchés, horizon, fenêtre, effet attendu (estimation de Claude, signalée),
justification, contre-hypothèse, conditions d'invalidation, compatibilité Lucid, observations disponibles, variantes
prévues, données, statut (candidate / rejetée avant expérience / testée / exclue) et sa raison, passage par V2.

## Contrôles du code (desk/directeur/bibliotheque.py, tests/test_bibliotheque.py)
- fiche incomplète, source inconnue, DOI mal formé → refus ;
- candidate incompatible Lucid, ou sans passage par V2 → refus ;
- doublons : même clé de mécanisme, famille déjà testée ou archivée (RD1), voisins connus déclarés ;
- puissance : effet détectable minimal à partir des observations de construction (marchés liés comptés une fois) ;
- priorités : barème fixé avant tout classement (voir le module) ; seules les candidates sont classées.

## Garde-fous
- Aucune expérience n'est lancée parce qu'une publication existe : candidate → codage de la famille + test anti-futur
  → V2 → pré-enregistrement figé → moteur, dans le mode autorisé (labo/mode.toml).
- Les hypothèses testées, rejetées et exclues restent dans la bibliothèque, avec leurs raisons : elles servent autant
  que les candidates (elles empêchent de reproposer une idée morte).
- Biais assumé : les sources viennent de la littérature que Claude connaît (biais vers les travaux très cités) ;
  la bibliothèque doit s'enrichir de travaux contradictoires, pas seulement confirmatoires.
