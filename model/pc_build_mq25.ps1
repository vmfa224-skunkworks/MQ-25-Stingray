# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
# MQ-25 full rebuild on the PC (0.35b: basket mesh pitched onto the hose line; 0.35: old open basket back, coupling normals fixed (was inside out), render_drogue35 with back-face culling; 0.34: new basket + reel hose (add_drogue.py), drogue texture repaint, fake-light min size / range, render_drogue34.py review renders; 0.33: gear damage-cell shells in add_gear.py; 0.27: + add_lights.py; 0.26: + detail_bake.py; 0.24: hose hidden when stowed, basket tucks in; 0.23: + add_gear.py, livery 4096). Send with pc_ps.sh - < pc_build_mq25.ps1
if (Get-Process DCS -ErrorAction SilentlyContinue) { "DCS IS RUNNING - no Blender while he flies; aborted"; exit 1 }   # 0.34: owner rule
$ErrorActionPreference='Continue'
$B='E:\Blender\blender-4.5.18-windows-x64\blender.exe'
$TC='"C:\Tools\texconv.exe"'
$W='E:\Blender\work\mq25'; $D="$W\mq25_v35b"; $log="$D\pipe.log"; Remove-Item $log -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force "$D\dds" | Out-Null
cmd /c "$B -b -P $W\build_mq25.py -- --out $D >> $log 2>&1"
cmd /c "$B -b $D\mq25.blend -P $W\livery_bake.py -- --out $D --name mq25 --liveries navy_tps,navy_gray,navy_test_orange --size 4096 --decals $W\decals\mq25.json >> $log 2>&1"
cmd /c "$B -b $D\mq25.blend -P $W\detail_bake.py -- --out $D --name mq25 --liveries navy_tps,navy_gray,navy_test_orange --size 4096 >> $log 2>&1"
# 0.33+: drogue texture is painted on the Linux box (drogue_texture.py) and uploaded into the build dir; fall back to the previous build
if (!(Test-Path "$D\mq25_drogue.png")) { Copy-Item "$W\mq25_v35\mq25_drogue.png" $D }
cmd /c "$B -b $D\mq25.blend -P $W\add_drogue.py -- --out $D --drogue-png $D\mq25_drogue.png >> $log 2>&1"
cmd /c "$B -b $D\mq25.blend -P $W\add_gear.py -- --out $D >> $log 2>&1"
cmd /c "$B -b $D\mq25.blend -P $W\add_lights.py -- --out $D >> $log 2>&1"
cmd /c "$B -b $D\mq25.blend -P $W\add_fake_lights.py -- --lights $W\lights_mq25.json --tex $W\v224_fakelight.png --save $D\mq25.blend >> $log 2>&1"   # 0.28: ED-style fake light sprites
cmd /c "$B -b $D\mq25.blend -P $W\finish_shahed.py -- --out $D --name mq25 >> $log 2>&1"
foreach ($l in @('mq25_navy_tps','mq25_navy_gray','mq25_navy_test_orange','mq25_drogue')) { cmd /c "$TC -nologo -f BC7_UNORM -m 0 -y -o $D\dds $D\$l.png >> $log 2>&1" }
cmd /c "$TC -nologo -f BC7_UNORM -m 0 -y -o $D\dds $W\v224_fakelight.png >> $log 2>&1"
foreach ($l in @()) { cmd /c "$TC -nologo -f BC7_UNORM -m 0 -y -o $D\dds $D\$l.png >> $log 2>&1" }
foreach ($l in @('navy_tps','navy_gray','navy_test_orange')) { cmd /c "$B -b $D\mq25.blend -P $W\render_livery.py -- --out $D --name mq25 --png $D\mq25_$l.png --tag $l >> $log 2>&1" }
cmd /c "$B -b $D\mq25.blend -P $W\render_tail.py -- --out $D --png $D\mq25_navy_tps.png >> $log 2>&1"   # 0.27: port/starboard tail views
cmd /c "$B -b $D\mq25.blend -P $W\render_drogue35.py -- --out $D --png $D\mq25_navy_tps.png >> $log 2>&1"   # 0.35: drogue review renders, back faces culled like DCS
Select-String -Path $log -Pattern 'Traceback|Error:|error:|AssertionError|Exception|LIVERY baked|LIVERY visual|DROGUE added|LAMPS|GEAR|HOOK|LIGHTS|DETAIL|EDM material|EDMEXPORT|RENDER |writing' | ForEach-Object { $_.Line } | Select-Object -Unique
Get-ChildItem $D, "$D\dds" -File | Where-Object Extension -in '.edm','.dds','.png' | ForEach-Object { "{0,10} {1}" -f $_.Length,$_.Name }
