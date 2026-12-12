<?php
// Market notes subscribe page (double opt-in). Public. Writes only to the private Listings Vault database.
//   /subscribe/?t=CODE        form, tower taken from a vault link   /subscribe/?tower=Name   form for a named tower
//   /subscribe/?c=CODE        confirm page (needs one tap so email link scanners cannot confirm)
//   /subscribe/?u=CODE        preferences: pause 90 days or unsubscribe. A POST "List-Unsubscribe=One-Click" unsubscribes at once (RFC 8058).
declare(strict_types=1);
require __DIR__ . '/../vault/lib.php';
header('X-Robots-Tag: noindex'); header('Referrer-Policy: no-referrer'); header('Cache-Control: no-store');
$post = $_SERVER['REQUEST_METHOD'] === 'POST';
$tk = fn(string $k): string => preg_replace('/[^A-Za-z0-9_-]/', '', (string)($_GET[$k] ?? ''));
$t = $tk('t'); $c = $tk('c'); $u = $tk('u');
$ip = hash('sha256', ($_SERVER['REMOTE_ADDR'] ?? '') . (cfg()['secret'] ?? ''));
$ua = clean($_SERVER['HTTP_USER_AGENT'] ?? '', 160);
$CONSENT = 'I would like a short monthly market note about my tower from Dubai Property Nest, and I can stop it at any time.';
$h1 = ''; $lead = ''; $body = '';

function by_code(string $code): ?array { if (strlen($code) < 20) return null; $q = db()->prepare('SELECT * FROM subs WHERE token=?'); $q->execute([$code]); return $q->fetch() ?: null; }
function rate_ok(string $ip): bool {
  db()->prepare('DELETE FROM hits WHERE at<?')->execute([time() - 3600]);
  $n = db()->prepare('SELECT COUNT(*) FROM hits WHERE ip=?'); $n->execute([$ip]);
  if ((int)$n->fetchColumn() >= 8) return false;
  db()->prepare('INSERT INTO hits VALUES(?,?)')->execute([$ip, time()]); return true;
}
function owner_of(string $email) { $q = db()->prepare('SELECT id FROM owners WHERE lower(email)=? LIMIT 1'); $q->execute([$email]); return $q->fetchColumn() ?: null; }

if ($u !== '') {                                   // ---- preferences / unsubscribe
  $s = by_code($u);
  $one = $post && ($_POST['List-Unsubscribe'] ?? '') === 'One-Click';
  if ($s && $one) { db()->prepare("UPDATE subs SET status='unsub',changed_at=? WHERE id=?")->execute([now(), $s['id']]); sub_log((int)$s['id'], 'unsubscribed (one-click header)'); http_response_code(200); echo 'OK'; exit; }
  $h1 = 'Your market notes'; $lead = 'This link is no longer active. Please simply reply to any of our emails and we will take care of it.';
  if ($s) {
    $a = (string)($_POST['a'] ?? '');
    if ($post && $a === 'pause') { db()->prepare("UPDATE subs SET status='paused',paused_until=?,changed_at=? WHERE id=?")->execute([gmdate('Y-m-d', time() + 90 * 86400), now(), $s['id']]); sub_log((int)$s['id'], 'paused 90 days'); $h1 = 'Paused for 90 days'; $lead = 'Thank you. We will not send anything for 90 days. You are always welcome back.'; }
    elseif ($post && $a === 'stop') { db()->prepare("UPDATE subs SET status='unsub',changed_at=? WHERE id=?")->execute([now(), $s['id']]); sub_log((int)$s['id'], 'unsubscribed'); $h1 = 'You are unsubscribed'; $lead = 'Done. We will not send you these notes again. Thank you kindly for your time.'; }
    else { $lead = 'How would you like us to look after your inbox?'; $body = '<form method="post"><button name="a" value="pause" class="btn">Pause for 90 days</button><button name="a" value="stop" class="btn ghost">Unsubscribe</button></form>'; }
  }
} elseif ($c !== '') {                             // ---- confirm
  $s = by_code($c); $h1 = 'Confirm your market notes'; $lead = 'This link is no longer active. You are welcome to subscribe again from our website.';
  if ($s && $s['status'] === 'pending' && strtotime($s['requested_at'] . ' UTC') > time() - 7 * 86400 && !email_blocked($s['email'])) {
    if ($post) { db()->prepare("UPDATE subs SET status='confirmed',confirmed_at=?,confirm_ip=?,changed_at=? WHERE id=?")->execute([now(), $ip, now(), $s['id']]); sub_log((int)$s['id'], 'confirmed by link tap');
      $h1 = 'Thank you, you are subscribed'; $lead = 'You will receive one short note a month' . ($s['tower'] ? ' about ' . h($s['tower']) : '') . '. Every email has a one-tap unsubscribe.'; }
    else { $lead = 'One tap and your monthly note' . ($s['tower'] ? ' on ' . h($s['tower']) : '') . ' is on its way.'; $body = '<form method="post"><button class="btn">Yes, send me the notes</button></form>'; }
  } elseif ($s && $s['status'] === 'confirmed') { $h1 = 'You are already subscribed'; $lead = 'Thank you. Nothing more to do.'; }
} else {                                           // ---- form and its submissions
  $tower = clean($_GET['tower'] ?? '', 80) ?: tower_for_token($t);
  $act = (string)($_POST['a'] ?? ''); $email = strtolower(clean($_POST['email'] ?? '', 120)); $valid = filter_var($email, FILTER_VALIDATE_EMAIL) !== false;
  if ($post && !empty($_POST['hp'])) { $act = 'bot'; }
  if ($post && $act === 'subscribe' && $valid) {
    if (rate_ok($ip)) {
      $tw = clean($_POST['tower'] ?? $tower, 80); $topics = !empty($_POST['nearby']) ? 'tower,nearby' : 'tower';
      $oid = owner_of($email); $src = $t !== '' ? 'vault link' : 'website';
      $q = db()->prepare('SELECT * FROM subs WHERE email=?'); $q->execute([$email]); $old = $q->fetch();
      if (!email_blocked($email) && (!$old || in_array($old['status'], ['unsub', 'expired', 'paused', 'valuation'], true))) {
        if ($old) { db()->prepare("UPDATE subs SET status='pending',tower=?,topics=?,token=?,consent_text=?,consent_ip=?,consent_ua=?,source=?,requested_at=?,confirm_sent_at=NULL,reminder_sent_at=NULL,changed_at=? WHERE id=?")
            ->execute([$tw, $topics, tok(), $CONSENT, $ip, $ua, $src, now(), now(), $old['id']]); $sid = (int)$old['id']; }
        else { db()->prepare('INSERT INTO subs(email,owner_id,tower,topics,status,token,consent_text,consent_ip,consent_ua,source,requested_at,changed_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)')
            ->execute([$email, $oid, $tw, $topics, 'pending', tok(), $CONSENT, $ip, $ua, $src, now(), now()]); $sid = (int)db()->lastInsertId(); }
        sub_log($sid, 'requested');
      }
    }
    $h1 = 'Please check your email'; $lead = 'We have sent you one email. Tap the button inside to confirm. Nothing starts until you do.';
  } elseif ($post && $act === 'valuation' && $valid) {
    if (rate_ok($ip) && !email_blocked($email)) {
      $unit = clean($_POST['unit'] ?? '', 160); $oid = owner_of($email);
      $q = db()->prepare('SELECT id FROM subs WHERE email=?'); $q->execute([$email]); $sid = $q->fetchColumn();
      if (!$sid) { db()->prepare("INSERT INTO subs(email,owner_id,tower,topics,status,token,source,requested_at,changed_at) VALUES(?,?,?,?,'valuation',?,?,?,?)")->execute([$email, $oid, $tower, '', tok(), 'valuation request', now(), now()]); $sid = db()->lastInsertId(); }
      db()->prepare('UPDATE subs SET valuation=?, valuation_at=? WHERE id=?')->execute([$unit, now(), $sid]);
      sub_log((int)$sid, 'valuation requested: ' . $unit); ev(null, $oid ? (int)$oid : null, null, 'valuation', $email . ' | ' . $unit);
    }
    $h1 = 'Thank you, we have your request'; $lead = 'We will reply with a fair market view within one working day. No obligation.';
  } elseif ($post && $act === 'bot') { $h1 = 'Please check your email'; $lead = 'We have sent you one email. Tap the button inside to confirm.'; }
  else {
    $tw = h($tower);
    $h1 = 'A short, calm note on ' . ($tw !== '' ? $tw : 'your tower') . ', once a month';
    $lead = 'Recent asking prices and rents, what is listed, and what has moved. Written for owners. No sales calls.';
    $err = $post && !$valid ? '<p class="small err">Please check the email address.</p>' : '';
    $body = '<div class="ll"><div class="lab">What you receive</div><p>Prices and rents for ' . ($tw ?: 'your tower') . '<br>Listings and recent deals nearby<br>One plain-English takeaway</p></div>'
      . '<form method="post"><input type="hidden" name="a" value="subscribe"><input type="hidden" name="tower" value="' . $tw . '">'
      . '<div class="hp"><input name="hp" tabindex="-1" autocomplete="off"></div>'
      . '<p class="lab sp">Your choices</p>'
      . '<label class="chk"><input type="checkbox" checked disabled><span><b>Monthly update for ' . ($tw ?: 'my tower') . '</b><i>One email a month. Pause or stop any time.</i></span></label>'
      . '<label class="chk"><input type="checkbox" name="nearby" value="1"><span><b>Also tell me about nearby towers</b><i>A short list, same community.</i></span></label>'
      . '<p class="lab sp">Email</p>' . $err . '<input class="f" type="email" name="email" required autocomplete="email" maxlength="120">'
      . '<button class="btn">Send me the monthly note</button><p class="small">You will get one email to confirm. Nothing starts until you tap it.</p></form>'
      . '<div class="note"><b>Would you like a free valuation?</b><p>Share your unit and we reply with a fair market view within one working day. No obligation.</p>'
      . '<form method="post"><input type="hidden" name="a" value="valuation"><input type="hidden" name="tower" value="' . $tw . '"><div class="hp"><input name="hp" tabindex="-1" autocomplete="off"></div>'
      . '<input class="f" type="email" name="email" required placeholder="Your email" maxlength="120"><input class="f" name="unit" placeholder="Tower and unit number" maxlength="160"><button class="btn ghost">Ask for my valuation</button></form></div>'
      . '<p class="small">Your email is used only for these notes. Every email has a one-tap unsubscribe.</p>';
  }
}
?><!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>Market notes | Dubai Property Nest</title><style>
:root{--navy:#223777;--gold:#D4A017;--text:#1A1A1A;--gray:#4A4A4A;--line:#E6E8EF;--cream:#FFFDF5}
*{box-sizing:border-box}body{margin:0;font-family:Montserrat,Arial,Helvetica,sans-serif;background:#fff;color:var(--text);line-height:1.6;display:flex;flex-direction:column;min-height:100vh}
header{display:flex;justify-content:space-between;align-items:center;padding:18px 20px}header img{height:30px}
.lab{font-size:11px;letter-spacing:.22em;text-transform:uppercase;color:var(--gray);font-weight:600;margin:0}
main{flex:1;width:100%;max-width:520px;padding:6px 20px 30px}h1{color:var(--navy);font-size:25px;line-height:1.25;margin:8px 0 10px;font-weight:700}
.lead{color:var(--gray);margin:0 0 20px}.ll{border-left:3px solid var(--gold);padding-left:12px;margin:0 0 6px}.ll p{margin:6px 0 0}
.sp{margin:22px 0 4px}.chk{display:flex;gap:12px;align-items:flex-start;padding:10px 0;border-bottom:1px solid var(--line)}.chk input{margin-top:5px;width:18px;height:18px;accent-color:#223777}
.chk b{color:var(--navy);display:block}.chk i{font-style:normal;font-size:12px;color:var(--gray)}
.f{width:100%;padding:12px;font:inherit;font-size:16px;border:1px solid #C9CFDF;border-radius:2px;margin:6px 0 14px}
.btn{display:block;width:100%;background:var(--navy);color:#fff;border:0;border-radius:2px;padding:14px 18px;font:inherit;font-weight:600;font-size:15px;cursor:pointer;margin:0 0 10px}
.btn.ghost{background:#fff;color:var(--navy);border:1px solid var(--navy)}
.note{background:var(--cream);border-left:4px solid var(--gold);padding:14px;margin:26px 0 12px}.note p{margin:4px 0 12px;font-size:14px}
.small{font-size:12px;color:var(--gray)}.err{color:#A12;font-size:13px}.hp{position:absolute;left:-9999px;height:0;overflow:hidden}
footer{background:var(--navy);height:52px;display:flex;justify-content:space-between;align-items:center;padding:0 18px}footer img{height:22px}footer span{color:#fff;font-size:9px;letter-spacing:.24em;text-transform:uppercase}
</style></head><body>
<header><a href="https://dubaipropertynest.com"><img src="/subscribe/logo.svg?v=7" alt="Dubai Property Nest"></a><span class="lab">Market notes</span></header>
<main><h1><?= $h1 ?></h1><p class="lead"><?= $lead ?></p><?= $body ?></main>
<footer><img src="/subscribe/logo-w.svg?v=7" alt=""><span>Homes, Land and Beyond</span></footer></body></html>
