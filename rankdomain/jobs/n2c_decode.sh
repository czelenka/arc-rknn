#!/usr/bin/env bash
# Cost ratio: why the arc's time per distance computation rises with k.
# One data set, one node. The compact cells of the s1 jobs (k_ref 100, KS_TIMED) are re-timed in three decode variants in separate
# processes on the same node: code (c2m48 as timed in the s1 jobs, the anchor), col (exact r_k column, no decode), ft (c2m48 with
# arc_search --fast_tail 1: tail decode by table and one exp, same results); HRNN times its fastest cell of every (k, target)
# (cells from rankdomain/n2_kprofile.csv, rankdomain/jobs/n2c/<ds>/hrnn_cells_K<K>.txt). Inputs as same_node_job.sh (arc export,
# index cache of the s1 graph, W = 64 lists at k_pd 100); cells rankdomain/jobs/n2c/<ds>/arc_sel.txt (s1 timed cells).
#   rc run cluster --name n2c_sift --time 03:00:00 --cpus 32 --mem 120000 --env OMP_NUM_THREADS=32 \
#     -- 'bash rankdomain/jobs/n2c_decode.sh sift-128-euclidean'
# The col arm runs with --filters col,c2m48 (with col alone the blocks lack the code, the cache key differs and
# arc_search rebuilds the graph and saves it over the shared cache); every arc call must load the cache.
# k = 500 (p4m2 setup): CODE_NAME=c2m48k500 KTAB=512 KS_TIMED=500 CELLS=rankdomain/jobs/n2c/sift_k500 (index cache of the c2m48k500 graph).
# Outputs ($RC_RUN_DIR/out): hrnn_time_K<K>.csv (+ _cells.csv, _pqc.bin, _warmup.txt), arc_cpp_<short>_arc_kref100_dec_<variant>.json
# (+ _pq.bin, _pqc.bin, _cells.csv), manifest_*.txt, node_load.txt, exit_codes.txt; readout rankdomain/n2c_table.py.
set -euo pipefail
export PYTHONUNBUFFERED=1
DS=${1:-sift-128-euclidean}; DIR=data/hrnn/$DS; SHORT=${DS%%-*}
OUT=${RC_RUN_DIR:-rankdomain}/out; mkdir -p "$OUT"
CELLS=${CELLS:-rankdomain/jobs/n2c/$SHORT}
BUILD=data/hrnn/build-n2c-${SLURM_JOB_ID:-local}
THREADS=${THREADS:-${SLURM_CPUS_PER_TASK:-32}}
KS_TIMED=${KS_TIMED:-10,50,100,256}; TARGETS=0.9,0.95,0.98,0.99,0.995; ROUNDS=${ROUNDS:-3}; PASSES=${PASSES:-3}
CODE_NAME=${CODE_NAME:-c2m48}; VARIANT=${VARIANT:-${CODE_NAME}_P1_KH64_drop}; KREF=100; W=64; KPD=100; M=16; EFC=200
VARIANTS=${VARIANTS:-code,col,ft}
if [ "${NUMA:-1}" != 0 ] && command -v numactl >/dev/null; then
  NUMA_HRNN="numactl --physcpubind=0 --membind=0"; NUMA_ARC="numactl --membind=0"; PIN=0
else
  NUMA_HRNN=""; NUMA_ARC=""; PIN=-1
fi
{ echo "# n2c $(date -Is) $DS on $(hostname)"; for v in DS KS_TIMED ROUNDS PASSES VARIANTS CODE_NAME VARIANT KTAB CELLS KREF W KPD RC_RUN_DIR RC_REV_DIR SLURM_JOB_ID; do echo "$v=${!v:-}"; done; } > "$OUT/n2c.env"
lscpu | grep "Model name" | tee "$OUT/node.txt"; hostname >> "$OUT/node.txt"
manifest() {
  { echo "stage $1 $(date -Is)"; echo "rev $(basename "${RC_REV_DIR:-?}") host $(hostname) job ${SLURM_JOB_ID:-} cpus ${SLURM_CPUS_PER_TASK:-}"
    lscpu | grep -E "Model name|^CPU\(s\)|NUMA node\(s\)|CPU max MHz"
    for x in /sys/devices/system/clocksource/clocksource0/current_clocksource /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor /sys/devices/system/cpu/cpufreq/boost /sys/kernel/mm/transparent_hugepage/enabled /proc/sys/kernel/numa_balancing; do echo "$x: $(cat $x 2>/dev/null || echo n/a)"; done
    echo "loadavg $(cat /proc/loadavg)"; echo "procs >5% cpu: $(ps -eo pcpu=,comm= | awk '$1 > 5' | tr "\n" ";")"
  } > "$OUT/manifest_$1.txt"
}
busy_cpus() { echo "$1 $2" | awk -v s="$3" -v hz="$(getconf CLK_TCK)" '{u = ($13 + $14 + $15 + $18 + $19 + $20) - ($2 + $3 + $4 + $7 + $8 + $9); printf "%.2f", u / (s * hz)}'; }
quiet_node() {
  local i a b nb
  for i in $(seq 1 ${QUIET_WAIT:-60}); do
    a=$(head -1 /proc/stat); sleep 10; b=$(head -1 /proc/stat); nb=$(busy_cpus "$a" "$b" 10)
    echo "quiet check $i: $nb CPUs busy over 10 s" | tee -a "$OUT/node_load.txt"
    awk -v b="$nb" -v m="${QUIET_MAX:-0.5}" 'BEGIN {exit !(b < m)}' && return 0
  done
  echo "node $(hostname) not quiet ($nb busy CPUs), stopping"; manifest noisy; exit 3
}
run_logged() {
  local log rc=0; log=$1; shift
  "$@" > "$log" 2>&1 || rc=$?
  echo "exit $rc" >> "$log"; echo "exit $rc $(date -Is) $log: $*" >> "$OUT/exit_codes.txt"
  [ $rc = 0 ] || { echo "FAILED (exit $rc): $*"; tail -5 "$log"; exit $rc; }
}
manifest start
bash rskip/experiments/hrnn/build_cluster.sh $BUILD
QT=$DIR/query_test.fbin; GT="$DIR/rknn_gt_test_k{k}.bin"
md5sum "$DIR"/base.fbin $QT "$DIR"/rknn_gt_test_k*.bin | sort -u > "$OUT/inputs.md5"
ARCIN=${RC_RUN_DIR:-rankdomain}/arcin
run_logged "$OUT/arc_export.log" env KREF=$KREF DEC=$CODE_NAME ${KTAB:+KTAB=$KTAB} python rankdomain/arc_export.py $SHORT $KS_TIMED $ARCIN --fmt P1 --kh 64 --kref $KREF --drop
md5sum $ARCIN/* >> "$OUT/inputs.md5"
name=arc_kref${KREF}_dec; CACHE=data/cache/arcidx_${SHORT}_${name}_M${M}_efC${EFC}_${VARIANT}.idx
[ -f $CACHE ] || { echo "missing index cache $CACHE (Stage-1 graph)"; exit 2; }
md5sum $CACHE.sum >> "$OUT/inputs.md5"; ls -la --time-style=full-iso $CACHE >> "$OUT/inputs.md5"
LC=${RC_RUN_DIR:-/tmp/n2c_$$}/arcidx.idx; cp $CACHE $LC; cp $CACHE.sum $LC.sum; CACHE=$LC   # job-local copy: no arm can write the shared cache
PDCD=${RC_RUN_DIR:-/tmp/n2c_$$}/pdc; mkdir -p "$PDCD"; f=data/cache/rd_${SHORT}_pdc${KPD}_W$W
ln -sf "$PWD/$f.off" "$PDCD/pdc$KPD.off"; ln -sf "$PWD/$f.i32" "$PDCD/pdc$KPD.i32"; md5sum $f.off $f.i32 >> "$OUT/inputs.md5"
tr -d '\r' < $CELLS/arc_sel.txt > "$OUT/arc_sel_code.txt"   # CR: git archive with autocrlf
SLCFG=$(awk '{split($2, a, ":"); c = a[length(a) - 1]; sub(/^sl_k/, "", c); print c}' "$OUT/arc_sel_code.txt" | sort -u \
  | sed -E 's/^([0-9]+)_e([0-9]+)_l([0-9]+)(_o([0-9]+)p([0-9]+)(D|kk))?$/\1e\2l\3o\5p\6\7/; s/op$//; s/D$//' | paste -sd, -)
echo "slcfg $SLCFG" | tee "$OUT/slcfg.txt"
TB=(--pdc "$PDCD/pdc{kpd}" --slkpd $KPD --slp $W --slkey 2 --slcfg "$SLCFG")
sed "s/:$CODE_NAME:/:/" "$OUT/arc_sel_code.txt" > "$OUT/arc_sel_col.txt"
# graph load check (untimed, 1 query pass on the cache): the cache must load under these flags before the node is held quiet
run_logged "$OUT/arc_build.log" ./$BUILD/arc_search --base $DIR/base.fbin --extra $ARCIN/extra_$name.bin --name $name --threads $THREADS --tmp ${RC_RUN_DIR:-/tmp} \
  --index_cache $CACHE --filters $CODE_NAME --col "$ARCIN/col_k{k}.bin" --code $ARCIN/code --M $M --efC $EFC --fixed 0 --targets $TARGETS "${TB[@]}" \
  --query $QT --gt "$GT" --ks $KS_TIMED --build_only 1 --out "$OUT/arc_build.json"
grep -q "graph loaded from $CACHE" "$OUT/arc_build.log" || { echo "graph cache not loaded (rebuilt?), stopping"; exit 4; }

quiet_node
manifest hrnn_time
for cf in $CELLS/hrnn_cells_K*.txt; do
  K=$(basename $cf .txt); K=${K#hrnn_cells_K}; idx=$([ $K = 500 ] && echo hrnn.idx || echo hrnn_K$K.idx); serve=; [ $K -lt 500 ] && serve="--max_k_serve $K"
  [ -f "$DIR/$idx" ] || { echo "missing $DIR/$idx"; exit 2; }
  tr -d '\r' < $cf > "$OUT/hrnn_cells_K$K.txt"
  run_logged "$OUT/hrnn_time_K$K.log" env OMP_NUM_THREADS=1 python rskip/experiments/hrnn/rss_time.py "$OUT/hrnn_time_K$K.time" $NUMA_HRNN ./$BUILD/hrnn_search \
    --index_path "$DIR/$idx" --query $QT --gt "$GT" --cells "$OUT/hrnn_cells_K$K.txt" --passes $PASSES $serve --out_csv "$OUT/hrnn_time_K$K.csv" --pq "$OUT/hrnn_time_K$K"
  n=$(wc -l < "$OUT/hrnn_cells_K$K.txt"); w=; for p in $(seq 0 $((PASSES - 1))); do w="$w${w:+,}$((p * n))"; done
  echo "cells_file $OUT/hrnn_cells_K$K.txt lines $n passes $PASSES warmup_cells $w" > "$OUT/hrnn_time_K${K}_warmup.txt"
done
manifest arc_time
for v in ${VARIANTS//,/ }; do
  case $v in code) X=(--filters $CODE_NAME --cells_from "$OUT/arc_sel_code.txt");; ft) X=(--filters $CODE_NAME --fast_tail 1 --cells_from "$OUT/arc_sel_code.txt");;
             col) X=(--filters col,$CODE_NAME --cells_from "$OUT/arc_sel_col.txt");; *) echo "variant $v"; exit 2;; esac   # code loaded: same blocks, the cache matches
  a=$(head -1 /proc/stat); t0=$(date +%s.%N)
  run_logged "$OUT/arc_cpp_${SHORT}_${name}_$v.log" $NUMA_ARC ./$BUILD/arc_search --pin $PIN --base $DIR/base.fbin --extra $ARCIN/extra_$name.bin --name $name \
    --threads $THREADS --tmp ${RC_RUN_DIR:-/tmp} --index_cache $CACHE --col "$ARCIN/col_k{k}.bin" --code $ARCIN/code --M $M --efC $EFC --fixed 0 --targets $TARGETS \
    "${TB[@]}" "${X[@]}" --query $QT --gt "$GT" --ks $KS_TIMED --rounds $ROUNDS --selfcheck 0 --count_threads 1 --out "$OUT/arc_cpp_${SHORT}_${name}_$v.json"
  b=$(head -1 /proc/stat); t1=$(date +%s.%N)
  grep -q "graph loaded from $CACHE" "$OUT/arc_cpp_${SHORT}_${name}_$v.log" || { echo "arc $v did not load the cached graph (rebuilt?), stopping"; exit 4; }
  echo "arc $v busy $(busy_cpus "$a" "$b" "$(echo "$t0 $t1" | awk '{print $2 - $1}')") CPUs over $(echo "$t0 $t1" | awk '{printf "%.1f", $2 - $1}') s" >> "$OUT/node_load.txt"
done
manifest end
echo "job done"
