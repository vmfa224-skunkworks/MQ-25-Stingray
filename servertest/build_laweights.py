# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""224_MQ25ServerTest_laweights 0.1 - light and heavy landing + tanker speeds with the LA test type (2026-12-23, MQ-25 server-tests session).
Run with python build_laweights.py

Asked by the remodel session (2026-12-23 11:02). Type V224_MQ25LA = the MQ-25 with all revised flight numbers (hose kit mod5,
already loaded on the test server). Run 8's mission, route, weather (hose kit build_landtest.py), other fuel:
  GROUND N  AI V224_MQ25LA, 1,700 kg of fuel (10,700 kg), cold start at Andersen, one wide pattern at 1,500 m / 400 km/h, land
  GROUND S  AI V224_MQ25LA, 6,800 kg = full (15,800 kg), same, starts 240 s later
  GROUND T  AI V224_MQ25LA, 5,000 kg (14,000 kg), AIR START at 6,000 m, 40 km north-east of the field, flying away from it over
            the sea and never coming back to land (so it cannot disturb the two landings): leg 1 at 176 m/s true (about 250 KIAS)
            for 100 km (9.5 min), leg 2 at 211 m/s (about 300 KIAS) for 100 km (7.9 min), then the same two legs back
            (250 then 300 again), then an orbit at 176 m/s until the mission is unloaded. Task Refueling WITH its Tanker task kept,
            so it is an active tanker; there is no receiver in the mission.
Marker group HOSEGROUNDSCAN1 + group GROUND N = the loader hook's gate; logger = mqscan_chunk.lua v1.1 (runway mode, watches N, S, T).
No player slots, no scripts."""
from pathlib import Path
import dcs
from dcs import mapping, task, vehicles, planes
from dcs.mission import StartType
K = Path(__file__).resolve().parent
import sys
# variants: file name, [(unit, type id, fuel kg, start delay s)], with the high-level speed aircraft or not
VARIANTS = {
    'laweights': ('224_MQ25ServerTest_laweights_v0.1.miz', [('GROUND N', 'V224_MQ25LA', 1700, 0), ('GROUND S', 'V224_MQ25LA', 6800, 240)], True),   # run 10
    # R4 runway run (remodel session 2026-12-23 11:47): C = R4 with full take-off flaps, CH = the same with half flaps (run 8's setting), both 13.0 t as run 8
    'r4runway': ('224_MQ25ServerTest_r4runway_v0.1.miz', [('GROUND N', 'V224_MQ25C', 4000, 0), ('GROUND S', 'V224_MQ25CH', 4000, 240)], False),
    # v0.2 (remodel session 12:24): + GROUND T = C at full fuel 480 s after N = the heavy landing on the R4 gear (run 10's heavy landing was cut short)
    # hang-fix types: H (bank 45) and J (speed brake) runway landing + tanker turns; G alone for a watched run
    'hrunway': ('224_MQ25ServerTest_hrunway_v0.1.miz', [('GROUND N', 'V224_MQ25H', 4000, 0)], False),
    'jrunway': ('224_MQ25ServerTest_jrunway_v0.1.miz', [('GROUND N', 'V224_MQ25J', 4000, 0)], False),
    'grunway': ('224_MQ25ServerTest_grunway_v0.1.miz', [('GROUND N', 'V224_MQ25G', 4000, 0)], False),
    'r4runway3': ('224_MQ25ServerTest_r4runway_v0.2.miz', [('GROUND N', 'V224_MQ25C', 4000, 0), ('GROUND S', 'V224_MQ25CH', 4000, 240), ('GROUND T', 'V224_MQ25C', 6800, 480)], False),
}
# run 14: H runway take-off and landing + H at 6,000 m and 250 KIAS through 90 and 180 degree turns and an orbit (highest bank in ordinary turns)
VARIANTS['hrunway2'] = ('224_MQ25ServerTest_hrunway_v0.2.miz', [('GROUND N', 'V224_MQ25H', 4000, 0)], ('V224_MQ25H', 'turns'))
# run 16: J (speed brake) runway take-off and landing + an H tanker and a stock S-3B tanker on race-tracks at height, each with one AI Hornet receiver
VARIANTS['jrunway2'] = ('224_MQ25ServerTest_jrunway_v0.2.miz', [('GROUND N', 'V224_MQ25J', 4000, 0)], ('V224_MQ25H', 'rcv'))
# R6: K runway take-off and landing + a K tanker and a stock S-3B tanker each with an AI Hornet receiver
VARIANTS['krunway'] = ('224_MQ25ServerTest_krunway_v0.1.miz', [('GROUND N', 'V224_MQ25K', 4000, 0)], ('V224_MQ25K', 'rcv'))
# R7: M runway take-off and landing + a K tanker and a stock S-3B tanker each with an AI Hornet receiver
VARIANTS['mrunway'] = ('224_MQ25ServerTest_mrunway_v0.1.miz', [('GROUND N', 'V224_MQ25M', 4000, 0)], ('V224_MQ25K', 'rcv'))
# M runway + an M tanker (brake-equipped) and a stock S-3B tanker, each with an AI Hornet receiver
VARIANTS['mrunway2'] = ('224_MQ25ServerTest_mrunway_v0.2.miz', [('GROUND N', 'V224_MQ25M', 4000, 0)], ('V224_MQ25M', 'rcv'))
VARIANT = sys.argv[1] if len(sys.argv) > 1 else 'laweights'
OUT = K / VARIANTS[VARIANT][0]
V250, V300, ALT_T = 176.0, 211.0, 6000


class V224_MQ25LA(planes.S_3B_Tanker):
    id = 'V224_MQ25LA'
    width, length, height = 22.9, 15.5, 3.0            # the entry's span / length / height, as the hose kit's builders
    fuel_max = 6800                                      # the entry's fuel


def route(m, g, ap):
    hdg = 60                                            # runways 06L/06R
    c = ap.position
    p1 = c.point_from_heading(hdg, 12000)
    p2 = p1.point_from_heading(hdg - 90, 9000)
    p3 = p2.point_from_heading(hdg + 180, 24000)
    p4 = p3.point_from_heading(hdg + 90, 9000)
    for p in (p1, p2, p3, p4):
        g.add_waypoint(p, 1500, 400)
    g.land_at(ap)


def build(out):
    m = dcs.Mission(terrain=dcs.terrain.MarianaIslands())
    usa = m.country('USA')
    ap = m.terrain.airports['Andersen AFB']
    P = lambda x, y: mapping.Point(x, y, m.terrain)
    m.vehicle_group_platoon(usa, 'HOSEGROUNDSCAN1', [vehicles.Unarmed.M_818] * 3, P(ap.position.x + 300, ap.position.y + 300))
    out_info = []
    for name, tid, fuel, delay in VARIANTS[VARIANT][1]:
        cls = type(tid, (V224_MQ25LA,), {'id': tid})
        g = m.flight_group_from_airport(usa, name, cls, ap, maintask=task.Refueling, start_type=StartType.Cold, group_size=1)
        u = g.units[0]
        u.name = name
        u.fuel = fuel
        u.skill = dcs.unit.Skill.High
        if tid not in ('V224_MQ25LA', 'V224_MQ25LB'):
            u.livery_id = 'navy_tps'                    # remodel session 12-23: name the paint for a watching client
        g.points[0].tasks = [t for t in g.points[0].tasks if getattr(t, 'id', getattr(t, 'Id', None)) not in ('Tanker',)]   # a plain route, as run 8
        if delay:
            g.start_time = delay
        route(m, g, ap)
        out_info.append((name, cls.id, g.task, fuel, getattr(g, 'start_time', 0)))
    if VARIANTS[VARIANT][2]:
      # the tanker-speed aircraft: out over the sea to the north-east, away from the pattern (which lies south-west to north-east within 15 km)
      t0 = ap.position.point_from_heading(45, 40000)
      tspec = VARIANTS[VARIANT][2]
      tcls = V224_MQ25LA if tspec is True else type(tspec[0], (V224_MQ25LA,), {'id': tspec[0]})
      g = m.flight_group_inflight(usa, 'GROUND T', tcls, t0, ALT_T, speed=V250 * 3.6, maintask=task.Refueling, group_size=1)
      u = g.units[0]
      u.name = 'GROUND T'
      u.fuel = 5000
      u.skill = dcs.unit.Skill.High
      if tspec is True:
        a = t0.point_from_heading(45, 100000)
        b = a.point_from_heading(45, 100000)
        g.add_waypoint(a, ALT_T, V250 * 3.6)                # leg 1: 250 KIAS
        g.add_waypoint(b, ALT_T, V300 * 3.6)                # leg 2: 300 KIAS
        g.add_waypoint(a, ALT_T, V250 * 3.6)                # leg 3: 250 again (the turn at b is flown at the speed of the leg it leads into)
        wp = g.add_waypoint(t0, ALT_T, V300 * 3.6)          # leg 4: 300 again
        wp.tasks.append(task.OrbitAction(ALT_T, V250 * 3.6, task.OrbitAction.OrbitPattern.Circle))
      elif tspec[1] == 'rcv':
        u.livery_id = 'navy_tps'

        def track(g, t0, alt):                              # a tanker race-track with 60 km legs, from the first second
            wp = g.add_waypoint(t0.point_from_heading(45, 5000), alt, V250 * 3.6)
            wp.tasks.append(task.OrbitAction(alt, V250 * 3.6, task.OrbitAction.OrbitPattern.RaceTrack))
            g.add_waypoint(t0.point_from_heading(45, 65000), alt, V250 * 3.6)

        def receiver(name, t0, alt):                        # as the hose kit's PROBE AIRCV: an AI Hornet 4 km behind and 300 m below, told to refuel
            r0 = t0.point_from_heading(225, 4000)
            gr = m.flight_group_inflight(usa, name, planes.FA_18C_hornet, r0, alt - 300, speed=V250 * 3.6 + 40, maintask=task.CAP, group_size=1)
            gr.units[0].name = name
            gr.units[0].fuel = 1500
            gr.units[0].skill = dcs.unit.Skill.High
            gr.points[0].tasks = [t for t in gr.points[0].tasks if getattr(t, 'Id', None) not in ('EngageTargets',)]
            wp = gr.add_waypoint(t0.point_from_heading(45, 3000), alt - 300, V250 * 3.6 + 40)
            wp.tasks.append(task.RefuelingTaskAction())
            gr.add_waypoint(t0.point_from_heading(45, 200000), alt - 300, V250 * 3.6)
            out_info.append((name, 'FA-18C_hornet', gr.task, 1500, 'AI receiver'))
        track(g, t0, ALT_T)
        receiver('RCV T', t0, ALT_T)
        s0 = t0.point_from_heading(135, 90000)              # the stock tanker 90 km away, so each receiver has one nearest tanker
        gs = m.flight_group_inflight(usa, 'GROUND S', planes.S_3B_Tanker, s0, ALT_T, speed=V250 * 3.6, maintask=task.Refueling, group_size=1)
        gs.units[0].name = 'GROUND S'
        gs.units[0].fuel = 4000
        gs.units[0].skill = dcs.unit.Skill.High
        track(gs, s0, ALT_T)
        receiver('RCV S', s0, ALT_T)
        out_info.append(('GROUND S', 'S-3B Tanker', gs.task, 4000, 'air start, race-track 90 km from T'))
      else:
        u.livery_id = 'navy_tps'

        def turns(g, t0, alt):
            a = t0.point_from_heading(45, 60000)            # 60 km straight
            b = a.point_from_heading(135, 40000)            # 90 degree right turn, 40 km
            for p in (a, b, a, t0):                         # then a 180 degree reversal back to a, a 90 degree left turn, back to the start
                wp = g.add_waypoint(p, alt, V250 * 3.6)
            wp.tasks.append(task.OrbitAction(alt, V250 * 3.6, task.OrbitAction.OrbitPattern.RaceTrack))   # then a tanker race-track between the start
            g.add_waypoint(t0.point_from_heading(45, 40000), alt, V250 * 3.6)                              # and a point 40 km on, until unloaded
        turns(g, t0, ALT_T)
        # the comparison (remodel session 14:11): a stock S-3B Tanker flying the same legs, 8 km to the side and 300 m lower
        s0 = t0.point_from_heading(135, 8000)
        gs = m.flight_group_inflight(usa, 'GROUND S', planes.S_3B_Tanker, s0, ALT_T - 300, speed=V250 * 3.6, maintask=task.Refueling, group_size=1)
        gs.units[0].name = 'GROUND S'
        gs.units[0].fuel = 4000
        gs.units[0].skill = dcs.unit.Skill.High
        turns(gs, s0, ALT_T - 300)
        out_info.append(('GROUND S', 'S-3B Tanker', gs.task, 4000, 'air start %d m, same legs 8 km to the side' % (ALT_T - 300)))
      out_info.append(('GROUND T', tcls.id, g.task, 5000, 'air start %d m' % ALT_T))
    m.set_description_text('MQ-25 SERVER TEST ' + VARIANT + ' 0.1: AI MQ-25 test aircraft (' + ', '.join('%s = %s with %d kg of fuel' % (r[0], r[1], r[2]) for r in VARIANTS[VARIANT][1]) + ') '
                           'start up at Andersen (the second 4 minutes later), fly one wide pattern at 1,500 m and land.' + (' GROUND T starts in the air '
                           'at 6,000 m over the sea and flies legs at about 250 and 300 knots indicated.' if VARIANTS[VARIANT][2] else '') + ' Nobody needs to fly: a read-only server logger '
                           'writes speed, height, fuel, gear, flaps and struts (dcs.log tag HGS).')
    m.start_time = m.start_time.replace(hour=11, minute=0)
    if VARIANT not in ('carrierctl', 'laweights'):      # runs 9 and 10 flew without it
        m.groundControl.blue_observer = 2               # two unit-less observer seats (owner asked 2026-12-23 12:1x to watch); no slot aircraft, nothing the AI can see
    m.save(str(out))
    print('saved', out)
    for i in out_info:
        print(' ', i)
    print('  wind at ground/2000/8000:', m.weather.wind_at_ground.speed, m.weather.wind_at_2000.speed, m.weather.wind_at_8000.speed)


build(OUT)
