# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
# MQ-25 remodel R2, full build on the PC. Send: ../pc_ps.sh - < pc_build_mq25_r2.ps1   (scripts first: pc_push_r2.sh)
# Test run: put lines before it, e.g.  $Size=2048; $Name='test45'
if (!$Size) { $Size=4096 }; if (!$Name) { $Name='build' }
$ErrorActionPreference='Continue'; $ProgressPreference='SilentlyContinue'
if (Get-Process DCS -ErrorAction SilentlyContinue) { "DCS IS RUNNING - aborted"; exit 1 }
$B='E:\Blender\blender-4.5.18-windows-x64\blender.exe'
$TC='"C:\Tools\texconv.exe"'
$R='E:\Blender\work\mq25\mq25_r2'; $S="$R\scripts"; $D="$R\$Name"; $log="$D\pipe.log"
New-Item -ItemType Directory -Force "$D\dds" | Out-Null; Get-ChildItem $D -Recurse -File | Remove-Item -Force
function Gate { # before every start: never while DCS runs, never beside another Blender
  $t=Get-Date
  while ($true) {
    if (Get-Process DCS -ErrorAction SilentlyContinue) { "DCS STARTED - aborted"; exit 1 }
    if (!(Get-Process blender -ErrorAction SilentlyContinue)) { return }
    if (((Get-Date)-$t).TotalMinutes -gt 45) { "other Blender still running after 45 min, gave up"; exit 9 }
    Start-Sleep -Milliseconds 300 } }
function Step($tag,$a) { Gate; $t0=Get-Date; cmd /c "echo ##### $tag >> $log & $B $a >> $log 2>&1"; $x=$LASTEXITCODE
  "== $tag exit $x  $([math]::Round(((Get-Date)-$t0).TotalSeconds,1)) s"; if ($x -ne 0) { Get-Content $log -Tail 40; "STOP"; exit 1 } }
$P='--python-exit-code 1'; $F="-b $D\mq25.blend $P -P"
Copy-Item "$S\mq25_drogue.png" $D
Step 'build'  "-b $P -P $S\build_mq25_r.py -- --out $D"
Step 'uv'     "$F $S\uv_r.py -- --out $D --size 4096"
Step 'livery' "$F $S\livery_r.py -- --out $D --size $Size --art $R\decals"
$free=[int](nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | Select-Object -First 1); $g=''; if ($free -gt 5000) { $g='--gpu' }; "graphics card free $free MiB -> $(if($g){'GPU'}else{'CPU'})"
Step 'detail' "$F $S\detail_r.py -- --out $D --size $Size $g"
Step 'drogue' "$F $S\add_drogue.py -- --out $D --drogue-png $D\mq25_drogue.png --chain --segments 24"
Step 'lights' "$F $S\lights_r.py -- --out $D"
Step 'fake'   "$F $S\add_fake_lights.py -- --lights $D\lights_mq25_r.json --tex $S\v224_fakelight.png --save $D\mq25.blend"
Step 'finish' "$F $S\finish_r.py -- --out $D --name mq25"
function Tex($src,$opt) { if (Get-Process DCS -ErrorAction SilentlyContinue) { "DCS STARTED - aborted"; exit 1 }
  cmd /c "$TC -nologo -f BC7_UNORM -m 0 -y $opt -o $D\dds $src >> $log 2>&1"; if ($LASTEXITCODE -ne 0) { "TEXCONV FAILED $src"; exit 1 } }
foreach ($l in 'mq25_navy_tps','mq25_navy_gray','mq25_navy_test_orange','mq25_drogue') { Tex "$D\$l.png" '' }
Tex "$S\v224_fakelight.png" ''
foreach ($l in 'mq25_nm','mq25_roughmet') { Tex "$D\$l.png" '--ignore-srgb' }
Select-String -Path $log -CaseSensitive -Pattern 'Traceback|Error:|ERROR|FATAL|BUILD |!!!|Cycles device|EDM m|EDM g|EDMEXPORT|LIGHTS|DROGUE added|UV ' | Where-Object { $_.Line -notmatch 'DEBUG|INFO' } | ForEach-Object { $_.Line }
Get-ChildItem $D,"$D\dds" -File | % { "{0,10} {1}" -f $_.Length,$_.Name }
