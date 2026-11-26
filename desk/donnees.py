"""Étape 1 de la vidéo : les données. Nasdaq 100 en barres d'une minute, novembre 2010 → aujourd'hui.

Source : HistData (NSXUSD, gratuit, à télécharger avec outils/telecharger.sh ; la licence
interdit de les redistribuer, donc elles ne sont pas dans le dépôt).

Piège vérifié : la doc HistData annonce des horodatages en heure de l'Est FIXE (UTC-5).
C'est faux pour ce fichier : la minute la plus agitée tombe à 09:30 heure de New York
l'hiver ET l'été, donc les heures suivent déjà l'heure d'été américaine. `verifie_horloge`
contrôle ça année par année : un flux décalé d'une heure fausse tous les résultats.
"""
from __future__ import annotations

import glob
import os
import pickle
from dataclasses import dataclass

import numpy as np
import pandas as pd

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSSIER = os.environ.get("DESK_DONNEES", os.path.join(RACINE, "donnees", "nq"))
CACHE = os.path.join(RACINE, "donnees", "nq_seances.pkl")
OUVERTURE, CLOTURE = 9 * 60 + 30, 16 * 60          # séance régulière, minutes heure de New York


def _lit(f):
    d = pd.read_csv(f, sep=";", header=None, names=["t", "o", "h", "l", "c", "v"],
                    dtype={"t": str, "o": float, "h": float, "l": float, "c": float})
    d["t"] = pd.to_datetime(d["t"], format="%Y%m%d %H%M%S")
    return d.drop(columns="v")


def verifie_horloge(t: pd.DatetimeIndex, c: np.ndarray):
    """Lève une erreur si, une année donnée, l'ouverture de 09:30 NY n'est pas le bloc le plus agité.

    On compare l'agitation médiane de 09:30-09:39 à celle des mêmes dix minutes une heure avant et
    une heure après : un flux décalé d'une heure ferait apparaître le pic de l'ouverture à 08:30 ou 10:30."""
    r = np.abs(np.diff(c, prepend=c[0])) / c
    s = pd.DataFrame({"r": r, "an": t.year, "mois": t.month, "m": t.hour * 60 + t.minute})
    for an, g in s.groupby("an"):
        for nom, mois in (("hiver", (1, 2, 12)), ("été", (6, 7, 8))):
            x = g[g.mois.isin(mois)]
            if len(x) < 5000:
                continue                       # saison absente (2010 commence en novembre)
            bloc = lambda a: x[(x.m >= a) & (x.m < a + 10)].r.median()
            ratio = bloc(OUVERTURE) / max(bloc(OUVERTURE - 60), bloc(OUVERTURE + 60))
            if ratio < 1.2:
                raise RuntimeError(f"horloge {an} {nom} : l'ouverture de 09:30 NY n'est pas le pic (ratio {ratio:.2f})")


@dataclass
class Seances:
    """Toutes les barres, rangées par séance (une séance = 18:00 la veille → 17:00 NY)."""
    jours: np.ndarray      # date de chaque séance (datetime64[D])
    debut: np.ndarray      # indice de la première barre de chaque séance
    m: np.ndarray          # minute NY de chaque barre ; la soirée de la veille est négative
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray

    def __len__(self):
        return len(self.jours)

    def jour(self, k) -> "Jour":
        a, b = self.debut[k], (self.debut[k + 1] if k + 1 < len(self.debut) else len(self.m))
        return Jour(self.jours[k], self.m[a:b], self.o[a:b], self.h[a:b], self.l[a:b], self.c[a:b])

    def indice(self, date) -> int:
        return int(np.searchsorted(self.jours, np.datetime64(pd.Timestamp(date).date(), "D")))


@dataclass
class Jour:
    date: np.datetime64
    m: np.ndarray
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray

    def i(self, minute) -> int:
        """Indice de la première barre à partir de cette minute NY."""
        return int(np.searchsorted(self.m, minute))

    def coupe(self, n) -> "Jour":
        """Les n premières barres seulement : ce que le bot voit en direct à la barre n."""
        return Jour(self.date, self.m[:n], self.o[:n], self.h[:n], self.l[:n], self.c[:n])


def charge(force=False, verifie=True) -> Seances:
    if os.path.exists(CACHE) and not force:
        with open(CACHE, "rb") as f:
            return Seances(**pickle.load(f))
    fichiers = sorted(glob.glob(os.path.join(DOSSIER, "*.csv")))
    if not fichiers:
        raise SystemExit(f"Aucune donnée dans {DOSSIER} : lancez d'abord outils/telecharger.sh")
    d = pd.concat([_lit(f) for f in fichiers]).drop_duplicates("t").sort_values("t")
    t = pd.DatetimeIndex(d["t"])
    if verifie:
        verifie_horloge(t, d["c"].to_numpy())
    mn = (t.hour * 60 + t.minute).to_numpy()
    garde = ~((mn >= 17 * 60) & (mn < 18 * 60))        # pause quotidienne des futures
    t, d, mn = t[garde], d[garde], mn[garde]
    seance = (t + pd.to_timedelta(np.where(mn >= 18 * 60, 1, 0), unit="D")).normalize()
    seance = seance.to_numpy().astype("datetime64[D]")
    ok = pd.DatetimeIndex(seance).day_of_week < 5          # pas de séance le week-end
    seance, d, mn = seance[ok], d[ok], mn[ok]
    jours, debut = np.unique(seance, return_index=True)
    m = np.where(mn >= 18 * 60, mn - 24 * 60, mn).astype(np.int16)
    s = Seances(jours, debut, m, *(d[k].to_numpy() for k in "ohlc"))
    s = _garde_completes(s)
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    with open(CACHE, "wb") as f:
        pickle.dump(vars(s), f, protocol=pickle.HIGHEST_PROTOCOL)
    return s


def _garde_completes(s: Seances) -> Seances:
    """Ne garde que les séances dont la séance régulière est presque complète (≥ 370 barres sur 390) :
    les jours fériés écourtés et les trous de données (mars-juillet 2023 chez HistData) faussent tout."""
    garder = []
    for k in range(len(s)):
        J = s.jour(k)
        n = int(((J.m >= OUVERTURE) & (J.m < CLOTURE)).sum())
        if n >= 370:
            garder.append(k)
    idx = [np.arange(s.debut[k], s.debut[k + 1] if k + 1 < len(s.debut) else len(s.m)) for k in garder]
    tout = np.concatenate(idx)
    debut = np.cumsum([0] + [len(x) for x in idx[:-1]])
    return Seances(s.jours[garder], debut, s.m[tout], s.o[tout], s.h[tout], s.l[tout], s.c[tout])


def contexte(s: Seances) -> pd.DataFrame:
    """Une ligne par séance, connue AVANT l'ouverture : clôture, plus haut, plus bas de la veille, ATR 14 jours."""
    lignes = []
    for k in range(len(s)):
        J = s.jour(k)
        a, b = J.i(OUVERTURE), J.i(CLOTURE)
        lignes.append((J.o[a], J.h[a:b].max(), J.l[a:b].min(), J.c[b - 1]))
    d = pd.DataFrame(lignes, columns=["ouv", "haut", "bas", "clot"], index=pd.DatetimeIndex(s.jours))
    tr = np.maximum(d.haut - d.bas, np.maximum((d.haut - d.clot.shift()).abs(), (d.bas - d.clot.shift()).abs()))
    return pd.DataFrame({"clot_veille": d.clot.shift(), "haut_veille": d.haut.shift(), "bas_veille": d.bas.shift(),
                         "atr": tr.rolling(14).mean().shift(), "ouv": d.ouv})


if __name__ == "__main__":
    s = charge(force=True)
    print(f"{len(s)} séances, {s.jours[0]} → {s.jours[-1]}, {len(s.m):,} barres, horloge vérifiée année par année")
