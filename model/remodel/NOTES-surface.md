<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Surface stages: UV, liveries, detail maps

Files: `uv_r.py`, `livery_r.py`, `detail_r.py`, shared `surf_r.py` (must be in the same folder), `decals_mq25_r.json`.

## Order (DIR = build folder; rerun all three after any rebuild)

    blender -b -P build_mq25_r.py -- --out DIR
    blender -b DIR/mq25.blend -P uv_r.py -- --out DIR --size 4096
    blender -b DIR/mq25.blend -P livery_r.py -- --out DIR --size 4096 --art ART [--decals JSON] [--gpu]
    blender -b DIR/mq25.blend -P detail_r.py -- --out DIR --size 4096 [--ao-samples 96] [--gpu]
    then finish_r.py

| Argument | Default | Note |
|---|---|---|
| `--size` | 4096 | Give uv_r the FINAL size: it sets the 8 px padding |
| `--art` | `../decals` beside the scripts | on the PC: the folder that holds `navy_tps/` and `navy.png` (copy of model/decals) |
| `--decals` | `decals_mq25_r.json` beside the scripts | image paths in it are relative to `--art` |
| `--liveries` | navy_tps,navy_gray,navy_test_orange | comma list |
| `--ao-samples` | 96 | Cycles samples per AO texel |
| `--gpu` | off = CPU | OPTIX, then CUDA, else CPU; the choice is printed. Only detail_r bakes; livery_r accepts it, no effect |

`livery_r` writes clean copies to `DIR/base/`; `detail_r` reads those, so detail_r can be repeated alone. After livery_r, always run detail_r.

## Time on the Linux box (CPU, Blender 5.2.6, 4096)

| Stage | Seconds | What costs |
|---|---|---|
| build_mq25_r | about 5 | |
| uv_r | 30-37 (pass 1) | unwrap and pack, single thread, no GPU gain |
| livery_r | 21-43 | numpy and PNG, no GPU gain |
| detail_r | 109-130 | AO at 2048 in 3 passes, ends at 76-85 s; only this part can use the GPU |

Tested: Blender 5.2.6 on the Linux box. Not run: Blender 4.5, a real GPU, `finish_r.py` after these stages.

## Output in DIR

| File | Content |
|---|---|
| `mq25_navy_tps.png`, `mq25_navy_gray.png`, `mq25_navy_test_orange.png` | base color, sRGB |
| `mq25_nm.png` | normal map, DirectX (green down), lines and fasteners only |
| `mq25_roughmet.png` | R = AO, G = roughness, B = metallic |
| `uv_report.json` | UV measurements |

Material `Airframe`: base color node first, then `NM` and `ROUGHMET` (Non-Color).

## Rules the code follows

- One layer `UVMap`. Weight 1.5 = aft and lower faces the receiver sees, 0.5 = buried faces and wells.
- Upper / lower color: the chine is a marked seam; each body piece between seams is wholly upper or lower. Near-vertical pieces go by height.
- `_dark` in the name = dark. Pistons = bare metal. Wells and door insides = white; door outside and rim = skin color.
- Painted at frame 200 (gear down, doors open). Exception: legs and doors are hidden while the AO of the body, wings and fins is baked, otherwise their shadow stays on the belly in flight.
- AO fades out on the wing and fin roots so there is no tone step at the fuselage.
- Lines and panels are world positions in the lists at the top of `detail_r.py` (FRAMES, SIDE, TOP, BELLY, WING_*, STORE).
- Move a decal: edit `x`, `z`, `h`, `w` (meters) in the JSON. `side` 1 = left, -1 = right.
- Starboard girl = `aar_buffet_girl_owner_flip.png` (hose forward on both sides).

## Pass 2 (2026-12-22, new fuselage)

- `surf_r.facet(x)` gives the lowest and highest Z of the flat side facet from `part_fuselage.Sec`. `livery_r` prints one FACET line per side
  decal: percent of the art off the facet (must be 0.0) and the smallest margin. Read these lines after any fuselage change.
- NAVY and 501 image files have wide transparent borders: `h` in the JSON is the image, the letters are 0.51 x `h`.
- navy_tps: upper (88, 97, 107), lower (171, 175, 176); was (99, 107, 114) / (146, 151, 153). Other liveries unchanged.
- `LIP` in `surf_r.py`: aft-facing edge of the nozzle slot, pale (186, 186, 180).
- `detail_r.py`: OVAL = recess ahead of the aft-deck grilles (shade + 14 mm dent in the normal map), COLLAR = outline around the inlet collar,
  DECK_EDGE = panel edge along the shoulder. The last two follow `part_fuselage` (Sec, MOUTH_, ROLL).
- Pairs with the photos: `ref/web2/datum_render.py`, then `ref/web2/pairs.py`.

## Pass 4 (2026-12-23): Hornet-style strips (NOTES-slimes.md)

Pass 3 moves for the old nose and upper-wing strips are undone; `WING_STRIP` is gone. Kept: frame line at x_ref 9.55, clear of the top beacon.
No text on the store in any livery (owner). Decals and panel lines stay at least 0.10 m from every strip and lens of `lightpos_r.py`;
keep NAVY's ink above Z 0.42 for X 1.18..1.58. These stages never touch `mq25_drogue.png`.

## R2 (2026-12-23)

- **Closed doors.** `bake_ao` makes two images: gear down (frame 200), and body + doors at frame 100 with legs, tires and braces hidden. Outside faces of
  the body and the doors use the second. A door-outside face = within 1 mm of `part_fuselage.skin(True)` and 15 degrees of its normal at frame 100
  (`surf_r.classify`, `outer`). Those texels also take position, normal, noise and lines from frame 100, as if they were belly. The old grime around the
  wells is gone. Door insides and rims keep the open bake.
- `livery_r` writes `DIR/base/mark_<livery>.npy` (outline of every marking); `detail_r` stops panel lines under them and refuses a file that does not fit.
  So: livery_r and detail_r always at the same `--size`, livery_r first.
- `detail_r.py`: BALL = sensor surround; WING_OVALS moved clear of the ribs; FOLD_CLEAR = no painted lines at |y| 3.86..5.04 (the fold groove is geometry);
  no fin lines inboard of |y| 2.45; exhaust liner darkens to soot toward the back wall (color, roughness, metallic, AO).
- TOP and BELLY entries: width is ACROSS the aircraft, height is ALONG X.
- detail_r at 4096 on the Linux box: 145-161 s (one more AO pass).

### Closed-door gaps (final, with the seals of part_gear.py)
| Surface | Color | Where set |
|---|---|---|
| door edge (thickness) faces, bevels not included | 156, 159, 160 | `livery_r.py` COL_EDGE |
| first 30 mm of well wall below the skin (`surf_r.GAP_DEEP`, keep at 0.030 or more) | 104, 107, 109 | COL_GAP |
| seal strips `mq25_gear_seal*_dark` (by name) | 62, 64, 66 | COL_SEAL |

No painted seam line on the door outsides any more: the seals make every gap the same thin line. Door insides and the rest of the wells are white.

## R3 (2026-12-23): folding wings, turbine hub and blur

Stage order, arguments and output files are unchanged. Everything is painted with the wings SPREAD.

| Item | Rule | Where |
|---|---|---|
| wing objects | inner part and folding panel are both "wing" (`surf_r.is_wing`); a new test by name must use it, not `'tail_wing' in name` | uv_r, livery_r, detail_r |
| stars on the wings | `on` = `mq25_wing_tail_outerL` / `outerR`; NO STEP stays on `wingL` / `wingR` | decals_mq25_r.json |
| joint surfaces | `surf_r.fold_joint`: 0 skin, 1 fold groove, 2 open joint (end rib, pocket, stiffeners, lugs, truss); by position against `part_wing_tail` FOLD_Y / GROOVE / FOLD. Not found = the stage stops | surf_r |
| seams | one wherever 0 / 1 / 2 meet: no texel holds skin and joint | uv_r `border` |
| weight | joint 1.0 (the "buried" test would give 0.5); left panel underside 1.5 | uv_r `weights` |
| color | joint = well white (214, 216, 213), roughness 0.50; groove = skin color, darkened by FOLD_LINE 0.35: the one thin line at y 4.42. When folded it is the thin dark edge round each end rib | livery_r, detail_r |
| AO | third image: wings FOLDED, body and gear hidden, used by label 2 only; FOLD_DEEP 0.30 darkens its corners a little more. Skin and groove keep the spread bake | detail_r `bake_ao` |
| painted lines | none at \|y\| 3.86..5.04 (FOLD_CLEAR), as before; the fold line is geometry and moved with it | detail_r |
| turbine | `mq25_store_turbine_hub` is painted like the store. `mq25_store_turbine_blur` has another material: no UV change, no paint. Every mesh that is not painted is hidden for the bake; the log lists them | surf_r `visual`, detail_r |
| fold actions on | a stage run on a blend after `fold_parent_r.py` takes them off, paints, and puts them back at the save (livery_r tried) | surf_r |

| UV | R2 | R3 |
|---|---|---|
| objects / triangles | 46 / 68,140 | 49 / 69,732 |
| islands | 1,187 | 1,595 |
| fill | 0.556 | 0.525 |
| texels per meter at weight 0.5 / 1 / 1.5 | 78 / 157 / 235 | 76 / 152 / 228 |
| overlapping texels | 48 | 41: sealB_dark with itself 39, doorNL with itself 2 (triangle without area, as in R2) |
| closer than 8 px | 0 | 0 |

`uv_report.json` now names the overlaps (`overlap_objects`). The packing differs from run to run, the numbers above by a little.
Smallest distance of any painted line, fastener or marking to a lens or strip: 0.111 m (fastener to top beacon), next 0.114 m (frame line to tail strobe).
Times on the Linux box, 4096: uv_r 42 s, livery_r 33 s, detail_r 153 s (over 5 min when the box is busy). `--size 512` stops livery_r (small lettering has no texel); 2048 works.
Folded pictures: `ref/web2/fold_pairs.py` + `fold_cams.json` (cameras of owner 05 and 14). Pictures `r8_paint_*.png`.
Known: seen from below at one angle, the groove's lip at the leading edge catches the sun as one bright pixel. The big outside braces of the T1 are not modeled.

### R3, second run (2026-12-23): wingtip color, flight blades

- **Left wingtip face in the lower color:** the test was `normal Z < 0`; the tip's normal Z is only rounding (about 1e-6), and since the outer panel is read through its fold pivot
  its sign differs left and right. The slot end faces had the same fault. Now `surf_r.VERTICAL` = 0.05: a wing or fin face steeper than that takes the UPPER color (fold groove: 0.01, its walls
  lie at 0.026 and more). The right wing and fin then COPY kind, under and joint from the left, face by face; the stage stops if they are not mirror images.
- **`mq25_store_turbine_spin`:** `surf_r.TWIN` names it as the twin of `mq25_store_turbine`. Own UVs; noise taken from the still blades; each set is baked with the other hidden;
  each is ignored in the other's "buried face" test. The disc stays unpainted and hidden in the bake.

| Mean color | left tip | right tip |
|---|---|---|
| navy_tps | 88, 97, 107 | 89, 98, 108 |
| navy_gray | 155, 162, 168 | 156, 163, 169 |
| navy_test_orange | 225, 92, 28 | 226, 93, 28 |

Blades, still / flight: navy_tps 160.5, 164.2, 165.1 / 160.3, 164.1, 165.0; AO 192 / 191 of 255. Near-vertical skin faces, left against right (star area left out): at most 6 of 255.
The open joint's AO differs left and right on purpose: one panel folds aft, the other ahead. UV now: 50 painted objects, 70,244 triangles, 1,607 islands, fill 0.523,
76 / 151 / 227 texels per meter, 45 overlaps (all sealB_dark with itself), nothing closer than 8 px. Times: uv_r 32 s, livery_r 26 s, detail_r 164 s.
