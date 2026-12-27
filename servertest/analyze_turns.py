# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Turns of the aircraft in a run: every stretch with more than 5 deg of bank. usage: python3 analyze_turns.py LOG [min_alt_m]
Per turn: time, duration, heading change, peak bank, seconds above 30 / 35 / 40 deg, mean turn rate, speed, height change, peak g from the bank."""
import sys, math
import hgs
from hgs import KT
r = hgs.read(sys.argv[1])
minalt = float(sys.argv[2]) if len(sys.argv) > 2 else 0
for u in sorted(r.W):
    w = [d for d in r.W[u] if d['phase'] in ('airborne-climb', 'pattern', 'approach') and d['alt'] >= minalt]
    if not w: continue
    print(f'\n===== {u} ({(r.DESC.get(u) or {}).get("type", "?")}): turns with bank over 5 deg' + (f' above {minalt:.0f} m' if minalt else ''))
    print('    t start   dur s  hdg change  peak bank  s>30  s>35  s>40  rate deg/s  ias kt   alt m (min..max)  g at peak bank')
    turns, cur = [], []
    for d in w:
        if abs(d['bank']) > 5:
            if cur and d['t'] - cur[-1]['t'] > 2.5: turns.append(cur); cur = []
            cur.append(d)
        elif cur and d['t'] - cur[-1]['t'] > 2.5: turns.append(cur); cur = []
    if cur: turns.append(cur)
    for t in turns:
        if len(t) < 4: continue
        dh = 0.0
        for a, b in zip(t, t[1:]): dh += ((b['hdg'] - a['hdg'] + 180) % 360) - 180
        dur = t[-1]['t'] - t[0]['t']
        pk = max(abs(d['bank']) for d in t)
        print(f"   {t[0]['t']:7.0f}  {dur:6.0f}   {dh:+8.0f}    {pk:6.1f}    {sum(1 for d in t if abs(d['bank']) > 30):4d}  {sum(1 for d in t if abs(d['bank']) > 35):4d}  {sum(1 for d in t if abs(d['bank']) > 40):4d}    {abs(dh) / dur if dur else 0:6.2f}    {sum(d['ias'] for d in t) / len(t) * KT:6.1f}   {min(d['alt'] for d in t):6.0f}..{max(d['alt'] for d in t):<6.0f}   {1 / math.cos(math.radians(min(pk, 89))):.2f}")
    allb = [abs(d['bank']) for d in w]
    print(f'   whole selection: {len(w)} s, peak bank {max(allb):.1f}, seconds above 30: {sum(1 for b in allb if b > 30)}, above 35: {sum(1 for b in allb if b > 35)}, above 40: {sum(1 for b in allb if b > 40)}')
