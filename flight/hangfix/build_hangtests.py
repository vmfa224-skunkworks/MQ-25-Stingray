# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""The single-player hang-test missions (2026-12-23). Run with python build_hangtests.py [NAME ...]   (default: C2_mq25g = C + hangtest_log.lua, a logger that writes dcs.log every second;
A and B are on his PC, a rebuild changes their hash)
A_control = stock S-3B Tankers only, B_mq25f = the same two flights with V224_MQ25F (livery navy_tps). Everything else is identical.
C_mq25g = V224_MQ25G (lights back on), B2_mq25f = the same mission with V224_MQ25F. Owner: "can we have it taxi off and fold its wings?" Here TAKEOFF starts cold on parking
spot 01 at 440 s instead of on the runway at 90 s, so the runway is free while FINAL lands (in A the owner saw a touch and go). Times and routes from servertest run 11:
start-up 23-28 s after the start time, taxi at +57 s, on the runway at +282 s (measured from spot 01, GROUND T); the lander shuts down 460 s after touchdown.
  FINAL    air start 12 km from the touchdown point, on the extended centerline of the runway the server runs used, heading 66.4 deg, 610 m above sea level, then land
  TAKEOFF  runway start 90 s later, take-off, straight out, circle at 1,500 m 40 km away
  PLAYER   F/A-18C (he flew it in the 12-19 check mission, so it is on the PC), cold, parking spot 65
The line: run 8 (mp-probe/runs/run8) logged take-off roll (10516.0, 13053.6) -> (10596.7, 13238.0) and touchdown (10602.4, 13251.7), heading 66.4. Its AI flew level at about
600 m above sea level and began the 3-degree path about 8.5 km out. No scripts, no triggers, no wind."""
import sys
from pathlib import Path
import dcs
from dcs import action, mapping, task, triggers, planes
from dcs.mission import StartType

K = Path(__file__).resolve().parent
TD, HDG, DIST, ALT, KMH = (10602.4, 13251.7), 66.4, 12000, 610, 270
PLAYER_SLOT, OUT_SLOT = '65', '01'


class V224_MQ25F(planes.S_3B_Tanker):
    id = 'V224_MQ25F'
    width, length, height = 22.9, 15.5, 3.0            # the entry's span / length / height
    fuel_max = 6800


class V224_MQ25G(V224_MQ25F):
    id = 'V224_MQ25G'


LONG = ('HANG TEST %s: %s. Two MQ-25s at Andersen, about 14 minutes. The first lands, rolls out, taxis in with its wings folding, parks and shuts down; '
        'then the second one, parked at the start, taxis out, unfolds its wings and takes off (about 12 minutes in).',
        'Do nothing in your jet: press F2 and stay with the first MQ-25 until it shuts down, then F2 to the second one. Record video.')
TEXT = {
    'C_mq25g': (LONG[0] % ('C', 'our MQ-25 with all the fixes and its lights back on (V224_MQ25G)'), LONG[1]),
    'C2_mq25g': (LONG[0] % ('C2', 'our MQ-25 with all the fixes and its lights back on (V224_MQ25G)'),
                 'No video needed: the mission writes a log. Press F2 once, so that the camera is on the first MQ-25, then leave DCS running in its window. '
                 'Do NOT minimize it. A message on the screen says when it is done.'),
    'B2_mq25f': (LONG[0] % ('B2', 'our MQ-25 with all the fixes and no lights (V224_MQ25F)'), LONG[1]),
    'A_control': ('HANG TEST A (control): two stock S-3B Tankers, one landing and one taking off at Andersen. No aircraft of ours is in this mission.',
                  'Do nothing in your jet: press F2, watch the S-3B on final until it stops, then the one that took off. Record video.'),
    'B_mq25f': ('HANG TEST B: the same two flights with our MQ-25 test version V224_MQ25F, one landing and one taking off at Andersen.',
                'Do nothing in your jet: press F2, watch the MQ-25 on final until it stops, then the one that took off. Record video.'),
}


def build(variant, cls, livery, parked=False, script=None):
    m = dcs.Mission(terrain=dcs.terrain.MarianaIslands())
    usa = m.country('USA'); ap = m.terrain.airports['Andersen AFB']
    P = lambda x, y: mapping.Point(x, y, m.terrain)
    td = P(*TD)

    def common(g, name, fuel=4000):
        u = g.units[0]; u.name = name; u.fuel = fuel; u.skill = dcs.unit.Skill.High
        if livery: u.livery_id = livery
        g.points[0].tasks = [t for t in g.points[0].tasks if getattr(t, 'id', getattr(t, 'Id', None)) != 'Tanker']      # a plain route, as the server runs

    g = m.flight_group_inflight(usa, 'FINAL', cls, td.point_from_heading(HDG + 180, DIST), ALT, speed=KMH, maintask=task.Refueling, group_size=1)
    common(g, 'FINAL'); g.add_waypoint(td.point_from_heading(HDG + 180, 9500), ALT, KMH); g.land_at(ap)       # the point at 9.5 km keeps it on the centerline: the airfield's own point lies 0.5 km beside this runway

    spot = lambda n: [s for s in ap.parking_slots if s.slot_name == n]
    if parked: g = m.flight_group_from_airport(usa, 'TAKEOFF', cls, ap, maintask=task.Refueling, start_type=StartType.Cold, group_size=1, parking_slots=spot(OUT_SLOT))
    else: g = m.flight_group_from_airport(usa, 'TAKEOFF', cls, ap, maintask=task.Refueling, start_type=StartType.Runway, group_size=1)
    common(g, 'TAKEOFF'); g.start_time = 440 if parked else 90
    g.add_waypoint(td.point_from_heading(HDG, 12000), 1000, 400)
    wp = g.add_waypoint(td.point_from_heading(HDG, 40000), 1500, 400)
    wp.tasks.append(task.OrbitAction(1500, 400, task.OrbitAction.OrbitPattern.Circle))

    g = m.flight_group_from_airport(usa, 'PLAYER', planes.FA_18C_hornet, ap, maintask=task.CAP, start_type=StartType.Cold, group_size=1, parking_slots=spot(PLAYER_SLOT))
    g.units[0].name = 'PLAYER'; g.units[0].skill = dcs.unit.Skill.Player

    if script:
        t = triggers.TriggerStart(comment='hang test log'); t.actions.append(action.DoScriptFile(m.map_resource.add_resource_file(K / script))); m.triggerrules.triggers.append(t)
    m.set_sortie_text('Hang test ' + variant.split('_')[0]); m.set_description_text('\n'.join(TEXT[variant]))
    m.start_time = m.start_time.replace(hour=11, minute=0)
    out = K / f'224_HangTest_{variant}.miz'; m.save(str(out)); print('saved', out)


RUNS = {'A_control': (planes.S_3B_Tanker, None), 'B_mq25f': (V224_MQ25F, 'navy_tps'), 'C_mq25g': (V224_MQ25G, 'navy_tps', True), 'B2_mq25f': (V224_MQ25F, 'navy_tps', True),
        'C2_mq25g': (V224_MQ25G, 'navy_tps', True, 'hangtest_log.lua')}
for v in sys.argv[1:] or ['C2_mq25g']: build(v, *RUNS[v])
