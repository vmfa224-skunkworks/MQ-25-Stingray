<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Worker brief: the PC chain (Blender 4.5.18 + ED exporter), dry run first, then the real R1 export

Read `BRIEF-COMMON.md`, `CONTRACT.md` (all, amendments A1-A6), `EXPORT-NOTES.md`, `NOTES-assembly.md`, `OLD-CHAIN-INTERFACE.md`
section 4 (add_drogue), and the old chain script `model/pc_build_mq25_v37.ps1` (the pattern you follow). You are the one
worker allowed on the owner's PC, under these rules (no exceptions; stop and report if one cannot be kept):
- Reach it only through `model/pc_ps.sh` (PowerShell over ssh; multi-line scripts on stdin, `model/pc_ps.sh - <<'EOF'`) and
  scp. Before EVERY Blender or texconv start: `Get-Process DCS -ErrorAction SilentlyContinue`; if DCS runs, wait (sleep
  5 min, look again), never work around it. One Blender at a time; if another job's Blender is running, wait for it.
- Blender = `E:\Blender\blender-4.5.18-windows-x64\blender.exe -b` only. Your folder = `E:\Blender\work\mq25\mq25_r1\`
  (scripts in `mq25_r1\scripts\`, including YOUR COPIES of the old stages you run: `add_drogue.py` and
  `add_fake_lights.py` copied byte-for-byte from the Linux box `model/` as they are right now, plus `v224_fakelight.png`,
  `mq25_drogue.png` from `mq25\mq25_v37\`). Read anything under `mq25\`; write NOTHING outside `mq25_r1\`.
  Never touch DCS, Saved Games, OMM, Downloads, the folders of other projects. GPU ALLOWED (owner 2026-12-22 22:23: "use the GPU bro"):
  Cycles bakes and renders on the card, texconv without `-nogpu`; another job shares the card, so look at
  `nvidia-smi` first and do not start a GPU job that would not fit beside what is running.
- No DCS start, no ModelViewer, nothing installed, nothing published.

Step 1, dry run (geometry only, no paint yet): on the PC run `test_rlib.py`, then `build_mq25_r.py`, then your copy of
`add_drogue.py --chain --segments 24 --drogue-png ...`, `lights_r.py`, `add_fake_lights.py --lights lights_mq25_r.json`,
`finish_r.py` with placeholder maps or its no-maps switch (the exporter needs a UV layer: give the airframe a throwaway
one in a scratch step of your own if the paint stages are not ready, and say so). Bring `mq25.edm` to
`model/remodel/out_r1/dry/` and run:
  `python3 check_contract.py out_r1/dry/mq25.edm --amend out_r1/contract_amend.json`
  `python3 ../check_chain37.py out_r1/dry/mq25.edm ../out/mq25_v35b/mq25.edm ../out/mq25_v37/chain37_poses.json` (it prints, no
  exit code: diff its output against `../out/mq25_v37/check_chain37.txt` and explain every changed line)
  a back-face test on the EDM in the manner of `model/check_facing35.py` (read it) for every airframe render node:
  share of triangles facing outward, any part inside out.
Every Blender 4.5 incompatibility you hit in a part file or stage: fix it in place ONLY if it is an API difference with no
effect on the shape (say what you changed, file and line); anything else comes back to the orchestrator.
Report the dry run before step 2 (send your report, you will be resumed).

Step 2, the real export (when the orchestrator says the paint stages are final): full chain with `uv_r.py`, `livery_r.py`,
`detail_r.py` in the order `NOTES-surface.md` gives, 4096 textures, texconv to BC7 (`-f BC7_UNORM -m 0 -y`,
`--ignore-srgb` for `mq25_nm` and `mq25_roughmet`), one script `model/remodel/pc_build_mq25_r1.ps1` that does it all and
aborts if DCS runs. Bring back to `model/remodel/out_r1/`: `mq25.edm`, the `dds/` folder, `pipe.log`, the three livery
PNGs, the final `mq25.blend`. Run all three checks again, plus `edm_tangents.py` to make `out_r1/tan/mq25.edm` (and check
that one too). Triangles, render nodes, vertices, file size against 0.37 in a table.
Then render the final set on the PC blend or on the Linux box (whichever works: a 4.5 blend opens in 5.2) with `render_r.py`,
textured, culling on: flight views with `--args "42=1"` (hose trailed, gear up), gear views with `0=1,3=1,5=1`, and build
`sheet.py out_old <new> out_r1/sheet_r1_final.png` (the old set was rendered at its saved pose: re-render the old flight
views with the same `--args` first so the pairs match). LOOK at every pair.
Leave on the PC: `mq25_r1\` with scripts, blends, outputs. Nothing running. Report with tables.
