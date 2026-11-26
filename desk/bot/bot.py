"""Le bot : il lit les barres, demande le signal à la stratégie, calcule la taille avec les règles de la
firme, passe l'ordre avec son stop et sa cible, prévient sur Discord, et s'arrête au bouton.

Garde-fous, dans l'ordre où le bot les regarde avant chaque barre :
  1. le bouton d'arrêt (fichier ARRET ou Ctrl+C) : tout est soldé, le bot s'arrête ;
  2. une règle de la firme enfreinte : le bot s'arrête ;
  3. objectif du challenge atteint : plus aucun trade (on ne risque pas un compte gagné) ;
  4. journée coupée : perte du jour au-delà de 50 % de la limite, ou gros jour qui casserait la consistance ;
  5. compte trop près de sa perte maximale pour trader normalement : le bot s'arrête.
Le même code de taille (desk/taille.py) et de règles (desk/regles.py) que le simulateur : ce qui a été
testé est ce qui tourne.
"""
from __future__ import annotations

import tomllib
from pathlib import Path

import numpy as np

from .. import strategies as S
from ..donnees import Jour
from ..regles import Etat, Firme
from ..taille import Taille
from . import alertes, arret
from .courtiers import Papier

RACINE = Path(__file__).resolve().parent.parent.parent


def charge_config(chemin) -> dict:
    with open(chemin, "rb") as f:
        cfg = tomllib.load(f)
    cfg["reglages"] = {k: (None if v == "aucune" else v) for k, v in cfg["reglages"].items()}
    return cfg


def _hm(m):
    m = int(m) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def _px(x):
    return f"{x:,.2f}".replace(",", " ").replace(".", ",")


def _d(x, signe=False):
    """Dollars à la française : +1 250 $."""
    t = f"{abs(x):,.0f}".replace(",", " ") + " $"
    return (("+" if x >= 0 else "−") + t) if signe else t


def _r(x):
    return f"{x:+.2f}".replace(".", ",").replace("-", "−") + " R"


class Bot:
    def __init__(self, cfg: dict, firme: Firme, courtier=None, reel=None):
        if reel is not None and not cfg.get("valide"):
            raise SystemExit("Ce bot n'a pas été validé par l'agence : il ne peut tourner qu'en papier.")
        self.cfg, self.f = cfg, firme
        self.t = Taille(risque=cfg["risque"], mode=cfg.get("mode_taille", "fixe"),
                        arret_jour=cfg.get("garde_fous", {}).get("arret_jour", 0.5))
        self.papier = courtier or Papier()          # en réel, le papier tourne en parallèle et tient les comptes
        self.reel = reel
        self.etat = Etat(firme.evaluation)
        self.cible = firme.cibles[0]
        self.fonction = S.FAMILLES[cfg["famille"]][0]
        self.p = cfg["reglages"]
        self.fini = None                            # raison de l'arrêt définitif
        self.trades = []

    # --- unités ---
    def _unites_txt(self, n):
        if self.f.marche == "cfd":
            return f"{n / 100:.2f} lot"
        return f"{n} MNQ"

    def _usd(self, n, pts):
        return n * self.f.unite_par_point * pts

    def gain(self):
        return self.etat.solde - self.etat.c.taille

    # --- événements du courtier ---
    def _evenement(self, ev):
        sens = "ACHAT" if ev["sens"] > 0 else "VENTE"
        if ev["type"] == "entree":
            cible = f" · cible {_px(ev['cible'])}" if ev["cible"] is not None else ""
            alertes.envoie(f"✅ Trade exécuté {_hm(ev['m'])} : {sens} {self._unites_txt(ev['qte'])} à {_px(ev['prix'])}"
                           f" · stop {_px(ev['stop'])}{cible}")
            return
        n = ev["qte"]
        vivant = self.etat.trade(self._usd(n, ev["pts"]), self._usd(n, ev["pire"]), self._usd(n, ev["meilleur"]),
                                 self._usd(n, ev["rechute"]))
        usd = self._usd(n, ev["pts"])
        self.trades.append(dict(m=ev["m"], sens=ev["sens"], qte=n, R=ev["pts"] / ev["risque"], usd=usd,
                                raison=ev["raison"]))
        titre = {"cible": "🎯 Cible touchée", "stop": "🛑 Stop touché", "heure": "⏱ Sortie de fin de journée",
                 "arrêt": "⏹ Position soldée"}[ev["raison"]]
        alertes.envoie(f"{titre} {_hm(ev['m'])} : {_d(usd, True)} ({_r(ev['pts'] / ev['risque'])}) · "
                       f"gain du challenge {_d(self.gain(), True)} / {_d(self.cible)}")
        if not vivant:
            self.fini = f"règle enfreinte : {self.etat.raison}"
            alertes.envoie(f"❌ {self.fini}. Le bot s'arrête.")

    # --- une séance ---
    def seance(self, flux, ctx, date) -> list[dict]:
        self.etat.nouvelle_journee()
        cols = {k: [] for k in "mohlc"}
        utilises, pnl_debut, coupe_signalee = set(), self.etat.solde, False
        derniere = None
        for barre in flux:
            if self.fini:
                break
            raison = arret.demande()
            if raison:
                self._arret_urgence(derniere, raison)
                break
            derniere = barre
            for ev in self.papier.sur_barre(*barre):
                self._evenement(ev)
            if self.fini:
                if self.reel:
                    self.reel.tout_fermer()
                break
            for k, v in zip("mohlc", barre):
                cols[k].append(v)
            if self.papier.position or self.papier.attente:
                continue
            if self.gain() >= self.cible and self.cfg.get("garde_fous", {}).get("arret_objectif", True):
                self.fini = "objectif du challenge atteint"
                alertes.envoie(f"🏁 Objectif atteint ({_d(self.gain(), True)}) : plus aucun trade.")
                break
            if self.t.abandon(self.etat):
                self.fini = "compte trop près de sa perte maximale"
                alertes.envoie(f"❌ {self.fini} : le bot s'arrête.")
                break
            if not self.t.journee_ouverte(self.f, self.etat, self.etat.solde - pnl_debut, self.cible):
                if not coupe_signalee:
                    alertes.envoie("⏸ Garde-fou : journée coupée, plus de trade aujourd'hui.")
                    coupe_signalee = True
                continue
            J = Jour(date, *(np.asarray(cols[k], dtype=float) for k in "mohlc"))
            for sig in self.fonction(J, ctx, self.p):
                if sig["i"] != len(J.m) or (sig["sens"], sig["i"]) in utilises:
                    continue
                utilises.add((sig["sens"], sig["i"]))
                est = sig["stop_pts"] if sig.get("stop_pts") is not None else abs(J.c[-1] - sig["stop_niveau"])
                reste = self.cible - self.gain()
                n = self.t.unites(self.f, self.etat, est, reste)
                if n == 0:
                    alertes.envoie(f"↷ Signal {_hm(J.m[-1] + 1)} ignoré : stop de {est:.0f} points trop large "
                                   f"pour la mise et le plafond de contrats.")
                    continue
                self.papier.entrer(sig["sens"], n, sig.get("stop_pts"), sig.get("stop_niveau"), sig.get("cible_r"),
                                   sig.get("cible_niveau"), sig["fin"])
                if self.reel:
                    stop = sig.get("stop_niveau") if sig.get("stop_niveau") is not None else J.c[-1] - sig["sens"] * est
                    cible = sig.get("cible_niveau")
                    if cible is None and sig.get("cible_r") is not None:
                        cible = J.c[-1] + sig["sens"] * sig["cible_r"] * est
                    self.reel.entrer(sig["sens"], n, stop, cible)
                alertes.envoie(f"📤 Ordre envoyé {_hm(J.m[-1])} : {'ACHAT' if sig['sens'] > 0 else 'VENTE'} "
                               f"{self._unites_txt(n)} ({self.cfg['famille']}), risque prévu {_d(self._usd(n, est))}")
                break
        if self.papier.position and derniere and not self.fini:
            for ev in self.papier.tout_fermer(derniere[4], derniere[0]):
                self._evenement(ev)
        self.etat.fin_journee()
        return self.trades

    def _arret_urgence(self, derniere, raison):
        prix, m = (derniere[4], derniere[0]) if derniere else (0.0, 0)
        if self.reel:
            self.reel.tout_fermer()
        for ev in self.papier.tout_fermer(prix, m):
            self._evenement(ev)
        self.fini = f"bouton d'arrêt ({raison})"
        alertes.envoie(f"🚨 ARRÊT D'URGENCE : ordres annulés, position soldée. Le bot est arrêté. ({raison})")
