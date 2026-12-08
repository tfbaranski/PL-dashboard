#!/usr/bin/env bash
# Przeliczenie dashboardu „Pacjenci i wydatki NFZ” od zera.
# Wymaga katalogów (ścieżki są zapisane w skryptach):
#   /home/claude/data2/long/*.xlsx        – IV.3.2 długie (Dysk: Claude/Dane NFZ/03_Zestawienie_zbiorcze)
#   /home/claude/data2/ref/RRRR_H1.xlsx,  – komunikaty DGL (Dysk: …/04_Refundacja_EAN_programy_lekowe):
#                         RRRR_Y.xlsx       I-VI -> RRRR_H1, koncowy (lub I-XII) -> RRRR_Y, 2016: I-XII_korekta -> 2016_Y
#   /home/claude/data2/nfz_zarz/ – zarządzenie Prezesa NFZ (DGL, BAW): zał. 4 wykaz programów ICD-10 (TSV) i zał. 1m katalog leków GTIN→substancja (docx); kopia w pipeline/inputs/nfz_zarz
#   /home/claude/data2/kontrakty.json – umowy z API Umowy NFZ (repo tfbaranski/nfz-kontrakty-pl, data/kontrakty.json)
#   /home/claude/data/zip1/<okno>/*.csv  – zestawienia ICD-10×EAN (pipeline/inputs/ICD10_EAN_osrodki.zip lub nowsze z Dysku …/07_ICD10_EAN_osrodki)
set -euo pipefail
PIPE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p /home/claude/{scripts,work,site,site_en,data/zip1,data2/long,data2/ref,data2/nfz_zarz}
cp -n "$PIPE"/inputs/nfz_zarz/* /home/claude/data2/nfz_zarz/
cp "$PIPE"/scripts/* /home/claude/scripts/
cp "$PIPE"/inputs/centres_base.pkl /home/claude/work/
cp "$PIPE"/templates/pl/* /home/claude/site/
cp "$PIPE"/templates/en/* /home/claude/site_en/
if [ -z "$(ls -A /home/claude/data/zip1)" ]; then
  T=$(mktemp -d); unzip -q "$PIPE"/inputs/ICD10_EAN_osrodki.zip -d "$T"
  # archiwum: <okno>/<zestawienie>.zip -> data/zip1/<okno>/<zestawienie>.csv
  for z in "$T"/*/*.zip; do d="/home/claude/data/zip1/$(basename "$(dirname "$z")")"; mkdir -p "$d"; unzip -q -o "$z" -d "$d"; done
fi
cd /home/claude
rm -f data2/long.pkl
for s in parse_nfz load_icd allocate aggregate spend_nfz calibrate build quarters build; do
  echo "== $s"; python3 scripts/$s.py > /tmp/run_$s.log 2>&1 || { tail -20 /tmp/run_$s.log; exit 1; }
done
python3 scripts/split_parts.py | tail -3
node scripts/en.js > /dev/null
python3 scripts/pack.py
echo "Gotowe: site/data.json, site_en/data.json (+ app.js, index.html)"
