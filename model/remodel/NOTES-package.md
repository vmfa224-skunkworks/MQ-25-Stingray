<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Packing the remodeled MQ-25

    python3 model/remodel/build_mq25_r_ozp.py R1 --src DIR [--edm PATH] [--variant NAME] [--thumb PNG]

- `R1`: version text. Goes into the package name, entry.lua `version` and the info line. Letters, digits, `. _ -` only.
- `--src DIR`: build output folder with `mq25.edm` and `dds/`.
- `--edm PATH`: use another model (e.g. a patched one); then `DIR/mq25.edm` is not needed.
- `--variant NAME`: suffix on the package name (e.g. `_tangents`; include the underscore). Name only; contents text is unchanged.
- `--thumb PNG`: written as `thumbnail.png`, 512 px max. Without it there is no thumbnail.

Output: `release/out/V224_MQ-25_Stingray_REMODEL_TEST_<ver><variant>/` and `.../<same>.ozp`.
Same plugin name, install folder `V224_MQ25_TEST_224` and `Mods/aircraft/V224_MQ25` as the current MQ-25 TEST
package, so in the mod manager it replaces that package. Do not enable both.

- `--entry auto|r3|r4`: which entry.lua. `auto` = R4 when the model has the four carrier connectors, else R3. A model with only some of them is refused.
- `--entry-only FILE`: writes only the packaged entry.lua to FILE. No package.

Rounds: a version text starting with `R4` or `R5` gets that round's frozen entry (no hang fix, no `net_animation`); everything else gets the R6 text. The script prints which.

All entry.lua text (cut-down, R3 lines, R4 changes) comes from `entry_r4.py` (since R4). `NOTES-lua.md` explains it.

## What it copies from where

| In the package | From |
| --- | --- |
| `Shapes/mq25.edm` | `DIR/mq25.edm`, or `--edm` |
| `Textures/mq25_navy_tps.dds`, `mq25_nm.dds`, `mq25_roughmet.dds` | `DIR/dds/` (required) |
| `Shapes/mq25_folded.edm` | beside `--edm`, else `DIR/`; only when it is there |
| `Textures/mq25_turbine_blur.dds` | `DIR/dds/`; required when the model uses that texture |
| `Textures/mq25_drogue.dds`, `v224_fakelight.dds` | `DIR/dds/` if there, else `mod/V224_Drones/Textures/` (source printed) |
| `Liveries/V224_MQ25/{navy_tps,navy_gray,navy_test_orange}/description.lua` | `mod/V224_Drones/Liveries/V224_MQ25/`, unchanged |
| `mq25_navy_gray.dds`, `mq25_navy_test_orange.dds` in their livery folders | `DIR/dds/` (required). navy_tps has none: it uses the aircraft's own texture |
| `entry.lua` | `mod/V224_Drones/entry.lua` cut down to the MQ-25 (logic copied from `release/build_mq25_ozp.py`), plus the R3 lines below or the R4 text of `entry_r4.py` |
| `modpack.xml`, `readme.md` | written by the script |

## What it refuses

- A missing input file (all missing ones are listed; nothing is written).
- A version or variant with other characters, or a package name without `REMODEL_TEST`.
- An existing output folder or `.ozp` when the folder has no `.remodel_packer` marker. With the marker, both are
  rebuilt (the marker is not put in the zip). Deleting only the folder therefore blocks a rebuild over the old `.ozp`.
- An `entry.lua` whose header lines no longer match, or that does not reduce to exactly the MQ-25.

The description names what the model has: baked hose shapes (and that the package has no `net_animation` line), folding wings, folded static, turbine
spinning on argument 41. Nothing of that is typed by hand.

After packing it re-opens the zip and checks: one `drone{ name = '`, `V224_MQ25` present, the `refueling_points`
line byte-identical to the mod's, and the model byte-identical to its source. A `FAIL` exits non-zero; do not ship it.

The zip check also covers: the packaged entry.lua is the cut-down one plus added lines only, it parses (`luac5.1 -p` on the Linux box; without luac a
bracket and quote balance, and it says so), no `net_animation`, fold lines and static declaration present exactly when the model has them.

For R4 the entry check is different, because R4 changes lines: the packaged file must equal the R4 text, and the declared MQ-25 may differ from the
mod's only in the fields listed in `R4_FIELDS`. The diff is saved as `DIR/entry_r4.diff`. The five damage cells (hook, launch bar, wheels) go in exactly when
the model has all five collision shells; some but not all = refused. An R4 package is also refused while `layout.py` lacks `GEAR_STROKES` or
`WHEEL_DIAMETER` (`--entry-only` works, with a warning).

## R3 lines in the packaged entry.lua (the mod's own file is never written)

The packer looks into the model; R1 and R2 pack as before. The change is printed and saved as `DIR/entry_r3.diff`.

| Added | When | Where | Pattern |
| --- | --- | --- | --- |
| `wing_type = FOLDED_WING`, `mechanimations = { FoldableWings = ... }`, argument 8, 8 s to spread, 20 s to fold | model has `ar_mq25_wing_tail_fold_L` | `extra` of the V224_MQ25 block (it overrides the template's `wing_type = 0`) | ED `HeavyMetalCore/Database/Aircraft/S-3B.lua` l.130, 261-264; `CoreMods/aircraft/A-6E/Entry/A-6E.lua` l.134, 533-537 |
| static object `V224_MQ25_folded`, model `mq25_folded`, `add_surface_unit` | `mq25_folded.edm` is there | just before `plugin_done()` | ED `SouthAtlanticAssets/Entries/Static/farphides.lua` l.1-29; an aircraft plugin doing the same: `AJS37/entry.lua` l.26 -> `Entry/HBFARP.lua` l.27, 59 |

- The static is in the editor under Static > Structures (category Fortification), not Planes. No country list is given, as in ED's file.
- `net_animation`: not in R3 to R5. From R6 on the check is "exactly {72, 950, 951, 952}, once, and the model has the baked hose". Not tested in DCS: whether `FOLDED_WING` exists in our plugin (if not, the field stays 0),
  and what a `mechanimations` table without door entries does to the default canopy entry.

## Client package to watch server runs (`build_mq25_watch_ozp.py`, 2026-12-23)

Builds `V224_MQ-25_Stingray_REMODEL_TEST_R4_watch`: V224_MQ25C and V224_MQ25CH, each = the server entry in `out_r4/servertest/` plus the texture and livery mount lines.
Its textures have names of their own (`mq25_r4w_*`), reached only through the liveries, because an older V224_MQ25 mod on the same PC uses the model's own texture
names. If no livery applies, DCS looks for the model's own names and finds the older mod's paint or nothing: missions should name livery `navy_tps`. Remove after the tests.
Rounds: `build_mq25_watch_ozp.py [R4|R5] [OUTDIR]`, default R4; what differs is in its `ROUNDS` table. R5 = `..._R5_watch` with V224_MQ25D / V224_MQ25DH, textures `mq25_r5w_*`, install folder `V224_MQ25_R5_WATCH_TEST_224`.
The R4 package rebuilt with the new script (into a scratch folder, file times set to the shipped ones) is byte-identical to the shipped .ozp.

## v0.30 is TAKEN (2026-12-23 15:02)

`release/out/V224_MQ-25_Stingray_TEST_v0.30.ozp` = the R5H package's files under the update name (`build_mq25_r5h_ozp.py --release v0.30`), owner: "now its a replacement release".
**The R6 release must therefore be v0.31 or higher**, wherever the plan below says v0.30.

## Release packages

### Release mode (built 2026-12-23, never run to a package)
`python3 build_mq25_r_ozp.py v0.30 --release --src out_r6 --thumb PNG` makes `V224_MQ-25_Stingray_TEST_v0.30`. Same checks as the test packages, and it refuses: a version not of the form vN.NN or lower than one in
`release/out/`, `--edm` / `--variant` (plain EDM only), a model that is not a complete R6 one, no thumbnail, "REMODEL" anywhere in the entry or the description, a DLL, EXE or extra Lua file.
The entry is the R6 text except `version` and `info`. The description names moving surfaces only when the model has them (R6 has none), and then says "The spoilers do not move yet" while `has_speedbrake` is false. `--entry-only FILE` shows the entry without building.

## Texts of the member packages: `release_text.py` (2026-12-23 15:4x)

`--release` takes the display name, the info line, readme and `modpack.xml` description from `release_text.py`. Every version needs its own entry there; without one the packer stops. **R7: write its text
before packing** (control surfaces now move; say what was really tested). v0.31 = the R6 model with v0.30's definition, packed from `snap_r6/model/remodel/`.
