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
echo $bledy ? "\n$bledy błędów\n" : "\nWszystko OK\n";
exit($bledy ? 1 : 0);
