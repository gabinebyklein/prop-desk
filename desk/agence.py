"""La mini-agence : des agents IA proposent et critiquent, du code teste et décide.

Organisation d'une séance :
  1. Chercheur (IA)          propose une idée de la bibliothèque et écrit son mécanisme avant tout test ;
  2. Testeur (code)          construction 2010-2019 contre le pile ou face, puis coffre 2020 → aujourd'hui ;
  3. Avocat du diable (IA)   cherche l'accident ; il peut retirer sa confiance, jamais repêcher ;
  4. Risque & prop (code)    rejoue des centaines de challenges par firme et par mise, choisit la meilleure ;
  5. Ingénieur (code)        écrit la configuration du bot (bots/<id>/bot.toml) ;
  6. Directeur (IA)          écrit le mémo de séance et la consigne de la suivante.
Aucun agent ne peut changer un verdict, ni passer un ordre : les verdicts viennent des seuils écrits
dans validation.py, les ordres du bot (desk/bot), qui refuse le réel sans validation.
"""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from . import backtest as B
from . import challenge as C
from . import ia
from . import strategies as S
from . import validation as V
from .regles import firmes

RACINE = Path(__file__).resolve().parent.parent
REG = RACINE / "registre"
IDEES = REG / "idees.jsonl"
PROMPTS = Path(__file__).resolve().parent / "prompts"
FAMILLES_AGENCE = [f for f in S.FAMILLES if f != "pile"]


def journal(*a):
    print(dt.datetime.now().strftime("%H:%M:%S"), *a, flush=True)


# ---------- registre ----------

def registre() -> list[dict]:
    if not IDEES.exists():
        return []
    return [json.loads(l) for l in IDEES.read_text().splitlines() if l.strip()]


def ajoute(idee: dict):
    REG.mkdir(exist_ok=True)
    with open(IDEES, "a") as f:
        f.write(json.dumps(idee, ensure_ascii=False) + "\n")


def ouvertures() -> int:
    return sum(1 for i in registre() if i.get("coffre"))


# ---------- textes pour les agents ----------

def _val(x):
    return "aucune" if x is None else str(x)


def catalogue() -> str:
    out = ["(Les heures — limite, sortie, heure — sont en minutes depuis minuit, heure de New York : 600 = 10:00, "
           "660 = 11:00, 720 = 12:00, 955 = 15:55. Les stops en « atr » sont des multiples de l'ATR quotidien sur 14 jours.)"]
    for nom in FAMILLES_AGENCE:
        f, dom, doc = S.FAMILLES[nom]
        out.append(f"- {nom} : {' '.join(doc.split())}\n  " +
                   "; ".join(f"{k} ∈ {{{', '.join(_val(v) for v in vs)}}}" for k, vs in dom.items()))
    return "\n".join(out)


def resume_registre() -> str:
    lignes = []
    for i in registre():
        c = i.get("construction", {}).get("meilleur", {})
        lignes.append(f"- {i['id']} « {i['titre']} » ({i['famille']}, grille {json.dumps(i['grille'], ensure_ascii=False)}) : "
                      f"{i['verdict']} à l'étape {i['etape']} ; construction p = {c.get('p')}, {c.get('n')} trades")
    return "\n".join(lignes) or "(vide : première séance)"


SCHEMA_IDEE = {
    "type": "object", "additionalProperties": False,
    "required": ["titre", "famille", "mecanisme", "pourquoi_pas_hasard", "grille"],
    "properties": {
        "titre": {"type": "string"},
        "famille": {"type": "string", "enum": FAMILLES_AGENCE},
        "mecanisme": {"type": "string"},
        "pourquoi_pas_hasard": {"type": "string"},
        "grille": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["reglage", "valeurs"],
            "properties": {"reglage": {"type": "string"}, "valeurs": {"type": "array", "items": {"type": "string"}}}}},
    },
}
SCHEMA_AVOCAT = {
    "type": "object", "additionalProperties": False, "required": ["risques", "veto", "raison"],
    "properties": {"risques": {"type": "array", "items": {"type": "string"}}, "veto": {"type": "boolean"},
                   "raison": {"type": "string"}},
}
SCHEMA_DIRECTEUR = {
    "type": "object", "additionalProperties": False, "required": ["memo", "consigne"],
    "properties": {"memo": {"type": "string"}, "consigne": {"type": "string"}},
}


def grille_de(famille, lignes) -> dict:
    """Traduit la grille de l'agent (valeurs en texte) vers les valeurs exactes de la bibliothèque."""
    dom = S.FAMILLES[famille][1]
    out = {}
    for l in lignes:
        k = l["reglage"]
        if k not in dom:
            raise ValueError(f"réglage inconnu « {k} » pour {famille} (permis : {', '.join(dom)})")
        table = {_val(v): v for v in dom[k]}
        vals = []
        for v in l["valeurs"]:
            if v not in table:
                raise ValueError(f"{k} = « {v} » n'est pas une valeur permise ({', '.join(table)})")
            vals.append(table[v])
        out[k] = sorted(set(vals), key=lambda x: (x is None, str(x)))
    n = int(np.prod([len(v) for v in out.values()])) if out else 1
    if n > 24:
        raise ValueError(f"grille de {n} combinaisons : 24 au plus")
    return out


def _pour_json(g: dict) -> dict:
    return {k: [_val(x) for x in v] for k, v in g.items()}


# ---------- une séance ----------

def proposer(consigne: str) -> tuple[dict, dict]:
    texte = (PROMPTS / "chercheur.md").read_text().format(consigne=consigne, catalogue=catalogue(),
                                                          registre=resume_registre())
    deja = {(i["famille"], json.dumps(i["grille"], sort_keys=True)) for i in registre()}
    erreur = ""
    for _ in range(3):
        r = ia.demander("chercheur", texte + erreur, SCHEMA_IDEE)
        try:
            g = grille_de(r["famille"], r["grille"])
            if (r["famille"], json.dumps(_pour_json(g), sort_keys=True)) in deja:
                raise ValueError("cette famille avec cette grille est déjà dans le registre")
            return r, g
        except ValueError as e:
            journal("  grille refusée :", e)
            erreur = f"\n\nTA PROPOSITION PRÉCÉDENTE A ÉTÉ REFUSÉE PAR LE CODE : {e}. Corrige-la."
    raise ia.ErreurIA("le chercheur n'a pas rendu de grille valable en 3 essais")


def tester(seances, ctx, idee, g) -> dict:
    cons = V.construire(seances, ctx, idee["famille"], g)
    res = dict(construction={k: cons[k] for k in ("combinaisons", "seuil", "meilleur", "passe", "raisons")})
    if not cons["passe"]:
        res.update(verdict="rejetée", etape="construction", raisons=cons["raisons"], coffre=None)
        return res
    coffre = V.ouvrir_coffre(seances, ctx, idee["famille"], cons["meilleur"]["reglages"], ouvertures())
    res.update(coffre=coffre, etape="coffre", raisons=coffre["raisons"],
               verdict="validée" if coffre["passe"] else "rejetée")
    return res


def avocat(idee, res) -> dict:
    resume = {k: v for k, v in res.items() if k != "coffre"}
    if res.get("coffre"):
        resume["coffre"] = {k: v for k, v in res["coffre"].items() if k != "courbe"}
    texte = (PROMPTS / "avocat.md").read_text().format(idee=json.dumps(idee, ensure_ascii=False, indent=1),
                                                      resultats=json.dumps(resume, ensure_ascii=False, indent=1, default=str))
    return ia.demander("avocat", texte, SCHEMA_AVOCAT)


def trades_coffre(seances, ctx, famille, reglages):
    df = B.tableau(S.trades(seances, ctx, famille, reglages, *V.COFFRE))
    dates = [pd.Timestamp(d) for d in seances.jours if d >= np.datetime64(V.COFFRE[0])]
    return df, dates


def risque_prop(seances, ctx, famille, reglages, pas=2) -> dict:
    """Toutes les firmes × toutes les mises sur les années jamais vues ; la meilleure espérance par tentative."""
    df, dates = trades_coffre(seances, ctx, famille, reglages)
    J = C.jours_de(df, dates)
    JH = [C.jours_de(df, dates, graine=g) for g in (1, 2, 3)]
    table = []
    for f in firmes().values():
        table += C.optimise(J, JH, f, pas=pas)
    table.sort(key=lambda x: -x["esperance"])
    return dict(table=table, choix=table[0] if table else None)


def ingenieur(idee_id, famille, reglages, choix, valide: bool) -> Path:
    """Écrit la configuration du bot. Un bot non validé ne peut tourner qu'en papier."""
    d = RACINE / "bots" / idee_id
    d.mkdir(parents=True, exist_ok=True)
    regl = "\n".join(f"{k} = {'\"aucune\"' if v is None else json.dumps(v)}" for k, v in reglages.items())
    texte = f"""# Bot généré par l'agence le {dt.date.today():%d/%m/%Y} — idée {idee_id}
idee = "{idee_id}"
valide = {str(valide).lower()}       # false : le bot refuse de passer des ordres réels
famille = "{famille}"
firme = "{choix['firme']}"
mode_taille = "{choix['mode']}"
risque = {choix['risque']}           # part du compte risquée par trade
instrument = "MNQ"                   # NAS100 / US100 sur une prop firm CFD

[reglages]
{regl}

[garde_fous]
arret_jour = 0.5                     # on coupe la journée après 50 % de la perte maximale du jour
arret_objectif = true                # objectif atteint : plus aucun trade
"""
    (d / "bot.toml").write_text(texte)
    return d / "bot.toml"


def contrat_seul(seances, ctx, pas=2) -> dict:
    """Ce que vaut le contrat de chaque firme pour un trader sans aucun avantage (famille « pile »)."""
    p = dict(heure=10 * 60, stop_atr=0.15, cible=2.0)
    df, dates = trades_coffre(seances, ctx, "pile", p)
    J = C.jours_de(df, dates)
    out = []
    for f in firmes().values():
        lignes = C.optimise(J, [], f, modes=("fixe",), pas=pas)
        out.append(dict(firme=f.id, nom=f"{f.nom} {f.plan}", meilleure=lignes[0], toutes=lignes))
    res = dict(reglages=p, stats=B.stats(df), par_firme=out, date=str(dt.date.today()))
    (REG / "contrat_seul.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float))
    return res


def seance(n_idees=3, consigne=None):
    from . import donnees as D
    REG.mkdir(exist_ok=True)
    seances = D.charge()
    ctx = D.contexte(seances)
    precedentes = sorted((REG / "seances").glob("*.json")) if (REG / "seances").exists() else []
    if consigne is None:
        consigne = json.loads(precedentes[-1].read_text())["directeur"]["consigne"] if precedentes else \
            "Première séance : commence par les familles les plus documentées dans la recherche publique."
    journal(f"séance : {n_idees} idées, IA = {ia.mode()}, consigne : {consigne}")
    contrat_path = REG / "contrat_seul.json"
    contrat = json.loads(contrat_path.read_text()) if contrat_path.exists() else contrat_seul(seances, ctx)
    faites = []
    for _ in range(n_idees):
        idee, g = proposer(consigne)
        num = len(registre()) + 1
        iid = f"I{num:03d}"
        journal(f"{iid} {idee['famille']} « {idee['titre']} » grille {_pour_json(g)}")
        res = tester(seances, ctx, idee, g)
        journal(f"  testeur : {res['verdict']} ({res['etape']}) {'; '.join(res['raisons'])}")
        av = avocat(idee, res)
        if av["veto"] and res["verdict"] == "validée":
            res["verdict"], res["raisons"] = "rejetée", res["raisons"] + [f"veto de l'avocat du diable : {av['raison']}"]
        journal(f"  avocat : veto={av['veto']} {av['raison'][:120]}")
        ligne = dict(id=iid, date=str(dt.date.today()), titre=idee["titre"], famille=idee["famille"],
                     mecanisme=idee["mecanisme"], pourquoi_pas_hasard=idee["pourquoi_pas_hasard"],
                     grille=_pour_json(g), avocat=av, **res)
        if res["verdict"] == "validée":
            reglages = res["construction"]["meilleur"]["reglages"]
            rp = risque_prop(seances, ctx, idee["famille"], reglages)
            ligne["prop"] = dict(choix=rp["choix"], table=rp["table"][:12])
            ligne["bot"] = str(ingenieur(iid, idee["famille"], reglages, rp["choix"], True).relative_to(RACINE))
            journal(f"  risque & prop : {rp['choix']['firme']} à {rp['choix']['risque']:.2%} → bot {ligne['bot']}")
        ajoute(ligne)
        faites.append(ligne)
    etat = dict(idees=len(registre()), validees=sum(i["verdict"] == "validée" for i in registre()),
                ouvertures_coffre=ouvertures())
    resume = [dict(id=i["id"], titre=i["titre"], famille=i["famille"], verdict=i["verdict"], etape=i["etape"],
                   raisons=i["raisons"], avocat=i["avocat"]["risques"]) for i in faites]
    contrat_court = [dict(firme=x["nom"], **{k: x["meilleure"][k] for k in ("risque", "taux", "esperance", "cout_moyen")})
                     for x in contrat["par_firme"]]
    d = ia.demander("directeur", (PROMPTS / "directeur.md").read_text().format(
        seance=json.dumps(resume, ensure_ascii=False, indent=1), etat=json.dumps(etat),
        contrat=json.dumps(contrat_court, ensure_ascii=False)), SCHEMA_DIRECTEUR)
    (REG / "seances").mkdir(exist_ok=True)
    nom = REG / "seances" / f"{dt.datetime.now():%Y-%m-%d-%H%M}.json"
    nom.write_text(json.dumps(dict(date=str(dt.date.today()), ia=ia.mode(), consigne=consigne, idees=[i["id"] for i in faites],
                                   directeur=d, etat=etat, cout_dollars=round(ia.cout(), 2)), ensure_ascii=False, indent=1))
    journal("directeur :", d["memo"])
    return faites, d
