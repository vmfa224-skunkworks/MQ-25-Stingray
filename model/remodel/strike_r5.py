# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""strike_r4.py for a hook that stows in a bay (R5).  python3 strike_r5.py F.edm|F.pkl [HIGHEST_PITCH_SEEN]
1. nose-up angle at which each part meets the ground, hook stowed, bay doors closed   2. open bay doors: height of their lowest edge over the ground
Ground = plane tangent to the main tires at their real place for the strut value. Struts extended = lift-off and first touch, parked = the roll, 1 = the
worst moment of a hard landing. Skin and blades are told apart as connected shells of the airframe mesh: the largest one is the skin."""
import sys, math
sys.dont_write_bytecode = True
import numpy as np, check_contract as C, layout as L
from strike_r4 import strike


def moves(m, n):
    """name of the nearest moving node at or above node n, '' for the airframe"""
    while n is not None:
        nm = m.e.nodes[n].name or ''
        if nm[:3] in ('ar_', 'al_'): return nm
        n = None if m.e.nodes[n].parent == n else m.e.nodes[n].parent
    return ''


def shells(m, args):
    """[(node, points)] of the connected Airframe shells aft of X -2"""
    W, vis = m.world(args); out = []
    for r in m.render:
        if m.mats[r.material].get('NAME') != 'Airframe': continue
        pv = np.rint(r.v[:, 3]).astype(int) if len(r.parents) > 1 else np.zeros(len(r.v), int); w = np.unique(np.c_[r.v[:, :3].round(6), pv]+0., axis=0, return_inverse=True)[1].ravel(); F = w[np.asarray(r.idx).reshape(-1, 3)]; lab = np.arange(w.max()+1)
        while True:
            old = lab.copy(); mn = lab[F].min(1)
            for i in range(3): np.minimum.at(lab, F[:, i], mn)
            lab = lab[lab]
            if (lab == old).all(): break
        sh = lab[w]; used = np.zeros(len(r.v), bool); used[r.idx] = True
        for k in np.unique(sh[used]):
            s = (sh == k) & used; n = r.parents[pv[s][0]][0]
            if not vis[n]: continue
            P = (np.c_[r.v[s, :3], np.ones(s.sum())] @ W[n].T)[:, :3]
            if P[:, 0].min() < -2: out.append((n, P))
    return out


def main():
    m = C.Model(sys.argv[1]); seen = float(sys.argv[2]) if len(sys.argv) > 2 else 9.9; R_ = L.GEAR_MAIN['tire_dia']/2; pk = L.GEAR_PARKED; wheel = m.args[102][0][0].idx
    if not any('hook_doorpivot' in (n.name or '') for n in m.e.nodes): sys.exit('no hook bay doors in this model: use strike_r4.py')
    print('1. strike, hook stowed, doors closed\n%18s %8s %-24s %10s %7s %7s   clearance at %s deg' % ('main struts 4 = 6', 'axle y', 'what', 'strike deg', 'X', 'y EDM', seen))
    V = [('0 extended', 0.), (f'{pk["main"]:.3f} parked', pk['main']), ('1 compressed', 1.)]
    over = lambda P, ax, deg: ((P[:, 1]-ax[1])*math.cos(math.radians(deg))-(ax[0]-P[:, 0])*math.sin(math.radians(deg))+R_)
    for lab, v in V:
        A = {0: 1, 3: 1, 5: 1, 1: pk['nose'], 4: v, 6: v}; W, _ = m.world(A); ax = W[wheel][:3, 3]; S = shells(m, A); skin = max((s for s in S if not m.node_args[s[0]]), key=lambda s: len(s[1]))[1]; cut = lambda P: P[P[:, 0] < -2]; rest = {}
        for n, P in S:
            nm = moves(m, n); a = m.node_args[n]
            k = 'hook arm and shoe' if nm == 'ar_mq25_hook_pivot' else 'hook bay doors, seals' if 'hook_doorpivot' in nm else 'body skin and bay' if P is skin else 'fins, wings' if np.abs(P[:, 2]).max() > .6 else 'belly blades, small parts' if not a else None
            if k: rest.setdefault(k, []).append(cut(P))
        q = m.shells.get('HOOK'); rest['HOOK shell'] = [(np.c_[q.v[:, :3], np.ones(len(q.v))] @ W[q.parents[0][0]].T)[:, :3]]
        for k, P in sorted(((k, np.concatenate(P)) for k, P in rest.items()), key=lambda t: strike(t[1], ax)[0]): a, p = strike(P, ax); print(f'{lab:>18} {ax[1]:8.3f} {k:24} {a:10.2f} {p[0]:7.2f} {p[1]:7.3f} {over(P, ax, seen).min()*1000:12.0f} mm')
    print('2. bay doors and their seals, lowest point, m over the ground at pitch\n%18s %26s ' % ('main struts 4 = 6', 'argument 25')+' '.join(f'{d:>+7d}' for d in (0, 3, 6, 8)))
    for lab, v in V:
        for what, X in (('swinging, 0.03 .. 0.14', [i/100 for i in range(3, 15)]), ('open, 0.15 and up', (.15,))):
            g = {}
            for x in X:
                A = {0: 1, 3: 1, 5: 1, 1: pk['nose'], 4: v, 6: v, 25: x}; W, _ = m.world(A); ax = W[wheel][:3, 3]; P = np.concatenate([P for n, P in shells(m, A) if 'hook_doorpivot' in moves(m, n)])
                for d in (0, 3, 6, 8): g[d] = min(g.get(d, 9), float(over(P, ax, d).min()))
            print(f'{lab:>18} {what:>26} '+' '.join(f'{g[d]:7.3f}' for d in (0, 3, 6, 8)))


if __name__ == '__main__': main()
