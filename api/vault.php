<?php
// Receives website form submissions and saves them in the Listings Vault. Public, so it only ever writes.
declare(strict_types=1);
require __DIR__ . '/../vault/lib.php';
header('Content-Type: application/json'); header('X-Robots-Tag: noindex');
if ($_SERVER['REQUEST_METHOD'] !== 'POST') { http_response_code(405); echo '{"ok":false}'; exit; }
$origin = $_SERVER['HTTP_ORIGIN'] ?? '';
if ($origin !== '' && !preg_match('#^https://(www\.)?dubaipropertynest\.com$#', $origin)) { http_response_code(403); echo '{"ok":false}'; exit; }
$in = json_decode(file_get_contents('php://input', false, null, 0, 20000) ?: '', true);
if (!is_array($in) || !empty($in['hp'])) { echo '{"ok":true}'; exit; } // honeypot: bots get a quiet "ok"

// Rate limit: 8 submissions per IP per hour.
$ip = hash('sha256', ($_SERVER['REMOTE_ADDR'] ?? '') . (cfg()['secret'] ?? ''));
db()->prepare('DELETE FROM hits WHERE at<?')->execute([time() - 3600]);
$n = db()->prepare('SELECT COUNT(*) FROM hits WHERE ip=?'); $n->execute([$ip]);
if ((int)$n->fetchColumn() >= 8) { http_response_code(429); echo '{"ok":false}'; exit; }
db()->prepare('INSERT INTO hits VALUES(?,?)')->execute([$ip, time()]);

$kind = clean($in['kind'] ?? '', 20); $a = is_array($in['a'] ?? null) ? $in['a'] : [];
$g = fn($k, $m = 120) => clean(is_string($a[$k] ?? null) ? $a[$k] : '', $m);
// Find contact details whatever the form calls its fields.
$email = ''; $phone = '';
foreach ($a as $k => $v) { if (!is_string($v)) continue;
  if ($email === '' && filter_var(trim($v), FILTER_VALIDATE_EMAIL)) $email = strtolower(trim($v));
  if ($phone === '' && preg_match('/^(wa|w|phone|mobile|whatsapp|m)$|whatsapp|mobile/i', (string)$k) && strlen(digits($v)) >= 7) $phone = $v; }
if ($kind === 'list' && $g('wa') !== '') { // add the country code unless the number already starts with it
  $cc = digits($g('cc', 6)); $wa = ltrim(digits($g('wa', 20)), '0');
  $phone = ($cc !== '' && strpos($wa, $cc) !== 0) ? $cc . $wa : $wa; }
if ($kind !== 'list' && $g('w') !== '' && $g('wc') !== '' && digits($phone) === digits($g('w'))) { // general form: country code box + number box
  $cc = digits($g('wc', 6)); $w = ltrim(digits($g('w', 20)), '0');
  $phone = strpos($w, $cc) === 0 ? $w : $cc . $w; }
if ($email === '' && strlen(digits($phone)) < 7) { http_response_code(422); echo '{"ok":false}'; exit; }

// An owner who wants to sell, rent out or lease out on a general form is a LISTING, not a buyer or tenant need.
$goal = seller_goal($kind, $g('i', 40));
if ($goal !== '') {
  $L = seller_listing($kind, $a, $goal);
  $o = owner_upsert($g('name', 80), $email, $phone, 'website');
  $lid = listing_upsert($o, $L, 'website ' . $kind);
  ev($lid, $o, null, 'form', clean(implode("\n", array_map(fn($k, $v) => "$k: " . (is_string($v) ? $v : ''), array_keys($a), $a)), 2000));
  echo json_encode(['ok' => true]); exit;
}

if ($kind === 'list') {
  $vac = $g('vac') === 'On a date' ? $g('vdate', 20) : $g('vac', 40);
  $isDate = (bool)preg_match('/^\d{4}-\d\d-\d\d$/', $vac);
  $o = owner_upsert($g('name', 80), $email, $phone, 'website');
  listing_upsert($o, ['goal' => $g('goal'), 'type' => $g('sub') ?: $g('type'), 'sub' => $g('sub'), 'segment' => segment_of($g('sub') ?: $g('type')),
    'community' => $g('community'), 'beds' => $g('bd', 20), 'view' => $g('view'), 'size' => $g('size'), 'price' => $g('price'),
    'vacant_on' => $isDate ? $vac : '', 'notes' => (!$isDate && $vac !== '') ? "Vacant: $vac" : ''], 'website');
  echo json_encode(['ok' => true]); exit;
}
// An owner offering a property (sell, lease out, sub-lease out) from an enquiry form is a listing, not a need.
$i = strtolower($g('i', 40));
$goal = in_array($i, ['sell', 'land-sell'], true) ? 'Sell'
  : (in_array($i, ['let-home', 'lease-out', 'sub-lease out'], true) ? 'Rent out' : '');
if ($goal !== '' && in_array($kind, ['xlead', 'clead'], true)) {
  $type = $g('ty') ?: ($g('lt') ?: ($g('ot') ?: ($g('ct') ?: $g('pt'))));
  $notes = []; foreach ($a as $k => $v) if (is_string($v) && trim($v) !== '' && preg_match('/\s/', (string)$k)) $notes[] = clean($k, 40) . ': ' . clean($v, 300);
  $o = owner_upsert('', $email, $phone, 'website');
  listing_upsert($o, ['goal' => $goal, 'type' => $type, 'segment' => segment_of($type), 'community' => $g('ar') ?: ($g('l') ?: $g('c')),
    'beds' => $g('bd', 20), 'size' => $g('sz') ?: $g('z'), 'notes' => implode("\n", array_slice($notes, 0, 20))], 'website');
  echo json_encode(['ok' => true]); exit;
}
// Every other form is a buyer or tenant need, kept on the Requirements shelf.
$lines = []; foreach ($a as $k => $v) if (is_string($v) && trim($v) !== '' && $k !== 'hp') $lines[] = clean($k, 40) . ': ' . clean($v, 300);
$details = implode("\n", array_slice($lines, 0, 30));
$pick = function (array $keys) use ($a) { foreach ($a as $k => $v) foreach ($keys as $want) if (is_string($v) && stripos((string)$k, $want) !== false) return clean($v); return ''; };
$name = $pick(['name']); $intent = $pick(['want to', 'like to', 'intent', 'looking']); $type = $pick(['type', 'property']); $beds = $pick(['bed']);
$comm = $pick(['communit', 'location', 'area']); $budget = $pick(['budget', 'investment', 'range', 'price']); $move = $pick(['move', 'when']);
// Same person sending again within a day updates the same need instead of making a copy.
$q = db()->prepare('SELECT id FROM reqs WHERE ((email<>"" AND email=?) OR (phone<>"" AND phone=?)) AND created>? LIMIT 1');
$q->execute([$email ?: '-', digits($phone) ?: '-', gmdate('Y-m-d H:i:s', time() - 86400)]);
if ($rid = $q->fetchColumn()) {
  db()->prepare('UPDATE reqs SET details=?, intent=?, type=?, beds=?, community=?, budget=?, move_in=?, updated=? WHERE id=?')->execute([$details, $intent, $type, $beds, $comm, $budget, $move, now(), $rid]);
} else {
  db()->prepare('INSERT INTO reqs(name,email,phone,intent,type,beds,community,budget,move_in,source,details,created,updated,token) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)')
    ->execute([$name, $email, digits($phone), $intent, $type, $beds, $comm, $budget, $move, 'website ' . $kind, $details, now(), now(), tok()]);
  ev(null, null, (int)db()->lastInsertId(), 'created', 'website ' . $kind);
}
echo json_encode(['ok' => true]);
