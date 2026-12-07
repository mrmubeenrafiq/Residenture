<?php
// Make or manage a Vault guest demo link from the server command line (web access to this folder is denied).
//   php guest_link.php new       makes a link: one open only, stops 24 hours after it is made, read only
//   php guest_link.php list      shows the last links and their state
//   php guest_link.php stop ID   stops a link at once
if (PHP_SAPI !== 'cli') { http_response_code(404); exit; }
$_SERVER['SCRIPT_FILENAME'] = 'guest_link.php';
require __DIR__ . '/../../vault/lib.php';
require __DIR__ . '/../../vault/guest.php';
$cmd = $argv[1] ?? 'list';
if ($cmd === 'new') {
  $g = guest_issue(); $_SERVER['HTTP_HOST'] = 'dubaipropertynest.com';
  echo 'GUESTLINK ' . guest_url($g['token']) . "\nStops " . guest_dubai($g['expires']) . " Dubai time (id {$g['id']})\n";
} elseif ($cmd === 'stop' && isset($argv[2])) { guest_revoke((int)$argv[2]); echo "stopped {$argv[2]}\n"; }
else foreach (guest_list() as $g) echo "#{$g['id']} " . guest_state($g) . ' stops ' . guest_dubai($g['expires']) . "\n";
