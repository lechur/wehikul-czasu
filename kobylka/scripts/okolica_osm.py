#!/usr/bin/env python3
"""Pobiera z OpenStreetMap (Overpass API) punkty dla widoku „Moja okolica w liczbach”
i zapisuje je w kobylka/okolica.json.

Uruchamia je cotygodniowy workflow .github/workflows/okolica.yml (albo ręcznie:
python3 kobylka/scripts/okolica_osm.py). Nic nie jest zapisywane, gdy odpowiedź wygląda
na błędną (za mało punktów, kategoria skurczyła się o ponad połowę względem poprzedniego pliku).

Dane: © autorzy OpenStreetMap, licencja ODbL (https://www.openstreetmap.org/copyright).
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

PLIK = Path(__file__).resolve().parent.parent / 'okolica.json'
# Kobyłka plus pas ok. 600 m wokół, żeby promień 500–1000 m przy granicy miasta liczył też sąsiadów.
BBOX = (52.305, 21.125, 52.380, 21.245)  # południe, zachód, północ, wschód
SERWERY = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter']

# id, nazwa (liczba mnoga, do kart), emoji, filtry Overpass (elementy: node i way/area -> środek)
KATEGORIE = [
    ('przystanek', 'Przystanki', '🚏', ['["highway"="bus_stop"]', '["railway"~"^(halt|station)$"]']),
    ('plac_zabaw', 'Place zabaw', '🛝', ['["leisure"="playground"]']),
    ('boisko', 'Boiska', '⚽', ['["leisure"="pitch"]']),
    ('park', 'Parki i skwery', '🌳', ['["leisure"="park"]']),
    ('latarnia', 'Latarnie uliczne', '💡', ['["highway"="street_lamp"]']),
    ('lawka', 'Ławki', '🪑', ['["amenity"="bench"]']),
    ('przejscie', 'Przejścia dla pieszych', '🚸', ['["highway"="crossing"]["crossing"!="unmarked"]']),
    ('sklep', 'Sklepy spożywcze', '🛒', ['["shop"~"^(supermarket|convenience|greengrocer|bakery|butcher)$"]']),
    ('apteka', 'Apteki', '💊', ['["amenity"="pharmacy"]']),
    ('przychodnia', 'Przychodnie', '🩺', ['["amenity"~"^(doctors|clinic)$"]']),
    ('szkola', 'Szkoły', '🏫', ['["amenity"="school"]']),
    ('przedszkole', 'Przedszkola i żłobki', '🧸', ['["amenity"~"^(kindergarten|childcare)$"]']),
    ('paczkomat', 'Paczkomaty', '📦', ['["amenity"="parcel_locker"]']),
    ('stojak_rowerowy', 'Stojaki rowerowe', '🚲', ['["amenity"="bicycle_parking"]']),
    ('bankomat', 'Bankomaty', '🏧', ['["amenity"="atm"]']),
    ('ladowarka', 'Ładowarki aut elektrycznych', '🔌', ['["amenity"="charging_station"]']),
]
# Kategorie z nazwą pokazaną przy „najbliższy: …”
Z_NAZWA = {'plac_zabaw', 'park', 'szkola', 'przedszkole', 'apteka', 'przychodnia', 'sklep', 'boisko'}


def zapytanie(filtry):
    b = ','.join(str(x) for x in BBOX)
    czesci = ''.join(f'nwr{f}({b});' for f in filtry)
    return '[out:json][timeout:90];(' + czesci + ');out center tags qt;'


def pobierz_wszystko():
    # osobne, lekkie zapytanie na kategorię (jedno duże kończyło się 504)
    elementy = []
    for _, _, _, filtry in KATEGORIE:
        elementy += pobierz(filtry).get('elements', [])
        time.sleep(3)
    return {'elements': elementy}


def pobierz(filtry):
    dane = urllib.parse.urlencode({'data': zapytanie(filtry)}).encode()
    ostatni = None
    for url in SERWERY:
        for proba in range(2):
            try:
                req = urllib.request.Request(url, data=dane, headers={
                    'User-Agent': 'okolica-osm/1.0'})
                with urllib.request.urlopen(req, timeout=120) as r:
                    return json.load(r)
            except Exception as e:  # noqa: BLE001
                ostatni = e
                time.sleep(10)
    raise SystemExit(f'Overpass nie odpowiedział: {ostatni}')


def kategoria_elementu(tags):
    """Zwraca id kategorii dla zestawu tagów (pierwsza pasująca)."""
    t = tags or {}
    h, am, le, sh, ra = t.get('highway'), t.get('amenity'), t.get('leisure'), t.get('shop'), t.get('railway')
    if h == 'bus_stop' or ra in ('halt', 'station'):
        return 'przystanek'
    if le == 'playground':
        return 'plac_zabaw'
    if le == 'pitch':
        return 'boisko'
    if le == 'park':
        return 'park'
    if h == 'street_lamp':
        return 'latarnia'
    if am == 'bench':
        return 'lawka'
    if h == 'crossing' and t.get('crossing') != 'unmarked':
        return 'przejscie'
    if sh in ('supermarket', 'convenience', 'greengrocer', 'bakery', 'butcher'):
        return 'sklep'
    if am == 'pharmacy':
        return 'apteka'
    if am in ('doctors', 'clinic'):
        return 'przychodnia'
    if am == 'school':
        return 'szkola'
    if am in ('kindergarten', 'childcare'):
        return 'przedszkole'
    if am == 'parcel_locker':
        return 'paczkomat'
    if am == 'bicycle_parking':
        return 'stojak_rowerowy'
    if am == 'atm':
        return 'bankomat'
    if am == 'charging_station':
        return 'ladowarka'
    return None


def zbuduj(odp):
    punkty = {k[0]: [] for k in KATEGORIE}
    widziane = set()
    for el in odp.get('elements', []):
        lat = el.get('lat', (el.get('center') or {}).get('lat'))
        lon = el.get('lon', (el.get('center') or {}).get('lon'))
        if lat is None or lon is None:
            continue
        kat = kategoria_elementu(el.get('tags'))
        if not kat:
            continue
        klucz = (kat, round(lat, 5), round(lon, 5))
        if klucz in widziane:
            continue
        widziane.add(klucz)
        p = [round(lat, 5), round(lon, 5)]
        nazwa = (el.get('tags') or {}).get('name')
        if kat in Z_NAZWA and nazwa:
            p.append(nazwa[:60])
        punkty[kat].append(p)
    return punkty


def main():
    odp = pobierz_wszystko()
    punkty = zbuduj(odp)
    razem = sum(len(v) for v in punkty.values())
    if razem < 300:
        raise SystemExit(f'Podejrzanie mało punktów ({razem}), nie zapisuję.')
    if PLIK.exists():
        stary = {k['id']: len(k['pts']) for k in json.loads(PLIK.read_text(encoding='utf-8')).get('kat', [])}
        for kid, n in stary.items():
            if n >= 10 and len(punkty.get(kid, [])) < n / 2:
                raise SystemExit(f'Kategoria {kid} skurczyła się z {n} do {len(punkty.get(kid, []))}, nie zapisuję.')
    wynik = {
        'stan': date.today().isoformat(),
        'zrodlo': 'OpenStreetMap (Overpass API)',
        'licencja': 'ODbL, © autorzy OpenStreetMap',
        'bbox': list(BBOX),
        'kat': [{'id': i, 'n': n, 'ik': ik, 'pts': sorted(punkty[i])} for i, n, ik, _ in KATEGORIE if punkty[i]],
    }
    PLIK.write_text(json.dumps(wynik, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    print('Zapisano', PLIK, {k['id']: len(k['pts']) for k in wynik['kat']})


if __name__ == '__main__':
    sys.exit(main())
