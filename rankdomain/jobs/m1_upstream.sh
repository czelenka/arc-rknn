#!/usr/bin/env bash
# HRNN's published code against the code of the paper's runs (answers and query time), HRNN cells only.
# Two builds on the node: a = rskip/third_party/hrnn (upstream 464f2d3 with our patches, the binaries of every timed number),
# b = the same tree with the files of rskip/third_party/hrnn_upstream/ laid over it (upstream 7145a98 merged with our patches).
# Every cell of rankdomain/jobs/n2f/<set>/s1/hrnn_cells_K<K>.txt is timed as in rankdomain/jobs/n2f_decode.sh (one process per cell:
# warm-up line and cell, PASSES passes, CPU 0 / memory node 0, served layout at K < 500), on the existing index files, with a and b
# in turn and REPS times (order a b or b a, alternating over the cells and the repetitions), so the job also holds the spread of
# a against a on the same node.
#   rc run cluster --name m1_<set> --time <limit> --cpus 32 --mem <MB> --env OMP_NUM_THREADS=32 \
#     -- 'bash rankdomain/jobs/m1_upstream.sh <set>'
#   set (n2f took 29 min for the 65 cells of sift and 10 min for the cells of msmarco; here 4 runs per cell and two builds):
#   sift 04:00:00 120000; msmarco 02:00:00 160000.
# Outputs: $OUT/s1/cells/hrnn_K<K>_k<k>_ef<ef>_th<th>_m<m>_{a,b}<rep>.{cells,csv,log,time,done} and the per-query records,
# $OUT/run_<job>/{m1.env, node.txt, manifest_*.txt, node_load.txt, exit_codes.txt, build_{a,b}.log, builds.txt}, $OUT/readout.md.
# A cell whose .done exists is skipped: resubmit with --env M1_OUT=<out dir of the first run> and a new --name; FORCE=1 redoes all.
# Readout: python rankdomain/m1_readout.py results/m1_<set>/out   (pass rule: median b / a within 0.95 to 1.05, no cell
# outside 0.90 to 1.10, answers identical).
# Local smoke (WSL): DIR, BUILD_A, BUILD_B (built trees), M1_CELLS (cells dir), M1_OUT, NUMA=0, QUIET_MAX, PY=python3, KEEP=1,
# M1_ARGS="--max_queries 500" (further hrnn_search arguments; empty in a cluster run).
set -euo pipefail
export PYTHONUNBUFFERED=1
SET=${1:?usage: m1_upstream.sh <set>}; CF=${M1_CELLS:-rankdomain/jobs/n2f/$SET}; G=${M1_GROUP:-s1}; PY=${PY:-python}
val() { tr -d '\r' < "$1" | sed -n "s/^$2=//p"; }
DS=$(val "$CF/job.env" DS); SERVE=$(val "$CF/$G/group.env" HRNN_SERVE); DIR=${DIR:-data/hrnn/$DS}
OUT=${M1_OUT:-${RC_RUN_DIR:-rankdomain}/out}; RUN=${RC_RUN_DIR:-/tmp/m1_$$}; JT=${SLURM_JOB_ID:-local$$}; RD=$OUT/run_$JT; GD=$OUT/$G
mkdir -p "$RD" "$GD/cells" "$RUN"
BA=${BUILD_A:-data/hrnn/build-m1a-$JT}; BB=${BUILD_B:-data/hrnn/build-m1b-$JT}; SRCB=$RUN/hrnn_b_src
REPS=${REPS:-2}; PASSES=${PASSES:-3}; FORCE=${FORCE:-0}; KEEP=${KEEP:-0}
QT=$DIR/query_test.fbin; GT="$DIR/rknn_gt_test_k{k}.bin"
if [ "${NUMA:-1}" != 0 ] && command -v numactl >/dev/null; then NUMA_HRNN="numactl --physcpubind=0 --membind=0"; else NUMA_HRNN=""; fi
{ echo "# m1 $(date -Is) $SET $DS on $(hostname)"
  for v in SET DS CF G SERVE DIR OUT RUN BA BB REPS PASSES FORCE NUMA_HRNN M1_ARGS RC_RUN_DIR RC_REV_DIR SLURM_JOB_ID; do echo "$v=${!v:-}"; done; } > "$RD/m1.env"
{ lscpu | grep "Model name" || true; hostname; } > "$RD/node.txt"
manifest() {  # as n2f_decode.sh (read by check_timing.py there; kept for the record here)
  { echo "stage $1 $(date -Is)"; echo "rev $(basename "${RC_REV_DIR:-?}") host $(hostname) job ${SLURM_JOB_ID:-} cpus ${SLURM_CPUS_PER_TASK:-}"
    lscpu | grep -E "Model name|^CPU\(s\)|NUMA node\(s\)|CPU max MHz" || true
    for x in /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor /sys/devices/system/cpu/cpufreq/boost /sys/kernel/mm/transparent_hugepage/enabled; do echo "$x: $(cat $x 2>/dev/null || echo n/a)"; done
    echo "loadavg $(cat /proc/loadavg)"; echo "procs >5% cpu: $(ps -eo pcpu=,comm= | awk '$1 > 5' | tr "\n" ";")"
    echo "numa_hrnn: ${NUMA_HRNN:-none}"
  } > "$RD/manifest_$1.txt"
}
busy_cpus() { echo "$1 $2" | awk -v s="$3" -v hz="$(getconf CLK_TCK)" '{u = ($13 + $14 + $15 + $18 + $19 + $20) - ($2 + $3 + $4 + $7 + $8 + $9); printf "%.2f", u / (s * hz)}'; }
quiet_node() {
  local i a b nb
  for i in $(seq 1 ${QUIET_WAIT:-60}); do
    a=$(head -1 /proc/stat); sleep 10; b=$(head -1 /proc/stat); nb=$(busy_cpus "$a" "$b" 10)
    echo "quiet check $i: $nb CPUs busy over 10 s" | tee -a "$RD/node_load.txt"
    awk -v b="$nb" -v m="${QUIET_MAX:-0.5}" 'BEGIN {exit !(b < m)}' && return 0
  done
  echo "node $(hostname) not quiet ($nb busy CPUs), stopping"; ps -eo pcpu=,user=,comm= --sort=-pcpu | head -8 >> "$RD/node_load.txt"; manifest noisy; exit 3
}
run_logged() {
  local log rc=0; log=$1; shift
  "$@" < /dev/null > "$log" 2>&1 || rc=$?
  echo "exit $rc" >> "$log"; echo "exit $rc $(date -Is) $log: $*" >> "$RD/exit_codes.txt"
  [ $rc = 0 ] || { echo "FAILED (exit $rc): $*"; tail -5 "$log"; exit $rc; }
}
bin() { case $1 in /*) echo "$1/hrnn_search";; *) echo "./$1/hrnn_search";; esac; }

# ---- untimed: inputs, the two builds
[ -f "$QT" ] || { echo "missing $QT"; exit 2; }
for cf in "$CF/$G"/hrnn_cells_K*.txt; do
  K=$(basename "$cf" .txt); K=${K#hrnn_cells_K}; idx=$([ "$K" = 500 ] && echo hrnn.idx || echo hrnn_K$K.idx)
  [ -f "$DIR/$idx" ] || { echo "missing $DIR/$idx"; exit 2; }
done
manifest start
if [ ! -x "$BA/hrnn_search" ]; then
  bash rskip/experiments/hrnn/build_cluster.sh "$BA" > "$RD/build_a.log" 2>&1 || { tail -20 "$RD/build_a.log"; exit 1; }
fi
if [ ! -x "$BB/hrnn_search" ]; then
  rm -rf "$SRCB"; cp -r rskip/third_party/hrnn "$SRCB"; cp -r rskip/third_party/hrnn_upstream/include rskip/third_party/hrnn_upstream/src "$SRCB"/
  HRNN_SRC="$SRCB" bash rskip/experiments/hrnn/build_cluster.sh "$BB" > "$RD/build_b.log" 2>&1 || { tail -20 "$RD/build_b.log"; exit 1; }
fi
{ md5sum "$BA/hrnn_search" "$BB/hrnn_search"
  echo "deleteBatch in the overlay header: $(grep -c deleteBatch rskip/third_party/hrnn_upstream/include/hnswlib/hrnn.h)"; } | tee "$RD/builds.txt"
cmp -s "$BA/hrnn_search" "$BB/hrnn_search" && { echo "the two binaries are identical, stopping"; exit 2; }

# ---- timed: quiet node, then per repetition every cell with both binaries
quiet_node
manifest time
for rep in $(seq 1 "$REPS"); do
  for cf in "$CF/$G"/hrnn_cells_K*.txt; do
    K=$(basename "$cf" .txt); K=${K#hrnn_cells_K}; idx=$([ "$K" = 500 ] && echo hrnn.idx || echo hrnn_K$K.idx)
    serve=; { [ "$SERVE" = 2 ] || [ "$K" -lt 500 ]; } && serve="--max_k_serve $K"
    i=0
    while read -r k ef th m; do
      [ -n "$k" ] || continue; i=$((i + 1))
      if [ $(( (i + rep) % 2 )) = 0 ]; then order="a b"; else order="b a"; fi
      for v in $order; do
        if [ $v = a ]; then B=$(bin "$BA"); else B=$(bin "$BB"); fi
        st=$GD/cells/hrnn_K${K}_k${k}_ef${ef}_th${th}_m${m}_$v$rep
        [ "$FORCE" != 1 ] && [ -f "$st.done" ] && { echo "skip $(basename "$st") (done)"; continue; }
        rm -f "$st.done" "$st.csv"; printf "%s %s %s %s\n%s %s %s %s\n" $k $ef $th $m $k $ef $th $m > "$st.cells"   # warm-up line + cell
        a=$(head -1 /proc/stat); t0=$(date +%s.%N)
        run_logged "$st.log" env OMP_NUM_THREADS=1 $PY rskip/experiments/hrnn/rss_time.py "$st.time" $NUMA_HRNN "$B" --index_path "$DIR/$idx" \
          --query "$QT" --gt "$GT" --cells "$st.cells" --passes "$PASSES" $serve --out_csv "$st.csv" --pq "$st" ${M1_ARGS:-}
        b=$(head -1 /proc/stat); t1=$(date +%s.%N)
        echo "hrnn $(basename "$st") busy $(busy_cpus "$a" "$b" "$(echo "$t0 $t1" | awk '{print $2 - $1}')") CPUs over $(echo "$t0 $t1" | awk '{printf "%.1f", $2 - $1}') s" >> "$RD/node_load.txt"
        echo "host=$(hostname) job=$JT date=$(date -Is)" > "$st.done"
      done
    done < <(tr -d '\r' < "$cf")
  done
done
manifest end
[ "$KEEP" = 1 ] || { [ -n "${BUILD_A:-}" ] || rm -rf "$BA"; [ -n "${BUILD_B:-}" ] || rm -rf "$BB"; rm -rf "$SRCB"; }
$PY rankdomain/m1_readout.py "$OUT" > "$OUT/readout.md" 2>&1 || { echo "readout failed"; tail -5 "$OUT/readout.md"; }
tail -12 "$OUT/readout.md"
echo "m1_upstream $SET done $(date -Is)"
