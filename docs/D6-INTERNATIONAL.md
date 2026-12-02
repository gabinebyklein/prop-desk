# D6 : extension internationale (DAX, FTSE, Nikkei), étude du 2 déc 2026

Question : ajouter le DAX, le FTSE 100 et le Nikkei 225 (comme le fait la section internationale de Cieslak, Morse &
Vissing-Jorgensen) augmente-t-il vraiment la puissance de D6, sans biais et sans changer de règle ?
**Aucune expérience lancée.** Aucune donnée payante. Seuils inchangés. Période lue : exploration 2010-2014 seulement
(accès journalisés dans `labo/ouvertures.jsonl`) ; 2015-2019 : comptes de barres seulement, aucun prix.
Code : `desk/international.py` (`python -m desk.international`), tests : `tests/test_international.py` (18).
Résultats bruts : `labo/prefiltres/HYP-002-international.json`.

## 1. Qualité des données (contrôle E0)

| | DAX (GRXEUR) | FTSE (UKXGBP) | Nikkei (JPXJPY) |
|---|---|---|---|
| Nature | CFD sur indice, prix bid, sans volume | idem | idem |
| Couverture | 15 nov 2010 → 31 déc 2019 | 15 nov 2010 → 31 déc 2019 | 14 nov 2010 → 31 déc 2019 |
| Horloge (testée) | New York avec heure d'été | New York avec heure d'été | New York avec heure d'été |
| Score de l'horloge retenue / meilleur autre | 1,61 / 1,03 | 1,69 / 0,99 | 1,28 / 0,99 |
| Jours sans cotation locale par an | 2-13 (fériés allemands) | 4-13 (fériés anglais) | 1-8 (le CFD cote la plupart des fériés japonais) |
| Séances incomplètes | ≈ 0 | 0-3 par an | 72 en 2011, 40 en 2012, puis 0-19 |
| Rendements utilisables (exploration) | 1 044 | 1 028 | 906 |
| Saut aux échéances trimestrielles | aucun (0,65 × un jour normal) | aucun (0,92) | aucun (0,95) |
| |rendement| moyen journalier | 0,89 % | 0,69 % | 1,06 % |

- **Horloge** : pas supposée, testée sur des ancres connues : annonces américaines 08:30 et ouverture 09:30 (heure de New
  York), ouverture de la bourse locale ; hiver et été. Preuve décisive pour le Nikkei : l'ouverture de Tokyo (09:00, pas
  d'heure d'été au Japon) tombe à 19:00 dans le fichier l'hiver et à 20:00 l'été, ce que seul un horodatage New York
  avec heure d'été produit. Le Nikkei a échoué de peu au premier critère que j'avais posé (score ≥ 1,3) : 1,28, contre
  0,99 au mieux pour les autres fuseaux. Critère remplacé par un critère d'écart (≥ 1,2 et autres ≤ 1,1), consigné dans
  DECISIONS.md : c'est un contrôle d'horloge, pas un seuil statistique ou économique.
- **Trou de données** : 20-24 février 2017 manquent pour le DAX et le FTSE (période de construction). Règle : un
  rendement qui enjambe plus de 4 jours ouvrés est écarté (la plus longue fermeture normale en enjambe 3).
- **Doublons** : un seul chevauchement de fichiers (27 oct 2019, barres identiques). **Barres le week-end** : réouverture
  du dimanche soir, hors séances locales.
- **Non comparable à l'article** (écarts documentés, non corrigeables avec des données gratuites) : indices nationaux
  en monnaie locale (l'article : indices MSCI agrégés, en dollars) ; DAX = indice de rentabilité (dividendes
  réinvestis), FTSE et Nikkei = indices de prix ; prix de CFD et non clôtures officielles ; au Japon, le CFD cote
  les jours fériés (prix tirés des futures, pas de l'indice au comptant).
- Pas de données avant novembre 2010 : l'exploration ne compte que 4,1 ans, comme pour ES et NQ.

## 2. Protocole international mécanique

1. Clôture locale : dernière barre des 10 minutes avant 17:30 (Xetra), 16:30 (Londres), 15:00 (Tokyo), heure locale.
   Conversion par zoneinfo : les semaines de décalage entre heures d'été européennes et américaines (mars, octobre-
   novembre) et l'absence d'heure d'été au Japon sont traitées automatiquement (tests sur le 10 mars 2015, 17:30 CET =
   12:30 New York ; séance de Tokyo à cheval sur deux dates de New York).
2. Jour utilisable : clôture présente, séance au moins à moitié complète, prix non figé (fixé avant tout rendement).
3. Rendement clôture-clôture local du jour D, rattaché au **jour américain t = jour ouvré précédant D** (règle « t+1 »
   de l'article). Un férié local n'a pas de rendement : son mouvement passe dans le jour suivant (comme un indice MSCI
   plat un jour férié).
4. Semaine du cycle : `cycle_fomc.semaine(t)`, réunions programmées publiées à t seulement. Parité de **semaine
   d'événement** (0, 2, 4, 6 contre −1, 1, 3, 5), jamais de jour calendaire (test : le 12 février 2015 est un jour
   impair du calendrier mais tombe en semaine 2).
5. Unité R : moyenne des |rendements| des 60 jours précédents, comme la famille.

## 3. Indépendance et puissance (exploration 2010-2014, corrélations NON conditionnées au cycle)

Corrélations des séries alignées sur t (ES et NQ : séance de t ; étrangers : jour local t+1) :

| | ES | NQ | DAX | FTSE | NKY |
|---|---|---|---|---|---|
| ES | 1 | 0,92 | 0,25 | 0,27 | 0,54 |
| NQ | | 1 | 0,19 | 0,21 | 0,48 |
| DAX | | | 1 | 0,82 | 0,23 |
| FTSE | | | | 1 | 0,25 |

Le Nikkei de t+1 (01:00 → 01:00 à New York) recouvre presque toute la séance américaine de t : il est corrélé à 0,5.
Le DAX et le FTSE sont peu liés à ES/NQ de t, mais très liés entre eux (0,82) ; ils chevauchent aussi la séance
américaine du lendemain : la moyenne par date s'autocorrèle d'un jour au suivant (ρ₁ = 0,25), ce qui retire 32 %
d'information (facteur 1,32), compté.

Observations indépendantes = dates × K effectif ÷ facteur d'autocorrélation. Effet détectable à 80 % et puissance au
même z que V2 (σ = 1,2 R, 2 variantes, Bonferroni). Effet attendu US : 0,08 R (note de D6). Effet étranger : inconnu ;
l'article donne le même ordre de grandeur en points de base (MSCI hors US : +15,1 et +8,75 pb contre +13,6 et +10 pb
aux États-Unis, 1994-2013), d'où trois scénarios.

Variante principale (semaine 0 incluse) :

| Groupe | Dates | K eff. | Obs. indép. | Détectable | Puissance : étrangers nuls / ½ / = US |
|---|---|---|---|---|---|
| **ES + NQ (avant)** | 834 | 1,04 | 864 | **0,126 R** | 39 % / 39 % / 39 % |
| + DAX | 1 022 | 1,42 | 1 176 | 0,108 R | 24 % / 37 % / 52 % |
| + FTSE | 1 012 | 1,41 | 1 153 | 0,109 R | 23 % / 36 % / 51 % |
| + Nikkei | 952 | 1,24 | 1 121 | 0,111 R | 23 % / 35 % / 50 % |
| + DAX + FTSE | 1 022 | 1,53 | 1 195 | 0,107 R | 14 % / 30 % / 53 % |
| **les 5 (après)** | 1 027 | 1,72 | 1 337 | **0,101 R** | 10 % / 30 % / 58 % |
| ES seul / NQ seul | 706 / 823 | 1 | 706 / 823 | 0,139 / 0,129 R | 32 % / 37 % |
| DAX / FTSE / Nikkei seul | 1 004 / 988 / 857 | 1 | 926 / 968 / 855 | 0,122 / 0,119 / 0,127 R | 42 % / 43 % / 39 % si = US |
| 3 étrangers ensemble | 1 018 | 1,49 | 1 260 | 0,104 R | 55 % si = US |

Variante sans semaine 0 : avant 0,137 R (33 %) ; après 0,112 R (49 % au mieux, 24 % à moitié, 9 % si nuls).
Projection sur 5 ans de construction au lieu de 4,1 (sensibilité, V2 garde 1,0) : avant 0,114 R (47 %), après
0,092 R (67 % au mieux).

Contribution marginale : le DAX et le FTSE font presque double emploi (ensemble 1 195 obs. contre 1 176 pour le DAX
seul) ; le Nikkei apporte peu seul (lié à ES) mais complète le mieux le duo européen.

## 4. V2 étendue (seuils inchangés)

- Niveau 2 (frais, ES et NQ seulement, tradés chez Lucid) : coût minimal 0,026 R ; effet requis **0,118 R** ; effet
  détectable corrigé 0,126 R (V2 enregistrée : 0,111 R, car elle compte ES et NQ comme √2 marchés alors qu'ils sont
  corrélés à 0,92 ; K effectif mesuré : 1,04). Verdict V2 : « à lancer » (V2 ne juge que l'irréaliste au-delà de
  0,25 R). **Les marchés étrangers ne changent rien au niveau 2.**
- Niveau 1 (phénomène, recherche) : DAX, FTSE, Nikkei « niveau 1 seulement, jamais tradés » ; effet détectable du
  groupe 0,101 R, sous 0,25 R.
- Global : l'effet attendu (0,08 R) reste sous l'effet détectable même avec les 5 marchés, et sous l'effet requis au
  niveau 2.

## 5. Recommandation : abandonner D6 (sous sa forme actuelle), ne pas réviser le pré-enregistrement

1. Le verrou de D6 est au **niveau 2** : 0,08 R attendu contre 0,118 R requis sur ES et NQ. L'international n'y touche
   pas, par construction (jamais tradé). Même un phénomène détecté finirait archivé.
2. Au **niveau 1**, le gain existe mais reste modeste : effet détectable 0,126 → 0,101 R (−20 %), puissance 39 % → 58 %
   dans le meilleur cas (effet étranger égal à l'effet américain), jamais 80 %. Si l'effet étranger est plus faible,
   l'ajout fait **baisser** la puissance (dilution : 30 % à moitié, 10 % s'il est nul).
3. Un négatif à 58 % de puissance n'est pas un négatif fiable ; un positif ne serait pas tradable. Lancer D6 coûterait 2
   essais au budget de tests multiples pour une réponse peu informative.
4. Réviser D6 demanderait d'ajouter trois marchés à l'univers du plan, une variante de famille sur clôtures locales
   et un niveau 1 « recherche seulement » dans le moteur : du travail et des degrés de liberté pour 58 % de puissance au
   mieux. Non justifié : **pas de pré-enregistrement révisé**.

Conditions de réouverture (à écrire dans la fiche, aucune n'est remplie aujourd'hui) : une étude publiée montrant
l'effet après 2015 sur les futures américains à ≥ 0,12 R par séance ; ou des coûts réels mesurés qui abaissent l'effet
requis sous ~0,09 R ; ou des données gratuites plus longues (avant 2010) pour les marchés étrangers.

Si Gabin voulait malgré tout la réponse au niveau 1 seulement (question de recherche, pas de trading), la seule forme
défendable : une seule métrique pré-enregistrée (moyenne par date des 5 marchés, semaine 0 incluse), les marchés pris
un par un rapportés sans effet sur la décision, 1 essai au budget, et le rejet acté si p ≥ 0,05 sans aucune autre
définition, sous-période ou sous-ensemble de marchés. Ce n'est pas ma recommandation.

La décision (lancer plus tard, différer, abandonner) reste celle de Gabin.
