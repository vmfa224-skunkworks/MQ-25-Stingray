# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""python3 compare_views.py OLD_DIR NEW_DIR [SHEET.png] [--limit 12]      same-named pictures of two exports: how much of each changed and where.
changed = pixels (after a 3x3 mean, so that texel shifts of a new UV packing do not count) with any channel off by more than the limit (of 255).
box = where they are (left, top, right, bottom). SHEET: old | new | change (white = changed) for the views with more than 0.05 % changed."""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
a = sys.argv[1:]; lim = int(a[a.index('--limit')+1]) if '--limit' in a else 12; o, n = a[:2]; sheet = a[2] if len(a) > 2 and a[2][:2] != '--' else None; rows = []
A, B = ({f for f in os.listdir(d) if f.endswith('.png')} for d in (o, n)); print(f'{"view":30}{"changed %":>10}{"mean diff":>10}{"max":>5}  box')
for f in sorted(A & B):
    p, q = (Image.open(os.path.join(d, f)).convert('RGB') for d in (o, n))
    if p.size != q.size: print(f'{f:30} size {p.size} -> {q.size}'); continue
    D = np.abs(*[np.subtract(*(np.asarray(i.filter(ImageFilter.BoxBlur(1)), int) for i in (p, q)))]).max(2); M = D > lim; ys, xs = np.nonzero(M); s = 100*M.mean()
    print(f'{f[:-4]:30}{s:10.3f}{D.mean():10.2f}{D.max():5}  {(int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) else ""}'); rows += [(f, p, q, M)] if s > .05 else []
print('only in the old set:', sorted(A-B) or 'none', '| only in the new set:', sorted(B-A) or 'none')
if sheet and rows:
    W, H = 640, 360; S = Image.new('RGB', (3*W+12, len(rows)*(H+30)), (18, 20, 24)); d = ImageDraw.Draw(S)
    for r, (f, p, q, M) in enumerate(rows):
        d.text((8, r*(H+30)+4), f[:-4]+'     old | new | changed', font=ImageFont.load_default(size=18), fill=(225, 228, 232))
        for c, i in enumerate((p, q, Image.fromarray((M*255).astype(np.uint8)).convert('RGB').filter(ImageFilter.MaxFilter(5)))): S.paste(i.resize((W, H)), (c*(W+6), r*(H+30)+30))
    S.save(sheet); print(sheet, S.size)
