# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Reads 224_MQ25ServerTest_carrierctl_v0.1.miz back and checks it. Run with python."""
import sys, zipfile, math, hashlib
from pathlib import Path
from dcs.lua.parse import loads

K = Path(__file__).resolve().parent
F = K / (sys.argv[1] if len(sys.argv) > 1 else '224_MQ25ServerTest_carrierctl_v0.1.miz')
SOLO = 's3bsolo' in F.name
ok = True


def check(cond, msg):
    global ok
    print(('  ok   ' if cond else '  FAIL ') + msg)
    ok = ok and bool(cond)


with zipfile.ZipFile(F) as z:
    names = z.namelist()
    mission = loads(z.read('mission').decode('utf-8'))['mission']
print(F.name, 'sha256', hashlib.sha256(F.read_bytes()).hexdigest())
groups, units = {}, {}
for side, c in mission['coalition'].items():
    for country in (c.get('country') or {}).values():
        for kind in ('plane', 'vehicle', 'helicopter', 'ship', 'static'):
            for g in ((country.get(kind) or {}).get('group') or {}).values():
                groups[g['name']] = (kind, g)
                for u in g['units'].values():
                    units[u['name']] = u
check(mission['theatre'] == 'MarianaIslands', f"theatre {mission['theatre']}")
check(not any(n.endswith('.lua') for n in names), 'no scripts in the .miz')
check(not mission.get('trigrules') and not (mission.get('trig') or {}).get('actions'), 'no triggers')
check(sorted(groups) == (['CTL CVN', 'GROUND N', 'HOSEGROUNDSCAN1'] if SOLO else ['CTL CVN', 'GROUND N', 'GROUND S', 'HOSEGROUNDSCAN1']), f'groups {sorted(groups)}')
check(groups['HOSEGROUNDSCAN1'][0] == 'vehicle' and groups['GROUND N'][0] == 'plane', 'loader gate: marker group is a vehicle group, GROUND N a plane group')
check(not any(u.get('skill') in ('Client', 'Player') for u in units.values()), 'no player / client slots')
w = mission['weather']['wind']
check(all(w[k]['speed'] == 0 for k in ('atGround', 'at2000', 'at8000')), f"no wind: {[w[k]['speed'] for k in ('atGround', 'at2000', 'at8000')]}")
ship = units['CTL CVN']
sg = groups['CTL CVN'][1]
sp = [sg['route']['points'][k] for k in sorted(sg['route']['points'])]
check(ship['type'] == 'CVN_71', f"ship type {ship['type']} (the squadron mission's carrier)")
leg = math.hypot(sp[-1]['x'] - sp[0]['x'], sp[-1]['y'] - sp[0]['y'])
brg = math.degrees(math.atan2(sp[-1]['y'] - sp[0]['y'], sp[-1]['x'] - sp[0]['x'])) % 360
check(abs(math.degrees(ship['heading']) - 238.6) < 0.1 and abs(brg - 238.6) < 0.1, f"ship heading {math.degrees(ship['heading']):.1f}, route bearing {brg:.1f}")
check(all(abs(p['speed'] - 12.861) < 0.01 for p in sp), f"ship speed {[round(p['speed'], 2) for p in sp]} m/s = 25 kt")
check(leg / 12.861 > 4 * 3600, f'ship leg {leg / 1000:.0f} km = {leg / 12.861 / 3600:.1f} h')
for name, typ, tsk, delay in ((('GROUND N', 'S-3B Tanker', 'Refueling', 0),) if SOLO else (('GROUND N', 'C2A_Greyhound', 'Transport', 0), ('GROUND S', 'S-3B Tanker', 'Refueling', 240))):
    u, g = units[name], groups[name][1]
    pts = [g['route']['points'][k] for k in sorted(g['route']['points'])]
    p0, pl, mid = pts[0], pts[-1], pts[1:-1]
    check(u['type'] == typ and u['skill'] == 'High' and len(g['units']) == 1, f"{name} = one AI {u['type']}, skill {u['skill']}")
    check(g['task'] == tsk and g.get('start_time', 0) == delay, f"{name} task {g['task']}, starts at {g.get('start_time', 0)} s")
    check(abs(u['payload']['fuel'] - 4000) < 1, f"{name} fuel {u['payload']['fuel']} kg")
    check(p0['type'] == 'TakeOffParking' and p0['action'] == 'From Parking Area' and p0.get('linkUnit') == ship['unitId'] and p0.get('helipadId') == ship['unitId'],
          f"{name} start: {p0['type']} / {p0['action']} on unit {p0.get('linkUnit')} (ship unit {ship['unitId']})")
    check(pl['type'] == 'Land' and pl.get('linkUnit') == ship['unitId'] and pl.get('helipadId') == ship['unitId'], f"{name} last point: {pl['type']} on unit {pl.get('linkUnit')}")
    check(len(mid) == 4 and all(abs(p['alt'] - 1500) < 1 and abs(p['speed'] - 400 / 3.6) < 0.1 for p in mid), f"{name} pattern: {len(mid)} points at {[round(p['alt']) for p in mid]} m, {round(mid[0]['speed'] * 3.6)} km/h")
    # along-track / cross-track of each pattern point relative to the ship's start and heading
    h = math.radians(238.6)
    rel = [((p['x'] - sp[0]['x']) * math.cos(h) + (p['y'] - sp[0]['y']) * math.sin(h), -(p['x'] - sp[0]['x']) * math.sin(h) + (p['y'] - sp[0]['y']) * math.cos(h)) for p in mid]
    check([round(a / 1000) for a, b in rel] == [25, 25, -5, -5] and [round(b / 1000) for a, b in rel] == [0, -9, -9, 0],
          f"{name} pattern from the ship's start (km ahead, km to starboard): {[(round(a / 1000, 1), round(b / 1000, 1)) for a, b in rel]}")
    tk = [t['id'] for p in pts for t in ((p.get('task') or {}).get('params') or {}).get('tasks', {}).values()]
    check('Tanker' not in tk and 'Orbit' not in tk, f'{name} plain route, no tanker / orbit task: {tk}')
print('RESULT', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
