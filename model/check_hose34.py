# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""(2026-12-19) Usage: python3 check_hose34.py mq25.edm. 0.34 hose check on the exported EDM: for many 42/43/44 combos -> hose tip vs coupling, hose inside-store clearance, gaps."""
import sys, itertools, numpy as np
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__))); sys.path.insert(0, __import__('os').environ.get('EDMREAD_DIR', '.'))
import edmtol, edmread
e = edmtol.parse(sys.argv[1])
def anc(i):
    while i is not None:
        yield i; p = e.nodes[i].parent; i = None if p == i else p
hose_nodes = {n.idx for n in e.nodes if 'hose' in (n.name or '')}
B = next(n.idx for n in e.nodes if (n.name or '') == 'as_mq25_basket')
H = [m for m in e.groups['RENDER_NODES'] if m.v is not None and m.parents and m.parents[0][0] is not None and any(a in hose_nodes for a in anc(m.parents[0][0]))]
print('hose render nodes', len(H), [ (m.name, e.nodes[m.parents[0][0]].name) for m in H])
STORE_LIP = np.array([-1.8, -0.84, -3.5])    # EDM axes: x fwd, y up, z right (Blender (-1.8, 3.5, -0.84))
worst = dict(tipfwd_min=9, tipfwd_max=-9, tip_perp=0, store_out=0, gap=0)
for a42, a43, a44 in itertools.product([0.04, 0.07, 0.1, 0.3, 0.5, 0.7, 0.8, 0.83, 0.86, 0.9, 0.93, 0.95, 0.97, 1.0], [-1, -0.5, 0, 0.5, 1], [-1, 0, 1]):
    args = {42: a42, 43: a43, 44: a44}
    W, vis = edmread.world(e, args)
    bc = (W[B] @ [0, 0, 0, 1])[:3]; ax = W[B][:3, :3] @ [1, 0, 0]; ax /= np.linalg.norm(ax); bs = np.linalg.norm(W[B][:3, 0])
    pts = []
    for m in H:
        p = m.parents[0][0]
        if not vis[p]: continue
        P = (np.c_[m.v[:, :3], np.ones(len(m.v))] @ W[p].T)[:, :3]; pts.append(P)
    segs = pts
    P = np.concatenate(pts)
    rel = P - bc; fwd = rel @ ax; perp = np.linalg.norm(rel - np.outer(fwd, ax), axis=1)
    near = perp < 0.25                                 # hose verts near the basket axis
    tipf = fwd[near].min() if near.any() else 99       # most-aft hose point, metres ahead of the basket point
    worst['tipfwd_min'] = min(worst['tipfwd_min'], tipf / bs); worst['tipfwd_max'] = max(worst['tipfwd_max'], tipf / bs)
    tipp = perp[near][np.argmin(fwd[near])] if near.any() else 0; worst['tip_perp'] = max(worst['tip_perp'], tipp)
    # inside the store: points forward of the lip must be within r 0.27 of the store axis (store axis = +x through the lip)
    s = P - STORE_LIP; inside = s[:, 0] > 0.0; r = np.hypot(s[:, 1], s[:, 2])
    out = (r[inside] - 0.27).max() if inside.any() else -1; worst['store_out'] = max(worst['store_out'], out)
    if a43 == 0 and a44 == 0: print(f'42={a42:.2f}: tip {tipf:+.3f} m ahead of basket pt (size {bs:.2f}), off-axis {tipp:.3f}; deepest in store {s[:,0].max():.2f} m, max r there {r[inside].max() if inside.any() else 0:.3f}')
    # gap: hose points' distance along the store->basket line must cover lip..tip
    d = bc - STORE_LIP; dl = np.linalg.norm(d); u = d / dl
    iv = sorted(((Q - STORE_LIP) @ u).min() for Q in segs), ; iv = sorted([((Q - STORE_LIP) @ u).min(), ((Q - STORE_LIP) @ u).max()] for Q in segs)
    cov = 0.0; g = 0.0
    for lo, hi in iv:
        if lo > cov: g = max(g, min(lo, dl - 0.5) - cov)
        cov = max(cov, hi)
    worst['gap'] = max(worst['gap'], g)
print('WORST', {k: round(float(v), 3) for k, v in worst.items()})
