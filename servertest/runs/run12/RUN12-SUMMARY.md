<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Run 12: R5 MQ-25 on the deck (V224_MQ25D launch + trap, V224_MQ25DH launch only)

Test server B, no client needed, 2026-12-23 13:13:18 to 13:43:12 CST (mission time 0 to 1,790 s). Mission
`224_MQ25ServerTest_r5deck_v0.1.miz`, logger `mqscan_v1.2_chunk.lua`, CVN_71, 25.0 kt over the deck, no wind.
Files here: `run12-serverB-r5deck.log` (mode 600), `run12_1hz.csv`, `analyze_run12.out`, `analyze_run12_detail.out` (launch
sequence, pattern, groove, stations with hook-point height, arrest, parking), `analyze_run12_args.out` (draw arguments by state
and the full 0..1023 reads). Everything below is measured unless marked [I] = inference.

## Result

| Step | D (12.5 t, take-off flaps 1.0) | DH (12.5 t, flaps 0.5), launch only |
|---|---|---|
| Parked on deck | folded (8 = 1), struts 0.667 x3, spot rx -10.5 rz 34.0 | same spot after D left |
| Unfold | 8: 1 -> 0, t=137-146 | 383-392 |
| Launch bar 85 | 0 -> 1.0 (151-154), 1.0 for 13 s, 0.800 for 6 s, 0.729 to the stroke, 0 in 2.4 s after the bow | same shape |
| Cat stroke | 4.0 s, 101 m, 10.7 m/s2; 47.9 m/s over the deck, 117 kt at the first airborne line | 4.0 s, 108 m; 48.4 m/s, 118 kt |
| Off the bow | no sink (+0.0 m), pitch to 4.5 | sank 0.65 m at +0.8 s, pitch to 8.8, climbing from +1.0 s |
| Hook 25 | down by itself entering the pattern: 0, 0.28, 0.78, 1.00 at 1 s steps (0.5 per second) | - |
| First recovery attempt | crossed the ship at 294 kt, bank never above 30.1, turned downwind 4.2 km ahead, downwind 4,361 m abeam at 104 kt; flaps raised on downwind at t=1117; flew 10.5 km astern, gear up, back at 245 kt | - |
| Second attempt | 245 kt up the wake, break 1.2 km ahead (bank 30.2), downwind 2,592 m abeam at 100 kt, AoA 6.6 | - |
| Groove | 51.39 m/s (99.9 kt), AoA 6.6, pitch 3.6 to 3.8, sink 2.5 to 2.8 m/s, closure 39.2 m/s, 3.7 to 4.0 deg to the deck, 1.186 x full-flap stall | - |
| Ramp | wheels +4.80 m, hook point +3.95 m above the deck, pitch 3.9 | - |
| Touchdown | t=1587.27, 88.2 m from the stern, pitch 8.5 to 8.8 with the mains at 0.056, +1.0 deg 0.2 s later | - |
| Wire / grade | `LSO: GRADE:--- : _FX_ _EGTL_ WIRE# 3` | - |
| Arrest | 38.5 -> 4.9 m/s in 1.2 s at 28.0 m/s2 | - |
| After | fold 8: 0 -> 1 in 20 s while taxiing; parked rx -140.1 rz 23.7, 151 deg off the bow (the C-2A's spot of run 9); shutdown t=1705 | orbiting 38 km away |

[I] The first attempt failed on the entry (too fast, 30 deg bank limit), not on the hook, the groove or the deck. The remodel
session's flight worker puts it on `bank_angle_max = 30`; run 13 flies the same aircraft with 45.

## Draw arguments, for a turbine that keeps turning with the gear down (remodel session's question)

- 41 is the only clock: with the gear up it steps 0.2 per second and wraps (0.068, 0.268, ... 0.868); with the gear down in the air
  it does not move (constant in all 470 gear-down lines).
- **No argument cycles (wraps) with the gear down in the air.** Two full reads of 0..1023 five seconds apart on approach (t=1001 and
  1008.5) moved only: 11, 12, 15, 16, 17, 18 (control surfaces), 79, 306, 307 (slow), and 280, 338, 339, 340, 341.
- 280, 338/339 (equal), 340/341 (equal, one tenth of 338) move every second in the air in both gear states, wandering inside a band
  (gear down: 280 0.61 to 1.00, 338 0.60 to 1.03, 340 0.060 to 0.103; gear up: 280 0.08 to 1.00, 338 0 to 1.57). They do not wrap.
- On the deck or runway rolling: 76, 77 and 101..110 change (wheels); 280 and 338..341 rise from 0 once the engine runs.
- Struts: 1, 4, 6 read 0.000 whenever airborne with the gear down (runs 11 and 12, every line) and exceed 0.05 only with weight on
  the wheels (first contact line 0.056). So "gear down and struts unloaded" does identify "flying with the gear down".

## Owner on the server

13:37:34 to 13:39:11.6 CST (mission t 1454 to 1551.5), observer seat. His PC has no D / DH, so the game drew its stand-in (he saw
Su-27s, per the remodel session). No hang: Windows on his PC recorded none after the 12:56:19 one. He left 36 s before the trap.
