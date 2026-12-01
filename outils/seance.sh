#!/bin/bash
# Séance de l'agence lancée sans personne : N idées proposées et testées, page régénérée,
# mise en ligne si DESK_DEPLOIE=1. Les seuils, le registre et le coffre restent ceux du code.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python; [ -x "$PY" ] || PY=python3
date "+== séance du %Y-%m-%d %H:%M"
if [ -n "${DESK_CONSIGNE:-}" ]; then "$PY" -m desk agence --idees "${DESK_IDEES:-3}" --consigne "$DESK_CONSIGNE"
else "$PY" -m desk agence --idees "${DESK_IDEES:-3}"; fi
"$PY" -m desk site
if [ "${DESK_DEPLOIE:-0}" = 1 ]; then npx --yes vercel deploy --prod; fi
date "+== fin %H:%M"
