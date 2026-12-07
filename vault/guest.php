<?php
// Vault guest demo links: one-time, expire 24 hours after they are made, read-only, private details hidden.
// Only a hash of each link is stored. Included by index.php and by tools/vault/guest_link.php.
declare(strict_types=1);
if (basename($_SERVER['SCRIPT_FILENAME'] ?? '') === 'guest.php') { http_response_code(404); exit; }

const GUEST_HOURS = 24;

function guest_init(): void {
  static $done = false; if ($done) return; $done = true;
  db()->exec('CREATE TABLE IF NOT EXISTS guest_links(id INTEGER PRIMARY KEY, hash TEXT UNIQUE, created TEXT, expires TEXT, used_at TEXT, revoked INTEGER DEFAULT 0, label TEXT DEFAULT "")');
}
function guest_hash(string $t): string { return hash('sha256', $t); }
function guest_ts(string $utc): int { return (int)strtotime($utc . ' UTC'); }

// Makes a new link token (shown once, never stored in clear).
function guest_issue(string $label = ''): array {
  guest_init(); $t = tok(24); $exp = gmdate('Y-m-d H:i:s', time() + GUEST_HOURS * 3600);
  db()->prepare('INSERT INTO guest_links(hash,created,expires,label) VALUES(?,?,?,?)')->execute([guest_hash($t), now(), $exp, clean($label, 60)]);
  return ['id' => (int)db()->lastInsertId(), 'token' => $t, 'expires' => $exp];
}
// First use only: returns the link id and marks it used, or null when unknown, used, cancelled or older than 24 hours.
function guest_claim(string $t): ?int {
  guest_init(); if ($t === '' || strlen($t) > 100) return null;
  $q = db()->prepare('SELECT * FROM guest_links WHERE hash=?'); $q->execute([guest_hash($t)]); $r = $q->fetch();
  if (!$r || $r['used_at'] || $r['revoked'] || guest_ts($r['expires']) <= time()) return null;
  $u = db()->prepare('UPDATE guest_links SET used_at=? WHERE id=? AND used_at IS NULL'); $u->execute([now(), $r['id']]);
  return $u->rowCount() === 1 ? (int)$r['id'] : null;   // two taps at once: only one wins
}
// Every request of a guest session is checked here, so expiry and cancelling work at once on the server.
function guest_row(int $id): ?array {
  guest_init(); $q = db()->prepare('SELECT * FROM guest_links WHERE id=?'); $q->execute([$id]); $r = $q->fetch();
  return ($r && !$r['revoked'] && guest_ts($r['expires']) > time()) ? $r : null;
}
function guest_revoke(int $id): void { guest_init(); db()->prepare('UPDATE guest_links SET revoked=1 WHERE id=?')->execute([$id]); }
function guest_list(): array { guest_init(); return db()->query('SELECT * FROM guest_links ORDER BY id DESC LIMIT 10')->fetchAll(); }
function guest_state(array $r): string {
  return $r['revoked'] ? 'cancelled' : (guest_ts($r['expires']) <= time() ? 'expired' : ($r['used_at'] ? 'in use' : 'waiting to be opened'));
}
function guest_dubai(string $utc): string { return gmdate('j M, g:i a', guest_ts($utc) + 4 * 3600); }
function guest_url(string $t): string { return 'https://' . (preg_match('/^[a-z0-9.-]+$/i', $_SERVER['HTTP_HOST'] ?? '') ? $_SERVER['HTTP_HOST'] : 'dubaipropertynest.com') . '/vault/?g=' . $t; }

// ---- hiding private details (applied once, right after the data is loaded, so every screen is covered) ----
function guest_name(string $n): string {
  $p = preg_split('/\s+/', trim($n), -1, PREG_SPLIT_NO_EMPTY); if (!$p) return '';
  return count($p) > 1 ? $p[0] . ' ' . mb_strtoupper(mb_substr(end($p), 0, 1)) . '.' : $p[0];
}
function guest_scrub(string $s): string {          // removes emails, links and phone-like numbers from free text
  $s = preg_replace('/[\w.+-]+@[\w-]+(\.[\w-]+)+/u', '[hidden]', $s);
  $s = preg_replace('~(https?://|wa\.me/|www\.)\S+~i', '[hidden]', $s);
  return preg_replace('/\+?\d[\d\s().-]{6,}\d/', '[hidden]', $s);
}
function guest_mask_owners(array $owners): array {
  foreach ($owners as $k => $o) { $owners[$k]['name'] = guest_name((string)$o['name']); $owners[$k]['email'] = ''; $owners[$k]['phone'] = ''; $owners[$k]['notes'] = ''; $owners[$k]['token'] = ''; $owners[$k]['_masked'] = 1; }
  return $owners;
}
function guest_mask_reqs(array $R): array {
  foreach ($R as $k => $r) { $R[$k]['name'] = guest_name((string)$r['name']); $R[$k]['email'] = ''; $R[$k]['phone'] = ''; $R[$k]['token'] = '';
    foreach (['details', 'community', 'budget', 'move_in'] as $f) $R[$k][$f] = guest_scrub((string)$r[$f]); }
  return $R;
}
function guest_mask_listings(array $L): array {
  foreach ($L as $k => $l) { $L[$k]['token'] = ''; $L[$k]['notes'] = guest_scrub((string)$l['notes']); }
  return $L;
}
