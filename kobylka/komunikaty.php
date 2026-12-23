<?php
/**
 * Stacja Kobyłka: zmiany godzin PSZOK i Urzędu Miasta, wydarzenia i aktualności z kobylka.pl.
 *
 * Co godzinę (przy wejściu mieszkańca) czyta kanał aktualności Urzędu i stronę PSZOK, wyszukuje zdania
 * z datą i słowem „nieczynny / zamknięty / czynny” i oddaje je jako JSON. Tekst zdania jest dosłowny.
 * Wydarzenia bierze z kalendarza miasta oraz z aktualności (zdanie z datą i godziną), bo część zaproszeń,
 * np. rozświetlenie choinki 21.12.2026, miasto ogłasza tylko w aktualnościach.
 * Wyłowione wpisy są pamiętane do dnia, którego dotyczą, także gdy komunikat zniknie z kanału.
 * Działa tylko na serwerze z PHP (chiawiem.pl). Bez niego aplikacja pokazuje wpisy z dane.json → zmiany_godzin.
 */
declare(strict_types=1);

const KANAL = 'https://www.kobylka.pl/aktualnosci.xml';
const STRONA_PSZOK = 'https://www.kobylka.pl/strona-3545-pszok.html';
const KALENDARZ = 'https://www.kobylka.pl/wydarzenia-harmonogram-strona-%d.html';
const WAZNOSC_S = 3600;
const MIESIACE = ['stycznia' => 1, 'lutego' => 2, 'marca' => 3, 'kwietnia' => 4, 'maja' => 5, 'czerwca' => 6, 'lipca' => 7,
    'sierpnia' => 8, 'września' => 9, 'października' => 10, 'listopada' => 11, 'grudnia' => 12];

/** HTML → lista zdań (elementy listy, akapity i komórki są osobnymi zdaniami). */
function zdania(string $html): array
{
    $html = preg_replace('~<(script|style)\b.*?</\1>~is', ' ', $html) ?? '';
    $html = preg_replace('~<(?:br|/?(?:p|li|ul|ol|div|h\d|tr|td|th|table))\b[^>]*>~i', "\n", $html) ?? '';
    // nie strip_tags(): niedomknięty cudzysłów w kodzie strony Urzędu połykał cały dalszy tekst
    $t = html_entity_decode(preg_replace('~<[^>]*>~', '', $html) ?? '', ENT_QUOTES | ENT_HTML5, 'UTF-8');
    $t = str_replace("\u{00A0}", ' ', $t);
    $wynik = [];
    foreach (explode("\n", $t) as $wiersz) {
        // kropka kończy zdanie tylko wtedy, gdy dalej jest wielka litera, a przed nią nie ma „r.” ani „godz.”
        foreach (preg_split('~(?<=[.!?])(?<!\br\.)(?<!\bgodz\.)(?<!\bul\.)\s+(?=\p{Lu})~u', $wiersz) ?: [] as $z) {
            $z = trim(preg_replace('~\s+~u', ' ', $z) ?? '');
            if ($z !== '') {
                $wynik[] = $z;
            }
        }
    }
    return $wynik;
}

/** Daty RRRR-MM-DD ze zdania: „23 grudnia”, „24 i 31 grudnia”, „od 24 do 26 grudnia 2026 r.”, „23.12.2026”. */
function daty(string $z, string $opublikowano): array
{
    $wynik = [];
    $dodaj = function (int $r, int $m, int $d) use (&$wynik): void {
        if (checkdate($m, $d, $r)) {
            $wynik[] = sprintf('%04d-%02d-%02d', $r, $m, $d);
        }
    };
    $rokDla = function (int $m, int $d) use ($opublikowano): int {
        // bez roku: najbliższa taka data licząc od publikacji (z zapasem 60 dni wstecz)
        $rok = (int)substr($opublikowano, 0, 4);
        $prog = date('Y-m-d', strtotime($opublikowano . ' 12:00 -60 days'));
        return sprintf('%04d-%02d-%02d', $rok, $m, $d) < $prog ? $rok + 1 : $rok;
    };
    $zakres = function (string $a, string $b) use (&$wynik): void {
        for ($t = strtotime($a . ' 12:00'), $k = strtotime($b . ' 12:00'), $i = 0; $t <= $k && $i < 62; $t += 86400, $i++) {
            $wynik[] = date('Y-m-d', $t);
        }
    };
    $mies = implode('|', array_keys(MIESIACE));

    // zakres między miesiącami: „od 30 grudnia (2026 r.) do 2 stycznia (2027 r.)”
    $z = preg_replace_callback("~(\d{1,2})\s+($mies)(?:\s+(\d{4}))?(?:\s*r\.)?\s*(?:do|-|–)\s*(\d{1,2})\s+($mies)(?:\s+(\d{4}))?~ui",
        function ($x) use ($rokDla, $zakres) {
            $m1 = MIESIACE[mb_strtolower($x[2])];
            $m2 = MIESIACE[mb_strtolower($x[5])];
            $r2 = !empty($x[6]) ? (int)$x[6] : 0;
            $r1 = !empty($x[3]) ? (int)$x[3] : ($r2 ? $r2 - ($m1 > $m2 ? 1 : 0) : $rokDla($m1, (int)$x[1]));
            $r2 = $r2 ?: $r1 + ($m1 > $m2 ? 1 : 0);
            if (checkdate($m1, (int)$x[1], $r1) && checkdate($m2, (int)$x[4], $r2)) {
                $zakres(sprintf('%04d-%02d-%02d', $r1, $m1, $x[1]), sprintf('%04d-%02d-%02d', $r2, $m2, $x[4]));
            }
            return ' ';
        }, $z) ?? $z;

    // dni jednego miesiąca: „23”, „24 i 31”, „24, 25 oraz 26”, „24–26”, „od 24 do 26”
    preg_match_all("~((?:\d{1,2}\s*(?:,|i|oraz|do|-|–)\s*)*\d{1,2})\s+($mies)(?:\s+(\d{4}))?~ui", $z, $M, PREG_SET_ORDER);
    foreach ($M as $x) {
        $m = MIESIACE[mb_strtolower($x[2])];
        preg_match_all('~(\d{1,2})\s*(,|i|oraz|do|-|–)?~u', $x[1], $D, PREG_SET_ORDER);
        $r = !empty($x[3]) ? (int)$x[3] : $rokDla($m, (int)$D[0][1]);
        foreach ($D as $i => $d) {
            $dodaj($r, $m, (int)$d[1]);
            if (in_array($d[2] ?? '', ['do', '-', '–'], true) && isset($D[$i + 1])) {
                for ($n = (int)$d[1] + 1; $n < (int)$D[$i + 1][1]; $n++) {
                    $dodaj($r, $m, $n);
                }
            }
        }
    }
    preg_match_all('~\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b~', $z, $M, PREG_SET_ORDER);
    foreach ($M as $x) {
        $dodaj((int)$x[3], (int)$x[2], (int)$x[1]);
    }
    $wynik = array_values(array_unique($wynik));
    sort($wynik);
    return $wynik;
}

function miejsca(string $t): array
{
    $w = [];
    if (preg_match('~PSZOK|Punkt\w* Selektywn~ui', $t)) {
        $w[] = 'pszok';
    }
    if (preg_match('~\bUrz(?:ąd|ęd)\w*(?! Skarbow| Pracy| Stanu)~ui', $t)) {
        $w[] = 'urzad';
    }
    return $w;
}

/** Zmiany godzin z jednego komunikatu. */
function zmiany(string $tytul, string $html, string $opublikowano, string $url, array $domyslnie = []): array
{
    $kontekst = $domyslnie ?: miejsca($tytul);
    $wynik = [];
    foreach (zdania($html) as $z) {
        if (mb_strlen($z) > 400) {
            continue;
        }
        // nabory i przetargi: „dokumenty w zamkniętej kopercie do 28 grudnia w Urzędzie” to nie zamknięty Urząd
        if (preg_match('~kopert|nab[oó]r|ofert|konkurs|przetarg|aplikacyjn~ui', $z)) {
            continue;
        }
        $jest = '(?:będ\w+|jest|są|pozosta\w+)\s+(?:\p{L}+\s+){0,2}';
        $zamkniete = (bool)preg_match("~\bnieczynn|{$jest}zamkni[ęe]t[yaei]\b|nie będ\w+ (?:czynn|pracowa)|nie pracuj~ui", $z);
        $czynne = !$zamkniete && preg_match("~\bczynn[yaei]\b|{$jest}otwart[yaei]\b|będ\w+ pracowa~ui", $z);
        if (!$zamkniete && !$czynne) {
            continue;
        }
        $dni = daty($z, $opublikowano);
        $gdzie = miejsca($z);
        if (!$gdzie && !preg_match('~bibliotek|MOK\b|ośrod|OPS|przedszkol|szkoł|żłob|basen|ZUK|PGK|przychodni|ulic|przejazd~ui', $z)) {
            $gdzie = in_array('urzad', $kontekst, true) ? ['urzad'] : $kontekst;
        }
        if (!$dni || !$gdzie) {
            continue;
        }
        // „Kasa Urzędu nieczynna” nie znaczy, że Urząd jest zamknięty
        $czesc = (bool)preg_match('~\bkas[ayę]\b|wydział|referat|\bUSC\b|stanu cywilnego|\bbiur|punkt obsługi|\bsal[ai]\b|wypożyczalni~ui', $z);
        foreach ($dni as $d) {
            foreach ($gdzie as $g) {
                $wynik[] = ['data' => $d, 'co' => $g, 'stan' => $czesc ? 'zmiana' : ($zamkniete ? 'nieczynny' : 'czynny'),
                    'tekst' => mb_strtoupper(mb_substr($z, 0, 1)) . mb_substr($z, 1), 'zrodlo' => $url];
            }
        }
    }
    return $wynik;
}

/** Wydarzenia z jednej aktualności: zdania z datą i godziną, najwyżej jedno na dzień. */
function wydarzeniaZAktualnosci(string $tytul, string $html, string $opublikowano, string $url): array
{
    if (preg_match('~oferta pracy|nab[oó]r|konkursy? ofert|sesja rady~ui', $tytul)) {
        return []; // sesje aplikacja ma osobno, z BIP i eSesji
    }
    $wynik = [];
    $wszystkie = zdania($html);
    foreach ($wszystkie as $z) {
        if (!preg_match('~godz\w*\.?\s*(\d{1,2}(?:[:.]\d{2})?)(?:\s*(?:-|–|do)\s*(\d{1,2}(?:[:.]\d{2})?))?~ui', $z, $g)
            || preg_match('~kopert|wniosk|zgłoszeni|dokument|nab[oó]r|ofert|czynn|(?:termin\w*|zapisy|najpóźniej)\b.{0,30}\bdo\b|do dnia~ui', $z)) {
            continue;
        }
        $dni = daty($z, $opublikowano);
        if (!$dni || isset($wynik[$dni[0]])) {
            continue;
        }
        $godz = fn(string $t): string => preg_match('~^(\d{1,2})(?:[:.](\d{2}))?$~', $t, $x) && (int)$x[1] < 24
            ? sprintf('%02d:%s', $x[1], $x[2] ?? '00') : '';
        $opis = implode(' ', array_unique($wszystkie));
        $wynik[$dni[0]] = ['data' => $dni[0], 'data_do' => count($dni) > 1 && round((strtotime(end($dni)) - strtotime($dni[0])) / 86400) === (float)(count($dni) - 1) ? end($dni) : '', 'godzina' => $godz($g[1]),
            'godzina_do' => isset($g[2]) ? $godz($g[2]) : '', 'tytul' => trim(preg_replace('~\s+~u', ' ', $tytul) ?? ''), 'miejsce' => '',
            'zdanie' => mb_strimwidth($z, 0, 200, '…'), 'opis' => mb_strimwidth($opis, 0, 600, '…'), 'kategoria' => '', 'zrodlo' => $url];
    }
    return array_values($wynik);
}

/** Wydarzenia z tabeli kalendarza miasta. Kolejne wydarzenia tego samego dnia mają pustą komórkę daty. */
function zKalendarza(string $html): ?array
{
    if (stripos($html, 'kali_harmonogram') === false) {
        return null;
    }
    $tekst = fn(string $t): string => trim(preg_replace('~\s+~u', ' ', html_entity_decode(preg_replace('~<[^>]*>~', ' ', $t) ?? '', ENT_QUOTES | ENT_HTML5, 'UTF-8')) ?? '');
    $wynik = [];
    $data = '';
    preg_match_all("~<tr[^>]*location\\.href = \\('(/wydarzenie-[a-z0-9_-]+\\.html)'\\)[^>]*>(.*?)</tr>~is", $html, $W, PREG_SET_ORDER);
    foreach ($W as $w) {
        if (preg_match('~(\d{2})-(\d{2})-(\d{4})</span>~', $w[2], $d)) {
            $data = "$d[3]-$d[2]-$d[1]";
        }
        $pole = fn(string $k): string => preg_match('~<td class="' . $k . '">(.*?)</td>~is', $w[2], $x) ? $tekst($x[1]) : '';
        if ($data === '' || $pole('title') === '') {
            continue;
        }
        preg_match('~>(\d{1,2}:\d{2})(?:\s*-\s*(\d{1,2}:\d{2}))?</span>~', $w[2], $g);
        $wynik[] = ['data' => $data, 'data_do' => '', 'godzina' => isset($g[1]) ? str_pad($g[1], 5, '0', STR_PAD_LEFT) : '',
            'godzina_do' => isset($g[2]) ? str_pad($g[2], 5, '0', STR_PAD_LEFT) : '', 'tytul' => $pole('title'), 'miejsce' => $pole('miejsce'),
            'zdanie' => '', 'opis' => '', 'kategoria' => $pole('kategorie'), 'zrodlo' => 'https://www.kobylka.pl' . $w[1]];
    }
    return $wynik;
}

/** Kanał aktualności → ['zmiany', 'wydarzenia', 'aktualnosci', 'adresy']. */
function zKanalu(string $xml): ?array
{
    $f = @simplexml_load_string($xml, 'SimpleXMLElement', LIBXML_NOCDATA | LIBXML_NONET);
    if (!$f || !isset($f->entry)) {
        return null;
    }
    $w = ['zmiany' => [], 'wydarzenia' => [], 'aktualnosci' => [], 'adresy' => []];
    foreach ($f->entry as $e) {
        $url = (string)$e->link['href'];
        if (!preg_match('~^https://(www\.)?kobylka\.pl/~', $url)) {
            continue;
        }
        $tytul = trim((string)$e->title);
        $dzien = substr((string)$e->updated, 0, 10);
        $w['adresy'][] = $url;
        $w['zmiany'] = array_merge($w['zmiany'], zmiany($tytul, (string)$e->content, $dzien, $url));
        $w['wydarzenia'] = array_merge($w['wydarzenia'], wydarzeniaZAktualnosci($tytul, (string)$e->content, $dzien, $url));
        if (!preg_match('~oferta pracy~ui', $tytul)) {
            $nr = preg_match('~aktualnosc-(\d+)~', $url, $x) ? (int)$x[1] : 0; // numer rośnie z publikacją, data „updated” z każdą poprawką
            $w['aktualnosci'][$nr] = ['tytul' => $tytul, 'zajawka' => mb_strimwidth(trim((string)$e->summary), 0, 160, '…'), 'zrodlo' => $url];
        }
    }
    krsort($w['aktualnosci']);
    $w['aktualnosci'] = array_slice(array_values($w['aktualnosci']), 0, 4);
    return $w;
}

function zeStronyPszok(string $html, string $dzis): ?array
{
    if (!preg_match('~Godziny otwarcia PSZOK~ui', $html)) {
        return null;
    }
    return zmiany('PSZOK', $html, $dzis, STRONA_PSZOK, ['pszok']);
}

/** Łączy listy: jeden wpis na dzień i miejsce, nowsze czytanie wygrywa, przeszłe dni wypadają. */
function polacz(array $stare, array $nowe, string $dzis): array
{
    $w = [];
    foreach (array_merge($stare, $nowe) as $z) {
        if (($z['data'] ?? '') >= $dzis) {
            $w[$z['data'] . '|' . $z['co']] = $z;
        }
    }
    ksort($w);
    return array_values($w);
}

function pobierz(string $url): ?string
{
    if (function_exists('curl_init')) {
        $c = curl_init($url);
        curl_setopt_array($c, [CURLOPT_RETURNTRANSFER => true, CURLOPT_FOLLOWLOCATION => true, CURLOPT_MAXREDIRS => 3,
            CURLOPT_CONNECTTIMEOUT => 5, CURLOPT_TIMEOUT => 8, CURLOPT_USERAGENT => 'StacjaKobylka/1.0']);
        $t = curl_exec($c);
        $kod = curl_getinfo($c, CURLINFO_RESPONSE_CODE);
        return is_string($t) && $kod === 200 ? $t : null;
    }
    $t = @file_get_contents($url, false, stream_context_create(['http' => ['timeout' => 8, 'user_agent' => 'StacjaKobylka/1.0']]));
    return is_string($t) ? $t : null;
}

/** Wpisy ze źródeł przeczytanych teraz zastępują stare (poprawiony lub odwołany termin znika), reszta zostaje do swojego dnia. */
function bezZrodel(array $lista, array $adresy): array
{
    return array_values(array_filter($lista, fn($x) => !in_array($x['zrodlo'] ?? '', $adresy, true)));
}

function polaczWydarzenia(array $lista, string $dzis): array
{
    $lista = array_values(array_filter($lista, fn($x) => max($x['data'], $x['data_do'] ?? '') >= $dzis));
    usort($lista, fn($a, $b) => [$a['data'], $a['godzina']] <=> [$b['data'], $b['godzina']]);
    return $lista;
}

function odswiez(array $pamiec, string $dzis, callable $pobierz): array
{
    $xml = $pobierz(KANAL);
    $html = $pobierz(STRONA_PSZOK);
    $a = $xml === null ? null : zKanalu($xml);
    $b = $html === null ? null : zeStronyPszok($html, $dzis);
    $kal = [];
    for ($n = 1; $n <= 5 && $kal !== null; $n++) {
        $h = $pobierz(sprintf(KALENDARZ, $n));
        $str = $h === null ? null : zKalendarza($h);
        $kal = $str === null ? null : array_merge($kal, $str);
        if ($h === null || !str_contains($h, 'wydarzenia-harmonogram-strona-' . ($n + 1) . '.html')) {
            break;
        }
    }
    $adresy = array_merge($a['adresy'] ?? [], $b === null ? [] : [STRONA_PSZOK]);
    $pamiec['zmiany'] = polacz(bezZrodel($pamiec['zmiany'] ?? [], $adresy), array_merge($b ?? [], $a['zmiany'] ?? []), $dzis);
    $pamiec['z_aktualnosci'] = polaczWydarzenia(array_merge(bezZrodel($pamiec['z_aktualnosci'] ?? [], $adresy), $a['wydarzenia'] ?? []), $dzis);
    $pamiec['z_kalendarza'] = polaczWydarzenia($kal ?? $pamiec['z_kalendarza'] ?? [], $dzis);
    $pamiec['aktualnosci'] = $a['aktualnosci'] ?? $pamiec['aktualnosci'] ?? [];
    $pamiec['proba'] = date('c');
    if ($a !== null && $b !== null) {
        $pamiec['sprawdzono'] = date('c');
    }
    if ($a !== null && $kal !== null) {
        $pamiec['sprawdzono_wydarzenia'] = date('c');
    }
    return $pamiec;
}

if (!defined('KOMUNIKATY_TEST')) {
    date_default_timezone_set('Europe/Warsaw');
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-cache');
    header('Access-Control-Allow-Origin: *');
    header('X-LiteSpeed-Cache-Control: no-cache');

    // app/data jest niedostępny z internetu i nie rusza go wdrożenie z Gita
    $folder = is_dir(dirname(__DIR__) . '/app/data') ? dirname(__DIR__) . '/app/data' : sys_get_temp_dir();
    $plik = $folder . '/stacja-komunikaty.json';
    $pamiec = is_file($plik) ? json_decode((string)file_get_contents($plik), true) : null;
    $pamiec = is_array($pamiec) ? $pamiec : [];

    if (time() - (int)strtotime($pamiec['proba'] ?? '2000-01-01') > WAZNOSC_S || !isset($pamiec['z_kalendarza'])) {
        $blokada = @fopen($plik . '.lock', 'c');
        if ($blokada && flock($blokada, LOCK_EX | LOCK_NB)) {
            $pamiec = odswiez($pamiec, date('Y-m-d'), 'pobierz');
            $tmp = $plik . '.tmp';
            if (@file_put_contents($tmp, json_encode($pamiec, JSON_UNESCAPED_UNICODE)) !== false) {
                @rename($tmp, $plik);
            }
            flock($blokada, LOCK_UN);
        }
    }
    echo json_encode(['sprawdzono' => $pamiec['sprawdzono'] ?? null, 'zrodlo' => KANAL,
        'sprawdzono_wydarzenia' => $pamiec['sprawdzono_wydarzenia'] ?? null,
        'zmiany' => polacz($pamiec['zmiany'] ?? [], [], date('Y-m-d')),
        'wydarzenia' => polaczWydarzenia(array_merge($pamiec['z_aktualnosci'] ?? [], $pamiec['z_kalendarza'] ?? []), date('Y-m-d')),
        'aktualnosci' => $pamiec['aktualnosci'] ?? []], JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
}
