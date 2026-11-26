"""Les courtiers : là où partent les ordres. Une seule interface, trois branchements.

- Papier : simulé, mêmes règles que le backtest (entrée à l'ouverture de la barre suivante, stop compté
  d'abord si stop et cible tombent dans la même barre, frais compris). C'est le mode par défaut.
- Tradovate (Topstep, Tradeify, Apex passent par Tradovate) : API REST officielle, ordre d'entrée avec
  stop et cible attachés (OSO). Clés dans le fichier .env.
- MT5 (FTMO) : bibliothèque officielle MetaTrader5 pour Python. Elle ne tourne que sous Windows.

⚠️ Les branchements Tradovate et MT5 suivent la documentation officielle mais n'ont PAS été testés avec un
vrai compte. Ils sont là pour montrer le câblage ; à tester d'abord sur un compte de démonstration.
"""
from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass, field

from ..backtest import COUT


@dataclass
class Position:
    sens: int
    qte: int
    p_in: float
    stop: float
    cible: float | None
    fin: int
    m_in: int
    pire: float = 0.0          # en points, flottant compris
    meilleur: float = 0.0
    rechute: float = 0.0


@dataclass
class Papier:
    """Courtier simulé. `sur_barre` renvoie les événements de la barre : entrée, stop, cible, heure."""
    cout: float = COUT
    position: Position | None = None
    attente: dict | None = None           # ordre à exécuter à l'ouverture de la prochaine barre
    historique: list = field(default_factory=list)
    nom: str = "papier"

    def entrer(self, sens, qte, stop_pts=None, stop_niveau=None, cible_r=None, cible_niveau=None, fin=955):
        self.attente = dict(sens=sens, qte=qte, stop_pts=stop_pts, stop_niveau=stop_niveau,
                            cible_r=cible_r, cible_niveau=cible_niveau, fin=fin)

    def tout_fermer(self, prix, m):
        ev = []
        self.attente = None
        if self.position:
            ev.append(self._sortie(prix, m, "arrêt"))
        return ev

    def _sortie(self, prix, m, raison):
        p = self.position
        brut = p.sens * (prix - p.p_in)
        ev = dict(type="sortie", raison=raison, m=m, prix=prix, sens=p.sens, qte=p.qte, p_in=p.p_in,
                  risque=abs(p.p_in - p.stop), pts=brut - self.cout, pire=p.pire - self.cout / 2,
                  meilleur=p.meilleur, rechute=p.rechute)
        self.historique.append(ev)
        self.position = None
        return ev

    def sur_barre(self, m, o, h, l, c):
        ev = []
        if self.attente:
            a, self.attente = self.attente, None
            stop_pts = a["stop_pts"] if a["stop_pts"] is not None else a["sens"] * (o - a["stop_niveau"])
            if a["cible_niveau"] is not None:
                cible = a["cible_niveau"]
                if a["sens"] * (cible - o) <= 0:
                    return ev
            else:
                cible = None if a["cible_r"] is None else o + a["sens"] * a["cible_r"] * stop_pts
            if stop_pts > 0:
                self.position = Position(a["sens"], a["qte"], o, o - a["sens"] * stop_pts, cible, a["fin"], m)
                ev.append(dict(type="entree", m=m, prix=o, sens=a["sens"], qte=a["qte"], stop=self.position.stop,
                               cible=cible))
        p = self.position
        if p is None:
            return ev
        risque = abs(p.p_in - p.stop)
        defav, fav = ((l - p.p_in), (h - p.p_in)) if p.sens > 0 else ((p.p_in - h), (p.p_in - l))
        touche_s = (l <= p.stop) if p.sens > 0 else (h >= p.stop)
        touche_c = p.cible is not None and ((h >= p.cible) if p.sens > 0 else (l <= p.cible))
        if touche_c and not touche_s:
            fav = min(fav, abs(p.cible - p.p_in))
        p.meilleur = max(p.meilleur, fav)
        p.pire = min(p.pire, max(defav, -risque))
        p.rechute = max(p.rechute, p.meilleur - max(defav, -risque))
        if touche_s:
            ev.append(self._sortie(p.stop, m, "stop"))
        elif touche_c:
            ev.append(self._sortie(p.cible, m, "cible"))
        elif m + 1 >= p.fin:
            ev.append(self._sortie(c, m, "heure"))
        return ev


class Tradovate:
    """API REST Tradovate (https://api.tradovate.com). Variables : TRADOVATE_NOM, TRADOVATE_MDP,
    TRADOVATE_APP_ID, TRADOVATE_CID, TRADOVATE_SECRET, TRADOVATE_COMPTE ; TRADOVATE_DEMO=1 pour la démo."""
    nom = "tradovate"

    def __init__(self, symbole="MNQZ6"):
        demo = os.environ.get("TRADOVATE_DEMO", "1") == "1"
        self.base = f"https://{'demo' if demo else 'live'}.tradovateapi.com/v1"
        self.symbole = symbole
        self.jeton = self._post("/auth/accesstokenrequest", dict(
            name=os.environ["TRADOVATE_NOM"], password=os.environ["TRADOVATE_MDP"],
            appId=os.environ["TRADOVATE_APP_ID"], appVersion="1.0", cid=int(os.environ["TRADOVATE_CID"]),
            sec=os.environ["TRADOVATE_SECRET"]), auth=False)["accessToken"]
        self.compte = int(os.environ["TRADOVATE_COMPTE"])

    def _post(self, chemin, corps, auth=True):
        req = urllib.request.Request(self.base + chemin, data=json.dumps(corps).encode(), method="POST",
                                     headers={"Content-Type": "application/json",
                                              **({"Authorization": f"Bearer {self.jeton}"} if auth else {})})
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.load(r)

    def entrer(self, sens, qte, stop, cible):
        """Ordre au marché avec stop et cible attachés (placeOSO). stop et cible en niveaux de prix."""
        cote = "Buy" if sens > 0 else "Sell"
        inverse = "Sell" if sens > 0 else "Buy"
        corps = dict(accountSpec=os.environ.get("TRADOVATE_NOM"), accountId=self.compte, action=cote,
                     symbol=self.symbole, orderQty=qte, orderType="Market", isAutomated=True,
                     bracket1=dict(action=inverse, orderType="Stop", stopPrice=stop))
        if cible is not None:
            corps["bracket2"] = dict(action=inverse, orderType="Limit", price=cible)
        return self._post("/order/placeOSO", corps)

    def tout_fermer(self, *_):
        """Le bouton d'arrêt : annule les ordres en attente et solde la position."""
        return self._post("/order/liquidatePosition", dict(accountId=self.compte, symbol=self.symbole, admin=False))


class MT5:
    """MetaTrader 5 (FTMO). Windows seulement : pip install MetaTrader5, terminal MT5 ouvert et connecté."""
    nom = "mt5"

    def __init__(self, symbole="US100.cash"):
        import MetaTrader5 as mt5          # n'existe que sous Windows
        if not mt5.initialize():
            raise RuntimeError(f"MT5 : connexion impossible ({mt5.last_error()})")
        self.mt5, self.symbole = mt5, symbole

    def entrer(self, sens, lots, stop, cible):
        m = self.mt5
        prix = m.symbol_info_tick(self.symbole).ask if sens > 0 else m.symbol_info_tick(self.symbole).bid
        demande = dict(action=m.TRADE_ACTION_DEAL, symbol=self.symbole, volume=float(lots),
                       type=m.ORDER_TYPE_BUY if sens > 0 else m.ORDER_TYPE_SELL, price=prix, sl=stop,
                       deviation=20, magic=2026, comment="prop-desk", type_filling=m.ORDER_FILLING_IOC)
        if cible is not None:
            demande["tp"] = cible
        return m.order_send(demande)

    def tout_fermer(self, *_):
        m = self.mt5
        for p in m.positions_get(symbol=self.symbole) or []:
            sens = m.ORDER_TYPE_SELL if p.type == m.POSITION_TYPE_BUY else m.ORDER_TYPE_BUY
            prix = m.symbol_info_tick(self.symbole).bid if sens == m.ORDER_TYPE_SELL else m.symbol_info_tick(self.symbole).ask
            m.order_send(dict(action=m.TRADE_ACTION_DEAL, symbol=self.symbole, volume=p.volume, type=sens,
                              position=p.ticket, price=prix, deviation=20, magic=2026, comment="arrêt"))
