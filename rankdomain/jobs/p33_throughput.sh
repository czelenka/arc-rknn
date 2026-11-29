#!/usr/bin/env bash
# Multi-thread throughput: one job per set, one node. HRNN (served,
# K = 256, HRNN's matched index) and the arc compact tier (k_ref 100, W 64, k_pd 100, c2m48 P1 KH64 drop) answer the test half at the
# configurations the single-thread readout chose as fastest reaching each target (k 10 / 100 / 256 x 0.95 / 0.99; cells from
# rankdomain/out/stage1_s1_<set>.csv or stage2_p21_<set>_compact.csv via p33_table.py cells, no counting pass), with T worker threads
# that each answer whole queries (inter-query parallelism; hrnn_search / arc_search --tp_threads). Nothing is built except the binaries:
# the HRNN index, the arc graph cache, the CSR lists and the export dir of the s1 / p21 job (runs/<job>/arcin) must exist.
# Placement (applied to both methods, logged in out/numa.txt): T in THREADS on the first T allowed CPUs (numactl --physcpubind,
# OMP_PROC_BIND=close, OMP_PLACES=threads), memory interleaved over all NUMA nodes (--interleave=all); plus the bridge run T = 1
# with --physcpubind=<first CPU> --membind=0 (the placement of the single-thread runs) to tie QPS at one thread to their latencies. One process
# per (method, T, placement), strictly serial: bridge HRNN, bridge arc, then per T: HRNN, arc; a 32-thread HRNN sentinel at the end.
# Per cell: two untimed passes (warm-up, calibration), then PASSES timed passes of reps x nq queries, reps = ceil(TP_MIN_MS / calibration).
#   bash rankdomain/jobs/p33_throughput.sh launch <set>|all     prints the rc run line(s)
#   bash rankdomain/jobs/p33_throughput.sh smoke                the rc run line of the smoke job (SIFT, 200 queries, k 10 / 256, T 1 / 4)
#   DRY=1 bash rankdomain/jobs/p33_throughput.sh run <set>      print the job's commands without running anything (local check)
#   bash rankdomain/jobs/p33_throughput.sh run <set>            the job body (rc run calls this on the node)
# Readout: rc fetch p33_<set>; python rankdomain/p33_table.py   (rankdomain/out/p33_throughput.{md,csv})
# Environment: THREADS [1,8,16,32], BRIDGE [1], PASSES [3], TP_MIN_MS [2000], SENTINEL [1], QUIET_WAIT [60] x 10 s, QUIET_MAX [0.5],
#   ARC_FT [unset] (passes arc_search --fast_tail $ARC_FT to every arc call; 1 = tail decoded by table), LOCAL_CACHE [unset] (1: the graph
#   cache is copied into WORK instead of linked, so no call can write the shared cache; the "graph loaded from" checks stay),
#   REF [0] (1: also the single-threaded timed run of the same cells, flags of the single-thread runs, into out/ref; the smoke compares against it),
#   AVOID [] (comma list of node names the job refuses to run on, exit 4), SMOKE [0] (1: queries / truth of data/hrnn/sift-128-euclidean-smoke, k 10 / 256 only), PROJ (project root that holds runs/)
set -euo pipefail
RC="rc"; HOST=${HOST:-cluster}
SETS="sift gist t2i msmarco msong dbpedia"
declare -A DS=([sift]=sift-128-euclidean [gist]=gist-960-euclidean [t2i]=t2i_holdout2 [msmarco]=msmarco_holdout [msong]=msong_holdout2 [dbpedia]=dbpedia_holdout)
declare -A RUN=([sift]=s1_sift [gist]=s1_gist_resume [t2i]=s1_t2i [msmarco]=s1_msmarco [msong]=p21_msong [dbpedia]=p21_dbpedia)   # export dir runs/<job>/arcin
# estimates: sift 25 min, gist 40, t2i 12, msmarco 12, msong 13, dbpedia 20 incl. the binaries and the quiet check; limits >= 2x
declare -A TIME=([sift]=01:00:00 [gist]=01:30:00 [t2i]=00:45:00 [msmarco]=00:45:00 [msong]=00:45:00 [dbpedia]=01:00:00)
declare -A MEM=([sift]=120000 [gist]=160000 [t2i]=160000 [msmarco]=160000 [msong]=160000 [dbpedia]=200000)
what=${1:-launch}; set=${2:-sift}
launch_line() { echo "$RC run $HOST --name p33_$1 --time ${TIME[$1]} --cpus 32 --mem ${MEM[$1]} --env OMP_NUM_THREADS=32 -- bash rankdomain/jobs/p33_throughput.sh run $1"; }
case $what in
  launch) if [ "$set" = all ]; then for s in $SETS; do launch_line $s; done; else [ -n "${DS[$set]:-}" ] || { echo "set: $SETS"; exit 2; }; launch_line $set; fi
          echo "# readout after rc fetch p33_<set>: rskip/.venv/Scripts/python rankdomain/p33_table.py"; exit 0;;
  smoke)  echo "$RC run $HOST --name p33_smoke --time 00:40:00 --cpus 32 --mem 120000 --env OMP_NUM_THREADS=32 --env SMOKE=1 --env REF=1 \\"
          echo "  --env THREADS=1,4 --env PASSES=1 --env TP_MIN_MS=300 --env QUIET_WAIT=6 -- bash rankdomain/jobs/p33_throughput.sh run sift"
          echo "# readout: rc fetch p33_smoke; rskip/.venv/Scripts/python rankdomain/p33_table.py --job p33_smoke --ref"; exit 0;;
  run) ;;
  *) echo "usage: $0 launch <set>|all | smoke | run <set>"; exit 2;;
esac

# ---------------------------------------------------------------- job body
[ -n "${DS[$set]:-}" ] || { echo "set: $SETS"; exit 2; }
[[ ",${AVOID:-}," == *",$(hostname | cut -d. -f1),"* ]] && { echo "node $(hostname | cut -d. -f1) is in AVOID=$AVOID, stopping"; exit 4; }   # re-runs off a node
ds=${DS[$set]}; DIR=data/hrnn/$ds; SHORT=${ds%%-*}; PROJ=${PROJ:-/cluster/arc-rknn}
SMOKE=${SMOKE:-0}; QDIR=$DIR; KS=10,100,256
[ "$SMOKE" = 1 ] && { QDIR=data/hrnn/sift-128-euclidean-smoke; KS=10,256; }
THREADS=${THREADS:-1,8,16,32}; BRIDGE=${BRIDGE:-1}; PASSES=${PASSES:-3}; TP_MIN_MS=${TP_MIN_MS:-2000}; SENTINEL=${SENTINEL:-1}; REF=${REF:-0}
QUIET_MAX=${QUIET_MAX:-0.5}; DRY=${DRY:-0}
RD=${RC_RUN_DIR:-${TMPDIR:-/tmp}/p33_local}; OUT=$RD/out; WORK=$RD/work
BUILD=data/hrnn/build-p33-${SLURM_JOB_ID:-local}
ARCIN=$PROJ/runs/${RUN[$set]}/arcin; name=arc_kref100_dec; VARIANT=c2m48_P1_KH64_drop
CACHE=data/cache/arcidx_${SHORT}_${name}_M16_efC200_$VARIANT.idx; PDC=data/cache/rd_${SHORT}_pdc100_W64
x() { if [ "$DRY" = 1 ]; then echo "+ $*"; else "$@"; fi; }   # DRY=1: print instead of run
mkdir -p "$OUT" "$WORK"
{ echo "# p33_$set ${SLURM_JOB_ID:-local} $(date -Is) $ds on $(hostname)"; for v in ds SMOKE KS THREADS BRIDGE PASSES TP_MIN_MS SENTINEL REF ARC_FT LOCAL_CACHE ARCIN CACHE PDC RC_RUN_DIR RC_REV_DIR SLURM_JOB_ID SLURM_CPUS_PER_TASK; do echo "$v=${!v:-}"; done; } > "$OUT/p33.env"

# inputs present (nothing is built or shipped by this job)
miss=0
for f in $DIR/base.fbin $DIR/hrnn_K256.idx $QDIR/query_test.fbin $CACHE $CACHE.sum $PDC.off $PDC.i32 $ARCIN/extra_$name.bin $ARCIN/code_c2m48_blk.bin; do
  [ -e "$f" ] || { echo "missing $f"; miss=1; }
done
for k in ${KS//,/ }; do [ -e "$QDIR/rknn_gt_test_k$k.bin" ] || { echo "missing $QDIR/rknn_gt_test_k$k.bin"; miss=1; }; done
[ $miss = 0 ] || [ "$DRY" = 1 ] || exit 2

# cells (k, target) -> HRNN 'k ef theta m' and arc 'k key g' + the --slcfg list, from the single-thread readout csv
python rankdomain/p33_table.py cells $set "$WORK" --ks $KS   # stdlib only; also runs under DRY=1
SLCFG=$(cat "$WORK/arc_slcfg.txt")
# the arc reads the graph cache through links in WORK: a cache whose key differs would be rebuilt into WORK, never over data/cache
mkdir -p "$WORK/idx" "$WORK/pdc"
if [ "${LOCAL_CACHE:-}" = 1 ]; then x cp "$PWD/$CACHE" "$WORK/idx/arc.idx"; x cp "$PWD/$CACHE.sum" "$WORK/idx/arc.idx.sum"   # job-local copy
else x ln -sf "$PWD/$CACHE" "$WORK/idx/arc.idx"; x ln -sf "$PWD/$CACHE.sum" "$WORK/idx/arc.idx.sum"; fi
x ln -sf "$PWD/$PDC.off" "$WORK/pdc/pdc100.off"; x ln -sf "$PWD/$PDC.i32" "$WORK/pdc/pdc100.i32"

ALLOWED=$(awk '/^Cpus_allowed_list/ {print $2}' /proc/self/status)
CPUS=($(echo "$ALLOWED" | tr ',' '\n' | awk -F- '{if (NF == 2) for (i = $1; i <= $2; i++) print i; else if ($1 != "") print $1}'))
[ ${#CPUS[@]} -gt 0 ] || CPUS=($(seq 0 31))   # DRY=1 off Linux
cpus_of() { local IFS=,; echo "${CPUS[*]:0:$1}"; }
manifest() {
  [ "$DRY" = 1 ] && return 0
  { echo "stage $1 $(date -Is)"; echo "rev $(basename "${RC_REV_DIR:-?}") host $(hostname) job ${SLURM_JOB_ID:-} cpus ${SLURM_CPUS_PER_TASK:-} allowed $ALLOWED"
    lscpu | grep -E "Model name|^CPU\(s\)|Thread\(s\) per core|NUMA node\(s\)|CPU max MHz|NUMA node[0-9]+ CPU"
    for f in /sys/devices/system/clocksource/clocksource0/current_clocksource /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor /sys/devices/system/cpu/cpufreq/boost /sys/kernel/mm/transparent_hugepage/enabled /sys/kernel/mm/transparent_hugepage/defrag /proc/sys/kernel/numa_balancing; do echo "$f: $(cat $f 2>/dev/null || echo n/a)"; done
    echo "loadavg $(cat /proc/loadavg)"; echo "procs >5% cpu: $(ps -eo pcpu=,comm= | awk '$1 > 5' | tr "\n" ";")"
    { numactl --hardware 2>/dev/null | grep -E "size|free"; } || true
  } > "$OUT/manifest_$1.txt"
}
busy_cpus() { echo "$1 $2" | awk -v s="$3" -v hz="$(getconf CLK_TCK)" '{u = ($13 + $14 + $15 + $18 + $19 + $20) - ($2 + $3 + $4 + $7 + $8 + $9); printf "%.2f", u / (s * hz)}'; }
quiet_node() {  # as same_node_job.sh: up to QUIET_WAIT x 10 s for fewer than QUIET_MAX busy CPUs, else stop (exit 3)
  [ "$DRY" = 1 ] && { echo "+ quiet_node"; return 0; }
  local i a b nb
  for i in $(seq 1 ${QUIET_WAIT:-60}); do
    a=$(head -1 /proc/stat); sleep 10; b=$(head -1 /proc/stat); nb=$(busy_cpus "$a" "$b" 10)
    echo "quiet check $i: $nb CPUs busy over 10 s" | tee -a "$OUT/node_load.txt"
    awk -v b="$nb" -v m="$QUIET_MAX" 'BEGIN {exit !(b < m)}' && return 0
  done
  echo "node $(hostname) not quiet ($nb busy CPUs), stopping"; ps -eo pcpu=,user=,comm= --sort=-pcpu | head -8 >> "$OUT/node_load.txt"; manifest noisy; exit 3
}
run_logged() {  # LOG CMD...: output into LOG, exit code into LOG and out/exit_codes.txt; nonzero stops the job
  local log=$1 rc=0; shift
  if [ "$DRY" = 1 ]; then echo "+ $* > $log"; return 0; fi
  "$@" > "$log" 2>&1 || rc=$?
  echo "exit $rc" >> "$log"; echo "exit $rc $(date -Is) $log: $*" >> "$OUT/exit_codes.txt"
  [ $rc = 0 ] || { echo "FAILED (exit $rc): $*"; tail -5 "$log"; exit $rc; }
}
place() {  # $1 = T, $2 = inter|local -> NUMA (numactl prefix) and a [numa] line in out/numa.txt
  if [ $2 = local ]; then NUMA="numactl --physcpubind=${CPUS[0]} --membind=0"; else NUMA="numactl --physcpubind=$(cpus_of $1) --interleave=all"; fi
  [ "$DRY" = 1 ] || echo "[numa] T=$1 $2: $NUMA -> $($NUMA numactl --show | tr '\n' ';')" | tee -a "$OUT/numa.txt"
}
OMPENV() { echo "OMP_NUM_THREADS=$1 OMP_PROC_BIND=close OMP_PLACES=threads OMP_DYNAMIC=false"; }
GT="$QDIR/rknn_gt_test_k{k}.bin"
hrnn_tp() {  # $1 = T, $2 = placement, $3 = passes, $4 = tag
  place $1 $2
  run_logged "$OUT/hrnn_tp_$4.log" env $(OMPENV $1) python rskip/experiments/hrnn/rss_time.py "$OUT/hrnn_tp_$4.time" $NUMA ./$BUILD/hrnn_search \
    --index_path $DIR/hrnn_K256.idx --query $QDIR/query_test.fbin --gt "$GT" --cells "$WORK/hrnn_cells.txt" --passes $3 --max_k_serve 256 \
    --tp_threads $1 --tp_min_ms $TP_MIN_MS --tp_csv "$OUT/hrnn_tp_$4.csv"
}
ARC=(--base $DIR/base.fbin --extra $ARCIN/extra_$name.bin --name $name --tmp "$WORK" --index_cache "$WORK/idx/arc.idx" --filters c2m48
     --col "$ARCIN/col_k{k}.bin" --code $ARCIN/code --M 16 --efC 200 --seed 1 --fixed 0 --pdc "$WORK/pdc/pdc{kpd}" --slkpd 100 --slp 64 --slkey 2
     --slcfg "$SLCFG" --query $QDIR/query_test.fbin --gt "$GT" --ks $KS --cells_from "$WORK/arc_cells.txt" --selfcheck 0)
[ -n "${ARC_FT:-}" ] && ARC+=(--fast_tail $ARC_FT)   # table decode of the tail
arc_tp() {  # $1 = T, $2 = placement, $3 = tag
  place $1 $2
  run_logged "$OUT/arc_tp_$3.log" env $(OMPENV $1) python rskip/experiments/hrnn/rss_time.py "$OUT/arc_tp_$3.time" $NUMA ./$BUILD/arc_search "${ARC[@]}" \
    --threads $1 --pin -1 --rounds $PASSES --tp_threads $1 --tp_min_ms $TP_MIN_MS --out "$OUT/arc_tp_$3.json"
  [ "$DRY" = 1 ] || grep -q "graph loaded from" "$OUT/arc_tp_$3.log" || { echo "arc graph not loaded from the cache (key differs?)"; exit 2; }
}

manifest start
x bash rskip/experiments/hrnn/build_cluster.sh $BUILD
# untimed check: the arc graph loads from the cache with this export and every cell key resolves (rounds 0: load, parse, exit)
run_logged "$OUT/arc_check.log" ./$BUILD/arc_search "${ARC[@]}" --threads 32 --pin -1 --rounds 0 --tp_threads 1 --out "$OUT/arc_check.json"
[ "$DRY" = 1 ] || grep -q "graph loaded from" "$OUT/arc_check.log" || { echo "arc graph not loaded from $CACHE (key differs?), stopping"; exit 2; }
if [ "$REF" = 1 ]; then  # single-threaded timed runs of the same cells with the flags of the single-thread runs (warm-up line first, as select_cells.py writes it)
  mkdir -p "$OUT/ref"; { head -1 "$WORK/hrnn_cells.txt"; cat "$WORK/hrnn_cells.txt"; } > "$WORK/hrnn_cells_ref.txt" 2>/dev/null || true
  run_logged "$OUT/ref/hrnn_time_K256.log" env OMP_NUM_THREADS=1 numactl --physcpubind=${CPUS[0]} --membind=0 ./$BUILD/hrnn_search --index_path $DIR/hrnn_K256.idx \
    --query $QDIR/query_test.fbin --gt "$GT" --cells "$WORK/hrnn_cells_ref.txt" --passes 1 --max_k_serve 256 --out_csv "$OUT/ref/hrnn_time_K256.csv" \
    --pq "$OUT/ref/hrnn_time_K256" --dump_results "$OUT/ref/hrnn_res_time_K256"
  run_logged "$OUT/ref/arc_cpp_${SHORT}_$name.log" numactl --membind=0 ./$BUILD/arc_search "${ARC[@]}" --threads 32 --pin ${CPUS[0]} --rounds 1 --count_threads 1 \
    --out "$OUT/ref/arc_cpp_${SHORT}_$name.json"
fi
quiet_node
manifest timed
if [ "$BRIDGE" = 1 ]; then hrnn_tp 1 local $PASSES T1_local; arc_tp 1 local T1_local; fi
for T in ${THREADS//,/ }; do hrnn_tp $T inter $PASSES T${T}_inter; arc_tp $T inter T${T}_inter; done
if [ "$SENTINEL" = 1 ]; then T=${THREADS##*,}; hrnn_tp $T inter 1 T${T}_inter_sentinel; fi
manifest end
echo "p33 done"
