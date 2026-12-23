# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel R4: the keys of every moving airframe node of an EDM against anim_keys.json of the same build (edm_check_turbine_keys.py, generalized).
python3 edm_check_keys.py F.edm anim_keys.json          F may be a .pkl of blend_model.py.      exit 0 = every key there and right, 1 = not
Per node: argument, number of keys, times, values (rotation about the node's axis, or offset), steps between neighbors < 179 deg, and the motion itself:
at 201 argument values over -1..1 the posed value against the table (linear between keys, a rotation the shorter way round, as a game would)."""
import sys, math
sys.dont_write_bytecode = True
import numpy as np
from edm_restore_keys import table, compare, value, off, TOL_T, TOL_V
import check_contract as C
from edm_restore_turbine_keys import edmread


def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    e = C.parse(sys.argv[1]); T = table(sys.argv[2]); bad = []; thin = 0; X = np.linspace(-1, 1, 201); by = {}; worst = (0, ''); wm = (0, '')
    for n in e.nodes: by.setdefault(n.name, []).append(n)
    for r in T:
        name, arg, kind, ax, K = r; N = by.get(name, []); why = []
        if len(N) != 1: bad.append(name); print(f'FAIL {name}: {len(N)} nodes with that name'); continue
        try: E, miss, dt, dv = compare(N[0], r)
        except ValueError as ex: bad.append(name); print('FAIL', ex); continue
        if miss or len(E) != len(K): thin += 1; why.append(f'{len(E)} of {len(K)} keys, missing {[round(K[i][0], 3) for i in miss]}')
        if dt > TOL_T or dv > TOL_V: why.append(f'kept keys off: time {dt:.1e}, value {dv:.1e}')
        if kind == 'rot':
            st = max((2*math.degrees(math.acos(min(1, abs(float(np.dot(a, b)))))) for (_, a), (_, b) in zip(E, E[1:])), default=0)
            if st >= 179: why.append(f'a step of {st:.0f} deg has no direction')
        lerp = edmread.qslerp if kind == 'rot' else (lambda a, b, t: np.array(a)+(np.array(b)-np.array(a))*t); m = 0
        for x in X:
            w = value(kind, ax, float(np.interp(x, [k[0] for k in K], [k[1] for k in K]))); g = edmread.interp(E, x, lerp); q = off(kind, g, w); m = max(m, 2*math.degrees(math.asin(min(1, q))) if kind == 'rot' else q*1000)
        wm = max(wm, (m, name))
        if m > .05: why.append(f'motion off by {m:.2f} {"deg" if kind == "rot" else "mm"}')
        worst = max(worst, (dv, name)); bad += [name] if why else []
        if why: print(f'FAIL {name} (argument {arg}): '+'; '.join(why))
    seen = {n for n in by if n and n[:3] in ('ar_', 'al_') and not any(w in n for w in ('hose', 'swing', 'basket'))}; more = sorted(seen-{r[0] for r in T})
    if more: bad += more; print(f'FAIL moving nodes that are not in the table: {more}')
    print(f'KEYS {"FAILED "+str(len(bad)) if bad else "ok"}: {len(T)} moving nodes, {sum(len(r[4]) for r in T)} keys, {thin} nodes thinned; worst kept value {worst[0]:.1e} ({worst[1]}); worst motion {wm[0]:.4f} deg or mm ({wm[1]})'); sys.exit(bool(bad))


if __name__ == '__main__': main()
