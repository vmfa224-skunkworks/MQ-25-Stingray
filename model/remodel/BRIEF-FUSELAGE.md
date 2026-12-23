<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Worker brief: the MQ-25 fuselage (the hard shape)

Read, in this order: `BRIEF-COMMON.md`, `PARTS.md`, `layout.py`, `RLIB.md`, `ref/REFERENCE.md` (all of it), then LOOK at
`ref/img/dvids_9641126.jpg`, `ref/img/dvids_9693925.jpg`, `ref/img/commons_t1_hangarbay.jpg` and owner pictures 01, 02, 05, 06, 07,
08, 09 (`ref/owner/`). `CONTRACT.md`: only C04, C06, C13, C19 and the amendments table concern you.

Build `model/remodel/part_fuselage.py` (family `fuselage`, budget 28,000 triangles):
- The body: one fair, closed loft from the pointed, faceted nose to the nozzle lip, with the razor chine running nose to
  tail as a real crease, the tall crowned top (shoulders sloping 25 to 30 deg down to the chine forward, concave toward
  the wing root), the flat keel between two sloped belly facets, the deepest belly at about x_ref 11.9 and the belly
  sweeping up to the nozzle. Fit FAIR curves through the control tables in `layout.py` (photo data, +-0.15 m: smooth them,
  keep the character). Highlights must flow: no ring-to-ring kinks, no faceting at 12 m.
- The dorsal inlet: a trough sunk into the crown (`layout.INLET`), shallow rounded start, deepening aft to a wide
  rounded-rectangle mouth under a thin lip that stands only slightly proud; a thin raised frame around the trough; a dark
  duct (`_dark`) curving down behind the lip so nobody sees through or sees a flat wall at the mouth.
- The nozzle: flat dark slot at the very tail (`layout.NOZZLE`), thin lips with real thickness, top edge slightly forward
  of the bottom, a dark tunnel at least 0.9 m deep; the fixed point (-7.62, 0, 0.12) must be inside the opening.
- Aft deck between the fins; sensor ball under the nose; three nose probes; small flush slot on the upper nose; top blade
  and mushroom antennas; belly blades (positions in REFERENCE.md section 2). No tailhook.
- `skin()` and the `ctx['body_cutters']` hook of PARTS.md rule 4, with a tiny self-test cutter (cut one dummy well with a
  door, check, render, then leave the test behind a flag).
- Wing root, fins, gear and store are other workers' parts: leave clean skin where they attach (wing leaves at
  `layout.WING_ROOT`, on the chine line; fins at `layout.FIN_ROOT_*`).
Render with `render_r.py --clay` (and `--wire` once) from side_left, top, front34, rear34_left_low, receiver, inlet,
nozzle_tail, underside, plus your own cameras matched to the two DVIDS photos and owner 09 (nose-on). Put your renders
next to the photos and compare outline by outline: side profile, planform, nose-on section. Iterate until the differences
you can still name are small ones. Copy your four best clay renders to `(status page)/img/fuselage_<view>.png`.
Report: files, triangle table, checks run, what still differs from the photos, what you guessed.
