<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Hang test: is it our MQ-25 that freezes your DCS?

Steps 1 and 2 are two short single-player missions at Andersen, same flights in both: one aircraft lands, a second one takes off 90 seconds later.
You sit in a parked Hornet with the engines off. About 8 minutes each.

| Order | Mission | Aircraft | Question |
|---|---|---|---|
| 1st | `224_HangTest_A_control.miz` | two normal DCS S-3B Tankers, nothing of ours | Does your DCS freeze even without our aircraft? |
| 2nd | `224_HangTest_B_mq25f.miz` | two `V224_MQ25F` = our MQ-25 with every likely fix in it | Do the fixes stop the freeze? |

## R7 watch: the moving control surfaces (for 0.32)

Aircraft `V224_MQ25M` (already on your PC). Nobody has seen these surfaces move in the game yet, so you are the first. Three missions, any order; A shows the most.

| Mission | What | Until it has folded | Until it has parked |
|---|---|---|---|
| `224_R7Watch_A_runway_mq25m.miz` | taxi, take-off, short pattern, landing at Andersen | about 15 min | about 21 min |
| `224_R7Watch_T_mq25m.miz` | only the landing on the carrier | about 5 min | about 7 min |
| `224_R7Watch_L_mq25m.miz` | the catapult shot, then a runway landing at Andersen | about 19 min | about 25 min |

- **Keep DCS in a window, not minimized. Press F2 at the start.** In T do it at once: it is over the ship after a minute.
- No recording needed: the missions write a log every second, and five times a second at take-off and landing. A video is welcome.
- A message tells you when it has landed and folded (you can quit then), and again when it has shut down.
- If DCS freezes, close it and do not start it again until we have copied `Saved Games\DCS\Logs\dcs.log`.

**Please look at:**
- **Tail fins:** they swing with the nose wheel in taxi turns, and move with pitch and roll in the air.
- **Flaps:** down after the wings unfold, up after take-off, down again for landing.
- **Ailerons:** in the turns. Small movements.
- **Spoilers** on top of the wing: up once in the pattern while it slows, then up just before touchdown and through the roll-out.
- **On the carrier:** the hook hangs about half a meter below the wheels now; hook bay doors; launch bar head on the shuttle; a spinning disc on the refueling store with the gear down.

**Remove:** delete `224_R7Watch_*.miz`.

## Trap watch: only the landing on the carrier

`224_DeckWatch_T_mq25f.miz`, aircraft `V224_MQ25F` (already on your PC). One MQ-25 starts in the air 8 km behind CVN-71 and lands on it. About 7 minutes.
Start your video first, then fly and press F2 at once: it is over the ship after a minute.

| Time | What you should see |
|---|---|
| early | Belly doors open, hook comes down |
| 1:20 | Turns left over the ship, gear and flaps come down |
| 2:45 | Flies back past the ship on its left side |
| 2:55 | Starts the turn in |
| 4:15 | Lined up behind the ship |
| **4:50** | **Catches the wire** |
| 4:55 to 5:20 | Wings fold |
| 6:20 | Parks at the back of the deck; engine off at 6:50 |

The times come from the pass on our server that caught wire 3. **Starting in the air like this has not been tried yet.** It may come in fast and wide, as our server saw on a first try.
Then it goes around and tries again by itself: add about 6 minutes for each try.

## Deck watch: the launch from the carrier

One MQ-25 is shot off CVN-71 and then flies to Andersen and lands on the runway. It does not try to land on the ship. You sit in your parked Hornet and watch with F2. About 26 minutes; the launch is over after 4.

| Order | Mission | Aircraft |
|---|---|---|
| 1st | `224_DeckWatch_L_mq25f.miz` | `V224_MQ25F`: ran without a freeze on your PC in mission B. Its lights are off |
| 2nd | `224_DeckWatch_L_mq25g.miz` | `V224_MQ25G`: lights on. Fly mission C2 with it first, because it has not been tested for the freeze |

| Time | What you should see |
|---|---|
| 0:23 / 0:55 | Engine start / it starts to taxi |
| 2:18 | Wings unfold (9 seconds), then the flaps come down |
| 2:32 | Launch bar goes down |
| 2:48 | Moves onto the catapult; the nose squats at about 3:00 |
| **3:28** | **The shot**, 4 seconds |
| 3:35 | Gear comes up |
| about 17:30 | Lands at Andersen (estimate) |
| about 18:30 | Folds its wings while it taxis in; engine off at about 25:00 (estimates) |

The deck times were measured on our server today with the same model.

### NOT TO FLY YET: `224_DeckWatch_F_`, `_G_`, `_H_` and `_J_`
These four fly the whole trip: launch, a long pattern, then the landing on the ship. On our server the first try to land failed and the second caught the wire, 26 minutes in. Use the trap watch above instead.

H and J are the next tries. Both have the fixes and the lights. Our server flies them first.
- `V224_MQ25H` may bank up to 45 degrees instead of 30, so it can turn tighter around the ship.
- `V224_MQ25J` is H with a speed brake. Nothing on the model moves for it.

**Install:** the missions go into `Missions`; the two aircraft folders are the ones from the hang test. **Remove:** delete `224_DeckWatch_*.miz`.

## Step 3: the lights back on. Mission C2, runs by itself

A and B ran without a freeze, so the fixes very likely work. In B the MQ-25 had its lights switched off in the files. This puts them back.

- **Mission `224_HangTest_C2_mq25g.miz`, aircraft `V224_MQ25G`.** About 14 minutes. **No video needed:** it writes everything to the DCS log every second.
- Load it, get into the Hornet and **press F2 once at the start**, so that the camera is on the first MQ-25. Then you can look away.
- Leave DCS running **in a window. Do NOT minimize it:** a minimized DCS stops drawing, and then the test proves nothing.
  If your DCS runs in full screen, switching to another program can minimize it: turn full screen off first.
- If you pass by after about 11 minutes, press F2 once more to put the camera on the second MQ-25. Not required, but it makes the test stronger.
- **Finished:** a message appears on the screen for 30 seconds, at about 14 minutes: "Hang test C2 finished: no freeze. You can quit."
- **Frozen:** close DCS and tell us. **Do not start DCS again before we have copied `Saved Games\DCS\Logs\dcs.log`**, because the next start begins a new log.
- **C2 is fine:** the fix set is complete. **C2 freezes:** the lights are the likely cause.

(`224_HangTest_C_mq25g.miz` is the same mission without the log. Use C2.)

What you should see, in order (times are estimates from our server run):

| About | What |
|---|---|
| 3 min | The first MQ-25 lands. Nothing else is on the runway this time |
| 4 to 5 min | It turns off the runway and folds its wings while it taxis |
| 11 min | It parks and shuts down |
| 11 to 12 min | The second one, on its way out from parking spot 01 since about 8 min, unfolds its wings near the runway |
| 12 to 13 min | It takes off straight ahead |

- If you do watch: stay with the first one until it shuts down, then press F2 to the second one.
- If the first one circles before it lands, everything it does comes a few minutes later. That is fine.
- `224_HangTest_B2_mq25f.miz` is the same show with the lights off (`V224_MQ25F`). Only needed if C2 freezes.

**Install:** folder `V224_MQ25G` beside `V224_MQ25F`, the mission beside the others, DCS closed. `V224_MQ25F` can stay.
**Remove:** delete `V224_MQ25G` from `Mods\aircraft` and `224_HangTest_C2_mq25g.miz` (and `C`, `B2`) from `Missions`, DCS closed.

## Put it on the PC (DCS closed)
- Folder `V224_MQ25F` goes into `%USERPROFILE%\Saved Games\DCS\Mods\aircraft\` (or unpack `V224_MQ25F.zip` there).
- Both `.miz` files go into `%USERPROFILE%\Saved Games\DCS\Missions\`.
- Your other MQ-25 mods can stay.

## Fly it
1. Start DCS and your video recording. Load mission A and get into the Hornet.
2. Press F2 until you see the S-3B in the air. Stay close and watch it until it stops on the runway or taxis off.
3. Press F2 again for the one that took off. Then quit the mission.
4. Restart DCS, then do the same with mission B.

If the landing aircraft circles once before it lands, that is fine. Keep watching.

## What the result means
| Result | Meaning |
|---|---|
| A freezes | It is not our aircraft alone. Something else on the PC or at Andersen does it. Stop there and tell us; B can wait. |
| A is fine, B freezes | It is our aircraft, and these fixes were not enough. Next suspect: the 3D model file or the tanker part. |
| Both are fine | Good sign, not proof. The next step is watching it once on the server. |

## If it freezes (optional, but it can name the guilty part)
Once, beforehand: get ProcDump from Microsoft Sysinternals and make the folder `C:\DCSdumps`.
After each mission has loaded, open a Command Prompt **as administrator** where `procdump.exe` is and run:

    procdump -accepteula -mm -h -n 3 -s 5 DCS.exe C:\DCSdumps

- When DCS freezes, **do not click Close** until ProcDump says it has written its dumps. Then keep the files and the video.
- We have not tried ProcDump with DCS. If DCS objects to it, fly without it.

## Remove it (DCS closed)
Delete the folder `V224_MQ25F` from `Mods\aircraft` and the two `224_HangTest_*.miz` files from `Missions`.
