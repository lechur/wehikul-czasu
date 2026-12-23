<?php
// Test czytania komunikatów Urzędu: php scripts/test_komunikaty.php [kanał.xml strona-pszok.html]
const KOMUNIKATY_TEST = 1;
date_default_timezone_set('Europe/Warsaw');
require __DIR__ . '/../komunikaty.php';
$bledy = 0;
function sprawdz(string $co, $jest, $ma): void
{
    global $bledy;
    $ok = $jest === $ma;
    $bledy += $ok ? 0 : 1;
    echo ($ok ? 'ok   ' : 'BŁĄD ') . $co . ($ok ? '' : "\n  jest: " . json_encode($jest, 256) . "\n  ma:   " . json_encode($ma, 256)) . "\n";
}
$skrot = fn($z) => array_map(fn($x) => "$x[data] $x[co] $x[stan]", $z);
$p = '2026-12-16';

$kom = '<p>Zmiany w godzinach pracy Urzędu Miasta i PSZOK-u:</p><ul><li>w czwartek 17 grudnia 2026 r. będzie czynny dla mieszkańc&oacute;w do godz. 15:00</li>
<li>w środę 23 grudnia 2026 r. Urząd Miasta będzie nieczynny</li><li>w środę 23 grudnia 2026 r. PSZOK w Kobyłce będzie nieczynny</li>
<li>w sobotę, 2 stycznia 2027 r. PSZOK w Kobyłce będzie nieczynny</li><li>w poniedziałek 4 stycznia 2027 r. PSZOK w Kobyłce będzie czynny</li></ul><p>Za utrudnienia przepraszamy!</p>';
sprawdz('komunikat z 16.12.2026', $skrot(zmiany('Zmiany w godzinach pracy Urzędu Miasta', $kom, $p, 'u')),
    ['2026-12-17 urzad czynny', '2026-12-23 urzad nieczynny', '2026-12-23 pszok nieczynny', '2027-01-02 pszok nieczynny', '2027-01-04 pszok czynny']);
sprawdz('jedno zdanie, dwa miejsca, bez roku', $skrot(zmiany('', 'W środę 23 grudnia Urząd Miasta i PSZOK będą nieczynne.', $p, 'u')),
    ['2026-12-23 pszok nieczynny', '2026-12-23 urzad nieczynny']);
sprawdz('styczeń bez roku to następny rok', daty('2 stycznia nieczynne', $p), ['2027-01-02']);
sprawdz('lista dni', daty('24, 25 i 31 grudnia 2026 r.', $p), ['2026-12-24', '2026-12-25', '2026-12-31']);
sprawdz('zakres dni', daty('od 24 do 26 grudnia', $p), ['2026-12-24', '2026-12-25', '2026-12-26']);
sprawdz('zakres przez rok', daty('od 31 grudnia do 2 stycznia 2027 r.', $p), ['2026-12-31', '2027-01-01', '2027-01-02']);
sprawdz('zapis cyfrowy', daty('dnia 23.12.2026 r. w godz. 8.00-15.00', $p), ['2026-12-23']);
sprawdz('kasa to nie cały Urząd', $skrot(zmiany('', 'Kasa Urzędu Miasta 5 stycznia będzie nieczynna.', $p, 'u')), ['2027-01-05 urzad zmiana']);
sprawdz('biblioteka pominięta', zmiany('Zmiany w godzinach pracy Urzędu Miasta', 'Biblioteka 28 grudnia będzie nieczynna.', $p, 'u'), []);
sprawdz('zamknięta koperta w naborze', zmiany('OFERTA PRACY!', 'Dokumenty należy składać w zamkniętej kopercie do dnia 28 grudnia 2026 r. w Kancelarii Urzędu Miasta Kobyłka.', $p, 'u'), []);
sprawdz('Urząd zamknięty', $skrot(zmiany('', 'Urząd Miasta będzie zamknięty 5 stycznia.', $p, 'u')), ['2027-01-05 urzad nieczynny']);
sprawdz('stałe godziny pominięte', zmiany('PSZOK', '<p>Poniedziałek: NIECZYNNE</p>', $p, 'u', ['pszok']), []);
sprawdz('zdanie po „r.”', count(zdania('Uwaga! 23 grudnia 2026 r. PSZOK w Kobyłce będzie nieczynny. Zapraszamy.')), 2);
$z1 = zmiany('', $kom, $p, 'u');
sprawdz('zepsuty cudzysłów w HTML', $skrot(zeStronyPszok('<img alt="a> <p>Godziny otwarcia PSZOK-u</p><p>Uwaga! 23 grudnia 2026 r. PSZOK w Kobyłce będzie nieczynny.</p>', $p)), ['2026-12-23 pszok nieczynny']);
sprawdz('pamięć: przeszłe wypadają, przyszłe zostają bez kanału', $skrot(polacz($z1, [], '2026-12-24')), ['2027-01-02 pszok nieczynny', '2027-01-04 pszok czynny']);
$o = odswiez(['zmiany' => $z1, 'sprawdzono' => 'x'], '2026-12-23', fn($u) => null);
sprawdz('awaria źródła nie kasuje danych ani nie udaje sprawdzenia', [count($o['zmiany']), $o['sprawdzono']], [4, 'x']);
$w = fn($t, $h) => array_map(fn($x) => "$x[data] $x[godzina] $x[godzina_do]", wydarzeniaZAktualnosci($t, $h, '2026-12-19', 'u'));
sprawdz('choinka i Światło Pokoju', $w('Betlejemskie Światło Pokoju w Kobyłce', '<p>Zapraszamy Was w <strong>poniedziałek, 21 grudnia o godz. 18:00</strong> przed Miejski Ośrodek Kultury.</p>'), ['2026-12-21 18:00 ']);
sprawdz('test syren, zakres godzin', $w('Test syren', '<p>W piątek 18 grudnia 2026 r. w godz. 9.00–14.00 zostanie przeprowadzony test.</p>'), ['2026-12-18 09:00 14:00']);
sprawdz('termin składania to nie wydarzenie', $w('Dotacje', '<p>Wnioski do dnia 28 grudnia do godz. 15:00.</p>'), []);
sprawdz('zmiana godzin to nie wydarzenie', $w('Zmiany', '<p>17 grudnia Urząd będzie czynny do godz. 15:00.</p>'), []);
$tab = "<form id='kali_harmonogram'></form><tr class=\"x\" onclick=\"location.href = ('/wydarzenie-1-a-szczegoly-2.html');\"><td class=\"info\"><span title=\"\">Sobota, 05-12-2026</span></td><td class=\"info\"><span>8:00</span></td><td class=\"title\"><strong>A</strong></td><td class=\"miejsce\">MOK </td></tr>"
    . "<tr class=\"\" onclick=\"location.href = ('/wydarzenie-3-b-szczegoly-4.html');\"><td class=\"info\"></td><td class=\"info\"><span>8:00-16:00</span></td><td class=\"title\"><strong>B &amp; C</strong></td><td class=\"miejsce\"></td></tr>";
sprawdz('kalendarz: drugi wiersz dziedziczy datę', array_map(fn($x) => "$x[data] $x[godzina] $x[godzina_do] $x[tytul] $x[miejsce]", zKalendarza($tab)), ['2026-12-05 08:00  A MOK', '2026-12-05 08:00 16:00 B & C ']);
$st = ['z_aktualnosci' => wydarzeniaZAktualnosci('T', '<p>5 stycznia o godz. 18:00 koncert.</p>', $p, 'https://www.kobylka.pl/a.html')];
$kan = fn($t) => "<feed><entry><title>T</title><link href='https://www.kobylka.pl/a.html'/><updated>2026-12-19T1</updated><summary/><content>$t</content></entry></feed>";
sprawdz('przesunięty termin zastępuje stary', array_column(odswiez($st, '2026-12-20', fn($u) => $u === KANAL ? $kan('6 stycznia o godz. 18:00 koncert.') : null)['z_aktualnosci'], 'data'), ['2027-01-06']);
sprawdz('awaria źródła zostawia wydarzenia', count(odswiez($st, '2026-12-20', fn($u) => null)['z_aktualnosci']), 1);
if ($argc > 2) {
    echo json_encode(['kanał' => zKanalu(file_get_contents($argv[1])), 'pszok' => zeStronyPszok(file_get_contents($argv[2]), date('Y-m-d'))], 448), "\n";
}
exit($bledy ? 1 : 0);
