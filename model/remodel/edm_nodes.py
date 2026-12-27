# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Usage: python3 edm_nodes.py A.edm [B.edm ...] [-v: small Drogue nodes too]   Render nodes as stored in the file: material, vertices, triangles, stored index type (u8/u16/u32), number of
parent (transform) nodes, highest index. One render node = one draw call at least. Exit 1 when an index is out of range."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, __import__('os').environ.get('EDMREAD_DIR', '.'))
import numpy as np, edmtol, edmread
last = []; _r = edmread.read_idx
def read_idx(r): last.append(r.d[r.o]); return _r(r)
edmread.read_idx = read_idx; _rr = edmtol.orig
def rr(r, t):
    last.clear(); m = _rr(r, t); m.itype = last[-1] if last else None; return m
edmtol.orig = rr
bad = 0
for p in [a for a in sys.argv[1:] if a != '-v']:
    e = edmtol.parse(p); print(p, os.path.getsize(p), 'B')
    for i, m in enumerate(e.groups['RENDER_NODES']):
        if m.v is None: continue
        mx = int(m.idx.max()) if len(m.idx) else -1; ok = mx < len(m.v) and len(np.unique(m.idx)) == len(m.v); bad += mx >= len(m.v)
        k = e.root.materials[m.material].get('NAME'); 
        if k == 'Drogue' and '-v' not in sys.argv and len(m.v) < 5000: continue
        print(f'  node {i:3} {k:11} verts {len(m.v):7} tris {len(m.idx)//3:7} index {["u8","u16","u32"][m.itype]} max {mx:7} parents {len(m.parents):3} {"" if ok else "UNUSED OR OUT-OF-RANGE VERTICES"}')
sys.exit(bad > 0)
