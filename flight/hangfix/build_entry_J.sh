#!/bin/bash
# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
# V224_MQ25J = V224_MQ25H + a speed brake (flight/FLIGHT-MODEL.md section 3D). Same command twice: client entry (with the Textures and Liveries mounts) and server entry (without).
# Applies nothing: output stays in flight/hangfix/.
set -e
R=$(cd "$(dirname "$0")/../.." && pwd); K=$R/flight/hangfix
ONLY=(
 'engines_nozzles={{pos={-7.62,0.12,0},elevation=0,diameter=0.9,exhaust_length_ab=8.629,exhaust_length_ab_K=0.76,smokiness_level=0.02,engine_number=1}}'
 'fires_pos={{-0.5,0.4,0},{-1.0,0.45,3.0},{-1.0,0.45,-3.0},{-1.0,0.5,4.0},{-1.0,0.5,-4.0},{-1.2,0.8,8.0},{-1.2,0.8,-8.0},{-6.5,0.4,0.5},{-6.5,0.4,-0.5},{-7.0,0.4,0.5},{-7.0,0.4,-0.5}}'
 'crew_members={{ejection_seat_name=0,drop_canopy_name=0,pos={5.8,0.26,0},ejection_order=1}}'
 'wing_tip_pos={-1.2,1.07,11.5}'
 'shape_table_data=(function() local s=t.shape_table_data; s[1].fire={300,2}; return s end)()'
 '+HumanRadio={frequency=127.5,editable=true,minFrequency=100.0,maxFrequency=156.0,modulation=MODULATION_AM}'
 'bank_angle_max=45'
 'has_speedbrake=true'
 'SFM_Data.aerodynamics.cx_brk=0.05'
)
python3 $R/model/remodel/entry_r4.py --test-type V224_MQ25J --round R5 --shape mq25j --shells --textures --liveries --out $K/entry_J.lua --only "${ONLY[@]}"
python3 $R/model/remodel/entry_r4.py --test-type V224_MQ25J --round R5 --shape mq25j --shells --out $K/servertype/V224_MQ25J/entry.lua --only "${ONLY[@]}"
python3 $R/model/remodel/eval_entry.py $K/entry_J.lua > $K/eval_J.txt
