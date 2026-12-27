# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Hose-vs-coupling joint: offset (mm) of the hose centreline from the coupling axis at the tip and at the coupling nose, and the angle."""
import sys, itertools, numpy as np
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__))); sys.path.insert(0, __import__('os').environ.get('EDMREAD_DIR', '.'))
import edmtol, edmread
e = edmtol.parse(sys.argv[1])
B = next(n.idx for n in e.nodes if (n.name or '') == 'as_mq25_basket'); H = next(n.idx for n in e.nodes if (n.name or '') == 'as_mq25_hose')
bm = next(m for m in e.groups['RENDER_NODES'] if m.v is not None and m.parents and m.parents[0][0] == B)
pv = np.rint(bm.v[:, 3]).astype(int); Pb = bm.v[pv == 0, :3].astype(float)
d = np.linalg.norm(Pb, axis=1); C = Pb[(d < 0.53) & (Pb[:, 0] > 0.01)]          # coupling verts (basket local, forward of the hub)
c0 = C.mean(0); w, V = np.linalg.eigh(np.cov((C - c0).T)); ax = V[:, -1] * np.sign(V[0, -1])
hm = next(m for m in e.groups['RENDER_NODES'] if m.v is not None and m.parents and m.parents[0][0] == H)
Ph = hm.v[:, :3].astype(float); tip = Ph[Ph[:, 0] > Ph[:, 0].max() - 1e-3].mean(0)
print('coupling axis (basket local)', ax.round(4), 'angle to basket X %.2f deg' % np.degrees(np.arccos(abs(ax[0]))))
worst = 0
for a42, a43, a44 in itertools.product([0.1, 0.5, 0.8, 0.93, 1.0], [-1, 0, 1], [-1, 0, 1]):
    W, _ = edmread.world(e, {42: a42, 43: a43, 44: a44})
    cw = (W[B] @ np.r_[c0, 1])[:3]; aw = W[B][:3, :3] @ ax; aw /= np.linalg.norm(aw)
    tw = (W[H] @ np.r_[tip, 1])[:3]; hd = W[H][:3, :3] @ [1, 0, 0]; hd /= np.linalg.norm(hd)
    def off(p): r = p - cw; return np.linalg.norm(r - (r @ aw) * aw)
    nose = (W[B] @ np.r_[0.50 * ax, 1])[:3]                     # coupling nose centre
    s = (nose - tw) @ hd; hn = tw + s * hd                      # hose centreline at the nose plane (approx)
    o_tip, o_nose = off(tw) * 1000, off(hn) * 1000; ang = np.degrees(np.arccos(min(1, abs(hd @ aw))))
    worst = max(worst, o_nose)
    if a43 == a44 == 0 or (a42 == 1.0): print(f'42={a42:.2f} 43={a43:+d} 44={a44:+d}: tip off axis {o_tip:5.1f} mm, at nose {o_nose:5.1f} mm, angle {ang:4.2f} deg')
print('WORST at nose %.1f mm' % worst)
