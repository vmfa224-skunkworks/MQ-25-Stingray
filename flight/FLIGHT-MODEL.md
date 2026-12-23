<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# MQ-25 flight model: why it did not land, and proposed numbers (2026-12-23)

Nothing that flies was changed. The proposed numbers have flown once (run 8, test server). Tags: **[M]** measured from our logs, **[D]** documented (Eagle Dynamics page or a stock/community file comment), **[C]** commonly reported, **[I]** inference.

## Summary (one screen) - REVISED 2026-12-23 after runs 8, 9, 11 and part of 12

- **The revised numbers land.** The MQ-25 with all of them took off, landed at 109 kt, taxied in and shut down. The one with only `CAS_min` fixed never touched down in 45 minutes.
- **One number change for R4 (after run 9): `flaps_maneuver` 0.5 -> 1.0**, for the catapult. Everything else in `FLIGHT` stays. See section 3C.
- **First deck run (run 12, log not complete): the launch works, the first recovery pass failed.** Probable cause: `bank_angle_max = 30`; test 45 (section 3D).
- **Carrier:** predicted groove 99-103 kt at 12.5 t, nose up; full-fuel launch comfortable at 25 kt only with full flaps.
- **New rule found:** flap lift fades below `V_land`, so do not raise `V_land`.
- **`CAS_min = 600` was not the blocker.** The remaining cause is lift: a 3-degree angle and no flap lift make the AI choose about 236 kt for its approach.
- **Solved: why it slowed at only 0.03 m/s2 in run 5.** The AI was dumping about 5 kg of fuel per second and holding one lift coefficient.
- **The nose-up after touchdown is not a fault in the pitch numbers.** The wing still carries the whole weight at that speed. The C-2A does the same at smaller angles. The roll is normal: 951 m to 22 m/s, against 1,020 m for the C-2A.
- **One small gear problem:** the nose strut stayed unloaded down to taxi speed. R4's corrected gear points and strokes should fix it.
- **Nose-down approach:** it comes from the AI flying fast with a lot of flap lift. It can probably be changed with numbers (section 3B, part 4), but only on a separate test type.
- **The AI's speed formula is still not settled.** With three landing aircraft the best rule fits within about 10%.

## 1. Kinds of flight model, and what AI uses

| Model | What it is | For us |
|---|---|---|
| SFM | Lua tables: lift, drag, thrust against Mach | what our drone has |
| EFM | third-party C++ DLL that supplies forces to DCS's rigid-body engine | player aircraft |
| AFM / PFM | Eagle Dynamics internal | not available |
| GFM | "General Flight Model", announced December 2021 for AI | no modder-facing fields found |

- [D] The [DCS FAQ](https://www.digitalcombatsimulator.com/en/support/faq/general/) says SFM "is still used for AI aircraft". The [2021-12-03 news post](https://www.digitalcombatsimulator.com/en/news/2021-12-03) says SFM was adapted for AI and GFM was planned to follow in 2022.
- [M] Our aircraft obeys our SFM table. Over 48 wings-level samples of the 2026-12-19 runway bench, the lift it needed fits CL = 0.198 + 0.0763 x alpha; the file says 0.2 + 0.08 x alpha. Full-power acceleration matches the thrust and drag tables within about 5%.
- **Sure:** our AI MQ-25 flies its SFM numbers (about 99%). **Fairly sure:** a mod AI aircraft cannot be given an EFM (about 90%; no source says so outright, none shows it done).

## 2. What the fields do

Drag law [D, stock and A-4E-C comments]: `Cx = Cx0 + B*Cy^2 + B4*Cy^4`, plus gear, flap and brake terms.

| Field | Meaning | Basis |
|---|---|---|
| `Cy0`, `Cya` | lift at zero alpha; lift per degree | [D], confirmed [M] |
| `Cx0`, `B`, `B4` | zero-lift drag; polar terms | [D]; Cx0 and B consistent with [M] |
| `Omxmax`, `Aldop`, `Cymax` | max roll rate rad/s; max alpha; max lift | [D] |
| `cx_gear`, `cx_flap`, `cx_brk` | added drag, fully extended | [D] |
| `cy_flap` | added lift, full flaps | [D]. It also lifts the clean `Cymax` cap [M], section 3A |
| `Mzalfa`, `Mzalfadt`, `kjx`, `kjz`, `Czbe` | pitch agility and damping, roll/pitch inertia, yaw | [D]; no change needed |
| `MinRUD`, `MaxRUD` | throttle range | [D]; `MinRUD = 0` in 16 of the 17 community files and in all stock AI types read |
| `Nmg` | idle rpm, % | [D]; idle thrust was practically zero at 60 (S-3B) and 67.5 (C-2A) [M] |
| `dpdh_m` | thrust lost per km of altitude, N | [D] in community files; fits [M] |
| `dcx_eng` | engine drag (the A-4E-C says: when shut down) | [D] |
| `cemax` | fuel rate used only by AI endurance checks, not actual burn | [D] |
| thrust table | Mach, military thrust N, afterburner thrust N | [D] |
| `AOA_take_off` | rotation angle | [D], [M]: the bench rotated to 3.1 deg and held it |
| `V_take_off` | take-off speed for AI | [D]. [M]: **not what it used**: ours says 70 m/s, rotation began near 97, weight came off near 110 |
| `V_land` | landing speed for AI | [D]. Final was 1.39 x it (C-2A) and 1.11 x (S-3B) [M], so it does not set the speed alone |
| `V_opt`, `Vy_max`, `Ny_max`, `bank_angle_max` | AI cruise speed, climb, g, bank limits | [D]; bank seen at 31 deg for 30 [M] |
| `flaps_maneuver` | largest flap setting for take-off and maneuver | [D]; ours is 0 and flaps stayed at 0 on take-off [M] |
| `has_speedbrake` | aircraft has one | [D] |
| `CAS_min` | "minimal IAS in m/s" (A-6E, A-4E-C comments); a comment in the stock MQ-9 file wonders if it is minutes of loiter | [C]. Stock and community values are 20 to 75, so m/s fits |
| `tand_gear_max` | tangent of the maximum nose-wheel angle | [D] |

## 3B. Run 8: the revised numbers landed (added 2026-12-23)

Script `analyze_run8.py`, output `analyze_run8.out`. LA = all revised numbers. LB = the old numbers with only `CAS_min = 45`. Speeds are indicated.

### 1. Prediction against result (LA)

| Item | Predicted | Flown | Verdict |
|---|---|---|---|
| Nose starts up | 104 kt | about 98 kt | held, 6% low |
| Lift-off / climbing | 121-136 kt | first airborne 115, `RUNWAY_TAKEOFF` 128 | held |
| Take-off roll | 632 m calculated, "expect longer" | 596 m | held; my caution was wrong |
| Slow clean speed | none given | 146 kt | - |
| Final slope starts | about 8.2 km, 445 m up | about 8.3 km, 444 m | held |
| Final, stall rule (12.75 t) | 130-138 kt | **125 kt** | missed, 4% below the band |
| Touchdown, stall rule | 116-120 kt | **109 kt** | missed, 6% below the band |
| Final / touchdown, `V_land` band | 113-141 / 100-122 kt | 125 / 109 | held, but the band is wide |
| Final attitude | alpha -1.7, pitch -4.7 | -0.1, -3.1 | missed by 1.6 deg, because it flew slower |
| Slowing, gear and flaps | -1.45 m/s2 | -1.54 | held |
| Slowing, clean | -0.58 m/s2 at zero thrust | -0.45 | about 1.7 kN more thrust than assumed |

**Refit, k = flown / reference speed**

| Rule | Final: C-2A | S-3B | LA | Spread | LB (never landed) |
|---|---|---|---|---|---|
| Full-flap stall | 1.60 | 1.51 | 1.45 | 10.5% | 2.19 |
| Lift of flaps plus `Cy0` only | 1.08 | 1.11 | 1.00 | 10.4% | 0.89 |
| `AOA_take_off` speed, full flaps | 1.50 | 1.39 | 1.29 | 16.6% | **1.32** |
| `V_land` | 1.39 | 1.11 | 1.24 | 25% | 1.73 |

| Rule | Touchdown: C-2A | S-3B | LA | Spread |
|---|---|---|---|---|
| Full-flap stall | 1.39 | 1.34 | 1.26 | 10.5% |
| **0.875 x the final speed** | 0.871 | 0.884 | 0.870 | **1.6%** |

- **Holds well:** touchdown is 0.875 x final.
- **Working band:** final 1.45 to 1.60 x full-flap stall, touchdown 1.26 to 1.39 x. It is a band, not the AI's formula.
- **Only one rule also covers LB within 17%:** the `AOA_take_off` angle plus flap lift. That suggests [I] this angle feeds the approach speed as well as the take-off.
- **Speed scales with the square root of mass** within one aircraft: LB held CL 0.250 on all three slopes. LA's drift agrees.

### 2. The roll-out: normal, with one gear detail

| | C-2A | S-3B | LA |
|---|---|---|---|
| Touchdown, true speed | 64.5 m/s | 52.9 | 56.8 |
| Largest pitch after touchdown | 3.6 deg | 4.7 | 9.9 |
| Lift / weight while the nose was up | 0.96-1.01 | 1.00-1.28 | 0.97-1.26 |
| Nose drops after | 10 s | 4 s | 12 s |
| Slowing, nose up / braking | 0.83 / 4.95 m/s2 | 0.96 / 4.87 | 0.49 / 4.94 |
| Distance to 22 m/s | 1,020 m | 492 m | **951 m** |
| Nose strut compressed when braking | yes | yes | **no, 0 until taxi speed** |

- **Not deliberate aerodynamic braking (85%).** In the first 5 s the pitch overshoots while lift is 1.1 to 1.26 x weight, hence the wheel skip. From +7 s to +11 s pitch rises from 5.4 to 7.6 as speed falls, keeping lift equal to weight. The C-2A does exactly this, from 1.4 to 3.6 deg.
- **Why our angle is larger:** at touchdown LA needs about 3.8 deg to carry its weight; the C-2A needs 1.1 and the S-3B 0.6. They have more flap lift and lift per degree. `Mzalfa` and `kjz` match the S-3B's, so they are not the reason.
- **The 1,259 m figure** includes about 270 m rolling at a steady 20.7 m/s. The comparable figure is 951 m.
- **Gear (75% that this is our geometry):** while braking LA sat 1.1 deg nose-high of its parked attitude with the nose strut unloaded. The controls sat about 0.4 deg high with it compressed. Points on the axles, short strokes and the missing main normal-weight stroke fit that. R4 changes all three.
- **Tail:** clearance is about 16 deg by the photo fit, so 9.9 is safe, with about 6 deg to spare.

**Change nothing in the lift, pitch or drag numbers for this.** Test R4's gear. More `cy_flap` would lower the nose on the runway but worsen the nose-down approach.

### 3. What LB tells us

- **Fuel dump [M]:** 5.2 kg/s, from 12,800 to 10,390 kg (20.4% fuel), at a constant CL of 0.329. Speed fell exactly with the square root of mass.
- **Run 5 did the same [I]:** its speed drop at constant CL means 5.1 kg/s over 443 s. **Correction:** run 5 masses after t = 1140 in section 3 are about 2.2 t too high, and its approach CL was about 0.25, not 0.296. The "never asked to slow" argument in section 3A is withdrawn: the AI was holding a lift coefficient and getting lighter.
- **Why dump [I, 80%]:** its computed landing speed was too high, so it shed weight. Neither control nor LA dumped.
- **The low passes [M]:** LB flew a normal 3.0-degree slope to 12-13 m at 121 m/s, three times, then climbed away at 48 to 54 m/s. **So it can find and fly the final.** Run 5 did not log sea-level height, so "it never left 603 m" in section 3A is not safe either.
- **Why no touchdown [I]:** it arrived at 236 kt. With no gear or flap drag it can lose only 0.45 m/s2 on the slope.

| Suspect | Odds now | Why |
|---|---|---|
| 3-degree angle and no flap lift | 80% | sets the 236 kt that the AI held steadily all the way down |
| No gear or flap drag | 15% | the AI never tried to slow on the slope, so drag was not the first limit; it does worsen the flare |
| `CAS_min` alone | under 2% | fixed on LB, no landing |
| Outside the flight numbers | under 5% | LA has the same model, gear and attributes, and landed |

Angle and flap lift were not separated from each other. That matters only for curiosity: R4 has both.

### 4. Nose-down approach and the carrier (the carrier part is SUPERSEDED by section 3C)

**Judgment (90%):** it follows from the AI's speed choice. On a 3-degree path pitch = alpha - 3. The AI flies 1.45 to 1.6 x stall, where flap lift alone nearly carries the aircraft, so alpha is near or below zero. Any SFM aircraft with strong flap lift will do it. The C-2A (-4.1) and S-3B (-5.5) are worse than ours (-3.1).

**Numbers can probably change it (55%):** move lift from flaps to angle. Proposed test type LC = LA with `cy_flap` 0.50 and `AOA_take_off` 12 deg.

| 12.5 t | LA | LC, if the angle rule holds | LC, if the stall rule holds |
|---|---|---|---|
| Final | 124 kt | 125 kt | 136 kt |
| Alpha / pitch | 0 / -3.0 | +4.1 / **+1.1** | +2.3 / -0.7 |
| Final / full-flap stall | 1.45 | 1.33 | 1.45 |
| Touchdown | 108 kt, 1.26 x stall | 109 kt, 1.16 x | about 118 kt |

`cy_flap` 0.50 is also closer to what physics supports. The risk is a higher nose after touchdown and at take-off (12 deg against 16 of clearance).

**For the carrier:** I would not hold R4 for this. On the runway all three raised the nose to between +0.1 and +5 deg in the last seconds, but whether the AI flares on a carrier is not known. Fly the first trap with the LA numbers and log pitch and hook height at the wires. Try LC only if the hook skips or the nose wheel lands first.

### 5. Recommendation for R4 (`flaps_maneuver` and the stall margins are updated in section 3C)

**Flight numbers: no change.** The gear points, strokes and `tand_gear_max` in `entry_r4.py` are new and have not flown, so R4 needs its own runway landing before any deck.

| Mass | Full-flap stall | Final: LA ratio (band) | Touchdown: LA ratio (band) | Touchdown / stall |
|---|---|---|---|---|
| 10.5 t | 78 kt | 113 (114-125) | 99 (99-109) | 1.26 |
| 12.5 t | 85 | 124 (124-137) | 108 (108-119) | 1.26 |
| 14.0 t | 90 | 131 (131-145) | 114 (114-126) | 1.26 |
| 15.8 t | 96 | 139 (139-154) | 121 (121-134) | 1.26 |

If the speed did **not** scale with mass (125 and 109 kt always), touchdown would be 1.39, 1.27, 1.20 and 1.13 x stall. All four stay above stall either way. LA and LB both support scaling, but only one LA weight has flown.

### 6. Next runs

| Run | Aircraft | Look for | Pass |
|---|---|---|---|
| 1. Light and heavy landing, one mission | LA with 1,700 kg fuel; LA with 6,800 kg, 240 s later | speed against mass; does the heavy one dump fuel; two more roll-outs | light: final 110-128 kt, touchdown 96-112; heavy: 128-156 and 112-136 at its landing mass; pitch under 12 deg; 22 m/s within 1,300 m |
| 2. Tanker check at 6 km | LA, 250 then 300 KIAS | orders are true speed: 250 KIAS is about 176 m/s, 300 about 211 m/s | 250 +-3 kt and +-30 m for 5 min with drogue out; 295 kt or more |
| 3. R4 gear, plus LC if a second slot is free | R4 build; LC | nose strut, parked height, bounce; nose-up approach | lands; nose strut above 0 within 3 s of braking; no fuel dump; LC pitch above -1 deg and touchdown |

A separate roll-out repeat is **not needed**: run 1 gives two. Log fuel every second and arguments 0-6.

## 3C. Carrier (added 2026-12-23, after run 9)

Script `analyze_run9.py` (reader `r9io.py`), output `analyze_run9.out`. One pass per aircraft, 25.0 kt over the deck. Speeds are indicated unless "over the deck".

**Verdicts**
- **Trap: ready on numbers.** About 99-103 kt at 12.5 t, nose up, hook low, clear of the ramp.
- **Launch: one change recommended, `flaps_maneuver` 0.5 -> 1.0.** With half flaps 12.5 t is marginal at 25 kt and full fuel would sink about 11 m. With full flaps full fuel is comfortable.
- **LC is a low-priority curiosity.** The ship approach is already nose up.

### 1. Check of run 9

| Claim | Check |
|---|---|
| Catapult gives both aircraft the same shot | **Confirmed [M]:** 10.53 and 10.51 m/s2, 102-103 m, 48.3-48.4 m/s over the deck at 19.3 and 16.1 t. "Independent of mass" rests on two weights [I] |
| Groove speeds and angles | **Confirmed [M]:** C-2A 106 kt, AoA 4.6, pitch 1.8; S-3B 88 kt, 9.1, 6.5 |
| Ship rule 1.15-1.20 x full-flap stall | **Confirmed as a band:** 1.19 and 1.16. The `AOA_take_off` speed with flaps gives 1.12 and 1.07. Not `V_land`: 1.03 and 0.85 |
| C-2A lift matches its file | **Confirmed:** flap lift 1.00-1.02 over 54-84 m/s, file value 1.0 |
| S-3B lift does not match | **Explained, below** |

**New finding: flap lift fades below `V_land`.** Subtracting `Cya` x alpha from the S-3B's measured lift leaves the flap part:

| IAS (m/s) | 60 | 54.9 | 52.6 | 49.4 | 46.9 | 45.3 | 44.9 | 44.2 |
|---|---|---|---|---|---|---|---|---|
| Measured flap lift | 1.58 | 1.61 | 1.55 | 1.38 | 1.25 | 1.16 | 1.14 | 1.11 |
| `cy_flap` x (V/`V_land`)^2 | 1.60 | 1.60 | 1.59 | 1.40 | 1.26 | 1.18 | 1.16 | 1.12 |

- Below 51 m/s the best fit is exponent 1.9 and reference speed 53.6 m/s (53.1 with exponent 2). `V_land` is 52.8, `CAS_min` 54, `V_take_off` 60. So `V_land` is the likely reference (80%); `CAS_min` fits a little worse.
- The C-2A never flew slower than its `V_land` in the pattern, so it never showed this.
- Run 8 agrees weakly: with the fade, lift/weight on the nose-up roll stays steady at 0.96-0.98 instead of rising.

**What this does to `Cymax + cy_flap`:** the additive reading stands. The S-3B reached CL 2.63 in a turn, far above its clean 1.4, and its limit was not reached. But below `V_land` the limit becomes `Cymax + cy_flap x (V/V_land)^2`. Real full-flap stall is therefore higher at light weights:

| Mass | Stall used so far | With the fade | Runway touchdown / stall (was 1.26) |
|---|---|---|---|
| 10.5 t | 78 kt | 84 kt | 1.18 |
| 12.5 t | 85 | 89 | 1.21 |
| 14.0 t | 90 | 93 | 1.22 |
| 15.8 t | 96 | 97 | 1.24 |

The margins remain sound. **Do not raise `V_land`:** that would take flap lift away.

### 2. Catapult

**What the AI did off the bow [M]:** alpha rose to 3.6 deg (C-2A) and 3.4 deg (S-3B) about 1 s after the bow; pitch peaked at 4.5. Neither needed more. On the runway all types rotated to 7-7.8 deg.
**Assumption [I]:** the AI can use up to `AOA_take_off` = 8 deg. The cautious case is 5 deg.

"Lift = weight" is lift at bow speed. "2 m" is my launch model losing at most 2 m of the 20 m deck height. The model is on the cautious side: S-3B 0.12 m against 0.04 logged, C-2A 1.4 m against 0.10.

**Heaviest launch (kg), alpha 8 deg [cautious 5 deg]**

| Wind over deck | Bow speed | Half flaps, lift = weight | Half flaps, 2 m | **Full flaps, lift = weight** | **Full flaps, 2 m** |
|---|---|---|---|---|---|
| 0 kt | 93 kt | 8,380 [6,640] | 8,150 | 10,840 [9,100] | 11,050 [10,150] |
| 15 | 108 | 11,860 [9,520] | 10,750 [9,500] | 15,760 [13,420] | 15,050 [13,700] |
| **25** | **118** | 14,140 [11,350] | 12,500 [11,050] | **18,780 [15,990]** | **17,600 [16,000]** |
| 30 | 123 | 15,350 [12,320] | 13,450 [11,850] | 20,390 [17,360] | 18,950 [17,200] |

**At 25 kt**

| Mass | Half flaps: alpha needed / sink | Full flaps: alpha needed / sink | Bow speed / stall, half -> full |
|---|---|---|---|
| 12.5 t | 6.2 deg / 2.0 m | 1.2 deg / 0 m | 1.22 -> 1.32 |
| 14.0 t | 7.9 / 4.3 | 2.9 / 0.1 | 1.17 -> 1.26 |
| 15.8 t (full fuel) | **9.8 / 11.1** | **4.8 / 0.7** | 1.10 -> 1.21 |
| 20 t | 14.3 / 69: lost | 9.3 / 8.1 | 0.98 -> 1.09 |

20 t is theory: 9,000 kg plus 6,800 kg of fuel is 15.8 t.

**Why this change:** the C-2A uses 1.0 and showed flaps 1.0 on the shot; the S-3B uses 0.655 and showed 0.655. The field sets the launch flaps directly [M].

| Cost of `flaps_maneuver` 1.0 | Half (flown) | Full (calculated) |
|---|---|---|
| Runway, 13 t: climbing at / roll / climb available | 122 kt / 749 m / 12.3 m/s | 106 kt / 572 m / 9.6 m/s |
| Runway, 15.8 t | 134 kt / 1,168 m / 9.8 m/s | 117 kt / 905 m / 7.3 m/s |
| Climbing speed / stall, 13 t | 1.25 | 1.17 (15.8 t: 1.20) |
| Landing, trap, 250 and 300 KIAS at 6 km | | no change: landing already uses full flaps, and flaps retract after take-off |

It breaks nothing by calculation, but the runway take-off has only flown at 0.5. **R4's runway check must fly the new value before the deck.** Raising `cy_flap` or `Cymax` instead would change the landing that works.

### 3. Trap

Ship rule 1.155 to 1.20 x the plain full-flap stall, air path 2.9 deg, flap fade included.

| Mass | Groove speed | Alpha | Pitch | Over the deck | Speed / real stall | Lift in hand | Bolter climb |
|---|---|---|---|---|---|---|---|
| 10.5 t | 90-94 kt | 8.9-6.9 | +6.0 to +4.0 | 34-36 m/s (66-70 kt) | 1.08-1.12 | 1.23-1.37 g | 13 m/s |
| **12.5 t** | **99-103** | **7.4-5.5** | **+4.5 to +2.6** | **38.5-40.5 (75-79)** | 1.11-1.15 | 1.31-1.44 | 11 |
| 14.0 t | 104-109 | 6.9-5.5 | +4.0 to +2.6 | 41.5-43.6 (81-85) | 1.12-1.16 | 1.34-1.44 | 9 |
| 15.8 t | 111-115 | 6.9-5.5 | +4.0 to +2.6 | 44.9-47.1 (87-92) | 1.14-1.18 | 1.34-1.44 | 8 |

- **Controllable: yes.** The S-3B flew its groove at only 1.05 x its real stall and turned at 32 deg of bank there. We have more margin at every weight.
- **Touchdown speed equals groove speed:** the C-2A flared but did not slow.
- **Highest sensible trap weight: 14.0 t** (5,000 kg of fuel). Lift allows 15.8 t; I stop at 14 t because closing speed then matches what the C-2A's trap proved (43 m/s). First trap at about 12.5 t.

**Hook** (hook point (-6.308, -2.163), wheel plane -1.46, main wheels at X -0.94; struts at parked height)

| Pitch | Hook below the main wheels | Hook above the ramp at +3.84 m |
|---|---|---|
| +2.6 | 0.95 m | 2.85 m |
| +4.5 | 1.12 m | 2.65 m |
| +6.0 | 1.26 m | 2.49 m |
| After a C-2A-type flare (+4.5 more) | 1.36-1.67 m | - |

The hook touches first and clears the ramp by about 2.5 m or more. In the air the struts extend, so the wheels hang 0.1 to 0.25 m lower and the hook lead is that much smaller. After the flare, pitch could reach 7 to 10.5 deg; tail clearance is about 16.

### 4. Effect on the recommendations

- **R4:** one change, `flaps_maneuver` 1.0. Everything else stays.
- **LC:** agreed, low priority. It would matter only for runway looks, and its lower `cy_flap` would cost launch weight.
- The earlier advice to watch for a nose-down trap (section 3B, part 4) is answered: the AI flies the ship nose up.
- **Spacing:** recover one aircraft at a time. The S-3B's loss was a parking collision, not a flight-number fault.

### 5. Pass / fail for the first deck runs (the recovery lines are replaced by section 3D, part 4) (R4, `flaps_maneuver` 1.0, 25 kt over the deck)

Precondition: R4 has taken off from and landed on a runway with these exact numbers.

| Phase | Pass | Fail |
|---|---|---|
| Launch 12.5 t: end speed | 47.5-49.5 m/s over the deck, bow 116-121 kt | under 46 m/s |
| Launch flaps (9) | 1.0 before the stroke | 0.5 or 0 |
| After the bow | lowest point above -1.5 m; alpha up to 6; pitch under 9; climbing within 2 s | sinks over 5 m, or alpha over 10 |
| Pattern | hook (25) down by itself; gear down; flaps 1.0 | hook stays up |
| Groove, 20 to 3 s out | 97-106 kt, alpha 4.5-8.5, pitch +1.5 to +6, sink 2.3-3.3 m/s | over 115 kt, under 93 kt, alpha over 12, or pitch below 0 |
| Ramp | wheels +3.0 to +5.5 m | under +2 m, or a wave-off twice |
| Touchdown | 37.5-42 m/s over the deck, sink under 2.5 m/s, main wheels first | nose first, or hook skips every wire |
| Arrest | any wire; under 7 m/s within 2 s; pitch within 2 deg of parked | bolter twice, or tips |
| After | folds, clears the area, shuts down | stuck |

**Heavy launch, 15.8 t:** same end speed; lowest point above -3 m; alpha up to 8.5; pitch under 11; climbing within 3 s; over 150 kt within 30 s. Fail: sinks over 8 m. If the 12.5 t launch sinks more than 1.5 m, do not fly it.
**If flown with 0.5 for comparison:** expect up to 2 m of sink at 12.5 t. Do not launch above 12.5 t.

Log at 5 Hz from the stroke to 10 s after the bow and for the last 30 s: speed, vertical speed, alpha, pitch, height over the deck, arguments 1, 4, 6, 9, 25, 85; fuel at 1 Hz.

**Odds:** 12.5 t launch flies away 90%; 15.8 t launch 80%; the AI flies a groove inside the band 75%; first-pass wire 60%. The last depends mostly on hook and model parts, not on these numbers.

## 3D. Runs 11 and 12: the carrier pattern (added 2026-12-23)

Script `analyze_run12.py` (reader `r12io.py`), output `analyze_run12.out`. **Run 12 was still flying: the log used ends at t = 1315, with aircraft D 6 km astern on its second pass and DH not yet recovering.**

**Verdict:** the main cause is probably `bank_angle_max = 30` (65%). It makes the turns too wide at the speed the game brings every aircraft to the ship. Smallest change: **45**. A speed brake is the second step, not the first.

### 1. Why the recovery failed

| | C-2A (trapped) | S-3B (flew the groove) | D (failed first pass) |
|---|---|---|---|
| Fastest on the way in | 330 kt | 331 kt | 332 kt |
| Largest bank used | 45 deg | 45 deg | **30 deg** |
| Turn onto the inbound line | 1.9 km radius | not in the window | **4.6 km**, overshot 3.7 km to the right |
| Heading at the ship, off its course | 1 deg | 2 deg | **24 deg to the left** |
| How it lost speed | 224 deg turn at 45 deg of bank, 2.2 km radius, 321 to 220 kt | speed brake, 313 to 244 kt in 10 s, then a circle | straight ahead |
| Speed at the ship before the break | 147 kt | 245 kt | **299 kt** |
| Turn to downwind | 45 deg, 147 to 134 kt, 0.66 km radius | 45 deg, 244 to 118 kt, 0.82 km | 30 deg, 141 to 106 kt, 0.67 km |
| Where that turn began | 1.3 km ahead | 1.35 km ahead | **3.9 km ahead** |
| Downwind, abeam | 1.12 km, 112 kt | 1.27 km, 89 kt | **4.36 km**, 104 kt |

**Speed loss [M], m/s2**

| State | C-2A | S-3B | D |
|---|---|---|---|
| Clean | -1.1 to -1.3 (45 deg bank) | | -1.1 to -1.3 (wings level) |
| Speed brake, clean | none fitted | -3.9 | none fitted |
| Gear and flaps, 247 to 191 kt | | -3.5 (flaps and brake) | **-3.3** |

**Where the 4.36 km came from [M]:** 1.08 km already off to the left at the ship, 2.01 km more flown on the wrong heading while slowing, and 1.28 km for the turn itself. **The turn was the right size. It was 3.1 km too far out.**

**Reading [I]:**
1. **Entry speed is not ours.** All three arrive at 330-332 kt although `V_opt` is 133, 180 and 175 m/s. So `V_opt` is not the cause (90%).
2. **Drag is not the first problem.** D slowed as well as the C-2A when clean, and as well as the S-3B with gear and flaps. The C-2A trapped with no speed brake.
3. **Bank is the clear difference.** A level turn 1.27 km wide needs 115 kt or less at 30 deg, but 152 kt or less at 45 deg. The C-2A began its turn at 147 kt. D waited, wings level, until 141 kt and averaged 115-120 kt in the turn.
4. **The C-2A lost its speed in a turn D cannot make.** At 300 kt, 30 deg gives a turn over 8 km wide.

| Cause | Odds |
|---|---|
| `bank_angle_max` 30 | 65% |
| Too little deceleration (no speed brake) | 15% |
| A one-time bad entry; the second pass may work unchanged | 15% |
| Something else (`Ny_max` is 2.5 on all three, so not that) | 5% |

**Why it raised the flaps [I, 75%]: it gave up that approach.** The flaps came up from 2.56 km astern, after the point where the C-2A (1.95 km) and S-3B (1.80 km) had turned in. From 4.36 km abeam it could not turn onto the groove. It then flew on and came round again. The AoA of 10.3 and 120 kt are simply what gear down without flaps needs; that is safe, but slow to climb.

**The second pass decides a lot.** D is coming in at 245 kt nearly on the centerline, like the S-3B. If it traps unchanged, bank is only a weakness on the first entry. If it again flies straight ahead before turning, bank is confirmed.

### 2. Variants

| Type | Change | Exact list for `entry_r4.py` |
|---|---|---|
| **V224_MQ25E** (first choice) | bank only | `--test-type V224_MQ25E --shape mq25e --only bank_angle_max=45` |
| **V224_MQ25F** (fallback) | bank and speed brake | `--test-type V224_MQ25F --shape mq25f --only bank_angle_max=45 has_speedbrake=true SFM_Data.aerodynamics.cx_brk=0.05` |

Both lists were built into scratch files and compile. Add `--shells` exactly as type D was built.

**Reasons**
- **`bank_angle_max` 45:** the value on both controls. It costs 1.41 g, against `Ny_max` 2.5.
- **`cx_brk` 0.05:** two upper-wing panels of about 0.9 m2 each, raised steeply, give about 2.2 m2 of drag area on 45 m2. **Whether the real MQ-25 has spoilers is unknown.** This is an invention for the AI, and the model would show nothing move.
- **Not `V_opt`:** no effect shown. **Not more gear or flap drag:** it works, and it would change the landing and the catapult launch that have flown.

**Predicted 180 deg break at 12.26 t** (the model gives the S-3B 1.31 km; it flew 1.4)

| Turn begins at | D, 30 deg | E, 45 deg | F, 45 deg and brake |
|---|---|---|---|
| 147 kt | 1.19 km wide | 0.77 | 0.71 |
| **245 kt** | **2.22 km**, ends 104 kt | **1.76 km**, ends 130 kt | **1.37 km**, ends 106 kt |
| 294 kt | 2.68 km | 2.21 km | 1.65 km |

E is still wider than the controls if it breaks at 245 kt. It works best if the AI loses speed in a steep turn first, as the C-2A did. That is why F exists.

**Check against what has flown**

| Flown | E (bank 45) | F (adds the brake) |
|---|---|---|
| Runway take-off, catapult | no change expected: wings level, brake shut | same |
| Runway pattern and landing | tighter turns; final unchanged. Slow clean speed 149 kt at 12.5 t against a 130 kt stall in a 45 deg turn | **may change:** the AI can use the brake on descent and approach, so it must be re-flown |
| 250 / 300 KIAS at 6 km | level flight unchanged. At 14 t a 45 deg turn at 300 kt needs about 17.3 of 18.5 kN | slowing from 300 to 250 will be faster |
| Refueling | **turns may be steeper.** A stock S-3B tanker, same 45 limit, stayed under 34 deg 95% of the time in one recording, with a maximum of 45 | same |
| Heavy, 15.8 t | gear-and-flap stall in a 45 deg turn is 114 kt, downwind about 117 kt: thin if it holds 45 deg that slow | same |

The controls had already rolled out by 118-134 kt and used only about 32 deg in the last turn.

**Odds of a good first-pass pattern:** D again 20%, E 55%, F 70%.

### 3. What CH's landing tells us: nothing to use yet

| Landing | Take-off flaps | Final / stall | Touchdown / final |
|---|---|---|---|
| LA run 8 | 0.5 | 1.448 | 0.871 |
| LA run 10, light | 0.5 | 1.425 | 0.869 |
| C run 11 | 1.0 | 1.428 | 0.871 |
| C run 11, 15.5 t | 1.0 | 1.429 | 0.871 |
| **CH run 11** | 0.5 | **1.520** | 0.870 |

- **It is not simply the take-off flap setting.** LA had 0.5 twice and flew like C. CH is the odd one out, 6% fast, and I cannot say why from one landing.
- **Nose-up touchdown follows speed, not the flap field.** All used full flaps to land. At 107 kt C needs 4.3 deg to carry its weight; at 114 kt CH needs 2.4.
- **Keep 1.0.** It is the consistent setting, and the catapult needs it.
- **A better rule for our aircraft:** four of five landings flew final at **1.43-1.45 x** full-flap stall and touched down at 0.87 x that.
- R4's gear did what was hoped: the nose strut loads during braking.

### 4. Pass / fail for the recovery (replaces the pattern and groove lines in section 3C, part 5)

One aircraft per recovery. The deck landing area must be clear and nothing parked beside it.

| Phase | Pass | Fail |
|---|---|---|
| Inbound | bank reaches 40-45 deg in the big turns; within 500 m of the ship's centerline by 4 km astern | bank stays at 30; more than 1 km off the line |
| Crossing the ship before the break | within 300 m of the centerline, heading within 5 deg, 140-250 kt | over 270 kt, or more than 10 deg off |
| Break | starts within 2 km ahead of the ship | wings level past 3 km ahead |
| Slowing with gear and flaps | over 3 m/s2 between 250 and 190 kt | under 2 |
| Downwind abeam | **1.0-1.8 km**, 100-112 kt, 165-190 m, AoA 3.5-6 | over 2.5 km |
| Flaps on downwind | stay at 1.0 | go to 0: approach given up |
| Turn in | starts 1.5-2.5 km astern, bank 28-35 deg, AoA under 10 | none by 3 km astern |
| Groove | 97-106 kt, AoA 4.5-8.5, pitch +1.5 to +6, sink 2.3-3.3 m/s | over 115 or under 93 kt, AoA over 12 |
| Passes | traps on the first or second | none after three |

### 5. Order of flying

1. **Let run 12 finish.** Read D's second pass before building anything.
2. **E, one aircraft, deck.** If it traps, fly E once on the runway and once as a tanker in a turn with a receiver-safe bank check (under 35 deg).
3. **F only if E fails** with the bank at 45 and the turn still too wide.

## 3A. Run 7: two controls that landed (added 2026-12-23)

> Partly superseded by section 3B: the MQ-25 suspect odds, the "never asked to slow" argument and the two-aircraft fit.

Script `analyze_run7.py`, output `analyze_run7.out`. Speeds are indicated (IAS), m/s. Fuel was logged, so mass is measured here.

| Aircraft | Leg | IAS | Mass (kg) | CL | alpha from file | alpha logged | Path (deg) | Gear / flap |
|---|---|---|---|---|---|---|---|---|
| C-2A | route, 400 km/h ordered | 102.5 | 19,032 | 0.446 | 3.8 | 3.9 | 0 | up / 0 |
| C-2A | slow, clean, descending | 82.4 | 18,991 | 0.689 | 5.9 | 5.7 | -7.4 | extending / 0 |
| C-2A | final | 73.6 | 18,935 | 0.858 | -1.2 | -1.1 | -3.0 | down / 1 |
| S-3B | route, 400 km/h ordered | 102.5 | 15,865 | 0.435 | 3.7 | 3.7 | 0 | up / 0 |
| S-3B | level at 1,290 m, clean | 66.2 | 15,806 | 1.038 | 8.9 | 8.7 | 0 | up / 0 |
| S-3B | descending, clean, unsteady | 71.6 | 15,771 | 0.886 | 7.6 | 7.7 | -9.2 | up / 0 |
| S-3B | final | 58.9 | 15,743 | 1.307 | -2.5 | -2.5 | -3.0 | down / 1 |

Correction to the quick summary: 101 to 102 m/s is not a landing-pattern speed, it is the ordered 400 km/h route speed. The S-3B also sped up to 114 m/s between its slow level leg and its descent.

**Take-off**

| Aircraft | Speed where lift = weight at `AOA_take_off`, with take-off flaps | Nose starts up | Climbing (over 1 m/s up) | `V_take_off` |
|---|---|---|---|---|
| C-2A | 49.5 | about 45 (0.90 x) | 59.1 (1.20 x) | 53 |
| S-3B | 48.3 | about 45 (0.93 x) | 55.2 (1.14 x) | 60 |
| MQ-25 | 103 | about 97 (0.94 x) | 110 to 112 (1.07 x) | 70 |

Rotation follows `AOA_take_off` and flap lift on all three. `V_take_off` does not predict it.

**Touchdown:** C-2A 64.1 at 18,910 kg, alpha and pitch 2.5; S-3B 52.0 at 15,725 kg, 5.4. Both are 0.87 to 0.88 x their final speed.

**Deceleration (including the height term), m/s2**

| | Measured | File drag, zero thrust |
|---|---|---|
| C-2A clean, level | -0.59 | -0.59 |
| C-2A gear and flaps | -1.33 | -1.38 |
| S-3B gear and flaps | -1.46 | -1.42 |
| S-3B clean, turning | -1.86 | -0.70 (extra drag; probably its speed brake, not logged) |
| **MQ-25 slowing leg, clean, level** | **-0.03** | **-0.78** |

So idle thrust is practically zero with `MinRUD = 0`, and gear and flap drag act as written. The C-2A has no speed brake and landed.

**Flap lift: settled.** Near lift-off with flaps, actual lift (weight times load factor) matches `Cya*alpha + cy_flap*flap` within 0.04: C-2A 1.64 against 1.65 at alpha 5.5; S-3B 1.89 against 1.90 at alpha 7.3. Both are far above their clean `Cymax` (1.2 and 1.4). So `cy_flap` adds at constant angle and the clean `Cymax` is not a hard cap with flaps down. That the new limit is exactly `Cymax + cy_flap` is still [I]; neither aircraft reached it.

### The rule search

k = flown speed / reference speed. A rule must give the same k for each aircraft.

| Stage | Candidate | C-2A | S-3B | MQ-25 | Spread |
|---|---|---|---|---|---|
| Slow clean | full-flap stall | 1.79 | 1.84 | 2.01 | 12.5% |
| | speed at `AOA_take_off`, clean | 1.17 | 1.03 | 1.22 | 18% |
| | `V_land` | 1.55 | 1.36 | 1.76 | 30% |
| | clean stall | 1.32 | 1.26 | 2.01 | 60% |
| Final | **full-flap stall** | **1.60** | **1.51** | never flown | **5.7%** |
| | speed at `AOA_take_off`, full flaps | 1.50 | 1.39 | | 7.8% |
| | clean stall | 1.18 | 1.03 | | 14% |
| | `V_land` x sqrt(mass/M_nominal) | 1.51 | 1.23 | | 22% |
| | `V_land` | 1.39 | 1.11 | | 25% |
| | `CAS_min` | 1.71 | 1.09 | | 57% |
| Touchdown | **full-flap stall** | **1.39** | **1.34** | none | **4.1%** |
| | speed at `AOA_take_off`, full flaps | 1.31 | 1.23 | | 6% |
| | `V_land` | 1.21 | 0.99 | | 23% |

All 22 candidates are in the output file. Fixed target angle of attack or pitch also fails: final alpha is -1.1 and -2.5, pitch -4.1 and -5.5.

- **Slow clean speed:** no rule fits. The MQ-25 value is an outlier under every sensible one.
- **Final and touchdown:** full-flap stall is best, but it rests on **two** aircraft and leaves 4 to 6% unexplained. Treat it as an empirical band, not the game's formula.
- **Final speed is a held indicated speed.** It did not fall as fuel burned.
- **Descent start: consistent.** First descent from about 1,300 m; level near 600 m above sea level; final from 443 m (C-2A) and 445 m (S-3B) above the runway, 8.2 to 8.3 km out, on a 3.0-degree path. The MQ-25 reached the same level and never left it.
- **Both rules in the first version are dead.** 2.0 x clean stall and 1.22 x `AOA_take_off` speed do not reproduce the controls.

### What most likely stopped the MQ-25 (SUPERSEDED by section 3B, part 3)

[M] In the landing phase the controls cut to idle and slowed hard. The MQ-25 could have slowed at 0.78 m/s2 and was never asked to; it only drifted down at 0.03. [I] So something kept the AI from commanding a lower speed, and the AI appears not to start the final slope until the speed is near target.

| Suspect in our file | Odds | For | Against |
|---|---|---|---|
| `CAS_min = 600` | 35% | the only speed field of a different kind: the controls flew above theirs (43, 54), ours can never be met | it did not force full throttle, and the route was flown at 111 |
| `AOA_take_off` 3 deg with no flap lift | 30% | the AI uses this angle for take-off; it makes every lift-based speed high | does not explain the lack of slowing |
| No gear or flap drag | 20% | at idle on the slope it reaches 109 m/s at 15 m, against a rule target of 95 | it did not slow in level flight either, where it could |
| Outside these numbers (`UAVs` attribute, gear geometry, other) | 15% | not tested | |

These are judgments, not calculations.

## 3. First verdict, from run 5 alone (SUPERSEDED 2026-12-23 by section 3A, kept for the record)

> What changed: "it was never forced to that speed by drag" still stands. The claim that the AI *computed* the speed from a lift coefficient is withdrawn: a simply held indicated speed fits as well, and neither proposed rule fits the controls. The "95% sure" no longer applies.

**Verdict: (b), it chose the speed. About 95% sure for the pattern speed. (a) is false as a general statement but true where it matters: it could not have slowed to landing speed on a normal final.** Script `analyze_log.py`, output `analyze_log.out`.

Mass is integrated from the fuel burn on the bench (0.86 kg/s near full power). The run did not log fuel, so mass is +-150 kg [I].

| t (s) | Leg | V (m/s) | Altitude (m) | Mass (kg) | CL | alpha (deg) | Drag = thrust needed (kN) | Max thrust (kN) |
|---|---|---|---|---|---|---|---|---|
| 560 | route, 400 km/h ordered | 111.1 | 1,700 | 12,889 | 0.439 | 3.0 | 8.6 | 33.4 |
| 1200 | slowing leg, start | 123.5 | 1,201 | 12,744 | 0.334 | 1.7 | 9.9 | 34.2 |
| 1560 | slowing leg, end | 113.8 | 1,203 | 12,659 | 0.391 | 2.4 | 8.9 | 34.6 |
| 1598 | landing logic takes over | 130.5 | 1,182 | 12,650 | 0.297 | 1.2 | 10.7 | 34.0 |
| 1700 | pattern, clean | 126.9 | 603 | 12,623 | 0.296 | 1.2 | 10.7 | 35.7 |
| 1850 | flaps and gear down | 126.7 | 603 | 12,582 | 0.296 | 1.2 | 10.6 | 35.7 |
| 2170 | second try, flaps and gear | 126.2 | 603 | 12,497 | 0.296 | 1.2 | 10.6 | 35.7 |

Evidence for (b):
1. **Constant lift coefficient.** Between t = 1595 and 2170 s, CL stays 0.2956 to 0.2968 while altitude falls from 1,191 to 603 m and mass drops. That is a constant equivalent airspeed, 239.5 kt, easing to 238.3 kt as fuel burns: a speed computed from lift and weight.
2. **It accelerated into it**: 113.1 to 130.6 m/s in 10 s at t = 1583.
3. **The slowing leg was commanded, not drag-limited.** 0.026 to 0.029 m/s2, slightly *increasing* over 440 s. Zero thrust would give 0.78 m/s2, about 28 times more. A fixed throttle would give a decay halving every 83 s. Neither fits.
4. **It can lose energy.** At the level-off (t = 493 to 501) thrust minus drag was -0.47 m/s2; in descents -0.43 to about -1.3 (the larger values are over land, so terrain affects them).

What rule sets the speed? Two fit equally well and this log cannot separate them [I]: 2.0 x stall speed on `Cymax`, or 1.22 x the speed where lift equals weight at `AOA_take_off`. The take-off supports the second kind of rule: the AI rotated near the speed its 3-degree angle needs (103 m/s predicted, rotation from 97, off the wheels 110 on the bench and 112 in run 5), not at `V_take_off`.

**Where (a) bites** (calculation, `propose.out`): idle thrust zero, gear and flaps down, 3-degree path from 415 m above the field at 126.7 m/s:

| | Speed at 15 m above the field | |
|---|---|---|
| Present numbers | 110 m/s = 213 kt | needs about 29 nm of glide path to reach 70 m/s |
| Proposed numbers | reaches 60 m/s = 117 kt while still 204 m up | then holds it with thrust |

Even at 70 m/s the present aircraft needs only about 1.0 kN on the glide path, practically idle, so speed control is poor.

**Not explained by the log:** the aircraft stayed level at 603 m with gear and flaps down and then cleaned up. No logged value shows a go-around reason.

### 3b. Community aircraft that do land

Source: Civil Aircraft Mod (CAM) and Military Aircraft Mod (MAM) files from the owner's PC, read as text. Real approach speeds are **typical values from general knowledge, not looked up**, except the E-2C (103 kt, [FAS](https://man.fas.org/dod-101/sys/ac/e-2.htm)).

| Type | `V_land` kt | Real approach kt (typical) | AoA_to deg | flaps_man | cx_gear | cx_flap | cy_flap | cx_brk | brake flag | `V_land`/Vs, flap lift added |
|---|---|---|---|---|---|---|---|---|---|---|
| A320 | 135 | 135-140 | 10 | 0.5 | 0.015 | 0.05 | 1 | 0.06 | no | 1.07 |
| A330 | 135 | 135-140 | 9 | 0.5 | 0.015 | 0.05 | 1 | 0.06 | no | 1.06 |
| A380 | 140 | 138-145 | 8 | 0.5 | 0.015 | 0.05 | 1 | 0.06 | no | 1.07 |
| B727 | 127 | 125-140 | 9 | 0.5 | 0.015 | 0.05 | 1 | 0.06 | no | 0.93 |
| B737 | 145 | 130-145 | 9 | 0.5 | 0.015 | 0.05 | 1 | 0.06 | no | 1.06 |
| B747 | 145 | 145-155 | 10 | 0.5 | 0.015 | 0.05 | 1 | 0.06 | no | 1.03 |
| B757 | 135 | 130-137 | 7 | 0.5 | 0.015 | 0.05 | 1 | 0.06 | no | 1.08 |
| DC-10 | 140 | 138-150 | 10 | 0.5 | 0.015 | 0.05 | 1 | 0.06 | no | 1.02 |
| Cessna 210 | 74 | 65-80 | 10 | 0.5 | 0.028 | 0.095 | 0.45 | 0.06 | no | 1.45 |
| A400M | 119 | 115-130 | 9.7 | 0.5 | 0.015 | 0.08 | 1 | 0.06 | no | 1.05 |
| B-2 | 152 | about 140 | 8 | 1 | 0.015 | 0.04 | 0.8 | 0.0275 | yes | 0.97 |
| **C-2A** | **103** | about 105 | 8 | 1 | 0.015 | 0.05 | 1 | 0.06 | no | 1.06 |
| C-5 | 119 | 130-140 | 8 | 0.5 | 0.015 | 0.05 | 1 | 0.06 | no | 0.92 |
| KC-10 | 119 | 140-150 | 9.7 | 0.5 | 0.015 | 0.08 | 1.6 | 0.06 | no | 1.31 |
| P-3C | 119 | 120-135 | 9.7 | 0.5 | 0.015 | 0.08 | 1 | 0.06 | no | 1.00 |
| V-22 | 138 | n/a | 9.2 | 1 | 0.027 | 0.06 | 0.4 | 0.06 | no | 1.22 |
| **MQ-25 now** | **136** | not published | **3** | **0** | **0** | **0** | **0** | **0** | no | 1.15 (at 12.5 t) |

Last column: at `M_nominal`, stall computed with `Cymax + cy_flap`. A second KC-10 file (`KC_10_Extender_D`) has the same landing fields.

- Every one has nonzero gear drag, flap drag, flap lift and brake drag, and a take-off angle of 7 to 10 degrees. We have none of these.
- `V_land` is simply the real approach speed; most sit at 1.0 to 1.1 x a stall speed that **includes** flap lift. With `Cymax` alone most would be landing below stall. That is the reason to think flap lift raises the limit [I].
- Idle is `MinRUD = 0` with a high idle rpm (54 to 68). The Cessna is the exception.
- A speed brake is not needed: only the B-2 declares one.
- Many of these values are plainly shared templates (the C-2A's SFM block is labeled "E2C" in the file). They show what works, not what is right for each type. The newer CAM files on [GitHub](https://github.com/hawaiianryan808/Civil-Aircraft-Mod) use individual values: B737 `cx_gear` 0.017, `cx_flap` 0.075, `cy_flap` 0.95; flap lift 0.5 to 0.95 across the types read.
- I found nothing their authors wrote about AI approach speed. I also found no AI landing by a tanker in the four local flight recordings I read, so this could not be measured there. **Run 7 has since supplied it (section 3A).**

**C-2A, carrier-specific fields:** `LandRWCategories` and `TakeOffRWCategories` (plain carrier, catapult and ski-jump; it does **not** list the arresting-gear category the S-3B lists), `wing_type = FOLDED_WING`, `launch_bar_connected_arg_value = 0.745`, `mechanimations` for FoldableWings (arg 8 plus its own 555) and LaunchBar (arg 85), `tand_gear_max = 3.73`, strokes nose -0.18 / -0.10 and main -0.24 / -0.12 (reversal / normal weight). No hook field and no `net_animation`. This agrees with SCOPE-CARRIER.md, and it sets the main normal-weight stroke we leave out. MOOSE's Airboss documentation lists the MAM C-2A as carrier-capable [C]. A forum fix for it circling on deck was a corrected main gear position, relevant to our own wrong gear points.

## 4. Real MQ-25 data

| Item | Value | Status |
|---|---|---|
| Length / span / folded span | 51 ft / 75 ft / 31.3 ft (15.5 / 22.9 / 9.54 m) | published: [Boeing](https://www.boeing.com/defense/mq25), [Navy](https://www.navy.mil/Resources/Fact-Files/Display-FactFiles/Article/2160662/mq-25a-stingray/) |
| Engine | AE 3007N, more than 10,000 lbf (44 kN) | published; [one site](https://www.naval-technology.com/?p=58785) says 8,000+ |
| Fuel delivered | goal 15,000 lb at 500 nm; 16,000 lb or more in the acquisition report | published, via [Wikipedia](https://en.wikipedia.org/wiki/Boeing_MQ-25_Stingray) |
| Maximum weight | about 44,000 to 44,500 lb (20.0 to 20.2 t) | secondary sites, unverified |
| Empty weight | about 14,000 lb (6.4 t) | aggregator sites, unverified. We use 9.0 t |
| Maximum speed | about Mach 0.6 / 335 kt | aggregator estimates |
| First refueling | June 2021, about 10,000 ft; no airspeed published | [NAVAIR](https://www.navair.navy.mil/news/Fueling-Future-MQ-25-first-conduct-unmanned-aerial-tanking/Fri-06042021-0828) |
| Wing area | **not published**. Photo planform gives about 27 m2 exposed, about 36 m2 with the part through the body | our estimate, +-10% |
| Approach speed, flaps, spoilers | **not published**. No spoilers visible in our reference photos; I found no source for them | - |

The Navy's environmental assessments may hold weights or speeds; both PDFs refused download (HTTP 403).

## 5. Proposed numbers (flown in run 8; for R4 only `flaps_maneuver` changes, to 1.0, see 3C; first version in `FLIGHT-MODEL_v1_superseded.md`)

Coefficients use the mod's 45 m2 reference area. It is larger than the estimated real wing (36 m2), so it stands for wing plus lifting body.

| Field | Now | First version | **Revised** | Derivation |
|---|---|---|---|---|
| `cy_flap` | 0 | 0.65 | **0.90** | calibrated: chosen so the AI's 1.55 x stall habit gives a believable final. Physics alone supports about 0.65 |
| `Cymax` | 1.2 | 1.35 | **1.40** | clean section about 1.5 plus body lift; upper end of the estimate |
| `V_land` | 70 | 60 | **52 (101 kt)** | near the E-2C's 103 kt; 1.18 x full-flap stall at 12.5 t; keeps the `V_land` reading in the same speed band |
| `CAS_min` | 600 | 50 | **45** | about full-flap stall; below every speed the AI should fly |
| `V_take_off` | 70 | 65 | **60** | 1.1 x half-flap stall at 15.8 t |
| `cx_gear` | 0 | 0.020 | 0.020 | gear drag area about 0.9 m2; textbook increment |
| `cx_flap` | 0 | 0.060 | 0.060 | textbook landing-flap increment |
| `Cya` | 0.08 | 0.09 | 0.09 | lifting line 0.077 plus V-tail 0.012 |
| `AOA_take_off` | 3 deg | 8 deg | 8 deg | half of the 16-degree tail clearance |
| `flaps_maneuver` | 0 | 0.5 | 0.5 | half flaps for take-off |
| `Nmg` | 40 | 60 | 60 | typical core idle; no flight effect expected |

Unchanged: thrust table, `MinRUD`, `dpdh_m`, `Cx0`, `B`, `B4`, `Cy0`, masses, `Vy_max`, `V_opt`, no speed brake.

**Honest note on `cy_flap`:** full-flap maximum lift becomes 2.30 on 45 m2, or about 2.9 on the real wing. That is optimistic for the real aircraft. It is there because the AI flies about 1.55 x stall where a Navy crew would fly about 1.2 to 1.3.

**Predicted landing speeds (kt, sea level) - SUPERSEDED by the run 8 table in section 3B, part 5; kept to compare**

| Mass | Full-flap stall | Final (1.51-1.60 x stall) | Final alpha / pitch | Thrust on final | Touchdown (1.34-1.39 x) | Worst case: touchdown at 0.985 x `V_land` |
|---|---|---|---|---|---|---|
| 10.5 t (light) | 78 | 118-125 | -1.7 / -4.7 deg | 9.6 kN | 105-109 | 1.27 x stall |
| 12.5 t (test) | 85 | 129-137 | -1.7 / -4.7 | 11.4 kN | 115-119 | 1.16 |
| 14.0 t | 90 | 137-145 | -1.7 / -4.7 | 12.8 kN | 121-126 | 1.10 |
| 15.8 t (full fuel) | 96 | 145-154 | -1.7 / -4.7 | 14.4 kN | 129-134 | 1.04, thin |

If the AI scales from `V_land` instead, final is 113 to 141 kt and touchdown 100 to 122 kt at any mass. The nose-low final matches both controls (pitch -4.1 and -5.5), which flared before touchdown. For the carrier, recover at 12.5 t or less.

| Other checks | Now | Revised |
|---|---|---|
| Stall clean, 12.5 t | 118 kt | 110 kt |
| Take-off at 13 t: nose up / climbing | 183 / 213-239 kt (measured 189 / 213-218) | 104 / 121-136 kt |
| Calculated roll to lift = weight, 13 / 15.8 t | 2,034 / 3,158 m | 632 / 979 m; expect longer, since the controls climbed at 1.14-1.20 x that speed |
| Slowing from 245 kt on the final slope at idle | 109 m/s at 15 m: too fast | at final speed after 37 s, 266 m up |
| Level, 245 to 120 kt, gear and flaps, idle | 99 s | 32 s |
| Go-around climb at `V_land`, 12.5 t | - | 10.9 m/s |
| Catapult end speed, 15.8 / 20 t | 146 / 165 kt | 118 / 133 kt |
| Top level speed at 6 km, 14 t | 317 KEAS | same |
| 300 kt at 6 km, 14 t | 16.2 of 18.5 kN | same |
| 250 kt at 6 km, 14 t | alpha 1.3, 11.8 of 19.5 kN | alpha 1.1, same thrust |

## 6. How to apply it (diff = the set flown in run 8; for R4 change `flaps_maneuver` to 1.0)

Per-type overrides with the old values as defaults. I applied this to scratch copies of `entry.lua` and compared every declared type: of 15, only `V224_MQ25` changed, and only in the fields above. Also saved as `proposed_mq25.diff.txt`. **Not applied.**

```diff
--- a/mod/V224_Drones/entry.lua
+++ b/mod/V224_Drones/entry.lua
@@ -77,6 +77,6 @@
 		M_empty = d.m_empty, M_nominal = d.m_nominal, M_max = d.m_max, M_fuel_max = d.fuel,
-		H_max = d.h_max, average_fuel_consumption = d.fuel_rate, CAS_min = 600,
-		V_opt = d.v_opt, V_take_off = d.v_to or 30, V_land = d.v_to or 30,
+		H_max = d.h_max, average_fuel_consumption = d.fuel_rate, CAS_min = d.cas_min or 600,
+		V_opt = d.v_opt, V_take_off = d.v_to or 30, V_land = d.v_land or d.v_to or 30,
 		V_max_sea_level = d.v_max, V_max_h = d.v_max, Vy_max = d.vy or 10, Mach_max = d.mach_max,
-		Ny_min = -1, Ny_max = d.ny or 2.5, Ny_max_e = 2, AOA_take_off = 3 / 57.3, bank_angle_max = d.bank or 30,
+		Ny_min = -1, Ny_max = d.ny or 2.5, Ny_max_e = 2, AOA_take_off = d.aoa_to or 3 / 57.3, bank_angle_max = d.bank or 30,
 
@@ -93,3 +93,3 @@
 		thrust_sum_max = d.thrust_kg, thrust_sum_ab = d.thrust_kg,
-		length = d.length, height = d.height, flaps_maneuver = 0, range = d.range,
+		length = d.length, height = d.height, flaps_maneuver = d.flaps_maneuver or 0, range = d.range,
 		RCS = d.rcs, IR_emission_coeff = d.ir, IR_emission_coeff_ab = 0,
@@ -113,6 +113,6 @@
 				Cy0 = d.cy0 or 0.2, Mzalfa = 6.6, Mzalfadt = 1, kjx = 2.85, kjz = 0.00125, Czbe = -0.012,
-				cx_gear = 0, cx_flap = 0, cy_flap = 0, cx_brk = 0,
+				cx_gear = d.cx_gear or 0, cx_flap = d.cx_flap or 0, cy_flap = d.cy_flap or 0, cx_brk = d.cx_brk or 0,
 				table_data = d.drag_rise and (function()   -- MQ-25 0.22: clean jet, Cx0 flat to ~M0.7 (default doubles by M0.6)
 					local t = {}
-					for _, r in ipairs(d.drag_rise) do t[#t + 1] = {r[1], d.cx0 * r[2], 0.08, d.b, 0.0001, 1, 20, 1.2} end
+					for _, r in ipairs(d.drag_rise) do t[#t + 1] = {r[1], d.cx0 * r[2], d.cya or 0.08, d.b, 0.0001, 1, 20, d.cymax or 1.2} end
 					return t
@@ -127,3 +127,3 @@
 			engine = prop_engine(d) or {
-				Nmg = 40, MinRUD = 0, MaxRUD = 1, MaksRUD = 1, ForsRUD = 1,
+				Nmg = d.nmg or 40, MinRUD = 0, MaxRUD = 1, MaksRUD = 1, ForsRUD = 1,
 				type = "TurboJet", hMaxEng = d.h_max / 1000 + 1, dcx_eng = 0.005,
@@ -246,3 +246,6 @@
 	-- No published MQ-25 top speed: v_max/mach_max are our estimate (~300 KIAS at 6 km is reachable on these numbers).
-	v_opt = 175, v_max = 900 / 3.6, mach_max = 0.78, vy = 15, bank = 30, v_to = 70,
+	v_opt = 175, v_max = 900 / 3.6, mach_max = 0.78, vy = 15, bank = 30, v_to = 60,
+	-- landing and carrier numbers (flight/FLIGHT-MODEL.md): speeds m/s, coefficients on the 45 m2 reference area
+	v_land = 52, cas_min = 45, aoa_to = math.rad(8), flaps_maneuver = 0.5,
+	cx_gear = 0.020, cx_flap = 0.060, cy_flap = 0.90, cya = 0.09, cymax = 1.40, nmg = 60,
 	wing_area = 45.0, span = 22.9, length = 15.5, height = 3.0, range = 1500, rcs = 3.0, ir = 0.4,
```

The R3 package carries its own patched `entry.lua` (wing fold), so the same edit must be merged there.

## 7. Test plan (FLOWN as run 8; next runs are in section 3B, part 6)

Run 7 proved the mission, the server, the logger and Lua-only AI landings. Hand this to the session that owns the test type.

**One run, two aircraft, same mission and logger as run 7:**

| Unit | Type | Purpose |
|---|---|---|
| GROUND N | MQ-25 with **all** revised numbers | does it land? |
| GROUND S, 240 s later | MQ-25 as today with **only `CAS_min = 45`** | is `CAS_min` the blocker? |

Fuel 4,000 kg each. Each type needs its own copy of the EDM file (DCS keys aircraft data on the shape file). Server only, no client. Also log argument 21. If only one aircraft is possible, fly GROUND N.

| Phase (GROUND N) | Pass | Fail |
|---|---|---|
| Take-off | climbing by 121-136 kt, roll under 1,200 m, pitch under 12 deg | over 150 kt or tail strike |
| Slowing | idle decelerations over 0.5 m/s2 seen before the final slope | drifts at 0.03 again |
| Level near 600 m | gear and flaps down, slows below 140 kt | still over 200 kt |
| Final | 3-degree path starts about 8 km out; 113-141 kt, alpha -4 to +4 | level pass and go-around |
| Touchdown | 100-122 kt, sink under 3 m/s, pitch above 0 | nose gear first, or bounce back into the air |
| Rollout, taxi | shuts down at parking | stuck |

Reading it: both land = `CAS_min` was the blocker, keep the rest for realism. Only N lands = lift, angle or drag. Neither lands = the cause is outside the flight numbers; next compare the `UAVs` attribute and gear fields with the S-3B. Final speed also tests the stall rule on a third aircraft: 129-137 kt expected at 12.5 t.

**After a landing:** one tanker check (6 km, 250 then 300 kt) and one landing at full fuel.

## 8. Needed besides flight numbers (details in `model/remodel/SCOPE-CARRIER.md`)

- Stage 0: gear points at the tire contact, the missing `main_gear_amortizer_normal_weight_stroke`, and the client freeze on ground roll.
- Longer strut strokes for a deck landing (section D, stages 2 and 3).
- `LandRWCategories` / `TakeOffRWCategories`; launch bar, hook, their connectors and damage cells; `tand_gear_max` 3.73.
- Wing fold: built in R3, unflown.
- Its suggested `V_land` of about 62 m/s is now replaced by 52 (section 5).

## Could not find out (updated 2026-12-23)

- The AI's exact speed formula; whether the angle or the flap lift mattered more.
- The precise lift limit with full flaps.
- Real approach speed, wing area, empty weight, flap and spoiler layout.
- ED forum threads and the modders' guide (HTTP 403): only search summaries were seen, so no forum quote is used as proof.

## Files

`analyze_run12.py/.out`, `r12io.py`, `analyze_run9.py/.out`, `r9io.py`, `analyze_run8.py/.out`, `run8_1hz.csv`, `run8_5hz.csv`, `analyze_run7.py/.out`, `run7_1hz.csv`, `analyze_log.py/.out`, `run5_1hz.csv`, `propose.py/.out`, `community_table.py`, `ai_landings.py`, `proposed_mq25.diff.txt`, the `*_superseded*` files, `community_mods_from_pc/`, `ext/` (public files from GitHub: CAM, A-4E-C, and stock values from the dcs-lua-datamine project, used for field meaning and scale only).
