#!/usr/bin/env bash
# Constant-memory baselines: one data set, one node, 32 CPUs.
# HNSW-SFT and HNSW-RDT (rknn_hnsw_sft_search on a knn_build graph) at k in {10, 100}; HAMG (hamg_build / hamg_search) only on SIFT and Msong.
# Untimed: binaries (build_cluster.sh), query/truth subsets, builds with THREADS threads. Timed: quiet-node gate, then every search single-threaded
# (OMP_NUM_THREADS=1, numactl --physcpubind=0 --membind=0 as same_node_job.sh) on the first queries of the TEST half, against rknn_gt_test_k<k>.bin.
# Order: knn_build -> gate -> SFT, RDT -> hamg_build (4 h cap) -> gate -> HAMG, so a long HAMG build cannot cost the SFT/RDT results.
# Inputs: data/hrnn/<ds>/{base.fbin,query_test.fbin,rknn_gt_test_k10.bin,rknn_gt_test_k100.bin}, rankdomain/, rskip/third_party/hrnn,
# rskip/experiments/hrnn/{build_cluster.sh,rss_time.py}. Launch:
#   rc run cluster --name p22_<set> --time 04:00:00 --cpus 32 --mem 64000 -- bash rankdomain/baselines_job.sh <data/hrnn dir name>
# Environment (defaults in brackets):
#   METHODS   [sft,rdt,hamg for sift* and msong*, else sft,rdt]   KS [10,100]
#   NQ        [1000 for sift*, else 500]: first NQ test queries for SFT/RDT; NQ_HAMG [100] for HAMG (HAMG's own protocol); fewer if the test half is smaller
#   T_GRID [1,2,3,5,7,10]  VEF [100,200] (verify_ef)  CAP_MIN [30] (CAP_S: seconds, overrides, for tests): per (set, method, k) budget of search wall time (cell wall minus the printed index
#             load time); the grid runs t outer, verify_ef inner; the cell that crosses the budget is killed (timeout), recorded "capped", and the rest is skipped
#   R_GRID [0.5,0.8,0.9,0.95,0.99]  HAMG_EF [200]  HAMG_M [16]  HAMG_C [8000]  HAMG_DM [80]  HAMG_EFC [200]
#   HAMG_M0   [8000]: bottom-layer capacity, must be >= C (hamg.h throws for C > M0, the binary's default is 5000). The block of every point is allocated
#             at M0 slots whether used or not: about 4*M0 bytes per point (32 KB), so the index FILE is about 32 GB per 1M points. avg_degree is in build_hamg.log.
#   HAMG_BUILD_CAP_H [4]: hamg_build is killed after this many hours (exit 124 in exit_codes.txt, HAMG skipped, job continues)
#   KNN_M [16]  KNN_EFC [400]  (knn_build; SFT and RDT share the graph)
#   KEEP_HAMG [1]: 0 deletes the HAMG index file at the end of the job (about 33 GB; the cache lives in data/hrnn/<ds>)
#   BINS=<dir with the four binaries>: skip build_cluster.sh (local smoke)   THREADS [SLURM_CPUS_PER_TASK or 32]   NUMA=0: no numactl
#   QUIET_WAIT [60] x 10 s for fewer than QUIET_MAX [0.5] busy CPUs before each timed stage (else exit 3)   LOAD_ALLOW [300] / LOAD_ALLOW_HAMG [600]: seconds on top of the
#   remaining budget that a cell may spend loading its index before timeout kills it
# Outputs in $OUT = $RC_RUN_DIR/out: sft_<ds>.csv, rdt_<ds>.csv, hamg_<ds>.csv (one row per cell: ds,method,k,nq,t,verify_ef,r,k_bar,recall,precision,
#   precision_micro,avg_results,mean_gt,search_ms,ms_per_q,anns_cands_per_q,cell_wall_s,exit,status,dump; status ok|capped|failed|warmup),
#   caps_<ds>.csv (per method and k: budget, used, complete|cap_hit, cells done of total), index_bytes_<ds>.csv (bytes, bytes per point, bytes per point
#   without the vector, build seconds, max RSS), build_*.log/.time, <method>_k<k>_*.log per cell, res/ (result dumps if the binary supports --dump_results),
#   sub/ (query and truth subsets), manifest_*.txt, node_load.txt, inputs.md5, exit_codes.txt, <job>.env (copied to rankdomain/jobs/).
# Metrics: recall is the binary's macro recall (queries with |GT| > 0) over the first nq queries. Precision needs the returned ids: the vendored
#   binaries have no --dump_results, so precision stays empty (avg_results and mean_gt are there); a patch to both searchers adds the
#   dump (applied: exact macro and micro precision). No binary counts distance computations (HAMG: anns_cands_per_q = kNN verifications per query).
# HAMG: hamg_search times one model-preparation call inside its first block, so r is run twice at the start (first block status=warmup, its
#   time = preparation + one pass); the kept blocks exclude it. All r of one k run in one process (one index load); the budget is the process timeout.
set -euo pipefail
export PYTHONUNBUFFERED=1
DS=${1:?usage: baselines_job.sh <data/hrnn dir name>}; DIR=data/hrnn/$DS
OUT=${RC_RUN_DIR:-rankdomain}/out; mkdir -p "$OUT/sub" "$OUT/res"
JOB=$(basename "${RC_RUN_DIR:-local_$$}")_${SLURM_JOB_ID:-local}
BUILD=data/hrnn/build-p22-${SLURM_JOB_ID:-local}
THREADS=${THREADS:-${SLURM_CPUS_PER_TASK:-32}}
case $DS in sift*|msong*) DEF_METHODS=sft,rdt,hamg;; *) DEF_METHODS=sft,rdt;; esac
case $DS in sift*) DEF_NQ=1000;; *) DEF_NQ=500;; esac
METHODS=${METHODS:-$DEF_METHODS}; KS=${KS:-10,100}; NQ=${NQ:-$DEF_NQ}; NQ_HAMG=${NQ_HAMG:-100}
T_GRID=${T_GRID:-1,2,3,5,7,10}; VEF=${VEF:-100,200}; CAP_MIN=${CAP_MIN:-30}
R_GRID=${R_GRID:-0.5,0.8,0.9,0.95,0.99}; HAMG_EF=${HAMG_EF:-200}; HAMG_M=${HAMG_M:-16}; HAMG_C=${HAMG_C:-8000}; HAMG_DM=${HAMG_DM:-80}; HAMG_EFC=${HAMG_EFC:-200}
HAMG_M0=${HAMG_M0:-8000}; HAMG_BUILD_CAP_H=${HAMG_BUILD_CAP_H:-4}; KNN_M=${KNN_M:-16}; KNN_EFC=${KNN_EFC:-400}
LOAD_ALLOW=${LOAD_ALLOW:-300}; LOAD_ALLOW_HAMG=${LOAD_ALLOW_HAMG:-600}; QUIET_MAX=${QUIET_MAX:-0.5}
KNN_IDX=$DIR/knn_M${KNN_M}_efC${KNN_EFC}.idx
HAMG_IDX=$DIR/hamg_M${HAMG_M}_M0${HAMG_M0}_C${HAMG_C}_dm${HAMG_DM}_efC${HAMG_EFC}.idx
has() { case ",$METHODS," in *",$1,"*) return 0;; *) return 1;; esac; }
FAIL=0
{ echo "# $JOB $(date -Is) $DS on $(hostname)"; for v in DS METHODS KS NQ NQ_HAMG T_GRID VEF CAP_MIN CAP_S R_GRID HAMG_EF HAMG_M HAMG_M0 HAMG_C HAMG_DM HAMG_EFC HAMG_BUILD_CAP_H KNN_M KNN_EFC BINS NUMA THREADS \
  LOAD_ALLOW LOAD_ALLOW_HAMG QUIET_WAIT QUIET_MAX RC_RUN_DIR RC_REV_DIR SLURM_JOB_ID SLURM_CPUS_PER_TASK OMP_NUM_THREADS; do echo "$v=${!v:-}"; done; } > "$OUT/$JOB.env"
mkdir -p rankdomain/jobs 2>/dev/null && cp "$OUT/$JOB.env" "rankdomain/jobs/$JOB.env" 2>/dev/null || true
echo "node $(hostname)"; { lscpu | grep "Model name" || true; } | tee "$OUT/node.txt"; hostname >> "$OUT/node.txt"

pick_numa() {  # $1 = index bytes: membind to node 0 as same_node_job.sh when the file fits (x1.15) into node 0's memory, else --preferred=0 (membind would fail)
  NUMA_CMD=""
  if [ "${NUMA:-1}" != 0 ] && command -v numactl >/dev/null; then
    local mb; mb=$(numactl --hardware 2>/dev/null | awk '/node 0 size/ {print $4}' || true)
    if [ -n "$mb" ] && awk -v b="$1" -v m="$mb" 'BEGIN {exit !(b * 1.15 > m * 1048576)}'; then
      NUMA_CMD="numactl --physcpubind=0 --preferred=0"; echo "index $1 B does not fit node 0 ($mb MB): $NUMA_CMD" | tee -a "$OUT/node_load.txt"
    else NUMA_CMD="numactl --physcpubind=0 --membind=0"; fi
  fi
}
manifest() {  # environment of the timed runs (as same_node_job.sh)
  { echo "stage $1 $(date -Is)"; echo "rev $(basename "${RC_REV_DIR:-?}") host $(hostname) job ${SLURM_JOB_ID:-} cpus ${SLURM_CPUS_PER_TASK:-}"
    lscpu | grep -E "Model name|^CPU\(s\)|NUMA node\(s\)|CPU max MHz" || true
    for x in /sys/devices/system/clocksource/clocksource0/current_clocksource /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor /sys/devices/system/cpu/cpufreq/boost /sys/kernel/mm/transparent_hugepage/enabled /sys/kernel/mm/transparent_hugepage/defrag /proc/sys/kernel/numa_balancing; do echo "$x: $(cat $x 2>/dev/null || echo n/a)"; done
    echo "loadavg $(cat /proc/loadavg)"; echo "procs >5% cpu: $(ps -eo pcpu=,comm= | awk '$1 > 5' | tr "\n" ";")"
    echo "numa: ${NUMA_CMD:-none}"
    { numactl --hardware 2>/dev/null | grep -E "node 0 (size|free)"; } || true
  } > "$OUT/manifest_$1.txt"
}
busy_cpus() {  # CPUs busy on the whole node between two /proc/stat readings ($1, $2) over $3 seconds
  echo "$1 $2" | awk -v s="$3" -v hz="$(getconf CLK_TCK)" '{u = ($13 + $14 + $15 + $18 + $19 + $20) - ($2 + $3 + $4 + $7 + $8 + $9); printf "%.2f", u / (s * hz)}'
}
quiet_node() {  # wait up to QUIET_WAIT x 10 s for fewer than QUIET_MAX busy CPUs, else stop (exit 3)
  local i a b nb
  for i in $(seq 1 ${QUIET_WAIT:-60}); do
    a=$(head -1 /proc/stat); sleep 10; b=$(head -1 /proc/stat); nb=$(busy_cpus "$a" "$b" 10)
    echo "quiet check $i ($1): $nb CPUs busy over 10 s" | tee -a "$OUT/node_load.txt"
    awk -v b="$nb" -v m="$QUIET_MAX" 'BEGIN {exit !(b < m)}' && return 0
  done
  echo "node $(hostname) not quiet ($nb busy CPUs), stopping"; ps -eo pcpu=,user=,comm= --sort=-pcpu | head -8 >> "$OUT/node_load.txt"; manifest noisy; exit 3
}
run_logged() {  # [-q] LOG CMD...: output into LOG, exit code into LOG and exit_codes.txt, nonzero stops the job (untimed stages that everything depends on)
  local quiet=0 log rc=0; [ "$1" = -q ] && { quiet=1; shift; }; log=$1; shift
  if [ $quiet = 1 ]; then "$@" > "$log" 2>&1 || rc=$?; else "$@" 2>&1 | tee "$log" || rc=$?; fi
  echo "exit $rc" >> "$log"; echo "exit $rc $(date -Is) $log: $*" >> "$OUT/exit_codes.txt"
  [ $rc = 0 ] || { echo "FAILED (exit $rc): $*"; tail -5 "$log"; exit $rc; }
}
RC=0; WALL=0
run_soft() {  # LOG TIMEOUT_S CMD...: like run_logged but never stops the job; sets RC and WALL (seconds); TIMEOUT_S 0 = none
  local log=$1 to=$2; shift 2; local t0; t0=$(date +%s.%N); RC=0
  if [ "$to" = 0 ]; then "$@" > "$log" 2>&1 || RC=$?; else timeout -k 10 "$to" "$@" > "$log" 2>&1 || RC=$?; fi
  WALL=$(echo "$t0 $(date +%s.%N)" | awk '{printf "%.1f", $2 - $1}')
  echo "exit $RC" >> "$log"; echo "exit $RC $(date -Is) $log: $*" >> "$OUT/exit_codes.txt"
}

manifest start
if [ -n "${BINS:-}" ]; then BUILD=$BINS; else bash rskip/experiments/hrnn/build_cluster.sh $BUILD; fi   # once per job, on this node
for b in knn_build rknn_hnsw_sft_search hamg_build hamg_search; do [ -x "$BUILD/$b" ] || { echo "missing $BUILD/$b"; exit 2; }; done
DUMP=0  # exact precision needs --dump_results in both searchers (patched); rknn_hnsw_sft_search --help aborts (required options are checked before --help), so look into the binaries
grep -qa dump_results "$BUILD/rknn_hnsw_sft_search" && grep -qa dump_results "$BUILD/hamg_search" && DUMP=1
echo "DUMP=$DUMP (1: exact precision from result dumps)"; echo "DUMP=$DUMP" >> "$OUT/$JOB.env"
for f in $DIR/base.fbin $DIR/query_test.fbin; do [ -f "$f" ] || { echo "missing $f"; exit 2; }; done
for k in ${KS//,/ }; do [ -f "$DIR/rknn_gt_test_k$k.bin" ] || { echo "missing $DIR/rknn_gt_test_k$k.bin"; exit 2; }; done
md5sum "$DIR"/base.fbin "$DIR"/query_test.fbin $(for k in ${KS//,/ }; do echo "$DIR/rknn_gt_test_k$k.bin"; done) | tee "$OUT/inputs.md5"
read -r N D < <(od -An -tu4 -N8 "$DIR/base.fbin")
echo "n=$N d=$D"

# ---- untimed: subsets of the test half (first NQ queries; the truth file is sliced the same way)
declare -A NQA
for q in $NQ $NQ_HAMG; do
  [ -n "${NQA[$q]:-}" ] && continue
  for k in ${KS//,/ }; do NQA[$q]=$(python rankdomain/jobs/p22_subset.py $q "$DIR/query_test.fbin" "$DIR/rknn_gt_test_k$k.bin" "$OUT/sub/q_n$q.fbin" "$OUT/sub/gt_k${k}_n$q.bin"); done
  echo "subset: requested $q queries, written ${NQA[$q]}"
done
NQ_A=${NQA[$NQ]}; NQH_A=${NQA[$NQ_HAMG]}
echo "ds,method,file,bytes,n,d,bytes_per_pt,struct_bytes_per_pt,build_s,max_rss_kb,note" > "$OUT/index_bytes_$DS.csv"
index_row() {  # method file build.time note
  local b tf=$3 s="" r=""; b=$(stat -c %s "$2")   # build time/RSS: from this job's build, else the <index>.time that an earlier job left next to the cached index
  if [ -f "$tf" ]; then cp "$tf" "$2.time"; else tf=$2.time; fi
  [ -f "$tf" ] && { s=$(awk '/elapsed_s/ {print $2}' "$tf"); r=$(awk '/max_rss_kb/ {print $2}' "$tf"); }
  echo "$DS,$1,$2,$b,$N,$D,$(awk -v b=$b -v n=$N 'BEGIN {printf "%.1f", b / n}'),$(awk -v b=$b -v n=$N -v d=$D 'BEGIN {printf "%.1f", b / n - 4 * d}'),$s,$r,$4" >> "$OUT/index_bytes_$DS.csv"
}
echo "ds,method,k,cap_s,used_s,status,cells_done,cells_total,next_cell" > "$OUT/caps_$DS.csv"

# ---- HNSW-SFT / HNSW-RDT: build once (untimed), then the timed grids
hnsw_grid() {  # method k
  local m=$1 k=$2 cap=${CAP_S:-$((CAP_MIN * 60))} used=0 hit=0 done_n=0 next="" t ef rem load row
  local TS=(${T_GRID//,/ }) EFS=(${VEF//,/ }); local tot=$((${#TS[@]} * ${#EFS[@]}))
  local qs=$OUT/sub/q_n$NQ.fbin gs=$OUT/sub/gt_k${k}_n$NQ.bin csv=$OUT/${m}_$DS.csv
  local cmd=("$BUILD/rknn_hnsw_sft_search" --index_path "$KNN_IDX" --query "$qs" --gt "$gs" --method $m --k $k)
  echo "=== $m k=$k nq=$NQ_A cap ${cap}s"
  run_soft "$OUT/${m}_k${k}_warmup.log" $((cap + LOAD_ALLOW)) $NUMA_CMD env OMP_NUM_THREADS=1 "${cmd[@]}" --t ${TS[0]} --verify_ef ${EFS[0]}   # untimed warm-up: page cache, first-touch
  for t in "${TS[@]}"; do
    for ef in "${EFS[@]}"; do
      rem=$(awk -v c=$cap -v u=$used 'BEGIN {printf "%.1f", c - u}')
      if awk -v r=$rem 'BEGIN {exit !(r < 5)}'; then hit=1; next="t=$t,ef=$ef"; break 2; fi
      local log=$OUT/${m}_k${k}_t${t}_ef${ef}.log dump=() pf=
      [ $DUMP = 1 ] && { dump=(--dump_results "$OUT/res/${m}_k${k}_ef${ef}"); pf="$OUT/res/${m}_k${k}_ef${ef}_t$t.bin"; }
      run_soft "$log" $(awk -v r=$rem -v a=$LOAD_ALLOW 'BEGIN {print r + a}') $NUMA_CMD env OMP_NUM_THREADS=1 "${cmd[@]}" --t $t --verify_ef $ef "${dump[@]}"
      load=$(grep -o "Load index Done  ([0-9]*" "$log" | grep -o "[0-9]*$" || true); load=${load:-0}
      used=$(awk -v u=$used -v w=$WALL -v l=$load 'BEGIN {printf "%.1f", u + w - l / 1000}')
      row=(ds=$DS k=$k t=$t verify_ef=$ef cell_wall_s=$WALL exit=$RC)
      if [ $RC = 124 ] || [ $RC = 137 ]; then python rankdomain/jobs/p22_cell.py $m "$log" "$csv" "$gs" $NQ_A capped "${row[@]}" > /dev/null; hit=1; next="t=$t,ef=$ef (killed)"; break 2
      elif [ $RC != 0 ]; then python rankdomain/jobs/p22_cell.py $m "$log" "$csv" "$gs" $NQ_A failed "${row[@]}" > /dev/null; FAIL=1; echo "FAILED $m k=$k t=$t ef=$ef (exit $RC)"; tail -3 "$log"
      else python rankdomain/jobs/p22_cell.py $m "$log" "$csv" "$gs" $NQ_A ok "${row[@]}" ${pf:+--dump "$pf"}; done_n=$((done_n + 1)); fi
    done
  done
  echo "$DS,$m,$k,$cap,$used,$([ $hit = 1 ] && echo cap_hit || echo complete),$done_n,$tot,$next" >> "$OUT/caps_$DS.csv"
}
if has sft || has rdt; then
  [ -f "$KNN_IDX" ] || run_logged -q "$OUT/build_knn.log" python rskip/experiments/hrnn/rss_time.py "$OUT/build_knn.time" "$BUILD/knn_build" --base "$DIR/base.fbin" --index_path "$KNN_IDX" --M $KNN_M --ef_construction $KNN_EFC --num_threads $THREADS
  index_row hnsw "$KNN_IDX" "$OUT/build_knn.time" "M=$KNN_M efC=$KNN_EFC (SFT and RDT)"
  pick_numa "$(stat -c %s "$KNN_IDX")"; manifest hnsw_time; quiet_node hnsw
  for m in sft rdt; do
    has $m || continue
    for k in ${KS//,/ }; do
      a=$(head -1 /proc/stat); t0=$(date +%s.%N); hnsw_grid $m $k; b=$(head -1 /proc/stat); t1=$(date +%s.%N)
      echo "$m k=$k busy $(busy_cpus "$a" "$b" "$(echo "$t0 $t1" | awk '{print $2 - $1}')") CPUs over $(echo "$t0 $t1" | awk '{printf "%.1f", $2 - $1}') s" >> "$OUT/node_load.txt"
    done
  done
fi

# ---- HAMG: build (untimed, 4 h cap), then one process per k over all r
hamg_grid() {  # k
  local k=$1 cap=${CAP_S:-$((CAP_MIN * 60))} RS=(${R_GRID//,/ }) i n_done dump=() pf log=$OUT/hamg_k$1.log csv=$OUT/hamg_$DS.csv
  local qs=$OUT/sub/q_n$NQ_HAMG.fbin gs=$OUT/sub/gt_k${k}_n$NQ_HAMG.bin
  local rl="${RS[0]},$R_GRID"   # first r twice: block 0 = warm-up (one-off model preparation, cold caches)
  [ $DUMP = 1 ] && dump=(--dump_results "$OUT/res/hamg_k$k")
  echo "=== hamg k=$k nq=$NQH_A cap ${cap}s r=$rl"
  run_soft "$log" $((cap + LOAD_ALLOW_HAMG)) $NUMA_CMD env OMP_NUM_THREADS=1 "$BUILD/hamg_search" --index_path "$HAMG_IDX" --query "$qs" --gt "$gs" --k $k --r "$rl" --ef_search $HAMG_EF "${dump[@]}"
  n_done=$(grep -c "      Done (" "$log" || true)
  for ((i = 0; i <= ${#RS[@]}; i++)); do
    r=${RS[$((i > 0 ? i - 1 : 0))]}; pf=; [ $DUMP = 1 ] && pf="$OUT/res/hamg_k${k}_r$i.bin"
    row=(ds=$DS k=$k r=$r cell_wall_s=$WALL exit=$RC)
    if [ $i -lt $n_done ]; then python rankdomain/jobs/p22_cell.py hamg "$log" "$csv" "$gs" $NQH_A $([ $i = 0 ] && echo warmup || echo ok) "${row[@]}" --block $i ${pf:+--dump "$pf"}
    elif [ $RC = 124 ] || [ $RC = 137 ]; then python rankdomain/jobs/p22_cell.py hamg "$log" "$csv" "$gs" $NQH_A capped "${row[@]}" > /dev/null
    else python rankdomain/jobs/p22_cell.py hamg "$log" "$csv" "$gs" $NQH_A failed "${row[@]}" > /dev/null; FAIL=1; fi
  done
  local st=complete; { [ $RC = 124 ] || [ $RC = 137 ]; } && st=cap_hit; [ $RC != 0 ] && [ $st = complete ] && { st=failed; tail -3 "$log"; }
  echo "$DS,hamg,$k,$cap,$WALL,$st,$((n_done > 0 ? n_done - 1 : 0)),${#RS[@]}," >> "$OUT/caps_$DS.csv"
}
if has hamg; then
  if [ ! -f "$HAMG_IDX" ]; then
    run_soft "$OUT/build_hamg.log" 0 python rskip/experiments/hrnn/rss_time.py "$OUT/build_hamg.time" timeout -k 60 $((HAMG_BUILD_CAP_H * 3600)) "$BUILD/hamg_build" --base "$DIR/base.fbin" \
      --index_path "$HAMG_IDX" --M $HAMG_M --M0 $HAMG_M0 --C $HAMG_C --dm $HAMG_DM --ef_construction $HAMG_EFC --num_threads $THREADS
    if [ $RC != 0 ]; then
      rm -f "$HAMG_IDX"
      if [ $RC = 124 ] || [ $RC = 137 ]; then echo "HAMG build hit the ${HAMG_BUILD_CAP_H} h cap; HAMG skipped"; echo "$DS,hamg,build,$((HAMG_BUILD_CAP_H * 3600)),$WALL,cap_hit,0,0," >> "$OUT/caps_$DS.csv"
      else FAIL=1; echo "HAMG build FAILED (exit $RC)"; tail -5 "$OUT/build_hamg.log"; fi
    fi
  fi
  if [ -f "$HAMG_IDX" ]; then
    index_row hamg "$HAMG_IDX" "$OUT/build_hamg.time" "M=$HAMG_M M0=$HAMG_M0 C=$HAMG_C dm=$HAMG_DM efC=$HAMG_EFC $(grep -o 'avg_degree=[0-9.]*' "$OUT/build_hamg.log" 2>/dev/null | head -1) (file is mostly unused capacity)"
    pick_numa "$(stat -c %s "$HAMG_IDX")"; manifest hamg_time; quiet_node hamg
    for k in ${KS//,/ }; do
      a=$(head -1 /proc/stat); t0=$(date +%s.%N); hamg_grid $k; b=$(head -1 /proc/stat); t1=$(date +%s.%N)
      echo "hamg k=$k busy $(busy_cpus "$a" "$b" "$(echo "$t0 $t1" | awk '{print $2 - $1}')") CPUs over $(echo "$t0 $t1" | awk '{printf "%.1f", $2 - $1}') s" >> "$OUT/node_load.txt"
    done
  fi
fi
[ "${KEEP_HAMG:-1}" = 0 ] && rm -f "$HAMG_IDX"   # KEEP_HAMG=0: delete the 32 GB HAMG file at the end (it is cached in data/hrnn/<ds> otherwise)
manifest end
echo "== caps"; cat "$OUT/caps_$DS.csv"; echo "== index bytes"; cat "$OUT/index_bytes_$DS.csv"
[ $FAIL = 0 ] && echo "job done" || { echo "job done with failures (see exit_codes.txt, status=failed rows)"; exit 1; }
