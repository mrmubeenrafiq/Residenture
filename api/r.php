<?php
// One-tap answers from vault emails: Still available / Rented / Sold / Reserved / Price changed / Stop emails.
// No login: each owner, listing and buyer has its own random link code. Every change needs one confirm tap,
// so email link scanners that open links cannot change anything.
declare(strict_types=1);
require __DIR__ . '/../vault/lib.php';
header('X-Robots-Tag: noindex'); header('Referrer-Policy: no-referrer');
$t = preg_replace('/[^A-Za-z0-9_-]/', '', (string)($_GET['t'] ?? '')); $a = (string)($_GET['a'] ?? '');
$post = $_SERVER['REQUEST_METHOD'] === 'POST';
$L = $O = $R = null;
if (strlen($t) >= 20) {
  foreach (['listings' => 'L', 'owners' => 'O', 'reqs' => 'R'] as $tb => $var) {
    $q = db()->prepare("SELECT * FROM $tb WHERE token=?"); $q->execute([$t]);
    if ($r = $q->fetch()) { $$var = $r; break; }
  }
}
$msg = 'Thank you. This link is no longer active, please simply reply to our email.'; $form = '';
$map = ['available' => ['available', 'Still available'], 'rented' => ['rented', 'Rented'], 'sold' => ['sold', 'Sold'], 'reserved' => ['reserved', 'Reserved']];

if ($L && isset($map[$a])) {
  [$st, $label] = $map[$a];
  if ($post) {
    $le = ($a === 'rented' && preg_match('/^\d{4}-\d\d-\d\d$/', (string)($_POST['lease_end'] ?? ''))) ? $_POST['lease_end'] : '';
    db()->prepare('UPDATE listings SET status=?, last_reply_at=?, last_reply_what=?, silences=0, lease_end=COALESCE(NULLIF(?,""),lease_end), updated=? WHERE id=?')
      ->execute([$st, now(), $label, $le, now(), $L['id']]);
    ev((int)$L['id'], (int)$L['owner_id'], null, 'reply', $label . ($le ? " (lease ends $le)" : ''));
    $msg = $a === 'available' ? 'Thank you, we have noted that it is still available. We will keep sharing it with our clients.'
      : 'Thank you for letting us know, and congratulations. We are always here whenever you need us again.';
    if ($a === 'available') { // soft, optional invitation to monthly market notes (double opt-in happens on that page)
      $tw = h(tower_for_token($t)); $form = '<p style="margin-top:28px;border-left:4px solid #D4A017;background:#FFFDF5;padding:12px 14px;font-size:15px"><b style="color:#223777">'
        . ($tw ?: 'Your tower') . ' notes?</b><br>A calm monthly update on prices and rents. <a href="/subscribe/?t=' . h($t) . '" style="color:#223777;font-weight:600">Yes please</a>, or simply close this page.</p>'; }
  } else {
    $extra = $a === 'rented' ? '<label>When does the new lease end? <small>This helps us support you again next year.</small><input type="date" name="lease_end"></label>' : '';
    $msg = 'Please confirm: ' . h($label) . '.'; $form = '<form method="post">' . $extra . '<button>Confirm</button></form>';
  }
} elseif ($L && $a === 'price') {
  $p = money($_POST['price'] ?? '');
  if ($post && $p && $p > 1000) {
    price_log((int)$L['id'], $p);
    db()->prepare('UPDATE listings SET price=?, status="available", last_reply_at=?, last_reply_what="Price changed", silences=0, updated=? WHERE id=?')
      ->execute([$p, now(), now(), $L['id']]);
    ev((int)$L['id'], (int)$L['owner_id'], null, 'reply', "Price changed to AED $p");
    $msg = 'Thank you, we have updated the price.';
  } else { $msg = 'What is the new price?'; $form = '<form method="post"><label>New price (AED)<input name="price" inputmode="numeric" required></label><button>Save</button></form>'; }
} elseif (($L || $O || $R) && $a === 'stop') {
  if ($post) {
    if ($L || $O) db()->prepare('UPDATE owners SET unsub=1 WHERE id=?')->execute([$O['id'] ?? $L['owner_id']]);
    if ($R) db()->prepare('UPDATE reqs SET unsub=1 WHERE id=?')->execute([$R['id']]);
    ev($L['id'] ?? null, $O['id'] ?? ($L['owner_id'] ?? null), $R['id'] ?? null, 'unsubscribed', '');
    $msg = 'Done. We will not send you these emails again. Thank you kindly for your time.';
  } else { $msg = 'Would you like to stop receiving our emails?'; $form = '<form method="post"><button>Yes, please stop</button></form>'; }
}
?><!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>Dubai Property Nest</title><style>
body{margin:0;font-family:Montserrat,Arial,Helvetica,sans-serif;background:#fff;color:#1A1A1A;display:flex;flex-direction:column;min-height:100vh}
main{flex:1;padding:48px 20px;max-width:520px}h1{color:#223777;font-size:22px;line-height:1.35;font-weight:700}
label{display:block;margin:16px 0;color:#4A4A4A;font-size:14px}input{display:block;width:100%;max-width:320px;padding:10px;margin-top:6px;border:1px solid #ccd;border-radius:2px;font-size:16px}
button{background:#223777;color:#fff;border:0;padding:12px 22px;border-radius:2px;font-size:15px;font-weight:600}
footer{background:#223777;color:#fff;padding:18px 20px;display:flex;justify-content:space-between;font-size:10px;letter-spacing:.22em}
</style></head><body><main><h1><?= $msg ?></h1><?= $form ?></main>
<footer><span>DUBAI PROPERTY NEST</span><span>HOMES, LAND AND BEYOND</span></footer></body></html>
