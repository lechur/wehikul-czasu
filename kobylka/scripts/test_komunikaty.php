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
if ($argc > 2) {
    echo json_encode(['kanał' => zKanalu(file_get_contents($argv[1])), 'pszok' => zeStronyPszok(file_get_contents($argv[2]), date('Y-m-d'))], 448), "\n";
}
exit($bledy ? 1 : 0);
