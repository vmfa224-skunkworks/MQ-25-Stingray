# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""What differs upstream of the ramp between the low passes (+3.7..+4.5 m, wires 1-2) and the high ones (about +6 m, wire 4)?
One line per trapped carrier pass, all from the logs in runs/. usage: python3 analyze_ramp_clusters.py"""
import glob, math, os
import hgs
from hgs import KT
RUNS = [('12', 'D', 'runs/run12/run12-serverB-r5deck.log'), ('13', 'H', 'runs/run13/run13-serverB-hdeck.log'), ('15', 'H', 'runs/run15/run15-serverB-hdeck2.log'), ('17', 'J', 'runs/run17/run17-serverB-jdeck.log'),
        ('18', 'K', 'runs/run18/run18-serverB-kdeck.log'), ('20', 'M', 'runs/run20/run20-serverB-mdeck.log'), ('21', 'M', None), ('22', 'M', None), ('23', 'M', None), ('24', 'KJ', None), ('25', 'KJ', None)]
STERN = -164.0
def interp(rows, key, x):
    for a, b in zip(rows, rows[1:]):
        if (a['rx'] - x) * (b['rx'] - x) <= 0 and a['rx'] != b['rx']:
            return a[key] + (x - a['rx']) / (b['rx'] - a['rx']) * (b[key] - a[key])
print('run type  mass   360  abeam  break->touch  final roll-out: rx   rz    height  | at 1,500 m astern: height pitch  aoa   ias  vy   | 600 m: height | ramp  wire td_m  td_pitch  groove ias  path deg')
out = []
for run, typ, path in RUNS:
    path = path or glob.glob(f'runs/run{run}/run{run}-serverB-*.log')[0]
    r = hgs.read(path); w = r.W['GROUND N']; f = r.F['GROUND N']; sh = r.S[0]['hdg']
    ev = r.EV['GROUND N']; td = next(e for e in ev if e['name'] == 'RUNWAY_TOUCH')
    mark = next((e['comment'] for e in ev if e['name'] == 'LANDING_QUALITY_MARK'), '')
    wire = mark.split('WIRE#')[-1].strip() if 'WIRE#' in mark else '?'
    deck = sum(d['rh'] for d in w if d['rs'] < 0.05 and d['t'] < 200 and abs(d['rh']) > 5) / max(1, len([d for d in w if d['rs'] < 0.05 and d['t'] < 200 and abs(d['rh']) > 5]))
    rel = lambda d: ((d['hdg'] - sh + 180) % 360) - 180
    last = [d for d in w if td['t'] - 400 <= d['t'] <= td['t']]
    # the break: last time the gear came down before touchdown
    gd = max(d['t'] for a, d in zip(last, last[1:]) if (a.get('0') or 0) < 0.5 <= (d.get('0') or 0)) if any((a.get('0') or 0) < 0.5 <= (d.get('0') or 0) for a, d in zip(last, last[1:])) else float('nan')
    dw = [d for d in last if abs(rel(d)) > 170 and (d.get('0') or 0) > 0.99 and abs(d['bank']) < 5]
    abeam = sum(abs(d['rz']) for d in dw) / len(dw) if dw else float('nan')
    # roll-out on final: first line after the downwind where the heading is within 12 deg of the ship's and bank under 8, and it stays so
    after = [d for d in last if dw and d['t'] > dw[-1]['t']]
    ro = next((d for i, d in enumerate(after) if abs(rel(d)) < 12 and abs(d['bank']) < 8 and all(abs(rel(x)) < 12 for x in after[i:i + 5])), None)
    ap = [d for d in last if ro and d['t'] >= ro['t']]
    allr = sorted(ap + [d for d in f if d['t'] >= (ro['t'] if ro else 0) and d.get('air') == 1], key=lambda d: d['t'])
    def at(x, key):
        v = interp(allr, key, x); return v if v is not None else float('nan')
    ramp = at(STERN, 'rh') - deck
    ap360 = next((d['t'] for d in w if d['phase'] == 'approach'), None)
    t360 = any(d for d in w if ap360 and ap360 <= d['t'] <= ap360 + 200 and d['rx'] < -3000 and abs(rel(d)) > 120 and (d.get('0') or 0) < 0.5)
    gr = [d for d in f if d.get('air') == 1 and td['t'] - 10 <= d['t'] <= td['t'] - 3]
    gi = sum(d['ias'] for d in gr) / len(gr) * KT; hr = sum(math.sqrt(max(0, d['rs'] ** 2 - d['vy'] ** 2)) for d in gr) / len(gr); gp = math.degrees(math.atan2(-sum(d['vy'] for d in gr) / len(gr), hr))
    m = next(d['mass'] for d in w if d['t'] >= td['t'] - 20)
    row = dict(run=run, typ=typ, mass=m, t360=t360, abeam=abeam, b2t=td['t'] - gd, ro_rx=ro['rx'] if ro else float('nan'), ro_rz=ro['rz'] if ro else float('nan'), ro_h=(ro['rh'] - deck) if ro else float('nan'),
               h1500=at(STERN - 1500, 'rh') - deck, p1500=at(STERN - 1500, 'pitch'), a1500=at(STERN - 1500, 'aoa'), i1500=at(STERN - 1500, 'ias') * KT, v1500=at(STERN - 1500, 'vy'), h600=at(STERN - 600, 'rh') - deck,
               ramp=ramp, wire=wire, tdm=td['rx'] - STERN, tdp=td['pitch'], gi=gi, gp=gp)
    out.append(row)
    print(f"{run:>3} {typ:>3} {m:6.0f}  {'yes' if t360 else 'no ':3s} {abeam:6.0f}  {row['b2t']:8.0f} s      {row['ro_rx']:7.0f} {row['ro_rz']:6.0f} {row['ro_h']:7.1f}  |  {row['h1500']:7.1f} {row['p1500']:5.1f} {row['a1500']:5.1f} {row['i1500']:5.1f} {row['v1500']:5.2f}  | {row['h600']:6.1f}  | {ramp:5.2f}  {wire:>2s}  {row['tdm']:5.1f}  {row['tdp']:5.1f}     {gi:6.1f}     {gp:5.2f}")
print('\nsorted by ramp height:')
for r_ in sorted(out, key=lambda x: x['ramp']):
    print(f"  ramp {r_['ramp']:5.2f} m  wire {r_['wire']}  run {r_['run']} {r_['typ']:>2s} {r_['mass']:6.0f} kg  360 {'yes' if r_['t360'] else 'no '}  abeam {r_['abeam']:5.0f}  roll-out rx {r_['ro_rx']:6.0f} h {r_['ro_h']:5.1f}  h@1500 {r_['h1500']:5.1f}  h@600 {r_['h600']:5.1f}  groove {r_['gi']:5.1f} kt  path {r_['gp']:4.2f}  aoa@1500 {r_['a1500']:4.1f}")
