<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# What the later build stages need from the first stage (measured from the scripts and `old/mq25.blend` = 0.37)

Chain (`model/pc_build_mq25_v37.ps1`): **build_mq25** (first stage, to be replaced) -> livery_bake -> detail_bake ->
add_drogue `--chain --segments 24` -> add_gear -> add_lights -> add_fake_lights -> finish_shahed.
Blender axes throughout: x forward, y left, z up. **[HARD]** = hard-coded airframe coordinate that a new shape must
either honor or have edited in a copy of that script.

## 1. What the first stage must leave in `mq25.blend`

| Item | Exact requirement | Who reads it |
|---|---|---|
| File | `<out>/mq25.blend`, CLI `-- --out DIR` | all |
| Scene | emptied by deleting datablocks (no factory reset: the ED exporter add-on must stay enabled) | finish |
| Material `Airframe` | nodes: Principled BSDF + one Image Texture into Base Color + UV Map node (`UVMap`) + Material Output. All visual airframe meshes use it | livery_bake, detail_bake, finish, liveries |
| Object transforms | location 0, rotation 0, scale 1, vertices in aircraft coordinates (add_gear subtracts the hinge from the vertices; detail_bake/add_* assume it) | add_gear, detail_bake, livery_bake |
| UV layer | `UVMap` (livery_bake re-unwraps unless `--keep-uv`; with `--keep-uv`, a hand-scripted layout survives) | livery_bake |
| Connectors | empties with `EDMProps.SPECIAL_TYPE = CONNECTOR`: BANO_1..BANO_5, Engine_1, REFUEL_DROGUE, Pylon1 at the CONTRACT positions. **Not** Drogue1 (add_drogue makes it) | add_drogue (REFUEL_DROGUE), Lua |
| Shells | CREW_1, FUSELAGE_TOP, ENGINE, WING_L, WING_R (object = mesh name), `SPECIAL_TYPE = COLLISION_SHELL`, `hide_render = True`, with a material slot; triangulated, closed. **Not** the gear boxes (add_gear makes them) | finish, livery_bake, detail_bake |
| Gear objects | `mq25_gearN`, `mq25_gearL`, `mq25_gearR` (legs) and `mq25_dark_tyreN/L/R` (tires), modeled **gear down** | add_gear (`bpy.data.objects[name]`, KeyError if absent) |
| Never create | objects named `mq25_hose*`, `mq25_basket`, `mq25_lamp_*`, `mq25_swing4*`, `Drogue1`, `mq25_gearpivot_*`, `*_GEAR_BOX`, materials `Drogue`/`DrogueGlow` | later stages |
| Optional | `mq25_hook` (only then does add_gear animate arg 25; do not: owner dropped the hook, and arg 25 would fail C20) | add_gear |

The ED exporter names EDM nodes after object names (`ar_mq25_gearpivot_N`, `v_mq25_hose...`).

### 0.37 airframe objects (what exists today)

| Object | What | Triangles | Bounding box (Blender min .. max) |
|---|---|---|---|
| mq25_body | fuselage, inlet fairing, nozzle lip | 1,256 | (-7.62,-1.06,-0.62)..(7.75,1.06,0.80) |
| mq25_wing | both wings | 244 | (-2.75,-11.45,-0.40)..(2.35,11.45,0.15) |
| mq25_tail | V-tail | 136 | (-7.70,-2.24,0.04)..(-5.10,2.24,1.57) |
| mq25_dark | inlet face, antenna, nozzle face, store cup disk (one object) | 416 | (-7.46,-0.46,-1.05)..(2.51,3.71,0.78) |
| mq25_pod | refueling store | 636 | (-1.80,3.20,-1.14)..(1.80,3.80,-0.54) |
| mq25_gear | **the store pylon** (the name is historical) | 12 | (-0.58,3.425,-0.61)..(0.92,3.575,-0.17) |
| mq25_gearN / L / R | struts + hubs | 280 each | N (4.41,-0.10,-1.36)..(4.76,0.10,-0.29) |
| mq25_dark_tyreN / L / R | tires | 284 each | N r 0.21; L/R r 0.30 |
| FUSELAGE_TOP, CREW_1, ENGINE, WING_L, WING_R | shells | 12 each | CONTRACT C33 |

Material -> image: `Airframe` -> image named `mq25_navy_tps`; `Drogue`/`DrogueGlow` -> `mq25_drogue`; fake lights ->
`v224_fakelight`. The EDM texture name is the **image name**, so keep these.

The saved blend (`old/mq25.blend`) sits at frame 200 = every argument at +1 (gear down, hose trailed, 43/44 and all
hose joints bent). Arg = frame/100 - 1: frame 100 is all args 0 (gear UP, hose stowed). Scene range 0..200.

Helpers the old first stage imports: `drone_common` (`Shape`, `build`, `shell`, `split_cells`, `connectors`, `wing_half`),
`wave2_wing.wide_wing_mesh`. `split_cells` derives the five boxes from the collision hull's extents (x +/-7.75, z -0.62..
1.57, core half-width 0.60, wing boxes z +/-0.06); `build()` asserts visual triangles <= budget (6,000) and shells < 200.

## 2. livery_bake.py

| Reads | Detail |
|---|---|
| Visual set | meshes with material `Airframe`, not named in the 5 shells, not ending `_collision` (`--skip` substrings) |
| Dark parts | object name containing `_dark`, `_prop` or `vents` -> flat (34,35,37) (tires, inlet, nozzle, antenna) |
| Under side color | world normal z from -0.15 to -0.35 (split follows the normal, not a chine line) **[HARD]** for a chine paint split |
| Orange livery | tip band where abs(y) > 7.0 m **[HARD]** |
| Liveries | `navy_tps` (99,107,114)/(146,151,153); `navy_gray` (155,162,168)/(185,190,194); `navy_test_orange` + tips (224,92,28). Order matters: the first becomes the material's texture, so pass `navy_tps` first |
| Writes | `mq25_<livery>.png` (4096), `mq25_uvinfo.json` |
| `--decals decals/mq25.json` | planar projections, all **[HARD]** (table below); image paths are absolute `E:/Blender/work/mq25/decals/...` |

Decals (from `decals/make_mq25_decals_json.py`; side = projected along y, top/bottom along z):

| Marking | Proj | Center (Blender) | Size w x h, gate |
|---|---|---|---|
| modex 501 | side both | x 5.0, z 0.15 | h 0.42, abs y > 0.3 |
| NAVY | side both | x 1.9, z 0.33 | h 0.36 |
| star-and-bar | side both | x -3.6, z 0.08 | h 0.80 |
| BUNO | side both | x -5.9, z 0.22 | h 0.07 |
| exhaust warning | side both | x -6.75, z 0.40 | h 0.06 |
| tail code WK | side both | x -6.77, z 1.30 | 0.502 x 0.253, abs y > 0.9 (fins, 37 deg cant) |
| tail art (owner's choice) | side, port and mirrored starboard | x -6.14, z 0.80 | 2.334 x 0.602, abs y > 0.95 |
| store stencil | side left | x -0.1, z -0.84 | h 0.08, y > 3.55 |
| wing insignia | top (left), bottom (right) | x -0.58, y +6.5 / -6.5 | h 1.38 |
| intake warning | top | x 4.55, y 0 | h 0.09 |
| NO STEP | top | x -1.3, y +/-3.0 | h 0.11 |
| painted inlet ramp (all liveries; remove if the inlet is modeled) | top | x 3.43, y 0 | 0.95 x 1.75 |
| NAVY nose (orange only) | side both | x 5.2, z 0.0 | 2.0 x 0.5 |

## 3. detail_bake.py (all of its geometry is **[HARD]**)

| Reads | Detail |
|---|---|
| Part ids, by exact name | `mq25_body`=1, `mq25_wing`=2, `mq25_tail`=3, `mq25_pod`=4; name containing `gear`=5; `_dark`=6; anything else = 0 (no lines/grime, AO only). New part names get no panel lines unless added |
| Fuselage | frames x = 6.9, 5.9, 4.7, 3.9, 3.1, 1.7, 0.85, 0, -1..-4, -4.8, -5.6, -6.8; longerons z 0.40, -0.28; 6 access doors (x0,x1,z0,z1 list `PANELS`); seam limits x -6.9..6.5 |
| Wing | stations (y, LE x, chord): (.45,2.35,5.1) (1.22,1.87,4.08) (2.3,1.43,3.26) (3.5,1.19,2.94) (8.2,.26,2.02) (11.25,-.39,1.32) (11.45,-.53,1.06); spars 15 % / 62 %; ribs y 1.4..11 every 0.95; hinge 74 % for y 2.4..10.6; cuts at y 2.4, 6.8, 10.6 |
| V-tail | stations (.41,-5.10,1.95) (.83,-5.33,1.88) (2.19,-6.08,1.62) (2.24,-6.12,1.55); hinge 70 %; span measured as hypot(y, z-0.12) > 0.9 |
| Store | frames x 0.95, 0.15, -0.6, -1.3; belly stain at x -1.55 |
| Soot | x < -6.6 around z 0.12 (nozzle), tail x < -5.8 |
| AO | 48 samples, half size, reach 1.2 m; multiplies into each livery PNG in place; default 4096 (sizes must match livery_bake) |

## 4. add_drogue.py (HOSE-RIG, run unchanged)

| Needs | Detail |
|---|---|
| `REFUEL_DROGUE` empty | hose start (-1.8, 3.5, -0.84); falls back to the same hard-coded value |
| Basket point **[HARD]** | (-16.0, 3.5, -1.75); hose line 14.23 m, 3.67 deg down |
| Store shape **[HARD]** | aft lip at the start point, lip r 0.27, cup bottom 0.26 m inside (`DISK`), hose kept <= 0.76 m inside (`HID`), stowed basket r 0.23 sits 0.35 m forward; lamps at (start.x - 0.015, 3.5 +/- 0.17, -0.84 + 0.17), r 0.04 |
| `--drogue-png DIR/mq25_drogue.png` | painted off-line by `drogue_texture.py`; copied from a previous build if absent |
| Creates | material `Drogue`; all hose/basket/lamp objects, `mq25_swing43/44`, `Drogue1` (roll -90 deg); sets scene 0..200 |

## 5. add_gear.py (rebuild-relevant: nearly all **[HARD]**)

| Item | Value |
|---|---|
| Hinges | nose (4.49, 0, -0.29); right main (-1.10, -0.7104, -0.29); left main (-1.10, 0.7104, -0.29) |
| Wheel hubs used for the retract angle | nose (4.65, 0, -1.25); mains (-0.94, +/-1.48, -1.16) (keep: Lua gear positions) |
| Retract | nose 99.5 deg about Y (wheel level, aft); mains +/-131.5 deg about X (inboard, level) |
| Keys | frames 0, 100 = retracted; 200 = down; linear; actions `0_gear_N`, `3_gear_R`, `5_gear_L` |
| Gear cells | FRONT x 4.40..4.90, y +/-0.15, z -1.36..-0.29. Mains: x -1.30..-0.62, a box along hinge->hub (-0.05 .. L+0.1, half-width 0.2). Asserts box z > -1.40 |
| Pivots | empties `mq25_gearpivot_N/L/R`; leg + tire parented, vertices moved |
| Doors | **none exist**. New doors need their own pivots here, keyed on args 0/3/5 only, with value(arg -1) = value(arg 0) |
| Retraction room | folded 0.37 gear reaches z -0.50 (nose) / -0.55 (mains), inside a belly at -0.62; mains end near the centerline, nose aft to x 3.31 |
| 5.x note | uses `action.fcurves`: needs the `_fcurves` fallback to run in Blender 5.x (4.5 is fine). Same in add_drogue, add_lights, drone_common |

## 6. add_lights.py (all positions **[HARD]**, so a new skin moves them)

Needs material `Drogue` (it copies it to `DrogueGlow`; so run after add_drogue). UV patches at u 0.76 in `mq25_drogue`.
Everything it builds is always on (the `_on` objects only).

| Object(s) | Position (Blender) | Sits on |
|---|---|---|
| mq25_nav_red_on / green_on | (-0.53, +/-11.47, 0.09), r 0.04 | wingtips |
| mq25_nav_white_on | (-7.62, 0, 0.36) | tail above nozzle |
| mq25_strobe_tail_on | (-7.44, 0, 0.38) | same |
| mq25_strobe_belly_on | (-0.50, 0, -0.615) | belly skin |
| mq25_beacon_top_on | (-2.0, 0, 0.655) | spine skin |
| mq25_slime_noseL/R_on | (3.05, +/-1.006, 0), 0.70 x 0.06 | fuselage side (needs half-width 1.0 at x 3.05) |
| mq25_slime_finL/R_on | on the fin from (-5.30, +/-0.41, 0.12) to (-6.28, +/-2.24, 1.52) at 81.5 % span, normal (0, +/-0.61, -0.79) | V-tail outboard face |
| mq25_slime_tipL/R_on | (-0.95, +/-11.462, 0.09), 0.70 long | wingtip edge |

## 7. add_fake_lights.py + lights_mq25.json

Args: `--lights JSON --tex v224_fakelight.png --save OUT.blend`. Needs only the ED exporter's material classes. All 8
positions are **[HARD]** in the JSON (CONTRACT light table); they sit 0.02-0.06 m proud of the lens geometry, so a new
skin must not bury them.

## 8. finish_shahed.py

| Reads | Detail |
|---|---|
| Shell names | the 8 names (or `*_collision`): hidden in previews |
| Materials | every used material that has an image texture AND a Principled BSDF is replaced by the EDM Default material with the Base Color texture only. **A normal map / RoughMet linked in Blender is dropped**: the new chain must add those links (normal, RoughMet inputs) here |
| `Glow` in material name | emissive = same texture, value 6.7 |
| Previews | `--frame` default 10 (arg -0.9: gear up); camera scale from the largest bounding-box coordinate |
| Output | `mq25_edm.blend`, `mq25.edm` |

## 9. Outside the blend

| Item | Detail |
|---|---|
| texconv | BC7 for `mq25_navy_tps`, `mq25_navy_gray`, `mq25_navy_test_orange`, `mq25_drogue`, `v224_fakelight` (the ps1 lists them; add new maps) |
| `release/build_mq25_ozp.py` | copies by name: mq25.edm, mq25_navy_tps.dds, mq25_drogue.dds, v224_fakelight.dds, `Liveries/V224_MQ25/` (`--edm PATH` picks another model); thumbnail from `model/out/mq25_v27/` |
| `check_chain37.py` | needs nodes `as_mq25_basket`, `ar_mq25_swing43`, `ar_mq25_hose_j<n>a/b`, names containing `hose` (from add_drogue) |
