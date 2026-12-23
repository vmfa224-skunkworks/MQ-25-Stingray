<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Worker brief: the MQ-25 landing gear, doors and wells

Read, in this order: `BRIEF-COMMON.md`, `PARTS.md`, `layout.py`, `RLIB.md`, `CONTRACT.md` (C20-C23, C30-C32, C42-C45 and
amendments A2, A4, A5), `OLD-CHAIN-INTERFACE.md` (the add_gear section: your stage replaces `model/add_gear.py`, which you
read but never edit), `ref/REFERENCE.md` (gear paragraphs), then LOOK at `ref/img/dvids_9641126.jpg` (side, gear down: the
best gear picture), `ref/owner/05*` (nose gear, launch bar, main leg and doors close up), `ref/owner/09*` (nose-on: track, door
layout), `ref/owner/02*`, `ref/img/commons_t1_takeoff.jpg`.

Build `model/remodel/part_gear.py` (family `gear`, budget 18,000 triangles):
- Nose gear at `layout.GEAR_NOSE`: twin wheels (real tires: tread shoulder, sidewall, rim, hub detail), oleo with
  chrome piston section, torque links, diagonal drag brace, launch bar pointing forward-down, tow/holdback fitting,
  steering collar, a landing/taxi light on the leg.
- Main gear at `layout.GEAR_MAIN` (mirror left/right): single wheel, leg angled slightly outboard downward, side brace,
  torque links, brake stack on the hub, hydraulic line along the leg.
- Wheel BOTTOMS exactly on Z = -1.46 under the layout X / y. Nothing lower.
- Animation, exactly the old convention (ED exporter: frame f = argument f/100 - 1): one empty per leg named
  `mq25_gearpivot_N` / `_R` / `_L`, action named `0_gear_N` / `3_gear_R` / `5_gear_L`, rotation keys at frames 0, 100
  (retracted) and 200 (down, the modeled pose), linear. Mesh children carry vertices in the pivot's local space (the
  exporter ignores parent-inverse matrices: see how `rlib.make_object(pivot=)` and `add_gear.py` deal with it and say which
  you used). Nose folds aft, mains fold inboard into the belly (retraction direction of the real one is not known: keep
  the mod's). Retracted, every leg and wheel must be wholly INSIDE the body skin: prove it (sample points, ray test).
- Doors and wells, cut from the fuselage skin through `ctx['body_cutters']` (PARTS.md rule 4): nose = two long side doors
  plus a small forward door on the strut; each main = a large outer door hinged outboard and an inner door hinged near
  the keel. Doors are thick solids with inner skins; wells are closed pockets deep enough to hold the folded gear, with
  a few ribs. Doors hang open with gear down (as on the ground in the photos) and close flush at argument 0: each door
  = its own pivot empty with an action on the SAME argument as its leg (name `0_door_NL`, `3_door_RO`, ...), keys may be
  staged (doors open first). No new argument numbers.
- Collision boxes `FRONT_GEAR_BOX`, `LEFT_GEAR_BOX`, `RIGHT_GEAR_BOX` (exact object and mesh names, made outside
  `rlib.make_object`), each a closed triangulated box on its leg's pivot, EDM special type COLLISION_SHELL, hidden in
  renders, lowest point >= 0.05 m above the ground (C32), as `add_gear.py` does.
- If `part_fuselage.py` is not ready when you start: build and check legs, wheels, pivots and animation first, on a
  stand-in belly from the `layout.py` tables (belly facets: flat keel +-0.60, then sloping up to the chine); do the wells
  and doors when the orchestrator tells you which fuselage file to cut. Write the cutter so it works on any body skin.
Render with `render_r.py --clay` at gear down (`--args "0=1,3=1,5=1"`), half way (0.5) and up (0): gear_nose,
gear_main_left, underside, side_left, front34, receiver, plus your own close cameras (`--cam`) aimed at the NEW gear
(the fixed gear cameras aim at the old one). Compare with the photos, iterate, copy your four best clay renders to
`(status page)/img/gear_<view>.png`. Report: files, triangle table, checks, what still differs, what you guessed.
