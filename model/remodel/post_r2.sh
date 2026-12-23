#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
# post_r2.sh : after pc_build_mq25_r2.ps1: fetch the build, run every check on the plain and the tangent-filled EDM, render the final set from the EXPORTED EDM
cd "$(dirname "$0")"; O=out_r2; X=$1; mkdir -p $O/dds $O/tan $O/final $X; BL=${BLENDER:-blender}
B=${BUILD_HOST:?set BUILD_HOST to user@host of the Windows build machine}:E:/Blender/work/mq25/mq25_r2/build
scp -q "$B/mq25.edm" "$B/mq25.blend" "$B/mq25_*.png" "$B/*.json" "$B/pipe.log" $O/ && scp -q "$B/dds/*" $O/dds/ || { echo FETCH FAILED; exit 1; }
python3 edm_tangents.py $O/mq25.edm $O/tan/mq25.edm
for D in $O $O/tan; do echo "#### $D"
 python3 check_contract.py $D/mq25.edm --amend $O/contract_amend.json > $D/check_contract.txt; echo "contract exit $?: $(tail -1 $D/check_contract.txt)"; grep "C04\|C05 \|C06\|C52" $D/check_contract.txt | cut -c1-200
 python3 ../check_chain37.py $D/mq25.edm ../out/mq25_v35b/mq25.edm ../out/mq25_v37/chain37_poses.json > $D/check_chain37.txt; cmp $D/check_chain37.txt ../out/mq25_v37/check_chain37.txt && echo "chain identical to 0.37"
 python3 check_facing_r.py $D/mq25.edm > $D/check_facing.txt; echo "facing exit $?: $(tail -1 $D/check_facing.txt)"; grep "(root)" $D/check_facing.txt; python3 edm_nodes.py $D/mq25.edm; done
$BL -b --python-exit-code 1 -P check_hose_cup.py -- $O/mq25.edm 2>&1 | grep -v "^$" > $O/check_hose_cup.txt; sed -n 1,20p $O/check_hose_cup.txt
for p in "fly 42=1,72=1" "gear 0=1,3=1,5=1,72=1"; do set -- $p; $BL -b --python-exit-code 1 -P edm_to_blend.py -- --edm $O/mq25.edm --mats $O/mq25.blend --out $X/$1.blend --args $2 2>&1 | grep EDM2; done
R="$BL -b $X/fly.blend -P render_r.py -- --out"; g() { grep -i "VIEW\|MISSING\|error"; }
$R $O/final --views receiver,receiver_close,rear34_left_low,front34,side_left,top,underside,store_close,inlet,nozzle_tail --cam "side_right=0,-34,0:0,0,0:70" --cam "finroot=-9.5,5.0,2.6:-6.3,1.3,0.6:50" --cam "finroot_low=-10.5,4.5,-0.9:-6.3,1.4,0.5:50" --cam "wingroot_up=1.5,6.5,2.8:-0.8,2.4,0.6:45" --cam "wingroot_low=-4.5,5.5,-1.6:-0.8,2.4,0.3:45" 2>&1 | g
$BL -b $X/gear.blend -P render_r.py -- --out $O/final --views gear_nose,gear_main_left 2>&1 | g
for l in navy_gray navy_test_orange; do $R $O/final --tag $l --png $O/mq25_$l.png --views front34,side_left 2>&1 | g; done
python3 sheet.py out_old_final $O/final $O/sheet_r2_final.png --labels "old 0.37,new R2" --views receiver,receiver_close,rear34_left_low,front34,side_left,top,underside,store_close,gear_nose,gear_main_left,inlet,nozzle_tail
