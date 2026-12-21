#!/usr/bin/env bash
# Same-node job: one data set, one node, 32 CPUs. Untimed stages first
# (binaries, HRNN builds at HRNN_K, arc graphs at KREF, counting of every cell on the tuning half with 32 threads, the
# selection of the timed cells), then the quiet-node check and the timed stages on the test half (HRNN's selected cells, PASSES passes; the arc's
# selected cells, ROUNDS rounds, pinned), then a sentinel (the first HRNN cell again).
# Launch:
#   rc run cluster --name s1_sift --time 08:00:00 --cpus 32 --mem 120000 \
#     --env OMP_NUM_THREADS=32 [--env KEY=VALUE ...] -- bash rankdomain/same_node_job.sh sift-128-euclidean
# Environment (defaults in brackets):
#   QSPLIT    both|tune|test [both]: both = count on query_tune.fbin / rknn_gt_tune_k{k}.bin, time on the test files; one half = both stages on it
#   HRNN_K    build depths [50,100,256,500]: index hrnn_K<K>.idx (500 = hrnn.idx, HRNN's published setting), built here if missing
#   HRNN_SERVE 1 [1]: the timed HRNN runs at K < 500 use --max_k_serve K (served memory accounting); 2: served at every K incl. 500
#             (to measure served bytes at K = 500); 0: plain file at every K
#   HRNN_GRID "ef=10,20,50,100,200,400,800;theta=10,20,30,50,100,200,256,300,500;m=1,3,5,10,20,30,50,100,150,200" (theta filtered to [k, K])
#   HRNN_SELECT [10] / SELECT [3]: per (k, target), the cells with the fewest distance computations on the tuning queries that reach the target
#             are timed (HRNN 10 because in an earlier check the 3 lowest-count cells held the fastest timed cell in 86 of 90 cells, the 5 lowest in 90 of 90)
#   KREF      arc graphs arc_kref<K>_dec [32,100,256] (arc_export.py reads KREF); KS counted k [8,10,16,32,50,100,150,200,256]; KS_TIMED [10,50,100,256]
#   TARGETS   [0.9,0.95,0.98,0.99,0.995]; ROUNDS [3] arc timed rounds; PASSES [3] HRNN timed passes
#   CODE_NAME code key in data/cache/code_<ds>.npz [c2m48] (arc_export.py env DEC; CODE is the old name, still read); M [16], EFC [200]
#   CODE_FMT  tail format U|P1|P2 [P1] -> arc_export.py --fmt; KH head depth [64] -> --kh (0: no head); CODE_DROP 0|1 [1] -> --drop
#             (knot-drop variant); the export writes the rows of this variant (_blk.bin), which arc_search checks byte for byte
#   ARC_CODE_FMT  [unset] testing only: passes arc_search --code_fmt, which re-derives the widths and skips that check
#   ARC_FT    [unset] passes arc_search --fast_tail $ARC_FT to the timed arc calls (1 = tail decoded by table)
#   ARC_FILTERS [unset] filter list of the arc calls in place of the code (col = exact r_k from col_k<k>.bin, for k
#             below 8, where the code has no value); the blocks still hold the rows of CODE_NAME (arc_search --rows), so the graph cache
#             of the code runs is loaded. Result keys then carry no ":<code>" suffix.
#   LOCAL_CACHE [unset] 1: the arc graph cache is copied into $RC_RUN_DIR/idx and only the copy is used; the job stops (exit 4) if an arc
#             call did not log "graph loaded from <copy>"
#   W         compact tier, entries per point [32]: CSR lists data/cache/rd_<ds>_pdc<KPD>_W<W> (edges_cap.py / pd_lists.py), P = P2 = W
#   KPD       k_pd of the lists [256]; SLE [8,12,16,24] beam ef; SLL [2,3,5] seeds; PATIENCE [0,4,8,16,32,64,96,128,192,256,384];
#   SLKEY     navigation order [2 = plain distance]; CONT [D,kk] continuation orders; SLCFG explicit list (replaces the generated one)
#   TIER      compact|graph|list [compact]: graph = best-first without edges (bf families, PATIENCE), list = lists of width 512, P in SLP [128,256,512], P2 = 64 from the --pd list
#             A comma list runs the arc stages once per tier on one node; compact keeps the file names without suffix,
#             every other tier appends _<tier> to the arc output names (arc_count_<ds>_<name>_list.json, arc_cpp_<ds>_<name>_graph.json).
#   SEED      [1] arc graph build seed (build-to-build variance; cache file gets _s<SEED> when not 1). SEED alone counts and selects anew on the new
#             graph; to re-time the cells of a first run: RESUME_FROM=<s1 out dir> SEED=<s> KREF=100 TIER=compact HRNN=0.
#             Multi-thread builds vary even at one seed (hnswlib draws levels under a per-node lock).
#   LKPD      k_pd of the list tier [256] (lists rd_<ds>_pdc<LKPD>_W512, continuation rd_<ds>_pd<LKPD>_P64.i32); SLCFG_LIST its explicit cells
#   ARCIN_FROM=<dir> (used for SIFT-10M): a pre-built arc_export.py output (meta.json, col_k*, code_*, extra_*) is linked into the
#             run's arcin dir instead of running arc_export.py on the node (the 10^7 x 257 table stays local); its code variant must equal
#             VARIANT and it must hold extra_arc_kref<K>_dec.bin for every KREF and col_k<k>.bin for every KS (checked, else exit 2)
#   HRNN_OPTIONAL  [unset] comma list of HRNN_K values whose build may fail (SIFT-10M: 500): a failed build is recorded in
#             hrnn_build_failed_K<K>.txt and exit_codes.txt, its partial index removed, and K dropped from HRNN_K for the rest of the job
#   RESUME_FROM=<out dir of a timed-out run of the same set and settings>: copies its counting results (HRNN cells / count csv / select, arc
#   count json / _sel, build times (not index_bytes.txt), old exit_codes as exit_codes_prev.txt) and skips the counting stages whose result is present;
#   builds are cached anyway (HRNN index files in data/hrnn, arc index in data/cache). The timed stages run in full. Readout mixes the two dirs.
#   CELLS_FROM=<dir> (with RESUME_FROM): its hrnn_cells_K<K>.txt and arc_count_*_sel.txt replace the copied selection, so the
#   timed stages re-time chosen cells (rankdomain/jobs/r2_cells.py: the original cells as anchors plus new ones). DRY=1: print, list $OUT, stop.
#   QSUF [unset] suffix of the query and truth files (e.g. _od: MSMARCO queries without same-document segments in the base).
#   HRNN=0 / CPP=0 skip a method; NUMA=0 no numactl; QUIET_WAIT [60] x 10 s for fewer than QUIET_MAX [0.5] busy CPUs before the timed stages; THREADS [SLURM_CPUS_PER_TASK or 32]
# Outputs in $OUT = $RC_RUN_DIR/out: build_K<K>.time, hrnn_count_K<K>.csv (+ _k<k> records and dumps), hrnn_cells_K<K>.txt, hrnn_time_K<K>.csv,
#   arc_build_<name>.json, arc_count_<ds>_<name>.json (+ _pqc.bin, _cells.csv, _sel.txt), arc_cpp_<ds>_<name>.json (timed, + _pq.bin, _pqc.bin),
#   manifest_*.txt, node_load.txt, inputs.md5, exit_codes.txt (every arc_search / hrnn_search call), <job>.env (also copied to rankdomain/jobs/<job>.env).
#   Warm-up: hrnn_time_K<K>_warmup.txt names the warm-up cells (the first cell of every pass) that the readout drops.
set -euo pipefail
export PYTHONUNBUFFERED=1
DS=${1:-sift-128-euclidean}; DIR=data/hrnn/$DS; SHORT=${DS%%-*}
OUT=${RC_RUN_DIR:-rankdomain}/out; mkdir -p "$OUT"
if [ -n "${RESUME_FROM:-}" ]; then  # resume after a TIMEOUT: counting results from the old run, timed stages anew
  [ -d "$RESUME_FROM" ] || { echo "RESUME_FROM $RESUME_FROM missing"; exit 2; }
  for f in hrnn_cells_K*.txt hrnn_count_K*.csv hrnn_select_K*.txt build_K*.time arc_count_*_dec*.json arc_count_*_dec*_sel.txt arc_build_*.json; do cp "$RESUME_FROM"/$f "$OUT"/ 2>/dev/null || true; done   # not index_bytes.txt: the HRNN loop writes it anew
  cp "$RESUME_FROM/exit_codes.txt" "$OUT/exit_codes_prev.txt" 2>/dev/null || true; echo "resumed from $RESUME_FROM: $(ls "$OUT" | wc -l) files" | tee "$OUT/resume.txt"
fi
if [ -n "${CELLS_FROM:-}" ]; then  # these cell lists replace the resumed run's selection (counting stays skipped)
  { [ -n "${RESUME_FROM:-}" ] && [ -d "$CELLS_FROM" ]; } || { echo "CELLS_FROM=$CELLS_FROM needs RESUME_FROM and an existing dir"; exit 2; }
  rm -f "$OUT"/hrnn_cells_K*.txt "$OUT"/arc_count_*_sel.txt
  for f in "$CELLS_FROM"/hrnn_cells_K*.txt "$CELLS_FROM"/arc_count_*_sel.txt; do [ -f "$f" ] || continue; tr -d '\r' < "$f" > "$OUT/$(basename "$f")"; done   # CR: git archive with autocrlf
  echo "cells from $CELLS_FROM: $(cd "$OUT" && wc -l hrnn_cells_K*.txt arc_count_*_sel.txt 2>/dev/null | tr -s ' \n' ' ')" | tee -a "$OUT/resume.txt"
fi
JOB=$(basename "${RC_RUN_DIR:-local_$$}")_${SLURM_JOB_ID:-local}
BUILD=data/hrnn/build-samenode-${SLURM_JOB_ID:-local}   # per job, so that two jobs do not share a build dir
THREADS=${THREADS:-${SLURM_CPUS_PER_TASK:-32}}
QSPLIT=${QSPLIT:-both}; HRNN_K=${HRNN_K:-50,100,256,500}; HRNN_SERVE=${HRNN_SERVE:-1}; HRNN_SELECT=${HRNN_SELECT:-10}; SELECT=${SELECT:-3}
HRNN_GRID=${HRNN_GRID:-"ef=10,20,50,100,200,400,800;theta=10,20,30,50,100,200,256,300,500;m=1,3,5,10,20,30,50,100,150,200"}
KREF=${KREF:-32,100,256}; KS=${KS:-8,10,16,32,50,100,150,200,256}; KS_TIMED=${KS_TIMED:-10,50,100,256}; TARGETS=${TARGETS:-0.9,0.95,0.98,0.99,0.995}
ROUNDS=${ROUNDS:-3}; PASSES=${PASSES:-3}; M=${M:-16}; EFC=${EFC:-200}
CODE_NAME=${CODE_NAME:-${CODE:-c2m48}}; CODE_FMT=${CODE_FMT:-P1}; KH=${KH:-64}; CODE_DROP=${CODE_DROP:-1}; QUIET_MAX=${QUIET_MAX:-0.5}
VARIANT=${CODE_NAME}_${CODE_FMT}_KH$KH$([ "$CODE_DROP" = 1 ] && echo _drop || true)${ARC_CODE_FMT:+_cf$ARC_CODE_FMT}   # index cache key: the blocks hold these rows
W=${W:-32}; KPD=${KPD:-256}; SLE=${SLE:-8,12,16,24}; SLL=${SLL:-2,3,5}; PATIENCE=${PATIENCE:-0,4,8,16,32,64,96,128,192,256,384}; SLKEY=${SLKEY:-2}; CONT=${CONT:-D,kk}; TIER=${TIER:-compact}; LKPD=${LKPD:-256}; SEED=${SEED:-1}; SEEDTAG=$([ "$SEED" = 1 ] || echo _s$SEED)
case $QSPLIT in both) CSPLIT=tune; TSPLIT=test;; tune|test) CSPLIT=$QSPLIT; TSPLIT=$QSPLIT;; *) echo "QSPLIT=$QSPLIT"; exit 2;; esac
QSUF=${QSUF:-}   # query / truth file suffix, e.g. _od (rankdomain/a4_outdoc_prep.py); empty: the standard files
QC=$DIR/query_$CSPLIT$QSUF.fbin; GC="$DIR/rknn_gt_${CSPLIT}${QSUF}_k{k}.bin"; QT=$DIR/query_$TSPLIT$QSUF.fbin; GT="$DIR/rknn_gt_${TSPLIT}${QSUF}_k{k}.bin"
# NUMA: the nodes used have 8 NUMA nodes of 4 cores and numa_balancing=1. Both timed drivers bind their memory to node 0
# and run their timed thread on CPU 0 (HRNN single-threaded via numactl, the arc pins after loading its graph). NUMA=0: off.
if [ "${NUMA:-1}" != 0 ] && command -v numactl >/dev/null; then
  NUMA_HRNN="numactl --physcpubind=0 --membind=0"; NUMA_ARC="numactl --membind=0"; PIN=0   # membind: --preferred fell back to remote nodes once node 0 held page cache
else
  NUMA_HRNN=""; NUMA_ARC=""; PIN=-1
fi
if [ "${DRY:-0}" = 1 ]; then  # local check: variables and the RESUME_FROM / CELLS_FROM copies; nothing is built, written elsewhere or run
  for v in DS RESUME_FROM CELLS_FROM QSPLIT HRNN_K HRNN_SERVE KREF KS KS_TIMED TARGETS ROUNDS PASSES VARIANT M EFC W KPD LKPD SLE SLL PATIENCE CONT TIER OUT; do echo "DRY $v=${!v:-}"; done
  ls -l "$OUT"; exit 0
fi
{ echo "# $JOB $(date -Is) $DS on $(hostname)"; for v in DS RESUME_FROM CELLS_FROM QSPLIT QSUF HRNN_K HRNN_OPTIONAL ARCIN_FROM HRNN_SERVE HRNN_GRID HRNN_SELECT SELECT KREF KS KS_TIMED TARGETS ROUNDS PASSES CODE_NAME CODE_FMT KH CODE_DROP KTAB ARC_CODE_FMT ARC_FT ARC_FILTERS LOCAL_CACHE VARIANT M EFC W KPD SLE SLL PATIENCE SLKEY CONT SLCFG SLCFG_LIST TIER LKPD SEED HRNN CPP NUMA THREADS QUIET_WAIT QUIET_MAX RC_RUN_DIR RC_REV_DIR SLURM_JOB_ID SLURM_CPUS_PER_TASK OMP_NUM_THREADS; do echo "$v=${!v:-}"; done; } > "$OUT/$JOB.env"
mkdir -p rankdomain/jobs 2>/dev/null && cp "$OUT/$JOB.env" "rankdomain/jobs/$JOB.env" 2>/dev/null || true
echo "node $(hostname)"; lscpu | grep "Model name" | tee "$OUT/node.txt"; hostname >> "$OUT/node.txt"
manifest() {  # environment of the timed runs, read by rankdomain/check_timing.py
  { echo "stage $1 $(date -Is)"; echo "rev $(basename "${RC_REV_DIR:-?}") host $(hostname) job ${SLURM_JOB_ID:-} cpus ${SLURM_CPUS_PER_TASK:-}"
    lscpu | grep -E "Model name|^CPU\(s\)|NUMA node\(s\)|CPU max MHz"
    for x in /sys/devices/system/clocksource/clocksource0/current_clocksource /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor /sys/devices/system/cpu/cpufreq/boost /sys/kernel/mm/transparent_hugepage/enabled /sys/kernel/mm/transparent_hugepage/defrag /proc/sys/kernel/numa_balancing; do echo "$x: $(cat $x 2>/dev/null || echo n/a)"; done
    echo "loadavg $(cat /proc/loadavg)"; echo "procs >5% cpu: $(ps -eo pcpu=,comm= | awk '$1 > 5' | tr "\n" ";")"
    echo "numa_hrnn: ${NUMA_HRNN:-none} -> $( [ -n "${NUMA_HRNN:-}" ] && $NUMA_HRNN numactl --show | tr "\n" ";")"
    echo "numa_arc: ${NUMA_ARC:-none} -> $( [ -n "${NUMA_ARC:-}" ] && $NUMA_ARC numactl --show | tr "\n" ";")"
    { numactl --hardware 2>/dev/null | grep -E "node 0 (size|free)"; } || true   # set -e + pipefail: no numactl / no match must not stop the job
  } > "$OUT/manifest_$1.txt"
}
busy_cpus() {  # CPUs busy on the whole node over the stretch between two /proc/stat readings ($1, $2) of $3 seconds
  echo "$1 $2" | awk -v s="$3" -v hz="$(getconf CLK_TCK)" '{u = ($13 + $14 + $15 + $18 + $19 + $20) - ($2 + $3 + $4 + $7 + $8 + $9); printf "%.2f", u / (s * hz)}'
}
quiet_node() {  # a node can carry busy CPUs while idle in SLURM's view; wait up to QUIET_WAIT x 10 s for < QUIET_MAX busy CPUs, else stop (exit 3)
  local i a b nb
  for i in $(seq 1 ${QUIET_WAIT:-60}); do
    a=$(head -1 /proc/stat); sleep 10; b=$(head -1 /proc/stat); nb=$(busy_cpus "$a" "$b" 10)
    echo "quiet check $i: $nb CPUs busy over 10 s" | tee -a "$OUT/node_load.txt"
    awk -v b="$nb" -v m="$QUIET_MAX" 'BEGIN {exit !(b < m)}' && return 0
  done
  echo "node $(hostname) not quiet ($nb busy CPUs), stopping"; ps -eo pcpu=,user=,comm= --sort=-pcpu | head -8 >> "$OUT/node_load.txt"; manifest noisy; exit 3
}
run_logged() {  # [-q] LOG CMD...: stdout+stderr into LOG (-q: not echoed); success is the exit code alone (arc_search prints
  # "export rows checked" before the byte comparison; a differing row throws), recorded in LOG and $OUT/exit_codes.txt; nonzero stops the job
  local quiet=0 log rc=0; [ "$1" = -q ] && { quiet=1; shift; }; log=$1; shift
  if [ $quiet = 1 ]; then "$@" > "$log" 2>&1 || rc=$?; else "$@" 2>&1 | tee "$log" || rc=$?; fi
  echo "exit $rc" >> "$log"; echo "exit $rc $(date -Is) $log: $*" >> "$OUT/exit_codes.txt"
  [ $rc = 0 ] || { echo "FAILED (exit $rc): $*"; tail -5 "$log"; exit $rc; }
}
lcache() {  # LOCAL_CACHE=1: CACHE -> job-local copy (made once per file); the shared cache is only read
  [ "${LOCAL_CACHE:-}" = 1 ] || return 0
  local lc=${RC_RUN_DIR:-/tmp/arc_$$}/idx/$(basename "$CACHE")
  [ -f "$CACHE" ] || { echo "missing index cache $CACHE"; exit 2; }
  if [ ! -f "$lc" ]; then mkdir -p "$(dirname "$lc")"; { md5sum "$CACHE.sum"; ls -la --time-style=full-iso "$CACHE"; } >> "$OUT/inputs.md5"; cp "$CACHE" "$lc"; cp "$CACHE.sum" "$lc.sum"; fi
  CACHE=$lc
}
loaded() {  # LOCAL_CACHE=1: stop if the arc call did not load the copy (cache key differed, graph rebuilt)
  [ "${LOCAL_CACHE:-}" = 1 ] || return 0
  grep -q "graph loaded from $CACHE" "$1" || { echo "$1: graph cache $CACHE not loaded (rebuilt?), stopping"; exit 4; }
}
manifest start
bash rskip/experiments/hrnn/build_cluster.sh $BUILD   # once per job: HRNN and arc_search from one compile on this node
for f in $QC $QT; do [ -f "$f" ] || { echo "missing $f (split files)"; exit 2; }; done
for k in ${KS//,/ }; do for s in $CSPLIT $TSPLIT; do [ -f "$DIR/rknn_gt_${s}${QSUF}_k$k.bin" ] || { echo "missing $DIR/rknn_gt_${s}${QSUF}_k$k.bin"; exit 2; }; done; done
md5sum "$DIR"/base.fbin $QC $QT "$DIR"/rknn_gt_{${CSPLIT},${TSPLIT}}${QSUF}_k*.bin | sort -u | tee "$OUT/inputs.md5"
idx_of() { [ "$1" = 500 ] && echo hrnn.idx || echo hrnn_K$1.idx; }
grid() { echo "$HRNN_GRID" | tr ';' '\n' | grep "^$1=" | cut -d= -f2; }

# ---- untimed: HRNN builds (unpinned, THREADS threads, timed by rss_time.py), counting on the tuning half, selection of the timed cells
if [ "${HRNN:-1}" != 0 ]; then
  for K in ${HRNN_K//,/ }; do
    idx=$(idx_of $K)
    BCMD=(python rskip/experiments/hrnn/rss_time.py "$OUT/build_K$K.time" ./$BUILD/hrnn_build --base "$DIR/base.fbin" --index_path "$DIR/$idx" \
        --M 16 --ef_construction 400 --K_knng $K --nn_iters 10 --nn_sample 50 --num_threads $THREADS)
    if [ ! -f "$DIR/$idx" ] && [[ ",${HRNN_OPTIONAL:-}," == *",$K,"* ]]; then   # build allowed to fail (out of memory): recorded, K dropped
      rc=0; "${BCMD[@]}" > "$OUT/hrnn_build_K$K.log" 2>&1 || rc=$?
      echo "exit $rc" >> "$OUT/hrnn_build_K$K.log"; echo "exit $rc $(date -Is) $OUT/hrnn_build_K$K.log: ${BCMD[*]}" >> "$OUT/exit_codes.txt"
      if [ $rc != 0 ]; then
        { echo "HRNN build K=$K failed (exit $rc) $(date -Is), job --mem ${SLURM_MEM_PER_NODE:-?} MB"; tail -5 "$OUT/hrnn_build_K$K.log"; cat "$OUT/build_K$K.time" 2>/dev/null || true; } | tee "$OUT/hrnn_build_failed_K$K.txt"
        rm -f "$DIR/$idx"; continue
      fi
    else
      [ -f "$DIR/$idx" ] || run_logged "$OUT/hrnn_build_K$K.log" "${BCMD[@]}"
    fi
    stat -c '%s %n' "$DIR/$idx" | tee -a "$OUT/index_bytes.txt"
  done
  HRNN_K=$(for K in ${HRNN_K//,/ }; do [ -f "$DIR/$(idx_of $K)" ] && echo $K || true; done | paste -sd, -)   # failed optional builds dropped
  [ -n "$HRNN_K" ] || { echo "no HRNN index built"; exit 2; }
  echo "HRNN_K after builds: $HRNN_K" | tee -a "$OUT/index_bytes.txt"
  manifest hrnn_count
  for K in ${HRNN_K//,/ }; do
    [ -n "${RESUME_FROM:-}" ] && [ -s "$OUT/hrnn_cells_K$K.txt" ] && { echo "resume: HRNN count K=$K present"; continue; }
    idx=$(idx_of $K); rm -f "$OUT/hrnn_count_K$K.csv"
    for k in ${KS//,/ }; do
      [ $k -le $K ] || continue
      th=$(python -c "print(','.join(t for t in '$(grid theta)'.split(',') if min($k, ${HRNN_THETA_MIN:-$k}, ${HRNN_THETA_FRAC:-1} * $k) <= int(t) <= $K))")   # HRNN_THETA_MIN (m6_eqmem.sh), HRNN_THETA_FRAC (gc_grid.sh): theta below k allowed, from that value or from that share of k
      [ -n "$th" ] || continue
      echo "=== HRNN count K=$K k=$k thetas $th"
      run_logged -q "$OUT/hrnn_count_K${K}_k$k.log" ./$BUILD/hrnn_search --index_path "$DIR/$idx" --query $QC --gt "$GC" --k $k --ef_grid "$(grid ef)" --K_prime_grid "$th" --m "$(grid m)" \
        --count --threads $THREADS --out_csv "$OUT/hrnn_count_K$K.csv" --pq "$OUT/hrnn_count_K${K}_k$k" --dump_results "$OUT/hrnn_res_K${K}_k$k"
    done
    python rankdomain/jobs/select_cells.py "$OUT/hrnn_count_K$K.csv" "$OUT/hrnn_cells_K$K.txt" --select $HRNN_SELECT --ks $KS_TIMED --targets $TARGETS | tee "$OUT/hrnn_select_K$K.txt"
  done
fi

# ---- untimed: arc export, graphs (build_only, cached), counting on the tuning half (THREADS threads), selection
if [ "${CPP:-1}" != 0 ]; then
  ARCIN=${RC_RUN_DIR:-rankdomain}/arcin
  EXPORT=(--fmt $CODE_FMT --kh $KH --kref $KREF); [ "$CODE_DROP" = 1 ] && EXPORT+=(--drop); [ "${LOWK:-}" = 1 ] && EXPORT+=(--lowk)   # the variant is chosen here, not in arc_search
  if [ -n "${ARCIN_FROM:-}" ]; then   # pre-built export (SIFT-10M): checked against VARIANT / KREF / KS, linked; arc_export.py not run
    run_logged "$OUT/arc_export.log" python rankdomain/big_prep.py arcincheck "$ARCIN_FROM" "$CODE_NAME" "${VARIANT#${CODE_NAME}_}" "$KREF" "$KS"
    mkdir -p $ARCIN; for f in "$ARCIN_FROM"/*; do ln -sf "$(readlink -f "$f")" $ARCIN/; done; cp $ARCIN/meta.json "$OUT/arc_export_meta.json"
  else
    run_logged "$OUT/arc_export.log" env KREF=$KREF DEC=$CODE_NAME python rankdomain/arc_export.py $SHORT $KS $ARCIN "${EXPORT[@]}"; cp $ARCIN/meta.json "$OUT/arc_export_meta.json"
  fi
  md5sum $ARCIN/* | tee -a "$OUT/inputs.md5"
  BF=(--filters ${ARC_FILTERS:-$CODE_NAME} ${ARC_FILTERS:+--rows $CODE_NAME} --col "$ARCIN/col_k{k}.bin" --code $ARCIN/code --M $M --efC $EFC --seed $SEED --fixed 0 --targets $TARGETS)
  [ "${LOWK:-}" = 1 ] && BF+=(--lowk $ARCIN/lowk_$CODE_NAME.bin)   # stored r_1 .. r_7, the membership radius at k < 8 (rankdomain/lowk.py)
  [ -n "${ARC_CODE_FMT:-}" ] && BF+=(--code_fmt $ARC_CODE_FMT)   # testing only: clears the export's lo/w/rows, no byte check
  PDCD=${RC_RUN_DIR:-/tmp/arc_$$}/pdc; mkdir -p "$PDCD"
  link_pdc() { local f=data/cache/rd_${SHORT}_pdc$1_W$2; [ -f $f.off ] || { echo "missing $f.off (edges_cap.py / pd_lists.py $SHORT $1 c$2)"; exit 2; }
               ln -sf "$PWD/$f.off" "$PDCD/pdc$1.off"; ln -sf "$PWD/$f.i32" "$PDCD/pdc$1.i32"
               [ -e "$PDCD/.md5_$1_$2" ] || { md5sum $f.off $f.i32 | tee -a "$OUT/inputs.md5"; touch "$PDCD/.md5_$1_$2"; }; }   # once per list file, by its real name
  cfgs() {  # seeded-list configurations ($2 = kpd): beam E, seeds L, continuation o<P2>p<PAT><D|kk> from the list itself (compact) or c<P2> from the --pd list (list tier)
    local E L P ord o=; for E in ${SLE//,/ }; do for L in ${SLL//,/ }; do for P in ${PATIENCE//,/ }; do for ord in ${CONT//,/ }; do
      [ $P = 0 ] && [ $ord != ${CONT%%,*} ] && continue
      o="$o,${2}e${E}l${L}$1$P$([ $ord = kk ] && echo kk)"; done; done; done; done; echo "${o#,}"; }
  tier_bf() {  # $1 = tier -> TB (tier flags), TS (output-name suffix; none for compact)
    TS=_$1; [ $1 = compact ] && TS=
    case $1 in
      compact) link_pdc $KPD $W; TB=(--pdc "$PDCD/pdc{kpd}" --slkpd $KPD --slp $W --slkey $SLKEY --slcfg "${SLCFG:-$(cfgs o${W}p $KPD)}");;
      list)    link_pdc $LKPD 512; PDF="data/cache/rd_${SHORT}_pd{kpd}_P${PDW:-64}.i32"; [ -f "data/cache/rd_${SHORT}_pd${LKPD}_P${PDW:-64}.i32" ] || python rankdomain/pd_lists.py $SHORT $LKPD ${PDW:-64}
               TB=(--pdc "$PDCD/pdc{kpd}" --slkpd $LKPD --slp ${SLP:-128,256,512} --slkey $SLKEY --pd "$PDF" --kpds $LKPD --pdp 64 --slcfg "${SLCFG_LIST:-$(cfgs c64p $LKPD)}");;
      graph)   TB=(--patience $PATIENCE --kkey ${KKEY:-0,1});;
      *) echo "TIER=$1"; exit 2;;
    esac; }
  for T in ${TIER//,/ }; do tier_bf $T; done   # links and pd lists of every tier up front; a bad tier stops the job here
  manifest arc_count
  for K in ${KREF//,/ }; do
    name=arc_kref${K}_dec; CACHE=data/cache/arcidx_${SHORT}_${name}_M${M}_efC${EFC}_${VARIANT}${SEEDTAG}.idx; lcache
    common=(--base $DIR/base.fbin --extra $ARCIN/extra_$name.bin --name $name --threads $THREADS --tmp ${RC_RUN_DIR:-/tmp} --index_cache $CACHE "${BF[@]}")
    tier_bf ${TIER%%,*}
    run_logged "$OUT/arc_build_$name.log" ./$BUILD/arc_search "${common[@]}" "${TB[@]}" --query $QC --gt "$GC" --ks $KS --build_only 1 --out "$OUT/arc_build_$name.json"
    loaded "$OUT/arc_build_$name.log"
    for T in ${TIER//,/ }; do
      tier_bf $T
      [ -n "${RESUME_FROM:-}" ] && [ -s "$OUT/arc_count_${SHORT}_${name}${TS}_sel.txt" ] && { echo "resume: arc count $name$TS present"; continue; }
      run_logged "$OUT/arc_count_${SHORT}_$name$TS.log" ./$BUILD/arc_search "${common[@]}" "${TB[@]}" --query $QC --gt "$GC" --ks $KS --count_only 1 --count_threads $THREADS --select $SELECT \
        --out "$OUT/arc_count_${SHORT}_$name$TS.json"
      loaded "$OUT/arc_count_${SHORT}_$name$TS.log"
    done
  done
fi

# ---- timed stages on the test half: quiet node first; HRNN (numactl, single thread), then the arc (pinned after loading), then the sentinel
quiet_node
hrnn_time() {  # $1 = K, $2 = tag suffix, $3 = cells-file suffix, $4 = passes; served at K < 500 when HRNN_SERVE=1
  local K=$1 idx=$(idx_of $1) serve=; { [ "$HRNN_SERVE" = 2 ] || { [ "$HRNN_SERVE" = 1 ] && [ $K -lt 500 ]; }; } && serve="--max_k_serve $K"
  local a b t0 t1 cf="$OUT/hrnn_cells_K$K$3.txt" np=${4:-$PASSES} n p w=; a=$(head -1 /proc/stat); t0=$(date +%s.%N)
  run_logged "$OUT/hrnn_time_K$K$2.log" env OMP_NUM_THREADS=1 python rskip/experiments/hrnn/rss_time.py "$OUT/hrnn_time_K$K$2.time" $NUMA_HRNN ./$BUILD/hrnn_search --index_path "$DIR/$idx" --query $QT --gt "$GT" \
    --cells "$cf" --passes $np $serve --out_csv "$OUT/hrnn_time_K$K$2.csv" --pq "$OUT/hrnn_time_K$K$2" --dump_results "$OUT/hrnn_res_time_K$K$2"
  b=$(head -1 /proc/stat); t1=$(date +%s.%N)
  # select_cells.py writes the first cell twice (warm-up) and hrnn_search repeats the whole file per pass, so the warm-up is the
  # first cell of every pass: cell index p*n in <pq>_cells.csv / _pqc.bin, the first row of each pass in the csv. The sentinel file has no warm-up line.
  n=$(wc -l < "$cf"); if [ -z "$3" ]; then for p in $(seq 0 $((np - 1))); do w="$w${w:+,}$((p * n))"; done; fi
  echo "cells_file $cf lines $n passes $np warmup_cells ${w:-none}" > "$OUT/hrnn_time_K$K$2_warmup.txt"
  echo "hrnn K=$K $2 busy $(busy_cpus "$a" "$b" "$(echo "$t0 $t1" | awk '{print $2 - $1}')") CPUs over $(echo "$t0 $t1" | awk '{printf "%.1f", $2 - $1}') s" >> "$OUT/node_load.txt"
}
if [ "${HRNN:-1}" != 0 ]; then
  manifest hrnn_time
  for K in ${HRNN_K//,/ }; do rm -f "$OUT/hrnn_time_K$K.csv"; hrnn_time $K "" "" ; done
fi
if [ "${CPP:-1}" != 0 ]; then
  manifest arc_time
  for K in ${KREF//,/ }; do
    name=arc_kref${K}_dec; CACHE=data/cache/arcidx_${SHORT}_${name}_M${M}_efC${EFC}_${VARIANT}${SEEDTAG}.idx; lcache
    FT=(); [ -n "${ARC_FT:-}" ] && FT=(--fast_tail $ARC_FT)   # table decode of the tail in the timed calls
    for T in ${TIER//,/ }; do
      tier_bf $T
      run_logged "$OUT/arc_cpp_${SHORT}_$name$TS.log" $NUMA_ARC ./$BUILD/arc_search --pin $PIN --base $DIR/base.fbin --extra $ARCIN/extra_$name.bin --name $name --threads $THREADS --tmp ${RC_RUN_DIR:-/tmp} --index_cache $CACHE "${BF[@]}" "${TB[@]}" "${FT[@]}" \
        --query $QT --gt "$GT" --ks $KS_TIMED --cells_from "$OUT/arc_count_${SHORT}_${name}${TS}_sel.txt" --rounds $ROUNDS --selfcheck 0 --count_threads 1 \
        --out "$OUT/arc_cpp_${SHORT}_$name$TS.json"   # the stage-3 count runs on the pinned CPU; 1 thread, results identical
      loaded "$OUT/arc_cpp_${SHORT}_$name$TS.log"
    done
  done
fi
if [ "${HRNN:-1}" != 0 ]; then  # drift sentinel: the first K's first cell once more after the arc
  manifest sentinel; K=${HRNN_K%%,*}; head -1 "$OUT/hrnn_cells_K$K.txt" > "$OUT/hrnn_cells_K${K}_sentinel.txt"; hrnn_time $K _sentinel _sentinel 1
fi
manifest end
python rankdomain/check_timing.py "$OUT" | tee "$OUT/check.txt" || true
echo "job done"
