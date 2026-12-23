<?php
// Listings Vault dashboard (private, password protected). Phone first.
declare(strict_types=1);
require __DIR__ . '/lib.php';
header('X-Robots-Tag: noindex, nofollow'); header('X-Frame-Options: DENY'); header('Referrer-Policy: no-referrer');
header("Content-Security-Policy: default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; script-src 'self' 'unsafe-inline'");
session_set_cookie_params(['lifetime' => 60 * 60 * 24 * 30, 'path' => '/vault/', 'secure' => true, 'httponly' => true, 'samesite' => 'Strict']);
function guest_cookie_off(): void { setcookie('dpng', '', ['expires' => 1, 'path' => '/vault/', 'secure' => true, 'httponly' => true, 'samesite' => 'Strict']); }
// A guest never shares the owner's cookie. The owner session (dpnv) always wins. Guests get their own cookie (dpng).
$gReq = isset($_GET['g']) || isset($_POST['gclaim']);
if ($gReq && isset($_COOKIE['dpnv'])) { header('Location: ./'); exit; }   // a device that already has the owner cookie never sees the guest tap page
if ($gReq) { session_name('dpng'); session_start(); }                       // guest link: own cookie only, no owner cookie is created
else {
  session_name('dpnv'); session_start();
  if (empty($_SESSION['ok']) && !isset($_POST['pw']) && !isset($_GET['logout']) && isset($_COOKIE['dpng'])) {
    $gid_c = (string)$_COOKIE['dpng']; session_write_close(); session_name('dpng');
    session_id(preg_match('/^[A-Za-z0-9,-]{22,128}$/', $gid_c) ? $gid_c : ''); session_start();
  }
}
if (session_name() === 'dpng' && empty($_SESSION['guest'])) unset($_SESSION['ok']);   // a guest session can only ever be a guest
$C = cfg(); $WA = '971565879150';
require_once __DIR__ . '/mail.php';
require __DIR__ . '/guest.php'; $GUEST = false; $GUEST_UNTIL = '';

// ---------- login ----------
function page_top(string $title, string $meta = 'LISTINGS VAULT'): void { ?>
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title><?= h($title) ?></title><link rel="icon" href="/favicon.svg"><link rel="manifest" href="/vault/manifest.webmanifest"><link rel="apple-touch-icon" href="/vault/icons/apple-touch-icon.png"><meta name="theme-color" content="#ffffff"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="DPN Vault"><meta name="apple-mobile-web-app-status-bar-style" content="default"><link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700&display=swap" rel="stylesheet"><link rel="stylesheet" href="vault.css?v=1"></head>
<body><header class="hd"><a href="./"><img src="/favicon.svg" alt="" width="26" height="26"><b>Dubai Property Nest</b></a><span class="meta"><?= h($meta) ?></span></header><main>
<?php if (!empty($GLOBALS['GUEST'])): ?><div style="margin:0 16px 6px;padding:8px 12px;background:#FFFDF5;border-left:3px solid #D4A017;font-size:12px;color:#4A4A4A">Demo view, read only. Private details are hidden. Ends <?= h($GLOBALS['GUEST_UNTIL']) ?> (Dubai time).</div><?php endif; ?>
<?php }
function page_end(): void { ?></main><footer class="ft"><span class="fl"><img src="/favicon.svg" alt="" width="18" height="18"> Dubai Property Nest</span><span>HOMES, LAND AND BEYOND</span></footer><script src="vault.js?v=1"></script></body></html><?php exit; }

$fail = '';
// ---------- guest demo link (one tap, first use only) ----------
if (isset($_GET['g']) || isset($_POST['gclaim'])) {
  if (!empty($_SESSION['ok']) && empty($_SESSION['guest'])) { header('Location: ./'); exit; }   // an owner is never touched and never uses a link up
  $gt = (string)($_POST['gclaim'] ?? $_GET['g'] ?? ''); $ended = false;
  if (isset($_POST['gclaim'])) {                                      // only a real tap uses the link, so chat previews cannot burn it
    $gid = guest_claim($gt);
    if ($gid) { session_regenerate_id(true); $_SESSION = ['ok' => 1, 'guest' => $gid]; header('Location: ./'); exit; }
    sleep(1); $ended = true;
  }
  page_top('Vault guest view', 'GUEST VIEW'); ?>
  <section class="pad"><?php if ($ended): ?><h1 class="h1">This guest link has ended</h1><p class="gray">It was already opened, or it is older than 24 hours. Please ask for a new one.</p>
  <?php else: ?><h1 class="h1">Welcome to the Dubai Property Nest vault</h1><p class="gray">This is a private demo of our listings and leads app. It is read only and personal contact details are hidden. The link works once and stops after 24 hours.</p>
  <form method="post" class="f"><input type="hidden" name="gclaim" value="<?= h($gt) ?>"><button class="btn">Open the demo</button></form><?php endif; ?></section>
  <?php page_end();
}
if (isset($_POST['pw'])) {
  $pw = (string)$_POST['pw'];
  if (empty($C['pw_hash'])) {
    // First time: the setup code from the server proves it is you, then you choose your own password.
    if (!empty($C['setup']) && hash_equals((string)$C['setup'], (string)($_POST['setup'] ?? '')) && strlen($pw) >= 10) {
      $C['pw_hash'] = password_hash($pw, PASSWORD_DEFAULT); unset($C['setup']);
      file_put_contents(vdir() . '/config.php', '<?php return ' . var_export($C, true) . ';', LOCK_EX);
      session_regenerate_id(true); $_SESSION['ok'] = 1; guest_cookie_off(); header('Location: ./'); exit;
    } else $fail = 'Please check the setup code, and use at least 10 characters.';
  } elseif (password_verify($pw, (string)$C['pw_hash'])) { session_regenerate_id(true); $_SESSION['ok'] = 1; guest_cookie_off(); header('Location: ./'); exit; }
  else { sleep(2); $fail = 'That password did not match.'; }
}
if (isset($_GET['logout'])) { $_SESSION = []; session_destroy(); guest_cookie_off(); header('Location: ./'); exit; }
if (empty($_SESSION['ok'])) {
  page_top('Vault sign in'); $first = empty($C['pw_hash']); ?>
  <section class="pad"><h1 class="h1"><?= $first ? 'Create your vault password' : 'Welcome back' ?></h1>
  <form method="post" class="f"><?php if ($first): ?><label>Setup code<input name="setup" autocomplete="off" required></label><?php endif; ?>
  <label><?= $first ? 'Choose a password (10 or more characters)' : 'Password' ?><input type="password" name="pw" autocomplete="<?= $first ? 'new-password' : 'current-password' ?>" required></label>
  <?php if ($fail): ?><p class="err"><?= h($fail) ?></p><?php endif; ?><button class="btn">Open the vault</button></form></section>
  <?php page_end();
}
if (!empty($_SESSION['guest'])) {                                      // guest: checked on the server every single request
  $gr = guest_row((int)$_SESSION['guest']);
  if (!$gr) { $_SESSION = []; session_destroy(); guest_cookie_off(); page_top('Vault guest view', 'GUEST VIEW'); ?>
    <section class="pad"><h1 class="h1">This guest access has ended</h1><p class="gray">Please ask for a new link.</p></section><?php page_end(); }
  $GUEST = true; $GUEST_UNTIL = guest_dubai($gr['expires']);
  if ($_SERVER['REQUEST_METHOD'] !== 'GET') { http_response_code(403); exit('This demo view is read only.'); }
  if (array_diff(array_keys($_GET), ['tab', 'f', 'l', 'r'])) { header('Location: ./'); exit; }   // no export, add forms, owner pages, mail
}
if (empty($_SESSION['csrf'])) $_SESSION['csrf'] = tok();
$csrf = $_SESSION['csrf'];

// ---------- actions (all POST + CSRF) ----------
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
  if (!hash_equals($csrf, (string)($_POST['csrf'] ?? ''))) { http_response_code(400); exit('Please reload the page.'); }
  $act = (string)($_POST['act'] ?? ''); $id = (int)($_POST['id'] ?? 0); $back = './';
  if ($act === 'status' && $id) {
    $st = in_array($_POST['status'] ?? '', ['available','reserved','sold','rented','unconfirmed','withdrawn'], true) ? $_POST['status'] : 'available';
    db()->prepare('UPDATE listings SET status=?, updated=?, silences=CASE WHEN ?="available" THEN 0 ELSE silences END WHERE id=?')->execute([$st, now(), $st, $id]);
    ev($id, null, null, 'status', $st); $back = "?l=$id";
  } elseif ($act === 'note' && $id && trim($_POST['note'] ?? '') !== '') {
    $kind = in_array($_POST['kind'] ?? '', ['call','whatsapp','note'], true) ? $_POST['kind'] : 'note';
    $lid = ($_POST['on'] ?? '') === 'listing' ? $id : null; $rid = ($_POST['on'] ?? '') === 'req' ? $id : null; $oid = ($_POST['on'] ?? '') === 'owner' ? $id : null;
    ev($lid, $oid, $rid, $kind, clean($_POST['note'], 1500));
    if ($lid && $kind !== 'note') db()->prepare('UPDATE listings SET last_reply_at=?, last_reply_what=? WHERE id=?')->execute([now(), ucfirst($kind) . ' note', $lid]);
    $back = $lid ? "?l=$lid" : ($rid ? "?r=$rid" : "?o=$oid");
  } elseif ($act === 'save' && $id) {
    $q = db()->prepare('SELECT * FROM listings WHERE id=?'); $q->execute([$id]); $old = $q->fetch();
    if ($old) {
      $f = ['goal','type','segment','community','tower','unit','beds','view','vacant_on','lease_end','notes']; $sets = []; $args = [];
      foreach ($f as $k) { $sets[] = "$k=?"; $args[] = clean($_POST[$k] ?? '', $k === 'notes' ? 1500 : 120); }
      foreach (['size','price'] as $k) { $sets[] = "$k=?"; $args[] = money($_POST[$k] ?? ''); }
      $np = money($_POST['price'] ?? ''); if ($np && $np !== (int)$old['price']) price_log($id, $np);
      $args[] = now(); $args[] = $id;
      db()->prepare('UPDATE listings SET ' . implode(',', $sets) . ', updated=? WHERE id=?')->execute($args);
      ev($id, (int)$old['owner_id'], null, 'edited', '');
    }
    $back = "?l=$id";
  } elseif ($act === 'new') {
    $o = owner_upsert((string)($_POST['name'] ?? ''), (string)($_POST['email'] ?? ''), (string)($_POST['phone'] ?? ''), clean($_POST['source'] ?? 'manual', 40));
    $lid = listing_upsert($o, $_POST, clean($_POST['source'] ?? 'manual', 40)); $back = "?l=$lid";
  } elseif ($act === 'newreq') {
    db()->prepare('INSERT INTO reqs(name,email,phone,intent,type,beds,community,budget,move_in,nationality,source,details,created,updated,token) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)')
      ->execute([clean($_POST['name'] ?? '', 80), strtolower(clean($_POST['email'] ?? '')), digits($_POST['phone'] ?? ''), clean($_POST['intent'] ?? ''), clean($_POST['type'] ?? ''),
        clean($_POST['beds'] ?? '', 20), clean($_POST['community'] ?? ''), clean($_POST['budget'] ?? ''), clean($_POST['move_in'] ?? '', 40), clean($_POST['nationality'] ?? '', 60),
        clean($_POST['source'] ?? 'manual', 40), clean($_POST['details'] ?? '', 1500), now(), now(), tok()]);
    $back = '?r=' . db()->lastInsertId();
  } elseif ($act === 'mailq' && $id) {
    $back = mail_queue($id);
  } elseif ($act === 'guestnew') {
    $g = guest_issue(); $_SESSION['guest_new'] = [guest_url($g['token']), guest_dubai($g['expires'])]; $back = '?guest=1';
  } elseif ($act === 'guestoff' && $id) {
    guest_revoke($id); $back = '?guest=1';
  } elseif ($act === 'reqset' && $id) {
    if (isset($_POST['hot'])) db()->prepare('UPDATE reqs SET hot=1-hot, updated=? WHERE id=?')->execute([now(), $id]);
    if (isset($_POST['close'])) db()->prepare('UPDATE reqs SET status=CASE status WHEN "open" THEN "closed" ELSE "open" END, updated=? WHERE id=?')->execute([now(), $id]);
    $back = "?r=$id";
  }
  header('Location: ' . $back); exit;
}

// ---------- helpers ----------
$owners = []; foreach (db()->query('SELECT * FROM owners ORDER BY created DESC, id DESC') as $o) $owners[$o['id']] = $o; // newest first everywhere
$L = db()->query('SELECT * FROM listings ORDER BY created DESC, id DESC')->fetchAll();
// Days until vacant: a picked date, else the form's choice kept in notes ("Vacant now" and so on); null when unknown.
function vac_days(array $l, int $t): ?int { if ($l['vacant_on']) return (int)floor((strtotime($l['vacant_on']) - $t) / 86400);
  $w = ['Vacant now' => 0, 'Within 1 month' => 30, 'In 2 to 3 months' => 75]; return preg_match('/^Vacant: (.+)$/m', (string)$l['notes'], $m) && isset($w[trim($m[1])]) ? $w[trim($m[1])] : null; }
$R = db()->query('SELECT * FROM reqs WHERE status<>"moved" ORDER BY created DESC, id DESC')->fetchAll();
if ($GUEST) { $owners = guest_mask_owners($owners); $R = guest_mask_reqs($R); $L = guest_mask_listings($L); }   // names to first name and initial, no email, no phone
function ago(?string $t): string { if (!$t) return 'never'; $d = (int)floor((time() - strtotime($t)) / 86400); return $d <= 0 ? 'today' : ($d === 1 ? 'yesterday' : "$d days ago"); }
function aed($p, string $goal = ''): string { return $p ? 'AED ' . number_format((int)$p) . ($goal === 'Rent out' ? ' per year' : '') : '[PRICE]'; }
function title(array $l): string { $b = $l['beds'] !== '' ? ($l['beds'] === 'Studio' ? 'Studio' : $l['beds'] . ' bed ') : ''; return trim($b . ' ' . strtolower($l['type'] ?: 'property') . ($l['tower'] ? ', ' . $l['tower'] : '') . ($l['unit'] ? ' ' . $l['unit'] : '')); }
// WhatsApp Business first (rule 23 Dec 2026): on Android the link asks the Business app (com.whatsapp.w4b) to open the chat;
// if it is not installed, Chrome follows browser_fallback_url, the normal wa.me link, which opens personal WhatsApp. Elsewhere plain wa.me.
function wa(string $phone, string $text): string {
  $web = 'https://wa.me/' . digits($phone) . '?text=' . rawurlencode($text);
  if (!preg_match('/Android/i', $_SERVER['HTTP_USER_AGENT'] ?? '')) return $web;
  return 'intent://send/?phone=' . digits($phone) . '&text=' . rawurlencode($text) . '#Intent;scheme=whatsapp;package=com.whatsapp.w4b;S.browser_fallback_url=' . rawurlencode($web) . ';end';
}
function matches(array $r, array $L): array {
  $want = stripos($r['intent'] . ' ' . $r['details'], 'rent') !== false || stripos($r['intent'], 'lease') !== false ? 'Rent out' : 'Sell';
  $bud = money($r['budget']); $out = [];
  foreach ($L as $l) {
    if ($l['status'] !== 'available' || $l['goal'] !== $want) continue;
    $s = 1;
    if ($r['type'] && stripos($l['type'] . ' ' . $l['sub'], rtrim($r['type'], 's')) !== false) $s += 2;
    if ($r['beds'] !== '' && $l['beds'] === $r['beds']) $s += 2;
    foreach (preg_split('/[,;]/', $r['community']) as $c) if (trim($c) !== '' && stripos($l['community'] . ' ' . $l['tower'], trim($c)) !== false) { $s += 3; break; }
    if ($bud && $l['price'] && $l['price'] > $bud * 1.1) continue;
    if ($s >= 4) $out[] = [$s, $l];
  }
  usort($out, fn($a, $b) => $b[0] <=> $a[0]); return array_slice(array_column($out, 1), 0, 3);
}
function card(array $l, array $o, string $WA): void {
  $mis = missing($l, $o); $d = dot($l); $vac = $l['vacant_on'] ? ' · Vacant ' . date('j M', strtotime($l['vacant_on'])) : (preg_match('/^Vacant: (.+)$/m', (string)$l['notes'], $vm) ? ' · ' . $vm[1] : '');
  $txt = "Hello" . ($o['name'] ? ' ' . explode(' ', $o['name'])[0] : '') . ", this is Dubai Property Nest. Thank you for trusting us with your " . title($l) . ". May I kindly ask if it is still available?"; ?>
  <article class="card" data-s="<?= h(strtolower(implode(' ', [$l['community'], $l['tower'], $l['unit'], $l['type'], $l['beds'], $l['sub'], $o['name']]))) ?>" data-goal="<?= h($l['goal']) ?>" data-seg="<?= h($l['segment']) ?>" data-st="<?= h($l['status']) ?>" data-p="<?= priority($l) ?>" data-mis="<?= $mis ? 1 : 0 ?>" data-vac="<?= h($l['vacant_on']) ?>">
    <div class="lab"><span class="dot <?= $d ?>"></span><?= h($l['community'] ?: $l['tower'] ?: 'Location missing') ?> · <?= h($l['goal'] === 'Rent out' ? 'Rent' : ($l['goal'] ?: 'Sale or rent?')) ?><?= h($vac) ?><?= $l['status'] !== 'available' ? ' · ' . h(strtoupper($l['status'])) : '' ?></div>
    <a class="ttl" href="?l=<?= (int)$l['id'] ?>"><?= h(ucfirst(title($l))) ?></a>
    <div class="price"><?= h(aed($l['price'], $l['goal'])) ?></div>
    <?php if ($mis): ?><div class="miss">Details missing: <?= h(implode(', ', $mis)) ?></div><?php endif; ?>
    <div class="lln small">Updated <?= h(ago($l['updated'])) ?><br>Last sent: <?= h($l['last_sent_what'] ? $l['last_sent_what'] . ', ' . ago($l['last_sent_at']) : 'nothing yet') ?><br>Last reply: <?= h($l['last_reply_what'] ? $l['last_reply_what'] . ', ' . ago($l['last_reply_at']) : 'no reply yet') ?></div>
    <div class="row"><?php if (can_wa($o['phone'])): ?><a class="btn" href="<?= h(wa($o['phone'], $txt)) ?>" target="_blank" rel="noopener">WhatsApp owner</a><?php else: ?><span class="small gray">Phone needed</span><?php endif; ?><a class="btn ghost" href="?l=<?= (int)$l['id'] ?>">Open</a></div>
  </article>
<?php }

// ---------- guest links (owner only) ----------
if (isset($_GET['guest'])) {
  $new = $_SESSION['guest_new'] ?? null; unset($_SESSION['guest_new']); page_top('Guest links', 'GUEST LINKS'); ?>
  <section class="pad"><a class="back" href="./">Back</a><h1 class="h1">Guest demo link</h1>
  <p class="gray small">One link for one person. It works for the first open only, stops 24 hours after you make it, is read only and hides owner and client phones, emails and surnames. Do not open it on your own phone, it is meant for the guest.</p>
  <?php if ($new): ?><div class="miss"><b>Your new link (shown only now). It stops <?= h($new[1]) ?> Dubai time.</b><br><input readonly value="<?= h($new[0]) ?>" onclick="this.select()" style="width:100%;margin-top:6px"></div><?php endif; ?>
  <form method="post" class="row"><input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="act" value="guestnew"><button class="btn">Make a new 24-hour guest link</button></form>
  <h2 class="h2">Recent links</h2>
  <?php foreach (guest_list() as $g): $live = in_array(guest_state($g), ['in use', 'waiting to be opened'], true); ?>
  <div class="lln small" style="margin:8px 0">#<?= (int)$g['id'] ?> · <?= h(guest_state($g)) ?><br>Made <?= h(guest_dubai($g['created'])) ?> · stops <?= h(guest_dubai($g['expires'])) ?><?= $g['used_at'] ? ' · opened ' . h(guest_dubai($g['used_at'])) : '' ?>
  <?php if ($live): ?><form method="post" style="display:inline"><input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="act" value="guestoff"><input type="hidden" name="id" value="<?= (int)$g['id'] ?>"> <button class="chip">Stop it now</button></form><?php endif; ?></div>
  <?php endforeach; ?></section><?php page_end();
}

// ---------- export ----------
if (isset($_GET['export'])) {
  header('Content-Type: text/csv'); header('Content-Disposition: attachment; filename="vault-' . date('Y-m-d') . '.csv"');
  $f = fopen('php://output', 'w'); fputcsv($f, ['id','status','goal','segment','type','beds','community','tower','unit','size','price','vacant_on','owner','email','phone','created','updated','last_reply']);
  foreach ($L as $l) { $o = $owners[$l['owner_id']] ?? []; fputcsv($f, [$l['id'],$l['status'],$l['goal'],$l['segment'],$l['type'],$l['beds'],$l['community'],$l['tower'],$l['unit'],$l['size'],$l['price'],$l['vacant_on'],$o['name'] ?? '',$o['email'] ?? '',$o['phone'] ?? '',$l['created'],$l['updated'],$l['last_reply_what']]); }
  exit;
}

// ---------- listing detail ----------
if (isset($_GET['l'])) {
  $id = (int)$_GET['l']; $l = null; foreach ($L as $x) if ((int)$x['id'] === $id) $l = $x;
  if (!$l) { header('Location: ./'); exit; }
  $o = $owners[$l['owner_id']] ?? ['name' => '', 'email' => '', 'phone' => '', 'id' => 0];
  $ev = db()->prepare('SELECT * FROM events WHERE listing_id=? ORDER BY at DESC LIMIT 40'); $ev->execute([$id]);
  $pr = db()->prepare('SELECT * FROM prices WHERE listing_id=? ORDER BY at'); $pr->execute([$id]); $prices = $pr->fetchAll();
  $dom = (int)floor((time() - strtotime($l['created'])) / 86400);
  page_top(title($l), 'LISTING #' . $id); ?>
  <section class="pad"><a class="back" href="./">All listings</a>
  <div class="lab"><span class="dot <?= dot($l) ?>"></span><?= h($l['segment']) ?> · <?= h($l['status']) ?> · <?= $dom ?> days on market · from <?= h($l['source']) ?></div>
  <h1 class="h1"><?= h(ucfirst(title($l))) ?></h1><div class="price big"><?= h(aed($l['price'], $l['goal'])) ?></div>
  <?php if (count($prices) > 1): $f = (int)$prices[0]['price']; $c = (int)end($prices)['price']; ?><div class="small gray">Price history: <?= implode(' → ', array_map(fn($p) => number_format((int)$p['price']), $prices)) ?><?= $f ? ' (' . round(($c - $f) / $f * 100, 1) . '%)' : '' ?></div><?php endif; ?>
  <?php if ($m = missing($l, $o)): ?><div class="miss">Details missing: <?= h(implode(', ', $m)) ?>. Our next polite email will ask for them.</div><?php endif; ?>
  <div class="lln"><b><?php if ($GUEST): ?><?= h($o['name'] ?: 'Owner') ?><?php else: ?><a href="?o=<?= (int)$o['id'] ?>"><?= h($o['name'] ?: 'Owner') ?></a><?php endif; ?></b><br><?= h($o['email']) ?><br><?= h($o['phone'] ? '+' . $o['phone'] : '') ?><?= !empty($o['unsub']) ? '<br><b>Asked not to receive emails</b>' : '' ?></div>
  <div class="row"><?php if (can_wa($o['phone'])): ?><a class="btn" target="_blank" rel="noopener" href="<?= h(wa($o['phone'], 'Hello ' . explode(' ', $o['name'] ?: 'there')[0] . ', this is Dubai Property Nest. Thank you for trusting us with your ' . title($l) . '. May I kindly ask if it is still available?')) ?>">WhatsApp owner</a><a class="btn ghost" href="tel:+<?= h($o['phone']) ?>">Call</a><?php else: ?><span class="small gray">Phone needed</span><?php endif; ?></div>
  <?php if (!$GUEST): ?><form method="post" class="row"><input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="act" value="status"><input type="hidden" name="id" value="<?= $id ?>">
    <?php foreach (['available','reserved','rented','sold','unconfirmed','withdrawn'] as $s): ?><button name="status" value="<?= $s ?>" class="chip<?= $l['status'] === $s ? ' on' : '' ?>"><?= ucfirst($s) ?></button><?php endforeach; ?></form>
  <?php mail_btn($o); comm_box((int)$o['id']); ?>
  <h2 class="h2">Call notes</h2>
  <form method="post" class="f"><input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="act" value="note"><input type="hidden" name="on" value="listing"><input type="hidden" name="id" value="<?= $id ?>">
    <select name="kind"><option value="call">Call</option><option value="whatsapp">WhatsApp</option><option value="note">Note</option></select><textarea name="note" rows="2" placeholder="What did the owner say?"></textarea><button class="btn">Save note</button></form>
  <ul class="tl"><?php foreach ($ev as $e): ?><li><span class="gray small"><?= h(date('j M Y', strtotime($e['at']))) ?> · <?= h($e['kind']) ?></span><br><?= nl2br(h($e['detail'])) ?></li><?php endforeach; ?></ul>
  <h2 class="h2">Edit details</h2>
  <form method="post" class="f grid"><input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="act" value="save"><input type="hidden" name="id" value="<?= $id ?>">
    <?php foreach (['goal' => 'Sell or Rent out','type' => 'Type','segment' => 'Segment','community' => 'Community','tower' => 'Tower','unit' => 'Unit','beds' => 'Bedrooms','view' => 'View','size' => 'Size (sq ft)','price' => 'Price (AED)','vacant_on' => 'Vacant on (YYYY-MM-DD)','lease_end' => 'Lease ends (YYYY-MM-DD)','notes' => 'Notes'] as $k => $lab): ?>
    <label><?= h($lab) ?><input name="<?= $k ?>"<?= in_array($k, ['vacant_on','lease_end'], true) ? ' type="date"' : '' ?> value="<?= h($l[$k]) ?>"></label><?php endforeach; ?><button class="btn">Save</button></form>
  <?php endif; ?></section><?php page_end();
}

// ---------- email an owner ----------
if (isset($_GET['m'])) mail_page((int)$_GET['m']);

// ---------- owner profile ----------
if (isset($_GET['o'])) {
  $o = $owners[(int)$_GET['o']] ?? null; if (!$o) { header('Location: ./'); exit; }
  $mine = array_filter($L, fn($l) => (int)$l['owner_id'] === (int)$o['id']);
  $ev = db()->prepare('SELECT * FROM events WHERE owner_id=? AND listing_id IS NULL ORDER BY at DESC LIMIT 30'); $ev->execute([$o['id']]);
  page_top($o['name'] ?: 'Owner', 'OWNER PROFILE'); ?>
  <section class="pad"><a class="back" href="./">All listings</a><h1 class="h1"><?= h($o['name'] ?: 'Owner') ?></h1>
  <div class="lln"><?= h($o['email']) ?><br><?= h($o['phone'] ? '+' . $o['phone'] : '') ?><br><span class="small gray">With us since <?= h(date('j M Y', strtotime($o['created']))) ?> · <?= count($mine) ?> listing(s) · other properties asked <?= (int)$o['other_asked_n'] ?> time(s)</span></div>
  <?php if (can_wa($o['phone'])): ?><div class="row"><a class="btn" target="_blank" rel="noopener" href="<?= h(wa($o['phone'], 'Hello ' . explode(' ', $o['name'] ?: 'there')[0] . ', this is Dubai Property Nest. We are working on your listing and we have clients looking in many areas. If you ever have another property you would like us to look after, we would be glad to help.')) ?>">Ask about other properties</a></div><?php endif; ?>
  <?php sum_box((int)$o['id']); mail_btn($o); ?>
  <h2 class="h2">Properties</h2><?php foreach ($mine as $l) card($l, $o, $WA); ?>
  <?php comm_box((int)$o['id']); ?>
  <h2 class="h2">Notes</h2><form method="post" class="f"><input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="act" value="note"><input type="hidden" name="on" value="owner"><input type="hidden" name="id" value="<?= (int)$o['id'] ?>"><input type="hidden" name="kind" value="note"><textarea name="note" rows="2"></textarea><button class="btn">Save note</button></form>
  <ul class="tl"><?php foreach ($ev as $e): ?><li><span class="gray small"><?= h(date('j M Y', strtotime($e['at']))) ?> · <?= h($e['kind']) ?></span><br><?= nl2br(h($e['detail'])) ?></li><?php endforeach; ?></ul>
  </section><?php page_end();
}

// ---------- requirement detail ----------
if (isset($_GET['r'])) {
  $r = null; foreach ($R as $x) if ((int)$x['id'] === (int)$_GET['r']) $r = $x; if (!$r) { header('Location: ./?tab=needs'); exit; }
  $ev = db()->prepare('SELECT * FROM events WHERE req_id=? ORDER BY at DESC LIMIT 30'); $ev->execute([$r['id']]);
  page_top($r['name'] ?: 'Client need', 'CLIENT NEED'); ?>
  <section class="pad"><a class="back" href="./?tab=needs">All needs</a>
  <div class="lab"><?= $r['hot'] ? '<span class="dot g"></span>HOT · ' : '' ?><?= h($r['status']) ?> · from <?= h($r['source']) ?> · <?= h(ago($r['created'])) ?></div>
  <h1 class="h1"><?= h($r['name'] ?: 'Client') ?></h1>
  <div class="lln"><?= h($r['email']) ?><br><?= h($r['phone'] ? '+' . $r['phone'] : '') ?><br><?= nl2br(h($r['details'] ?: trim("$r[intent] $r[type] $r[beds] $r[community] $r[budget]"))) ?></div>
  <div class="row"><?php if (can_wa($r['phone'])): ?><a class="btn" target="_blank" rel="noopener" href="<?= h(wa($r['phone'], 'Hello ' . explode(' ', $r['name'] ?: 'there')[0] . ', thank you for reaching Dubai Property Nest. I have a few options that may suit you. May I share them here?')) ?>">WhatsApp client</a><?php endif; ?>
  <?php if (!$GUEST): ?><form method="post"><input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="act" value="reqset"><input type="hidden" name="id" value="<?= (int)$r['id'] ?>"><button class="btn ghost" name="hot" value="1"><?= $r['hot'] ? 'Remove hot' : 'Mark hot' ?></button> <button class="btn ghost" name="close" value="1"><?= $r['status'] === 'open' ? 'Close' : 'Reopen' ?></button></form><?php endif; ?></div>
  <h2 class="h2">Best matches in the vault</h2><?php $m = matches($r, $L); if (!$m) echo '<p class="gray">No match yet. You will see one here as soon as a fitting listing arrives.</p>'; foreach ($m as $l) card($l, $owners[$l['owner_id']] ?? [], $WA); ?>
  <?php if (!$GUEST): ?><h2 class="h2">Notes</h2><form method="post" class="f"><input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="act" value="note"><input type="hidden" name="on" value="req"><input type="hidden" name="id" value="<?= (int)$r['id'] ?>"><select name="kind"><option value="call">Call</option><option value="whatsapp">WhatsApp</option><option value="note">Note</option></select><textarea name="note" rows="2"></textarea><button class="btn">Save note</button></form>
  <ul class="tl"><?php foreach ($ev as $e): ?><li><span class="gray small"><?= h(date('j M Y', strtotime($e['at']))) ?> · <?= h($e['kind']) ?></span><br><?= nl2br(h($e['detail'])) ?></li><?php endforeach; ?></ul><?php endif; ?>
  </section><?php page_end();
}

// ---------- add forms ----------
if (isset($_GET['new'])) {
  page_top('Add to vault', 'ADD'); $isReq = $_GET['new'] === 'need'; ?>
  <section class="pad"><a class="back" href="./">Back</a><h1 class="h1"><?= $isReq ? 'Add a client need' : 'Add a listing' ?></h1>
  <form method="post" class="f grid"><input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="act" value="<?= $isReq ? 'newreq' : 'new' ?>">
  <?php $fl = $isReq ? ['name' => 'Name','email' => 'Email','phone' => 'WhatsApp with country code','intent' => 'Buy or Rent','type' => 'Type','beds' => 'Bedrooms','community' => 'Communities','budget' => 'Budget','move_in' => 'Move-in date','nationality' => 'Nationality','source' => 'Source (pick or type any channel)','details' => 'Details']
      : ['name' => 'Owner name','email' => 'Email','phone' => 'WhatsApp with country code','goal' => 'Sell or Rent out','type' => 'Type','community' => 'Community','tower' => 'Tower','unit' => 'Unit','beds' => 'Bedrooms','size' => 'Size (sq ft)','price' => 'Price (AED)','vacant_on' => 'Vacant on (YYYY-MM-DD)','source' => 'Source (pick or type any channel)','notes' => 'Notes'];
  foreach ($fl as $k => $lab): ?><label><?= h($lab) ?><input name="<?= $k ?>"<?= $k === 'goal' ? ' list="g"' : ($k === 'source' ? ' list="src"' : '') ?>></label><?php endforeach; ?>
  <datalist id="g"><option>Sell</option><option>Rent out</option></datalist>
  <datalist id="src"><?php foreach (['Instagram','Facebook','LinkedIn','X','TikTok','YouTube','WhatsApp','Phone call','Walk-in','Referral','Property portal','Email outreach','Website','Event or exhibition'] as $s) echo '<option>' . h($s) . '</option>'; ?></datalist><button class="btn">Save</button></form></section><?php page_end();
}

// ---------- board ----------
$tab = $_GET['tab'] ?? 'listings'; $t = time();
$callToday = count(array_filter($L, fn($l) => dot($l) === 'r' && in_array($l['status'], ['available','unconfirmed'], true)));
$vac45 = count(array_filter($L, fn($l) => ($d = vac_days($l, $t)) !== null && $d >= -1 && $d <= 45));
$newWeek = count(array_filter($L, fn($l) => $t - strtotime($l['created']) <= 7 * 86400)) + count(array_filter($R, fn($r) => $t - strtotime($r['created']) <= 7 * 86400));
$openR = array_filter($R, fn($r) => $r['status'] === 'open'); $mcount = 0; foreach ($openR as $r) if (matches($r, $L)) $mcount++;
usort($L, fn($a, $b) => [$b['created'], $b['id']] <=> [$a['created'], $a['id']]); // freshest listing on top
page_top('Listings Vault', 'GOOD ' . (((int)gmdate('G') + 4) % 24 < 12 ? 'MORNING' : 'DAY')); ?>
<section class="pad"><h1 class="h1">Today in your vault</h1><p class="gray"><?= count($L) ?> listings · <?= count($openR) ?> buyer and tenant needs</p>
<div class="tiles"><a href="?tab=listings&f=call" class="lln"><span class="lab">Call today</span><b><?= $callToday ?></b></a><a href="?tab=vacating" class="ll"><span class="lab">Vacant in 45 days</span><b><?= $vac45 ?></b></a>
<a href="?tab=listings&f=new" class="lln"><span class="lab">New this week</span><b><?= $newWeek ?></b></a><a href="?tab=needs" class="lg"><span class="lab">Needs with matches</span><b class="green"><?= $mcount ?></b></a></div></section>
<nav class="chips"><?php foreach (['listings' => 'Listings','needs' => 'Needs','owners' => 'Owners','vacating' => 'Vacating'] as $k => $v): ?><a class="chip<?= $tab === $k ? ' on' : '' ?>" href="?tab=<?= $k ?>"><?= $v ?></a><?php endforeach; ?></nav>
<?php if ($tab === 'needs'): ?>
  <?php if (!$GUEST): ?><div class="pad row"><a class="btn ghost" href="?new=need">Add a client need</a></div><?php endif; ?>
  <?php foreach ($R as $r): $m = matches($r, $L); ?><article class="card"><div class="lab"><?= $r['hot'] ? '<span class="dot g"></span>HOT · ' : '' ?><?= h($r['status']) ?> · <?= h(ago($r['created'])) ?> · <?= count($m) ?> match(es)</div>
  <a class="ttl" href="?r=<?= (int)$r['id'] ?>"><?= h($r['name'] ?: 'Client') ?></a><div class="small gray"><?= h(mb_substr(str_replace("\n", ' · ', $r['details'] ?: trim("$r[intent] $r[type] $r[beds] $r[community] $r[budget]")), 0, 160)) ?></div></article><?php endforeach; ?>
<?php elseif ($tab === 'owners'): ?>
  <?php foreach ($owners as $o): $n = count(array_filter($L, fn($l) => (int)$l['owner_id'] === (int)$o['id'])); ?><article class="card"><?php if ($GUEST): ?><b class="ttl"><?= h($o['name'] ?: 'Owner') ?></b><?php else: ?><a class="ttl" href="?o=<?= (int)$o['id'] ?>"><?= h($o['name'] ?: 'Owner') ?></a><?php endif; ?><div class="small gray"><?= $n ?> listing(s) · from <?= h($o['source']) ?> · since <?= h(date('j M Y', strtotime($o['created']))) ?><?= $o['unsub'] ? ' · no emails' : '' ?></div></article><?php endforeach; ?>
<?php else: ?>
  <div class="pad"><input id="q" class="srch" placeholder="Search tower, community, beds, owner" autocomplete="off">
  <div class="chips flt"><button class="chip on" data-k="all">All</button><button class="chip" data-k="Rent out">Rent</button><button class="chip" data-k="Sell">Sale</button><button class="chip" data-k="Residential">Residential</button><button class="chip" data-k="Commercial">Commercial</button><button class="chip" data-k="Industrial">Industrial</button><button class="chip" data-k="Land">Land</button><button class="chip" data-k="missing">Details missing</button></div>
  <?php if (!$GUEST): ?><div class="row"><a class="btn ghost" href="?new=listing">Add a listing</a><a class="btn ghost" href="?export=1">Excel export</a></div><?php endif; ?></div>
  <div id="list"><?php foreach ($L as $l) { if ($tab === 'vacating' && !(($vd = vac_days($l, $t)) !== null && $vd >= -1)) continue; if (($_GET['f'] ?? '') === 'call' && dot($l) !== 'r') continue; if (($_GET['f'] ?? '') === 'new' && $t - strtotime($l['created']) > 7 * 86400) continue; card($l, $owners[$l['owner_id']] ?? ['name' => '', 'email' => '', 'phone' => ''], $WA); } ?></div>
  <?php if (!$L): ?><p class="pad gray">The vault is empty. New listings from the website, emails and WhatsApp will appear here.</p><?php endif; ?>
<?php endif; ?>
<p class="pad small"><?php if ($GUEST): ?><a href="?logout=1">Exit demo</a><?php else: ?><a href="?guest=1">Guest demo link</a> · <a href="?logout=1">Sign out</a><?php endif; ?></p>
<?php page_end();
