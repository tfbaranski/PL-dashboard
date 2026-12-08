# Pipeline danych — „Pacjenci i wydatki NFZ” (/pacjenci/)

`bash pipeline/run_all.sh` przelicza cały dashboard (ok. 5 min) i tworzy `/home/claude/site/data.json` (PL) i `/home/claude/site_en/data.json` (EN) wraz z `app.js`.
Szczegóły źródeł i metodologii: dół strony dashboardu oraz nagłówek `run_all.sh`.

| Skrypt | Rola |
|---|---|
| `parse_nfz.py` | IV.3.2 (jednostki, osoby) → `real.json`; raport „Programy lekowe” → ICD-10, EAN→program, umowy; komunikaty DGL → `refund.json` |
| `load_icd.py`, `allocate.py`, `aggregate.py` | zestawienia ICD-10×EAN w ośrodkach → przypisanie do programów |
| `spend_nfz.py` | wydatki: refundacja substancji × udział jednostek |
| `calibrate.py`, `quarters.py` | kalibracja okien 4-kwartalnych i kwartałów do IV.3.2 |
| `build.py`, `split_parts.py`, `en.js`, `pack.py` | `data.json` PL/EN, części programów B.12.FM i B.162, nazwy EN |
| `build_xlsx.py` | (opcjonalnie) wersja Excel |

`inputs/` – stałe dane: zestawienia ICD-10×EAN (okna 2024 … III kw. 2025–II kw. 2026), adresy ośrodków. `templates/` – strona w wersji artefaktu Claude (PL/EN); w repozytorium główne `index.html` ma wspólny wygląd serwisu.

**Nowy okres** (np. IV.3.2 za 2026 r. lub nowe okno ICD-10×EAN) wymaga przesunięcia osi czasu w: `parse_nfz.py` (PER), `spend_nfz.py` (YEARS/HALF), `load_icd.py` (mapa okien W1–W7), `aggregate.py` (WPER), `calibrate.py` (cele okien), `quarters.py` (NQ, okresy kontrolne), `build.py` (WL, `h1_*`), `app.js` (etykiety okien i kwartałów).
