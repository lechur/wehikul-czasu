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
"""
import csv, io, json, re, sys, zipfile, datetime, pathlib, urllib.request, collections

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

def main():
    katalog = sys.argv[1] if len(sys.argv) > 1 else None
    dzis = datetime.date.today()
    od = (dzis.replace(day=1) - datetime.timedelta(days=365 * MIESIECY // 12 - 1)).replace(day=1).isoformat()
    grupy = collections.OrderedDict()
    domy = collections.Counter(); domy_razem = 0; pominiete = 0
    for typ, nazwa in PLIKI.items():
        for d in wczytaj(nazwa, katalog):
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
