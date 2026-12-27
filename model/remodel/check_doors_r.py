# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Closed gear doors and left/right symmetry in an EXPORTED EDM.  python3 check_doors_r.py F.edm [G.edm ...]
Doors at arguments 0 = 3 = 5 = 0: every door vertex within 12 mm of a body vertex and facing the same way (within 20 deg: leaves rim walls out) is compared with the
nearest such body vertex: angle between the STORED normals, and offset of the door vertex from the body vertex's tangent plane.
Symmetry: static Airframe vertices of the fins (X < -5, |y| > 1) and wings (|y| > 2.2) against the mirrored other side (position, normal)."""
import sys, os
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), __import__('os').environ.get('EDMREAD_DIR', '.')]
import numpy as np, edmtol, edmread
B = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
for f in sys.argv[1:]:
    e = edmtol.parse(f); W, _ = edmread.world(e, {0: 0., 3: 0., 5: 0.}); print('\n'+f)
    m = next(m for m in e.groups['RENDER_NODES'] if m.v is not None and e.root.materials[m.material].get('NAME') == 'Airframe'); pv = np.rint(m.v[:, 3]).astype(int); G = {}
    F = m.idx.reshape(-1, 3); w = np.unique(m.v[:, :4]+0., axis=0, return_inverse=True)[1].ravel(); lab = np.arange(w.max()+1)      # connected shells
    while True:
        old = lab.copy(); mn = lab[w[F]].min(1)
        for i in range(3): np.minimum.at(lab, w[F[:, i]], mn)
        lab = lab[lab]
        if (lab == old).all(): break
    sh = lab[w]
    for k, par in enumerate(m.parents):
        v = m.v[pv == k].astype(float); M = W[par[0]]; P = (np.c_[v[:, :3], np.ones(len(v))] @ M.T)[:, :3] @ B.T; N = v[:, 4:7] @ np.linalg.inv(M[:3, :3]) @ B.T
        G[e.nodes[par[0]].name or 'static'] = P, N/np.linalg.norm(N, axis=1)[:, None]
    SP, SN = G['static']; st = sh[np.isin(pv, [k for k, q in enumerate(m.parents) if not e.nodes[q[0]].name])]
    BP, BN = (a[st == np.bincount(st).argmax()] for a in (SP, SN))      # the body skin alone (largest shell): seals and wells must not count as neighbors
    print(f'{"door":8}{"pairs":>7}{"gap mm":>16}{"normal deg median / p95 / max":>34}{"off plane mm p95 / max":>26}')
    for n in sorted(k for k in G if 'geardoor' in k or 'hook_doorpivot' in k):      # R5: the hook bay's doors, closed at argument 25 = 0
        nm_ = 'hk'+n.split('_')[-1] if 'hook' in n else n[-2:]
        P, N = G[n]; s = (np.abs(BP-P.mean(0)) < np.ptp(P, 0)/2+.1).all(1); bp, bn = BP[s], BN[s]; D = np.linalg.norm(P[:, None]-bp[None], axis=2); C = N @ bn.T
        D[C < np.cos(np.radians(20))] = 9; j = D.argmin(1); d = D[np.arange(len(P)), j]; ok = d < .012
        if not ok.any(): print(f'{nm_:8} no pairs'); continue
        a = np.degrees(np.arccos(np.clip(C[np.arange(len(P)), j][ok], -1, 1))); o = np.abs(((P-bp[j])*bn[j]).sum(1))[ok]*1000
        print(f'{nm_:8}{ok.sum():7}{d[ok].min()*1000:9.2f}..{d[ok].max()*1000:5.2f}{np.median(a):18.3f} / {np.percentile(a, 95):.3f} / {a.max():.3f}{np.percentile(o, 95):18.3f} / {o.max():.3f}')
    for nm, q in (('fins', (SP[:, 0] < -5) & (np.abs(SP[:, 1]) > 1)), ('wings', (np.abs(SP[:, 1]) > 2.2) & (SP[:, 0] > -3))):
        # store and pylon hang on the left only: leave their span out
        q &= ~(np.abs(np.abs(SP[:, 1])-3.5) < .5) if nm == 'wings' else True
        L, R = q & (SP[:, 1] > 0), q & (SP[:, 1] < 0); lp, ln, rp, rn = SP[L], SN[L], SP[R]*[1, -1, 1], SN[R]*[1, -1, 1]; dmax = amax = 0.
        for i in range(0, len(lp), 500):
            D = np.linalg.norm(lp[i:i+500, None]-rp[None], axis=2); same = D <= D.min(1)[:, None]+2e-5; C = np.where(same, ln[i:i+500] @ rn.T, -1).max(1); dmax = max(dmax, D.min(1).max()); amax = max(amax, np.degrees(np.arccos(np.clip(C, -1, 1))).max())
        print(f'{nm}: {L.sum()} / {R.sum()} vertices left / right, mirror mismatch max {dmax*1000:.3f} mm, normal {amax:.3f} deg')
