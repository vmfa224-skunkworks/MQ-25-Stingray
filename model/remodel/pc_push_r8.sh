#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
# R8: copy every script, the art and the unchanged old stages to the PC, only into mq25\mq25_r8\ . Run it again right before every build.
# The hose stage is the hose job's: ../add_drogue.py and hose_bake.json are taken fresh from there; their md5 goes into
# scripts\push.txt, which the build writes into pipe.log. post_r8.sh uses the bake file of the BUILD (fetched back), not the live one.
set -e -o pipefail
R=$(cd "$(dirname "$0")" && pwd); M=$(dirname "$R"); BAKE=${HOSE_BAKE:?set HOSE_BAKE to the path of hose_bake.json}; W='E:\Blender\work\mq25\mq25_r8'; T=${BUILD_HOST:?set BUILD_HOST to user@host of the Windows build machine}:E:/Blender/work/mq25/mq25_r8
cd "$R"; X=$(mktemp -d); trap 'rm -rf "$X"' EXIT
F="layout.py rlib.py test_rlib.py lightpos_r.py part_fuselage.py part_store.py part_gear.py part_hook.py carrier_r.py build_mq25_r.py uv_r.py livery_r.py detail_r.py surf_r.py decals_mq25_r.json lights_r.py lights_mq25_r.json fold_parent_r.py finish_r.py static_r.py render_r.py mq25_turbine_blur.png mq25_hook_stencil_dark.png $M/add_drogue.py $M/add_fake_lights.py $M/out/v224_fakelight.png $BAKE"
cp $F $X/; cp part_wing_tail_cs.py $X/part_wing_tail.py; cp layout_cs.py part_tail_cs.py $X/      # R8 = moving wing surfaces and fins (no roll on the fins), not the round selector of that name here
grep -q '^import part_tail_cs; part_tail_cs.apply' $X/part_wing_tail.py && ! grep -qi taileron $X/part_tail_cs.py && ! grep -qi elevon $X/part_wing_tail.py $X/layout_cs.py || { echo 'the wing or tail part is not the final R8 one'; exit 1; }
cp old/mq25_drogue.png $X/mq25_drogue.png      # the 0.37 picture: lights_r.py paints the strip cells into the copy in the build folder
for f in $X/*.py; do python3 -c "import ast,sys; ast.parse(open(sys.argv[1]).read(), sys.argv[1])" "$f"; done      # a worker still writing = stop here
grep -q ^f442489e <(md5sum $X/mq25_drogue.png) && grep -q ^0a5424d0 <(md5sum $X/v224_fakelight.png) || { echo "drogue / fakelight picture is not the one of R2"; exit 1; }
( date '+pushed %Y-%m-%d %H:%M:%S'; cd $X; md5sum -- * ) > $X/push.txt; sed -i '/ push.txt$/d' $X/push.txt
G=$("$M/pc_ps.sh" "if ((Test-Path $W) -and !(Test-Path $W\\scripts\\push.txt)) { 'FOREIGN' } else { 'OURS' }" 2>/dev/null | tr -d '\r' | grep -o 'FOREIGN\|OURS' | head -1) || true
[ "$G" = OURS ] || { echo "$W: ${G:-no answer from the PC} (a folder of that name that this script did not make is left alone)"; exit 1; }
"$M/pc_ps.sh" "New-Item -ItemType Directory -Force $W\\scripts | Out-Null; if (Get-Process blender -ErrorAction SilentlyContinue) { 'note: a Blender is running on the PC' }; Get-ChildItem $W\\scripts -File | Remove-Item" 2>&1 | grep -v 'CLIXML\|<Objs' || true
scp -q $X/* $T/scripts/; scp -q -r $M/decals $T/
cat $X/push.txt; echo "BAKE $(md5sum < $BAKE | cut -d' ' -f1)"
