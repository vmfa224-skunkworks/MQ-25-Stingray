<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Formation strips ("slimes"): the Hornet's, and ours (2026-12-22)

Source: `CoreMods/aircraft/FA-18C/Shapes/fa-18c.edm` (43,495,808 bytes, same size on the Linux box `(local copies of game models)` and the owner's PC, not encrypted),
`FA-18C_hornet.lua`, texture zip `Textures/FA-18C.zip`. Read only; scratch copies deleted; no ED mesh or texture is used here.
Reader limit: the last 15 of 460 render nodes were not read (unknown fake-light layout); all 32 formation meshes were. LODs 1-5 not read.

## 1. The Hornet: where and how big (EDM axes: x forward, y up, z right; nose x +8.53, length 17.06 m)

| Node stem `Formation_Lights_` | Place | Center | Direction | Length x width, m | Length / aircraft | Cells |
|---|---|---|---|---|---|---|
| `F_L` / `F_R` | nose side, 2.3 m behind the nose tip | 6.27, 0.13, -+0.45 | fore-aft, 0.06 toe-in | 0.921 x 0.054 | 5.4 % | 3 |
| `Tail_L` / `Tail_R` | aft fuselage side, below the fins | -4.51, -0.02, -+1.07 | fore-aft | 0.874 x 0.048 | 5.1 % | 3 |
| `Fin_L` / `Fin_R` | outboard fin face, 55 % chord, lower half | -5.28, 1.52, -+1.39 | along the span (-0.44, 0.85, -+0.28) | 0.899 x 0.054 | 5.3 % | 3 |
| `Wing_L` / `Wing_R` | tip face, one row above and one below the missile rail | -2.75, -0.03, -+5.64 | fore-aft | two rows, each 0.313 x 0.048 | 1.8 % | 2 per row, slanted ends |

8 places, 10 rows. Aspect about 17:1 (tip 6.5:1). Cells 0.29-0.30 m, separated by a 7-11 mm dark line. **There is no strip on the LEX.**

## 2. The Hornet: how built and lit

| Item | Finding |
|---|---|
| Geometry | separate meshes, not decals. Fuselage and fin strips are flush (no skin found under them within 9 cm: they fill a hole in it); tail and tip strips lie 2.5-6 mm above the next surface |
| OFF mesh (`..._L`) | material `f18c2` (`def_material`), i.e. the ordinary skin texture `f18c_2_dif`, where a pale cream panel (about 198,195,165) with thin gray lines round each cell is painted. Smooth: roughness 0.1-0.3 |
| ON meshes (`_On`, `_On_b001`) | same outline, both windings, `self_illum_material` (`f18C_headlight_band_f`, `f18C_headlight_band`), texture `f18c_bano` in slots 0 and 8: one FLAT green (0,222,186); cells appear because the mesh itself has gaps |
| Halo (`_On_b`) | same outline, `bano_material` `f18C_headlight_band_banno`, additive (blending 3) |
| Visibility by argument 88 | OFF mesh for -1..0.01, ON meshes for 0.01..1.01 |
| Brightness by argument 88 | `selfIlluminationValue` 0 -> 1 (`band`), 0.5 -> 1 (`band_f`); halo `diffuseValue` 0 -> 1 |
| Lua | `[WOLALIGHT_FORMATION_LIGHTS] = { typename = "collection", lights = { { typename = "argumentlight", argument = 88 } } }` ("green bars"). No light source |

## 3. Can our exporter and Lua do that?

| Question | Answer |
|---|---|
| Emissive animated by an argument | yes in ED's add-on source: `Emissive Value` keyed in the material's node tree + object property `EMISSIVE_ARG` (`materials_common.py`, `make_def_emissive_block`). Not tried. Same mechanism already in our own files: `luminance` on 193/194/195/198 (KC-135 0.13/0.14, MQ-25 0.28/0.29) |
| Mesh shown by an argument | yes (0.27 did it; 0.28 kept it for the strobes) |
| `self_illum_material` itself | not from the default material: we get `def_material` with `selfIlluminationValue` and an emissive map; same job |
| Lua | already drives 195 and 196 as `argumentlight` formation lights (`V224_MQ25` block). No Lua change needed |
| Would it have fixed 0.27? | It fixes the recorded cause: the 0.27 ON mesh had a plain material without emission, so it was dark at night whatever the argument did. **Not established:** that DCS moves 195/196 on this AI aircraft (it never drove 193, note of 12-18) |

**Option, not built** (new arguments in the model, breaks C41 "static"; needs a yes): cream OFF panel in `Drogue`, ON cells in a glow material, visibility and
`Emissive Value` on 195 (root, fin) and 196 (tips). It is the only way to get the true cream daytime panel AND a pure green glow. First test in game whether 195/196 move.

## 4. What we built (`lightpos_r.py` `SLIME`, `lights_r.py`)

Layout = the owner's of 2026-12-16, 6 strips. Size = Hornet x 15.5 / 17.06 = 0.909. Blender axes; right side = mirror (-y).

| Strip | Center | Direction | Normal | Length x width | Cells | Rule |
|---|---|---|---|---|---|---|
| `rootL` | 1.170, 1.804, 0.345 | -0.991, 0.135, 0.026 | 0.10, 0.58, 0.81 | 0.835 x 0.050 | 3 | on the chine flare, 0.10 m above the chine and parallel to it; X 0.757..1.583 |
| `finL` | -6.698, 2.900, 0.801 | -0.050, 0.945, 0.323 | -0.04, 0.32, -0.95 | 0.817 x 0.049 | 3 | outboard (lower) face, 55 % chord as on the Hornet; y 2.51..3.29 |
| `tipL` | -1.487, 11.450, 1.077 | -0.999, 0, 0.032 | 0, 1, 0 | 0.285 x 0.043 | 2 | tip face; one row (no rail); X -1.63..-1.345 |

- Mesh: closed ribbon, 4 mm proud, 8 mm sunk, one object per strip. 6 strips 432 triangles, all lights 1,400 (limit 1,400).
- Material `DrogueGlow`, no argument, names `mq25_lights_slime_{root,fin,tip}{L,R}_on`. A strip that does not lie on one smooth face stops the stage.
- Picture: `lights_r.py` paints two framed cells into an unused part of `mq25_drogue.png` (u 0.647-0.741, v 0.183-0.845; nothing else changes, checked) and
  writes `DIR/mq25_drogue.png`. **The DDS must be made from that file, after this stage** (`pc_build_mq25_r1.ps1` does; with an older DDS the strips show pale gray).
- Color (108,162,80), line (26,29,27). `DrogueGlow` uses ONE map for base and glow (C36, `finish_r.py`), so the Hornet's cream panel is impossible without the option:
  cream would glow white. The color is a compromise: muted green by day, green at night, about 0.4 x the glow of the old (40,255,60).
- Connectors and `lights_mq25_r.json`: unchanged (file identical after a fresh build). Lenses: section 7.

## 5. Paint and lines near the strips

| Strip | Nearest | Distance |
|---|---|---|
| root | upper / lower color edge (chine) | 0.145 m |
| root | wing-root fairing | 0.15 m |
| root | NAVY (navy_tps), ink bottom Z 0.461 | 0.159 m |
| root | NAVY (navy_test_orange), ink bottom Z 0.487 | 0.193 m |
| fin | ruddervator slot, 70 % chord | 0.18 m |
| fin | spar line and fasteners, 20 % chord | 0.46 m |
| tip | nav lens | 0.09 m (lens, not paint) |

**No marking and no panel line within 0.10 m.** (`decals_mq25_r.json` of 23:46, `detail_r.py` of 23:40.) For the paint stage:
- 501 and SIDE panel (3.35, .71) no longer have a strip beside them; they may go back to where they look best.
- `WING_STRIP` in `detail_r.py` cut the upper-wing spar line and ribs short for a strip that is gone: it can be removed.
- Keep NAVY's ink above Z 0.42 for X 1.18..1.58.

## 6. Checks

Fresh build + `lights_r.py`: `check_scene` 53 objects, 0 failing. Each strip touches only its own skin. the Linux box has no patched `add_drogue.py`, so: the fresh build got
a stand-in `Drogue` material, and the renders use the r1 export blend (real `Drogue`, old paint) with its lights replaced. Pictures: `slime_*.png`.
The dark pictures simulate the 6.7 emission in Blender; its tone curve pales every light (red lens too). NOT run: Blender 4.5, the EDM export, `check_contract.py`, the game.
From exactly abeam the root strip looks only 0.03 m high, because the chine flare faces 54 degrees up.

## 7. Lenses, R3 (2026-12-23): like R1, not copied, and better

R2 had made them smaller, with a black ring. The owner on it: "What I meant was [looks] like r1 not copied" and "We should be improving". So: R1's size, places,
colors and dome height (do not shrink them, also not to "real" size), with better make. Table = `LENS` in `lights_r.py`.

| Lens | Glass length x width x height, m (= R1) | Bezel | Sides (R1: 12) | Glass rings | Triangles |
|---|---|---|---|---|---|
| `nav_red`, `nav_green` | 0.112 x 0.048 x 0.032 | hairline seat only | 22 | 2 | 176 each |
| `nav_white` | 0.084 x 0.070 x 0.025 | 3 mm | 16 | 2 | 128 |
| `strobe_tail` | 0.072 x 0.060 x 0.018 | 3 mm | 16 | 2 | 128 |
| `strobe_belly` | 0.130 round x 0.020 | 3 mm | 20 | 2 | 160 |
| `beacon_top` | 0.120 round x 0.023 | 3 mm | 20 | 3 | 200 |

- Better than R1: round outline, dome smooth to the top, crisp glass edge, thin sloping bezel (60,60,62) that rises 1.5 mm from the skin, outside the glass.
- Nav lenses: the tip edge is about as thick as the lens is wide; a wider bezel comes out through the wing skin (tried, seen in the render).
- Lenses 968 + strips 432 = 1,400 triangles, exactly the limit: anything more needs a bigger budget.
- The foot is a fan with a center point because `rlib.check_object` misjudges one big polygon behind a shallow slope.
- Photos: none shows a lens close enough for its fitting; the bezel is a guess.
- The store's amber / green lamps belong to `add_drogue.py`: not touched. Pictures: `lens_r3_vs_r1.png` (R1, R2, R3).
