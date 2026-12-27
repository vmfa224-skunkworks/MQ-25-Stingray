# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""DANGER / ARRESTING HOOK in a frame with a down arrow, as on the lower aft left side of the real aircraft (ref/img/dvids_9641126.jpg: x_ref 14.8, about
0.57 m wide). Same font and grays as ../make_navy_decals.py.   python3 make_hook_stencil.py   -> mq25_hook_stencil_dark.png beside this script"""
import os
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); F = os.environ.get('NAVY_FONT') or os.path.join(H, '..', 'decals', 'fonts', 'StardosStencil-Bold.ttf'); W, Q = 1140, 480; C = (70, 76, 82, 255)
im = Image.new('RGBA', (W, Q), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rectangle((6, 6, W-7, 322), outline=C, width=28)      # 14 mm on the skin (R8); 12 px was 0.9 texel and broke up


def line(s, y, h, w):
    f = ImageFont.truetype(F, h); b = f.getbbox(s)
    while b[2]-b[0] > w: h -= 2; f = ImageFont.truetype(F, h); b = f.getbbox(s)
    d.text(((W-(b[2]-b[0]))/2-b[0], y-b[1]), s, font=f, fill=C); return b[3]-b[1]


a = line('DANGER', 62, 150, 900); line('ARRESTING HOOK', 62+a+34, 150, 1000)
d.rectangle((W/2-15, 338, W/2+15, 404), fill=C); d.polygon([(W/2-52, 400), (W/2+52, 400), (W/2, 474)], fill=C)
im.save(os.path.join(H, 'mq25_hook_stencil_dark.png')); print('stencil', im.size)
