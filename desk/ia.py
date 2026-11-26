"""Le seul endroit qui parle à l'IA. Trois façons de l'appeler (variable DESK_IA) :
  - api         : l'API Claude d'Anthropic, clé dans ANTHROPIC_API_KEY (ou dans un fichier .env) ;
  - claude-code : le programme `claude` déjà installé (abonnement Claude Code, sans clé API) ;
  - demo        : aucune IA, des réponses écrites d'avance. Sert aux tests et à faire tourner le projet
                  sans compte : la chaîne complète tourne, seuls les textes des agents sont fixes.
Par défaut : api si une clé existe, sinon claude-code s'il est installé, sinon demo.
Dans tous les cas la réponse est contrainte par un schéma JSON : un agent ne peut rendre que la
structure demandée, et c'est du code Python qui décide de ce qu'on en fait.
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess

MODELE = os.environ.get("DESK_MODELE", "claude-opus-5-5")
EFFORT = os.environ.get("DESK_EFFORT", "medium")
TARIFS = {"claude-opus-5-5": (4.00, 20.00), "claude-sonnet-5-5": (2.00, 10.00), "claude-haiku-5-5": (0.10, 0.50)}
depense = {"entree": 0, "sortie": 0, "appels": 0}
_DEMO: dict[str, list] = {}          # rôle → réponses d'avance (rempli par agence.py et les tests)


def _charger_env():
    env = pathlib.Path(__file__).resolve().parent.parent / ".env"
    if env.exists():
        for ligne in env.read_text().splitlines():
            if "=" in ligne and not ligne.strip().startswith("#"):
                cle, valeur = ligne.split("=", 1)
                os.environ.setdefault(cle.strip(), valeur.strip().strip('"'))


def mode() -> str:
    _charger_env()
    m = os.environ.get("DESK_IA")
    if m:
        return m
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "api"
    return "claude-code" if shutil.which("claude") else "demo"


class ErreurIA(RuntimeError):
    pass


def demander(role: str, consigne: str, schema: dict) -> dict:
    depense["appels"] += 1
    m = mode()
    if m == "demo":
        file = _DEMO.get(role) or []
        if not file:
            raise ErreurIA(f"mode demo : aucune réponse prévue pour le rôle {role}")
        return file.pop(0)
    if m == "claude-code":
        return _claude_code(consigne, schema)
    return _api(consigne, schema)


def _api(consigne, schema):
    import anthropic
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise ErreurIA("Clé API manquante : écrivez ANTHROPIC_API_KEY=... dans le fichier .env")
    client = anthropic.Anthropic()
    try:
        r = client.beta.messages.create(
            model=MODELE, max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",                 # si le modèle refuse, l'API relance sur un modèle de secours
            output_config={"effort": EFFORT, "format": {"type": "json_schema", "schema": schema}},
            messages=[{"role": "user", "content": consigne}])
    except anthropic.AuthenticationError:
        raise ErreurIA("clé API refusée : vérifiez ANTHROPIC_API_KEY")
    except anthropic.RateLimitError:
        raise ErreurIA("limite de débit atteinte : réessayez dans une minute")
    except anthropic.APIStatusError as e:
        raise ErreurIA(f"erreur de l'API ({e.status_code}) : {e.message}")
    except anthropic.APIConnectionError:
        raise ErreurIA("pas de connexion à l'API")
    if r.stop_reason in ("refusal", "max_tokens"):
        raise ErreurIA(f"réponse interrompue ({r.stop_reason})")
    depense["entree"] += r.usage.input_tokens
    depense["sortie"] += r.usage.output_tokens
    return json.loads(next(b.text for b in r.content if b.type == "text"))


def _claude_code(consigne, schema):
    try:
        sortie = subprocess.run(["claude", "-p", "--output-format", "json", "--json-schema", json.dumps(schema),
                                 "--model", os.environ.get("DESK_MODELE_CC", "opus")],
                                input=consigne, capture_output=True, text=True, timeout=900)
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        raise ErreurIA(f"Claude Code indisponible : {e}")
    try:
        r = json.loads(sortie.stdout)
    except json.JSONDecodeError:
        raise ErreurIA("réponse illisible de Claude Code : " + (sortie.stderr or sortie.stdout)[-300:])
    if r.get("is_error") or "structured_output" not in r:
        raise ErreurIA("Claude Code n'a pas rendu la structure demandée : " + str(r.get("result", ""))[:300])
    depense["claude_code"] = True
    return r["structured_output"]


def cout() -> float:
    if depense.get("claude_code"):
        return 0.0
    e, s = TARIFS.get(MODELE, (0, 0))
    return depense["entree"] / 1e6 * e + depense["sortie"] / 1e6 * s
