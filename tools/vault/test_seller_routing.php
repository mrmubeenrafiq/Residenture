<?php
// Run: php tools/vault/test_seller_routing.php  (no database needed). Exits 1 on any failure.
declare(strict_types=1);
if (PHP_SAPI !== 'cli') { http_response_code(404); exit; }
require __DIR__ . '/../../vault/lib.php';
$fail = 0;
$eq = function ($got, $want, string $what) use (&$fail) { if ($got !== $want) { $fail++; echo "FAIL $what: got " . var_export($got, true) . "\n"; } };

// Sellers on general forms are listings, buyers and tenants are needs.
$eq(seller_goal('xlead', 'sell'), 'Sell', 'xlead sell');
$eq(seller_goal('xlead', 'let-home'), 'Rent out', 'xlead let-home');
$eq(seller_goal('xlead', 'lease-out'), 'Rent out', 'xlead lease-out');
foreach (['res-buy', 'res-rent', 'off', 'com-lease', 'com-buy', 'land', ''] as $i) $eq(seller_goal('xlead', $i), '', "xlead $i stays a need");
$eq(seller_goal('clead', 'Sell'), 'Sell', 'clead Sell');
foreach (['Buy', 'Lease', 'Sublease', 'Invest'] as $i) $eq(seller_goal('clead', $i), '', "clead $i stays a need");
$eq(seller_goal('hlead', 'Sell'), 'Sell', 'hlead Sell');
$eq(seller_goal('olead', 'sell'), '', 'olead is always a need');

// Every answer the owner gave is kept.
$L = seller_listing('xlead', ['i' => 'sell', 'ot' => 'Commercial Land', 'sz' => '120000', 'ar' => 'Jebel Ali', 'em' => 'Dubai'], 'Sell');
$eq([$L['type'], $L['sub'], $L['segment'], $L['community'], $L['size'], $L['notes']], ['Commercial Land', 'Commercial Land', 'Land', 'Jebel Ali', '120000', ''], 'xlead land sale');
$L = seller_listing('xlead', ['i' => 'lease-out', 'ct' => 'Offices', 'sz' => '900', 'Emirate' => 'Sharjah'], 'Rent out');
$eq([$L['type'], $L['segment'], $L['notes']], ['Offices', 'Commercial', 'Form: Emirate: Sharjah'], 'xlead lease-out keeps emirate');
$L = seller_listing('clead', ['n' => 'Industrial Assets', 'i' => 'Sell', 't' => 'Warehouse', 'l' => 'Al Quoz', 'z' => '20000'], 'Sell');
$eq([$L['type'], $L['community'], $L['size'], $L['notes']], ['Warehouse', 'Al Quoz', '20000', 'Form: Page: Industrial Assets'], 'clead warehouse');

// Form origin: page, campaign tags and country, from our own site only.
$eq(form_origin('https://dubaipropertynest.com/off-plan/shahrukhz-residences/?utm_source=instagram&utm_campaign=dec-launch&fbclid=x1', 'ae'),
  ['Sent from page' => '/off-plan/shahrukhz-residences/', 'Campaign' => 'source=instagram, campaign=dec-launch, click=facebook', 'Visitor country' => 'AE'], 'origin with tags');
$eq(form_origin('https://www.dubaipropertynest.com/off-plan/'), ['Sent from page' => '/off-plan/'], 'origin plain page');
$eq(form_origin('https://evil.example/off-plan/?utm_source=x', 'XX'), [], 'other sites and unknown country ignored');
$eq(form_origin(''), [], 'no referer');

echo $fail ? "$fail failed\n" : "all passed\n";
exit($fail ? 1 : 0);
