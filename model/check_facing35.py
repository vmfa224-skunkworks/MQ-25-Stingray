# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""(2026-12-19) Usage: python3 check_facing35.py mq25.edm. Winding check on an exported EDM: share of triangles whose (p1-p0)x(p2-p0) points away from a reference axis/centre.
Airframe: away from the fuselage centroid line. Basket parts: away from the basket axis (radial), caps vs axis direction."""
import sys, numpy as np
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__))); sys.path.insert(0, __import__('os').environ.get('EDMREAD_DIR', '.'))
import edmtol, edmread
e = edmtol.parse(sys.argv[1]); W, vis = edmread.world(e, {42: 1.0})
B = next(n.idx for n in e.nodes if (n.name or '') == 'as_mq25_basket')
bc = (W[B] @ [0, 0, 0, 1])[:3]
for m in e.groups['RENDER_NODES']:
    if m.v is None or not m.parents: continue
    p = m.parents[0][0]
    if p is None or p >= len(e.nodes): continue
    nm = e.nodes[p].name or ''
    if len(m.parents) > 1 and m.parents[0][1] == 0:   # per-vertex parents: take verts on the first parent only
        pv = np.rint(m.v[:, 3]).astype(int); keep = pv == 0
    else: keep = np.ones(len(m.v), bool)
    P = (np.c_[m.v[:, :3], np.ones(len(m.v))] @ W[p].T)[:, :3]
    T = m.idx[: len(m.idx) // 3 * 3].reshape(-1, 3); T = T[keep[T].all(1)]
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; n = np.cross(b - a, c - a); ctr = (a + b + c) / 3
    if nm == 'as_mq25_basket':
        rel = ctr - bc; rad = rel.copy(); rad[:, 0] = 0
        x = rel[:, 0]
        for lo, hi, tag in ((0.02, 0.48, 'coupling body'), (-0.56, -0.03, 'spokes zone'), (-0.70, -0.50, 'ring zone')):
            s = (x > lo) & (x < hi) & (np.linalg.norm(rad, axis=1) > 0.03)
            if s.any(): print(f'{tag:14s} tris {s.sum():5d} outward {np.mean((n[s] * rad[s]).sum(1) > 0):.2f}')
        cap = np.linalg.norm(rad, axis=1) < 0.03
        for lo, hi, tag in ((0.45, 0.55, 'nose cap'), (0.10, 0.2, 'throat cap')):
            s = cap & (x > lo) & (x < hi)
            if s.any(): print(f'{tag:14s} tris {s.sum():5d} normal x sign mean {np.sign(n[s][:, 0]).mean():+.2f} (+ = faces forward)')
    elif nm == '' and len(T) > 2000:
        cy = P[:, 1].mean(); cz = P[:, 2].mean(); rel = ctr.copy(); rel[:, 0] = 0; rel[:, 1] -= cy; rel[:, 2] -= cz
        print(f'airframe ref  tris {len(T):5d} outward {np.mean((n * rel).sum(1) > 0):.2f}')
