# DECISIONS — techniques et scientifiques (datées)

> **Note du 24 décembre 2026, expérience L1.** La phrase disant que, sans avantage, LucidFlex perd toujours ou n'a aucune « valeur de loterie » est retirée. Une simulation plus récente donne 10 à 20 % de réussite sans avantage, contre 1 à 12 % dans L1, et l'écart n'est pas expliqué. Le texte ci-dessous reste tel qu'il a été écrit.

## 2026-12-02
- **Protocole** (labo/plan.toml) : exploration 2010-2014, construction 2015-2019, validation 2020-2023 (une ouverture),
  final 2024 → (autorisation écrite de Gabin). Univers figé : NQ, ES, RTY, YM, ZN, CL, GC, 6E.
- **Contamination** : la recherche privée n'a lu que 2020-2026 ; NQ 2010-2019 a servi aux familles
  Prop Desk I001-I018. Les autres marchés ont servi de variables 2020-2026. Détail : labo/contamination.toml.
- **Statistiques retenues** : bootstrap stationnaire (blocs ~ n^(1/3)) ; regroupement par date pour plusieurs marchés ;
  Romano-Wolf aux portes ; Benjamini-Yekutieli en exploration seulement ; DSR sur les finalistes avec le nombre
  d'essais du registre ; PBO dans la grille d'une famille ; validation purgée seulement si ML. Pas de scipy
  (statistics.NormalDist suffit).
- **Horloge (E0)** : trois tests ont rejeté à tort des horloges justes (pic à 09:30 / 08:30 par médiane de 10 min ;
  corrélation minute par minute avec NQ ; minute du plus gros mouvement du jour), car un décalage d'une heure
  fait tomber 08:30 sur 09:30 et 10:00 sur 11:00. Test retenu, validé sur deux faux décalages détectés :
  profil été contre hiver à décalage 0 (heure d'été) ; décalage constant contre NQ pour les indices, pic de 08:30
  pour l'or et les devises (vérifié à la main sur les NFP 2011 et 2015). On ne réécrit plus ce test pour qu'un marché passe.
- **Séances proxies** : au moins 330 barres 09:30-16:00 (SPXUSD saute des minutes ; le seuil de 370 écartait
  40-70 % des jours certaines années, surtout les calmes). Fixé avant tout résultat.
- **Coûts** : 3 ticks aller-retour (base), 6 ticks (stress), en équivalent futures. Commissions Lucid officielles :
  MNQ / MES 0,50 $ par côté, NQ / ES 1,75 $ par côté (Help Center, « Approved Products and Commissions »).
- **D1** : les deux candidats NQ sont non répliqués → archivés, sans variante.
- **Ordre des familles revu** : le retour après excès passe derrière (6 rejets sur NQ 2010-2019 : I006-I010, I012) ;
  priorité à la périodicité intrajournalière (jamais testée), puis la dérive de nuit (possible chez Lucid : trading
  de nuit autorisé, à plat à 16:45), puis la volatilité conditionnelle pour la mise.
- **Lucid (sources officielles lues le 2 déc)** : LucidFlex 25K/50K/100K/150K, objectif 1 250/3 000/6 000/9 000 $,
  perte max 1 000/2 000/3 000/4 500 $ suiveuse en fin de journée, verrouillée à départ + 100 $ ; contrats max
  2/4/6/10 minis (20/40/60/100 micros) ; consistance 40 % en évaluation ; financé sans consistance ; retrait :
  5 jours au gain minimum (100/150/200/250 $), ≥ 500 $, ≤ 50 % du profit plafonné (1 000/2 000/2 500/3 000 $),
  90/10, 5 retraits puis passage en live à leur discrétion. Positions fermées à 16:45 ET. Bots et copieurs
  autorisés ; HFT, microscalping (> 50 % des gains en ≤ 5 s) et couverture interdits. Plateformes citées :
  NinjaTrader, Tradovate, plateformes Rithmic ; TradingView non cité. **Prix inconnus** → verrouillés dans le simulateur.
- **Pile ou face FTMO (audit)** : 32 % / +1 455 $ du README = un seul tirage + meilleure mise choisie après coup.
  Sur 50 tirages : ~25 %, +870 $ médian ; seuil de frais ~5 pts ; sur 10 tentatives, médiane −1 821 $.
  À corriger dans le README avant toute publication.
- **Étalonnage (C0 → C1)** : un sens aléatoire avec stop et cible asymétriques n'est PAS un zéro (espérance dépendante
  de la dynamique du marché) ; l'étalonnage du juge se fait sur un gain symétrique (sortie à heure fixe). Juge calibré : 3 %.
- **O1 figé avant l'achat des données** (forme la plus forte de pré-enregistrement) ; données achetées jusqu'à fin 2023
  seulement, le test final 2024 → n'étant acheté qu'après autorisation. Pas d'ajustement des séries continues :
  stratégie intrajournalière, jours de changement d'échéance exclus.
- **Après D2** : les coûts d'un trade de 30 min (3 ticks) valent ~0,24 R quand R = mouvement habituel de la tranche.
  Les prochaines familles privilégient des détentions plus longues (heures), où le coût pèse moins par rapport au mouvement :
  dérive de nuit (Lucid autorise le trading de nuit tant qu'on est à plat à 16:45), mise ajustée à la volatilité.
- **Moteur générique (cœur, vision du 2 déc)** : une idée = un plugin de famille + un pré-enregistrement ; 9 variantes au plus ;
  trois niveaux jugés séparément (phénomène avant frais / stratégie après frais / prop). Chaque variante compte comme un essai
  (labo.essais_total, utilisé par le DSR) ; étalonnages et références exclus du compte.
- **Niveau 3 par scénarios** : les règles Lucid inconnues (déclenchement de la perte max) sont traitées en scénarios explicites,
  le prix inconnu en prix d'équilibre ; rien n'est supposé en silence.
- **L1** : sans avantage, Lucid n'a aucune valeur de loterie (5 jours gagnants, retrait ≤ 50 %, plancher figé après retrait) :
  le niveau 3 n'a de sens qu'après une stratégie validée aux niveaux 1 et 2.
- **Séance du dimanche** : desk/autonome.py remplace l'ancienne agence (qui contournait le laboratoire). Une expérience par
  semaine, famille du catalogue, grille dans les bornes, construction seulement, doublons et sauvetages refusés par le code.
- **Démo papier arrêtée** (2 déc) : launchd com.gabin.orbpapier déplacé dans un dossier privé ;
  ORB et cassure 10:00 rejetées (D1), F1-F4 et boîte 12:00 jamais validées. Aucune n'est candidate.
- **Archives des familles** (labo/archives.toml) : une famille rejetée sur un marché, y compris avant le moteur
  (I001-I018, quant), est refusée sur ce marché, par le code, pour toute proposition.
- **Régime de volatilité** : traité comme une condition commune aux familles, avec une prédiction écrite d'avance
  (agité > calme), pas comme une famille de plus : moins de tests, plus d'information.
- **Critères OBJECTIFS d'achat de données** (fixés le 2 déc, après D3-D5, avant tout achat) :
  A. Données futures OHLCV (57 $, RTY/YM/ZN/6E) : achat justifié si une famille passe le niveau 2 sur les proxies
     (il faut alors des marchés jamais vus pour la valider), OU si une famille passe le niveau 1 avec un effet
     avant frais ≥ 2 × le coût aller-retour MESURÉ, et que son mécanisme s'applique à ces marchés. Aujourd'hui : NON rempli.
  B. Cotations (bbo-1m, meilleure offre / demande chaque minute) : achat justifié si au moins 2 familles passent le
     niveau 1 et n'échouent au niveau 2 QUE par les frais (net avant frais > 0, net après frais < 0). Aujourd'hui :
     REMPLI (D3 nuit, D5 momentum). Devis gratuit : `outils/databento_devis.py --couts`.
  C. Après mesure des frais : le modèle de coûts mesuré est écrit et figé AVANT de rejuger quoi que ce soit, il
     s'applique à TOUTES les expériences passées et futures à l'identique, et le rejugement est un nouvel essai
     compté. Ce n'est pas un sauvetage tant que le modèle de coûts est fixé sans regarder les résultats rejugés ;
     il ne se fera qu'avec l'accord de Gabin.
- **Bug trouvé et corrigé (2 déc)** : 7 entrées de contamination (D2, D3) écrites par une boucle zsh avaient un champ
  « marche » illisible (« ES 2010-11-15 ») : la garde les ignorait. Aucune décision faussée (les pré-enregistrements
  déclaraient ces contaminations), mais un test vérifie désormais que les registres du laboratoire sont bien formés.
- **Coûts de D3 / D5 (2 déc, sans aucun achat)** : test de nécessité sur les résultats déjà inscrits (outils/plafond_couts.py) :
  la porte E2 exigerait ≤ 0,97 tick (D3) et ≤ 1,07 tick (D5) aller-retour, alors que le plancher physique avec ordres au
  marché est ≥ 1,28 tick (ES) à 3,0 ticks (MNQ) avec les commissions Lucid officielles. Des cotations mesurées ne peuvent pas
  changer ces verdicts → l'achat de cotations n'est PAS recommandé pour D3/D5 (le critère B est rempli, mais il ne suffit pas :
  il faudrait aussi que la mesure puisse changer une décision). Protocole R1 préparé (labo/protocoles/), non figé, non exécuté.
  Interdiction de Gabin du 2 déc : AUCUN achat, crédit ou dépense sans son autorisation explicite dans une conversation ultérieure.
- **Filtre de viabilité intégré au moteur (2 déc)** : desk/couts.py + labo/contrats.toml. Audit de l'ancien calcul :
  (1) 3 ticks de base codés en dur, (2) marchés regroupés alors qu'un tick ne vaut pas la même chose partout. Le
  filtre calcule désormais, trade par trade et contrat par contrat (mini par défaut, micro si le pré-enregistrement le
  dit), le coût physique minimal en R (1 tick d'écart + commissions Lucid). Recalcul exact : D3 +0,03 R et D5 +0,004 R
  à la porte E2 au coût minimal (< 0,08) → conclusion inchangée. Si aucune variante n'est viable, rejet immédiat
  (porte « viabilite »), sans calculer les statistiques du niveau 2. Commission inconnue (ZN, M6E) → pas de rejet
  par ce filtre, verdict « plancher inconnu ».
- **V2 préfiltre d'amplitude** : n'utilise que la TAILLE des mouvements (jamais leur sens) sur l'exploration, accès
  journalisé (labo.acces_amplitude) ; effet plausible maximal fixé à 0,25 R avant usage (labo/prefiltre.toml). Rétro-test :
  D5 aurait été écartée (9/9 irréalistes), D4 signalée en partie sous-puissante, D3 laissée passer (c'est voulu : le
  préfiltre écarte l'impossible, pas l'incertain).
- **Research Director évalué sur la qualité de ses décisions** (journal + indicateurs, docs/RESEARCH-DIRECTOR.md) ; le nombre
  de stratégies validées n'est pas un indicateur. Modes d'autonomie dans labo/mode.toml, changés seulement par Gabin.
- **RD2 (2 déc)** : aucune référence de mémoire ; vérification par Crossref / OpenAlex / Semantic Scholar (deux DOI de mémoire
  étaient faux). Pré-FOMC (HYP-001) rejetée AVANT expérience : ≈ 40 réunions en construction (puissance) et disparition
  documentée après 2015 (Kurov et al. 2021 ; Ben Dor & Rosa 2019). Candidates classées par un barème fixé d'avance ;
  constat honnête : leurs effets attendus sont sous l'effet détectable avec 5 ans de données gratuites.
- **RD2b / HYP-002 (2 déc)** : définitions reprises du TEXTE de Cieslak et al. (document de travail oct. 2015, extrait
  localement) et non de mémoire. Différences avec l'article documentées (séance de futures, contraste séance par séance,
  achat/vente). Calendrier : réunions programmées seulement, règle de publication prudente (1er janvier de l'année).
  V2 « à lancer » sans changer de seuil. Mais l'effet attendu d'après l'article (~0,08 R) est sous l'effet requis
  (0,118 R) et sous l'effet détectable : D6 préparé, non figé, non lancé ; quota hebdomadaire déjà consommé → décision de Gabin.
- **RD2d / D6 international (2 déc)** : étude de l'extension DAX/FTSE/Nikkei de Cieslak et al. sans aucune expérience,
  exploration seulement (accès journalisés, granularité « rendements non conditionnés »). Horloge des fichiers testée
  sur des ancres (08:30 et 09:30 New York, ouverture locale) : New York avec heure d'été pour les trois. Le Nikkei a
  échoué de peu à mon premier critère d'horloge (1,28 < 1,3, autres fuseaux ≤ 0,99) : critère remplacé par un critère
  d'écart (≥ 1,2, autres ≤ 1,1). Contrôle d'horloge, pas un seuil statistique ; signalé ici parce qu'il a été changé
  APRÈS avoir vu le résultat. Règles fixées avant tout rendement : jour valide (clôture, séance ≥ 50 %, prix non figé),
  rendement écarté s'il enjambe > 4 jours ouvrés (trou HistData 20-24 fév 2017).
  Constat : V2 surestimait la puissance de D6 (√2 marchés pour ES+NQ corrélés à 0,92 ; K effectif mesuré 1,04 ;
  détectable 0,126 R et non 0,111). Avec les 5 marchés : 0,101 R, puissance 58 % au mieux, 10 % si l'effet étranger est
  nul (dilution) ; niveau 2 inchangé. Recommandation : abandonner D6, pas de pré-enregistrement révisé, pas de
  variante. Décision laissée à Gabin. V2 elle-même NON modifiée (proposition V2b dans ROADMAP).
- **D6 abandonnée définitivement (Gabin, 2 déc)** : décision de Gabin sur la recommandation RD2d. D6 n'a jamais été
  figée ni lancée (aucun essai compté, registre inchangé). HYP-002 passe « rejetée avant expérience » ; cycle_fomc
  archivée sur ES et NQ pour qu'aucune session (autonome ou non) ne la repropose sous une autre forme.
