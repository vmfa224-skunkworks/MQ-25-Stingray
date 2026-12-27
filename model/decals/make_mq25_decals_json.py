# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Writes decals/mq25.json (MQ-25 0.26 navy_tps markings). Widths from each PNG's aspect so nothing is squashed.
Rules: Tactical Paint Scheme = markings in the other gray (light on the Dark Ghost Gray sides/top, dark below);
insignia (official geometry, outline) on both aft-fuselage sides, upper LEFT wing, lower RIGHT wing (USN placement).
V-tails are canted ~37 deg: side-projected lettering is shortened 1/1.66 in height so it lands upright-proportioned."""
import json, pathlib
from PIL import Image
here = pathlib.Path(__file__).parent; T = 'E:/Blender/work/mq25/decals/navy_tps/'
def asp(n): w, h = Image.open(here / 'navy_tps' / n).size; return w / h
L = 'navy_tps'; d = []
def side(img, cx, cz, h, ymin=0.3, sides=(1, -1), hs=1.0):
    for sg in sides: d.append(dict(livery=L, img=T + img, side=sg, cx=cx, cz=cz, w=round(h * asp(img), 3), h=round(h * hs, 3), ymin=ymin))
def flat(img, proj, cx, cy, h):
    d.append(dict(livery=L, proj=proj, img=T + img, cx=cx, cy=cy, w=round(h * asp(img), 3), h=h, zmin=-1.0))
side('mq25_modex_light.png', 5.0, 0.15, 0.42)
side('mq25_navy_light.png', 1.9, 0.33, 0.36)
side('us_insignia_outline_light.png', -3.6, 0.08, 0.80)
side('mq25_buno_light.png', -5.9, 0.22, 0.07)
side('mq25_exhaust_light.png', -6.75, 0.40, 0.06)
side('mq25_tailcode_light.png', -6.77, 1.30, 0.42, ymin=0.9, hs=1 / 1.66)   # 0.27c fin: mid-chord at 84 % span            # 0.27: up toward the fin tip (art below)
# owner 12-16: "put that girl from the AAR buffet on the tail" = his AAR Buffet nose art (another project of the owner,
# data/art/pinup_gpt_transparent_v2.png), full colour, outboard face of both V-tail fins, lower half (fin mid-chord ~ -6.17
# at 27 % span, chord 1.79); ymin 0.72 keeps it off the fuselage (half-width ~0.69 there).
side('aar_buffet_girl_owner.png', -6.14, 0.80, 1.00, ymin=0.95, hs=1 / 1.66, sides=(1,))   # port: SHE at x -6.75, hose trailing in from the front
# starboard reads +X to the right, so the art is MIRRORED there (owner 12-16 tail views): same spot, hose again from the front
side('aar_buffet_girl_owner_flip.png', -6.14, 0.80, 1.00, ymin=0.95, hs=1 / 1.66, sides=(-1,))
side('mq25_store_light.png', -0.1, -0.84, 0.08, ymin=3.55, sides=(1,))
flat('us_insignia_outline_light.png', 'top', -0.58, 6.5, 1.38)
flat('us_insignia_outline_dark.png', 'bottom', -0.58, -6.5, 1.38)
flat('mq25_intake_light.png', 'top', 4.55, 0.0, 0.09)   # 0.27c: ahead of the submerged ramp (x 4.3 -> lip 2.55)
for cy in (3.0, -3.0): flat('mq25_nostep_light.png', 'top', -1.3, cy, 0.11)
# 0.27c submerged inlet ramp (owner's photo 12-16): shaded trapezoid ahead of the lip, on every livery (it is a shadow)
for liv in ('navy_tps', 'navy_gray', 'navy_test_orange'):
    d.append(dict(livery=liv, proj='top', img=T + 'mq25_intake_ramp.png', cx=3.43, cy=0.0, w=0.95, h=1.75, zmin=-1.0))
for sg in (1, -1):   # orange test livery keeps its NAVY nose title
    d.append(dict(livery='navy_test_orange', img='E:/Blender/work/mq25/decals/navy.png', side=sg, cx=5.2, cz=0.0, w=2.0, h=0.5, ymin=0.3))
(here / 'mq25.json').write_text(json.dumps(d, indent=1)); print(len(d), 'decals ->', here / 'mq25.json')
