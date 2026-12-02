#!/usr/bin/env python3
"""Dubai Property Nest photo prep, icon watermark only. For off-plan PROJECT photos use dpn_image_brand.py instead (navy band, logo and tagline; owner rule of 2 Dec 2026).
Usage: python3 tools/dpn_image_prep.py SRC_DIR OUT_DIR
For every JPG/PNG in SRC_DIR: 1) trim any baked flat banner strip at the bottom,
2) stamp the DPN leaf icon (brand green + gold) bottom-right, 3) save JPG to OUT_DIR.
Needs only Pillow + numpy. Sources are never modified."""
import sys, pathlib
import numpy as np
from PIL import Image, ImageFilter

ICON = pathlib.Path(__file__).with_name('dpn_icon_mark.png')

def trim_strip(im):
    a = np.asarray(im.convert('RGB')).astype(float)
    h = a.shape[0]
    start = int(h * 0.78)
    flat = lambda y: y < h and a[y].std(0).mean() < 12
    for y in range(start, h - 12):
        if flat(y) and flat(y + 6) and flat(y + 12):
            return im.crop((0, 0, im.width, y - 2))
    return im  # no strip found

def stamp(im, width_frac=0.10, margin_frac=0.03, opacity=0.92):
    icon = Image.open(ICON).convert('RGBA')
    w = int(im.width * width_frac)
    icon = icon.resize((w, int(icon.height * w / icon.width)), Image.LANCZOS)
    alpha = icon.getchannel('A').point(lambda v: int(v * opacity))
    icon.putalpha(alpha)
    m = int(im.width * margin_frac)
    x, y = im.width - w - m, im.height - icon.height - m
    base = im.convert('RGBA')
    shadow = Image.new('RGBA', base.size, (0, 0, 0, 0))
    sh = Image.new('RGBA', icon.size, (0, 0, 0, 110)); sh.putalpha(alpha.point(lambda v: int(v * 0.45)))
    shadow.paste(sh, (x, y + 3)); shadow = shadow.filter(ImageFilter.GaussianBlur(5))
    base = Image.alpha_composite(base, shadow)
    base.alpha_composite(icon, (x, y))
    return base.convert('RGB')

def main(src, out):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    for f in sorted(pathlib.Path(src).iterdir()):
        if f.suffix.lower() not in ('.jpg', '.jpeg', '.png'): continue
        im = stamp(trim_strip(Image.open(f).convert('RGB')))
        im.save(out / (f.stem + '.jpg'), quality=88, optimize=True, progressive=True)
        print(f.name, '->', im.size)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
