# DECISIONS — techniques et scientifiques (datées)

## 2026-12-02
- **Protocole** (labo/plan.toml) : exploration 2010-2014, construction 2015-2019, validation 2020-2023 (une ouverture),
  final 2024 → (autorisation écrite de Gabin). Univers figé : NQ, ES, RTY, YM, ZN, CL, GC, 6E.
- **Contamination** : la recherche bot-trading/quant n'a lu que 2020-2026 ; NQ 2010-2019 a servi aux familles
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
