#!/usr/bin/env python3
"""Dubai Property Nest project photo branding (owner's rule of 2 Dec 2026, replaces "icon only").
Usage: python3 tools/dpn_image_brand.py SRC_DIR OUT_DIR
For every JPG/PNG/WEBP in SRC_DIR: 1) trim any baked flat banner strip at the bottom,
2) centre-crop to the gallery shape 4:3 and resize to 1200x900, so the site never crops it again,
3) add the navy band at the bottom: white logo left, tagline right (tools/dpn_brand_band.png),
4) save JPG to OUT_DIR. Needs only Pillow + numpy. Sources are never modified.
Always run on the ORIGINAL photo, never on one that is already stamped or branded."""
import sys, pathlib
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from dpn_image_prep import trim_strip

BAND = pathlib.Path(__file__).with_name('dpn_brand_band.png')
W, H = 1200, 900

def crop_43(im):
    w, h = im.size
    if w * 3 >= h * 4:                      # too wide: cut the sides
        tw = h * 4 // 3; x = (w - tw) // 2
        im = im.crop((x, 0, x + tw, h))
    else:                                   # too tall: cut top and bottom
        th = w * 3 // 4; y = (h - th) // 2
        im = im.crop((0, y, w, y + th))
    return im.resize((W, H), Image.LANCZOS)

def brand(im):
    band = Image.open(BAND).convert('RGB')
    if band.size[0] != W: raise ValueError('band must be %dpx wide' % W)
    out = crop_43(trim_strip(im.convert('RGB')))
    out.paste(band, (0, H - band.size[1]))
    return out

def main(src, out):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    for f in sorted(pathlib.Path(src).iterdir()):
        if f.suffix.lower() not in ('.jpg', '.jpeg', '.png', '.webp'): continue
        brand(Image.open(f)).save(out / (f.stem + '.jpg'), quality=88, optimize=True, progressive=True)
        print(f.name, '->', (W, H))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
