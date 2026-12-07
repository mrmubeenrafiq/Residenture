<?php
// Listings Vault: read an owner's latest emails, then reply from agent@dubaipropertynest.com. Functions only; index.php calls them.
declare(strict_types=1);
if (basename($_SERVER['SCRIPT_FILENAME'] ?? '') === 'mail.php') { http_response_code(404); exit; }

function mail_btn(array $o): void {
  if (!empty($GLOBALS['GUEST'])) return; // demo guests never see owner mail
  if (!empty($o['email']) && empty($o['unsub'])) echo '<div class="row"><a class="btn ghost" href="?m=' . (int)$o['id'] . '">Email owner</a></div>';
}

// Short "Recent communication" list for one owner: who, when, gist. Rebuilt by the engine every few minutes (table comm).
function comm_box(int $oid): void {
  if (!empty($GLOBALS['GUEST'])) return;
  $q = db()->prepare('SELECT * FROM comm WHERE owner_id=? ORDER BY at DESC LIMIT 6'); $q->execute([$oid]); $rows = $q->fetchAll();
  echo '<h2 class="h2">Recent communication</h2>';
  if (!$rows) { echo '<p class="gray small">Nothing recorded yet.</p>'; return; }
  echo '<ul class="tl">';
  foreach ($rows as $r) echo '<li><span class="gray small">' . h(date('j M', strtotime($r['at']))) . ' · ' . h($r['who']) . '</span><br>' . h($r['t']) . '</li>';
  echo '</ul>';
}

// POST: queue a reply. The engine sends it from agent@ within about 5 minutes.
function mail_queue(int $oid): string {
  if (!empty($GLOBALS['GUEST'])) return './';
  $q = db()->prepare('SELECT * FROM owners WHERE id=?'); $q->execute([$oid]); $o = $q->fetch();
  $sub = clean($_POST['subject'] ?? '', 150); $body = trim(str_replace("\r", '', (string)($_POST['body'] ?? '')));
  if (!$o || $o['email'] === '' || $o['unsub'] || $sub === '' || mb_strlen($body) < 5) return "?m=$oid&err=1";
  db()->prepare('INSERT INTO mailq(owner_id,to_addr,subject,body,at) VALUES(?,?,?,?,?)')->execute([$oid, $o['email'], $sub, mb_substr($body, 0, 5000), now()]);
  return "?m=$oid&queued=1";
}

function mail_page(int $oid): void {
  global $owners, $csrf;
  if (!empty($GLOBALS['GUEST'])) { header('Location: ./'); exit; }
  $o = $owners[$oid] ?? null; if (!$o || $o['email'] === '') { header('Location: ./'); exit; }
  $ms = db()->prepare('SELECT * FROM mail WHERE owner_id=? ORDER BY at DESC LIMIT 15'); $ms->execute([$oid]); $mails = $ms->fetchAll();
  $first = explode(' ', trim($o['name'] ?: 'there'))[0];
  $sub = $mails ? (preg_match('/^re:/i', $mails[0]['subject']) ? $mails[0]['subject'] : 'Re: ' . $mails[0]['subject']) : 'Your property with Dubai Property Nest';
  $draft = "Dear $first,\n\nThank you very much for your message.\n\n\n\nWarm regards,\nDubai Property Nest\nWhatsApp +971 56 587 9150\ndubaipropertynest.com";
  page_top('Email ' . ($o['name'] ?: 'owner'), 'EMAIL OWNER'); ?>
  <section class="pad"><a class="back" href="?o=<?= $oid ?>">Back to owner</a><h1 class="h1"><?= h($o['name'] ?: 'Owner') ?></h1>
  <div class="lln small"><?= h($o['email']) ?></div>
  <?php if (isset($_GET['queued'])): ?><p class="ok">Done. Your reply goes out from agent@dubaipropertynest.com within about 5 minutes.</p><?php endif; ?>
  <?php if (isset($_GET['err'])): ?><p class="err">Please write a subject and a short message.</p><?php endif; ?>
  <h2 class="h2">Read first: their latest emails</h2>
  <?php if (!$mails): ?><p class="gray small">No email from this owner in the inbox yet. New replies appear here within about 5 minutes.</p><?php endif; ?>
  <?php foreach ($mails as $m): ?><article class="card"><div class="lab"><?= h(date('j M Y, H:i', strtotime($m['at']) + 4 * 3600)) ?> Dubai · from owner</div>
    <b><?= h($m['subject']) ?></b><div class="small" style="white-space:pre-wrap;margin-top:6px"><?= h($m['body']) ?></div></article><?php endforeach; ?>
  <h2 class="h2">Reply from Dubai Property Nest</h2>
  <form method="post" class="f"><input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="act" value="mailq"><input type="hidden" name="id" value="<?= $oid ?>">
    <label>Subject<input name="subject" value="<?= h($sub) ?>" maxlength="150" required></label>
    <label>Message<textarea name="body" rows="10" required><?= h($draft) ?></textarea></label>
    <button class="btn">Send from agent@dubaipropertynest.com</button><p class="small gray">Kind and simple. The owner sees our address, never yours.</p></form>
  <?php comm_box($oid); ?>
  </section><?php page_end();
}
