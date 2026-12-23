# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
# export proof on the PC (writes only in mq25_r0). Send: ../pc_ps.sh - < pc_r0.ps1
$ErrorActionPreference='Continue'
$B='E:\Blender\blender-4.5.18-windows-x64\blender.exe'
$W='E:\Blender\work\mq25'; $D="$W\mq25_r0"; $S="$D\scripts"; $log="$D\pipe.log"
Remove-Item $log -ErrorAction SilentlyContinue
function Gate {   # before every Blender start: never while DCS runs, never beside another Blender
  $t=Get-Date
  while ($true) {
    if (Get-Process DCS -ErrorAction SilentlyContinue) { if (((Get-Date)-$t).TotalMinutes -gt 8) { "GATE: DCS running, gave up"; exit 1 }; "GATE: DCS running, waiting"; Start-Sleep 300; continue }
    if (Get-Process blender -ErrorAction SilentlyContinue) { if (((Get-Date)-$t).TotalMinutes -gt 8) { "GATE: other Blender still running, gave up"; exit 1 }; Start-Sleep 2; continue }
    return } }
if (!(Test-Path "$D\mq25.blend")) { Copy-Item "$W\mq25_v37\mq25.blend" "$D\mq25.blend" }
Gate; cmd /c "$B -b $D\mq25.blend -P $S\r0_setup.py -- --out $D >> $log 2>&1"
foreach ($k in 'r0','r0s') { Gate; cmd /c "$B -b $D\$k\mq25.blend -P $S\finish_r.py -- --out $D\$k --name mq25 >> $log 2>&1"; "exit $LASTEXITCODE $k" }
Select-String -Path $log -Pattern 'Traceback|Error|ERROR|Exception|SETUP|TEST |EDM m|EDM g|EDMEXPORT|GROUP|tangents' | ForEach-Object { $_.Line }
Get-ChildItem $D -Recurse -File | ForEach-Object { "{0,10} {1}" -f $_.Length,$_.FullName }
