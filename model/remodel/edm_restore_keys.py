# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel R4: put back the animation keys that ED's exporter drops, for EVERY moving node of the airframe (the turbine tool, generalized).
python3 edm_restore_keys.py IN.edm OUT.edm anim_keys.json      (after ../edm_restore_keys38.py = hose and edm_restore_turbine_keys.py, before check_contract.py)
anim_keys.json: written by build_mq25_r.py from the blend (carrier_r.key_table). Why it matters: the core leaves out keys that lie on a straight line; a
wheel with keys at 0 / 90 / 180 / 270 / 360 deg then turns by nothing, and it has dropped keys of real curves too (0.38).
Only the key lists of nodes with fewer keys than the table are rewritten, from the table; every other byte is copied. Refused (exit 1, no output): a node missing
or on another argument, a kept key that is not a key of the table (time, axis, angle or offset), an output that differs anywhere else."""
import sys, os, json, math, struct
sys.dont_write_bytecode = True
import numpy as np
from edm_restore_turbine_keys import ktime, quat, spans, enc, edmtol


def table(path):
    """[(node, argument, kind, unit axis, [(key time, number)])]; the table's axis is the node's own axis in the EDM too"""
    return [(t['node'], t['argument'], t['kind'], np.array(t['axis'], float), [(ktime(v), float(a)) for v, a in t['keys']]) for t in json.load(open(path))['nodes']]


def value(kind, ax, a): return np.array(quat(a, ax)) if kind == 'rot' else ax*a
def off(kind, a, b):
    """distance of two key values: quaternions up to their common sign, or meters"""
    a, b = np.array(a, float), np.array(b, float); d = np.abs(a-b).max(); return float(min(d, np.abs(a+b).max()) if kind == 'rot' else d)


def compare(n, row):
    """(node of the EDM, table row) -> kept keys, missing key numbers, worst time and value difference; raises ValueError on a wrong node"""
    name, arg, kind, ax, K = row; L = {k: getattr(n, k, None) or [] for k in ('posData', 'rotData', 'scaleData')}; mine = L.pop('rotData' if kind == 'rot' else 'posData')
    if len(mine) != 1 or mine[0][0] != arg or any(L.values()): raise ValueError(f'{name} ({n.type}): want one {kind} animation on argument {arg} and nothing else')
    E = mine[0][1]; near = [min(range(len(K)), key=lambda i: abs(K[i][0]-t)) for t, _ in E]
    return E, [i for i in range(len(K)) if i not in near], max(abs(K[i][0]-t) for i, (t, _) in zip(near, E)), max(off(kind, v, value(kind, ax, K[i][1])) for i, (_, v) in zip(near, E))


TOL_T, TOL_V = 1e-6, 2e-5


def main():
    if len(sys.argv) != 4: sys.exit(__doc__)
    src, dst, tab = sys.argv[1:]; d = open(src, 'rb').read(); T = table(tab)
    if os.path.realpath(src) == os.path.realpath(dst): sys.exit('IN and OUT are the same file: the unrepaired file must stay')
    S = spans(d); out = []; last = 0; done = set(); added = 0; wt = wv = 0.0; by = {}
    for s in S: by.setdefault(s[0].name, []).append(s)
    todo = []
    for row in T:
        hit = by.get(row[0], [])
        if len(hit) != 1: sys.exit(f'{len(hit)} nodes named {row[0]}, want 1')
        try: E, miss, dt, dv = compare(hit[0][0], row)
        except ValueError as ex: sys.exit(str(ex))
        wt, wv = max(wt, dt), max(wv, dv)
        if dt > TOL_T or dv > TOL_V: sys.exit(f'{row[0]}: the kept keys are not keys of {tab}: time off by {dt:.1e}, value by {dv:.1e}')
        if miss or len(E) != len(row[4]): todo.append((hit[0], row, len(E)))
    for (n, _, a0, s1), (name, arg, kind, ax, K), had in sorted(todo, key=lambda t: t[0][1]):
        base = a0+240
        if d[base:s1] != enc(n): sys.exit(f'round trip: re-encoding {name} does not give its own bytes')
        new = [(t, tuple(float(x) for x in value(kind, ax, a))) for t, a in K]
        if kind == 'rot': n.rotData = [(arg, new)]
        else: n.posData = [(arg, new)]
        out += [d[last:base], enc(n)]; last = s1; done.add(name); added += len(K)-had; print(f'  {name}: argument {arg}, {had} -> {len(K)} keys')
    out = b''.join(out+[d[last:]]); tmp = dst+'.part'; open(tmp, 'wb').write(out)
    try:
        A, B = edmtol.parse(src), edmtol.parse(tmp); same = sum(repr(vars(x)) == repr(vars(y)) for x, y in zip(A.nodes, B.nodes) if x.name not in done)
        ok = len(A.nodes) == len(B.nodes) and same == len(A.nodes)-len(done) and d[A.end:] == out[B.end:] and A.groups.keys() == B.groups.keys() and all(len(A.groups[g]) == len(B.groups[g]) for g in A.groups)
        nb = {n.name: n for n in B.nodes if n.name in {r[0] for r in T}}; ok = ok and all(compare(nb[r[0]], r)[1:2] == ([],) and len(compare(nb[r[0]], r)[0]) == len(r[4]) for r in T)
        if not ok: sys.exit(f'self-check of the output failed ({same} of {len(A.nodes)-len(done)} other nodes identical)')
        os.replace(tmp, dst)
    finally:
        if os.path.exists(tmp): os.remove(tmp)
    print(f'RESTORED {added} keys in {len(done)} of {len(T)} moving nodes; kept keys against the table: time {wt:.1e}, value {wv:.1e}; other nodes identical {same}/{len(A.nodes)-len(done)}; size {len(d):,} -> {len(out):,} B')


if __name__ == '__main__': main()
