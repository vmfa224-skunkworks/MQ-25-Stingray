<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Export path: normal map, RoughMet, smooth normals (proved 2026-12-22 on 0.37, no DCS start)

Files: `finish_r.py` (new last stage), `edm_tangents.py` (optional tangent fill), `out_r0/mq25.edm` (0.37 + flat placeholder maps),
`out_r0/mq25_shading_test.edm` (same + 9 test objects at x = 100..180 m, not for the game), `out_r0/tan/` (both after the tangent
fill), `r0_setup.py`, `pc_r0.ps1`, `check_shading_r0.py` (how it was tested). Exporter source = `../ed-exporter-src/io_scene_edm/`.

## 1. Rules

1. **Material `Airframe`:** Principled BSDF, base color image into Base Color, plus two more Image Texture nodes:

   | Map | NODE name | IMAGE name (= EDM texture name) | Color space | EDM slot |
   |---|---|---|---|---|
   | base color | any (it feeds Base Color) | `mq25_navy_tps` | sRGB | 0 |
   | normal | `NM` | `mq25_nm` | Non-Color | 1 |
   | RoughMet: R = AO, G = roughness, B = metallic | `ROUGHMET` | `mq25_roughmet` | Non-Color | 13 |

   The map nodes may be linked (Normal Map node, Separate Color, for renders) or left unlinked. No dots in image names.
2. **Create the map nodes AFTER `livery_bake.py`**, or make sure the base color node was created first: `livery_bake.py:166`
   writes the livery into the FIRST image node it finds.
3. **Normal map = DirectX (green down).** Blender bakes OpenGL (green up): invert G when writing `mq25_nm.png`.
4. **Shading: all faces smooth (`use_smooth`), hard edges marked sharp (`sharp_edge`).** Custom split normals are allowed
   (`rlib.normals_from`). Seams cost vertices, not shading. No modifiers needed.
5. **Mirrored halves:** mirror the mesh DATA and reverse the faces. Never leave an object with negative scale: it exports inside out.
   Give the mirrored half its own UV space (overlapping mirrored UVs share vertices of opposite handedness on the centerline).
6. One UV layer, `UVMap`, first in the list. No collapsed UVs where the normal map matters.

## 2. Proof: maps

| Check | Result |
|---|---|
| `Airframe` textures in the EDM | 0 `mq25_navy_tps`, 1 `mq25_nm`, 13 `mq25_roughmet` (0.37: slot 0 only) |
| Texture coordinate channels | slots 0, 1 and 13 all use UV channel 0; there is no second UV set |
| Vertex format | 9 floats -> 15: position 4, normal 3, tangent 3, binormal 3, UV 2. Vertices 4,846, triangles 4,392: both unchanged |
| `check_contract.py out_r0/mq25.edm` | PASS, 0 failed, exit 0 |
| `Drogue`, `DrogueGlow` | material records equal, every vertex and index array identical to 0.37 |
| Missing map | `finish_r.py` stops with exit 3 and writes nothing (`--no-maps` overrides) |

Sources: links -> blocks `Materials/material_default.py:58-71, 115-116`; UV and name `Materials/materials_common.py:132-158`; name = image
name without extension `Materials/material_wrap.py:80`; R/G/B meaning and DirectX default (`Normal Encoding` = 0) = links inside
ED's `EDM_Default_Material` node group (printed by `r0_setup.py`). ED's manual (Material Setup) says the Color Space only affects the Blender view, not
the export; `finish_r.py` still insists on Non-Color so that renders and bakes are right.

## 3. Open risk: ED's exporter writes ZERO tangents and binormals

The columns exist, but every value is 0.

| Model | Exporter | Vertices with tangent columns | Zero tangents |
|---|---|---|---|
| ours, `out_r0/mq25.edm` | ED Blender add-on | 4,846 | 4,846 |
| Block 3 cockpit, shipped `orig.edm` | not checked | 405,399 | 405,399 |
| stock DCS: pilot_f18, BTR-80, M4_Sherman, FIM_92, KS-19, atz5, ewr_fps117, Leopard-2, aa8 | not the Blender add-on's zeros | 2,038,740 | 21 |

Whether DCS then builds the tangents itself (normal map works) or shades with zero vectors (normal map dead or wrong) **cannot be
settled without the game**. The Block 3 cockpit ships this way with normal maps; no in-game proof that they show was found.

`edm_tangents.py IN.edm OUT.edm` fills the columns after export (same file size). Convention measured on ED files: T = unit dP/du,
B = unit dP/dv (EDM v runs down, so B matches DirectX green), both perpendicular to N. Checked: patched `out_r0/tan/mq25.edm` passes the contract; on the
test objects T and B follow the UV directions. Of 4,846 vertices, 21 have no usable UVs (arbitrary direction) and 6 are shared by mirrored UVs.
**Recommendation:** first in-game look = unpatched against patched, side by side, with a strong test normal map. Until then keep shape
in geometry and put only fine detail (panel lines, fasteners) in the normal map; the base color must still read without it.

## 4. Proof: normals (`check_shading_r0.py`; its `tests.json` is on the PC in `mq25_r0\r0s\`; 16-sided cylinder, 32 mesh vertices, 96 corners, 60 triangles)

| Test object | Survives? (max error, corner normal Blender vs EDM) | EDM vertices |
|---|---|---|
| flat | yes, 0.012 deg | 96 |
| smooth, no sharp edges | yes, 0.016 deg (rims smeared, as in Blender) | 66 |
| smooth + sharp rims | yes, 0.010 deg | 66 |
| custom split normals (tilted 25 deg) | yes, 0.015 deg | 66 |
| Weighted Normal modifier | yes, 0.011 deg | 66 |
| Mirror modifier (34 evaluated vertices, 108 corners) | yes, 0.011 deg, winding outward | 76 |
| mirrored mesh data, faces reversed (100 corners) | yes, 0.011 deg, winding outward | 70 |
| object scale y = -1, not applied | normals yes, **winding reversed on all triangles: invisible from outside in DCS** | 42 |

Splits: the Python side makes one vertex per face corner (`mesh_storage.py:84`), the compiled core then merges corners with the same
position + normal + UV. So the exporter does split at sharp edges and at UV seams, and smooth shared corners cost one vertex, not four
(`RLIB.md` says "4 per quad whatever the shading": not so in the written file). Without modifiers it reads the raw mesh, with any modifier the
evaluated one (`mesh_builder.py:15-32`); normals = `loops.normal` (line 59); V is negated (line 68).

## 5. Texture files, liveries, texconv

- DCS asks for `mq25_nm.dds` and `mq25_roughmet.dds`; put them in `Textures/` beside `mq25_drogue.dds` and add both to
  `release/build_mq25_ozp.py` (it copies by name) and to the texconv list of the build script.
- **No new livery line is needed** while all three liveries share the maps: a slot not listed keeps the model's own texture (as
  `Drogue`, which no livery lists). Only a livery with its own maps needs rows, file in its folder, `false` = livery folder:
  ```lua
  {"Airframe", NORMAL_MAP, "mq25_nm_xx", false};
  {"Airframe", ROUGHNESS_METALLIC, "mq25_roughmet_xx", false};
  ```
  Constants seen in the squadron's Hornet liveries (`dcs-mod-compare/liveries-scan/desc/`). Use the names, not numbers: that
  `ROUGHNESS_METALLIC` means 13 was not found in writing (ED's older Hornet file has its RoughMet in slot 2). Not tested in game.
- texconv, both maps: `-nologo -f BC7_UNORM -m 0 -y --ignore-srgb`. Never a `_SRGB` format, never `-srgbi` (it turned 128 into 55).

  | Format | Decoded test value (source 128,128,255) | Verdict |
  |---|---|---|
  | BC7_UNORM | 129,128,255 | **use**: right whether the shader reads two channels or three; the squadron Hornet `_nm` and RoughMet files are BC7 |
  | BC5_UNORM | 128,128,0 (blue gone) | what ED's manual names for normal maps (Texture Format for Export); same size; relies on the shader rebuilding Z |

  RoughMet 255,140,0 came back exactly. A 4096 map with mips is 22.4 MB in either format. texconv uses the graphics card for BC7 by default:
  add `-nogpu` while another job has the card.

## 6. Level of detail (3 levels, ~90,000-triangle aircraft): estimate, nothing built

The exporter supports it inside one EDM: a collection named `LOD_<n>_<meters>` becomes one level of an EDM LOD node
(`utils.py:84`, `object_node_tree.py:84-136`, `collection_walker.py:201-203`; manual, "Only layers with an enabled checkbox"). ED ships such files
(BTR-80: 50 / 150 / 300 / 500 / 1000 / 20000 m, stored squared). Every level needs its own copy of all animated empties, and no object may be
parented across levels. For us that means 98 transform nodes three times under new names, which breaks the name-based checks.

Better: **separate files plus `mq25.lods`**, as in our KC-135 test mod (`mod/V224_KC135_TEST/Shapes/v224_kc135.lods`) and ED's own ships.
The Lua stays `shape = 'mq25'`; each level is a complete EDM with the same connectors, arguments and shells.

| Level | To (m) | Airframe + lights | Hose rig | Total |
|---|---|---|---|---|
| 0 `mq25.edm` | 250 | 82,000 | 8,192 | ~90,000 |
| 1 `mq25_lod1.edm` | 1,000 | ~16,000 | 8,192 | ~24,000 |
| 2 `mq25_lod2.edm` | 1,000,000 | ~5,000 (0.37 density: 5,304) | 8,192 | ~13,000 |

Level 2 falls to ~7,000 if the far hose loses its joint balls (needs a change in `add_drogue.py`). Cost: about +40 % triangles on disk,
no extra textures. Build steps per extra level: 6 Blender starts (build, add_drogue, add_gear, add_lights, add_fake_lights, finish), bakes
only once; in all 12 more starts, one `.lods` file, two more files in the package, and the contract check on each level (C01 expects the name
`mq25.edm`, so check from a folder). Condition: the part builders take a detail factor (rings, sides) and keep the same UV layout; decimating a
baked mesh would smear the atlas. Decide it after level 0 is accepted; the only thing to do now is keep ring and side counts as parameters.

## 7. Round three (R3, 2026-12-23): one PC run for everything

| # | Where | Command (from `model/remodel/`) | Result |
|---|---|---|---|
| 1 | the Linux box | `./pc_push_r3.sh` | fresh scripts, art, the hose job's `add_drogue.py` and `hose_bake.json` in `mq25_r3\scripts\`; md5 list in `push.txt`, copied into `pipe.log` |
| 2 | PC | `../pc_ps.sh - < pc_build_mq25_r3.ps1` | `mq25_r3\build\`: `mq25.edm` (RAW), `mq25_folded.edm`, blends, `dds\`, `pipe.log`. Aborts if DCS runs; waits up to 45 min for another Blender |
| 3 | the Linux box | `./post_r3.sh SCRATCH` | `out_r3/`: `mq25_raw.edm`, `mq25.edm` (hose keys repaired: ship this), `tan/`, checks, `size_table.md`, `final/`, sheets, page copies `r3_final_*`; exit 1 and a list when a check failed |
| 4 | the Linux box | `python3 build_mq25_r_ozp.py R3 --src out_r3` and `... R3 --src out_r3 --edm out_r3/tan/mq25.edm --variant _tangents` | the two packages |

Stages: build `--baked-hose`, uv, livery, detail, drogue (hose job), lights, fake, fold (`fold_parent_r.py`), finish, static (`static_r.py`), finish again on the static.

**Transparency (`finish_r.py`, `blend_mode()`).** Material custom properties `edm_transparency` / `edm_shadow_caster` go to the ED node. Tried on ED's real node (add-on 265728
with its Data folder, registered in Blender 5.2 on the Linux box over the dummy `pyedm`): `EdmDefaultShaderNodeType` has exactly ONE drop-down with the label
Transparency (`transparency`) and one Shadow Caster (`shadow_caster`); the four socket-type enums the add-on puts on every custom node carry their type names as labels, so nothing
is ambiguous in this version. The block still looks the property up with the exporter's own function and reads it back with the exporter's own reader; a mismatch stops the build.
Result for `TurbineBlur`: `setTransparentMode(1)`, `setShadowCaster(1)` (= NO). Other materials: unchanged, 0 and 0.

**Folded static (`static_r.py`).** Final blend posed at 0 = 3 = 5 = 8 = 1, all else 0; baked, no arguments, no connectors, no sprites. Kept: basket stowed in the
cup (visible from behind), blades, unlit lamp glasses, lit lenses and strips, 10 collision cells. **Lifted 1.46 m:** ED's ground objects have their lowest point at y 0
(atz5, Blitz, Bedford, bofors40), our aircraft's origin is 1.46 m above the tires; without the lift the static would sit with its belly half a meter below the ground.
`check_static_r.py` compares it vertex by vertex with the aircraft in the same pose.

**Tip lights (settled on the first R3 export).** The exporter does merge the spots (3 lights / 3 parents and 2 lights / 2 parents), but every light keeps its own
pivot: its record holds an index into the node's parent list (u32 after position, uv and size). `check_fold_lights.py` reads it: all four tip lights and BANO_1 / 2 are at the
logged places at argument 8 = 0 and 1. How DCS reads it is not tested. Fallback if a light stays behind in the game, NOT applied: a material per side and cone,
which `add_fake_lights.py` makes for every different `maxdist`: `"maxdist": 10000.5` on `mq25_fl_red` / `mq25_fl_rear_l`, `10001.0` on `mq25_fl_green` / `mq25_fl_rear_r`
in the lights JSON (written by `build_mq25_r.py`). It changes contract C37 and needs a PC run.

Dry run on the Linux box (1024 px, full chain + export walk recorded instead of written): all stages exit 0; aircraft 138 render objects, 9 connectors, 10 shells; static 64
render objects, 0 animation or visibility nodes, 10 shells. Real PC run 2026-12-23 02:30 (Blender 4.5.18): every stage exit 0, no change needed; results in `out_r3/`.

## 8. Second export of round three (R3b): the turbine that spins on argument 41 (contract A10)

- ED's exporter thins multi-key animations. The flight turbine has 49 keys, 90 degrees apart: one lost key = a 180 degree step without a direction, two = it runs backward there.
- `post_r3.sh` order: `mq25_raw.edm` -> hose key repair -> `mq25_hosefix.edm` (kept) -> `edm_restore_turbine_keys.py` with the build's `turbine_keys.json` -> `mq25.edm` (ship) -> tangents, checks.
- `edm_check_turbine_keys.py F.edm turbine_keys.json`: number, times and angles of the keys, step, and the turn at 200 argument values against the ideal. Run on the raw file (report only) and on both shipped files (must pass).
- `check_contract.py` C20 / A10 fails on every thinned list: step of 179 degrees or more, wrong total, or not steady (new: the angle at every key must follow the argument within 1 degree; also applied to 448).
- `test_turbine_keys.py AIRCRAFT.edm AMEND.json turbine_keys.json SCRATCH`: 8 key lists made from an export without the part (`out_r3/export1/mq25.edm`); full passes, 7 thinned ones fail, all are byte-identical to the full one after the repair.
- Pictures: flight views at 41 = 0.01; `turbine41_strip.png` = 41 at 0, 0.005, 0.01, 0.015; `compare_views.py` against `out_r3/export1/final` (`compare_export1.png`, `.txt`).
- The PC build renames the first export's folder to `build_export1\` once and starts in a clean `build\`; `post_r3.sh` refuses to fetch over an export: move it aside first.

**Result of the PC run 2026-12-23 02:49 to 02:53 (every stage exit 0, `post_r3.sh` passed everything, `out_r3/post.txt`):** the exporter kept ALL 49 turbine keys (it thinned only the hose job's
curves, 840 keys, as before). Largest error over 200 values 0.0004 degrees as exported, 0.0002 after the repair, which put 0 keys back and only wrote the exact table values. The repair stays in the
chain as insurance. In the renders the flight blades look two-tone and grainy: that is the blur disc's shadow in Blender (gone with the disc hidden); in the EDM the disc has shadow caster = NO.

## 9. Round four (R4, carrier round): run on the PC 2026-12-23 11:28:21 to 11:32:16

| # | Where | Command (from `model/remodel/`) |
|---|---|---|
| 1 | the Linux box | `./pc_push_r4.sh` (new folder `mq25_r4\` only; refuses a folder of that name it did not make) |
| 2 | PC | `../pc_ps.sh - < pc_build_mq25_r4.ps1` (an earlier export is moved to `build_<time>\`) |
| 3 | the Linux box | `./post_r4.sh SCRATCH` |
| 4 | the Linux box | `python3 build_mq25_r_ozp.py R4 --src out_r4` and `... R4 --src out_r4 --edm out_r4/tan/mq25.edm --variant _tangents` |

Key order in `post_r4.sh`: `mq25_raw.edm` -> hose keys -> `mq25_hosefix.edm` -> turbine keys -> `mq25_turbfix.edm` -> `edm_restore_keys.py` with the build's `anim_keys.json` -> `mq25.edm` (ship).
`check_keys_raw.txt` = what the exporter dropped. A refusal of the repair ("kept keys are not keys of the table") means EDM and `anim_keys.json` are not from the same build.
Gear-down pictures and checks pass arguments 1 / 4 / 6 at `layout.GEAR_PARKED`; 0 shows the legs hanging.

**Result of the PC run (first try, every stage exit 0, detail bake on the graphics card; `out_r4/post.txt`: every check passed).** The exporter thinned 10 of the 45 moving nodes, one key each, the one at argument 0:
six gear drag links (arguments 0 / 3 / 5), three `gearshrink` nodes (0 / 3 / 5), `gearsteer_N` (2). All put back. The motion was right without them (worst 0.0002). It kept every wheel and turbine key; the hose curves lost 840 keys as before.
Changed before the run, R4 copies only:
- `surf_r.classify`: `mq25_hook_fairing` = airframe skin, lower color (was white like the legs).
- `pc_build_mq25_r4.ps1`: waits (looks every 3 min) while DCS runs, where it aborted; waits only for a Blender of our own version (4.5.18), so another job's 5.2.6 runs beside us; prints start and end time.
No fix was needed after the run started. Server test types: `out_r4/servertest/` (not copied to any server).

## 10. Round five (R5, hook bay): run on the PC 2026-12-23 12:16:13 to 12:22:53

`./pc_push_r5.sh`; `../pc_ps.sh - < pc_build_mq25_r5.ps1`; `./post_r5.sh SCRATCH`; `python3 build_mq25_r_ozp.py R5 --src out_r5`; `... R5 --src out_r5 --edm out_r5/tan/mq25.edm --variant _tangents`.
PC folder `mq25_r5\`. Same steps as section 9; new in `post_r5.sh`: `strike_r5.py`, `check_hook_r5.py` (about 45 s), views `fly_belly`, `bay_*`, sheet R4 against R5.
The R4 scripts still work on `out_r4/`, but `pc_push_r4.sh` would now push R5's part files: the R4 sources are those in `mq25_r4\scripts\` on the PC.

**Result (first try, every stage exit 0; `out_r5/post.txt`: every check passed; no script changed).** Thinned: the 10 nodes of R4 plus `hook_pivot`, `hook_doorpivot_FL` and `hook_doorpivot_L` (argument 25), one key each, the one at argument 0; all put back.
**`hkL` 4 mm / 13 deg is NOT a seal** (the seals on that node have no body vertex to pair with). It is the door panel itself: the outer edge face at its front outboard corner (X -5.952..-5.955, Y 0.163..0.166) is a self-crossing
strip about 2 mm wide and 18 mm high; its two triangles (11 + 16 mm2) face opposite ways and share one normal that points inward. The check then pairs those two vertices with the bay's edge wall across the 4 mm gap. The skin faces are right.
Nothing to see at that size; put the corner right in `part_hook.py` at the next export.
Server types `out_r5/servertest/` (V224_MQ25D, V224_MQ25DH); client package: `python3 build_mq25_watch_ozp.py R5`.

## 11. Round six (R6, release candidate, no moving surfaces): run on the PC 2026-12-23 15:26:53 to 15:30:41

`./pc_push_r6.sh`; `../pc_ps.sh - < pc_build_mq25_r6.ps1`; `./post_r6.sh SCRATCH`; `python3 build_mq25_r_ozp.py R6 --src out_r6`; `... R6 --src out_r6 --edm out_r6/tan/mq25.edm --variant _tangents`.
PC folder `mq25_r6\`. New in `post_r6.sh`: `check_r6.py`, views approach, pod_air_gear_down, bar073; sheet R5 against R6. `mq25_turbine_blur.png` is new (1024 x 512): never mix the DDS of rounds.
Member package, only on the owner's word: `python3 build_mq25_r_ozp.py v0.31 --release --src out_r6 --thumb PNG` (v0.30 is taken).
`pc_push_r5.sh` would now push R6's part files; the R5 sources are in `mq25_r5\scripts\` on the PC.


**Result (first try, every stage exit 0; `out_r6/post.txt`: every check passed; no chain script changed).** Thinned: the same 13 nodes as R5, one key each, all put back; all 22 launch-bar keys survived the exporter. The `hkL` corner flaw of R5 is gone.
**`snap_r6/` = the R6 sources, frozen at the push** (all scripts copied, every other folder a link; checked against `push.txt`). `post_r6.sh` and all R6 packages were run from `snap_r6/model/remodel/`; run R6 again only from there.
Server types `out_r6/servertest/` (V224_MQ25K, V224_MQ25KJ). `V224_MQ-25_Stingray_TEST_v0.31.ozp` is built, NOT published.

## 12. Round seven (R7 = R6 + control surfaces): run on the PC 2026-12-23 15:48:58 to 15:53:01

`./pc_push_r7.sh`; `../pc_ps.sh - < pc_build_mq25_r7.ps1`; `./post_r7.sh SCRATCH`; `python3 build_mq25_r_ozp.py R7 --src out_r7`; `... R7 --src out_r7 --edm out_r7/tan/mq25.edm --variant _tangents`.
PC folder `mq25_r7\`. The push sends `part_wing_tail_cs.py` under the name `part_wing_tail.py`, with `layout_cs.py` and `part_tail_cs.py`. Entry: round R7 (speed brake on), chosen from the version text.
Expect new names in `check_keys_raw.txt`: the exporter drops the middle key of every -1 / 0 / +1 surface curve; the motion is the same, the repair puts them back.

**Result (first try, every stage exit 0; `out_r7/post.txt`: every check passed).** Thinned: 21 nodes, one key each (argument 0): the 13 of R6 plus aileron, taileron, elevator and rudder on both sides; all put back. Flaps and spoilers were not thinned.
Changed before the run: `pc_build_mq25_r7.ps1` waits only for a Blender working in its own folder (another job now uses 4.5.18 too).
**`snap_r7/` = the R7 sources frozen at the push**, as `snap_r6/`; later additions to it: the R7 row in `build_mq25_watch_ozp.py`, v0.32 in `release_text.py` (both also in the live files). Run R7 again only from there.
**Hook stencil, broken border (R6 and R7 the same).** Two causes: the frame line is 12 art pixels = 6 mm, 0.9 texel where the skin has 146 texels/m; and the upper part of the frame lies across the seam between UV pieces of 146 and 220 texels/m
(about Z 0.15 to 0.20). Fix, not applied: line width 28 in `make_hook_stencil.py` (14 mm) and `z` 0.13 -> about 0.04 in `decals_mq25_r.json`, so all of it lies on the 220 piece. Needs a livery bake.
Server types `out_r7/servertest/` (V224_MQ25M, V224_MQ25MN). `V224_MQ-25_Stingray_TEST_v0.32.ozp` is built, NOT published.

## 13. Round eight (R8 = R7 without roll on the fins, whole hook stencil border): run on the PC 2026-12-23 17:04:18 to 17:08:18

`./pc_push_r8.sh`; `../pc_ps.sh - < pc_build_mq25_r8.ps1`; `./post_r8.sh SCRATCH`; `python3 build_mq25_r_ozp.py R8 --src out_r8`; `... R8 --src out_r8 --edm out_r8/tan/mq25.edm --variant _tangents`.
Member package: `python3 build_mq25_r_ozp.py v0.33 --release --src out_r8 --thumb PNG` = `V224_MQ-25_Stingray_TEST_v0.33`, an ordinary update of v0.32. PC folder `mq25_r8\`. The Lua is R7's text.
The push stops when `part_tail_cs.py` still has a taileron.

**Result (first try, every stage exit 0; `out_r8/post.txt`: every check passed; no chain script changed).** Thinned: 19 nodes, one key each (argument 0): R7's 21 without the two tailerons; all put back. Measured on the EDM: 11 / 12 move no fin vertex.
Stencil border whole on all four sides; its outer edge is slightly stepped along the top and the right, seen only from very near.
**`snap_r8/` = the R8 sources frozen at the push.** Server type `out_r8/servertest/V224_MQ25Q`. Release file `V224_MQ-25_Stingray_TEST_v0.33.ozp`: sha256 025c393d71715d029df4f53dc6cd88e3a5e53778a083cece426202aaee36f9d6, XXH3 e4ae2ac6228bfaf3.
