<?php
/*
 * Licznik użycia Stacji Kobyłka – bez danych osobowych.
 *
 * POST (navigator.sendBeacon): treść to lista zdarzeń rozdzielona przecinkami,
 * np. "start_ikona,ekran_odpady,akcja_kalendarz". Zdarzenia spoza listy są pomijane.
 * Zapisujemy tylko liczby na dzień: nie zapisujemy adresu IP, przeglądarki,
 * identyfikatora urządzenia ani adresu strony, z której ktoś przyszedł.
 *
 * GET ?raport – zbiorcze liczby (ostatnie 7 i 30 dni oraz dzień po dniu).
 *
 * Dane: app/data/stacja-licznik.json (folder niedostępny z internetu,
 * nieruszany przez wdrożenie z Gita; ten sam co w komunikaty.php).
 * Test: php scripts/test_licznik.php
 */

date_default_timezone_set('Europe/Warsaw');

const EKRANY = ['start', 'odpady', 'kal', 'firmy', 'odkryj', 'zglos', 'sprawy', 'dziki', 'mapazgl', 'kom',
    'budzet', 'wniosekb', 'bo', 'budowa', 'umowy', 'miasto', 'menu', 'urzad', 'rada', 'radny', 'srodowisko',
    'lokalnie', 'wiecej'];
const INNE = ['start_ikona', 'start_przegladarka', 'instalacja', 'akcja_email', 'akcja_telefon', 'akcja_kalendarz',
    'akcja_udostepnij', 'akcja_polec'];
const MAKS_ZDARZEN = 30;   // w jednym żądaniu
const TRZYMAJ_DNI = 400;   // starsze dni są usuwane

function dozwolone(): array
{
    static $d = null;
    if ($d === null) {
        $d = array_flip(array_merge(INNE, array_map(fn($e) => 'ekran_' . $e, EKRANY)));
    }
    return $d;
}

/** Zamienia treść żądania na listę dozwolonych zdarzeń (z powtórzeniami). */
function zdarzenia(string $tresc): array
{
    $ok = dozwolone();
    $wynik = [];
    foreach (array_slice(explode(',', substr($tresc, 0, 2000)), 0, MAKS_ZDARZEN) as $e) {
        $e = trim($e);
        if (isset($ok[$e])) {
            $wynik[] = $e;
        }
    }
    return $wynik;
}

/** Dodaje zdarzenia do licznika danego dnia i usuwa dni starsze niż TRZYMAJ_DNI. */
function dodaj(array $dane, array $zdarzenia, string $dzien): array
{
    $dni = $dane['dni'] ?? [];
    foreach ($zdarzenia as $e) {
        $dni[$dzien][$e] = ($dni[$dzien][$e] ?? 0) + 1;
    }
    $granica = date('Y-m-d', strtotime($dzien . ' -' . TRZYMAJ_DNI . ' days'));
    foreach (array_keys($dni) as $d) {
        if ($d < $granica) {
            unset($dni[$d]);
        }
    }
    ksort($dni);
    return ['dni' => $dni];
}

/** Zbiorczy raport: sumy z 7 i 30 dni (łącznie z dniem $dzis) i dzień po dniu. */
function raport(array $dane, string $dzis): array
{
    $dni = $dane['dni'] ?? [];
    $suma = function (int $ile) use ($dni, $dzis) {
        $od = date('Y-m-d', strtotime($dzis . ' -' . ($ile - 1) . ' days'));
        $s = [];
        foreach ($dni as $d => $l) {
            if ($d >= $od && $d <= $dzis) {
                foreach ($l as $k => $v) {
                    $s[$k] = ($s[$k] ?? 0) + $v;
                }
            }
        }
        arsort($s);
        $otwarcia = ($s['start_ikona'] ?? 0) + ($s['start_przegladarka'] ?? 0);
        return ['otwarcia' => $otwarcia, 'z_ikony' => $s['start_ikona'] ?? 0, 'instalacje' => $s['instalacja'] ?? 0, 'zdarzenia' => $s];
    };
    return ['stan' => date('c'), 'opis' => 'Liczby zdarzeń bez danych osobowych: bez IP, bez ciasteczek, bez identyfikatorów. '
        . 'Otwarcia to uruchomienia aplikacji, nie liczba osób.',
        '7_dni' => $suma(7), '30_dni' => $suma(30), 'dni' => $dni];
}

if (!defined('LICZNIK_TEST')) {
    header('Cache-Control: no-store');
    header('X-LiteSpeed-Cache-Control: no-cache');
    header('Access-Control-Allow-Origin: *');
    $folder = is_dir(dirname(__DIR__) . '/app/data') ? dirname(__DIR__) . '/app/data' : sys_get_temp_dir();
    $plik = $folder . '/stacja-licznik.json';
    $czytaj = function () use ($plik) {
        $d = is_file($plik) ? json_decode((string)file_get_contents($plik), true) : null;
        return is_array($d) ? $d : [];
    };

    if ($_SERVER['REQUEST_METHOD'] === 'POST') {
        $z = zdarzenia((string)file_get_contents('php://input', false, null, 0, 2000));
        if ($z) {
            $blokada = @fopen($plik . '.lock', 'c');
            if ($blokada && flock($blokada, LOCK_EX)) {
                $dane = dodaj($czytaj(), $z, date('Y-m-d'));
                $tmp = $plik . '.tmp';
                if (@file_put_contents($tmp, json_encode($dane)) !== false) {
                    @rename($tmp, $plik);
                }
                flock($blokada, LOCK_UN);
            }
        }
        http_response_code(204);
        exit;
    }
    if (isset($_GET['raport'])) {
        header('Content-Type: application/json; charset=utf-8');
        echo json_encode(raport($czytaj(), date('Y-m-d')), JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT);
        exit;
    }
    http_response_code(405);
}
