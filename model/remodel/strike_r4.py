# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Nose-up angle at which each part meets the ground, main tires on it.  python3 strike_r4.py F.edm|F.pkl [HIGHEST_PITCH_SEEN]
The ground is the plane tangent to the main tires (radius from layout.py) at their real place for the strut value; hook stowed. The older hook notes turned the
aircraft about the parked contact line instead: that alone gives about 0.1 deg less, see the last column. The extended struts are what counts
at lift-off and touchdown, parked on the roll, 1.0 in the worst moment of a hard landing."""
import sys, math
sys.dont_write_bytecode = True
import numpy as np, check_contract as C, layout as L
R_ = L.GEAR_MAIN['tire_dia']/2


def strike(P, ax):
    """smallest a > 0 with (P - axle).(sin a, cos a) + R = 0"""
    x, y = ax[0]-P[:, 0], P[:, 1]-ax[1]; r = np.hypot(x, y); q = np.arctan2(x, y)      # y cos a - x sin a = -R  ->  r cos(a + q) = -R
    a = np.degrees(np.arccos(np.clip(-R_/r, -1, 1))-q); a = np.where(r <= R_, 90, a); i = int(a.argmin()); return float(a[i]), P[i]


def main():
    m = C.Model(sys.argv[1]); seen = float(sys.argv[2]) if len(sys.argv) > 2 else 9.9; R_ = L.GEAR_MAIN['tire_dia']/2; pk = L.GEAR_PARKED
    print(f'{"main struts 4 = 6":>18} {"axle y":>8} {"what":30} {"strike deg":>10} {"X":>7} {"y EDM":>7}   clearance at {seen} deg   about the contact line')
    for lab, v in (('0 extended', 0.), (f'{pk["main"]:.3f} parked', pk['main']), ('1 compressed', 1.)):
        A = {0: 1, 3: 1, 5: 1, 1: pk['nose'], 4: v, 6: v}; W, _ = m.world(A); i = m.args[102][0][0].idx; ax = W[i][:3, 3]; V, I = m.verts(A); aft = (V[:, 0] < -2.0)
        hk = np.array([25 in m.node_args[k] for k in I]); sh = m.shells.get('HOOK'); sets = [('hook arm and shoe', V[hk])]
        if sh is not None: sets.append(('HOOK shell', (np.c_[sh.v[:, :3], np.ones(len(sh.v))] @ W[sh.parents[0][0]].T)[:, :3]))
        c = aft & ~hk & (np.abs(V[:, 2]) < .14) & (V[:, 0] < -4.5) & (V[:, 0] > -7.6); sets += [('hook fairing, lip, belly line', V[c]), ('other parts aft of X -2', V[aft & ~hk & ~c])]
        for n, P in sets:
            a, p = strike(P, ax); s = math.radians(seen); h = ((P[:, 1]-ax[1])*math.cos(s)-(ax[0]-P[:, 0])*math.sin(s)+R_).min(); b = np.degrees(np.arctan2(P[:, 1]-ax[1]+R_, ax[0]-P[:, 0])).min()
            print(f'{lab:>18} {ax[1]:8.3f} {n:30} {a:10.2f} {p[0]:7.2f} {p[1]:7.3f} {h*1000:12.0f} mm {b:14.2f}')


if __name__ == '__main__': main()
