# Bibliothèque d'hypothèses — index

| Id | Titre | Catégorie | Statut | Sources (contraires) | Lucid | Effet attendu / détectable (R) |
|---|---|---|---|---|---|---|
| HYP-001 | Dérive avant les annonces du FOMC | annonces | rejetee_avant_experience | S01 (S03, S04) | oui | 0.05 / 0.537 |
| HYP-002 | Prime des semaines paires du cycle FOMC | annonces | candidate | S02 | oui | 0.08 / 0.155 |
| HYP-003 | Prime des jours d'annonces macro programmées | annonces | candidate | S13 | oui | 0.1 / 0.277 |
| HYP-004 | Tournant du mois (besoins de liquidité de fin de mois) | calendrier | candidate | S16, S17, S11 | oui | 0.08 / 0.245 |
| HYP-005 | Mise ajustée à la volatilité | volatilite | exclue | S12 | oui | 0.0 / None |
| HYP-006 | Momentum de séries temporelles (1 à 12 mois) | momentum | exclue | S19 | non | 0.0 / None |
| HYP-007 | Avance d'un marché sur l'autre (découverte des prix sur les E-mini) | intermarche | exclue | S15 | non | 0.0 / None |
| HYP-008 | Dérive après une annonce macro (sauts de prix) | annonces | exclue | S14, S18 (S14) | oui | 0.0 / None |
| HYP-009 | Dérive de nuit des indices | intersession | testee | S05 | oui | 0.19 / 0.127 |
| HYP-010 | Momentum de fin de séance | momentum | testee | S06, S07 | oui | 0.2 / 0.127 |
| HYP-011 | Retour après excès (fourniture de liquidité) | reversal | testee | S08 | oui | 0.0 / 0.259 |
| HYP-012 | Périodicité intrajournalière | microstructure | testee | S09, S20 | oui | 0.0 / 0.127 |
| HYP-013 | Nuit contre jour au niveau des entreprises (« tug of war ») | intersession | exclue | S10 | non | 0.0 / None |

## Candidates, par priorité (barème fixe, voir desk/directeur/bibliotheque.py)

+4 — **HYP-002 Prime des semaines paires du cycle FOMC** : +1 effet attendu ≥ moitié de l'effet détectable; +1 source à comité de lecture; +1 tenue longue (coûts faibles en R); +1 données gratuites disponibles → V2 passé le 2026-12-02 : « à lancer » (coût min 0,026 R ; requis 0,118 R ; détectable 0,111 / 0,121 R)
+3 — **HYP-003 Prime des jours d'annonces macro programmées** : +1 source à comité de lecture; +1 tenue longue (coûts faibles en R); +1 données gratuites disponibles → V2 obligatoire : à faire après codage de la famille et du calendrier
+3 — **HYP-004 Tournant du mois (besoins de liquidité de fin de mois)** : +1 source à comité de lecture; +1 plusieurs sources concordantes; +1 tenue longue (coûts faibles en R); +1 données gratuites disponibles; -1 voisin connu rejeté ⚠ voisin connu : quant H5 : rééquilibrage de fin de mois (QQQ/TLT journalier), rejetée → V2 obligatoire : à faire après codage de la famille

## Sources

- **S01** David O. Lucca, Emanuel Moench (2015). « The Pre-FOMC Announcement Drift ». The Journal of Finance, 70, 329-371. https://doi.org/10.1111/jofi.12196
- **S02** Anna Cieslak, Adair Morse, Annette Vissing-Jorgensen (2019). « Stock Returns over the FOMC Cycle ». The Journal of Finance, 74, 2201-2248. https://doi.org/10.1111/jofi.12818
- **S03** Alexander Kurov, Marketa Halova Wolfe, Thomas Gilbert (2021). « The Disappearing Pre-FOMC Announcement Drift ». Finance Research Letters, 40, 101781. https://doi.org/10.1016/j.frl.2020.101781
- **S04** Arik Ben Dor, Carlo Rosa (2019). « The Pre-FOMC Announcement Drift: An Empirical Analysis ». The Journal of Fixed Income, 28(4), 60-72. https://doi.org/10.3905/jfi.2019.28.4.060
- **S05** Nina Boyarchenko, Lars Christian Larsen, Paul Whelan (2023). « The Overnight Drift ». The Review of Financial Studies, 36, 3502-3547. https://doi.org/10.1093/rfs/hhad020
- **S06** Lei Gao, Yufeng Han, Sophia Zhengzi Li, Guofu Zhou (2018). « Market intraday momentum ». Journal of Financial Economics, 129, 394-414. https://doi.org/10.1016/j.jfineco.2018.05.009
- **S07** Guido Baltussen, Zhi Da, Sten Lammers, Martin P.E. Martens (2021). « Hedging demand and market intraday momentum ». Journal of Financial Economics, 142, 377-403. https://doi.org/10.1016/j.jfineco.2021.04.029
- **S08** Stefan Nagel (2012). « Evaporating Liquidity ». Review of Financial Studies, 25, 2005-2039. https://doi.org/10.1093/rfs/hhs066
- **S09** Steven L. Heston, Robert A. Korajczyk, Ronnie Sadka (2010). « Intraday Patterns in the Cross-section of Stock Returns ». The Journal of Finance, 65, 1369-1407. https://doi.org/10.1111/j.1540-6261.2010.01573.x
- **S10** Dong Lou, Christopher Polk, Spyros Skouras (2019). « A tug of war: Overnight versus intraday expected returns ». Journal of Financial Economics, 134, 192-213. https://doi.org/10.1016/j.jfineco.2019.03.011
- **S11** Erkko Etula, Kalle Rinne, Matti Suominen, Lauri Vaittinen (2020). « Dash for Cash: Monthly Market Impact of Institutional Liquidity Needs ». The Review of Financial Studies, 33, 75-111. https://doi.org/10.1093/rfs/hhz054
- **S12** Alan Moreira, Tyler Muir (2017). « Volatility-Managed Portfolios ». The Journal of Finance, 72, 1611-1644. https://doi.org/10.1111/jofi.12513
- **S13** Pavel Savor, Mungo Wilson (2013). « How Much Do Investors Care About Macroeconomic Risk? Evidence from Scheduled Economic Announcements ». Journal of Financial and Quantitative Analysis, 48, 343-375. https://doi.org/10.1017/S002210901300015X
- **S14** Torben G. Andersen, Tim Bollerslev, Francis X. Diebold, Clara Vega (2003). « Micro Effects of Macro Announcements: Real-Time Price Discovery in Foreign Exchange ». American Economic Review, 93, 38-62. https://doi.org/10.1257/000282803321455151
- **S15** Joel Hasbrouck (2003). « Intraday Price Formation in U.S. Equity Index Markets ». The Journal of Finance, 58, 2375-2400. https://doi.org/10.1046/j.1540-6261.2003.00609.x
- **S16** Josef Lakonishok, Seymour Smidt (1988). « Are Seasonal Anomalies Real? A Ninety-Year Perspective ». Review of Financial Studies, 1, 403-425. https://doi.org/10.1093/rfs/1.4.403
- **S17** John J. McConnell, Wei Xu (2008). « Equity Returns at the Turn of the Month ». Financial Analysts Journal, 64(2), 49-64. https://doi.org/10.2469/faj.v64.n2.11
- **S18** Michael J. Fleming, Eli M. Remolona (1999). « Price Formation and Liquidity in the U.S. Treasury Market: The Response to Public Information ». The Journal of Finance, 54, 1901-1915. https://doi.org/10.1111/0022-1082.00172
- **S19** Tobias J. Moskowitz, Yao Hua Ooi, Lasse Heje Pedersen (2012). « Time Series Momentum ». Journal of Financial Economics, 104, 228-250. https://doi.org/10.1016/j.jfineco.2011.11.003
- **S20** Vincent Bogousslavsky (2016). « Infrequent Rebalancing, Return Autocorrelation, and Seasonality ». The Journal of Finance, 71, 2967-3006. https://doi.org/10.1111/jofi.12436
