<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# part_wing_tail.py: notes (2026-12-22)
Build: `blender -b -P part_wing_tail.py -- --out out_wing_tail [--with fuselage,...]`. Needs `part_fuselage.skin()` (or `ctx['body_skin']`, a
bmesh): the root fairings are a smooth union of the panel with that skin (ray casts), and the fairing's normals fade into the
body's. **Rebuild this part whenever the body skin changes.** Order inside `build()`: loft, slots, shading; right side = `R.mirrored`.

| Object | Triangles | Shells |
|---|---|---|
| `mq25_wing_tail_wingL` / `R` | 4,204 each | part inboard of the fold, inboard flap, stiffeners, truss |
| `mq25_wing_tail_outerL` / `R` | 2,756 each | folding panel, outboard flap, aileron, stiffeners, lugs |
| `mq25_wing_tail_finL` / `R` | 2,900 each | panel, ruddervator |
| total | 19,720 (budget 20,000) | |

The control surfaces are closed solids of their own inside those objects (not animated). Hinge lines are printed.

## For other families
Wing at y 3.5 (Blender Z, chord X -0.11 .. -1.99; nothing ahead of or behind it):

| X | +0.50, +0.25, 0 | -0.25 | -0.50 | -0.75 | -1.00 | -1.25 | -1.50 | -1.75 | -2.00, -2.20 |
|---|---|---|---|---|---|---|---|---|---|
| lower Z | off the wing | 0.365 | 0.333 | 0.324 | 0.335 | 0.363 | 0.402 | 0.436 | off the wing |
| upper Z | off the wing | 0.527 | 0.559 | 0.576 | 0.580 | 0.570 | 0.543 | 0.502 | off the wing |

Inboard flap: y 2.45..4.15, cut line X about -1.48 at y 3.5. Keep the pylon top ahead of it or accept that it bridges the slot.

Tips (left; right = -y): wing LE (-1.10, 11.45, 1.07), TE (-1.95, 11.45, 1.07); fin LE (-6.05, 4.70, 1.45), TE (-7.40, 4.70, 1.45). Flat vertical
streamwise faces with a 6 mm rim. Highest skin of this family Z 1.488 (fin).

Gear wells: the wing solid runs inboard to |y| 1.55. Its underside inside the body is only about 0.02 to 0.15 m above the belly skin for
X +0.2 .. -1.2 and |y| 1.60 .. 1.85. A main well that reaches outboard of |y| 1.55 will show it.

## Numbers chosen
Dihedral from layout (0.0787 = 4.5 deg). Section supercritical, 49 points; TE 8 mm (fin 6 mm). Fin slope 18.5 deg: best line through
layout's root points with the tip fixed. Fin runs inboard to |y| 0.86; innermost ring 64 mm or more inside the body, clear of the nozzle liner; wing 130 mm.
Both roots (third fix, fitted to the pass-2 skin): one grid row lies exactly on the line where the fairing comes out of the body, at every chord
station (`Panel.align` / `warp`; `pt(y)` is the surface, sliding a vertex along the span does not change the shape). That is what keeps the join
free of sawtooth. Fin fairing made smaller, like photos 10, 12 and 19: upper fillet 0.07 (was 0.20), short leading-edge flare (shorter still in R2), trailing edge runs
almost straight to a clean corner on the chine at X about -7.2 (its last 0.7 m rise 33 mm to meet the chine). Wing fairing size unchanged.
Fin nose is shaded round over the whole span; other angle-made sharp edges start at |y| 1.80. Against the previous version: fin outboard of
|y| 1.86 within 0.15 mm, wing outboard of 2.45 within 0.01 mm (before R2).
Slots 7 mm at the skin with a round cove; nose-to-cove clearance goes down to 2 mm at the lips. Flap / aileron split: 7 mm at y 7.80.
Knuckle (R2) crown y 4.42, 0.130 high, y 3.90..5.00, one cosine arch across the span and one soft arch from LE to TE (was 0.155 with a flat top
and steep flanks: dark band beside a bright ridge). Fold groove y 4.42 (`FOLD_Y`), on the crest, 6 mm wide, 8 mm deep. The hump is REAL: it stands on the upper surface in
owner 01, 02, 06, 10, 16, 19 and web2/twz18_jad9131. A flat wing instead = `KNUCKLE h=0` (builds clean, not used).
Fin leading-edge root (R2): the LE comes down to the chine over 0.80 m of span (was 0.36), root flare 0.22 at most (was 0.64), so the upper skin has
no ridge there; upper corners take their shading from the upper body skin only, lower corners from the lower. Skin moved up to 28 mm for |y| < 2.36,
nothing further out. The right side is the mirror image of the left, shading normals included (`mirror_normals`).

## Departures from the brief / layout
- Knuckle stands only 10 mm ahead of the LE: both DVIDS photos show an almost straight LE there. It is centered at y 4.42, outboard part of 4.20..4.50.
- t/c tapers further than layout: wing tip 0.082 (layout 0.10), fin tip 0.059 (0.09), because the photos show almost flat tips.

## Guessed
Section shape, groove position on the inboard flank (owner 06; the EDM photo shows a line on the outboard side), control-surface spans
(layout estimates), ruddervator span y 1.86..4.58, fin root fillet size, all undersides of the fairings.

## Wing fold (R3)
Argument `WING_FOLD_ARG` = 8 (confirmed from stock models), frame = 100 + 100 x value, 0 = spread, 1 = folded; actions `8_wing_fold_L` / `_R`,
linear, a key every 0.1, one Euler channel. `mq25_wing_tail_fold_<s>_frame` (static: hinge point, direction) > `mq25_wing_tail_fold_<s>` (turns about
its own Y) > `mq25_wing_tail_outer<s>` (mesh in the pivot's space, no parent-inverse), as in part_gear.py. Hinge point (-1.0, +-4.42, 0.773), on the
skin over the fold line; hinge line level, turned -4.65 deg on BOTH sides (nose end to the right); 158.6 deg: left panel aft, right panel ahead.
**Frame 200 = gear down AND wings folded.** A stage that poses the aircraft at frame 200 calls `part_wing_tail.fold_actions(False)` first and
`fold_actions(True)` before the export, or reads the wing at frame 100. build_mq25_r.py and lightpos_r.py handle this
since 2026-12-23 02:06 (they read the names below; the first patch file for them is obsolete and deleted).
Read `FOLD_Y`, `FOLD_PIVOT`, `FOLD_OUTER`, `WING_FOLD_ARG` from part_wing_tail.py, do not retype them.
Spread = R2 except that the fold line moved from y 4.27 to 4.42 (skin away from the line unchanged, normals within 0.001). The cut is in the floor of the fold groove; the truss lies inside the panel's pocket.
Folded: top Z 3.09 = 4.55 m above the mod's ground (-1.46), 4.79 m above the ground of the photos (-1.70); width 9.33 m (published 9.54).
Least clearances over 0..1 in steps of 0.05 (edges sampled every 3 cm), all at 1.0: panel to panel 0.31, body 0.68, dorsal antennas 0.94, pylon 0.72,
fins 3.5, gear 1.30 m; store 1.19 m (spread). Panel, lugs, stub and truss never cross.
MEASURED (camera fit of owner 05 in its 4077 px original, owner 14, commons_t1_deck1, commons_t1_deck2, twz deck-handling; errors are the fit's own):
hinge yaw -4.5 +-0.3 left, -4.75 +-0.3 right; angle 159.3 +-0.5, 159.6 +-0.3; tips Z 2.92; hinge |y| 4.48, Z 0.76; fold line |y| 4.41; ground Z -1.70.
CHOSEN: 158.6 deg, 1 deg less than the photos, so that the height is the published 4.79 m over the real ground. Forcing Z 3.33 doubles the misfit.
The panel's pocket is 0.165 deep and ends 11 mm before the slot of the outer flap (FLAP_OUT starts at y 4.60: no need to move it, but neither the
pocket nor the flap can grow toward the other). The build stops if any part of the joint stands out of the skin.
The published width probably includes the T1's outside braces. GUESSED: stiffeners, lugs, truss layout, pocket depths, both sides moving in step.
LEFT OUT: the big truss braces outside the joint (nowhere to go when spread), drooped flaps.
