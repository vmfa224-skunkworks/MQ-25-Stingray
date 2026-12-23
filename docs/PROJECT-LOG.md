<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# MQ-25 project log

Working notes of the build rounds, newest first, as written at the time (scrubbed copy: machine names, addresses, test servers and
people are removed or replaced by neutral words). "The owner" is the person who runs the project. File paths under `release/out`,
`out_r*` and `model/out` are build outputs that are not in this repository.

## MQ-25 airframe REMODEL R4-R8 (2026-12-23): **v0.33 (R8 model) PUBLISHED 17:19 in Coremods and on the PUBLIC GitHub repository**

Owner 12-23 10:45: "I want you to enhance the mq25 with what is required and yes do both.  Infact spawn off your own session
to manage server tests once hose is done with the server". Reading (orchestrator's): build what a cat shot and a trap need.

- RUN 8 (hose job, test server, no client, 2026-12-23 10:05-10:50; restart 09:50 on the owner's word to the hose job):
  **the MQ-25 with all revised flight numbers LANDED** (type V224_MQ25LA): lift-off 115-128 kt after 596 m, slowed to
  146 kt before descending, final 125 kt on a 3.0 deg path (pitch -3.1, aoa -0.1, 12,751 kg), touchdown 109 kt, roll
  1,259 m, taxi in, shutdown. After touchdown the nose rose to 9.9 deg for about 7 s (nose strut arg 0): open. The MQ-25
  with only `CAS_min = 45` (V224_MQ25LB) lifted off at 212 kt after 2,348 m, never slowed (235-238 kt), dumped fuel at
  5.2 kg/s, made three low passes at 12-13 m and did NOT land in 45 min. So CAS_min alone was not the blocker.
  Log `(hose project)/mp-probe/runs/run8/run8-serverA-mq25-landtest.log` (+ `analyze_run8.out`). Server stayed up.

- RUN 8 ANALYZED (flight worker, `flight/FLIGHT-MODEL.md` section 3B, `flight/analyze_run8.*`): NO flight-number change
  for R4. Final 125 kt and touchdown 109 kt came out 4-6% under the predicted bands; touchdown = 0.875 x final on all three
  landing aircraft; final 1.45-1.60 x full-flap stall. Nose-up after touchdown: not deliberate braking; the wing still
  carries the weight at 56 m/s and the nose strut never loaded (suspect: gear points on the axles and the unset main
  stroke, which R4 changes). Roll 951 m to 22 m/s is normal (C-2A 1,020 m). LB's fuel dump (5.2 kg/s) = the AI shedding
  weight; run 5's slow leg was the same dump, so run 5 masses after t=1140 were about 2.2 t too high. Nose-down final
  follows from how the AI picks final speed; a variant LC (cy_flap 0.50, AOA_take_off 12 deg) might fly nose up: test
  only if the hook skips. R4 needs its own runway landing before deck work. Run list sent to `mq25-server-tests`.

- RUN 9, CARRIER CONTROL (`mq25-server-tests`, 2026-12-23 11:05-11:36, CVN_71, 25 kt over the deck, no client;
  `servertest/runs/run9/RUN9-SUMMARY.md`): the community **C-2A took a cat shot and TRAPPED** (wire 1) although it lacks the
  arresting-gear category; the stock S-3B launched, flew the groove, and was destroyed on final by hitting the C-2A, which
  had parked itself at the starboard quarter next to the landing area (one aircraft per recovery from now on). Catapult:
  4.0 s, 103-105 m, 10.6 m/s2 for both masses = 48.4 m/s over the deck, 118 kt indicated: looks like a fixed stroke.
  Launch bar arg 85: 0 -> 1.0, then about 0.73 connected (C-2A Lua 0.745) / 0.695 (S-3B Lua 0.87). Hook arg 25 comes
  down by itself entering the pattern, back up 0.6 s after the arrest. ON THE SHIP THE AI FLIES NOSE UP AND SLOW: C-2A
  105-107 kt, AoA 4.3-4.9 (runway final was 143 kt nose down); S-3B 86-88 kt, AoA 8.5-9.9: about 1.15-1.20 x full-flap
  stall. It flares (C-2A pitch 1.3 -> 5.8 in the last 1.2 s), touchdown pitch 5.9, sink 1.44 m/s, arrest 43 -> 7 m/s in
  1.4 s. Flight worker is adding a carrier section (launch weight against the fixed end speed, groove speeds, hook height).
- R4 PARTS BUILT AND ASSEMBLED on the Linux box 11:25 (gear, hook, Lua, shells; 74,162 triangles, 71 arguments, 13 connectors, 15
  shells; all blend-side checks pass; detail in `model/remodel/NOTES-assembly.md` R4, `NOTES-gear.md`, `NOTES-hook.md`,
  `NOTES-lua.md`). PC export R4 started 11:27 (worker; folder `mq25\mq25_r4`).

- **R4 EXPORT** (PC 11:28:21-11:32:16, first try, DCS not running; `mq25\mq25_r4\`): `model/remodel/out_r4/mq25.edm`
  md5 2028e2d4a1d4af4e0f894282ec3a7b50 (82,347 triangles, 31 render nodes, 208 nodes, 71 arguments, 13 connectors, 15
  shells), `out_r4/tan/mq25.edm` 610fe6de..., `out_r4/mq25_folded.edm` 5d90f44e.... `out_r4/post.txt`: every check passed
  (contract 0 failed incl. the real-EDM lines; C54-C60 struts / hook / bar / steering +/-75 deg / wheels / shell clearance;
  hose chain equal to R3; fold lights; static S1-S7). Exporter thinned 10 of 45 moving nodes (one key each), all restored
  by `edm_restore_keys.py` from `anim_keys.json`. Chain: `pc_push_r4.sh` -> `pc_build_mq25_r4.ps1` -> `post_r4.sh` ->
  `build_mq25_r_ozp.py R4`. Packages (NOT published, NOT installed): `release/out/V224_MQ-25_Stingray_REMODEL_TEST_R4.ozp`
  sha256 12d234e7dac5b667adfe87f0c8fe06317d545c216024b005a9ea9e075eb2665c, `..._R4_tangents.ozp` 8ab3ca49c85c819d....
  Packaged entry = `entry_r4.py` output (MQ-25 only; `mod/V224_Drones/entry.lua` untouched; no `net_animation`).
  Server test types: `out_r4/servertest/V224_MQ25C` (R4) and `V224_MQ25LC` (cy_flap 0.50, take-off angle 12 deg), handed
  to `mq25-server-tests` 11:46; they need a server restart = the owner's word in that session's chat.
  Known limits: stowed hook visible (no bay cut); stowed-hook strike 12.9 / 10.3 / 8.8 deg (mains extended / parked /
  compressed); launch bar through the open nose door above 60 deg steering when stowed; hook down while parked is
  0.70 m below the deck. NOT verifiable without the game: cat shot, trap, FOLDED_WING, strut / steering / wheel
  arguments driven by DCS, the new damage cells, plain against tangents shading.

- **R4 take-off flaps 0.5 -> 1.0** (11:45; flight worker's carrier section `flight/FLIGHT-MODEL.md` 3C from run 9: fixed
  catapult end speed 48.4 m/s over the deck; half flaps = about 2 m sink at 12.5 t and 11 m at 15.8 t at 25 kt, full flaps
  under 1 m at 15.8 t). `FLIGHT['flaps_maneuver'] = 1.0` in `entry_r4.py`, proofs ALL OK, BOTH R4 PACKAGES REBUILT (model
  unchanged): R4 sha256 2a63cc1a1e3e924850ecb84cad2b7ab0335513eb84605046034388640f7f8eaa, R4_tangents f6bde260d6f47f7a...
  (the 12d234e7... / 8ab3ca49... pair above is superseded). Test types rebuilt: `V224_MQ25C` (1.0), new `V224_MQ25CH`
  (0.5, for a side-by-side), `V224_MQ25LC` (low priority). Predicted trap at 12.5 t: groove 99-103 kt nose up, hook
  0.95-1.26 m below the main wheels; highest sensible trap weight 14.0 t; full-flap stall corrected to 89 kt at 12.5 t
  (flap lift fades below V_land). Runway take-off at 1.0 is NOT yet flown: the R4 runway run proves it.

- **R5 STARTED 11:50** (owner, on "The stowed hook is visible under the tail, because no bay is cut into the body": "Fix it"):
  hook worker cuts a centerline belly bay with two doors (all on arg 25: doors 0-0.15, arm 0.10-1.00), hook stows inside
  the mold line; `layout.BUDGET['hook']` 2,800. Then assembly, export to `out_r5`, packages R5. R4 stays as built; the
  server-tests session flies R4 for everything but the final hook shape.

- R5 ASSEMBLED on the Linux box about 12:15 (hook in a centerline belly bay X -5.045..-7.270 behind FOUR flush doors, all on arg 25:
  right doors 0-0.12, left 0.03-0.15, arm 0.10-1.00, 76 deg; `hook_joint` (-5.150, 0, -0.416), `hook_point` down
  (-6.127, 0, -2.207); 75,454 triangles; blend-side checks pass; `NOTES-assembly.md` R5, `EXPORT-NOTES.md` section 10).
  Strike with hook stowed is now a belly blade at X -4.21: 13.6 / 11.0 / 8.9 deg (mains extended / parked / compressed).
  Open doors' lowest point at +6 deg, mains compressed: 0.167 m. PC export R5 started 12:16 (`pc_push_r5.sh`,
  `pc_build_mq25_r5.ps1`, `post_r5.sh`; out `out_r5/`; test types will be V224_MQ25D / DH).

- RUN 10 (`mq25-server-tests`, test server A, 12:05-12:29, cut by the owner's hose flight; `servertest/runs/run10/`), type LA:
  **250 KIAS leg 250.4 kt for 564 s and 300 KIAS leg 300.1 kt for 437 s at 6,000 m: PASS** (tanker speeds unchanged by
  the new numbers). Light landing (10.5 t): final 112 kt, touchdown 97 kt, highest pitch on the ground 5.7 deg, nose
  strut loads 8.5 s after touchdown; no fuel dump. Light take-off 106 kt after 423 m; heavy (15.8 t) 126 kt after 972 m;
  heavy landing not reached. R4 runs move to the test server B on the owner's word to that session ("sorry use
  the other server?"); test server A stays with the hose job. R4 watch copies on the owner's PC since 12:21.

- **R5 EXPORT** (PC 12:16:13-12:22:53, first try, DCS not running): `model/remodel/out_r5/mq25.edm` md5
  1822d3b5ca8b65dc3ea50f332fe2bcf9 (83,639 triangles, 31 render nodes, 212 nodes, 71 arguments, 13 connectors, 15
  shells), `out_r5/tan/mq25.edm` e626798b..., `out_r5/mq25_folded.edm` 63ccb791.... `out_r5/post.txt`: every check passed
  (contract 0 failed; hook bay 0 of 281,196 rays in with doors closed; arg 25 sweep 0 contacts; 13 of 49 moving nodes
  thinned by the exporter and restored). Chain: `pc_push_r5.sh` -> `pc_build_mq25_r5.ps1` -> `post_r5.sh` ->
  `build_mq25_r_ozp.py R5`. Packages (NOT published): `release/out/V224_MQ-25_Stingray_REMODEL_TEST_R5.ozp` sha256
  900e84d9457ac9b831c1b5db3d7b5723d7c47beca433956a0232decf249c7d97, `..._R5_tangents.ozp` bdc1112f..., client watch
  package `..._R5_watch.ozp` 521a7c75... (types V224_MQ25D / DH; NOT on the owner's PC). Server test types
  `out_r5/servertest/V224_MQ25D`, `V224_MQ25DH` (Lua equal to C / CH except name and shape).
  KNOWN, fix at the next export: left aft hook door has a 2 mm self-crossing strip at its front outboard corner (X -5.95,
  Y 0.166; `check_doors.txt` line `hkL`), not visible in renders; 25 vertices without usable UVs for tangents; no
  "DANGER ARRESTING HOOK" stencil; a belly blade at X -4.21 is the first ground contact (8.9 deg, mains compressed).

- **R6 LIST (not started; next export):** (1) owner 12:53, watching run 11: "When the gear is deployed, the spinny thing on
  the front of the fueling pod stops spinning." Cause: arg 41 runs only airborne gear up; the model shows the still blades
  whenever gear arg 0 is down. Fix candidates: a cycling argument that keeps running gear-down (server-tests is logging
  41, 79, 280, 306, 307, 338-341, 76, 77, 101-110), else show a spinning disc when gear is down AND main struts 4/6 are
  unloaded, still blades only with weight on wheels. Standing ask of his: "Can we make sure the spinny thing spins".
  (2) hook door corner sliver (`hkL`). (3) "DANGER ARRESTING HOOK" stencil. (4) belly blade at X -4.21 as first ground
  contact (8.9 deg compressed): shorten or move if run 11 shows pitch near it with loaded struts.

- **CLIENT HANG, run 11 (test server B, 2026-12-23 12:55:40-12:56:08):** the owner's client (observer seat) HUNG while
  `V224_MQ25C` was on final, AIRBORNE, gear and flaps down, between 117 m and about 19 m above ground, about 50 s before
  touchdown. dcs.log silent (last line 12:55:39.748), Windows AppHangB1; server unaffected. No logged argument changed in
  the window. His words: "game crashed just before touchdown.  grab my logs". Client log copy:
  `servertest/runs/run11/client/pc-dcs-20261223-1255.log`. So the old "ground freeze" (client froze 1 s after an MQ-25
  started to roll) is NOT about rolling and R4's gear changes did not cure it. Investigation worker started 12:59
  (`flight/CLIENT-HANG.md`): compares our type with aircraft clients watch safely; first suspects are client-side effect
  fields our template leaves zero (`engines_nozzles` diameter 0 and exhaust lengths 0, etc.) and the model's
  transparent / visibility-switched turbine parts. Owner should not join an MQ-25 run until there is a candidate fix.

- HANG, sharper (13:1x): owner's video `(video) 2026-12-23 12-55-32.mp4`: picture stops at mission t=1234 (12:56:00),
  aircraft 65.5 m above ground, 1.43 km from the field, F2 close on it; no effect visible in the last frames.
  Investigation `flight/CLIENT-HANG.md`: cause NOT proven; single player hangs too (12-19, 8-9 s after start, MQ-25 on the
  runway 50 km away); top hypotheses: zero-size engine / exhaust block 35%, something in our EDM 17%, lights / tanker-hose
  simulation / not our aircraft at all 12% each. **Windows hang reports on his PC (read 13:1x): 12-23 12:56, 12-19 17:06
  and 12-16 21:33 share ONE primary hang signature e30d638273df783c43a462baf4503dcc (two DCS builds); every other DCS
  hang this year differs. One fault since the first MQ-25.** Test kit being built (`flight/hangfix/`): type V224_MQ25F
  (R5 model, all plausible Lua fixes at once) + two single-player missions (A = stock S-3B control, B = MQ-25F) + README.
  Needs the owner's word for his PC; ProcDump suggested for a dump of the stuck thread.

- HANG TEST KIT ON THE OWNER'S PC since 13:13 (his word: "okay make missions and i will run them"; DCS closed; verified
  by md5 on the PC): `Mods\aircraft\V224_MQ25F` + `Missions\224_HangTest_A_control.miz`
  (stock S-3B only) and `224_HangTest_B_mq25f.miz`. Instructions `flight/hangfix/README.md`. He flies A then B in single
  player and reports. A freezes = not our aircraft alone; A fine, B freezes = fixes not enough (next: EDM, tanker part);
  both fine = good sign, then one multiplayer watch. Caveat: Windows kept no hang report for the 12-19 15:48
  single-player hang, so "single player shows the same fault" is an inference.

- **RUN 11 RESULT (R4 runway, test server B, 12:35-13:13; `servertest/runs/run11/analyze_run11.out`): all three took off,
  landed, taxied in, folded, shut down; no fuel dump, no error.** C 13.0 t (take-off flaps 1.0): lift-off 101 kt after
  477 m, final 123 kt, touchdown 107 kt. C 15.8 t: lift-off 109 kt after 718 m, final 136 kt at 15.5 t, touchdown 118 kt,
  22 m/s after 690 m. CH (flaps 0.5): lift-off 115 kt after 633 m, final 131 kt and 1.3 deg more nose down, touchdown at
  pitch 1.2 (take-off flap setting also changes the AI's landing). Parked: pitch 0.00, struts 0.667 x3, fold arg 8 = 1 on
  the ramp; unfolds 22 s before the take-off roll (9 s), folds again from 55 s after touchdown (21 s). Roll-out: AI holds
  the nose up for about 7.5 s (pitch to 7.5-8.5 deg, mains about 0.61-0.70, nose strut 0), then brakes hard and the nose
  strut loads within 2 s: an AI habit, not a gear fault. Highest ground pitch 8.5 deg with mains at 0.61, against a
  strike angle of about 11 deg there. Full take-off flaps cut the roll by about a fifth against run 8/10.
  Run 12 (R5 deck: D traps, DH launch only) flying since 13:13.

- **HANG FIX FOUND (single player, owner's PC, 13:17-13:32; video `(video) 2026-12-23 13-17-53.mp4`, his landing clip
  cut to `(status page)/video/`):** mission A (stock S-3B) no freeze; mission B with `V224_MQ25F` (R5 + real
  `engines_nozzles` sizes, 11 `fires_pos`, crew, `wing_tip_pos`, shape-table `fire`, `HumanRadio`, lights removed) took off,
  landed, taxied off and FOLDED with no freeze: first MQ-25 ever to survive near the ground on his client. First in-game
  screenshot `(status page)/img/ingame_20261223_fold_taxi.webp`. Not yet proven: lights on (`V224_MQ25G`, mission
  C on the Linux box, not on his PC), multiplayer, R5-vs-R4. He also saw D / DH on test server B as Su-27 stand-ins (types his PC
  lacks) making passes with no freeze. All six fields live in the SHARED `drone()` template: diffs NOT applied:
  `flight/hangfix/entry_r4_hangfix.diff` (MQ-25 defaults) and `entry_template_hangfix.diff` (all types; the jets
  Shahed-238, S-70, GJ-11, Kaman-22 share the zero-nozzle TurboJet combination). Apply one, not both; owner decides.
- **RUN 12 (R5 deck, test server B, from 13:13; partial):** D and DH LAUNCH cleanly (unfold 9 s, bar 0 -> 1.0 -> 0.80 ->
  0.73, stroke 4.0 s, 117-118 kt, no sink at flaps 1.0). RECOVERY FAILED on pass 1: arrived 24 deg off course, crossed at
  299 kt, turned downwind 3.9 km ahead, abeam 4.36 km (controls 1.27), gave up. Flight worker (`FLIGHT-MODEL.md` 3D):
  `bank_angle_max` 30 against the controls' 45 (65%). Next types, ALL with the hang fix, in `flight/hangfix/`:
  `V224_MQ25G` (lights on), `V224_MQ25H` (G + bank 45), `V224_MQ25J` (H + speed brake, cx_brk 0.05); server folders in
  `flight/hangfix/servertype/`, client zips beside them; handed to `mq25-server-tests` about 13:40 (local clock). On the owner's PC since
  13:38: launch-only mission `224_DeckWatch_L_mq25f.miz` (F from a CVN-71 50 km off Andersen, then a runway landing).
  Full-cycle deck missions (`224_DeckWatch_{F,G,H,J}_*.miz`) are built and held until a trap works on the server.

- **THE MQ-25 TRAPPED (run 12, test server B, type D = R5, 12.1 t, second pass, t=1587 = 13:39:47 CST): wire 3**, game mark
  "LSO: GRADE:--- : _FX_ _EGTL_ WIRE# 3"; then fold (20 s), taxi aft, parked folded at the starboard quarter (same spot as
  the C-2A), shutdown. Second pass entered at 245 kt on the ship's axis: break 1.2 km ahead, bank 30.2 deg (never more),
  downwind 2,592 m abeam (controls 1,270) at 100 kt, flaps stayed down; groove 99.9 kt constant, AoA 6.6, pitch 3.6-3.8,
  sink 2.5-2.75 m/s (1.186 x full-flap stall, 0.988 x V_land); ramp: wheels +4.80 m, hook point +3.95 m; flare to pitch
  8.5-8.8; mains touched 88 m from the stern at 39.15 m/s over the deck with struts near extended; arrest 38.5 -> 4.9 m/s
  in 1.2 s. Hook arg 25: 0 -> 1 linear in 2 s (0.5/s), so bay doors open in about 0.3 s. DH (half flaps) sank 0.65 m off
  the bow; D (full flaps) 0.0 m. No damage event. `servertest/runs/run12/`. So unchanged numbers trap on a clean entry;
  the 30 deg bank limit costs the first pass. Full-cycle single-player mission `224_DeckWatch_F_mq25f.miz` released to
  the owner's PC 13:43 (ledger). Next on the server: G, H, J installed; H alone on the deck.

- OWNER WATCHED THE CATAPULT LAUNCH in single player (F from the deck; video `(video) 2026-12-23 13-41-46.mp4`, sheet
  `(status page)/video/launch/sheet_10s.jpg`; no freeze beside the ship). His words 13:5x: "launched fine.  the
  animation of the launch bar wasn't perfect.  maybe stretch goal get some articulating elevons flaps and ailerons if it
  has them.  scope that." -> R6 item (5): gear worker is diagnosing the launch bar from the video (the game holds arg 85
  at about 0.73 with the nose strut at 1.0; the bar was designed for 0.80 with the strut parked) and fixing `part_gear.py`.
  Scoping worker started for control surfaces: `model/remodel/SCOPE-CONTROL-SURFACES.md` (scope only, nothing built).

- CONTROL SURFACES SCOPED (`model/remodel/SCOPE-CONTROL-SURFACES.md`, pictures `(status page)/img/scope_cs_*.png`;
  nothing built; waits for the owner's go): real aircraft, from our photos: two trailing-edge panels per side, both
  OUTBOARD of the fold (y 5.1-10.2, split 7.6, hinge about 0.80 chord), no inboard flap, no leading-edge devices;
  SPOILERS on the upper wing (about 97% sure; seen raised on the ground only); each fin ALL-MOVING, no ruddervators.
  Our model is wrong there: an inboard flap above the store that no photo shows, aileron too far out, hinge at 0.73,
  ruddervator panels on the fins, no spoilers. Game signals on our type: flaps 9/10 0..1 (clear), elevators 15/16
  -0.22..+0.47, rudders 17/18 -0.11..+0.37, ailerons 11/12 within +/-0.10, 21 always 0 (needs has_speedbrake). V-tail
  mixing by two stacked nodes per fin. Stages: 1 wing (flaps + aileron motion) about 1.25 worker-hours, 2 tail 1.25,
  3 spoilers 1; all in one round about 2.75; wing_tail budget to 23,500; contract 71 -> up to 80 arguments.
- On the owner's PC since 13:59: trap-only mission `224_DeckWatch_T_mq25f.miz` (F, air start 8 km astern on the wake
  axis; ledger). Trap-only was his ask ("i want to know about arrestments").

- R6, LAUNCH BAR FIXED in `part_gear.py` (gear worker, 14:0x; NOT yet assembled or exported): in the owner's video the
  T-head hovers about 0.14 m above the shuttle once the nose squats (`(status page)/img/r6_bar_video_*.png`).
  Shuttle top about 0.12 m above the deck, front edge about 0.72 m ahead of the nose wheel contact (pixel measurements).
  Bar now 0.755 m long, stowed 14.5 deg up, and argument 85 follows a CURVE (fast down to about 0.6, then nearly level) so
  the head sits 0.120 m above the deck anywhere in 0.70-0.80 with the strut parked or fully compressed. The game seems
  to set the hold value from pitch (85 = 0.784 + 3.0 x pitch in radians on ours and the C-2A), not from our connector:
  a fit, not known logic. Assembly must change `build_mq25_r.py` line 100 (arg 85: `turns` with
  `CR.PG.BAR['curve']` instead of a straight sweep) and re-run the key restore (22 keys). Next server run: log arg 85
  at the hold again.

- **THE OWNER SAW A TRAP IN THE GAME (single player, his PC, 14:01-14:07; `224_DeckWatch_T_mq25f`, type F): wire 3 on the
  first pass from the air start astern, fold, taxi aft, parked; no freeze.** Video `(video) 2026-12-23 14-01-27.mp4`;
  clip "groove to parked" on the video page. His words: "hook hangs down too low like its way below the gear", "trapped
  3 wire", "it parked over the foul line but that's dcs for you? i guess" (the AI's own parking spot at the starboard
  quarter, same as the C-2A and server run 12; not ours to set).
- R6, HOOK RAISED in `part_hook.py` (hook worker, about 14:05; NOT yet assembled or exported): swing 59 deg instead of
  76, `hook_point` down (-6.6083, 0, -1.8434) (was (-6.127, 0, -2.2075)); at the measured groove pose (+3.7 deg, mains
  extended) the point is 0.508 m below the main wheels (R5: 0.840); +1.5 deg 0.292; level 0.143; at -2 deg it is 55 mm
  ABOVE the wheels (no reach nose-down: accepted, the ship approach is nose up). Door corner sliver fixed. Pictures
  `(status page)/img/r6_hook_compare_r5*.png`. Must be re-proven by a server trap. Open for assembly: C59 gives
  the `LAUNCH_BAR` shell 0.035 m over the ground at arg 85 = 1 with the strut fully compressed (limit 0.05), from the
  new launch bar: decide (shrink the shell or accept 0.03).

- **R6 STARTED 14:15 = THE RELEASE CANDIDATE.** Owner 14:1x: "okay that's fine.  when can we ship the mod? without the hose
  physics?", then "yeah do the control surfaces and do all the work." and "ready for R6". Contents: hang fix as the Lua
  default (= type G), `bank_angle_max` 45 (run 13: H trapped on its first arrival, wire 4; run 14: H and the stock S-3B
  Tanker both roll to 45.0 deg on 250 KIAS legs, same turn rate), hook raised (done in `part_hook.py`), launch bar curve
  (done in `part_gear.py`), turbine disc with gear down (store worker, running), CONTROL SURFACES: wing panels 9/10 +
  11/12 and spoilers 21 (wing worker, copy `part_wing_tail_cs.py`), all-moving fins 15-18 (tail worker, patch module
  `part_tail_cs.py` with `apply(module)`), Lua defaults + release notes (Lua worker). Then: assembly (swap-in, shells,
  contract 71 -> 80 arguments, paint: hinge lines, hook stencil), PC export R6, checks, packages, server test types,
  server checklist (runway, deck 12.5 t trap with the raised hook, 14.0 t trap, 15.8 t launch, tanker legs, arg 85 at
  the hold), then the owner's own checks (lights-on freeze test, a multiplayer watch, a refueling contact) BEFORE any
  publish. Hose physics (other session's DLL / driver / `net_animation`) NOT in this release. Publishing = his word.
  Open: drogue textures (he said they need work; ask what), template fix for the other drones (his decision).

- R6 parts state 14:31: LUA DONE (`entry_r4.py`: hang fix default, `FLIGHT['bank']` 45, speed brake off, `net_animation =
  {72, 950, 951, 952}` released by the hose job on the owner's word; `--round R4|R5` reproduces the old texts; release
  plan in `NOTES-package.md` "Release candidate": name `V224_MQ-25_Stingray_TEST_v0.30`, plain EDM, type `V224_MQ25`).
  TURBINE DONE in `part_store.py` (still blades only with weight on wheels = main strut arg 4 > 0.05, or parked cold =
  arg 8 folded; dense disc when airborne gear down; visibility nested on args 4 / 8 / 0; texture
  `mq25_turbine_blur.png` now 1024 x 512, two halves; store 9,454 triangles). Assembly must: `build_mq25_r.py` line 190
  (`startswith('mq25_store_turbine_blur')`) and 198 (`4_store_turbine`), checker: ignore / require the visibility nodes on
  4 and 8, `surf_r.py` TWIN add `mq25_store_turbine_cold`, re-run paint; launch bar: arg 85 keys as a curve (line 100)
  and C59 limit. HOOK and LAUNCH BAR done (above). RUNNING: wing surfaces + spoilers (`part_wing_tail_cs.py`), all-moving
  fins (`part_tail_cs.py`). On the owner's PC since 14:30: `V224_MQ25G` (lights-on test type); instrumented mission
  `224_HangTest_C2_mq25g.miz` being built (log heartbeat `HANGTEST` in dcs.log; he runs it in the background).

- RUN 14 (test server B 14:12-14:37; `servertest/runs/run14/`): TANKER TURNS at 250 KIAS, no receiver: H and the stock S-3B
  Tanker both peak 45.0 deg in 90 / 180 deg turns and 43.3 deg in the race-track end turn, same turn rates, height within
  6 m. H RUNWAY (13.0 t): lift-off 101 kt / 477 m (identical to C); final 134 kt, pitch -4.6 (C: 123 kt, -2.75);
  touchdown 117 kt (C 107), highest ground pitch 4.3 deg (C 8.5), 22 m/s after 614 m. Runway finals at about 12.75 t so
  far: LA 64.3, C 63.4, CH 67.5, H 69.0 m/s (cause of the spread unknown; groove on the ship did NOT move: 52.2 vs 51.4).
  CONTROL-SURFACE SIGNALS at 1 Hz: ailerons 11/12 mirror images, working range about +/-0.5 (0 on the ground and on
  final); elevators 15/16 equal, -0.75 .. +0.54; rudders 17/18 equal and reaching +/-1.0 during TAXI (they follow the
  nose wheel; the aircraft taxies folded: passed to the tail worker); 13/14 copy the flaps; 21 always 0. Run 15 (H 14.0 t
  full deck cycle + H 15.8 t launch) flying since 14:37.

- R6 PARTS ALL BUILT by 14:45: wing surfaces + spoilers (`part_wing_tail_cs.py`, `layout_cs.py`, `NOTES-control-surfaces.md`:
  two flaperon panels per side y 5.10-7.60-10.20 at 0.80 chord, flaps 30 deg on 9/10, aileron +/-20 deg on 11/12 on the
  outer panel, four spoilers 60 deg on 21, inboard flap removed; wing_tail 20,064 triangles), all-moving fins
  (`part_tail_cs.py` `apply(module)`, `NOTES-tail-cs.md`: fixed root stub + whole fin, pivot 0.33 chord, E = 22 deg on
  15/16, R = 15 deg on 17/18, fin strips ride via `PW.ride_fin`). OWNER 14:45: "the mq25 has elevons" -> the wing worker
  is adding an elevator input (15 right / 16 left, 12 deg at +/-1) to both wing panels per side; assembly holds the wing
  swap-in until that is final. R6 ASSEMBLY STARTED (assembly worker; list in its brief: bar curve keys, shell limit,
  turbine names, TWIN, fin strips, C41, stencil, chain clone to R6, release mode in the packer).

- LIGHTS-ON TEST C2 running on his PC since 14:35 (PC log `HANGTEST` lines readable from the Linux box while DCS runs): at t=698 s
  no freeze through a take-off roll (t=279), touchdown (t=540) and taxi-in folded; nav / strobe arguments 190, 191, 194,
  198 read 0.00 in daylight (formation 195 / 196 = 1.00 airborne): the test proves `lights_data` PRESENT, not lit.

- 14:53 CORRECTION by the owner: not elevons: "i mean tailerons?". The wing elevon nodes (15/16 on the wing panels, added
  14:5x) are being taken OUT again (wing = flaps 9/10 + ailerons 11/12 on the outer panel + spoilers 21); the all-moving
  fins get a ROLL input: third stacked node per fin on 11 (right) / 12 (left), 8 deg at +/-1 (`mq25_wing_tail_taileron_R/L`,
  actions `11_taileron_R`, `12_taileron_L`). Fins then: pitch 15/16 (22 deg), yaw 17/18 (15 deg), roll 11/12 (8 deg).
  Assembly holds the wing and tail swap-in until both workers report.
- LIGHTS-ON TEST C2: PASS (14:35-14:51, his PC, `flight/hangfix/results/C2_20261223_1435_hangtest_lines.txt`): 949
  heartbeats, no gap; take-off roll t=279, 47 s airborne below 120 m on final, touchdown t=540, over 6 min taxi folded.
  Formation lights 195/196 lit airborne on both; nav 190/191 and strobes 194/198 read 0 in every sample (daylight): lit
  nav lights / strobes near the ground are NOT yet cleared: one night run of C2 on R6 is on the pre-ship list.

- 14:55 ROUND SPLIT (owner: "if you look at the picture of it on the carrier you can see the hinge point.  do we have a
  version thats ready without the articulating surfaces?"): **R6 = release candidate WITHOUT control surfaces** (R5
  airframe with the stock wing_tail part + raised hook + launch-bar curve + turbine states + hook stencil + R6 Lua:
  hang fix, bank 45, `net_animation`; 71 arguments). **R7 = R6 + control surfaces** (wing flaps / ailerons / spoilers,
  taileron fins: pitch, yaw, roll), after R6 is exported. Tail worker told to read the fin pivot off the carrier-deck
  pictures. Ready TODAY without any new export, if he wants it at once: the R5 model with the R6 Lua (= server type H,
  which flew runway, deck trap wire 4 and tanker legs), with R5's known cosmetic flaws (hook hangs low, bar head hovers,
  turbine stops gear-down).

- RUN 15 (test server B 14:37-15:02, type H; `servertest/runs/run15/`): 14.0 t aircraft TRAPPED on its first break, WIRE 1,
  game grade C (fast, low in close and at the ramp): groove 108.8 kt, ramp wheels +3.73 m / hook point +3.04 m,
  touchdown 68.6 m from the stern. 15.8 t LAUNCH: 117 kt, lowest -0.23 m, climbing from +1.2 s. Three traps so far:
  12.1 t wire 3, 12.2 t wire 4, 13.7 t wire 1: heavier = faster and lower over the ramp. Run 16 (J runway + H and S-3B
  tankers each with an AI receiver) flying since 15:02.
- R7 TAIL DONE (`part_tail_cs.py`): taileron node between elevator and rudder nodes, `11_taileron_R` / `12_taileron_L`,
  8 deg; pivot 0.33 chord confirmed on the deck photo `ref/web2/nimitz_2.jpg`; fin-to-folded-wing clearance 3.6 m.
  Wing file `part_wing_tail_cs.py` final without elevons. Both wait for R7 assembly after R6.

- RUN 16 early (test server B from 15:02; `servertest/runs/run16/`): **FIRST REFUELING CONTACT ON A REMODEL AIRFRAME**: an AI
  Hornet on type H (R5 model) at 6,000 m / 250 KIAS: REFUELING t=221.6 to 384.9 (163 s); stock S-3B beside it 148 s. With
  a receiver in contact BOTH tankers hold about 13 deg of bank in the race-track turn (and for 60 s after), then 43: the
  45 deg limit does not reach a plugged receiver. 950-952 = 0.000 throughout (no hose driver), 72 0 -> 1 in contact.
  Hose arg 42 in contact: ours settles at 0.67, the S-3B's at 0.95 (passed to the hose job as an observation). Still to
  come: J (speed brake) runway numbers and argument 21. A CLIENT plug on the released type is still to be flown.

- 15:26 R6 ASSEMBLED (no control surfaces; 75,426 triangles, 71 arguments, 13 connectors, 15 shells, 49 moving nodes / 559
  keys; all blend-side checks pass; `NOTES-assembly.md` R6, `EXPORT-NOTES.md` section 11). Hook point 0.508 m below the
  mains at +3.7 deg (struts extended), bar head 0.132 / 0.120 / 0.090 m over the deck at 85 = 0.73 / 0.80 / 1.0, stencil
  at X -6.88, `part_wing_tail.py` is now a round selector (`part_wing_tail_r5.py` = R5 md5 1f2c601b...). PC EXPORT R6
  STARTED (export worker; marker `out_r6/PUSHED` after the push; waits while DCS runs). It also builds, UNPUBLISHED, the
  release file `V224_MQ-25_Stingray_TEST_v0.31.ozp` and server types `V224_MQ25K` / `V224_MQ25KJ` (KJ = speed brake).
  R7 ASSEMBLY STARTED after the marker (wing surfaces + taileron fins, 80 arguments, speed brake ON in R7's Lua).
- RUN 16 final (J = H + speed brake, runway): **argument 21 MOVES**: out for about 35 s in the pattern slow-down (206 ->
  140 kt) and on every landing from 14 m above the runway through the roll-out. J: lift-off 101 kt / 477 m, final 128 kt,
  touchdown 112 kt, 22 m/s after 554 m (H 614, C 672). Run 17 (J alone on the deck) flying since 15:25.

- **R6 EXPORT** (PC 15:26:53-15:30:41, first try, DCS not running; `mq25\mq25_r6\`; marker `out_r6/PUSHED`; the R6
  scripts are FROZEN in `model/remodel/snap_r6/`: run R6 again only from there, the live scripts are moving to R7):
  `out_r6/mq25.edm` md5 a9cc2edc3eb387c8a57efd5a7459445b (83,611 triangles, 33 render nodes, 216 nodes, 71 arguments,
  13 connectors, 15 shells), `out_r6/tan/mq25.edm` 1b7ccee6..., `out_r6/mq25_folded.edm` 41cc6f4b.... `out_r6/post.txt`:
  every check passed (turbine states C61, hook -59 deg, bar shell 0.052 m, `hkL` flaw gone, bar curve kept by the
  exporter, 13 nodes one key each restored). Packages (none published): `V224_MQ-25_Stingray_REMODEL_TEST_R6.ozp`
  c77a407f..., `_R6_tangents.ozp` b4863898..., `_R6_watch.ozp` 95b90b71... (types K / KJ), and the release file
  `V224_MQ-25_Stingray_TEST_v0.31.ozp` (type definition identical to the published v0.30: 0 values differ; being
  repacked for its display name and text; publish only on the owner's word, after a server trap with the raised hook).
  Server test types `out_r6/servertest/V224_MQ25K` and `V224_MQ25KJ` (speed brake) handed to `mq25-server-tests` 15:33.
  Known: stencil border lines look broken up close (`r6_final_fly_stencil.png`): fix in R7.

- RUN 17 (J = H + speed brake, alone on the deck, test server B from 15:25; `servertest/runs/run17/`): **TRAPPED ON ITS FIRST
  PASS WITH NO 360, WIRE 3**, 161 s sooner than H. Brake (arg 21) out at 332 kt on arrival and again in the break (211 ->
  100 kt), in for the groove. Downwind 1,858 m abeam (H 2,588; controls 1,270). Groove 99.0 kt, AoA 7.2, pitch 4.2-4.45;
  ramp wheels +5.13 m; touchdown 93.9 m from the stern at PITCH 9.3 deg with the mains at 0.36-0.41 (highest of any trap:
  watch belly blade and open hook-bay doors; blade strike is 11.0 deg parked, 13.6 extended). So the speed brake goes
  into R7's Lua. Next on the server: stop, K and KJ in, start, K deck 12.5 t (raised hook), 14.0 t + 15.8 t, runway +
  tanker legs with a receiver, then KJ.

- 15:48 R7 ASSEMBLED (R6 + flaperons 9/10 + 11/12, spoilers 21, taileron fins 15-18 + 11/12; 75,726 triangles, 80 arguments,
  65 moving nodes / 607 keys; blend-side checks pass; Lua = R6 + `has_speedbrake = true`, `cx_brk = 0.05`; `NOTES-assembly.md`
  R7, `EXPORT-NOTES.md` section 12; `entry_r4.py --round R7`, R6 texts frozen). PC EXPORT R7 STARTED (export worker):
  out `out_r7/`, snapshot `snap_r7/`, test types `V224_MQ25M` (R7) / `V224_MQ25MN` (brake off), unpublished release file
  v0.32. Outer wing collision cells do not follow flaps or spoilers (by contract).

- **R7 EXPORT** (PC 15:48:58-15:53:01, first try; `mq25\mq25_r7\`; frozen scripts `model/remodel/snap_r7/`):
  `out_r7/mq25.edm` md5 86f7eaf5b7d2a6f29cd7650ed5ab7985 (83,910 triangles, 33 render nodes, 232 nodes, 80 arguments, 13
  connectors, 15 shells), `tan/mq25.edm` ef818038..., `mq25_folded.edm` a6567d1f.... `out_r7/post.txt`: every check
  passed. On the real EDM: 9/10 flaps 30 deg; 11/12 aileron 20 deg AND that side's fin 8 deg; 15/16 fins 22 deg; 17/18
  fins 15 deg; 21 four spoilers 60 deg; fin strips ride (C41); 21 of 65 moving nodes lost one key each, all restored.
  Packages (none published): `V224_MQ-25_Stingray_TEST_v0.32.ozp` sha256 d528db6d8315173a... (entry = published v0.30
  plus exactly `has_speedbrake` true and `cx_brk` 0.05), `REMODEL_TEST_R7.ozp` e236ba16..., `_R7_tangents.ozp`
  aab71646..., `_R7_watch.ozp` 7c4fe0f9... (types M / MN). Server types `out_r7/servertest/V224_MQ25M` (R7 Lua) and
  `V224_MQ25MN` (brake off), handed to `mq25-server-tests` 15:5x: to go in at its next stop of test server B.
  Known: the hook stencil's frame line is under one texel and crosses a texture seam (fix: line width 28 in
  `make_hook_stencil.py`, `z` 0.13 -> 0.04 in `decals_mq25_r.json`, new livery bake); v0.32's text says "update of
  0.31": reword if v0.31 is never published.
- RUN 18 (K = R6 model, deck, test server B started 15:49 with K and KJ, no load errors): launched t=212.7; arg 85 at the
  hold still 0.730 with the longer bar (the game sets it itself). Trap with the raised hook expected about 16:12.

- **RUN 18: THE R6 MODEL (type K) TRAPPED WITH THE RAISED HOOK, first break, WIRE 2** (test server B, t=1316; `servertest/runs/
  run18/`): groove 103.6 kt, pitch 1.9; ramp wheels +4.48 m, hook point +4.14 m (0.34 m below the wheels); hook point on
  the deck between wires 1 and 2; touchdown 81.8 m from the stern at pitch 7.0, mains 0.21-0.28; no error or damage
  line. One sample, from a low pass (H's high pass would still give wire 4 by the station arithmetic). THE GATE FOR
  v0.31 IS MET; publishing is the owner's word (option: skip to v0.32 after his own R7 flight).

- **16:43 RUN 19: THE BRAKELESS DEFINITION FAILED A RECOVERY AT 14.0 t** (type K = R6 model, same Lua as the PUBLISHED v0.30;
  test server B 16:16-16:41; `servertest/runs/run19/`): no 360 after the first turn, pattern 3,577 m abeam, abandoned on
  downwind, second attempt fell apart, last lines show it descending through sea level (-114 m; the run was ended by
  a timer before any crash event). Launches fine (14.0 t -0.06 m, 15.8 t -0.23 m). Score without a speed brake: 4
  patterns good (H 12.5, H 14.0, K 12.5, D second pass), 2 abandoned (D first pass at bank 30, K 14.0). With the brake
  (J): 1 of 1, no 360 needed, tightest pattern. **DECISION (orchestrator): v0.31 is NOT to be published as built (it has
  the brakeless definition); the speed-brake definition becomes the release definition, pending M's deck runs
  (12.5 t flying since 16:41, then 14.0 t twice) and the owner's own look at R7. Fallback if R7's surfaces show a
  problem: the R6 model with the brake Lua (type KJ), which must then trap too.** Tell mission makers: with v0.30,
  recover at 12.5 t or less.

- **17:01 RUN 20: THE PUBLISHED MODEL (R7 as type M, brake definition, 12.5 t) TRAPPED on its first pass, no 360, WIRE 2**
  (test server B): touchdown 81.3 m from the stern at 38.2 m/s over the deck, pitch 9.7 deg at the touch event, AoA 10.9;
  no error or damage line naming M. Brake definition on the carrier pattern: 2 of 2 (J, M). M at 14.0 t next.

- 17:04 RUN 20 TABLE (M = the published 0.32 model, 12.2 t; `servertest/runs/run20/`): clean log (0 error / warning / hit lines
  naming M). Brake out on arrival (331 -> 247 kt) and in the break (217 -> 99 kt), no 360, downwind 1,890 m abeam, groove
  98.1 kt at AoA 7.7 / pitch 4.95, ramp wheels +4.36 m / hook point +3.74 m, wire 2, touchdown 81.3 m from the stern.
  **PITCH 10.9 deg in the contact line with the mains at 0.056 (near extended)**, 9.7 at the event, +1.2 one line later.
  By the R5/R6 tables: belly blade strikes at 13.6 deg extended (clear by 2.7 deg); the OPEN hook-bay doors' lowest point
  is about 0.09 m above the deck there (0.349 m at +8 deg extended, about -0.09 m per degree): clear, but the tightest
  yet. BACKLOG for the next model round: open the bay doors further (or make them shorter) so they tuck against the
  belly; elevator held at +0.25 through the groove, rudder +/-1 on taxi, ailerons to +/-0.73 in the pattern.
  R8 EXPORT STARTED 17:0x (export worker) -> `V224_MQ-25_Stingray_TEST_v0.33`, to be published when it passes.

- **17:26 RUN 21: M at 14.0 t TRAPPED on its first pass, no 360, WIRE 1** (game grade C: fast, low in close and at the ramp;
  `servertest/runs/run21/`): downwind 2,005 m abeam, groove 103.5 kt, ramp wheels +3.70 m / hook point +3.16 m,
  touchdown 69.8 m from the stern, pitch 8.6-8.9 at the wheels; clean log. BRAKE DEFINITION ON THE CARRIER PATTERN: 3 of 3
  (12.2 t wire 3 on the R5 model, 12.2 t wire 2, 13.7 t wire 1). Lighter = more nose-up at the wheels (10.9 deg at
  12.2 t). Second 14.0 t sample loading.

## MQ-25 airframe REMODEL R3 (2026-12-23 01:50 to 02:58 CST; BUILT + CHECKED + PACKAGED, NOT PUBLISHED, NOT INSTALLED, NEVER RUN IN DCS)

**R3 is the current build** (R2 and R1 kept beside it; their sections below still hold for everything not named here).
Owner's asks, his words: "Can we make sure the spinny thing spins and the lights are similar to r1?" then "What I meant was
[looks] like r1 not copied" / "We should be improving"; "can we get wings folded statics and all that? Or a model that can
be a static and start scoping out carrier landings and take offs?".
- Result `model/remodel/out_r3/` (second export, PC 02:49 to 02:53; first export in `out_r3/export1/`): `mq25.edm` md5
  d4286b62... (hose + turbine keys repaired), `tan/mq25.edm`, **`mq25_folded.edm`** (static), `dds/`, `mq25_raw.edm` =
  exporter output, `post.txt` = check run, `final/` renders from the EDMs, `size_table.md`. PC folder `mq25\mq25_r3\`.
- Packages: `release/out/V224_MQ-25_Stingray_REMODEL_TEST_R3.ozp` (sha256 60b31422...) and `..._R3_tangents.ozp`
  (ba65065f...). They carry a LUA PATCH in the packaged `entry.lua` only (`out_r3/entry_r3.diff`; the mod's own
  `mod/V224_Drones/entry.lua` is untouched): `wing_type = FOLDED_WING` + `mechanimations.FoldableWings` on argument 8
  (pattern: ED's S-3B.lua l.130, l.261-264; 8 s spread, 20 s fold) and a static-only object `V224_MQ25_folded`
  (Static > Structures) with `mq25_folded.edm`. **No `net_animation` line**: the hose job owns it and has not released it.
- New in the model (contract amendments A7-A10 in `CONTRACT.md`; one checker `check_contract.py --amend`, 0 failed lines):
  **wing fold on argument 8** (0 spread, 1 folded; pivots `mq25_wing_tail_fold_L/R`, 158.6 deg on a skewed hinge at
  y 4.42, measured from five photos; folded 9.40 m wide, 4.55 m above the mod's ground; tip lenses, slimes, BANO_1/2, tip
  fake lights and the outer halves of cells WING_L/R ride the panels; last chain stage `fold_parent_r.py`);
  **turbine**: still blades with gear down, a second blade set turning on **argument 41** with gear up (12 whole turns
  over 0..1) behind a faint transparent disc (material `TurbineBlur`, own texture), 448 kept but dead;
  **the hose job's 0.38 baked hose** (950/951/952) through THEIR files copied at push time (`model/add_drogue.py --bake`,
  `hose_bake.json` md5 b88401dd..., then `model/edm_restore_keys38.py`, check
  `model/check_chain38.py`); lenses = R1's sizes and places, rounder, thin gray seats.
- Why 41: hose job's server trace (the Linux box `(hose project)/mp-probe/runs/argtrace-air.txt`): on our AI type argument
  41 = frac(0.2 x mission time + 0.004), a 5.000 s sawtooth, identical on every aircraft; 448 and 407 are always 0.
  NOT proven: that a client sees 41 move; what 41 does on the ground (hose job's ground scan pending:
  `.../runs/argscan-ground.txt`).
- GROUND SCAN by the hose job (2026-12-23 ~03:05, the Linux box `(hose project)/mp-probe/runs/argscan-ground.txt`; test type
  with R1 geometry, dedicated server, NO client): the SERVER survived parked cold, start, 6 min of taxi, takeoff (client
  freeze still untested). **41 = 0 in every ground phase and starts when the gear begins to retract** (a "gear not
  down" clock at 0.2/s): the flight blades stand still on the ground by themselves. 448, 8, 25, 85, 9, 10, 4, 6 always 0;
  1 (nose strut) moves 0..0.84 on the ground; wheels 76/77, 101-110 move when rolling. **195 and 196 = 1.0 from
  liftoff, 0 on the ground**: DCS does drive the formation-light arguments on this AI type, so argument-switched
  (true Hornet) slimes are possible (`NOTES-slimes.md` Open 1); in the air-start refueling mission they stayed 0.
  Final file adds: 41 runs ONLY airborne with the gear UP and is frozen while the gear is down in the air (approach),
  so the flight blades stop on approach, which the gear switch to the still blades covers. Flaps 9/10 go to 1.0 on
  approach only. **The AI did NOT land in 36 min at Andersen: approach, go-around, second approach, still at 440-600 m
  when the run ended.** Open before any carrier work: whether this AI type can complete a landing at all (approach
  parameters in the Lua: `V_land`, `cy0`, drag; see SCOPE-CARRIER.md stage 3).
- WHY IT DID NOT LAND (read from `run5-serverA-groundscan.log`, 2026-12-23, owner asked; inference, not yet tested): the
  route was flown as set (400 km/h = 111 m/s at 1,500 m). Once the AI's own landing logic took over it held 126.5-126.8 m/s
  (about 245 kt) with gear AND flaps down, level about 415 m above the field, for 150 s, never started a final descent, then
  cleaned up (go-around); same on the second try. Measured deceleration at 1,200 m gear up: 124.8 -> 113.6 m/s in 420 s
  (0.027 m/s2). Gear-down leg: 126.7 -> 126.5 in 150 s (none). Lift-off was at 112 m/s against `V_take_off` 70.
  The shared `drone()` template has `cx_gear = 0, cx_flap = 0, cy_flap = 0, cx_brk = 0`, `has_speedbrake = false`,
  `flaps_maneuver = 0`, `AOA_take_off = 3 deg`, `V_land = v_to` (70 m/s): written for air-start drones. Stock Hornet for
  scale: cx_gear 0.0268, cx_flap 0.23, cy_flap 0.79, cx_brk 0.08. Two candidate causes the log cannot tell apart: (a) it
  cannot slow down (no gear/flap drag), (b) the AI picks that approach speed itself from the lift numbers (no flap lift).
  Test that settles it: server-only run of a test type with real gear/flap drag and flap lift (the mod's own entry.lua not
  touched). Not started; hose job owns the test type and test server A runs.
- FLIGHT MODEL INVESTIGATION (Opus 5.6 worker, 2026-12-23 06:18-06:42, owner: "Investigate how to make a flight model"):
  report `flight/FLIGHT-MODEL.md`, scripts and outputs beside it, proposed change as text in
  `flight/proposed_mq25.diff.txt` (MQ-25 only, NOT applied; R3's packaged entry.lua would need the same merge).
  Verdict, corrects the bullet above: the AI CHOSE the 245 kt (constant lift coefficient 0.296 within 0.5% from t=1595 to
  2170 s through descent, fuel burn, flaps and gear; it accelerated 113 -> 130.6 m/s to get there). "Cannot slow down"
  is true only on final (calculated 213 kt over the threshold at zero thrust from pattern height). Not explained by the
  log: why it never began the final descent. Suspects in the numbers: zero gear/flap drag and flap lift, `AOA_take_off`
  3 deg, `CAS_min = 600` (meaning disputed: community files comment it as minimum airspeed in m/s, values 43-75; a stock
  comment reads it as loiter minutes). Test plan T0-T4 in the report separates them; worker's own odds that the numbers
  alone produce a landing: about two in three. `flight/community_mods_from_pc/` = CAM and MAM definition Lua copied
  read-only from the owner's PC on his word ("My c drive has them"); it and `flight/ext/` stay out of any commit.
- CONTROL RUN 7 (hose job, test server, no client, 2026-12-23 07:05-07:41, owner: "Does the grey hound land?" / "Server"):
  AI `C2A_Greyhound` (Military Aircraft Mod, already on the server since 2024) and stock `S-3B Tanker` flew the run 5
  mission and BOTH LANDED, taxied in, shut down. Log `(hose project)/mp-probe/runs/run7/run7-serverA-c2a-s3b-control.log`.
  Indicated m/s: C-2A 82.4 clean before descent, 73.6 final, 64.1 touchdown (18.9 t); S-3B 71.5 / 58.9 / 52.1 (15.7 t).
  Both started a 3.0 deg final about 445 m above the runway, 8.2-8.3 km out. So mission, server and Lua-only AI landings
  are proven; the fault is in the MQ-25 numbers.
  REVISED REPORT (same worker, `flight/FLIGHT-MODEL.md`, first version kept beside it; `analyze_run7.*`): this SUPERSEDES
  the "AI chose the speed from a lift coefficient" verdict above (withdrawn; a held indicated speed fits run 5 as well).
  No single speed rule fits all three aircraft (22 tried); final is about 1.5-1.6 x full-flap stall, touchdown about
  0.88 x final; take-off rotation follows `AOA_take_off` plus flap lift, not `V_take_off`; `cy_flap` adds at constant
  angle and raises the Cymax cap (measured on both controls). Worker's odds for what blocked the MQ-25 (judgment):
  `CAS_min = 600` 35%, 3 deg `AOA_take_off` with no flap lift 30%, no gear/flap drag 20%, outside the numbers 15%.
  Revised MQ-25-only numbers (NOT applied, not flown; `flight/proposed_mq25.diff.txt`): V_land 52, V_take_off 60,
  CAS_min 45, cy_flap 0.90 (calibrated to the AI's final speed; physics alone says about 0.65), Cymax 1.40, cx_gear
  0.020, cx_flap 0.060, Cya 0.09, AOA_take_off 8 deg, flaps_maneuver 0.5, Nmg 60. Predicted at 12.5 t: full-flap stall
  85 kt, final 129-137 kt, touchdown 115-119 kt. Proposed single test: run 7 mission with GROUND N = MQ-25 with all
  revised numbers and GROUND S = today's MQ-25 with only CAS_min 45; also log argument 21. Waits for the owner's word.
- Chain of record: `pc_push_r3.sh`, `../pc_ps.sh - < pc_build_mq25_r3.ps1`, `post_r3.sh`, then
  `build_mq25_r_ozp.py R3 --src out_r3` (+ `--edm out_r3/tan/mq25.edm --variant _tangents`). Notes: `EXPORT-NOTES.md`
  sections 7-8, `NOTES-assembly.md`, `NOTES-surface.md` (R3 section), `NOTES-wing_tail.md`, `NOTES-store.md`,
  `NOTES-turbine-spin.md`, `NOTES-slimes.md` section 7.
- **Carrier scoping: `model/remodel/SCOPE-CARRIER.md`** (from the game's own files): wing fold 8, hook 25, launch bar 85,
  struts 1/4/6, steering 2, wheels 101-103; any plane is placeable as a static and the editor folds it (8 = 1) when it is
  linked to a ship; land statics cannot fold, hence `mq25_folded.edm`; Lua gap table; staged plan: 0 the ground freeze,
  1 fold + statics (THIS build), 2 deck start / catapult, 3 trap (hook: owner said 12-16 "We can probably ditch the
  hook"; carrier work reverses that, hook shape is still in `model/build_mq25.py`, HOOK = False). Freeze hypothesis to
  test in the waiting bisect: `main_gear_amortizer_normal_weight_stroke` is not set in our block.
- Unproven until flown: everything in the game. In particular `FOLDED_WING` being defined inside our plugin, the fold
  animation without door entries, the static's place in the editor / country list / sitting on the ground (it is lifted
  1.46 m so its lowest point is at 0), tip sprites following the fold in DCS, blade/disc sorting, plain vs tangents.

## MQ-25 airframe REMODEL R2 (2026-12-23 00:25 to 01:41 CST; BUILT + CHECKED + PACKAGED, NOT PUBLISHED, NOT INSTALLED, NEVER RUN IN DCS)

Owner after R1: "no lets keep working on it". R2 = R1 (section below: read it first, everything there still holds) plus the
outside review's findings. **R2 is the current build**; R1 is kept unchanged beside it.
- Result `model/remodel/out_r2/` (`mq25.edm` md5 8d1b80b5..., `tan/mq25.edm`, `dds/`, `final/` renders from the EDM,
  `sheet_r2_final.png`, `look/`; first R2 export in `out_r2/export1/`). PC folder `mq25\mq25_r2\`; scripts
  `pc_push_r2.sh`, `pc_build_mq25_r2.ps1`, `post_r2.sh`.
- Packages: `release/out/V224_MQ-25_Stingray_REMODEL_TEST_R2.ozp` (sha256 24f66780...) and `..._R2_tangents.ozp`
  (4d594832...). The `_tangents` one = same model with tangents filled by `edm_tangents.py`; which one shades right can
  only be seen in the game (fly the plain one first).
- Checks on the exported EDM: contract 0 failed lines (arguments = the 56 of 0.37 + 448), `check_chain37.py` identical to
  0.37, facing 1.0000 (21 known sliver edges), hose clear of the store, `check_doors_r.py` door normals within 0.41 deg
  of the body, fins left/right 0.027 deg. 77,721 triangles, 28 render nodes, EDM 4.3 MB.
- Changed against R1: closed gear doors vanish into the belly (the lighter rectangles were the AO bake done with doors
  open; door outers are now baked closed, `detail_r.py`), dark seal strips and a ledge behind every door gap
  (`mq25_gear_seal*_dark`; ray test in `part_gear.py --check`), open doors clear the skin; wing-fold hump softened (the
  hump is real: owner pictures 01, 02, 06, 10, 16, 19); fin leading-edge root smoother and right = exact mirror; round
  smaller lenses (lights 1,396 triangles, budget 1,400); exhaust-lip normals fixed; paint: covers clear of panel lines,
  lines stop at the wing stars, darker exhaust interior, bezel round the nose sensor.
- Still visible / not done: soft light-dark pair on the upper wing at the fold hump; a tiny bright spot where the fin
  leading edge meets the chine (close up); the art's hose ends in a hard cut (picture file); nose sensor ball slightly
  angular close up; everything in R1's "Not proven / open" list.
- **Owner's next two jobs, his words 2026-12-23 01:12: "after we are done we have to figure out why it crashes on the
  ground then look at how to make it carrier borne trapping and all that"** (both on the to-do list; the ground
  freeze should be tested with the remodel installed: gear, wells and collision cells are new; carrier work needs Lua and
  model parts the remodel left out: hook, launch bar, wing fold).

## MQ-25 airframe REMODEL R1 (2026-12-22 21:36 to 12-23 00:25 CST; BUILT + CHECKED + PACKAGED, NOT PUBLISHED, NOT INSTALLED, NEVER RUN IN DCS)

A separate job from the hose work (brief: `docs/BRIEF-REMODEL.md`; owner: "and another one to remodel the mq25").
Everything it made is in `model/remodel/` (start with `PARTS.md`, `layout.py`, `CONTRACT.md`), status page
(status page) . It did not edit any hose-job file; it runs its own COPY of `add_drogue.py`.

**What R1 is.** A new airframe built by script from photos of the real MQ-25 (9 + 10 owner pictures in
`model/remodel/ref/owner/`, 77 web photos in `ref/img/` + `ref/web2/`, measurements `ref/REFERENCE.md`, `ref/DATUM.md`):
slab fuselage with chine, upper inlet and low exhaust slot; real wing and V-tail with separate control-surface pieces;
gear with wells and 7 doors on the same args 0/3/5; Cobham store at true size on the mod's exit point; 4096 livery atlas +
normal map + RoughMet; 3 liveries; Hornet-style slimes. 76,147 triangles (0.37: 13,496), still 28 render nodes, EDM 4.2 MB.

**Result:** `model/remodel/out_r1/` (`mq25.edm` md5 dbfed8b3..., `tan/mq25.edm` = same with tangents filled, `dds/`, blend,
checks, `final/` renders made FROM THE EDM, `sheet_r1_final.png`). Packages (own packer `model/remodel/build_mq25_r_ozp.py`,
replaces the MQ-25 TEST package in OMM, same install folder; do not enable both):
`release/out/V224_MQ-25_Stingray_REMODEL_TEST_R1.ozp` (sha256 c6a795ee...) and `..._R1_tangents.ozp` (9678263d...).

**Checks on the exported EDM:** `check_contract.py --amend out_r1/contract_amend.json` 0 failed lines;
`check_chain37.py` output identical to 0.37's; `check_facing_r.py` outward 1.0000 (exits 1 only for 21 open edges where the
exporter dropped 7 sliver triangles: accepted); `check_hose_cup.py` hose clear of the store in 18 poses (smallest gap 6.6 mm).

**Agreed changes to "must not change"** (`CONTRACT.md` Orchestrator amendments A1-A6): lights/slimes/fake lights follow the
new skin (connector names kept; BANO_4 X -0.50, BANO_5 X -2.00); real-size tires on the SAME contact points; length on the
skin 15.50 m; gear doors = new nodes on args 0/3/5; collision cells refitted, same names; ONE new argument, **448** = store
turbine (one turn over 0..1, static unless DCS drives it: unproven, `NOTES-turbine-spin.md`). Everything else unchanged:
origin/axes, refueling point, Drogue1, hose rig 42/43/44/72/900-948, EDM name, livery names.

**Owner's words and picks (2026-12-22):** tail art on the "body" not the fins; store and gear positions "keep" for R1 with
"we are going to want it as realistic as possible" (the move is on the to-do list); "will the prop on the front of the nose
thing spin/" (-> arg 448); "use the GPU bro"; "does it really have that banana shape?" (measured: outline and level line
right, `ref/DATUM.md`; fuselage second pass fixed the section, tail and exhaust); "the slimes are wrong ... look at the
hornet and how it's slimes are done in the game files" (-> `NOTES-slimes.md`, his 12-16 layout: wing root, fin, wingtip);
"ditch the aerial refueling store text" (done).

**Kept disagreements with the real aircraft** (mod's fixed numbers; `CONTRACT.md` "kept" table): store 0.7 m too far
outboard and 1.45 m too far forward, exit ring 0.27 vs 0.19 m; nose gear X 4.65 vs 5.20; mains X -0.94, y +-1.48 vs
X -1.75, y +-1.85; belly strobe at X -0.50; exhaust point (-7.62, 0, 0.12) now lies BELOW the real-shaped slot, outside the
skin (real center about Z 0.42); dorsal blade antenna short (height limit).

**Not proven / open:**
1. Never in DCS. First look decides: plain vs `_tangents` EDM (ED's exporter writes zero tangents; `EXPORT-NOTES.md`),
   slime brightness day/night, whether 448 spins, how the normal map and RoughMet read.
3. Never mix files between builds: the UV packing differs per run; EDM and all DDS must come from ONE PC build.
4. Outside review (gpt-6.3-astra) + triage: `model/remodel/astra_review/TRIAGE.md`. R2 candidates, first: closed gear doors
   read as lighter rectangles from below; oval covers cross panel lines under the wings; faceted small lenses.
5. True Hornet slimes (pale panel by day, green cells switched by 195/196) not built: needs proof DCS drives 195/196 on
   this AI type and adds arguments (`NOTES-slimes.md` Open 1).
6. No LODs (as before). No wing fold, hook or control-surface animation (none in 0.37 either).

## MQ-25 0.35 / TEST pack 0.21 — old drogue back, coupling right side out (2026-12-19 night, BUILT, NOT PUBLISHED)
Owner flew TEST 0.20 on test server B (12-19 ~20:35; shots `feedback/owner-20261219-v020-{precontact,contact}.jpg`): "i like the old drogue
better. if you look into the drouge things arenot lined up. and the hose retract INTO the pod doesn't work. but other wise its good".
- **Basket:** the 0.23-0.33 open basket is back (32 light spokes, tan canvas ring, old colors in `drogue_texture.py`); 0.34's coupling
  shape/texture kept. The 0.34 canopy UV block (u .52-.73) is unused.
- **"Not lined up" = an inside-out coupling since 0.23.** Winding check on the exported EDM (`model/check_facing35.py`; reference: the
  hose tube = 100 % outward): 0.33/0.34 coupling 16-27 % outward, nose cap facing AFT, throat bottom facing FORWARD. DCS culls back
  faces, so from behind you looked through the hollow coupling at the silver nose cap and the hose end, which shift off-center with
  the view angle (the hose meets the coupling 3.7 deg off its axis). The Blender renders never showed it (no culling). Fix:
  `bmesh.ops.recalc_face_normals` on the closed basket solids (spoke boxes now capped): coupling 85 % outward (the rest = throat
  walls, correctly facing the axis), nose cap forward, throat bottom aft. Concentric: coupling/spokes/ring centers within 1.6 mm
  of the axis in one node, so at every 42/43/44. `render_drogue35.py` now renders with back-face culling ON (like DCS) and adds
  on-axis views.
- **Hose slide in MP:** test server B dcs.log 02:40-02:41 UTC shows his plugs (`event:type=refuel` 50 s, 6 s, 17 s, wcTanker states),
  so the server ran the contact. SP plug log 12-16 (`plug/runs/plug-20261216.txt`): at REFUELING_START DCS drives 42 0.99 -> 0.93
  in 1 s. His MP contact screenshot shows the store's AMBER lamp lit while plugged (amber = arg 72 on; in SP 72 goes to 0 at contact).
  So his client almost certainly never received the tanker's 42/72 (DCS replicates position, not these draw args, for an AI tanker),
  which is why nothing slid. NOT proven: proof = one plug on test server B with the server logging 42/72 (check mission 0.2 already logs
  `CHECK ARCO 42= 72=` at 1 Hz from the server; load it on test server B, he plugs ARCO 3-1, compare). If confirmed, no model change
  can show take-up on MP clients (a fake on another arg needs an arg the client does get; none known). The reel is kept for SP.
- Kept from 0.34: hose tip inside the coupling at every pose (`check_hose34.py`: +0.375..0.377 m), fake lights 4.6/8 px, 10 km.
  Drogue1 + connectors + shells identical to 0.34/0.33.
- Build `mq25\mq25_v35`; renders model/out/mq25_v35/ (sheets: _sheet_basket, _sheet_alignment, _sheet_reel, _sheet_swing).
- Pack `release/out/V224_MQ-25_Stingray_TEST_v0.21.ozp` 73,292,700 B, sha256 17cfec18…4c23cc7a6; package validation OK (24 entries).
  Changes vs 0.20: mq25.edm, mq25_drogue.dds, entry.lua version/info, pack text.
- **0.35b (owner on the side render: "why is the tube off center?"):** the hose runs along the store->basket line, 3.67 deg nose-up
  of the basket's X axis, so it met the coupling 32 mm above center (tip 24 mm). The basket MESH is now pitched onto the hose line
  (`add_drogue.py`, after pivot_at); the basket object and Drogue1 (position + axes) untouched. `model/check_joint35b.py`: 0.0 mm /
  0.00 deg at all 45 poses (was 31.9 mm / 3.67 deg). Build mq25\mq25_v35b, renders model/out/mq25_v35b/ (mq25_v35b_sheet_joint.png).
  Pack 0.21 REBUILT from 0.35b: 73,297,743 B, sha256 4608f01f…91cba8740 (replaces the 17cfec18 build), package validation OK. Not published.
- NEXT (owner): renders -> publish 0.21 on his word (retire 0.20) -> optional MP proof plug with the check mission on test server B.

## MQ-25 0.34 / TEST pack 0.20 — drogue + lights visual fixes (2026-12-19 evening, BUILT, NOT PUBLISHED)
Owner 12-19 ~16:35 (test server B, CVN Ops v1.13, TEST 0.19; screenshot `feedback/owner-20261219-precontact-mq25.jpg`): "look at the basket
details texture the hose protrudes trhough the basket, hose take up isn't animatied and the likes are still too bright for far away
DCS dos some funky stuff with lights." Tanking itself works (owner: "tanking isnt a problem") -> Drogue1 / args must not change.
- **Basket:** the 0.23 open spoked basket read like a bicycle wheel. New Navy-style drogue in `add_drogue.py`: MA-4-style coupling
  (silver swivel nose r .068-.078, dark body, flange with bolts, polished throat), 24 thin struts (11 x 6 mm), two-sided fabric canopy
  over the outer 70 % of the struts (panels billow 14 mm between struts), dark rim band. Texture repainted (`drogue_texture.py`):
  canopy seams/weave/billow shading/soot toward the rim, coupling collar + latch rollers. Lamp/lens swatches u .752-.768 unchanged.
- **Hose through the basket (real cause found):** 0.27-0.33 reeled the hose by scaling 0.02 -> 1 while the basket moved 0 -> 1, so the
  hose was 0.28 m x (1 - arg42) too long: at any 42 < 1 the tip poked 0.06-0.28 m out the BACK of the coupling into the basket
  (0.49 m at stow); the open spokes showed it. Now the tip ends 0.38 m ahead of the basket point inside the swivel nose; checked on
  the exported EDM at 210 combos of 42 (0.04..1) x 43 (-1..1) x 44 (-1..1): tip +0.377 m ahead at every 42 >= 0.1, never past it
  (`model/check_hose34.py <edm>`; needs model/edmtol.py).
- **Hose take-up:** ED's KA-6D hose = 6 bones telescoping linearly on arg 42 (+ basket head counter-rotating 5 deg on 43/44, 36 strut
  dummies folding on 42 / fluttering on arg 701). Ours now behaves like a reel: hose is straight along the store->basket line and for
  42 = 0.8..1.0 it SLIDES into the store (bands visibly move into the store tail, 2.85 m of travel); below 0.8 (paying out / stowing)
  it scales. The slid-in part = 6 short pieces with their own visibility on 42 so nothing sticks out of the store at 43/44 = +-1
  (checked: max hose radius inside the store 0.09 m < 0.27). The 0.35 m sag is gone (a sagging hose cannot slide). DCS drives 42
  itself (12-16 logs: 0.81-0.93 while plugged). UNKNOWN: whether a MULTIPLAYER client (test server B) receives arg 42 of an AI tanker.
- **Lights:** ED reference = F/A-18C only (MQ-9, KC-130, KC-135, KA-6D have NO fake lights): luminance 50, spots 4.6-15 px / 10 km,
  omni 20 px / 20 km. Ours 0.28-0.33: spots 11 px, omni 20 px, both 20 km, luminance 133/167 -> the sprite (0.55-1.26 m) is 1-4 px at
  200 m-1 km, so beyond ~100 m every light was drawn at its pixel floor out to 20 km. 0.34 (`add_fake_lights.py` defaults): spots
  4.6 px, omni 8 px, both 10 km; luminance unchanged (close-up look kept). Chart model/out/mq25_v34/mq25_v34_light_size_vs_distance.png
  (calculated, `model/light_size_chart.py`). **KC-135 uses the same script + 11/20 px / 20 km -> same problem; its next build picks up the new defaults (not rebuilt).**
- Verified: Drogue1 + all connectors + shells identical to 0.33 at 4 poses; anim nodes 12 -> 19 (hose root + 6 reel pieces);
  EDM materials spot 4.6 px / 10 km, omni 8 px / 10 km. Basket 4.5k tris (was 1.0k).
- Build `mq25\mq25_v34` (`pc_build_mq25.ps1` now aborts if DCS.exe runs, renders `render_drogue34.py`). Renders model/out/mq25_v34/.
- Pack `release/out/V224_MQ-25_Stingray_TEST_v0.20.ozp` 73,359,162 B, sha256 4fbcb93e…dd756a941d; package validation OK (24 entries,
  entry.lua = the usual script entry). Changes vs 0.19: mq25.edm, mq25_drogue.dds, entry.lua version/info, modpack/readme text.
- Review renders (owner first): model/out/mq25_v34/mq25_v34_sheet_basket.png, _sheet_reel.png, _sheet_swing.png (+ single PNGs).
- NEXT (owner): look at the renders; publish 0.20 on his word -> retire 0.19 -> OMM update (test server B/test server A/PC) -> fly: basket look,
  push the basket in and watch the hose slide into the store, lights from 5-10 km at dusk. If lights are still too bright close in,
  the next knob is luminance (ours 133/167 vs ED Hornet 50). KC-135 TEST: rebuild picks up the light change.

## MQ-25 0.33 / TEST pack 0.19 — gear damage cells (2026-12-19, BUILT, NOT PUBLISHED)
Owner 12-19: "lets fix the mq25 model so it doesn't spam the logs and rebuild". test server B dcs.log (CVN Ops v1.13, OMM TEST 0.18):
`No cell for property records FRONT_GEAR_BOX GEAR_L GEAR_R` + `Corrupt damage model` for V224_MQ25.
- **Cause (confirmed):** entry.lua (0.27) gives gear_strokes types the MQ-9's FRONT/LEFT/RIGHT_GEAR_BOX cells, but models 0.27-0.32
  had only the five airframe shells (CREW_1, ENGINE, FUSELAGE_TOP, WING_L, WING_R). DCS Damage.lua maps FRONT_GEAR_BOX/GEAR_F/... = 8,
  LEFT_GEAR_BOX/GEAR_L = 15, RIGHT_GEAR_BOX/GEAR_R = 16 and prints one alias per index, hence "GEAR_L GEAR_R". ED's MQ-9 collision
  model (mq-9_reaper_collision.edm) has FRONT/LEFT/RIGHT_GEAR_BOX ShellNodes, each on its gear animation node.
- **Fix:** `model/add_gear.py` adds one collision shell per leg named as the Lua cell, parented to the leg pivot (args 0 / 3 / 5) so it
  retracts with the gear; mains are boxes along the splayed leg (folded they stay inside the belly, z -0.49..-0.09); down they stop
  ~0.1 m above the tyre bottom. Lua unchanged (comment only). Render/finish scripts list the new cell names as shells.
- Build `mq25\mq25_v33` (pc_build_mq25.ps1 now copies mq25_drogue.png from mq25_v32 if missing — it is painted on the Linux box).
- Verified offline: Lua cells == model shells (v32: 3 missing; v33: none); Drogue1 + all connectors identical to 0.32 at 4 arg poses;
  same 12 animated nodes; livery (gear down) and four-view (gear up) renders pixel-identical to 0.32; textures byte-identical.
- Pack `release/out/V224_MQ-25_Stingray_TEST_v0.19.ozp` 73,274,279 B, sha256 9c8904d0…f4aa2f8c, XXH3 5ebeab0481174a1f;
  package validation OK (24 entries, nothing flagged). Changes vs 0.18: mq25.edm, entry.lua version/info, modpack/readme only.
- Same mismatch (test-only, not shipped, NOT fixed): V224_T_MQ25B (v224t_mq25b.edm) and mod/V224_T_MQ25L (v224t_mq25l.edm).
- NEXT (owner): publish 0.19 on his word -> OMM update on test server B / test server A / his PC -> reload the mission -> grep dcs.log for
  `V224_MQ25` (no "No cell" / "Corrupt damage model" lines). Then retire 0.18.

