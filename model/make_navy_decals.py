# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Low-visibility US Navy markings for the MQ-25 'navy_tps' livery (owner 2026-12-16: "make me a nice navy grey livery
and stuff"). PNG with alpha, projected by livery_bake.py decals. Outline-style star-and-bar (TPS low-vis), stencil text.
Run: python3 make_navy_decals.py OUTDIR"""
import sys, math, pathlib
from PIL import Image, ImageDraw, ImageFont
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
# 0.26c (owner 12-16: "maybe use the STENCIL font?"): Stardos Stencil Bold (Google Fonts, SIL OFL 1.1, decals/fonts/)
import pathlib as _pl
import os as _os
FONT = _os.environ.get('NAVY_FONT') or str(_pl.Path(__file__).parent / 'decals' / 'fonts' / 'StardosStencil-Bold.ttf')   # not in this repository: get it from Google Fonts (SIL OFL 1.1). The packages so far were painted with another stencil font (see NOTICE.md)
DARK, LIGHT = (70, 76, 82, 255), (156, 161, 164, 255)        # on Light Ghost Gray / on Dark Ghost Gray
def star_bar(col, name, R=256, t=14):
    W, H = 4 * R, 2 * R; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, cy = W // 2, H // 2
    bh = R * 0.5; bl = R * 1.0                                   # bars: length R, height R/2, each side of the circle
    for s in (-1, 1):
        x0 = cx + s * R * 0.92; x1 = cx + s * (R + bl)
        d.rectangle([min(x0, x1), cy - bh / 2, max(x0, x1), cy + bh / 2], outline=col, width=t)
    d.ellipse([cx - R + t // 2, cy - R + t // 2, cx + R - t // 2, cy + R - t // 2], fill=(0, 0, 0, 0), outline=col, width=t)
    pts = []
    for k in range(10):
        r = (R - t) * (1 if k % 2 == 0 else 0.382); a = -math.pi / 2 + k * math.pi / 5
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.line(pts + pts[:2], fill=col, width=t, joint='curve')   # joined outline (polygon width leaves gaps at inner corners)
    im.save(out / name); print('decal', name, im.size)
def text(s, col, name, H=256, pad=10):
    f = ImageFont.truetype(FONT, int(H * 0.86)); b = f.getbbox(s)
    im = Image.new('RGBA', (b[2] - b[0] + 2 * pad, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((pad - b[0], (H - (b[3] - b[1])) // 2 - b[1]), s, font=f, fill=col)
    im.save(out / name); print('decal', name, im.size)
# 0.26: Tactical Paint Scheme rule = markings in the OTHER gray: light on the Dark Ghost Gray sides/top, dark below.
# (The star-and-bar now comes from make_insignia.py = official geometry.)
for tone, col in (('light', LIGHT), ('dark', DARK)):
    text('NAVY', col, f'mq25_navy_{tone}.png'); text('501', col, f'mq25_modex_{tone}.png')
    text('WK', tuple(min(255, c + 18) for c in col[:3]) + (255,), f'mq25_tailcode_{tone}.png')   # tail code a touch brighter
    text('NO STEP', col, f'mq25_nostep_{tone}.png', H=128)
    text('DANGER - INTAKE', col, f'mq25_intake_{tone}.png', H=128); text('DANGER - JET EXHAUST', col, f'mq25_exhaust_{tone}.png', H=128)
    text('AERIAL REFUELING STORE', col, f'mq25_store_{tone}.png', H=128); text('BUNO 170224', col, f'mq25_buno_{tone}.png', H=128)
