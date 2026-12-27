# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""224_MQ25ServerTest_carrierctl 0.1 - carrier control run (2026-12-23, MQ-25 server-tests session).
Run with python build_carrierctl.py

Question: does a Lua-only community aircraft take a cat shot and a trap at all, and what do the hook / launch bar arguments do?
Nobody flies. Two AI aircraft cold-start on the deck of a CVN_71 (the carrier type of the squadron's 224_CVN_Ops mission),
launch, fly one wide pattern at 1,500 m and 400 km/h (the run 7 pattern, stretched for a moving ship) and are told to land
on the ship.
  GROUND N  AI C2A_Greyhound (Military Aircraft Mod, already on the server), task Transport
  GROUND S  AI stock S-3B Tanker, same route, starts 240 s later (second control; it has the arresting-gear category)
Same aircraft, fuel (4,000 kg), skill, task set-up and start offset as run 7 (hose kit build_flightscan.py), so the deck numbers
can be read against the runway numbers. No wind: the ship makes its own 25 kt over the deck, straight down the bow.
Ship position and heading = the squadron mission's (TDR in 224_CVN_Ops_v1.12: Marianas, heading 238.6).
Marker group MARKER + group GROUND N = the gate of the loader hook already on the server (hose kit, probe 4 loader r2);
the file it loads for this run is mqscan_chunk.lua. No player slots, no scripts in the mission."""
import math
from pathlib import Path
import dcs
from dcs import mapping, task, vehicles, planes, ships
from dcs.mission import StartType
from dcs.point import MovingPoint, PointAction, PointProperties
K = Path(__file__).resolve().parent
import sys
# variants: (file name, [(unit name, class key, fuel kg, start delay s, group task or None)])
VARIANTS = {
    'carrierctl': ('224_MQ25ServerTest_carrierctl_v0.1.miz', [('GROUND N', 'C2A', 4000, 0, 'Transport'), ('GROUND S', 'S3B', 4000, 240, None)]),   # run 9
    # one stock S-3B alone (asked by the remodel session after run 9: a stock trap next to the community one, nothing parked beside the landing area)
    's3bsolo': ('224_MQ25ServerTest_s3bsolo_v0.1.miz', [('GROUND N', 'S3B', 4000, 0, None)]),
    # R4 deck run 1 (remodel session 2026-12-23 11:47): V224_MQ25C at 12.5 t does the whole cycle; V224_MQ25CH (half take-off flaps) at 12.5 t
    # only LAUNCHES, 240 s later, then flies 60 km ahead and orbits: one aircraft per recovery (run 9 lost the S-3B to a parked aircraft).
    'r4deck': ('224_MQ25ServerTest_r4deck_v0.1.miz', [('GROUND N', 'MQC', 3500, 0, None), ('GROUND S', 'MQCH', 3500, 240, None, 'away')]),
    # R4 heavy launch: V224_MQ25C at full fuel (15.8 t), launch only, then away and orbit. Fly only if the 12.5 t launch sank less than 1.5 m.
    # the same two with the R5 types (hook in a belly bay): D traps, DH launches only
    'r5deck': ('224_MQ25ServerTest_r5deck_v0.1.miz', [('GROUND N', 'MQD', 3500, 0, None), ('GROUND S', 'MQDH', 3500, 240, None, 'away')]),
    'r5heavy': ('224_MQ25ServerTest_r5heavy_v0.1.miz', [('GROUND N', 'MQD', 6800, 0, None, 'away')]),
    # hang-fix types (remodel session 13:47): G = R5 + hang fix, H = G + bank_angle_max 45, J = H + speed brake. One aircraft per recovery.
    'hdeck': ('224_MQ25ServerTest_hdeck_v0.1.miz', [('GROUND N', 'MQH', 3500, 0, None)]),
    'jdeck': ('224_MQ25ServerTest_jdeck_v0.1.miz', [('GROUND N', 'MQJ', 3500, 0, None)]),
    'gdeck': ('224_MQ25ServerTest_gdeck_v0.1.miz', [('GROUND N', 'MQG', 3500, 0, None)]),
    # run 15: H at 14.0 t does the whole cycle; H at 15.8 t launches only, 240 s later (bow sink at full fuel)
    'hdeck2': ('224_MQ25ServerTest_hdeck_v0.2.miz', [('GROUND N', 'MQH', 5000, 0, None), ('GROUND S', 'MQH', 6800, 240, None, 'away')]),
    # R6 test types (remodel session 15:33): K = R6 model + H definition + net_animation; KJ = K + speed brake. Raised hook: the trap is the test.
    'kdeck': ('224_MQ25ServerTest_kdeck_v0.1.miz', [('GROUND N', 'MQK', 3500, 0, None)]),
    'kdeck2': ('224_MQ25ServerTest_kdeck_v0.2.miz', [('GROUND N', 'MQK', 5000, 0, None), ('GROUND S', 'MQK', 6800, 240, None, 'away')]),
    'kjdeck': ('224_MQ25ServerTest_kjdeck_v0.1.miz', [('GROUND N', 'MQKJ', 3500, 0, None)]),
    # R7 (moving surfaces; remodel session 15:57): M = R7 model + speed brake (KJ's Lua), MN = R7 model, brake off (K's Lua)
    'mdeck': ('224_MQ25ServerTest_mdeck_v0.1.miz', [('GROUND N', 'MQM', 3500, 0, None)]),
    'mdeck2': ('224_MQ25ServerTest_mdeck_v0.2.miz', [('GROUND N', 'MQM', 5000, 0, None)]),   # M at 14.0 t, alone
    'mdeck3': ('224_MQ25ServerTest_mdeck_v0.3.miz', [('GROUND N', 'MQM', 4000, 0, None)]),   # M at 13.0 t, alone
    'kjdeck2': ('224_MQ25ServerTest_kjdeck_v0.2.miz', [('GROUND N', 'MQKJ', 5000, 0, None)]),  # KJ at 14.0 t, alone (fallback release pair)
    'kdeck3': ('224_MQ25ServerTest_kdeck_v0.3.miz', [('GROUND N', 'MQK', 5000, 0, None)]),    # K at 14.0 t, alone, flown to the end (run 19's failure)
    'mndeck': ('224_MQ25ServerTest_mndeck_v0.1.miz', [('GROUND N', 'MQMN', 3500, 0, None)]),
    'hheavy': ('224_MQ25ServerTest_hheavy_v0.1.miz', [('GROUND N', 'MQH', 6800, 0, None, 'away')]),
    'r4heavy': ('224_MQ25ServerTest_r4heavy_v0.1.miz', [('GROUND N', 'MQC', 6800, 0, None, 'away')]),
}
VARIANT = sys.argv[1] if len(sys.argv) > 1 else 'carrierctl'
OUT = K / VARIANTS[VARIANT][0]
MARKER = 'HOSEGROUNDSCAN1'
SHIP = 'CTL CVN'
SHIP_X, SHIP_Y, SHIP_HDG, SHIP_KT = 7908.0, 253775.0, 238.6, 25.0
ALT, KMH = 1500, 400


class C2A_Greyhound(planes.S_3B_Tanker):
    id = 'C2A_Greyhound'
    width, length, height = 24.6, 17.3, 4.85           # the mod's wing_span / length
    fuel_max = 5624                                      # the mod's M_fuel_max


class V224_MQ25C(planes.S_3B_Tanker):
    id = 'V224_MQ25C'
    width, length, height = 22.9, 15.5, 3.0            # the entry's span / length / height, as the hose kit's builders
    fuel_max = 6800


class V224_MQ25CH(V224_MQ25C):
    id = 'V224_MQ25CH'


def route_away(g, s0, hdg):
    p1 = s0.point_from_heading(hdg - 20, 60000)         # off to port of the ship's track, 60 km out: never near the pattern or the ship
    wp = g.add_waypoint(p1, ALT, KMH)
    wp.tasks.append(task.OrbitAction(ALT, KMH, task.OrbitAction.OrbitPattern.Circle))


def route(g, s0, hdg, ship_unit):
    p1 = s0.point_from_heading(hdg, 25000)              # ahead of the ship at launch (it has moved about 6 km by then)
    p2 = p1.point_from_heading(hdg - 90, 9000)
    p3 = p2.point_from_heading(hdg + 180, 30000)
    p4 = p3.point_from_heading(hdg + 90, 9000)          # on the ship's track, about 20 km astern of it by then
    for p in (p1, p2, p3, p4):
        g.add_waypoint(p, ALT, KMH)
    mp = MovingPoint(ship_unit.position)
    mp.type = 'Land'
    mp.action = PointAction.Landing
    mp.helipad_id = ship_unit.id
    mp.link_unit = ship_unit.id
    mp.alt = 0
    mp.speed = 0
    mp.ETA_locked = False
    mp.properties = PointProperties()
    g.add_point(mp)


def build(out):
    m = dcs.Mission(terrain=dcs.terrain.MarianaIslands())
    usa = m.country('USA')
    ap = m.terrain.airports['Andersen AFB']
    P = lambda x, y: mapping.Point(x, y, m.terrain)
    m.vehicle_group_platoon(usa, MARKER, [vehicles.Unarmed.M_818] * 3, P(ap.position.x + 300, ap.position.y + 300))
    s0 = P(SHIP_X, SHIP_Y)
    sg = m.ship_group(usa, SHIP, ships.CVN_71, s0, heading=SHIP_HDG)
    sg.units[0].name = SHIP
    sg.points[0].speed = SHIP_KT * 0.514444
    sg.add_waypoint(s0.point_from_heading(SHIP_HDG, 250000), SHIP_KT * 1.852)     # 250 km straight ahead: 5 hours at 25 kt
    out_info = []
    CLS = {'C2A': C2A_Greyhound, 'S3B': planes.S_3B_Tanker, 'MQC': V224_MQ25C, 'MQCH': V224_MQ25CH,
           'MQD': type('V224_MQ25D', (V224_MQ25C,), {'id': 'V224_MQ25D'}), 'MQDH': type('V224_MQ25DH', (V224_MQ25C,), {'id': 'V224_MQ25DH'}),
           'MQG': type('V224_MQ25G', (V224_MQ25C,), {'id': 'V224_MQ25G'}), 'MQH': type('V224_MQ25H', (V224_MQ25C,), {'id': 'V224_MQ25H'}), 'MQJ': type('V224_MQ25J', (V224_MQ25C,), {'id': 'V224_MQ25J'}),
           'MQK': type('V224_MQ25K', (V224_MQ25C,), {'id': 'V224_MQ25K'}), 'MQKJ': type('V224_MQ25KJ', (V224_MQ25C,), {'id': 'V224_MQ25KJ'}),
           'MQM': type('V224_MQ25M', (V224_MQ25C,), {'id': 'V224_MQ25M'}), 'MQMN': type('V224_MQ25MN', (V224_MQ25C,), {'id': 'V224_MQ25MN'})}
    for row in VARIANTS[VARIANT][1]:
        name, ck, fuel, delay, tsk = row[:5]
        away = len(row) > 5 and row[5] == 'away'
        cls = CLS[ck]
        g = m.flight_group_from_unit(usa, name, cls, sg, maintask=task.Refueling, start_type=StartType.Cold, group_size=1)
        u = g.units[0]
        u.name = name
        u.fuel = fuel
        u.skill = dcs.unit.Skill.High
        if ck.startswith('MQ'):
            u.livery_id = 'navy_tps'                    # remodel session 12-23: the owner's PC has an older MQ-25 with the same texture names; name the paint
        g.points[0].tasks = [t for t in g.points[0].tasks if getattr(t, 'id', getattr(t, 'Id', None)) not in ('Tanker',)]   # a plain route
        if tsk:
            g.task = tsk
        if delay:
            g.start_time = delay
        if away:
            route_away(g, s0, SHIP_HDG)
        else:
            route(g, s0, SHIP_HDG, sg.units[0])
        out_info.append((name, cls.id, g.task, fuel, getattr(g, 'start_time', 0), 'launch only, then away and orbit' if away else 'launch, pattern, land on the ship'))
    m.set_description_text('MQ-25 SERVER TEST ' + VARIANT + ' 0.1 (carrier control run): AI aircraft (' + ', '.join(r[0] + ' = ' + CLS[r[1]].id for r in VARIANTS[VARIANT][1]) + ') '
                           'start up on the deck of CVN-71, launch, fly one wide pattern at 1,500 m '
                           'and are told to land on the ship. Nobody needs to fly: a read-only server logger writes speed, attitude, position '
                           'relative to the ship, hook, launch bar, struts and wing fold (dcs.log tag HGS).')
    m.start_time = m.start_time.replace(hour=11, minute=0)
    if VARIANT not in ('carrierctl', 'laweights'):      # runs 9 and 10 flew without it
        m.groundControl.blue_observer = 2               # two unit-less observer seats (owner asked 2026-12-23 12:1x to watch); no slot aircraft, nothing the AI can see
    m.save(str(out))
    print('saved', out)
    for i in out_info:
        print(' ', i)
    print('  ship', SHIP, ships.CVN_71.id, 'at', SHIP_X, SHIP_Y, 'heading', SHIP_HDG, 'speed kt', SHIP_KT)
    print('  wind at ground/2000/8000:', m.weather.wind_at_ground.speed, m.weather.wind_at_2000.speed, m.weather.wind_at_8000.speed)


build(OUT)
