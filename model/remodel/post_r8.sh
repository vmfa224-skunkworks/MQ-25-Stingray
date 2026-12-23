#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
# post_r8.sh SCRATCH_DIR : after pc_build_mq25_r8.ps1. Fetch the build, repair the baked-hose keys, fill tangents, run every check on the plain and the
# tangent-filled EDM and on the folded static, render the final sets FROM THE EXPORTED EDMs, copy them to the page. Exit 1 when a check failed.
#   out_r8/mq25_raw.edm = exporter output   mq25_hosefix.edm = hose keys repaired   mq25_turbfix.edm = turbine keys too   mq25.edm = every other key too (ship)   tan/ = the same with tangents   mq25_folded.edm = static
# An earlier export in out_r8/ must be moved aside first. Keys: EXPORT-NOTES.md sections 8 and 9.
# NOFETCH=1: use the files that are there.  NORENDER=1: checks only.  OUT=folder, PAGE=folder: for a trial, not out_r8 / the page.
cd "$(dirname "$0")"; O=${OUT:-out_r8}; X=${1:?scratch folder for the temporary blends}; BL=${BLENDER:-blender}; PAGE=${PAGE:-page_img}; mkdir -p $PAGE
B=${BUILD_HOST:?set BUILD_HOST to user@host of the Windows build machine}:E:/Blender/work/mq25/mq25_r8/build; REF=out_r2/mq25.edm; BAD=""; mkdir -p $X $O; PK=$(python3 -c "import layout as L; p=L.GEAR_PARKED; print('1=%.6f,4=%.6f,6=%.6f' % (p['nose'], p['main'], p['main']))") || exit 1      # parked struts, for every gear-down picture
ck() { if [ "$1" = 0 ]; then echo "ok     $2"; else echo "FAILED $2 (exit $1)"; BAD="$BAD | $2"; fi; }
[ -z "$NOFETCH" ] && [ -e $O/mq25_raw.edm ] && { echo "$O holds an export: move it aside first (or NOFETCH=1)"; exit 1; }
if [ -z "$NOFETCH" ]; then      # a dry build of the assembly worker may sit in out_r3/: its files are replaced, its folders stay
 rm -rf $O/dds $O/tan $O/final; mkdir -p $O/dds $O/tan $O/final
 scp -q "$B/mq25.edm" $O/mq25_raw.edm && scp -q "$B/mq25_folded.edm" "$B/mq25.blend" "$B/mq25_folded.blend" "$B/mq25_*.png" "$B/*.json" "$B/pipe.log" $O/ && scp -q "$B/dds/*" $O/dds/ || { echo FETCH FAILED; exit 1; }
fi
mkdir -p $O/tan $O/final; OA=$(realpath $O); mv -f $O/hose_bake.json $O/hose_bake_used.json 2>/dev/null; BAKE=$OA/hose_bake_used.json
[ -s $BAKE ] || { echo "no bake file from the build"; exit 1; }
echo "bake of the build: $(md5sum < $BAKE)   in push.txt: $(grep -a hose_bake.json $O/pipe.log | head -1)"
cmp -s $BAKE "${HOSE_BAKE:-}" || echo "NOTE: the hose job's bake file has changed since the build (their --built-from path in edm_restore_keys38.py can follow without a PC run)"

echo; echo "#### key repair + tangents"
rm -f $O/mq25.edm $O/mq25_hosefix.edm $O/mq25_turbfix.edm; python3 ../edm_restore_keys38.py $O/mq25_raw.edm $O/mq25_hosefix.edm $BAKE; ck $? "hose key repair"; [ -s $O/mq25_hosefix.edm ] || exit 1
TK=$O/turbine_keys.json; [ -s $TK ] || { echo "no turbine_keys.json from the build"; exit 1; }
echo "as the exporter wrote it (a FAIL here is the known thinning):"; python3 edm_check_turbine_keys.py $O/mq25_raw.edm $TK | tee $O/check_turbine_raw.txt
python3 edm_restore_turbine_keys.py $O/mq25_hosefix.edm $O/mq25_turbfix.edm $TK; ck $? "turbine key repair"; [ -s $O/mq25_turbfix.edm ] || exit 1
AK=$O/anim_keys.json; [ -s $AK ] || { echo "no anim_keys.json from the build"; exit 1; }
echo "all other keys as the exporter wrote them (a FAIL here is the thinning, repaired next):"; python3 edm_check_keys.py $O/mq25_turbfix.edm $AK | tee $O/check_keys_raw.txt | cut -c1-200
python3 edm_restore_keys.py $O/mq25_turbfix.edm $O/mq25.edm $AK; ck $? "key repair, all moving nodes"; [ -s $O/mq25.edm ] || exit 1
for f in mq25 mq25_folded; do python3 edm_tangents.py $O/$f.edm $O/tan/$f.edm; ck $? "tangents $f"; done
# the amend file of the build, with the bake file of the build for arguments 950-952 (the checker would read the live one)
python3 - $O/contract_amend.json $BAKE $O/contract_amend_used.json <<'P'
import json, sys
a = json.load(open(sys.argv[1])); a['baked_hose']['required'] = True
for k, t in a['baked_hose']['args'].items(): a['added_args'][k] = dict(baked=True, table=t, bake=sys.argv[2], amendment='A9')
json.dump(a, open(sys.argv[3], 'w'), indent=1)
P
ck $? "amend file"; SL=$(python3 -c "import json;t=json.load(open('$BAKE'))['tables'][0];assert t['name']=='slinky';print(t['keys'][t['pay'].index(max(t['pay']))])")

for D in $O $O/tan; do echo; echo "#### $D/mq25.edm"
 python3 edm_check_turbine_keys.py $D/mq25.edm $TK > $D/check_turbine_keys.txt; ck $? "$D turbine keys"; cat $D/check_turbine_keys.txt
 python3 edm_check_keys.py $D/mq25.edm $AK > $D/check_keys.txt; ck $? "$D keys of every moving node"; tail -1 $D/check_keys.txt
 python3 check_contract.py $D/mq25.edm --amend $O/contract_amend_used.json > $D/check_contract.txt; ck $? "$D contract"; tail -1 $D/check_contract.txt; grep "FAIL\|^C04\|^C05 \|^C06\|^C17\|^C20\|^C30\|^C38\|^C40\|^C52\|^C5[4-9]\|^C60" $D/check_contract.txt | cut -c1-260
 python3 check_fold_lights.py $D/mq25.edm --amend $O/contract_amend.json --log $O/pipe.log > $D/check_fold_lights.txt; ck $? "$D tip lights ride on argument 8 (2 = undecided; fallback: EXPORT-NOTES.md)"; grep "FAIL\|merged\|FOLD LIGHTS" $D/check_fold_lights.txt
 python3 ../check_chain38.py $D/mq25.edm $REF $BAKE > $D/check_chain38.txt; ck $? "$D hose chain ran (no verdict of its own: compare with out_r1h38b/check_chain38.txt)"; grep "identical keys\|other args\|worst\|gap" $D/check_chain38.txt | cut -c1-230
 python3 check_facing_r.py $D/mq25.edm > $D/check_facing.txt; echo "facing exit $? (1 is known: open edges where the exporter dropped slivers, 21 on R2; outward must be 1.0000)"; grep -q "outward 1.0000" $D/check_facing.txt; ck $? "$D facing"; tail -1 $D/check_facing.txt
 python3 edm_nodes.py $D/mq25.edm; ck $? "$D index ranges"
 python3 check_doors_r.py $D/mq25.edm > $D/check_doors.txt; ck $? "$D doors ran"; tail -15 $D/check_doors.txt; done
python3 strike_r5.py $O/mq25.edm > $O/strike.txt; ck $? "strike angles and open bay doors ran"; cat $O/strike.txt
$BL -b $O/mq25.blend -P check_hook_r5.py > $O/check_hook.txt 2>&1; ck $? "hook bay in the final blend: closed doors, sweep of argument 25"; grep "FAIL\|rays\|swing\|HOOK BAY" $O/check_hook.txt | cut -c1-220
$BL -b $O/mq25.blend -P check_r6.py -- --old $OA/../out_r5/mq25.blend > $O/check_r6.txt 2>&1; ck $? "moving surfaces, fins, launch bar in the final blend"; grep "FAIL\|^PASS\|CHECK\|TAIL\|R6 SURF" $O/check_r6.txt | cut -c1-260
SLMAXPAY=$SL $BL -b --python-exit-code 1 -P check_hose_cup_r1h38.py -- $OA/mq25.edm > $O/check_hose_cup.txt 2>&1; ck $? "hose in the store cup ran"
awk '/^ *(baked .*)?[0-9.]+ +-?[0-9]+ +-?[0-9]+ +-?[0-9.]+ +\(/ {for(i=1;i<=NF;i++) if($i ~ /^\(/){v=$(i-1); o=$NF; if(n==0||v<m)m=v; if(o>w)w=o; n++; break}} END{printf "hose cup: %d poses with hose there, smallest gap %.1f mm, most overlapping triangles %d (R1 + 0.38: 5.9 mm, 0)\n",n,m,w; exit !(n>20&&m>0&&w==0)}' $O/check_hose_cup.txt; ck $? "hose clear of the cup"
$BL -b $O/mq25.blend --python-exit-code 1 -P find_uv_overlap.py 2>&1 | grep OVERLAP > $O/check_uv_overlap.txt; head -2 $O/check_uv_overlap.txt | cut -c1-300; grep -o '"overlap_texels": [0-9]*' $O/uv_report.json

for D in $O $O/tan; do echo; echo "#### $D/mq25_folded.edm"
 python3 check_static_r.py $D/mq25_folded.edm --aircraft $D/mq25.edm --report $O/mq25_folded.json > $D/check_static.txt; ck $? "$D static"; cut -c1-300 $D/check_static.txt
 python3 check_facing_r.py $D/mq25_folded.edm > $D/check_facing_static.txt; grep -q "outward 1.0000" $D/check_facing_static.txt; ck $? "$D static facing"; tail -1 $D/check_facing_static.txt
 python3 edm_nodes.py $D/mq25_folded.edm; ck $? "$D static index ranges"; done
echo; python3 size_table_r.py "0.37=../out/mq25_v37/mq25.edm" R1=out_r1/mq25.edm R2=out_r2/mq25.edm R3=out_r3/mq25.edm R4=out_r4/mq25.edm R5=out_r5/mq25.edm R6=out_r6/mq25.edm R7=out_r7/mq25.edm "R8=$O/mq25.edm" "R8 folded static=$O/mq25_folded.edm" | tee $O/size_table.md; ls -l $O/dds | awk 'NF>5{print $5,$9}'
for t in mq25_navy_tps mq25_navy_gray mq25_navy_test_orange mq25_nm mq25_roughmet mq25_drogue mq25_turbine_blur v224_fakelight; do [ -s $O/dds/$t.dds ]; r=$?; [ $r = 0 ] || ck $r "texture $t.dds"; done

if [ -z "$NORENDER" ]; then echo; echo "#### renders from the EDMs"
 e2b() { $BL -b --python-exit-code 1 -P edm_to_blend.py -- --edm $OA/$1.edm --mats $OA/mq25.blend --out $X/$2.blend --args "$3" 2>&1 | grep EDM2; ck ${PIPESTATUS[0]} "EDM to blend $2"; }
 e2b mq25 fly 0=0,3=0,5=0,8=0,42=1,72=1,41=0.01; e2b mq25 gear 0=1,3=1,5=1,8=0,72=1,$PK; e2b mq25 fold 0=1,3=1,5=1,8=1,$PK; e2b mq25 half 0=1,3=1,5=1,8=0.5,$PK
 e2b mq25 trap 0=1,3=1,5=1,25=1,72=1; e2b mq25 cat 0=1,3=1,5=1,$PK,85=0.8,72=1; e2b mq25 deck 0=1,3=1,5=1,8=1,25=1,$PK; e2b mq25 steer 0=1,3=1,5=1,$PK,2=0.6,101=0.1;  e2b mq25_folded static ""
 g() { grep -i "VIEW\|MISSING\|error"; }; F=$O/final; R() { b=$1; shift; $BL -b $X/$b.blend -P render_r.py -- --out $F "$@" 2>&1 | g; }
 TURB="turbine=5.2,5.6,-0.2:2.9,3.5,-0.84:60"
 R fly --views receiver,receiver_close,rear34_left_low,front34,side_left,top,underside,store_close,inlet,nozzle_tail --cam "side_right=0,-34,0:0,0,0:70" --cam "finroot=-9.5,5.0,2.6:-6.3,1.3,0.6:50" --cam "finroot_low=-10.5,4.5,-0.9:-6.3,1.4,0.5:50" --cam "wingroot_up=1.5,6.5,2.8:-0.8,2.4,0.6:45" --cam "wingroot_low=-4.5,5.5,-1.6:-0.8,2.4,0.3:45" --cam "$TURB" --cam "foldline_top=-1,4.4,6:-1,4.41,0.8:60" --cam "foldline_low=1.5,7.5,-1.5:-0.9,4.4,0.7:50" --cam "tip_left=1.5,13.5,1.8:-1.4,11.4,1.05:60" --cam "tip_right=1.5,-13.5,1.8:-1.4,-11.4,1.05:60"
 R gear --views gear_nose,gear_main_left --cam "turbine_ground=${TURB#*=}"
 R gear --tag parked --views none --cam "front34=17,13,2.6:0.4,0.8,-.1:38" --cam "rear34=-17,12,1.2:-1.2,0.8,-.1:38" --cam "hook=-9.5,-3.4,-1.1:-6.1,0,-.35:45"
 R trap --tag trap --views none --cam "rear34=-15,10,-1.0:-3.0,0.4,-.5:38" --cam "hook=-9.8,-4.2,-1.3:-6.0,0,-1.0:42"       # struts extended, hook down = on the approach
 R cat --tag cat --views gear_nose; R deck --tag deck --views none --cam "rear34=-15,-10,3.0:-1.6,0,0.6:42" --cam "front34=17,13,5.0:0,0.4,0.6:42"; R steer --tag steer --views gear_nose
 R fly --tag stencil --views none --cam "nose_left=5.5,7.5,1.5:3.1,1.1,.55:42" --cam "hook=-9.4,4.4,-1.5:-6.88,1.0,0.05:85"
 R fly --tag fly --views none --cam "hook=-9.5,-3.0,-3.2:-6.1,0,-.3:45" --cam "belly=-6.2,0.01,-5.5:-6.0,0,-.3:42"
 e2b mq25 bay 0=1,3=1,5=1,25=0.15,72=1; R bay --tag bay --views none --cam "rear34=-10,4.5,-1.6:-6.1,0,-.35:45" --cam "into=-5.2,.5,-2.0:-6.3,0,0:38"
 GD=0=1,3=1,5=1; e2b mq25 app $GD,25=1,9=1,10=1,72=1; R app --tag approach --views none --cam "rear_right=-17,-12,-1.2:-1.0,-1.2,0:36" --cam "left=-6,24,-0.6:-1.5,0,-.2:50"      # struts extended = in the air
 e2b mq25 brk $GD,$PK,21=1,9=1,10=1,72=1; R brk --tag surfaces --views none --cam "spoilers=-7,9.5,3.2:-1.2,6.8,.8:40" --cam "flaps_low=-6.5,10,-1.2:-1.4,7.6,.7:40"
 e2b mq25 roll 0=0,3=0,5=0,11=0.5,12=-0.5,42=1,72=1; R roll --tag surfaces --views none --cam "aileron_right=-7,-12.5,2.4:-1.5,-8.6,.8:40" --cam "aileron_left=-7,12.5,2.4:-1.5,8.6,.8:40"
 e2b mq25 rud $GD,$PK,8=1,17=1,18=1; R rud --tag deck --views none --cam "rudder=-15,-7,2.4:-5.5,0,1.0:42"
 e2b mq25 pitch 0=0,3=0,5=0,15=-0.75,16=-0.75,42=1,72=1; e2b mq25 rollf 0=0,3=0,5=0,11=1,12=-1,15=0.2,16=0.2,42=1,72=1; for q in pitch rollf; do R $q --tag fins_$q --views none --cam "rear=-15,6,3.0:-5.8,0.3,.7:46"; done
 e2b mq25 podair $GD; R podair --tag pod --views none --cam "air_gear_down=5.2,5.6,-0.2:2.9,3.5,-0.84:60"
 e2b mq25 barc $GD,1=1,4=$(python3 -c "import layout as L;print(L.GEAR_PARKED['main'])"),6=$(python3 -c "import layout as L;print(L.GEAR_PARKED['main'])"),85=0.73,72=1; R barc --tag bar073 --views gear_nose
 FC=(--views none --cam "front34=17,13,5.0:0,0.4,0.6:42" --cam "nose_on=32,0,1.2:0,0,0.8:70" --cam "side=0,34,1:0,0,0.7:70" --cam "top=-0.1,0,40:-0.1,0,0:70" --cam "rear34=-16,-11,6:-1,0,0.8:42" --cam "joint=2.5,8.5,2.6:-1.0,4.0,0.9:45" --cam "joint_right=2.5,-8.5,2.6:-1.0,-4.0,0.9:45")
 TS=""; for v in 0 0.005 0.01 0.015; do e2b mq25 t41 0=0,3=0,5=0,42=1,41=$v; R t41 --views none --res 900x900 --cam "turbine41_$v=4.55,4.25,-0.52:3.175,3.5,-0.84:78"; TS="$TS $F/turbine41_$v.png"; done; rm -f $X/t41.blend
 python3 strip.py $F/turbine41_strip.png $TS; rm -f $TS
 R fold --tag folded "${FC[@]}"; R half --tag half "${FC[@]}"; R static --tag static "${FC[@]}"
 for l in navy_gray navy_test_orange; do R fly --tag $l --png $O/mq25_$l.png --views front34,side_left; done
 python3 sheet.py out_r7/final $F $O/sheet_r8_final.png --labels "R7,R8" --views receiver,receiver_close,rear34_left_low,front34,side_left,top,underside,store_close,gear_nose,gear_main_left,inlet,nozzle_tail
 python3 sheet.py $F $F $O/sheet_r8_static.png --tag-old folded --tag-new static --labels "aircraft at argument 8 = 1,folded static" --views front34,nose_on,side,top,rear34,joint
 for f in $F/*.png; do cp $f $PAGE/r8_final_$(basename $f); done; cp $O/sheet_r8_final.png $PAGE/r8_final_sheet.png; cp $O/sheet_r8_static.png $PAGE/r8_final_sheet_static.png
fi
echo; [ -z "$BAD" ] && echo "R8 POST: every check passed" || { echo "R8 POST FAILED: ${BAD# | }"; exit 1; }
