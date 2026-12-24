<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# AI flight tests on a dedicated server

AI-only missions, a read-only logger that runs inside the mission, and scripts that read the server log. Nobody has to fly.

| File | What |
|---|---|
| `build_carrierctl.py VARIANT` | deck missions (CVN-71, 25 kt over the deck, no wind). Needs pydcs |
| `build_laweights.py VARIANT` | runway missions at Andersen, optional aircraft at altitude |
| `build_refuel.py TYPE` | refueling contact with an AI and a client Hornet |
| `verify_carrierctl.py` | reads a built mission back and checks it |
| `mqscan_chunk.lua` | the logger, newest version; `mqscan_v1*_chunk.lua` = the versions flown |
| `hook/zz_mq25servertest_loader.lua` | server hook that keeps such a mission unpaused and starts the logger. Acts only on missions holding the groups `HOSEGROUNDSCAN1` and `GROUND N` |
| `tests/` | offline mocks for the hook and the logger |
| `hgs.py`, `analyze_*.py` | log reader and analysis; `analyze_ramp_clusters.py` compares the height over the ramp of all arrested landings |

One `dcs.log` holds every mission of a DCS process: cut the run out by its `loadMission` lines first.

| Run | What | Result |
|---|---|---|
| 9 | C-2A (community mod) and stock S-3B from CVN-71 | C-2A cat shot and trap (wire 1). S-3B launched, then hit the parked C-2A on final. Catapult end speed about 48 m/s for both masses |
| 10 | MQ-25 type LA light landing, 250 and 300 KIAS legs | landing in band, both speeds held; heavy landing not reached |
| 11 | R4 on the runway at 13.0 and 15.8 t | all landed. A watching client froze (`../flight/CLIENT-HANG.md`) |
| 12 | R5 on the deck | launch good; first recovery abandoned (30 degree bank limit), second trapped, wire 3 |
| 13 | type H (hang fix, bank 45) on the deck | trapped on the first arrival, wire 4 |
| 14 | type H on the runway; tanker turns against a stock S-3B | landed; both bank 45 degrees at 250 KIAS |
| 15 | type H on the deck: 14.0 t cycle, 15.8 t launch | trapped on the first break, wire 1, low over the ramp; launch sank 0.23 m |
| 16 | type J (speed brake) on the runway; H and S-3B tankers with AI receivers | landed, shorter roll; contact held 163 s; both tankers hold 13 degrees of bank with a receiver |
| 17 | type J on the deck | trapped on the first pass, wire 3 |
| 18 | type K (R6) on the deck, 12.5 t | trapped on the first break, wire 2 |
| 19 | type K, no speed brake: 14.0 t cycle, 15.8 t launch | launches good. **14.0 t did not trap:** pattern too wide, second attempt went below sea level; the log ends before any crash event |
| 20 | type M (R7, speed brake) on the deck, 12.5 t | trapped on the first pass, wire 2, pitch up to 10.9 degrees at touchdown |
| 21 | type M on the deck, 14.0 t | trapped on the first pass, wire 1; game grade C: fast, low at the ramp |
| 22 | type M on the deck, 14.0 t, second time | trapped, wire 1, low at the ramp; flew a 360 first |
| 23 | type M on the deck, 13.0 t | trapped, wire 1, low at the ramp; flew a 360 first |
| 24 | type KJ (R6 model, speed brake) on the deck, 12.5 t | trapped on the first pass, wire 4, high over the ramp |
| 25 | type KJ on the deck, 14.0 t | trapped on the first pass, wire 4, high over the ramp |
| 26 | type K, no speed brake, 14.0 t | trapped after a 360, wire 1. The failure of run 19 did not repeat |
| 27 | type M on the runway; M and S-3B tankers with AI receivers | landed; contact held 163 s (S-3B 148 s); the brake stays in while refueling |
| 28 | type M on the deck, 12.5 t, second time | trapped on the first pass, wire 2 |
| 29 | type KJ on the deck, 12.5 t, second time | trapped on the first pass, wire 3 |

With the speed brake that is 9 landings in 9 carrier patterns (runs 17, 20 to 25, 28, 29); without it 5 in 7 (runs 12, 13, 15, 18, 19, 26).

Runs 5, 7 and 8 were flown earlier by the hose project; their tables are in `../flight/`. Raw logs are not included.

Lessons:
- After a trap the game parks the aircraft beside the landing area. Use one aircraft per recovery.
- The catapult gives about 48 m/s over the deck whatever the mass.
- A delayed-start aircraft on a ship waits at its mission-file position in the sea until its start time.
