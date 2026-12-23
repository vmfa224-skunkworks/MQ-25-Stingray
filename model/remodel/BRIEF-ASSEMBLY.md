<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Worker brief: put the aircraft together (first stage, lights, collision cells, connectors, contract checker)

Read, in this order: `BRIEF-COMMON.md`, `PARTS.md`, `layout.py`, `CONTRACT.md` (ALL of it, with amendments A1-A5),
`OLD-CHAIN-INTERFACE.md` (ALL of it: it says what every later stage reads from the first stage's blend), `EXPORT-NOTES.md`
(rules 1-6), `RLIB.md`, then every `NOTES-<family>.md` that exists and the old stages you replace or feed:
`model/build_mq25.py` + `model/drone_common.py` (`build`, `connectors`, `split_cells`, `mark`), `model/add_lights.py`,
`model/add_fake_lights.py` + `model/lights_mq25.json`, `model/add_drogue.py` (read only; it runs unchanged on your blend).

Part modules: `part_fuselage.py` (done), `part_wing_tail.py`, `part_store.py`, `part_gear.py` (being finished by other
workers as you start: build with whatever exists, skip a missing family with a loud warning, never edit a part file;
if a part breaks the assembly, say exactly how in your report).

Deliver in `model/remodel/`:
1. `build_mq25_r.py -- --out DIR` = the new FIRST STAGE. Clears the scene the way `drone_common.build` does (delete
   datablocks, never a factory reset: the exporter add-on must stay enabled), makes the material `Airframe` exactly as the
   interface table wants (Principled + base color Image Texture whose IMAGE is named `mq25_navy_tps` + UV Map node
   `UVMap`), calls the part modules (`ctx['body_cutters']` from `part_gear`), then:
   - connectors (empties, `EDMProps.SPECIAL_TYPE = CONNECTOR`, as `drone_common.mark`): `Engine_1`, `REFUEL_DROGUE`,
     `Pylon1` at their CONTRACT points; `BANO_1..5` on the NEW skin per amendment A1 (find the skin by ray cast: left and
     right wingtip leading-edge corners, tail deck centerline just above the nozzle lip, belly at X -0.50, crown at
     X -2.00), 20 mm proud of the skin;
   - the five airframe collision cells `CREW_1`, `FUSELAGE_TOP`, `ENGINE`, `WING_L`, `WING_R` (exact object and mesh
     names, closed, triangulated, COLLISION_SHELL, hidden in renders, a material slot) resized to the new body and wings
     (boxes or low hulls, < 200 triangles together); the three gear boxes come from `part_gear`;
   - writes `DIR/mq25.blend`, prints a triangle / object table against `layout.BUDGET`, runs `rlib.check_scene`, and
     writes `DIR/contract_amend.json` (old and new position of every moved connector and fake light, tire sizes, skin
     length without probes) for the checker.
2. `lights_r.py -- --out DIR` (replaces `add_lights.py`, same place in the chain: after `add_drogue.py`, which creates
   the `Drogue` material it uses) and `lights_mq25_r.json` (for `add_fake_lights.py`, run unchanged): the same lights,
   names, colors, sizes, cones and luminance as today, moved onto the new skin: red / green wingtip lenses, white tail
   light and tail strobe on the deck above the nozzle (NOT in the exhaust), belly strobe, top beacon, formation strips
   where the real aircraft has them (two short strips on each forward fuselage side above the chine, one on each fin's
   outer face, one long strip on each upper wing: REFERENCE.md), lens geometry sunk slightly into the skin, outward
   normals. Same count and kinds as C39-C41.
3. `check_contract.py`: add `--amend contract_amend.json` so the amended lines are checked against the NEW expected
   values (A1 positions, A2 wheel bottoms with real tires, A3 length on the skin), everything not amended exactly as
   today. Without `--amend` it must behave as before (0.37 vs 0.37 still all PASS).
4. Prove on the Linux box (Blender 5.2): build, `check_scene`, full clay render set (`render_r.py`, gear up + hose-less is
   fine) and `sheet.py out_old <new> sheet_r1_clay.png`. LOOK at every view: parts meeting cleanly (wing root, fin
   roots, pylon feet, gear in wells), nothing poking through, no inside-out part. Copy the sheet and the receiver,
   rear34_left_low, side_left, top, underside clay views to `(status page)/img/r1_clay_<view>.png`.
   `add_drogue.py` and the export need Blender 4.5 on the PC: not yours; write down in `NOTES-assembly.md` the exact
   chain order and arguments for the PC run (first stage -> surface stages -> add_drogue --chain --segments 24 ->
   lights_r -> add_fake_lights --lights lights_mq25_r.json -> finish_r), and anything `add_drogue.py` will trip over.
Report: files, the triangle table, checks, every place where parts do not meet well (with the picture name), guesses.
