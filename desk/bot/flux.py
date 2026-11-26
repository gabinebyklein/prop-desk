"""D'où viennent les barres d'une minute.
- Rejeu : une séance historique, barre par barre, comme en direct (démonstration, tests, vidéo).
- Yahoo : le contrat à terme Nasdaq (NQ=F) toutes les 60 secondes. Données gratuites et RETARDÉES :
  bonnes pour le papier, pas pour le réel (en réel, utiliser le flux du courtier).
"""
from __future__ import annotations

import json
import time
import urllib.request

import pandas as pd

from ..donnees import Jour


def rejeu(J: Jour, pause=0.0):
    for k in range(len(J.m)):
        yield int(J.m[k]), float(J.o[k]), float(J.h[k]), float(J.l[k]), float(J.c[k])
        if pause:
            time.sleep(pause)


def yahoo(symbole="NQ=F", attente=60):
    """Renvoie chaque barre terminée une seule fois, en minutes heure de New York."""
    vues = set()
    while True:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbole}?interval=1m&range=1d"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        try:
            r = json.load(urllib.request.urlopen(req, timeout=20))["chart"]["result"][0]
            q = r["indicators"]["quote"][0]
            t = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York")
            for k in range(len(t) - 1):                    # la dernière barre n'est pas finie
                if t[k] in vues or q["open"][k] is None:
                    continue
                vues.add(t[k])
                m = t[k].hour * 60 + t[k].minute
                yield (m - 1440 if m >= 18 * 60 else m), q["open"][k], q["high"][k], q["low"][k], q["close"][k]
        except Exception as e:
            print("  flux Yahoo indisponible :", e, flush=True)
        time.sleep(attente)


def contexte_yahoo(symbole="NQ=F"):
    """Le contexte du jour pour le direct : clôture, plus haut, plus bas d'hier et ATR 14 jours, depuis les
    barres quotidiennes Yahoo (séance complète des futures : une approximation de la séance régulière)."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbole}?interval=1d&range=2mo"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    r = json.load(urllib.request.urlopen(req, timeout=20))["chart"]["result"][0]
    q = pd.DataFrame(r["indicators"]["quote"][0]).dropna()
    hier = q.iloc[-2]
    tr = pd.concat([q.high - q.low, (q.high - q.close.shift()).abs(), (q.low - q.close.shift()).abs()], axis=1).max(axis=1)
    return pd.Series(dict(clot_veille=hier.close, haut_veille=hier.high, bas_veille=hier.low,
                          atr=tr.iloc[-15:-1].mean(), ouv=q.iloc[-1].open))
