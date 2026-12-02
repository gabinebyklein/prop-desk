"""Le journal des décisions du Research Director et ses indicateurs de QUALITÉ de recherche.

Chaque proposition (exécutée ou refusée) est inscrite dans labo/decisions.jsonl avec : la justification de sa
sélection, les recherches dont elle découle, pourquoi elle est nouvelle, son coût économique et sa puissance estimés
(préfiltre V2), et la raison d'un éventuel rejet avant expérimentation.

Les indicateurs ne récompensent PAS le nombre de stratégies « validées » (ce serait pousser à la sélection
opportuniste) ; ils mesurent la qualité des décisions :
  pertinence          part des propositions qui passent le cadre ET le préfiltre ;
  rejet_avant_moteur  part des propositions arrêtées avant le moteur (cadre ou préfiltre) ;
  redondances_evitees nombre de doublons, familles archivées et sauvetages refusés ;
  justification       note 0-3 : justification écrite, antécédents qui existent au registre, nouveauté argumentée ;
  negatifs_exploites  part des propositions qui découlent explicitement d'un résultat négatif ou d'un phénomène tué par les coûts ;
  priorisation        part des expériences exécutées qui ont donné un résultat INFORMATIF (pas de rejet précoce par les
                      coûts : le préfiltre aurait dû l'éviter).
"""
from __future__ import annotations

import datetime as dt
import json

from .. import labo


def _chemin():
    return labo.dossier() / "decisions.jsonl"


def enregistre(decision: dict) -> dict:
    d = dict(t=dt.datetime.now().isoformat(timespec="seconds"), **decision)
    with open(_chemin(), "a") as f:
        f.write(json.dumps(d, ensure_ascii=False, default=str) + "\n")
    return d


def decisions() -> list[dict]:
    p = _chemin()
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def note_justification(d: dict, ids_connus: set) -> int:
    p = d.get("proposition", {})
    n = int(len(str(p.get("justification", ""))) >= 80)
    n += int(bool(p.get("derive_de")) and set(p.get("derive_de", [])) <= ids_connus)
    n += int(len(str(p.get("nouveaute", ""))) >= 40)
    return n


def indicateurs() -> dict:
    ds = decisions()
    if not ds:
        return dict(propositions=0)
    ids = {e["id"] for e in labo.entrees("experience")}
    neg = {e["id"] for e in labo.entrees("experience") if e.get("verdict", {}).get("passe") is False}
    pertinentes = [d for d in ds if d.get("etape_atteinte") in ("moteur", "propose_seulement")]
    avant = [d for d in ds if d.get("etape_atteinte") in ("refus_cadre", "refus_prefiltre")]
    redond = [d for d in ds if any(k in " ".join(d.get("raisons_refus", [])) for k in ("déjà faite", "archivée", "sauvetage"))]
    execs = [d for d in ds if d.get("etape_atteinte") == "moteur"]
    informatifs = [d for d in execs if not d.get("rejet_precoce")]
    n = len(ds)
    return dict(propositions=n, pertinence=round(len(pertinentes) / n, 3), rejet_avant_moteur=round(len(avant) / n, 3),
                redondances_evitees=len(redond),
                justification_moyenne_sur_3=round(sum(note_justification(d, ids) for d in ds) / n, 2),
                negatifs_exploites=round(sum(bool(set(d.get("proposition", {}).get("derive_de", [])) & neg) for d in ds) / n, 3),
                priorisation=round(len(informatifs) / len(execs), 3) if execs else None, executees=len(execs))
