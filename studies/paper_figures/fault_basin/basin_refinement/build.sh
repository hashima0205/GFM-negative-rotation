#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
lsoda_src="${1:?Provide the path to the liblsoda source tree}"
lsoda_src="$(cd "$lsoda_src" && pwd)"
output="$(cd "$here/../../../.." && pwd)/outputs/paper_figures/fault_basin"
mkdir -p "$output"
make -C "$lsoda_src/src" release
gcc -O3 -shared -fPIC -I"$lsoda_src/src" "$here/integrate.c" \
    -L"$lsoda_src/src" -llsoda -Wl,-rpath,"$lsoda_src/src" \
    -o "$output/libintegrate.so"
