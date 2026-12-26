<?php
// Tells the page which country the visitor is in (two letters, for example FR), so the site can open in their language.
// Uses the host's own country data (Hostinger GeoIP, switched on in this folder's .htaccess) or Cloudflare's header. Nothing is stored.
declare(strict_types=1);
header('Content-Type: application/json'); header('Cache-Control: private, no-store'); header('X-Robots-Tag: noindex');
$c = '';
foreach (['HTTP_CF_IPCOUNTRY', 'GEOIP_COUNTRY_CODE', 'REDIRECT_GEOIP_COUNTRY_CODE', 'HTTP_X_COUNTRY_CODE'] as $k) {
  $v = strtoupper(trim((string)($_SERVER[$k] ?? '')));
  if (preg_match('/^[A-Z]{2}$/', $v) && !in_array($v, ['XX', 'T1', 'A1', 'A2', 'O1'], true)) { $c = $v; break; }
}
echo json_encode(['c' => $c]);
