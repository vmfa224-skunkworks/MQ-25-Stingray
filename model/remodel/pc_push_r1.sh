#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
# copy every script, the decal art and the unchanged old stages to the PC (only into mq25_r1\)
set -e
R=$(cd "$(dirname "$0")" && pwd); M=$(dirname "$R"); T=${BUILD_HOST:?set BUILD_HOST to user@host of the Windows build machine}:E:/Blender/work/mq25/mq25_r1
cd "$R"; scp -q layout.py rlib.py test_rlib.py lightpos_r.py part_*.py build_mq25_r.py lights_r.py lights_mq25_r.json finish_r.py surf_r.py uv_r.py livery_r.py detail_r.py decals_mq25_r.json render_r.py $M/add_drogue.py $M/add_fake_lights.py $T/scripts/
scp -q -r $M/decals $T/
md5sum part_wing_tail.py; date
