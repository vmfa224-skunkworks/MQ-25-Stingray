#!/bin/bash
# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
# SERVER entry of V224_MQ25G (its client entry comes from build_entry_G.sh): the same command without the two mounts.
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
)
python3 $R/model/remodel/entry_r4.py --test-type V224_MQ25G --round R5 --shape mq25g --shells --out $K/servertype/V224_MQ25G/entry.lua --only "${ONLY[@]}"
