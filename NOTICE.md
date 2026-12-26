# Notice

The GPL covers our own work. This file lists what we left out of the repository and why, and where the included art came from. The scripts and notes still mention some of the missing files.

## Other people's work, not included

| What | Where it would go | Whose it is | What to do instead |
|---|---|---|---|
| EDM exporter add-on for Blender | `model/ed-exporter-src/` | Eagle Dynamics | Download it from Eagle Dynamics |
| Game definition files and data-mine copies | `flight/ext/`, `ground/ed/` | Eagle Dynamics and mod authors | Look in your own DCS installation |
| Civil Aircraft Mod, Military Aircraft Mod, a C-2A model file | `flight/community_mods_from_pc/` | their authors | `flight/community_table.py` can read them if you have the mods installed |
| Photographs of the MQ-25 | `model/remodel/ref/owner/`, `ref/img/`, `ref/web2/` | U.S. Navy, Boeing, news sites, a private photographer, some unknown | Follow the links in the two `SOURCES.md` files. Our measurements are in `REFERENCE.md` and `DATUM.md` |
| Fonts: USN Stencil (free for personal use only), Stardos Stencil and Allerta Stencil (SIL OFL) | `model/decals/fonts/` | Their designers | See "The airframe" in the README |
| Stencil pictures drawn with the USN Stencil font | `model/decals/navy_tps/mq25_*.png`, `model/remodel/mq25_hook_stencil_dark.png` | Made with a font that is free for personal use only | Redraw them with `make_navy_decals.py` and `make_hook_stencil.py`, which default to Stardos Stencil |

The released mod has the USN Stencil lettering baked into its textures, so liveries you build from here will look slightly different.

## Included art

| File | Where it came from |
|---|---|
| `model/decals/navy_tps/aar_buffet_girl_owner.png`, `..._flip.png` | tail art, the owner's own work, made with an AI image generator (the first file keeps its content credential, which says so), published here by him under GPL-3.0 (2026-12-23). How far copyright, and with it this license, covers a generated picture is an open legal question; treat it as free to use with the rest of this repository |
| `model/decals/navy.png` | Made for this project |
| `docs/video/mq25-stingray.mp4` | Recorded in DCS World and edited for this project. Its music is "Song Of The Forge" by Scott Buckley (scottbuckley.com.au), released under CC BY 4.0, shortened and faded; the GPL does not apply to the music |
| `model/decals/navy_tps/us_insignia_outline_*.png` | Drawn by `make_insignia.py` from `model/decals/ref/roundel_usaf_commons.svg` |
| `model/decals/ref/roundel_usaf_commons.svg` | "Roundel of the USAF.svg", from Wikimedia Commons, which we have recorded as a public-domain U.S. Government work. It isn't ours, and we don't claim it under the GPL |

The template in `mod/V224_Drones/entry.lua` follows the layout of DCS's own MQ-9 definition, including the light block and some default values. The GPL applies to what we wrote, not to the game's field names or structure. Our notes also quote individual values from game files and other mods for comparison; those files belong to their owners.

## Our own work, not included

| What | Where it would go | Why |
|---|---|---|
| Hose stage | `model/add_drogue.py`, `model/edm_restore_keys38.py`, `hose_bake.json`, `model/chain_poses3*.py`, `check_chain3*.py`, `render_chain3*.py` | Part of a separate hose-physics project. The full export needs the first three and `check_chain38.py` |
| EDM reader | `edmread.py` | Part of a separate tool |
| Other drones | rest of `mod/V224_Drones/` | Part of a separate mod |
| Build scripts for earlier rounds (R0 to R7) and one-off test packages | `model/remodel/pc_*_r[0-7]*`, `post_r[1-7].sh`, `build_mq25_watch_ozp.py`, `build_mq25_r5h_ozp.py`, `check_contract_r1h38.py` | Replaced by R8, or tied to packages that aren't here |
| Built files | `.edm`, `.dds`, `.blend`, `.ozp`, `.zip`, `.miz` | Build output |
| Raw logs, screen recordings, screenshots | `servertest/runs/*/*.log`, `client/` | They can contain names and paths. The tables made from them are included |
| Server access and installation notes | `servertest/srv.py`, `flyrun.py`, `logtail.sh`, `PC-INSTALLS.md` | Specific to our own machines |

## Trademarks

Boeing, MQ-25 Stingray, DCS World, Eagle Dynamics, the national insignia and unit names belong to their respective owners and are used here only to describe the mod.

Our own work is copyright VMFA-224 Skunkworks contributors, licensed under GPL-3.0-only.
