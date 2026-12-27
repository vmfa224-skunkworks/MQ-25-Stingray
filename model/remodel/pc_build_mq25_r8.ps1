# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
# MQ-25 remodel R8 (R7 without roll on the fins, whole border on the hook stencil), full build on the PC. Send: ../pc_ps.sh - < pc_build_mq25_r8.ps1   (scripts first: pc_push_r8.sh; after it: post_r8.sh)
# Test run: put lines before it, e.g.  $Size=2048; $Name='test45'
if (!$Size) { $Size=4096 }; if (!$Name) { $Name='build' }
$ErrorActionPreference='Continue'; $ProgressPreference='SilentlyContinue'
"start $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
$B='E:\Blender\blender-4.5.18-windows-x64\blender.exe'
$TC='"C:\Tools\texconv.exe"'
$R='E:\Blender\work\mq25\mq25_r8'; $S="$R\scripts"; $D="$R\$Name"; $log="$D\pipe.log"
if (!(Test-Path "$S\push.txt")) { "no push.txt: run pc_push_r8.sh first"; exit 1 }
# an earlier export is never deleted: it is moved aside as build_<time>\ and the new run gets a clean folder
if (Test-Path "$D\mq25.edm") { $old="${Name}_$(Get-Date -Format 'yyyyMMdd_HHmmss')"; Rename-Item $D $old; if (Test-Path $D) { "could not move the earlier export aside"; exit 1 }; "earlier export kept as $old" }
New-Item -ItemType Directory -Force "$D\dds" | Out-Null; Get-ChildItem $D -Recurse -File | Remove-Item -Force
function DcsWait { while (Get-Process DCS -ErrorAction SilentlyContinue) { "DCS is running, waiting ($(Get-Date -Format 'HH:mm:ss'))"; Start-Sleep -Seconds 180 } }
function Gate { # before every start: wait while DCS runs; wait for another Blender of THIS round's folder. Other jobs' Blenders are left alone and run beside us (orchestrator 2026-12-23)
  $t=Get-Date
  while ($true) {
    DcsWait
    if (!(Get-CimInstance Win32_Process -Filter "Name='blender.exe'" | Where-Object { $_.CommandLine -like "*$R\*" })) { return }      # only a Blender of OUR folder; other jobs use 4.5.18 too
    if (((Get-Date)-$t).TotalMinutes -gt 45) { "another Blender of this folder still running after 45 min, gave up"; exit 9 }
    Start-Sleep -Seconds 1 } }
function Step($tag,$a) { Gate; $t0=Get-Date; cmd /c "echo ##### $tag >> $log & $B $a >> $log 2>&1"; $x=$LASTEXITCODE
  "== $tag exit $x  $([math]::Round(((Get-Date)-$t0).TotalSeconds,1)) s"; if ($x -ne 0) { Get-Content $log -Tail 40; "STOP"; exit 1 } }
$P='--python-exit-code 1'; $F="-b $D\mq25.blend $P -P"
cmd /c "type $S\push.txt >> $log"; Select-String -Path "$S\push.txt" -Pattern 'pushed|hose_bake|add_drogue' | % { $_.Line }
Copy-Item "$S\mq25_drogue.png","$S\mq25_turbine_blur.png","$S\hose_bake.json" $D
Step 'build'  "-b $P -P $S\build_mq25_r.py -- --out $D --baked-hose"
Step 'uv'     "$F $S\uv_r.py -- --out $D --size $Size"
Step 'livery' "$F $S\livery_r.py -- --out $D --size $Size --art $R\decals"
$free=[int](nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | Select-Object -First 1); $g=''; if ($free -gt 5000) { $g='--gpu' }; "graphics card free $free MiB -> $(if($g){'GPU'}else{'CPU'})"
Step 'detail' "$F $S\detail_r.py -- --out $D --size $Size $g"
# hose stage: the hose job's script and bake file, unchanged
Step 'drogue' "$F $S\add_drogue.py -- --out $D --drogue-png $D\mq25_drogue.png --chain --segments 24 --bake $D\hose_bake.json"
Step 'lights' "$F $S\lights_r.py -- --out $D"
Step 'fake'   "$F $S\add_fake_lights.py -- --lights $D\lights_mq25_r.json --tex $S\v224_fakelight.png --save $D\mq25.blend"
Step 'fold'   "$F $S\fold_parent_r.py -- --out $D"
# <<< slot: a new assembly stage between fold and finish goes here, and into the file list of pc_push_r8.sh >>>
Step 'finish' "$F $S\finish_r.py -- --out $D --name mq25"
# folded static from the same final blend (same UVs, same textures)
Step 'static' "$F $S\static_r.py -- --out $D"
Step 'static export' "-b $D\mq25_folded.blend $P -P $S\finish_r.py -- --out $D --name mq25_folded"
function Tex($src,$opt) { DcsWait
  cmd /c "$TC -nologo -f BC7_UNORM -m 0 -y $opt -o $D\dds $src >> $log 2>&1"; if ($LASTEXITCODE -ne 0) { "TEXCONV FAILED $src"; exit 1 } }
foreach ($l in 'mq25_navy_tps','mq25_navy_gray','mq25_navy_test_orange','mq25_drogue','mq25_turbine_blur') { Tex "$D\$l.png" '' }
Tex "$S\v224_fakelight.png" ''
foreach ($l in 'mq25_nm','mq25_roughmet') { Tex "$D\$l.png" '--ignore-srgb' }
Select-String -Path $log -CaseSensitive -Pattern 'Traceback|turbine_keys|anim_keys|SURF .* pose|Error:|ERROR|FATAL|BUILD |!!!|Cycles device|EDM m|EDM g|EDM b|EDMEXPORT|LIGHTS|FOLD|STATIC|DROGUE added|BAKE|UV ' | Where-Object { $_.Line -notmatch 'DEBUG|INFO' } | ForEach-Object { $_.Line }
Get-ChildItem $D,"$D\dds" -File | % { "{0,10} {1}" -f $_.Length,$_.Name }
"R8 BUILD DONE $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
