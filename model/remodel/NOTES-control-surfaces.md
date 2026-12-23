<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# part_wing_tail_cs.py: moving flaps, ailerons, spoilers (stages 1 and 3, 2026-12-23). Wing elevons on 15 / 16 were built and taken out again the same day: the owner meant tailerons, so pitch belongs to the fins
Copy of `part_wing_tail.py` (12-23 02:09) + `layout_cs.py` (= layout.py plus the new numbers). Test build: `build_cs_test.py`. Outputs `out_cs/`.
`blender -b --python-exit-code 1 -P part_wing_tail_cs.py -- --out out_cs --check --with fuselage,gear,store,hook` = part + all checks.

## Built (left side; right = mirror image, normals included)
| Surface | y | Chord | Argument (R / L) | Angle at 1 | Mesh |
|---|---|---|---|---|---|
| inner flaperon | 5.10-7.60 | 0.80 to TE | 9 / 10 | 30 deg down | `mq25_wing_tail_flaperon_inL/R` |
| outer flaperon | 7.60-10.20 | 0.80 to TE | 9 / 10, plus 11 / 12 | 30 down; aileron +-20, + = TE up | `mq25_wing_tail_flaperon_outL/R` |
| spoilers in / out | 5.10-7.60-10.00 | 0.50-0.70 | 21 | 60 deg up | `mq25_wing_tail_spoiler_in/outL/R` |
Inboard flap gone (plain skin, no line). Moving spoiler area 2.7 m2. Fixed tip starts at y 10.20. Chain, s = L / R:
`fold_s` (8) > `flap_in_s_frame` > `flap_in_s` > mesh; `fold_s` > `flap_out_s_frame` > `flap_out_s` > `aileron_s` > mesh; `fold_s` > `spoiler_in_s_frame` > `spoiler_in_s` > mesh, same for out (all with prefix `mq25_wing_tail_`).
Actions `9_flap_R_in`, `9_flap_R_out`, `10_flap_L_in`, `10_flap_L_out`, `11_aileron_R`, `12_aileron_L`, `21_spoiler_{R,L}_{in,out}`; keys at frames 0 / 100 / 200, linear, one channel (local Y, + = trailing edge up on both sides).
`fold_actions(False / True)` also calls `surface_actions`: every stage that switches the fold switches these too.

Contract: `surface_contract()` holds ALL surface arguments. The file applies `part_tail_cs` to itself (same line as the stock file since 14:47), so it also lists the fins (an argument that turns both, as 11 / 12, lists both); do not add the fins a second time.
`out_cs/contract_args_cs.json` is a snapshot with the fins in it; the build writes the live values.

## How
- Flaperons: full half-round nose about the hinge line, cove around it, upper / lower wing lips 20 / 32 deg ahead of the hinge (touch at 40 up / 64 down; used 20 / 50; 32 / 62 were swept without contact too, so there is room).
- All side cuts are square to the hinge line, not at constant y: with 4.5 deg of dihedral a cut at constant y would run 14 mm into the wing at 30 deg.
- End slits 5 mm, filled to 0.6 mm by a plate on the flaperon (`end_seal`). Spoilers lie in one closed bay 30 mm deep; plate 10 mm with 5 stiffeners; front edge cut back so it stands upright when open.

## Fins: untouched
Same source as the stock file: `fin_at`, `fin`, `Panel`, `Body`, `fillet`, `cove`, `slots` (now used by the fin only), `tip_rings`, `melt_normals`, `mirror_normals`, `body_skin`, `hang`, `fold_pivots`; constants `RUD_Y`, `FIN_SLOPE`, `TE_FIN`, `N_FIN`, `FIN_THIN`, `GAP`, `SIDE_GAP`, `NOSE`. `build` changed only in the wing's part of the loop.

## Paint must
- Bake with all surfaces neutral: automatic (`surf_r.visual()` calls `fold_actions(False)`).
- `surf_r.classify` runs on the new names (tested). `is_wing` does NOT cover `flaperon_*` / `spoiler_*`: add a second test for them in `detail_r` (lines, rivets, wear, root fade, AO `wings` group), `livery_r.orange`, `uv_r` (W_SEE weight for left undersides). Do not put them into `is_wing` itself: `fold_joint` stops when it finds no fold groove.
- Decals: the insignia on `outerL` top (x -0.99, y 6.5, 0.92 high) runs over the inner spoiler (x about -1.23 to -1.53 there): project it on `spoiler_inL` as well and keep it off the bay floor. The one under `outerR` ends at x -1.45, ahead of the flaperon (-1.68).
- Bay floor and walls, spoiler undersides and stiffeners, cove, round nose, end faces and seals come out as skin color with closed-pose AO = black. Seen when open: give them an open-pose AO (like the fold joint), bay and spoiler underside white or skin, cove and seals dark.
- `WING_SPARS`, `WING_RIBS`, the rivet row at 0.705 chord: move or clip lines that cross y 5.1-10.2 aft of 0.50 chord. Real gaps give the hinge lines; a thin dark line at 0.79 chord is optional.
