<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Client hang near V224_MQ25x: cause and shortest test (2026-12-23)

> **Added 2026-12-23 13:10 (from the remodel session, which read Windows' own hang reports on his PC): it is ONE fault.** The hangs of 12-23 12:56, 12-19 17:06
> and 12-16 21:33 all carry the same primary hang signature, `e30d638273df783c43a462baf4503dcc`, across two DCS builds. Every other DCS hang on that PC
> this year has a different one. So the fault has been there since the first MQ-25 of 12-16. What this changes below:
> - Row 2 (12-16, noted there as a "crash") is the same fault as rows 4 and 5. Section 5 question 5 is answered for row 2, not for row 1.
> - Row 3 (12-19 15:48, single player) is NOT among the three reports named, so its link to the others is still an inference.
> - Section 4.1 (look for the Windows report) is done.
> - The mod folder of 4.2 and the missions of 4.3 are built: `flight/hangfix/README.md`. They differ from 4.3: a stock S-3B control mission comes first,
>   the second aircraft starts 90 s after the first instead of after it stops, and there is no script heartbeat.

Investigation only. Nothing applied, no game started. Marks: [M] measured from our files, [D] documented, [R] reported by others, [I] my inference.

## 0. Short answer

- **The cause is not proven.** Best single suspect: the engine/exhaust block (all zeros on a "TurboJet"), about 35 %. It has a real counter-example (the B-2, section 2), so do not treat it as found.
- **Single player shows it.** The 12-19 15:48 hang was a single-player mission, 8 to 9 s after start. The next test does not need the server.
- **Test:** one single-player run of a variant with every plausible Lua fix at once (`V224_MQ25F`, entry already generated in `flight/hangfix/`), with a hang dump armed. If it hangs anyway, the dump names the DLL that is stuck, so the attempt is not wasted.
- **Before that, free:** look on the PC for the Windows hang report of today's freeze (section 4.1).

## 1. What the record really says

| # | When | Mode | Aircraft | Last sign of life | Basis |
|---|---|---|---|---|---|
| 1 | 12-16 19:11 | his PC | Shahed (TurboJet block, old 0.4 model) hitting water | freeze, sim clock stopped | the project log "The freeze bug" |
| 2 | 12-16 21:32 | his PC | V224_MQ25 0.8, runway start | t = 53 s, 83 KIAS on the roll. Noted as a "crash"; may be a different fault (all strokes were 0) | the project log 5i |
| 3 | 12-19 15:48 | **single player** | V224_MQ25 0.19, runway start, plus one airborne | t = 8 s; the next 1 s line is missing. gs = 0 | `ground/logs/pc-hang-...` [M] |
| 4 | 12-19 17:03 | MP client | V224_MQ25 0.19, runway start | last log line 23:03:42.87Z, 5.4 s after spawn, 0.9 s after first motion | client log + `ground/results/L1_server.txt` [M] |
| 5 | 12-23 12:56:00 | MP client, observer | V224_MQ25C, final | video: t = 1234, 65 m above ground | video [M] |

Corrections to what we believed:

1. **"About 1 s after it starts to roll" is only the last log line of #4.** That log's next scheduled line (30 s ping) was not due until 23:04:03.5. Today the picture kept moving 20 s past the last line. So #4 froze somewhere between 5 and about 26 s after spawn. The roll start is not established as the trigger.
2. **#3 did not need a close look.** `check/build.py` puts the player's jet about 50 km from the runway aircraft (30 km north, 40 km west). Unless he pressed F2 in those 8 s (not recorded), the runway MQ-25 was not being drawn in any detail. The other MQ-25 was 7 km ahead of him, airborne, which is a case that has otherwise been fine.
3. **`ModelTimeQuantizer: SAME MODEL TIME` is noise.** It appears 19 and 16 times in two healthy client sessions (hose flights run1, run2), 7 times in #4 and not at all in #3.
4. **DCS skips repeated log lines** ("N duplicate message(s) skipped"), so a quiet log is weak evidence of the time of a hang.
5. At the next ping of today's log (t about 1242) the aircraft was 44 m up, not 19 m.

**Pattern [I]:** every MQ-25 that a client had near the ground, as far as the notes record, ended in a hang: 4 of 4, after 8 s, 5 to 26 s, 53 s, and about 20 s below 120 m. Long airborne sessions (12+ min at 6,000 m; two 10 min hose flights) had none. The varying delay looks less like one event (roll start, a light, a radio call) and more like **something evaluated all the time near the ground that sometimes gets a value it cannot finish with**.

**Video, last second** (`hang_frames/`): camera and aircraft move normally until 28.2 s of the clip, then the picture stops within about two frames. No smoke, dust, vapor, new light, text or missing part. The top red beacon is lit, as it is every second. The sound track is silent, so it says nothing about sound.

**Why the server is immune:** it runs with `--norender`, so it draws nothing and makes no effects or sound. The same aircraft logic runs there without trouble. This points to drawing, effects or sound, not to flight or ground handling.

**Ruled out as the sole cause, if #3 to #5 are one fault:** anything added after 12-19 (wing fold, hook, launch bar, carrier categories, `TurbineBlur` and the turbine switch, baked hose, new gear). The hang is older than all of them. Heat blur is out too: `heatBlr = 0` in the options printed in both 12-19 logs. Gear points and strokes: R4 changed them and #5 still hung in the air.

## 2. Field comparison (structural differences only)

Compared with 13 stock types (data mine), 8 aircraft of the Military Aircraft Mod, and spot checks in the Civil Aircraft Mod.

| Field | Ours | Working aircraft | What a client could do with it [I] | Weight |
|---|---|---|---|---|
| `engines_nozzles.diameter` | 0 | real size on all but two: MQ-9 (0, but **TurboProp**) and **B-2 (0, TurboJet)**; V-22 has 0.01 | size of exhaust, smoke, glow; a step or divisor | high |
| `exhaust_length_ab`, `_K` | 0, 0 | non-zero on all but the B-2 (0, 0) and RQ-1A (`_K` = 0) | length of the exhaust effect | high |
| `smokiness_level` | missing | present on most; missing on MQ-9, RQ-1A, both KC-10 | smoke density; may be read as undefined | medium |
| All of the above with "TurboJet" | yes | **only ours.** The B-2 has the zeros but does give `smokiness_level = 0.1` | | high |
| `fires_pos` | [1], [8], [9] at {0,0,0}, others at made-up points | 11 distinct points, **none at the origin on any type** (RQ-1A has no table) | where fire and smoke attach; direction from the origin has zero length | medium |
| `shape_table_data[1].fire` | missing: in our template it sits inside a Lua comment | present on every type whose shape table we can see | ground fire after a wreck | low here, fix anyway (fits #1) |
| `crew_members` | {} | filled on all but MQ-9 (also {}) and RQ-1A (absent) | pilot bodies, ejection | low |
| `HumanRadio` | missing | present on most; missing on both KC-10 and V-22 | radio call display | low |
| `lights_data` strobes | `natostrobelight`, no range | same style on C-2A and B-2; MQ-9 uses the same nav-light layout | light reach against terrain near the ground | low to medium |
| `lights_data` landing/taxi group | missing | present on most; missing on MQ-9 | nothing to switch on | low |
| `wing_tip_pos` | {-1, 0, 11.45} | at the real tip | vapor origin. The model's tip is at {-1.2, 1.07, 11.5}: ours is 1.07 m too low | low |
| `chaff_flare_dispenser`, `Countermeasures`, `stores_number`, `Failures` | missing | missing on several working types | none | none |
| `brakeshute_name`, `mapclasskey`, `classname`, `vis`, `desrt`, "UAVs", `Categories` | normal | same values on MQ-9 / S-3B | none | none |

No field called `sounderName` exists in any file we have; sound could not be compared. The 15 collision cells and the damage table match by name [M].

## 3. Ranked hypotheses

| Rank | Hypothesis | Odds | Roll / runway | Final at 65 m | For | Against |
|---|---|---|---|---|---|---|
| H1 | **Engine/exhaust effect with zero size** on a TurboJet, made worse near the ground | 35 % | engine running, on the ground | engine at 71 %, low | only type with this exact set; effects do not need a close camera (#3); #1 had it too, and no freeze was seen after v0.22 gave the prop drones a TurboProp block (that version also changed the wreck) | the B-2 mod has the same zeros and we know of no complaint; no document says zero is illegal; the engine also runs at altitude without a hang |
| H2 | **Our EDM file itself**: something our export writes that the renderer handles badly near terrain (bounds, lights, shells) | 17 % | near terrain | near terrain | common to every version; none of the working aircraft share our exporter chain | #3 was 50 km away; airborne views are fine |
| H3 | **Dynamic lights reaching the ground or trees** | 12 % | lights on the ground | 65 m is within reach of a light with no set range | explains "near the ground" directly | C-2A, B-2 and MQ-9 use nearly the same block; #3 was far away |
| H4 | **Tanker/hose simulation** meeting the ground | 12 % | all three were tankers | basket hangs behind | only tankers in #2 to #5 | stock S-3B tanker uses the same fields; hose is stowed; #1 was not a tanker |
| H5 | **Radio/ATC call** for a type with no `HumanRadio` or voice | 6 % | take-off call | landing call | both are ATC moments | an observer seat has no radio; delays do not fit one event |
| H6 | **Not our aircraft**: something on this PC (map, another mod, driver) with any low AI aircraft at Andersen | 12 % | same airfield | same airfield | every MQ-25 case was at Andersen; no stock control was ever run on his client | he flies a lot without this |
| | Something else | 6 % | | | | |

Odds are judgment, not calculation. H1 to H4 share the same server immunity (no drawing or effects). H5 needs the client's sound. H6 is not specific to the client's use of our type.

**Web:** nothing found that documents or reports this hang for `engines_nozzles`, zero diameters or AI mods on approach. Nearest: a [repeatable hang blamed on AI F-14s](https://forum.dcs.world/topic/301206-repeatable-hang), which stopped when the poster swapped the AI type [R, from the search summary; I did not open the thread].

## 4. The test

### 4.1 Free, no game
On the PC, look in `C:\ProgramData\Microsoft\Windows\WER\ReportArchive` and `ReportQueue` for a folder starting `AppHang_DCS.exe` dated 12-23 12:56. `Report.wer` in it holds the hang signature; if a `.dmp` or `.mdmp` is there too, it may already name the stuck module. I have not checked whether it exists.

### 4.2 The variant
Generated and evaluated on the Linux box: `flight/hangfix/entry.lua`. `eval_C.txt` against `eval_F.txt` differs only in the fields below, the names and the texture/livery mounts. Rebuild with `bash flight/hangfix/build_entry.sh`, which runs exactly:

```bash
R=$(cd "$(dirname "$0")/../.." && pwd)
python3 $R/model/remodel/entry_r4.py --test-type V224_MQ25F --shape mq25f --shells --textures --liveries --out $R/flight/hangfix/entry.lua --only \
 'engines_nozzles={{pos={-7.62,0.12,0},elevation=0,diameter=0.9,exhaust_length_ab=8.629,exhaust_length_ab_K=0.76,smokiness_level=0.02,engine_number=1}}' \
 'fires_pos={{-0.5,0.4,0},{-1.0,0.45,3.0},{-1.0,0.45,-3.0},{-1.0,0.5,4.0},{-1.0,0.5,-4.0},{-1.2,0.8,8.0},{-1.2,0.8,-8.0},{-6.5,0.4,0.5},{-6.5,0.4,-0.5},{-7.0,0.4,0.5},{-7.0,0.4,-0.5}}' \
 'crew_members={{ejection_seat_name=0,drop_canopy_name=0,pos={5.8,0.26,0},ejection_order=1}}' \
 'wing_tip_pos={-1.2,1.07,11.5}' \
 'shape_table_data=(function() local s=t.shape_table_data; s[1].fire={300,2}; return s end)()' \
 '+HumanRadio={frequency=127.5,editable=true,minFrequency=100.0,maxFrequency=156.0,modulation=MODULATION_AM}' \
 'lights_data=nil'
```

| Override | Reason |
|---|---|
| `diameter` 0.9, `pos` | our nozzle slot width and exhaust point |
| `exhaust_length_ab` 8.629, `_K` 0.76, `smokiness_level` 0.02 | S-3B / S-3B Tanker / C-17 / F-117 |
| `fires_pos` | 11 distinct points inside our wing, fuselage and engine cells, none at the origin; my placement |
| `crew_members` | one entry in the C-2A's form, placed in the middle of our CREW_1 cell |
| `wing_tip_pos` | the model's real tip (tip light position) |
| `fire` {300, 2} | MQ-9, S-3B |
| `HumanRadio` | the C-2A's block |
| `lights_data` nil | removes H3 for this test. Daytime only; the MQ-25 had no such block before 0.23 |

**Not covered:** H2 (model), H4 (still a tanker) and H6. Removing the tanker role would change the aircraft and its tasking, so it is a later step, not a fix. In all this variant addresses about half of the odds.

**Folder:** copy the `V224_MQ25C` watch folder (`release/out/..._R4_watch.ozp`) as `V224_MQ25F`; replace `entry.lua`; rename `Shapes/mq25c.edm` to `mq25f.edm` (each type needs its own model file) and `Liveries/V224_MQ25C` to `Liveries/V224_MQ25F`. Texture names stay. Needs the owner's word and a row in `PC-INSTALLS.md`.

### 4.3 The run: single player, about 8 minutes
Single player is cheaper than multiplayer: no server or join, a restart takes one step, and it has already shown the hang. It proves slightly less, because #5 was an MP client, so one MP watch follows after a pass.

Mission (not built): Andersen, day, only `V224_MQ25F` as our type, a 1 s script heartbeat (type, height above ground, speed) in dcs.log.
1. t = 0: one MQ-25F in the air about 12 km out on final with a landing waypoint. Watch it in F2 to a full stop.
2. After it stops: a second one from a runway start. Watch it in F2 through roll and take-off.

**Pass:** both finish. That is about 5 minutes near the ground, where earlier cases lasted under a minute. A pass is strong but not proof, because R4 itself has never been watched by a client on the ground.

| Result | Next |
|---|---|
| Pass | One MP watch on the server. If that passes too, ship the whole set: every value is a sensible one. Bisect only if someone wants the exact field |
| Hang, dump taken | Read the stuck thread's module, then pick. No blind second try |
| Hang, no dump | Same mission with (a) a stock S-3B Tanker, which tests H6, then (b) bench type G3 (stock MQ-9 Lua on our model): hang = model, pass = our Lua. G3 is already built and on his PC, with an older model |

### 4.4 Evidence next time
- **ProcDump** (Microsoft Sysinternals). Its `-h` switch writes a dump when a window has not responded for 5 s [D: https://learn.microsoft.com/en-us/sysinternals/downloads/procdump]. Start it in an administrator window **after** the mission has loaded, because loading can look like a hang:
  `procdump -accepteula -mm -h -n 3 -s 5 DCS.exe C:\DCSdumps` (create `C:\DCSdumps` first).
  Small dumps with every thread's stack; several show whether the same place is stuck. Not tried with DCS; whether DCS's protection objects is unknown.
- **By hand:** when it freezes, do not click "Close". Task Manager > Details > DCS.exe > Create memory dump file. This can be tens of GB.
- **`LocalDumps` registry setting: not enough.** Microsoft describes it for crashes and says programs with their own crash reporting are not supported [D: https://learn.microsoft.com/en-us/windows/win32/wer/collecting-user-mode-dumps]. Do not rely on it for a hang.
- **Keep recording video.** It gave the only true freeze time we have.

## 5. Not found out

1. Which code hangs.
2. Whether the B-2 mod is really watched near the ground without trouble. It is the best counter-example to H1, and it is on his PC.
3. Where his camera was in #3, and when exactly #4 froze.
4. Whether a stock tanker survives the same scene on his client: never tried as far as the notes show.
5. Whether #1 and #2 are the same fault as #3 to #5.
6. Sound: no per-type sound definition to compare.
