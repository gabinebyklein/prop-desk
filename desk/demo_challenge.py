"""Démonstration du simulateur de challenges sur des trajectoires INVENTÉES (lot 9.6-A).

    python -m desk.demo_challenge                                  # rapport complet, compte 50K
    python -m desk.demo_challenge --compte 25k --prix 76 97        # autre taille, autres prix supposés

Écrit RAPPORT.md, resultats.json et trajectoires.svg dans --sortie. Mêmes options et même graine : mêmes fichiers,
octet pour octet. Aucun prix de marché, aucun accès au laboratoire.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from . import challenge as C
from . import cycle as Y
from . import trajectoires as T
from .regles import Firme, firmes
from .taille import Taille

RISQUES = (0.0025, 0.005, 0.01, 0.02)
COMPTES = ("25k", "50k", "100k", "150k")
ESSAIS = (1, 2, 3, 5, 10)
PRIX = (125.0, 175.0)               # SUPPOSÉS : aucun prix officiel n'a pu être lu
HORIZONS = (63, 126, 252)


def _surprise(s: T.Scenario, saut_p: float, saut_R: float) -> T.Scenario:
    """Mêmes chances de gagner chaque trade, mais une part des pertes dépasse le stop : le net baisse d'autant."""
    return dataclasses.replace(s, net=s.net - (1 - s.p_gagnant(s.net)) * saut_p * saut_R, saut_p=saut_p, saut_R=saut_R)


def scenarios() -> list[T.Scenario]:
    """Hypothèses fixées d'avance. « Sharpe » : annuel, net de frais, avant les règles de la firme."""
    return [
        T.Scenario("Stratégie perdante", -0.15),
        T.Scenario("Aucun edge, frais payés", -0.05),
        T.Scenario("Edge brut juste égal aux frais", 0.0),
        T.pour_sharpe("Edge faible (Sharpe 0,5)", 0.5),
        T.pour_sharpe("Edge modéré (Sharpe 1)", 1.0),
        T.pour_sharpe("Edge fort (Sharpe 2)", 2.0),
        T.pour_sharpe("Sharpe 1 qui disparaît après 20 séances", 1.0, rupture=20, net_apres=-0.05),
        T.pour_sharpe("Sharpe 1, longues séries de pertes", 1.0, ecart_regime=0.3, persistance=0.95),
        _surprise(T.pour_sharpe("Sharpe 1 prévu, stops dépassés non prévus", 1.0), saut_p=0.05, saut_R=2.0),
        T.pour_sharpe("Sharpe 1, petits gains fréquents (cible 0,5 R)", 1.0, cible=0.5),
        T.pour_sharpe("Sharpe 1, gros gains rares (cible 5 R)", 1.0, cible=5.0),
        T.pour_sharpe("Sharpe 1, trois trades par jour", 1.0, trades_jour=3),
    ]


SANS, MODERE = "Aucun edge, frais payés", "Edge modéré (Sharpe 1)"


def _case(a) -> list[dict]:
    """Une case du rapport : ses tentatives. Sa graine vient de son contenu, donc l'ordre de calcul ne change rien."""
    nom, compte, risque, rupture, horizon, n, graine = a
    s = next(x for x in scenarios() if x.nom == nom)
    f = firmes(inclure_incompletes=True)[f"lucidflex-{compte}"]
    return [{k: v for k, v in r.items() if k != "stats"}
            for r in T.tentatives(s, f, Taille(risque=risque), n, rupture, horizon, graine)]


def calcule(compte="50k", risque=0.005, prix=PRIX, n=10000, graine=960, processus=4) -> dict:
    f = firmes(inclure_incompletes=True)[f"lucidflex-{compte}"]
    S = {s.nom: s for s in scenarios()}
    cle = lambda nom, c=compte, r=risque, rupture="seance", h=HORIZONS[0]: (nom, c, r, rupture, h, n, graine)
    couverts, trois = "Edge brut juste égal aux frais", "Sharpe 1, trois trades par jour"
    plan = dict(
        grille={nom: {str(r): cle(nom, r=r) for r in RISQUES} for nom in S},
        vie={nom: {str(h): cle(nom, h=h) for h in HORIZONS} for nom in (SANS, couverts, MODERE)},
        comptes={c: {nom: cle(nom, c=c) for nom in (SANS, MODERE)} for c in COMPTES},
        rupture={q: {nom: cle(nom, rupture=q) for nom in (SANS, MODERE, trois)} for q in ("seance", "cloture")})
    cases = list(dict.fromkeys(k for bloc in plan.values() for g in bloc.values() for k in g.values()))
    if processus > 1:
        with ProcessPoolExecutor(processus) as ex:
            res = dict(zip(cases, ex.map(_case, cases)))
    else:
        res = {k: _case(k) for k in cases}
    bilans = {k: T.bilan(v) for k, v in res.items()}
    eco = {nom: {str(p): [T.economie(res[cle(nom)], p, e, graine=graine) for e in ESSAIS] for p in prix}
           for nom in (SANS, couverts, "Edge faible (Sharpe 0,5)", MODERE, "Edge fort (Sharpe 2)",
                       "Sharpe 1 qui disparaît après 20 séances")}
    return dict(
        options=dict(compte=compte, risque=risque, prix=list(prix), n=n, graine=graine),
        regles=dict(objectif=f.cibles[0], perte_max=f.evaluation.perte_max, consistance=f.consistance,
                    inconnus=list(f.inconnus), verifie_le=f.verifie_le),
        scenarios={nom: dict(net_R=s.net, sharpe=s.sharpe(), gagnants=s.p_gagnant(s.net), cible_R=s.cible, frais_R=s.cout)
                   for nom, s in S.items()},
        economie=eco, **{b: {x: {y: bilans[k] for y, k in g.items()} for x, g in v.items()} for b, v in plan.items()})


def traces(f: Firme, s: T.Scenario, t: Taille, n: int, graine: int) -> list[tuple[str, list]]:
    """Soldes de clôture de `n` évaluations, pour le graphique."""
    g, rng, out = Y.scenario(f, "seance"), np.random.default_rng(T.graine_de(graine, s, "traces")), []
    for _ in range(n):
        tr: list = []
        r = C.tentative(T.chemin(s, C.MAX_SEANCES + 64, rng), 0, g, t, 63, trace=tr)
        out.append((r["statut"], [0.0] + [x - f.evaluation.taille for x, _, _ in tr]))
    return out


def svg(f: Firme, t: Taille, graine: int, n=40, jours=80) -> str:
    """Deux panneaux, même échelle : évaluations simulées sans edge et avec un Sharpe de 1."""
    S = {s.nom: s for s in scenarios()}
    cible, perte = f.cibles[0], f.evaluation.perte_max
    L, H, W, X0, Y0, GAP = 960, 430, 400, 70, 92, 50
    haut, bas = cible * 1.35, -perte * 1.15
    y = lambda v: Y0 + 270 * (haut - min(max(v, bas), haut)) / (haut - bas)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {L} {H}" font-family="system-ui, sans-serif" font-size="13">',
         f'<rect width="{L}" height="{H}" fill="#ffffff"/>',
         f'<text x="{X0}" y="28" font-size="17" font-weight="600" fill="#191919">{n} évaluations simulées sur {f.plan} '
         'par panneau (données inventées)</text>',
         f'<line x1="{X0}" x2="{X0 + 22}" y1="50" y2="50" stroke="#257de0" stroke-width="2"/>'
         f'<text x="{X0 + 28}" y="54" fill="#666666">réussie</text>'
         f'<line x1="{X0 + 100}" x2="{X0 + 122}" y1="50" y2="50" stroke="#b5b3ab" stroke-width="2"/>'
         f'<text x="{X0 + 128}" y="54" fill="#666666">ratée ou inachevée</text>']
    for i, nom in enumerate((SANS, MODERE)):
        x0 = X0 + i * (W + GAP)
        x = lambda j: x0 + W * j / jours
        tr = traces(f, S[nom], t, n, graine)
        ok = sum(s == "reussie" for s, _ in tr)
        o.append(f'<text x="{x0}" y="{Y0 - 12}" font-weight="600" fill="#191919">{nom} : {ok} réussies sur {n}</text>')
        for v, lab in ((cible, f"objectif +{cible:,} $"), (0, ""), (-perte, f"perte maximale au départ -{perte:,} $")):
            tiret = ' stroke-dasharray="4 4"' if v else ""
            o.append(f'<line x1="{x0}" x2="{x0 + W}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#898781"{tiret}/>')
            if lab:
                pos = y(v * 1.22) if v > 0 else y(v) + 16
                o.append(f'<text x="{x0 + W}" y="{pos:.1f}" text-anchor="end" fill="#666666">{lab.replace(",", " ")}</text>')
            if not i:
                o.append(f'<text x="{x0 - 8}" y="{y(v) + 4:.1f}" text-anchor="end" fill="#666666">{v:+,} $</text>'.replace(",", " ").replace("+0 $", "0 $"))
        for statut, v in sorted(tr, key=lambda a: a[0] == "reussie"):
            pts = " ".join(f"{x(j):.1f},{y(b):.1f}" for j, b in enumerate(v[:jours + 1]))
            c, op = ("#257de0", .8) if statut == "reussie" else ("#b5b3ab", .75)
            o.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="1.5" stroke-opacity="{op}" stroke-linejoin="round"/>')
        for j in range(0, jours + 1, 20):
            o.append(f'<text x="{x(j):.1f}" y="{Y0 + 290}" text-anchor="middle" fill="#666666">{j}</text>')
        o.append(f'<text x="{x0 + W / 2}" y="{Y0 + 312}" text-anchor="middle" fill="#666666">séances depuis l\'achat</text>')
    return "\n".join(o + ["</svg>"]) + "\n"


def _pc(v, d=0):
    return f"{100 * v:.{d}f} %".replace(".", ",")


def _usd(v):
    return "aucune" if v is None else f"{v:,.0f} $".replace(",", " ").replace("-", "−")


def rapport(d: dict) -> str:
    o, r = d["options"], d["regles"]
    base = str(o["risque"])
    rg = lambda x: _pc(float(x), 2 if float(x) < .005 else 1)
    L = [f"# Démonstration : challenge LucidFlex {o['compte'].upper()} simulé", "",
         "**Toutes les données sont inventées.** Ces chiffres disent ce que donnent des hypothèses. Ils ne disent pas si "
         "une stratégie marche, ni quelle est la chance réelle de réussir.", "",
         f"Objectif {_usd(r['objectif'])}, perte maximale {_usd(r['perte_max'])} suivie en fin de séance, meilleur jour "
         f"≤ {_pc(r['consistance'])} du gain. Risque de base : {rg(base)} du compte par trade. {o['n']} tentatives par case, "
         f"graine {o['graine']}.", "", "![Trajectoires](trajectoires.svg)", "",
         "## 1. Chance de réussir l'évaluation, selon le risque par trade", "",
         "| Hypothèse | Net par trade | " + " | ".join(rg(x) for x in RISQUES) + " |", "|---|---|" + "---|" * len(RISQUES)]
    for nom, c in d["grille"].items():
        L.append(f"| {nom} | {d['scenarios'][nom]['net_R']:+.3f} R | ".replace(".", ",") + " | ".join(_pc(c[str(x)]["reussite"]) for x in RISQUES) + " |")
    pire = max((c[1] - c[0]) / 2 for g in d["grille"].values() for b in g.values() for c in [b["reussite_ic"]])
    L += ["", "Erreur de simulation : ± " + f"{100 * pire:.1f}".replace(".", ",") + " point au plus (95 %). "
          "Elle ne couvre pas l'erreur des hypothèses, bien plus grande.", "",
          f"## 2. Détail au risque de {rg(base)}", "",
          "| Hypothèse | Réussit | Échoue | dont plancher touché | Inachevée | Au moins un retrait | Séances si réussite | Séances si échec | Pire baisse médiane |",
          "|---|---|---|---|---|---|---|---|---|"]
    j = lambda v: "–" if v is None else f"{v:.0f}"
    for nom, c in d["grille"].items():
        b = c[base]
        L.append(f"| {nom} | {_pc(b['reussite'])} | {_pc(b['echec'])} | {_pc(b['raisons'].get('perte maximale', 0))} | {_pc(b['inachevee'])} | {_pc(b['retrait'])} | "
                 f"{j(b['seances_reussite'])} | {j(b['seances_echec'])} | {_usd(b['repli_median'])} |")
    L += ["", f"Compte financé suivi {HORIZONS[0]} séances. Inachevée : ni réussie ni ratée après {C.MAX_SEANCES} séances. "
          "Les autres échecs sont des arrêts volontaires : il ne reste plus assez de marge pour trader.", "",
          "## 3. Taille du compte et règle inconnue", "", "| Compte | Sans edge : réussit | Retrait | Sharpe 1 : réussit | Retrait |", "|---|---|---|---|---|"]
    for c, v in d["comptes"].items():
        L.append(f"| {c.upper()} | {_pc(v[SANS]['reussite'])} | {_pc(v[SANS]['retrait'])} | {_pc(v[MODERE]['reussite'])} | {_pc(v[MODERE]['retrait'])} |")
    L += ["", "Lucid n'écrit pas si la perte maximale se déclenche en séance ou à la clôture. Les deux cas, sur les mêmes histoires :", "",
          "| Hypothèse | En séance | À la clôture |", "|---|---|---|"]
    for nom in d["rupture"]["seance"]:
        L.append(f"| {nom} | {_pc(d['rupture']['seance'][nom]['reussite'], 1)} | {_pc(d['rupture']['cloture'][nom]['reussite'], 1)} |")
    L += ["", "Aucun effet ici, par construction : la politique de taille ne risque jamais plus de 80 % de la marge restante."]
    L += ["", "## 4. Argent reçu par évaluation achetée", "", "| Hypothèse | " + " | ".join(f"compte financé suivi {h} séances" for h in HORIZONS) + " |",
          "|---|" + "---|" * len(HORIZONS)]
    for nom, v in d["vie"].items():
        L.append(f"| {nom} | " + " | ".join(f"{_usd(v[str(h)]['paye_moyen'])} (± {1.96 * v[str(h)]['paye_erreur']:.0f})" for h in HORIZONS) + " |")
    L += ["", f"Selon le risque par trade, compte financé suivi {HORIZONS[0]} séances :", "",
          "| Hypothèse | " + " | ".join(rg(x) for x in RISQUES) + " |", "|---|" + "---|" * len(RISQUES)]
    for nom in list(d["grille"])[:6]:
        L.append(f"| {nom} | " + " | ".join(f"{_usd(d['grille'][nom][str(x)]['paye_moyen'])} (± {1.96 * d['grille'][nom][str(x)]['paye_erreur']:.0f})" for x in RISQUES) + " |")
    L += ["", "C'est aussi le prix d'équilibre : au-dessus, l'achat perd de l'argent en moyenne. Avant impôts et frais de retrait.", "",
          "## 5. Tentatives répétées, arrêt à la première réussite", "",
          "Prix **supposés** : aucun prix officiel n'a pu être lu. Compte financé suivi 63 séances. Tentatives indépendantes "
          "à hypothèse fixée : une vraie personne ignore sa ligne, et ses échecs doivent la faire douter."]
    for p in d["options"]["prix"]:
        L += ["", f"### Évaluation à {_usd(p)}", "", "| Hypothèse | Essais au plus | Au moins une réussite | Au moins un retrait | Dépense moyenne | "
              "Coût par réussite | Résultat moyen | Résultat médian | Finit en gain |", "|---|---|---|---|---|---|---|---|---|"]
        for nom, v in d["economie"].items():
            for e in (x for x in v[str(p)] if x["essais"] in (1, 3, 10)):
                L.append(f"| {nom} | {e['essais']} | {_pc(e['au_moins_une_reussite'])} | {_pc(e['au_moins_un_retrait'])} | {_usd(e['depense_moyenne'])} | "
                         f"{_usd(e['cout_par_reussite'])} | {_usd(e['net_moyen'])} | {_usd(e['net_median'])} | {_pc(e['finit_en_gain'])} |")
    a, b = d["grille"][SANS][base]["reussite"], d["grille"][MODERE][base]["reussite"]
    L += ["", "## 6. Chance ou edge ?", "",
          f"Une réussite arrive dans {_pc(a)} des cas sans edge et {_pc(b)} avec un Sharpe de 1. Elle change donc peu ce que l'on sait :", "",
          "| Part de vraies stratégies au départ (hypothèse) | Après une réussite |", "|---|---|"]
    for pi in (.01, .05, .10, .20):
        L.append(f"| {_pc(pi)} | {_pc(T.apres_reussite(pi, b, a))} |")
    L += ["", "## Règles encore inconnues", ""] + [f"- {x}" for x in r["inconnus"]] + [""]
    return "\n".join(L)


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--compte", choices=COMPTES, default="50k")
    a.add_argument("--risque", type=float, choices=RISQUES, default=0.005)
    a.add_argument("--prix", type=float, nargs="+", default=list(PRIX))
    a.add_argument("--n", type=int, default=10000)
    a.add_argument("--graine", type=int, default=960)
    a.add_argument("--processus", type=int, default=4, help="sans effet sur les résultats")
    a.add_argument("--sortie", type=Path, default=Path("demo/challenge"))
    o = a.parse_args(argv)
    d = calcule(o.compte, o.risque, tuple(o.prix), o.n, o.graine, o.processus)
    o.sortie.mkdir(parents=True, exist_ok=True)
    f = firmes(inclure_incompletes=True)[f"lucidflex-{o.compte}"]
    (o.sortie / "resultats.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (o.sortie / "trajectoires.svg").write_text(svg(f, Taille(risque=o.risque), o.graine), encoding="utf-8")
    (o.sortie / "RAPPORT.md").write_text(rapport(d), encoding="utf-8")
    print(f"Écrit dans {o.sortie} : RAPPORT.md, resultats.json, trajectoires.svg")


if __name__ == "__main__":
    main()
