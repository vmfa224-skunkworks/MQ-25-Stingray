<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Worker brief: measure the current MQ-25 and write CONTRACT.md + a checker

Read `BRIEF-COMMON.md` here first, then the section "What must not change" of the job prompt.

Measure the current model `model/out/mq25_v37/mq25.edm` (0.37) and the Lua block `V224_MQ25` in `mod/V224_Drones/entry.lua`
(drone{} template at the top of that file tells you what the fields become). Readers: `$EDMREAD_DIR/edmread.py`
fails on this file (fake-light nodes); use the tolerant wrapper `model/edmtol.py` (`edmtol.parse`, then `edmread.world(e, args)`
etc. as `model/check_chain37.py` does). EDM axes: x forward, y up, z right; Blender: x forward, y left, z up. Give BOTH in tables.
The Blender source of 0.37 is at `model/remodel/old/mq25.blend` (open it headless to list object names, parents, actions,
materials, per-object triangle counts, bounding boxes: that is the old chain's object naming the later build stages expect).

Deliver:
1. `model/remodel/CONTRACT.md`: one numbered line per thing the remodel's EDM must reproduce:
   origin/axes; overall bounds vs the Lua's length 15.5 / span 22.9 / height 3.0; every connector (name, position, axes, parent
   node, which argument moves it if any); every argument in the model (number, node, kind rot/pos/scale/visibility, key range,
   end values, sense in words: e.g. gear 0/3/5 = 1 down) and which ones belong to the hose rig (42/43/44, 900-948: not ours,
   must be identical) versus the airframe (gear, lights, any wing fold if one exists: say plainly if there is none);
   collision shells (names, count, parent node, bounding box); render-node count, material names and the texture name each
   loads; fake lights (names, positions, sizes); wheel-bottom heights gear down versus the Lua's `nose_gear` / `main_gear` /
   wheel diameters (state the Lua convention you derive and how you derived it; quote the project notes ground-freeze line in
   the project notes: grep "GROUND FREEZE", read only that line); the store position, store-exit
   point, basket point and the Lua `refueling_points`; livery names and texture file names (`mod/V224_Drones/Liveries/V224_MQ25`,
   `mod/V224_Drones/Textures`, `release/build_mq25_ozp.py` read-only); triangle and node counts of 0.37.
   Mark every line AIRFRAME (the remodel rebuilds it, must match) or HOSE-RIG (comes from `model/add_drogue.py` unchanged).
2. `model/remodel/check_contract.py NEW.edm [OLD.edm]`: prints PASS/FAIL per CONTRACT line that a machine can check
   (connector positions and axes at several argument poses within 1 mm / 0.01 deg, argument list and key ranges, shell names
   and parents, material and texture names, Lua bounds within tolerance you justify, wheel-bottom heights), exit code 1 on any
   FAIL. Lines that legitimately change with the new shape (shell boxes, bounds detail, triangle counts) are reported as INFO
   with old and new values. Prove it: run it with 0.37 as both NEW and OLD (all PASS) and with `model/out/mq25_v35b/mq25.edm`
   as NEW (must FAIL on the chain arguments and say so clearly).
3. `model/remodel/OLD-CHAIN-INTERFACE.md`: what each later stage (`model/add_drogue.py`, `add_gear.py`, `add_lights.py`,
   `add_fake_lights.py` + `lights_mq25.json`, `livery_bake.py`, `detail_bake.py`, `finish_shahed.py`) reads from the blend by
   name or by hard-coded coordinate (object names, material names, connector names, numbers such as gear hinges and wing-tip
   points), so a new first stage knows exactly what it must provide. Flag every hard-coded airframe coordinate.
Do not run `check_chain37.py` changes; do not edit anything outside `model/remodel/`.
