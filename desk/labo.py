"""Le laboratoire : ce qui rend une expérience traçable, reproductible et impossible à « arranger » après coup.

Quatre mécanismes, tous déterministes :

1. Pré-enregistrement (labo/prereg/<id>.toml). On écrit l'hypothèse, les règles, les marchés, les périodes
   et le critère de décision AVANT de toucher aux données, puis on le FIGE : son empreinte (sha256) entre
   au registre. Si le fichier change ensuite, toute expérience qui s'en réclame est refusée : il faut un
   nouveau pré-enregistrement, qui compte comme un essai de plus.

2. Garde des périodes (`acces`). Avant de livrer des données, on vérifie :
   - que le pré-enregistrement est figé et intact ;
   - que la période demandée ne touche pas le test final, sauf autorisation écrite de Gabin
     (labo/autorisations/<id>.txt contenant l'empreinte du pré-enregistrement ; Claude n'écrit JAMAIS ce fichier) ;
   - que la validation n'est ouverte qu'UNE fois par pré-enregistrement et par marché ;
   - que toute contamination connue (labo/contamination.toml) est déclarée dans le pré-enregistrement.
   Chaque accès est noté dans labo/ouvertures.jsonl.

3. Registre (labo/registre.jsonl), en ajout seulement et chaîné : chaque ligne porte l'empreinte de la
   précédente, donc une ligne modifiée ou supprimée casse la chaîne (`verifie_registre`). Chaque expérience y
   inscrit la version du code (commit git + état des fichiers modifiés), l'empreinte des données, celle du
   plan et du pré-enregistrement, ses paramètres, ses résultats et le verdict des portes (desk/portes.py).

4. Le verdict n'est jamais écrit à la main : il vient de desk/portes.py, à partir des chiffres.

Limite assumée : c'est un garde-fou de procédure, pas une sécurité cryptographique. Un code qui lirait les
fichiers de données sans passer par `acces` contournerait la garde ; la règle (CLAUDE.md) l'interdit et le
registre rend tout accès hors garde visible par son absence.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import subprocess
import tomllib
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def dossier() -> Path:
    """Dossier du laboratoire (variable LABO_DIR pour les tests)."""
    return Path(os.environ.get("LABO_DIR", RACINE / "labo"))


class AccesRefuse(RuntimeError):
    pass


# ---------------------------------------------------------------- empreintes
def sha_octets(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_fichier(chemin) -> str:
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def sha_donnees(chemins) -> dict:
    """Empreinte d'un jeu de fichiers : une par fichier + une globale (ordre trié)."""
    par = {str(Path(c).name): sha_fichier(c) for c in sorted(map(str, chemins))}
    return dict(fichiers=len(par), global_=sha_octets(json.dumps(par, sort_keys=True).encode()), detail=par)


def version_code() -> dict:
    """Commit git, et si des fichiers suivis sont modifiés, l'empreinte de leur diff."""
    def git(*a):
        return subprocess.run(["git", *a], cwd=RACINE, capture_output=True, text=True).stdout.strip()
    tete = git("rev-parse", "HEAD")
    diff = git("diff", "HEAD")
    return dict(commit=tete, modifie=bool(diff), diff_sha=sha_octets(diff.encode()) if diff else None)


def plan() -> dict:
    with open(dossier() / "plan.toml", "rb") as f:
        return tomllib.load(f)


def sha_plan() -> str:
    return sha_fichier(dossier() / "plan.toml")


def contaminations() -> list[dict]:
    p = dossier() / "contamination.toml"
    if not p.exists():
        return []
    with open(p, "rb") as f:
        return tomllib.load(f).get("entree", [])


# ---------------------------------------------------------------- registre chaîné
def _registre() -> Path:
    return dossier() / "registre.jsonl"


def _lignes(p: Path) -> list[dict]:
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


def inscrit(entree: dict) -> dict:
    """Ajoute une ligne au registre, chaînée à la précédente."""
    p = _registre()
    p.parent.mkdir(parents=True, exist_ok=True)
    lignes = _lignes(p)
    precedent = lignes[-1]["sha"] if lignes else "0" * 64
    e = dict(n=len(lignes) + 1, t=dt.datetime.now().isoformat(timespec="seconds"), precedent=precedent, **entree)
    e["sha"] = sha_octets(json.dumps({k: v for k, v in e.items() if k != "sha"}, sort_keys=True, default=str).encode())
    with open(p, "a") as f:
        f.write(json.dumps(e, ensure_ascii=False, default=str) + "\n")
    return e


def verifie_registre() -> tuple[bool, str]:
    precedent = "0" * 64
    for i, e in enumerate(_lignes(_registre()), 1):
        sha = e.get("sha")
        calc = sha_octets(json.dumps({k: v for k, v in e.items() if k != "sha"}, sort_keys=True, default=str).encode())
        if e.get("n") != i or e.get("precedent") != precedent or sha != calc:
            return False, f"chaîne cassée à la ligne {i}"
        precedent = sha
    return True, "registre intact"


def entrees(type_=None) -> list[dict]:
    return [e for e in _lignes(_registre()) if type_ is None or e.get("type") == type_]


# ---------------------------------------------------------------- pré-enregistrement
def chemin_prereg(id_: str) -> Path:
    return dossier() / "prereg" / f"{id_}.toml"


def lit_prereg(id_: str) -> dict:
    with open(chemin_prereg(id_), "rb") as f:
        return tomllib.load(f)


def fige(id_: str) -> dict:
    """Fige un pré-enregistrement : son empreinte entre au registre. Refuse de figer deux fois."""
    if any(e["id"] == id_ for e in entrees("prereg")):
        raise AccesRefuse(f"{id_} est déjà figé : créer un nouveau pré-enregistrement (nouvel essai)")
    d = lit_prereg(id_)
    for champ in ("hypothese", "decision", "marches"):
        if champ not in d:
            raise AccesRefuse(f"{id_} : champ obligatoire absent : {champ}")
    return inscrit(dict(type="prereg", id=id_, sha_prereg=sha_fichier(chemin_prereg(id_)), sha_plan=sha_plan(),
                        code=version_code(), titre=d.get("titre", "")))


def verifie_prereg(id_: str) -> str:
    """Empreinte figée du pré-enregistrement ; refus s'il n'est pas figé ou s'il a changé depuis."""
    figes = [e for e in entrees("prereg") if e["id"] == id_]
    if not figes:
        raise AccesRefuse(f"{id_} n'est pas figé : `fige('{id_}')` avant de toucher aux données")
    sha = sha_fichier(chemin_prereg(id_))
    if sha != figes[0]["sha_prereg"]:
        raise AccesRefuse(f"{id_} a été modifié après avoir été figé : nouvelle version = nouveau pré-enregistrement")
    return sha


# ---------------------------------------------------------------- garde des périodes
def _d(x) -> dt.date:
    return x if isinstance(x, dt.date) else dt.date.fromisoformat(str(x)[:10])


def _chevauche(a0, a1, b0, b1) -> bool:
    return _d(a0) <= _d(b1) and _d(b0) <= _d(a1)


def _ouvertures() -> Path:
    return dossier() / "ouvertures.jsonl"


def acces(id_: str, marche: str, debut, fin, granularite: str = "minute") -> dict:
    """Autorise (ou refuse) la lecture de `marche` sur [debut, fin] pour le pré-enregistrement `id_`.
    Renvoie l'entrée notée dans labo/ouvertures.jsonl. Lève AccesRefuse sinon."""
    sha = verifie_prereg(id_)
    pr, pl = lit_prereg(id_), plan()
    if marche not in pl["marches"]:
        raise AccesRefuse(f"{marche} hors de l'univers figé du plan")
    declare = pr.get("marches", {}).get(marche)
    if declare is None:
        raise AccesRefuse(f"{marche} n'est pas déclaré dans {id_}")
    d0, d1 = declare["periode"]
    if not (_d(d0) <= _d(debut) and _d(fin) <= _d(d1)):
        raise AccesRefuse(f"{marche} : {debut} → {fin} sort de la période déclarée {d0} → {d1}")
    P = pl["periodes"]
    etapes = [k for k in ("exploration", "construction", "validation", "final") if _chevauche(debut, fin, *P[k])]
    # 1. test final : autorisation écrite de Gabin, liée à l'empreinte exacte du pré-enregistrement
    if "final" in etapes:
        auto = dossier() / "autorisations" / f"{id_}.txt"
        if not auto.exists() or sha not in auto.read_text():
            raise AccesRefuse(f"{marche} : la période touche le test final ({P['final'][0]} →) : il faut "
                              f"labo/autorisations/{id_}.txt écrit par Gabin avec l'empreinte {sha[:12]}…")
    # 2. validation : une seule ouverture par pré-enregistrement et par marché
    deja = [o for o in _lignes(_ouvertures()) if o["id"] == id_ and o["marche"] == marche and "validation" in o["etapes"]]
    if "validation" in etapes and deja:
        raise AccesRefuse(f"{marche} : la validation a déjà été ouverte pour {id_} le {deja[0]['t']}")
    # 3. toute contamination connue qui chevauche la période doit être déclarée (journalière comprise)
    connues = [c for c in contaminations() if c["marche"] == marche and _chevauche(debut, fin, c["debut"], c["fin"])]
    declarees = set(declare.get("contamination_declaree", []))
    oubliees = [c for c in connues if f"{c['niveau']}:{c['debut']}" not in declarees]
    if oubliees:
        liste = " ; ".join(f"{c['niveau']}:{c['debut']} ({c['par'][:60]}…)" for c in oubliees)
        raise AccesRefuse(f"{marche} : contamination non déclarée dans {id_} : {liste}")
    o = dict(t=dt.datetime.now().isoformat(timespec="seconds"), id=id_, sha_prereg=sha, marche=marche,
             debut=str(debut)[:10], fin=str(fin)[:10], etapes=etapes, granularite=granularite,
             contaminations=[f"{c['niveau']}:{c['debut']}" for c in connues], code=version_code()["commit"])
    with open(_ouvertures(), "a") as f:
        f.write(json.dumps(o, ensure_ascii=False) + "\n")
    return o


def enregistre_experience(id_: str, donnees: dict, parametres: dict, resultats: dict, verdict: dict) -> dict:
    """Inscrit une expérience terminée. `verdict` doit venir de desk/portes.py."""
    if verdict.get("source") != "desk.portes":
        raise AccesRefuse("le verdict doit être produit par desk/portes.py, pas écrit à la main")
    return inscrit(dict(type="experience", id=id_, sha_prereg=verifie_prereg(id_), sha_plan=sha_plan(),
                        code=version_code(), donnees=donnees, parametres=parametres, resultats=resultats,
                        verdict=verdict))


def essais_total() -> int:
    """Nombre total d'essais de RECHERCHE inscrits au registre, pour le DSR : chaque variante compte
    (n_variantes, sinon la longueur de la liste « variantes », sinon 1). Les étalonnages du juge (C0, C1…)
    ne cherchent pas d'avantage : ils ne comptent pas."""
    n = 0
    for e in entrees("experience"):
        if e.get("verdict", {}).get("porte") in ("etalonnage", "reference"):
            continue
        p = e.get("parametres", {})
        n += int(p.get("n_variantes") or len(p.get("variantes") or []) or 1)
    return n


def acces_amplitude(marche: str, debut, fin, motif: str, granularite: str = "amplitude seulement") -> dict:
    """Accès DESCRIPTIF pour le préfiltre d'amplitude (desk/prefiltre.py) : uniquement dans la période d'exploration,
    sans pré-enregistrement, pour mesurer la TAILLE habituelle des mouvements (jamais leur sens). Journalisé."""
    P = plan()["periodes"]["exploration"]
    if not (_d(P[0]) <= _d(debut) and _d(fin) <= _d(P[1])):
        raise AccesRefuse(f"préfiltre d'amplitude : seulement dans l'exploration {P[0]} → {P[1]} (demandé {debut} → {fin})")
    o = dict(t=dt.datetime.now().isoformat(timespec="seconds"), id=f"amplitude:{motif}", marche=marche,
             debut=str(debut)[:10], fin=str(fin)[:10], etapes=["exploration"], granularite=granularite)
    with open(_ouvertures(), "a") as f:
        f.write(json.dumps(o, ensure_ascii=False) + "\n")
    return o
