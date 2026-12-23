<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# part_tail_cs.py: all-moving fins (stage 2 of SCOPE-CONTROL-SURFACES.md, 2026-12-23)
Test: `blender -b -P build_tail_test.py -- --out out_cs_tail [--part part_wing_tail_cs]`, then `blender -b out_cs_tail/mq25.blend -P tail_check.py`
(exit 3 on a failure; result in `out_cs_tail/tail_check.txt`). Pictures `(status page)/img/cs2_*.png`.

## What it does
`part_tail_cs.apply(module)` replaces `module.fin`, wraps `module.build` and `module.fold_actions`, adds `module.fin_actions(on)`, `fin_pivots()`, `ride_fin(obj, side)`.
Works on `part_wing_tail` and on `part_wing_tail_cs`. It catches the `Panel` that the stock `fin()` makes, so the fairing tables stay in one place.

| Object | Triangles | |
|---|---|---|
| `mq25_wing_tail_finrootL` / `R` | 1,772 each | fixed root: fairing on the body, end rib in the cut plane |
| `mq25_wing_tail_finL` / `R` | 1,106 each | the moving fin, own root rib; mesh in the pivot's space |
| total | 5,756 | old fins 5,800: 44 fewer |

Chain: `mq25_wing_tail_fin_<s>_frame` (static) > `mq25_wing_tail_elevator_<s>` > `mq25_wing_tail_rudder_<s>` > `mq25_wing_tail_fin<s>`. One Euler channel (local Y) per
node, no parent-inverse. Local Y runs along the axis toward the LEFT side on both fins, so a positive turn is trailing edge UP on both.
Actions `15_elevator_R`, `16_elevator_L`, `17_rudder_R`, `18_rudder_L`: linear keys at frames 0, 100, 200.

## Numbers chosen
- **Pivot 0.33 chord.** In web2/pax_adn_tail the lower edge of the turned fin crosses the edge of the fixed root at 0.24 of the chord in the picture (0.21..0.27).
  Perspective correction from the formation strip (0.475 chord in the side view dvids_9641126, 0.37 in this picture) gives 0.33 (0.29..0.36). By-eye reading; +-0.05.
  Deck photo (owner's pointer), web2/nimitz_2, T1 on USS Nimitz, both fins about 25 deg trailing edge down, fixed stub in sight: camera fitted on nose, nozzle and right wing tip
  (1.7 px rms), model rendered through it with pivots 0.20 / 0.28 / 0.36, visible stub from its trailing corner to where the fin passes through it, scaled by the fin's tip chord:
  left 104 / 95 / 88 px, photo 90; right 109 / 94 / 88, photo 91. So 0.33 left, 0.32 right, +-0.06: pivot kept. Fitting the pivot from the absolute places of the fin corners
  (ref/web2/fin_pivot_fit.py) gives 0.07..0.14, but a 0.1 m error in the height of our fins moves it by 0.15: not used. Other deck pictures (owner 01, 14, commons_deck_bush_side) show
  turned fins but hide the stub. T1 has the same fixed stub as the Navy aircraft.
- **No roll input.** A third node on the aileron arguments 11 / 12 (8 deg) was built and flown on 2026-12-23; the owner: "seems kinda funny". Removed: 11 / 12 turn only the wing ailerons.
- **Cut** in a plane square to the axis, through it at |y| 1.60: the root rib turns in its own plane, so the 1.5 mm gap to the fixed end rib is the same at every angle.
  Both rims have a 4 mm chamfer: that is the visible line. The real aircraft looks the same (fixed stub, sharp fin rib lifted off it: cs2_photo.png).
- **E = 22 deg, R = 15 deg** at argument 1. Server run 14: elevators -0.75..+0.54 = -16.5..+11.9 deg; rudders +-1.0 in every taxi turn = +-15 deg, +-0.45 in the air = 6.8 deg.
  R is low on purpose (it is seen for minutes on deck); clearance does not limit it. No photo gives the angle at full input; the parked T1 (commons_hangarbay) shows about 35 deg.
- Fixed root rows: ten between the join line and the cut, because the fillet is steep there (with six the skin was 4.4 mm off the old one).

## Notes for the paint stages (neutral pose; fold_actions(False) already gives it)
1. Names: `finroot` contains `tail_fin`, so livery_r / detail_r / uv_r / surf_r already treat it as a fin. The right side is the exact mirror of the left.
2. AO (`detail_r.bake_ao`): the two root ribs lie 1.5 mm apart at neutral and bake black, and they are in sight when the fin turns. Bake the `finroot` pair with the `fin` pair
   hidden, and the other way round. The fade `r0 = 1.5` (AO to nothing inboard of |y| 1.5, full at 1.8) then stays right.
3. UV (`uv_r.weights`): the ribs face a wall 1.5 mm away and get the hidden weight; set them to 1 (two small islands per side).
4. Line (`detail_r.detail`, fin branch): add a dark line where the point is within about 3 mm of the cut plane: `d = (P - c) . a` with `c, a = part_tail_cs.axis(PW)` (y mirrored on the
   right). Nothing to remove: the ruddervator line was geometry only, and the drawn lines at 0.20 chord and |y| 4.60 may stay.
5. Colors: `under` goes by island. Root rib of the moving fin faces down and inboard = lower color, end rib of the fixed root = upper color.

## Not known
Pivot and full travel of the real aircraft; how the root looks with the final paint in the game; whether clients see 15..18 without `net_animation`.

## Integration (assembly)
1. Last lines of the final wing_tail part, before `if __name__ == '__main__'`: `import part_tail_cs; part_tail_cs.apply(sys.modules[__name__])`. It must be in the module, because
   surf_r, fold_parent_r, build_mq25_r and check_hook_r5 each import it in their own Blender run and call `fold_actions` there.
2. `lights_r.main`, after the `if side: LP.ride(o, side)` line: `if o.name[12:-3] in ('slime_finL', 'slime_finR'): PW.ride_fin(o, o.name[-4])`. Nothing else rides on a fin.
3. `contract_amend.json` `added_args`, form of `carrier_args()` (nodes, lo -1, sweep): 15 `ar_mq25_wing_tail_elevator_R` [-22, 0, 22]; 16 `.._elevator_L` [-22, 0, 22];
   17 `.._rudder_R` [-15, 0, 15]; 18 `.._rudder_L` [15, 0, -15].
   `surface_contract()` and build_mq25_r.surface_args() merge them from `specs()` already. C41: right strip on {15, 17}, left on {16, 18} (`fins` in the amend file, written by the build).
