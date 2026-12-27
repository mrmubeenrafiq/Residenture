<?php
// Listings Vault shared code. Data lives OUTSIDE public_html, in ~/dpn_private/vault.
declare(strict_types=1);
if (basename($_SERVER['SCRIPT_FILENAME'] ?? '') === 'lib.php') { http_response_code(404); exit; }

function vdir(): string {
  // public_html/vault -> account home (/home/u613347052), where dpn_private already lives.
  $home = dirname(__DIR__, 4);
  if (!is_dir($home . '/dpn_private')) $home = getenv('HOME') ?: $home;
  $d = rtrim($home, '/') . '/dpn_private/vault';
  if (!is_dir($d)) mkdir($d, 0700, true);
  return $d;
}
function cfg(): array {
  static $c = null; if ($c !== null) return $c;
  $f = vdir() . '/config.php';
  $c = is_file($f) ? (require $f) : [];
  return $c;
}
function db(): PDO {
  static $p = null; if ($p) return $p;
  $p = new PDO('sqlite:' . vdir() . '/vault.sqlite', null, null, [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION, PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC]);
  $p->exec('PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON; PRAGMA busy_timeout=5000');
  $p->exec(file_get_contents(__DIR__ . '/schema.sql'));
  // Columns added later (off-plan films list, Dec 2026). An older database gets them once; both the website and the engine do this.
  $have = array_column($p->query('PRAGMA table_info(subs)')->fetchAll(), 'name');
  foreach (['name' => "TEXT DEFAULT ''", 'lang' => "TEXT DEFAULT 'en'", 'want' => "TEXT DEFAULT ''", 'last_issue' => 'INTEGER DEFAULT 0'] as $c => $def)
    if (!in_array($c, $have, true)) { try { $p->exec("ALTER TABLE subs ADD COLUMN $c $def"); } catch (PDOException $e) { if (!str_contains($e->getMessage(), 'duplicate column')) throw $e; } }
  return $p;
}
function now(): string { return gmdate('Y-m-d H:i:s'); }
function tok(int $n = 18): string { return rtrim(strtr(base64_encode(random_bytes($n)), '+/', '-_'), '='); }
function h($s): string { return htmlspecialchars((string)$s, ENT_QUOTES, 'UTF-8'); }
function clean($v, int $max = 200): string { $v = trim(preg_replace('/[\x00-\x1F\x7F]+/u', ' ', (string)$v)); return mb_substr($v, 0, $max); }
function digits($v): string { return preg_replace('/\D+/', '', (string)$v); }
// Our own business WhatsApp numbers (last 9 digits). Never a person's number: a button to them would just open our own chat.
function own_phone($v): bool { return in_array(substr(digits($v), -9), ['565879150', '526866137'], true); }
function can_wa($v): bool { return strlen(digits($v)) >= 8 && !own_phone($v); }
function money($v): ?int { $d = digits($v); return $d === '' ? null : (int)$d; }

function ev(?int $listing, ?int $owner, ?int $req, string $kind, string $detail = ''): void {
  db()->prepare('INSERT INTO events(listing_id,owner_id,req_id,at,kind,detail) VALUES(?,?,?,?,?,?)')
    ->execute([$listing, $owner, $req, now(), $kind, mb_substr($detail, 0, 2000)]);
}

// Find or create an owner by email or phone. Never stores ID or card numbers.
function owner_upsert(string $name, string $email, string $phone, string $source): int {
  $email = strtolower(clean($email, 120)); $phone = digits($phone);
  $q = db()->prepare('SELECT id FROM owners WHERE (email<>"" AND email=?) OR (phone<>"" AND phone=?) LIMIT 1');
  $q->execute([$email ?: '-', $phone ?: '-']);
  if ($id = $q->fetchColumn()) {
    db()->prepare('UPDATE owners SET name=COALESCE(NULLIF(?,""),name), email=COALESCE(NULLIF(?,""),email), phone=COALESCE(NULLIF(?,""),phone), updated=? WHERE id=?')
      ->execute([clean($name, 80), $email, $phone, now(), $id]);
    return (int)$id;
  }
  db()->prepare('INSERT INTO owners(name,email,phone,source,created,updated,token) VALUES(?,?,?,?,?,?,?)')
    ->execute([clean($name, 80), $email, $phone, $source, now(), now(), tok()]);
  return (int)db()->lastInsertId();
}

// Merge rule: same owner + same tower/unit, or same owner + type + beds + community = same listing.
function listing_upsert(int $owner, array $L, string $source): int {
  $f = ['goal','type','sub','segment','community','tower','unit','beds','view','size','price','vacant_on','notes'];
  $v = []; foreach ($f as $k) $v[$k] = isset($L[$k]) ? clean($L[$k], $k === 'notes' ? 1000 : 120) : '';
  $v['price'] = money($v['price']); $v['size'] = money($v['size']);
  if ($v['unit'] !== '') {
    $q = db()->prepare('SELECT * FROM listings WHERE owner_id=? AND lower(tower)=lower(?) AND lower(unit)=lower(?) LIMIT 1');
    $q->execute([$owner, $v['tower'], $v['unit']]);
  } else {
    $q = db()->prepare('SELECT * FROM listings WHERE owner_id=? AND type=? AND beds=? AND lower(community)=lower(?) AND goal=? LIMIT 1');
    $q->execute([$owner, $v['type'], $v['beds'], $v['community'], $v['goal']]);
  }
  if ($old = $q->fetch()) {
    $sets = []; $args = [];
    foreach ($f as $k) if ($v[$k] !== '' && $v[$k] !== null && (string)$v[$k] !== (string)$old[$k]) { $sets[] = "$k=?"; $args[] = $v[$k]; }
    if ($v['price'] && (int)$v['price'] !== (int)$old['price']) price_log((int)$old['id'], (int)$v['price']);
    $sets[] = 'updated=?'; $args[] = now(); $args[] = $old['id'];
    db()->prepare('UPDATE listings SET ' . implode(',', $sets) . ' WHERE id=?')->execute($args);
    ev((int)$old['id'], $owner, null, 'merged', $source);
    return (int)$old['id'];
  }
  db()->prepare('INSERT INTO listings(owner_id,goal,type,sub,segment,community,tower,unit,beds,view,size,price,vacant_on,notes,status,source,created,updated,token)
    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,"available",?,?,?,?)')
    ->execute([$owner, $v['goal'], $v['type'], $v['sub'], $v['segment'] ?: segment_of($v['type']), $v['community'], $v['tower'], $v['unit'], $v['beds'], $v['view'], $v['size'], $v['price'], $v['vacant_on'], $v['notes'], $source, now(), now(), tok()]);
  $id = (int)db()->lastInsertId();
  if ($v['price']) price_log($id, (int)$v['price']);
  ev($id, $owner, null, 'created', $source);
  return $id;
}
// Where a form was sent from, read from the Referer the browser sends with same-site requests: the page path and any
// campaign tags (utm_*, Facebook or Google click ids), plus the visitor country when the CDN gives one. Other sites are ignored.
function form_origin(string $referer, string $country = ''): array {
  $o = []; $u = parse_url($referer);
  if (is_array($u) && preg_match('#^(www\.)?dubaipropertynest\.com$#i', $u['host'] ?? '')) {
    $o['Sent from page'] = clean($u['path'] ?? '/', 120);
    parse_str($u['query'] ?? '', $q); $t = [];
    foreach (['source', 'medium', 'campaign', 'content'] as $k) if (isset($q["utm_$k"]) && is_string($q["utm_$k"]) && trim($q["utm_$k"]) !== '') $t[] = "$k=" . clean($q["utm_$k"], 60);
    if (isset($q['fbclid'])) $t[] = 'click=facebook';
    if (isset($q['gclid'])) $t[] = 'click=google';
    if ($t) $o['Campaign'] = implode(', ', $t);
  }
  $c = strtoupper(clean($country, 2));
  if (preg_match('/^[A-Z]{2}$/', $c) && $c !== 'XX' && $c !== 'T1') $o['Visitor country'] = $c;
  return $o;
}

// General website forms (xlead, clead, hlead) also let owners offer a property. Returns the listing goal, or '' for a buyer or tenant need.
function seller_goal(string $kind, string $intent): string {
  $i = strtolower(trim($intent));
  if ($kind === 'xlead') return ['sell' => 'Sell', 'land-sell' => 'Sell', 'let-home' => 'Rent out', 'lease-out' => 'Rent out'][$i] ?? '';
  if ($kind === 'clead' || $kind === 'hlead') return ['sell' => 'Sell', 'sub-lease out' => 'Rent out'][$i] ?? '';
  return '';
}

// Turns a seller's general form into listing fields. Answers with no listing column are kept as "Form: label: value" note lines.
function seller_listing(string $kind, array $a, string $goal): array {
  $s = fn($k, $m = 120) => clean(is_string($a[$k] ?? null) ? $a[$k] : '', $m);
  if ($kind === 'xlead') {
    $type = $s('ot') ?: $s('pt') ?: $s('ct') ?: $s('lt');
    $L = ['type' => $type, 'beds' => $s('bd', 20), 'community' => $s('c') ?: $s('ar'), 'size' => $s('sz')];
    $extra = ['Emirate' => $s('Emirate')];             // labelled key only exists when the field was shown
  } else {                                             // clead: n = page item, t = industrial kind, h = hotel category, k = school kind
    $type = $s('t') ?: $s('ty') ?: $s('n') ?: $s('pt');
    $L = ['type' => $type, 'beds' => $s('bd', 20), 'community' => $s('l') ?: $s('c'), 'size' => $s('z')];
    $extra = ['Hotel category' => $s('h'), 'Looking for' => $s('k'), 'Rooms' => $s('r'), 'Page' => $s('n')];
  }
  $L['goal'] = $goal; $L['segment'] = segment_of($type);
  if (preg_match('/land|plot/i', $type)) $L['sub'] = $type;
  $notes = [];
  foreach ($extra as $k => $v) if ($v !== '' && !($k === 'Page' && $v === $type)) $notes[] = "Form: $k: $v";
  $L['notes'] = implode("\n", $notes);
  return $L;
}

function price_log(int $id, int $price): void { db()->prepare('INSERT INTO prices(listing_id,at,price) VALUES(?,?,?)')->execute([$id, now(), $price]); }

function segment_of(string $type): string {
  $t = strtolower($type);
  foreach (['Commercial' => ['office','shop','retail','showroom','building','hotel'], 'Land' => ['plot','land'],
            'Industrial' => ['warehouse','factory','labour','staff','industrial'], 'Healthcare & education' => ['hospital','clinic','school','pharmacy']] as $s => $ks)
    foreach ($ks as $k) if (str_contains($t, $k)) return $s;
  return 'Residential';
}

// Which key details are still missing on a listing (shown as a flag and asked politely later).
function missing(array $l, array $o = []): array {
  $m = [];
  if ($l['type'] === '') $m[] = 'property type';
  if ($l['goal'] === '') $m[] = 'sale or rent';
  if ($l['community'] === '' && $l['tower'] === '') $m[] = 'location';
  if ($l['segment'] === 'Residential' && $l['beds'] === '') $m[] = 'bedrooms';
  if ($l['segment'] !== 'Residential' && !$l['size']) $m[] = 'size';
  if (!$l['price']) $m[] = 'price';
  if ($l['goal'] === 'Rent out' && $l['vacant_on'] === '') $m[] = 'vacancy date';
  if ($o && empty($o['_masked']) && ($o['email'] ?? '') === '' && ($o['phone'] ?? '') === '') $m[] = 'contact';
  return $m;
}

// Colour dot: green = confirmed in the last 30 days, red = needs a call, amber = quiet.
function dot(array $l): string {
  $t = time(); $rep = $l['last_reply_at'] ? strtotime($l['last_reply_at']) : 0; $made = strtotime($l['created']);
  if ($l['status'] === 'unconfirmed') return 'r';
  $vac = $l['vacant_on'] ? (strtotime($l['vacant_on']) - $t) / 86400 : 999;
  if ($vac >= 0 && $vac <= 7 && $t - $rep > 14 * 86400) return 'r';
  if ($rep && $t - $rep <= 30 * 86400) return 'g';
  if ($t - max($rep, $made) >= 90 * 86400) return 'r';
  if (!$rep && $t - $made <= 30 * 86400) return 'g';
  return 'a';
}
function priority(array $l): int {
  $p = ['r' => 300, 'a' => 200, 'g' => 100][dot($l)];
  if ($l['vacant_on']) { $d = (strtotime($l['vacant_on']) - time()) / 86400; if ($d >= 0 && $d <= 45) $p += (int)(60 - $d); }
  if ($l['status'] === 'available') $p += 20;
  return $p;
}

// ---- Subscribe funnel (double opt-in market notes) ----
function sub_log(int $id, string $what): void { db()->prepare('INSERT INTO subs_log(sub_id,at,what) VALUES(?,?,?)')->execute([$id, now(), mb_substr($what, 0, 300)]); }
// True when this address must never be emailed: our suppression list (STOP, complaints, bounces) or an owner/client who unsubscribed.
function email_blocked(string $email): bool {
  $email = strtolower(trim($email)); if ($email === '') return true;
  $f = dirname(vdir()) . '/_Shared/suppression_list.csv';
  if (is_file($f)) { foreach (file($f, FILE_IGNORE_NEW_LINES) ?: [] as $ln) { if (stripos($ln, $email) !== false) return true; } }
  foreach (['owners', 'reqs'] as $tb) { $q = db()->prepare("SELECT 1 FROM $tb WHERE lower(email)=? AND unsub=1 LIMIT 1"); $q->execute([$email]); if ($q->fetchColumn()) return true; }
  return false;
}
// Tower name for a link token (listing, owner or client need). Empty when unknown.
function tower_for_token(string $t): string {
  if (strlen($t) < 20) return '';
  $q = db()->prepare('SELECT tower,community FROM listings WHERE token=?'); $q->execute([$t]); if ($r = $q->fetch()) return $r['tower'] ?: $r['community'];
  $q = db()->prepare('SELECT l.tower,l.community FROM owners o JOIN listings l ON l.owner_id=o.id WHERE o.token=? ORDER BY l.id DESC LIMIT 1'); $q->execute([$t]); if ($r = $q->fetch()) return $r['tower'] ?: $r['community'];
  $q = db()->prepare('SELECT community FROM reqs WHERE token=?'); $q->execute([$t]); return (string)($q->fetchColumn() ?: '');
}
function sub_link(string $t, string $act): string { return 'https://dubaipropertynest.com/subscribe/?' . $act . '=' . $t; }
