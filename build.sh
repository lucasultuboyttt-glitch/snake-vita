#!/bin/sh
set -eu
: "${VITASDK:?Imposta VITASDK prima di compilare}"
cmake -S . -B build -DCMAKE_TOOLCHAIN_FILE="$VITASDK/share/vita.toolchain.cmake"
cmake --build build --parallel
printf '\nVPK atteso: %s/build/SnakeRemasteredVita.vpk\n' "$PWD"
