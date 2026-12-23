<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Worker brief: the refueling store and its pylon (what the receiver pilot stares at)

Read, in this order: `BRIEF-COMMON.md`, `PARTS.md`, `layout.py`, `RLIB.md`, `CONTRACT.md` (C14, C15, C46-C49 and the
"kept" table at its end), `OLD-CHAIN-INTERFACE.md` (the add_drogue section: `model/add_drogue.py` builds the hose, basket
and the store's signal lamps on top of YOUR store and is not yours to edit: read what it assumes about the store tail),
`ref/REFERENCE.md` (store paragraphs: Cobham 31-301, 5.16 m long, 0.787 m diameter), then LOOK at `ref/owner/05*` (store
close up on the ground), `ref/owner/08*` (from the receiver's side), `ref/owner/04*`, `ref/img/dvids_9641126.jpg`,
`ref/img/commons_t1_refuel_f35c.jpg`, `ref/img/commons_t1_prerefuel_f35.jpg`.

Build `model/remodel/part_store.py` (family `store`, budget 9,000 triangles), LEFT wing only:
- The store on the fixed axis (y 3.50, Z -0.84) with its aft lip at X -1.80: ogive nose with the ram-air turbine (hub
  + blades, static), cylindrical body with the real bands and access panels as geometry only where they have relief,
  boat-tail down to the lip. The aft end is CONTRACT geometry: lip outer radius 0.270, recessed cup with mouth radius
  0.226 and its bottom at X -1.55 (radius 0.214), dark cup floor (`_dark`), so the stowed basket tucks in and the lamps
  that `add_drogue.py` places on the aft rim (radius 0.24, X -1.815) sit on your rim, not in the air and not buried.
  Everything forward of X -1.5 may be real size and shape (`layout.STORE`). Round at 12 m: 48 sides.
- The pylon: the real store hangs further aft than the mod's (see `layout.py`); here the store is fixed, so the pylon
  runs from the wing's lower surface at y 3.5 (wing numbers: `layout.wing_at(3.5)`; ask `NOTES-wing_tail.md` for the
  lower-surface Z if it exists, else use the section thickness) down and FORWARD to the store's suspension lugs (30 in
  apart, around the store's middle). Make it look engineered: airfoil-section pylon with swept leading edge, a foot
  fairing on the wing, sway braces on the store, buried at least 30 mm into wing and store. The connector `Pylon1` stays
  at its contract point whatever the pylon looks like (the assembly stage creates it).
- Nothing of yours within 0.40 m of the straight line from the lip center to (-16.0, 3.5, -1.75) except the store's own
  aft end (C49), and nothing inside the cup that the hose or basket would poke through.
Render with `render_r.py --clay`: receiver, receiver_close, store_close, rear34_left_low, side_left, underside, plus your
own close cameras from behind-below and from the left side. A stand-in wing from `layout.py` is enough if
`part_wing_tail.py` is not ready (mark it as a stand-in, do not export it). Compare with the photos, iterate, copy your
four best clay renders to `(status page)/img/store_<view>.png`.
Report: files, triangle table, checks, what still differs from the photos, what you guessed.
