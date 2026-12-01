"""Ligne de commande.

  python -m desk donnees                     charge et vérifie les 16 ans de données
  python -m desk agence [--idees 3]          une séance de l'agence (agents + tests + bot)
  python -m desk contrat                     ce que vaut chaque prop firm pour un trader sans avantage
  python -m desk construire orb minutes=15   essaie une idée sur 2010-2019 seulement (le coffre reste fermé)
  python -m desk bot [--config ...] [--rejeu AAAA-MM-JJ] [--jours 5] [--direct] [--reel tradovate|mt5]
  python -m desk stop                        le bouton d'arrêt
  python -m desk site                        exporte les résultats pour la page web
"""
from __future__ import annotations

import argparse
import json
import sys

import numpy as np


def _valeur(x):
    if x in ("aucune", "None"):
        return None
    for t in (int, float):
        try:
            return t(x)
        except ValueError:
            pass
    return x


def main(argv=None):
    a = argparse.ArgumentParser(prog="desk")
    sous = a.add_subparsers(dest="cmd", required=True)
    sous.add_parser("donnees")
    ag = sous.add_parser("agence")
    ag.add_argument("--idees", type=int, default=3)
    ag.add_argument("--consigne")
    sous.add_parser("contrat")
    co = sous.add_parser("construire")
    co.add_argument("famille")
    co.add_argument("reglages", nargs="*")
    b = sous.add_parser("bot")
    b.add_argument("--config", default="bots/exemple/bot.toml")
    b.add_argument("--rejeu", help="date d'une séance historique à rejouer (par défaut la dernière)")
    b.add_argument("--jours", type=int, default=1)
    b.add_argument("--direct", action="store_true", help="flux Yahoo en direct, papier")
    b.add_argument("--reel", choices=["tradovate", "mt5"])
    b.add_argument("--repartir", action="store_true", help="efface le fichier ARRET avant de démarrer")
    cp = sous.add_parser("compte", help="« Mon challenge » en direct depuis le pont MT5")
    cp.add_argument("--port", type=int, default=4430)
    cp.add_argument("--fichier", help="chemin de propdesk_compte.json si MT5 n'est pas trouvé")
    sous.add_parser("stop")
    sous.add_parser("site")
    x = a.parse_args(argv)

    if x.cmd == "donnees":
        from . import donnees as D
        s = D.charge(force=True)
        print(f"{len(s)} séances, {s.jours[0]} → {s.jours[-1]}, horloge vérifiée année par année")
    elif x.cmd == "agence":
        from . import agence
        agence.seance(x.idees, x.consigne)
    elif x.cmd == "contrat":
        from . import agence, donnees as D
        s = D.charge()
        r = agence.contrat_seul(s, D.contexte(s))
        for f in r["par_firme"]:
            m = f["meilleure"]
            print(f"{f['nom']:<28} risque {m['risque']:.2%} : passe {m['taux']} %, espérance {m['esperance']:+} $ par tentative")
    elif x.cmd == "construire":
        from . import donnees as D, validation as V
        s = D.charge()
        choix = {k: [_valeur(v) for v in val.split(",")] for k, val in (r.split("=") for r in x.reglages)}
        r = V.construire(s, D.contexte(s), x.famille, choix)
        print(json.dumps({k: r[k] for k in ("combinaisons", "seuil", "meilleur", "passe", "raisons")},
                         ensure_ascii=False, indent=1, default=str))
    elif x.cmd == "compte":
        from . import compte
        compte.servir(x.port, x.fichier)
    elif x.cmd == "stop":
        from .bot import arret
        arret.demander()
        print("Arrêt demandé : le bot solde tout et s'arrête à la prochaine barre.")
    elif x.cmd == "site":
        from . import site
        site.exporter()
    elif x.cmd == "bot":
        lance_bot(x)


def lance_bot(x):
    from . import donnees as D
    from .bot import arret, flux
    from .bot.bot import Bot, charge_config
    from .regles import firmes
    cfg = charge_config(x.config)
    f = firmes()[cfg["firme"]]
    if x.repartir:
        arret.effacer()
    if arret.demande():
        sys.exit(f"Le fichier ARRET existe ({arret.demande()}) : relancez avec --repartir pour redémarrer.")
    reel = None
    if x.reel == "tradovate":
        from .bot.courtiers import Tradovate
        reel = Tradovate()
    elif x.reel == "mt5":
        from .bot.courtiers import MT5
        reel = MT5()
    bot = Bot(cfg, f, reel=reel)
    print(f"Bot {cfg['idee']} · {cfg['famille']} · {f.nom} {f.plan} · risque {cfg['risque']:.2%} · "
          f"{'RÉEL ' + x.reel if reel else 'papier'}{'' if cfg.get('valide') else ' · stratégie NON validée'}")
    s = D.charge()
    ctx = D.contexte(s)
    try:
        if x.direct:
            import datetime as dt
            bot.seance(flux.yahoo(), flux.contexte_yahoo(), np.datetime64(dt.date.today()))
        else:
            k0 = s.indice(x.rejeu) if x.rejeu else len(s) - x.jours
            for k in range(k0, min(k0 + x.jours, len(s))):
                print(f"— séance du {s.jours[k]} —")
                bot.seance(flux.rejeu(s.jour(k)), ctx.iloc[k], s.jours[k])
                if bot.fini:
                    break
    except KeyboardInterrupt:
        arret.demander("Ctrl+C")
        bot._arret_urgence(None, "Ctrl+C")
    from .bot.bot import _d
    print(f"Fin : gain du challenge {_d(bot.gain(), True)}, {len(bot.trades)} trades{', ' + bot.fini if bot.fini else ''}")


if __name__ == "__main__":
    main()
