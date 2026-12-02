"""Les portes : le SEUL endroit qui déclare une hypothèse rejetée, répliquée ou validée.

Chaque porte prend des chiffres déjà calculés (desk/stats.py, desk/backtest.py) et des seuils (labo/plan.toml,
ou ceux du pré-enregistrement s'ils sont plus stricts) et renvoie un verdict avec ses raisons. Aucune IA,
aucun avis : un seuil manqué = rejet. `source` permet au registre de refuser un verdict écrit à la main.
"""
from __future__ import annotations

from . import labo


def _verdict(nom, raisons, passe_mot, echec_mot, mesures):
    return dict(source="desk.portes", porte=nom, passe=not raisons,
                verdict=passe_mot if not raisons else echec_mot, raisons=raisons, mesures=mesures)


def _seuils(nom, plus_stricts=None):
    s = dict(labo.plan()["portes"].get(nom, {}))
    for k, v in (plus_stricts or {}).items():
        s[k] = v
    return s


def replication(m: dict, s: dict) -> dict:
    """D1 et suivantes : une règle FIGÉE, transportée sur d'autres marchés ou d'autres années.
    m : esperance_R (nette, coût de base), p_rw (Romano-Wolf), esperance_R_stress (coût stressé),
        part_annees_positives. s : p_max, esperance_min_R, esperance_stress_min_R, part_annees_min."""
    raisons = []
    if not m["esperance_R"] > s.get("esperance_min_R", 0.0):
        raisons.append(f"espérance nette {m['esperance_R']:+.3f} R ≤ {s.get('esperance_min_R', 0.0)}")
    if not m["p_rw"] < s["p_max"]:
        raisons.append(f"p ajustée (Romano-Wolf) {m['p_rw']:.3f} ≥ {s['p_max']}")
    if not m["esperance_R_stress"] > s.get("esperance_stress_min_R", 0.0):
        raisons.append(f"avec coûts stressés {m['esperance_R_stress']:+.3f} R ≤ {s.get('esperance_stress_min_R', 0.0)}")
    if not m["part_annees_positives"] >= s.get("part_annees_min", 0.0):
        raisons.append(f"années positives {m['part_annees_positives']:.0%} < {s.get('part_annees_min', 0.0):.0%}")
    return _verdict("replication", raisons, "répliquée", "non répliquée", m)


def viabilite(m: dict) -> dict:
    """Filtre économique AVANT le niveau 2 : si aucune variante ne peut, même au coût physique minimal, tenir la
    condition d'espérance de la porte E2, la stratégie est rejetée tout de suite (desk/couts.py)."""
    imp = [v for v, x in m["variantes"].items() if x == "impossible"]
    r = [] if len(imp) < len(m["variantes"]) else [
        "aucune variante ne peut supporter le coût physique minimal (1 tick d'écart + commissions) à la porte E2"]
    return _verdict("viabilite", r, "viable au coût minimal (à juger par E2)", "rejetée : impossible après coûts minimaux", m)


def reference(m: dict) -> dict:
    """Une mesure de référence (ligne de base, étalonnage) : pas une stratégie, rien à valider."""
    return dict(source="desk.portes", porte="reference", passe=None, verdict="référence (pas une stratégie)",
                raisons=[], mesures=m)


def phenomene(m: dict, p_max: float = 0.05) -> dict:
    """Niveau 1 : le phénomène statistique existe-t-il AVANT frais ? m : p_rw (Romano-Wolf sur les variantes,
    rendements bruts), esperance_brut_R. Ne dit RIEN de la rentabilité : c'est le rôle d'E2."""
    r = []
    if not m["esperance_brut_R"] > 0:
        r.append(f"espérance avant frais {m['esperance_brut_R']:+.4f} R ≤ 0")
    if not m["p_rw"] < p_max:
        r.append(f"p Romano-Wolf avant frais {m['p_rw']:.3f} ≥ {p_max}")
    return _verdict("phenomene", r, "phénomène détecté", "phénomène non détecté", m)


def e2(m: dict, plus_stricts=None) -> dict:
    """Sortie de construction. m : p_rw, esperance_R_stress, pbo, part_annees_positives."""
    s = _seuils("E2", plus_stricts)
    r = []
    if not m["p_rw"] < s["romano_wolf_p"]:
        r.append(f"p Romano-Wolf {m['p_rw']:.3f} ≥ {s['romano_wolf_p']}")
    if not m["esperance_R_stress"] >= s["esperance_min_R"]:
        r.append(f"espérance (coûts ×{s['cout_stress']}) {m['esperance_R_stress']:+.3f} R < {s['esperance_min_R']}")
    if m.get("pbo") is not None and not m["pbo"] <= s["pbo_max"]:
        r.append(f"PBO {m['pbo']:.2f} > {s['pbo_max']}")
    if not m["part_annees_positives"] >= s["part_annees_positives"]:
        r.append(f"années positives {m['part_annees_positives']:.0%} < {s['part_annees_positives']:.0%}")
    return _verdict("E2", r, "construite", "rejetée en construction", m)


def e3(m: dict, plus_stricts=None) -> dict:
    """Sortie de validation. m : t (groupé par date), signe_construction, dsr."""
    s = _seuils("E3", plus_stricts)
    r = []
    if not m["t"] >= s["t_min"]:
        r.append(f"t {m['t']:.2f} < {s['t_min']}")
    if s.get("meme_signe") and m["t"] * m["signe_construction"] <= 0:
        r.append("signe opposé à la construction")
    if not m["dsr"] >= s["dsr_min"]:
        r.append(f"DSR {m['dsr']:.3f} < {s['dsr_min']}")
    return _verdict("E3", r, "validée", "rejetée en validation", m)


def e4(m: dict, plus_stricts=None) -> dict:
    """Sortie du test final. m : esperance_R, esperance_R_construction, cycle_mediane."""
    s = _seuils("E4", plus_stricts)
    r = []
    if not m["esperance_R"] >= s["ratio_min_construction"] * m["esperance_R_construction"]:
        r.append(f"espérance finale {m['esperance_R']:+.3f} R < {s['ratio_min_construction']} × construction")
    if not m["cycle_mediane"] > s["esperance_cycle_mediane_min"]:
        r.append(f"médiane du cycle prop {m['cycle_mediane']:+.0f} $ ≤ {s['esperance_cycle_mediane_min']}")
    return _verdict("E4", r, "retenue pour le forward", "rejetée au test final", m)
