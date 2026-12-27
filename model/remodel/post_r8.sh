#!/bin/bash
# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
# post_r8.sh : after pc_build_mq25_r8.ps1. Fetch the build and check the final blends and textures. Exit 1 when a check failed.
#   out_r8/mq25.edm, mq25_folded.edm = as the exporter wrote them
# An earlier export in out_r8/ must be moved aside first.  NOFETCH=1: use the files that are there.  OUT=folder: for a trial.
cd "$(dirname "$0")"; O=${OUT:-out_r8}; BL=${BLENDER:-blender}
B=${BUILD_HOST:?set BUILD_HOST to user@host of the Windows build machine}:E:/Blender/work/mq25/mq25_r8/build; BAD=""; mkdir -p $O
ck() { if [ "$1" = 0 ]; then echo "ok     $2"; else echo "FAILED $2 (exit $1)"; BAD="$BAD | $2"; fi; }
[ -z "$NOFETCH" ] && [ -e $O/mq25.edm ] && { echo "$O holds an export: move it aside first (or NOFETCH=1)"; exit 1; }
if [ -z "$NOFETCH" ]; then
 rm -rf $O/dds; mkdir -p $O/dds
 scp -q "$B/mq25.edm" $O/mq25.edm && scp -q "$B/mq25_folded.edm" "$B/mq25.blend" "$B/mq25_folded.blend" "$B/mq25_*.png" "$B/*.json" "$B/pipe.log" $O/ && scp -q "$B/dds/*" $O/dds/ || { echo FETCH FAILED; exit 1; }
fi
OA=$(realpath $O); mv -f $O/hose_bake.json $O/hose_bake_used.json 2>/dev/null; BAKE=$OA/hose_bake_used.json
[ -s $BAKE ] || { echo "no bake file from the build"; exit 1; }
echo "bake of the build: $(md5sum < $BAKE)   in push.txt: $(grep -a hose_bake.json $O/pipe.log | head -1)"

$BL -b $O/mq25.blend --python-exit-code 1 -P check_hook_r5.py > $O/check_hook.txt 2>&1; ck $? "hook bay in the final blend"
if [ -e $OA/../out_r5/mq25.blend ]; then $BL -b $O/mq25.blend -P check_r6.py -- --old $OA/../out_r5/mq25.blend > $O/check_r6.txt 2>&1; ck $? "moving surfaces, fins, launch bar in the final blend"
else echo "skipped: check_r6.py (compares with an earlier build that is not there)"; fi
$BL -b $O/mq25.blend --python-exit-code 1 -P find_uv_overlap.py 2>&1 | grep OVERLAP > $O/check_uv_overlap.txt; head -2 $O/check_uv_overlap.txt | cut -c1-300
for t in mq25_navy_tps mq25_navy_gray mq25_navy_test_orange mq25_nm mq25_roughmet mq25_drogue mq25_turbine_blur v224_fakelight; do [ -s $O/dds/$t.dds ] || ck 1 "texture $t.dds"; done
echo; [ -z "$BAD" ] && echo "R8 POST: every check passed" || { echo "R8 POST FAILED: ${BAD# | }"; exit 1; }
