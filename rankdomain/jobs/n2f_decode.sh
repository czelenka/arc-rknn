#!/usr/bin/env bash
# Fast-tail re-time: the compact tier with `arc_search --fast_tail 1` (ft) next to the original
# decode (code) and HRNN's reference cells, one set per job, one node, as rankdomain/jobs/n2c_decode.sh but one process and one output per
# (arm, cell). Cells: rankdomain/jobs/n2f_cells.py -> rankdomain/jobs/n2f/<set>/{job.env, <group>/{group.env, arc_sel.txt, hrnn_cells_K<K>.txt}}.
# A group is one code / cache: s1 (k <= 256, c2m48, the s1 graph), k500 (c2m48k500, KTAB 512, the p4m2 graph) or k65 (MODE=count: the job
# counts every cell of the s1 grid at k = 65 on the tuning half, selects the cells with the fewest distance computations that reach each target
# (SELECT 3 per family and target) and times them on the test half).
#   rc run cluster --name n2f_<set> --time <limit> --cpus 32 --mem <MB> \
#     --env OMP_NUM_THREADS=32 -- 'bash rankdomain/jobs/n2f_decode.sh <set>'
#   set (estimate of the timed part, n2f_cells.py): gist 06:00:00 160000 (3.6 h); msong 03:00:00 160000 (1.4 h); dbpedia 04:00:00 200000 (2.0 h);
#   msmarco 02:30:00 160000 (1.1 h); sift10m 03:30:00 400000 (1.6 h); sift 02:00:00 120000 (0.9 h); t2i 01:00:00 120000 (0.3 h).
#   msong / msmarco need data/hrnn/<ds>/rknn_gt_{tune,test}_k65.bin (n2f_cells.py truth65, on a GPU).
# Graph caches: the shared data/cache/arcidx_*.idx is only read: every arc call works on a job-local copy, and the job stops
# (exit 4) if a call did not log "graph loaded from <copy>" (the cache key differed and the graph was rebuilt). Missing cache, truth or index: exit 2.
# Per-cell outputs: $OUT/<group>/cells/{hrnn_K<K>_k<k>_ef.._th.._m..,arc_<variant>_k<k>_<cfg>_g<g>}.{csv|json,...,log,done}; a cell whose .done exists
# is skipped, so a resubmission continues: same command with --env N2F_OUT=<out dir of the first run> (and a new --name); FORCE=1 redoes every cell.
# HRNN per cell: hrnn_search on a cells file of the cell twice (warm-up, cell) with --passes PASSES, numactl CPU 0 / memory node 0; arc per cell:
# ROUNDS rounds on CPU 0 (memory node 0), then the counting pass (1 thread); variants interleaved per cell (code then ft).
# At the end: rankdomain/jobs/n2f_cells.py merge -> $OUT/<group>/ in the n2c_decode.sh layout (arc_cpp_<short>_arc_kref100_dec_<variant>.json + _pq.bin,
# _pqc.bin, _cells.csv; hrnn_time_K<K>.csv + _cells.csv, _pqc.bin, _warmup.txt; node.txt, manifest_*.txt, node_load.txt, exit_codes.txt of the run),
# check_timing.py on it (check.txt; the T-tests that need counting csv or a sentinel do not apply), k65_<variant>.md for a count group.
# Smoke / local: DIR, CACHED (cache dir), BUILD, N2F_CELLS (cells dir), THREADS, QUIET_WAIT / QUIET_MAX, NUMA=0.
set -euo pipefail
export PYTHONUNBUFFERED=1
SET=${1:?usage: n2f_decode.sh <set>}; CF=${N2F_CELLS:-rankdomain/jobs/n2f/$SET}
readenv() { local k v; while IFS='=' read -r k v; do [ -n "$k" ] || continue; [ -n "${!k+x}" ] || export "$k=$v"; done < <(tr -d '\r' < "$1"); }   # environment wins
readenv "$CF/job.env"
SHORT=${DS%%-*}; DIR=${DIR:-data/hrnn/$DS}; CACHED=${CACHED:-data/cache}
OUT=${N2F_OUT:-${RC_RUN_DIR:-rankdomain}/out}; RUN=${RC_RUN_DIR:-/tmp/n2f_$$}; JT=${SLURM_JOB_ID:-local$$}; RD=$OUT/run_$JT; mkdir -p "$RD"
BUILD=${BUILD:-data/hrnn/build-n2f-${SLURM_JOB_ID:-local}}; THREADS=${THREADS:-${SLURM_CPUS_PER_TASK:-32}}; FORCE=${FORCE:-0}
TARGETS=${TARGETS:-0.9,0.95,0.98,0.99,0.995}; ROUNDS=${ROUNDS:-3}; PASSES=${PASSES:-3}; SELECT=${SELECT:-3}
KREF=100; W=${W:-64}; KPD=${KPD:-100}; M=16; EFC=200; FMT=P1; KH=${KH:-64}; name=arc_kref${KREF}_dec
SLE=8,12,16,24; SLL=2,3,5; PATIENCE=0,4,8,16,32,64,96,128,192,256,384; CONT=${CONT:-D,kk}   # s1 grid (same_node_job.sh defaults, s1 / p21 env); CONT may add pl (rankdomain/jobs/w18t_cells.py)
if [ "${NUMA:-1}" != 0 ] && command -v numactl >/dev/null; then
  NUMA_HRNN="numactl --physcpubind=0 --membind=0"; NUMA_ARC="numactl --membind=0"; PIN=0
else
  NUMA_HRNN=""; NUMA_ARC=""; PIN=-1
fi
{ echo "# n2f $(date -Is) $SET $DS on $(hostname)"; for v in SET DS SETGROUPS ARCIN_FROM DIR CACHED OUT RUN N2F_OUT FORCE TARGETS ROUNDS PASSES SELECT KREF W KPD KH CONT THREADS NUMA RC_RUN_DIR RC_REV_DIR SLURM_JOB_ID; do echo "$v=${!v:-}"; done; } > "$RD/n2f.env"
lscpu | grep "Model name" > "$RD/node.txt" || true; hostname >> "$RD/node.txt"
manifest() {  # as same_node_job.sh (read by check_timing.py)
  { echo "stage $1 $(date -Is)"; echo "rev $(basename "${RC_REV_DIR:-?}") host $(hostname) job ${SLURM_JOB_ID:-} cpus ${SLURM_CPUS_PER_TASK:-}"
    lscpu | grep -E "Model name|^CPU\(s\)|NUMA node\(s\)|CPU max MHz" || true
    for x in /sys/devices/system/clocksource/clocksource0/current_clocksource /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor /sys/devices/system/cpu/cpufreq/boost /sys/kernel/mm/transparent_hugepage/enabled /sys/kernel/mm/transparent_hugepage/defrag /proc/sys/kernel/numa_balancing; do echo "$x: $(cat $x 2>/dev/null || echo n/a)"; done
    echo "loadavg $(cat /proc/loadavg)"; echo "procs >5% cpu: $(ps -eo pcpu=,comm= | awk '$1 > 5' | tr "\n" ";")"
    echo "numa_hrnn: ${NUMA_HRNN:-none} -> $( [ -n "${NUMA_HRNN:-}" ] && $NUMA_HRNN numactl --show | tr "\n" ";")"
    echo "numa_arc: ${NUMA_ARC:-none} -> $( [ -n "${NUMA_ARC:-}" ] && $NUMA_ARC numactl --show | tr "\n" ";")"
    { numactl --hardware 2>/dev/null | grep -E "node 0 (size|free)"; } || true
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
loaded() { grep -q "graph loaded from $2" "$1" || { echo "$1: graph cache $2 not loaded (rebuilt?), stopping"; exit 4; }; }
group() {  # $1 = group: G_* from its group.env, GD, CACHE (shared), LC (job-local copy), ARCIN, VARIANT
  local k v; for v in MODE KS CODE_NAME KTAB VARIANTS HRNN_SERVE SRC; do unset "G_$v"; done
  while IFS='=' read -r k v; do [ -n "$k" ] && declare -g "G_$k=$v"; done < <(tr -d '\r' < "$CF/$1/group.env")
  GD=$OUT/$1; ARCIN=$RUN/arcin_$1; LC=$RUN/arcidx_$1.idx; VARIANT=${G_CODE_NAME}_${FMT}_KH${KH}_drop
  CACHE=$CACHED/arcidx_${SHORT}_${name}_M${M}_efC${EFC}_${VARIANT}.idx
}
cfgs() { local E L P ord o=; for E in ${SLE//,/ }; do for L in ${SLL//,/ }; do for P in ${PATIENCE//,/ }; do for ord in ${CONT//,/ }; do
  [ $P = 0 ] && [ $ord != ${CONT%%,*} ] && continue; o="$o,${KPD}e${E}l${L}o${W}p$P$([ $ord != D ] && echo $ord)"; done; done; done; done; echo "${o#,}"; }   # same_node_job.sh cfgs
slcfg_of() { awk '{split($2, a, ":"); c = a[length(a) - 1]; sub(/^sl_k/, "", c); print c}' "$1" | sort -u \
  | sed -E 's/^([0-9]+)_e([0-9]+)_l([0-9]+)(_o([0-9]+)p([0-9]+)(D|kk|pl))?$/\1e\2l\3o\5p\6\7/; s/op$//; s/D$//' | paste -sd, -; }   # n2c_decode.sh
QC=$DIR/query_tune.fbin; GC="$DIR/rknn_gt_tune_k{k}.bin"; QT=$DIR/query_test.fbin; GT="$DIR/rknn_gt_test_k{k}.bin"
PDCD=$RUN/pdc; mkdir -p "$PDCD"; PF=$CACHED/rd_${SHORT}_pdc${KPD}_W$W
[ -f $PF.off ] || { echo "missing $PF.off"; exit 2; }; ln -sf "$(readlink -f $PF.off)" "$PDCD/pdc$KPD.off"; ln -sf "$(readlink -f $PF.i32)" "$PDCD/pdc$KPD.i32"
manifest start
[ -x $BUILD/arc_search ] || bash rskip/experiments/hrnn/build_cluster.sh $BUILD
md5sum "$DIR"/base.fbin $QT $PF.off $PF.i32 > "$RD/inputs.md5"

# ---- untimed, per group: export, cache check and job-local copy, cells (count group: counting on the tuning half), load check
for g in ${SETGROUPS//,/ }; do
  group $g; mkdir -p "$GD/cells"; { tr -d '\r' < "$CF/$g/group.env"; echo "SHORT=$SHORT"; } > "$GD/group.env"
  for k in ${G_KS//,/ }; do for f in "$DIR/rknn_gt_test_k$k.bin" $([ "$G_MODE" = count ] && echo "$DIR/rknn_gt_tune_k$k.bin $QC"); do
    [ -f "$f" ] || { echo "missing $f (k = 65 truth: rskip/.venv python -I rankdomain/jobs/n2f_cells.py truth65 <set>, then ship)"; exit 2; }; md5sum "$f" >> "$RD/inputs.md5"; done; done
  if [ -n "${ARCIN_FROM:-}" ]; then   # pre-built export (SIFT-10M, as same_node_job.sh)
    run_logged "$RD/arc_export_$g.log" python rankdomain/big_prep.py arcincheck "$ARCIN_FROM" "$G_CODE_NAME" "${VARIANT#${G_CODE_NAME}_}" $KREF "$G_KS"
    mkdir -p $ARCIN; for f in "$ARCIN_FROM"/*; do ln -sf "$(readlink -f "$f")" $ARCIN/; done
  else
    run_logged "$RD/arc_export_$g.log" env KREF=$KREF DEC=$G_CODE_NAME ${G_KTAB:+KTAB=$G_KTAB} python rankdomain/arc_export.py $SHORT $G_KS $ARCIN --fmt $FMT --kh $KH --kref $KREF --drop
  fi
  md5sum $ARCIN/* >> "$RD/inputs.md5"
  [ -f $CACHE ] || { echo "missing index cache $CACHE (the source job's graph)"; exit 2; }
  { md5sum $CACHE.sum; ls -la --time-style=full-iso $CACHE; } >> "$RD/inputs.md5"
  cp $CACHE $LC; cp $CACHE.sum $LC.sum   # job-local copy: no call can write the shared cache
  for f in "$CF/$g"/hrnn_cells_K*.txt; do [ -f "$f" ] && tr -d '\r' < "$f" > "$GD/$(basename "$f")"; done
  BF=(--base $DIR/base.fbin --extra $ARCIN/extra_$name.bin --name $name --threads $THREADS --tmp $RUN --index_cache $LC --filters $G_CODE_NAME
      --col "$ARCIN/col_k{k}.bin" --code $ARCIN/code --M $M --efC $EFC --fixed 0 --targets $TARGETS --pdc "$PDCD/pdc{kpd}" --slkpd $KPD --slp $W --slkey 2)
  if [ "$G_MODE" = count ]; then
    run_logged "$GD/arc_build.log" ./$BUILD/arc_search "${BF[@]}" --slcfg "$(cfgs)" --query $QC --gt "$GC" --ks $G_KS --build_only 1 --out "$GD/arc_build.json"; loaded "$GD/arc_build.log" $LC
    cj=$GD/arc_count_${SHORT}_$name
    if [ "$FORCE" = 1 ] || [ ! -f $cj.done ]; then
      run_logged $cj.log ./$BUILD/arc_search "${BF[@]}" --slcfg "$(cfgs)" --query $QC --gt "$GC" --ks $G_KS --count_only 1 --count_threads $THREADS --select $SELECT --out $cj.json
      loaded $cj.log $LC; echo "host=$(hostname) job=$JT date=$(date -Is)" > $cj.done
    fi
    tr -d '\r' < ${cj}_sel.txt > "$GD/arc_sel.txt"
  else
    tr -d '\r' < "$CF/$g/arc_sel.txt" > "$GD/arc_sel.txt"
  fi
  slcfg_of "$GD/arc_sel.txt" > "$GD/slcfg.txt"; echo "group $g: $(wc -l < "$GD/arc_sel.txt") arc cells, slcfg $(cat "$GD/slcfg.txt")"
  run_logged "$GD/arc_load.log" ./$BUILD/arc_search "${BF[@]}" --slcfg "$(cat "$GD/slcfg.txt")" --query $QT --gt "$GT" --ks $G_KS --build_only 1 --out "$GD/arc_load.json"
  loaded "$GD/arc_load.log" $LC
done

# ---- timed: quiet node, HRNN cells, then arc cells (code / ft interleaved per cell)
quiet_node
manifest hrnn_time
for g in ${SETGROUPS//,/ }; do
  group $g
  for cf in "$GD"/hrnn_cells_K*.txt; do
    [ -f "$cf" ] || continue; K=$(basename $cf .txt); K=${K#hrnn_cells_K}; idx=$([ $K = 500 ] && echo hrnn.idx || echo hrnn_K$K.idx)
    serve=; { [ "$G_HRNN_SERVE" = 2 ] || [ $K -lt 500 ]; } && serve="--max_k_serve $K"
    [ -f "$DIR/$idx" ] || { echo "missing $DIR/$idx"; exit 2; }
    while read -r k ef th m; do
      st=$GD/cells/hrnn_K${K}_k${k}_ef${ef}_th${th}_m$m
      [ "$FORCE" != 1 ] && [ -f $st.done ] && { echo "skip $(basename $st) (done)"; continue; }
      rm -f $st.done $st.csv; printf "%s %s %s %s\n%s %s %s %s\n" $k $ef $th $m $k $ef $th $m > $st.cells   # warm-up line + cell
      a=$(head -1 /proc/stat); t0=$(date +%s.%N)
      run_logged $st.log env OMP_NUM_THREADS=1 python rskip/experiments/hrnn/rss_time.py $st.time $NUMA_HRNN ./$BUILD/hrnn_search --index_path "$DIR/$idx" \
        --query $QT --gt "$GT" --cells $st.cells --passes $PASSES $serve --out_csv $st.csv --pq $st
      b=$(head -1 /proc/stat); t1=$(date +%s.%N)
      echo "hrnn $(basename $st) busy $(busy_cpus "$a" "$b" "$(echo "$t0 $t1" | awk '{print $2 - $1}')") CPUs over $(echo "$t0 $t1" | awk '{printf "%.1f", $2 - $1}') s" >> "$RD/node_load.txt"
      echo "host=$(hostname) job=$JT date=$(date -Is)" > $st.done
    done < "$cf"
  done
done
manifest arc_time
for g in ${SETGROUPS//,/ }; do
  group $g
  BF=(--base $DIR/base.fbin --extra $ARCIN/extra_$name.bin --name $name --threads $THREADS --tmp $RUN --index_cache $LC --filters $G_CODE_NAME
      --col "$ARCIN/col_k{k}.bin" --code $ARCIN/code --M $M --efC $EFC --fixed 0 --targets $TARGETS --pdc "$PDCD/pdc{kpd}" --slkpd $KPD --slp $W --slkey 2 --slcfg "$(cat "$GD/slcfg.txt")")
  while read -r k key gg; do
    tag=k${k}_$(echo "$key" | cut -d: -f3- | tr ':' '-')_g$gg
    for v in ${G_VARIANTS//,/ }; do
      case $v in code) X=(--fast_tail 0);; ft) X=(--fast_tail 1);; *) echo "variant $v"; exit 2;; esac
      st=$GD/cells/arc_${v}_$tag
      [ "$FORCE" != 1 ] && [ -f $st.done ] && { echo "skip $(basename $st) (done)"; continue; }
      rm -f $st.done; echo "$k $key $gg" > $st.sel
      a=$(head -1 /proc/stat); t0=$(date +%s.%N)
      run_logged $st.log $NUMA_ARC ./$BUILD/arc_search --pin $PIN "${BF[@]}" "${X[@]}" --cells_from $st.sel --query $QT --gt "$GT" --ks $k \
        --rounds $ROUNDS --selfcheck 0 --count_threads 1 --out $st.json
      b=$(head -1 /proc/stat); t1=$(date +%s.%N)
      loaded $st.log $LC
      echo "arc $(basename $st) busy $(busy_cpus "$a" "$b" "$(echo "$t0 $t1" | awk '{print $2 - $1}')") CPUs over $(echo "$t0 $t1" | awk '{printf "%.1f", $2 - $1}') s" >> "$RD/node_load.txt"
      echo "host=$(hostname) job=$JT date=$(date -Is)" > $st.done
    done
  done < "$GD/arc_sel.txt"
done
manifest end
rc=0
for g in ${SETGROUPS//,/ }; do
  group $g
  python rankdomain/jobs/n2f_cells.py merge "$GD" "$RD" || rc=1
  [ "$G_MODE" = count ] && for v in ${G_VARIANTS//,/ }; do python rankdomain/jobs/n2f_cells.py k65 "$GD" $v > /dev/null || rc=1; done
  python rankdomain/check_timing.py "$GD" > "$GD/check.txt" 2>&1 || true
  rm -f $LC $LC.sum
done
echo "job done (merge rc $rc)"; exit $rc
