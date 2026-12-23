<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# part_fuselage.py: notes (2026-12-22)
Build: `blender -b -P part_fuselage.py -- --out out_fuselage [--selftest] [--preview] [--with a,b]`. Compare with photos:
`blender -b out_fuselage/fuselage.blend -P overlay_fuselage.py -- out_fuselage` (cameras of ref/camera_fit.py, saved in photo_cams.json).

Pass 2 (2026-12-22): section, aft body, nozzle and inlet redrawn from ref/DATUM.md. 80 points per ring still: 0 keel, 13 left chine,
40 crown, 67 right chine. Upper section = crowned deck, shoulder fillet, flat side facet, narrow chine flare (table `UP`, faired in x);
each has its own mesh columns, so the shoulder runs nose to tail as a soft crease. Lower = clamped cubic B-spline.
`Sec(x_ref)`: `.w .zt .zb .zc` half-width, crown, belly, chine; `.ys` shoulder corner; `.z_at(y)` upper skin; `.low(t)` lower skin.

| x_ref | half-width | top | belly | chine | shoulder corner y |
|---|---|---|---|---|---|
| 0 | 0.40 | 0.01 | -0.02 | 0.00 | 0.30 |
| 2 | 0.99 | 0.66 | -0.44 | 0.03 | 0.45 |
| 5 | 1.68 | 1.18 | -0.47 | 0.19 | 0.74 |
| 8 | 2.08 | 1.38 | -0.46 | 0.28 | 0.99 |
| 10 | 2.08 | 1.44 | -0.48 | 0.31 | 1.02 |
| 12 | 1.88 | 1.42 | -0.53 | 0.31 | 0.96 |
| 13.6 | 1.55 | 1.26 | -0.42 | 0.28 | 0.87 |
| 14.5 | 1.30 | 1.04 | -0.16 | 0.28 | 0.81 |
| 15 | 1.14 | 0.86 | 0.04 | 0.29 | 0.78 |
| 15.5 | 0.97 | 0.64 | 0.26 | 0.30 | 0.74 |

Nozzle slot: Z 0.29 to 0.61, half-width 0.83 at the floor, 0.69 at the top; bottom edge X -7.75, top edge X -7.63; 1.0 m deep. The chine runs
past it as two points. The fixed exhaust point (-7.62, 0, 0.12) is now BELOW the skin (orchestrator's decision, kept disagreement).
Inlet: trapezoid mouth, half-width 0.33 in front, 0.61 near the lip (corners rounded to 0.52), in a rolled collar 0.17 to 0.25 wide; lip nose 0.10
below the crown. Trough floor 0.53 below the crown.
Fin root: skin |y| 1.33 (X -5.85), 1.20 (X -6.35), 0.95 (X -7.25) at Z 0.41. Wing root at Z 0.30: 1.93 (X 0.8), 2.08 (X -0.8).
The belly is 15 mm lower and flatter-bottomed at x 8.6 to 10.2 than the photos ask, to keep the main tires clear of the doors.
Cutters run on the full body bmesh (inlet and nozzle pockets already in it); shading after cuts is restored from the uncut skin.
Guessed: duct path, trough depth, antenna sections, blade sizes. Not modeled: oval recess ahead of the aft grilles, arresting hook.
Normals after cuts come from the uncut skin WITHOUT its tail cap (the cap's normal used to land on the nozzle lip: light/dark step). Vertex order of the cut body varies from run to run (well booleans); positions and faces do not.
