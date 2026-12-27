# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""r1h38 COPY (2026-12-23): same check, plus the 0.38 baked shapes at their worst keys (env BAKED=0 to skip).
Hose against the store's aft cup in an EXPORTED EDM.  blender -b -P check_hose_cup.py -- F.edm [G.edm ...]
Per pose: smallest distance hose surface (sampled every ~5 mm) to any static airframe surface, for hose points from 60 mm behind the lip to the cup floor
(X -1.86 .. -1.55 Blender); negative = hose surface inside the solid. Also the exact triangle overlap count in that band."""
import sys, os
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, '..'), __import__('os').environ.get('EDMREAD_DIR', '.')]
import numpy as np, edmtol, edmread
from mathutils import Vector
from mathutils.bvhtree import BVHTree
X0, X1 = -1.86, float(os.environ.get("X1", "-1.49"))    # -1.555 = shallow cup only; -1.49 = with the deeper well (floor X -1.482)
def tris(e, args, mat, want):
    W, vis = edmread.world(e, args); out = []
    for m in e.groups['RENDER_NODES']:
        if m.v is None or e.root.materials[m.material].get('NAME') != mat: continue
        F = np.asarray(m.idx).reshape(-1, 3); pv = np.rint(m.v[:, 3]).astype(int) if len(m.parents) > 1 else np.zeros(len(m.v), int)
        P = np.empty((len(m.v), 3)); ok = np.zeros(len(m.v), bool)
        for k, par in enumerate(m.parents):
            s = pv == k; i = par[0]
            if vis[i] and want(e, i): P[s] = (np.c_[m.v[s, :3].astype(float), np.ones(s.sum())] @ W[i].T)[:, :3]; ok |= s
        T = F[ok[F].all(1)]
        if len(T): out.append(P[T])
    T = np.concatenate(out); return np.stack([T[..., 0], -T[..., 2], T[..., 1]], -1)
def anc(e, i):
    while i is not None:
        yield e.nodes[i].name or ''; p = e.nodes[i].parent; i = None if p == i else p
def bv(T): return BVHTree.FromPolygons([Vector(p) for p in T.reshape(-1, 3)], [(3*i, 3*i+1, 3*i+2) for i in range(len(T))])
for f in [a for a in sys.argv[sys.argv.index('--')+1:]]:
    e = edmtol.parse(f); A = tris(e, {}, 'Airframe', lambda e, i: not (e.nodes[i].name or '')); c = A.mean(1); A = A[(np.hypot(c[:, 1]-3.5, c[:, 2]+.84) < .5) & (A[..., 0].min(1) < -1.0) & (A[..., 0].max(1) > -2.2)]
    A = A[A[..., 0].min(1) < -1.4845]                                 # leave the well floor out: the hose runs through it by design
    a = bv(A); print(f'\n{f}: {len(A)} store triangles\n{"42":>5}{"43":>5}{"44":>5}{"min gap mm":>12}   at (x, y-3.5, z+0.84){"":8}{"overlapping tris":>17}')
    POS = []
    for h in (1., .85, .5, .2):
        for p, y in ((0, 0), (1, 1), (1, 0), (0, 1), (-1, 0), (0, -1), (-1, -1), (1, -1), (-1, 1)):
            if h < 1 and (p, y) not in ((0, 0), (1, 1), (-1, -1)): continue
            POS.append(('', {42: h, 43: float(p), 44: float(y)}))
    if os.environ.get('BAKED', '1') != '0':   # r1h38: worst keys of the baked tables (largest angle / largest payout) and the worst combination
        for tag, ex in (('slinky .125', {950: .125}), ('slinky .1375', {950: .1375}), ('slinky .1875', {950: .1875}), ('slinky .2625', {950: .2625}), ('droop 1', {951: 1.}), ('whip .2', {952: .2}), ('whip .25', {952: .25}),
                        ('droop1+slinky.125', {951: 1., 950: .125}), ('all max pay', {950: float(os.environ.get('SLMAXPAY', '.2625')), 951: 1., 952: .25})):
            for h in (1., .85):
                for p, y in ((0, 0), (1, 1), (-1, -1)): POS.append((tag, {42: h, 43: float(p), 44: float(y), **ex}))
    for tag, A_ in POS:
            h, p, y = A_[42], int(A_[43]), int(A_[44])
            if tag: print('  baked', tag, end='')
            T = tris(e, A_, 'Drogue', lambda e, i: any('hose' in n for n in anc(e, i))); T = T[(T[..., 0].max(1) > X0) & (T[..., 0].min(1) < X1)]
            best = (9, None); g = np.linspace(0, 1, 61)
            for t in T:                                               # sample: lengthwise 61 steps, 5 across
                for u in g:
                    for w in (0, .25, .5, .75, 1):
                        q = t[0]+(t[1]-t[0])*u*(1-w)+(t[2]-t[0])*u*w
                        if X0 <= q[0] <= X1:
                            l, n, _, d = a.find_nearest(Vector(q)); d = d if (Vector(q)-l).dot(n) >= 0 else -d
                            if d < best[0]: best = (d, q)
            o = 0
            if len(T): o = sum(1 for i, j in a.overlap(bv(T)) if A[i][:, 0].min() < X1)
            q = best[1]; print(f'{h:5.2f}{p:5}{y:5}{best[0]*1000:12.1f}   ' + (f'({q[0]:.3f}, {q[1]-3.5:+.3f}, {q[2]+.84:+.3f})' if q is not None else 'no hose here')+f'{o:18}')
