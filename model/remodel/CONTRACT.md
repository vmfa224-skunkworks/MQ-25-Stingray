<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# MQ-25 remodel contract (measured on model 0.37, `model/out/mq25_v37/mq25.edm`, and `entry.lua` block `V224_MQ25`)

Check: `python3 model/remodel/check_contract.py NEW.edm [OLD.edm]` (OLD defaults to 0.37). IDs below = checker IDs.
`M` = manual line (no machine check). Owner column: **AIR** = AIRFRAME (rebuilt, must match), **HOSE** = HOSE-RIG
(comes from `model/add_drogue.py` unchanged).

Axes: **EDM** x forward, y up, z right. **Blender** x forward, y left, z up. EDM = (Bx, Bz, -By). Meters.
The Lua positions are in EDM axes.

## Frame and bounds

| ID | Own | Requirement |
|---|---|---|
| C01 | AIR | File name `mq25.edm` (Lua `shape = 'mq25'`). |
| C02 | AIR | Left/right symmetric about z_EDM = 0 (extent within 20 mm). 0.37: -11.502 .. +11.502. |
| C03 (M) | AIR | Origin and axes unchanged: all the fixed points below are measured from it. The origin is on the centerline; ground is at y_EDM = -1.46 with gear down. |
| C04 | AIR | Length: Lua 15.5. 0.37: 15.450 (x -7.700 .. 7.750). Limit +/-0.15 (1 %; 0.37 is 0.05 short). |
| C05 | AIR | Span: Lua 22.9. 0.37: 23.004 (wingtip skin +/-11.45, nav lenses +/-11.502). Limit +/-0.15 (lenses proud of the tips add 0.10). |
| C06 | AIR | Height, gear down: Lua 3.0. 0.37: 3.030 (y -1.46 .. 1.57, fin tips). Limit +/-0.10. |
| C07 | AIR | (INFO) Bounds gear down, EDM (-7.700,-1.460,-11.502)..(7.750,1.570,11.502); Blender (-7.700,-11.502,-1.460)..(7.750,11.502,1.570). |

## Connectors

All are checked at 14 argument poses (rest, gear down, 42, 43, 44, 72, 900-948) within 1 mm / 0.01 deg, with the same
parent chain. All axes are identity (local X forward, Y up, Z right in EDM) except `Drogue1`. None moves with any
argument except `Drogue1`.

| ID | Own | Name | EDM (x, y, z) | Blender (x, y, z) | Parent / use |
|---|---|---|---|---|---|
| C08 | AIR | BANO_1 | -0.53, 0.09, -11.45 | -0.53, 11.45, 0.09 | root; left tip nav light (red), Lua omnilight |
| C09 | AIR | BANO_2 | -0.53, 0.09, 11.45 | -0.53, -11.45, 0.09 | root; right tip (green) |
| C10 | AIR | BANO_3 | -7.62, 0.36, 0 | -7.62, 0, 0.36 | root; tail centerline above nozzle (not used by the Lua now) |
| C11 | AIR | BANO_4 | -0.50, -0.66, 0 | -0.50, 0, -0.66 | root; belly strobe (Lua) |
| C12 | AIR | BANO_5 | -2.00, 0.67, 0 | -2.00, 0, 0.67 | root; top red beacon (Lua) |
| C13 | AIR | Engine_1 | -7.62, 0.12, 0 | -7.62, 0, 0.12 | root; nozzle |
| C14 | AIR | REFUEL_DROGUE | -1.80, -0.84, -3.50 | -1.80, 3.50, -0.84 | root; store exit. `add_drogue.py` reads it; the first stage creates it |
| C15 | AIR | Pylon1 | 0.20, -0.54, -3.50 | 0.20, 3.50, -0.54 | root; pylon top (the MQ-25 Lua declares no pylons) |
| C16 | HOSE | Drogue1 | see next table | see next table | basket (args 44, 43, 42) |
| C17 | AIR | Exactly these 9 (missing = FAIL, extra = reported). | | | |

`Drogue1` (0.37). Local axes at rest, in EDM: X = (1,0,0), Y = (0,0,-1), Z = (0,1,0) (Blender empty roll -90 deg);
scale 0.6 at arg 42 = 0, 1.0 from 0.1.

| Pose | EDM (x, y, z) | Blender (x, y, z) |
|---|---|---|
| rest (42 = 0) | -1.450, -0.840, -3.500 | -1.450, 3.500, -0.840 |
| 42 = 0.5 | -8.900, -1.295, -3.500 | -8.900, 3.500, -1.295 |
| 42 = 1 | -16.000, -1.750, -3.500 | -16.000, 3.500, -1.750 |
| 42 = 1, 43 = +1 (basket up) | -15.942, 0.730, -3.500 | -15.942, 3.500, 0.730 |
| 42 = 1, 44 = +1 (to the right) | -15.784, -1.750, -1.034 | -15.784, 1.034, -1.750 |

## Lua points

| ID | Own | Requirement |
|---|---|---|
| C18 | HOSE | `Drogue1` at 42 = 1 = Lua `refueling_points` pos {-16.0, -1.75, -3.5} (basket center; Blender (-16, 3.5, -1.75)). |
| C19 | AIR | `Engine_1` = Lua `nozzle` {-7.62, 0.12, 0}. |

## Arguments (56 in 0.37: 0, 3, 5, 42, 43, 44, 72, 900-948)

**There is no wing fold, no gear door, no hook (arg 25), no control surface, no damage argument, and no light argument**
(190-198 are named in the Lua, but 0.37 has nothing keyed on them: lenses and fake lights are steady).

| ID | Own | Arg | Node(s) / kind | Keys | Sense |
|---|---|---|---|---|---|
| C20 | AIR | list | exactly the 56 above | | missing or extra = FAIL |
| C21 | AIR | 0 | `ar_mq25_gearpivot_N`, rotation | -1, 0, 1; value(-1) = value(0) | **1 = down** (bind pose), 0 = up. Folds aft 99.5 deg about the lateral axis; hinge Blender (4.49, 0, -0.29) / EDM (4.49, -0.29, 0) |
| C22 | AIR | 3 | `ar_mq25_gearpivot_R`, rotation | same | 1 = down. Right main folds inboard 131.5 deg about the longitudinal axis; hinge Blender (-1.10, -0.710, -0.29) / EDM (-1.10, -0.29, 0.710) |
| C23 | AIR | 5 | `ar_mq25_gearpivot_L`, rotation | same | 1 = down. Left main, mirror; hinge Blender (-1.10, 0.710, -0.29) / EDM (-1.10, -0.29, -0.710) |
| C24 | HOSE | 42, 43, 44 | basket, hose, reel pieces, swing pivots (30 animated nodes) | 42: 0..1; 43, 44: -1..1, 10 deg per unit | 42 = hose out (1 = trailed); +43 basket up; +44 toward right wing |
| C25 | HOSE | 72 | `v_mq25_lamp_amber_on`, `v_mq25_lamp_green_gate` (visibility) | amber 0.90..1.0001; green gate 0..0.11 (plus 42 in 0.60..0.98) | store signal lamps |
| C26 | HOSE | 900-947 | 24 joints x 2 (`ar_mq25_hose_j<n>a/b`) | -1..1, 30 deg per unit | even = up/down, odd = left/right |
| C27 | HOSE | 948 | `al_mq25_hose_payout` + 5 paygate visibility nodes | 0..1 (0.5 m aft at 1) | payout |
| C28 | HOSE | | hose, basket and lamp geometry (material `Drogue`, 14,480 posed vertices) identical within 1 mm at 14 poses | | |
| C29 | HOSE | | store-exit pivot `ar_mq25_swing43` at EDM (-1.80, -0.84, -3.50) / Blender (-1.80, 3.50, -0.84) | | |
| C53 (M) | HOSE | | `python3 model/check_chain37.py NEW.edm model/out/mq25_v35b/mq25.edm model/out/mq25_v37/chain37_poses.json` (it prints, it has no exit code): compare with `model/out/mq25_v37/check_chain37.txt` (joint args all 30 deg, Drogue1 diff 0, hose new-vs-old <= 4e-5 m, gap 0, store radius 0.268, joint measured-vs-hand 0.08 mm) | | |

## Collision shells

| ID | Own | Requirement |
|---|---|---|
| C30 | AIR | Exactly 8, these names: CREW_1, FUSELAGE_TOP, ENGINE, WING_L, WING_R, FRONT_GEAR_BOX, LEFT_GEAR_BOX, RIGHT_GEAR_BOX (the Lua damage cells). |
| C31 | AIR | The five airframe cells on the root (static); FRONT on arg 0, RIGHT on arg 3, LEFT on arg 5 (retract with the gear). |
| C32 | AIR | No shell within 0.05 m of the ground (y_EDM >= -1.41 gear down). 0.37 lowest: -1.367. |
| C33 | AIR | (INFO) Boxes may be resized to the new shape; 0.37 boxes below. |

0.37 boxes, gear down (EDM min .. max; Blender = (x, -z, y)):

| Shell | EDM | Blender |
|---|---|---|
| CREW_1 | (3.875,-0.62,-0.60)..(7.75,1.57,0.60) | x 3.875..7.75, y +/-0.60, z -0.62..1.57 |
| FUSELAGE_TOP | (-4.65,-0.62,-0.60)..(3.875,1.57,0.60) | x -4.65..3.875, y +/-0.60, z -0.62..1.57 |
| ENGINE | (-7.75,-0.62,-0.60)..(-4.65,1.57,0.60) | x -7.75..-4.65, y +/-0.60, z -0.62..1.57 |
| WING_L | (-7.75,-0.06,-11.45)..(6.20,0.06,-0.60) | x -7.75..6.20, y 0.60..11.45, z +/-0.06 |
| WING_R | (-7.75,-0.06,0.60)..(6.20,0.06,11.45) | x -7.75..6.20, y -11.45..-0.60, z +/-0.06 |
| FRONT_GEAR_BOX | (4.40,-1.36,-0.15)..(4.90,-0.29,0.15) | x 4.40..4.90, y +/-0.15, z -1.36..-0.29 |
| LEFT_GEAR_BOX | (-1.30,-1.367,-1.696)..(-0.62,-0.12,-0.527) | x -1.30..-0.62, y 0.527..1.696, z -1.367..-0.12 |
| RIGHT_GEAR_BOX | (-1.30,-1.367,0.527)..(-0.62,-0.12,1.696) | x -1.30..-0.62, y -1.696..-0.527, z -1.367..-0.12 |

## Materials and textures

| ID | Own | Material (EDM) | Textures (slot: name) |
|---|---|---|---|
| C34 | AIR | `Airframe` (def_material) | 0: `mq25_navy_tps`. Extra slots (normal, RoughMet) allowed. No normal/RoughMet exists in 0.37 |
| C35 | HOSE | `Drogue` (def_material) | 0: `mq25_drogue` |
| C36 | AIR | `DrogueGlow` (def_material, self-illumination 6.7) | 0 and 8: `mq25_drogue` |
| C37 | AIR | unnamed `fake_omni_lights2` x1, `fake_spot_lights2_wdir` x2 | 0: `v224_fakelight`. Omni: size factors (8 px, 10000 m), luminance 167; spots: 4.6 px, 10000 m, luminance 133, cones 45/62 and 55/72 deg |
| C38 | AIR | No other materials. | |
| C50 | AIR | Every material named by the three liveries exists (all three name only `Airframe`, slot 0). | |
| C51 | AIR | Base texture names unchanged; a new one must be added to `release/build_mq25_ozp.py` (copies by name). | |

Liveries (`mod/V224_Drones/Liveries/V224_MQ25/<id>/description.lua`):

| Livery id | Name | `Airframe` texture | File |
|---|---|---|---|
| navy_tps | US Navy - Tactical Paint Scheme, low-vis WK 501 (default) | `mq25_navy_tps` (true = aircraft's own) | `Textures/mq25_navy_tps.dds` |
| navy_gray | US Navy - plain gray, no markings | `mq25_navy_gray` | `Liveries/V224_MQ25/navy_gray/mq25_navy_gray.dds` |
| navy_test_orange | US Navy test - high-vis orange wingtips, NAVY | `mq25_navy_test_orange` | `Liveries/V224_MQ25/navy_test_orange/mq25_navy_test_orange.dds` |

Other shipped textures: `Textures/mq25_drogue.dds`, `Textures/v224_fakelight.dds`. All DDS are BC7 (texconv); liveries 4096.

## Lights

| ID | Own | Requirement |
|---|---|---|
| C39 | AIR | 8 fake lights, same kind, color, size (table). |
| C40 | AIR | Positions within 150 mm of 0.37 (moves > 1 mm are listed), spot directions unchanged. |
| C41 | AIR | Glowing lens/slime geometry in `DrogueGlow`, static, no argument (0.37: 912 triangles). |

Fake lights (`lights_mq25.json`; names are not stored in the EDM):

| Name | Kind / color | Size m | Blender pos | EDM pos | Spot yaw / cone |
|---|---|---|---|---|---|
| mq25_fl_red | spot red | 0.55 | -0.53, 11.5, 0.09 | -0.53, 0.09, -11.5 | +55 / 45-62 |
| mq25_fl_green | spot green | 0.55 | -0.53, -11.5, 0.09 | -0.53, 0.09, 11.5 | -55 / 45-62 |
| mq25_fl_rear_l | spot white | 0.68 | -0.60, 11.5, 0.09 | -0.60, 0.09, -11.5 | 180 / 55-72 |
| mq25_fl_rear_r | spot white | 0.68 | -0.60, -11.5, 0.09 | -0.60, 0.09, 11.5 | 180 / 55-72 |
| mq25_fl_white | spot white | 0.68 | -7.66, 0, 0.36 | -7.66, 0.36, 0 | 180 / 55-72 |
| mq25_fl_strobe_tail | omni white | 1.26 | -7.44, 0, 0.40 | -7.44, 0.40, 0 | - |
| mq25_fl_strobe_belly | omni white | 1.26 | -0.50, 0, -0.68 | -0.50, -0.68, 0 | - |
| mq25_fl_beacon_top | omni red | 1.12 | -2.00, 0, 0.69 | -2.00, 0.69, 0 | - |

## Gear contact

Lua convention (derived: `nose_gear`, `main_gear` = {x fwd, y up, z right}; they equal the model's **wheel axle
centers**; `nose_wheel`, `main_wheel` = diameters; so wheel bottom = y - d/2). Checked against the geometry: the lowest
tire vertices of 0.37 sit exactly there.

| ID | Own | Wheel | Lua axle | Diameter | Wheel bottom EDM | Blender |
|---|---|---|---|---|---|---|
| C42 | AIR | nose (arg 0) | {4.65, -1.25, 0} | 0.42 | 4.65, -1.46, 0 | 4.65, 0, -1.46 |
| C43 | AIR | right main (arg 3) | {-0.94, -1.16, 1.48} | 0.60 | -0.94, -1.46, 1.48 | -0.94, -1.48, -1.46 |
| C44 | AIR | left main (arg 5) | mirrored z | 0.60 | -0.94, -1.46, -1.48 | -0.94, 1.48, -1.46 |
| C45 | AIR | Nothing visible hangs below y_EDM = -1.46 (+/-0.01) with gear down. | | | | |

Tolerance: x and z 20 mm, height 10 mm. Folded gear in 0.37: lowest y_EDM -0.50 (nose), -0.55 (mains); belly -0.62.

Project notes ground-freeze line (2026-12-19), quoted part: "Separate real bug: DCS puts
nose/main_gear_pos ON the ground, our Lua uses the axles -> 0.19 sits 0.30 m low (G10 = contact points, fix candidate,
not proven to cure the freeze)." The remodel keeps the wheel bottoms at -1.46 and does not fix or worsen this.

## Store, hose exit, basket

| ID | Own | Requirement |
|---|---|---|
| C46 | AIR | Store body aft lip at x = -1.80 (+/-5 mm), outer radius 0.25..0.275 (0.37: 0.270), axis Blender y = 3.50, z = -0.84 (EDM y -0.84, z -3.5). |
| C47 | AIR | Recessed aft cup: bottom 0.23..0.30 m inside the lip (0.37: x -1.55..-1.53, r 0.214), mouth radius >= 0.20 (0.37: 0.226). The hose slides to 0.76 m inside and vanishes; the stowed basket (r 0.23) tucks in; lamps sit on the aft rim at r 0.24. |
| C48 | AIR | (INFO) Store body x -1.80 .. 1.80, y_B 3.2..3.8, z_B -1.14..-0.54; pylon x -0.58..0.92, y_B 3.425..3.575, z_B -0.61..-0.17. |
| C49 | AIR | No airframe vertex within 0.40 m of the straight line lip -> basket point (0.37: 1.35 m). |

Fixed points: store axis (y_B 3.5, z_B -0.84); store exit (-1.8, 3.5, -0.84); basket/Lua point (-16.0, 3.5, -1.75) Blender.

## Counts (0.37, INFO)

| ID | Item | 0.37 |
|---|---|---|
| C52 | Triangles | 13,496: Drogue 8,192 (hose rig), Airframe 4,392, DrogueGlow 912 |
| | Render nodes | 28 (Airframe 1, DrogueGlow 1, Drogue 26); plus 3 fake-light nodes |
| | Transform nodes / connectors / shells | 98 / 9 / 8 |
| | Render vertices / file size | 22,478 / 919,346 B |
| | LOD nodes | 0 (no LOD scheme exists) |
| | Texture sets | Airframe base color only (no normal, no RoughMet) |

## Orchestrator amendments (2026-12-22, after the reference sheet; the reading is the orchestrator's, not the owner's words)

A11-A21 (R4 to R6, 2026-12-23) are also the orchestrator's reading; the owner's words are the quotation in each row and nothing more.

The real aircraft is far bulkier than 0.37 (body 4.1 m wide and 2.1 m deep against 2.1 x 1.3 m; wing further aft and
higher, with dihedral; V-tail only 18 deg above horizontal). Lines that tie a point to the OLD skin cannot hold on the
real shape. What changes, and what does not:

| ID | Amends | Rule for the remodel |
|---|---|---|
| A1 | C08-C12, C39-C41 | Light connectors `BANO_1..5`, the 8 fake lights and the lens geometry FOLLOW THE NEW SKIN: same names, same count, same kinds, colors, sizes, cones; BANO_4 keeps X -0.50 and BANO_5 keeps X -2.00 (only Z moves to the skin); BANO_1/2 go to the new wingtips; BANO_3 and the two tail fake lights go to the deck above the nozzle. The Lua names connectors only, so no Lua change. Old and new positions are listed in the hand-off. |
| A2 | C42-C44 | Wheel BOTTOMS stay exactly where they are (Z -1.46 under X 4.65 / -0.94, y 0 / +-1.48). Tires are the real sizes (nose 0.60 twin, main 0.80), so the modeled axles sit 0.09 / 0.10 m higher than the Lua's axle numbers. Lua untouched. |
| A3 | C04 | Length is measured on the skin (nose apex X 7.75 to nozzle lip X -7.75); three thin nose probes stick 0.30 m further. |
| A4 | C21-C23 | Gear arguments 0 / 3 / 5 keep their numbers, key ranges and sense (1 = down). Hinge positions and fold angles follow the new legs. Gear doors are new nodes on the SAME three arguments (no new argument: C20 still holds). |
| A5 | C33 | The five airframe cells and three gear boxes are resized to the new shape; names, count and parents unchanged. |
| A6 | C20 | ONE new argument: **448** = the store's ram-air turbine, one turn over 0..1 (the number ED's KC-135MPRS keys its pod turbines on; owner 2026-12-22 22:10: "will the prop on the front of the nose thing spin/"). Nothing proves DCS drives 448 on our type: if it does not, the turbine is simply static. Evidence and fallbacks: `NOTES-turbine-spin.md`. Argument list = the 56 of 0.37 + 448. |
| A7 | C05, C08-C09, C20, C30-C31, C33, C40-C41, and A5 | WING FOLD (R3, 2026-12-23): argument **8**, 0 = spread (also below 0), 1 = folded; two rotation nodes `ar_mq25_wing_tail_fold_L` / `_R`, one steady turn of `part_wing_tail.FOLD['deg']` each. Connectors BANO_1 / BANO_2, fake lights red / green / rear_l / rear_r, the red and green lenses and the two tip strips ride on the pivots; all their positions are contract values at argument 8 = 0. "Connectors never move" now holds for every argument except 8. Collision cells: still 8 NAMES, but 10 shells: `WING_L` and `WING_R` each occur twice, inner half (inboard of `FOLD_Y`) static, outer half on argument 8. This amends A5's "count unchanged". The Lua's damage cells need no new row. (ED's own `f-18-collision.edm` has two shells named `WING_R_CENTER`, so a repeated name is stock practice; not tested on our type.) |
| A8 | C38 | One extra small material: `TurbineBlur` (texture `mq25_turbine_blur`, alpha blended, at most 100 triangles), the store turbine's blur disc, shown by argument 0 below 0.5. |
| A9 | C20, C24-C27 | The hose job's baked shapes of 0.38: arguments **950** slinky, **951** droop, **952** whip, all three or none; their nodes and keys are checked against `hose_bake.json`. Absent = reported, not failed, unless the amend file says `required` (`build_mq25_r.py --baked-hose`). |
| A10 | C20 | ONE more argument: **41** = the store turbine's FLIGHT blade set (`mq25_store_turbine_spin` on `ar_mq25_store_turbine_spin_pivot`), 12 whole turns (4320 deg) over 0..1, shown only with the gear up (visibility on argument 0). Owner 2026-12-23: "Can we make sure the spinny thing spins". Evidence: the hose job's server trace (the Linux box (hose project)/mp-probe/runs/argtrace-air.txt): on our AI type argument 41 = frac(0.2 x mission time + 0.004), a 5.000 s sawtooth, the same on every aircraft; 448 is never driven. Not yet seen on a client or on the ground. The exporter thins multi-key animations: the full key table is `turbine_keys.json` in the build folder, and the keys in the EDM must be verified (and repaired if thinned) before this check. |
| A11 | C20 | CARRIER ROUND (R4, 2026-12-23). Owner 2026-12-23: "I want you to enhance the mq25 with what is required". NINE more arguments, argument list 62 -> 71: **1 / 4 / 6** nose / RIGHT main / LEFT main strut compression (0 = fully extended .. 1 = fully compressed), **2** nose wheel steering (-1 .. 1), **25** hook (0 stowed, 1 down), **85** launch bar (0 stowed, 1 fully down, `layout.LAUNCH_BAR_CONNECTED` = in the shuttle), **101 / 102 / 103** wheel rotation nose / right / left (one turn over 0..1). Numbers and names: `layout.py`, block "R4 CARRIER ROUND". Evidence for 1 on our type: run 5 and run 8 logs show 0.400 parked. |
| A12 | C17 | Owner 2026-12-23: "I want you to enhance the mq25 with what is required". FOUR more connectors, set 9 -> 13: `hook_joint` and `hook_point` (the point rides on argument 25), `launch_bar_point` (rides on argument 85), `holdback_bar_point` (on the nose strut). Names as on the stock Hornet (SCOPE-CARRIER.md section B). "Connectors never move" does not hold for these four: they follow the gear, strut, steering, hook and bar arguments of their parents. |
| A13 | C42-C45, A2 | Owner 2026-12-23: "I want you to enhance the mq25 with what is required". The model's wheel bottoms are on y_EDM -1.46 (the ground plane, C45) at the PARKED strut value = normal-weight / reversal stroke of that leg; with the struts fully extended (argument 1 / 4 / 6 = 0) they hang the normal-weight stroke lower. DCS reads `nose_gear_pos` / `main_gear_pos` as the wheel bottoms with the struts fully EXTENDED and parks the aircraft the normal-weight stroke lower (measured on S-3B, C-2A and our type, table in NOTES-lua.md). So the Lua points are {4.65, y, 0} and {-0.94, y, 1.48} with y = -(1.46 + normal-weight stroke of that leg): -1.56 with the default strokes (were the axles, -1.25 / -1.16). Predicted parked: pitch 0, origin 1.46 m up. The Lua's wheel diameters = `layout.WHEEL_DIAMETER`, the as-built tires (were 0.42 / 0.60). |
| A14 | (new) | Owner 2026-12-23: "I want you to enhance the mq25 with what is required". All six gear strokes come from `layout.GEAR_STROKES` (default until it exists: reversal 0.25, normal weight 0.10, direct 0, nose and main), negative in the Lua. The main normal-weight stroke is set for the first time. Model: argument 1 / 4 / 6 = 1 lifts the wheel by the reversal stroke; parked value = normal weight / reversal. |
| A15 | (new) | Owner 2026-12-23: "I want you to enhance the mq25 with what is required". Flight numbers = `flight/FLIGHT-MODEL.md` section 5, revised set (V_take_off 60, V_land 52, CAS_min 45, AOA_take_off 8 deg, flaps_maneuver 0.5 (1.0 since 12-23 11:45), cx_gear 0.020, cx_flap 0.060, cy_flap 0.90, Cya 0.09, Cymax 1.40, Nmg 60), kept in `entry_r4.FLIGHT`. No model requirement. |
| A16 | (new) | Owner 2026-12-23: "I want you to enhance the mq25 with what is required". Carrier fields of the Lua: `LandRWCategories` = "AircraftCarrier With Arresting Gear", "AircraftCarrier"; `TakeOffRWCategories` = "AircraftCarrier With Catapult"; `launch_bar_connected_arg_value` = `layout.LAUNCH_BAR_CONNECTED`; `LaunchBar` moves on argument 85; `tand_gear_max` = `layout.TAND_GEAR_MAX`. No `net_animation` in R4 and R5 (another session's line then); R6: row A20. |
| A17 | C30-C33 | Owner 2026-12-23: "I want you to enhance the mq25 with what is required". Five more collision cells, only as a complete set and only together with the Lua's five damage cells (`entry_r4.py --shells`): `HOOK` (on argument 25), `LAUNCH_BAR` (on 85), `WHEEL_F`, `WHEEL_R`, `WHEEL_L` (on the gear arguments 0 / 3 / 5 and struts 1 / 4 / 6). 8 names -> 13 names, 10 shells -> 15. C32 (no shell within 0.05 m of the ground) keeps holding for all of them, measured at the parked strut value (A13). |
| A18 | C20 | CONTROL SURFACES (R7, 2026-12-23; first planned for R6, which has none and stays at 71). Owner 2026-12-23: "yeah do the control surfaces and do all the work" and "ready for R6". NINE more arguments, argument list 71 -> 80: **9 / 10** flaps right / left (0 up, 1 down), **11 / 12** aileron right / left (-1 .. 1, +1 = that trailing edge UP), and the roll part of that side's fin, **15 / 16** elevator part of the right / left fin (-1 .. 1, +1 = trailing edge UP), **17 / 18** rudder part of the right / left fin (-1 .. 1, +1 = trailing edge to the LEFT), **21** spoilers (0 closed, 1 open). Numbers, sides and senses: `SCOPE-CONTROL-SURFACES.md` section 2 (read from ED models and our run logs). All surfaces neutral at 0. 13 / 14 (slats) are NOT added: the aircraft has none. |
| A19 | (new; R7) | Owner 2026-12-23: "yeah do the control surfaces and do all the work" and "ready for R6". The Lua declares none of A18's arguments: the game drives them. 21 moves only with `has_speedbrake` = true, which R7 has (`cx_brk` 0.05). Light strips on the fins ride on 11, 15, 17 (right) and 12, 16, 18 (left). Connectors and collision shells do not move with A18's arguments. |
| A20 | (new) | HOSE LINE (R6, 2026-12-23). Owner, to the hose session, 2026-12-23: "yes do it. that's fine he needs to release an r6". The R6 Lua has `net_animation = {72, 950, 951, 952}`, exactly these four: 72 store lamps, 950 slinky phase, 951 droop, 952 whip phase. The model must therefore have the baked hose shapes (A9 becomes required). NEVER 42, 43, 44 (the game drives them; listed, the basket jittered), and no gear, carrier or control-surface argument. With nothing writing 950 to 952 they stay 0 and the hose is the game's own. |
| A21 | (new) | CLIENT HANG FIX (R6, 2026-12-23; `flight/CLIENT-HANG.md`), the orchestrator's decision after the owner's clean runs with V224_MQ25F. Real `engines_nozzles` sizes, 11 `fires_pos`, one crew entry, `wing_tip_pos` {-1.2, 1.07, 11.5}, wreck `fire`, `HumanRadio`; `bank_angle_max` 45. Model requirement: the wingtip stays at that point (within 0.2 m) and the exhaust point (C19) does not move. |
| - | C13-C15, C18-C19, C24-C29, C46-C49, C53 | NOT amended: nozzle point, store axis, store exit, Pylon1, the whole hose rig, the Lua refueling point. |

Where the real aircraft disagrees with a number that was KEPT (for the owner; changing any of these means Lua and hose-rig work):

| Item | Mod (kept) | Real aircraft (reference sheet, +-0.15 m) |
|---|---|---|
| Store spanwise position | y 3.50 | y 2.8 |
| Store tail (hose exit) | X -1.80 | X -3.25 (1.45 m further aft, behind the wing trailing edge) |
| Store axis height | Z -0.84 | about Z -0.65 |
| Nose gear | X 4.65 | X 5.20 |
| Main gear | X -0.94, y +-1.48 | X -1.75, y +-1.85 |
| Nozzle point | Z 0.12 | nozzle center about Z 0.44 (the modeled opening is set 0.10 m low so the point is inside it) |
