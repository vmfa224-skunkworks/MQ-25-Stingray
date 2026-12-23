# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel R3b (contract A10): the flight turbine's keys in an EDM against turbine_keys.json of the same build.
python3 edm_check_turbine_keys.py F.edm turbine_keys.json          exit 0 = right, 1 = wrong (keys dropped, moved, or turned)
T1 one node with that name, one rotation on that argument   T2 number of keys, which are missing   T3 key times   T4 key angles
T5 step between neighbors < 179 deg and the quaternion sign carries on
T6 the turn itself: rotation of the node in the aircraft (all parents included) relative to argument 0, at 200 argument values over 0..1, against the
   ideal steady turn; the reader interpolates the shorter way round, as a game would. A step of 180 deg has no direction: its error is then arbitrary."""
import sys, math
sys.dont_write_bytecode = True
import numpy as np
from edm_restore_turbine_keys import table, quat, edmread, edmtol
BAD = []
def say(ok, k, t): print(('ok   ' if ok else 'FAIL ')+k+' '+t); BAD.extend([] if ok else [k])
def ang(a, b): return 2*math.degrees(math.atan2(min(np.linalg.norm(a-b), np.linalg.norm(a+b)), max(np.linalg.norm(a-b), np.linalg.norm(a+b))))      # between two rotations, exact near 0


def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    K, arg, name, ax = table(sys.argv[2]); e = edmtol.parse(sys.argv[1]); N = [n for n in e.nodes if n.name == name]; users = [n.name for n in e.nodes for k in ('posData', 'rotData', 'scaleData', 'vis') for a, *_ in getattr(n, k, None) or [] if a == arg]
    one = len(N) == 1 and len(getattr(N[0], 'rotData', None) or []) == 1 and N[0].rotData[0][0] == arg and users == [name]
    say(one, 'T1', f'{len(N)} node(s) {name}; argument {arg} is used by {users or "nothing"}')
    if not one: print('TURBINE KEYS FAILED', BAD); sys.exit(1)
    n = N[0]; E = n.rotData[0][1]; near = [min(range(len(K)), key=lambda i: abs(K[i][0]-t)) for t, _ in E]; miss = [i for i in range(len(K)) if i not in near]
    say(len(E) == len(K) and not miss, 'T2', f'{len(E)} keys, table {len(K)}' + (f'; missing keys {miss} (0 = the first)' if miss else ''))
    wt = max(abs(K[i][0]-t) for i, (t, _) in zip(near, E)); say(wt <= 1e-6, 'T3', f'key times off by at most {wt:.1e}')
    wa = max(ang(np.array(q, float), np.array(quat(K[i][1], ax))) for i, (_, q) in zip(near, E)); say(wa <= .01, 'T4', f'key angles (mod 360) off by at most {wa:.1e} deg')
    Q = [np.array(q, float) for _, q in E]; dots = [float(a@b) for a, b in zip(Q, Q[1:])]; st = [2*math.degrees(math.acos(min(1, abs(x)))) for x in dots]
    say(max(st, default=360) < 179 and min(dots, default=-1) > -1e-6, 'T5', f'largest step between neighbors {max(st, default=360):.1f} deg; quaternion sign flips {sum(x < -1e-6 for x in dots)}')
    path = [n]
    while path[-1].parent is not None and e.nodes[path[-1].parent] is not path[-1]: path.append(e.nodes[path[-1].parent])
    def rot(v):
        M = np.eye(4)
        for p in reversed(path): M = M@edmread.node_local(p, {arg: v})
        return M[:3, :3]
    R0 = rot(0.0); X = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); tot = K[-1][1]-K[0][1]; err = []
    for v in np.linspace(0, 1, 200):
        w = math.radians(tot*v); I = np.eye(3)+math.sin(w)*X+(1-math.cos(w))*X@X; D = (rot(v)@np.linalg.inv(R0))@I.T
        err.append(math.degrees(math.atan2(np.linalg.norm([D[2, 1]-D[1, 2], D[0, 2]-D[2, 0], D[1, 0]-D[0, 1]])/2, (np.trace(D)-1)/2)))
    i = int(np.argmax(err)); say(max(err) <= .05, 'T6', f'{tot:.0f} deg over 0..1 at 200 values: largest error {max(err):.4f} deg (at {i/199:.4f}), {sum(x > .05 for x in err)} values off by more than 0.05')
    print('TURBINE KEYS', f'FAILED {BAD}' if BAD else 'ok'); sys.exit(bool(BAD))


if __name__ == '__main__': main()
