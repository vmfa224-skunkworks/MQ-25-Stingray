# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Run 9 (carrier control run) detail tables for the remodel session. usage: python3 analyze_run9_detail.py LOG
Deck geometry used for 'ramp' and 'wire' stations is NOT measured here: MOOSE Airboss _InitNimitz (stern at rx -164 m, deck 20.15 m
above the waterline, wires 55 / 67 / 79 / 92 m forward of the stern along the ship's axis, landing area -9.14 deg)."""
import sys, math
import hgs
from hgs import KT
r = hgs.read(sys.argv[1])
STERN, WIRES = -164.0, (55, 67, 79, 92)
# file numbers of the two controls (flight/analyze_run7.py)
P = {'GROUND N': dict(S=65.03, cya=.117, cym=1.2, cyf=1.0, vl=53.0), 'GROUND S': dict(S=55.55, cya=.117, cym=1.4, cyf=1.6, vl=52.8)}
g0 = 9.80665


def interp(rows, key, x, xkey='rx'):
    for a, b in zip(rows, rows[1:]):
        if (a[xkey] - x) * (b[xkey] - x) <= 0 and a[xkey] != b[xkey]:
            f = (x - a[xkey]) / (b[xkey] - a[xkey])
            return a[key] + f * (b[key] - a[key])
    return None


for u in ('GROUND N', 'GROUND S'):
    w, fast = r.W[u], r.F[u]
    typ = r.DESC[u]['type']
    onship = [d for d in w if d['rs'] < 0.05 and abs(d['rh']) > 5 and d['t'] < 400 + (300 if u == 'GROUND S' else 0)]
    deckref = sum(d['rh'] for d in onship) / len(onship)
    print(f'\n################ {u} = {typ}; deck reference (own rh standing on deck, engine start to taxi) {deckref:.2f} m')
    # ---- 1. launch sequence, 1 Hz
    air0 = next(d for d in fast if d.get('air') == 1)
    bar0 = next(d for d in w if (d.get('85') or 0) > 0.01)
    f8 = next(d for d in w if d['8'] < 0.999 and d['t'] > 10 and d['rs'] < 30 and abs(d['rh'] - deckref) < 1)
    print(f'1. LAUNCH SEQUENCE (1 Hz lines; t s, speed over the deck rs m/s, deck position rx/rz m, arguments)')
    print('    t      rs     rx     rz   fold8  flap9  bar85  nose1  main4  steer2  pitch')
    t0 = min(f8['t'], bar0['t']) - 2
    for d in w:
        if t0 <= d['t'] <= air0['t'] + 6:
            chg = d['t'] <= f8['t'] + 14 or abs(d['t'] - bar0['t']) < 4 or d['t'] >= air0['t'] - 8 or int(d['t']) % 5 == 0
            if chg: print(f"  {d['t']:6.0f} {d['rs']:6.2f} {d['rx']:6.1f} {d['rz']:6.1f}  {d['8']:.3f}  {d['9']:.3f}  {d['85']:.3f}  {d['1']:.3f}  {d['4']:.3f}  {d['2']:+.3f}  {d['pitch']:+.2f}")
    print('   stroke, 5 Hz lines:')
    print('    t       rs    ias     rx     rz     rh   pitch  bar85  nose1 air')
    for d in fast:
        if air0['t'] - 4.6 <= d['t'] <= air0['t'] + 3:
            print(f"  {d['t']:7.2f} {d['rs']:6.2f} {d['ias']:6.2f} {d['rx']:6.1f} {d['rz']:6.1f} {d['rh']:6.2f} {d['pitch']:+6.2f}  {d['85']:.3f}  {d['1']:.3f}  {int(d['air'])}")
    # ---- 2. approach
    hk = next(d for d in w if (d.get('25') or 0) > 0.01)
    gr = next(d for d in w if d['t'] > hk['t'] and d['0'] > 0.01)
    print(f"2. RECOVERY: hook starts down t={hk['t']:.0f} at ias {hk['ias']:.1f} m/s ({hk['ias']*KT:.0f} kt), alt {hk['alt']:.0f} m, {hk['dist']:.0f} m from the ship (rx {hk['rx']:.0f}); "
          f"gear starts down t={gr['t']:.0f} at ias {gr['ias']:.1f} ({gr['ias']*KT:.0f} kt), alt {gr['alt']:.0f} m, rx {gr['rx']:.0f} rz {gr['rz']:.0f}, bank {gr['bank']:.0f}")
    print('   pattern from the hook to the wires, every 15 s (1 Hz lines):')
    print('    t      ias   kt    alt     rx      rz    hdg-ship  bank   vy   aoa  pitch gear flap brk21 hook')
    shdg = r.S[0]['hdg']
    last_t = w[-1]['t'] if u == 'GROUND S' else next(e['t'] for e in r.EV[u] if e['name'] == 'RUNWAY_TOUCH')
    for d in w:
        if hk['t'] - 15 <= d['t'] <= last_t and (int(d['t'] - hk['t']) % 15 == 0):
            print(f"  {d['t']:6.0f} {d['ias']:6.1f} {d['ias']*KT:4.0f} {d['alt']:6.0f} {d['rx']:7.0f} {d['rz']:7.0f}   {((d['hdg']-shdg+180)%360)-180:+5.0f}   {d['bank']:+5.0f} {d['vy']:+5.1f} {d['aoa']:5.1f} {d['pitch']:+5.1f}  {d['0']:.1f}  {d['9']:.1f}  {d['21']:.1f}  {d['25']:.1f}")
    # ---- 3. groove
    air = [d for d in fast if d.get('air') == 1 and d['t'] > last_t - 40 and d['t'] <= last_t + 0.3]
    for lab, a, b in (('30 to 20 s out', 30, 20), ('20 to 10 s out', 20, 10), ('10 to 3 s out', 10, 3)):
        s = [d for d in air if last_t - a <= d['t'] <= last_t - b]
        if not s: continue
        m = lambda k: sum(d[k] for d in s) / len(s)
        ww = min(w, key=lambda d: abs(d['t'] - (last_t - (a + b) / 2)))
        mass = ww['mass']
        p = P[u]
        hr = math.sqrt(max(0, m('rs') ** 2 - m('vy') ** 2))
        cl = 2 * mass * g0 * math.cos(math.atan2(-m('vy'), m('gs'))) / (1.225 * m('ias') ** 2 * p['S'])
        vs = math.sqrt(2 * mass * g0 / (1.225 * p['S'] * (p['cym'] + p['cyf'])))
        print(f"3. GROOVE {lab}: ias {m('ias'):.2f} m/s ({m('ias')*KT:.1f} kt), aoa {m('aoa'):.2f}, pitch {m('pitch'):.2f}, vy {m('vy'):.2f}, closure {hr:.2f} m/s, path to the deck {math.degrees(math.atan2(-m('vy'), hr)):.2f} deg, "
              f"path through the air {math.degrees(math.atan2(-m('vy'), m('gs'))):.2f} deg, mass {mass:.0f} kg, CL (weight) {cl:.3f}, file line Cya*aoa+cy_flap {p['cya']*m('aoa')+p['cyf']:.3f}, "
              f"ias / full-flap stall ({vs:.1f} m/s, Cymax+cy_flap) {m('ias')/vs:.3f}, ias / V_land {m('ias')/p['vl']:.3f}")
    # ---- 4. stations
    print('4. STATIONS (5 Hz lines, straight-line interpolation in rx). height = own rh minus the deck reference = how far the wheels are above the deck')
    print('    station              rx      t       height  pitch    aoa     vy    ias    rz')
    for nm, x in [('300 m astern of ramp', STERN - 300), ('100 m astern of ramp', STERN - 100), ('ramp (stern)', STERN)] + [(f'wire {i+1}', STERN + wd) for i, wd in enumerate(WIRES)]:
        v = {k: interp(air, k, x) for k in ('t', 'rh', 'pitch', 'aoa', 'vy', 'ias', 'rz')}
        if v['t'] is None: print(f'    {nm:20s} {x:6.1f}   not reached in the air'); continue
        print(f"    {nm:20s} {x:6.1f} {v['t']:8.2f}  {v['rh']-deckref:+6.2f}  {v['pitch']:+5.2f}  {v['aoa']:5.2f}  {v['vy']:+5.2f}  {v['ias']:5.2f}  {v['rz']:+5.1f}")
    # ---- 5. fuel
    for lab, a, b in (('pattern, level 1,500 m at 400 km/h', 700, 900),):
        s = [d for d in w if a <= d['t'] <= b]
        print(f"5. FUEL {lab} t={a}..{b}: {(s[0]['mass']-s[-1]['mass'])/(s[-1]['t']-s[0]['t']):.3f} kg/s at ias {sum(d['ias'] for d in s)/len(s):.1f} m/s")

# arrest of the C-2A
print('\n################ ARREST (GROUND N, 5 Hz lines from the last airborne line)')
fast = r.F['GROUND N']
td = next(e for e in r.EV['GROUND N'] if e['name'] == 'RUNWAY_TOUCH')
print(f"   RUNWAY_TOUCH t={td['t']:.2f} rx {td['rx']:.1f} = {td['rx']-STERN:.1f} m forward of the stern (wires at {WIRES}), rz {td['rz']:.1f}, ias {td['ias']:.2f}, rs {td['rs']:.2f}, vy {td['vy']:.2f}, pitch {td['pitch']:.2f}, aoa {td['aoa']:.2f}")
print('    t        rs     rx     rz   pitch  hook25 nose1 main4 main6 air')
prev = None
for d in fast:
    if td['t'] - 0.5 <= d['t'] <= td['t'] + 3.2:
        print(f"  {d['t']:7.2f} {d['rs']:6.2f} {d['rx']:6.1f} {d['rz']:6.1f} {d['pitch']:+6.2f}  {d['25']:.3f} {d['1']:.3f} {d['4']:.3f} {d['6']:.3f}  {int(d['air'])}" + (f"   decel {(prev['rs']-d['rs'])/(d['t']-prev['t']):.1f} m/s2" if prev and d['air'] == 0 else ''))
        prev = d
w = r.W['GROUND N']
print('   after the trap (1 Hz, every 6 s): t, rs, rx, rz, heading off the ship, fold 8, 555, flap 9, hook 25')
shdg = r.S[0]['hdg']
for d in w:
    if td['t'] <= d['t'] <= td['t'] + 110 and int(d['t'] - td['t']) % 6 == 0:
        print(f"  {d['t']:6.0f} {d['rs']:5.2f} {d['rx']:7.1f} {d['rz']:6.1f} {((d['hdg']-shdg+180)%360)-180:+5.0f}  {d['8']:.2f} {d['555']:.2f} {d['9']:.2f} {d['25']:.2f}")
