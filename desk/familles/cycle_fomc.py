"""Famille « cycle_fomc » (HYP-002) : prime des semaines paires du cycle FOMC (Cieslak, Morse & Vissing-Jorgensen,
Journal of Finance 2019, doi 10.1111/jofi.12818). Définitions reprises du texte (document de travail, oct. 2015) :
- jour 0 = jour d'une réunion PROGRAMMÉE du FOMC (2e jour d'une réunion de deux jours) ;
- les jours se comptent hors week-ends ; un jour férié compte (rendement nul dans l'article) ;
- semaine -1 = jours -6 à -2 avant la réunion SUIVANTE ; semaine 0 = jours -1 à 3 ; 1 = 4-8 ; 2 = 9-13 ; 3 = 14-18 ;
  4 = 19-23 ; 5 = 24-28 ; 6 = 29-33 ; un jour à 6 jours ou moins de la réunion suivante appartient à celle-ci ;
  au-delà du jour 33 et avant le jour -6 suivant : hors cycle (aucun trade).
Semaines paires = 0, 2, 4, 6 ; impaires = -1, 1, 3, 5.

Différences assumées avec l'article (documentées dans le pré-enregistrement) :
1. rendement d'une séance de futures 18:00 → 16:40 NY (Lucid : à plat avant 16:45) au lieu du rendement
   clôture-clôture d'un indice au comptant ; les futures sont déjà un rendement « en excès » du taux court
   (les proxies HistData ne le sont pas : écart de l'ordre de 0,5 pb par jour en 2015-2019, annulé par la comparaison) ;
2. règle de trading : ACHAT les jours de semaine paire, VENTE les jours de semaine impaire — c'est la comparaison
   paires - impaires de l'article, et elle neutralise la hausse générale des actions ;
3. variante « semaine0 = exclue » : sépare l'effet des semaines paires de la dérive pré-FOMC (semaine 0), documentée
   comme disparue après 2015 (Kurov et al. 2021 ; Ben Dor & Rosa 2019).

Pas de regard vers le futur : pour une date d, seules les réunions déjà PUBLIÉES à d sont utilisées (calendrier d'une
année réputé connu au 1er janvier de cette année : hypothèse prudente, labo/calendriers/fomc.toml).
"""
from __future__ import annotations

import datetime as dt
import tomllib

import numpy as np
import pandas as pd

from .. import labo, simulation as S

NOM = "cycle_fomc"
DESCRIPTION = "achat les jours de semaine paire du cycle FOMC, vente les jours de semaine impaire, séance 18:00 → 16:40"
BORNES = {"regle": ["pairs_longs_impairs_vendus"], "semaine0": ["incluse", "exclue"]}
ENTREE, SORTIE = -360, 1000          # 18:00 la veille, 16:40 (minutes de séance)
SEMAINES = [(-6, -2, -1), (-1, 3, 0), (4, 8, 1), (9, 13, 2), (14, 18, 3), (19, 23, 4), (24, 28, 5), (29, 33, 6)]


def reunions_programmees() -> list[dt.date]:
    with open(labo.dossier() / "calendriers" / "fomc.toml", "rb") as f:
        c = tomllib.load(f)
    hors = set(c.get("non_programmees", []))
    return sorted(dt.date.fromisoformat(x) for x in c["dates"] if x not in hors)


def publiee_le(r: dt.date) -> dt.date:
    return dt.date(r.year, 1, 1)


def jours_ouvres(a: dt.date, b: dt.date) -> int:
    """Nombre de jours hors week-ends de a (inclus) à b (exclu) ; négatif si b < a. Les jours fériés comptent."""
    return int(np.busday_count(a, b))


def semaine(d: dt.date, reunions: list[dt.date]) -> int | None:
    """Semaine du cycle FOMC de la date d, avec les seules réunions PUBLIÉES à la date d."""
    connues = [r for r in reunions if publiee_le(r) <= d]
    suiv = [r for r in connues if r > d]
    if suiv:
        k = jours_ouvres(d, suiv[0])                  # d est le jour -k de la réunion suivante
        if k == 1:
            return 0
        if 2 <= k <= 6:
            return -1
    prec = [r for r in connues if r <= d]
    if not prec:
        return None
    k = jours_ouvres(prec[-1], d)                     # jours depuis la dernière réunion (jour 0 = la réunion)
    for a, b, w in SEMAINES[1:]:
        if a <= k <= b:
            return w
    return None


def trades(s, p) -> list[dict]:
    reunions = reunions_programmees()
    px, ret = [], []
    for k in range(len(s)):
        J = s.jour(k)
        e, f = S.px_debut(J, ENTREE), S.px_fin(J, SORTIE)
        ok = e is not None and f is not None
        px.append((e, f) if ok else None)
        ret.append(f - e if ok else np.nan)
    unite = S.moyenne_passee_abs(ret)
    out = []
    for k in range(len(s)):
        if px[k] is None or not np.isfinite(unite[k]) or unite[k] <= 0:
            continue
        d = pd.Timestamp(s.jours[k]).date()
        w = semaine(d, reunions)
        if w is None or (p["semaine0"] == "exclue" and w == 0):
            continue
        out.append(dict(date=pd.Timestamp(d), sens=1 if w % 2 == 0 else -1, entree=px[k][0], sortie=px[k][1],
                        risque=unite[k], issue="heure", semaine=w))
    return out
