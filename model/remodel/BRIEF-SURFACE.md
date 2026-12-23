<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Worker brief: UVs, liveries, detail, normal map and RoughMet for the remodeled MQ-25

Read, in this order: `BRIEF-COMMON.md`, `PARTS.md`, `EXPORT-NOTES.md` (rules 1-6 and section 5), `OLD-CHAIN-INTERFACE.md`
(the livery_bake, detail_bake and decals sections, every [HARD] line), `ref/REFERENCE.md` section 3 (paint), `NOTES-assembly.md`,
then the old stages `model/livery_bake.py`, `model/detail_bake.py`, `model/decals/` (placements `mq25.json`, generator
`make_mq25_decals_json.py`, art in `navy_tps/`; read only, never edit) and LOOK at the old result
(`model/remodel/old/mq25_navy_tps.png`, `out_old/*.png`) and the photos (`ref/owner/06*`, `07*`, `08*`, `09*`, `ref/img/dvids_*`).

The model: `build_mq25_r.py -- --out DIR` gives `DIR/mq25.blend` (about 80,000 triangles, seams marked, no UVs).
Deliver in `model/remodel/` stages that run headless in Blender 4.5 AND 5.2, CPU only (no GPU: another job owns the PC's
card), each `blender -b DIR/mq25.blend -P <stage>.py -- --out DIR ...`, saving the blend:
1. `uv_r.py`: a real UV layout in one 0..1 atlas, layer `UVMap`: unwrap along the marked seams (add seams by rule where
   an island stretches: report the stretch you measured), islands scaled to equal texel density, then weighted: 1.5x
   for what the receiver pilot sees (left wing underside, pylon, store, aft fuselage sides and belly, nozzle, fin
   undersides, gear doors), 0.5x for faces buried inside other solids and well interiors; every mirrored half its own
   space; >= 8 px padding at 4096; report fill ratio and texels per meter. No overlaps.
2. `livery_r.py`: base color at 4096 for the three liveries, SAME file and image names as today (`mq25_navy_tps`,
   `mq25_navy_gray`, `mq25_navy_test_orange`; navy_tps first = the material's image): the same colors as
   `livery_bake.py` uses, with the light / dark split running along the CHINE (by position on the real shape, not by
   face normal), dark parts by `_dark` in the object name, orange livery = nose cap, outer wing panels and fin patches
   as on the test aircraft. Decals re-placed for the new shape from the SAME art files: modex 501 on the nose sides,
   NAVY, star-and-bar on the aft fuselage and upper left / lower right wing, NO STEP, and the owner's pin-up art
   (`aar_buffet_girl_owner.png`) on the AFT FUSELAGE SIDE ahead of the fins, both sides, like nose art (owner's pick
   2026-12-22 22:09: "Aft fuselage side instead" of the fins, which now lie almost flat): on the tall body side above
   the chine, upright, readable from the side, not mirrored, not stretched over the crown, clear of the star-and-bar
   (move the star forward or aft as needed), of the formation strips and of the wing root. Nothing on the fins. New placement file `decals_mq25_r.json`; art paths relative, resolved from an argument.
3. `detail_r.py`: restrained, clean-airplane detail painted into all three liveries: sparse fine panel lines and large
   access panels with fastener rows where the photos show them (forward sides, belly, wing skins, control-surface
   edges), the small ports and flush panels the fuselage worker left for paint, faint darkening around the gear wells
   and aft of the nozzle, light leading-edge wear, ambient occlusion in contact areas. Plus `mq25_nm.png` (tangent
   space, DirectX: green DOWN; panel lines and fasteners only: fine detail, no shape) and `mq25_roughmet.png` (R = AO,
   G = roughness, B = metallic: painted skin about 0.55 rough, bare metal oleo pistons and nozzle interior metallic,
   tires 0.9 rough), image nodes `NM` / `ROUGHMET` created AFTER the base color node, both Non-Color.
4. Prove on the Linux box (Blender 5.2): run the three stages on the current build, render the textured set with `render_r.py`
   (`--png` for the livery) for navy_tps (all views) and one view of the other two, and LOOK: seams that show, stretched
   lettering, decals wrapped over an edge, mirrored text, a split line that wanders off the chine, dark belly on a door
   interior, detail too heavy (the real aircraft is very clean). Fix, repeat. Copy receiver, rear34_left_low, side_left,
   top, underside (navy_tps) to `(status page)/img/r1_paint_<view>.png`.
Texture conversion happens on the PC later (`texconv -nogpu -f BC7_UNORM -m 0`, `--ignore-srgb` for the two maps): not yours.
Report: files, UV numbers, what you checked by looking, what still shows, what you guessed. `NOTES-surface.md` with the
exact stage order and arguments for the PC chain and the run time of each stage on the Linux box.
