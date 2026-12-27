# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""224_MQ25ServerTest_refuel_<type> 0.1 - refueling contact on a remodel tanker type (prepared 2026-12-23 for the R6 checklist).
Run with python build_refuel.py <tanker type id, e.g. V224_MQ25H> [--no-ai]

Laid out like the hose session's 224_HoseNetProbe_v0.4 (the mission the owner has plugged on): Marianas, tanker northbound at
6,000 m and 175.2 m/s on a race-track with 60 km legs, radio 251.000 AM, TACAN 51Y "MQT"; a CLIENT F/A-18C 1.5 km behind and
150 m below with 2,205 kg of fuel; an AI F/A-18C 3 km behind told to refuel (second customer; leave out with --no-ai).
Names for the server-tests logger: tanker = GROUND N (watched every second incl. hose arguments 42 43 44 72 950 951 952),
client Hornet = RCV N, AI receiver = RCV T (their REFUELING / REFUELING_STOP events are logged). Marker group HOSEGROUNDSCAN1.
Two observer seats. No scripts. The tanker's paint is named navy_tps."""
import sys
from pathlib import Path
import dcs
from dcs import mapping, task, vehicles, planes
K = Path(__file__).resolve().parent
TYPE = sys.argv[1]
AI = '--no-ai' not in sys.argv
OUT = K / f'224_MQ25ServerTest_refuel_{TYPE.replace("V224_", "")}_v0.1.miz'
ALT, V = 6000, 175.242977348024


def build():
    m = dcs.Mission(terrain=dcs.terrain.MarianaIslands())
    usa = m.country('USA')
    ap = m.terrain.airports['Andersen AFB']
    P = lambda x, y: mapping.Point(x, y, m.terrain)
    m.vehicle_group_platoon(usa, 'HOSEGROUNDSCAN1', [vehicles.Unarmed.M_818] * 3, P(ap.position.x + 300, ap.position.y + 300))
    cls = type(TYPE, (planes.S_3B_Tanker,), {'id': TYPE, 'width': 22.9, 'length': 15.5, 'height': 3.0, 'fuel_max': 6800})
    g = m.flight_group_inflight(usa, 'GROUND N', cls, P(18000, -90000), ALT, speed=V * 3.6, maintask=task.Refueling, group_size=1)
    u = g.units[0]
    u.name = 'GROUND N'
    u.fuel = 6000
    u.livery_id = 'navy_tps'
    u.heading = 0
    g.frequency = 251
    g.points[0].tasks.append(task.ActivateBeaconCommand(channel=51, modechannel='Y', callsign='MQT', bearing=True, unit_id=u.id, aa=True))
    wp = g.add_waypoint(P(19000, -90000), ALT, V * 3.6)
    wp.tasks.append(task.SetFrequencyCommand(251, dcs.task.Modulation.AM, 10))
    wp = g.add_waypoint(P(20000, -90000), ALT, V * 3.6)
    wp.tasks.append(task.OrbitAction(ALT, V * 3.6, task.OrbitAction.OrbitPattern.RaceTrack))
    g.add_waypoint(P(80000, -90000), ALT, V * 3.6)
    info = [('GROUND N', TYPE, 'tanker, 6,000 m, 175.2 m/s, 251.000 AM, TACAN 51Y MQT')]
    c = m.flight_group_inflight(usa, 'RCV N', planes.FA_18C_hornet, P(16500, -90150), ALT - 150, speed=183.6 * 3.6, maintask=task.CAP, group_size=1)
    c.units[0].name = 'RCV N'
    c.units[0].fuel = 2205
    c.units[0].heading = 0
    c.units[0].set_client()
    c.frequency = 251
    c.add_waypoint(P(70000, -90150), ALT - 150, V * 3.6)
    info.append(('RCV N', 'FA-18C_hornet', 'CLIENT slot, 1.5 km behind, 2,205 kg'))
    if AI:
        a = m.flight_group_inflight(usa, 'RCV T', planes.FA_18C_hornet, P(15000, -89600), ALT - 300, speed=186.4 * 3.6, maintask=task.CAP, group_size=1)
        a.units[0].name = 'RCV T'
        a.units[0].fuel = 1960
        a.units[0].heading = 0
        a.units[0].skill = dcs.unit.Skill.High
        a.frequency = 251
        a.points[0].tasks = [t for t in a.points[0].tasks if getattr(t, 'Id', None) not in ('EngageTargets',)]
        wp = a.add_waypoint(P(26000, -89600), ALT - 300, 186.4 * 3.6)
        wp.tasks.append(task.RefuelingTaskAction())
        a.add_waypoint(P(70000, -89600), ALT - 300, V * 3.6)
        info.append(('RCV T', 'FA-18C_hornet', 'AI receiver, 3 km behind, 1,960 kg'))
    m.groundControl.blue_observer = 2
    m.set_description_text(f'MQ-25 SERVER TEST refuel 0.1: tanker {TYPE} (GROUND N) on a race-track at 6,000 m, 340 knots true (about 250 indicated), '
                           'radio 251.000 AM, TACAN 51Y. One client F/A-18C starts in the air 1.5 km behind it' + (' and an AI Hornet refuels as a second customer' if AI else '') +
                           '. A read-only server logger writes the tanker\'s hose arguments and the refueling events (dcs.log tag HGS).')
    m.start_time = m.start_time.replace(hour=11, minute=0)
    m.save(str(OUT))
    print('saved', OUT)
    for i in info: print(' ', i)


build()
