# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""US national star-and-bar insignia, low-visibility Navy versions, from the OFFICIAL geometry (Wikimedia Commons
'Roundel of the USAF.svg', US Government work = public domain; copy in decals/ref/). Owner 2026-12-16: "find the real
navy roudel thing and all that". Outputs RGBA PNGs (2:1 is NOT the aspect: the SVG is 204 x 108):
  *_outline_<tone>.png  - contours of the insignia silhouette + the star, one gray (classic TPS low-vis)
  *_subdued.png         - solid two-tone gray: white areas light, blue areas dark, red stripe dropped
Run: python3 make_insignia.py OUTDIR"""
import sys, pathlib, subprocess, re
import numpy as np
from PIL import Image, ImageFilter
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
SRC = pathlib.Path(__file__).parent / 'decals' / 'ref' / 'roundel_usaf_commons.svg'
svg = SRC.read_text()
W = 2040   # px across (204 units -> 10 px per unit)
def raster(text, name):
    p = out / name; tmp = out / ('_' + name + '.svg'); tmp.write_text(text)
    subprocess.run(['rsvg-convert', '-w', str(W), str(tmp), '-o', str(p)], check=True); tmp.unlink()
    return np.array(Image.open(p).convert('RGBA')).astype(np.float32) / 255
# masks: silhouette (alpha) and the 'white' areas (star + bars), red stripe counted as white (low-vis drops it)
mono = re.sub(r'#8f1700', '#ffffff', svg)
a = raster(mono, '_mono.png')
sil = a[..., 3] > 0.5
white = sil & (a[..., 0] > 0.5)
(out / '_mono.png').unlink()
def edges(mask, t, pad=40):
    m = Image.fromarray(np.pad(mask, pad).astype(np.uint8) * 255)    # pad: the disc touches the image edge
    grow = np.array(m.filter(ImageFilter.MaxFilter(t))) > 127; shrink = np.array(m.filter(ImageFilter.MinFilter(t))) > 127
    return (grow & ~shrink)[pad:-pad, pad:-pad]
LIGHT, DARK = (152, 157, 160), (72, 78, 84)        # on Dark Ghost Gray / on Light Ghost Gray
# star straight from the SVG geometry: 5 points on r = 48 units (inner circle), point up, centre (102, 54)
from PIL import ImageDraw
import math
H = sil.shape[0]; U = W / 204
pts = [(102 * U + (48 if k % 2 == 0 else 48 * math.sin(math.radians(18)) / math.sin(math.radians(126))) * U * math.cos(-math.pi / 2 + k * math.pi / 5),
        54 * U + (48 if k % 2 == 0 else 48 * math.sin(math.radians(18)) / math.sin(math.radians(126))) * U * math.sin(-math.pi / 2 + k * math.pi / 5)) for k in range(10)]
sm = Image.new('L', (W, H), 0); ImageDraw.Draw(sm).polygon(pts, fill=255); star = np.array(sm) > 127
for tone, col in (('light', LIGHT), ('dark', DARK)):
    line = edges(sil, 13) | edges(star, 13)
    im = np.zeros((H, W, 4), np.uint8); im[line] = (*col, 255)
    Image.fromarray(im).save(out / f'us_insignia_outline_{tone}.png'); print('insignia outline', tone, im.shape[1::-1])
im = np.zeros((H, W, 4), np.uint8); im[sil] = (*DARK, 255); im[white] = (*LIGHT, 255)
Image.fromarray(im).save(out / 'us_insignia_subdued.png'); print('insignia subdued', im.shape[1::-1])
