#!/usr/bin/env bash
# Deletion runs, step 2 on one timing node (step 1: rankdomain/jobs/del_prep.sh). On the pattern
# of rankdomain/jobs/ins_cluster.sh. Per split (uni, clu) of one set, start state = the full index with the code to k = 500:
#   arc_delete   on CPU 0 / memory node 0, one thread: every point of B deleted one by one (self-query at depth 384, rank buffers, mark,
#                re-encode of rows beyond the slack), the compaction, the export of the index in arc_search's inputs
#                (rskip/third_party/hrnn/src/arc_delete.cpp --export). The graph of the full set is built before, untimed, on all threads.
#   hrnn_delete  time reference: HRNN's published deleteBatch (upstream c2dd108; only in the overlay rskip/third_party/hrnn_upstream, built here
#                as rankdomain/jobs/m1_upstream.sh builds it, plus the driver src/hrnn_delete.cpp) on the HRNN index of the full set at K = 500
#                ($DIR/hrnn.idx, full layout; K = 500 gives its rows the same slack of 244 entries at k = 256), k = 256, same labels in the
#                same order: one call with all of B, 10 calls of 1000 labels, 5 calls of one label (one thread, CPU 0), and one call with all of
#                B on all threads. What is compared: the arc deletes online, one point at a time, and refills (buffer, re-encode); deleteBatch
#                is an offline batch (no query during the call), does no distance computation and no refill, and is rejected in HRNN's compact
#                serving layout, in which every HRNN number of the paper at K < 500 was timed. Its cost is per call (every kNN row is filtered,
#                the reverse lists are rebuilt), so the time per deleted point depends on the batch size; all three are reported.
# Then the query time of two indexes per split, cells timed as rankdomain/jobs/n2f_decode.sh (one process per cell, ROUNDS rounds, counting pass):
#   rebuild_<split>  an index built fresh on the 90 % (del_prep.sh: rows renumbered, fresh c2m48 code, exact lists; graph built here, untimed)
#   del_<split>      the index after the deletions and the compaction (arc_search --graph_from; the deleted points stay as routing nodes with
#                    radius ~ 0; truth = the truth of the 90 % with the ids of the full set)
# Cells: both groups are counted on the tuning half over the s1 grid and select SELECT cells per family and target; the union of the two
# selections is timed in both groups on the test half, interleaved per k. Layout per group as n2f_decode.sh, merged by n2f_cells.py merge.
# HRNN_QUERY=1 (default): HRNN's K = 500 index before and after deleteBatch (full layout, overlay build) on the s1 K = 500 cells, one
# process per index, test half; after the deletion against the truth of the 90 %. Informational (no rebuild of HRNN on the 90 % here).
# Readout: rankdomain/del_readout.py <out dir>.
#   rc run cluster --name del_<set> --time 12:00:00 --cpus 32 --mem 160000 --env OMP_NUM_THREADS=32 \
#     -- 'bash rankdomain/jobs/del_cluster.sh <set>'                                                (set: sift | gist)
# Follow-up without deletions (exports of an earlier run): -- 'XRUN=<RC_RUN_DIR of del_<set>> bash rankdomain/jobs/del_cluster.sh <set>'
# LOWK=1 (k below 8): the stored first radii r_1..r_7 (rankdomain/lowk.py, 14 B per point) through the
#   experiment. arc_delete --lowk $DD/lowk.bin (the removed rank is found below 8 as well, the shift crosses the boundary, re-encodes and the
#   compaction rewrite the seven values; its export holds lowk_c2m48.bin); the rebuild groups read $DD/rb_<split>/lowk_c2m48.bin; every
#   arc_search call of both groups gets --lowk, and k = 1, 2, 4 are counted and timed next to 10, 50, 100, 256 (truth of the 90 % at
#   k = 1, 2, 4 in rb_<split>/ and gt_<split>/). The files come from `python rankdomain/del_export.py lowk --split=<split>` (GPU for the
#   truth; for a start state that exists) or from del_prep.sh with LOWK=1. HRNN's deletions and queries are run as without LOWK, at the
#   k of KS without 1, 2, 4. Results at k >= 8 are those of the run without LOWK up to timing (the served radii at k >= 8 are identical).
#     -- 'LOWK=1 bash rankdomain/jobs/del_cluster.sh sift'      (name del_lowk_<set>, --time 12:00:00 --cpus 32 --mem 160000)
set -euo pipefail
export PYTHONUNBUFFERED=1
SET=${1:?usage: del_cluster.sh sift|gist}
case $SET in sift) DS=sift-128-euclidean;; gist) DS=gist-960-euclidean;; *) echo "set $SET"; exit 2;; esac
SHORT=${DS%%-*}; DIR=data/hrnn/$DS; CACHED=data/cache; DD=$CACHED/del/$SET; CF=rankdomain/jobs/n2f/$SET/s1
OUT=${DEL_OUT:-${RC_RUN_DIR:-rankdomain}/out}; RUN=${RC_RUN_DIR:-/tmp/del_$$}; JT=${SLURM_JOB_ID:-local$$}; RD=$OUT/run_$JT; mkdir -p "$RD" "$OUT/del" "$RUN"
BUILD=${BUILD:-data/hrnn/build-del-${SLURM_JOB_ID:-local}}; BU=${BUILD_U:-data/hrnn/build-delu-${SLURM_JOB_ID:-local}}; SRCB=$RUN/hrnn_u_src
THREADS=${THREADS:-${SLURM_CPUS_PER_TASK:-32}}; SPLITS=${SPLITS:-uni clu}
TARGETS=${TARGETS:-0.9,0.95,0.98,0.99,0.995}; ROUNDS=${ROUNDS:-3}; SELECT=${SELECT:-3}; KS=${KS:-10,50,100,256}; PASSES=${PASSES:-3}
KREF=100; W=64; KPD=100; M=16; EFC=200; name=arc_kref${KREF}_dec
KQ=${KQ:-384}; SQE=${SQE:-256}; SQPAT=${SQPAT:-64}; BUF=${BUF:-rank}; EFRE=${EFRE:-1000}   # arc_delete: self-query depth and effort, buffer form, re-encode beam
HIDX=${HRNN_IDX:-$DIR/hrnn.idx}; HK=${HRNN_K:-256}; HRNN_QUERY=${HRNN_QUERY:-1}
LOWK=${LOWK:-0}; KHI=$KS; [ $LOWK = 1 ] && KS=1,2,4,$KS   # KHI: the k of HRNN's part; 1, 2, 4 served from the stored radii
SLE=${SLE:-8,12,16,24}; SLL=${SLL:-2,3,5}; PATIENCE=${PATIENCE:-0,4,8,16,32,64,96,128,192,256,384}; CONT=${CONT:-D,kk}   # s1 grid (n2f_decode.sh); smaller for a local dry run
if command -v numactl >/dev/null; then NUMA1="numactl --physcpubind=0 --membind=0"; NUMA_ARC="numactl --membind=0"; PIN=0; else NUMA1=""; NUMA_ARC=""; PIN=-1; fi
{ echo "# del $(date -Is) $SET $DS on $(hostname)"; for v in SET DS DIR DD OUT RUN SPLITS ROUNDS THREADS KQ SQE SQPAT BUF EFRE HIDX HK LOWK KS TARGETS SELECT RC_RUN_DIR RC_REV_DIR SLURM_JOB_ID; do echo "$v=${!v:-}"; done; } > "$RD/del.env"
lscpu | grep "Model name" > "$RD/node.txt" || true; hostname >> "$RD/node.txt"
manifest() {  # as n2f_decode.sh
  { echo "stage $1 $(date -Is)"; echo "rev $(basename "${RC_REV_DIR:-?}") host $(hostname) job ${SLURM_JOB_ID:-} cpus ${SLURM_CPUS_PER_TASK:-}"
    lscpu | grep -E "Model name|^CPU\(s\)|NUMA node\(s\)|CPU max MHz" || true
    for x in /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor /sys/devices/system/cpu/cpufreq/boost /sys/kernel/mm/transparent_hugepage/enabled /proc/sys/kernel/numa_balancing; do echo "$x: $(cat $x 2>/dev/null || echo n/a)"; done
    echo "loadavg $(cat /proc/loadavg)"; echo "procs >5% cpu: $(ps -eo pcpu=,comm= | awk '$1 > 5' | tr "\n" ";")"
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
  echo "node $(hostname) not quiet ($nb busy CPUs), stopping"; manifest noisy; exit 3
}
run_logged() {
  local log rc=0; log=$1; shift
  "$@" < /dev/null > "$log" 2>&1 || rc=$?
  echo "exit $rc" >> "$log"; echo "exit $rc $(date -Is) $log: $*" >> "$RD/exit_codes.txt"
  [ $rc = 0 ] || { echo "FAILED (exit $rc): $*"; tail -5 "$log"; exit $rc; }
}
timed() { local tag=$1 a b t0 t1; shift; a=$(head -1 /proc/stat); t0=$(date +%s.%N); run_logged "$@"; b=$(head -1 /proc/stat); t1=$(date +%s.%N)
  echo "$tag busy $(busy_cpus "$a" "$b" "$(echo "$t0 $t1" | awk '{print $2 - $1}')") CPUs over $(echo "$t0 $t1" | awk '{printf "%.1f", $2 - $1}') s" >> "$RD/node_load.txt"; }
loaded() { grep -q "graph loaded from $2" "$1" || { echo "$1: graph cache $2 not loaded, stopping"; exit 4; }; }
cfgs() { local E L P ord o=; for E in ${SLE//,/ }; do for L in ${SLL//,/ }; do for P in ${PATIENCE//,/ }; do for ord in ${CONT//,/ }; do
  [ $P = 0 ] && [ $ord != ${CONT%%,*} ] && continue; o="$o,${KPD}e${E}l${L}o${W}p$P$([ $ord = kk ] && echo kk)"; done; done; done; done; echo "${o#,}"; }
slcfg_of() { awk '{split($2, a, ":"); c = a[length(a) - 1]; sub(/^sl_k/, "", c); print c}' "$1" | sort -u \
  | sed -E 's/^([0-9]+)_e([0-9]+)_l([0-9]+)(_o([0-9]+)p([0-9]+)(D|kk))?$/\1e\2l\3o\5p\6\7/; s/op$//; s/D$//' | paste -sd, -; }
fmt_of() { tr -d '\r' < "$1" | awk '$1 == "format" {print $2}'; }
QC=$DIR/query_tune.fbin; QT=$DIR/query_test.fbin; PDCF=$CACHED/rd_${SHORT}_pdc${KPD}_W$W
gtp() { local sp=${1#*_}; case $1 in rebuild_*) echo "$DD/rb_$sp/rknn_gt_$2_k{k}.bin";; del_*) echo "$DD/gt_$sp/rknn_gt_$2_k{k}.bin";; esac; }   # truth of group $1, half $2
bf() {  # arc_search arguments of group $1; LOWK=1: the group's stored first radii
  local sp=${1#*_} lk=
  case $1 in rebuild_*) [ $LOWK = 0 ] || lk=" --lowk $DD/rb_$sp/lowk_c2m48.bin"
      echo "--base $DD/rb_$sp/base.fbin --extra $DD/rb_$sp/extra.bin --index_cache $RUN/arcidx_$1.idx --code $DD/rb_$sp/code --pdc $DD/rb_$sp/pdc{kpd}$lk";;
    del_*) [ $LOWK = 0 ] || lk=" --lowk $RUN/x_$sp/lowk_c2m48.bin"
      echo "--base $DIR/base.fbin --extra $RUN/x_$sp/extra.bin --index_cache $RUN/arcidx_$1.idx --code $RUN/x_$sp/code --pdc $RUN/x_$sp/pdc{kpd}$lk";; esac; }
for f in $DD/params.txt $DIR/base.fbin $QC $QT $PDCF.off $PDCF.i32 $HIDX; do [ -f $f ] || { echo "missing $f"; exit 2; }; done
for sp in $SPLITS; do
  [ -f $DD/${sp}_B.bin ] && [ -f $DD/rb_$sp/base.fbin ] || { echo "missing $DD/${sp}_B.bin or $DD/rb_$sp (rankdomain/jobs/del_prep.sh $SET)"; exit 2; }
  [ $LOWK = 0 ] || { [ -f $DD/lowk.bin ] && [ -f $DD/rb_$sp/lowk_c2m48.bin ]; } || { echo "missing $DD/lowk.bin or $DD/rb_$sp/lowk_c2m48.bin (rankdomain/del_export.py lowk --split=$sp)"; exit 2; }
  for k in ${KS//,/ }; do for h in tune test; do for g in rebuild_$sp del_$sp; do f=$(gtp $g $h); f=${f//\{k\}/$k}; [ -f $f ] || { echo "missing $f"; exit 2; }; done; done; done
done
if [ "$HRNN_QUERY" = 1 ]; then [ -f $CF/hrnn_cells_K500.txt ] || { echo "missing $CF/hrnn_cells_K500.txt"; exit 2; }
  for k in ${KHI//,/ }; do [ -f $DIR/rknn_gt_test_k$k.bin ] || { echo "missing $DIR/rknn_gt_test_k$k.bin"; exit 2; }; done; fi
manifest start
[ -x $BUILD/arc_delete ] || bash rskip/experiments/hrnn/build_cluster.sh $BUILD > "$RD/build.log" 2>&1 || { tail -20 "$RD/build.log"; exit 1; }
if [ ! -x $BU/hrnn_delete ]; then   # the overlay tree (m1_upstream.sh) plus the target of the driver
  rm -rf "$SRCB"; cp -r rskip/third_party/hrnn "$SRCB"; cp -r rskip/third_party/hrnn_upstream/include rskip/third_party/hrnn_upstream/src "$SRCB"/
  printf 'add_executable(hrnn_delete src/hrnn_delete.cpp)\ntarget_link_libraries(hrnn_delete Boost::program_options OpenMP::OpenMP_CXX)\n' >> "$SRCB/CMakeLists.txt"
  HRNN_SRC="$SRCB" bash rskip/experiments/hrnn/build_cluster.sh $BU > "$RD/build_u.log" 2>&1 || { tail -20 "$RD/build_u.log"; exit 1; }
fi
{ md5sum $BUILD/arc_delete $BUILD/arc_search $BU/hrnn_delete $BU/hrnn_search; echo "deleteBatch in the overlay header: $(grep -c deleteBatch rskip/third_party/hrnn_upstream/include/hnswlib/hrnn.h)"; } > "$RD/builds.txt"
md5sum $DIR/base.fbin $QT $QC $DD/*.bin $DD/params.txt > "$RD/inputs.md5"
DIM=$(tr -d '\r' < $DD/params.txt | awk '$1 == "d" {print $2}')
AD=(--dir $DD --base $DIR/base.fbin --pdc $PDCF --kq $KQ --E $SQE --pat $SQPAT --buf $BUF --ef_re $EFRE --graph_cache $RUN/gF.hnsw)
[ $LOWK = 0 ] || AD+=(--lowk $DD/lowk.bin)

XRUN=${XRUN:-}   # follow-up run: RC_RUN_DIR of an earlier run of this script; its exports x_<split> are reused, no deletions here
if [ -n "$XRUN" ]; then for sp in $SPLITS; do [ -f $XRUN/x_$sp/graph.hnsw ] || { echo "missing $XRUN/x_$sp"; exit 2; }; ln -sfn $XRUN/x_$sp $RUN/x_$sp
  [ $LOWK = 0 ] || [ -f $XRUN/x_$sp/lowk_c2m48.bin ] || { echo "missing $XRUN/x_$sp/lowk_c2m48.bin (the earlier run was not a LOWK=1 run)"; exit 2; }; done; fi

if [ -z "$XRUN" ]; then
  # ---- untimed: graph of the full set (one graph for both splits)
  run_logged $OUT/del/arc_graph.log ./$BUILD/arc_delete "${AD[@]}" --split ${SPLITS%% *} --ndel 1 --dump 0 --compact 0 --threads $THREADS --out $OUT/del/arc_graph.json
  # ---- timed deletions (one thread, CPU 0, memory node 0)
  quiet_node
  manifest del_time
  for sp in $SPLITS; do
    timed arc_delete_$sp $OUT/del/arc_delete_$sp.log $NUMA1 ./$BUILD/arc_delete "${AD[@]}" --split $sp --threads 1 --dump 0 --exact_every 100 \
      --export $RUN/x_$sp --out $OUT/del/arc_delete_$sp.json
    grep -q "graph of the full set loaded from" $OUT/del/arc_delete_$sp.log || { echo "arc_delete $sp: graph cache not loaded, stopping"; exit 4; }
    HD=(./$BU/hrnn_delete --index_path $HIDX --labels $DD/${sp}_B.bin --dim $DIM --k $HK)
    timed hrnn_delete_${sp}_all $OUT/del/hrnn_delete_${sp}_all.log env OMP_NUM_THREADS=1 python rskip/experiments/hrnn/rss_time.py $OUT/del/hrnn_delete_${sp}_all.time $NUMA1 \
      "${HD[@]}" --batch 0 --num_threads 1 --save $RUN/hdel_$sp.idx --out $OUT/del/hrnn_delete_${sp}_all.json
    timed hrnn_delete_${sp}_b1000 $OUT/del/hrnn_delete_${sp}_b1000.log env OMP_NUM_THREADS=1 $NUMA1 "${HD[@]}" --batch 1000 --ndel 10000 --num_threads 1 --out $OUT/del/hrnn_delete_${sp}_b1000.json
    timed hrnn_delete_${sp}_b1 $OUT/del/hrnn_delete_${sp}_b1.log env OMP_NUM_THREADS=1 $NUMA1 "${HD[@]}" --batch 1 --ndel 5 --num_threads 1 --out $OUT/del/hrnn_delete_${sp}_b1.json
    timed hrnn_delete_${sp}_mt $OUT/del/hrnn_delete_${sp}_mt.log env OMP_NUM_THREADS=$THREADS "${HD[@]}" --batch 0 --num_threads $THREADS --out $OUT/del/hrnn_delete_${sp}_mt.json
  done
fi

# ---- untimed: per split the two groups (graph of the rebuild built here, graph of the deleted index copied), counting on the tuning half,
# selection, union of the two selections, load checks
GROUPS_=
for sp in $SPLITS; do
  fr=$(fmt_of $DD/rb_$sp/code_c2m48_fmt.txt); fd=$(fmt_of $RUN/x_$sp/code_c2m48_fmt.txt); V=$([ "$fr" = P1 ] && [ "$fd" = P1 ] && echo ft || echo code)
  echo "split $sp: tail format rebuild $fr, after deletions $fd: variant $V (ft needs P1 in both)" | tee -a $RD/variant.txt
  md5sum $DD/rb_$sp/code_c2m48_*.bin $DD/rb_$sp/extra.bin $RUN/x_$sp/code_c2m48_*.bin $RUN/x_$sp/extra.bin >> "$RD/inputs.md5"
  for g in rebuild_$sp del_$sp; do
    GROUPS_="$GROUPS_ $g"; G=$OUT/$g; mkdir -p $G/cells; printf "SHORT=%s\nVARIANTS=%s\n" $SHORT $V > $G/group.env
    B=(--name $name --threads $THREADS --tmp $RUN --filters c2m48 --col "$RUN/none_k{k}.bin" --M $M --efC $EFC --fixed 0 --targets $TARGETS --slkpd $KPD --slp $W --slkey 2 $(bf $g))
    GF=(); [ ${g#del_} != $g ] && GF=(--graph_from $RUN/x_$sp/graph.hnsw)
    run_logged $G/arc_build.log ./$BUILD/arc_search "${B[@]}" ${GF[@]+"${GF[@]}"} --slcfg "$(cfgs)" --query $QC --gt "$(gtp $g tune)" --ks $KS --build_only 1 --out $G/arc_build.json
    run_logged $G/arc_count.log ./$BUILD/arc_search "${B[@]}" --slcfg "$(cfgs)" --query $QC --gt "$(gtp $g tune)" --ks $KS --count_only 1 --count_threads $THREADS --select $SELECT --out $G/arc_count.json
    loaded $G/arc_count.log $RUN/arcidx_$g.idx
  done
  cat $OUT/rebuild_$sp/arc_count_sel.txt $OUT/del_$sp/arc_count_sel.txt | tr -d '\r' | sort -u | sort -s -n -k1,1 > $RD/sel_$sp.txt
  for g in rebuild_$sp del_$sp; do
    G=$OUT/$g; cp $RD/sel_$sp.txt $G/arc_sel.txt; slcfg_of $G/arc_sel.txt > $G/slcfg.txt; echo "group $g: $(wc -l < $G/arc_sel.txt) cells, slcfg $(cat $G/slcfg.txt)"
    B=(--name $name --threads $THREADS --tmp $RUN --filters c2m48 --col "$RUN/none_k{k}.bin" --M $M --efC $EFC --fixed 0 --targets $TARGETS --slkpd $KPD --slp $W --slkey 2 $(bf $g))
    run_logged $G/arc_load.log ./$BUILD/arc_search "${B[@]}" --slcfg "$(cat $G/slcfg.txt)" --query $QT --gt "$(gtp $g test)" --ks $KS --build_only 1 --out $G/arc_load.json
    loaded $G/arc_load.log $RUN/arcidx_$g.idx
  done
done
GROUPS_=${GROUPS_# }

# ---- timed query cells, interleaved per k over the groups
quiet_node
manifest arc_time
for k in ${KS//,/ }; do for g in $GROUPS_; do
  G=$OUT/$g; V=$(awk -F= '$1 == "VARIANTS" {print $2}' $G/group.env); FT=$([ $V = ft ] && echo 1 || echo 0)
  B=(--name $name --threads $THREADS --tmp $RUN --filters c2m48 --col "$RUN/none_k{k}.bin" --M $M --efC $EFC --fixed 0 --targets $TARGETS --slkpd $KPD --slp $W --slkey 2 $(bf $g) \
     --slcfg "$(cat $G/slcfg.txt)")
  while read -r kk key gg; do
    [ "$kk" = $k ] || continue
    tag=k${kk}_$(echo "$key" | cut -d: -f3- | tr ':' '-')_g$gg; st=$G/cells/arc_${V}_$tag
    [ -f $st.done ] && continue
    echo "$kk $key $gg" > $st.sel
    timed "$g $(basename $st)" $st.log $NUMA_ARC ./$BUILD/arc_search --pin $PIN "${B[@]}" --fast_tail $FT --cells_from $st.sel --query $QT --gt "$(gtp $g test)" --ks $kk \
      --rounds $ROUNDS --selfcheck 0 --count_threads 1 --out $st.json
    loaded $st.log $RUN/arcidx_$g.idx; echo "host=$(hostname) job=$JT date=$(date -Is)" > $st.done
  done < $G/arc_sel.txt
done; done

# ---- HRNN before and after deleteBatch (K = 500 index, full layout, overlay build), s1 K = 500 cells with a warm-up line
if [ "$HRNN_QUERY" = 1 ] && [ -z "$XRUN" ]; then
  manifest hrnn_time
  mkdir -p $OUT/hrnn_q; tr -d '\r' < $CF/hrnn_cells_K500.txt | awk -v ks=",$KHI," 'index(ks, "," $1 ",")' > $OUT/hrnn_q/cells0.txt
  { head -1 $OUT/hrnn_q/cells0.txt; cat $OUT/hrnn_q/cells0.txt; } > $OUT/hrnn_q/cells.txt
  hq() { timed "hrnn_q $1" $OUT/hrnn_q/$1.log env OMP_NUM_THREADS=1 python rskip/experiments/hrnn/rss_time.py $OUT/hrnn_q/$1.time $NUMA1 ./$BU/hrnn_search --index_path $2 \
    --query $QT --gt "$3" --cells $OUT/hrnn_q/cells.txt --passes $PASSES --out_csv $OUT/hrnn_q/$1.csv; }
  hq full $HIDX "$DIR/rknn_gt_test_k{k}.bin"
  for sp in $SPLITS; do hq del_$sp $RUN/hdel_$sp.idx "$DD/gt_$sp/rknn_gt_test_k{k}.bin"; done
fi
manifest end
rc=0
for g in $GROUPS_; do python rankdomain/jobs/n2f_cells.py merge $OUT/$g $RD || rc=1; done
python rankdomain/del_readout.py $OUT > $OUT/readout.md 2>&1 || rc=1
rm -f $RUN/arcidx_*.idx $RUN/arcidx_*.idx.sum $RUN/gF.hnsw $RUN/hdel_*.idx; rm -rf "$SRCB"
[ -n "${BUILD_U:-}" ] || rm -rf $BU
echo "job done (rc $rc)"; exit $rc
