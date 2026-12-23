<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# MQ-25: wing fold, deck statics, carrier launch and trap (scoping, 2026-12-23)

Read-only research. Nothing was built, installed or run in DCS. **[F]** = read from a file, **[I]** = inference.

## 0. Sources and short names

| Short | File |
|---|---|
| DCS | `C:\Program Files\Eagle Dynamics\DCS World` on the owner's PC (read by scp/Select-String; copies deleted) |
| S3B | `DCS\CoreMods\tech\HeavyMetalCore\Database\Aircraft\S-3B.lua` |
| HORNET | `DCS\CoreMods\aircraft\FA-18C\FA-18C_hornet.lua` (also `FA-18A.lua`) |
| A6E | `DCS\CoreMods\aircraft\A-6E\Entry\A-6E.lua`; net_animation in the project copy `ground/ed/a6e.lua` |
| F14 | `DCS\CoreMods\aircraft\F14\Entry\F-14B.lua` |
| NIMITZ | `DCS\CoreMods\tech\USS_Nimitz\Database\USS_CVN_71.lua`, `scripts\GroundCrew.lua` |
| ME | `DCS\MissionEditor\modules\me_mission.lua`, `me_static.lua`, `me_db_api.lua` |
| EDMs | `(local copies of game models)/fa-18c.edm` (read up to the last render records, all nodes parsed), `DCS\Bazar\World\Shapes\e-2d_lod00.EDM`, `su-33.edm`, and their `*-collision.edm` |
| OURS | `mod/V224_Drones/entry.lua` (`drone()` l.60-153, `V224_MQ25` l.242-292), `model/remodel/out_r2/mq25.edm` |

Not readable: the E-2C and Su-33 aircraft definitions are not in any Lua I searched (CoreMods, Mods, Scripts\Database); the S-3B
model is inside `HeavyMetalCore\Shapes\Aircraft.edce` (not touched). So the Lua side rests on S-3B, Hornet/F-18A, A-6E and
F-14B, and the model side on Hornet, E-2D and Su-33.

## A. What makes an AI aircraft a carrier aircraft (Lua)

| Field | Stock values | Source |
|---|---|---|
| `LandRWCategories` | `{{Name="AircraftCarrier With Arresting Gear"}}` (S-3B, F/A-18A); `{{Name="AircraftCarrier"}}` (A-6E, F-14B) | S3B l.48-51; FA-18A l.78-84; A6E l.113-119; F14 l.433-439 |
| `TakeOffRWCategories` | `{{Name="AircraftCarrier With Catapult"}}` (all four). Ski-jump name: `"AircraftCarrier With Tramplin"` | S3B l.52-55; A6E l.121-127; F14 l.441-447 |
| What the carrier offers | `"AircraftCarrier"`, `"... With Catapult"`, `"... With Arresting Gear"` | NIMITZ CVN_71 l.504-509 |
| What the editor does with them | matches waypoint takeoff/land to ships; flags "sea plane"; `hasCatapultTakeOff` tests the catapult name | ME db_api l.88-107, 262-270; me_mission l.4237-4247 |
| `launch_bar_connected_arg_value` | S-3B 0.87, F-14B 0.87, Hornet 0.815 | S3B l.10, 117; HORNET l.273, 580; F14 l.408, 626 |
| `mechanimations.FoldableWings` | arg **8**, "Extend" (spread) -> 0, "Retract" (fold) -> 1; times S-3B 6/30 s, Hornet 5/15 s (+ arg 19), A-6E 10/20 s | S3B l.261-264; HORNET l.631-643; A6E `FoldableWings` block |
| `mechanimations.LaunchBar` | arg **85**, transitions Retract / Extend / Stage / Pull | S3B l.265-285; HORNET l.655-685; A6E l.524-531; F14 l.738- |
| Hook | **no Lua mechanimation and no position field** in any of them; arg 25 in `net_animation`; damage cell `HOOK` | HORNET l.798-823, 950; S3B l.576; `ground/ed/a6e.lua` l.540- |
| `wing_type` | `FOLDED_WING` (A-6E, S-3B, F/A-18A); F4U comment: 2 = foldable | S3B l.130; A6E l.134; `F4U-1D.lua` l.201 |
| `wing_span` / `WingSpan` | spread span only. **No folded-span field found** in any file | S3B l.42, 129 |
| Nose wheel steering `tand_gear_max` | S-3B 3.73, Hornet 3.73, A-6E 1.73, MQ-9 0.577 | S3B l.124; HORNET l.565; A6E l.166 |
| Gear | `*_gear_pos`, wheel diameters, and for both nose and main: direct, reversal, **normal_weight** strokes (S-3B nose -0.548 / -0.429, main -0.52 / -0.402; A-6E main -0.27 normal) | S3B l.170-179; A6E l.170-177 |
| Speeds | S-3B V_take_off 60, V_land 52.8 m/s; A-6E 80 / 70 | S3B l.106-107; A6E l.147-148 |
| `net_animation` (multiplayer) | A-6E sends 0-8, 25 and control surfaces; Hornet sends 25, 85 (not 8; its comment says "16 limit" but lists more) | `ground/ed/a6e.lua` l.540-; HORNET l.798-823 |

Note: `FA-18C_hornet.lua` (the flyable one) declares **no** RW categories at all, so the engine gets them for that type some
other way. Not established. Do not copy the Hornet for this part; copy S-3B (AI only, readable).

### Gap: `V224_MQ25` against that

| Field | Ours now | State |
|---|---|---|
| `LandRWCategories`, `TakeOffRWCategories` | none | **missing** |
| `launch_bar_connected_arg_value` | none | **missing** |
| `mechanimations` (FoldableWings, LaunchBar) | none, so only the default canopy entry applies (`Scripts\Aircrafts\_Common\DefaultMechTiming.lua`) | **missing** |
| `net_animation` | none | **missing** |
| `HOOK`, `LAUNCH_BAR`, `WHEEL_F/L/R` damage cells | none (7-8 cells, l.137-149) | **missing** |
| `wing_type` | 0 (l.92) | different |
| `tand_gear_max` | 0.577 (l.89) | different (tight deck turns need more) [I] |
| `main_gear_amortizer_normal_weight_stroke` | **not set at all** (l.87-89 set the nose one only) | **missing** |
| Other strokes | nose reversal -0.15 / normal -0.06, main reversal -0.12 | different (MQ-9-like, small) |
| `nose_gear` / `main_gear` | wheel axles {4.65,-1.25,0} / {-0.94,-1.16,1.48} (l.249) | wrong: DCS puts these points ON the ground (bench, project notes); contact points are y = -1.46 |
| V_take_off / V_land | both 70 (`v_to`, l.79, 245) | V_land looks high for a deck approach [I] |
| `wing_span` 22.9, `length` 15.5 | present | same kind of field as stock |
| Tanker fields, attributes `Aux`, `Tankers`, `UAVs` | present | no carrier-specific attribute seen on S-3B-type logic [I] |

## B. Draw arguments on a carrier aircraft

Argument numbers, from the model keys [F]:

| Arg | Function | Sense | Hornet | E-2D | Su-33 | Ours (R2) |
|---|---|---|---|---|---|---|
| **8** | wing fold | **0 = spread, 1 = folded** (measured half-span: Hornet 5.79 -> 4.17 m, E-2D 12.12 -> 5.24, Su-33 7.43 -> 3.70) | 14 nodes, rot 90-107 deg | 6, rot 123-134 | 8, rot 90-130 | none |
| **25** | arresting hook | 0 = stowed, 1 = down (`hook_point` Hornet (-8.01,-0.30) -> (-7.24,-2.24); Su-33 (-7.45,-0.24) -> (-6.33,-2.17); EDM x fwd, y up) | 3 nodes, 70 deg | 1 node, 60 deg | 1 node, 59 deg | none |
| **85** | launch bar | 0 = stowed, 1 = fully down, ~0.8-0.88 = in the shuttle | 7 nodes; `launch_bar_point` drops | 1 node, 76 deg | none (ski jump) | none |
| 0 / 3 / 5 | nose / right / left gear | 1 = down | yes | yes | yes | yes |
| 1 / 4 / 6 | nose / right / left strut compression | 0..1 | yes | yes (4, 6 slide 1.43 units) | yes | **none** |
| 2 | nose wheel steering | -1..1 | yes | yes | yes | **none** |
| 101 / 102 / 103 | wheel rotation [I] | | yes | yes | 103 only | **none** |
| 9-18, 21 | flaps, ailerons, slats, elevators, rudders, airbrake | | yes | partly | yes | none |
| 19 | Hornet: second stage of the fold (moves 22 mm) | | yes | - | used as a control surface | none |
| 115 / 116 / 117 | gear doors | | yes | - | yes | none (our doors are on 0/3/5) |

| Argument | Declared in Lua | Driven by the engine without a declaration |
|---|---|---|
| 8 | yes, `FoldableWings` | the editor writes it too (ME me_mission l.6098-6141), with 8 as the fallback |
| 85 | yes, `LaunchBar` | |
| 25 | no | yes [I: no Lua drives it, yet stock hooks move] |
| 0-6, 9-18, 2, 101-103 | no (gear only through optional strut entries, HORNET has none; MQ-9 has none) | yes [I] |

**Connectors** (`hook_point`, `hook_joint`, `launch_bar_point`, `holdback_bar_point`):

| Model | Present | Positions, gear down (EDM x, y; all on centerline) |
|---|---|---|
| Hornet | all four | joint (-6.23,-0.72); hook tip stowed (-8.01,-0.30), down (-7.24,-2.24); holdback (2.75,-1.59); bar point up (3.78,-0.99), at 0.815 (3.67,-1.73) |
| E-2D | bar + holdback only | bar up (7.65,-1.97), at 0.815 (7.66,-2.38); holdback (6.95,-2.14) |
| Su-33 | hook two only | joint (-5.18,-0.21); tip (-7.45,-0.24) |

The E-2D has no hook connectors but has a `HOOK` collision shell, so which of the two the trap actually uses is not established.

**Collision shells follow the arguments** [F]: Hornet collision shells are keyed on 8 (`Wing_L_Axis`), 25, 85, 0/3/5 and 1/4/6;
E-2D on 8 and 25. Shell names there include `HOOK`, `LAUNCH_BAR`, `WHEEL_F/L/R`.

**Deck crew** reads arg 8: they treat <= 0.2 as unfolded, >= 0.8 as folded, and `raise_launch_bar_needed = true` by default
(NIMITZ GroundCrew.lua l.79-93). Our type would get the `default` entry.

## C. Statics

| Question | Finding | Basis |
|---|---|---|
| Is our aircraft available as a static? | Yes, automatically: the static panel lists every `Plane` of the country (`addCategory(..., 'Plane')`); no extra declaration | [F] ME me_static l.365-376 |
| Which shape | the type's own shape (`shape_name = udb.ShapeName`, me_static l.804, 1792); no separate "static shape" field found | [F] |
| Wings folded in the editor | the editor sets arg 8 = 1 when the unit's first route point is **linked to a ship**, else 0; it takes the argument from `FoldableWings` if declared | [F] me_mission l.6098-6141 |
| Wings folded in the running mission | community reports: linked statics of F/A-18, S-3, E-2 show folded; some mods/skins and the F-14 did not. No Lua does it, so it is engine code | unverified, see web note below |
| Folded static on **land** | no mission field, livery or `ShapeName` trick found. `PLAY ARGUMENT` does nothing on statics (`(hose project)/the project log`, "ED's PLAY ARGUMENT") | [F]/[I]: needs its own object |
| Linking a static to a ship | the link panel shows for every category except grass airfields | [F] me_static l.1475-1482 |

So: give the type arg 8 + `FoldableWings` and a deck static very probably folds by itself. For land (and as a sure fallback)
declare a **static-only object** with its own folded EDM, the way mods do it:

```lua
-- pattern: CoreMods\tech\SouthAtlanticAssets\Entries\Static\farphides.lua l.1-27
--          (also CoreMods\WWII Units\Weapons\Weapons.lua l.5205-5254)
local f = { Name = "V224_MQ25_folded", DisplayName = _("[V224] MQ-25 wings folded (static)"),
            ShapeName = "mq25_folded", Life = 20, Rate = 3 }
f.shape_table_data = {{ file = f.ShapeName, life = f.Life, username = f.Name, desrt = "self",
                        classname = "lLandVehicle", positioning = "BYNORMAL" }}
f.mapclasskey = "P0091000076"; f.attribute = {wsType_Static, wsType_Standing}; f.category = 'Fortification'
add_surface_unit(f); GT = nil
```

It appears under Static > Structures, not Planes. It needs a unique `.edm` name (the project found DCS keys aircraft data on
the shape file, `entry.lua` l.172-175). `Countries` handling for a mod static was not checked (the stock example sets none).

## D. What a cat shot and a trap need from us

| Item | Model | Lua |
|---|---|---|
| Cat shot | launch bar on arg 85; `launch_bar_point`, `holdback_bar_point`; nose strut on arg 1; `LAUNCH_BAR` + `WHEEL_F` shells (bar shell on arg 85) | TakeOff category, `launch_bar_connected_arg_value`, `LaunchBar`, damage cells |
| Trap | hook on arg 25; `hook_joint`, `hook_point`; `HOOK` shell on arg 25; main struts on 4/6 | Land category, `HOOK` cell; strokes for a hard touchdown |
| Deck parking | wing fold on arg 8, wing shells on the fold pivot | `wing_type`, `FoldableWings` |

"Required" here means "every stock carrier example has it". No file says what happens if one is missing. Known from project
history: a damage cell without a shell of the same name gives "Corrupt damage model" (`entry.lua` l.137).

### Ground freeze (MP client freezes ~1 s after an MQ-25 starts to roll): hypotheses only

| # | Candidate seen in this comparison | For / against | How to test |
|---|---|---|---|
| H1 | `main_gear_amortizer_normal_weight_stroke` is missing (nil) while the main reversal stroke is -0.12 | S-3B, Hornet and A-6E all set it. Bench variants G5 and G7 set it (`ground/make_mod.py` `strokes()`), G0 (= ours) and G10 do not | run the waiting `224_MQ25S_seq` bisect; add one variant with only this field |
| H2 | gear points on the axles, 0.30 m above the real contact points | already recorded as G10; real bug either way | G10 |
| H3 | no strut / steering / wheel args (1, 2, 4, 6, 101-103) and no `WHEEL_*` shells | a client animates these, the no-render server does not, which matches the pattern. Missing args are normally harmless | R2 + added args, or G2/G3 style swaps |
| H4 | nothing under A or B about carriers | categories and fold cannot matter on a runway | - |

I did not find a recorded result of the bisect (project notes says waiting for the owner; `ground/results/` has server and ED-type runs
only). Carrier work is all ground contact, so this is **stage 0**.

## E. Staged plan

Common to every stage: model changes go through the remodel chain and one PC export (EDM + DDS from the same build); add the
new args to the contract amendment and rerun `check_contract.py` and `check_chain3x.py`. None of 8, 25, 85, 1, 2, 4, 6,
101-103 collides with hose args 42/43/44/72/900-952 [F: contract list].

### Stage 0: the freeze (precondition for stages 2 and 3; not for stage 1)

Lua: gear points to contact ({4.65,-1.46,0}, {-0.94,-1.46,1.48}); add `main_gear_amortizer_normal_weight_stroke`. Real fix is
whatever the bisect says. Test: `224_MQ25S_seq` with an MP client, R2 model installed. Pass = three rolls and a takeoff.

### Stage 1: wing fold + folded statics

| Part | Work |
|---|---|
| Model | split each wing at the fold line y = 4.2-4.5 (`layout.py` `FOLD`, `ref/REFERENCE.md`); pivot on **arg 8**, 0 spread / 1 folded; tip skin, outer flap/aileron, nav lenses, wingtip slimes, `BANO_1/2` and tip fake lights go under the pivot; open white truss on the stub; `WING_L/R` shells split, outer part on the pivot (same names) |
| Real numbers | folded span 9.54 m, folded height 15.7 ft = 4.79 m, panels go up and inboard and cross over the spine (`ref/REFERENCE.md`, owner05). [I] that works out to roughly 155 deg of rotation on a skewed hinge; fit it to the photos, and offset left/right so the tips pass each other |
| Store | at y 3.5, inboard of the fold: hose rig unaffected [I] |
| Lua | `wing_type = FOLDED_WING`; `mechanimations = { FoldableWings = { {Transition={"Retract","Extend"}, Sequence={{C={{"Arg",8,"to",0.0,"in",8.0}}}}, Flags={"Reversible"}}, {Transition={"Extend","Retract"}, Sequence={{C={{"Arg",8,"to",1.0,"in",20.0}}}}, Flags={"Reversible","StepsBackwards"}} } }` (times are placeholders between S-3B and A-6E; no MQ-25 figure); `net_animation = {0,3,5,8}` |
| Folded static for land | second export: same airframe posed at 8 = 1, gear down, no hose chain, as `mq25_folded.edm` + the static declaration in C |
| Test mission | CVN-71 with one MQ-25 static linked to the deck, one unlinked on land, one `mq25_folded` on each, one air-start tanker + one client receiver. Look: fold in editor and in game, on server and on a client; deck static folded; tanker still flies spread, hose and lights work |
| Could break | contract C "connectors never move" (needs an amendment); UV repack changes all liveries; wing damage behavior; the tanker spawning folded (it should not: air start) |

### Stage 2: deck start, taxi, catapult

| Part | Work |
|---|---|
| Model | launch bar on **arg 85** (0 stowed, 1 down, connected 0.815); connectors `launch_bar_point` (on the bar) and `holdback_bar_point`; strut compression **1/4/6**, steering **2**, wheel spin **101-103**; shells `LAUNCH_BAR`, `WHEEL_F/L/R` |
| Connector start values [I] | Hornet offsets from its nose contact point, applied to ours (4.65,-1.46): bar connected about (5.33,-0.97,0), holdback about (4.41,-0.83,0). Verify on the deck by eye |
| Lua | `TakeOffRWCategories = {{Name = "AircraftCarrier With Catapult"}}` (add the Land one in stage 3, or both now so AI can recover); `launch_bar_connected_arg_value = 0.815`; `LaunchBar` block copied from S3B/HORNET; `tand_gear_max = 3.73`; strokes: start at about the real 0.5 m strut travel (`REFERENCE.md`: flight oleo extends ~0.5 m), e.g. reversal -0.35, normal weight -0.25, then tune; `net_animation = {0,1,2,3,4,5,6,8,85}` |
| Real numbers | weights, end speed, takeoff speed: no public figure in `ref/`; current 14 t / 20 t and 70 m/s are our estimates |
| Test mission | CVN-71 into wind, 30 kt wind over deck; one AI MQ-25 cold start on deck, task Refueling, orbit waypoint; second one hot start on catapult; one client watching in F2. Pass = unfold, taxi, bar down, shot, climb, no freeze on the client, tanker works afterwards |
| Could break | land runway behavior (retest a runway start); the freeze; editor parking on deck uses the spread span (no folded field); deck crew waiting on a state we do not report |

### Stage 3: trap

| Part | Work |
|---|---|
| Model | hook on **arg 25** (0 stowed, 1 down ~60-70 deg); `hook_joint`, `hook_point`; `HOOK` shell on the hook. The current contract has no hook although the real aircraft carries the stencil (`ref/REFERENCE.md` l.120 says the owner removed it from the mod: ask before adding it back) |
| Start values [I] | joint about (-5.3,-0.55,0), tip stowed about (-7.0,-0.55), tip down about (-6.7,-1.45); Hornet's arm is about 1.8 m |
| Lua | `LandRWCategories = {{Name = "AircraftCarrier With Arresting Gear"}}`; `HOOK` damage cell; add 25 to `net_animation`; `V_land` lowered from 70 (S-3B uses 52.8; try about 62, no MQ-25 figure); confirm `M_nominal` at recovery is sensible |
| Test mission | CVN-71, AI MQ-25 airborne 10 NM astern with a land-on-carrier waypoint, daytime, Case I; then a wave-off/bolter case with a fouled deck. Pass = hook down, wire caught, rollout stops, fold, taxi clear |
| Could break | AI approach flight model (our SFM is an estimate and has never flown an approach; expect tuning of `cy0`, drag, `V_land`); hose must be retracted on recovery (arg 42, engine-driven) |

## Not established

1. Whether the engine folds a linked static in the running mission for a **mod** type (test in stage 1).
2. Where the flyable Hornet gets its carrier categories; the E-2C and Su-33 definitions.
3. Whether the trap uses the connectors, the `HOOK` shell, or both; what the game does when a connector or cell is missing.
4. Whether `FOLDED_WING` is defined in our plugin's Lua environment (A-6E and S-3B use it; else write 2).
5. Whether AI needs `net_animation` for 8 on clients (A-6E lists it, Hornet does not).
6. Real MQ-25 approach and launch speeds, weights at recovery, gear stroke, fold timing.
7. The freeze cause.

**Web:** one search ("DCS static aircraft carrier wings folded"); links returned, forum pages themselves answered HTTP 403, so
only the search summary was used: forum.dcs.world topics 333510, 180269, 380963, 254165.

## Addendum 2026-12-23: what the Military Aircraft Mod's C-2A Greyhound adds (owner: "what can we learn from the gryhound for taking off and landing on the carrier?")

Source: `flight/community_mods_from_pc/Military Aircraft Mod/C2A_Greyhound.lua` and `flight/community_mods_from_pc/c2a_model/c2a_greyhound.edm`
(copied read-only from the owner's PC; community mod, method and scale only). A Lua-only AI aircraft, like ours.

- PROVEN on the test server (run 7, hose job): it takes off from and LANDS on a runway under AI. NOT yet seen: a cat shot or a trap.
- Lua: `LandRWCategories` and `TakeOffRWCategories` = "AircraftCarrier", "AircraftCarrier With Catapult", "AircraftCarrier With Tramplin"
  (NOT "With Arresting Gear", which the stock S-3B lists); `wing_type = FOLDED_WING` + `FoldableWings` on arg 8 (and its own 555);
  `launch_bar_connected_arg_value = 0.745` + the full `LaunchBar` mechanimation on arg 85 (same shape as the stock one);
  all six gear strokes (nose reversal -0.18 / normal -0.10, main reversal -0.24 / normal -0.12; we leave the main normal-weight one out);
  `tand_gear_max = 3.73` (75 deg nose wheel; ours 0.577 = 30 deg). No hook field anywhere in the Lua (same as stock).
- Model connectors: `hook_point` (child of one rotating node), `launch_bar_point` (child of the launch bar node, which rides on the nose
  strut compression node and the steering node), `holdback_bar_point` (on the nose strut). Ours has none of the three.
- Flight numbers that land: see `flight/FLIGHT-MODEL.md`.
- Open: whether it actually launches and traps (its SFM block is labeled E2C, and it lacks the arresting-gear category). A server control
  run from a carrier deck with the C-2A and a stock S-3B would settle which fields matter before we build a hook and a launch bar.
