#!/usr/bin/env bash
# Fetches the HRNN sources (which also hold the C++ reimplementation of HAMG, HNSW-SFT and HNSW-RDT and a copy of hnswlib)
# at the commit the paper used and applies our patch. The HRNN repository carries no licence, so its files are not
# redistributed here; this directory ships only our own files (src/arc_search.cpp, src/arc_insert.cpp, src/arc_delete.cpp, include/ndc.h),
# the patch and VENDORED.txt, which describes every change of the patch.
#   bash rskip/third_party/hrnn/fetch_hrnn.sh        (from the repository root; needs git)
set -euo pipefail
URL=https://github.com/gegeji/hrnn
COMMIT=464f2d34ecc6614b1fc11fef1a312d03754594e5
HERE=$(cd "$(dirname "$0")" && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
git -c core.autocrlf=false clone -q "$URL" "$TMP/hrnn"
git -C "$TMP/hrnn" -c advice.detachedHead=false -c core.autocrlf=false checkout -q "$COMMIT"
git -C "$TMP/hrnn" apply --whitespace=nowarn "$HERE/hrnn_arc.patch"
for d in include src scripts; do mkdir -p "$HERE/$d"; cp -rn "$TMP/hrnn/$d/." "$HERE/$d/"; done
cp "$TMP/hrnn/CMakeLists.txt" "$TMP/hrnn/README.md" "$HERE/"
echo "HRNN $COMMIT with hrnn_arc.patch in $HERE"
echo "build: cmake -S rskip/third_party/hrnn -B data/hrnn/build -DCMAKE_BUILD_TYPE=Release && cmake --build data/hrnn/build -j"
