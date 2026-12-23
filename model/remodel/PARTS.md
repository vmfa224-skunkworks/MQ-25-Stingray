<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# MQ-25 remodel: who builds what, and how the parts fit together (orchestrator, 2026-12-22)

Read with `layout.py` (the numbers), `CONTRACT.md` (what must not move, amendments A1-A5 at its end), `RLIB.md` (the tools),
`ref/REFERENCE.md` + `ref/owner/` + `ref/img/` (the aircraft). The two best pictures of the real shape:
`ref/img/dvids_9641126.jpg` (true side view, gear down, store on) and `ref/img/dvids_9693925.jpg` (from above-left).

| Family | File | Objects `mq25_<family>_*` | Budget (tris) |
|---|---|---|---|
| fuselage | `part_fuselage.py` | body skin with chine, nose, probes, nose slot, dorsal inlet trough + lip + dark duct, nozzle slot + dark tunnel, aft deck, sensor turret, blade / mushroom antennas, belly blades | 28,000 |
| wing_tail | `part_wing_tail.py` | both wings (root fairing buried in the body, fold knuckle, flaps, aileron as separate solids in real slots), both V-tail panels with ruddervators, tip caps | 20,000 |
| gear | `part_gear.py` | nose leg (twin wheels, launch bar, drag brace, oleo, torque links), two main legs (single wheel, braces), tires, hubs, wells and doors CUT FROM THE FUSELAGE SKIN, animation pivots on args 0 / 3 / 5, three gear collision boxes | 18,000 |
| store | `part_store.py` | Cobham 31-301 store (ogive nose, ram-air turbine, bands, boat-tail, aft cup exactly per C46-C47), pylon from the wing down and forward to the store lugs, sway braces | 9,000 |

## Rules that make the parts fit
1. Every part is one or more CLOSED solids, outward normals, checked with `rlib.check_scene`. Solids may overlap and bury
   into each other (wing root inside the body, pylon inside wing and store, fin root inside the aft body): no booleans
   between families, no coincident faces (bury at least 30 mm). The only cross-family cut: gear wells and doors (rule 4).
2. Every module has `build(mat, ctx=None) -> list of objects` and runs alone:
   `blender -b -P part_<family>.py -- --out DIR` builds its family into `DIR/<family>.blend` (plus, with `--with a,b`, the other
   families whose modules exist, for context) and runs `check_scene`. No module-level side effects on import.
3. One material for everything painted: `Airframe` (passed in as `mat`). Parts that are painted flat dark (duct and nozzle
   insides, tires, turret glass, antenna blades) carry `_dark` in the object name: the bake colors by name. Moving parts
   are separate objects; static parts of one family should be FEW objects (one draw call in the end).
4. Gear wells and doors: `part_fuselage.py` exposes `skin() -> bmesh` (the closed outer body BEFORE the inlet / nozzle
   details do not matter here) and accepts `build(mat, ctx)` with `ctx['body_cutters'] = [callable(body_bm) -> None]`,
   called on the body bmesh before it becomes an object. `part_gear.py` provides that callable (it uses `rlib.cut_well`
   / `cut_door`, keeps the door solids for itself). Until the fuselage exists the gear worker builds legs and wheels only.
5. Seams are marked by rlib; do not unwrap. Shading: `make_object(..., sharp_deg=...)`; crisp where the real thing is crisp
   (chine, door edges, trailing edges, nozzle lip), smooth elsewhere. Round things round at 12 m: >= 32 sides on anything
   wider than 0.3 m, >= 16 on struts, leading-edge radius resolved by >= 5 points.
6. Spend triangles where the receiver pilot looks (behind, below, left: 15 to 30 m for minutes): left wing underside,
   pylon, store, aft fuselage and nozzle, fins, gear doors. Spend little on the upper nose.
7. Each worker writes `NOTES-<family>.md`: what was built, the numbers it chose where the reference gave a range, triangle
   table, what is guessed, what another family needs to know (attachment points, clearances).
8. A part counts when its worker has LOOKED at renders of it (clay, culling on, at least: receiver, side_left, top, the
   family's close-up) next to the reference pictures, fixed what was wrong, and says what still differs from the photos.
