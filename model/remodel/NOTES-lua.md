<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# R4 aircraft definition (Lua): notes (2026-12-23)

Files: `entry_r4.py` (the text), `eval_entry.py` (loads an entry with stub functions, compares, proves), `build_mq25_r_ozp.py` (packer, uses both).
The mod's `entry.lua` is not changed. Nothing here has run in DCS except the flight numbers (run 8).

    python3 entry_r4.py --diff [--shells] [--static]       # for the owner to approve
    python3 eval_entry.py --prove                           # run again after ANY change to layout.py, entry_r4.py or the mod file
    python3 entry_r4.py --test-type V224_MQ25C --shape mq25c [--shells] [--only KEY=VALUE ...] --out DIR/entry.lua

Test type: `--only` takes a key of `FLIGHT` or a finished DCS field (dotted), value = Lua, `nil` removes, `+KEY=VALUE` adds a new field.
`--base today` = the mod's present numbers. No livery mount; the texture mount only with `--textures`. Since R6 it has `net_animation` (`--only net_animation=nil` removes it).

## Every number and its reason

| Field | Value | Reason |
|---|---|---|
| `bank_angle_max` | 45 (was 30) | `FLIGHT['bank']`. V224_MQ25H trapped on its first arrival with 45 (run 13); the server measured the stock S-3B Tanker and H rolling to 45.0 deg on the same 250 KIAS tanker legs (orchestrator, 12-23) |
| `has_speedbrake`, `cx_brk` | false, 0 | `FLIGHT`. Test type V224_MQ25J has true and 0.05. Off until its run reports. The real aircraft HAS spoilers: panels on the outer wing's upper side, seen in four photos (`SCOPE-CONTROL-SURFACES.md`, "Spoilers"). Their use as a speed brake in flight is not shown |
| hang fix, 6 fields | `HANGFIX`, `WRECK_FIRE` in `entry_r4.py` | `flight/CLIENT-HANG.md` section 4.2. V224_MQ25F ran clean on his PC, trap included. Which field cures it is not known, so keep all six |
| `net_animation` | {72, 950, 951, 952} | section "R6" at the end |
| The 11 flight numbers of R4 | `FLIGHT` in `entry_r4.py` | `flight/FLIGHT-MODEL.md` section 5, "Revised". Run 8 (`(hose project)/mp-probe/runs/run8/analyze_run8.out`) flew exactly these values as `V224_MQ25LA`: lift-off 115 kt, final 125 kt on 3.0 deg, touchdown 109 kt at 12.75 t, taxied in and shut down. The same run with only `CAS_min` = 45 (`V224_MQ25LB`) did not land. |
| `nose_gear_pos`, `main_gear_pos` y | -(1.46 + normal-weight stroke) per leg; -1.56 with the default strokes | `layout.GROUND_Z` and `layout.GEAR_STROKES`, computed at run time; x and z from `layout.GEAR_NOSE` / `GEAR_MAIN`. Meaning: next section |
| reversal / normal-weight stroke | 0.25 / 0.10 (default) | the orchestrator's brief, used until `layout.GEAR_STROKES` exists. The ratio 0.40 is today's nose value (0.06 / 0.15) |
| direct stroke | 0 | every file read: S-3B.lua, A-6E, E-2C, C-2A |
| `main_gear_amortizer_normal_weight_stroke` | set | was never set (`mod/V224_Drones/entry.lua` l.87-89). Runs 5 and 8 logged main strut arguments 4 and 6 = 0.000 parked, nose 0.400 |
| `nose_gear_wheel_diameter`, `main_gear_wheel_diameter` | `layout.WHEEL_DIAMETER` | the as-built tires (orchestrator). Until the name exists: today's 0.42 / 0.60, with a warning |
| `tand_gear_max` | 3.73 | `layout.TAND_GEAR_MAX`; S-3B, E-2C and C-2A have 3.73 |
| `launch_bar_connected_arg_value` | 0.80 | `layout.LAUNCH_BAR_CONNECTED`. The value belongs to our bar's geometry. The exported E-2C table has no such field, so it may not be needed for AI |
| `wing_type` | `FOLDED_WING or 2` | S-3B.lua l.130; the exported S-3B and E-2C tables show 2. The `or 2` covers a plugin without the name |
| `FoldableWings` 8 / 20 s | R3, unchanged | SCOPE-CARRIER.md stage 1 |
| `LaunchBar` 3.0 s down, 2.5 s to the shuttle position, 3.0 s up | inference | between S-3B (2.4 / 2.2 / 1.5 s) and A-6E (4.5 / 4.0 / 4.0 s) |
| `LaunchBar` 1.0 s down -> shuttle, 1.0 s pull, 0.2 s shuttle -> down | A-6E l.528-530 | Pull keeps the bar still (from 0.80 to 0.80), as the E-2C and C-2A do (0.866 to 0.866) |
| `ChangeDriveTo`, `VelType` | S-3B.lua `LaunchBar` | copied as mechanism names |
| critical_damage 3, no `args` | hook, bar, wheels | S-3B l.572-576 and A-6E: 3 (A-6E's hook 5). No `args` because our model has no damage arguments, as the template's gear boxes |

## What `*_gear_pos` means (corrects "DCS puts these points ON the ground")

The points are the wheel bottoms with the struts fully EXTENDED. Parked, the aircraft sits `normal_weight_stroke` lower. Calculated from the Lua against the logs:

| Aircraft, parked | Calculated pitch / origin height, points minus normal stroke | If the points were on the ground | Logged |
|---|---|---|---|
| S-3B Tanker | 1.98 deg / 1.89 m | 2.24 / 2.29 | 1.98 / 1.89 (`ground/results/S3B_rwy.txt`), 1.98 / 1.9 (run 7) |
| C-2A | -1.08 / 2.01 | -1.24 / 2.13 | -1.08 / 2.0 (run 7) |
| MQ-25 today | 0.31 / 1.17 | 0.92 / 1.18 | 0.31 / 1.2 (run 8) |

The older reading came from the MQ-9, whose main normal stroke is 0, so both readings agree there.

Convention for R4 (orchestrator, 2026-12-23): the MODEL has its wheel bottoms on -1.46 at the PARKED strut value (normal / reversal). So:
- Lua point height = -(1.46 + normal-weight stroke), nose and main separately. X and lateral unchanged.
- Predicted parked attitude: pitch 0.00 deg, origin 1.46 m above the ground, whatever the two strokes are. `eval_entry.py --prove` checks it, line (p).
- Model wheel bottom: -(1.46 + normal) at strut argument 0, -1.46 parked, -(1.46 + normal) + reversal at 1. With the defaults: -1.56 / -1.46 / -1.31.
- In the air (argument 0) the wheels hang the normal-weight stroke lower than the parked pose.
- R3's model has no strut arguments and its wheels are on -1.46, so a test type on the R3 model parks correctly too.

## Carrier categories

| Field | Ours | Who has it |
|---|---|---|
| Land | "AircraftCarrier With Arresting Gear" | S-3B, S-3B Tanker, E-2C: the stock AI-only carrier aircraft |
| | "AircraftCarrier" | A-6E, F-14B, A-4E-C, C-2A |
| Take-off | "AircraftCarrier With Catapult" | all of the above |

- Both landing names: the stock files split into two groups that each use one, and USS_CVN_71 offers both (SCOPE-CARRIER.md section A). Listing both keeps the aircraft
  valid whichever one the AI or the editor matches.
- Take-off has only the catapult name. Every ED and Heatblur catapult aircraft I read does the same. Plain "AircraftCarrier" would offer deck-run take-offs it cannot make.
- "With Tramplin" (ski jump) is left out: the MQ-25 does not use one. The C-2A lists it.
- Risk [inference]: plain "AircraftCarrier" may also match ships without wires. If the server tests or the editor show that, remove it: `LAND_CATEGORIES` in `entry_r4.py`.
- To test the difference: `--only LandRWCategories.2=nil`.

## LaunchBar moves

S-3B and E-2C both declare these six, so all six are in: Retract -> Extend, Retract -> Stage, Any -> Retract, Extend -> Stage, Stage -> Pull, Stage -> Extend.
A-6E and F/A-18C write the way back as Extend -> Retract and Stage -> Retract; "Any -> Retract" covers both. No file says which move the game refuses to miss.

## Requests and open points

- `net_animation`: see "R6" below. The list of carrier arguments that stood here is WITHDRAWN.
- `mechanimations` has no door entries. The stock C-17A has none either, so this is normal.
- The hook has no Lua field in any file read. Argument 25 is expected to be driven by the game [inference].
- `length`, `height` unchanged. The strokes and the 14 t nominal mass have not been tried in a deck landing.

## For the assembly worker: what `check_contract.py` should accept (A11-A17)

| Check | Accept |
|---|---|
| C17 | exactly 13 connectors: the 9 old + `hook_joint`, `hook_point`, `launch_bar_point`, `holdback_bar_point` |
| C08-C16 poses | the 9 old connectors do not move with any of the nine new arguments |
| new connectors | `hook_point` moves with 25 and `hook_joint` does not; `launch_bar_point` moves with 85, 1, 2; `holdback_bar_point` moves with 1 and not with 85. Whether it follows 2 is the gear worker's design |
| C20 | the 62 of R3 + 1, 2, 4, 6, 25, 85, 101, 102, 103 = 71, none missing, none extra |
| key ranges | 1, 4, 6, 25, 85, 101-103 cover 0..1; 2 covers -1..1 |
| C21-C23 | unchanged at 2 = 25 = 85 = 0 and the struts at their parked value |
| strut travel | wheel bottom rises by the reversal stroke from argument 0 to 1, straight up within 5 mm, and is linear |
| C42-C45 | wheel bottom y -1.46 at the parked strut value (normal / reversal), and -(1.46 + normal stroke) at strut argument 0, both within 10 mm |
| parked clearance | at the parked value nothing is lower than -1.46 (+-0.01), as C45 today; the hook stowed, the launch bar stowed. The bar at 1.0 and the hook at 1.0 may reach lower |
| C30 | 13 names / 15 shells when the five carrier cells are there, else 8 / 10. Never a part of the five |
| C31 | `HOOK` on 25; `LAUNCH_BAR` on 0, 1, 2, 85; `WHEEL_F` on 0, 1, 2; `WHEEL_R` on 3, 4; `WHEEL_L` on 5, 6 (parents may be fewer if the shell is hung higher, but at least the gear argument) |
| C32 | at the parked value (ground = -1.46): no shell closer than 0.05 m to the ground. That includes the wheel cells: make them smaller than the tires |
| Lua | the checker's Lua numbers for C42-C44 come from the mod's `entry.lua` (axles). For R4 read `entry_r4.numbers()['nose'/'main']` and compare with the wheel bottom at strut argument 0; diameters from `['wheels']` |

## 2026-12-23 11:45: `flaps_maneuver` 0.5 -> 1.0 (orchestrator)
Reason: `flight/FLIGHT-MODEL.md` section 3C (carrier): the catapult end speed is fixed, full take-off flaps are needed for a 15.8 t launch at 25 kt over the deck. 0.5 was the value flown on the runway in run 8; 1.0 is unflown until the R4 runway run. Test type `V224_MQ25CH` keeps 0.5 for comparison.

## R6 (2026-12-23)

**Rounds.** `entry_r4.py` makes the R6 text by default: hang fix, bank 45, `net_animation`. `--round R4` and `--round R5` give the old texts from frozen numbers (`ROUNDS`), whatever changes
later in `FLIGHT` or `layout.py`. `--prove` compares them byte for byte with the shipped packages and server types. Default R6 test type = V224_MQ25H as flown, plus `net_animation`.

**`net_animation`.** Exactly `{72, 950, 951, 952}`, in `extra` just before `attribute`, as in the hose session's V224_MQ25N, which has flown it in multiplayer.
- 72 = store lamps; 950 slinky phase, 951 droop, 952 whip phase = the hose shapes baked into the model.
- Prepared for a server-side hose animation, off by default. With nothing writing 950 to 952 they stay 0 and the hose is the game's own. No DLL, hook or driver is in the package.
- Never 42, 43 or 44: the game drives them, and listing them made the basket jitter (their probe 1).
- **Withdrawn: my request to add 0 to 6, 8, 25 and 85, and the control surfaces 9 to 12, 15 to 18 and 21.** The hose session, which has flown the line, reports that clients already see
  game-driven arguments move without it. Listing one can make the server's copy fight the client's own, as it did with 42 to 44.

**Control surfaces (arguments 9, 10, 11, 12, 15 to 18, 21): nothing to declare.** Checked against S-3B, A-6E, E-2C and C-2A: no stock file has a mechanimation for them.

| Argument | What in the Lua affects it |
|---|---|
| 9, 10 | `flaps_maneuver`: take-off setting (1.0 = full). Runs 11 and 12 logged 0.5 and 1.0 accordingly |
| 21 | `has_speedbrake`. **False now, so the spoilers will never move in R6.** True (with `cx_brk`) is V224_MQ25J |
| 11, 12, 15 to 18 | none found; the game derives them from its own flight model |
| 13, 14 | slats: the game sends 1 with flaps down; the model has none, so nothing shows |

**Layout changes of R6** (hook 59 deg and its new down point, longer launch bar on a keyed curve): no text of ours quotes them. `LAUNCH_BAR_CONNECTED` is still 0.80. In the stroke the game
holds 0.72 to 0.745, not 0.80 (run 12), whatever the Lua says.

**Checker, for the assembly worker (A18 to A21; the 80 is R7, R6 has 71):** C20 = the 71 of R5 + 9, 10, 11, 12, 15, 16, 17, 18, 21 = 80, none missing, none extra; keys of 11, 12, 15 to 18 cover -1..1, those of 9, 10, 21
hold still from -1 to 0 and move to 1; sides and senses as in A18; every surface neutral at 0; arguments 950, 951, 952 required, no longer optional.

## R7 (2026-12-23): the speed brake
R7 = the R6 text with `has_speedbrake = true` and `cx_brk = 0.05`, nothing else (`--prove`, line (r)). R6 is frozen in `ROUNDS` as exported; its texts are pinned by md5. The command line default stays R6: use `--round R7`.
- Why: the R7 model has the spoilers on argument 21, and the server measured on V224_MQ25J that the game moves 21 once the type has a speed brake: out for about 35 s in the pattern slow-down
  (206 to 140 kt), and on every landing from 14 m above the runway through the roll-out (orchestrator, 12-23). J's deck run was still flying when this was written.
- The reference photos show the spoilers: panels on the outer wing's upper side in four pictures (`SCOPE-CONTROL-SURFACES.md`, "Spoilers"). No photo shows them used as a speed brake in flight.
- The packer picks the round by the package version (R4 to R7) and refuses an R7 entry on a model without moving surfaces, and the other way round.

**R8 (2026-12-23)** = R7's text, live (`--round R8`); R7 is frozen in `ROUNDS`, pinned by md5 in `--prove`. The fins' roll input was model only; no Lua change.
