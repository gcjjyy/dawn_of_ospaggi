#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p build dist
"${CC:-cc}" -std=c99 -O2 -Wall -Wextra -Iengine -Igame \
    tests/route.c game/world.c game/waves.c -o build/route
build/route > build/route.bin
cp build/route.bin dist/DEMO.KEY
