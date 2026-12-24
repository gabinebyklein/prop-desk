"""Le simulateur de challenges : des centaines de tentatives décalées sur les années jamais vues.

On démarre une tentative chaque séance de 2020 à aujourd'hui (tentatives « décalées ») et on la rejoue
sur l'histoire RÉELLE, trade par trade, avec les règles de la firme. Pour chaque tentative on note :
réussie ou ratée (et pourquoi), combien de séances, ce qu'elle a coûté, puis ce que le compte financé
a payé sur les `horizon` séances suivantes. On en tire ce qui compte pour décider :
- la probabilité de passer ;
- l'espérance par tentative = paiements moyens − frais moyens (en dollars) ;
- le coût moyen d'une réussite (frais dépensés par compte obtenu) ;
- le temps pour passer.

Et toujours la même comparaison : les mêmes trades avec un sens tiré à pile ou face. Ce que le hasard
gagne, c'est ce que vaut le contrat de la firme à lui seul ; l'avantage de la stratégie, c'est l'écart.
"""
from __future__ import annotations

from collections import Counter

import numpy as np
import pandas as pd

from .regles import Etat, Firme, plafond_unites
from .taille import Taille

MAX_SEANCES = 250          # limite TECHNIQUE de simulation (un an) : une tentative encore ouverte à ce stade est
                           # « inachevee », ni réussie ni ratée (décision P-2, lot 7b.3) ; aucune firme modélisée
                           # n'a de durée maximale (duree_max absente des huit fichiers)
RAISON_LIMITE = f"limite technique de simulation : {MAX_SEANCES} séances sans réussite ni échec"


def limite_technique(r: dict) -> bool:
    """Tentative arrêtée par MAX_SEANCES. Lot 7b.3.1 : dans les statistiques (simule, optimise, cycle), elle compte
    EXACTEMENT comme l'ancienne « ratee » d'avant le lot 7b.3 : une tentative de plus au dénominateur, une
    non-réussite, son coût d'évaluation (une fois, `cout`), un gain nul (aucun retrait possible pendant
    l'évaluation). Seule différence : elle n'est pas un échec métier, donc absente de `raisons`, et comptée à part
    (`limite_technique`). À ne pas confondre avec l'« inachevee » sans raison de la fin des données, qui reste
    écartée."""
    return r["statut"] == "inachevee" and r.get("raison") == RAISON_LIMITE
COLS = ["R", "mae_R", "mfe_R", "dd_R", "risque"]
INV = ["R_inverse", "mae_R_inverse", "mfe_R_inverse", "dd_R_inverse", "risque"]


def jours_de(df: pd.DataFrame, dates, graine: int | None = None) -> list[np.ndarray]:
    """Une liste par séance (vide si pas de trade). graine ≠ None : sens tiré au hasard, trade par trade."""
    if graine is not None and len(df):
        rng = np.random.default_rng(graine)
        inv = rng.random(len(df)) < 0.5
        a, b = df[COLS].to_numpy(), df[INV].to_numpy()
        m = np.where(inv[:, None], b, a)
    else:
        m = df[COLS].to_numpy() if len(df) else np.empty((0, 5))
    par = {}
    for d, ligne in zip(pd.DatetimeIndex(df["date"]) if len(df) else [], m):
        par.setdefault(d.normalize(), []).append(ligne)
    return [np.array(par.get(pd.Timestamp(d), []), dtype=float).reshape(-1, 5) for d in dates]


def _journee(f: Firme, e: Etat, t: Taille, jour, cible, stats):
    """Joue une séance. Renvoie (pnl, a_trade, vivant)."""
    e.nouvelle_journee()
    pnl, a_trade = 0.0, False
    if t.abandon(e):
        e.raison = "marge épuisée"
        return pnl, a_trade, False
    for R, mae, mfe, dd, risque in jour:
        reste = None if cible is None else cible - (e.solde - e.c.taille)
        if not t.journee_ouverte(f, e, pnl, cible):
            break
        n = t.unites(f, e, risque, reste)
        stats["trades"] += 1
        if n == 0:
            stats["sautes"] += 1
            continue
        plafond = plafond_unites(f, e)
        if plafond is not None and n == plafond:
            stats["plafonnes"] += 1
        usd = n * f.unite_par_point * risque
        a_trade = True
        avant = e.solde
        if not e.trade(R * usd, mae * usd, mfe * usd, dd * usd):
            return e.solde - avant + pnl, a_trade, False
        pnl += e.solde - avant
        if e.coupe_jour:
            break
    e.fin_journee()
    return pnl, a_trade, True


def tentative(jours, k0, f: Firme, t: Taille, horizon=63, trace: list | None = None) -> dict:
    """`trace` (lot 9.6-A, facultatif) : liste remplie à chaque clôture de l'évaluation de (solde, plancher, pire baisse
    depuis le plus haut solde, latent compris). Mesure seule : le résultat rendu est le même avec ou sans."""
    if f.inconnus:
        raise ValueError(f"{f.id} : règles non vérifiées ({', '.join(f.inconnus)}) — simulation refusée")
    stats = Counter()
    k = k0
    for cible in f.cibles:
        e = Etat(f.evaluation)
        debut, jours_trades, meilleur = k, 0, 0.0
        while True:
            if k >= len(jours):
                return dict(statut="inachevee", stats=stats)
            if f.duree_max is not None and k - debut >= f.duree_max:
                return dict(statut="ratee", raison="temps écoulé", seances=k - k0,
                            cout=f.cout_evaluation(k - k0), stats=stats)
            if k - k0 >= MAX_SEANCES:                      # P-2 : pas un échec métier, pas une réussite
                return dict(statut="inachevee", raison=RAISON_LIMITE, seances=k - k0,
                            cout=f.cout_evaluation(k - k0), stats=stats)
            pnl, a_trade, vivant = _journee(f, e, t, jours[k], cible, stats)
            k += 1
            if trace is not None:
                trace.append((e.solde, e.plancher, e.repli_max))
            if not vivant:
                return dict(statut="ratee", raison=e.raison, seances=k - k0, cout=f.cout_evaluation(k - k0), stats=stats)
            jours_trades += a_trade
            meilleur = max(meilleur, pnl)
            gain = e.solde - e.c.taille
            if gain >= cible and jours_trades >= f.jours_min and (not f.consistance or meilleur <= f.consistance * gain):
                break
    seances_eval = k - k0
    cout = f.cout_evaluation(seances_eval) + f.activation
    paye, premier = _finance(jours, k, f, t, horizon, stats)
    if f.paiement.rembourse and premier is not None:
        paye += f.prix
    return dict(statut="reussie", seances=seances_eval, cout=cout, paye=paye, premier=premier, stats=stats)


def _finance(jours, k, f: Firme, t: Taille, horizon, stats):
    """Le compte financé : on trade `horizon` séances et on retire selon les règles de paiement."""
    e, p = Etat(f.finance), f.paiement
    paye, premier, depuis, gagnants, gains_cycle, meilleur = 0.0, None, 0, 0, 0.0, 0.0
    n_paiements = 0
    for j in range(k, min(k + horizon, len(jours))):
        if p.paiements_max is not None and n_paiements >= p.paiements_max:
            break
        pnl, _, vivant = _journee(f, e, t, jours[j], None, stats)
        if not vivant:
            break
        depuis += 1
        gagnants += pnl >= max(p.gain_min_jour, 1e-9)
        gains_cycle += pnl
        meilleur = max(meilleur, pnl)
        dispo = e.solde - e.c.taille - p.coussin
        ok_consist = not p.consistance or gains_cycle <= 0 or meilleur <= p.consistance * gains_cycle
        retrait = min(dispo, p.part_max * (e.solde - e.c.taille), p.retrait_max)
        if depuis >= p.cycle and gagnants >= p.jours_gagnants_min and retrait >= max(p.retrait_min, 1.0) and ok_consist:
            e.solde -= retrait
            if p.plancher_apres == "depart":
                e.plancher = max(e.plancher, e.c.taille)
            elif p.plancher_apres == "verrou":            # Lucid : la perte max se fige au solde de verrouillage
                e.plancher = max(e.plancher, e.c.taille + (e.c.dd_blocage or 0.0))
            paye += p.partage * retrait
            n_paiements += 1
            premier = premier if premier is not None else j - k + 1
            depuis, gagnants, gains_cycle, meilleur = 0, 0, 0.0, 0.0
    return paye, premier


def simule(jours, f: Firme, t: Taille, pas=1, horizon=63) -> dict:
    if f.inconnus:
        raise ValueError(f"{f.id} : règles non vérifiées ({', '.join(f.inconnus)}) — simulation refusée")
    res = [tentative(jours, k0, f, t, horizon) for k0 in range(0, len(jours), pas)]
    finies = [r for r in res if r["statut"] != "inachevee" or limite_technique(r)]   # 7b.3.1 : voir limite_technique
    if not finies:
        return dict(n=0, limite_technique=0)                # ligne vide : aucune issue connue, rien d'inventé
    ok = [r for r in finies if r["statut"] == "reussie"]
    st = sum((r["stats"] for r in res), Counter())
    cout = float(np.mean([r["cout"] for r in finies]))
    paye = float(np.sum([r.get("paye", 0.0) for r in ok]) / len(finies))
    taux = len(ok) / len(finies)
    return dict(
        n=len(finies), taux=round(taux * 100, 1),
        seances_med=int(np.median([r["seances"] for r in ok])) if ok else None,
        cout_moyen=round(cout), paye_moyen=round(paye), esperance=round(paye - cout),
        cout_par_compte=round(cout / taux) if taux else None,
        paye_si_reussie=round(float(np.mean([r["paye"] for r in ok]))) if ok else 0,
        premier_retrait=round(float(np.mean([r["premier"] is not None for r in ok])) * 100, 1) if ok else 0.0,
        raisons=dict(Counter(r["raison"] for r in finies if r["statut"] == "ratee").most_common()),
        limite_technique=sum(map(limite_technique, finies)),
        sautes=round(st["sautes"] / max(st["trades"], 1) * 100, 1),
        plafonnes=round(st["plafonnes"] / max(st["trades"], 1) * 100, 1))


RISQUES = (0.0025, 0.005, 0.0075, 0.01, 0.015, 0.02, 0.03)


def optimise(jours, jours_hasard, f: Firme, risques=RISQUES, modes=("fixe", "cible"), pas=2, horizon=63) -> list[dict]:
    """Toutes les mises essayées, triées par espérance par tentative. Chaque ligne a sa référence pile ou face."""
    lignes = []
    for mode in modes:
        for r in risques:
            t = Taille(risque=r, mode=mode)
            s = simule(jours, f, t, pas, horizon)
            if jours_hasard:                                # moyenne sur les seules histoires avec une issue
                h = [x for x in (simule(jh, f, t, pas * 2, horizon) for jh in jours_hasard) if x["n"]]
                s["hasard_taux"] = round(float(np.mean([x["taux"] for x in h])), 1) if h else None
                s["hasard_esperance"] = round(float(np.mean([x["esperance"] for x in h]))) if h else None
            lignes.append(dict(firme=f.id, mode=mode, risque=r, **s))
    return par_esperance(lignes)


def par_esperance(lignes: list[dict]) -> list[dict]:
    """Lignes triées par espérance décroissante ; une ligne vide (n = 0, sans espérance) vient après toutes les
    autres, jamais classée gagnante ni perdante (lot 7b.3.1)."""
    return sorted(lignes, key=lambda x: (x["n"] == 0, -x.get("esperance", 0)))
