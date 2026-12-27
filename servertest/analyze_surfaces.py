# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Control-surface draw arguments per flight phase, from the 1 Hz line of mqscan v1.3 (11 12 ailerons, 13 14, 15 16 elevators,
17 18 rudders; 9 flaps and 21 speed brake for reference). usage: python3 analyze_surfaces.py LOG [UNIT]"""
import sys
import hgs
r = hgs.read(sys.argv[1])
ARGS = ['11', '12', '13', '14', '15', '16', '17', '18', '9', '21']
def phase(d, td, lo):
    p = d['phase']
    if p in ('parked-cold', 'started'): return '01 parked'
    if p == 'taxi': return '02 taxi'
    if p == 'takeoff-roll': return '03 take-off roll / cat stroke'
    if p == 'airborne-climb': return '04 first 10 s after lift-off' if lo and d['t'] - lo < 10 else '05 climb'
    if p == 'pattern': return '07 level turns (bank over 10)' if abs(d['bank']) > 10 else '06 pattern, wings level'
    if p == 'approach':
        if td and 0 <= td - d['t'] <= 4: return '10 flare (last 4 s)'
        if td and 4 < td - d['t'] <= 60 and (d.get('0') or 0) > 0.99 and abs(d['bank']) < 5: return '09 final / groove (60 to 4 s out)'
        return '08 descent, break, downwind (bank over 10)' if abs(d['bank']) > 10 else '08 descent, downwind, wings level'
    if p == 'landing-roll': return '11 roll-out / arrest'
    if p == 'taxi-in': return '12 taxi in'
    return '13 shut'
for u in ([sys.argv[2]] if len(sys.argv) > 2 else sorted(r.W)):
    w = r.W[u]
    ev = r.EV.get(u, [])
    td = next((e['t'] for e in ev if e['name'] in ('RUNWAY_TOUCH', 'LAND')), None)
    lo = next((d['t'] for d in w if d['phase'] == 'airborne-climb'), None)
    print(f'\n===== {u} ({(r.DESC.get(u) or {}).get("type", "?")}): control-surface arguments per phase, min .. max (1 Hz lines)')
    if w[0].get('11') is None: print('   this log has no 11..18 in the watch line (logger before v1.3)'); continue
    groups = {}
    for d in w: groups.setdefault(phase(d, td, lo), []).append(d)
    print('   phase                                     n   ' + '  '.join(f'{a:>15s}' for a in ARGS))
    for k in sorted(groups):
        g = groups[k]
        cells = []
        for a in ARGS:
            v = [d.get(a) for d in g if d.get(a) is not None]
            cells.append(f'{min(v):+6.3f}..{max(v):+6.3f}' if v else '       -       ')
        print(f'   {k[3:]:38s} {len(g):5d}   ' + '  '.join(cells))
