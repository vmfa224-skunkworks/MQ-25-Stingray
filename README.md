<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# MQ-25 Stingray for DCS World: scripted model, flight model work and test tools

An AI-only MQ-25 Stingray tanker for DCS World, built entirely by script: the airframe, gear, hook bay, refueling store,
paint and lights are Python code that runs in Blender. There is no hand-made mesh. The repository also holds the aircraft
definition generator (Lua), the flight-model measurements behind its numbers, and the tools that tested it in the game.

![Parked](docs/img/parked_front.jpg)
![On approach: gear, flaps and hook down](docs/img/approach.jpg)
![Wings folded](docs/img/folded.jpg)
![Spoilers up on the roll-out](docs/img/spoilers.jpg)

*Rendered from the exported model of the released version, with the livery the mod ships.*

## Download and install

**Released: 1.0** (`V224_MQ-25_Stingray_v1.0`, build round R8). Get it from the
[Releases page](https://github.com/vmfa224-skunkworks/MQ-25-Stingray/releases/latest). It is version 0.33 with new names: same model, same flight definition.
This repository is the source; you do not need it to fly.

**If you have one of our packages with TEST in its name, uninstall it in Open Mod Manager first, then install this one.** Only one may be enabled.

- **Open Mod Manager:** put the `.ozp` file into the library of a channel that points at your `Saved Games\DCS` folder and install it.
- **By hand:** an `.ozp` file is a zip file. Unzip it and copy the folder `Mods/aircraft/V224_MQ25` into `Saved Games\DCS\Mods\aircraft\`.
- Close DCS before you install, and start it again after.
- **The server and every player need the same version.**

In the Mission Editor the aircraft is under USA, type name `V224_MQ25`. It is AI only.

## What it does

- Tanker for probe-and-drogue receivers, one hose from the store under the left wing. The normal DCS hose and basket.
- Takes off from and lands on runways. Works a carrier: catapult launch, arrested landing.
- Folding wings, arresting hook in a belly bay with doors, launch bar, gear with doors, steering and moving struts.
- Moving flaps, ailerons, spoilers and all-moving tail fins (pitch and yaw). Speed brake: the spoilers.
- Turbine on the refueling store that spins in the air. Navigation, strobe and formation lights.
- Three liveries. An extra static object with folded wings (Static > Structures).

## What has been tested

All of it by day, with test builds of this model. "Speed brake" marks the flight definition that 1.0 has; it came with 0.32.

| Test | Result | Flown with |
|---|---|---|
| Arrested landing, AI, dedicated server | with the speed brake: **8 landings in 8 carrier patterns** at 12.2 to 13.7 t (wire 1 three times, wires 2 and 4 twice each, wire 3 once) | R5, R6 and R7 models |
| | without it: 5 landings in 7 patterns | R5 and R6 models. This is why 0.32 got the speed brake |
| Catapult launch, AI, dedicated server | good up to 15.8 t (full fuel) | full fuel: before the speed brake; 12.5 to 14.0 t also with it |
| Runway take-off and landing, AI, dedicated server | landings at 10.5 to 15.5 t | before the speed brake; at 13 t also with it |
| Refueling, AI Hornet, 6,000 m, 250 knots | contact held for 163 s | with the speed brake (R7 model) and without |
| Level flight at 250 and 300 knots, 6,000 m | speed held | early test type |
| Watched by a player in single player | runway, catapult launch and arrested landing; no freeze | builds up to 0.32 |

**Not tested yet:** the exact files of 1.0 in the game (the R8 model differs from the R7 model only in the tail fins and one stencil), a player plugging in, watched by a player
in multiplayer, at night, and arrested landings above 14 t.

## Known issues

- On the carrier, recover at 14 t or less. Several landings came in low at the ramp and took wire 1; about 12.5 t leaves more margin.
- The open hook bay doors come close to the deck at a nose-high touchdown (about 9 cm by calculation).
- With a receiver connected, the game itself holds the tanker to about 13 degrees of bank. Alone it banks up to 45.
- After an arrested landing the game parks the aircraft beside the landing area. Use one aircraft per recovery.
- The outer wing's damage cells do not move with the flaps and spoilers. There are no levels of detail.
- The store hangs further forward and outboard than on the real aircraft, and the landing gear does not stand exactly where the real one does (`CONTRACT.md`, "kept").
- Versions before 0.30 could freeze a player's DCS when an MQ-25 was near the ground. Do not use them.

## What is in the tree

| Folder | Contents |
|---|---|
| `model/remodel/` | the current airframe: `layout.py` (all shared numbers), `rlib.py` (mesh library), `part_*.py`, the stages, `check_*.py`, `edm_*.py` (repairs after export), the chain scripts of round R8 (`pc_push_r8.sh`, `pc_build_mq25_r8.ps1`, `post_r8.sh`), notes and briefs. The chain scripts of earlier rounds are not kept here, although the notes name them. Start with `PARTS.md`, `CONTRACT.md`, `NOTES-assembly.md` |
| `model/remodel/entry_r4.py`, `eval_entry.py`, `build_mq25_r_ozp.py`, `release_text.py` | aircraft definition generator, evaluator, packer, texts of the packages |
| `model/remodel/part_wing_tail.py` | chooses the wing and tail: `part_wing_tail_cs.py` with `layout_cs.py` and `part_tail_cs.py` (moving surfaces, R8, the released one) or `part_wing_tail_r5.py` (fixed surfaces) |
| `model/decals/` | insignia, tail art, NAVY title, placement of the old airframe |
| `model/remodel/ref/` | measurements from photographs, camera fits, links to the photographs (not the pictures) |
| `model/` | the first, simple airframe (0.1x to 0.35) and the shared stages |
| `mod/V224_Drones/entry.lua` | the definition template the generator starts from, cut down to the MQ-25 |
| `flight/` | `FLIGHT-MODEL.md` (how the AI flies and which numbers matter), analysis scripts, tables; `CLIENT-HANG.md` and `hangfix/` (a client freeze and its fix) |
| `servertest/` | AI-only test missions (builders), in-mission logger, analysis, per-run tables |
| `release/` | packer of the older test packages |
| `docs/` | project log, remodel brief, review notes, meaning of the test type names |

## Building

### Needed, not included

| What | Used for | Where |
|---|---|---|
| Blender 4.5 LTS on Windows | export build | blender.org |
| Eagle Dynamics' Blender EDM exporter add-on | writing `.edm` | Eagle Dynamics |
| `texconv` | PNG to DDS | Microsoft DirectXTex |
| DCS World | running it | Eagle Dynamics |
| Python 3 with NumPy and Pillow; `luac5.1` | checks, textures, packer | |
| pydcs | mission builders | pypi.org |
| **`add_drogue.py`, `edm_restore_keys38.py`, `check_chain38.py`, `hose_bake.json`** | hose and drogue stage, its key repair, its check, its data | **not released** (another project, see `NOTICE.md`) |
| **`edmread.py`** | reading `.edm` back in every check of an exported file | **not released yet**. Put its folder in `EDMREAD_DIR` |
| Stencil font | markings | see "Markings" |

### What works from this tree alone

Blender 5.2 or 4.5, any system. First make the generated pictures (see "Markings"), then, with `OUT` as a new folder:

```sh
cd model/remodel
export MQ25_ROUND=R8      # moving surfaces, as released. Without it you get the older fixed wing
blender -b --python-exit-code 1 -P build_mq25_r.py -- --out OUT
blender -b OUT/mq25.blend --python-exit-code 1 -P uv_r.py -- --out OUT --size 2048
blender -b OUT/mq25.blend --python-exit-code 1 -P livery_r.py -- --out OUT --size 2048 --art ../decals
blender -b OUT/mq25.blend --python-exit-code 1 -P detail_r.py -- --out OUT --size 2048
blender -b OUT/mq25.blend -P render_r.py -- --out OUT/renders --png OUT/mq25_navy_tps.png --views front34,side_left,underside
```

This gives the painted airframe without hose, drogue and lights. The Lua side also runs alone:
`python3 model/remodel/entry_r4.py --test-type NAME --shape SHAPE --shells --round R8 --out entry.lua`.
(`eval_entry.py --prove` compares with earlier built packages and stops without them.)

### Markings

**The stencils you build from this tree do not look like those of the released mod.** The released package has its stencils painted in with the USN Stencil font. That font is
free for personal use only, so the font file and the stencil pictures made with it are not here. The scripts use Stardos Stencil in its place.
Put `StardosStencil-Bold.ttf` (Google Fonts, SIL Open Font License) in `model/decals/fonts/`, or set `NAVY_FONT` to a font file you may use, then:

```sh
cd model
mkdir -p out && python3 fakelight_texture.py out/v224_fakelight.png
python3 drogue_texture.py remodel/old/mq25_drogue.png
python3 make_navy_decals.py decals/navy_tps
python3 make_intake_ramp.py decals/navy_tps/mq25_intake_ramp.png
python3 remodel/make_hook_stencil.py && cp remodel/mq25_hook_stencil_dark.png decals/
```

The insignia, the tail art and the NAVY title of the test livery are in `model/decals/`.

### The full chain (R8)

Written for a Linux machine that drives a Windows machine over ssh. It needs the hose files listed above:

1. `BUILD_HOST=user@windows-pc HOSE_BAKE=/path/hose_bake.json ./pc_push_r8.sh` copies the scripts to `E:\Blender\work\mq25\mq25_r8\`
2. `../pc_ps.sh - < pc_build_mq25_r8.ps1` runs build, UV, paint, detail, hose, lights, export and texconv. Set the Blender and texconv paths at its top
3. `./post_r8.sh SCRATCH` fetches the result, repairs the animation keys the exporter thins out, runs the checks, renders. `BLENDER` names the Blender program. It compares with builds of earlier rounds that are not in this repository
4. `python3 build_mq25_r_ozp.py R8 --src out_r8` packs a test package; `v0.NN --release` a release

`EXPORT-NOTES.md` explains the exporter's quirks and the repairs. `docs/results-r8/` has the check results of the released model.

## Names and numbers

`docs/TEST-TYPES.md` lists the type names (`V224_MQ25C`, `...F`, ...) used in the notes. "Argument" is a DCS draw argument. "The owner" is the person who runs
the project. The notes were written during the work, by AI assistants under the owner's direction, and are kept as written apart from removed names and addresses.

## License

Copyright (C) 2026 VMFA-224 Skunkworks contributors

This program is free software: you can redistribute it and/or modify it under the terms of version 3 of the GNU General Public License as published by the
Free Software Foundation. It comes WITHOUT ANY WARRANTY. See `LICENSE`. SPDX: `GPL-3.0-only`. This covers every file here, including the data files (JSON, CSV,
`.out`, `.txt`, `.diff`, pictures) that carry no header, except the text of `LICENSE` itself. What is not covered or left out: `NOTICE.md`.

Not affiliated with or endorsed by Eagle Dynamics, Boeing, the U.S. Navy or the U.S. Marine Corps. DCS World is a product of Eagle Dynamics.
