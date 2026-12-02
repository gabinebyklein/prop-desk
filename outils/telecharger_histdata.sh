#!/bin/bash
# Télécharge un instrument HistData en barres d'une minute (gratuit ; licence : pas de redistribution).
# Usage : outils/telecharger_histdata.sh CODE AN_DEBUT AN_FIN     ex. : spxusd 2010 2019
# Les fichiers vont dans donnees/histdata/<code>/ (gitignoré). Rien n'est lu ici : la lecture passe
# par desk/marches.py, qui vérifie l'horloge et applique la garde des périodes du laboratoire.
set -e
cd "$(dirname "$0")/.."
CODE=$(echo "$1" | tr 'A-Z' 'a-z'); A0=$2; A1=$3
[ -n "$CODE" ] && [ -n "$A0" ] && [ -n "$A1" ] || { echo "usage : $0 CODE AN_DEBUT AN_FIN"; exit 1; }
mkdir -p "donnees/brut/$CODE" "donnees/histdata/$CODE"
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0)"
for Y in $(seq "$A0" "$A1"); do
  PAGE="https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/$CODE/$Y"
  TK=$(curl -s -A "$UA" "$PAGE" | grep -o 'id="tk" value="[^"]*"' | head -1 | sed 's/.*value="//;s/"//')
  OUT="donnees/brut/$CODE/${CODE}_${Y}.zip"
  curl -s -A "$UA" -e "$PAGE" -X POST "https://www.histdata.com/get.php" \
    -d "tk=$TK&date=$Y&datemonth=$Y&platform=ASCII&timeframe=M1&fxpair=$(echo "$CODE" | tr 'a-z' 'A-Z')" -o "$OUT"
  if [ -s "$OUT" ] && unzip -tq "$OUT" >/dev/null 2>&1; then unzip -oq "$OUT" -d "donnees/histdata/$CODE" && echo "$CODE $Y ok"
  else rm -f "$OUT"; echo "$CODE $Y absent"; fi
  sleep 2
done
