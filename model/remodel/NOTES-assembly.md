<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Assembly: first stage, lights, collision cells, connectors, contract check (2026-12-22)

| File | What |
|---|---|
| `build_mq25_r.py -- --out DIR [--write-lights] [--force]` | first stage; replaces `build_mq25.py` AND `add_gear.py`. No input file. 4 s on the Linux box |
| `lightpos_r.py` | finds every light place on the built skin by ray cast; used by the build and by `lights_r.py`, so they agree |
| `lights_r.py -- --out DIR` | replaces `add_lights.py`: 6 lenses + 6 formation strips (NOTES-slimes.md), material `DrogueGlow`, always on; rewrites `DIR/mq25_drogue.png` |
| `lights_mq25_r.json` | input of `add_fake_lights.py` (same 8 lights as 0.37, new positions). Refresh: `--write-lights`; the build warns when it no longer fits |
| `fold_parent_r.py -- --out DIR` | R3: after `add_fake_lights.py`, directly before `finish_r.py`: tip fake lights onto the fold pivots, outer cells renamed, argument 8 switched on |
| `check_contract.py NEW.edm --amend DIR/contract_amend.json` | amendments A1-A3, A6-A9, as far as the file lists them; R1, R2 and R1 + 0.38 files work too; without `--amend` as before |

The build exits 3 on an error (and saves nothing), 0 otherwise; a missing or failing part module is a loud warning. Read the last lines: `BUILD clean` or
`BUILD with n WARNING(S)`. It passes `part_gear.cut_wells` to the fuselage and `part_fuselage.skin()` to wing_tail and gear (`ctx['body_skin']`).

## Wing fold: the scene state between the stages (R3)

- `build_mq25_r.py` saves **frame 200 = gear DOWN, wings SPREAD at every frame**. The two fold actions are taken off there (`part_wing_tail.fold_actions(False)`) and
  put on by `fold_parent_r.py`. So the paint stages, `add_drogue.py` and `lights_r.py` may use frame 100 or 200 as before and need no `fold_actions` calls.
- After `fold_parent_r.py`: frame 200 = gear down AND wings FOLDED, frame 100 = gear up, spread; saved at frame 100. `finish_r.py` exports at frame 10 = spread.
- Outer panel meshes are in their pivot's space: always go through `matrix_world`.
- `lightpos_r.py` reads the panel through the pivot's static frame, so it gives the spread place whatever the frame. `LP.ride(obj, side)` hangs a part on the panel; `LP.RIDERS` lists them.
- Outer wing cells are called `WING_L_fold_collision` / `WING_R_fold_collision` until `fold_parent_r.py` renames them `WING_L.001` / `WING_R.001`: the `_collision` ending keeps
  every stage from painting or rendering them, and ED's exporter cuts `.001`, so the EDM gets `WING_L` and `WING_R` twice.
- The exporter MERGES fake lights that share a material into one node (R2: 8 lights in 3 nodes). It is not known whether it keeps the pivot of each light when it does;
  C40 fails if one does not move with argument 8. Way out then: a material of their own for the tip lights (changes C37).

## Chain on the PC (Blender 4.5.18 with io_scene_edm; $W = scripts, $D = build folder, $B = blender.exe)

Needed in one folder $W: `layout.py rlib.py lightpos_r.py part_*.py build_mq25_r.py lights_r.py lights_mq25_r.json fold_parent_r.py finish_r.py mq25_turbine_blur.png`, the surface
stages, plus the unchanged `add_drogue.py add_fake_lights.py v224_fakelight.png`. In $D: `mq25_drogue.png` (from the 0.37 build).

| # | Command | Note |
|---|---|---|
| 1 | `$B -b -P $W\build_mq25_r.py -- --out $D` | writes mq25.blend, contract_amend.json, lights_mq25_r.json, gray mq25_navy_tps.png |
| 2 | surface stages in order `uv_r.py`, `livery_r.py`, `detail_r.py` on `$D\mq25.blend` | arguments: NOTES-surface.md. The build makes NO UV layer on visible parts: finish_r stops without this stage |
| 3 | `$B -b $D\mq25.blend -P $W\add_drogue.py -- --out $D --drogue-png $D\mq25_drogue.png --chain --segments 24` | unchanged script |
| 4 | `$B -b $D\mq25.blend -P $W\lights_r.py -- --out $D` | after 3: copies material `Drogue` to `DrogueGlow` |
| 5 | `$B -b $D\mq25.blend -P $W\add_fake_lights.py -- --lights $D\lights_mq25_r.json --tex $W\v224_fakelight.png --save $D\mq25.blend` | unchanged script; the copy in $D always fits the build |
| 5b | `$B -b $D\mq25.blend -P $W\fold_parent_r.py -- --out $D` | R3. Exit 3 = a rider is missing or hangs wrong |
| 6 | `$B -b $D\mq25.blend -P $W\finish_r.py -- --out $D --name mq25` | needs image nodes NM and ROUGHMET, else exit 3 |
| 7 | the Linux box: `check_contract.py mq25.edm --amend contract_amend.json` | file from the SAME build |

Do NOT run `livery_bake.py`, `detail_bake.py`, `add_gear.py`, `add_lights.py`, `finish_shahed.py`.

## add_drogue.py on this blend (tried on the Linux box in a scratch copy patched for Blender 5; the original was not run)

- Runs through with `--chain --segments 24`; hose, basket, joints and lamps land in the new store's cup and lamp housings.
- Original needs Blender 4.5: it uses `action.fcurves` (gone in 5.x) and the exporter add-on's object property `VISIBLE`.
- Stowed basket: canvas ring r 0.231 against a cup mouth of 0.2247 (0.37: 0.226): it cuts the liner by about 6 mm, seen as slivers at the
  bottom of the rim. Same kind of overlap as on 0.37. Not fixable on the airframe side without breaking C46-C47.
- It sets the scene to frame 200 (gear down), range 0..200; the build already saves it so.

## Lights (Blender axes)

| Item | 0.37 | New | On |
|---|---|---|---|
| BANO_1 / 2 | -0.53, +-11.45, 0.09 | -1.199, +-11.470, 1.072 | tip face, 0.10 m behind the leading-edge corner |
| BANO_3 | -7.62, 0, 0.36 | -7.529, 0, 0.710 | sloping tail deck, 0.11 m ahead of the nozzle's top edge (X -7.63), aft of the grilles |
| BANO_4 | -0.50, 0, -0.66 | -0.500, 0, -0.486 | belly, 0.38 m from the nearest gear door, clear of all blades |
| BANO_5 | -2.00, 0, 0.67 | -2.000, 0, 1.456 | crown |

Connectors 20 mm, fake lights 50 mm proud of the skin. Cones, yaw, sizes, colors, luminance: copied from `../lights_mq25.json` and compared equal.
Strips: replaced 2026-12-22 by the Hornet-style layout (wing root, fin, wingtip edge): NOTES-slimes.md.

## Collision cells

Body = six-sided tubes measured on the skin (CREW_1, FUSELAGE_TOP, ENGINE, 32 triangles each, cuts at X 3.875 and -4.65 as in 0.37); WING_L / R = one
tapered box each along the real chord plane, cut at the fold line: inner half static, outer half on the pivot (12 each). 144 triangles. The fins have no cell (0.37: neither).

## Guessed

(Strip guesses removed: NOTES-slimes.md.)

No photo (owner 10, 12, 15, 19, pax_adn_tail) resolves a tail light; the deck above the nozzle is the contract's place (A1), not a photo's.

## State of the assembled aircraft (R3, 2026-12-23; `BUILD clean`, check_scene 0 failing spread and folded)

| Family | Objects | Triangles | Budget |
|---|---|---|---|
| fuselage (with wells cut) | 9 | 23,016 | 28,000 |
| wing_tail (4 wing parts, 2 fins) | 6 | 19,720 | 20,000 |
| gear | 29 | 18,086 | 18,100 |
| store (blades, hub, blur disc separate) | 6 | 8,958 | 9,000 |
| lights (`lights_r.py`) | 12 | 1,400 | 1,400 |
| total | 62 | 71,180 | 76,500 |

- Fold swing 0..1 with the gear down, step 0.02, mesh overlap of both panels and their lenses and strips against everything and each other: no contact.
  Least clearances, vertex to surface, at 1.0: panel to panel 0.31 m, body 0.70, pylon 0.73. Folded: 9.40 m wide, 4.55 m high over the mod's ground.
- Gear swing at spread (step 0.05): no contact with body, wing, store, duct; no door touches a door or a leg part; leg parts touch only their joints,
  except `braceN_up` into `legN` at 0..0.05 (folded in the well). Open doors no longer cut the body.
- Lenses 4 to 6 mm in, 18 to 32 mm out; strips 4 mm out, 8 mm in; the same places as R2.
- Wing root 131 mm, fin root 64 mm inside the skin; no wing solid in the main wells. Pylon top 53..58 mm inside the wing.
- Engine_1 stays at (-7.62, 0, 0.12), BELOW the nozzle's lower lip and outside the skin: orchestrator's decision (layout.py). Nothing here moves it
  or tests it against the skin.
- Pictures: `out_r3/clay` (blur disc hidden, so the store shows no blades with the gear up), folded views `folded_*`.

`check_contract.py`: 0.37, R2 and R1 + 0.38 pass with their own files. The A7 tests were tried on the R2 file with the fold put in by a script (passes; wrong angle,
fixed connector, missing shell or fixed fake light each fail). NOT run: an exported R3 EDM, Blender 4.5.

---
# R4: the carrier round (2026-12-23)

**`carrier_r.py`** is the one switch for struts, steering, wheels, launch bar and hook. `build_mq25_r.py` saves them OFF (legs parked, bar up, hook stowed at every frame);
`fold_parent_r.py` puts them ON together with the wing fold. `surf_r.visual()` takes them off again if a paint stage is run on a final blend, and stops when the pose is not the
parked one. With them on, frame 100 is NOT parked (struts at argument 0, legs 0.20 / 0.24 m low) and frame 200 is hook down, gear compressed, steered 75 deg.

| Family | Objects | Triangles | Budget |
|---|---|---|---|
| fuselage / wing_tail / store / lights | 9 / 6 / 7 / 12 | 23,016 / 19,720 / 9,470 / 1,400 | 28,000 / 20,000 / 9,500 / 1,400 |
| gear | 43 | 19,074 | 20,500 |
| hook | 4 | 1,482 | 1,500 |
| total | 81 | 74,162 | 80,900 |

71 arguments, 13 connectors, 15 shells (13 names). New shells, 12 triangles each: `HOOK` on `mq25_hook_pivot`; `WHEEL_F / L / R` on the STRUT nodes (a box must not roll), 0.080 m over the
wheel bottom; `LAUNCH_BAR` on `mq25_gearlaunchbar_N`, half-width 0.105 (T-head 0.10). Least height over the ground, parked / full compression: wheels 0.080 / 0.060 (nose, with the
mains on the higher ground), bar fully down 0.104 / 0.084.

**Keys.** `DIR/anim_keys.json` (build) = every key of the 45 moving airframe nodes. The exporter drops keys that lie on a line (0.38: argument 43, three keys became two), so a wheel with
keys every 90 deg may arrive without a turn. `edm_restore_keys.py` puts missing keys back, `edm_check_keys.py` compares keys and motion; both tried on the real R3 EDM, whole and thinned by script.

**Without an exporter:** `blend_model.py` writes the final blend as a .pkl that `check_contract.py`, `edm_check_keys.py`, `strike_r4.py` read like an EDM. C01, C24-C27, C36, C37, C39, C40, C51 cannot
pass on it (file name, exporter's key thinning, materials, lights).

**Strike angle, hook stowed** (`strike_r4.py`; ground = plane tangent to the main tires): main struts extended 12.9 deg, parked 10.3, full compression 8.8 (pin eye, X -5.36). Aft belly blade: 13.6 / 11.0 / 8.9.
Highest pitch seen on the ground before the gear changes: 9.9 deg. Clear by 33 mm parked, 87 mm INTO the ground at full compression.

Main wheels move 35 mm sideways over the full stroke: the legs lean 7 deg and slide along themselves (C54 allows 50 mm; NOTES-lua.md asked for 5 mm).

---
# R5: the hook bay (2026-12-23; owner: "Fix it")

Fuselage 23,218 triangles, hook 12 objects / 2,572 (budget 2,800), others as R4; 89 objects, 75,454 with the lights. Still 71 arguments, 13 connectors, 15 shells; 49 moving nodes in `anim_keys.json` (45 + four bay doors).

- **Argument 25** has five turning nodes. The amend file now carries `turns` for them (from `layout.HOOK`), where an R4 file carries one `sweep`: `check_contract.py` follows the file, no switch needed.
- **Paint.** `surf_r.hook_open(1)` = doors open, arm down, by hand: only for the first AO image (everything inside). The skin and the door outsides use the image with every door closed.
  The painted belly panel at X -5.75 is gone (the doors are there) and the frame line at x_ref 14.95 stops at the bay.
- **Checks.** `check_hook_r5.py` (final blend): rays into the closed bay, argument 25 every 0.02, gear down at three strut values. `strike_r5.py`: strike and open doors. `check_doors_r.py` also lists hkFL / hkFR / hkL / hkR
  (hkL shows 4 mm / 13 deg at worst; probably the seal on the same node: `check_hook_r5.py` finds nothing outside the skin).
- **Strike, hook stowed** (struts extended / parked / compressed): belly blade 13.57 / 10.99 / 8.88, doors and skin 14.7 / 12.0 / 10.65.
- **Open bay doors over the ground at +6 deg, mains compressed: 0.167 m** with the seals on the left doors (0.197 is the door edges alone); at +8 deg compressed they reach 11 mm into the ground.

---
# R6: release candidate, no moving surfaces (2026-12-23)

R6 = the R5 airframe + raised hook + launch-bar curve + store turbine states + hook stencil + the R6 Lua. R7 = R6 + flaps, ailerons, spoilers, all-moving fins.

**Two wing parts, one chain.** `part_wing_tail.py` is now a small selector: with an aircraft in the scene it takes the part that aircraft was built with; in an empty scene `MQ25_ROUND=R7` gives
`part_wing_tail_cs.py`, anything else `part_wing_tail_r5.py`. That R5 file is byte for byte the one of the R5 export: md5 1f2c601b1689f169e147f526b64d0790 in `out_r5/pipe.log` (push list) and here.
`pc_push_r6.sh` sends the R5 file itself under the name `part_wing_tail.py` and stops if it finds a moving surface in it. The other stages ask `hasattr(PW, 'SURF')` / `'fin_pivots'`; without them they work as in R5.

| Family | Objects | Triangles | Budget |
|---|---|---|---|
| fuselage / wing_tail / gear | 9 / 6 / 43 | 23,218 / 19,720 / 19,074 | 28,000 / 23,500 / 20,500 |
| store / hook / lights | 9 / 12 / 12 | 9,454 / 2,560 / 1,400 | 9,500 / 2,800 / 1,400 |
| total | 91 | 75,426 | 85,700 |

- Contract: 71 arguments. CONTRACT A18 / A19 and the "80" in NOTES-lua.md belong to R7; the checker follows the amend file of the build. New line C61 = the turbine's states. Visibility nodes on 4 and 8 must be exactly the four of the turbine.
- `LAUNCH_BAR` shell: underside 5 mm below the bar's center line (was 30): 0.052 m over the ground at 85 = 1 with all struts compressed.
- Stencil: `make_hook_stencil.py` -> `mq25_hook_stencil_dark.png`, left side, X -6.88 (photo -7.05: moved 0.17 m forward, clear of our frame line at x_ref 14.95). `livery_r.py` also finds art beside the scripts.
- `check_r6.py`: bar at the game's poses, wings folding; for an R7 aircraft also the surface sweeps and light tests.

---
# R7: R6 + control surfaces (2026-12-23)

Build on the Linux box with `MQ25_ROUND=R7` (first stage only; the later stages see what the aircraft has). 80 arguments, 65 moving nodes, 607 keys.

| Family | Objects | Triangles | Budget |
|---|---|---|---|
| fuselage / wing_tail / gear | 9 / 16 / 43 | 23,218 / 20,020 / 19,074 | 28,000 / 23,500 / 20,500 |
| store / hook / lights | 9 / 12 / 12 | 9,454 / 2,560 / 1,400 | 9,500 / 2,800 / 1,400 |
| total | 101 | 75,726 | 85,700 |

- **Contract.** `build_mq25_r.surface_args()` merges wing and fin nodes per argument (11 / 12 list one of each); `fins` in the amend file = what each fin strip rides on (C41).
- **Paint** (`surf_r.surface_kinds`): cove around the flaperon noses and the end plates dark; spoiler bay = upper livery color x 0.62, no markings; spoiler undersides white, their edges and slits dark; noses and end faces skin.
  AO without posing: outer panel baked with its surfaces hidden, flaperons and spoilers each baked alone, fins without their roots and the other way round. Insignia: a second entry in `decals_mq25_r.json`
  on `spoiler_inL` with `"plane": "mq25_wing_tail_outerL"` (its plane is laid on the first part). Lines: spar .60 and ribs stop at the spoilers, rib 7.60, rivets at 0.75 chord.
- **Shells do not follow the surfaces**: the outer wing cell stays whole.
- `check_r6.py` on an R7 aircraft: A wing sweeps and light, B `tail_check`, C fold on deck with rudder +-1, elevator to +-1, aileron +-1, D launch bar.
- `rlib.is_visual` now knows `WING_L.001` as a collision cell; before, it counted as visible in a final blend.

---
# R8: R7 without roll on the fins (2026-12-23)

Owner, after watching R7: "only feed back i have is the roll on the tailerons things ... seems kinda funny". Fins: arguments 15 / 16 (pitch) and 17 / 18 (yaw) only; 11 / 12 turn the wing ailerons. Still 80 arguments,
63 moving nodes. Build with `MQ25_ROUND=R8`, from the first stage: a blend made before still has the old nodes. R7 itself: only from `snap_r7/`.
Hook stencil: border 28 px = 14 mm (was 12), z 0.04 (was 0.13), so all of it lies on one UV piece. The font of all stencils stays USN Stencil (owner's decision, 12-23).
