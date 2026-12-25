"""Linie gminne Radzymina (R1…R40) z PDF-ów na radzymin.pl -> rozklady/radzymin.json.

Pobiera stronę „Aktualne rozkłady jazdy gminnej komunikacji”, wszystkie PDF-y linii, parsuje je
(funkcja parse z radzymin.py) i podmienia linie grupy „Komunikacja gminna Radzymin”.
Współrzędne przystanków: z dotychczasowych danych, a dla nowych – z przystanków GTFS ZTM o tej samej nazwie.

Użycie (z katalogu głównego repo):
  python3 rozklady/_skrypty/radzymin_aktualizuj.py [--sprawdz] [--gtfs ścieżka/warsaw.zip]
  --sprawdz  tylko porównaj PDF-y ze stanem w radzymin_stan.json i zakończ kodem 3, gdy są nowe PDF-y.
Kod wyjścia: 0 = OK / bez zmian, 1 = błąd, 3 = (tylko --sprawdz) są nowe rozkłady do przeliczenia.
"""
import csv, datetime as dt, hashlib, io, json, math, os, re, sys, tempfile, unicodedata, urllib.request, zipfile

sys.path.insert(0, os.path.dirname(__file__))
KORZEN = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
PLIK = os.path.join(KORZEN, 'rozklady', 'radzymin.json')
STAN = os.path.join(KORZEN, 'rozklady', '_skrypty', 'radzymin_stan.json')
GMINY = os.path.join(KORZEN, 'wtyczki', 'zycie-dziki', 'api', 'gminy.json')
STRONA = 'https://radzymin.pl/1246/aktualne-rozklady-jazdy-gminnej-komunikacji.html'
GRUPA = 'Komunikacja gminna Radzymin'
DNI = ('robocze', 'sobota', 'niedziela')
DZ = {'dr': 'robocze', 'pp': 'robocze', 'sb': 'sobota', 'sob': 'sobota', 'nd': 'niedziela'}
UA = {'User-Agent': 'Mozilla/5.0 (rozklady-powiat; aktualizacja danych)'}
G = json.load(open(GMINY))


def pobierz(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def norm(s):
    s = unicodedata.normalize('NFKD', s.lower()).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def dist(a, b):
    return math.hypot((a[0] - b[0]) * 111000, (a[1] - b[1]) * 68000)


def pip(lat, lon, poly):
    ins = False
    for ring in (poly if isinstance(poly[0][0], list) else [poly]):
        n = len(ring)
        for i in range(n):
            a, b = ring[i], ring[(i + 1) % n]
            if (a[1] > lon) != (b[1] > lon) and lat < (b[0] - a[0]) * (lon - a[1]) / (b[1] - a[1] + 1e-12) + a[0]:
                ins = not ins
    return ins


def gmina_of(lat, lon):
    for k, g in G.items():
        if pip(lat, lon, g['p']):
            return k
    return None


def czysc(n):
    n = re.sub(r'\s+', ' ', n).strip()
    return re.sub(r'(\s+(\d\d|nż|NŻ))+$', '', n)


def lista_pdf():
    html = pobierz(STRONA).decode('utf-8', 'replace')
    out = {}
    for m in re.finditer(r'(https://radzymin\.pl/download/attachment/\d+/rozklad_linia_([a-z0-9]+)_([a-z]+)\.pdf)(\?v=\d+)?', html):
        ln, dz = m.group(2).upper(), DZ.get(m.group(3))
        if dz:
            out[(ln, dz)] = m.group(1) + (m.group(4) or '')
    if len(out) < 5:
        raise RuntimeError('Na stronie Radzymina nie znaleziono PDF-ów linii – zmienił się układ strony.')
    return out


def wspolrzedne(gtfs):
    """nazwa (znormalizowana) -> (lat, lon) z dotychczasowych danych i z GTFS ZTM."""
    W = {}
    D = json.load(open(PLIK))
    for L in D['linie']:
        for k in L['kierunki']:
            for p in k['przystanki']:
                if 'lat' in p:
                    W.setdefault(norm(czysc(p['nazwa'])), (p['lat'], p['lon']))
    if gtfs:
        z = zipfile.ZipFile(gtfs)
        grupy = {}
        for r in csv.DictReader(io.TextIOWrapper(z.open('stops.txt'), encoding='utf-8-sig')):
            nazwa = (r.get('town_name') or '') + ', ' + (r.get('stop_name_stem') or r['stop_name'])
            grupy.setdefault(norm(nazwa), []).append((float(r['stop_lat']), float(r['stop_lon'])))
        for k, cc in grupy.items():
            if k not in W and max(dist(cc[0], c) for c in cc) < 600:
                W[k] = (round(sum(c[0] for c in cc) / len(cc), 5), round(sum(c[1] for c in cc) / len(cc), 5))
    return W


def dopasuj(base, inne):
    """Indeksy przystanków listy `inne` w liście `base` (po nazwach, po kolei)."""
    out, j = [], 0
    for n, _ in inne:
        k = next((i for i in range(j, len(base)) if base[i] == n), None)
        out.append(k)
        if k is not None:
            j = k + 1
    return out


def main():
    sprawdz = '--sprawdz' in sys.argv
    gtfs = sys.argv[sys.argv.index('--gtfs') + 1] if '--gtfs' in sys.argv else None
    pdfy = lista_pdf()
    stan = json.load(open(STAN)) if os.path.exists(STAN) else {}
    tmp = tempfile.mkdtemp()
    sumy = {}
    for (ln, dz), url in pdfy.items():
        f = os.path.join(tmp, f'{ln}-{dz}.pdf')
        open(f, 'wb').write(pobierz(url))
        sumy[f'{ln}-{dz}'] = hashlib.sha256(open(f, 'rb').read()).hexdigest()
    if stan.get('sha256') == sumy:
        print('Radzymin: bez zmian.')
        return 0
    if sprawdz:
        print('Radzymin: są nowe rozkłady:', ', '.join(sorted(k for k in sumy if stan.get('sha256', {}).get(k) != sumy[k])))
        return 3

    import logging
    logging.getLogger('pdfminer').setLevel(logging.ERROR)
    from radzymin import parse  # noqa: E402  (parser PDF)
    dane = {}
    for (ln, dz) in pdfy:
        lin, waz, cols, stops = parse(os.path.join(tmp, f'{ln}-{dz}.pdf'))
        stops = [(czysc(n), t) for n, t in stops if not re.search(r'Przystanek|brygady|↓', n)]
        if stops:
            dane.setdefault(ln, {})[dz] = {'wazny_od': waz, 'stops': stops}

    W = wspolrzedne(gtfs)
    D = json.load(open(PLIK))
    wsp = (D.get('pociagi') or {}).get('wsp') or {}
    stare = {L['id'] for L in D['linie'] if L['grupa'] == GRUPA}
    nowe = []
    for ln in sorted(dane, key=lambda x: (len(x), x)):
        dd = dane[ln]
        dz0 = next(d for d in DNI if d in dd)
        base = [n for n, _ in dd[dz0]['stops']]
        czasy = {str(i): {d: [] for d in DNI} for i in range(len(base))}
        for d, v in dd.items():
            for (n, t), i in zip(v['stops'], dopasuj(base, v['stops'])):
                if i is not None:
                    czasy[str(i)][d] = sorted(x for x in t if x)
        prz = []
        for n in base:
            p = {'nazwa': n, 'slupek': ''}
            c = W.get(norm(n))
            if c:
                p['lat'], p['lon'] = c
                g = gmina_of(*c)
                if g:
                    p['gm'] = g
            else:
                p['gm'] = 'radzymin'
            p['wg'] = 1 if p.get('gm') == 'radzymin' else 0
            prz.append(p)
        best = {}
        for i, p in enumerate(prz):
            if 'lat' not in p:
                continue
            for s, c in wsp.items():
                d_ = dist((p['lat'], p['lon']), c)
                if d_ < 450 and (s not in best or d_ < best[s][1]):
                    best[s] = (i, d_)
        k = {'do': base[-1], 'przystanki': prz, 'odjazdy': {d: czasy['0'][d] for d in DNI}, 'czasy': czasy,
             'stacje': [{'i': i, 'stacja': s, 'm': round(d_)} for s, (i, d_) in best.items()]}
        dni = '/'.join({'robocze': 'pn–pt', 'sobota': 'sob', 'niedziela': 'nd'}[d] for d in DNI if d in dd)
        waz = dd[dz0]['wazny_od']
        try:
            waz = dt.datetime.strptime(waz, '%d.%m.%Y').date().isoformat()
        except ValueError:
            pass
        nowe.append({'id': ln, 'grupa': GRUPA, 'opis': base[0] + ' – ' + base[-1] + ' (' + dni + ')', 'wazny_od': waz,
                     'url': STRONA, 'kierunki': [k]})
    znikly = stare - {L['id'] for L in nowe}
    if len(znikly) > 2:
        raise RuntimeError(f'Radzymin: zniknęło za dużo linii {sorted(znikly)} – sprawdź PDF-y.')
    reszta = [L for L in D['linie'] if L['grupa'] != GRUPA]
    kol = {'ZTM Warszawa': 0, 'Ząbkowska Komunikacja Miejska': 1, GRUPA: 1, 'Linie powiatowe': 2}
    D['linie'] = sorted(reszta + nowe, key=lambda L: (kol.get(L['grupa'], 3), len(L['id']), L['id']))
    json.dump(D, open(PLIK, 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump({'przeliczono': dt.date.today().isoformat(), 'sha256': sumy}, open(STAN, 'w'), ensure_ascii=False, indent=1)
    for L in nowe:
        k = L['kierunki'][0]
        print(L['id'], L['wazny_od'], len(k['przystanki']), 'przyst.', {d: len(v) for d, v in k['odjazdy'].items()},
              'wsp', sum('lat' in p for p in k['przystanki']))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:
        print('BŁĄD:', e, file=sys.stderr)
        sys.exit(1)
