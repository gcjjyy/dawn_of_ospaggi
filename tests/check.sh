#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p build
tests/simulation.sh
node tests/music.js
"${CC:-cc}" -std=c99 -O2 -Wall -Wextra -Igame tests/route.c game/world.c game/waves.c -o build/route
build/route >build/replay.bin
cmp build/replay.bin dist/DEMO.KEY
python3 tests/assets.py
