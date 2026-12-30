<?php
// Sign-up page (double opt-in). Public. Writes only to the private Listings Vault database.
// Two lists, one page:  "tower" = short monthly note for owners (English),  "offplan" = off-plan films, at most one email a week (5 languages).
//   /subscribe/?t=CODE        form, tower taken from a vault link   /subscribe/?tower=Name   form for a named tower
//   /subscribe/?list=offplan  form for the films; &p=project-page says where the visitor came from, &lang=fr|ar|zh|ru picks the language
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
$TX = json_decode((string)file_get_contents(__DIR__ . '/../vault/news_texts.json'), true);
$in = fn(string $k, int $m = 80): string => clean(is_string($_POST[$k] ?? null) ? $_POST[$k] : (is_string($_GET[$k] ?? null) ? $_GET[$k] : ''), $m);
// Language: asked for, else the language page the sign-up box was on (/fr/..., same site only), else English.
$lang = $in('lang', 2);
if (!isset($TX[$lang])) { $r = parse_url((string)($_SERVER['HTTP_REFERER'] ?? '')); $lang = is_array($r) && preg_match('#^(www\.)?dubaipropertynest\.com$#i', $r['host'] ?? '') && preg_match('#^/(fr|ar|zh|ru)/#', $r['path'] ?? '', $m) ? $m[1] : 'en'; }
$films = $in('list', 10) === 'offplan';            // opened from an off-plan page
$h1 = ''; $lead = ''; $body = ''; $tag = 'Market notes';

function by_code(string $code): ?array { if (strlen($code) < 20) return null; $q = db()->prepare('SELECT * FROM subs WHERE token=?'); $q->execute([$code]); return $q->fetch() ?: null; }
function rate_ok(string $ip): bool {
  db()->prepare('DELETE FROM hits WHERE at<?')->execute([time() - 3600]);
  $n = db()->prepare('SELECT COUNT(*) FROM hits WHERE ip=?'); $n->execute([$ip]);
  if ((int)$n->fetchColumn() >= 8) return false;
  db()->prepare('INSERT INTO hits VALUES(?,?)')->execute([$ip, time()]); return true;
}
function owner_of(string $email) { $q = db()->prepare('SELECT id FROM owners WHERE lower(email)=? LIMIT 1'); $q->execute([$email]); return $q->fetchColumn() ?: null; }
function topics(string $s): array { return array_values(array_filter(array_map('trim', explode(',', $s)))); }
// Optional first name for the greeting: letters, spaces, hyphen and apostrophe only. Anything with a digit, link or code in it is dropped whole.
function first_name(string $s): string {
  $s = trim(clean($s, 80));
  if ($s === '' || preg_match('#[0-9@/:<>{}\\\\]|www|\.\p{L}#iu', $s) !== 0) return '';
  $s = trim((string)preg_replace('/\s+/u', ' ', (string)preg_replace("/[^\p{L}\p{M}'’ -]/u", '', $s)), " '’-");
  return mb_strlen($s) > 40 ? '' : $s;
}
// Save one request. New people wait as "pending"; somebody who is already confirmed keeps what they have, and only the extra choice waits for a tap.
function request_sub(string $email, array $want, string $tower, string $lang, string $consent, string $src, string $ip, string $ua, string $name = ''): void {
  $q = db()->prepare('SELECT * FROM subs WHERE email=?'); $q->execute([$email]); $o = $q->fetch();
  if (!$o) {
    db()->prepare('INSERT INTO subs(email,owner_id,tower,topics,status,token,consent_text,consent_ip,consent_ua,source,requested_at,changed_at,lang,name) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)')
      ->execute([$email, owner_of($email), $tower, implode(',', $want), 'pending', tok(), $consent, $ip, $ua, $src, now(), now(), $lang, $name]);
    sub_log((int)db()->lastInsertId(), 'requested: ' . implode(',', $want)); return;
  }
  $have = topics($o['topics']); $id = (int)$o['id'];
  if ($o['status'] === 'confirmed') {                                  // the name of a confirmed person is never changed from the open form
    $new = array_values(array_diff($want, $have));
    $asked = topics((string)$o['want']); $fresh = $o['requested_at'] && strtotime($o['requested_at'] . ' UTC') > time() - 7 * 86400;
    if (!$new || (!array_diff($new, $asked) && $fresh)) return;      // nothing new, or that question is already in their inbox
    db()->prepare("UPDATE subs SET want=?,lang=?,tower=COALESCE(NULLIF(?,''),tower),consent_text=consent_text||char(10)||?,consent_ip=?,consent_ua=?,requested_at=?,confirm_sent_at=NULL,reminder_sent_at=NULL,changed_at=? WHERE id=?")
      ->execute([implode(',', array_unique(array_merge($asked, $new))), $lang, $tower, $consent, $ip, $ua, now(), now(), $id]);
    sub_log($id, 'requested in addition: ' . implode(',', $new)); return;
  }
  if ($o['status'] === 'pending') {                                    // one confirm email is already on its way: just remember the extra choice
    if ($name !== '' && (string)$o['name'] === '') db()->prepare('UPDATE subs SET name=? WHERE id=?')->execute([$name, $id]);
    if (!array_diff($want, $have)) return;
    db()->prepare("UPDATE subs SET topics=?,tower=COALESCE(NULLIF(?,''),tower),consent_text=consent_text||char(10)||?,changed_at=? WHERE id=?")->execute([implode(',', array_unique(array_merge($have, $want))), $tower, $consent, now(), $id]);
    sub_log($id, 'requested before confirming: ' . implode(',', $want)); return;
  }
  if (!in_array($o['status'], ['unsub', 'expired', 'paused', 'valuation'], true)) return;
  if ($o['status'] === 'paused') $want = array_values(array_unique(array_merge($have, $want)));
  db()->prepare("UPDATE subs SET status='pending',want='',tower=?,topics=?,token=?,consent_text=?,consent_ip=?,consent_ua=?,source=?,lang=?,name=COALESCE(NULLIF(?,''),name),requested_at=?,confirm_sent_at=NULL,reminder_sent_at=NULL,changed_at=? WHERE id=?")
    ->execute([$tower ?: $o['tower'], implode(',', $want), tok(), $consent, $ip, $ua, $src, $lang, $name, now(), now(), $id]);
  sub_log($id, 'requested: ' . implode(',', $want));
}

if ($u !== '') {                                   // ---- preferences / unsubscribe
  $s = by_code($u);
  $one = $post && ($_POST['List-Unsubscribe'] ?? '') === 'One-Click';
  if ($s && $one) { db()->prepare("UPDATE subs SET status='unsub',want='',changed_at=? WHERE id=?")->execute([now(), $s['id']]); sub_log((int)$s['id'], 'unsubscribed (one-click header)'); http_response_code(200); echo 'OK'; exit; }
  if ($s) $lang = isset($TX[$s['lang']]) ? $s['lang'] : 'en';
  $x = $TX[$lang]; $tag = $x['title'];
  $h1 = $x['pr_h']; $lead = $lang === 'en' ? 'This link is no longer active. Please simply reply to any of our emails and we will take care of it.' : $x['dead_l'];
  if ($s) {
    $a = (string)($_POST['a'] ?? ''); $tp = topics($s['topics']); $rest = array_diff($tp, ['offplan']); $both = in_array('offplan', $tp, true) && $rest;
    if ($post && $a === 'pause') { db()->prepare("UPDATE subs SET status='paused',paused_until=?,changed_at=? WHERE id=?")->execute([gmdate('Y-m-d', time() + 90 * 86400), now(), $s['id']]); sub_log((int)$s['id'], 'paused 90 days'); $h1 = $x['pd_h']; $lead = $x['pd_l']; }
    elseif ($post && $a === 'stop') { db()->prepare("UPDATE subs SET status='unsub',want='',changed_at=? WHERE id=?")->execute([now(), $s['id']]); sub_log((int)$s['id'], 'unsubscribed'); $h1 = $x['st_h']; $lead = $x['st_l']; }
    elseif ($post && $a === 'stopf' && $both) { db()->prepare('UPDATE subs SET topics=?,changed_at=? WHERE id=?')->execute([implode(',', $rest), now(), $s['id']]); sub_log((int)$s['id'], 'stopped the off-plan films'); $h1 = $x['sf_h']; $lead = $x['sf_l']; }
    else { $lead = $x['pr_l']; $body = '<form method="post"><button name="a" value="stop" class="btn">' . h($x['stop']) . '</button>' . ($both ? '<button name="a" value="stopf" class="btn ghost">' . h($x['stopf']) . '</button>' : '') . '<button name="a" value="pause" class="btn ghost">' . h($x['pause']) . '</button></form>'; }
  }
} elseif ($c !== '') {                             // ---- confirm
  $s = by_code($c); $wait = $s ? ($s['status'] === 'pending' ? topics($s['topics']) : ($s['status'] === 'confirmed' ? topics((string)$s['want']) : [])) : [];
  if ($s) $lang = isset($TX[$s['lang']]) ? $s['lang'] : 'en';
  $x = $TX[$lang]; $of = in_array('offplan', $wait ?: topics($s['topics'] ?? ''), true); $tn = in_array('tower', $wait, true); if ($of) $tag = $x['title'];
  $h1 = $of ? $x['cf_h'] : 'Confirm your market notes'; $lead = $x['dead_l'];
  if ($s && $wait && strtotime($s['requested_at'] . ' UTC') > time() - 7 * 86400 && !email_blocked($s['email'])) {
    $also = $of && $tn ? ' Your monthly note' . ($s['tower'] ? ' on ' . h($s['tower']) : '') . ' is included too.' : '';
    if ($post) {
      if ($s['status'] === 'pending') db()->prepare("UPDATE subs SET status='confirmed',confirmed_at=?,confirm_ip=?,changed_at=? WHERE id=?")->execute([now(), $ip, now(), $s['id']]);
      else db()->prepare("UPDATE subs SET topics=?,want='',confirm_ip=?,changed_at=? WHERE id=?")->execute([implode(',', array_unique(array_merge(topics($s['topics']), $wait))), $ip, now(), $s['id']]);
      sub_log((int)$s['id'], 'confirmed by link tap: ' . implode(',', $wait));
      if ($of) { $h1 = $x['ok_h']; $lead = h($x['ok_l']) . $also; }
      else { $h1 = 'Thank you, you are subscribed'; $lead = 'You will receive one short note a month' . ($s['tower'] ? ' about ' . h($s['tower']) : '') . '. Every email has a one-tap unsubscribe.'; } }
    elseif ($of) { $lead = h($x['cf_l']) . $also; $body = '<form method="post"><button class="btn">' . h($x['cf_b']) . '</button></form>'; }
    else { $lead = 'One tap and your monthly note' . ($s['tower'] ? ' on ' . h($s['tower']) : '') . ' is on its way.'; $body = '<form method="post"><button class="btn">Yes, send me the notes</button></form>'; }
  } elseif ($s && $s['status'] === 'confirmed') { $h1 = $x['al_h']; $lead = $x['al_l']; }
} else {                                           // ---- form and its submissions
  $x = $TX[$lang]; if ($films) $tag = $x['title'];
  $tower = clean($_GET['tower'] ?? '', 80) ?: tower_for_token($t);
  $act = (string)($_POST['a'] ?? ''); $email = strtolower(clean($_POST['email'] ?? '', 120)); $valid = filter_var($email, FILTER_VALIDATE_EMAIL) !== false;
  // The films box is ticked when somebody comes from an off-plan page and empty for owners; the tower box is the other way round.
  $wF = $post ? !empty($_POST['offplan']) : $films; $wT = $post ? !empty($_POST['towernote']) : !$films;
  if ($post && !empty($_POST['hp'])) { $act = 'bot'; }
  if ($post && $act === 'subscribe' && $valid && ($wF || $wT)) {
    if (rate_ok($ip) && !email_blocked($email)) {
      $want = $wT ? (!empty($_POST['nearby']) ? ['tower', 'nearby'] : ['tower']) : []; if ($wF) $want[] = 'offplan';
      $from = preg_replace('/[^a-z0-9-]/', '', strtolower($in('p', 60)));
      request_sub($email, $want, $wT ? clean($_POST['tower'] ?? $tower, 80) : '', $lang, trim(($wT ? $CONSENT : '') . ($wF ? "\n" . $x['consent'] : '')), $t !== '' ? 'vault link' : ($films ? 'off-plan page' . ($from !== '' ? ': ' . $from : '') : 'website'), $ip, $ua, $wF ? first_name($in('name', 80)) : '');
    }
    $h1 = $x['chk_h']; $lead = $x['chk_l'];
  } elseif ($post && $act === 'valuation' && $valid) {
    if (rate_ok($ip) && !email_blocked($email)) {
      $unit = clean($_POST['unit'] ?? '', 160); $oid = owner_of($email);
      $q = db()->prepare('SELECT id FROM subs WHERE email=?'); $q->execute([$email]); $sid = $q->fetchColumn();
      if (!$sid) { db()->prepare("INSERT INTO subs(email,owner_id,tower,topics,status,token,source,requested_at,changed_at) VALUES(?,?,?,?,'valuation',?,?,?,?)")->execute([$email, $oid, $tower, '', tok(), 'valuation request', now(), now()]); $sid = db()->lastInsertId(); }
      db()->prepare('UPDATE subs SET valuation=?, valuation_at=? WHERE id=?')->execute([$unit, now(), $sid]);
      sub_log((int)$sid, 'valuation requested: ' . $unit); ev(null, $oid ? (int)$oid : null, null, 'valuation', $email . ' | ' . $unit);
    }
    $h1 = 'Thank you, we have your request'; $lead = 'We will reply with a fair market view within one working day. No obligation.';
  } elseif ($post && $act === 'bot') { $h1 = $x['chk_h']; $lead = $x['chk_l']; }
  else {
    $tw = h($tower);
    $err = $post ? '<p class="small err">' . h($valid ? $x['none'] : $x['bad']) . '</p>' : '';
    $box = fn(string $n, bool $on, string $b, string $i): string => '<label class="chk"><input type="checkbox" name="' . $n . '" value="1"' . ($on ? ' checked' : '') . '><span><b>' . $b . '</b><i>' . $i . '</i></span></label>';
    $bF = $box('offplan', $wF, h($x['c_films']), h($x['c_films_i']));
    // The tower note is written in English, so the other languages show the films only.
    $bT = $lang === 'en' ? $box('towernote', $wT, 'Monthly update for ' . ($tw ?: 'my tower'), 'For owners. One email a month. Pause or stop any time.') : '';
    $near = $films ? '' : $box('nearby', false, 'Also tell me about nearby towers', 'A short list, same community.');
    if ($films) { $h1 = $x['h1']; $lead = $x['lead'];
      $what = '<div class="ll"><div class="lab">' . h($x['w_lab']) . '</div><p>' . h($x['w1']) . '<br>' . h($x['w2']) . '<br>' . h($x['w3']) . '</p></div>'; }
    else { $h1 = 'A short, calm note on ' . ($tw !== '' ? $tw : 'your tower') . ', once a month';
      $lead = 'Recent asking prices and rents, what is listed, and what has moved. Written for owners. No sales calls.';
      $what = '<div class="ll"><div class="lab">What you receive</div><p>Prices and rents for ' . ($tw ?: 'your tower') . '<br>Listings and recent deals nearby<br>One plain-English takeaway</p></div>'; }
    $body = $what
      . '<form method="post"><input type="hidden" name="a" value="subscribe"><input type="hidden" name="lang" value="' . $lang . '"><input type="hidden" name="tower" value="' . $tw . '">'
      . ($films ? '<input type="hidden" name="list" value="offplan"><input type="hidden" name="p" value="' . h($in('p', 60)) . '">' : '')
      . '<div class="hp"><input name="hp" tabindex="-1" autocomplete="off"></div>'
      . '<p class="lab sp">' . h($x['choices']) . '</p>' . ($films ? $bF . $bT : $bT . $near . $bF)
      . '<p class="lab sp"><label for="nm">' . h($x['name']) . '</label></p><input class="f" id="nm" name="name" value="' . h(first_name($in('name', 80))) . '" autocomplete="given-name" maxlength="40">'
      . '<p class="lab sp">' . h($x['email']) . '</p>' . $err . '<input class="f" type="email" name="email" value="' . ($valid ? h($email) : '') . '" required autocomplete="email" maxlength="120" dir="ltr">'
      . '<button class="btn">' . ($films ? h($x['btn']) : 'Send me the monthly note') . '</button><p class="small">' . h($x['after']) . '</p></form>'
      . ($films ? '' : '<div class="note"><b>Would you like a free valuation?</b><p>Share your unit and we reply with a fair market view within one working day. No obligation.</p>'
      . '<form method="post"><input type="hidden" name="a" value="valuation"><input type="hidden" name="tower" value="' . $tw . '"><div class="hp"><input name="hp" tabindex="-1" autocomplete="off"></div>'
      . '<input class="f" type="email" name="email" required placeholder="Your email" maxlength="120"><input class="f" name="unit" placeholder="Tower and unit number" maxlength="160"><button class="btn ghost">Ask for my valuation</button></form></div>')
      . '<p class="small">' . h($x['use']) . '</p>';
  }
}
?><!doctype html><html lang="<?= $lang === 'zh' ? 'zh-CN' : $lang ?>"<?= $lang === 'ar' ? ' dir="rtl"' : '' ?>><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title><?= h($tag) ?> | Dubai Property Nest</title><style>
:root{--navy:#223777;--gold:#D4A017;--text:#1A1A1A;--gray:#4A4A4A;--line:#E6E8EF;--cream:#FFFDF5}
*{box-sizing:border-box}body{margin:0;font-family:Montserrat,Arial,Helvetica,sans-serif;background:#fff;color:var(--text);line-height:1.6;display:flex;flex-direction:column;min-height:100vh}
header{display:flex;justify-content:space-between;align-items:center;padding:18px 20px}header img{height:30px}
.lab{font-size:11px;letter-spacing:.22em;text-transform:uppercase;color:var(--gray);font-weight:600;margin:0}
main{flex:1;width:100%;max-width:520px;padding:6px 20px 30px}h1{color:var(--navy);font-size:25px;line-height:1.25;margin:8px 0 10px;font-weight:700}
.lead{color:var(--gray);margin:0 0 20px}.ll{border-inline-start:3px solid var(--gold);padding-inline-start:12px;margin:0 0 6px}.ll p{margin:6px 0 0}
.sp{margin:22px 0 4px}.chk{display:flex;gap:12px;align-items:flex-start;padding:10px 0;border-bottom:1px solid var(--line)}.chk input{margin-top:5px;width:18px;height:18px;accent-color:#223777}
.chk b{color:var(--navy);display:block}.chk i{font-style:normal;font-size:12px;color:var(--gray)}
.f{width:100%;padding:12px;font:inherit;font-size:16px;border:1px solid #C9CFDF;border-radius:2px;margin:6px 0 14px}
.btn{display:block;width:100%;background:var(--navy);color:#fff;border:0;border-radius:2px;padding:14px 18px;font:inherit;font-weight:600;font-size:15px;cursor:pointer;margin:0 0 10px}
.btn.ghost{background:#fff;color:var(--navy);border:1px solid var(--navy)}
.note{background:var(--cream);border-left:4px solid var(--gold);padding:14px;margin:26px 0 12px}.note p{margin:4px 0 12px;font-size:14px}
.small{font-size:12px;color:var(--gray)}.err{color:#A12;font-size:13px}.hp{position:absolute;left:-9999px;height:0;overflow:hidden}[lang=ar] .lab,[lang=ar] footer span{letter-spacing:0}
footer{background:var(--navy);height:52px;display:flex;justify-content:space-between;align-items:center;padding:0 18px}footer img{height:22px}footer span{color:#fff;font-size:9px;letter-spacing:.24em;text-transform:uppercase}
</style></head><body>
<header><a href="https://dubaipropertynest.com"><img src="/subscribe/logo.svg?v=7" alt="Dubai Property Nest"></a><span class="lab"><?= h($tag) ?></span></header>
<main><h1><?= $h1 ?></h1><p class="lead"><?= $lead ?></p><?= $body ?></main>
<footer><img src="/subscribe/logo-w.svg?v=7" alt=""><span>Homes, Land and Beyond</span></footer></body></html>
