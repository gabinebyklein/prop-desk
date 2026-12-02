"""Le moteur d'expérience générique : le cœur du laboratoire.

Une expérience = un pré-enregistrement (labo/prereg/<id>.toml) qui nomme une famille du catalogue
(desk/familles), une grille d'au plus 9 variantes, des marchés, des coûts. Le moteur :
  1. fige le pré-enregistrement (s'il ne l'est pas) et vérifie qu'il n'a pas bougé ;
  2. lit les données UNIQUEMENT par la garde du laboratoire (labo.acces) ;
  3. fait tourner la famille sur chaque marché et chaque variante ;
  4. juge à trois niveaux, séparément :
       niveau 1 « phénomène »  : l'effet existe-t-il AVANT frais ? (Romano-Wolf sur les variantes, porte phenomene)
       niveau 2 « stratégie »  : est-ce rentable APRÈS frais et glissement ? (porte E2 du plan)
       niveau 3 « prop firm »  : seulement si le niveau 2 passe (desk/cycle.py, règles Lucid)
  5. inscrit tout au registre (chaque variante compte comme un essai) et écrit un rapport lisible.
L'étape « exploration » (2010-2014 dans le plan) est descriptive : elle n'entre dans aucun verdict.

  python -m desk.moteur <ID>
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from . import donnees as D
from . import familles as FAM
from . import couts as K
from . import labo, marches as M, portes, simulation as S, stats as T

RACINE = Path(__file__).resolve().parent.parent
MAX_VARIANTES = 9          # plus = plus de chances de « trouver » par hasard ; fixé le 2 déc 2026 (DECISIONS.md)


def _donnees(id_, code, d0, d1, source):
    if source == "futures":
        from . import futures as F
        s, roll, f = F.pour_experience(id_, code, d0, d1, ouverture=D.OUVERTURE)
        return M.tranche(s, d0, d1), dict(empreinte=f["e0"]["empreinte"], ouverture=f["ouverture"]["t"], seances=len(s))
    if code == "NQ" and source == "proxies":
        o = labo.acces(id_, "NQ", d0, d1)
        s = M.tranche(D.charge(), d0, d1)
        return s, dict(ouverture=o["t"], seances=len(s),
                       empreinte=labo.sha_donnees(sorted(Path(M.SOURCES["NQ"][0]).glob("*.csv")))["global_"])
    s, f = M.pour_experience(id_, code, d0, d1)
    return s, dict(ouverture=f["ouverture"]["t"], seances=len(s), empreinte=f["e0"]["empreinte"])


def variantes(grille: dict) -> list[dict]:
    cles = sorted(grille)
    return [dict(zip(cles, v)) for v in itertools.product(*(grille[c] for c in cles))]


def nom_variante(p: dict) -> str:
    return " ".join(f"{k}={v}" for k, v in sorted(p.items()))


def _dans(dates, periode):
    a, b = (pd.Timestamp(x) for x in periode)
    return (dates >= a) & (dates <= b)


def juge(tr: pd.DataFrame, noms: list[str], dec: dict, contrats: dict | None = None) -> dict:
    """Les trois niveaux sur la période de construction. `tr` a : date, marche, variante, brut_R, cout_R, risque.
    Entre le niveau 1 et le niveau 2 : le filtre de viabilité économique (desk/couts.py) ; si AUCUNE variante ne peut
    supporter le coût physique minimal, le niveau 2 est rejeté sans calculer ses statistiques coûteuses."""
    tr = tr.assign(R=tr.brut_R - tr.cout_R, R15=tr.brut_R - 1.5 * tr.cout_R, R2=tr.brut_R - 2 * tr.cout_R)
    mat = lambda col: tr.pivot_table(index="date", columns="variante", values=col, aggfunc="mean").reindex(columns=noms).fillna(0.0)
    Xb = mat("brut_R")
    p_brut = T.romano_wolf(Xb.to_numpy(), B=dec.get("bootstrap", 5000))
    seuils = labo.plan()["portes"]["E2"]
    viab = K.viabilite(tr, contrats or {m: m for m in tr.marche.unique()}, seuil=seuils["esperance_min_R"],
                       mult=seuils["cout_stress"]) if contrats is not False else {}
    nv = portes.viabilite(dict(variantes={v: viab.get(v, {}).get("verdict", "inconnu") for v in noms}))
    if not nv["passe"]:
        par = {}
        for i, v in enumerate(noms):
            g = tr[tr.variante == v]
            par[v] = dict(brut=S.resume(g, "brut_R"), p_rw_brut=round(float(p_brut[i]), 4), viabilite=viab.get(v),
                          net_moyen=round(float(g.R.mean()), 4) if len(g) else None,
                          brut_par_marche={m: round(float(x.brut_R.mean()), 4) for m, x in g.groupby("marche")})
        m1 = min(noms, key=lambda v: (par[v]["p_rw_brut"], -par[v]["brut"]["esperance_date"]))
        n1 = portes.phenomene(dict(p_rw=par[m1]["p_rw_brut"], esperance_brut_R=par[m1]["brut"]["esperance_date"]))
        return dict(par_variante=par, pbo=None, viabilite=nv, niveau1=dict(variante=m1, **n1),
                    niveau2=dict(variante=m1, **{**nv, "porte": "viabilite"}), rejet_precoce=True)
    Xn = mat("R")
    p_net = T.romano_wolf(Xn.to_numpy(), B=dec.get("bootstrap", 5000))
    pbo = T.pbo_cscv(Xn.to_numpy(), S=10)["pbo"] if len(noms) > 1 else None
    par = {}
    for i, v in enumerate(noms):
        g = tr[tr.variante == v]
        par[v] = dict(brut=S.resume(g, "brut_R"), net=S.resume(g, "R"), net_couts_x1_5=S.resume(g, "R15")["esperance_date"],
                      net_couts_x2=S.resume(g, "R2")["esperance_date"], p_rw_brut=round(float(p_brut[i]), 4),
                      p_rw_net=round(float(p_net[i]), 4),
                      net_par_marche={m: S.resume(x, "R")["esperance_date"] for m, x in g.groupby("marche")},
                      viabilite=viab.get(v),
                      brut_par_marche={m: round(float(x.brut_R.mean()), 4) for m, x in g.groupby("marche")},
                      marches_effectifs=T.marches_effectifs(g.assign(R=g.brut_R)) if g.marche.nunique() > 1 else None)
    m1 = min(noms, key=lambda v: (par[v]["p_rw_brut"], -par[v]["brut"]["esperance_date"]))
    m2 = min(noms, key=lambda v: (par[v]["p_rw_net"], -par[v]["net"]["esperance_date"]))
    n1 = portes.phenomene(dict(p_rw=par[m1]["p_rw_brut"], esperance_brut_R=par[m1]["brut"]["esperance_date"]))
    n2 = portes.e2(dict(p_rw=par[m2]["p_rw_net"], esperance_R_stress=par[m2]["net_couts_x1_5"], pbo=pbo,
                        part_annees_positives=par[m2]["net"]["part_annees_positives"]))
    return dict(par_variante=par, pbo=pbo, viabilite=nv, niveau1=dict(variante=m1, **n1), niveau2=dict(variante=m2, **n2),
                rejet_precoce=False)


def lance(id_: str) -> dict:
    if not any(e["id"] == id_ for e in labo.entrees("prereg")):
        labo.fige(id_)
    labo.verifie_prereg(id_)
    pr = labo.lit_prereg(id_)
    ex, couts = pr["experience"], pr["couts"]
    fam = FAM.CATALOGUE[ex["famille"]]
    FAM.verifie_grille(fam, pr["grille"])
    vs = variantes(pr["grille"])
    if len(vs) > MAX_VARIANTES:
        raise labo.AccesRefuse(f"{len(vs)} variantes > {MAX_VARIANTES} : réduire la grille")
    if ex.get("etape", "construction") != "construction":
        raise labo.AccesRefuse("le moteur ne gère pour l'instant que l'étape construction (validation : étape manuelle encadrée)")
    fin_construction = pd.Timestamp(labo.plan()["periodes"]["construction"][1])
    for code, m in pr["marches"].items():
        if pd.Timestamp(m["periode"][1]) > fin_construction:
            raise labo.AccesRefuse(f"{code} : période jusqu'au {m['periode'][1]}, au-delà de la construction "
                                   f"({fin_construction.date()}) : le moteur n'ouvre jamais la validation ni le test final")
    noms = [nom_variante(p) for p in vs]
    lignes, fiches = [], {}
    for code, m in pr["marches"].items():
        s, fiches[code] = _donnees(id_, code, *m["periode"], ex.get("source_donnees", "proxies"))
        tick = couts["ticks"][code]
        for p, nom in zip(vs, noms):
            for t in fam.trades(s, p):
                brut = t["sens"] * (t["sortie"] - t["entree"]) / t["risque"]
                lignes.append(dict(date=t["date"], marche=code, variante=nom, issue=t["issue"], brut_R=brut,
                                   cout_R=couts["base_ticks"] * tick / t["risque"], risque=t["risque"]))
    tr = pd.DataFrame(lignes)
    P = labo.plan()["periodes"]
    decision = ex.get("marches_decision", list(pr["marches"]))
    contrats = couts.get("contrats", {m: m for m in pr["marches"]})          # contrat étudié par marché (mini par défaut)
    expl = tr[_dans(tr.date, P["exploration"])]
    cons = tr[_dans(tr.date, P["construction"])]
    res = dict(famille=fam.NOM, variantes=noms, marches_decision=decision,
               exploration={v: S.resume(g.assign(R0=g.brut_R), "R0", B=2000) for v, g in expl.groupby("variante")},
               construction=juge(cons[cons.marche.isin(decision)], noms, pr.get("decision_parametres", {}), contrats),
               controles={c: juge(cons[cons.marche == c], noms, {"bootstrap": 2000}, contrats)["par_variante"]
                          for c in pr["marches"] if c not in decision})
    n2 = res["construction"]["niveau2"]
    res["niveau3"] = ("non évalué : la stratégie n'a pas passé le niveau 2" if not n2["passe"]
                      else "à évaluer : desk/cycle.py (règles Lucid)")
    verdict = {k: n2[k] for k in ("source", "porte", "passe", "verdict", "raisons", "mesures")}
    labo.enregistre_experience(id_, donnees=fiches,
                               parametres=dict(famille=fam.NOM, n_variantes=len(noms), variantes=noms,
                                               etape="construction", marches_decision=decision,
                                               empreinte_proposition=ex.get("empreinte_proposition")),
                               resultats=res, verdict=verdict)
    sortie = labo.dossier() / "resultats"
    sortie.mkdir(parents=True, exist_ok=True)
    (sortie / f"{id_}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str))
    (sortie / f"{id_}.md").write_text(rapport(id_, pr, res))
    try:                                                   # RD1 : la base de connaissances suit chaque expérience
        from .directeur import connaissances
        connaissances.ecrit()
    except Exception as e:                                 # elle ne doit jamais faire échouer une expérience inscrite
        (sortie / f"{id_}.connaissances-erreur.txt").write_text(repr(e))
    return res


def rapport(id_, pr, res) -> str:
    c = res["construction"]
    n1, n2 = c["niveau1"], c["niveau2"]
    b1, b2 = c["par_variante"][n1["variante"]], c["par_variante"][n2["variante"]]
    l = [f"# {id_} — {pr.get('titre', '')}", "",
         f"Famille : {res['famille']} · {len(res['variantes'])} variantes · décision sur : {', '.join(res['marches_decision'])}", "",
         "## Les trois niveaux (construction)", "",
         f"1. **Phénomène (avant frais)** : {n1['verdict']}. Meilleure variante « {n1['variante']} » : "
         f"{b1['brut']['esperance_date']:+.3f} R, IC 95 % {b1['brut']['ic95']}, p Romano-Wolf {b1['p_rw_brut']}.",
         (f"2. **Stratégie (après frais)** : {n2['verdict']}. Meilleure variante « {n2['variante']} » : "
          f"{b2['net']['esperance_date']:+.3f} R net ; frais × 1,5 : {b2['net_couts_x1_5']:+.3f} R ; "
          f"p Romano-Wolf {b2['p_rw_net']} ; PBO {c['pbo']}." if "net" in b2 else
          f"2. **Stratégie (après frais)** : {n2['verdict']} (filtre de viabilité, avant toute statistique du niveau 2).")
         + (f" Raisons : {'; '.join(n2['raisons'])}." if n2["raisons"] else ""),
         f"3. **Prop firm** : {res['niveau3']}.", "",
         f"Filtre de viabilité (coût physique minimal = 1 tick d'écart + commissions Lucid) : **{c['viabilite']['verdict']}**"
         + (" — rejet précoce, statistiques du niveau 2 non calculées." if c.get("rejet_precoce") else "."), "",
         "| Variante | Avant frais (R) | Coût minimal (R) | Net au minimum (R) | Marge à la porte E2 (R) | Verdict | Par marché : équilibre / porte (ticks du contrat) |",
         "|---|---|---|---|---|---|---|"] + [
         f"| {v} | {x['viabilite'].get('brut_R', '—')} | {x['viabilite'].get('cout_plancher_R', '—')} | {x['viabilite'].get('net_plancher_R', '—')} | "
         f"{x['viabilite'].get('marge_porte_R', '—')} | {x['viabilite']['verdict']} | "
         + "; ".join(f"{m} ({d['contrat']}, plancher {d['plancher_ticks']}) : {d['equilibre_ticks']} / {d['porte_ticks']}"
                     for m, d in x['viabilite'].get('par_marche', {}).items()) + " |"
         for v, x in c["par_variante"].items() if x.get("viabilite")] + ["", "## Par variante (construction)", "",
         "| Variante | Avant frais | Net | Frais × 1,5 | p RW avant frais | p RW net |", "|---|---|---|---|---|---|"]
    for v, x in c["par_variante"].items():
        if "net" in x:
            l.append(f"| {v} | {x['brut']['esperance_date']:+.3f} | {x['net']['esperance_date']:+.3f} | {x['net_couts_x1_5']:+.3f} | {x['p_rw_brut']} | {x['p_rw_net']} |")
        else:
            l.append(f"| {v} | {x['brut']['esperance_date']:+.3f} | {x['net_moyen']:+.3f} (moyenne simple) | — | {x['p_rw_brut']} | non calculé |")
    return "\n".join(l) + "\n"


if __name__ == "__main__":
    r = lance(sys.argv[1])
    c = r["construction"]
    print("niveau 1 (phénomène) :", c["niveau1"]["verdict"], "|", c["niveau1"]["variante"])
    print("niveau 2 (stratégie) :", c["niveau2"]["verdict"], "|", "; ".join(c["niveau2"]["raisons"]) or "conditions tenues")
    print("niveau 3 (prop) :", r["niveau3"])
