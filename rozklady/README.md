# Rozkłady jazdy gmin powiatu wołomińskiego

Pliki `<gmina>.json` czyta shortcode `[zycie_rozklady gmina="..."]` (wtyczka zycie-dziki na zyciepw.pl).
Stan danych: 25.12.2026 (szczegóły niżej).

Źródła: ZTM Warszawa (wtp.waw.pl, rozkłady przystankowe), Koleje Mazowieckie (PDF R6, R61/62, R92),
Starostwo Powiatowe w Wołominie (8 linii powiatowych, PDF), Gmina Radzymin (linie R, PDF),
Miasto Ząbki (linie Ząbki-1…5W, PDF), współrzędne przystanków: OpenStreetMap.

Odświeżanie: skrypty w `_skrypty/` (parsery PDF + `gminy_build.py`).
## Aktualizacja (workflow `.github/workflows/rozklady.yml`, co poniedziałek; ręcznie: Actions → „Rozkłady jazdy” → Run workflow)

| Źródło | Skrypt | Tryb |
|---|---|---|
| Pociągi KM (R6, R61/62, R92) | `_skrypty/km_aktualizuj.py` (parser `rail.py`) | automatycznie, stan w `km_stan.json` |
| ZTM Warszawa (linie L i podmiejskie) | `_skrypty/ztm_gtfs.py` (GTFS z mkuran.pl/gtfs) | automatycznie, tylko gdy coś się zmieniło |
| Radzymin (linie R) | `_skrypty/radzymin_aktualizuj.py --gtfs warsaw.zip` (parser `radzymin.py`) | workflow wykrywa nowe PDF-y i zakłada Issue; przeliczyć ręcznie |
| Ząbki (Ząbki-1…5W) | `_skrypty/zabki.py` (pliki „publikacja”) | wykrycie zmian + Issue; przeliczyć ręcznie |
| Powiat (P1–P8) | `_skrypty/powiat.py` | wykrycie zmian + Issue; przeliczyć ręcznie |

Wykrywanie nowych PDF-ów: `_skrypty/zrodla_sprawdz.py` (stan w `zrodla_stan.json`).
Bezpieczniki: przy podejrzanie małej liczbie kursów albo zniknięciu wielu linii skrypt kończy się błędem i nic nie jest publikowane.
Dla ZTM brane są typowe dni z najbliższych 30 dni (wtorek–czwartek, sobota, niedziela z największą liczbą kursów).

Stan 25.12.2026: KM od 13.12.2026, ZTM z GTFS 25.12.2026, Radzymin od 14.12.2026, Ząbki od 3.11.2026 (bez zmian godzin), powiat bez zmian (nie sprawdzono – strona niedostępna z sesji Claude).
