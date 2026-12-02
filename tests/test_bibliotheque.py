"""RD2 : la bibliothèque refuse les fiches incomplètes, les DOI mal formés, les candidates incompatibles Lucid ou
sans V2 ; détecte les doublons ; classe de façon déterministe ; la vraie bibliothèque est valide."""
import copy

from desk.directeur import bibliotheque as B


def _base():
    s, h = B.charge()
    return copy.deepcopy(s), copy.deepcopy(h)


def test_vraie_bibliotheque_valide():
    s, h = B.charge()
    assert B.controle(s, h) == []
    assert all(B.DOI.match(x["doi"]) for x in s.values())


def test_refus_des_fiches_invalides():
    s, h = _base()
    s["S01"]["doi"] = "pas un doi"
    c = next(x for x in h if x["statut"] == "candidate")
    c["lucid_compatible"] = False
    c2 = [x for x in h if x["statut"] == "candidate"][1]
    c2["v2"] = "plus tard"
    del h[-1]["contre_hypothese"]
    err = " | ".join(B.controle(s, h))
    assert "DOI" in err and "compatible avec les règles Lucid" in err and "passer par V2" in err and "champs manquants" in err


def test_detection_des_doublons():
    s, h = _base()
    clone = copy.deepcopy(next(x for x in h if x["statut"] == "candidate"))
    clone["id"] = "HYP-999"
    h.append(clone)
    d = B.doublons(h)
    assert any("même mécanisme" in r for r in d["HYP-999"])


def test_priorites_deterministes_et_candidates_seulement():
    s, h = _base()
    p1, p2 = B.priorites(s, h), B.priorites(s, h)
    assert p1 == p2
    ids_candidates = {x["id"] for x in h if x["statut"] == "candidate"}
    assert {p["id"] for p in p1} == ids_candidates
    assert [p["score"] for p in p1] == sorted((p["score"] for p in p1), reverse=True)


def test_puissance_baisse_avec_les_observations():
    s, h = _base()
    x = copy.deepcopy(next(x for x in h if x["statut"] == "candidate"))
    x["observations"]["construction"] = 100
    a = B.puissance(x)
    x["observations"]["construction"] = 1000
    assert B.puissance(x) < a
