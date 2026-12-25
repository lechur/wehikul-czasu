"""Sprawdza, czy na stronach przewoźników pojawiły się nowe PDF-y rozkładów (Radzymin, Ząbki, powiat).

Porównuje listę linków do PDF-ów (z parametrem wersji, gdy jest) z zapisaną w zrodla_stan.json.
Nic nie parsuje – te rozkłady przelicza się po sprawdzeniu (radzymin_aktualizuj.py; Ząbki i powiat ręcznie).

Użycie: python3 rozklady/_skrypty/zrodla_sprawdz.py
Kod wyjścia: 0 = bez zmian (albo pierwszy zapis stanu), 3 = są zmiany (opis na stdout), 1 = błąd.
Niedostępna strona nie jest błędem – jest zgłaszana w opisie, stan dla niej się nie zmienia.
"""
import json, os, re, sys, urllib.request

STAN = os.path.join(os.path.dirname(__file__), 'zrodla_stan.json')
UA = {'User-Agent': 'Mozilla/5.0 (rozklady-powiat; sprawdzanie zmian)'}
ZRODLA = {
    'Radzymin (linie R)': ('https://radzymin.pl/1246/aktualne-rozklady-jazdy-gminnej-komunikacji.html',
                           r'https://radzymin\.pl/download/attachment/\d+/rozklad_linia_[a-z0-9_]+\.pdf(?:\?v=\d+)?'),
    'Ząbki (linie Ząbki-1…5W)': ('https://www.zabki.pl/komunikacja',
                                 r'/assets/zabki/media/files/[0-9a-f\-]+/(?:z\d[a-z]?|komplet)[^"\']*\.pdf'),
    'Powiat (linie P1–P8)': ('https://samorzad.gov.pl/web/powiat-wolominski/rozklad-jazdy2',
                             r'(?:https://samorzad\.gov\.pl)?/attachment/[0-9a-f\-]+'),
}


def main():
    stan = json.load(open(STAN)) if os.path.exists(STAN) else {}
    zmiany, bledy, nowy = [], [], dict(stan)
    for nazwa, (url, wzor) in ZRODLA.items():
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                html = r.read().decode('utf-8', 'replace')
        except Exception as e:
            bledy.append(f'- {nazwa}: strona niedostępna ({e.__class__.__name__}) – {url}')
            continue
        linki = sorted(set(re.findall(wzor, html)))
        if not linki:
            bledy.append(f'- {nazwa}: nie znaleziono PDF-ów – mógł zmienić się układ strony – {url}')
            continue
        stare = stan.get(nazwa)
        nowy[nazwa] = linki
        if stare is None:
            print(f'{nazwa}: zapisano stan początkowy ({len(linki)} plików).')
            continue
        dod, usu = sorted(set(linki) - set(stare)), sorted(set(stare) - set(linki))
        if dod or usu:
            zmiany.append(f'### {nazwa}\nStrona: {url}\n' +
                          ''.join(f'- nowy: {x}\n' for x in dod) + ''.join(f'- usunięty: {x}\n' for x in usu))
    json.dump(nowy, open(STAN, 'w'), ensure_ascii=False, indent=1)
    if zmiany or bledy:
        print('\n'.join(zmiany))
        if bledy:
            print('### Do sprawdzenia\n' + '\n'.join(bledy))
    return 3 if zmiany else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:
        print('BŁĄD:', e, file=sys.stderr)
        sys.exit(1)
