#!/usr/bin/env bash
# Cause of the slower queries of HRNN's published code against the code of the paper's runs.
# rankdomain/jobs/m1_upstream.sh with four builds instead of two, on every M1_EVERY-th cell of the group:
#   a  rskip/third_party/hrnn (the code of the paper's runs)
#   b  the overlay rskip/third_party/hrnn_upstream (upstream 7145a98 with our patches)
#   c  b without the deleted-flag test on every scanned reverse-list entry (rankdomain/jobs/m1c_patch.py c)
#   d  b without the three deleted-flag tests of searchRknn_impl (m1c_patch.py d)
# Expected if the tests are the cause: d / a about 1; c / a about 1 if the test in the scan alone is the cause.
# Protocol, outputs and local smoke as m1_upstream.sh (cells ..._{a,b,c,d}<rep>); the order of the four builds rotates over the
# cells and the repetitions.
#   rc run cluster --name m1c_sift --time 04:00:00 --cpus 32 --mem 120000 --env OMP_NUM_THREADS=32 \
#     -- 'bash rankdomain/jobs/m1c_cause.sh sift'
#   (m1_sift: 65 cells, 2 builds, 2 repetitions in 2 h 04 min; here 22 cells, 4 builds, 2 repetitions, about 1.5 h)
# Readout: python rankdomain/m1c_readout.py results/m1c_<set>/out
set -euo pipefail
export PYTHONUNBUFFERED=1
SET=${1:?usage: m1_upstream.sh <set>}; CF=${M1_CELLS:-rankdomain/jobs/n2f/$SET}; G=${M1_GROUP:-s1}; PY=${PY:-python}
val() { tr -d '\r' < "$1" | sed -n "s/^$2=//p"; }
DS=$(val "$CF/job.env" DS); SERVE=$(val "$CF/$G/group.env" HRNN_SERVE); DIR=${DIR:-data/hrnn/$DS}
OUT=${M1_OUT:-${RC_RUN_DIR:-rankdomain}/out}; RUN=${RC_RUN_DIR:-/tmp/m1_$$}; JT=${SLURM_JOB_ID:-local$$}; RD=$OUT/run_$JT; GD=$OUT/$G
mkdir -p "$RD" "$GD/cells" "$RUN"
BA=${BUILD_A:-data/hrnn/build-m1a-$JT}; BB=${BUILD_B:-data/hrnn/build-m1b-$JT}; BC=${BUILD_C:-data/hrnn/build-m1c-$JT}; BD=${BUILD_D:-data/hrnn/build-m1d-$JT}
SRCB=$RUN/hrnn_b_src; EVERY=${M1_EVERY:-3}; VARIANTS=(a b c d)
REPS=${REPS:-2}; PASSES=${PASSES:-3}; FORCE=${FORCE:-0}; KEEP=${KEEP:-0}
QT=$DIR/query_test.fbin; GT="$DIR/rknn_gt_test_k{k}.bin"
if [ "${NUMA:-1}" != 0 ] && command -v numactl >/dev/null; then NUMA_HRNN="numactl --physcpubind=0 --membind=0"; else NUMA_HRNN=""; fi
{ echo "# m1 $(date -Is) $SET $DS on $(hostname)"
  for v in SET DS CF G SERVE DIR OUT RUN BA BB BC BD EVERY REPS PASSES FORCE NUMA_HRNN M1_ARGS RC_RUN_DIR RC_REV_DIR SLURM_JOB_ID; do echo "$v=${!v:-}"; done; } > "$RD/m1.env"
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

# ---- untimed: inputs, the four builds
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
for v in c d; do
  if [ $v = c ]; then BX=$BC; else BX=$BD; fi
  [ -x "$BX/hrnn_search" ] && continue
  rm -rf "$SRCB$v"; cp -r rskip/third_party/hrnn "$SRCB$v"; cp -r rskip/third_party/hrnn_upstream/include rskip/third_party/hrnn_upstream/src "$SRCB$v"/
  $PY rankdomain/jobs/m1c_patch.py "$SRCB$v/include/hnswlib/hrnn.h" $v | tee -a "$RD/builds.txt"
  HRNN_SRC="$SRCB$v" bash rskip/experiments/hrnn/build_cluster.sh "$BX" > "$RD/build_$v.log" 2>&1 || { tail -20 "$RD/build_$v.log"; exit 1; }
done
md5sum "$BA/hrnn_search" "$BB/hrnn_search" "$BC/hrnn_search" "$BD/hrnn_search" | tee -a "$RD/builds.txt"
[ "$(md5sum "$BA/hrnn_search" "$BB/hrnn_search" "$BC/hrnn_search" "$BD/hrnn_search" | cut -d" " -f1 | sort -u | wc -l)" = 4 ] || { echo "two binaries are identical, stopping"; exit 2; }

# ---- timed: quiet node, then per repetition every M1_EVERY-th cell with the four binaries
quiet_node
manifest time
for rep in $(seq 1 "$REPS"); do
  for cf in "$CF/$G"/hrnn_cells_K*.txt; do
    K=$(basename "$cf" .txt); K=${K#hrnn_cells_K}; idx=$([ "$K" = 500 ] && echo hrnn.idx || echo hrnn_K$K.idx)
    serve=; { [ "$SERVE" = 2 ] || [ "$K" -lt 500 ]; } && serve="--max_k_serve $K"
    i=0
    while read -r k ef th m; do
      [ -n "$k" ] || continue; i=$((i + 1))
      [ $(( (i - 1) % EVERY )) = 0 ] || continue
      r=$(( (i / EVERY + rep) % 4 )); order="${VARIANTS[@]:$r} ${VARIANTS[@]:0:$r}"
      for v in $order; do
        case $v in a) B=$(bin "$BA");; b) B=$(bin "$BB");; c) B=$(bin "$BC");; d) B=$(bin "$BD");; esac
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
[ "$KEEP" = 1 ] || { [ -n "${BUILD_A:-}" ] || rm -rf "$BA"; [ -n "${BUILD_B:-}" ] || rm -rf "$BB"; [ -n "${BUILD_C:-}" ] || rm -rf "$BC"; [ -n "${BUILD_D:-}" ] || rm -rf "$BD"; rm -rf "$SRCB" "$SRCB"c "$SRCB"d; }
$PY rankdomain/m1c_readout.py "$OUT" > "$OUT/readout.md" 2>&1 || { echo "readout failed"; tail -5 "$OUT/readout.md"; }
tail -12 "$OUT/readout.md"
echo "m1c_cause $SET done $(date -Is)"
