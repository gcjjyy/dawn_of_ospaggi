#!/bin/sh
# Keep all simulated save files and the sanitizer binary out of the game drive.
set -eu
cd "$(dirname "$0")/.."
mkdir -p build
testdir=$(mktemp -d build/simulation.XXXXXXXX)
trap 'rm -rf "$testdir"' EXIT
trap 'exit 1' HUP INT TERM
"${CC:-gcc}" -std=c99 -O1 -g -Wall -Wextra -Werror -Igame \
    -fno-omit-frame-pointer -fsanitize=undefined -fsanitize-undefined-trap-on-error \
    -fno-sanitize-recover=all tests/simulation.c \
    game/world.c game/waves.c game/record.c -o "$testdir/simulation"
(cd "$testdir" && ./simulation)
