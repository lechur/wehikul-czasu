"""Aktualizuje pociągi KM (R6, R61/62, R92) w rozklady/<gmina>.json i kobylka/komunikacja.json.

Kroki: strona KM (kategoria „Tabele rozkładów jazdy”) -> bieżąca strona rozkładu -> PDF-y linii
-> parser rail.py -> podmiana tylko sekcji „pociagi” (linie autobusowe zostają bez zmian).

Użycie (z katalogu głównego repo):
  python3 rozklady/_skrypty/km_aktualizuj.py            # pobierz, sprawdź, zaktualizuj gdy coś się zmieniło
  python3 rozklady/_skrypty/km_aktualizuj.py --wymus    # przelicz nawet bez zmian w PDF-ach

Kod wyjścia: 0 = OK (zaktualizowano albo bez zmian), 1 = błąd (np. zmienił się układ strony lub PDF).
Stan ostatniej aktualizacji: rozklady/_skrypty/km_stan.json.
"""
import datetime as dt, glob, hashlib, html, json, os, re, subprocess, sys, tempfile, urllib.parse, urllib.request

KORZEN = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
ROZKLADY = os.path.join(KORZEN, 'rozklady')
KOBYLKA = os.path.join(KORZEN, 'kobylka', 'komunikacja.json')
STAN = os.path.join(ROZKLADY, '_skrypty', 'km_stan.json')
RAIL = os.path.join(ROZKLADY, '_skrypty', 'rail.py')
BAZA = 'https://www.mazowieckie.com.pl'
KATEGORIA = BAZA + '/pl/kategoria/tabele-rozkladow-jazdy'
# linia w danych -> początek nazwy pliku PDF na stronie KM
LINIE = {'R6': 'R6 Warszawa', 'R61': 'R61_62', 'R92': 'R92'}
NAZWY_LINII = {'R6': 'R6 Warszawa – Czyżew', 'R61': 'R61/62 Tłuszcz – Szczytno', 'R92': 'R92 Legionowo – Tłuszcz'}
RZ = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7, 'VIII': 8, 'IX': 9, 'X': 10, 'XI': 11, 'XII': 12}
MIES = ['', 'stycznia', 'lutego', 'marca', 'kwietnia', 'maja', 'czerwca', 'lipca', 'sierpnia', 'września',
        'października', 'listopada', 'grudnia']
UA = {'User-Agent': 'Mozilla/5.0 (rozklady-powiat; aktualizacja danych)'}


def pobierz(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def okres(nazwa, dzis):
    """Z nazwy pliku, np. 'R6 Warszawa-Czyżew 13 XII 2026r-13 III 2027r (16 XII).pdf', odczytaj (od, do)."""
    n = re.sub(r'\(.*?\)', '', nazwa)
    m = re.search(r'(\d{1,2})\s*([IVX]+)\s*(\d{4})?r?\.?\s*-\s*(\d{1,2})\s*([IVX]+)\s*(\d{4})?', n)
    if not m:
        return None
    m1, m2 = RZ.get(m.group(2)), RZ.get(m.group(5))
    if not m1 or not m2:  # literówki KM, np. „13 XIII”
        m1 = m1 or 12
        m2 = m2 or 3
    y2 = int(m.group(6)) if m.group(6) else (int(m.group(3)) if m.group(3) else dzis.year + (1 if m2 < dzis.month - 6 else 0))
    y1 = int(m.group(3)) if m.group(3) else (y2 if m1 <= m2 else y2 - 1)
    return dt.date(y1, m1, int(m.group(1))), dt.date(y2, m2, int(m.group(4)))


def znajdz_pdf(dzis):
    """Zwraca (strona_rozkladu, {linia: (url, nazwa, od, do)}) dla okresu obejmującego dzień `dzis`."""
    kat = pobierz(KATEGORIA).decode('utf-8', 'replace')
    strony = sorted(set(re.findall(r'href="([^"]*/podstawowe-informacje/rozklad-jazdy-pociagow-km-wazny[^"]*)"', kat)))
    if not strony:
        raise RuntimeError('Nie znaleziono strony rozkładu w kategorii KM – zmienił się układ strony.')
    wynik, zrodlo = {}, None
    for s in strony:
        url = urllib.parse.urljoin(BAZA, s)
        tresc = pobierz(url).decode('utf-8', 'replace')
        for href in sorted(set(re.findall(r'href="([^"]+\.pdf)"', tresc))):
            nazwa = urllib.parse.unquote(href).split('/')[-1]
            for linia, pref in LINIE.items():
                if not nazwa.startswith(pref):
                    continue
                o = okres(nazwa, dzis)
                if not o or not (o[0] <= dzis <= o[1]):
                    continue
                stary = wynik.get(linia)
                if not stary or o[0] > stary[2]:  # nowszy wariant okresu wygrywa
                    wynik[linia] = (urllib.parse.urljoin(BAZA, href), nazwa, o[0], o[1])
                    zrodlo = url
    return zrodlo, wynik


def data_pl(d, rok=True):
    return f'{d.day} {MIES[d.month]}' + (f' {d.year}' if rok else '')


def zakres_pl(od, do):
    return f'{data_pl(od, od.year != do.year)} – {data_pl(do)}'


def main():
    wymus = '--wymus' in sys.argv
    dzis = dt.date.today()
    stan = json.load(open(STAN)) if os.path.exists(STAN) else {}
    zrodlo, pdfy = znajdz_pdf(dzis)
    braki = [l for l in LINIE if l not in pdfy]
    if braki:
        raise RuntimeError(f'Brak PDF dla linii {braki} na dzień {dzis} – sprawdź stronę KM.')

    tmp = tempfile.mkdtemp()
    sumy, dane = {}, {}
    for linia, (url, nazwa, od, do) in pdfy.items():
        pdf = os.path.join(tmp, linia + '.pdf')
        open(pdf, 'wb').write(pobierz(url))
        sumy[linia] = hashlib.sha256(open(pdf, 'rb').read()).hexdigest()
    zmiana = wymus or any(stan.get('pdf', {}).get(l, {}).get('sha256') != sumy[l] for l in LINIE)
    # okno dat liczymy od dziś, więc przelicz też raz w tygodniu, by listy „daty” nie zawierały przeszłości
    if not zmiana and stan.get('przeliczono') and (dzis - dt.date.fromisoformat(stan['przeliczono'])).days < 7:
        print('Bez zmian w PDF-ach KM.')
        return 0

    for linia, (url, nazwa, od, do) in pdfy.items():
        wyj = os.path.join(tmp, linia + '.json')
        subprocess.run([sys.executable, RAIL, os.path.join(tmp, linia + '.pdf'), wyj,
                        max(od, dzis).isoformat(), do.isoformat()], check=True, stdout=subprocess.DEVNULL)
        dane[linia] = json.load(open(wyj))

    # bezpiecznik: stacje i liczba kursów nie mogą spaść drastycznie względem obecnych danych
    pliki = sorted(f for f in glob.glob(os.path.join(ROZKLADY, '*.json')) if not f.endswith('index.json'))
    zmienione = []
    for f in pliki:
        D = json.load(open(f))
        P = D.get('pociagi') or {}
        stare = P.get('stacje') or {}
        if not stare:
            continue
        nowe = {}
        for st in stare:
            s = {}
            for linia, R in dane.items():
                for kk, tt in (R.get(st) or {}).items():
                    for d, L in tt.items():
                        s.setdefault(kk, {}).setdefault(d, []).extend(dict(x, linia=linia) for x in L)
            for kk in s:
                for d in s[kk]:
                    s[kk][d].sort(key=lambda x: x['g'])
            nowe[st] = s
        for st in stare:
            n_st = sum(len(v) for kk in stare[st].values() for v in kk.values())
            n_nw = sum(len(v) for kk in nowe[st].values() for v in kk.values())
            if n_nw < 0.6 * n_st:
                raise RuntimeError(f'{os.path.basename(f)}: stacja {st} – {n_nw} kursów zamiast ok. {n_st}. Parser mógł źle odczytać PDF.')
        uzyte = sorted({x['linia'] for s in nowe.values() for kk in s.values() for L in kk.values() for x in L})
        P['stacje'] = nowe
        P['wazny'] = ', '.join(f'{zakres_pl(pdfy[l][2], pdfy[l][3])} ({l})' for l in uzyte)
        P['zrodlo'] = zrodlo
        P['stan'] = dzis.isoformat()
        D['pociagi'] = P
        if 'zrodla' in D:
            D['zrodla']['KM'] = zrodlo
        json.dump(D, open(f, 'w'), ensure_ascii=False, separators=(',', ':'))
        zmienione.append(os.path.basename(f))

    # aplikacja Moja Kobyłka (format bez pola „linia”)
    K = json.load(open(KOBYLKA))
    P = K['pociagi']
    for st in P['stacje']:
        nowe = dane['R6'].get(st)
        if not nowe:
            raise RuntimeError(f'komunikacja.json: brak stacji {st} w nowym R6.')
        P['stacje'][st] = nowe
    od, do = pdfy['R6'][2], pdfy['R6'][3]
    P['wazny'] = zakres_pl(od, do)
    P['zrodlo'] = zrodlo
    P['zrodlo_pdf'] = f'Koleje Mazowieckie, rozkład linii {NAZWY_LINII["R6"]} (PDF), ważny {od.day}.{list(RZ)[od.month-1]}.{od.year}–{do.day}.{list(RZ)[do.month-1]}.{do.year}'
    P['stan'] = dzis.isoformat()
    json.dump(K, open(KOBYLKA, 'w'), ensure_ascii=False, separators=(',', ':'))
    zmienione.append('kobylka/komunikacja.json')

    stan = {'przeliczono': dzis.isoformat(), 'strona': zrodlo,
            'pdf': {l: {'plik': pdfy[l][1], 'url': pdfy[l][0], 'od': pdfy[l][2].isoformat(), 'do': pdfy[l][3].isoformat(),
                        'sha256': sumy[l]} for l in LINIE}}
    json.dump(stan, open(STAN, 'w'), ensure_ascii=False, indent=1)
    print('Zaktualizowano:', ', '.join(zmienione))
    for l in LINIE:
        print(f'  {l}: {pdfy[l][1]}')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:
        print('BŁĄD:', e, file=sys.stderr)
        sys.exit(1)
