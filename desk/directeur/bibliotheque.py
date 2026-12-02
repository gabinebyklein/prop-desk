"""RD2 — La bibliothèque d'hypothèses : contrôle, doublons, puissance, priorités, index et rapport de qualité.

Fichiers : labo/bibliotheque/sources.toml (références vérifiées) et hypotheses.toml (fiches standard).
Sorties   : labo/bibliotheque/INDEX.md (consultable), RAPPORT.md (qualité et diversité), priorites.json.

Règles appliquées par le code :
- chaque fiche a tous les champs du format standard, des sources qui existent, un DOI bien formé ;
- une candidate doit être compatible Lucid et passer par V2 (champ `v2`) ;
- doublons : même `mecanisme_cle` que une autre fiche, même famille qu'un couple déjà testé ou archivé (RD1) ;
- puissance : effet détectable minimal = σ × √(z² / n), n = observations de construction (marchés liés comptés une
  fois, par prudence), z² pour les variantes prévues (Bonferroni, puissance 80 %), σ de labo/prefiltre.toml ;
- priorité (candidates seulement), barème fixe : +2 si l'effet attendu dépasse l'effet détectable (+1 s'il en est à
  plus de la moitié) ; +1 source à comité de lecture ; +1 réplication ; −1 par source contraire ; +1 tenue d'au moins
  une séance (coûts faibles en R) ; +1 données gratuites ; −1 voisin connu rejeté. Barème fixé AVANT de classer.
"""
from __future__ import annotations

import json
import re
import tomllib

from .. import labo
from .. import stats as T

CHAMPS = ["id", "titre", "famille", "mecanisme_cle", "categorie", "sources", "sources_contraires", "mecanisme",
          "limites_etude", "transposabilite", "marches_candidats", "horizon", "fenetre", "effet_attendu", "effet_attendu_R",
          "justification", "contre_hypothese", "invalidation", "lucid_compatible", "lucid_note", "observations",
          "variantes_prevues", "donnees", "statut", "raison_statut", "v2"]
STATUTS = {"candidate", "rejetee_avant_experience", "testee", "exclue"}
DOI = re.compile(r"^10\.\d{4,9}/\S+$")


def _dossier():
    return labo.dossier() / "bibliotheque"


def charge() -> tuple[dict, list[dict]]:
    with open(_dossier() / "sources.toml", "rb") as f:
        sources = tomllib.load(f)
    with open(_dossier() / "hypotheses.toml", "rb") as f:
        hyps = tomllib.load(f).get("hypothese", [])
    return sources, hyps


def controle(sources: dict, hyps: list[dict]) -> list[str]:
    err = []
    for sid, s in sources.items():
        if not DOI.match(str(s.get("doi", ""))):
            err.append(f"{sid} : DOI absent ou mal formé")
        for k in ("titre", "auteurs", "annee", "revue", "resultat_publie"):
            if not s.get(k):
                err.append(f"{sid} : champ {k} manquant")
    ids = [h.get("id") for h in hyps]
    if len(ids) != len(set(ids)):
        err.append("identifiants d'hypothèses en double")
    for h in hyps:
        manque = [c for c in CHAMPS if c not in h]
        if manque:
            err.append(f"{h.get('id')} : champs manquants {manque}")
            continue
        for s in h["sources"] + h["sources_contraires"]:
            if s not in sources:
                err.append(f"{h['id']} : source inconnue {s}")
        if h["statut"] not in STATUTS:
            err.append(f"{h['id']} : statut inconnu {h['statut']}")
        if h["statut"] == "candidate" and not h["lucid_compatible"]:
            err.append(f"{h['id']} : une candidate doit être compatible avec les règles Lucid")
        if h["statut"] == "candidate" and "V2" not in h["v2"] and "v2" not in h["v2"].lower():
            err.append(f"{h['id']} : une candidate doit passer par V2")
    return err


def puissance(h: dict) -> float | None:
    n = int(h["observations"].get("construction", 0))
    k = max(int(h.get("variantes_prevues", 1)), 1)
    if n <= 0:
        return None
    with open(labo.dossier() / "prefiltre.toml", "rb") as f:
        sigma = tomllib.load(f)["sigma_R"]
    return round(sigma * (T.puissance_trades(1.0, 1.0, k) / n) ** 0.5, 3)


def doublons(hyps: list[dict]) -> dict[str, list[str]]:
    from . import connaissances
    try:
        etat = connaissances.construit()["etat"]
    except Exception:
        etat = {}
    deja = {cle.split(" × ")[0] for cle in etat}
    out = {}
    par_cle = {}
    for h in hyps:
        par_cle.setdefault(h["mecanisme_cle"], []).append(h["id"])
    for h in hyps:
        r = []
        autres = [i for i in par_cle[h["mecanisme_cle"]] if i != h["id"]]
        if autres:
            r.append(f"même mécanisme que {autres}")
        if h["famille"] in deja and h["statut"] == "candidate":
            r.append(f"famille « {h['famille']} » déjà testée ou archivée (RD1)")
        if h.get("voisins_connus"):
            r.append("voisin connu : " + "; ".join(h["voisins_connus"]))
        if r:
            out[h["id"]] = r
    return out


def priorites(sources: dict, hyps: list[dict]) -> list[dict]:
    d = doublons(hyps)
    rang = []
    for h in hyps:
        if h["statut"] != "candidate":
            continue
        det = puissance(h)
        e = float(h["effet_attendu_R"])
        pts, detail = 0, []
        if det is not None and e >= det:
            pts += 2; detail.append("+2 effet attendu ≥ effet détectable")
        elif det is not None and e >= det / 2:
            pts += 1; detail.append("+1 effet attendu ≥ moitié de l'effet détectable")
        if any(sources[s].get("comite") for s in h["sources"]):
            pts += 1; detail.append("+1 source à comité de lecture")
        if len(h["sources"]) >= 2:
            pts += 1; detail.append("+1 plusieurs sources concordantes")
        if h["sources_contraires"]:
            pts -= len(h["sources_contraires"]); detail.append(f"-{len(h['sources_contraires'])} sources contraires")
        if "séance" in h["horizon"] or "jours" in h["horizon"]:
            pts += 1; detail.append("+1 tenue longue (coûts faibles en R)")
        if "gratuit" in h["donnees"]:
            pts += 1; detail.append("+1 données gratuites disponibles")
        if h.get("voisins_connus"):
            pts -= 1; detail.append("-1 voisin connu rejeté")
        rang.append(dict(id=h["id"], titre=h["titre"], score=pts, detail=detail, effet_attendu_R=e,
                         effet_detectable_R=det, doublons=d.get(h["id"], []), etape_suivante=h["v2"]))
    return sorted(rang, key=lambda x: (-x["score"], x["id"]))


def rapport(sources: dict, hyps: list[dict]) -> str:
    from collections import Counter
    cat = Counter(h["categorie"] for h in hyps)
    st = Counter(h["statut"] for h in hyps)
    annees = sorted(int(s["annee"]) for s in sources.values())
    contraires = sum(bool(h["sources_contraires"]) for h in hyps)
    sans_resume = [sid for sid, s in sources.items() if "non récupéré" in s["resultat_publie"]]
    l = ["# Rapport de qualité et de diversité de la bibliothèque", "",
         f"- {len(sources)} sources vérifiées par API (Crossref, OpenAlex, Semantic Scholar), {sum(bool(s.get('comite')) for s in sources.values())} à comité de lecture, de {annees[0]} à {annees[-1]}.",
         f"- Sources dont le résumé n'a pas pu être récupéré (aucun résultat affirmé) : {', '.join(sans_resume) or 'aucune'}.",
         f"- {len(hyps)} hypothèses : " + ", ".join(f"{k} {v}" for k, v in sorted(st.items())) + ".",
         "- Catégories de mécanisme : " + ", ".join(f"{k} {v}" for k, v in sorted(cat.items())) + ".",
         f"- Hypothèses avec au moins une source CONTRAIRE documentée : {contraires}.",
         "- Biais connus : sources choisies à partir de la littérature que Claude connaît (risque de biais vers les",
         "  travaux les plus cités) ; deux DOI proposés de mémoire étaient faux et ont été corrigés par vérification.",
         "- Les effets attendus en R sont des estimations de Claude, pas des résultats publiés."]
    return "\n".join(l) + "\n"


def index(sources: dict, hyps: list[dict], prio: list[dict]) -> str:
    l = ["# Bibliothèque d'hypothèses — index", "", "| Id | Titre | Catégorie | Statut | Sources (contraires) | Lucid | Effet attendu / détectable (R) |",
         "|---|---|---|---|---|---|---|"]
    for h in hyps:
        l.append(f"| {h['id']} | {h['titre']} | {h['categorie']} | {h['statut']} | {', '.join(h['sources'])}"
                 f"{' (' + ', '.join(h['sources_contraires']) + ')' if h['sources_contraires'] else ''} | "
                 f"{'oui' if h['lucid_compatible'] else 'non'} | {h['effet_attendu_R']} / {puissance(h)} |")
    l += ["", "## Candidates, par priorité (barème fixe, voir desk/directeur/bibliotheque.py)", ""]
    for p in prio:
        l.append(f"{p['score']:+d} — **{p['id']} {p['titre']}** : {'; '.join(p['detail'])}"
                 + (f" ⚠ {'; '.join(p['doublons'])}" if p["doublons"] else "") + f" → {p['etape_suivante']}")
    l += ["", "## Sources", ""] + [f"- **{sid}** {s['auteurs']} ({s['annee']}). « {s['titre']} ». {s['revue']}. "
                                   f"https://doi.org/{s['doi']}" for sid, s in sources.items()]
    return "\n".join(l) + "\n"


def ecrit() -> dict:
    sources, hyps = charge()
    err = controle(sources, hyps)
    if err:
        raise ValueError("bibliothèque invalide : " + " ; ".join(err))
    prio = priorites(sources, hyps)
    d = _dossier()
    (d / "INDEX.md").write_text(index(sources, hyps, prio))
    (d / "RAPPORT.md").write_text(rapport(sources, hyps))
    (d / "priorites.json").write_text(json.dumps(prio, ensure_ascii=False, indent=1))
    return dict(sources=len(sources), hypotheses=len(hyps), priorites=prio)


if __name__ == "__main__":
    r = ecrit()
    print(f"{r['sources']} sources, {r['hypotheses']} hypothèses")
    for p in r["priorites"]:
        print(f"  {p['score']:+d} {p['id']} {p['titre']} (attendu {p['effet_attendu_R']} R / détectable {p['effet_detectable_R']} R)")
