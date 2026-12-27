#!/bin/bash
# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
# usage: ps.sh "<powershell script>"   (or script on stdin with -)
if [ "$1" = "-" ]; then s=$(cat); else s="$1"; fi
enc=$(printf '%s' "$s" | iconv -f UTF-8 -t UTF-16LE | base64 -w0)
ssh -o BatchMode=yes "${BUILD_HOST:?set BUILD_HOST to user@host of the Windows build machine}" "powershell -NoProfile -EncodedCommand $enc"
