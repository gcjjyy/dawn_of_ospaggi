#!/bin/sh
set -eu
cd "$(dirname "$0")"
export WATCOM=${WATCOM:-"$HOME/.cache/pckid/watcom"}
export PATH="$WATCOM/binl64:$WATCOM/binl:$PATH"
export INCLUDE="$WATCOM/h"
mkdir -p dist build
if [ "${1:-}" != code ]; then
    python3 tools/sprites.py
    python3 tools/logo.py
    python3 tools/screens.py
    python3 tools/radio.py
    python3 tools/terrain.py
    node tools/vgm.js
    tests/route.sh
    cp art/font/LICENSE dist/FONT.TXT
    cp DOS.TXT dist/README.TXT
fi
python3 tools/letters.py
python3 tools/blit.py
cd build
set --
for src in ../engine/*.c ../game/*.c; do
    wcc -q -bt=dos -ms -3 -ox -s -w4 -we -i=../engine -i=../game "$src"
    obj=${src##*/}
    set -- "$@" "${obj%.c}.o"
done
wlink system dos option quiet,stack=8192,map=dawn.map name ../dist/DAWN.EXE file { "$@" }
