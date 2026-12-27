# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Draw a UV paint guide PNG from <name>_uvinfo.json (Blender can't export its UV layout headless).
usage: python3 uv_guide.py DIR NAME [livery.png to overlay]"""
import json, sys
from PIL import Image, ImageDraw
d, name = sys.argv[1], sys.argv[2]
j = json.load(open(f'{d}/{name}_uvinfo.json')); S = j['size']
bg = Image.open(sys.argv[3]).convert('RGB') if len(sys.argv) > 3 else Image.new('RGB', (S, S), (24, 26, 30))
im = bg.copy(); dr = ImageDraw.Draw(im)
for t in j['uv_tris']:
    pts = [(u * S, (1 - v) * S) for u, v in t]
    dr.line(pts + [pts[0]], fill=(255, 150, 60), width=1)
for n, o in j['objects'].items():
    x0, y0, x1, y1 = o['uv_box']; dr.text((x0 * S + 4, (1 - y1) * S + 4), n, fill=(120, 220, 255))
im.save(f'{d}/{name}_uv{"_on_" + sys.argv[3].rsplit("/",1)[-1].split(".")[0] if len(sys.argv) > 3 else ""}.png'); print('wrote')
