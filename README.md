# Programy lekowe NFZ — pacjenci i wydatki płatnika

Statyczny dashboard (HTML + JS, bez serwera) z liczbą pacjentów i wydatkami NFZ we **wszystkich programach lekowych** z rozliczeniami substancji od 2024 r. (145 programów + RDTL — wskazania spoza programów). B.12.FM i B.162 mają dodatkowe widoki części programu.

- Pacjenci na terapii w kwartałach od I kw. 2024 do II kw. 2026: kraj, województwo, miasto, ośrodek; mapa ośrodków; zmiany kw/kw i r/r.
- Wydatki NFZ na leki w programach w półroczach.
- Wersja polska: `index.html`; wersja angielska: `en/`.

## Źródła (NFZ)

- Tabela IV.3.2 „Leczenie szpitalne – programy lekowe” ze sprawozdań okresowych NFZ (I półr. 2016 – I półr. 2026): jednostki i liczba osób wg programu, substancji i województwa — kalibracja liczby pacjentów.
- Komunikaty DGL o kwocie refundacji wg EAN (programy lekowe i chemioterapia) — wydatki.
- Otwarte Dane NFZ: liczba pacjentów z rozpoznaniem ICD-10, u których zastosowano lek o danym EAN (ośrodki, kroczące okna 4-kwartalne).
- Raport NFZ „Programy lekowe” (30.11.2026): przypisanie EAN → program, kody ICD-10, umowy ośrodków 2026.

Liczby dla ośrodków to szacunki skalibrowane do danych NFZ na poziomie województw. Metodologia jest opisana na dole strony.

## Publikacja

GitHub Pages: *Settings → Pages → Deploy from a branch → main / (root)*.
