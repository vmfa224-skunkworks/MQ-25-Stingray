# Notice: what the license does not cover, and what is left out

The GPL-3.0 license of this repository covers the project's own work only. The items below are not in the repository. Scripts and notes may still name them.

## Material of others

| Left out | Path it would have had | Whose | What to do |
|---|---|---|---|
| EDM exporter add-on for Blender | `model/ed-exporter-src/` | Eagle Dynamics | get it from Eagle Dynamics |
| Game definition files and data-mine copies | `flight/ext/`, `ground/ed/` | Eagle Dynamics and mod authors | read your own DCS installation |
| Civil Aircraft Mod, Military Aircraft Mod, a C-2A model file | `flight/community_mods_from_pc/` | their authors | `flight/community_table.py` reads them if you have them. Its output table is left out |
| Photographs of the MQ-25 | `model/remodel/ref/owner/`, `ref/img/`, `ref/web2/` | U.S. Navy, Boeing, news sites, a private photographer, partly unknown | links in the two `SOURCES.md` files; our measurements are in `REFERENCE.md` and `DATUM.md` |
| Fonts: USN Stencil (free for personal use only), Stardos Stencil and Allerta Stencil (SIL OFL) | `model/decals/fonts/` | their designers | README, "Markings" |
| Stencil pictures drawn with the USN Stencil font | `model/decals/navy_tps/mq25_*.png` | font license unclear for this use | redraw them with `make_navy_decals.py` |
| National insignia and the drawing they come from | `model/decals/ref/roundel_usaf_commons.svg`, `navy_tps/us_insignia_*.png` | Wikimedia Commons, noted as public domain | README, "Markings" |
| Tail art | `navy_tps/aar_buffet_*.png` | from another project; the file name of its source says it was made with an image generator | use your own picture |
| `navy.png` | `model/decals/navy.png` | origin not recorded | replaced by `mq25_navy_dark.png` in `decals_mq25_public.json` |

`mod/V224_Drones/entry.lua`: the structure and some default values of its `drone()` template, and the layout of its light block, follow DCS's own MQ-9 definition,
as every AI aircraft definition must use the game's field names. The GPL claim covers this project's text and numbers, not the game's interface.
Notes in `model/remodel/` and `flight/` quote single field names and values of game and mod files, for comparison. Those files belong to their owners.

## Work of the project that is not released here

| Left out | Path it would have had | Why |
|---|---|---|
| Hose stage | `model/add_drogue.py`, `model/edm_restore_keys38.py`, `hose_bake.json`, `model/chain_poses3*.py`, `check_chain3*.py`, `render_chain3*.py` | belongs to a separate hose-physics project. The full chain needs the first three and `check_chain38.py` |
| EDM reader | `edmread.py` | belongs to a separate tool |
| Other drones | rest of `mod/V224_Drones/` | separate mod |
| R6 assembly and export scripts | `model/remodel/*_r6.*` and the R6 edits of the stages | being written on the day of this copy |
| Moving control surfaces | `model/remodel/part_wing_tail_cs.py`, `part_tail_cs.py`, `layout_cs.py` | unfinished on the day of this copy |
| Built files | `.edm`, `.dds`, `.blend`, `.ozp`, `.zip`, `.miz` | outputs |
| Raw logs, screen recordings, screenshots | `servertest/runs/*/*.log`, `client/` | may hold names and paths; the tables made from them are included |
| Server access and installation notes | `servertest/srv.py`, `logtail.sh`, `PC-INSTALLS.md` | private machines |

## Names and marks

"Boeing", "MQ-25 Stingray", "DCS World", "Eagle Dynamics", the national insignia and unit names belong to their owners. Use here is descriptive.
