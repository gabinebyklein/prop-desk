#!/bin/bash
# Télécharge le Nasdaq 100 en barres d'une minute depuis HistData (gratuit, licence : pas de redistribution).
# Usage : outils/telecharger.sh            (novembre 2010 → mois dernier)
set -e
cd "$(dirname "$0")/.."
mkdir -p donnees/brut donnees/nq
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0)"
un() {  # un ANNEE [MOIS]
  local Y=$1 M=$2 DM PAGE TK OUT
  PAGE="https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/nsxusd/$Y${M:+/$M}"
  TK=$(curl -s -A "$UA" "$PAGE" | grep -o 'id="tk" value="[^"]*"' | head -1 | sed 's/.*value="//;s/"//')
  DM=$Y${M:+$(printf %02d "$M")}
  OUT="donnees/brut/nsxusd_${DM}.zip"
  curl -s -A "$UA" -e "$PAGE" -X POST "https://www.histdata.com/get.php" \
    -d "tk=$TK&date=$Y&datemonth=$DM&platform=ASCII&timeframe=M1&fxpair=NSXUSD" -o "$OUT"
  if [ -s "$OUT" ]; then unzip -oq "$OUT" -d donnees/nq && echo "$DM ok"; else rm -f "$OUT"; echo "$DM absent"; fi
  sleep 1
}
AN=$(date +%Y)
for y in $(seq 2010 $((AN - 1))); do un "$y"; done
for m in $(seq 1 $(( $(date +%-m) - 1 ))); do un "$AN" "$m"; done
python -m desk donnees
