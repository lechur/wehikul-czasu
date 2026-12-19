"""Tworzy kalendarze do subskrypcji (iCalendar) dla każdego rejonu wywozu odpadów z terminy.json.
Pliki: kalendarz/<slug>.ics, adres publiczny https://chiawiem.pl/stacja-kobylka/kalendarz/<slug>.ics
Uruchamiaj z folderu kobylka/ po każdej zmianie terminy.json:  python3 scripts/kalendarze.py"""
import json, os, re, datetime as dt, unicodedata

BASE = 'https://chiawiem.pl/stacja-kobylka/kalendarz/'
NAZWY = [('choink', 'Choinki'), ('bio', 'Bioodpady'), ('niesegreg', 'Zmieszane'), ('zmiesz', 'Zmieszane'),
         ('gabaryt', 'Gabaryty i elektroodpady'), ('segreg', 'Segregowane (tworzywa i metale, papier, szkło)')]

def slug(n):
    s = unicodedata.normalize('NFKD', n).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')

def frakcje(f):
    f = f.lower(); out = []
    for k, n in NAZWY:
        if k in f and n not in out and not (k == 'segreg' and 'niesegreg' in f): out.append(n)
    return out or [f]

def esc(t): return t.replace('\\', '\\\\').replace(',', '\\,').replace(';', '\\;').replace('\n', '\\n')

def fold(line):
    b = line.encode('utf-8'); out = []
    while len(b) > 75:
        cut = 75 if not out else 74
        while (b[cut] & 0xC0) == 0x80: cut -= 1
        out.append(b[:cut].decode()); b = b[cut:]
    out.append(b.decode())
    return '\r\n '.join(out)

def main():
    t = json.load(open('terminy.json', encoding='utf-8'))
    d = json.load(open('dane.json', encoding='utf-8'))
    pdf = {r['nazwa']: r.get('pdf', '') for r in d['odpady']['rejony']}
    os.makedirs('kalendarz', exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    od = (dt.date.today() - dt.timedelta(days=7)).isoformat()
    for rej, lst in t['rejony'].items():
        dni = {}
        for x in lst:
            if x['data'] < od: continue
            for n in frakcje(x['frakcja']):
                if n not in dni.setdefault(x['data'], []): dni[x['data']].append(n)
        s = slug(rej)
        L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Stacja Kobylka//Wywoz odpadow//PL', 'CALSCALE:GREGORIAN',
             'METHOD:PUBLISH', f'X-WR-CALNAME:Wywóz odpadów Kobyłka – {rej}', 'X-WR-TIMEZONE:Europe/Warsaw',
             'X-WR-CALDESC:' + esc(f'Terminy wywozu odpadów, {rej}, według harmonogramu Urzędu Miasta Kobyłka. '
                                   'Stacja Kobyłka – inicjatywa radnej Edyty Zbieć, nie jest usługą Urzędu.'),
             'REFRESH-INTERVAL;VALUE=DURATION:PT12H', 'X-PUBLISHED-TTL:PT12H']
        for day in sorted(dni):
            ds = day.replace('-', ''); nx = (dt.date.fromisoformat(day) + dt.timedelta(days=1)).strftime('%Y%m%d')
            co = ', '.join(dni[day])
            L += ['BEGIN:VEVENT', f'UID:wywoz-{ds}-{s}@stacja-kobylka', f'DTSTAMP:{stamp}',
                  f'DTSTART;VALUE=DATE:{ds}', f'DTEND;VALUE=DATE:{nx}', 'SUMMARY:' + esc('Wywóz: ' + co),
                  'DESCRIPTION:' + esc(f'{rej}. Odpady wystaw przed posesję do 6:00 w dniu odbioru. Harmonogram: {pdf.get(rej, "")}'),
                  'TRANSP:TRANSPARENT', 'BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + esc('Jutro wywóz: ' + co),
                  'TRIGGER:-PT5H', 'END:VALARM', 'END:VEVENT']
        L.append('END:VCALENDAR')
        open(f'kalendarz/{s}.ics', 'w', encoding='utf-8', newline='').write('\r\n'.join(fold(l) for l in L) + '\r\n')
        print(f'{rej}: {len(dni)} dni → {BASE}{s}.ics')

if __name__ == '__main__':
    main()
