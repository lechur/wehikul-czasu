/* Pobiera dane publiczne z https://kobylka.esesja.pl i zwraca obiekt surowy (JSON).
   Uruchom w przeglądarce otwartej NA tej stronie (konsola albo narzędzie javascript_tool) – WebFetch tej domeny jest odrzucany.
   Dalej: python3 scripts/esesja_scal.py surowe.json  -> esesja.json
   Czyta tylko ścieżki dozwolone w robots.txt (/, /radni, /radny/*, /posiedzenie/<id>/<nazwa>.html, /transmisje_z_obrad).
   NIE pobiera /pobierz/, /materialy/ ani /api/ (zablokowane w robots.txt). */
(async()=>{
const gd=async u=>new DOMParser().parseFromString(await (await fetch(u)).text(),'text/html');
const cl=s=>s.replace(/\s+/g,' ').trim();
// eSesja skleja "32/32" i "100%" w "32/32100%": rozdzielamy tak, by procent zgadzał się z ułamkiem
const frac=(x,d)=>{for(let k=1;k<=3;k++){const y=+d.slice(0,-k),p=+d.slice(-k);if(y>=x&&y>0&&p===Math.floor(100*x/y+.5))return[x,y,p];}return null;};
const out={pobrano:new Date().toISOString(),radni:[],sesja:null,nagrania:[]};
// radni
const rd=await gd('/radni');
for(const h of [...new Set([...rd.querySelectorAll('a[href^="/radny/"]')].map(a=>a.getAttribute('href')))]){
 const d=await gd(h);const t=cl((d.querySelector('main')||d.body).innerText);
 const m1=t.match(/Obecność na posiedzeniach\s*(\d+)\/(\d+)\s*(\d+)%/),m2=t.match(/Udział w głosowaniach\s*(\d+)\/(\d+)\s*(\d+)%/),m3=t.match(/Za\s*(\d+)\s*Przeciw\s*(\d+)\s*Wstrzymujące\s*(\d+)/),m4=t.match(/(\d+)\s*wypowiedz\S*\s*ok\.\s*(\d+)\s*min/);
 out.radni.push({url:h,imie:cl(d.querySelector('h1')?.textContent||''),obecnosc:m1?frac(+m1[1],m1[2]+m1[3]):null,glosowania:m2?frac(+m2[1],m2[2]+m2[3]):null,za:m3?+m3[1]:null,przeciw:m3?+m3[2]:null,wstrzymal:m3?+m3[3]:null,wypowiedzi:m4?+m4[1]:0,wypowiedzi_min:m4?+m4[2]:0});
}
// sesja wyróżniona = pierwsza na stronie głównej (najbliższa albo ostatnia)
const home=await gd('/');const su=home.querySelector('a[href^="/posiedzenie/"]')?.getAttribute('href');
if(su){const d=await gd(su);const t=(d.querySelector('main')||d.body).innerText;
 const parse=raw=>{raw=cl(raw).replace(/\s*Czas zakończenia punktu:.*$/,'');let dok=0,gl=0,m;if(m=raw.match(/\s(\d+)\s+głosowa\S*$/)){gl=+m[1];raw=raw.slice(0,m.index)}if(m=raw.match(/\s(\d+)\s+dokument\S*$/)){dok=+m[1];raw=raw.slice(0,m.index)}const n=raw.match(/^(\d+)\.?\s*/);return{n:n?+n[1]:null,t:raw.replace(/^(\d+)\.?\s*/,'').trim(),dok,gl}};
 out.sesja={url:su,tytul:cl(d.querySelector('h1')?.textContent||''),kiedy:cl((t.match(/(Poniedziałek|Wtorek|Środa|Czwartek|Piątek|Sobota|Niedziela),[^\n]*/)||[''])[0]),status:(t.match(/POSIEDZENIE SAMORZĄDU\s*(\w+)/)||[])[1]||'',
  agenda:[...d.querySelectorAll('details.agenda-item')].map(e=>parse(e.querySelector('summary').textContent))};}
// nagrania
const td=await gd('/transmisje_z_obrad');
for(const a of [...td.querySelectorAll('a[href^="/transmisja/"]')]){const u=a.getAttribute('href');if(out.nagrania.some(x=>x.url===u))continue;
 let c=a;for(let i=0;i<6&&c&&!/odsłon/.test(c.textContent);i++)c=c.parentElement;const t=cl(c?c.textContent:'');
 let t2=t;const tm=t.match(/(\d\d:\d\d:\d\d)/);if(tm)t2=t.replace(tm[0],' ');/* czas sklejony z datą ("01:52:037 września") */const dt=t2.match(/(\d{1,2} (?:stycznia|lutego|marca|kwietnia|maja|czerwca|lipca|sierpnia|września|października|listopada|grudnia) \d{4})/),v=t.match(/(\d+)\s*odsłon/);
 out.nagrania.push({url:u,czas:tm?tm[1]:'',data:dt?dt[1]:'',tytul:dt?cl(t2.slice(t2.indexOf(dt[0])+dt[0].length).replace(/Nagranie posiedzenia.*$/,'')):'',odslon:v?+v[1]:null});
 if(out.nagrania.length>=8)break;}
return JSON.stringify(out);
})()
