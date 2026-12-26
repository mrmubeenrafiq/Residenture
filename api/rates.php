<?php
// One exchange rate for the page: /api/rates.php?c=RUB -> {"c":"RUB","r":21.4,"d":"26 Dec 2026"} (roubles for 1 AED).
// Free daily rates from ExchangeRate-API (credit link is on the page). Kept on our server and refreshed at most every 12 hours.
// If the source is down we keep the last good rates for up to 7 days; after that we send nothing and the page shows AED and USD only.
declare(strict_types=1);
const RATES_FRESH = 43200, RATES_MAX = 604800;

function rates_file(): string { return rtrim((string)(getenv('DPN_RATES_DIR') ?: sys_get_temp_dir()), '/') . '/dpn-rates-aed.json'; }
function rates_get(string $url): ?array {
  $ctx = stream_context_create(['http' => ['timeout' => 4, 'ignore_errors' => true]]);
  $raw = false;
  if (function_exists('curl_init')) {
    $h = curl_init($url);
    curl_setopt_array($h, [CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 4, CURLOPT_CONNECTTIMEOUT => 3, CURLOPT_FOLLOWLOCATION => true]);
    $raw = curl_exec($h);
    if ((int)curl_getinfo($h, CURLINFO_RESPONSE_CODE) !== 200) $raw = false;
  } else { $raw = @file_get_contents($url, false, $ctx); }
  $j = is_string($raw) ? json_decode($raw, true) : null;
  return is_array($j) ? $j : null;
}
/** Accept a rate table only if it is for AED, dated, and agrees with the official USD peg (0.2723) within 2 percent. */
function rates_valid(?array $j): ?array {
  if (!$j || ($j['base_code'] ?? '') !== 'AED' || !is_array($j['rates'] ?? null)) return null;
  $usd = (float)($j['rates']['USD'] ?? 0); $at = (int)($j['time_last_update_unix'] ?? 0);
  if (abs($usd * 3.6725 - 1) > 0.02 || $at < 1700000000) return null;
  $r = [];
  foreach ($j['rates'] as $k => $v) if (preg_match('/^[A-Z]{3}$/', (string)$k) && is_numeric($v) && $v > 0) $r[$k] = (float)$v;
  return ['at' => $at, 'r' => $r];
}
function rates_load(): ?array {
  $f = rates_file();
  $old = is_file($f) ? json_decode((string)file_get_contents($f), true) : null;
  if (!is_array($old) || !isset($old['at'], $old['r'])) $old = null;
  if ($old && time() - (int)filemtime($f) < RATES_FRESH) return $old;
  $lock = @fopen($f . '.lock', 'c');
  if ($old && $lock && !flock($lock, LOCK_EX | LOCK_NB)) return $old; // someone else is refreshing
  $new = rates_valid(rates_get(getenv('DPN_RATES_URL') ?: 'https://open.er-api.com/v6/latest/AED'));
  if ($new) { $t = $f . '.' . getmypid(); if (@file_put_contents($t, json_encode($new)) !== false) @rename($t, $f); return $new; }
  if ($old) { @touch($f, time() - RATES_FRESH + 900); clearstatcache(); return $old; } // try again in 15 minutes
  return null;
}
if (PHP_SAPI === 'cli' && !defined('RATES_HTTP')) return;
header('Content-Type: application/json'); header('X-Robots-Tag: noindex');
$c = strtoupper((string)($_GET['c'] ?? ''));
$t = preg_match('/^[A-Z]{3}$/', $c) ? rates_load() : null;
if (!$t || !isset($t['r'][$c]) || time() - (int)$t['at'] > RATES_MAX) { header('Cache-Control: public, max-age=300'); echo '{}'; exit; }
header('Cache-Control: public, max-age=3600');
echo json_encode(['c' => $c, 'r' => $t['r'][$c], 'd' => gmdate('j M Y', (int)$t['at'])]);
