<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# MQ-25: moving control surfaces (scope, 2026-12-23)

Read-only research, nothing built. **[M]** measured from a file, log or photo, **[I]** inference. y = meters from the centerline, chord 0 = leading edge, 1 = trailing edge.

## Summary in plain English

**What the real aircraft has.** Everything that moves on the wing sits on the outer, folding part:
- two long panels per side along the back edge. They come down together for landing, so they are flaps; the outer one very probably works as the aileron too;
- **spoilers: yes.** Panels on top of the wing that stand up. One photo shows them raised on both wings. Our reference sheet said "not seen"; that was wrong;
- a tail with no hinged parts. Each of the two tail fins turns as a whole. It has no elevons.

Our model has the panels cut in, but nothing moves and the layout differs: it has an inner flap no photo shows, its aileron runs too far out, there are no spoilers, and each fin has a hinged rear part instead of turning whole.

**What would move in the game.** The game already sends the signals for flaps, ailerons and tail to our aircraft; the model ignores them.

| Surface | What you would see |
|---|---|
| Flaps | Clearly visible: down after the wings unfold, down through the catapult shot, up about 15 s later; down again for landing, up while the wings fold |
| Tail fins | Visible when it pulls up after launch (about 9 degrees) and on approach. Nearly still while tanking |
| Ailerons | Hard to see: about 2 degrees in every reading we have |
| Spoilers | Nothing, until the flight model is given a speed brake |

**What it costs.** About 1.25 hours of worker time for the wing, 1.25 for the tail, 1 for the spoilers; about 2.75 if done together. Each release needs one export on your PC, and all three paint schemes are baked again by script. There is room for the extra triangles.

**Recommendation.** Do the wing first: correct panels, flaps moving, aileron motion included because it costs almost nothing extra. It is the change you will notice from the deck. Tail second. Add spoilers if the speed-brake version of the flight model is chosen; if that is decided before the wing work starts, cut them in the same round.

Pictures in `(status page)/img/`: `scope_cs_plan.png` (model against real), `scope_cs_wing.png`, `scope_cs_spoilers.png`, `scope_cs_tail.png`.

## 1. What the real aircraft has

Method: four-corner fit of the wing outline (tip and fold line, both edges) in each photo to the planform in `layout.py`. Three views agree within about 0.4 m in y and 0.1 chord. **Use +-0.3 m and +-0.05 chord.**

| Item | Value | Pictures | Confidence |
|---|---|---|---|
| Trailing-edge panels per side | 2, both outboard of the fold | `img/dvids_9693925`, `web2/nn_MQ-25-Conducts-Ground-Testing` (= owner 05) | high |
| Their span | y 5.1 to 10.2 (readings 5.1, 5.3 / 10.1, 10.2, 10.3) | dvids_9693925, `web2/boe_pax_hero` | high |
| Split between them | y 7.6 (7.5, 7.5, 7.8) | same | high |
| Front of the moving panel | about 0.80 chord; a gap strip shows from 0.68 to 0.83 | same; underside in `web2/twz_t-1-inflight-underside` (about 0.78, by eye) | medium |
| Outboard of y 10.2 | fixed tip | `web2/commons_deck_bush_side`, dvids_9693925 | high |
| Inboard of the fold | no moving flap found: that edge stays straight while the outer panels are fully down | `web2/pax_10171805`, `web2/pax_adn_runway` | medium-high |
| Landing deflection | both panels down together, about 30 deg (corner fits: 20 inboard, 37 outboard) | pax_10171805 | medium; the angle is weak |
| Aileron function | outer panel, or both ("flaperons") | not shown by any photo | [I] |
| Leading-edge devices | none seen | all close views | medium-high |
| Fins | **all-moving, no ruddervator panel** | below | high |

The underside photo also shows a panel outline near the inner trailing edge. It may be an access panel. This is why the "no inner flap" row is not "high".

### Spoilers (the flight-model question)

**They exist: about 97 % sure.** Four independent pictures:
1. `web2/edm_taxi_5` (Navy aircraft, ground): a panel stands up on BOTH upper wings, casting a shadow, starting just outboard of the fold hump.
2. `web2/edm_taxi_2`: the same raised panel from the front.
3. owner 05 at 4,077 px and `commons_deck_bush_side`: with the wing folded and upside down, two separate surfaces hang from it, one above the other. The upper-skin one ends at the wing light, the flaperon goes further out.
4. dvids_9693925 and boe_pax_hero, in flight: a closed panel line at 0.45 to 0.58 chord ending at that same light.

| Spoiler | Value |
|---|---|
| Hinge line | about 0.50 chord (0.45 to 0.58) |
| Rear edge | about 0.70 chord |
| Span | y 5.1 to 10.0; split near 7.6 [I: the chordwise line crosses this row too] |
| Area [M from those numbers] | inner panel 0.76 m2, outer 0.59 m2 per side: 2.7 m2 for all four, 1.5 m2 for the inner pair |
| Opening | at least 60 deg by eye |

Not established: use as a speed brake in FLIGHT (the raised ones are on the ground), and whether the outer pair rises with the inner. For the flight model: the assumption behind `cx_brk` 0.05 (two panels of 0.9 m2, 1.8 m2 in total) lies between "inner pair" and "all four", so it is reasonable. The sentence "whether the real MQ-25 has spoilers is unknown" in `flight/FLIGHT-MODEL.md` can be updated.

### Tail

- `web2/pax_adn_tail`: the right fin's root has turned clear of the body, with its shadow on the fixed fairing under it. The fin surface is sharp in the picture and has no hinge line.
- `web2/commons_hangarbay` (dead ahead): the left fin shows above AND below the wing stub, about 35 deg nose up [M roughly, I on distance]. A fixed fin would be edge-on.
- `img/dvids_9641126`, `web2/avia_links1`: a gap line along the whole root, no chordwise break.
- Pivot position: not visible. 0.40 chord is my assumption.

Published descriptions: two searches found no source describing the surfaces. One trade report says the vehicle management computer drives "all the aircraft's flight surfaces".

### Against our model (R5)

| | Model | Real | Action |
|---|---|---|---|
| Inboard flap | y 2.45 to 4.15 | none found | remove |
| Outer flap | y 4.60 to 7.80 | 5.1 to 7.6 | change |
| Aileron | y 7.80 to 11.00 | 7.6 to 10.2 | change |
| Hinge | 0.73 chord | about 0.80 | change |
| Spoilers | none | 2 per side | add (stage 3) |
| Fins | ruddervator, rear 30 % | whole fin turns | rebuild (stage 2) |

## 2. What the game drives

Sources: runs 5, 7 to 12 (1 Hz), full reads in runs 5 and 12, and the hose job's scans. Side and sense were read from the F/A-18C, KC-135, KC-130, MQ-9 and C-2A models.

| Arg | Convention | Seen on OUR type | When | Left / right |
|---|---|---|---|---|
| **9 / 10** | flaps right / left, 0 up, 1 down | 0 to 1.000; 0.498 on types with `flaps_maneuver` 0.5 | launch and landing, 0.25 per second | always equal (difference 0 in every line) |
| **11 / 12** | aileron right / left, +1 = that trailing edge UP | -0.088 to +0.096 | airborne, small | 12 = -11 |
| 13 / 14 | leading-edge slats | 0 or 1 | 1 on the takeoff roll and with flaps down | equal; not needed, no slats |
| **15 / 16** | elevator right / left, +1 = trailing edge UP | -0.216 to +0.465 | after the bow, pattern, approach; about 0.02 while tanking | equal |
| **17 / 18** | rudder right / left, +1 = trailing edge LEFT | -0.111 to +0.373 | pattern and approach; 0 while tanking | equal |
| **21** | air brake, 1 = open | **0 in every line** | never: our Lua has `has_speedbrake = false`. The stock S-3B went to 1.0 twice in run 9 | one argument |

**Limit:** 9, 10 and 21 are 1 Hz records. 11 to 18 are only about 20 single reads, so real peaks are probably higher. Before fixing the tail angles, add 11, 12, 15 to 18 to the 1 Hz watch list of the next server run (one line in the logger).

**Order in run 12 (carrier), aircraft N:**

| Event | Fold (8) | Flaps (9) |
|---|---|---|
| Unfold | 1 to 0, 137 to 146 s | start at 146, full at 150: **after** the unfold |
| Catapult stroke 207.5 to 211.5 s | 0 | 1.0 |
| Clean up | 0 | up 225 to 230 s |
| First approach / go-around | 0 | down 970 to 975, up 1117 to 1122 |
| Final approach | 0 | down 1378 to 1383, touchdown at 1587 |
| After the trap | starts at 1595, 1.0 at 1615 | up 1595 to 1600: **during** the first quarter of the fold |

Run 11 (runway): flaps start 11 s or more after the unfold ends, and are up at least 32 s before the fold begins.

### Tail mixing

The game sends elevator and rudder separately and does no V-tail mixing. With fins 18 deg above horizontal, trailing edge left means UP on the right fin and DOWN on the left one:

| Fin | Angle, trailing edge up |
|---|---|
| Right | E x arg 15 + R x arg 17 |
| Left | E x arg 16 - R x arg 18 |

**Two stacked nodes do this exactly.** Both turn about the same axis, so the angles simply add. No new trick: each node has one argument, as on the main gear legs (gear argument, then strut argument).

## 3. How to build it

**Good start:** the panels are already separate closed solids in real slots with a rounded nose. What is missing is pivots, enough clearance, and the right layout.

**Clearance, tested on the R5 model** (hinge axis placed by me, so approximate):

| Panel | Trailing edge down | Trailing edge up |
|---|---|---|
| Outer flap | clear at 10, touches at 20 deg | clear at 20, touches at 30 |
| Aileron | clear at 25 | clear at 30, touches at 35 |
| Inboard flap | touches at 20 | touches at 20 |

So animating today's parts as they are would cut into the wing at landing flap. Fix: a round nose centered on the hinge (`nose` 0.80 to 1.0) with a matching cove and a slightly larger lip gap. A round nose fills the slot at every angle, so nothing is see-through.

| Part | Work |
|---|---|
| `layout.py` | new spans, `HINGE_CHORD` 0.80, spoiler outline, angles, `ARG_FLAP`, `ARG_AILERON`, `ARG_ELEVATOR`, `ARG_RUDDER`, `ARG_BRAKE`, budget |
| `part_wing_tail.py` flaperons | keep `slots()` / `cove()`; stop joining the solids into the wing object; each becomes its own object. Move wing rings to the new side cuts |
| Spoilers | `rlib.cut_spoiler` (pocket plus panel, closed solids). Check pocket depth against the lower skin near y 10, where the wing is about 0.10 m thick |
| Fins | split into a fixed root fairing and a moving panel with its own closed root rib. Body blend and shading stay on the fixed part |
| Pivots | static `_frame` empty at the hinge, then one turning empty per argument about local Y, then the mesh; no parent-inverse. Same pattern as `hang()` |
| Outer wing chain | fold pivot (8) > frame > flap node (9 or 10) > aileron node (11 or 12) > mesh. Fold carries everything automatically |
| Fin chain | frame > elevator node (15 or 16) > rudder node (17 or 18) > fin mesh and its light strip |
| Action names | `9_flap_R_in`, `9_flap_R_out`, `11_aileron_R`, `15_elevator_R`, `17_rudder_R`, `21_spoiler_R_in` and so on |
| Frames | frame = 100 + 100 x argument. 11, 12, 15 to 18 run over 0 to 200. 9, 10, 21 hold at 0 from frame 0 to 100, then move to 200 |

**Angles at argument 1 (proposed)**

| Surface | Angle | Basis |
|---|---|---|
| Flaps (both panels) | 30 deg down | photo 20 to 37; C-2A model 10, MQ-9 15 |
| Aileron (outer panel, added to the flap angle) | +-20 deg | C-2A 20, MQ-9 15, KC-130 15 / 20 |
| Fin, elevator part E | +-20 deg | C-2A 30, F/A-18C 24 / 10 |
| Fin, rudder part R | +-10 deg | small, because it adds to E: at most 30 together |
| Spoiler | 60 deg up | photo |

With these, the largest values seen give 1.9 deg of aileron, 9.3 deg of elevator, 3.7 deg of rudder.

**Paint.** Bake with every surface neutral. Paint stages pose the aircraft at frame 200, which is "every argument 1", so they would bake flaps down and spoilers up. Add one switch `surface_actions(False / True)`, used exactly where `fold_actions` and `carrier_r.actions` are used (build, light and paint stages, `fold_parent_r.py`). Hinge shading comes from the real gap plus a thin dark line in `detail_r.py`. Coves and spoiler bays need the treatment the fold joint got: visible when open, so not baked black. `surf_r.py`, `uv_r.py` and `detail_r.py` find wing parts by name (`is_wing`), so new object names must be added there.

**Triangles**

| | Now | After all stages (estimate) |
|---|---|---|
| wing_tail | 19,720 of 20,000 | about 22,500; **set the budget to 23,500** |
| Airframe | 73,999 | about 77,000, target about 80,000 |
| Whole model, with hose rig | 83,639 | about 86,500 |

Removing the inboard flaps gives back 1,004 triangles, plus their slots.

**Collision.** Leave the shells alone: `WING_L/R` stay on the fold only, as on stock aircraft; the fins have no shell of their own.

**Contract (new amendments, numbers for the orchestrator)**

| Point | Change |
|---|---|
| C20 | 71 arguments + 9, 10, 11, 12 = 75 (stage 1), + 15, 16, 17, 18 = 79 (stage 2), + 21 = 80 (stage 3) |
| Checker | exact nodes per argument, angle at each end, side and sense; surfaces neutral at 0; no vertex through the wing over the whole range, combined poses included |
| C40 / C41 | fin light strips ride on 15 to 18 (stage 2) |
| Unchanged | connectors, shells, hose, Lua (stages 1 and 2) |

## 4. What could go wrong

| Risk | Finding |
|---|---|
| Fold with flaps down | Happens after every trap: flaps go from full to up while the fold runs from 0 to 0.27 (about 43 deg). [I] Low risk: panels start 0.7 m outboard of the fold and droop away from the body side. Test the logged pairs, and flaps 1 with fold 0 to 0.3 |
| Refueling store and hose | Real flaps start at y 5.1. The store covers y 3.1 to 3.9, so nothing moves above it. The model's present inboard flap IS above it, one more reason to remove it. Hose clearance (C49) is not affected |
| Lights | Wingtip lights and tip strips sit on the fixed tip: not affected. Fin strips must move with the fins. The real wing light is at y 10.3, not at the tip; leave ours unless asked |
| Hose arguments | None of 42, 43, 44, 72, 900 to 952 is used here |
| Exporter thinning keys | The new motions are straight lines, so dropped middle keys do no harm. They still go through `anim_keys.json` and `edm_restore_keys.py`; `key_table` picks up any numbered action by itself, provided each empty turns on ONE channel. That is why two arguments need two empties |
| UV repack | Every stage changes the mesh, so all three paint schemes and the detail maps are baked again. EDM and textures must ship from the same build. This is the argument for combining stages |
| Fin root look | Highest modeling risk: that blend took three attempts. The fixed fairing must keep it |
| Multiplayer | Not established whether a client sees these arguments without `net_animation` in the Lua. The A-6E lists 11, 12, 15, 16, 17 and its flaps there. Check with a client |
| Folded static | It is posed at export, surfaces neutral. Drooped surfaces like the photo would be a free extra; not needed |
| Client hang | Seen since the first MQ-25 model of 12-16; no link to this geometry work is known |

## 5. Stages and cost

Worker time from this project's record: part round 10 to 20 min, assembly about 20, PC export about 7. It excludes your test flights and waiting for DCS to be closed.

| Stage | Contents | You would see | Work | Hours |
|---|---|---|---|---|
| **1. Wing** | correct panels, inboard flap removed, flaps on 9 / 10, aileron motion on 11 / 12 | flaps down on deck, through the shot, on approach; up while folding | 2 part rounds, checks and contract, assembly, export | about 1.25 |
| **2. Tail** | whole fins on 15 to 18 | fins pitch up after the bow, work on approach, both turn opposite ways for yaw | 2 part rounds (root fairing), checks, assembly, export | about 1.25 |
| **3. Spoilers** | 2 panels per side on 21 | panels rise when the AI slows down | 1 to 2 part rounds, assembly, export | about 1 |
| All together | | | one assembly and one export | about 2.75 |

**Stage 3 condition:** the flight model must set `has_speedbrake = true` and a `cx_brk` value, and that version must be flown again. The real aircraft has the panels, so this would no longer be an invention.

**First: stage 1.** It is the largest visible gain, the game's signal is proven in every run, it needs no Lua change, and it corrects a layout error.

**Test for stage 1:** one carrier launch and trap on the server, watched by a client from the deck. Pass = panels move together, no see-through gap, nothing cuts through the wing at full flap, fold after the trap is clean.

## Not established

1. Which panels act as ailerons, and the true angles of every surface.
2. Fin pivot position.
3. In-flight use of the spoilers, and whether both pairs rise together.
4. True peaks of 11, 12 and 15 to 18 on our type (too few reads).
5. Whether clients see the arguments without `net_animation`.
6. Whether argument 21 moves on our type once `has_speedbrake` is true. Expected from the S-3B, not tested.
7. The panel outline under the inner wing: access panel or small flap.
