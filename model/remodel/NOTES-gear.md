<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# part_gear.py: notes (2026-12-22; R4 carrier round 2026-12-23 below, it supersedes the R1 table, launch bar and box numbers)

## R6 (2026-12-23): the launch bar as the game poses it (owner's video; `old/part_gear_r5.py` = before). Supersedes the bar numbers under R4
- **Fault seen**: from the squat on (clip 176 to 177 s) the T-head hovers over the shuttle. Head 0.30 m over the deck (model: 0.295), shuttle top about 0.12 (+-0.02), front edge about 0.72 m ahead of the
  nose wheel contact (+-0.05; pixels, tire diameter as the scale). At 0.80 (169.5 s) it already stood about 0.1 m too high. No deck or tire contact; bar-down and retract look fine.
- **Argument 85 at the hold does not look solved from our connectors.** Ours and the C-2A (run 9), with quite different bars, both follow 85 = 0.784 + 3.0 x pitch (rad) within 0.002; the S-3B 0.749 + 3.0 x pitch.
  All three end at pitch -1.03 deg. A fit to logged numbers, not known game logic: read 85 at the hold again on the next server run.
- **Change**: bar 0.755 m (was 0.66), 14.5 deg up at 0 (was 17), and 85 now turns on a curve (`BAR['curve']`, 22 keys): fast to 0.6, nearly level from 0.70 to 1.0. Head over the wheel bottom: 0.138 at 0.70, 0.132 at the
  hold, 0.120 at 0.80, 0.090 at 1.0. So the look no longer hangs on the exact value. `LAUNCH_BAR_CONNECTED` stays 0.80. Pin, nodes, actions, holdback unchanged.
- Clearances: belly 28 mm at full compression (bar up), tires 76 mm, folded to the nearest door 69 mm, front door 20 mm at gear argument 0.40 of the swing (0.1 steps).
- In the game the aircraft rolls forward over the shuttle with the bar going from 1.0 to 0.80: the head may brush through the shuttle's top for a moment. Not testable here.

## R4: struts, steering, wheel spin, launch bar, connectors
Total 19,074 triangles, 43 objects (stout launch bar: yoke, I-section 62 x 46 mm tapering to 52 x 40, T-head 0.20 m; 660 triangles; 19 mm off the belly at full compression, bar up). Numbers: `layout.py`, block "AS BUILT, gear". R3 version kept as `old/part_gear_r3.py`.

**The R4 actions are OFF after `build()`** (as the wing fold is): frame 200 = every argument 1 would paint a compressed, steered gear. The legs stand parked at every
frame. Before the export call `part_gear.carrier_actions(True)` (works on a reopened file). `out_gear/gear.blend` is saved WITH them: pose it by argument, not by frame.

Node order (all `mq25_` empties; every one moves about / along its local Y; `<name>_frame` = static direction):
- N: `gearpivot_N` (0) > `gearsteer_N` (2) > `gearshrink_N` (0) > `gearstrut_N` (1) > { `gearwheel_N` (101); `gearbar_N` (0, folds the bar for the bay) > `gearlaunchbar_N` (85) > `launch_bar_point`; `holdback_bar_point` }
- L / R: `gearpivot_x` (5 / 3) > `gearshrink_x` (5 / 3) > `gearstrut_x` (6 / 4) > `gearwheel_x` (103 / 102)
- torque links: `gearlinkAup_x` (gear argument) > `gearlinkA_x` (strut argument) = upper link; `gearlinkBup_x` > `gearlinkB_x` = lower link, on the strut empty.
- **Shrink**: the bay fits the parked leg length only (nose tire 3.25 against a well end at 3.19). The strut hangs `normal` longer in the air, so retraction pulls it in by `normal` over
  gear argument 1 .. 0.40. Folded wheels lie exactly where they did in R3. Whether the real MQ-25 shrinks its struts is not known.
- Static / folded-aircraft exports must pose 1 / 4 / 6 at `layout.GEAR_PARKED`, not 0.

Conventions read from model keys on the Linux box (`(local copies of game models)`, `c2a_model`): +2 = nose wheel LEFT in all nine models that key it (F/A-18C, F/A-18A, F-14, A-6E, MQ-9, KC-135, KC-130, C-2A, KC-10);
101-103 rising = rolling forward in every model that keys them; 102 = right, 103 = left in ED's F/A-18C and MQ-9, the other way round in A-6E, C-2A, KC-10 (third party). Not seen in the game on our type.

Strokes: flight photo dvids_9641126 gives collar-to-axle about 0.53 m (nose) and 0.71 m (main); ours parked 0.33 and 0.45, so `normal` 0.20 / 0.24. Above parked only 0.10 / 0.12 is left before the
stowed bar meets the belly and the fork block nears the collar. REFERENCE.md's 0.5 m extension does not fit this short leg.

Launch bar: pin on the sliding part (as in the C-2A and A-6E models); in the photos it hangs on the steering collar, which does not slide. 0.66 m long (photo about 0.70), 17 deg up at 0 (photo about 34: ours would
enter the belly at full compression, the mod's nose gear is shorter). At 0.80 the T-head is 0.667 m ahead of the contact point and 0.25 m over the ground, NOT the scoped 0.49: that number came from a
Hornet posed with the strut extended. C-2A 0.2 to 0.3, A-6E about 0.14 with the strut loaded. Holdback 0.240 m aft, 0.290 m up, between the tires (scoped 0.63 is where the torque links are).

Known contact: above 60 deg of steering (tested 60 and 75) the bar, at argument 0 to 0.4, passes through the open nose side door. Clear at 0.8 and 1.

---
## R1 to R3

Build: `blender -b -P part_gear.py -- --out out_gear [--with fuselage,wing_tail,store] [--check]` (`--force` = save although a check failed).
Assembly: `part_fuselage.build(mat, {'body_cutters': [part_gear.cut_wells]})` and `part_gear.build(mat, ctx)`; `ctx['body_skin']` (bmesh, uncut) is
optional, default `part_fuselage.skin()`. Without the cutter the doors lie on an uncut belly. Modeled gear down; `build()` leaves the scene at frame 200.

| Objects `mq25_gear_*` | Triangles |
|---|---|
| legN / legL, legR | 3,036 / 2,578 each |
| tireN_dark (pair) / tireL_dark, tireR_dark | 2,432 / 1,368 each |
| chromeN, L, R (pistons, separate so that they can be painted) | 80 each |
| launchbar | 116 |
| brace{N,L,R}_up / _low | 112 / 140 each |
| doorNL, NR / NF / LO, RO / LI, RI | see check_scene (left and right differ by a few: each is cut from its own side of the skin) |
| wells (ribs, rails, leg brackets; static) | 580 |
| sealN_dark, sealL_dark, sealR_dark / sealF_dark / sealB_dark | 14 each / 26 / 156 |
| total | 18,086 (budget 18,100) |

## Geometry
- Nose: hinge (4.65, 0, -0.06), folds 90 deg aft. Mains: hinge (-0.86, +-1.15, 0.028), one 100 deg turn about the skew axis
  (-0.716, 0.650, -0.256) (left): the wheel goes aft AND inboard and lies flat, outer face down, center at (-1.92, 0.77, -0.13).
  A pure inboard fold does not fit: two 0.80 m wheels on 1.1 m legs would meet at the centerline.
- Wells: nose X 4.915..3.19, |y| < 0.365, ceiling Z 0.40; mains X -0.72..-2.39, |y| 0.30..1.42, ceiling Z 0.46, stepping down under the
  inlet duct inboard of |y| 0.58 (`M_CEIL`).
- Doors 18 mm thick, 4 mm gap (R2: hinge line 4 mm outside the lowest skin along the hinge edge; open doors hang 8 to 14 mm clear); opened 96 (NL, NR), 100 (NF), 98 (LO, RO), 82 (LI, RI) deg, fully open at argument 0.12.
- Cells, gear down: FRONT x 4.45..4.85, y +-0.18, z -1.36..-0.06; LEFT x -1.20..-0.70, y 1.02..1.41, z -1.29..0.04; RIGHT mirrored.

## Animation nodes (arguments 0 / 3 / 5 only, keys frame 0..200, value(0) = value(100))
Each animated empty turns about its own local Y only. Skew axes get a static parent empty `<name>_frame` that holds the direction, so
interpolation is the same in Blender and DCS. Mesh vertices are in pivot space, parent-inverse is identity (`make_object(parent=, pivot=)`).
`mq25_gearpivot_N/L/R` = actions `0_gear_N`, `5_gear_L`, `3_gear_R`, 3 linear keys. Extra: `mq25_gearbar_N` (launch bar folds onto the leg),
`mq25_gearbraceA_*` / `B_*` (folding braces, linkage solved, 22 keys), `mq25_geardoor_NL NR NF LO LI RO RI` (`0_door_NL` ...).

## Departures and guesses
- Launch bar points forward and UP (tip high) at rest, as in all photos; the reference sheet says forward-down.
- Forward nose door is hinged on the body at the well's front edge, not on the strut (a strut panel would hit the well front when folded).
- Guessed: retraction path, well sizes, brace folding, door stiffeners, brake, lights on the main legs, hole count detail on the hubs.

## R2 (2026-12-23): closed doors
- Outer face = the cut-out piece of the skin. The skin's quads under a door or well are split along Blender's shading diagonal BEFORE cutting (`_facets`), so
  door and body edge are pieces of the same flat triangles: 0.00 mm off, normals within 0.05 deg of the uncut skin everywhere, rim included.
- In clay (gear up, two light directions, also from the exported R1 file) only the gap lines show. The pale / dented rectangles of R1 were PAINT: `detail_r.bake_ao` baked the
  doors at frame 200 (open, against the body). Mean AO on the outer faces in R1: NF 0.50, NL / NR 0.70, LO / RO 0.85, LI / RI 0.90; belly 1.00. Baked closed: 1.00 on all.
- For the paint: bake `mq25_gear_door*` at frame 100 (closed) with legs, tires, braces hidden, body visible, and use that for the outer faces. Outer faces, by position at
  frame 100: face center within 1 mm of `part_fuselage.skin(True)` and face normal within 15 deg of the skin's. Everything else on a door is inside / rim / stiffener.
  Evaluate world-position noise and panel lines for them at frame 100 too.
- Seals `mq25_gear_seal*_dark`: thin dark strips behind the door-to-door seams, so that nobody looks past the door edges into the white wells. N hangs on doorNL, L on doorLI,
  R on doorRI (children of those pivots). F (nose cross seam) is fixed between the well walls: the doors on its two sides turn about lines square to each other, a strip on
  either would cut the other. With the gear down F shows as a thin dark bar across the front of the nose well. `--check` shoots 85,000 rays from below through the seams.
- `mq25_gear_sealB_dark`: fixed dark ledge all round each of the three wells, behind the door-to-body gap (24 mm wide, foot at the door's inner face). `--check` now shoots 794,000 rays through
  EVERY gap, up to 40 deg off vertical; the well walls count as dark down to 30 mm below the skin (surf_r.GAP_DEEP: do not make that smaller).
- The pale sliver in the main door seam was a door's white inner face standing 1 mm out into the gap (one inner point near the rim, both sides alike); such points are now held 10 mm inside.
