"""Linie ZTM Warszawa w gminach powiatu wołomińskiego – z GTFS (https://mkuran.pl/gtfs/warsaw.zip).

Podmienia linie grupy „ZTM Warszawa” w rozklady/<gmina>.json oraz linie L w kobylka/komunikacja.json.
Pozostałe linie (powiat, Radzymin, Ząbki) i pociągi zostają bez zmian.

Użycie (z katalogu głównego repo):
  python3 rozklady/_skrypty/ztm_gtfs.py [ścieżka/warsaw.zip]   # bez ścieżki pobiera GTFS
Kod wyjścia: 0 = OK, 1 = błąd (nic nie zapisano).
"""
import copy, csv, datetime as dt, io, json, math, os, re, statistics, sys, tempfile, unicodedata, urllib.request, zipfile
from collections import Counter, defaultdict

KORZEN = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
ROZKLADY = os.path.join(KORZEN, 'rozklady')
KOBYLKA = os.path.join(KORZEN, 'kobylka', 'komunikacja.json')
GMINY = os.path.join(KORZEN, 'wtyczki', 'zycie-dziki', 'api', 'gminy.json')
GTFS_URL = 'https://mkuran.pl/gtfs/warsaw.zip'
DNI = ('robocze', 'sobota', 'niedziela')
KOLEJNOSC = {'ZTM Warszawa': 0, 'Ząbkowska Komunikacja Miejska': 1, 'Komunikacja gminna Radzymin': 1, 'Linie powiatowe': 2}
csv.field_size_limit(10 ** 7)

G = json.load(open(GMINY))


def pip(lat, lon, poly):
    ins = False
    for ring in (poly if isinstance(poly[0][0], list) else [poly]):
        n = len(ring)
        for i in range(n):
            a, b = ring[i], ring[(i + 1) % n]
            if (a[1] > lon) != (b[1] > lon) and lat < (b[0] - a[0]) * (lon - a[1]) / (b[1] - a[1] + 1e-12) + a[0]:
                ins = not ins
    return ins


LAT0 = min(min(p[0] for p in (g['p'] if not isinstance(g['p'][0][0], list) else sum(g['p'], []))) for g in G.values())
LAT1 = max(max(p[0] for p in (g['p'] if not isinstance(g['p'][0][0], list) else sum(g['p'], []))) for g in G.values())
LON0 = min(min(p[1] for p in (g['p'] if not isinstance(g['p'][0][0], list) else sum(g['p'], []))) for g in G.values())
LON1 = max(max(p[1] for p in (g['p'] if not isinstance(g['p'][0][0], list) else sum(g['p'], []))) for g in G.values())


def gmina_of(lat, lon):
    if not (LAT0 <= lat <= LAT1 and LON0 <= lon <= LON1):
        return None
    for k, g in G.items():
        if pip(lat, lon, g['p']):
            return k
    return None


def norm(s):
    s = unicodedata.normalize('NFKD', s.lower()).encode('ascii', 'ignore').decode()
    s = re.sub(r'\b(ul|al|pl|os)\.?\s', '', s)
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def dist(a, b):
    return math.hypot((a[0] - b[0]) * 111000, (a[1] - b[1]) * 68000)


def czytaj(z, nazwa):
    return csv.DictReader(io.TextIOWrapper(z.open(nazwa), encoding='utf-8-sig'))


def hhmm(t):
    h, m, *_ = t.split(':')
    h = int(h) % 24
    return '%02d:%s' % (h, m)


def minuty(t):
    h, m, *_ = t.split(':')
    return int(h) * 60 + int(m)


def wybierz_daty(z):
    """Dla każdego typu dnia: data z najbliższych 30 dni z największą liczbą kursów (= zwykły rozkład, nie świąteczny)."""
    serw = defaultdict(set)
    for r in czytaj(z, 'calendar_dates.txt'):
        if r['exception_type'] == '1':
            serw[r['date']].add(r['service_id'])
    ile = Counter(r['service_id'] for r in czytaj(z, 'trips.txt'))
    jutro = dt.date.today() + dt.timedelta(1)
    daty, naj = {}, {}
    for i in range(30):
        d = jutro + dt.timedelta(i)
        s = serw.get(d.strftime('%Y%m%d'), set())
        if not s:
            continue
        wd = d.isoweekday()
        kody = {re.sub(r'^\d{4}-\d\d-\d\d:', '', x)[:2] for x in s}
        if wd <= 5 and (wd in (1, 5) or 'Pc' not in kody or kody & {'Pt', 'Sb', 'Nd'}):  # typowy wtorek–czwartek (rozkład „Pc”), nie dni świąteczne
            continue
        if wd == 6 and 'Sb' not in kody:
            continue
        dzien = 'robocze' if wd <= 5 else ('sobota' if wd == 6 else 'niedziela')
        n = sum(ile[x] for x in s)
        if n > naj.get(dzien, 0):
            naj[dzien], daty[dzien] = n, d
    if len(daty) < 3:
        raise RuntimeError(f'GTFS: nie znaleziono dat dla {set(DNI) - set(daty)}')
    return daty, {dzien: serw[d.strftime('%Y%m%d')] for dzien, d in daty.items()}


def main():
    sciezka = sys.argv[1] if len(sys.argv) > 1 else None
    if not sciezka:
        sciezka = os.path.join(tempfile.mkdtemp(), 'warsaw.zip')
        # serwer odrzuca domyślny User-Agent Pythona (403)
        req = urllib.request.Request(GTFS_URL, headers={'User-Agent': 'Mozilla/5.0 (rozklady-powiat; aktualizacja danych)'})
        with urllib.request.urlopen(req, timeout=300) as r, open(sciezka, 'wb') as f:
            while True:
                blok = r.read(1 << 20)
                if not blok:
                    break
                f.write(blok)
    z = zipfile.ZipFile(sciezka)
    feed = next(czytaj(z, 'feed_info.txt'))
    daty, serwisy = wybierz_daty(z)
    print('GTFS', feed.get('feed_version'), '| daty:', {k: v.isoformat() for k, v in daty.items()})

    przystanki = {}
    for r in czytaj(z, 'stops.txt'):
        lat, lon = float(r['stop_lat']), float(r['stop_lon'])
        nazwa = re.sub(r'\s+-\s+', '-', r.get('stop_name_stem') or r['stop_name'])
        przystanki[r['stop_id']] = {'nazwa': nazwa, 'slupek': r['stop_code'] or '', 'lat': round(lat, 5), 'lon': round(lon, 5),
                                   'gm': gmina_of(lat, lon)}
    w_powiecie = {s for s, p in przystanki.items() if p['gm']}

    linie = {}
    for r in czytaj(z, 'routes.txt'):
        if r['route_type'] == '3' and not r['route_short_name'].startswith('N'):
            linie[r['route_id']] = r['route_short_name']

    kurs = {}  # trip_id -> (linia, kierunek, dzień)
    for r in czytaj(z, 'trips.txt'):
        if r['route_id'] not in linie:
            continue
        for dzien, s in serwisy.items():
            if r['service_id'] in s:
                kurs[r['trip_id']] = (linie[r['route_id']], r['direction_id'], dzien)

    # przebieg 1: kursy dotykające powiatu
    dotyka = set()
    for r in czytaj(z, 'stop_times.txt'):
        if r['stop_id'] in w_powiecie and r['trip_id'] in kurs:
            dotyka.add(r['trip_id'])
    linie_pow = {kurs[t][0] for t in dotyka}
    # przebieg 2: pełne przebiegi wszystkich kursów tych linii (także części poza powiatem)
    przebieg = defaultdict(list)
    for r in czytaj(z, 'stop_times.txt'):
        k = kurs.get(r['trip_id'])
        if k and k[0] in linie_pow:
            przebieg[r['trip_id']].append((int(r['stop_sequence']), r['stop_id'], r['departure_time'] or r['arrival_time']))
    print('linie w powiecie:', ' '.join(sorted(linie_pow, key=lambda x: (len(x), x))))

    POPRZEDNI = {}
    for f in os.listdir(ROZKLADY):
        if f.endswith('.json') and f != 'index.json':
            for L in json.load(open(os.path.join(ROZKLADY, f)))['linie']:
                if L['grupa'] == 'ZTM Warszawa' and L['kierunki']:
                    POPRZEDNI[L['id']] = L['kierunki'][0]['do']
    wynik = {}
    for ln in linie_pow:
        kier = []
        for kd in ('0', '1'):
            tr = [(t, sorted(v)) for t, v in przebieg.items() if kurs[t][0] == ln and kurs[t][1] == kd]
            if not tr:
                continue
            # wariant główny: najczęstszy przebieg w dni robocze (albo w ogóle)
            wz = Counter(tuple(s for _, s, _ in v) for t, v in tr if kurs[t][2] == 'robocze') or Counter(tuple(s for _, s, _ in v) for t, v in tr)
            glowny = list(wz.most_common(1)[0][0])
            idx = {s: i for i, s in enumerate(glowny)}
            czasy = defaultdict(lambda: {d: [] for d in DNI})
            offs = defaultdict(list)
            for t, v in tr:
                d = kurs[t][2]
                t0 = None
                for _, s, tt in v:
                    if s in idx:
                        czasy[idx[s]][d].append(tt)
                if tuple(s for _, s, _ in v) == tuple(glowny):
                    t0 = minuty(v[0][2])
                    for i, (_, s, tt) in enumerate(v):
                        offs[i].append(minuty(tt) - t0)
            for i in czasy:
                for d in DNI:
                    czasy[i][d] = [hhmm(x) for x in sorted(czasy[i][d], key=minuty)]
            prz = [{k: v for k, v in przystanki[s].items() if k != 'gm' or v} for s in glowny]
            for p, s in zip(prz, glowny):
                p.pop('gm', None)
                if przystanki[s]['gm']:
                    p['gm'] = przystanki[s]['gm']
            mi = [round(statistics.median(offs[i])) if offs[i] else None for i in range(len(glowny))]
            n = len(glowny)
            kier.append({'do': prz[-1]['nazwa'], 'przystanki': prz, 'minuty': mi,
                         'odjazdy': {d: czasy[0][d] for d in DNI},
                         'czasy': {str(i): czasy[i] for i in range(1, n - 1) if any(czasy[i][d] for d in DNI)}})
        if not kier:
            continue
        if ln in POPRZEDNI and len(kier) == 2 and kier[1]['do'] == POPRZEDNI[ln]:
            kier.reverse()
        p0 = kier[0]['przystanki']
        wynik[ln] = {'id': ln, 'grupa': 'ZTM Warszawa', 'opis': p0[0]['nazwa'] + ' – ' + p0[-1]['nazwa'],
                     'url': 'https://www.wtp.waw.pl/rozklady-jazdy/?wtp_md=3&wtp_ln=' + ln, 'kierunki': kier}

    # bezpiecznik: linie, które były, nie mogą zniknąć hurtem
    pliki = sorted(f for f in os.listdir(ROZKLADY) if f.endswith('.json') and f != 'index.json')
    stare = set()
    for f in pliki:
        stare |= {L['id'] for L in json.load(open(os.path.join(ROZKLADY, f)))['linie'] if L['grupa'] == 'ZTM Warszawa'}
    znikly = stare - set(wynik)
    if len(znikly) > max(2, len(stare) // 5):
        raise RuntimeError(f'Zniknęło za dużo linii ZTM: {sorted(znikly)} – sprawdź GTFS.')
    for ln, L in wynik.items():
        n = sum(len(L['kierunki'][0]['odjazdy'][d]) for d in DNI)
        if n == 0:
            raise RuntimeError(f'Linia {ln}: brak odjazdów w wybranych dniach.')

    stan = dt.date.today().isoformat()
    for f in pliki:
        sc = os.path.join(ROZKLADY, f)
        D = json.load(open(sc))
        gm = D['gmina']
        wsp = (D.get('pociagi') or {}).get('wsp') or {}
        nowe = []
        for ln, L in wynik.items():
            if not any(p.get('gm') == gm for k in L['kierunki'] for p in k['przystanki']):
                continue
            L = copy.deepcopy(L)
            for k in L['kierunki']:
                for p in k['przystanki']:
                    p['wg'] = 1 if p.get('gm') == gm else 0
                best = {}
                for i, p in enumerate(k['przystanki']):
                    for s, c in wsp.items():
                        dd = dist((p['lat'], p['lon']), c)
                        if dd < 450 and (s not in best or dd < best[s][1]):
                            best[s] = (i, dd)
                k['stacje'] = [{'i': i, 'stacja': s, 'm': round(dd)} for s, (i, dd) in best.items()]
            nowe.append(L)
        reszta = [L for L in D['linie'] if L['grupa'] != 'ZTM Warszawa']
        linie_nowe = sorted(reszta + nowe, key=lambda L: (KOLEJNOSC.get(L['grupa'], 3), len(L['id']), L['id']))
        if json.dumps(linie_nowe, sort_keys=True) == json.dumps(D['linie'], sort_keys=True):
            print(f, 'ZTM: bez zmian')
            continue
        D['linie'] = linie_nowe
        D['stan'] = stan
        D.setdefault('zrodla', {})['ZTM'] = 'https://www.wtp.waw.pl/rozklady-jazdy/ (dane GTFS: mkuran.pl/gtfs)'
        json.dump(D, open(sc, 'w'), ensure_ascii=False, separators=(',', ':'))
        print(f, 'ZTM:', ' '.join(L['id'] for L in nowe))

    # aplikacja Kobyłki: te same linie (bez pól gm/wg), z polem wazny_od
    K = json.load(open(KOBYLKA))
    R = {L['id']: L for L in json.load(open(os.path.join(ROZKLADY, 'kobylka.json')))['linie']}
    nowe = []
    for L in K['linie']:
        if L['id'] not in R:
            raise RuntimeError(f'komunikacja.json: brak linii {L["id"]} w nowych danych.')
        N = copy.deepcopy(R[L['id']])
        for k in N['kierunki']:
            for p in k['przystanki']:
                p.pop('gm', None); p.pop('wg', None)
            k['wazny_od'] = stan
        nowe.append({'id': N['id'], 'opis': N['opis'], 'url': N['url'], 'kierunki': N['kierunki']})
    stare_k = [{**L, 'kierunki': [{x: v for x, v in k.items() if x != 'wazny_od'} for k in L['kierunki']]} for L in K['linie']]
    nowe_k = [{**L, 'kierunki': [{x: v for x, v in k.items() if x != 'wazny_od'} for k in L['kierunki']]} for L in nowe]
    if json.dumps(stare_k, sort_keys=True) == json.dumps(nowe_k, sort_keys=True):
        print('kobylka/komunikacja.json: bez zmian')
        return 0
    K['linie'] = nowe
    K['stan'] = stan
    json.dump(K, open(KOBYLKA, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('kobylka/komunikacja.json:', ' '.join(L['id'] for L in nowe))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:
        print('BŁĄD:', e, file=sys.stderr)
        sys.exit(1)
