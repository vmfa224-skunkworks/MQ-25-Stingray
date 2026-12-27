# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Single-player deck missions to WATCH our MQ-25 launch and trap (2026-12-23). Run with python build_deckwatch.py [T LF LG F G H J]   (default T)
224_DeckWatch_T_* = TRAP ONLY: air start astern of the ship, copying run 12's second pass (t = 1298: 8.0 km astern, 126 m/s indicated = 128.6 true, 243 m, 12.18 t), which
trapped 289 s later. Ship at the server position, where that trap was flown.
224_DeckWatch_L_* = LAUNCH ONLY, then a landing at Andersen (his PC has shown that landing in hang test B). F and G below = the full cycle with the trap: NOT TO FLY YET, the first
recovery in run 12 failed. L has the same deck start, fuel, heading and speed; only the ship starts 50 km north-west of Andersen instead of 240 km south-west, because the flight home
would take 36 min at 400 km/h. The last two points before the landing are those of the server's runway runs (servertest/build_laweights.py route()).
Owner: "i want to see it launch and land on a carrier now." 224_DeckWatch_F_mq25f = V224_MQ25F (no lights), 224_DeckWatch_G_mq25g = V224_MQ25G (lights on).
Ship, deck start, fuel, tasks and route are copied from servertest/build_carrierctl.py, variant r5deck, GROUND N (= run 9's arrangement, in which the C-2A launched and
trapped): CVN_71, Marianas, heading 238.6, 25 kt, no wind. Times in the briefing: server run 12, V224_MQ25D (R5) on this same route,
read from its partial log at 13:35 while it was still flying. One aircraft only (run 9: the second one hit the first, parked beside the landing area).
Player: F/A-18C, cold, Andersen spot 65, about 240 km from the ship. He watches with F2, which does not depend on distance. No scripts, no triggers."""
import sys
from pathlib import Path
import dcs
from dcs import action, mapping, task, triggers, planes, ships
from dcs.mission import StartType
from dcs.point import MovingPoint, PointAction, PointProperties

K = Path(__file__).resolve().parent
SHIP, SHIP_X, SHIP_Y, SHIP_HDG, SHIP_KT, ALT, KMH = 'CVN-71', 7908.0, 253775.0, 238.6, 25.0, 1500, 400
NEAR = (40575.0, -25451.0)                             # open sea, 13.85 N 144.56 E (the area of check/build.py's tanker track), ship track leads away from Guam


class V224_MQ25F(planes.S_3B_Tanker):
    id = 'V224_MQ25F'
    width, length, height = 22.9, 15.5, 3.0            # the entry's span / length / height
    fuel_max = 6800


class V224_MQ25G(V224_MQ25F):
    id = 'V224_MQ25G'


class V224_MQ25H(V224_MQ25F):
    id = 'V224_MQ25H'


class V224_MQ25J(V224_MQ25F):
    id = 'V224_MQ25J'


def brief(which, typ, lights):
    return (f'DECK WATCH {which}: one AI MQ-25 ({typ}, lights {lights}) launches from CVN-71 and comes back to land on it. Allow 25 to 35 minutes. Stay in your parked Hornet, press F2 '
            'until you see the MQ-25 on the deck. Record video.\n'
            'Seen on our server today: engine start 0:23 - taxi 0:55 - wings unfold 2:20 - launch bar down 2:30 - catapult shot 3:30 - gear up 3:35 - long pattern - hook down 15:20 - '
            'gear down 16:15. The landing is not proven: there it broke off its first approach at about 20:45 and went around. If it lands: wire, wings fold, parks, engine off.')


def brief_launch(typ, lights):
    return (f'DECK WATCH, LAUNCH ONLY: one AI MQ-25 ({typ}, lights {lights}) launches from CVN-71 and then lands on the runway at Andersen, not on the ship. About 26 minutes. '
            'Stay in your parked Hornet, press F2 until you see the MQ-25 on the deck. Record video.\n'
            'Deck times from our server today: engine start 0:23 - taxi 0:55 - wings unfold 2:18 - flaps, then launch bar down 2:32 - onto the catapult 2:48 - SHOT 3:28 - gear up 3:35. '
            'Then roughly: lands at Andersen about 17:30, folds its wings while it taxis in about 18:30, engine off about 25:00.')


def brief_trap(typ):
    return (f'DECK WATCH, TRAP ONLY: one AI MQ-25 ({typ}, lights off) starts in the air 8 km behind CVN-71 and lands on it. About 7 minutes. Start your video before you fly, then press F2 at once. '
            'Stay in your parked Hornet.\n'
            'From our server, the pass that caught the wire: hook down early - break over the ship, gear and flaps down 1:20 - downwind abeam the ship 2:45 - turns in 2:55 - lined up 4:15 - WIRE 4:50 - '
            'wings fold 4:55 to 5:20 - parks at the back of the deck 6:20 - engine off 6:50. If it comes in fast and wide it goes around and tries again by itself: add about 6 minutes per try.')


def start_script(m, path):
    t = triggers.TriggerStart(comment='log'); t.actions.append(action.DoScriptFile(m.map_resource.add_resource_file(path))); m.triggerrules.triggers.append(t)


def land_on(g, ship):
    mp = MovingPoint(ship.position); mp.type = 'Land'; mp.action = PointAction.Landing
    mp.helipad_id = mp.link_unit = ship.id; mp.alt = mp.speed = 0; mp.ETA_locked = False; mp.properties = PointProperties()
    g.add_point(mp)


def full_cycle(g, s0, ship):
    p1 = s0.point_from_heading(SHIP_HDG, 25000); p2 = p1.point_from_heading(SHIP_HDG - 90, 9000)
    p3 = p2.point_from_heading(SHIP_HDG + 180, 30000); p4 = p3.point_from_heading(SHIP_HDG + 90, 9000)
    for p in (p1, p2, p3, p4): g.add_waypoint(p, ALT, KMH)
    land_on(g, ship)


def brief_try(typ, what):
    return (f'NOT TO FLY YET. DECK WATCH, FULL CYCLE: one AI MQ-25 ({typ}, {what}) launches from CVN-71 and comes back to land on it. Fly it only after our server has shown a landing on the ship. '
            'Stay in your parked Hornet, press F2 until you see the MQ-25 on the deck. Record video.\n'
            'Deck times from our server: engine start 0:23 - taxi 0:55 - wings unfold 2:18 - launch bar down 2:32 - SHOT 3:28 - gear up 3:35. Then about 12 minutes of pattern, hook down about 15:20. '
            'If it does not land after two tries, quit.')


def build(name, which, cls, lights, home=False, near=False, what=None, trap=False, script=None, text=None, title=None):
    m = dcs.Mission(terrain=dcs.terrain.MarianaIslands())
    usa = m.country('USA'); s0 = mapping.Point(*(NEAR if home or near else (SHIP_X, SHIP_Y)), m.terrain); ap = m.terrain.airports['Andersen AFB']
    sg = m.ship_group(usa, SHIP, ships.CVN_71, s0, heading=SHIP_HDG)
    sg.units[0].name = SHIP; sg.points[0].speed = SHIP_KT * 0.514444
    sg.add_waypoint(s0.point_from_heading(SHIP_HDG, 250000), SHIP_KT * 1.852)

    if trap: g = m.flight_group_inflight(usa, 'MQ-25', cls, s0.point_from_heading(SHIP_HDG + 180, 8000), 243, speed=128.6 * 3.6, maintask=task.Refueling, group_size=1)
    else: g = m.flight_group_from_unit(usa, 'MQ-25', cls, sg, maintask=task.Refueling, start_type=StartType.Cold, group_size=1)
    u = g.units[0]; u.name = 'MQ-25'; u.fuel = 3200 if trap else 3500; u.skill = dcs.unit.Skill.High; u.livery_id = 'navy_tps'
    g.points[0].tasks = [t for t in g.points[0].tasks if getattr(t, 'id', getattr(t, 'Id', None)) != 'Tanker']          # a plain route
    if trap: land_on(g, sg.units[0])
    elif home:
        q = ap.position.point_from_heading(240, 12000)
        for p in (s0.point_from_heading(SHIP_HDG, 12000), q.point_from_heading(330, 9000), q): g.add_waypoint(p, ALT, KMH)
        g.land_at(ap)
    else: full_cycle(g, s0, sg.units[0])

    h = m.flight_group_from_airport(usa, 'PLAYER', planes.FA_18C_hornet, ap, maintask=task.CAP, start_type=StartType.Cold, group_size=1,
                                    parking_slots=[s for s in ap.parking_slots if s.slot_name == '65'])
    h.units[0].name = 'PLAYER'; h.units[0].skill = dcs.unit.Skill.Player
    m.set_sortie_text(title or 'Deck watch ' + which); m.set_description_text(text if text else brief_trap(cls.id) if trap else brief_launch(cls.id, lights) if home else brief_try(cls.id, what) if what else brief(which, cls.id, lights))
    if script: start_script(m, script)
    m.start_time = m.start_time.replace(hour=11, minute=0)
    out = K / name; m.save(str(out)); print('saved', out)


RUNS = {'T': ('224_DeckWatch_T_mq25f.miz', 'T (F)', V224_MQ25F, 'off', False, False, None, True),
        'LF': ('224_DeckWatch_L_mq25f.miz', 'L (F)', V224_MQ25F, 'off', True), 'LG': ('224_DeckWatch_L_mq25g.miz', 'L (G)', V224_MQ25G, 'on', True),
        'F': ('224_DeckWatch_F_mq25f.miz', 'F', V224_MQ25F, 'off'), 'G': ('224_DeckWatch_G_mq25g.miz', 'G', V224_MQ25G, 'on'),
        'H': ('224_DeckWatch_H_mq25h.miz', 'H', V224_MQ25H, 'on', False, True, 'banks up to 45 degrees'), 'J': ('224_DeckWatch_J_mq25j.miz', 'J', V224_MQ25J, 'on', False, True, 'banks up to 45 degrees, with a speed brake')}
if __name__ == '__main__':
    for r in sys.argv[1:] or ['T']: build(*RUNS[r])
