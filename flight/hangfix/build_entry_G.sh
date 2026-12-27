#!/bin/bash
# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
# Writes flight/hangfix/entry_G.lua: test type V224_MQ25G = V224_MQ25F with the lights left on (see ../CLIENT-HANG.md).
# Applies nothing: output stays in flight/hangfix/.
set -e
R=$(cd "$(dirname "$0")/../.." && pwd)
python3 $R/model/remodel/entry_r4.py --test-type V224_MQ25G --round R5 --shape mq25g --shells --textures --liveries --out $R/flight/hangfix/entry_G.lua --only \
 'engines_nozzles={{pos={-7.62,0.12,0},elevation=0,diameter=0.9,exhaust_length_ab=8.629,exhaust_length_ab_K=0.76,smokiness_level=0.02,engine_number=1}}' \
 'fires_pos={{-0.5,0.4,0},{-1.0,0.45,3.0},{-1.0,0.45,-3.0},{-1.0,0.5,4.0},{-1.0,0.5,-4.0},{-1.2,0.8,8.0},{-1.2,0.8,-8.0},{-6.5,0.4,0.5},{-6.5,0.4,-0.5},{-7.0,0.4,0.5},{-7.0,0.4,-0.5}}' \
 'crew_members={{ejection_seat_name=0,drop_canopy_name=0,pos={5.8,0.26,0},ejection_order=1}}' \
 'wing_tip_pos={-1.2,1.07,11.5}' \
 'shape_table_data=(function() local s=t.shape_table_data; s[1].fire={300,2}; return s end)()' \
 '+HumanRadio={frequency=127.5,editable=true,minFrequency=100.0,maxFrequency=156.0,modulation=MODULATION_AM}'
python3 $R/model/remodel/eval_entry.py $R/flight/hangfix/entry_G.lua > $R/flight/hangfix/eval_G.txt
diff $R/flight/hangfix/eval_F.txt $R/flight/hangfix/eval_G.txt || true
