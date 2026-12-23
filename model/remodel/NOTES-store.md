<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Family store: Cobham 31-301 store and pylon (left wing) - part_store.py, 2026-12-22

| Object | Triangles | What |
|---|---|---|
| mq25_store_body | 5,042 | skin (48 sides), 5 frame grooves, aft collar groove, rim, closed nose with a short static turbine shaft, 2 lamp housings |
| mq25_store_turbine | 320 | 4 still blades, weight on wheels; child of the empty `mq25_store_turbine_pivot` |
| mq25_store_turbine_cold | 320 | the same 4 still blades for an aircraft parked cold (struts read 0, wings folded); under the gate `mq25_store_turbine_air` |
| mq25_store_turbine_hub | 556 | spinner and hub, always shown; child of the same pivot |
| mq25_store_turbine_spin | 320 | the same 4 blades, shown with the gear UP, turning on argument 41; child of `mq25_store_turbine_spin_pivot` |
| mq25_store_turbine_blur | 48 | veil, shown with the gear UP; material `TurbineBlur`; no parent |
| mq25_store_turbine_blur_air | 48 | dense disc, in the air with the gear DOWN; material `TurbineBlur`; under both gates |
| mq25_store_cup_dark | 864 | closed dark liner: its inner face is the contract cup (paint flat dark) |
| mq25_store_pylon | 1,936 | pylon with wing-foot fillet, 2 lug blocks, ejector foot, 4 sway braces with pads, umbilical |
| total | 9,454 | budget 9,500. R6: blade section 7 points (was 11) pays for the third blade set |

Stations: s = meters aft of the turbine tip, X = 3.36 - s. Everything is centered on y 3.50, Z -0.84.

- Contract: lip X -1.800, r 0.270; mouth r 0.2247 .. 0.226; floor ring X -1.55, r 0.208 .. 0.214. Inside the floor ring a deeper
  well (r 0.150, floor X -1.482) gives the swinging hose room. Nothing stands in the middle.
- Pylon: bottom edge flat at Z -0.412, X 1.87 .. -0.88 (same place on the store as the real one); at the wing X -0.30 .. -1.375
  (fillet to about -1.43, ahead of the flap hinge line at X -1.48). Thickness 0.184 m bottom, 0.152 m top. Lugs X 1.041 / 0.279.
- The foot follows a TABLE of the wing's lower skin at y 3.5 (`WING_LOW`, measured on part_wing_tail.py, 2.8 mm max off).
  If the wing section changes, run `part_store.py -- --out DIR --with wing_tail`: check() prints the new error and the bury depth.
- Connector Pylon1 (0.20, 3.50, -0.54) is inside the store near its top, not on the visible pylon.

## Turbine spin (CONTRACT A6)
- Pivot empty at the hub center (3.175, 3.500, -0.840), unrotated; mesh in pivot space, no parent inverse. Action `448_store_turbine`,
  rotation X, linear: frames 0 and 100 = 0 deg, 125 / 150 / 175 / 200 = 90 / 180 / 270 / 360 deg. Argument 0..1 = one turn.
- Rising argument turns it the way the blade twist would windmill in the airflow (camber was turned to match).
- `build()` returns the nine meshes; the pivot is reached as `mq25_store_turbine`.parent. The gap hub to store nose is 11 mm.
- Four equal blades: arguments 0, 0.25, 0.5, 0.75 look identical. To see it move, render at 0.125.
- DCS does not drive 448 on our type (hose job's log, `NOTES-turbine-spin.md`): the keys stay for a possible later server write.

## Who shows when (R6, 2026-12-23)
No argument cycles in the air with the gear down (run 12, two full reads), so real blades cannot turn there: a dense disc stands in.

| State | 0 | 4 | 8 | Shows (hub always) |
|---|---|---|---|---|
| on the wheels, any speed | 1 | > 0.05 (parked 0.667) | any | still blades |
| parked cold, not yet woken by DCS | 1 | 0 | 1 | still blades (`_cold`) |
| in the air, gear down (0 from 0.5 up) | 1 | 0 | 0 | dense disc alone |
| in the air, gear up (0 below 0.5) | 0 | 0 | 0 | turning blades + veil |

- **Parked cold is why argument 8 is used.** Runs 11 and 12: before DCS wakes a parked aircraft, 1 / 4 / 6 read 0.000, as in the air (up to 475 s in run 11),
  with 8 = 1 all that time. On argument 4 alone such an aircraft would stand on the deck with a spinning disc. Parked cold with the wings SPREAD was never logged: it would show the disc.
- Argument 4 = RIGHT main strut (`layout.ARG_STRUT['right']`), switch at frame 105. Landing on the left wheel first: the disc stays until the right one is down.
- One object = one action = one argument. Two arguments = visibility on a parent EMPTY over a child with its own: the exporter calls `extract_visibility_animation` for every
  object and hangs the children under the node (`collection_walker.py` enum_object). Already in our EDM: `v_mq25_lamp_green_on` (42) under `v_mq25_lamp_green_gate` (72).
- Gates: `mq25_store_turbine_air` (4 below 0.05, under the 448 pivot) > `mq25_store_turbine_cold` (8 from 0.5) and > `mq25_store_turbine_unfolded` (8 below 0.5) > `mq25_store_turbine_blur_air` (0 from 0.5).
- Discs: closed lenses, radius 0.292 m, 0.068 m thick on the axis, 24 sides, blade plane X 3.175. One face toward any viewer: alpha never doubled, no two-sided flag.
- Picture `mq25_turbine_blur.png`, now 1024 x 512 RGBA, straight alpha: LEFT half = veil (peak 0.20, as in R3), RIGHT half = dense disc (peak 0.52, streaks along the arc, soft edge, no four-fold
  beat: it cannot turn, lobes would read as standing blades). Repaint: `part_store.py -- --out DIR --paint`. R3 to R5 models need the old 512 x 512 picture (in their `out_r*/`).
- Material `TurbineBlur`: Principled + image + UV Map, custom properties `edm_transparency` = ALPHA_BLENDING and
  `edm_shadow_caster` = SHADOW_CASTER_NO. Stock blur discs (MQ-9, KC-130): `def_material`, BLENDING 1, texture in slot 0 only.
- `hide_render` is on for both discs so that detail_r's AO bake does not see them; render_r.py sets its own. Do not render them with `--clay` (opaque).

The R3 lines for the veil are in (contract A8). The R6 changes needed in build, checker and paint stages are in the hand-back report of 2026-12-23.

## Turning blades on argument 41 (2026-12-23)
- `mq25_store_turbine_spin_pivot` at the hub center, action `41_store_turbine_spin`, rotation X, linear, 49 keys, one every 90 deg:
  argument k/48 = 90 k deg, 12 whole turns over 0..1, same sense as 448 (the way the camber windmills). The 5 s wrap has no jump.
- Why 12: 2.4 turns/s = 14.4 deg per picture at 60 fps, 7.2 at 120, 28.8 at 30. Four blades start to look reversed at 45 deg per picture
  (about 19 fps). More turns look faster but lose that margin at 30 fps (15 turns: 36 deg).
- Key frames are fractions (100 + 100 k/48); the exporter uses frame / 100 - 1 unrounded. Key time is off by 5e-8 (float32), angle by 2e-4 deg.
- `build()` writes `turbine_keys.json` into `--out`: argument, EDM node name, axis, [value, degrees]. The exporter's native core thins
  multi-key animations: check the EDM against it. A dropped key makes a 180 deg step, whose direction is undefined.
- The turning set is modeled 45 deg off the still one, as its own mesh with its own UVs: the paint stages see both sets at once at frame 200,
  and coinciding blades would spoil the AO bake.
- Views: 0, 0.02 and 0.04 look nearly alike (86.4 and 172.8 deg, four equal blades). Use 0.01 (43.2 deg) to see it turn.

## For the texture stage (flush on the real store, so NOT modeled)
Left side of dvids_9641126, s / height above axis / size: round panels s 1.10 / +0.03 / dia 0.24 and s 3.30 / +0.05 / dia 0.25;
square panel s 2.55 / +0.06 / 0.36 x 0.33; small ovals s 4.33 / -0.21 and s 4.72 / -0.16; red "-7" s 0.88 / +0.19.
Pylon: panel break lines parallel to the leading edge (about 20 % chord) and the trailing edge (about 17 %), one rivet row low.
T1 only: dark bands at s 0.65, 2.6, 2.85 (paint or tape as far as the photos show).
Real frame lines, modeled as grooves: s 0.655, 0.70, 1.77, 1.95, 3.65.

## Guessed
Pylon and blade thickness, blade twist and count (4: only 2 or 3 are visible in any one photo), foot fillet, sway braces and lug
blocks, umbilical, 45-degree lamp housings (the real store has one side housing, a little above the axis).
