# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Glow sprite strip for EDM fake omni lights (2026-12-18, owner: "lights not very bright ... maybe we can make some patch lights").
python3 fakelight_texture.py OUT.png  -> 1024x256: 4 columns red | green | white | amber (u 0-.25-.5-.75-1, full height,
so a V flip never changes the colour). Additive: black = nothing, bright core + soft halo."""
import sys, numpy as np
from PIL import Image
W, H = 1024, 256; C = W // 4
COLS = [(1.0, 0.12, 0.08), (0.1, 1.0, 0.35), (1.0, 1.0, 1.0), (1.0, 0.65, 0.1)]
y, x = np.mgrid[0:H, 0:C]; r = np.hypot((x - C / 2 + .5) / (C / 2), (y - H / 2 + .5) / (H / 2))
core = np.clip(1 - r / 0.26, 0, 1) ** 1.2; halo = np.exp(-(r / 0.55) ** 2) * (r < 1)   # 12-18: hotter core, wider halo
img = np.zeros((H, W, 3))
for i, c in enumerate(COLS):
    for k in range(3): img[:, i * C:(i + 1) * C, k] = np.clip(halo * c[k] + core * (0.6 + 0.4 * c[k]), 0, 1)
Image.fromarray((img * 255).astype(np.uint8)).save(sys.argv[1]); print('wrote', sys.argv[1])
