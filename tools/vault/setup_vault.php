<?php
// One-time server setup for the Listings Vault. Command line only (web access to this folder is denied).
//   php setup_vault.php          creates the private config once and installs the engine next to the outreach tools
// Safe to run again: an existing config is kept, only the engine files are refreshed.
if (PHP_SAPI !== 'cli') { http_response_code(404); exit; }
$home = dirname(__DIR__, 5);                       // public_html/tools/vault -> /home/u613347052
$vd = $home . '/dpn_private/vault';
$tools = $home . '/dpn_private/_Shared/_tools';
if (!is_dir($home . '/dpn_private')) { fwrite(STDERR, "dpn_private not found under $home\n"); exit(1); }
if (!is_dir($vd)) mkdir($vd, 0700, true);
chmod($vd, 0700);

$cf = $vd . '/config.php';
if (!is_file($cf)) {
  $code = strtoupper(substr(bin2hex(random_bytes(4)), 0, 8));
  $c = ['secret' => bin2hex(random_bytes(32)), 'pw_hash' => '', 'setup' => $code];
  file_put_contents($cf, '<?php return ' . var_export($c, true) . ";\n");
  chmod($cf, 0600);
  echo "CONFIG created. One-time setup code: $code\n";
} else {
  $c = require $cf;
  echo empty($c['pw_hash']) ? "CONFIG exists, password not set yet. Setup code: " . ($c['setup'] ?? '?') . "\n" : "CONFIG exists, password already set.\n";
}
if (!is_file($vd . '/summary_to.txt')) file_put_contents($vd . '/summary_to.txt', "agent@dubaipropertynest.com\n");

foreach (['stop_rule.py', 'vault_daily.py', 'vault_mail.py', 'news_replies.py', 'offplan_out.py', 'mail_labels.py', 'mail_labels.json'] as $f) {
  copy(__DIR__ . '/' . $f, $tools . '/' . $f);
  chmod($tools . '/' . $f, 0700);
  echo "installed $f\n";
}
echo "done\n";
