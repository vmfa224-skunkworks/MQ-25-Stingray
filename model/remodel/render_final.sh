#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
# render_final.sh FILE.blend OUTDIR : the final review set: flight views hose trailed + gear up, gear views gear down
B=${BLENDER:-blender}; H=$(cd "$(dirname "$0")" && pwd)
$B -b "$1" -P $H/render_r.py -- --out "$2" --views receiver,receiver_close,rear34_left_low,front34,side_left,top,underside,store_close,inlet,nozzle_tail --args "42=1,0=0,3=0,5=0" 2>&1 | grep -i "VIEW\|MISSING\|error"
$B -b "$1" -P $H/render_r.py -- --out "$2" --views gear_nose,gear_main_left --args "0=1,3=1,5=1" 2>&1 | grep -i "VIEW\|MISSING\|error"
