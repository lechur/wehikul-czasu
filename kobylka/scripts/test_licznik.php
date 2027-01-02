<?php
// Test licznika: php scripts/test_licznik.php
define('LICZNIK_TEST', 1);
require __DIR__ . '/../licznik.php';
$bledy = 0;
function sprawdz($war, $opis) { global $bledy; echo ($war ? 'OK   ' : 'BŁĄD ') . $opis . "\n"; if (!$war) $bledy++; }

$z = zdarzenia('start_ikona, ekran_odpady,ekran_nieistnieje,akcja_kalendarz,<script>,ip=1.2.3.4,ekran_odpady');
sprawdz($z === ['start_ikona', 'ekran_odpady', 'akcja_kalendarz', 'ekran_odpady'], 'przepuszcza tylko zdarzenia z listy');
sprawdz(count(zdarzenia(str_repeat('ekran_start,', 100))) === MAKS_ZDARZEN, 'najwyżej ' . MAKS_ZDARZEN . ' zdarzeń w żądaniu');
sprawdz(zdarzenia('') === [], 'pusta treść nic nie liczy');

$d = dodaj([], $z, '2027-01-01');
sprawdz($d['dni']['2027-01-01']['ekran_odpady'] === 2 && $d['dni']['2027-01-01']['start_ikona'] === 1, 'zlicza zdarzenia dnia');
$d = dodaj($d, ['start_przegladarka'], '2027-01-02');
$d['dni']['2025-01-01'] = ['start_ikona' => 5];
$d = dodaj($d, ['instalacja'], '2027-01-03');
sprawdz(!isset($d['dni']['2025-01-01']), 'usuwa dni starsze niż ' . TRZYMAJ_DNI);
$json = json_encode($d);
sprawdz(!preg_match('/\d+\.\d+\.\d+\.\d+|Mozilla|http/', $json), 'w danych nie ma IP, przeglądarki ani adresów');

$r = raport($d, '2027-01-03');
sprawdz($r['7_dni']['otwarcia'] === 2 && $r['7_dni']['z_ikony'] === 1 && $r['7_dni']['instalacje'] === 1, 'raport: otwarcia, z ikony, instalacje');
sprawdz(!isset(raport($d, '2027-03-01')['7_dni']['zdarzenia']['start_ikona']), 'raport 7 dni nie liczy starszych dni');
sprawdz($r['urzadzenia_zrodla_godziny_od'] === null && json_encode($r['7_dni']['godziny']) === '{}', 'stare dane bez nowych liczników: raport działa');

// urządzenia, źródła, godziny
$n = zdarzenia('start_przegladarka,system_android,zrodlo_facebook,ekran_start,system_Mozilla/5.0,zrodlo_https://example.com,godz_03');
sprawdz($n === ['start_przegladarka', 'system_android', 'zrodlo_facebook', 'ekran_start'], 'tylko znane kategorie; godziny nie da się wysłać z zewnątrz');
$n = z_godzina($n, '07');
sprawdz(array_count_values($n)['godz_07'] === 1, 'jedna godzina na otwarcie');
sprawdz(z_godzina(['ekran_start'], '07') === ['ekran_start'], 'bez otwarcia nie ma godziny');
$d2 = dodaj($d, $n, '2027-01-03');
sprawdz($d2['dni']['2027-01-01'] === $d['dni']['2027-01-01'], 'wcześniejsze dni bez zmian');
$r = raport($d2, '2027-01-03');
$w = $r['7_dni'];
sprawdz($w['otwarcia'] === 3 && (array)$w['urzadzenia'] === ['android' => 1] && (array)$w['zrodla'] === ['facebook' => 1]
    && (array)$w['godziny'] === ['07:00' => 1], 'raport: urządzenia, źródła, godziny');
sprawdz(!preg_grep('/^(system|zrodlo|godz)_/', array_keys($w['zdarzenia'])), 'nowe liczniki nie mieszają się z listą zdarzeń');
sprawdz($r['urzadzenia_zrodla_godziny_od'] === '2027-01-03', 'raport podaje, od kiedy działają nowe liczniki');
echo $bledy ? "\n$bledy błędów\n" : "\nWszystko OK\n";
exit($bledy ? 1 : 0);
