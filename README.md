<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# MQ-25 Stingray for DCS World: scripted model, flight model work and test tools

An AI-only MQ-25 Stingray tanker for DCS World, built entirely by script: the airframe, gear, hook bay, refueling store,
paint and lights are Python code that runs in Blender. There is no hand-made mesh. The repository also holds the aircraft
definition generator (Lua), the flight-model measurements behind its numbers, and the tools that tested it in the game.

![Front view](docs/img/front34.png)
![Rear view from below](docs/img/rear34_left_low.png)

*Rendered from the stages in this repository (build, UV, paint, detail) with the stand-in stencils described below. The hose, drogue and lights are
later stages and are not in these pictures.*

**This is the source, not the mod.** To fly the aircraft you need a built package; none is in here.

## Status (2026-12-23)

| Round | State |
|---|---|
| R5 | built, exported, checked, flown by AI on a dedicated server: runway take-off and landing, catapult launch, arrested landing (wire 3). See `docs/PROJECT-LOG.md`, `docs/results-r5/` |
| R6 | in progress. Its finished parts are here: gear and launch bar, hook, store turbine, Lua (client hang fix, 45 degree bank). Its assembly and export scripts are not |
| R7 | planned: moving control surfaces (flaps, ailerons, spoilers, all-moving fins). Scope: `model/remodel/SCOPE-CONTROL-SURFACES.md`. The notes of 2026-12-23 before 14:55 still call this R6 |

The model code in this tree is therefore the R5 build scripts with four R6 parts (`layout.py`, `part_gear.py`, `part_hook.py`, `part_store.py`)
and three small edits in `build_mq25_r.py` and `surf_r.py` that make them fit. This exact combination has been built and painted in Blender 5.2, but **never exported or flown**.

## What is in the tree

| Folder | Contents |
|---|---|
| `model/remodel/` | the current airframe: `layout.py` (all shared numbers), `rlib.py` (mesh library), `part_*.py`, the stages, `check_*.py`, `edm_*.py` (repairs after export), the chain scripts `pc_push_r*.sh`, `pc_build_mq25_r*.ps1`, `post_r*.sh`, notes and briefs. Start with `PARTS.md`, `CONTRACT.md`, `NOTES-assembly.md` |
| `model/remodel/entry_r4.py`, `eval_entry.py`, `build_mq25_r_ozp.py` | aircraft definition generator, evaluator, packer |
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
| Stencil font, national insignia, tail art | markings | see "Markings" |

### What works from this tree alone

Blender 5.2 or 4.5, any system. `OUT` is a new folder:

```sh
cd model/remodel
blender -b --python-exit-code 1 -P build_mq25_r.py -- --out OUT
blender -b OUT/mq25.blend --python-exit-code 1 -P uv_r.py -- --out OUT --size 2048
blender -b OUT/mq25.blend --python-exit-code 1 -P livery_r.py -- --out OUT --size 2048 --art ../decals --decals decals_mq25_public.json
blender -b OUT/mq25.blend --python-exit-code 1 -P detail_r.py -- --out OUT --size 2048
blender -b OUT/mq25.blend -P render_r.py -- --out OUT/renders --views front34,side_left,underside
```

The Lua side also runs alone: `python3 model/remodel/entry_r4.py --test-type NAME --shape SHAPE --shells --out entry.lua`.
(`eval_entry.py --prove` compares with earlier built packages and stops without them.)

### Markings

Two generated pictures that the chain expects, both made by scripts here:

```sh
cd model
mkdir -p out && python3 fakelight_texture.py out/v224_fakelight.png
python3 drogue_texture.py remodel/old/mq25_drogue.png
```

Stencils: put `StardosStencil-Bold.ttf` (Google Fonts, SIL Open Font License) in `model/decals/fonts/`, or set `NAVY_FONT` to a font you may use, then
`python3 make_navy_decals.py decals/navy_tps`. `decals_mq25_public.json` places only these stencils. The original list, `decals_mq25_r.json`, also wants the
national insignia (`make_insignia.py` draws them from "Roundel of the USAF.svg" on Wikimedia Commons, saved as
`decals/ref/roundel_usaf_commons.svg`; needs `rsvg-convert`), a tail art picture and `navy.png`, which are not included.

### The full chain (R5)

Written for a Linux machine that drives a Windows machine over ssh:

1. `BUILD_HOST=user@windows-pc HOSE_BAKE=/path/hose_bake.json ./pc_push_r5.sh` copies the scripts to `E:\Blender\work\mq25\mq25_r5\`
2. `../pc_ps.sh - < pc_build_mq25_r5.ps1` runs build, UV, paint, detail, hose, lights, export and texconv. Set the Blender and texconv paths at its top
3. `./post_r5.sh SCRATCH` fetches the result, repairs the animation keys the exporter thins out, runs the checks, renders. `BLENDER` names the Blender program. It compares with builds of earlier rounds that are not in this repository
4. `python3 build_mq25_r_ozp.py R5 --src out_r5` packs it

`EXPORT-NOTES.md` explains the exporter's quirks and the repairs.

## Names and numbers

`docs/TEST-TYPES.md` lists the type names (`V224_MQ25C`, `...F`, ...) used in the notes. "Argument" is a DCS draw argument. "The owner" is the person who runs
the project. The notes were written during the work, by AI assistants under the owner's direction, and are kept as written apart from removed names and addresses.

## License

Copyright (C) 2026 VMFA-224 Skunkworks contributors

This program is free software: you can redistribute it and/or modify it under the terms of version 3 of the GNU General Public License as published by the
Free Software Foundation. It comes WITHOUT ANY WARRANTY. See `LICENSE`. SPDX: `GPL-3.0-only`. This covers every file here, including the data files (JSON, CSV,
`.out`, `.txt`, `.diff`, pictures in `docs/img/`) that carry no header, except the text of `LICENSE` itself. What is not covered or left out: `NOTICE.md`.

Not affiliated with or endorsed by Eagle Dynamics, Boeing, the U.S. Navy or the U.S. Marine Corps. DCS World is a product of Eagle Dynamics.
