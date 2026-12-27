# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Per-aircraft summary of a DECK run logged by mqscan (HGS lines). usage: python3 analyze_deck.py LOG [--csv OUT.csv]
Speeds m/s (and knots). ias = indicated; rs = speed relative to the ship; rx/rz/rh = metres ahead / to starboard / above the
ship's origin (waterline). Deck height is taken from the aircraft's own rh while parked. Everything printed is measured from
the log unless a line says 'inference'."""
import sys, math
import hgs
from hgs import KT


def kt(v): return f'{v:.1f} m/s ({v * KT:.0f} kt)'
def mean(xs): xs = [x for x in xs if x is not None]; return sum(xs) / len(xs) if xs else float('nan')
def g(d, k, default=0.0): v = d.get(k); return default if v is None else v


def moves(rows, key, thr=0.02):
    """Times where argument `key` changes level: list of (t_start, v_from, t_end, v_to)."""
    out, prev, seg = [], None, None
    for d in rows:
        v = d.get(key)
        if v is None: continue
        if prev is not None and abs(v - prev[1]) > 1e-4:
            if seg is None: seg = [prev[0], prev[1], d['t'], v]
            else: seg[2], seg[3] = d['t'], v
        elif seg is not None:
            if abs(seg[3] - seg[1]) >= thr: out.append(tuple(seg))
            seg = None
        prev = (d['t'], v)
    if seg is not None and abs(seg[3] - seg[1]) >= thr: out.append(tuple(seg))
    return out


def main():
    r = hgs.read(sys.argv[1])
    print('log', sys.argv[1])
    print('logger start:', (r.start_line or '-')[:230])
    if '--csv' in sys.argv:
        print('1 Hz csv rows:', hgs.write_csv(r, sys.argv[sys.argv.index('--csv') + 1]))
    if r.S:
        print(f'SHIP {len(r.S)} lines t={r.S[0]["t"]:.0f}..{r.S[-1]["t"]:.0f}: heading {mean([s["hdg"] for s in r.S]):.1f} (min {min(s["hdg"] for s in r.S):.1f} max {max(s["hdg"] for s in r.S):.1f}), '
              f'speed {kt(mean([s["spd"] for s in r.S]))} (min {min(s["spd"] for s in r.S):.2f} max {max(s["spd"] for s in r.S):.2f}), wind over deck {kt(mean([s["wod"] for s in r.S]))}, '
              f'off the bow {mean([s["woda"] for s in r.S]):.1f} deg')
    if r.FRAME:
        print(f'SERVER FRAMES {len(r.FRAME)} ten-second samples: mean of means {mean([f[2] for f in r.FRAME]):.2f} ms, worst mean {max(f[2] for f in r.FRAME):.2f} ms, worst single frame {max(f[3] for f in r.FRAME):.1f} ms, worst p99 {max(f[4] for f in r.FRAME):.1f} ms')
    if r.HB:
        gaps = [b[1] - a[1] for a, b in zip(r.HB, r.HB[1:])]
        print(f'HEARTBEAT {len(r.HB)} lines, model time {r.HB[0][0]:.0f}..{r.HB[-1][0]:.0f} s, longest gap {max(gaps) if gaps else 0:.1f} s real time')
    for n in r.notes: print('NOTE', n)
    for u in sorted(set(r.W) | set(r.EV)):
        w, fast, ev = r.W.get(u, []), r.F.get(u, []), r.EV.get(u, [])
        print(f'\n===== {u} ({(r.DESC.get(u) or {}).get("type", "?")}): {len(w)} one-second lines, {len(fast)} fast lines' + (f', t={w[0]["t"]:.0f}..{w[-1]["t"]:.0f}' if w else ''))
        if not w: continue
        print('  events: ' + ', '.join(f'{e["name"]}@{e["t"]:.1f}' + (f'[{e["place"]}]' if e.get('place') else '') for e in ev))
        print('  phases: ' + ', '.join(f'{p}@{t:.0f}' for t, p in r.PH.get(u, [])))
        def first(name, after=0): return next((e for e in ev if e['name'] == name and e['t'] >= after), None)
        allrows = sorted(w + fast, key=lambda d: d['t'])
        # ---- deck start
        park = [d for d in w if d['phase'] in ('parked-cold', 'started')]
        deckh = mean([d['rh'] for d in park]) if park else None
        if park:
            p0 = park[0]
            print(f'  PARKED t={p0["t"]:.0f}: deck spot rx {p0["rx"]:.1f} rz {p0["rz"]:.1f}, rh {p0["rh"]:.2f} m (taken as deck reference), heading off the ship {((p0["hdg"] - (r.S[0]["hdg"] if r.S else 0) + 180) % 360) - 180:.0f} deg, '
                  f'fold 8={p0.get("8")} 555={p0.get("555")}, hook 25={p0.get("25")}, bar 85={p0.get("85")}, struts 1={p0.get("1")} 4={p0.get("4")} 6={p0.get("6")}, mass {p0["mass"]:.0f} kg')
        es = first('ENGINE_STARTUP')
        tx = next((d for d in w if d['phase'] == 'taxi'), None)
        print(f'  engine start: {"t=" + format(es["t"], ".1f") if es else "no event"}; first taxi line: {"t=" + format(tx["t"], ".0f") if tx else "never"}')
        for key, nm in (('8', 'wing fold (8)'), ('555', 'argument 555'), ('85', 'launch bar (85)'), ('25', 'hook (25)'), ('0', 'nose gear (0)'), ('9', 'flaps (9)'), ('21', 'speed brake (21)')):
            mv = moves(allrows if key in ('85', '25') else w, key)
            if mv:
                print(f'  {nm} moves: ' + '; '.join(f't={a:.1f} {b:.3f} -> t={c:.1f} {d:.3f}' for a, b, c, d in mv[:12]) + (' ...' if len(mv) > 12 else ''))
            else:
                vals = [d.get(key) for d in w if d.get(key) is not None]
                print(f'  {nm}: never moved' + (f' (stays {vals[0]:.3f})' if vals else ' (not readable)'))
        st2 = [d.get('2') for d in w if d.get('2') is not None]
        if st2: print(f'  steering (2): min {min(st2):.3f} max {max(st2):.3f}')
        for key in ('1', '4', '6'):
            v = [d.get(key) for d in allrows if d.get(key) is not None]
            pk = [d.get(key) for d in park if d.get(key) is not None]
            if v: print(f'  strut ({key}): parked {mean(pk):.3f}, whole run min {min(v):.3f} max {max(v):.3f}')
        # ---- launch
        air0 = next((d for d in fast if d.get('air') == 1), None) or next((d for d in w if d['phase'] == 'airborne-climb'), None)
        to = first('TAKEOFF') or first('RUNWAY_TAKEOFF')
        if air0:
            pre = [d for d in fast if d.get('air') == 0 and d['t'] < air0['t']]
            # walk back while the relative speed keeps falling: the start of the stroke
            i = len(pre) - 1
            while i > 0 and pre[i - 1]['rs'] <= pre[i]['rs'] + 0.05 and pre[i]['t'] - pre[i - 1]['t'] < 0.5: i -= 1
            if pre:
                s0, s1 = pre[i], pre[-1]
                dur = s1['t'] - s0['t']
                bar = [d for d in allrows if s0['t'] - 60 <= d['t'] <= s0['t'] and d.get('85') is not None]
                print(f'  CAT STROKE t={s0["t"]:.1f}..{s1["t"]:.1f} ({dur:.1f} s): from rx {s0["rx"]:.1f} rz {s0["rz"]:.1f} at rs {s0["rs"]:.1f} to rx {s1["rx"]:.1f} rz {s1["rz"]:.1f}; '
                      f'length {math.hypot(s1["rx"] - s0["rx"], s1["rz"] - s0["rz"]):.0f} m; end of deck run: rs {kt(s1["rs"])}, ias {kt(s1["ias"])}, pitch {s1["pitch"]:.1f}; mean acceleration {(s1["rs"] - s0["rs"]) / dur if dur > 0 else float("nan"):.1f} m/s2')
                if bar: print(f'    launch bar in the 60 s before the stroke: min {min(d["85"] for d in bar):.3f} max {max(d["85"] for d in bar):.3f}, at stroke start {bar[-1]["85"]:.3f}; nose strut at stroke start {g(s0, "1"):.3f}, at the end {g(s1, "1"):.3f}')
            print(f'  AIRBORNE t={air0["t"]:.1f}: ias {kt(air0["ias"])}, rs {air0.get("rs") or 0:.1f}, pitch {air0["pitch"]:.1f}, aoa {air0["aoa"]:.1f}, vy {air0["vy"]:.2f}, rx {air0.get("rx") or 0:.1f} rz {air0.get("rz") or 0:.1f} rh {air0.get("rh") or 0:.1f}' + (f'; event {to["name"]} t={to["t"]:.1f} place {to.get("place")}' if to else '; no TAKEOFF event'))
            cl = [d for d in allrows if air0['t'] < d['t'] < air0['t'] + 8]
            if cl and deckh is not None:
                low = min(cl, key=lambda d: d['rh'])
                print(f'    first 8 s: lowest rh {low["rh"]:.1f} m ({low["rh"] - deckh:+.1f} m against the deck reference) at t={low["t"]:.1f}, ias {kt(min(d["ias"] for d in cl))} .. {kt(max(d["ias"] for d in cl))}, max pitch {max(d["pitch"] for d in cl):.1f}, max aoa {max(d["aoa"] for d in cl):.1f}')
        else:
            print('  NEVER AIRBORNE')
        # ---- pattern
        pat = [d for d in w if d['phase'] == 'pattern']
        if pat:
            lvl = [d for d in pat if abs(d['vy']) < 1.0]
            print(f'  PATTERN t={pat[0]["t"]:.0f}..{pat[-1]["t"]:.0f}: level ias mean {kt(mean([d["ias"] for d in lvl]))}, aoa mean {mean([d["aoa"] for d in lvl]):.1f}, alt {min(d["alt"] for d in pat):.0f}..{max(d["alt"] for d in pat):.0f} m')
        # ---- recovery: close passes and touchdown
        td = first('LAND') or first('RUNWAY_TOUCH')
        airrows = [d for d in allrows if (d.get('air') == 1 or d.get('phase') in ('airborne-climb', 'pattern', 'approach'))]
        after_pat = [d for d in airrows if pat and d['t'] > pat[0]['t']]
        gd = next((d for d in after_pat if g(d, '0') > 0.05 and d.get('phase')), None)
        hk = next((d for d in after_pat if g(d, '25') > 0.05), None)
        fl = next((d for d in after_pat if g(d, '9') > 0.95 and d.get('phase')), None)
        for nm, d in (('gear starts down', gd), ('flaps full', fl), ('hook starts down', hk)):
            if d: print(f'  {nm} t={d["t"]:.0f}: ias {kt(d["ias"])}, alt {d.get("alt") or d.get("rh") or 0:.0f} m, {d.get("dist") or math.hypot(d["rx"], d["rz"]):.0f} m from the ship')
        if not hk: print('  hook (25) never left 0 in the air after the pattern began')
        # passes: runs of fast lines in the air within 400 m of the ship origin
        passes, cur = [], []
        for d in fast:
            if d.get('air') == 1 and math.hypot(d['rx'], d['rz']) < 400 and (not air0 or d['t'] > air0['t'] + 60):
                if cur and d['t'] - cur[-1]['t'] > 5: passes.append(cur); cur = []
                cur.append(d)
        if cur: passes.append(cur)
        for k, p in enumerate(passes, 1):
            low = min(p, key=lambda d: d['rh'])
            landed = td and abs(td['t'] - p[-1]['t']) < 3
            print(f'  PASS {k} t={p[0]["t"]:.1f}..{p[-1]["t"]:.1f}: lowest rh {low["rh"]:.1f} m' + (f' ({low["rh"] - deckh:+.1f} m against the deck reference)' if deckh is not None else '') + f' at rx {low["rx"]:.0f} rz {low["rz"]:.0f}, ias {kt(low["ias"])}, hook {g(low, "25"):.2f} -> {"LANDED" if landed else "no landing on this pass"}')
        if td:
            gr = [d for d in fast if d.get('air') == 1 and td['t'] - 18 <= d['t'] <= td['t'] - 3]
            if len(gr) > 5:
                hr = [math.sqrt(max(0.0, d['rs'] ** 2 - d['vy'] ** 2)) for d in gr]
                # track over the deck: slope of rz against rx
                n = len(gr); mx, mz = mean([d['rx'] for d in gr]), mean([d['rz'] for d in gr])
                sxx = sum((d['rx'] - mx) ** 2 for d in gr); sxz = sum((d['rx'] - mx) * (d['rz'] - mz) for d in gr)
                trk = math.degrees(math.atan2(sxz, sxx)) if sxx > 0 else float('nan')
                print(f'  GROOVE t={gr[0]["t"]:.1f}..{gr[-1]["t"]:.1f} (18 to 3 s before touchdown): ias {kt(mean([d["ias"] for d in gr]))} (min {min(d["ias"] for d in gr):.1f} max {max(d["ias"] for d in gr):.1f}), aoa {mean([d["aoa"] for d in gr]):.1f}, pitch {mean([d["pitch"] for d in gr]):.1f}, '
                      f'vy {mean([d["vy"] for d in gr]):.2f}, closure on the ship {kt(mean(hr))}, path relative to the deck {math.degrees(math.atan2(-mean([d["vy"] for d in gr]), mean(hr))):.1f} deg, track over the deck {trk:.1f} deg off the ship\'s axis (angled deck is about -9), hook {mean([g(d, "25") for d in gr]):.2f}')
            last = [d for d in fast if d.get('air') == 1 and td['t'] - 2 <= d['t'] <= td['t'] + 0.3]
            print(f'  TOUCHDOWN {td["name"]} t={td["t"]:.2f} place {td.get("place")}: rx {g(td, "rx"):.1f} rz {g(td, "rz"):.1f} rh {g(td, "rh"):.2f}; ias {kt(td["ias"])}, rs {g(td, "rs"):.1f}, pitch {td["pitch"]:.1f}, aoa {td["aoa"]:.1f}, fuel {td["fuel"]:.4f}' +
                  (f'; last airborne fast lines vy {", ".join(format(d["vy"], ".2f") for d in last[-5:])}, ias {last[-1]["ias"]:.1f}, rs {last[-1]["rs"]:.1f}, pitch {last[-1]["pitch"]:.1f}, hook {g(last[-1], "25"):.2f}' if last else ''))
            roll = [d for d in fast if d['t'] >= td['t'] - 0.3 and d['t'] <= td['t'] + 15]
            stop = next((d for d in roll if d.get('air') == 0 and d['rs'] < 3.2 and d['t'] > td['t']), None)
            first_deck = next((d for d in roll if d.get('air') == 0), None)
            if first_deck and stop:
                dt = stop['t'] - first_deck['t']
                print(f'    arrest: from rs {first_deck["rs"]:.1f} at rx {first_deck["rx"]:.1f} rz {first_deck["rz"]:.1f} to rs {stop["rs"]:.1f} at rx {stop["rx"]:.1f} rz {stop["rz"]:.1f}: {math.hypot(stop["rx"] - first_deck["rx"], stop["rz"] - first_deck["rz"]):.0f} m in {dt:.1f} s, mean {(first_deck["rs"] - stop["rs"]) / dt if dt > 0 else float("nan"):.1f} m/s2; struts max 1={max(g(d, "1") for d in roll):.2f} 4={max(g(d, "4") for d in roll):.2f} 6={max(g(d, "6") for d in roll):.2f}')
            elif first_deck:
                print(f'    on deck at rs {first_deck["rs"]:.1f}; fast lines do not show it below 3 m/s within 15 s')
            bounce = [d for d in fast if td['t'] + 0.5 < d['t'] < td['t'] + 60 and d.get('air') == 1]
            print(f'    back in the air within 60 s of touchdown: {"YES, " + str(len(bounce)) + " fast lines" if bounce else "no"}')
            for e in ev:
                if e['name'] == 'LANDING_QUALITY_MARK': print(f'    game LSO mark t={e["t"]:.1f}: {e.get("comment")}')
            tin = [d for d in w if d['t'] > td['t']]
            if tin:
                stopw = next((d for d in tin if d['rs'] < 0.3), None)
                sd = first('ENGINE_SHUTDOWN', td['t'])
                end = tin[-1]
                print(f'    after landing: first stop {"t=" + format(stopw["t"], ".0f") if stopw else "never"}; engine shutdown {"t=" + format(sd["t"], ".1f") if sd else "not seen"}; last line t={end["t"]:.0f} phase {end["phase"]} at rx {end["rx"]:.1f} rz {end["rz"]:.1f}, fold 8={end.get("8")}, hook {end.get("25")}')
        else:
            print('  NO LANDING EVENT')
            last = w[-1]
            print(f'  last line t={last["t"]:.0f}: phase {last["phase"]}, ias {kt(last["ias"])}, alt {last["alt"]:.0f} m, vy {last["vy"]:.1f}, {last["dist"]:.0f} m from the ship, gear {last.get("0")}, flaps {last.get("9")}, hook {last.get("25")}, fuel {last["fuel"]:.3f}')
        other = [e for e in ev if e['name'] not in ('BIRTH', 'ENGINE_STARTUP', 'ENGINE_SHUTDOWN', 'TAKEOFF', 'LAND', 'RUNWAY_TAKEOFF', 'RUNWAY_TOUCH', 'LANDING_QUALITY_MARK')]
        print('  other events: ' + (', '.join(f'{e["name"]}@{e["t"]:.1f}' for e in other) or 'none'))


main()
