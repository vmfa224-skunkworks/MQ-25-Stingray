<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Worker brief: the MQ-25 wing and V-tail

Read, in this order: `BRIEF-COMMON.md`, `PARTS.md`, `layout.py`, `RLIB.md`, `ref/REFERENCE.md` (all of it), then LOOK at
`ref/img/dvids_9693925.jpg` (planform, root fairing, fold knuckle, fins), `ref/img/dvids_9641126.jpg`, and owner pictures 01, 02,
04, 05, 06, 08, 09 (`ref/owner/`). `CONTRACT.md`: C05 (tip skin at y = +-11.45) and amendment A1 concern you.

Build `model/remodel/part_wing_tail.py` (family `wing_tail`, budget 20,000 triangles for both sides together):
- Wing: straight-tapered, high-aspect panel per `layout.WING_ROOT / WING_TIP / wing_at()`, 4.5 deg dihedral, a real
  section (supercritical-looking, rounded leading edge resolved by >= 5 points, trailing edge 6 to 10 mm thick), square
  streamwise tip cap, no winglet. Inboard of `WING_ROOT['y']` the solid grows into the ROOT FAIRING: chord stretching
  forward and aft and thickness swelling in a concave blend, running on inside the body to `layout.WING_BURY_Y` (the body
  is another worker's solid: at y 1.55..2.1 the chine is at about Z 0.22..0.27, half-width in `layout.CHINE_HALF_WIDTH`).
  Look hard at the yellow root area in the above-left photo: that fairing is what makes the wing look grown out of the body.
- Fold knuckle fairing at `layout.FOLD` (bulge above and slightly ahead of the leading edge) and the fold joint line as a
  thin real groove. NO fold animation, no new arguments.
- Flaps (two per side) and aileron as separate closed solids in real slots (`rlib.cut_control`, 6 to 8 mm gaps, round
  noses), at rest (no deflection, no animation). No spoilers (none visible in any picture).
- V-tail: two flat panels 18 deg above horizontal per `layout.FIN_*`, square tips, thin section, ruddervators (rear 30 %)
  as separate solids at rest, roots buried in the aft body with a small fillet.
- Left wing = right wing mirrored (the store and pylon under the left wing are another worker's).
- Report in `NOTES-wing_tail.md` the wing lower-surface Z at y 3.5 for X +0.5 .. -2.2 (the pylon worker needs it), the
  tip leading-edge and trailing-edge points (the light stage needs them), and the fin tip points.
Render with `render_r.py --clay` (and `--wire` once): receiver, receiver_close, rear34_left_low, top, underside, side_left,
front34, plus your own close-ups of the root fairing, a flap slot from behind-below, the knuckle, a fin root. If
`part_fuselage.py` does not exist yet, stand in for the body with a simple chined loft from the `layout.py` tables (in your
own file, clearly marked as a stand-in, not exported). Compare with the photos, iterate, and copy your four best clay
renders to `(status page)/img/wing_tail_<view>.png`.
Report: files, triangle table, checks run, what still differs from the photos, what you guessed.
