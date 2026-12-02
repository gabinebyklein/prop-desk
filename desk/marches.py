"""Plusieurs marchés, même format que desk/donnees.py (séances 18:00 → 17:00 NY, minutes NY), et la même
discipline : horloge vérifiée année par année, séances incomplètes écartées, et AUCUNE donnée livrée sans
passer par la garde du laboratoire (desk/labo.acces).

Sources gratuites en attendant les futures (labo/plan.toml, « proxy_gratuit ») : HistData, prix bid,
sans volume. Ce sont des approximations des contrats : un résultat obtenu ici devra être confirmé sur les
futures avant toute décision de trading.
"""
from __future__ import annotations

import glob
import os
import pickle

import numpy as np
import pandas as pd

from . import donnees as D
from . import labo

RACINE = D.RACINE
# code du plan → (dossier des fichiers HistData, minute NY du pic d'agitation qui sert à vérifier l'horloge)
SOURCES = {
    "NQ": (os.path.join(RACINE, "donnees", "nq"), D.OUVERTURE),             # NSXUSD : ouverture 09:30
    "ES": (os.path.join(RACINE, "donnees", "histdata", "spxusd"), D.OUVERTURE),
    "GC": (os.path.join(RACINE, "donnees", "histdata", "xauusd"), 8 * 60 + 30),   # chiffres de 08:30
    "6E": (os.path.join(RACINE, "donnees", "histdata", "eurusd"), 8 * 60 + 30),
    "CL": (os.path.join(RACINE, "donnees", "histdata", "wtiusd"), 8 * 60 + 30),
}


_REF = {}


def _profil(t: pd.DatetimeIndex, c: np.ndarray, sel) -> pd.Series:
    """Agitation moyenne (|rendement|) par minute de la journée, 05:00-13:00 NY, sur les jours `sel`."""
    m = t.hour * 60 + t.minute
    r = np.abs(np.diff(c, prepend=c[0])) / c
    x = pd.Series(r[sel], index=m[sel])
    return x.groupby(level=0).mean().reindex(range(300, 780)).interpolate().bfill().ffill()


def _corr_decale(a: pd.Series, b: pd.Series, decal: int) -> float:
    """Corrélation de a(m) avec b(m + decal), sur 06:00-12:00."""
    m = np.arange(360, 720)
    return float(np.corrcoef(a.loc[m].to_numpy(), b.loc[m + decal].to_numpy())[0, 1])


def horloge_profils(t: pd.DatetimeIndex, c: np.ndarray, ref: tuple | None = None) -> dict:
    """LE test d'horloge retenu le 2 déc 2026 (après trois tests plus fragiles, voir DECISIONS.md).
    Les seules erreurs plausibles d'un flux HistData sont un décalage constant ou une heure d'été mal gérée.
    1. Heure d'été : chaque année, le profil intrajournalier de l'été (juin-août) doit s'aligner sur celui
       de l'hiver (déc.-fév.) à décalage 0 mieux qu'à ±60 min. Entre 06:00 et 12:00 NY, les repères
       (chiffres de 08:30, ouverture de 09:30, 10:00, fixing de Londres à 11:00) restent à la même heure NY
       en été et en hiver ; un flux en heure fixe les décalerait d'une heure l'été.
    2. Décalage constant : le profil de toute la période doit s'aligner à décalage 0 sur celui de `ref`
       (t, c de NQ, horloge vérifiée), mieux qu'à ±60 min.
    Renvoie les corrélations à décalage 0 ; lève si un décalage d'une heure fait mieux."""
    scores = {}
    for an in sorted(set(t.year)):
        hiv = (t.year == an) & t.month.isin((1, 2, 12))
        ete = (t.year == an) & t.month.isin((6, 7, 8))
        if hiv.sum() < 20000 or ete.sum() < 20000:
            continue
        H, E = _profil(t, c, hiv), _profil(t, c, ete)
        res = {d: _corr_decale(E, H, d) for d in (0, 60, -60)}
        scores[f"{an} ete/hiver"] = round(res[0], 3)
        if not res[0] > max(res[60], res[-60]):
            raise RuntimeError(f"horloge {an} : profil d'été aligné sur l'hiver à {res[0]:.2f} sans décalage, "
                               f"{res[60]:.2f} à +1 h, {res[-60]:.2f} à -1 h : heure d'été mal gérée")
    if ref is not None:
        tout = np.ones(len(t), bool)
        P = _profil(t, c, tout)
        R = _profil(ref[0], ref[1], np.ones(len(ref[0]), bool))
        res = {d: _corr_decale(P, R, d) for d in (0, 60, -60)}
        scores["contre NQ"] = round(res[0], 3)
        if not res[0] > max(res[60], res[-60]):
            raise RuntimeError(f"horloge : profil aligné sur NQ à {res[0]:.2f} sans décalage, {res[60]:.2f} à "
                               f"+1 h, {res[-60]:.2f} à -1 h : décalage constant")
    return scores


def verifie_horloge(t: pd.DatetimeIndex, c: np.ndarray, pic: int) -> dict:
    """Heure d'été : `horloge_profils`. Décalage constant : indices contre le profil de NQ ; or et devises
    (pic 08:30) par leur propre repère, le pic des chiffres américains de 08:30 sur le profil moyen, car
    leur 08:30 se confond avec l'ouverture de NQ à 09:30 quand on décale d'une heure (vérifié à la main
    sur les NFP de 2011 et 2015 : réaction entre 08:30 et 08:34)."""
    if pic == 8 * 60 + 30:
        sc = horloge_profils(t, c)
        P = _profil(t, c, np.ones(len(t), bool)).loc[360:719]
        m = int(P.idxmax())
        sc["pic du profil"] = f"{m // 60:02d}:{m % 60:02d}"
        if not 509 <= m <= 514:
            raise RuntimeError(f"horloge : pic moyen à {m // 60:02d}:{m % 60:02d} au lieu de 08:30 : décalage constant")
        return sc
    ref = _reference_nq_brut()
    return horloge_profils(t, c, ref=ref)


def _reference_nq_brut():
    if "nq_brut" not in _REF:
        d = pd.concat([D._lit(f) for f in sorted(glob.glob(os.path.join(SOURCES["NQ"][0], "*.csv")))])
        d = d.drop_duplicates("t").sort_values("t")
        _REF["nq_brut"] = (pd.DatetimeIndex(d["t"]), d["c"].to_numpy())
    return _REF["nq_brut"]


MIN_RTH = 330   # barres 09:30-16:00 sur 390 (85 %). Fixé au contrôle E0 du 2 déc 2026, AVANT tout résultat :
                # SPXUSD saute des minutes sans cotation et le seuil de NQ (370) écartait 40 à 70 % des jours
                # certaines années, surtout les jours calmes (biais de sélection).


def _garde(s: D.Seances, n_min: int) -> D.Seances:
    """Comme donnees._garde_completes, avec un seuil réglable."""
    garder = [k for k in range(len(s))
              if int(((s.jour(k).m >= D.OUVERTURE) & (s.jour(k).m < D.CLOTURE)).sum()) >= n_min]
    idx = [np.arange(s.debut[k], s.debut[k + 1] if k + 1 < len(s.debut) else len(s.m)) for k in garder]
    tout = np.concatenate(idx)
    debut = np.cumsum([0] + [len(x) for x in idx[:-1]])
    return D.Seances(s.jours[garder], debut, s.m[tout], s.o[tout], s.h[tout], s.l[tout], s.c[tout])


def _cache(code):
    return os.path.join(RACINE, "donnees", f"seances_{code}.pkl")


def fichiers(code) -> list[str]:
    return sorted(glob.glob(os.path.join(SOURCES[code][0], "*.csv")))


def _construit(code) -> tuple[D.Seances, dict]:
    fs = fichiers(code)
    if not fs:
        raise SystemExit(f"Aucune donnée pour {code} dans {SOURCES[code][0]} (outils/telecharger_histdata.sh)")
    d = pd.concat([D._lit(f) for f in fs]).drop_duplicates("t").sort_values("t")
    t = pd.DatetimeIndex(d["t"])
    ratios = verifie_horloge(t, d["c"].to_numpy(), SOURCES[code][1])
    mn = (t.hour * 60 + t.minute).to_numpy()
    garde = ~((mn >= 17 * 60) & (mn < 18 * 60))
    t, d, mn = t[garde], d[garde], mn[garde]
    seance = (t + pd.to_timedelta(np.where(mn >= 18 * 60, 1, 0), unit="D")).normalize()
    seance = seance.to_numpy().astype("datetime64[D]")
    ok = pd.DatetimeIndex(seance).day_of_week < 5
    seance, d, mn = seance[ok], d[ok], mn[ok]
    jours, debut = np.unique(seance, return_index=True)
    m = np.where(mn >= 18 * 60, mn - 24 * 60, mn).astype(np.int16)
    s = _garde(D.Seances(jours, debut, m, *(d[k].to_numpy() for k in "ohlc")), MIN_RTH)
    e0 = dict(code=code, min_rth=MIN_RTH, fichiers=len(fs), barres=int(len(s.m)), seances=int(len(s)),
              premiere=str(s.jours[0]), derniere=str(s.jours[-1]), horloge=ratios,
              empreinte=labo.sha_donnees(fs)["global_"])
    return s, e0


def charge(code, force=False) -> tuple[D.Seances, dict]:
    """Séances complètes du marché + fiche E0 (contrôle des données). NE PAS appeler directement pour une
    expérience : passer par `pour_experience`, qui applique la garde."""
    c = _cache(code)
    if os.path.exists(c) and not force:
        with open(c, "rb") as f:
            x = pickle.load(f)
        return D.Seances(**x["s"]), x["e0"]
    s, e0 = _construit(code)
    with open(c, "wb") as f:
        pickle.dump(dict(s=vars(s), e0=e0), f, protocol=pickle.HIGHEST_PROTOCOL)
    return s, e0


def tranche(s: D.Seances, debut, fin) -> D.Seances:
    """Les séances dont la date est dans [debut, fin], rien d'autre."""
    a = np.datetime64(str(debut)[:10], "D")
    b = np.datetime64(str(fin)[:10], "D")
    garder = np.nonzero((s.jours >= a) & (s.jours <= b))[0]
    idx = [np.arange(s.debut[k], s.debut[k + 1] if k + 1 < len(s.debut) else len(s.m)) for k in garder]
    tout = np.concatenate(idx) if idx else np.array([], dtype=np.int64)
    deb = np.cumsum([0] + [len(x) for x in idx[:-1]]) if idx else np.array([], dtype=np.int64)
    return D.Seances(s.jours[garder], deb, s.m[tout], s.o[tout], s.h[tout], s.l[tout], s.c[tout])


def pour_experience(id_prereg, code, debut, fin) -> tuple[D.Seances, dict]:
    """Le seul chemin vers les données pour une expérience : garde du laboratoire, puis tranche."""
    o = labo.acces(id_prereg, code, debut, fin)
    s, e0 = charge(code)
    return tranche(s, debut, fin), dict(e0=e0, ouverture=o)
