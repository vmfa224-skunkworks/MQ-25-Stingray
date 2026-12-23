<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Run 9: carrier control run (AI C-2A Greyhound + stock S-3B Tanker from a CVN-71 deck)

Test server (test server A), no client, 2026-12-23 11:05:53 to 11:36:39 CST (mission time 0 to 1,841 s). Server clock in the log is UTC.
Mission `224_MQ25ServerTest_carrierctl_v0.1.miz` (sha256 de682bf1...), logger `mqscan_v1_chunk.lua` (0286e264...), read only.
Log `runs/run9/run9-serverA-carrierctl.log` (mode 600: it is a full dcs.log), 1 Hz table `run9_1hz.csv`,
outputs `analyze_run9.out` (summary) and `analyze_run9_detail.out` (launch sequence, groove, stations, arrest).
Tags: **[M]** measured in this log, **[I]** inference, **[R]** reference value not measured here.

Conditions [M]: CVN_71 heading 238.6, 12.86 m/s (25.0 kt), no wind: 25 kt over the deck, 0.0 deg off the bow. Server frame mean
16.14 ms (worst ten-second mean 16.18, worst single frame 30.7 ms): same as idle. Heartbeat unbroken.
Deck geometry used for "ramp" and "wire" [R]: MOOSE Airboss `_InitNimitz`: stern at rx -164 m, wires 55 / 67 / 79 / 92 m
forward of the stern, landing area -9.14 deg. rx = metres ahead of the ship's origin, rz = metres to starboard, rs = speed
over the deck. "Height" = the aircraft's own origin height minus its value standing on the deck.

## Answers

| Question | Answer |
|---|---|
| Does a Lua-only community aircraft take a cat shot? | **Yes [M].** C-2A: unfold, flaps, launch bar, taxi onto the catapult, 4.0 s stroke, airborne at t=262.7 s. |
| Does it trap? | **Yes [M].** C-2A: hook down, Case I style pattern, touchdown, arrested in 1.4 s, game LSO mark "WIRE# 1", fold, taxi clear, shutdown. |
| Does the missing "AircraftCarrier With Arresting Gear" category on the C-2A matter? | **No [M]** for an AI start, launch, recovery and wire on CVN_71. It lists "AircraftCarrier" and "... With Catapult" only. |
| Stock S-3B | Launched the same way [M]. **Did not trap: destroyed at t=1717.54, 30 m inside the ramp, still airborne, in a collision with the parked C-2A** (game `hit` events on both aircraft in the same frame) [M]. Its approach up to that point is logged. |

## Launch [M]

| | C-2A (19,307 kg) | S-3B (16,088 kg) |
|---|---|---|
| Spawn spot (rx, rz), heading off the ship | -10.5, 34.0, -90 deg; wings folded (8 = 1, 555 = 1) | -11.0, 34.0 (same spot, after the C-2A left); folded (8 = 1) |
| Engine start / first taxi | 21.2 s / 109 s | 300.3 s (born 240) / about 450 s |
| Wing unfold, argument 8 | 186 to 197 s (10 s, 0.1 per second), stopped short of the catapult at rx 53.9 | 509 to 516 s |
| Flaps (9) | 0 to 1.0 at 197 to 201 s | 0 to 0.655 at 515 to 519 s |
| Launch bar (85) | 0 to 1.0 at 201 to 202 s; 1.0 held; taxi forward 4 m; 0.696 at 219 s, back to 0.90 to 1.0, **0.730 from 227 s to the stroke** | 0 to 1.0 at 523 to 525 s; **0.695 from 552 s**; 0.78 to 0.80 during the stroke |
| `launch_bar_connected_arg_value` in its Lua [R] | 0.745 | 0.87 |
| Wait on the catapult, bar connected | 31 s | 29 s |
| Stroke start (rx, rz) | 58.7, 18.1 | 60.2, 18.0 (same catapult) |
| Stroke | 4.0 s, 103 m, to rx 161 | 4.0 s, 105 m, to rx 164.5 |
| Acceleration | 10.6 m/s2 mean, steady (10.4 to 11.5 between 0.2 s lines) | 10.6 m/s2 mean |
| Speed over the deck at the last deck line / first airborne line | 46.4 / 48.4 m/s | 46.8 / 48.3 m/s |
| Indicated at the first airborne line | 60.6 m/s (118 kt) | 60.5 m/s (118 kt) |
| Bar during the stroke | 0.70 to 0.72, jitters with the nose strut | 0.78 to 0.80 |
| Nose strut (1): parked / on the catapult / in the stroke | 0.556 / 0.524 / 0.64 to 0.89 jitter, then 0.723 | parked not read / 1.000 / 0.97 |
| Bar after the deck | 0.716 to 0 in 1.2 s (S-3B) to 4 s (C-2A) | |
| Lowest point after the bow | 0.1 m below its on-deck height: no sink | 0.04 m below |
| Pitch after the bow | -1.1 at the bow, +4.5 at 1.5 s | +0.6, +4.5 at 1.2 s |
| Gear up | 265 to 270 s | 588 to 597 s |

**The catapult gave both aircraft the same end speed, 48.3 to 48.4 m/s over the deck (94 kt), at 19.3 t and 16.1 t [M].** [I] So the
shot looks like a fixed acceleration over a fixed length, independent of mass and type: with 25 kt over the deck an aircraft leaves
the bow at 118 kt indicated whatever it weighs. FLIGHT-MODEL.md predicts the revised MQ-25 needs 118 kt at 15.8 t and 133 kt at 20 t.

## Recovery pattern [M]

Both flew the game's carrier pattern, not the runway one: a fast descent to about 790 m, hook down there, a level turn downwind at
160 to 230 m with gear and flaps coming down in the turn, then the groove.

| | C-2A (18,815 kg) | S-3B (15,585 kg) |
|---|---|---|
| Hook (25) down | 977 to 980 s, 0 to 1.0 in 3 s, at 322 kt indicated, 788 m, 5.8 km astern | 1364 to 1367 s, 235 kt, 790 m, 3.3 km ahead |
| Gear down | 1205 to 1210 s at 152 kt, 170 m, in a 41 deg banked turn 1.7 km ahead | 1559 to 1573 s at 118 kt, 231 m |
| Flaps full | 1205 to 1210 s | 1530 to 1535 s |
| Speed brake (21) | none | 1.0 at 1272 to 1288 s and 1536 to 1589 s |
| Groove indicated speed | 54.2 to 55.3 m/s (105 to 107 kt) | 44.4 to 45.4 m/s (86 to 88 kt) |
| Same aircraft on the runway, run 7 final / touchdown | 73.6 / 64.1 m/s | 58.9 / 52.0 m/s |
| Groove AoA / pitch | 4.3 to 4.9 / 1.4 to 1.8 deg | 8.5 to 9.9 / 6.1 to 6.9 deg |
| Runway final AoA / pitch, run 7 | -1.1 / -4.1 | -2.5 / -5.5 |
| Sink rate | 2.5 to 3.1 m/s | 2.0 to 2.3 m/s |
| Closure on the ship | 42.0 to 43.1 m/s | 32.1 to 33.1 m/s |
| Path relative to the deck / through the air | 3.4 to 4.2 / 2.6 to 3.2 deg | 3.4 to 4.1 / 2.5 to 2.9 deg |
| Track over the deck | -9.1 deg off the ship's axis | same line (rz equal within 0.2 m at every station) |
| Indicated speed / full-flap stall (Cymax + cy_flap at that mass) | 1.18 to 1.20 | 1.15 to 1.17 |
| Indicated speed / `V_land` | 1.02 to 1.04 | 0.84 to 0.86 |
| Lift needed (weight) vs file line Cya x AoA + cy_flap | 1.52 to 1.58 vs 1.50 to 1.57 | 2.18 to 2.28 vs 2.60 to 2.75 (does not match) |

[I] On the ship the AI flies about 1.15 to 1.20 x full-flap stall, nose up, where on the runway it flew 1.51 to 1.60 x, nose down.
Two aircraft, one pass each. For the revised MQ-25 at 12.5 t (full-flap stall 85 kt) that would be about 98 to 102 kt.

## Stations on final (5 Hz lines) [M]

| Station | C-2A height / pitch / AoA / sink / ias | S-3B height / pitch / AoA / sink / ias |
|---|---|---|
| 300 m astern of the ramp | +21.7 m / 1.7 / 4.3 / 2.5 / 55.2 | +22.9 m / 6.2 / 8.5 / 1.9 / 45.5 |
| 100 m astern | +9.8 / 1.7 / 4.3 / 2.5 / 55.4 | +10.9 / 6.1 / 8.7 / 2.1 / 45.3 |
| Ramp (rx -164) | **+3.84 m** / 1.3 / 4.0 / 2.6 / 55.3 | **+4.53 m** / 6.3 / 8.9 / 2.1 / 45.1 |
| Wire 1 (rx -109) | +0.54 m / 4.9 / 6.9 / 2.0 / 55.2 | not reached |
| Touchdown | rx -97.5 = 66.5 m from the stern, rz -1.5; pitch 5.9, AoA 7.3, sink 1.44 m/s, 55.2 m/s indicated, 43.0 over the deck | - |

Hook-point height = these heights minus the hook point's drop below the wheels at that pitch (model geometry, not in this log).
**Flare: yes [M].** The C-2A held pitch 1.3 to 1.7 to rx -150 (14 m inside the ramp), then pitched 1.3 to 5.8 deg in 1.2 s; sink fell
from 2.71 to 1.48 m/s. The S-3B's pitch began to rise at the same place (6.30 to 6.94 between rx -147 and -135) when it was lost.

## Arrest (C-2A) [M]

- Wheels (struts 4 and 6) loaded in the line at t=1350.90; event RUNWAY_TOUCH 1350.93; LAND 1351.93; LSO mark 1352.26:
  `LSO: GRADE:--- : _FX_ _LOIC_ _LOAR_ _EGTL_ WIRE# 1`.
- Speed over the deck 43.0 to 7.0 m/s in 1.4 s at a constant 26.0 m/s2 (5.2 m/s every 0.2 s line); 35 m from touchdown to 7 m/s; stopped by 1353 s.
- Pitch went from +5.8 to -0.3 deg within one 0.2 s line at touchdown and stayed there (no nose-up after touchdown as the MQ-25 showed in run 8).
- Hook argument 1.0 to 0.449 in the touchdown line, 0 after 0.6 s. Main struts 0.75 then 0.50; nose strut 0.11 then 0.054.
- After the trap: rolled forward at 5 m/s up the landing area; flaps up 1358 to 1363; fold (8) 0 to 1 at 1358 to 1374 **while taxiing**
  (555 in 7 s); turned round at rx +23 and taxied aft down the starboard side at 3 to 6 m/s; stopped at rx -139.1, rz 23.0,
  pointing 145 deg off the bow (nose aft and to starboard); engine shutdown 1459.3 s (108 s after touchdown).

## The S-3B loss [M] and what it means

- t=1717.54: game `hit` on "S-3B Tanker" and on "C2A_Greyhound" in the same frame, `ai abort mission`; S-3B `eject` and `kill` at
  1719.56, `crash` and a `hit` on CVN_71 at 1719.94. The C-2A stayed in the log to the end (no dead event).
- Last S-3B line (1717.50): rx -134.6, rz 4.4, height +2.6 m, 44.9 m/s indicated, sink 2.1, on the same line the C-2A had flown.
- The C-2A was parked 18 m to starboard of that line (origin rx -139.1, rz 23.0). S-3B half span 10.5 m [R].
- [I] The S-3B's right wing met the parked C-2A's tail. This is the game's own choice of parking spot after a trap, on the starboard
  quarter beside the landing area. **A spread MQ-25 is wider (22.9 m, half span 11.45 m) than the S-3B.** Recovering two aircraft in
  a row on this deck needs the second one to come after the first has left that spot, or a narrower first aircraft. For the next
  deck runs I will fly ONE aircraft per recovery unless the remodel session wants this repeated.
- Not answered by this run: an S-3B trap (wire, grade) for comparison. A one-aircraft S-3B run would give it (no restart).

## Logger notes

- Before its start time the delayed aircraft sits at its mission-file position in the sea (3 km astern by t=238); the v1 logger
  labelled that "taxi". Fixed in `mqscan_chunk.lua` v1.1 (not logged until it is on the ship).
- Unknown event ids are logged by name now; none appeared beyond the ones listed above.

## Ground freeze (queue item 4)

Nothing in this run bears on it: no client, and both aircraft are other types. Server frames were flat through taxi, stroke, trap and the collision.
