<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# MQ-25 store ram-air turbine: can it spin in DCS? (research 2026-12-22 22:14 CST)

**Verdict.** The model can be made to spin it: two shipped models key a pod turbine on a draw argument. Whether DCS drives a
continuous argument on our AI MQ-25 is **not proven**. Recommended: key the turbine on **448** now (static if DCS never drives it),
then log 448 in one flight. Proven fallback that needs no new argument: rotation keyed on hose argument **42**.

**Result, 2026-12-23.** The hose job's server log, three runs in the night of 2026-12-22/23 (as relayed by the orchestrator): with our AI
tanker airborne, argument **448 reads 0.0000 every time**. DCS does not drive it on our type. Writing it from the server would cost server load
the owner does not want. Built instead: option **c** below (blur disc in flight, still blades with the gear down, switched on argument 0);
see `NOTES-store.md`, "Turbine blur". The 448 keys stay in the model. The recommendation above is therefore superseded.

**Argument 41, 2026-12-23.** Hose job trace (the Linux box `(hose project)/mp-probe/runs/argtrace-air.txt`, run4e, test server A server, read every 2 s):
41 = frac(0.2 x model time + 0.004), a 0..1 sawtooth of exactly 5.000 s, at all 184 samples, identical on two airborne AI tankers; 448 = 0 throughout.
The model now turns a second blade set on 41 with the gear up, behind the blur disc (`NOTES-store.md`).

**Gear down in the air, R6, 2026-12-23.** 41 stands still there and nothing else cycles (`servertest/runs/run12/RUN12-SUMMARY.md`). Built: a dense disc in that state, still blades on the wheels only
(arguments 4, 8 and 0, visibility only); table in `NOTES-store.md`, "Who shows when". This replaces "still blades with the gear down" above.

| Proven | Not proven |
|---|---|
| DCS drives 41 on our AI type, airborne, on a server without clients | that a client computes the same value (likely: it depends only on mission time) |
| it wraps at 1, so whole turns give no jump | what 41 does on the ground (does not matter: the turning set is hidden with the gear down) |
| | how smoothly it moves between pictures: samples were 2 s apart |
| | what 41 is for in DCS, and whether a game update keeps it |

If a client does not see 41 move, flight shows still blades behind a faint disc.

## 1. Existing models (read with `model/edmtol.py`; rotation = summed key angles)

| Model | Turbine node | Argument, keys | Who drives it | Other pod args |
|---|---|---|---|---|
| Heatblur A-6E / KA-6D, `(local copies of game models)/a6e/HB_A-6E.edm` (D-704) | `D_704_Rat_Spinner ` | **706**, 5 keys 0..1 = 360 deg | unknown (no Lua reference; not in the A-6E `net_animation`, `ground/ed/a6e.lua:540`) | 42/43/44 hose, 700, 750 vis, 701/702 drogue |
| KC-135MPRS (ships in the AV8BNA folder), `(local copies of game models)/kc135/kc-135MPRS_lod00.edm` | `wing_pod_propL`, `wing_pod_propR` | **448**, 5 keys 0..1 = 360 deg | unknown (no Lua reference found; AI-only type, so engine-driven or never driven) | 42/43/44, 47/48, 71, 81, 215, 225 |
| KC-130, `(local copies of game models)/kc130/kc-130_lod0.edm` | none found by name | 407-410 are large rotations (not identified as pods) | - | - |
| IL-78M (copied from the PC) | no pod turbine found by name | 407-410 = `VANE-PLAIN-*-ENG*` engine fans | - | 42-48 hoses |
| KC-10 (community), `(local copies of game models)/mam_kc10/` | none | 324/325 fan visibility | - | 42/43/44 |
| ED S-3B Tanker (shape `KS-3A`, `CoreMods/tech/HeavyMetalCore/Database/Aircraft/S-3B.lua:721`) | **not inspected** | - | - | model is inside `Shapes/Aircraft.edce` (encrypted; not touched) |

A web search summary quotes a DCS forum user saying the S-3 pod turbine is static in game. The page returned HTTP 403, so this is **unverified**.
Lua search for 448 / 706 (PC `CoreMods\aircraft`, `CoreMods\tech`, `Scripts\Database`, `Select-String`): no hit that refers to a draw argument for a pod.

## 2. Arguments driven on an AI tanker in flight

| Argument | Behavior | Evidence |
|---|---|---|
| 42 | hose: 0 -> 1 in about 16 s on extension (t=285..301); 0.78..1.00 while in contact | `watch/runs/watch-20261216.txt`; `(hose project)/the project log` contact table |
| 43, 44 | basket swing, irregular | same |
| 72 | store lamps, stepped 0/1 | `watch-20261216.txt` (TEXACO MQ25: 0.00 x634, 1.00 x131) |
| 0, 3, 5 | gear, 1 = down | `watch/watch.lua`, HANDOFF 5f |
| 407 | props cycle on our **TurboProp** drones | `the project log:157` (owner "okay it worked"); `mod/V224_Drones/entry.lua:42-66` |
| 448, 706, 407 on our MQ-25 | **never logged** | ARGS lists in `watch/`, `plug/`, `kc135/`, `guntest/`, `playarg/` |

**407 on a jet.** Our MQ-25 gets the `TurboJet` block (`entry.lua:127-129`). `entry.lua:42-44` records that the prop did not turn with
TurboJet and did with TurboProp. But ED's IL-78M keys its engine fans on 407-410 and KC-135MPRS (`type="TurboJet"`,
`KC135MPRS.lua:331`) has large rotations on the same numbers, so DCS may drive 407 for jets after all. Unresolved; one log line settles it.
Forcing it by switching the MQ-25 to `TurboProp` is a Lua and flight-model change: **not allowed in this job**.

## 3. Options

| | Option | Needs | Result / risk |
|---|---|---|---|
| a1 | Key on **448** (pod-turbine number used by KC-135MPRS) | model only: turbine on its own pivot, 5 rotation keys over arg 0..1 (one turn) | **Recommended.** True spin if DCS drives it for our type; otherwise identical to static. 448 is unused in our model scripts. Unproven until logged |
| a2 | Key on **42**, about 16 turns over 0..1 | model only: 65 keys (90 deg steps) | Proven driven. About 1 rev/s while the hose extends, and turns with reel take-up in contact; **stops when the hose is steady**; runs backward on retraction |
| a3 | Key on 407 | model only | Spins only if DCS drives engine fans on our TurboJet type; earlier drone result says no. Worth logging, not worth betting on |
| b | New argument (949) written by the hose-physics DLL | hook + driver change in `(hose project)/` (other session's; writes 900-948 today) | True continuous spin, single player, only on PCs with the DLL; static for everyone else. Multiplayer needs `net_animation` (Lua, unproven) |
| c | Blurred disc with gear up (vis on arg 0 = 0), still blades with gear down | model only: two meshes + transparent material | Reliable in flight, no motion on the ground (also correct there). Disc transparency sorting/shadow needs an in-game look; disc shows even with the hose stowed |
| d | Leave static | nothing | Matches what the S-3 pod reportedly does (unverified) |

## 4. Test that decides it (not built; needs the owner)
Log `getDrawArgumentValue` for **448, 706, 407** at an irregular interval (about 0.13 s, to avoid aliasing) on an AI KC-135MPRS, A-6E tanker,
S-3B and V224 MQ-25, hose stowed then extended. A changing value = driven. About one 5 min flight. Also look at the S-3B and KC-135MPRS
turbines with the F2 view in the same flight. If 448 moves on KC-135MPRS but not on the MQ-25, the driver is type-specific: fall back to a2 or c.

Key layout note: with ED's exporter, frame f = argument f/100 - 1 (Props line), so arg 0..1 = frames 100..200.
