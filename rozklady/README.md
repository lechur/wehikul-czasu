# Rozkłady jazdy gmin powiatu wołomińskiego

Pliki `<gmina>.json` czyta shortcode `[zycie_rozklady gmina="..."]` (wtyczka zycie-dziki na zyciepw.pl).
Stan danych: 15.11.2026.

Źródła: ZTM Warszawa (wtp.waw.pl, rozkłady przystankowe), Koleje Mazowieckie (PDF R6, R61/62, R92),
Starostwo Powiatowe w Wołominie (8 linii powiatowych, PDF), Gmina Radzymin (linie R, PDF),
Miasto Ząbki (linie Ząbki-1…5W, PDF), współrzędne przystanków: OpenStreetMap.

Odświeżanie: skrypty w `_skrypty/` (parsery PDF + `gminy_build.py`).
Pociągi KM (R6, R61/62, R92) aktualizuje sam skrypt `_skrypty/km_aktualizuj.py`: pobiera bieżące PDF-y ze strony
Kolei Mazowieckich, parsuje je (`_skrypty/rail.py`) i podmienia tylko sekcję `pociagi` w plikach gmin oraz
w `kobylka/komunikacja.json`. Uruchamia go co tydzień workflow `.github/workflows/rozklad-km.yml`
(i ręcznie: Actions → „Rozkład KM” → Run workflow). Stan ostatniego przeliczenia: `_skrypty/km_stan.json`.
Gdy parser odczyta podejrzanie mało kursów, skrypt kończy się błędem i niczego nie zapisuje.
Linie autobusowe (ZTM, powiat, Radzymin, Ząbki) odświeża się ręcznie skryptami w `_skrypty/`.
