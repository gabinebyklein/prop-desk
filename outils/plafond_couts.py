"""REMPLACÉ par desk/couts.py (filtre de viabilité intégré au moteur, contrat par contrat, trade par trade).
Conservé pour la trace de l'analyse du 2 déc 2026 (approximation : 3 ticks de base, marchés regroupés).

Plafond de coût : quel coût aller-retour (en ticks) D3 et D5 pourraient-ils supporter ?

Aucune nouvelle donnée, aucun nouveau test, aucun rejugement : on relit les résultats DÉJÀ inscrits
(labo/resultats/D3.json, D5.json). L'espérance nette moyenne est EXACTEMENT linéaire dans le coût :
    net(c) = brut - c × k,   avec k = (brut - net à 3 ticks) / 3  (coût moyen d'un tick, en R)
On en tire, pour chaque variante :
    c_equilibre = brut / k                    coût au-delà duquel l'espérance nette devient négative ;
    c_porte_E2  = (brut - 0,08) / (1,5 × k)   coût maximal pour tenir la condition d'espérance de la porte E2
                                              (≥ 0,08 R avec les coûts × 1,5) — condition NÉCESSAIRE, pas suffisante
                                              (E2 exige aussi p Romano-Wolf < 0,05, PBO ≤ 0,30, 2/3 d'années positives).

  .venv/bin/python outils/plafond_couts.py
"""
import json
from pathlib import Path

LABO = Path(__file__).resolve().parent.parent / "labo" / "resultats"


def plafonds(brut, net3):
    k = (brut - net3) / 3.0
    if k <= 0:
        return None, None, k
    return brut / k, (brut - 0.08) / (1.5 * k), k


if __name__ == "__main__":
    for exp in ("D3", "D5"):
        if not (LABO / f"{exp}.json").exists():        # D3 est privé dans la version publique
            continue
        r = json.loads((LABO / f"{exp}.json").read_text())["construction"]["par_variante"]
        print(f"\n{exp} — variante : brut | 1 tick vaut | équilibre | porte E2 (condition d'espérance)")
        for v, x in r.items():
            b, n = x["brut"]["esperance_date"], x["net"]["esperance_date"]
            ce, c2, k = plafonds(b, n)
            if ce is None:
                continue
            print(f"  {v:40s} {b:+.3f} R | {k:.3f} R | {ce:4.1f} ticks | {c2:5.2f} ticks")
            for m in x["brut_par_marche"]:
                bm, nm = x["brut_par_marche"][m], x["net_par_marche"][m]
                cem, c2m, km = plafonds(bm, nm)
                if cem is not None:
                    print(f"      {m:3s} {bm:+.3f} R | {km:.3f} R | {cem:4.1f} ticks | {c2m:5.2f} ticks")
