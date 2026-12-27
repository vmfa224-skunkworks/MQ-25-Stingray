# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Which draw arguments does the game drive, and how, in three states: on the ground rolling, airborne gear up, airborne gear down.
For the remodel session's turbine question (a value that keeps cycling with the gear down). usage: python3 analyze_args.py LOG [UNIT]
Uses the 1 Hz watch line of mqscan v1.2 and its ARGSCAN full reads (0..1023, two reads 5 s apart per state)."""
import sys, re
import hgs
r = hgs.read(sys.argv[1])
u = sys.argv[2] if len(sys.argv) > 2 else 'GROUND N'
w = r.W[u]
ARGS = ['41', '79', '280', '306', '307', '338', '339', '340', '341', '76', '77', '101', '102', '103', '104', '105', '106', '107', '108', '109', '110', '0', '1', '4', '6', '9', '21', '25', '85', '8', '42']
air = lambda d: d['phase'] in ('airborne-climb', 'pattern', 'approach')
states = [('ground rolling (rs or gs >= 3 m/s, not airborne)', lambda d: not air(d) and (d.get('rs') or d['gs']) >= 3 and (d.get('rs') or 0) < 60 and d['phase'] in ('taxi', 'takeoff-roll', 'landing-roll', 'taxi-in')),
          ('airborne, gear up (0 = 0)', lambda d: air(d) and (d.get('0') or 0) < 0.01),
          ('airborne, gear down (0 = 1)', lambda d: air(d) and (d.get('0') or 0) > 0.99)]
print('log', sys.argv[1], '| unit', u, (r.DESC.get(u) or {}).get('type'))
for name, test in states:
    rows = [d for d in w if test(d)]
    print(f'\n== {name}: {len(rows)} one-second lines' + (f', t={rows[0]["t"]:.0f}..{rows[-1]["t"]:.0f}' if rows else ''))
    if not rows: continue
    print('   arg     min      max   distinct  steps up/down  largest drop  reading   first values of the longest stretch')
    # longest contiguous stretch
    best, cur = [], []
    for d in rows:
        if cur and d['t'] - cur[-1]['t'] > 1.5:
            if len(cur) > len(best): best = cur
            cur = []
        cur.append(d)
    if len(cur) > len(best): best = cur
    for a in ARGS:
        v = [d.get(a) for d in best if d.get(a) is not None]
        if not v: continue
        dif = [b - c for c, b in zip(v, v[1:])]
        up = sum(1 for x in dif if x > 1e-4); dn = sum(1 for x in dif if x < -1e-4)
        rng = max(v) - min(v)
        drop = min(dif) if dif else 0
        if rng < 1e-4: kind = 'constant'
        elif up > 4 * max(1, dn) and -drop > 0.5 * rng: kind = 'CYCLES (sawtooth up, wraps)'
        elif dn > 4 * max(1, up) and max(dif) > 0.5 * rng: kind = 'CYCLES (sawtooth down, wraps)'
        elif up + dn > 0.5 * len(dif): kind = 'moves most seconds'
        else: kind = 'moves now and then'
        print(f'   {a:>4} {min(v):8.3f} {max(v):8.3f} {len(set(round(x, 3) for x in v)):7d}   {up:5d}/{dn:<5d}   {drop:9.3f}   {kind:30s} ' + ' '.join(f'{x:.3f}' for x in v[:12]))
print('\n== FULL READS (ARGSCAN lines)')
for l in open(sys.argv[1], errors='replace'):
    i = l.find('HGS ARGSCAN ' + u)
    if i >= 0 and 'scheduled' not in l: print('  ' + l[i + 12:].rstrip())
