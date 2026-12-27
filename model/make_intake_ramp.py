# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Submerged-inlet ramp decal for the MQ-25 (owner 12-16 photo: "Look at the intake and the antenna can we have that?").
Top-projected (image top = forward): a trapezoid narrow at the front (0.30 m) widening aft to the lip (0.90 m), shading
from a soft shadow at the front to near-black at the opening. 1.75 m long. Run: python3 make_intake_ramp.py OUT.png"""
import sys
import numpy as np
from PIL import Image, ImageFilter
L, W0, W1 = 1.75, 0.30, 0.90          # length (m), front width, rear width
S = 400                                # px per metre
H, Wd = int(L * S), int(W1 * S) + 20
yy, xx = np.mgrid[0:H, 0:Wd]
t = yy / (H - 1)                       # 0 = front (top of image), 1 = lip
half = (W0 + (W1 - W0) * t) * S / 2
inside = np.abs(xx - Wd / 2) <= half
shade = 0.35 + 0.6 * t ** 1.6          # shadow depth: soft at the front, near-black at the lip
edge = np.clip((half - np.abs(xx - Wd / 2)) / 6.0, 0, 1)   # soft side edges (~1.5 cm)
a = np.zeros((H, Wd, 4), np.uint8)
g = (np.array([60, 64, 68]) * (1 - shade)[..., None] + np.array([14, 15, 16]) * shade[..., None]).astype(np.uint8)
a[..., :3] = g; a[..., 3] = (inside * edge * 255 * np.clip(0.55 + 0.45 * t, 0, 1)).astype(np.uint8)
Image.fromarray(a).filter(ImageFilter.GaussianBlur(1.2)).save(sys.argv[1]); print('ramp', (Wd, H))
