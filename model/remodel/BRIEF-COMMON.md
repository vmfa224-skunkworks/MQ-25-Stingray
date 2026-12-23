<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# MQ-25 remodel: rules for every worker (read first, 2 minutes)

Job: `docs/BRIEF-REMODEL.md` (the orchestrator's brief; read "What must not change",
"What to build", "Another session is working on this aircraft tonight").

- Write ONLY inside `model/remodel/` (and pictures into `(status page)/img/`). Every other
  file in the repository is read-only for you: another session has uncommitted work in `model/`, `release/`, `ground/`, `the project log`.
  No git commands that write (no add, commit, stash, checkout, restore). No messages to other sessions.
- Never touch the owner's PC (the Windows build PC) unless your brief says so. Blender for you = the Linux box, headless, CPU only:
  `${BLENDER:-blender} -b ...`. Other jobs share this box: one Blender at a time per worker, low render sizes
  while iterating (1280 px wide, EEVEE if it works headless here, else Workbench or Cycles at <= 32 samples), no job over ~3 min.
  Scripts must ALSO run unchanged in Blender 4.5.18 (the PC export build): no Blender-5-only API without a 4.5 fallback
  (see `_fcurves` in `model/render_chain37.py` for the action API difference).
- Axes (Blender): +X forward, +Y LEFT, +Z up, meters. Origin and all fixed points: `CONTRACT.md` (when it exists) and `layout.py`.
- Everything is built by script. No hand editing, no downloaded meshes. Public photos and public figures only.
- DCS culls back faces: every face normal must point outward; closed solids must be manifold. Look at your own renders
  (Read tool on the PNG) before you call a part done, with back-face culling ON.
- Scratch files: `SCRATCH/<your-name>/` (the Linux box /tmp is RAM shared by all sessions: keep it
  small, delete it when done). Anything worth keeping goes in `model/remodel/`.
- American spelling in anything a person reads.
- Final report to the orchestrator: what you made (paths), what you checked and how, numbers (triangles, objects), what is
  NOT done or uncertain. Short, technical, no padding.
- **The owner's own reference pictures are in `model/remodel/ref/owner/` (README.md there). Look at all nine before modelling
  anything (Read tool). They outrank web sources.**
