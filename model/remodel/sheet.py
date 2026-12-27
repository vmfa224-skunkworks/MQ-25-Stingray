# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""python3 sheet.py OLD_DIR NEW_DIR OUT.png [--views a,b] [--tag-old T] [--tag-new T] [--width 900] [--labels "old 0.37,new R1"]
Pairs old | new per view (files VIEW.png or TAG_VIEW.png), labeled. A missing picture gives an empty labeled cell."""
import sys, os
from PIL import Image, ImageDraw, ImageFont
a = sys.argv[1:]
def opt(k, d=None): return a[a.index(k)+1] if k in a else d
od, nd, out = a[:3]; W = int(opt('--width', 900)); H = W*9//16; B = 34; lab = opt('--labels', 'old,new').split(',')
ORDER = ['receiver', 'receiver_close', 'rear34_left_low', 'front34', 'side_left', 'top', 'underside', 'store_close', 'gear_nose', 'gear_main_left', 'inlet', 'nozzle_tail']
def pics(d, tag): return {f[:-4][len(tag)+1 if tag else 0:]: os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith('.png') and (not tag or f.startswith(tag+'_'))}
P = [pics(od, opt('--tag-old')), pics(nd, opt('--tag-new'))]
views = opt('--views'); views = views.split(',') if views else [v for v in ORDER if v in P[0] or v in P[1]]+sorted((set(P[0]) & set(P[1]))-set(ORDER))
if not views: raise SystemExit('sheet: no pictures found')
font = ImageFont.load_default(size=20); S = Image.new('RGB', (2*W+6, len(views)*(H+B)), (18, 20, 24)); d = ImageDraw.Draw(S)
for r, v in enumerate(views):
    for c in (0, 1):
        x, y = c*(W+6), r*(H+B); d.text((x+10, y+5), f'{v}   {lab[c]}', font=font, fill=(225, 228, 232))
        if v in P[c]:
            im = Image.open(P[c][v]).convert('RGB'); im.thumbnail((W, H), Image.LANCZOS); S.paste(im, (x+(W-im.width)//2, y+B))
        else: d.rectangle((x, y+B, x+W-1, y+B+H-1), outline=(80, 80, 80)); d.text((x+W//2-50, y+B+H//2), 'no picture', font=font, fill=(130, 130, 130))
S.save(out); print(out, S.size, len(views), 'views')
