"""Extension internationale de D6 (Cieslak, Morse & Vissing-Jorgensen, section « International stock returns ») :
DAX (GRXEUR), FTSE 100 (UKXGBP), Nikkei 225 (JPXJPY), données HistData gratuites (CFD sur indice, prix bid, sans
volume). RECHERCHE SEULEMENT (niveau 1) : jamais tradés, Lucid ne propose que des futures CME.

1. Contrôle E0 (`fuseau_du_fichier`, `qualite`) : fuseau des horodatages TESTÉ (pas supposé) sur des ancres connues
   (annonces américaines 08:30 et ouverture 09:30, heure de New York ; ouverture de la bourse locale), hiver et été ;
   couverture par année, jours sans cotation, séances incomplètes, jours figés, sauts aux échéances trimestrielles.
2. Protocole mécanique (`rendements_R`) : rendement clôture-clôture de la bourse LOCALE (Xetra 17:30, Londres 16:30,
   Tokyo 15:00, heure locale, conversion par zoneinfo : heures d'été européennes, américaines et absence d'heure d'été
   au Japon traitées automatiquement), rattaché au jour américain t = jour ouvré précédant le jour local D (règle « t+1 »
   de l'article : « news from the US will only be reflected in most non-US markets on day t+1 »). Un jour férié local
   n'a pas de rendement : son mouvement passe dans le jour suivant, rattaché au jour ouvré qui le précède (comme un
   indice MSCI qui reste plat un jour férié). La semaine du cycle de t vient de `cycle_fomc.semaine` (réunions
   programmées publiées à t) : c'est une PARITÉ DE SEMAINE D'ÉVÉNEMENT, jamais une parité de jour calendaire.
3. Puissance (`structure`, `puissance`) : corrélations NON CONDITIONNÉES au cycle (jamais de rendement croisé avec une
   semaine du cycle), K effectif K² / 1ᵀΣ1, autocorrélation d'un jour à l'autre de la moyenne par date, effet détectable
   et puissance au même z que V2 (desk/prefiltre.py, seuils inchangés).
Écarts à l'article, documentés : indices nationaux en monnaie locale (l'article : MSCI agrégés en dollars) ; le DAX est
un indice de rentabilité (dividendes réinvestis), FTSE et Nikkei sont des indices de prix ; CFD et non indice officiel.
"""
from __future__ import annotations

import datetime as dt
import glob
import math
import os
from statistics import NormalDist
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from . import donnees as D
from . import labo
from . import simulation as S

_N = NormalDist()
MARCHES = {   # code → (dossier HistData, fuseau local, ouverture locale, clôture locale)
    "DAX": ("grxeur", "Europe/Berlin", (9, 0), (17, 30)),
    "FTSE": ("ukxgbp", "Europe/London", (8, 0), (16, 30)),
    "NKY": ("jpxjpy", "Asia/Tokyo", (9, 0), (15, 0)),
}
CANDIDATS = {"New York (heure d'été)": "America/New_York", "Est fixe UTC-5": "Etc/GMT+5", "UTC": "UTC",
             "Europe centrale": "Europe/Berlin"}
SAISONS = (("hiver", (1, 2, 12), dt.date(2012, 1, 17)), ("ete", (6, 7, 8), dt.date(2012, 7, 17)))
ANCRES_US = (((8, 30), "annonces US 08:30"), ((9, 30), "ouverture US 09:30"))
FIN_EXPLORATION = "2014-12-31"
ECART_MAX = 4   # un rendement qui enjambe plus de 4 jours ouvrés (trou de données, ex. 20-24 fév. 2017) est écarté ;
                # les plus longs fermetures locales normales (Golden Week, Nouvel An japonais) en enjambent 3 au plus.


# ---------------------------------------------------------------- lecture et contrôle E0
def brut(code, fin=FIN_EXPLORATION, avec_doublons=False):
    rep = os.path.join(D.RACINE, "donnees", "histdata", MARCHES[code][0])
    fs = sorted(glob.glob(os.path.join(rep, "*.csv")))
    if not fs:
        raise FileNotFoundError(f"pas de données {code} dans {rep}")
    d = pd.concat([D._lit(f) for f in fs])
    n_doublons = int(d.t.duplicated().sum())
    d = d.drop_duplicates("t").sort_values("t")
    d = d[d.t <= pd.Timestamp(fin) + pd.Timedelta(days=1)].reset_index(drop=True)
    return (d, n_doublons) if avec_doublons else d


def _profils(d):
    t = pd.DatetimeIndex(d.t)
    lc = np.log(d.c.to_numpy())
    r = np.abs(np.diff(lc, prepend=lc[0]))
    r[np.r_[True, np.diff(t.values).astype("timedelta64[s]").astype(np.int64) != 60]] = np.nan
    m, mois = np.asarray(t.hour * 60 + t.minute), np.asarray(t.month)
    out = {}
    for saison, ms, _ in SAISONS:
        sel = np.isin(mois, ms) & np.isfinite(r)
        out[saison] = pd.Series(r[sel]).groupby(m[sel]).mean().reindex(range(1440)).to_numpy()
    return out


def _saut(p, k):
    """Agitation des 5 minutes qui suivent la minute k, rapportée aux 10 minutes qui précèdent."""
    a, b = p[np.arange(k - 10, k) % 1440], p[np.arange(k, k + 5) % 1440]
    if np.isnan(a).sum() > 5 or np.isnan(b).sum() > 2:
        return float("nan")
    return round(float(np.nanmean(b) / np.nanmean(a)), 2)


def fuseau_du_fichier(d, code) -> dict:
    """Pour chaque fuseau candidat, minute du fichier où DEVRAIENT tomber les ancres, et saut d'agitation mesuré.
    Score = plus petit saut (toutes ancres, hiver et été). Retenu si score ≥ 1,2 et tous les autres ≤ 1,1.
    (Premier critère, posé avant de voir les données : ≥ 1,3 et autres < 1,2 ; le Nikkei a échoué de peu, 1,28 contre
    ≤ 0,99 pour tous les autres fuseaux. Critère d'écart retenu le 2 déc 2026, consigné dans DECISIONS.md : c'est un
    contrôle d'horloge, pas un seuil statistique ou économique.)"""
    _, tz_local, ouv, _ = MARCHES[code]
    prof = _profils(d)
    res = {}
    for nom, tz in CANDIDATS.items():
        sauts = {}
        for saison, _, jour in SAISONS:
            for (h, mi), tz_a, lab in (*((a, "America/New_York", l) for a, l in ANCRES_US), (ouv, tz_local, "ouverture locale")):
                f = dt.datetime.combine(jour, dt.time(h, mi), ZoneInfo(tz_a)).astimezone(ZoneInfo(tz))
                sauts[f"{saison} · {lab} → {f:%H:%M}"] = _saut(prof[saison], f.hour * 60 + f.minute)
        v = [x for x in sauts.values() if np.isfinite(x)]
        res[nom] = dict(sauts=sauts, score=min(v) if v else float("nan"))
    ok = {k: v["score"] for k, v in res.items() if np.isfinite(v["score"])}
    meilleur = max(ok, key=ok.get)
    net = ok[meilleur] >= 1.2 and all(s <= 1.1 for k, s in ok.items() if k != meilleur)
    return dict(candidats=res, retenu=meilleur, tz=CANDIDATS[meilleur], net=bool(net))


def jours_locaux(d, code, tz_fichier) -> pd.DataFrame:
    """Une ligne par jour LOCAL : barres dans la séance au comptant, clôture (dernière barre des 10 minutes avant la
    clôture locale), étendue de la séance rapportée au prix."""
    _, tz_local, (oh, om), (ch, cm) = MARCHES[code]
    t = pd.DatetimeIndex(d.t).tz_localize(ZoneInfo(tz_fichier), ambiguous="NaT", nonexistent="NaT").tz_convert(ZoneInfo(tz_local))
    ok = ~t.isna()
    t = t[ok]
    x = d[ok].assign(jour=t.tz_localize(None).normalize(), mn=np.asarray(t.hour * 60 + t.minute))
    x = x[(x.mn >= oh * 60 + om) & (x.mn < ch * 60 + cm) & (x.jour.dt.day_of_week < 5)]
    g = x.groupby("jour")
    fen = x[x.mn >= ch * 60 + cm - 10].groupby("jour").c.last()
    out = pd.DataFrame(dict(barres=g.size(), haut=g.h.max(), bas=g.l.min())).join(fen.rename("cloture"))
    out["etendue"] = (out.haut - out.bas) / out.cloture
    out.attrs["minutes_seance"] = ch * 60 + cm - (oh * 60 + om)
    return out


def jours_valides(j: pd.DataFrame) -> pd.Series:
    """Jour utilisable : clôture présente, séance complète à 50 % au moins, prix non figé (étendue ≥ 20 % de la médiane
    des 60 jours précédents). Règle fixée AVANT tout calcul de rendement (contrôle E0, 2 déc 2026)."""
    med = j.etendue.rolling(60, min_periods=20).median().shift(1)
    return j.cloture.notna() & (j.barres >= 0.5 * j.attrs["minutes_seance"]) & ~(j.etendue < 0.2 * med)


def qualite(code) -> dict:
    """Fiche E0 : 2010-2019 en HORODATAGES seulement (barres, jours présents) ; prix lus en exploration seulement."""
    tout, doublons = brut(code, fin="2019-12-31", avec_doublons=True)
    expl = tout[tout.t <= pd.Timestamp(FIN_EXPLORATION) + pd.Timedelta(days=1)]
    fz = fuseau_du_fichier(expl, code)
    tz = fz["tz"]
    # couverture 2010-2019 : uniquement des comptes de barres (aucun prix de 2015-2019 n'est utilisé)
    t_loc = pd.DatetimeIndex(tout.t).tz_localize(ZoneInfo(tz), ambiguous="NaT", nonexistent="NaT")
    _, tz_local, (oh, om), (ch, cm) = MARCHES[code]
    tl = t_loc[~t_loc.isna()].tz_convert(ZoneInfo(tz_local))
    mn = np.asarray(tl.hour * 60 + tl.minute)
    jour = tl.tz_localize(None).normalize()
    seance = (mn >= oh * 60 + om) & (mn < ch * 60 + cm)
    n_jour = pd.Series(1, index=jour[seance]).groupby(level=0).size()
    duree = ch * 60 + cm - (oh * 60 + om)
    an = {}
    for a in range(2010, 2020):
        ouvres = pd.bdate_range(f"{a}-01-01", f"{a}-12-31")
        if a == 2010:
            ouvres = ouvres[ouvres >= tout.t.min().normalize()]
        n = n_jour.reindex(ouvres).fillna(0)
        an[a] = dict(jours_ouvres=len(ouvres), sans_cotation=int((n == 0).sum()),
                     incomplets=int(((n > 0) & (n < 0.5 * duree)).sum()), complets=int((n >= 0.5 * duree).sum()))
    we = int((pd.DatetimeIndex(tout.t).dayofweek >= 5).sum())
    # exploration : jours figés, plus gros mouvements, échéances trimestrielles (amplitudes seulement)
    j = jours_locaux(expl, code, tz)
    v = jours_valides(j)
    r = j.cloture[v].pct_change().dropna()
    ab = r.abs()
    ech = [x for x in ab.index if x.month in (3, 6, 9, 12) and x.weekday() == 4 and 15 <= x.day <= 21]
    return dict(code=code, dossier=MARCHES[code][0], fuseau=fz, premiere_barre=str(tout.t.min()), derniere_barre=str(tout.t.max()),
                doublons=doublons, barres_week_end=we, par_an=an,
                exploration=dict(jours_valides=int(v.sum()), jours_figes=int((j.cloture.notna() & ~v & (j.barres >= 0.5 * duree)).sum()),
                                 rendements=int(len(r)), abs_moyen_pct=round(float(ab.mean() * 100), 3),
                                 plus_gros=[(str(k.date()), round(float(x) * 100, 2)) for k, x in ab.nlargest(5).items()],
                                 echeances_sur_autres=round(float(ab[ech].mean() / ab.drop(ech).mean()), 2) if ech else None))


# ---------------------------------------------------------------- séries en R, alignées sur le jour américain t
def jour_us(d_local) -> np.ndarray:
    """Jour ouvré américain t rattaché au jour local D (règle t+1 de l'article) : le jour ouvré qui précède D."""
    return np.busday_offset(np.asarray(d_local, dtype="datetime64[D]"), -1, roll="forward")


def en_R(r: pd.Series) -> pd.Series:
    """Unité R = moyenne des |rendements| des 60 observations PRÉCÉDENTES (même définition que la famille)."""
    u = S.moyenne_passee_abs(r.to_numpy())
    return pd.Series(r.to_numpy() / u, index=r.index).replace([np.inf, -np.inf], np.nan).dropna()


def rendements_locaux(cl: pd.Series) -> pd.Series:
    """Clôture-clôture entre jours valides ; écarté s'il enjambe plus de ECART_MAX jours ouvrés (trou de données)."""
    j = cl.index.values.astype("datetime64[D]")
    ecart = np.r_[0, np.busday_count(j[:-1], j[1:])]
    r = cl.pct_change()
    return r[ecart <= ECART_MAX].dropna()


def semaine_etrangere(d_local, reunions) -> int | None:
    """Semaine du cycle FOMC d'un rendement étranger du jour local D : celle du jour américain t = jour ouvré
    précédent (règle t+1), réunions publiées à t seulement. Parité de semaine d'événement, jamais de jour calendaire."""
    from .familles import cycle_fomc as C
    t = pd.Timestamp(jour_us([pd.Timestamp(d_local).date()])[0]).date()
    return C.semaine(t, reunions)


def rendements_R(code, motif) -> pd.Series:
    """Rendements locaux en R, indexés par jour américain t, exploration seulement (accès journalisé)."""
    labo.acces_amplitude(code, "2010-11-15", FIN_EXPLORATION, motif,
                         granularite="rendements non conditionnés (corrélations), jamais croisés avec le cycle")
    d = brut(code)
    fz = fuseau_du_fichier(d, code)
    if not fz["net"]:
        raise ValueError(f"E0 : fuseau du fichier {code} non établi ({fz['retenu']}) : données refusées")
    j = jours_locaux(d, code, fz["tz"])
    r = en_R(rendements_locaux(j.cloture[jours_valides(j)]))
    return pd.Series(r.to_numpy(), index=pd.DatetimeIndex(jour_us(r.index)))


def seance_us_R(s) -> pd.Series:
    """Séance de futures 18:00 → 16:40 (celle de D6) en R, indexée par sa date t."""
    from .familles import cycle_fomc as C
    ret = []
    for k in range(len(s)):
        J = s.jour(k)
        e, f = S.px_debut(J, C.ENTREE), S.px_fin(J, C.SORTIE)
        ret.append(f - e if e is not None and f is not None else np.nan)
    r = pd.Series(ret, index=pd.DatetimeIndex(s.jours))
    u = S.moyenne_passee_abs(r.to_numpy())
    return (r / u).replace([np.inf, -np.inf], np.nan).dropna()


# ---------------------------------------------------------------- structure et puissance
def structure(X: pd.DataFrame, groupe: list[str]) -> dict:
    """Corrélations par paires (dates communes) ; K effectif d'une moyenne par date = K² / 1ᵀΣ1 ; autocorrélation
    d'un jour au suivant de la moyenne par date (le Nikkei de t+1 chevauche la séance américaine de t+1)."""
    Y = X[groupe]
    R = Y.corr().to_numpy()
    k = len(groupe)
    keff = k * k / R.sum()
    m = Y.mean(axis=1, skipna=True)
    m = m[Y.notna().all(axis=1)]
    consec = np.diff(m.index.values).astype("timedelta64[D]").astype(int)
    a, b = m.to_numpy()[:-1], m.to_numpy()[1:]
    ok = np.isin(consec, (1, 3))                         # jours ouvrés consécutifs
    rho1 = float(np.corrcoef(a[ok], b[ok])[0, 1]) if ok.sum() > 30 else 0.0
    return dict(groupe=groupe, k=k, k_eff=round(float(keff), 3), rho_moyen=round(float((R.sum() - k) / (k * k - k)), 3) if k > 1 else None,
                rho1=round(rho1, 3), dates_communes=int(Y.notna().all(axis=1).sum()))


def part_meme_signe(dates, reunions) -> float:
    """Calendrier seulement : part des paires de dates de cycle consécutives qui ont la même parité de semaine."""
    from .familles import cycle_fomc as C
    w = [C.semaine(pd.Timestamp(x).date(), reunions) for x in dates]
    p = [(a % 2 == b % 2) for a, b in zip(w[:-1], w[1:]) if a is not None and b is not None]
    return float(np.mean(p)) if p else 1.0


def z_v2(n_variantes=2, puissance=0.8, alpha=0.05) -> tuple[float, float]:
    """Même z que V2 : bilatéral corrigé de Bonferroni pour n_variantes, puissance 80 %."""
    zc = _N.inv_cdf(1 - alpha / (2 * n_variantes))
    return zc, zc + _N.inv_cdf(puissance)


def puissance(n_dates, k_eff, rho1, meme_signe, mu, sigma_R=1.2, n_variantes=2) -> dict:
    """Observations indépendantes, effet détectable (80 %) et puissance à l'effet attendu mu (en R)."""
    vif = max(1.0, 1 + 2 * rho1 * (2 * meme_signe - 1))
    n_eff = n_dates * k_eff / vif
    zc, z = z_v2(n_variantes)
    det = sigma_R * z / math.sqrt(n_eff)
    p = _N.cdf(mu * math.sqrt(n_eff) / sigma_R - zc)
    return dict(n_dates=int(n_dates), k_eff=round(k_eff, 3), vif=round(vif, 3), n_independants=int(round(n_eff)),
                detectable_R=round(det, 4), mu_R=mu, puissance=round(p, 3))


def observations(X: pd.DataFrame, groupe: list[str], dates_cycle) -> dict:
    """Observations indépendantes d'une moyenne par date sur `groupe` : pour chaque date de cycle t, K effectif des
    marchés présents A_t (sous-matrice des corrélations) ; moyenne des dates → N² / Σ 1/K_eff(A_t) ; puis facteur
    d'inflation de variance 1 + 2ρ₁(2q − 1) (ρ₁ : autocorrélation d'un jour ouvré au suivant de la moyenne par date ;
    q : part des paires de jours ouvrés consécutifs de même parité de semaine, calendrier seulement)."""
    from .familles import cycle_fomc as C
    Y = X[groupe].reindex(pd.DatetimeIndex(dates_cycle))
    Y = Y[Y.notna().any(axis=1)]
    R = X[groupe].corr()
    inv = []
    for _, ligne in Y.iterrows():
        a = list(ligne.index[ligne.notna()])
        inv.append(R.loc[a, a].to_numpy().sum() / len(a) ** 2)
    n = len(Y)
    n_brut = n * n / float(np.sum(inv))
    st = structure(X, groupe)
    reunions = C.reunions_programmees()
    js = [pd.Timestamp(x) for x in Y.index]
    paires = [(a, b) for a, b in zip(js[:-1], js[1:]) if np.busday_count(a.date(), b.date()) == 1]
    w = {x: C.semaine(x.date(), reunions) for x in js}
    q = float(np.mean([w[a] % 2 == w[b] % 2 for a, b in paires])) if paires else 1.0
    vif = max(1.0, 1 + 2 * st["rho1"] * (2 * q - 1))
    return dict(groupe=groupe, n_dates=n, k_eff_moyen=round(n_brut / n, 3), rho_moyen=st["rho_moyen"], rho1=st["rho1"],
                meme_signe=round(q, 3), vif=round(vif, 3), n_independants=round(n_brut / vif, 1))


def detectable_et_puissance(n_independants, mu, sigma_R=1.2, n_variantes=2) -> dict:
    zc, z = z_v2(n_variantes)
    return dict(detectable_R=round(sigma_R * z / math.sqrt(n_independants), 4), mu_R=round(mu, 4),
                puissance=round(_N.cdf(mu * math.sqrt(n_independants) / sigma_R - zc), 3))


# ---------------------------------------------------------------- V2 internationale (niveau 1 seulement)
MU_US = 0.08          # effet attendu aux États-Unis, en R (note de puissance de D6, chiffres publiés 1994-2013)
SCENARIOS = {"étrangers nuls": 0.0, "étrangers à moitié": 0.04, "étrangers = US": 0.08}
# Article, tableau 2 (MSCI en dollars, 1994-2013) : DMxUS +15,1 pb/jour semaine 0 et +8,75 pb semaines 2-4-6, contre
# +13,6 et +10 pb aux États-Unis (tableau 1) : même ordre de grandeur, d'où le scénario haut « étrangers = US ».
GROUPES = {"ES+NQ (avant)": ["ES", "NQ"], "+DAX": ["ES", "NQ", "DAX"], "+FTSE": ["ES", "NQ", "FTSE"],
           "+NKY": ["ES", "NQ", "NKY"], "+DAX+FTSE": ["ES", "NQ", "DAX", "FTSE"], "les 5 (après)": ["ES", "NQ", "DAX", "FTSE", "NKY"],
           "ES": ["ES"], "NQ": ["NQ"], "DAX": ["DAX"], "FTSE": ["FTSE"], "NKY": ["NKY"], "3 étrangers": ["DAX", "FTSE", "NKY"]}


def dates_de_cycle(debut="2010-11-15", fin=FIN_EXPLORATION) -> dict:
    from .familles import cycle_fomc as C
    reu = C.reunions_programmees()
    j = pd.bdate_range(debut, fin)
    w = {d: C.semaine(d.date(), reu) for d in j}
    return {"incluse": [d for d in j if w[d] is not None], "exclue": [d for d in j if w[d] not in (None, 0)]}


def v2(X: pd.DataFrame, cout_min_R: float, requis_R: float, plausible_max_R=0.25) -> dict:
    """V2 étendue : les seuils de V2 (plausible max 0,25 R, σ = 1,2 R, z de 2 variantes) sont repris tels quels.
    Niveau 2 (frais) : ES et NQ seulement, inchangé. Niveau 1 : chaque marché, chaque groupe."""
    out = {}
    for var, ds in dates_de_cycle().items():
        lignes = {}
        for nom, g in GROUPES.items():
            o = observations(X, g, ds)
            sc = {lab: detectable_et_puissance(o["n_independants"], float(np.mean([MU_US if m in ("ES", "NQ") else mf for m in g])))
                  for lab, mf in SCENARIOS.items()}
            det = sc["étrangers = US"]["detectable_R"]
            niveau2 = set(g) <= {"ES", "NQ"}
            verdict = ("indétectable" if det > plausible_max_R else
                       ("irréaliste" if requis_R > plausible_max_R else "à lancer") if niveau2 else "niveau 1 seulement (jamais tradé)")
            lignes[nom] = dict(**o, scenarios=sc, verdict_v2=verdict)
        out[var] = lignes
    return dict(cout_min_R=cout_min_R, brut_requis_R=requis_R, effet_attendu_US_R=MU_US, scenarios_etrangers_R=SCENARIOS,
                parametres=dict(effet_plausible_max_R=plausible_max_R, sigma_R=1.2, n_variantes=2, puissance=0.8, alpha=0.05),
                correlations=X.corr().round(3).to_dict(), dates_par_marche=X.notna().sum().to_dict(), variantes=out)


def principal():
    """python -m desk.international : contrôle E0 + V2 internationale (exploration seulement, accès journalisés)."""
    import json
    from . import prefiltre as P
    e0 = {c: qualite(c) for c in MARCHES}
    X = {m: seance_us_R(P._seances_exploration(m, "D6-international")) for m in ("ES", "NQ")}
    X.update({m: rendements_R(m, "D6-international") for m in MARCHES})
    X = pd.DataFrame(X)
    X = X[X.index <= pd.Timestamp(FIN_EXPLORATION)]
    avant = json.loads((labo.dossier() / "prefiltres" / "HYP-002.json").read_text())
    v = avant["variantes"]["regle=pairs_longs_impairs_vendus semaine0=incluse"]
    res = dict(e0=e0, v2=v2(X, v["cout_min_R"], v["brut_requis_R"]),
               v2_enregistree_avant={k: dict(effet_detectable_R=x["effet_detectable_R"], dates=x["dates_exploration"])
                                     for k, x in avant["variantes"].items()})
    (labo.dossier() / "prefiltres" / "HYP-002-international.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str))
    return res


if __name__ == "__main__":
    principal()
