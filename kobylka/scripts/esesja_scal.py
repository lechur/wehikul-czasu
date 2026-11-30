#!/usr/bin/env python3
"""Zamienia surowe dane z esesja_pobierz.js na kobylka/esesja.json.
Użycie: python3 scripts/esesja_scal.py surowe.json [kobylka/esesja.json]
Mapuje radnych z eSesji na id z radni.json (imię + nazwisko), dodaje krótkie tytuły i etykiety tematyczne punktów porządku obrad."""
import json, re, sys, unicodedata, pathlib
BASE='https://kobylka.esesja.pl'
here=pathlib.Path(__file__).resolve().parent.parent
raw=json.load(open(sys.argv[1],encoding='utf-8'))
out_path=pathlib.Path(sys.argv[2]) if len(sys.argv)>2 else here/'esesja.json'
def fold(s):
    s=s.replace('ł','l').replace('Ł','L')
    return re.sub(r'[^a-z]+','-',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('-')
app=[r['id'] for r in json.load(open(here/'radni.json',encoding='utf-8'))]
def appid(name):
    p=fold(name).split('-'); c=[a for a in app if a.split('-')[0]==p[0] and a.split('-')[-1]==p[-1]]
    return c[0] if len(c)==1 else None
radni={}
for r in raw['radni']:
    aid=appid(r['imie'])
    if not aid or not r.get('obecnosc') or not r.get('glosowania'): print('POMINIĘTO',r['imie'],file=sys.stderr); continue
    assert r['za']+r['przeciw']+r['wstrzymal']==r['glosowania'][0],('suma głosów',r['imie'])
    radni[aid]={'url':BASE+r['url'],'obecnosc':r['obecnosc'][:2],'glosowania':r['glosowania'][:2],'za':r['za'],'przeciw':r['przeciw'],'wstrzymal':r['wstrzymal'],'wypowiedzi':r['wypowiedzi'],'wypowiedzi_min':r['wypowiedzi_min']}
TAGI=[('Podatki i opłaty',r'podat|opłat'),('Drogi i ulice',r'drog|ulic'),('Budżet i finanse',r'budżet|Wieloletni|pomocy finansowej'),('Plan i nieruchomości',r'planu inwestycyjnego|urbanistycz|nieruchomo'),('Mieszkańcy',r'Pytania od mieszkańców|petycj'),('Żłobek, szkoły, pomoc społeczna',r'żłob|oświat|społeczn|współpracy'),('Zwierzęta',r'zwierz')]
def kr(t):
    t=re.sub(r'\s+',' ',t).strip()
    m=re.match(r'^Rozpatrzenie projektu uchwały zmieniając\w+ uchwałę w sprawie (.*)$',t)
    if m: return 'Zmiana uchwały: '+m.group(1)
    m=re.match(r'^Rozpatrzenie projektu uchwały w sprawie (.*)$',t)
    if m: return 'Uchwała: '+m.group(1)
    return t
def tag(t):
    for n,rx in TAGI:
        if re.search(rx,t,re.I): return n
    return ''
S=raw.get('sesja')
sesja=None
if S:
    MIES={'stycznia':1,'lutego':2,'marca':3,'kwietnia':4,'maja':5,'czerwca':6,'lipca':7,'sierpnia':8,'września':9,'października':10,'listopada':11,'grudnia':12}
    m=re.search(r'(\d{1,2})\s+(\w+)\s+(\d{4})(?:\s+godz\.\s*(\d{1,2}:\d{2}))?',S['kiedy'])
    data=f'{int(m.group(3)):04d}-{MIES[m.group(2)]:02d}-{int(m.group(1)):02d}' if m and m.group(2) in MIES else ''
    sesja={'data':data,'godzina':(m.group(4) if m and m.group(4) else ''),'url':BASE+S['url'],'tytul':S['tytul'],'kiedy':S['kiedy'],'status':S['status'],'punktow':len(S['agenda']),
           'agenda':[{'n':a['n'],'t':kr(a['t']),'tag':tag(a['t']) if (a['t'].startswith('Rozpatrzenie') or re.search(r'budżet|Pytania',a['t'],re.I)) else '','dok':a['dok']} for a in S['agenda']]}
nagr=[{'url':BASE+n['url'],'tytul':re.sub(r'\s+w dniu\s+',' · ',n['tytul'],count=1).replace(' Sesja Rady Miasta Kobyłka',' sesja'),'data':n['data'],'czas':n['czas'],'odslon':n['odslon']} for n in raw['nagrania']]
res={'stan_na':raw['pobrano'][:10],'zrodlo':BASE,'na_zywo':'https://esesja.tv/transmisja_na_zywo/193/rada-miasta-kobylka.htm','sesja':sesja,'nagrania':nagr,'radni':radni}
json.dump(res,open(out_path,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('zapisano',out_path,len(radni),'radnych,',len(nagr),'nagrań')
