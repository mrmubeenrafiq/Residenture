<?php
// Short share link /p/<slug> used in the "Copy for WhatsApp" text.
// People are sent straight to the project page (with WhatsApp UTMs).
// Link-preview bots (WhatsApp, Facebook, Telegram...) get the page's own
// title and description plus a JPG photo, because WhatsApp does not show
// the pages' .webp preview images. The project pages themselves are unchanged.
$slug = preg_replace('/[^a-z0-9-]/', '', strtolower($_GET['p'] ?? ''));
$root = dirname(__DIR__);
$page = $slug !== '' ? $root . '/' . $slug . '/index.html' : '';
if ($page === '' || !is_file($page)) {
    header('Location: /', true, 302);
    exit;
}
$dest = '/' . $slug . '/?utm_source=whatsapp&utm_medium=share';
$ua = $_SERVER['HTTP_USER_AGENT'] ?? '';
if (!preg_match('/whatsapp|facebookexternalhit|facebot|telegrambot|twitterbot|linkedinbot|slackbot|discordbot|skypeuripreview|bot|crawler|spider|preview/i', $ua)) {
    header('Location: ' . $dest, true, 302);
    exit;
}
$html = (string) file_get_contents($page);
$meta = function ($prop) use ($html) {
    return preg_match('/<meta property="og:' . $prop . '" content="([^"]*)"/', $html, $m) ? $m[1] : '';
};
$site = 'https://dubaipropertynest.com';
$img = is_file($root . '/dpn-images/og/' . $slug . '.jpg')
    ? $site . '/dpn-images/og/' . $slug . '.jpg?v=' . filemtime($root . '/dpn-images/og/' . $slug . '.jpg')
    : $meta('image');
$title = $meta('title');
$desc = $meta('description');
$e = function ($s) { return htmlspecialchars($s, ENT_QUOTES, 'UTF-8', false); };
header('Content-Type: text/html; charset=utf-8');
header('Cache-Control: public, max-age=3600');
?><!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title><?= $e($title) ?></title>
<meta name="robots" content="noindex">
<link rel="canonical" href="<?= $e($site . '/' . $slug . '/') ?>">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Dubai Property Nest">
<meta property="og:title" content="<?= $e($title) ?>">
<meta property="og:description" content="<?= $e($desc) ?>">
<meta property="og:url" content="<?= $e($site . '/p/' . $slug) ?>">
<?php if ($img !== '') { ?>
<meta property="og:image" content="<?= $e($img) ?>">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="<?= $e($img) ?>">
<?php } ?>
<meta http-equiv="refresh" content="0;url=<?= $e($dest) ?>">
</head><body><a href="<?= $e($dest) ?>"><?= $e($title) ?></a></body></html>
