<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Worker brief: prove the export path for normal map + RoughMet + smooth normals, and cost a level-of-detail scheme

Read `BRIEF-COMMON.md`, `CONTRACT.md` and `OLD-CHAIN-INTERFACE.md` here first. You are the one worker allowed on the owner's
PC, under these rules (no exceptions, stop and report if one cannot be kept):
- Reach it only through `model/pc_ps.sh` (PowerShell over ssh) and scp. Before EVERY Blender start run
  `Get-Process DCS -ErrorAction SilentlyContinue`: if DCS is running, wait (sleep 5 min, look again), never work around it.
- Blender = `E:\Blender\blender-4.5.18-windows-x64\blender.exe -b` (headless) only. Your folder =
  `E:\Blender\work\mq25\mq25_r0\` (create it; scripts go in `mq25_r0\scripts\` under their own names). Read
  anything under `mq25\`; write NOTHING outside `mq25_r0\`. Never touch DCS, Saved Games, OMM, Downloads,
  the folders of other projects (another job is using the PC's graphics card: no GPU renders, no long jobs; one Blender at a time).
- No DCS start, no ModelViewer, nothing installed.

Today `model/finish_shahed.py` swaps each textured material to ED's default EDM material and links ONLY Base Color (and
Emissive for glow). The remodel needs, on material `Airframe`: base color + tangent-space normal map + RoughMet
(R = ambient occlusion, G = roughness, B = metallic), and smooth shading with hard edges where marked. Find out exactly how
ED's Blender exporter wants that (source on the Linux box: `model/ed-exporter-src`; the installed add-on on the PC is
`io_scene_edm`; ED's material node group inputs are printed by finish_shahed.py as `inputs`), then prove it end to end:
1. `model/remodel/finish_r.py`: a copy of `finish_shahed.py`'s material swap + export (keep its behavior for `Drogue` /
   `DrogueGlow` byte-for-byte in effect), plus Normal and RoughMet links for `Airframe` taken from image nodes that the
   first stage leaves in the material (define the convention: node names / image names, e.g. `mq25_navy_tps`,
   `mq25_nm`, `mq25_roughmet`; say which color space each image must have). Skip the preview renders (flag).
2. Test on a copy of the 0.37 blend (`mq25\mq25_v37\mq25.blend` -> `mq25_r0\`), with flat placeholder normal and
   RoughMet images: export, bring `mq25.edm` to `model/remodel/out_r0/`, and show with the EDM reader (`model/edmtol.py`,
   see `check_contract.py`) that material `Airframe` now carries the extra texture slots (which slot numbers, which names),
   that `python3 check_contract.py out_r0/mq25.edm` still passes everything else, and that the vertex format has what a
   normal map needs (tangents? second UV? say what the exporter writes).
3. Normals: build a small test object in the same file with (a) shade-smooth + edges marked sharp, (b) custom split
   normals, (c) a mirrored half; export; read the vertex normals back from the EDM and say which of these survive
   export, and whether the exporter splits vertices at sharp edges / UV seams (vertex count before and after). This decides
   how every part worker shades its meshes: give one clear rule.
4. Texture names: which DDS file names the game will ask for (normal and RoughMet), what `description.lua` lines a livery
   needs for them (look at how ED liveries list `"Airframe", 1 / 13 ...` rows; the three existing ones are in
   `mod/V224_Drones/Liveries/V224_MQ25/`), and the texconv formats to use (normal map: BC5 or BC7? RoughMet: BC7 linear?).
   Cite where you found each answer (exporter source line, ED documentation, an ED model read with the reader). If
   something cannot be proven without starting DCS, say so plainly: nobody starts DCS in this job.
5. Level of detail: does ED's exporter support LOD nodes (search the source), what a 3-level scheme would cost in
   build steps and triangles for a ~90,000-triangle aircraft. Half a page, no building.
Deliver: `finish_r.py`, `EXPORT-NOTES.md` (the rules above, short, with proofs), the test EDM in `out_r0/`. Clean up:
leave `mq25_r0\` on the PC with only your scripts, the test blend and its outputs; nothing running.
