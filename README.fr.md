[English version](README.md)

# Prop Desk

**Un laboratoire de recherche qui cherche, teste et surtout rejette des stratégies de trading intraday, puis mesure ce que vaut chaque challenge de prop firm, règles exactes comprises. Le bot reste en papier tant qu'aucune stratégie n'a passé tout le protocole.**

Page du projet : https://prop-desk-drab.vercel.app. Le code de la page est dans [`web/`](web/), en ligne depuis le 22 décembre 2026.

Des agents Claude proposent et critiquent des hypothèses. Du code Python déterministe teste et décide. Aucun agent ne peut changer un verdict ni passer un ordre.

## Qui fait quoi

Projet de **Gabin Eby Klein**, étudiant en première année de gestion à l'iaelyon (Lyon).

- **Moi** : la direction du projet, l'autorisation de chaque expérience et de chaque dépense, les arbitrages quand les audits se contredisent.
- **Les agents IA (Claude)** : l'écriture du code et des tests, la lecture des articles, la relecture croisée.
- **Le code** : le verdict. Ni moi ni l'IA ne pouvons déclarer une stratégie valide à la main.

## Ce qui est public, ce qui ne l'est pas

| Public | Privé |
|---|---|
| Le moteur de test, le juge, le simulateur de prop firm | Les idées en cours |
| Les tests automatiques | Les réglages et les horaires encore sensibles |
| Les essais rejetés et leurs résultats | Toute règle qui passerait les tests |
| L'empreinte de chaque ligne du registre (`labo/registre-public.jsonl`) | Le registre complet et les données |

Dans la bibliothèque d'idées, les deux fiches « candidates » sont des **exemples inventés**, pour montrer le format.

## État au 22 décembre 2026

- **38 essais comptés, 0 avantage validé.** 7 montrent un effet réel avant frais, aucun ne passe le seuil après frais.
- **Trois équipes d'agents** (Engineering, Quant, Validation) travaillent séparément sous un coordinateur, puis se contredisent. Ce sont des agents distincts du même modèle, pas des auditeurs indépendants.
- **Juge final** (budget d'erreur de 5 % pour toute la vie du projet, Deflated Sharpe Ratio) : refusé par le premier audit, corrigé, accepté sous réserve. Il est versé à la branche de travail, inactif : aucun budget n'est ouvert et l'étape de validation reste refusée.
- **Données futures** : aucune dans le laboratoire. La recherche autonome sur futures reste bloquée par décision, et le code d'ordre réel a été retiré le 4 décembre.
- **2 427 tests automatiques** à la dernière suite complète, le 17 décembre.

La branche `main` publie la page et l'état du projet. Le code écrit depuis le 2 décembre reste sur une branche de travail locale, parce qu'elle contient des réglages issus d'une recherche privée.

### Voir la page en local

```
cd web && python3 -m http.server 4191
```

Un accueil qui se déroule et quatre pages : Résultats, Recherche, Agents, Méthode. HTML, CSS, JavaScript et WebGL2, sans dépendance ni étape de construction. Les chiffres viennent de `web/data/labo.json`, exporté du laboratoire ; la page Agents rejoue des documents datés, elle n'est pas en direct.

## État au 2 décembre 2026

- **18 stratégies publiques** testées sur le Nasdaq 2010-2019 : **18 rejetées** (`registre/idees.jsonl`).
- **Les 2 seules candidates** d'une recherche séparée sur 2020-2026 (1,6 million de règles générées, puis tri) ont été rejouées, **règles figées**, sur 4 marchés et 10 ans qu'elles n'avaient jamais vus : **aucune ne se réplique** (expérience D1, ci-dessous). Leurs réglages exacts viennent d'une recherche privée et ne sont pas publiés ; leurs résultats le sont.
- **Correction d'un résultat publié** : le « pile ou face qui passe le FTMO 2-Step 32 % du temps » (+1 455 $ par tentative) reposait sur **un seul tirage** et sur la meilleure mise choisie après coup. Sur 50 tirages : **environ 25 %** (entre 17 et 30 %), +870 $ d'espérance médiane, et l'espérance s'annule vers 5 points de frais par aller-retour. Pour un trader seul qui enchaîne 10 tentatives, la moyenne est positive mais **la médiane est de −1 821 $** : c'est une loterie, pas une stratégie.
- Le projet passe des CFD (FTMO, MT5) aux **futures** (Lucid Trading). Les règles officielles de Lucid sont saisies mais **verrouillées** tant que le prix et le mode de déclenchement de la perte maximale ne sont pas confirmés.

- **Moteur d'expérience générique** (`desk/moteur.py`) : une idée = un module de famille (`desk/familles/`) + un pré-enregistrement. Le juge rend **trois verdicts séparés** : le phénomène existe-t-il avant frais ? la stratégie est-elle rentable après frais ? est-elle exploitable aux règles d'une prop firm ?
- **D3, dérive de nuit** : premier **phénomène réel** détecté (acheter le Nasdaq ou le S&P la nuit, à heure fixe : +0,19 R avant frais, positif 5 années sur 5, absent sur l'or et l'euro), mais **stratégie rejetée** : les frais de futures mangent l'effet.
- **D4 et D5** : le retour après excès n'existe pas sur ES, l'or et l'euro ; le **momentum de fin de séance existe les jours agités** (+0,20 R avant frais, prédiction écrite d'avance confirmée), mais les frais d'une demi-heure le rendent non rentable. Deux phénomènes réels, deux stratégies rejetées : les **frais réels** sont désormais l'incertitude qui décide, et ils doivent être mesurés, pas supposés.
- **Filtre de viabilité économique** (`desk/couts.py`) : pour chaque contrat (NQ, MNQ, ES, MES, GC…), le moteur calcule le coût physique minimal d'un aller-retour (1 tick d'écart + commissions Lucid), l'effet avant frais nécessaire pour passer la porte, la marge restante, et rejette tout de suite une stratégie qui ne peut mathématiquement pas couvrir ses coûts.
- **L1, ligne de base Lucid** : pour un trader sans avantage, LucidFlex n'a aucune « valeur de loterie » (au plus 4 % des trajectoires obtiennent un retrait) : contrairement au FTMO 2-Step, seul un vrai avantage peut le rendre rentable.
- **Séance autonome encadrée** chaque dimanche (`desk/autonome.py`) : l'IA propose une expérience, le code impose le cadre (famille du catalogue, 9 variantes au plus, années de construction seulement, doublons et « sauvetages » refusés).

Aucune stratégie n'est validée. C'est le résultat attendu d'un protocole honnête sur des données publiques ; la suite est dans [ROADMAP.md](ROADMAP.md).

## Le laboratoire (décembre 2026)

Ce qui empêche de « trouver » une stratégie par hasard puis de se convaincre qu'elle marche :

| Garde-fou | Où |
|---|---|
| **Pré-enregistrement** : règles, marchés, périodes et critère de décision écrits AVANT le test, puis figés par une empreinte sha256. Une retouche après coup est détectée et refusée : nouvelle version = un essai de plus. | `desk/labo.py`, `labo/prereg/` |
| **Périodes protégées** : exploration 2010-2014, construction 2015-2019, validation 2020-2023 (ouverte une seule fois par hypothèse et par marché), test final 2024 → **verrouillé** (il faut une autorisation écrite, liée à l'empreinte du pré-enregistrement). | `labo/plan.toml`, `desk/labo.acces` |
| **Registre de contamination** : quelles années de quels marchés ont déjà été regardées, par quoi. Une expérience qui les touche doit le déclarer. | `labo/contamination.toml` |
| **Registre chaîné** : chaque expérience (version du code, empreinte des données, paramètres, résultats, verdict) s'ajoute avec l'empreinte de la ligne précédente ; une ligne retouchée casse la chaîne. | `labo/registre-public.jsonl` (empreintes), `desk/labo.py` |
| **Verdicts par du code** : seul `desk/portes.py` déclare une hypothèse rejetée ou retenue ; un verdict écrit à la main est refusé par le registre. | `desk/portes.py` |
| **Statistiques adaptées** : bootstrap par blocs stationnaires (dépendance entre jours), regroupement par date (plusieurs marchés le même jour = une observation), Romano-Wolf (tests multiples corrélés), Benjamini-Yekutieli (exploration), Deflated Sharpe Ratio, PBO par CSCV. | `desk/stats.py` |
| **Contrôle des données (E0)** : horloge vérifiée année par année (profil été contre hiver, et contre NQ ou contre le pic des chiffres de 08:30), séances incomplètes écartées selon une règle fixée avant tout résultat. | `desk/marches.py` |

Journal des décisions : [DECISIONS.md](DECISIONS.md) · expériences : [EXPERIMENTS.md](EXPERIMENTS.md) · état : [STATUS.md](STATUS.md).

## Expérience D1 : réplication des deux candidates

Règles figées (aucun réglage), Nasdaq, S&P 500, or, euro-dollar (HistData, 2010-2019), coûts en équivalent futures (3 ticks aller-retour, stress à 6) :

| Candidate | Trades | Espérance nette par date | IC 95 % (bootstrap par blocs) | p Romano-Wolf | Coûts stressés | Années positives | Verdict |
|---|---|---|---|---|---|---|---|
| Cassure de 10:00 | 3 223 | −0,061 R | [−0,108 ; −0,013] | 0,995 | −0,152 R | 11 % | **non répliquée** |
| ORB des jours calmes | 891 | −0,001 R | [−0,16 ; +0,17] | 0,76 | −0,126 R | 56 % | **non répliquée** |

Les 4 marchés valent environ 2 à 2,5 marchés indépendants (corrélation des résultats du même jour). Engagement pris avant le test : une candidate non répliquée est archivée, sans variante de sauvetage. Résultats complets : `labo/resultats/D1.json`.

## Le principe d'origine : les 4 étapes d'un bot, faites sérieusement

| Étape | Ce que dit la méthode virale | Ce qu'il a fallu ajouter |
|---|---|---|
| 1. Données | 16 ans de barres d'une minute | Nasdaq 100, nov. 2010 → nov. 2026 ; S&P 500, or, euro-dollar 2010-2019. Horloges vérifiées **année par année**. |
| 2. Backtest | Compter les frais et le glissement | Entrée à la barre suivante, stop compté d'abord si stop et cible tombent dans la même minute, frais puis frais stressés. Chaque trade garde son pire et son meilleur moment : les prop firms jugent le flottant. |
| 3. Construire, puis tester à l'aveugle | Construire sur 2010-2020, tester sur 2020-2026, battre un pile ou face | Le laboratoire ci-dessus : pré-enregistrement, périodes protégées, registres, tests multiples corrigés. |
| 4. Courtier, Discord, bouton d'arrêt | Ordres avec TP et SL, alertes Discord, kill switch | Papier par défaut. Le bot **refuse le réel** pour une stratégie non validée. |

## L'agence

```
Chercheur (IA) → Testeur (code) → Avocat du diable (IA) → Risque & prop (code) → Ingénieur (code) → Directeur (IA)
```

- **Chercheur** : choisit une famille et écrit **avant tout test** qui achète ou vend et pourquoi.
- **Testeur** : construction contre un pile ou face, seuils écrits d'avance (`desk/validation.py`).
- **Avocat du diable** : cherche l'accident ; il peut retirer sa confiance, jamais repêcher une idée.
- **Risque & prop** : rejoue des centaines de challenges décalés, par firme et par mise.
- **Ingénieur** : écrit `bots/<idée>/bot.toml`. **Directeur** : écrit le mémo de séance.

## Le moteur de règles des prop firms

`desk/regles.py` simule un compte trade par trade, flottant compris :

- perte maximale **fixe**, **qui suit la clôture** ou **qui suit le flottant**, avec blocage éventuel (Lucid : figée à départ + 100 $) ;
- perte maximale du jour, éliminatoire ou non ; règle de consistance ; jours minimum ; plafond de contrats en entiers ;
- compte financé : cycles de retrait, jours gagnants minimum, plafonds, part du trader, remboursement des frais, **nombre maximal de retraits** (Lucid : 5 puis passage en live).

Les règles de chaque firme sont dans `firmes/*.toml`, avec les pages officielles et la date de lecture. Une firme dont une règle reste **inconnue** (champ `inconnus`) n'est pas simulée : le simulateur refuse plutôt que de supposer. C'est le cas de **LucidFlex 25K à 150K** (règles relevées le 2 décembre 2026 sur les pages officielles ; prix et déclenchement de la perte maximale à confirmer).

## Archivé : « Mon challenge » et le garde-fou MT5

Le projet a d'abord suivi un compte FTMO en direct : `web/telechargements/PropDeskPont.mq5` (lecture seule) et `PropDeskGardeFou.mq5` (ferme et bloque avant les limites, ne prend jamais de position), avec le moteur JavaScript `web/moteur.js` (vérifié contre `desk/regles.py` par `tests/test_moteur.py`). Ce volet est conservé mais n'est plus développé depuis le passage aux futures.

## Lancer

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
outils/telecharger.sh                          # Nasdaq 100 HistData (gratuit, non redistribuable)
outils/telecharger_histdata.sh spxusd 2010 2019   # autres marchés gratuits
python -m desk agence --idees 3                # une séance de l'agence (DESK_IA = api | claude-code | demo)
python -m desk bot --jours 5                   # le bot d'exemple rejoue 5 séances, en papier
python -m desk stop                            # le bouton d'arrêt
pytest                                         # tests
```

## Tests

- `test_labo.py` : pré-enregistrement retouché refusé, test final sans autorisation refusé, validation ouverte une seule fois, contamination non déclarée refusée, registre trafiqué détecté, verdict écrit à la main refusé ;
- `test_stats.py` : bootstrap (élargi par la dépendance), Romano-Wolf, BY, DSR, PBO, nombre effectif de marchés, sur des cas dont on connaît la réponse ;
- `test_regles.py` : chaque type de perte maximale, flottant, plafonds, firme verrouillée, plafond de retraits ;
- `test_futur.py` : aucune stratégie ne lit une barre qu'elle n'aurait pas vue en direct ;
- `test_bot.py` : le bot en papier donne exactement les mêmes trades que le backtest ; le réel est refusé sans validation ;
- `test_agence.py`, `test_moteur.py`.

## Limites

- Données gratuites d'indices et de devises (prix bid, sans volume), pas encore de contrats à terme : tout résultat positif devra être confirmé sur futures.
- Les firmes changent leurs règles souvent ; chaque fiche porte sa date de lecture.
- Les branchements de courtier n'ont pas été testés avec un vrai compte.
- Rien ici n'est un conseil d'investissement.

## Structure

```
desk/labo.py         pré-enregistrement, garde des périodes, registre chaîné
desk/stats.py        bootstrap par blocs, Romano-Wolf, BY, DSR, PBO
desk/portes.py       les seuls verdicts
desk/marches.py      plusieurs marchés, contrôle E0 (horloge, séances)
desk/donnees.py      Nasdaq 100 à la minute, horloge vérifiée
desk/backtest.py     exécution, frais, pire/meilleur moment, pile ou face
desk/strategies.py   la bibliothèque de familles
desk/validation.py   construction et coffre de l'agence
desk/regles.py       le moteur de règles des prop firms
desk/taille.py       nombre de contrats et garde-fous
desk/challenge.py    tentatives décalées, compte financé, retraits
desk/agence.py       les agents et leur registre ; desk/ia.py l'accès à l'IA
desk/bot/            le bot : flux, courtiers, Discord, bouton d'arrêt
labo/                plan, contamination, calendriers, registre, résultats
firmes/              une fiche de règles par firme, sources et date
web/                 la page du projet
```

Conçu avec Claude (Claude Code). Tous droits réservés, lecture libre : voir [LICENSE](LICENSE).
