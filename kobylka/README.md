# Aplikacja mieszkańca Kobyłki

Odpady (oficjalne kalendarze Urzędu, aktualizowane ręcznie; terminy 2026 z kalendarzy Google, terminy 2027 z PDF Urzędu – scripts/harmonogram_2027.py, do czasu uzupełnienia kalendarzy Google), wydarzenia, zgłoszenia i pisma do Urzędu Miasta, przekazywanie spraw radnym, mapy i niebo nad Kobyłką.

Inicjatywa radnej Edyty Zbieć, otwarta dla wszystkich radnych Rady Miasta Kobyłka. To nie jest usługa Urzędu Miasta.

Aplikacja nie zbiera danych osobowych na serwerze: sprawy zostają w telefonie mieszkańca. Przekazana sprawa trafia e-mailem do wybranego radnego, który odpowiada za te dane.

Radni: adres e-mail do przyjmowania spraw dopisuje się w `radni.json`.

## Cotygodniowa aktualizacja danych
- `terminy.json`: {"pobrano","zrodlo","rejony":{"Rejon I":[{"data":"RRRR-MM-DD","frakcja":"..."}]}}; nazwy frakcji: "Bioodpady", "Zmieszane (niesegregowane)", "Segregowane: tworzywa i metale, papier, szkło". Identyfikatory kalendarzy Google rejonów: `dane.json` → odpady.rejony[].kalendarz_id.
- `radni_aktywnosc.json`: liczby interpelacji i zapytań z rejestru BIP (kobylka.bipgmina.pl/wiadomosci/dzial/4449).
- `dane.json` → rada.sesje_daty, rada.dyzury_daty, wydarzenia.
  Dla każdego nowego wydarzenia otwórz jego stronę i uzupełnij pola: `opis` (1–3 zdania własnymi słowami), `godzina_do`, `data_do`, `adres`, `organizator`, `wstep`, `zapisy`, `zapisy_url`, `dla_kogo`, `kategoria`, `obraz`. Aplikacja pokazuje je w karcie wydarzenia i w pliku kalendarza.
- Po każdej zmianie `terminy.json` uruchom `python3 scripts/kalendarze.py`: odświeża kalendarze rejonów do subskrypcji (`kalendarz/*.ics`, adresy w `dane.json` → odpady.rejony[].ics; przyciski „Do Kalendarza Google” i „Do kalendarza iPhone’a” prowadzą do nich).
- **Zmiany godzin PSZOK i Urzędu** (23.12.2026: zamknięcie PSZOK było tylko dopiskiem w stałym tekście na dole Odpadów i Edyta go nie zobaczyła). Jednorazowe zmiany wpisuj zawsze w `dane.json` → `zmiany_godzin` ({"data","co":"pszok"|"urzad","stan":"nieczynny"|"czynny"|"zmiana","tekst","zrodlo"}), jeden wpis na dzień i miejsce, nigdy w polu `pszok`. Aplikacja pokazuje je dziś i dzień wcześniej na górze ekranu Dziś, w „Najbliższych dniach”, w Odpadach i w Urzędzie. Przepisz cały komunikat (z 16.12 pominięto Urząd 23.12 oraz PSZOK 2.01 i 4.01).
- `komunikaty.php` (działa na chiawiem.pl) co godzinę czyta kanał aktualności i stronę PSZOK na kobylka.pl i sam dodaje takie zmiany; wpis ręczny na ten sam dzień ma pierwszeństwo, więc nim poprawia się błąd automatu. Z tego samego źródła aplikacja bierze wydarzenia: z kalendarza miasta i z aktualności (zdanie z datą i godziną), bo część zaproszeń miasto ogłasza tylko w aktualnościach (rozświetlenie choinki 21.12.2026: aktualność z 19.12, w kalendarzu pusto, aktualizacja z 20.12 patrzyła tylko w kalendarz). Trzy najnowsze aktualności są pod „Najbliższymi dniami”. Przy cotygodniowej aktualizacji przejrzyj też aktualności i dopisz do `dane.json` → `wydarzenia` to, czego automat nie wyłowił, oraz opisy; wpis ręczny zastępuje automatyczny. Co tydzień otwórz https://chiawiem.pl/stacja-kobylka/komunikaty.php: `sprawdzono` ma być z dzisiaj, a `zmiany` zgodne z komunikatami Urzędu. Test: `php scripts/test_komunikaty.php`.
- Po każdej zmianie danych podnieś numer wersji w `sw.js` (const C='kobylka-vN').
- `budzet.json` → `projekt_nastepny`: projekt budżetu na kolejny rok (BIP, dział 8379). Gdy pojawi się załącznik PDF, dopisz kwoty; po uchwaleniu budżetu przełącz cały plik na nowy rok i usuń to pole.
- Wyłączenia prądu: aplikacja czyta listę zyciepw.pl (`wp-json/zdr/v1/wylaczenia`) i tygodniowy artykuł „Planowane wyłączenia prądu w Powiecie Wołomińskim” (WP REST, tabela Miasto | Ulica | Start | Koniec). Jeśli lista automatyczna długo pokazuje 0 dla całego PGE, zgłoś awarię importu PGE we wtyczce zdr.
- Po aktualizacji ZAWSZE skopiuj pliki do `chiawiem/stacja-kobylka/` i wypchnij (6.12.2026 aktualizacja nie trafiła na produkcję).
- `index.html` jest wersją główną (dawna propozycja v2); poprzednia wersja: `scripts/archiwum/index-v1.html`.


## Moduły miejskie (moduly.js)

- `komunikacja.json`: linie, przystanki, odjazdy i pociągi. Widok liczy czasy przesiadek, gdy linie mają `kierunki` z `odjazdy`, a `pociagi.stacje` zawiera godziny. Bez nich pokazuje tylko listę linii i bilety. Źródła: GTFS ZTM Warszawa (linie L), tabela R6 Kolei Mazowieckich.
- `budzet.json`: uchwała budżetowa, plan po zmianach, wykonanie, procedura (BIP: kobylka.bipgmina.pl, dział budżet).
- `bo.json`: budżet obywatelski (budzet.kobylka.pl): zasady, edycje, projekty ze współrzędnymi i statusem.
- `budowa.json`: zgłoszenia budowy z terenu Kobyłki (widok „Co się buduje obok”). Źródło: jedna długa strona Starostwa w Wołominie (samorzad.gov.pl/web/powiat-wolominski/zgloszenia-budowy-na-podstawie-art-30a-ustawy---prawo-budowlane), nowe wpisy są na końcu. Co tydzień dopisz wpisy z „Kobyłka/Kobyłce” w tytule (data, rodzaj robót, ulica jeśli podana, obręb 4-cyfrowy i numery działek, status dosłownie), uzupełnij status starszych, usuń wpisy starsze niż 6 miesięcy, ustaw `stan`. Nazwisk osób fizycznych nie wpisuj (pole `inwestor` tylko dla firm i instytucji); pomijaj instalacje wewnątrz istniejących domów jednorodzinnych. Działka na mapie: identyfikator `143401_1.<obręb>.<numer>`.
- Widok „Umowy Urzędu” (przewodnik po Centralnym Rejestrze Umów, rejestrumow.gov.pl) nie ma pliku danych; tekst jest w `moduly.js` (umowyInit).
- W cotygodniowej aktualizacji sprawdzaj: nowy projekt budżetu (do 15 XI), zmiany planu, ogłoszenie nowej edycji BO, statusy realizacji projektów BO, zmiany rozkładów.

## Dane z eSesji (kobylka.esesja.pl)
- `esesja.json`: porządek obrad najbliższej lub ostatniej sesji (z etykietami tematów), 8 ostatnich nagrań, link do transmisji na żywo oraz dla każdego radnego: obecność, udział w głosowaniach imiennych, głosy za/przeciw/wstrzymane i wypowiedzi (same liczby, bez rankingu). Widać je w zakładce Rada.
- Cotygodniowa aktualizacja (WebFetch tej domeny jest odrzucany, działa tylko przeglądarka): 1) otwórz https://kobylka.esesja.pl/ w przeglądarce, 2) uruchom `scripts/esesja_pobierz.js` (zwraca JSON), zapisz wynik jako `scripts/esesja_surowe_RRRR-MM-DD.json`, 3) `python3 scripts/esesja_scal.py scripts/esesja_surowe_RRRR-MM-DD.json esesja.json`, 4) podnieś wersję w `sw.js`.
- Pobieramy tylko ścieżki dozwolone w robots.txt eSesji (strony, nie `/pobierz/`, `/posiedzenie/*/materialy/`, `/api/`). Dokumentów PDF (np. pytań mieszkańców z odpowiedziami UM) nie scrapujemy: potrzebna zgoda miasta lub eSesji.
- Rejestr uchwał na portalu jest pusty (0 uchwał), uchwały są w BIP. Wykonanie budżetu za 2025 jest na `kobylka.esesja.pl/budzet-miasta` (dochody 217,05 mln zł, wydatki 225,52 mln zł).

## Adres publiczny: https://chiawiem.pl/stacja-kobylka/
Od 15.11.2026 aplikacja jest udostępniana pod adresem chiawiem.pl/stacja-kobylka/ (kopia plików w repo `lechur/chiawiem`, folder `stacja-kobylka/`; wdrożenie na Hostinger następuje po pushu do `main`). Ten folder pozostaje źródłem. Po KAŻDEJ zmianie (także cotygodniowej aktualizacji danych) skopiuj pliki do `chiawiem/stacja-kobylka/` (bez `scripts/` i `README.md`, zachowaj tamtejszy `.htaccess`) i wypchnij oba repozytoria. Stary adres lechur.github.io/wehikul-czasu/kobylka/ działa dalej (zainstalowane ikony), ale w postach i kodzie QR podajemy nowy.

## Moja okolica w liczbach (okolica.json)
- Widok `#okolica` liczy w telefonie, ile przystanków, placów zabaw, latarni, ławek, przejść, sklepów, aptek, szkół itd. jest w promieniu 300/500/1000 m od wybranej ulicy (środek ulicy z `ulice_geo.json`) albo od położenia GPS (nigdzie niewysyłanego), i porównuje to z medianą dla środków wszystkich ulic Kobyłki. Przy brakach przycisk „Zapytaj radnego”.
- Dane: `okolica.json` z OpenStreetMap (ODbL, © autorzy OpenStreetMap), generuje je `scripts/okolica_osm.py` (Overpass API). Co poniedziałek robi to workflow `.github/workflows/okolica.yml` i zapisuje plik na `main`; można też uruchomić ręcznie (Actions → „Okolica (OpenStreetMap)” → Run workflow). Skrypt nie zapisuje nic, gdy odpowiedź jest podejrzanie mała.
- Wpis „Moja okolica w liczbach” w menu pokazuje się dopiero, gdy `okolica.json` istnieje. Plik nie jest w `CORE` w `sw.js` (service worker i tak buforuje go przy pierwszym użyciu).
- W cotygodniowej kontroli: skopiuj `okolica.json` razem z resztą plików do `chiawiem/stacja-kobylka/`.
