"""RD1 — La base de connaissances du Research Director : ce que le laboratoire sait, et ce qu'il ne sait pas encore.

Construite UNIQUEMENT à partir de sources déjà écrites (registre, résultats, archives, préfiltres), régénérée après
chaque expérience. Pour chaque couple famille × marché : statut, expériences, verdicts des trois niveaux, meilleur
effet avant frais, viabilité. Puis des QUESTIONS OUVERTES déduites par des règles explicites (pas par l'IA) :
  Q1  phénomène réel tué par les coûts  → même mécanisme avec plus d'amplitude par trade (horizon plus long, autre marché) ?
  Q2  famille du catalogue jamais testée sur un marché disponible et non archivée → à préfiltrer (V2) ;
  Q3  phénomène non détecté → question close pour ce marché (rappeler la puissance) ;
  Q4  expérience figée mais pas encore exécutable (données manquantes, achat non autorisé) → en attente.
Le Research Director (RD3) s'appuiera sur ces questions ; il ne s'appuie jamais sur une impression.

  python -m desk.directeur.connaissances
"""
from __future__ import annotations

import datetime as dt
import json
import tomllib

from .. import familles as FAM
from .. import labo

MARCHES_DISPONIBLES = ("NQ", "ES", "GC", "6E")            # données gratuites présentes (proxies 2010-2019)
# expériences antérieures au moteur générique : famille × marchés de décision, verdict résumé
ANCIENNES = {
    "D1": [("orb", ["NQ", "ES", "GC", "6E"], "rejetée"), ("cassure_boite", ["NQ", "ES", "GC", "6E"], "rejetée")],
    "D2": [("periodicite", ["NQ", "ES", "GC", "6E"], "rejetée")],
}


def _resultat(id_):
    p = labo.dossier() / "resultats" / f"{id_}.json"
    return json.loads(p.read_text()) if p.exists() else None


def _archives():
    p = labo.dossier() / "archives.toml"
    return tomllib.load(open(p, "rb")).get("archive", []) if p.exists() else []


def construit() -> dict:
    etat, experiences = {}, []
    vus = set()
    for e in labo.entrees("experience"):
        q, v = e.get("parametres", {}), e.get("verdict", {})
        if v.get("porte") in ("etalonnage", "reference") or e["id"] in vus:
            continue
        vus.add(e["id"])
        if e["id"] in ANCIENNES:
            for fam, ms, verdict in ANCIENNES[e["id"]]:
                for m in ms:
                    etat.setdefault((fam, m), dict(experiences=[]))["experiences"].append(e["id"])
                    etat[(fam, m)].update(statut=f"stratégie {verdict}", niveau1="non évalué séparément")
            experiences.append(dict(id=e["id"], famille="(avant moteur)", verdict=v.get("verdict"), date=e["t"][:10]))
            continue
        r = _resultat(e["id"]) or {}
        c = r.get("construction", {})
        n1, n2 = c.get("niveau1", {}), c.get("niveau2", {})
        fam = q.get("famille", "?")
        brut = (c.get("par_variante", {}).get(n1.get("variante"), {}).get("brut", {}) or {}).get("esperance_date")
        experiences.append(dict(id=e["id"], date=e["t"][:10], famille=fam, marches=q.get("marches_decision"),
                                variantes=q.get("n_variantes"), niveau1=n1.get("verdict"), niveau2=n2.get("verdict"),
                                meilleur_brut_R=brut, rejet_precoce=c.get("rejet_precoce", False)))
        for m in q.get("marches_decision") or []:
            x = etat.setdefault((fam, m), dict(experiences=[]))
            x["experiences"].append(e["id"])
            x.update(niveau1=n1.get("verdict"), niveau2=n2.get("verdict"), meilleur_brut_R=brut,
                     statut=("stratégie validée en construction" if n2.get("passe") else
                             "phénomène réel, stratégie rejetée" if n1.get("passe") else "phénomène non détecté"))
    for a in _archives():
        for m in a["marches"]:
            etat.setdefault((a["famille"], m), dict(experiences=[], statut="archivée"))["archivee"] = a["par"]
    questions = []
    for (fam, m), x in sorted(etat.items()):
        if x.get("statut") == "phénomène réel, stratégie rejetée":
            questions.append(dict(regle="Q1", famille=fam, marche=m,
                                  texte=f"{fam} sur {m} : phénomène réel ({x.get('meilleur_brut_R')} R avant frais) tué par les coûts. "
                                        "Même mécanisme avec plus d'amplitude par trade (horizon plus long, autre marché) ? "
                                        "Une variante voisine sur le même marché est INTERDITE (archives)."))
        elif x.get("statut") == "phénomène non détecté":
            questions.append(dict(regle="Q3", famille=fam, marche=m, texte=f"{fam} sur {m} : close (phénomène non détecté)."))
    controles = {}
    for e in labo.entrees("experience"):
        q = e.get("parametres", {})
        if q.get("famille"):
            r = _resultat(e["id"]) or {}
            for m in (r.get("controles") or {}):
                controles.setdefault((q["famille"], m), []).append(e["id"])
    for (fam, m), ids in controles.items():
        if (fam, m) not in etat:
            etat[(fam, m)] = dict(experiences=ids, statut="regardé seulement comme CONTRÔLE (hors décision)")
    for fam in FAM.CATALOGUE:
        for m in MARCHES_DISPONIBLES:
            if (fam, m) not in etat:
                questions.append(dict(regle="Q2", famille=fam, marche=m,
                                      texte=f"{fam} jamais testée sur {m} : passer d'abord le préfiltre d'amplitude (V2)."))
    figes = {e["id"] for e in labo.entrees("prereg")}
    faits = {e["id"] for e in labo.entrees("experience")}
    for id_ in sorted(figes - faits):
        questions.append(dict(regle="Q4", id=id_, texte=f"{id_} figé mais non exécuté (données manquantes ou étape en attente)."))
    pref = []
    d = labo.dossier() / "prefiltres"
    for p in sorted(d.glob("*.json")) if d.exists() else []:
        x = json.loads(p.read_text())
        pref.append(dict(nom=x.get("nom"), famille=x.get("famille"), marches=x.get("marches"), decision=x.get("decision")))
    ok, msg = labo.verifie_registre()
    return dict(genere=dt.datetime.now().isoformat(timespec="seconds"), registre_intact=ok,
                essais_de_recherche=labo.essais_total(), experiences=experiences, prefiltres=pref,
                etat={f"{f} × {m}": x for (f, m), x in sorted(etat.items())}, questions_ouvertes=questions)


def ecrit() -> dict:
    k = construit()
    (labo.dossier() / "connaissances.json").write_text(json.dumps(k, ensure_ascii=False, indent=1, default=str))
    l = [f"# État des connaissances du laboratoire — {k['genere'][:16]}", "",
         f"Registre intact : {k['registre_intact']} · essais de recherche comptés : {k['essais_de_recherche']}", "",
         "## Famille × marché", "", "| Famille × marché | Statut | Expériences | Meilleur effet avant frais |", "|---|---|---|---|"]
    for cle, x in k["etat"].items():
        l.append(f"| {cle} | {x.get('statut', '?')}{' (archivée)' if x.get('archivee') and x.get('statut') != 'archivée' else ''} | "
                 f"{', '.join(x.get('experiences', [])) or '—'} | {x.get('meilleur_brut_R', '—')} |")
    l += ["", "## Questions ouvertes (règles Q1-Q4)", ""] + [f"- **{q['regle']}** {q['texte']}" for q in k["questions_ouvertes"]]
    (labo.dossier() / "connaissances.md").write_text("\n".join(l) + "\n")
    return k


if __name__ == "__main__":
    k = ecrit()
    print(f"{len(k['etat'])} couples famille × marché, {len(k['questions_ouvertes'])} questions ouvertes ; "
          f"essais comptés {k['essais_de_recherche']}")
