# wehikul-czasu – instrukcje dla Claude

**Repozytorium jest PUBLICZNE** – wszystko, co tu trafi, widzi każdy (kod, dane, historia commitów). Nie dodawaj danych osobowych, sekretów, wewnętrznych notatek ani cen/ofert, które nie mają być jawne.

Hosting przez GitHub Pages (`https://lechur.github.io/wehikul-czasu/`), głównie dla Życia PW.
Wiedza o projekcie: vault `lechur/centrum` → `zyciepw/Życie PW.md` (zasady vaulta: `_system/zasady-notatek.md`).

## Co tu jest
- `index.html`, `data/`, `img/` – Wehikuł czasu: mapa zmian 8 miast powiatu na zdjęciach lotniczych GUGiK (wersja na zyciepw.pl/wehikul/ wgrywana osobno).
- `seria/`, `plakaty/` – seria „Z lotu ptaka: wtedy i dziś” (skany archiwalne GUGiK: nie drukować do czasu zgody GUGiK).
- `kobylka/` – aplikacja mieszkańca „Stacja Kobyłka” (PWA); `rozklady/` – rozkłady jazdy (aplikacja czyta `kobylka/komunikacja.json`; pociągi KM i linie ZTM aktualizuje co tydzień workflow `rozklady.yml`, nowe PDF-y Radzymina, Ząbek i powiatu zgłasza jako Issue – opis w `rozklady/README.md`).
- `propozycje/` – tylko strony przekierowujące; propozycje dla klientów są od 25.12.2026 w `lechur/dema-klientow` (https://demo.zaczerwonymidrzwiami.pl/propozycje/). Nowych tu nie dodawaj.
- `wtyczki/`, `wroznia/` – dodatki dla zyciepw.pl.

## Zasady
- Pracuj na osobnej gałęzi i otwieraj PR; scalenie do `main` = publikacja na GitHub Pages.
- Po polsku, zwięźle. Przed wysłaniem, publikacją, usunięciem lub nadpisaniem – zapytaj.
- Po istotnej pracy zapisz notatkę w vaulcie (`czaty/RRRR-MM-DD Temat.md`).
