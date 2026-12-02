#!/bin/bash
# Séance autonome ENCADRÉE (chaque dimanche, tâche launchd com.gabin.propdesk-seance) : depuis le 2 déc 2026,
# l'IA propose UNE expérience, le laboratoire la pré-enregistre, la garde livre les données autorisées
# (construction 2010-2019 seulement), le moteur et le juge tranchent, le registre note. Résumé : labo/hebdo/.
# L'ancienne agence (desk agence) n'est plus lancée sans personne : elle contournait le laboratoire.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python; [ -x "$PY" ] || PY=python3
date "+== séance du %Y-%m-%d %H:%M"
df -h / | tail -1
"$PY" -m desk.autonome
"$PY" -m desk site
if [ "${DESK_DEPLOIE:-0}" = 1 ]; then npx --yes vercel deploy --prod; fi
date "+== fin %H:%M"
