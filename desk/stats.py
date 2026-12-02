"""Les outils statistiques du laboratoire, choisis pour notre situation (2e audit, 2 déc 2026) :

- bootstrap par blocs stationnaires (Politis & Romano, 1994) : intervalles de confiance et p-valeurs
  qui respectent la dépendance d'un jour sur l'autre ;
- moyenne groupée par date (`par_date`) : plusieurs marchés le même jour comptent pour UNE observation,
  ce qui équivaut à des erreurs groupées par date ; + nombre effectif de marchés K / (1 + (K-1) ρ̄) ;
- Romano & Wolf (2005), pas à pas : p-valeurs ajustées pour K stratégies corrélées (« la meilleure de K ») ;
- Benjamini & Yekutieli (2001) : taux de fausses découvertes sous dépendance, pour l'EXPLORATION seulement ;
- Deflated Sharpe Ratio (Bailey & López de Prado, 2014) : Sharpe corrigé du nombre d'essais ;
- PBO par CSCV (Bailey, Borwein, López de Prado & Zhu, 2017) : dans la grille d'UNE famille.
Références citées de mémoire ; les formules sont testées dans tests/test_stats.py.
Tout est déterministe (graine fixée).
"""
from __future__ import annotations

import itertools
import math

from statistics import NormalDist

import numpy as np
import pandas as pd

_N = NormalDist()

GRAINE = 20261202


def longueur_bloc(n: int) -> float:
    """Longueur moyenne des blocs : n^(1/3), règle simple et classique."""
    return max(1.0, n ** (1 / 3))


def indices_stationnaires(n: int, l_moy: float, rng) -> np.ndarray:
    """Un rééchantillon de 0..n-1 : blocs de longueur géométrique (moyenne l_moy), recollés en cercle."""
    p = 1.0 / l_moy
    idx = np.empty(n, dtype=np.int64)
    i = int(rng.integers(n))
    for t in range(n):
        if t > 0 and rng.random() < p:
            i = int(rng.integers(n))
        idx[t] = i
        i = (i + 1) % n
    return idx


def _matrice_indices(n, l_moy, B, rng):
    """B rééchantillons à la fois (vectorisé)."""
    p = 1.0 / l_moy
    neuf = rng.random((B, n)) < p
    neuf[:, 0] = True
    depart = rng.integers(0, n, size=(B, n))
    # position = départ du dernier bloc + distance depuis ce départ
    k = np.arange(n)
    dernier = np.maximum.accumulate(np.where(neuf, k, 0), axis=1)
    d0 = np.take_along_axis(depart, dernier, axis=1)
    return (d0 + (k - dernier)) % n


def ic_moyenne(x, B=5000, l_moy=None, alpha=0.05, graine=GRAINE) -> dict:
    """Moyenne, intervalle de confiance (percentile) et p unilatérale (H1 : moyenne > 0) par bootstrap
    stationnaire. La p-valeur rééchantillonne la série CENTRÉE (hypothèse nulle imposée)."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 10:
        return dict(n=n, moyenne=float(np.mean(x)) if n else float("nan"), bas=float("nan"), haut=float("nan"),
                    p=float("nan"), t=float("nan"))
    rng = np.random.default_rng(graine)
    L = l_moy or longueur_bloc(n)
    I = _matrice_indices(n, L, B, rng)
    m = x[I].mean(axis=1)
    mu = float(x.mean())
    se = float(m.std(ddof=1))
    centre = (x - mu)[I].mean(axis=1)
    p = float((np.sum(centre >= mu) + 1) / (B + 1))
    return dict(n=n, moyenne=mu, bas=float(np.quantile(m, alpha / 2)), haut=float(np.quantile(m, 1 - alpha / 2)),
                p=p, t=mu / se if se > 0 else float("nan"), l_bloc=round(L, 1))


def par_date(trades: pd.DataFrame, col="R") -> pd.Series:
    """R moyen par date (tous marchés confondus) : une date = une observation."""
    return trades.groupby(trades["date"].dt.normalize() if hasattr(trades["date"], "dt") else trades["date"])[col].mean()


def marches_effectifs(trades: pd.DataFrame, col="R") -> dict:
    """ρ̄ = corrélation moyenne entre marchés des R du même jour ; K_eff = K / (1 + (K-1) ρ̄)."""
    t = trades.pivot_table(index="date", columns="marche", values=col, aggfunc="mean")
    K = t.shape[1]
    if K < 2:
        return dict(K=K, rho=float("nan"), K_eff=float(K))
    c = t.corr(min_periods=30).to_numpy()
    rho = float(np.nanmean(c[np.triu_indices(K, 1)]))
    return dict(K=K, rho=round(rho, 3), K_eff=round(K / (1 + (K - 1) * max(rho, 0.0)), 2))


def romano_wolf(X, B=3000, l_moy=None, graine=GRAINE) -> np.ndarray:
    """p-valeurs ajustées (unilatérales, H1 : moyenne > 0) pour les K colonnes de X (T dates × K stratégies,
    0 les jours sans trade). Pas à pas sur le maximum des t studentisés ; bootstrap stationnaire des dates."""
    X = np.asarray(X, float)
    T, K = X.shape
    rng = np.random.default_rng(graine)
    L = l_moy or longueur_bloc(T)
    I = _matrice_indices(T, L, B, rng)
    mu = X.mean(axis=0)
    se = X.std(axis=0, ddof=1) / math.sqrt(T)
    se[se == 0] = np.inf
    t_obs = mu / se
    tb = np.stack([((X[I[b]] - mu).mean(axis=0)) / se for b in range(B)])   # nulle imposée (centrée)
    ordre = np.argsort(-t_obs)
    p_adj = np.empty(K)
    precedent = 0.0
    for r, k in enumerate(ordre):
        restants = ordre[r:]
        mx = tb[:, restants].max(axis=1)
        p = (np.sum(mx >= t_obs[k]) + 1) / (B + 1)
        precedent = max(precedent, p)                  # monotonie de la procédure pas à pas
        p_adj[k] = precedent
    return p_adj


def benjamini_yekutieli(p, q=0.10) -> np.ndarray:
    """Découvertes au taux q sous dépendance quelconque (exploration seulement)."""
    p = np.asarray(p, float)
    m = len(p)
    c = np.sum(1.0 / np.arange(1, m + 1))
    o = np.argsort(p)
    seuil = q * np.arange(1, m + 1) / (m * c)
    ok = p[o] <= seuil
    k = np.max(np.nonzero(ok)[0]) + 1 if ok.any() else 0
    res = np.zeros(m, bool)
    res[o[:k]] = True
    return res


def deflated_sharpe(r, n_essais: int, var_sharpe_essais: float | None = None) -> dict:
    """Probabilité que le vrai Sharpe (par observation) dépasse celui qu'on attend du MEILLEUR de n_essais
    stratégies sans avantage. var_sharpe_essais = variance des Sharpe des essais (sinon 1/T, cas nul)."""
    r = np.asarray(r, float)
    r = r[np.isfinite(r)]
    T = len(r)
    sr = r.mean() / r.std(ddof=1)
    c = r - r.mean()
    g3 = float(np.mean(c ** 3) / np.mean(c ** 2) ** 1.5)
    g4 = float(np.mean(c ** 4) / np.mean(c ** 2) ** 2)          # aplatissement non centré (normale = 3)
    V = var_sharpe_essais if var_sharpe_essais is not None else 1.0 / T
    e = 0.5772156649
    N = max(int(n_essais), 1)
    sr0 = 0.0 if N == 1 else math.sqrt(V) * ((1 - e) * _N.inv_cdf(1 - 1 / N) + e * _N.inv_cdf(1 - 1 / (N * math.e)))
    den = math.sqrt(max(1 - g3 * sr + (g4 - 1) / 4 * sr ** 2, 1e-12))
    dsr = float(_N.cdf((sr - sr0) * math.sqrt(T - 1) / den))
    return dict(sharpe=float(sr), sharpe0=float(sr0), dsr=dsr, T=T, asymetrie=g3, aplatissement=g4, essais=N)


def pbo_cscv(M, S=16) -> dict:
    """Probabilité de surajustement : M = T périodes × N variantes (performances). On coupe en S blocs,
    on prend toutes les moitiés possibles comme « construction », on y choisit la meilleure variante, et on
    regarde son rang sur l'autre moitié. PBO = part des cas où elle finit sous la médiane."""
    M = np.asarray(M, float)
    T, N = M.shape
    if N < 2:
        return dict(pbo=float("nan"), combinaisons=0)
    blocs = np.array_split(np.arange(T), S)
    logits = []
    for C in itertools.combinations(range(S), S // 2):
        dans = np.concatenate([blocs[i] for i in C])
        hors = np.concatenate([blocs[i] for i in range(S) if i not in C])
        meilleur = int(np.argmax(M[dans].mean(axis=0)))
        perf = M[hors].mean(axis=0)
        rang = (np.sum(perf < perf[meilleur]) + 0.5 * np.sum(perf == perf[meilleur]) + 0.5) / (N + 1)
        logits.append(math.log(rang / (1 - rang)))
    logits = np.array(logits)
    return dict(pbo=float(np.mean(logits <= 0)), combinaisons=len(logits))


def puissance_trades(mu=0.05, sigma=1.0, m_tests=1, puissance=0.8, alpha=0.05, rho=0.0) -> int:
    """Trades nécessaires pour détecter une espérance mu (en R) : test bilatéral corrigé de Bonferroni pour
    m_tests, autocorrélation rho des résultats (facteur (1+ρ)/(1-ρ))."""
    z = _N.inv_cdf(1 - alpha / (2 * m_tests)) + _N.inv_cdf(puissance)
    return int(math.ceil((z * sigma / mu) ** 2 * (1 + rho) / (1 - rho)))
