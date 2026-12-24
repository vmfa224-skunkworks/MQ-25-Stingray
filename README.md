<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# MQ-25 Stingray for DCS World

An AI-only MQ-25 Stingray tanker for DCS World. It launches from the carrier, passes gas through a drogue under the left wing, then comes back and traps. It works from runways too.
The mod is free and open source, and the whole model is built by Python scripts in Blender.

![MQ-25 with the gear down](docs/img/parked_front.jpg)

| | | |
|---|---|---|
| ![On approach with the hook down](docs/img/approach.jpg) | ![Wings folded](docs/img/folded.jpg) | ![Spoilers up on the rollout](docs/img/spoilers.jpg) |

The wings fold, and the flaps, ailerons, spoilers, tail fins, hook and launch bar all move. There are three liveries: low-vis Navy, plain gray, and gray with orange test markings.

## Install

[Download the latest release](https://github.com/vmfa224-skunkworks/MQ-25-Stingray/releases/latest) (currently 1.0.1) and close DCS. If you still have one of our older TEST packages, remove it in Open Mod Manager first.

- **Open Mod Manager:** drop the `.ozp` into the library for your `Saved Games\DCS` channel and install it.
- **By hand:** the `.ozp` is just a zip. Copy `Mods/aircraft/V224_MQ25` from it into `Saved Games\DCS\Mods\aircraft`.

For multiplayer, the server and all clients need to be on the same version.

## Using it in a mission

The MQ-25 is listed under USA in the Mission Editor (type `V224_MQ25`). Set it up like any other probe-and-drogue tanker. There's also a static with the wings folded, under Static > Structures, for dressing up a deck or a ramp.

For carrier recoveries, plan to be at 14 t or below, and around 12.5 t if you want some margin at the ramp. Bring them back one at a time: after a trap the AI parks right beside the landing area, where the next one can hit it.

The tanker banks up to 45° on its own, but the AI limits it to about 13° while someone is on the hose, so leave room for wide turns.

## Testing

On a dedicated server, the AI has flown nine carrier patterns with this flight model and trapped on all nine, at 12.2 to 13.7 t. It has also flown full runway cycles, and an AI Hornet took fuel from it at 250 knots.
Catapult launches work up to max fuel, although the heaviest ones were flown before the speed brake was added. Players have flown alongside it by day and at night.

What we have least of is player time on the drogue and long multiplayer sessions. If something looks wrong, please [open an issue](https://github.com/vmfa224-skunkworks/MQ-25-Stingray/issues).

A few things we know about:

- Several of the traps were low at the ramp and caught the 1 wire.
- The model has no LODs, and the damage model doesn't follow the flaps and spoilers when they move.
- The refueling store and landing gear aren't quite where they are on the real aircraft.
- Versions before 0.30 could freeze DCS for anyone near a low-flying MQ-25. If you have one, update.

## Building from source

You don't need any of this to use the mod.

The scripts here produce the painted airframe and the aircraft's Lua definition. They can't produce the complete mod, because the hose and drogue stage belongs to a separate project that hasn't been released, and the lights are built on top of it. The tool we use to read EDM files back for checking (`edmread.py`) isn't public yet either.

### The airframe

You need Blender 4.5 or 5.2, plus Python 3 with NumPy and Pillow.

You also need a stencil font. The released liveries use USN Stencil, which is free for personal use only, so we can't include it. The scripts default to Stardos Stencil instead: download it from Google Fonts and put `StardosStencil-Bold.ttf` in `model/decals/fonts/`, or point `NAVY_FONT` at a different font. With anything but USN Stencil, your lettering won't match the release.

Make the textures and markings first:

```sh
cd model
mkdir -p out && python3 fakelight_texture.py out/v224_fakelight.png
python3 drogue_texture.py remodel/old/mq25_drogue.png
python3 make_navy_decals.py decals/navy_tps
python3 make_intake_ramp.py decals/navy_tps/mq25_intake_ramp.png
python3 remodel/make_hook_stencil.py && cp remodel/mq25_hook_stencil_dark.png decals/
```

Then build, unwrap, paint and render, with `OUT` set to an empty folder:

```sh
cd model/remodel
export MQ25_ROUND=R8      # the released version; leave it out and you get the older wing with fixed surfaces
blender -b --python-exit-code 1 -P build_mq25_r.py -- --out OUT
blender -b OUT/mq25.blend --python-exit-code 1 -P uv_r.py -- --out OUT --size 2048
blender -b OUT/mq25.blend --python-exit-code 1 -P livery_r.py -- --out OUT --size 2048 --art ../decals
blender -b OUT/mq25.blend --python-exit-code 1 -P detail_r.py -- --out OUT --size 2048
blender -b OUT/mq25.blend -P render_r.py -- --out OUT/renders --png OUT/mq25_navy_tps.png --views front34,side_left,underside
```

The Lua definition has its own generator:

```sh
python3 model/remodel/entry_r4.py --test-type NAME --shape SHAPE --shells --round R8 --out entry.lua
```

### The full export

The complete build runs from a Linux machine that drives a Windows PC over SSH. The PC needs Blender 4.5, Eagle Dynamics' EDM exporter add-on and `texconv`. You also need the unreleased hose files (`add_drogue.py`, `edm_restore_keys38.py`, `check_chain38.py` and `hose_bake.json`), and `EDMREAD_DIR` set to the folder that holds `edmread.py`. From `model/remodel`:

1. `BUILD_HOST=user@windows-pc HOSE_BAKE=/path/hose_bake.json ./pc_push_r8.sh` copies everything to the PC.
2. `../pc_ps.sh - < pc_build_mq25_r8.ps1` builds, paints and exports. Set your Blender and `texconv` paths at the top of the file first.
3. `./post_r8.sh SCRATCH` fetches the result, restores animation keys that the exporter drops, runs the checks and renders. Some checks compare against our earlier builds, which aren't in the repository, so expect some failures.
4. `python3 build_mq25_r_ozp.py R8 --src out_r8` makes the package.

`EXPORT-NOTES.md` covers the exporter's quirks.

### Finding your way around

| Folder | What's there |
|---|---|
| `model/remodel/` | The current airframe. Start with `PARTS.md`, `CONTRACT.md` and `NOTES-assembly.md` |
| `model/` | The original, simpler airframe and the stages both share |
| `mod/` | The Lua template and liveries |
| `flight/` | How the AI flies the aircraft and how we tuned it (`FLIGHT-MODEL.md`), plus the hunt for the client freeze (`CLIENT-HANG.md`) |
| `servertest/` | Test mission builders, the in-mission logger and the results of each run |
| `docs/` | Project log, check results and a key to the test type names |

The notes are working notes, written as we went, mostly by AI assistants. They mention scripts and builds that aren't here. "The owner" in them is the person who runs the project, and an "argument" is a DCS draw argument.

## License and credits

Copyright (C) 2026 VMFA-224 Skunkworks contributors. Licensed under the GNU General Public License, version 3 only (`GPL-3.0-only`), with no warranty; see [LICENSE](LICENSE). It applies to every file here, including those without a header, apart from the exceptions in [NOTICE.md](NOTICE.md).

Not affiliated with or endorsed by Eagle Dynamics, Boeing, the U.S. Navy or the U.S. Marine Corps. DCS World is a product of Eagle Dynamics.
