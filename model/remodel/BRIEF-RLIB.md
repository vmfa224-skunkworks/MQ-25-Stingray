<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Worker brief: shared modelling library, checks and the render harness (Opus 5.6)

Read `BRIEF-COMMON.md` here first, then the job prompt sections "What to build" and "How to work", then skim the old
builder (`model/build_mq25.py`, `model/drone_common.py`: faceted lofts, smart-project UVs: the thing being replaced) and
`model/render_chain37.py` (posing by DCS argument, culling on, runs on the Linux box Blender 5 and PC Blender 4.5).

Four part families (fuselage with inlet and nozzle; wing and V-tail; gear and doors; store and pylon) will be modelled
in parallel by other workers on top of what you write. Make it small, exact and pleasant to use. Deliver in `model/remodel/`:

1. `rlib.py` (bpy + bmesh + mathutils + math only, Blender 4.5 and 5.2):
   - section generators: superellipse / rounded-rectangle with separate top and bottom exponents and a chine (sharp crease
     at a given height), a real airfoil (NACA 4-digit and a supercritical-looking section with finite trailing-edge thickness,
     cosine spacing, sharp but closed trailing edge), resampling a section to N points by arc length;
   - `loft(sections, ...)` between stations with spline (Catmull-Rom or cubic) interpolation along the axis so 8 control
     stations give 60 smooth rings, end caps (flat, rounded, or open with a returned boundary loop), per-edge crease/sharp
     marking, quads; lofting along an arbitrary path (pylons, struts, hook);
   - cutting a control surface out of a wing as a separate closed solid with a real gap and closed side walls (flap,
     aileron, spoiler, ruddervator), returning hinge line data; panel/door cutting of a shell into a thick door solid plus a
     closed well (gear doors: outer skin + inner skin + edges);
   - body of revolution, tube along a polyline, torus/tire with tread profile, simple boolean-free joins;
   - normals: custom split normals / sharp edges + autosmooth equivalent that works in 4.5 and 5.2 and survives the EDM
     export (smooth-by-angle is a modifier in 4.1+: do it by marking sharp edges and `shade smooth`, check
     `model/ed-exporter-src` to see what the exporter reads for normals and say so);
   - seams: every helper marks UV seams where a human would (trailing edge, belly centerline, section breaks) so a later
     stage can run unwrap + average island scale + pack; do NOT unwrap here;
   - `make_object(name, bm_or_data, material, parent=None)`; naming rule `mq25_<family>_<part>`;
   - `check_object(obj)`: manifold (every edge exactly 2 faces), no zero-area faces, no doubles, outward normals (signed
     volume > 0 per connected shell, plus a ray test for open shells you explicitly flag), triangle count; raises with a
     clear message; `check_scene()` over all visual objects with a table printed.
2. `render_r.py`: `blender -b FILE.blend -P render_r.py -- --out DIR --tag r1 [--png livery.png] [--args "0=1,3=1,5=1,42=1"]
   [--views all|name,name]`: fixed cameras = receiver (25 m behind, 4 m below, 3 m left of the store, looking at the store),
   receiver_close (12 m), front34, rear34_left_low, side_left, top, underside, gear_nose, gear_main_left, store_close, inlet,
   nozzle_tail. Back-face culling ON, neutral sky, sun + fill so undersides read, 1600x900, a clay mode (`--clay`: one gray
   material + thin wire overlay or cavity so shape and faceting are judged without texture). Poses by DCS argument like
   render_chain37.py. Must also render the OLD model `model/remodel/old/mq25.blend` (texture
   `model/remodel/old/mq25_navy_tps.png`, drogue `--drogue-png model/remodel/old/mq25_drogue.png`) with the SAME cameras, and
   `sheet.py OLD_DIR NEW_DIR OUT.png` that pairs old | new per view with labels (Pillow or Blender's own image API; check
   what the Linux box has).
   Find the fastest engine that works headless on this box and say what one view costs in seconds.
3. Prove it: render the old model's full set into `model/remodel/out_old/` (that set is the "before" for the whole job) and
   copy `receiver`, `rear34_left_low`, `side_left`, `underside` PNGs to `(status page)/img/old_<view>.png`.
   Build one throwaway demo with rlib (a 6 m wing panel with a cut flap, a 3 m chined body section, a tire), run
   `check_scene`, render it clay, LOOK at the pictures, fix what is wrong, and leave the demo as `demo_rlib.py` with a short
   `RLIB.md` (API in 60 lines, with the gotchas you hit).
