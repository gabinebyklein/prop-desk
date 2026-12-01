# Prop Desk

**Une mini-agence d'agents IA qui cherche, teste et rejette des stratégies de trading sur 16 ans de Nasdaq à la minute, puis règle un bot sur les règles exactes des prop firms (FTMO, Topstep, Tradeify).**

Page du projet : https://prop-desk-drab.vercel.app

Des agents Claude proposent et critiquent. Du code Python teste et décide. Aucun agent ne peut changer un verdict ni passer un ordre.

## Le principe : les 4 étapes d'un bot, faites sérieusement

| Étape | Ce que dit la méthode virale | Ce qu'il a fallu ajouter |
|---|---|---|
| 1. Données | 16 ans de barres d'une minute | Nasdaq 100, nov. 2010 → nov. 2026, 3 721 séances. La doc annonce une heure fixe, les fichiers suivent l'heure d'été : un contrôle le vérifie **année par année** (`desk/donnees.py`). |
| 2. Backtest | Compter les frais et le glissement | Entrée à la barre suivante, stop compté d'abord si stop et cible tombent dans la même minute, 2 points de frais par aller-retour, puis le double. Chaque trade garde son pire et son meilleur moment : les prop firms jugent le flottant. |
| 3. Construire, puis tester à l'aveugle | Construire sur 2010-2020, tester sur 2020-2026, battre un pile ou face | Le « coffre » 2020 → aujourd'hui ne s'ouvre qu'**une fois par idée**, et le seuil se durcit à chaque ouverture (Bonferroni). Grille de réglages limitée et pénalisée. |
| 4. Courtier, Discord, bouton d'arrêt | Ordres avec TP et SL, alertes Discord, kill switch | Papier par défaut, Tradovate (Topstep, Tradeify) et MT5 (FTMO). Le bot **refuse le réel** pour une stratégie que l'agence n'a pas validée. |

## L'agence

```
Chercheur (IA) → Testeur (code) → Avocat du diable (IA) → Risque & prop (code) → Ingénieur (code) → Directeur (IA)
```

- **Chercheur** : choisit une famille publique (cassure d'ouverture, Donchian, momentum intrajournalier, gap, retour à la moyenne) et écrit **avant tout test** qui achète ou vend et pourquoi. Il ne voit jamais le coffre.
- **Testeur** : construction 2010-2019 contre un pile ou face, puis coffre. Seuils écrits d'avance dans `desk/validation.py`.
- **Avocat du diable** : cherche l'accident. Il peut retirer sa confiance, jamais repêcher une idée.
- **Risque & prop** : rejoue des centaines de challenges décalés, par firme et par mise, et garde la meilleure espérance par tentative.
- **Ingénieur** : écrit `bots/<idée>/bot.toml`.
- **Directeur** : écrit le mémo de séance et oriente la suivante.

Chaque idée reste au registre (`registre/idees.jsonl`), gagnante ou non : c'est ce qui empêche d'essayer cent variantes et de montrer la meilleure.

## Résultats

Au 26 novembre 2026 : **12 idées** proposées par les agents (cassure d'ouverture, momentum de fin de séance, gap, Donchian, retour à la moyenne), **12 rejetées dès la construction**. Aucune ne bat un pile ou face sur 2010-2019 une fois compté le nombre de réglages essayés. Le coffre 2020 → 2026 a été ouvert 0 fois. Aucun bot n'a donc le droit de passer en réel : c'est le résultat attendu d'un protocole honnête sur des stratégies publiques.

**Ce que vaut un challenge sans aucun avantage** (pile ou face : un trade par jour à 10:00, stop à 0,15 ATR, cible 2 R ; tentatives décalées de 2020 à 2026 ; puis 63 séances de compte financé et ses retraits) :

| Firme | Meilleure mise | Réussite | Frais moyens | Coût d'un compte | Espérance par tentative |
|---|---|---|---|---|---|
| FTMO 2-Step 100K | 1,50 % | 32,0 % | 593 $ | 1 852 $ | +1 455 $ |
| FTMO 1-Step 100K | 1,00 % | 38,3 % | 548 $ | 1 431 $ | +1 280 $ |
| Topstep Trading Combine 50K | 1,50 % | 18,9 % | 77 $ | 409 $ | +133 $ |
| Tradeify Select 50K | 1,00 % | 20,2 % | 174 $ | 860 $ | +47 $ |

- **Un pile ou face passe le FTMO 2-Step 32 % du temps.** Toute stratégie doit être jugée contre ce chiffre, pas contre zéro.
- **L'espérance positive ne vient pas d'un talent** mais de l'asymétrie du contrat : la firme encaisse les pertes au-delà du plancher, le trader garde 80 à 90 % des gains. C'est un modèle (retraits au plus tôt, aucun impôt), pas un conseil d'achat.
- **Les mêmes frais pesaient 13 fois plus lourd en 2012** (0,38 R par trade, Nasdaq à 2 641) qu'en 2026 (0,03 R). Une stratégie « qui marche depuis 2020 » peut simplement profiter de frais devenus négligeables : c'est pour ça que la construction juge le sens du signal contre le pile ou face, pas le gain net.

## Le moteur de règles des prop firms

`desk/regles.py` simule un compte trade par trade, flottant compris :

- perte maximale **fixe** (FTMO 2-Step), **qui suit la clôture** (Topstep, Tradeify, FTMO 1-Step) ou **qui suit le flottant** (intraday trailing), avec blocage éventuel ;
- perte maximale du jour, éliminatoire (FTMO) ou non (Topstep coupe la journée) ;
- règle de consistance (meilleur jour ≤ x % du gain), jours minimum, plafond de contrats (entiers : 1 micro = 2 $ par point) ;
- compte financé : cycles de retrait, plafonds, part du trader, remboursement des frais (FTMO).

Les règles de chaque firme sont dans `firmes/*.toml`, avec les pages officielles et la date de lecture (26/11/2026). Apex et Lucid ne sont pas simulés : pages officielles inaccessibles ou prix non publiés. Plutôt rien qu'un chiffre inventé.

## Mon challenge : ton compte, lu en direct

L'onglet « Mon challenge » de la page lit un compte MT5 réel et calcule la mise qui maximise les chances de passer le challenge, avec les règles exactes de la firme ramenées à la taille du compte.

1. `web/telechargements/PropDeskPont.mq5` : un programme MT5 **en lecture seule** (il ne passe aucun ordre). Il écrit toutes les 30 secondes le solde, les positions et l'historique dans `propdesk_compte.json` (fichiers communs de MT5).
2. En direct : `python -m desk compte` sert la page sur `http://127.0.0.1:4430/#monchallenge` et lui donne le fichier ; la page se met à jour seule. Sans rien installer : déposer le fichier sur la page en ligne.
3. La page mesure la façon de trader (réussite, R par trade, trades par jour), puis rejoue 2 000 suites de journées tirées de l'historique du trader, pour 7 mises et deux arrêts du jour : chance de réussir, de perdre le compte, durée médiane.

Le calcul se fait dans le navigateur (`web/moteur.js`) : rien ne quitte l'ordinateur. `tests/test_moteur.py` vérifie que ce moteur JavaScript juge un compte exactement comme `desk/regles.py`. Le bot ne trade pas le compte tant qu'aucune stratégie n'a passé le coffre.

## Lancer

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
outils/telecharger.sh                       # données HistData (gratuites, non redistribuables)
python -m desk agence --idees 3             # une séance de l'agence (DESK_IA = api | claude-code | demo)
python -m desk contrat                      # ce que vaut chaque firme pour un trader sans avantage
python -m desk bot --jours 5                # le bot d'exemple rejoue 5 séances, en papier
python -m desk bot --direct                 # en direct, papier (flux Yahoo retardé)
python -m desk stop                         # le bouton d'arrêt
python -m desk site                         # met à jour la page web (web/)
python -m desk compte                       # « Mon challenge » en direct depuis le pont MT5
outils/seance.sh                            # une séance sans personne (pour une tâche planifiée)
pytest                                      # 27 tests
```

Variables (fichier `.env`, voir `.env.exemple`) : `ANTHROPIC_API_KEY` ou `DESK_IA=claude-code`, `DISCORD_WEBHOOK`, identifiants Tradovate.

## Tests

- `test_regles.py` : chaque type de perte maximale, la perte du jour au flottant, la taille entière et le plafond ;
- `test_futur.py` : aucune stratégie ne lit une barre qu'elle n'aurait pas vue en direct ;
- `test_bot.py` : le bot en papier donne **exactement** les mêmes trades que le backtest sur 30 séances ; le bouton d'arrêt solde tout ; le réel est refusé sans validation ;
- `test_agence.py` : une séance complète sans IA ; une grille hors bibliothèque est refusée ; un veto ne peut que rejeter.
- `test_moteur.py` : le moteur JavaScript de « Mon challenge » donne le même verdict que le moteur Python, trade par trade.

## Limites

- Données gratuites d'indice (CFD), pas de contrat à terme : écart achat/vente et glissement sont des hypothèses (2 points, testé à 4).
- Les retraits du compte financé sont modélisés sur 63 séances d'après les règles publiées ; les firmes changent leurs règles souvent.
- Les branchements Tradovate et MT5 suivent la documentation officielle mais **n'ont pas été testés avec un vrai compte**. MT5 ne tourne que sous Windows.
- Rien ici n'est un conseil d'investissement.

## Structure

```
desk/donnees.py      16 ans de barres d'une minute, horloge vérifiée
desk/backtest.py     exécution, frais, pire/meilleur moment, test du pile ou face
desk/strategies.py   la bibliothèque de familles (et le pile ou face de référence)
desk/validation.py   construction, coffre, seuils
desk/regles.py       le moteur de règles des prop firms
desk/taille.py       nombre de contrats et garde-fous (le même code dans le simulateur et le bot)
desk/challenge.py    tentatives décalées, espérance par tentative, comparaison au hasard
desk/compte.py       « Mon challenge » en direct : sert la page et le fichier du pont MT5
web/moteur.js        lecture du compte, statistiques, simulation et optimisation de la mise
desk/agence.py       les agents et le registre ; desk/prompts/ leurs consignes
desk/ia.py           API Claude, Claude Code ou mode démo
desk/bot/            le bot : flux, courtiers, Discord, bouton d'arrêt
firmes/              une fiche de règles par firme, sources et date
web/                 la page du projet (aucun calcul, lit web/data/desk.json)
```

Conçu avec Claude (Claude Code). Licence MIT.
