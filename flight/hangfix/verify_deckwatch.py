# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Reads the deck-watch missions back and compares them with the server-tests session's R5 deck mission. python verify_deckwatch.py
Method: servertest/verify_carrierctl.py; the server mission is only read."""
import hashlib, math, re, sys, zipfile
from pathlib import Path
import dcs
from dcs.lua.parse import loads

K = Path(__file__).resolve().parent; ok = True; norm = []
REF = K.parents[1] / 'servertest' / '224_MQ25ServerTest_r5deck_v0.1.miz'
SLOTS = {s.crossroad_idx: s.slot_name for s in dcs.terrain.MarianaIslands().airports['Andersen AFB'].parking_slots}


def check(c, msg):
    global ok
    print(('  ok   ' if c else '  FAIL ') + msg); ok = ok and bool(c)


def read(f):
    with zipfile.ZipFile(f) as z:
        raw = z.read('mission').decode('utf-8'); M = loads(raw)['mission']; dic = loads(z.read('l10n/DEFAULT/dictionary').decode('utf-8'))['dictionary']; names = z.namelist(); bad = z.testzip()
    G = {}
    for side, c in M['coalition'].items():
        for country in (c.get('country') or {}).values():
            for kind in ('plane', 'vehicle', 'helicopter', 'ship', 'static'):
                for g in ((country.get(kind) or {}).get('group') or {}).values(): G[g['name']] = (kind, country['name'], g)
    return M, raw, dic, names, bad, G


pts = lambda g: [g['route']['points'][k] for k in sorted(g['route']['points'])]
def tasks(p): return [t['id'] for t in ((p.get('task') or {}).get('params') or {}).get('tasks', {}).values()]
def shape(ship, air):
    """what must equal the server mission: ship track and the aircraft's start, route, fuel, tasks"""
    su, au = ship['units'][1], air['units'][1]; r = lambda x: round(x, 2)
    f = lambda p: (p['type'], p['action'], r(p['x']), r(p['y']), r(p['alt']), p['alt_type'], r(p['speed']), p.get('linkUnit') == su['unitId'], p.get('helipadId') == su['unitId'], tasks(p))
    return dict(ship=(su['type'], r(su['heading']), [(r(p['x']), r(p['y']), r(p['speed'])) for p in pts(ship)]), route=[f(p) for p in pts(air)],
                air=(air['task'], air.get('start_time', 0), au['skill'], au['payload']['fuel'], au.get('livery_id'), au.get('parking'), r(au['x']), r(au['y'])))


def flat(x): return [z for y in (x.values() if isinstance(x, dict) else x) for z in flat(y)] if isinstance(x, (dict, list, tuple)) else [x]


R = read(REF); want = shape(R[5]['CTL CVN'][2], R[5]['GROUND N'][2]); Rw = R[0]['weather']
print(f'reference {REF.name}  sha256 {hashlib.sha256(REF.read_bytes()).hexdigest()}  aircraft {R[5]["GROUND N"][2]["units"][1]["type"]}')
RW = pts(read(REF.with_name('224_MQ25ServerTest_r4runway_v0.2.miz'))[5]['GROUND N'][2]); xy = lambda p: (round(p['x'], 1), round(p['y'], 1), p['alt'], round(p['speed'], 1))
for F, typ in (('224_DeckWatch_T_mq25f.miz', 'V224_MQ25F'), ('224_DeckWatch_L_mq25f.miz', 'V224_MQ25F'), ('224_DeckWatch_L_mq25g.miz', 'V224_MQ25G'), ('224_DeckWatch_F_mq25f.miz', 'V224_MQ25F'), ('224_DeckWatch_G_mq25g.miz', 'V224_MQ25G'),
               ('224_DeckWatch_H_mq25h.miz', 'V224_MQ25H'), ('224_DeckWatch_J_mq25j.miz', 'V224_MQ25J')):
    M, raw, dic, names, bad, G = read(K / F); print(f'{F}  {(K / F).stat().st_size} B  sha256 {hashlib.sha256((K / F).read_bytes()).hexdigest()}')
    check(bad is None and M['theatre'] == 'MarianaIslands' and M['start_time'] == 11 * 3600, f"zip sound, {M['theatre']}, 11:00")
    check(not any(n.endswith('.lua') for n in names) and not M.get('trigrules') and not (M.get('trig') or {}).get('actions'), 'no scripts, no triggers')
    check({n: (g[0], len(g[2]['units'])) for n, g in G.items()} == {'CVN-71': ('ship', 1), 'MQ-25': ('plane', 1), 'PLAYER': ('plane', 1)}, f'one ship, one MQ-25, one player: {sorted(G)}')
    w = M['weather']['wind']; check(all(w[k]['speed'] == 0 for k in ('atGround', 'at2000', 'at8000')) and M['weather'] == Rw, 'no wind; the whole weather table equals the server mission')
    ship, air = G['CVN-71'][2], G['MQ-25'][2]; got = shape(ship, air); u = air['units'][1]
    L = '_L_' in F; near = L or typ[-1] in 'HJ'; a, l = pts(air)[0], pts(air)[-1]
    T = '_T_' in F
    if T:
        st = pts(ship)[0]; hd = math.radians(238.6); dx, dy = a['x'] - st['x'], a['y'] - st['y']; ahead, right = dx * math.cos(hd) + dy * math.sin(hd), -dx * math.sin(hd) + dy * math.cos(hd)
        check(got['ship'] == want['ship'], 'ship type, position, track and speed: equal to the server mission')
        check((a['type'], a['action'], a['alt'], a['alt_type']) == ('Turning Point', 'Turning Point', 243, 'BARO') and abs(ahead + 8000) < 1 and abs(right) < 1 and abs(a['speed'] - 128.6) < .1 and abs(math.degrees(u['heading']) - 238.6) < .1 and u['alt'] == 243, f"air start {-ahead / 1000:.1f} km astern, {abs(right):.0f} m off the axis, {a['alt']} m, {a['speed']:.1f} m/s true, heading {math.degrees(u['heading']):.1f}")
        check(len(pts(air)) == 2 and got['route'][-1] == want['route'][-1] and 'Tanker' not in tasks(a) and got['air'][:3] == want['air'][:3], 'one leg: the landing point on the ship equals the server mission\'s; same task, skill, start at 0 s')
    elif near:
        s0, r0 = pts(ship)[0], pts(R[5]['CTL CVN'][2])[0]; dx, dy = s0['x'] - r0['x'], s0['y'] - r0['y']
        mv = lambda g, o: {**g, 'ship': (*g['ship'][:2], [(round(x - o[0], 1), round(y - o[1], 1), v) for x, y, v in g['ship'][2]]), 'route': [(*p[:2], round(p[2] - o[0], 1), round(p[3] - o[1], 1), *p[4:]) for p in g['route'][:1 if L else None]],
                           'air': (*g['air'][:6], round(g['air'][6] - o[0], 1), round(g['air'][7] - o[1], 1))}
        A, B = mv(got, (dx, dy)), mv(want, (0, 0)); bad_ = [(p, q) for p, q in zip(flat(A), flat(B)) if not (abs(p - q) <= .11 if isinstance(p, float) and isinstance(q, float) else p == q)]
        check(len(flat(A)) == len(flat(B)) and not bad_, f'ship type, track and speed, deck start, {"" if L else "whole route,"} fuel, tasks, livery: equal to the server mission, all moved by ({dx / 1000:.1f}, {dy / 1000:.1f}) km (0.1 m)' + (f' {bad_}' if bad_ else ''))
        if L: check([xy(p) for p in pts(air)[2:4]] == [xy(p) for p in RW[3:5]] and l['type'] == 'Land' == RW[-1]['type'] and l['airdromeId'] == RW[-1]['airdromeId'] == 6 and l.get('linkUnit') is None and l.get('helipadId') is None and len(pts(air)) == 5,
              'last two points and the landing at Andersen: equal to the server runway mission; no landing on the ship')
        if L: leg = [math.dist((p['x'], p['y']), (q['x'], q['y'])) / 1000 for p, q in zip(pts(air), pts(air)[1:4])]; check(max(leg) < 60, f'legs {[round(x, 1) for x in leg]} km, {sum(leg) / 400 * 60:.0f} min at 400 km/h')
        land = [math.dist((p['x'], p['y']), (x, y)) / 1000 for p in pts(air)[1:-1] for x, y in ((-24, -78), (15471, 6727), (-5023, -16869))]
        if not L: check(min(land) > 25, f'every pattern point is {min(land):.0f} km or more from the airfields on Guam')
    else:
      for k in want: check(got[k] == want[k], f'{k}: equal to the server mission' + ('' if got[k] == want[k] else f'\n     {got[k]}\n     {want[k]}'))
    if not T: check(ship['units'][1]['type'] == 'CVN_71' and (a['type'], a['action']) == ('TakeOffParking', 'From Parking Area') and got['route'][0][7] and (L or l['type'] == 'Land' and got['route'][-1][8]), f"deck start {a['type']}{'' if L else ' and landing both'} on {ship['units'][1]['type']}; {round(ship['units'][1]['heading'] * 57.29578, 1)} deg, {pts(ship)[0]['speed'] / .514444:.1f} kt")
    check(u['type'] == typ and u['livery_id'] == 'navy_tps' and u['payload']['fuel'] == (3200 if T else 3500), f"{u['type']}, livery {u['livery_id']}, 9,000 + {u['payload']['fuel']} kg")
    check(sorted(set(re.findall(r'V224_\w+', raw))) == [typ] and f"drone{{ name = '{typ}'," in (K / typ / 'entry.lua').read_text() and (K / typ / 'Liveries' / typ / 'navy_tps' / 'description.lua').is_file(), f'no other V224 name in the mission; the mod folder declares {typ} with that livery')
    e = (K / typ / 'entry.lua').read_text(); check(all(x in e for x in ('"AircraftCarrier With Catapult"', '"AircraftCarrier With Arresting Gear"', 'LaunchBar = {')), f'{typ} has the catapult and arresting-gear categories and the launch bar')
    p = G['PLAYER'][2]; q = p['units'][1]; d = math.dist((q['x'], q['y']), (ship['units'][1]['x'], ship['units'][1]['y']))
    check(q['type'] == 'FA-18C_hornet' and q['skill'] == 'Player' and pts(p)[0]['type'] == 'TakeOffParking' and pts(p)[0].get('linkUnit') is None and SLOTS[int(q['parking'])] == '65', f"player: {q['type']}, cold at Andersen spot 65, {d / 1000:.0f} km from the ship")
    check([n for n, g in G.items() if g[2]['units'][1].get('skill') in ('Player', 'Client')] == ['PLAYER'], 'only one player seat')
    b = dic.get(M['descriptionText'], M['descriptionText']); check(typ in b and len(b.splitlines()) == 2, 'briefing:\n         ' + b.replace('\n', '\n         '))
    norm.append((got, M['weather']))
check(norm[1] == norm[2] and norm[3] == norm[4] and norm[5] == norm[6], 'each pair of missions: the same mission but for the type')
print('RESULT', 'PASS' if ok else 'FAIL'); sys.exit(not ok)
