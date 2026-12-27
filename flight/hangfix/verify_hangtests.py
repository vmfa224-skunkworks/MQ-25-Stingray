# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Reads the hang-test missions back and checks them (method: servertest/verify_carrierctl.py). python verify_hangtests.py"""
import csv, hashlib, math, re, sys, zipfile
from pathlib import Path
import dcs
from dcs.lua.parse import loads

K = Path(__file__).resolve().parent; ok = True; seen = {}
AP = dcs.terrain.MarianaIslands().airports['Andersen AFB']; SLOTS = {s.crossroad_idx: s for s in AP.parking_slots}
h = math.radians(66.4); TD = (10602.4, 13251.7)
rel = lambda x, y: ((x - TD[0]) * math.cos(h) + (y - TD[1]) * math.sin(h), -(x - TD[0]) * math.sin(h) + (y - TD[1]) * math.cos(h))       # along the runway, to the right of it


def check(c, msg):
    global ok
    print(('  ok   ' if c else '  FAIL ') + msg); ok = ok and bool(c)


for F, typ, livery, td in (('224_HangTest_A_control.miz', 'S-3B Tanker', None, 90), ('224_HangTest_B_mq25f.miz', 'V224_MQ25F', 'navy_tps', 90),
                           ('224_HangTest_C_mq25g.miz', 'V224_MQ25G', 'navy_tps', 440), ('224_HangTest_B2_mq25f.miz', 'V224_MQ25F', 'navy_tps', 440), ('224_HangTest_C2_mq25g.miz', 'V224_MQ25G', 'navy_tps', 440)):
    with zipfile.ZipFile(K / F) as z:
        names = z.namelist(); raw = z.read('mission').decode('utf-8'); M = loads(raw)['mission']; dic = loads(z.read('l10n/DEFAULT/dictionary').decode('utf-8'))['dictionary']; crc = z.testzip(); lua = {n: z.read(n) for n in names if n.endswith('.lua')}
    print(f'{F}  {(K / F).stat().st_size} B  sha256 {hashlib.sha256((K / F).read_bytes()).hexdigest()}')
    G = {}
    for side, c in M['coalition'].items():
        for country in (c.get('country') or {}).values():
            for kind in ('plane', 'vehicle', 'helicopter', 'ship', 'static'):
                for g in ((country.get(kind) or {}).get('group') or {}).values(): G[g['name']] = (side, country['name'], kind, g)
    pts = lambda n: [G[n][3]['route']['points'][k] for k in sorted(G[n][3]['route']['points'])]; unit = lambda n: G[n][3]['units'][1]
    check(crc is None and M['theatre'] == 'MarianaIslands', f"zip sound, theatre {M['theatre']}")
    if '_C2_' in F:
        tr = M['trigrules']; acts = [a for t in tr.values() for a in t['actions'].values()]; src = (K / 'hangtest_log.lua').read_bytes()
        check(list(lua) == ['l10n/DEFAULT/hangtest_log.lua'] and list(lua.values()) == [src], 'one script, byte-identical to hangtest_log.lua')
        key = acts[0].get('file') if acts else None; res = loads(zipfile.ZipFile(K / F).read('l10n/DEFAULT/mapResource').decode())['mapResource']
        check(len(tr) == 1 and list(tr.values())[0]['predicate'] == 'triggerStart' and len(acts) == 1 and acts[0]['predicate'] == 'a_do_script_file' and res.get(key) == 'hangtest_log.lua', 'one mission-start trigger, one action: it runs that script')
        check(all(f"'{n}'" in src.decode() for n in ('FINAL', 'TAKEOFF', F[:-4])), 'the script names both aircraft and this mission as they are here')
    else: check(not lua and not M.get('trigrules') and not (M.get('trig') or {}).get('actions'), 'no scripts, no triggers')
    check(sorted(G) == ['FINAL', 'PLAYER', 'TAKEOFF'] and all(v[2] == 'plane' and v[1] == 'USA' and len(v[3]['units']) == 1 for v in G.values()), f'three single USA aircraft: {sorted(G)}')
    w = M['weather']['wind']; check(all(w[k]['speed'] == 0 for k in ('atGround', 'at2000', 'at8000')), 'no wind'); check(M['start_time'] == 11 * 3600, 'starts 11:00')
    for n, delay in (('FINAL', 0), ('TAKEOFF', td)):
        u = unit(n); tk = [t['id'] for p in pts(n) for t in ((p.get('task') or {}).get('params') or {}).get('tasks', {}).values()]
        check(u['type'] == typ and u['skill'] == 'High' and u.get('livery_id') in ((livery,) if livery else (None, '')), f"{n}: AI {u['type']}, livery {u.get('livery_id') or 'none named'}")
        check(G[n][3].get('start_time', 0) == delay and not G[n][3].get('lateActivation') and not G[n][3].get('uncontrolled') and abs(u['payload']['fuel'] - 4000) < 1 and 'Tanker' not in tk, f'{n}: starts at {delay} s, 4,000 kg fuel, tasks {tk}')
    p, m, l = pts('FINAL'); a, b = rel(p['x'], p['y'])
    check(abs(a + 12000) < 1 and abs(b) < 1 and p['alt'] == 610 and p['alt_type'] == 'BARO' and abs(math.degrees(unit('FINAL')['heading']) - 66.4) < .1, f"FINAL: air start {-a / 1000:.1f} km before touchdown, {b:.0f} m off the centerline, {p['alt']} m above sea level, heading {math.degrees(unit('FINAL')['heading']):.1f}, {p['speed']:.0f} m/s")
    c, e = rel(m['x'], m['y']); check(abs(c + 9500) < 1 and abs(e) < 1 and m['alt'] == 610 and abs(m['speed'] - 75) < .1, f"FINAL: one point {-c / 1000:.1f} km before touchdown, {abs(e):.0f} m off the centerline, {m['alt']} m")
    check(abs(unit('FINAL')['x'] - p['x']) < 1 and abs(unit('FINAL')['alt'] - 610) < 1 and l['type'] == 'Land' and l['airdromeId'] == AP.id == 6, f"FINAL: then {l['type']} at airdrome {l['airdromeId']} (Andersen)")
    t = pts('TAKEOFF'); spot = SLOTS[int(unit('TAKEOFF')['parking'])].slot_name if td == 440 else None
    check((t[0]['type'], t[0]['action'], spot) == (('TakeOff', 'From Runway', None) if td == 90 else ('TakeOffParking', 'From Parking Area', '01')) and t[0]['airdromeId'] == 6 and [round(rel(q['x'], q['y'])[0] / 1000) for q in t[1:]] == [12, 40], f"TAKEOFF: {t[0]['type']} / {t[0]['action']}{f' spot {spot}' if spot else ''}, then 12 and 40 km straight out, {[round(q['alt']) for q in t[1:]]} m")
    u, q = unit('PLAYER'), pts('PLAYER')[0]; s = SLOTS[int(u['parking'])]; a, b = rel(s.position.x, s.position.y)
    check([n for n in G if unit(n)['skill'] in ('Player', 'Client')] == ['PLAYER'] and u['skill'] == 'Player' and u['type'] == 'FA-18C_hornet', f"PLAYER: {u['type']}, the only player seat")
    check(q['type'] == 'TakeOffParking' and q['action'] == 'From Parking Area' and s.slot_name == '65' and abs(b) > 700, f'PLAYER: cold at parking spot {s.slot_name}, {abs(b):.0f} m beside the runway line')
    brief = dic.get(M['descriptionText'], M['descriptionText']); check(len(brief.splitlines()) == 2, 'briefing: ' + ' | '.join(brief.splitlines()))
    ours = sorted(set(re.findall(r'V224_\w+', raw))); check(ours == ([typ] if livery else []), f'V224 names anywhere in the mission: {ours or "none"}')
    if livery: check(f"drone{{ name = '{typ}'," in (K / typ / 'entry.lua').read_text() and (K / typ / 'Liveries' / typ / livery / 'description.lua').is_file(), f'mod folder declares {typ} and has its livery {livery}')
    seen[F] = {n: (G[n][3]['route'], G[n][3].get('start_time'), {k: v for k, v in unit(n).items() if k not in ('type', 'livery_id', 'payload', 'unitId', 'callsign', 'onboard_num')}) for n in G}
A, B, C, B2, C2 = seen.values()
def norm(x): return re.sub(r"V224_MQ25[FG]|S-3B Tanker", 'TYPE', repr(x))
check(norm(A) == norm(B), 'A and B: same routes, times, positions, speeds and player; only the aircraft type and livery differ')
check(norm(C) == norm(B2), 'C and B2: same in everything but the type')
def whole(f):
    with zipfile.ZipFile(K / f) as z: m = loads(z.read('mission').decode())['mission']
    for k in ('trig', 'trigrules', 'descriptionText', 'sortie', 'maxDictId'): m.pop(k, None)
    return re.sub(r"'onboard_num': '\d+'", '', repr(m))
check(norm(C) == norm(C2) and whole('224_HangTest_C_mq25g.miz') == whole('224_HangTest_C2_mq25g.miz'), 'C2 = C: the whole mission table is equal but for the trigger (and its id counter), briefing, title and the random tail numbers')
print('RESULT', 'PASS' if ok else 'FAIL'); sys.exit(not ok)
