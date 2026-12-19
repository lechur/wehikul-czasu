"""Dopisuje do terminy.json terminy z PDF-ów harmonogramu 2027 (kobylka.pl/strona-4040).
Dane przepisane z PDF (tekst wyciągnięty z pliku, nie z OCR) 18.12.2026.
Użycie: python3 scripts/harmonogram_2027.py  (z folderu kobylka/)
Gdy Urząd uzupełni kalendarze Google rejonów, wystarczy wrócić do scripts/terminy.py."""
import json, datetime as dt

ROK = 2027
M = ['STY', 'LUT', 'MAR', 'KWI', 'MAJ', 'CZE', 'LIP', 'SIE', 'WRZ', 'PAZ', 'LIS', 'GRU']
FZ = 'Zmieszane (niesegregowane)'
FB = 'Bioodpady'
FBC = 'Bioodpady + choinki'
FS = 'Segregowane: tworzywa i metale, papier, szkło'
FG = 'Gabaryty, elektroodpady, opony'

# Zabudowa jednorodzinna: rejony parami mają te same terminy zmieszanych i bio.
Z = {
 ('I', 'II'):    '5,20|3,17|3,17,31|14,28|12,26|9,23|7,21|4,18|1,15,29|13,27|10,24|8,22',
 ('III', 'IV'):  '13,27|10,24|10,24|7,21|5,19|2,16,30|14,28|11,25|8,22|6,20|3,17|1,15,29',
 ('V', 'VI'):    '4,18|1,15|1,15,30|12,26|10,24|7,21|5,19|2,16,30|13,27|11,25|8,22|6,20',
 ('VII', 'VIII'):'11,25|8,22|8,22|5,19|4,17,31|14,28|12,26|9,23|6,20|4,18|2,15,29|13,27',
 ('IX', 'X'):    '14,28|11,25|11,25|8,22|6,20|3,17|1,15,29|12,26|9,23|7,21|4,18|2,16,30',
 ('XI', 'XII'):  '7,21|4,18|4,18|1,15,29|13,25|10,24|8,22|5,19|2,16,30|14,28|9,25|9,23',
}
B = {  # * = dodatkowo odbiór choinek
 ('I', 'II'):    '11*,25|8*,22|8,15,22|5,12,19,26|10,17,24,31|7,14,21,28|5,12,19,26|2,9,16,23,30|6,13,20,27|4,11,18,25|8,15,22|6,27',
 ('III', 'IV'):  '12*,26|9*,23|9,16,23|6,13,20|4,11,18,25|1,8,15,22,29|6,13,20,27|3,10,17,24,31|7,14,21,28|5,12,19,26|2,16,23|7,28',
 ('V', 'VI'):    '13*,27|10*,24|10,17,24|7,14,21|5,12,19,26|2,9,16,23,30|7,14,21,28|4,11,18,25|1,8,15,22,29|6,13,20,27|3,17,24|8,29',
 ('VII', 'VIII'):'14*,28|11*,25|11,18,25|8,15,22|6,13,20,28|3,10,17,24|1,8,15,22,29|5,12,19,26|2,9,16,23,30|7,14,21,28|4,18,25|9,30',
 ('IX', 'X'):    '15*,29|12*,26|12,19,26|9,16,23|7,14,21,28|4,11,18,25|2,9,16,23,30|6,13,20,27|3,10,17,24|8,15,22,29|5,19,26|10,31',
 ('XI', 'XII'):  '13*,27|10*,24|10,17,24|7,14,21|5,12,19,26|2,9,16,23,30|7,14,21,28|4,11,18,25|1,8,15,22,29|6,13,20,27|3,17,24|8,29',
}
S = {  # jeden termin w miesiącu, osobno dla każdego rejonu
 'I':    '4|1|1|5|6|1|1|5|2|4|2|2',
 'II':   '5|2|2|6|7|7|5|9|6|5|4|6',
 'III':  '7|4|4|8|10|8|6|10|7|7|8|7',
 'IV':   '11|8|8|12|11|10|8|12|9|11|9|9',
 'V':    '12|9|9|13|13|14|12|16|13|12|15|13',
 'VI':   '14|11|11|15|14|15|13|17|14|14|16|14',
 'VII':  '18|15|15|19|17|17|15|19|16|18|18|16',
 'VIII': '19|16|16|20|18|21|19|23|20|19|22|20',
 'IX':   '21|18|18|22|20|22|20|24|21|21|23|21',
 'X':    '25|22|22|26|24|24|22|26|23|25|25|27',
 'XI':   '26|23|23|27|25|28|26|30|27|26|29|28',
 'XII':  '28|25|25|29|31|29|27|31|28|28|30|30',
}
G = {  # gabaryty: (miesiąc 1-12, dzień)
 ('I', 'II'): [(3, 13), (9, 11)], ('III', 'IV'): [(3, 27), (9, 25)],
 ('V', 'VI'): [(4, 1), (10, 9)], ('VII', 'VIII'): [(4, 10), (10, 23)],
 ('IX', 'X'): [(4, 24), (11, 6)], ('XI', 'XII'): [(5, 22), (11, 20)],
}
# Zabudowa wielorodzinna (osobny PDF); gabaryty i choinki są tam podane osobno dla 4 osiedli – tu pominięte.
W = {
 FZ: '4,8,12,15,19,22,26,29|2,5,9,12,16,19,23,26|2,5,9,12,16,19,23,26,30|2,6,9,13,16,20,23,27,30|4,7,11,14,18,21,25,28|1,4,8,11,15,18,22,25,29|2,6,9,13,16,20,23,27,30|3,6,10,13,17,20,24,27,31|3,7,10,14,17,21,24,28|1,5,8,12,15,19,22,26,29|2,5,9,12,16,19,23,26,30|3,7,10,14,17,21,23,27,31',
 FB: '5,8,12,15,19,22,26,29|2,5,9,12,16,19,23,26|2,5,9,12,16,19,23,26,30|2,6,9,13,16,20,23,27,30|4,7,11,14,18,21,25,28|1,4,8,11,15,18,22,25,29|2,6,9,13,16,20,23,27,30|3,6,10,13,17,20,24,27,31|3,7,10,14,17,21,24,28|1,5,8,12,15,19,22,26,29|2,5,9,12,16,19,23,26,30|3,7,10,14,17,21,23,28,31',
 FS: '5,12,19,26|2,9,16,23|2,9,16,23,30|6,13,20,27|4,11,18,25|1,8,15,22,29|6,13,20,27|3,10,17,24,31|7,14,21,28|5,12,19,26|2,9,16,23,30|7,14,21,28',
}

def daty(spec, frak, frak_gw=None):
    out = []
    for mi, cz in enumerate(spec.split('|')):
        for d in cz.split(','):
            gw = d.endswith('*'); d = int(d.rstrip('*'))
            out.append({'data': dt.date(ROK, mi + 1, d).isoformat(), 'frakcja': frak_gw if gw else frak})
    return out

nowe = {}
for para, spec in Z.items():
    for r in para: nowe.setdefault('Rejon ' + r, []).extend(daty(spec, FZ))
for para, spec in B.items():
    for r in para: nowe['Rejon ' + r].extend(daty(spec, FB, FBC))
for r, spec in S.items():
    nowe['Rejon ' + r].extend(daty(spec, FS))
for para, lst in G.items():
    for r in para:
        nowe['Rejon ' + r].extend({'data': dt.date(ROK, m, d).isoformat(), 'frakcja': FG} for m, d in lst)
nowe['Zabudowa wielolokalowa'] = [x for f, spec in W.items() for x in daty(spec, f)]
# Grudzień 2026 dla bloków z PDF 2026 (kalendarz Google Urzędu dla zabudowy wielolokalowej jest pusty).
W_GRU_2026 = {FZ: [21, 23, 28, 31], FB: [21, 23, 28, 31], FS: [22, 29]}
nowe['Zabudowa wielolokalowa'] += [{'data': dt.date(2026, 12, d).isoformat(), 'frakcja': f} for f, dd in W_GRU_2026.items() for d in dd]

if __name__ == '__main__':
    t = json.load(open('terminy.json', encoding='utf-8'))
    for rej, lst in nowe.items():
        stare = [x for x in t['rejony'].get(rej, []) if x['data'] < f'{ROK}-01-01' and x not in lst and x['data'] >= dt.date.today().isoformat()]
        t['rejony'][rej] = sorted(stare + lst, key=lambda x: (x['data'], x['frakcja']))
    t['zrodlo'] = ('Oficjalne kalendarze Google wywozu odpadów Urzędu Miasta Kobyłka (2026) oraz harmonogram 2027 '
                   'z kobylka.pl/strona-4040 (PDF zabudowa jednorodzinna i wielorodzinna)')
    t['pobrano'] = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).isoformat(timespec='minutes') + 'Z'
    json.dump(t, open('terminy.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    for rej, lst in t['rejony'].items(): print(rej, len(lst))
