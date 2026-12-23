<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Worker brief: reference sheet for the real Boeing MQ-25 Stingray (T1 and the EDM aircraft)

Read `BRIEF-COMMON.md` here first. You are the eyes of a team that will model the aircraft by script from your numbers,
so numbers and proportions matter more than prose. Public sources only (US Navy / DVIDS / NAVAIR photos are public domain;
Wikimedia Commons; Boeing press pictures for looking, not redistribution). Save pictures you rely on into
`model/remodel/ref/img/` (keep them <= 2000 px, about 15 to 30 good ones) with a `SOURCES.md` line each: file, URL, credit, license,
what it shows. Look at every picture you save (Read tool) and write what you see.

Start from the nine owner pictures in `ref/owner/` (measure proportions on them first: 01 planform, 07 side, 09 front are close to
orthographic), then fill the gaps from the web.

Deliver `model/remodel/ref/REFERENCE.md`:
1. Published figures with source: length, span, folded span, height, engine, weights, the refueling store type (Cobham
   31-301 buddy store) and its published dimensions, wheel/tire data if any.
2. A measured proportion table, each value as a fraction of overall length L or span B, with the photo you measured it on and
   your confidence: nose shape and chine line; fuselage max width and depth and where; cross-section shape at 5 or 6 stations
   (describe: flat bottom? chine height? top radius?); dorsal inlet (station of the lip, width, how it is sunk, the diverter
   ramp); nozzle (shape, width, height, how far it is recessed, where it ends versus the tail); wing (root leading-edge
   station, root chord, tip chord, sweep of leading and trailing edge, dihedral/anhedral, vertical position on the fuselage:
   low/mid/high and how it blends, fold-line station, winglets or not, tip shape); control surfaces (flaps, ailerons,
   spoilers: spans and chord fractions); V-tail (root station, root and tip chord, span along the fin, cant angle from
   horizontal, sweep, ruddervator hinge line); nose gear (station, twin wheels, launch bar, door layout, which way it retracts);
   main gear (station, track width, single wheel?, door layout, where it stows, leg geometry); height of the wing underside
   and of the fuselage belly above the ground; tailhook (location, fairing); sensor turret (location, size); antennas, air data
   probes, lights (formation strips, position lights, anti-collision); the store pylon (spanwise station as a fraction of
   semi-span, length, sweep) and the store (length, diameter, ram-air turbine on the nose, tail cone, hose exit, status lights);
   whether the right wing carries a drop tank.
3. Paint and markings of the Navy test aircraft and any fleet-gray scheme seen in public pictures (panel-line density,
   where the wear and stains are, walkway lines, warning stencils).
4. A list of the 10 features that make it read as an MQ-25 at a glance from behind-below-left (the receiver pilot's seat),
   in order of importance.
5. Where the sources disagree or you could not see something: say so. Do not invent a number; give a range.
Use WebSearch and a web-fetch tool; download pictures with curl into the ref folder (generic user agent, nothing personal).
