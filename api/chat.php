<?php
// Short WhatsApp link for shared project texts: /chat/<project-slug> opens WhatsApp to +971 56 587 9150
// with a ready message naming the project. Keeps the shared text clean (no long wa.me link).
declare(strict_types=1);
header('X-Robots-Tag: noindex');
$s = strtolower(preg_replace('/[^a-z0-9-]/i', '', (string)($_GET['p'] ?? '')));
$name = $s === '' ? '' : implode(' ', array_map(fn($w) => in_array($w, ['and', 'by', 'of', 'the', 'at'], true) ? $w : ucfirst($w), explode('-', substr($s, 0, 80))));
$msg = $name === '' ? 'Hi Mubeen, I would like details on an off-plan project.' : "Hi Mubeen, I am interested in $name. Please send me details.";
header('Location: https://wa.me/971565879150?text=' . rawurlencode($msg), true, 302);
exit;
