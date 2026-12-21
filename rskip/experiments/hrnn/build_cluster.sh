#!/usr/bin/env bash
# Compile HRNN, the baselines and the Arc drivers (rskip/third_party/hrnn after fetch_hrnn.sh).
#   bash rskip/experiments/hrnn/build_cluster.sh [build_dir]
# Default build_dir is data/hrnn/build. CMakeLists uses -march=native, so the binaries are only
# guaranteed to run on the node type they were compiled on: every job compiles into its own dir.
# ARC_MODULES: environment modules to load first, if the machine has them (default "gcc cmake boost";
# GCC 12 was used for the paper). Without a module system the tools are taken from PATH.
set -euo pipefail

BUILD=${1:-data/hrnn/build}
SRC=${HRNN_SRC:-rskip/third_party/hrnn}   # HRNN_SRC: another source tree (rankdomain/jobs/m1_upstream.sh)

set +u
# No pipes around module load: it would run in a subshell and lose the environment.
for f in /etc/profile.d/lmod.sh /etc/profile.d/modules.sh; do [ -f "$f" ] && . "$f" && break; done
if command -v module >/dev/null 2>&1; then
  for m in ${ARC_MODULES:-gcc cmake boost}; do module load "$m"; done
  module list
fi
set -u
export CC=$(which gcc) CXX=$(which g++)
# The binaries run in later jobs without the modules loaded: embed the Boost and gcc library
# directories as RPATH (BOOST_ROOT is set by a Boost module, if one was loaded).
GCC_LIB=$(dirname "$(dirname "$CXX")")/lib64
RPATH="${BOOST_ROOT:+$BOOST_ROOT/lib:}$GCC_LIB"
echo "RPATH=$RPATH"

echo "== toolchain"
which cmake g++ && g++ --version | head -1 && cmake --version | head -1

rm -rf "$BUILD"; mkdir -p "$BUILD"
cmake -S "$SRC" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER="$CC" -DCMAKE_CXX_COMPILER="$CXX" -DCMAKE_BUILD_RPATH="$RPATH" -DCMAKE_EXE_LINKER_FLAGS="-Wl,-rpath,$RPATH"
cmake --build "$BUILD" -j "${SLURM_CPUS_PER_TASK:-8}"
ls -la "$BUILD"/hrnn_build "$BUILD"/hrnn_search
"$BUILD"/hrnn_build --help >/dev/null 2>&1 || { "$BUILD"/hrnn_build --help 2>&1 | head -3; ldd "$BUILD"/hrnn_build | grep -i "not found\|boost\|stdc++"; }
