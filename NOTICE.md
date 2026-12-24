# Notice: what the license does not cover, and what is left out

The GPL-3.0 license of this repository covers the project's own work only. The items in the two "left out" tables are not in the repository. Scripts and notes may still name them.

## Material of others

| Left out | Path it would have had | Whose | What to do |
|---|---|---|---|
| EDM exporter add-on for Blender | `model/ed-exporter-src/` | Eagle Dynamics | get it from Eagle Dynamics |
| Game definition files and data-mine copies | `flight/ext/`, `ground/ed/` | Eagle Dynamics and mod authors | read your own DCS installation |
| Civil Aircraft Mod, Military Aircraft Mod, a C-2A model file | `flight/community_mods_from_pc/` | their authors | `flight/community_table.py` reads them if you have them. Its output table is left out |
| Photographs of the MQ-25 | `model/remodel/ref/owner/`, `ref/img/`, `ref/web2/` | U.S. Navy, Boeing, news sites, a private photographer, partly unknown | links in the two `SOURCES.md` files; our measurements are in `REFERENCE.md` and `DATUM.md` |
| Fonts: USN Stencil (free for personal use only), Stardos Stencil and Allerta Stencil (SIL OFL) | `model/decals/fonts/` | their designers | README, "Markings" |
| Stencil pictures drawn with the USN Stencil font | `model/decals/navy_tps/mq25_*.png`, `model/remodel/mq25_hook_stencil_dark.png` | the font is free for personal use only; the pictures are left out with it | redraw them with `make_navy_decals.py` and `make_hook_stencil.py`; the default is Stardos Stencil |

The released package keeps the paint with the USN Stencil lettering baked in (the owner's decision). Only the font file and the separate stencil pictures are missing here,
so paint built from this tree has different lettering.

## Art that is in the repository

| File | Origin |
|---|---|
| `model/decals/navy_tps/aar_buffet_girl_owner.png`, `..._flip.png` | tail art, the owner's own work, made with an AI image generator (the first file keeps its content credential, which says so), published here by him under GPL-3.0 (2026-12-23). How far copyright, and with it this license, covers a generated picture is an open legal question; treat it as free to use with the rest of this repository |
| `model/decals/navy.png` | made in this project |
| `model/decals/navy_tps/us_insignia_outline_*.png` | drawn by `make_insignia.py` from `model/decals/ref/roundel_usaf_commons.svg` |
| `model/decals/ref/roundel_usaf_commons.svg` | "Roundel of the USAF.svg", from Wikimedia Commons, recorded in this project as a work of the U.S. Government in the public domain. Not ours, and not claimed under the GPL |

`mod/V224_Drones/entry.lua`: the structure and some default values of its `drone()` template, and the layout of its light block, follow DCS's own MQ-9 definition,
as every AI aircraft definition must use the game's field names. The GPL claim covers this project's text and numbers, not the game's interface.
Notes in `model/remodel/` and `flight/` quote single field names and values of game and mod files, for comparison. Those files belong to their owners.

## Work of the project that is not released here

| Left out | Path it would have had | Why |
|---|---|---|
| Hose stage | `model/add_drogue.py`, `model/edm_restore_keys38.py`, `hose_bake.json`, `model/chain_poses3*.py`, `check_chain3*.py`, `render_chain3*.py` | belongs to a separate hose-physics project. The full chain needs the first three and `check_chain38.py` |
| EDM reader | `edmread.py` | belongs to a separate tool |
| Other drones | rest of `mod/V224_Drones/` | separate mod |
| Chain scripts of rounds R0 to R7, packers of the single test packages | `model/remodel/pc_*_r[0-7]*`, `post_r[1-7].sh`, `build_mq25_watch_ozp.py`, `build_mq25_r5h_ozp.py`, `check_contract_r1h38.py` | superseded by R8, or tied to packages that are not here |
| Built files | `.edm`, `.dds`, `.blend`, `.ozp`, `.zip`, `.miz` | outputs |
| Raw logs, screen recordings, screenshots | `servertest/runs/*/*.log`, `client/` | may hold names and paths; the tables made from them are included |
| Server access and installation notes | `servertest/srv.py`, `flyrun.py`, `logtail.sh`, `PC-INSTALLS.md` | private machines |

## Names and marks

"Boeing", "MQ-25 Stingray", "DCS World", "Eagle Dynamics", the national insignia and unit names belong to their owners. Use here is descriptive.

Copyright holder of the project's work: VMFA-224 Skunkworks contributors. License: GPL-3.0-only. Words quoted in the notes as "the owner" are those of the person who runs the project.
