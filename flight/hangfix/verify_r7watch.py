# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Reads the R7 watch missions back. python verify_r7watch.py. T and L: whole mission table equal to the deck-watch missions that verify_deckwatch.py checks."""
import hashlib, math, re, sys, zipfile
from pathlib import Path
import dcs
from dcs.lua.parse import loads
import build_r7watch as B

K = Path(__file__).resolve().parent; ok = True; TYP = 'V224_MQ25M'
MOD = K.parents[1] / 'release/out/V224_MQ-25_Stingray_REMODEL_TEST_R7_watch/V224_MQ25_R7_WATCH_TEST_224/Mods/aircraft' / TYP
AP = dcs.terrain.MarianaIslands().airports['Andersen AFB']; SLOTS = {s.crossroad_idx: s for s in AP.parking_slots}


def check(c, msg):
    global ok
    print(('  ok   ' if c else '  FAIL ') + msg); ok = ok and bool(c)


def read(f):
    with zipfile.ZipFile(f) as z:
        raw = z.read('mission').decode('utf-8'); d = {n: z.read(n) for n in z.namelist()}; bad = z.testzip()
    return loads(raw)['mission'], raw, d, bad


def groups(M):
    return {g['name']: (kind, g) for c in M['coalition'].values() for k in (c.get('country') or {}).values() for kind in ('plane', 'vehicle', 'helicopter', 'ship', 'static') for g in ((k.get(kind) or {}).get('group') or {}).values()}


def whole(M):
    M = {k: v for k, v in M.items() if k not in ('trig', 'trigrules', 'descriptionText', 'sortie', 'maxDictId')}
    return re.sub(r"'onboard_num': '\d+'", '', repr(M))


pts = lambda g: [g['route']['points'][k] for k in sorted(g['route']['points'])]; far = lambda p, q: math.dist((p['x'], p['y']), (q['x'], q['y'])) / 1000
RWY = pts(groups(read(K.parents[1] / 'servertest/224_MQ25ServerTest_r4runway_v0.2.miz')[0])['GROUND N'][1])
for key, twin, old in (('A_runway', None, None), ('T', '224_DeckWatch_T_mq25f.miz', 'V224_MQ25F'), ('L', '224_DeckWatch_L_mq25g.miz', 'V224_MQ25G')):
    f = K / f'224_R7Watch_{key}_mq25m.miz'; M, raw, d, bad = read(f); G = groups(M); deck = key != 'A_runway'
    print(f'{f.name}  {f.stat().st_size} B  sha256 {hashlib.sha256(f.read_bytes()).hexdigest()}')
    check(bad is None and M['theatre'] == 'MarianaIslands' and M['start_time'] == 39600 and all(w['speed'] == 0 for w in M['weather']['wind'].values()), 'zip sound, Marianas, 11:00, no wind')
    lua = {n: b for n, b in d.items() if n.endswith('.lua')}; name = f'l10n/DEFAULT/r7watch_log_{key}.lua'; want = B.script(key)
    check(list(lua) == [name] and lua[name] == want.encode() and '@' not in want and f"'224_R7Watch_{key}_mq25m'" in want and f"'{B.D.SHIP if deck else ''}', {55 if deck else 30} " in want, 'one script = r7watch_log.lua with this mission, ship and height filled in')
    tr = list(M['trigrules'].values()); acts = [a for t in tr for a in t['actions'].values()]; res = loads(d['l10n/DEFAULT/mapResource'].decode())['mapResource']
    check(len(tr) == len(acts) == 1 and tr[0]['predicate'] == 'triggerStart' and acts[0]['predicate'] == 'a_do_script_file' and res.get(acts[0]['file']) == Path(name).name, 'one mission-start trigger that runs it')
    check(set(G) == {'MQ-25', 'PLAYER'} | ({'CVN-71'} if deck else set()) and all(len(g['units']) == 1 for _, g in G.values()), f'units: {sorted(G)}')
    g, p = G['MQ-25'][1], G['PLAYER'][1]; u, q = g['units'][1], p['units'][1]; P = pts(g)
    check(u['type'] == TYP and u['name'] == 'MQ-25' and u['livery_id'] == 'navy_tps' and u['skill'] == 'High' and sorted(set(re.findall(r'V224_\w+', raw))) == [TYP], f"{u['type']}, livery {u['livery_id']}, 9,000 + {u['payload']['fuel']} kg; no other type of ours")
    check([n for n, (_, x) in G.items() if x['units'][1].get('skill') in ('Player', 'Client')] == ['PLAYER'] and q['type'] == 'FA-18C_hornet' and pts(p)[0]['type'] == 'TakeOffParking' and SLOTS[int(q['parking'])].slot_name == '65', 'player: cold Hornet at Andersen spot 65')
    if deck:
        check(whole(M).replace(TYP, old) == whole(read(K / twin)[0]), f'whole mission table = {twin} but for the type, script, briefing, title and tail numbers')
    else:
        check(P[0]['type'] == 'TakeOffParking' and P[0]['action'] == 'From Parking Area' and SLOTS[int(u['parking'])].slot_name == '01' and g.get('start_time', 0) == 0, 'cold start on Andersen spot 01 at 0 s')
        check([round(P[4][k], 1) for k in ('x', 'y', 'alt', 'speed')] == [round(RWY[4][k], 1) for k in ('x', 'y', 'alt', 'speed')] and all(p['alt'] == 1500 and abs(p['speed'] - 400 / 3.6) < .1 for p in P[1:5]), 'pattern at 1,500 m, 400 km/h; its last point = the server runway mission\'s')
        hd = lambda a, b: math.degrees(math.atan2(b['y'] - a['y'], b['x'] - a['x'])) % 360
        check(abs(hd(P[3], P[4]) - hd(RWY[3], RWY[4])) < .1 and P[5]['type'] == 'Land' and P[5]['airdromeId'] == 6 and len(P) == 6, f'arrives there on heading {hd(P[3], P[4]):.0f} as the server run, then lands at Andersen; legs {[round(far(a, b), 1) for a, b in zip(P[1:4], P[2:5])]} km')
        check('Tanker' not in [t['id'] for x in P for t in ((x.get('task') or {}).get('params') or {}).get('tasks', {}).values()], 'plain route, no tanker task')
    b = loads(d['l10n/DEFAULT/dictionary'].decode())['dictionary'].get(M['descriptionText'], M['descriptionText']); check(b == '\n'.join(B.TEXT[key]) and len(b.splitlines()) == 3, 'briefing:\n         ' + b.replace('\n', '\n         '))
e = (MOD / 'entry.lua').read_text(); check(f"drone{{ name = '{TYP}'," in e and 'has_speedbrake = true, cx_brk = 0.05' in e and (MOD / 'Liveries' / TYP / 'navy_tps' / 'description.lua').is_file(), f'mod folder ({MOD.parents[3].name}): declares {TYP} with the speed brake and livery navy_tps')
print('RESULT', 'PASS' if ok else 'FAIL'); sys.exit(not ok)
