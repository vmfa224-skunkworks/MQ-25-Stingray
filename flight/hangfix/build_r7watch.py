# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""R7 watch missions (V224_MQ25M: moving flaps, ailerons, spoilers, taileron fins, speed brake), single player, with a dcs.log logger. python build_r7watch.py
Owner 2026-12-23: "you need a test? make me an SP for .32 if you push it."
  A_runway  one aircraft, cold on Andersen spot 01 (start, taxi and take-off from there measured on his PC in mission C2), short pattern, land, taxi in. The last two points and their
            height and speed are the server runway runs' (servertest/build_laweights.py), so the AI arrives at its landing pattern the same way; the pattern itself is 5 km wide, not 9
  T, L      = 224_DeckWatch_T and _L with the type and the script changed (build_deckwatch.build)"""
import tempfile
from pathlib import Path
import dcs
from dcs import mapping, task, planes
from dcs.mission import StartType
import build_deckwatch as D

K = Path(__file__).resolve().parent


class V224_MQ25M(D.V224_MQ25F):
    id = 'V224_MQ25M'


HOW = ('Keep DCS in a window, NOT minimized. Press F2 at the start until you see the MQ-25. No recording needed (the mission writes a log), but a video is welcome. '
       'A message on the screen says when you can quit.')
TEXT = {
    'A_runway': ('R7 WATCH A, RUNWAY: one AI MQ-25 with moving control surfaces (V224_MQ25M) at Andersen: taxi, take-off, short pattern, landing. About 15 minutes until it has folded its wings, 21 until it has parked. ' + HOW,
                 'ABOUT WHEN: engine 0:30 - taxi 1:00, still folded - wings unfold 3:50, then flaps down - take-off 4:40 - turns 6:00 to 10:30 - gear and flaps down 10:45 - touchdown 13:40 - folds 14:30.',
                 'PLEASE LOOK AT: tail fins swinging with the nose wheel in taxi turns, and moving with pitch and roll in the air. Ailerons in the turns. Flaps down before take-off and on approach. '
                 'Spoilers on top of the wing: up once in the pattern while it slows, up again just before touchdown, and staying up through the roll-out.'),
    'T': ('R7 WATCH T, TRAP: one AI MQ-25 with moving control surfaces (V224_MQ25M) starts in the air 8 km behind CVN-71 and lands on it. About 7 minutes. ' + HOW,
          'ABOUT WHEN: hook down early - over the ship, turns left, gear and flaps down 1:20 - past the ship on its left side 2:15 - turns in 2:30 - lined up 3:45 - WIRE 4:20 - folds 4:30 to 4:50 - parks 5:50 - engine off 6:20. '
          'If it goes around it tries again by itself: about 6 minutes more.',
          'PLEASE LOOK AT: the hook against the wheels (it now hangs about half a meter below them) and its bay doors. Spoilers up in the turn over the ship. Tail fins and ailerons on approach. '
          'The turbine on the refueling store: a spinning disc with the gear down. Nose high at touchdown is normal.'),
    'L': ('R7 WATCH L, LAUNCH: one AI MQ-25 with moving control surfaces (V224_MQ25M) launches from CVN-71 and lands on the runway at Andersen, not on the ship. About 19 minutes until it has folded, 25 until it has parked. ' + HOW,
          'ABOUT WHEN: engine 0:23 - taxi 0:55 - wings unfold 2:18, then flaps down - launch bar down 2:32 - on the catapult 2:48 - SHOT 3:28 - gear up 3:35 - flaps up 3:50 - lands at Andersen about 17:30 - folds about 18:30.',
          'PLEASE LOOK AT: tail fins swinging while it taxis on deck. Flaps down after the wings unfold. The launch bar head: does it sit on the shuttle? Tail fins as it leaves the bow. '
          'The turbine on the refueling store: a spinning disc once airborne. At Andersen: spoilers up just before touchdown and through the roll-out.'),
}


def runway(out, script):
    m = dcs.Mission(terrain=dcs.terrain.MarianaIslands()); usa = m.country('USA'); ap = m.terrain.airports['Andersen AFB']; c = ap.position
    spot = lambda n: [s for s in ap.parking_slots if s.slot_name == n]
    g = m.flight_group_from_airport(usa, 'MQ-25', V224_MQ25M, ap, maintask=task.Refueling, start_type=StartType.Cold, group_size=1, parking_slots=spot('01'))
    u = g.units[0]; u.name = 'MQ-25'; u.fuel = 4000; u.skill = dcs.unit.Skill.High; u.livery_id = 'navy_tps'
    g.points[0].tasks = [t for t in g.points[0].tasks if getattr(t, 'id', getattr(t, 'Id', None)) != 'Tanker']
    q = c.point_from_heading(240, 12000); a = c.point_from_heading(60, 6000)
    for p in (a, a.point_from_heading(330, 5000), q.point_from_heading(330, 5000), q): g.add_waypoint(p, 1500, 400)
    g.land_at(ap)
    h = m.flight_group_from_airport(usa, 'PLAYER', planes.FA_18C_hornet, ap, maintask=task.CAP, start_type=StartType.Cold, group_size=1, parking_slots=spot('65'))
    h.units[0].name = 'PLAYER'; h.units[0].skill = dcs.unit.Skill.Player
    D.start_script(m, script); m.set_sortie_text('R7 watch A'); m.set_description_text('\n'.join(TEXT['A_runway']))
    m.start_time = m.start_time.replace(hour=11, minute=0); m.save(str(out)); print('saved', out)


def script(key):
    s = (K / 'r7watch_log.lua').read_text(); deck = key != 'A_runway'
    return s.replace('@MISSION@', f'224_R7Watch_{key}_mq25m').replace('@SHIP@', D.SHIP if deck else '').replace('@LOW@', '55' if deck else '30')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as t:
        for key in TEXT:
            f = Path(t) / f'r7watch_log_{key}.lua'; f.write_text(script(key)); name = f'224_R7Watch_{key}_mq25m.miz'
            if key == 'A_runway': runway(K / name, f)
            else: D.build(name, key, V224_MQ25M, 'on', home=key == 'L', trap=key == 'T', script=f, text='\n'.join(TEXT[key]), title='R7 watch ' + key)
