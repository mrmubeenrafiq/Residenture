<?php
// WhatsApp Business first, for places that cannot hold an intent:// link (artifacts, chat).
// /vault/go.php?p=<digits>&t=<text>  ->  Android: opens WhatsApp Business (com.whatsapp.w4b); fallback and other devices: normal wa.me link.
// Public on purpose (no data stored, nothing read): it only builds a link from the two values in the address.
declare(strict_types=1);
header('X-Robots-Tag: noindex, nofollow'); header('Referrer-Policy: no-referrer'); header('Cache-Control: no-store');
header("Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'");
$p = preg_replace('/\D+/', '', (string)($_GET['p'] ?? ''));
$t = mb_substr((string)($_GET['t'] ?? ''), 0, 1000);
if (strlen($p) < 8 || strlen($p) > 15) { http_response_code(400); echo 'Phone number missing.'; exit; }
$web = 'https://wa.me/' . $p . ($t !== '' ? '?text=' . rawurlencode($t) : '');
if (!preg_match('/Android/i', $_SERVER['HTTP_USER_AGENT'] ?? '')) { header('Location: ' . $web, true, 302); exit; }
$intent = 'intent://send/?phone=' . $p . ($t !== '' ? '&text=' . rawurlencode($t) : '') . '#Intent;scheme=whatsapp;package=com.whatsapp.w4b;S.browser_fallback_url=' . rawurlencode($web) . ';end';
$h = fn(string $s): string => htmlspecialchars($s, ENT_QUOTES, 'UTF-8');
?><!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Opening WhatsApp Business</title>
<style>body{font-family:Montserrat,Arial,sans-serif;margin:0;padding:28px 22px;color:#1A1A1A;background:#fff}h1{font-size:18px;color:#223777;margin:0 0 8px}p{font-size:15px;line-height:1.6;color:#4A4A4A;margin:8px 0 18px}a.b{display:block;text-align:center;padding:16px;font-weight:600;font-size:16px;text-decoration:none;border-radius:2px;background:#223777;color:#fff}a.o{display:block;text-align:center;margin-top:16px;color:#223777;font-size:14px}</style></head>
<body><h1>Opening WhatsApp Business</h1><p>If nothing happens, tap the button.</p>
<a class="b" href="<?= $h($intent) ?>">Open WhatsApp Business</a>
<a class="o" href="<?= $h($web) ?>">Business app will not open? Use normal WhatsApp</a>
<script>setTimeout(function(){location.replace(<?= json_encode($intent, JSON_UNESCAPED_SLASHES | JSON_HEX_TAG | JSON_HEX_AMP) ?>)},150)</script></body></html>
