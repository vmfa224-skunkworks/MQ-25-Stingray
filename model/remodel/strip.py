# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""python3 strip.py OUT.png A.png B.png ...     pictures side by side, labeled with their file names"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
P = sys.argv[2:]; I = [Image.open(p).convert('RGB') for p in P]; w, h = I[0].size; S = Image.new('RGB', (len(I)*(w+6)-6, h+40), (18, 20, 24)); d = ImageDraw.Draw(S)
for i, (p, m) in enumerate(zip(P, I)): S.paste(m, (i*(w+6), 40)); d.text((i*(w+6)+10, 6), os.path.basename(p)[:-4], font=ImageFont.load_default(size=26), fill=(225, 228, 232))
S.save(sys.argv[1]); print(sys.argv[1], S.size)
