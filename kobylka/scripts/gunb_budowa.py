#!/usr/bin/env python3
"""Buduje kobylka/budowa.json z publicznych plików CSV rejestru GUNB (RWDZ).

Użycie:
  python3 scripts/gunb_budowa.py            # pobiera pliki z wyszukiwarka.gunb.gov.pl
  python3 scripts/gunb_budowa.py KATALOG    # używa pobranych wcześniej wynik_mazowieckie.zip i wynik_zgloszenia_2022_up.zip

Zasady (prywatność):
- Nie przenosimy nazwisk projektantów ani inwestorów prywatnych. Inwestor tylko, gdy to firma lub instytucja.
- Domy jednorodzinne i wszystko, co ich dotyczy (przyłącza, instalacje, rozbudowy, budynki gospodarcze,
  garaże): żadnych adresów ani działek. Nowe domy liczymy tylko zbiorczo na ulicę (pole "domy").
- Pozostałe inwestycje (sieci, drogi, bloki, usługi, hale, budynki publiczne, większe rozbiórki): z ulicą i działkami.

Położenie na mapie aplikacji (pole "xy", układ PUWG 1992 jak mapa.json; "xy_z" mówi, skąd):
  dzialka – środek działek z ULDK GUGiK (pamięć: scripts/dzialki_xy.json; ULDK bywa niedostępne spoza Polski),
  adres   – punkt adresowy OpenStreetMap (ulica i numer; pamięć: scripts/adresy_osm.json, odświeżana z Overpass),
  adres_dz – jw., ale adres tej samej działki wzięty z innych wpisów rejestru GUNB,
  sasiad  – mediana adresów działek o zbliżonych numerach w tym samym obrębie (orientacyjnie, zwykle 100–300 m),
  ulica   – środek ulicy z ulice_geo.json (orientacyjnie),
  obreb   – środek obrębu ewidencyjnego wyliczony z położeń innych wpisów (orientacyjnie).
Telefon mieszkańca nie łączy się z żadną z tych usług.
"""
import csv, io, json, re, sys, zipfile, datetime, pathlib, urllib.request, urllib.parse, collections, time

TERC = '1434011'            # Kobyłka (gmina miejska)
JEDN = '143401_1'
BAZA = 'https://wyszukiwarka.gunb.gov.pl/pliki_pobranie/'
PLIKI = {'poz': 'wynik_mazowieckie.zip', 'zgl': 'wynik_zgloszenia_2022_up.zip'}
MIESIECY = 12
here = pathlib.Path(__file__).resolve().parent.parent
csv.field_size_limit(10**8)

def wczytaj(nazwa, katalog):
    if katalog:
        dane = (pathlib.Path(katalog) / nazwa).read_bytes()
    else:
        req = urllib.request.Request(BAZA + nazwa, headers={'User-Agent': 'Mozilla/5.0 (Stacja Kobylka)'})
        dane = urllib.request.urlopen(req, timeout=600).read()
    z = zipfile.ZipFile(io.BytesIO(dane))
    with z.open(z.namelist()[0]) as f:
        r = csv.reader(io.TextIOWrapper(f, encoding='utf-8-sig', newline=''), delimiter=';')
        hdr = next(r)
        for row in r:
            d = dict(zip(hdr, row))
            j = d.get('jednosta_numer_ew') or d.get('jednostki_numer') or ''
            if d.get('terc', '').startswith(TERC) or j.startswith(JEDN):
                yield d

FIRMA = re.compile(r'(?i)\bsp\.|s\.a\.|spółk|sp\. ?k\.|gmina|miasto|urząd|powiat|skarb państwa|parafia|fundacja|stowarzysz|'
                   r'przedsiębiorstw|pge|orange|orlen|energa|enea|tauron|gazownictw|dystrybucj|wodociąg|zarząd dróg|'
                   r'ochotnicza straż|spółdzielnia|kościół|województwo|pkp|polskie')
PRYWATNE = re.compile(r'(?i)jednorodzin|gospodarcz|garaż|wiat[ay]\b|altan|ogrodzeni|basen|przydomow|szamb|zbiornik bezodpływ|'
                      r'budynku mieszkalnego\b(?!.*wielo)|mieszkalno-gospodarcz|letnisk|rekreacji indywidualnej')
KAT = [('rozbiorka', r'^rozbiórk'),
       ('bloki', r'wielorodzin|wielolokal'),
       ('publiczne', r'szkoł|przedszkol|żłob|ochotnicz\w* straż|\bOSP\b|kości|parafi|kaplic|sportow|boisk|hala sport|ośrodk|przychodn|urzęd|świetlic'),
       ('uslugi', r'usług|handl|biur|magazyn|\bhal[aię]\b|hali\b|produkc|hurtow|lecznic|warsztat|stacj\w* paliw|myjni|sklep|restaurac|hotel'),
       ('prad', r'elektroenerget|kablow|napięci|\bkV\b|\bSN\b|\bnN\b|stacj\w* transformator|oświetleni|fotowolt'),
       ('droga', r'\bdrog|\bulic[yę]\b|chodnik|ścieżk\w* rower|parking|skrzyżowan|\brond'),
       ('gaz', r'\bgaz'),
       ('wodkan', r'wodociąg|kanalizac|deszczow|\bwod[ny]|melioracyj|\brow[uy]?\b|\brów\b|pompown'),
       ('telekom', r'telekomunik|światłowod|teletechn|\bmaszt')]

def kategoria(opis, rodzaj=''):
    for tekst in (opis, rodzaj):
        for k, rx in KAT:
            if re.search(rx, tekst, re.I):
                return k
    return 'inne'
WAZNE = {'bloki', 'publiczne', 'uslugi', 'droga'}

def ulica(d):
    u = ' '.join(x.strip() for x in (d.get('ulica_dalej', ''), d.get('ulica', '')) if x.strip())
    return re.sub(r'\s+', ' ', u)

def czysc(t):
    return re.sub(r'\s+', ' ', t or '').strip().rstrip('.').strip()

CACHE = here / 'scripts' / 'dzialki_xy.json'
ADRESY = here / 'scripts' / 'adresy_osm.json'
OVERPASS = 'https://overpass-api.de/api/interpreter'

def puwg92(lat, lon):
    import math
    a = 6378137.0; f = 1 / 298.257222101; e2 = f * (2 - f); k0 = 0.9993; L0 = math.radians(19)
    fi = math.radians(lat); la = math.radians(lon) - L0
    n = f / (2 - f); A = a / (1 + n) * (1 + n * n / 4 + n ** 4 / 64)
    al = [n / 2 - 2 * n * n / 3 + 5 * n ** 3 / 16, 13 * n * n / 48 - 3 * n ** 3 / 5, 61 * n ** 3 / 240]
    e = math.sqrt(e2); t = math.sinh(math.atanh(math.sin(fi)) - e * math.atanh(e * math.sin(fi)))
    xi = math.atan(t / math.cos(la)); eta = math.atanh(math.sin(la) / math.sqrt(1 + t * t))
    x = xi + sum(al[j] * math.sin(2 * (j + 1) * xi) * math.cosh(2 * (j + 1) * eta) for j in range(3))
    y = eta + sum(al[j] * math.cos(2 * (j + 1) * xi) * math.sinh(2 * (j + 1) * eta) for j in range(3))
    return [round(500000 + k0 * A * y), round(-5300000 + k0 * A * x)]

def adresy_osm():
    """Punkty adresowe Kobyłki z OpenStreetMap. Przy błędzie zostaje poprzednia pamięć."""
    q = ('[out:json][timeout:120];area["name"="Kobyłka"]["boundary"="administrative"]["admin_level"="7"]->.a;'
         '(node["addr:housenumber"](area.a);way["addr:housenumber"](area.a););out center tags;')
    try:
        req = urllib.request.Request(OVERPASS, data=urllib.parse.urlencode({'data': q}).encode(), headers={'User-Agent': 'StacjaKobylka/1.0'})
        d = json.loads(urllib.request.urlopen(req, timeout=180).read())
        out = {}
        for el in d.get('elements', []):
            t = el.get('tags', {}); u = t.get('addr:street') or t.get('addr:place'); nr = t.get('addr:housenumber')
            c = el if 'lat' in el else el.get('center')
            if u and nr and c:
                out[f'{norm_ul(u)}|{nr.strip().upper()}'] = puwg92(c['lat'], c['lon'])
        if len(out) > 500:
            ADRESY.write_text(json.dumps(dict(sorted(out.items())), ensure_ascii=False, indent=0), encoding='utf-8')
            print('OSM: punktów adresowych', len(out), file=sys.stderr)
            return out
        print('OSM: za mało punktów', len(out), file=sys.stderr)
    except Exception as e:
        print('OSM błąd:', type(e).__name__, str(e)[:150], file=sys.stderr)
    try: return json.loads(ADRESY.read_text(encoding='utf-8'))
    except Exception: return {}

def norm_ul(u):
    return (u or '').replace('.', ' ').split()[-1].lower() if (u or '').strip() else ''

def nr_dom(nr):
    m = re.match(r'\s*(\d+[A-Za-z]?)', nr or '')
    return m.group(1).upper() if m else ''
MAKS_DZIALEK = 6   # środek z co najwyżej tylu działek jednego wpisu

def dzialka_xy(ob, nr, cache, stat):
    klucz = f'{JEDN}.{ob}.{nr}'
    if klucz in cache:
        return cache[klucz]
    if stat['bledy'] >= 3:          # usługa nie odpowiada – nie męczymy jej dalej
        return None
    url = 'https://uldk.gugik.gov.pl/?' + urllib.parse.urlencode({'request': 'GetParcelById', 'id': klucz, 'result': 'geom_wkt', 'srid': '2180'})
    try:
        t = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'StacjaKobylka/1.0'}), timeout=10).read().decode('utf-8', 'replace')
        stat['zapytania'] += 1; time.sleep(0.2)
    except Exception as e:
        stat['bledy'] += 1
        if stat['bledy'] == 1: print('ULDK błąd:', type(e).__name__, str(e)[:200], file=sys.stderr)
        return None
    if not t.strip().startswith('0'):
        cache[klucz] = None          # działki nie ma (np. po podziale) – zapamiętaj, żeby nie pytać co tydzień
        return None
    pkt = [(float(a), float(b)) for a, b in re.findall(r'(\d{5,7}\.?\d*) (\d{5,7}\.?\d*)', t)]
    if not pkt:
        cache[klucz] = None
        return None
    # ULDK w EPSG:2180 podaje „x y” = północ, wschód? Sprawdzamy zakresem: wschód Kobyłki ok. 640–660 tys., północ ok. 490–510 tys.
    e = sum(p[0] for p in pkt) / len(pkt); n = sum(p[1] for p in pkt) / len(pkt)
    if not (600000 < e < 700000):
        e, n = n, e
    cache[klucz] = [round(e), round(n)]
    return cache[klucz]

def ulica_xy(nazwa, UG):
    if not nazwa or not UG:
        return None
    ost = nazwa.split()[-1].lower()
    for k, pts in UG['ulice'].items():
        if k.split()[-1].lower() == ost and pts:
            p = sorted(pts)[len(pts) // 2]
            return [(UG['origin10m'][0] + p[0]) * 10, (UG['origin10m'][1] + p[1]) * 10]
    return None

def main():
    katalog = sys.argv[1] if len(sys.argv) > 1 else None
    dzis = datetime.date.today()
    od = (dzis.replace(day=1) - datetime.timedelta(days=365 * MIESIECY // 12 - 1)).replace(day=1).isoformat()
    grupy = collections.OrderedDict()
    domy = collections.Counter(); domy_razem = 0; pominiete = 0
    adr_dz = {}      # (obręb, działka) -> (ulica, numer) z dowolnego wpisu; tylko do ustalenia położenia, nie trafia do pliku
    for typ, nazwa in PLIKI.items():
        for d in wczytaj(nazwa, katalog):
            _ob, _dz, _u = (d.get('obreb_numer') or '').strip(), (d.get('numer_dzialki') or '').strip(), ulica(d)
            if _ob and _dz and _u:
                adr_dz.setdefault((_ob, _dz), (_u, nr_dom(d.get('nr_domu', ''))))
            data = (d.get('data_wplywu_wniosku') or d.get('data_wplywu_wniosku_do_urzedu') or '')[:10]
            if data < od:
                continue
            nr = d.get('numer_gunb') or d.get('numer_ewidencyjny_system')
            opis = czysc(d.get('nazwa_zam_budowlanego'))
            rodzaj_rob = czysc(d.get('nazwa_zamierzenia_bud') or d.get('rodzaj_zam_budowlanego'))
            kat = kategoria(opis, rodzaj_rob)
            dom = d.get('rodzaj_inwestycji', '') == 'Budynek mieszkalny jednorodzinny' or d.get('kategoria') == 'I'
            if dom or (kat not in WAZNE and PRYWATNE.search(opis)):
                if dom and 'budowa nowego' in rodzaj_rob.lower() and nr not in grupy:
                    grupy[nr] = None  # policz raz na wniosek
                    domy_razem += 1
                    u = ulica(d)
                    if u:
                        domy[u] += 1
                else:
                    pominiete += 1
                continue
            g = grupy.get(nr)
            if g is None and nr in grupy:
                continue
            if g is None:
                inw = czysc(d.get('nazwa_inwestor', ''))
                g = grupy[nr] = {
                    'typ': 'pozwolenie' if typ == 'poz' else 'zgloszenie',
                    'data': data,
                    'rodzaj': (opis[:1].upper() + opis[1:])[:220] or rodzaj_rob,
                    'kat': kat,
                    'ulica': ulica(d), 'nr_domu': czysc(d.get('nr_domu', '')),
                    'dzialki': [],
                    'status': ('decyzja z ' + d['data_wydania_decyzji'][:10]) if typ == 'poz' and d.get('data_wydania_decyzji') else czysc(d.get('stan', '')),
                    'organ': czysc(d.get('nazwa_organu', '')),
                    'inwestor': inw if inw and FIRMA.search(inw) else '',
                    'numer': nr,
                    'url': 'https://wyszukiwarka.gunb.gov.pl/',
                }
            ob = (d.get('obreb_numer') or '').strip()
            dz = (d.get('numer_dzialki') or '').strip()
            if ob and dz:
                for x in g['dzialki']:
                    if x['obreb'] == ob:
                        if dz not in x['nr']:
                            x['nr'].append(dz)
                        break
                else:
                    g['dzialki'].append({'obreb': ob, 'nr': [dz]})
    wpisy = [g for g in grupy.values() if g and g['dzialki']]
    for g in wpisy:
        if not g['ulica']:
            g.pop('nr_domu', None)
        elif not g['nr_domu']:
            g.pop('nr_domu')
    wpisy.sort(key=lambda g: g['data'], reverse=True)
    try: cache = json.loads(CACHE.read_text(encoding='utf-8'))
    except Exception: cache = {}
    try: UG = json.loads((here / 'ulice_geo.json').read_text(encoding='utf-8'))
    except Exception: UG = None
    ADR = adresy_osm()
    stat = {'zapytania': 0, 'bledy': 0, 'dzialka': 0, 'adres': 0, 'adres_dz': 0, 'sasiad': 0, 'ulica': 0, 'obreb': 0, 'brak': 0}
    baza = lambda nr: int(m.group(1)) if (m := re.match(r'(\d+)', nr)) else None
    po_obrebie = collections.defaultdict(list)   # obręb -> [(numer bazowy, punkt adresowy)]
    def z_adresu(u, nr):
        if u and nr:
            return ADR.get(f'{norm_ul(u)}|{nr}')
    # środki obrębów: z położeń adresów wszystkich działek znanych z rejestru
    ob_pkt = collections.defaultdict(list)
    for (ob, dz), (u, nr) in adr_dz.items():
        p = z_adresu(u, nr) or ulica_xy(u, UG)
        if p: ob_pkt[ob].append(p)
        pa = z_adresu(u, nr)
        if pa and baza(dz) is not None: po_obrebie[ob].append((baza(dz), pa))
    ob_xy = {ob: [sorted(x[0] for x in P)[len(P) // 2], sorted(x[1] for x in P)[len(P) // 2]] for ob, P in ob_pkt.items() if len(P) >= 3}
    for g in wpisy:
        g.pop('xy_przybl', None)
        dz_all = [(d['obreb'], nr) for d in g['dzialki'] for nr in d['nr']][:MAKS_DZIALEK]
        pk = [p for p in (dzialka_xy(ob, nr, cache, stat) for ob, nr in dz_all) if p]
        xy, zr = None, None
        if pk:
            xy, zr = [round(sum(p[0] for p in pk) / len(pk)), round(sum(p[1] for p in pk) / len(pk))], 'dzialka'
        if not xy:
            xy = z_adresu(g['ulica'], nr_dom(g.get('nr_domu', ''))); zr = 'adres' if xy else None
        if not xy:
            for ob, nr in dz_all:
                u, n = adr_dz.get((ob, nr), ('', ''))
                xy = z_adresu(u, n)
                if xy: zr = 'adres_dz'; break
        if not xy and not g['ulica']:
            P = []
            for ob, nr in dz_all:
                b0 = baza(nr)
                if b0 is None: continue
                for odl in (2, 5):
                    P = [p for b, p in po_obrebie.get(ob, []) if abs(b - b0) <= odl]
                    if len(P) >= 2: break
                if len(P) >= 2: break
            if len(P) >= 2:
                xy = [sorted(p[0] for p in P)[len(P) // 2], sorted(p[1] for p in P)[len(P) // 2]]; zr = 'sasiad'
        if not xy:
            xy = ulica_xy(g['ulica'], UG); zr = 'ulica' if xy else None
        if not xy and dz_all:
            xy = ob_xy.get(dz_all[0][0]); zr = 'obreb' if xy else None
        if xy:
            g['xy'] = xy; g['xy_z'] = zr; stat[zr] += 1
        else:
            g.pop('xy', None); g.pop('xy_z', None); stat['brak'] += 1
    CACHE.write_text(json.dumps(dict(sorted(cache.items())), ensure_ascii=False, indent=0), encoding='utf-8')
    print('położenie:', stat, file=sys.stderr)
    out = {'stan': dzis.isoformat(), 'od': od,
           'zrodlo': 'Rejestr Wniosków, Decyzji i Zgłoszeń GUNB (pliki CSV z wyszukiwarki publicznej)',
           'zrodlo_url': 'https://wyszukiwarka.gunb.gov.pl/pobranie.html', 'teryt': JEDN,
           'domy': {'razem': domy_razem, 'ulice': dict(domy.most_common())},
           'wpisy': wpisy}
    (here / 'budowa.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('zapisano budowa.json:', len(wpisy), 'wpisów od', od, '| nowe domy:', domy_razem, '| pominięte prywatne:', pominiete,
          '| kategorie:', dict(collections.Counter(g['kat'] for g in wpisy)), file=sys.stderr)

if __name__ == '__main__':
    main()
