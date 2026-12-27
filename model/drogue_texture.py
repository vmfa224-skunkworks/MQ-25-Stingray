# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""mq25_drogue.png (2026-12-16, 0.21; 0.34 repaint 2026-12-19): texture for the MQ-25 hose + basket (material 'Drogue',
add_drogue.py layout). Navy refs (T1 2021-09-13 F-35C plug, S-3B ARS): hose black with light bands, MA-4 style coupling
(silver swivel, dark body, polished throat), light fabric canopy with dark struts and a dark rim.
0.34 (owner 12-19 "look at the basket details texture"): coupling with collar, latch rollers and wear (kept in 0.35); 0.34 canopy/struts replaced by the old open
basket colours in 0.35 (canopy-outside block u .52-.73 is unused since 0.35). Run: python3 drogue_texture.py OUT.png"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
S = 2048
rng = np.random.default_rng(34)
img = np.zeros((S, S, 3), np.float32) + np.array([90, 92, 95], np.float32)
def box(u0, v0, u1, v1):
    """Blender UV box (v up) -> numpy slices (rows from the top)."""
    return slice(int(round((1 - v1) * S)), int(round((1 - v0) * S))), slice(int(round(u0 * S)), int(round(u1 * S)))
def fill(u0, v0, u1, v1, c): img[box(u0, v0, u1, v1)] = c
def noise(shape, scale, amp):
    h, w = shape; sm = rng.normal(0, 1, (max(2, h // scale + 2), max(2, w // scale + 2))).astype(np.float32)
    n = np.array(Image.fromarray(sm).resize((w, h), Image.BICUBIC)); return n * amp
def region(u0, v0, u1, v1):
    r = box(u0, v0, u1, v1); h, w = img[r].shape[:2]
    U, Vv = np.meshgrid(np.linspace(u0, u1, w), np.linspace(v1, v0, h)); return r, U, Vv
# ---- hose: u .00-.25, v 0 (inside the store) .. 1 (tip in the coupling). Black, a light band every ~1.5 m, worn sheen
r, U, Vv = region(0.0, 0, 0.25, 1)
h = np.full(U.shape, 26.0) + noise(U.shape, 6, 3) + noise(U.shape, 60, 4)
h += 10 * np.exp(-((U - 0.125) / 0.05) ** 2)                       # sheen along the top of the hose
img[r] = h[..., None]
for b in range(1, 10):
    v = b / 10; fill(0.0, v - 0.005, 0.25, v + 0.005, (208, 206, 196))
fill(0.0, 0.965, 0.25, 1.0, (150, 152, 156))                       # end fitting into the swivel
# ---- coupling: u .27-.48, v along the profile (add_drogue CV): 0-.17 swivel nose (silver), .17-.62 body (dark gray),
# .62-.78 flange (dark, worn edge), .78-.86 throat lip (polished), .86-1 throat inside (dark)
r, U, Vv = region(0.25, 0, 0.50, 1)
c = np.where(Vv < 0.17, 168.0, np.where(Vv < 0.62, 66.0, np.where(Vv < 0.78, 54.0, np.where(Vv < 0.86, 185.0, 30.0))))
c = c + noise(U.shape, 8, 4) + noise(U.shape, 80, 5)
c = np.where((Vv > 0.40) & (Vv < 0.43), c + 28, c)                 # body seam / band clamp
c = np.where((Vv > 0.66) & (Vv < 0.70), c + 34, c)                 # worn flange edge
img[r] = np.stack([c, c * 1.01, c * 1.04], -1)
for k in range(3):                                                  # latch rollers (3 around the body): light dots
    u = 0.27 + 0.21 * (k / 3 + 0.08); fill(u - 0.006, 0.47, u + 0.006, 0.56, (150, 152, 156))
for k in range(8):                                                  # bolt heads on the flange
    u = 0.27 + 0.21 * (k + 0.5) / 8; fill(u - 0.002, 0.64, u + 0.002, 0.66, (130, 132, 136))
# ---- canopy outside: u .52-.73 = one panel across (seams at both edges), v .30 (hub end) - .90 (rim end); rim .90-1;
# throat cap at (.62, .02) dark (v 0-.28)
fill(0.50, 0, 0.75, 0.30, (28, 28, 30))
r, U, Vv = region(0.52, 0.30, 0.73, 0.90)
pu = (U - 0.52) / 0.21; pv = (Vv - 0.30) / 0.60
fab = 212 - 26 * (1 - np.sin(np.pi * pu)) ** 3                       # billow: panel centre lit, seams in shadow
fab += noise(U.shape, 3, 3.0) + noise(U.shape, 120, 4)
fab -= 40 * pv ** 2.2 * (0.75 + 0.25 * noise(U.shape, 140, 1.0))   # soot / fuel stain toward the rim
seam = np.exp(-((np.minimum(pu, 1 - pu)) / 0.04) ** 2); fab = fab * (1 - 0.5 * seam)
stitch = (np.abs(pu - 0.5) < 0.004) & ((np.floor(pv * 160) % 2) == 0); fab = np.where(stitch, fab - 30, fab)
img[r] = np.stack([fab, fab * 0.995, fab * 0.965], -1)
r, U, Vv = region(0.52, 0.90, 0.73, 1.0)
rim = 36 + noise(U.shape, 6, 4); rim = np.where((Vv > 0.955) & (Vv < 0.965), rim + 40, rim)   # dark rim, one light stripe
img[r] = rim[..., None]
# ---- 0.35 (owner 12-19 "i like the old drogue better"): the 0.23-0.33 open basket is back. u .77-.98: v 0-.5 canvas ring
# (tan, a darker seam per spoke = 32 panels, light weave + stain toward the trailing edge), v .5-1 spokes (light metal).
r, U, Vv = region(0.77, 0.0, 0.98, 0.5)
pu = (U - 0.77) / 0.21 * 32 % 1.0; pv = Vv / 0.5
cv = 158 + noise(U.shape, 3, 3) + noise(U.shape, 120, 4) - 14 * pv ** 2
cv = np.where(np.minimum(pu, 1 - pu) < 0.06, cv * 0.62, cv)
img[r] = np.stack([cv, cv * 0.86, cv * 0.62], -1)
r, U, Vv = region(0.77, 0.5, 0.98, 1.0)
st = 168 + noise(U.shape, 4, 3) + noise(U.shape, 60, 4)
img[r] = np.stack([st, st, st * 0.95], -1)
fill(0.75, 0, 0.77, 1, (60, 60, 62))
img = np.clip(img, 0, 255).astype(np.uint8); im = Image.fromarray(img); d = ImageDraw.Draw(im)
X = lambda u: int(round(u * S)); Y = lambda v: int(round((1 - v) * S))
def rect(u0, v0, u1, v1, c): d.rectangle([X(u0), Y(v1), X(u1) - 1, Y(v0) - 1], fill=c)
# --- 0.23 store signal lamps, u .752-.768 (add_drogue.py): amber ON v .05-.10, amber OFF .15-.20, green ON .25-.30, green OFF .35-.40
for v0, c in ((0.05, (255, 176, 40)), (0.15, (92, 62, 24)), (0.25, (70, 255, 110)), (0.35, (22, 70, 36))):
    rect(0.752, v0, 0.768, v0 + 0.05, c)
# --- 0.27 nav / strobe / formation lenses (add_lights.py), u .752-.768: red ON .45 / OFF .52, white ON .59 / OFF .66,
# slime ON .73 (saturated green) / OFF .80, green-nav ON .87 / OFF .94
for v0, c in ((0.45, (255, 40, 40)), (0.52, (80, 18, 18)), (0.59, (255, 255, 250)), (0.66, (120, 122, 124)),
              (0.73, (40, 255, 60)), (0.80, (72, 84, 76)), (0.87, (40, 255, 90)), (0.94, (16, 70, 34))):
    rect(0.752, v0, 0.768, v0 + 0.05, c)
im = im.filter(ImageFilter.GaussianBlur(0.7))
im.save(sys.argv[1]); print('DROGUE TEXTURE', sys.argv[1], im.size)
