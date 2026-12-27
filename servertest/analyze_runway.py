# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Per-aircraft summary of a RUNWAY run logged by mqscan / flightscan2 (HGS lines), plus the high-level speed legs of an
air-started aircraft. usage: python3 analyze_runway.py LOG [--csv OUT.csv] [--rollout]
Speeds m/s (and knots), ias unless stated. Everything printed is measured from the log unless a line says 'inference'."""
import sys, math
import hgs
from hgs import KT


def kt(v): return f'{v:.1f} m/s ({v * KT:.0f} kt)'
def mean(xs): xs = [x for x in xs if x is not None]; return sum(xs) / len(xs) if xs else float('nan')
def g(d, k, default=0.0): v = d.get(k); return default if v is None else v
def dist(a, b): return math.hypot(a['x'] - b['x'], a['z'] - b['z']) if a and b and a.get('x') is not None and b.get('x') is not None else None
def fm(v, u='m'): return '-' if v is None else f'{v:.0f} {u}'


def flow(w, span=10):
    """fuel flow kg/s over `span` 1 Hz lines, from the mass column; list of (t, kg/s)"""
    out = []
    for a, b in zip(w, w[span:]):
        if a['mass'] > 0 and b['mass'] > 0 and b['t'] > a['t'] and g(a, 'fuel') > 0 and g(b, 'fuel') > 0:
            out.append(((a['t'] + b['t']) / 2, (a['mass'] - b['mass']) / (b['t'] - a['t'])))
    return out


def ground_aircraft(r, u, rollout):
    w, fast, ev = r.W[u], r.F.get(u, []), r.EV.get(u, [])
    def first(name, after=0): return next((e for e in ev if e['name'] == name and e['t'] >= after), None)
    m0 = next((d['mass'] for d in w if d['mass'] > 0), float('nan'))
    print(f'  start mass {m0:.0f} kg (fuel fraction {w[0]["fuel"]:.4f})')
    es = first('ENGINE_STARTUP'); bi = first('BIRTH')
    pk = [d for d in w if d['phase'] == 'parked-cold' and (not es or d['t'] < es['t']) and (not bi or d['t'] > bi['t'] + 3)]
    if pk:
        print(f'  PARKED before engine start (t={pk[0]["t"]:.0f}..{pk[-1]["t"]:.0f}, {len(pk)} lines): pitch {mean([d["pitch"] for d in pk]):+.2f} deg (min {min(d["pitch"] for d in pk):+.2f} max {max(d["pitch"] for d in pk):+.2f}), bank {mean([g(d, "bank") for d in pk]):+.2f}, '
              f'origin above ground {mean([d["agl"] for d in pk]):.2f} m (logged to 0.1 m), struts 1={mean([g(d, "1") for d in pk]):.3f} 4={mean([g(d, "4") for d in pk]):.3f} 6={mean([g(d, "6") for d in pk]):.3f}, fold 8={mean([g(d, "8") for d in pk]):.2f}, hook 25={mean([g(d, "25") for d in pk]):.2f}, bar 85={mean([g(d, "85") for d in pk]):.2f}, flaps 9={mean([g(d, "9") for d in pk]):.2f}')
    for key, nm in (('8', 'wing fold (8)'), ('85', 'launch bar (85)'), ('25', 'hook (25)'), ('9', 'flaps (9)'), ('21', 'speed brake (21)')):
        prev, mv = None, []
        for d in w:
            v = d.get(key)
            if v is None: continue
            if prev is not None and abs(v - prev[1]) > 1e-4:
                if mv and abs(mv[-1][2] - prev[0]) < 1.5: mv[-1][2], mv[-1][3] = d['t'], v
                else: mv.append([prev[0], prev[1], d['t'], v])
            prev = (d['t'], v)
        if mv: print(f'  {nm} moves: ' + '; '.join(f't={a:.0f} {b:.2f} -> t={c:.0f} {e:.2f}' for a, b, c, e in mv[:10]))
    # ---- take-off
    roll0 = next((d for d in w if d['phase'] == 'takeoff-roll'), None)
    air0 = next((d for d in fast if d.get('air') == 1), None)
    lo = first('RUNWAY_TAKEOFF') or first('TAKEOFF')
    if air0 and roll0:
        ro = [d for d in fast if d.get('air') == 0 and d['t'] <= air0['t'] and d['t'] >= roll0['t'] - 15]
        r0 = ro[0] if ro else roll0
        nose = next((d for d in ro if d['pitch'] > ro[0]['pitch'] + 1.0), None)
        print(f'  TAKE-OFF: first 5 Hz roll line t={r0["t"]:.1f} at gs {r0["gs"]:.1f}; lift-off (first airborne 5 Hz line) t={air0["t"]:.1f}: ias {kt(air0["ias"])}, pitch {air0["pitch"]:.1f}, aoa {air0["aoa"]:.1f}; '
              f'roll from that first line {fm(dist(r0, air0))}' + (f'; nose starts up (pitch +1 deg) at ias {kt(nose["ias"])}, t={nose["t"]:.1f}' if nose else '') +
              (f'; max pitch on the ground {max(d["pitch"] for d in ro):.1f}' if ro else ''))
        if lo: print(f'    event {lo["name"]} t={lo["t"]:.1f}: ias {kt(lo["ias"])}, pitch {lo["pitch"]:.1f}, aoa {lo["aoa"]:.1f}')
        cl = [d for d in w if air0['t'] + 3 < d['t'] < air0['t'] + 30]
        if cl:
            c1 = next((d for d in w if d['t'] > air0['t'] and d['vy'] > 1), None)
            print(f'    climbing (vy over 1 m/s) from ias {kt(c1["ias"]) if c1 else "-"}; +3..+30 s: ias {kt(min(d["ias"] for d in cl))} .. {kt(max(d["ias"] for d in cl))}, max pitch {max(d["pitch"] for d in cl):.1f}, max aoa {max(d["aoa"] for d in cl):.1f}')
    else:
        print('  NO LIFT-OFF in the log')
    # ---- pattern, gear, flaps
    pat = [d for d in w if d['phase'] == 'pattern']
    air = [d for d in w if d['phase'] in ('airborne-climb', 'pattern', 'approach')]
    if pat:
        lvl = [d for d in pat if abs(d['vy']) < 1.0]
        print(f'  PATTERN t={pat[0]["t"]:.0f}..{pat[-1]["t"]:.0f}: level ias mean {kt(mean([d["ias"] for d in lvl]))}, aoa mean {mean([d["aoa"] for d in lvl]):.1f}')
        t0 = pat[0]['t']
        for nm, d in (('gear starts down', next((d for d in air if d['t'] > t0 and g(d, '0') > 0.05), None)),
                      ('flaps start', next((d for d in air if d['t'] > t0 and g(d, '9') > 0.05), None)),
                      ('flaps full', next((d for d in air if d['t'] > t0 and g(d, '9') > 0.95), None))):
            if d: print(f'  {nm} t={d["t"]:.0f}: ias {kt(d["ias"])}, agl {d["agl"]:.0f} m, dist {d["dist"]:.0f} m, vy {d["vy"]:.1f}')
        slow = [d for d in air if d['t'] > t0]
        dec = [((a['ias'] - b['ias']) / (b['t'] - a['t']), a['t']) for a, b in zip(slow, slow[10:])]
        if dec: print(f'  largest 10 s deceleration in the air: {max(dec)[0]:.2f} m/s2 at t={max(dec)[1]:.0f}; slowest level-ish before final: {kt(min(d["ias"] for d in slow))}')
    # ---- fuel flow
    fl = flow(air)
    if fl:
        hi = [x for x in fl if x[1] > 1.5]
        print(f'  FUEL FLOW in the air (10 s differences): median {sorted(x[1] for x in fl)[len(fl) // 2]:.2f} kg/s, max {max(x[1] for x in fl):.2f} kg/s at t={max(fl, key=lambda x: x[1])[0]:.0f}; '
              f'time above 1.5 kg/s: {len(hi)} s' + (f' (t={hi[0][0]:.0f}..{hi[-1][0]:.0f}, mean {mean([x[1] for x in hi]):.2f} kg/s)' if hi else ' (no dumping seen)'))
        for lab, sel in (('pattern, level', [d for d in pat if abs(d['vy']) < 1.0]),):
            if len(sel) > 30: print(f'    {lab}: {(sel[0]["mass"] - sel[-1]["mass"]) / (sel[-1]["t"] - sel[0]["t"]):.3f} kg/s')
    # ---- final and touchdown
    td = first('RUNWAY_TOUCH') or first('LAND')
    if not td:
        print('  NO TOUCHDOWN EVENT')
        last = w[-1]
        print(f'  last line t={last["t"]:.0f}: phase {last["phase"]}, ias {kt(last["ias"])}, agl {last["agl"]:.0f} m, vy {last["vy"]:.1f}, dist {last["dist"]:.0f} m, gear {last.get("0")}, flaps {last.get("9")}, fuel {last["fuel"]:.3f}')
        low = [d for d in air if pat and d['t'] > pat[0]['t']]
        if low:
            lo2 = min(low, key=lambda d: d['agl'])
            print(f'  lowest after the pattern began: agl {lo2["agl"]:.0f} m at t={lo2["t"]:.0f}, ias {kt(lo2["ias"])}')
    else:
        pre = [d for d in w if td['t'] - 120 <= d['t'] <= td['t'] - 12 and d['phase'] in ('approach', 'pattern')]
        if pre:
            vys = [d['vy'] for d in pre]; gs = mean([d['gs'] for d in pre])
            print(f'  FINAL t={pre[0]["t"]:.0f}..{pre[-1]["t"]:.0f}: ias {kt(mean([d["ias"] for d in pre]))} (min {min(d["ias"] for d in pre):.1f} max {max(d["ias"] for d in pre):.1f}), vy {mean(vys):.2f}, path {math.degrees(math.atan2(-mean(vys), gs)):.2f} deg, '
                  f'pitch {mean([d["pitch"] for d in pre]):.2f}, aoa {mean([d["aoa"] for d in pre]):.2f}, mass {pre[-1]["mass"]:.0f} kg')
        fa = [d for d in fast if d.get('air') == 1 and td['t'] - 8 <= d['t'] <= td['t'] + 0.3]
        print(f'  TOUCHDOWN {td["name"]} t={td["t"]:.2f}: ias {kt(td["ias"])}, gs {td["gs"]:.1f}, pitch {td["pitch"]:.1f}, aoa {td["aoa"]:.1f}' +
              (f'; sink in the last airborne 5 Hz lines {", ".join(format(-d["vy"], ".2f") for d in fa[-5:])} m/s; pitch 8 s out {fa[0]["pitch"]:.1f}, 2 s out {min(fa, key=lambda d: abs(d["t"] - (td["t"] - 2)))["pitch"]:.1f}, last {fa[-1]["pitch"]:.1f}' if fa else ''))
        ro = [d for d in fast if d['t'] >= td['t'] - 0.25]
        gr = [d for d in ro if d.get('air') == 0]
        if gr:
            nose = next((d for d in gr if g(d, '1') > 0.02), None)
            pk = max(gr[:200], key=lambda d: d['pitch'])
            v22 = next((d for d in gr if d['gs'] <= 22), None)
            v15 = next((d for d in ro if d['gs'] <= 15), None) or next((d for d in w if d['t'] > td['t'] and d['gs'] <= 15), None)
            bounce = [d for d in ro if d.get('air') == 1 and d['t'] > td['t'] + 0.3]
            print(f'    ROLL-OUT: nose strut (1) first loads {"%.1f s after touchdown, %s from it, at gs %.1f, pitch %.1f" % (nose["t"] - td["t"], fm(dist(td, nose)), nose["gs"], nose["pitch"]) if nose else "NEVER in the 5 Hz lines"}; '
                  f'highest pitch on the ground {pk["pitch"]:.1f} deg at +{pk["t"] - td["t"]:.1f} s (gs {pk["gs"]:.1f}, struts then 1={g(pk, "1"):.3f} 4={g(pk, "4"):.3f} 6={g(pk, "6"):.3f}); pitch above 3 deg for {0.2 * len([d for d in gr if d["pitch"] > 3]):.1f} s; '
                  f'down to 22 m/s {fm(dist(td, v22))} from touchdown in {fm(v22["t"] - td["t"] if v22 else None, "s")}; to 15 m/s {fm(dist(td, v15))}; '
                  f'airborne again after touchdown: {"YES, %d lines, to %.1f m" % (len(bounce), max(d["agl"] for d in bounce)) if bounce else "no"}')
            if rollout:
                print('      +s     gs   dist  pitch   aoa  nose1  main4  main6  air')
                last_t = -9
                for d in ro:
                    dt = d['t'] - td['t']
                    if dt > 45: break
                    if dt < 12 or d['t'] - last_t >= 0.99:
                        last_t = d['t']
                        print(f'     {dt:5.1f} {d["gs"]:6.2f} {dist(td, d) or 0:6.0f} {d["pitch"]:+6.2f} {d["aoa"]:+6.2f}  {g(d, "1"):.3f}  {g(d, "4"):.3f}  {g(d, "6"):.3f}  {int(d["air"])}')
        stop = next((d for d in w if d['t'] > td['t'] and d['gs'] < 0.5), None)
        sd = first('ENGINE_SHUTDOWN', td['t'])
        print(f'    first stop {"t=" + format(stop["t"], ".0f") if stop else "never"}; engine shutdown {"t=" + format(sd["t"], ".1f") if sd else "not seen"}; last phase {w[-1]["phase"]} at t={w[-1]["t"]:.0f}')
    bad = [e for e in ev if e['name'] not in ('BIRTH', 'ENGINE_STARTUP', 'ENGINE_SHUTDOWN', 'TAKEOFF', 'LAND', 'RUNWAY_TAKEOFF', 'RUNWAY_TOUCH')]
    print('  other events: ' + (', '.join(f'{e["name"]}@{e["t"]:.1f}' for e in bad) or 'none'))


def high_aircraft(r, u):
    w = r.W[u]
    print(f'  air start: t={w[0]["t"]:.0f} alt {w[0]["alt"]:.0f} m, ias {kt(w[0]["ias"])}, tas {w[0]["tas"]:.1f}, mass {w[0]["mass"]:.0f} kg; last line t={w[-1]["t"]:.0f} alt {w[-1]["alt"]:.0f}, mass {w[-1]["mass"]:.0f}')
    print('  60 s bins: t, ias kt (min..max), tas m/s, alt m (min..max), vy max abs, aoa, pitch, bank max abs, fuel kg/s, hose 42')
    t = w[0]['t']
    while t < w[-1]['t']:
        s = [d for d in w if t <= d['t'] < t + 60]
        if len(s) > 5:
            ff = (s[0]['mass'] - s[-1]['mass']) / (s[-1]['t'] - s[0]['t'])
            print(f'   {t:6.0f}  {mean([d["ias"] for d in s]) * KT:6.1f} ({min(d["ias"] for d in s) * KT:5.1f}..{max(d["ias"] for d in s) * KT:5.1f})  {mean([d["tas"] for d in s]):6.1f}  {mean([d["alt"] for d in s]):6.0f} ({min(d["alt"] for d in s):5.0f}..{max(d["alt"] for d in s):5.0f})  '
                  f'{max(abs(d["vy"]) for d in s):4.1f}  {mean([d["aoa"] for d in s]):5.2f}  {mean([d["pitch"] for d in s]):5.2f}  {max(abs(g(d, "bank")) for d in s):4.0f}  {ff:5.2f}  {mean([g(d, "42") for d in s]):.2f}')
        t += 60
    # longest stretch inside a band
    def longest(test):
        best, cur = [], []
        for d in w:
            if test(d): cur.append(d)
            else:
                if len(cur) > len(best): best = cur
                cur = []
        return cur if len(cur) > len(best) else best
    for lab, lo, hi in (('250 kt +/- 3 kt and within 30 m of 6,000 m', 247, 253), ('295 kt or more and within 30 m of 6,000 m', 295, 999)):
        b = longest(lambda d: lo <= d['ias'] * KT <= hi and abs(d['alt'] - 6000) <= 30)
        if b:
            ff = (b[0]['mass'] - b[-1]['mass']) / max(1, b[-1]['t'] - b[0]['t'])
            print(f'  longest stretch at {lab}: {b[-1]["t"] - b[0]["t"]:.0f} s (t={b[0]["t"]:.0f}..{b[-1]["t"]:.0f}), ias {mean([d["ias"] for d in b]) * KT:.1f} kt (min {min(d["ias"] for d in b) * KT:.1f} max {max(d["ias"] for d in b) * KT:.1f}), '
                  f'alt {min(d["alt"] for d in b):.0f}..{max(d["alt"] for d in b):.0f} m, aoa {mean([d["aoa"] for d in b]):.2f}, fuel {ff:.3f} kg/s, mass {b[0]["mass"]:.0f} -> {b[-1]["mass"]:.0f} kg, hose 42 max {max(g(d, "42") for d in b):.2f}')
        else:
            print(f'  never at {lab}')
    print(f'  fastest: ias {max(d["ias"] for d in w) * KT:.1f} kt; hose argument 42 over the whole flight: min {min(g(d, "42") for d in w):.3f} max {max(g(d, "42") for d in w):.3f}')
    print('  events: ' + (', '.join(f'{e["name"]}@{e["t"]:.1f}' for e in r.EV.get(u, [])) or 'none'))


def main():
    r = hgs.read(sys.argv[1])
    print('log', sys.argv[1])
    print('logger start:', (r.start_line or '-')[:230])
    if '--csv' in sys.argv: print('1 Hz csv rows:', hgs.write_csv(r, sys.argv[sys.argv.index('--csv') + 1]))
    if r.FRAME: print(f'SERVER FRAMES {len(r.FRAME)} ten-second samples: mean of means {mean([f[2] for f in r.FRAME]):.2f} ms, worst mean {max(f[2] for f in r.FRAME):.2f} ms, worst single frame {max(f[3] for f in r.FRAME):.1f} ms')
    if r.HB:
        gaps = [b[1] - a[1] for a, b in zip(r.HB, r.HB[1:])]
        print(f'HEARTBEAT {len(r.HB)} lines, longest gap {max(gaps) if gaps else 0:.1f} s real time')
    for n in r.notes: print('NOTE', n)
    for u in sorted(r.W):
        w = r.W[u]
        print(f'\n===== {u} ({(r.DESC.get(u) or {}).get("type", "?")}): {len(w)} one-second lines, {len(r.F.get(u, []))} fast lines, t={w[0]["t"]:.0f}..{w[-1]["t"]:.0f}')
        print('  events: ' + ', '.join(f'{e["name"]}@{e["t"]:.1f}' for e in r.EV.get(u, [])))
        print('  phases: ' + ', '.join(f'{p}@{t:.0f}' for t, p in r.PH.get(u, [])))
        if w[0]['agl'] > 1000: high_aircraft(r, u)
        else: ground_aircraft(r, u, '--rollout' in sys.argv)


main()
