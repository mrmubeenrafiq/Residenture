#!/usr/bin/env python3
"""Pictures for the off-plan films emails: the project's preview picture with the same play button on every one.
Most email apps do not play film inside the email, so the picture opens the project page where the film plays.
  python3 tools/news/make_images.py        makes dpn-images/news/<page>.jpg for every dpn-images/og/<page>.jpg
Needs Pillow. The six small PNGs (logo, icons) next to them are made once from subscribe/logo*.svg and the site's own icons."""
import glob, os
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'dpn-images', 'news')


def has_button(im):
    """True when the navy button is already in the middle (navy left of centre, white in the arrow)."""
    a, b = im.getpixel((548, 315)), im.getpixel((595, 315))
    return all(abs(x - y) < 26 for x, y in zip(a, (34, 55, 119))) and min(b) > 225


def button(im, k=4):
    s = 168 * k; b = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(b); c = s // 2
    d.ellipse((c - 78 * k, c - 78 * k, c + 78 * k, c + 78 * k), fill=(212, 160, 23, 255))
    d.ellipse((c - 72 * k, c - 72 * k, c + 72 * k, c + 72 * k), fill=(34, 55, 119, 255))
    d.polygon([(c - 23 * k, c - 30 * k), (c - 23 * k, c + 30 * k), (c + 31 * k, c)], fill=(255, 255, 255, 255))
    b = b.resize((168, 168), Image.LANCZOS); im.paste(b, (600 - 84, 315 - 84), b)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); n = 0
    for f in sorted(glob.glob(os.path.join(ROOT, 'dpn-images', 'og', '*.jpg'))):
        im = Image.open(f).convert('RGB')
        if im.size != (1200, 630): im = im.resize((1200, 630), Image.LANCZOS)
        if not has_button(im): button(im); n += 1
        im.save(os.path.join(OUT, os.path.basename(f)), quality=80, optimize=True, progressive=True)
    print('pictures ready, play button added to', n)
