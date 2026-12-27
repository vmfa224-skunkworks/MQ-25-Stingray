# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Usage: python3 check_facing_r.py mq25.edm        Inside-out test of every airframe render node (replaces ../check_facing35.py's one-axis test).
Per node and material: vertices welded by exact position, split into connected shells. A shell is right when every edge is run once each way
(closed, winding consistent) and its signed volume is > 0: then 100 % of its triangles face outward. Also: stored normals against winding.
Winding rule = check_facing35.py: (p1-p0)x(p2-p0) points out. Hose-rig nodes (material Drogue) are skipped. Exit 1 on a bad shell."""
import sys, os, collections, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, __import__('os').environ.get('EDMREAD_DIR', '.'))
import edmtol, edmread
e = edmtol.parse(sys.argv[1]); W, vis = edmread.world(e, {0: 1., 3: 1., 5: 1.}); bad = 0; tot = out = 0
def mname(m): return e.root.materials[m.material].get('NAME') or '?'
print(f'{"node":34}{"tris":>7}{"shells":>7}{"outward":>9}{"open/mixed edges":>18}{"normals agree":>15}  bad shells')
for m in e.groups['RENDER_NODES']:
    if m.v is None or not m.parents: continue
    mat = mname(m)
    if mat == 'Drogue': continue
    pv = np.rint(m.v[:, 3]).astype(int) if len(m.parents) > 1 else np.zeros(len(m.v), int)
    TA = np.asarray(m.idx[:len(m.idx)//3*3]).reshape(-1, 3)
    for k, par in enumerate(m.parents):
        T = TA[(pv[TA] == k).all(1)]
        if not len(T): continue
        p = par[0]; M = W[p] if p is not None else np.eye(4); nm = (e.nodes[p].name if p is not None else '') or ''
        P = (np.c_[m.v[:, :3].astype(float), np.ones(len(m.v))] @ M.T)[:, :3]
        _, w = np.unique(m.v[:, :3]+0.0, axis=0, return_inverse=True); w = w.ravel(); F = w[T]
        n = np.cross(P[T[:, 1]]-P[T[:, 0]], P[T[:, 2]]-P[T[:, 0]]); par_ = {}
        def find(a):
            while par_.setdefault(a, a) != a: par_[a] = par_[par_[a]]; a = par_[a]
            return a
        E = collections.Counter()
        for a, b, c in F.tolist():
            for x, y in ((a, b), (b, c), (c, a)): E[(x, y)] += 1; par_[find(x)] = find(y)
        root = np.array([find(a) for a in F[:, 0].tolist()]); vol = np.einsum('ij,ij->i', P[T[:, 0]]-P[T[0, 0]], n)/6
        open_ = collections.Counter(find(x) for (x, y), c in E.items() if x != y and c != E.get((y, x), 0))
        nv = m.v[:, 4:7][T].mean(1) @ M[:3, :3].T; agree = np.mean(np.einsum('ij,ij->i', nv, n) > 0); good = 0; B = []
        for r in np.unique(root):
            s = root == r; V = vol[s].sum()
            if V > 0: good += s.sum()
            if V <= 0 or open_[r]: B.append(f'{s.sum()} tris vol {V:.2e} edges {open_[r]} at {np.round(P[T[s]].mean((0, 1)), 2).tolist()}')
        tot += len(T); out += good; bad += len(B)
        print(f'{(nm or "(root)")[:20]+" "+mat[:12]:34}{len(T):7}{len(np.unique(root)):7}{good/len(T):9.3f}{sum(open_.values()):18}{agree:15.3f}  {"; ".join(B[:6])}')
print(f'airframe total {tot} triangles, outward {out/max(tot, 1):.4f}, bad shells {bad}'); sys.exit(bad > 0)
