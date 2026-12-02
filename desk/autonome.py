"""La séance autonome encadrée (chaque dimanche) : l'IA propose UNE expérience, le laboratoire fait le reste.

Garde-fous (vision directrice, CLAUDE.md) :
- une seule expérience autonome par semaine (les essais se comptent et coûtent en tests multiples) ;
- l'IA choisit seulement une famille DU CATALOGUE, une grille DANS SES BORNES (≤ 9 variantes) et des marchés
  gratuits disponibles ; tout le reste (périodes, coûts, seuils) est imposé par le code ;
- jamais la validation ni le test final : étape « construction » seulement (2010-2019, exploration incluse) ;
- une proposition déjà testée (même famille, même grille, mêmes marchés) est refusée ;
- toutes les contaminations connues sont déclarées automatiquement ET écrites dans le rapport ;
- le verdict vient du moteur (desk/moteur.py) et des portes ; l'IA ne le voit qu'après.

  python -m desk.autonome            # séance de la semaine (rien si une a déjà eu lieu depuis 6 jours)
  python -m desk.autonome --force    # pour un essai manuel
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys

from . import familles as FAM
from . import ia, labo, moteur

MARCHES = {"NQ": ("2010-11-15", "2019-12-31"), "ES": ("2010-11-15", "2019-12-31"),
           "GC": ("2010-01-01", "2019-12-31"), "6E": ("2010-01-01", "2019-12-31")}
TICKS = {"NQ": 0.25, "ES": 0.25, "GC": 0.10, "6E": 0.00005}

SCHEMA = {"type": "object", "additionalProperties": False,
          "required": ["famille", "titre", "hypothese", "mecanisme", "grille", "marches", "marches_decision",
                       "justification", "derive_de", "nouveaute"],
          "properties": {"famille": {"type": "string"}, "titre": {"type": "string"},
                         "justification": {"type": "string"}, "nouveaute": {"type": "string"},
                         "derive_de": {"type": "array", "items": {"type": "string"}},
                         "hypothese": {"type": "string"}, "mecanisme": {"type": "string"},
                         "grille": {"type": "object"}, "marches": {"type": "array", "items": {"type": "string"}},
                         "marches_decision": {"type": "array", "items": {"type": "string"}}}}


def consigne() -> str:
    cat = {n: dict(description=getattr(f, 'DESCRIPTION', ''), bornes=f.BORNES) for n, f in FAM.CATALOGUE.items()}
    deja = [dict(id=e["id"], famille=e.get("parametres", {}).get("famille"), variantes=e.get("parametres", {}).get("variantes"),
                 verdict=e.get("verdict", {}).get("verdict")) for e in labo.entrees("experience")]
    return (
        "Tu es le chercheur du laboratoire Prop Desk. Propose UNE expérience, la plus informative possible, "
        "sous forme JSON. Règles strictes : famille choisie dans le catalogue ; grille = {paramètre: [valeurs]} "
        "avec des valeurs prises dans les bornes, au plus 9 combinaisons ; marchés parmi " + ", ".join(MARCHES)
        + " ; marches_decision = les marchés où le mécanisme s'applique (les autres servent de contrôles) ; "
        "ne répète pas une expérience déjà faite ; écris l'hypothèse et le mécanisme économique AVANT de connaître "
        "le résultat ; n'essaie pas de « sauver » une famille rejetée avec une variante voisine. "
        "Justifie ton choix (justification), cite les identifiants d'expériences dont il découle (derive_de) et explique "
        "pourquoi il est nouveau (nouveaute). Pars des questions ouvertes de la base de connaissances. "
        "La construction (2015-2019) est jugée par un code indépendant, avec frais réalistes et correction des tests multiples.\n\n"
        f"Catalogue : {json.dumps(cat, ensure_ascii=False)}\n\nDéjà fait : {json.dumps(deja, ensure_ascii=False)}\n\n"
        f"Questions ouvertes : {json.dumps(_questions(), ensure_ascii=False)}")


def _questions():
    try:
        from .directeur import connaissances
        return connaissances.construit()["questions_ouvertes"]
    except Exception:
        return []


def empreinte(p: dict) -> str:
    cle = dict(famille=p["famille"], grille={k: sorted(map(str, v)) for k, v in p["grille"].items()},
               marches=sorted(p["marches"]))
    return hashlib.sha256(json.dumps(cle, sort_keys=True).encode()).hexdigest()[:16]


def valide(p: dict) -> list[str]:
    err = []
    fam = FAM.CATALOGUE.get(p.get("famille"))
    if fam is None:
        return [f"famille hors catalogue : {p.get('famille')}"]
    try:
        FAM.verifie_grille(fam, p["grille"])
    except ValueError as e:
        err.append(str(e))
    n = 1
    for v in p["grille"].values():
        n *= len(v)
    if n > moteur.MAX_VARIANTES:
        err.append(f"{n} variantes > {moteur.MAX_VARIANTES}")
    if not p["marches"] or set(p["marches"]) - set(MARCHES):
        err.append(f"marchés non permis : {sorted(set(p['marches']) - set(MARCHES))}")
    if not p["marches_decision"] or set(p["marches_decision"]) - set(p["marches"]):
        err.append("marches_decision doit être un sous-ensemble non vide des marchés")
    if any(e.get("parametres", {}).get("empreinte_proposition") == empreinte(p) for e in labo.entrees("experience")):
        err.append("expérience déjà faite (même famille, même grille, mêmes marchés)")
    import tomllib
    arch = labo.dossier() / "archives.toml"
    if arch.exists():
        for a in tomllib.load(open(arch, "rb")).get("archive", []):
            if a["famille"] == p["famille"] and set(a["marches"]) & set(p["marches_decision"]):
                err.append(f"famille {p['famille']} archivée sur {sorted(set(a['marches']) & set(p['marches_decision']))} "
                           f"({a['par']}) : refusée")
    for e in labo.entrees("experience"):                  # pas de variante de sauvetage d'une famille archivée
        q = e.get("parametres", {})
        if (q.get("famille") == p["famille"] and e.get("verdict", {}).get("passe") is False
                and set(q.get("marches_decision") or []) & set(p["marches_decision"])):
            err.append(f"famille {p['famille']} déjà rejetée sur {sorted(set(q['marches_decision']) & set(p['marches_decision']))} "
                       f"({e['id']}) : une variante voisine serait un sauvetage")
            break
    return err


def _toml_liste(v):
    return "[" + ", ".join(json.dumps(x, ensure_ascii=False) for x in v) + "]"


def ecrit_prereg(p: dict, id_: str) -> None:
    lignes = [f"# Pré-enregistrement AUTONOME écrit le {dt.date.today()} par desk/autonome.py (proposition de l'IA, cadre imposé par le code).",
              f"titre = {json.dumps(p['titre'], ensure_ascii=False)}", "auteur = \"séance autonome encadrée\"",
              f"hypothese = {json.dumps(p['hypothese'], ensure_ascii=False)}",
              f"mecanisme = {json.dumps(p['mecanisme'], ensure_ascii=False)}",
              "decision = \"Moteur générique, étape construction 2015-2019 (2010-2014 descriptif) ; niveaux 1 et 2 par les portes du plan ; échec = famille archivée sur ces marchés, sans variante de sauvetage.\"",
              "", "[experience]", f"famille = \"{p['famille']}\"", "etape = \"construction\"", "source_donnees = \"proxies\"",
              f"marches_decision = {_toml_liste(p['marches_decision'])}", f"empreinte_proposition = \"{empreinte(p)}\"",
              "", "[grille]"] + [f"{k} = {_toml_liste(v)}" for k, v in p["grille"].items()] + [
              "", "[couts]", "base_ticks = 3", "stress_ticks = 6",
              "ticks = { " + ", ".join(f'{m} = {TICKS[m]}' for m in p["marches"]) + " }"]
    for m in p["marches"]:
        d0, d1 = MARCHES[m]
        connues = sorted({f"{c['niveau']}:{c['debut']}" for c in labo.contaminations()
                          if c["marche"] == m and labo._chevauche(d0, d1, c["debut"], c["fin"])})
        lignes += ["", f"[marches.{m}]", f"periode = [\"{d0}\", \"{d1}\"]",
                   f"contamination_declaree = {_toml_liste(connues)}",
                   "note = \"contaminations déclarées automatiquement d'après labo/contamination.toml\""]
    labo.chemin_prereg(id_).parent.mkdir(parents=True, exist_ok=True)
    labo.chemin_prereg(id_).write_text("\n".join(lignes) + "\n")


def mode() -> dict:
    """Mode d'autonomie (labo/mode.toml, modifié seulement avec l'autorisation de Gabin). Par défaut : supervisé."""
    import tomllib
    p = labo.dossier() / "mode.toml"
    m = tomllib.load(open(p, "rb")) if p.exists() else {"mode": "supervise"}
    if m.get("mode") == "audit":
        auj = dt.date.today()
        if not ("debut" in m and "fin" in m and dt.date.fromisoformat(m["debut"]) <= auj <= dt.date.fromisoformat(m["fin"])):
            return {**m, "mode": "supervise", "note": "audit hors de sa période : supervisé"}
    if m.get("mode") not in ("supervise", "autonome_encadre", "audit"):
        return {"mode": "supervise", "note": f"mode inconnu {m.get('mode')!r} : supervisé"}
    return m


def _prefiltre(id_, p):
    from . import prefiltre
    return prefiltre.evalue(id_, p["famille"], p["grille"], p["marches_decision"])


def seance(force=False) -> str:
    from .directeur import journal
    aujourd_hui = dt.date.today()
    m = mode()
    delai = 1 if m["mode"] == "audit" else 6
    recentes = [e for e in labo.entrees("experience") if str(e["id"]).startswith("A-")
                and (aujourd_hui - dt.date.fromisoformat(e["t"][:10])).days < delai]
    if recentes and not force:
        return f"Séance autonome déjà faite ({recentes[-1]['id']}) : rien à faire."
    p = ia.demander("chercheur_labo", consigne(), SCHEMA)
    hebdo = labo.dossier() / "hebdo"
    hebdo.mkdir(parents=True, exist_ok=True)
    base = dict(mode=m["mode"], proposition=p)
    err = valide(p)
    if err:
        journal.enregistre(dict(base, etape_atteinte="refus_cadre", raisons_refus=err))
        txt = f"# Séance autonome du {aujourd_hui}\n\nProposition REFUSÉE par le cadre :\n" + "\n".join(f"- {e}" for e in err) + \
              f"\n\nProposition : {json.dumps(p, ensure_ascii=False)}\n"
        (hebdo / f"{aujourd_hui}.md").write_text(txt)
        return txt
    id_ = f"A-{aujourd_hui:%Y%m%d}-{empreinte(p)[:6]}"
    pf = _prefiltre(id_, p)
    est = {v: {k: x.get(k) for k in ("verdict", "cout_min_R", "brut_requis_R", "effet_detectable_R")} for v, x in pf["variantes"].items()}
    if pf["decision"] != "à lancer":
        journal.enregistre(dict(base, etape_atteinte="refus_prefiltre", estimations=est,
                                raisons_refus=["préfiltre d'amplitude : aucune variante à la fois couvrable par les coûts et détectable"]))
        txt = f"# Séance autonome du {aujourd_hui}\n\nProposition ARRÊTÉE par le préfiltre (avant le moteur) : {p['titre']}\n\n" + \
              "\n".join(f"- {v} : {x['verdict']}" for v, x in pf["variantes"].items()) + "\n"
        (hebdo / f"{aujourd_hui}.md").write_text(txt)
        return txt
    if m["mode"] == "supervise":
        journal.enregistre(dict(base, etape_atteinte="propose_seulement", estimations=est))
        txt = (f"# Séance du {aujourd_hui} (mode SUPERVISÉ)\n\nProposition en attente de l'accord de Gabin : {p['titre']}\n\n"
               f"Justification : {p['justification']}\n\nDécoule de : {', '.join(p['derive_de'])}\n\nNouveauté : {p['nouveaute']}\n")
        (hebdo / f"{aujourd_hui}.md").write_text(txt)
        return txt
    ecrit_prereg(p, id_)
    res = moteur.lance(id_)
    for mk in p["marches"]:
        with open(labo.dossier() / "contamination.toml", "a") as f:
            f.write(f"\n[[entree]]\nmarche = \"{mk}\"\ndebut = \"{MARCHES[mk][0]}\"\nfin = \"{MARCHES[mk][1]}\"\n"
                    f"niveau = \"direct\"\npar = \"{id_} : famille {p['famille']} (séance autonome)\"\n"
                    f"source = \"labo/resultats/{id_}.json\"\n")
    c = res["construction"]
    journal.enregistre(dict(base, etape_atteinte="moteur", id=id_, estimations=est, rejet_precoce=c.get("rejet_precoce", False),
                            niveau1=c["niveau1"]["verdict"], niveau2=c["niveau2"]["verdict"]))
    txt = (f"# Séance autonome du {aujourd_hui} — {id_}\n\n**Idée de l'IA :** {p['titre']}\n\n"
           f"- Phénomène (avant frais) : **{c['niveau1']['verdict']}**\n"
           f"- Stratégie (après frais) : **{c['niveau2']['verdict']}**"
           + (f" ({'; '.join(c['niveau2']['raisons'])})" if c['niveau2']['raisons'] else "") + "\n"
           f"- Prop firm : {res['niveau3']}\n\nDétail : labo/resultats/{id_}.md\n")
    (hebdo / f"{aujourd_hui}.md").write_text(txt)
    return txt


if __name__ == "__main__":
    print(seance(force="--force" in sys.argv))
