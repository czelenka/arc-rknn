#!/usr/bin/env bash
# Insert runs, step 2 on one timing node (step 1: rankdomain/jobs/ins_prep.sh).
# Per split (uni, clu) of one set: the 90 % set's arc graph (untimed, all threads), then on CPU 0 / memory node 0, one thread:
#   arc_insert  every point of B inserted (self-query, code, buffers, lists, graph; --lowb 1), the compaction, the export of the index in
#               arc_search's inputs (rskip/third_party/hrnn/src/arc_insert.cpp --export)
#   hrnn        HRNN's dynamic insert at K = 256 on the same split (hrnn_dynamic_test --order: snapshot of the 90 % set built on all threads
#               with hrnn_build's parameters, then the inserts on one thread)
# Then the query time of three indexes, cells timed as rankdomain/jobs/n2f_decode.sh (one process per cell, ROUNDS rounds, then the counting pass):
#   rebuild     the paper's index of the full set (graph cache of the s1 runs, its export, the s1 cells of rankdomain/jobs/n2f/<set>/s1/arc_sel.txt)
#   ins_<split> the index after the inserts and the compaction (arc_search --graph_from, cells selected as for the rebuild:
#               counting on the tuning half over the s1 grid, SELECT 3 per family and target)
# Cells interleaved per k over the groups. Layout per group as n2f_decode.sh ($OUT/<group>/{group.env, arc_sel.txt, cells/}), merged by
# n2f_cells.py merge; inserts in $OUT/ins/. Readout: rankdomain/ins_readout.py <out dir>.
#   rc run cluster --name ins_<set> --time 08:00:00 --cpus 32 --mem 120000 --env OMP_NUM_THREADS=32 \
#     -- 'bash rankdomain/jobs/ins_cluster.sh <set>'                                                (set: sift | t2i)
# Follow-up without inserts (exports of an earlier run, other rebuild groups; T2I's exports are P2, so its default rebuild ran without ft):
#     -- 'XRUN=<RC_RUN_DIR of ins_t2i> REBUILDS="rebuild_ft:P1:ft rebuild_p2:P2:code" bash rankdomain/jobs/ins_cluster.sh t2i'
# LOWK=1: the stored first radii r_1..r_7 (rankdomain/lowk.py, 14 B per point) through the experiment.
#   arc_insert --lowk <start state>/lowk.bin in place of --lowb 1 (the file is written here by rankdomain/ins_export.py lowk if it is missing;
#   that needs data/cache/ins/<set>_A_<split>.npz and <set>_code_A_<split>.npz of ins_prep.sh); its export holds lowk_c2m48.bin. The rebuild
#   groups get theirs from arc_export.py --lowk. Every arc_search call of both kinds of group gets --lowk, and k = 1, 2, 4 are counted and
#   timed next to 10, 50, 100, 256 (truth of the full set: rknn_gt_{tune,test}_k{1,2,4}.bin). The s1 jobs have no cells below k = 8, so the rebuild
#   groups select theirs at k = 1, 2, 4 here, as the ins groups do (counting on the tuning half, SELECT per family and target).
#     -- 'LOWK=1 bash rankdomain/jobs/ins_cluster.sh sift'      (name ins_lowk_<set>; t2i in one job with both rebuild formats:
#     -- 'LOWK=1 REBUILDS="rebuild_ft:P1:ft rebuild_p2:P2:code" bash rankdomain/jobs/ins_cluster.sh t2i', --time 12:00:00)
#   SELECT and PATIENCE can be set from the environment (defaults as before; rankdomain/jobs/m2b_lowk.sh used SELECT=5 and patience 24, 48 below k = 8).
set -euo pipefail
export PYTHONUNBUFFERED=1
SET=${1:?usage: ins_cluster.sh sift|t2i}
case $SET in sift) DS=sift-128-euclidean; CPP=cpp_;; t2i) DS=t2i_holdout2; CPP=cpp_t2i_;; *) echo "set $SET"; exit 2;; esac
SHORT=${DS%%-*}; DIR=data/hrnn/$DS; CACHED=data/cache; CF=rankdomain/jobs/n2f/$SET/s1
OUT=${INS_OUT:-${RC_RUN_DIR:-rankdomain}/out}; RUN=${RC_RUN_DIR:-/tmp/ins_$$}; JT=${SLURM_JOB_ID:-local$$}; RD=$OUT/run_$JT; mkdir -p "$RD" "$OUT/ins"
BUILD=${BUILD:-data/hrnn/build-ins-${SLURM_JOB_ID:-local}}; THREADS=${THREADS:-${SLURM_CPUS_PER_TASK:-32}}; SPLITS=${SPLITS:-uni clu}
TARGETS=0.9,0.95,0.98,0.99,0.995; ROUNDS=${ROUNDS:-3}; SELECT=${SELECT:-3}; KS=10,50,100,256
LOWK=${LOWK:-0}; KLOW=1,2,4; [ $LOWK = 1 ] && KS=$KLOW,$KS   # KLOW: the k below 8, served from the stored radii
KREF=100; W=64; KPD=100; M=16; EFC=200; KH=64; name=arc_kref${KREF}_dec
SLE=8,12,16,24; SLL=2,3,5; PATIENCE=${PATIENCE:-0,4,8,16,32,64,96,128,192,256,384}; CONT=D,kk   # grid of the s1 runs (n2f_decode.sh)
if command -v numactl >/dev/null; then NUMA1="numactl --physcpubind=0 --membind=0"; NUMA_ARC="numactl --membind=0"; PIN=0; else NUMA1=""; NUMA_ARC=""; PIN=-1; fi
{ echo "# ins $(date -Is) $SET $DS on $(hostname)"; for v in SET DS CPP DIR OUT RUN SPLITS ROUNDS THREADS LOWK KS SELECT PATIENCE RC_RUN_DIR RC_REV_DIR SLURM_JOB_ID; do echo "$v=${!v:-}"; done; } > "$RD/ins.env"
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
QC=$DIR/query_tune.fbin; GC="$DIR/rknn_gt_tune_k{k}.bin"; QT=$DIR/query_test.fbin; GT="$DIR/rknn_gt_test_k{k}.bin"
for k in ${KS//,/ }; do for f in $DIR/rknn_gt_tune_k$k.bin $DIR/rknn_gt_test_k$k.bin; do [ -f $f ] || { echo "missing $f"; exit 2; }; done; done
for sp in $SPLITS; do [ -f data/cache/ins/$CPP$sp/order.bin ] || { echo "missing data/cache/ins/$CPP$sp (rankdomain/jobs/ins_prep.sh $SET)"; exit 2; }; done
manifest start
[ -x $BUILD/arc_insert ] || bash rskip/experiments/hrnn/build_cluster.sh $BUILD
md5sum $DIR/base.fbin $QT $QC > "$RD/inputs.md5"

XRUN=${XRUN:-}   # follow-up run: RC_RUN_DIR of an earlier run of this script; its exports x_<split> are reused, no inserts here
if [ -n "$XRUN" ]; then for sp in $SPLITS; do [ -f $XRUN/x_$sp/graph.hnsw ] || { echo "missing $XRUN/x_$sp"; exit 2; }; ln -sfn $XRUN/x_$sp $RUN/x_$sp
  [ $LOWK = 0 ] || [ -f $XRUN/x_$sp/lowk_c2m48.bin ] || { echo "missing $XRUN/x_$sp/lowk_c2m48.bin (the earlier run was not a LOWK=1 run)"; exit 2; }; done; fi

# ---- untimed: graphs of the 90 % sets (arc, HRNN snapshot)
for sp in $SPLITS; do
  [ -z "$XRUN" ] || break
  D=data/cache/ins/$CPP$sp
  [ $LOWK = 0 ] || [ -f $D/lowk.bin ] || run_logged $OUT/ins/lowk_$sp.log env INS_DS=$SET python rankdomain/ins_export.py lowk --split=$sp
  md5sum $D/*.bin $D/params.txt >> "$RD/inputs.md5"
  run_logged $OUT/ins/arc_graphA_$sp.log ./$BUILD/arc_insert --dir $D --nins 1 --dump 0 --compact 0 --threads $THREADS --graph_cache $RUN/gA_$sp.hnsw --out $OUT/ins/arc_graphA_$sp.json
  run_logged $OUT/ins/hrnn_snap_$sp.log ./$BUILD/hrnn_dynamic_test --base $DIR/base.fbin --query $QT --gt $DIR/rknn_gt_test_k256.bin --order $D/order.bin \
    --snapshot $RUN/hsnap_$sp.idx --split 0.9 --batch_size 100 --M 16 --ef_construction 400 --K_knng 256 --nn_iters 10 --nn_sample 50 --k 256 --num_threads $THREADS
done

# ---- timed inserts (one thread, CPU 0, memory node 0)
[ -n "$XRUN" ] || quiet_node
manifest ins_time
for sp in $SPLITS; do
  [ -z "$XRUN" ] || break
  D=data/cache/ins/$CPP$sp; LOWARG="--lowb 1"; [ $LOWK = 0 ] || LOWARG="--lowk $D/lowk.bin"
  timed arc_insert_$sp $OUT/ins/arc_insert_$sp.log $NUMA1 ./$BUILD/arc_insert --dir $D $LOWARG --threads 1 --graph_cache $RUN/gA_$sp.hnsw --dump 0 \
    --exact_every 100 --export $RUN/x_$sp --out $OUT/ins/arc_insert_$sp.json
  timed hrnn_insert_$sp $OUT/ins/hrnn_insert_$sp.log env OMP_NUM_THREADS=1 python rskip/experiments/hrnn/rss_time.py $OUT/ins/hrnn_insert_$sp.time $NUMA1 \
    ./$BUILD/hrnn_dynamic_test --base $DIR/base.fbin --query $QT --gt $DIR/rknn_gt_test_k256.bin --order $D/order.bin --snapshot $RUN/hsnap_$sp.idx \
    --split 0.9 --batch_size 0 --M 16 --ef_construction 400 --K_knng 256 --nn_iters 10 --nn_sample 50 --k 256 --num_threads 1
done

# ---- untimed: the rebuild groups (export, cache copy), the post-insert indexes (graph copied into the cache, counting on the tuning half,
# selection), load checks
FMT=$(awk '$1 == "format" {print $2}' $RUN/x_${SPLITS%% *}/code_c2m48_fmt.txt); VAR=$([ "$FMT" = P1 ] && echo ft || echo code)
for sp in $SPLITS; do f=$(awk '$1 == "format" {print $2}' $RUN/x_$sp/code_c2m48_fmt.txt); [ "$f" = "$FMT" ] || { echo "export formats differ ($FMT, $f)"; exit 2; }; done
echo "export tail format $FMT: variant $VAR (ft needs P1)" | tee $RD/variant.txt
# rebuild groups name:format:variant; the follow-up on T2I (P2 exports) times "rebuild_ft:P1:ft rebuild_p2:P2:code". The s1 cells serve every
# format (the formats store the same code, so counts and recall agree); a format without a cached graph gets its graph built here, untimed.
REBUILDS=${REBUILDS:-rebuild:P1:$VAR}
mkdir -p $RUN/pdc; PF=$CACHED/rd_${SHORT}_pdc${KPD}_W$W; ln -sf "$(readlink -f $PF.off)" $RUN/pdc/pdc$KPD.off; ln -sf "$(readlink -f $PF.i32)" $RUN/pdc/pdc$KPD.i32
bf() {  # arc_search arguments of group $1; LOWK=1: the group's stored first radii
  local x=$RUN/x_${1#ins_} lk=
  case $1 in rebuild*) [ $LOWK = 0 ] || lk=" --lowk $RUN/arcin_$1/lowk_c2m48.bin"
      echo "--extra $RUN/arcin_$1/extra_$name.bin --index_cache $RUN/arcidx_$1.idx --code $RUN/arcin_$1/code --pdc $RUN/pdc/pdc{kpd}$lk";;
    ins_*) [ $LOWK = 0 ] || lk=" --lowk $x/lowk_c2m48.bin"; echo "--extra $x/extra.bin --index_cache $RUN/arcidx_$1.idx --code $x/code --pdc $x/pdc{kpd}$lk";; esac; }
GROUPS_=
for r in $REBUILDS; do
  IFS=: read -r g f v <<< "$r"; GROUPS_="$GROUPS_ $g"; G=$OUT/$g; mkdir -p $G/cells; printf "SHORT=%s\nVARIANTS=%s\n" $SHORT $v > $G/group.env
  run_logged $RD/arc_export_$g.log env KREF=$KREF DEC=c2m48 python rankdomain/arc_export.py $SHORT $KS $RUN/arcin_$g --fmt $f --kh $KH --kref $KREF --drop $([ $LOWK = 0 ] || echo --lowk)
  CACHE=$CACHED/arcidx_${SHORT}_${name}_M${M}_efC${EFC}_c2m48_${f}_KH${KH}_drop.idx
  if [ -f $CACHE ]; then cp $CACHE $RUN/arcidx_$g.idx; cp $CACHE.sum $RUN/arcidx_$g.idx.sum; md5sum $CACHE.sum >> "$RD/inputs.md5"; else echo "$g: no $CACHE, graph built here"; fi
  md5sum $RUN/arcin_$g/* >> "$RD/inputs.md5"; tr -d '\r' < $CF/arc_sel.txt > $G/arc_sel.txt
done
for sp in $SPLITS; do GROUPS_="$GROUPS_ ins_$sp"; mkdir -p $OUT/ins_$sp/cells; printf "SHORT=%s\nVARIANTS=%s\n" $SHORT $VAR > $OUT/ins_$sp/group.env; done
GROUPS_=${GROUPS_# }
for g in $GROUPS_; do
  G=$OUT/$g
  B=(--base $DIR/base.fbin --name $name --threads $THREADS --tmp $RUN --filters c2m48 --col "$RUN/none_k{k}.bin" --M $M --efC $EFC --fixed 0 --targets $TARGETS \
     --slkpd $KPD --slp $W --slkey 2 $(bf $g))
  LC=$(echo "$(bf $g)" | awk '{for (i = 1; i < NF; i++) if ($i == "--index_cache") print $(i + 1)}')
  [ -f $LC ] || [ ${g#rebuild} = $g ] || run_logged $G/arc_build.log ./$BUILD/arc_search "${B[@]}" --slcfg "$(cfgs)" --query $QC --gt "$GC" --ks $KS --build_only 1 --out $G/arc_build.json
  if [ ${g#ins_} != $g ]; then
    run_logged $G/arc_build.log ./$BUILD/arc_search "${B[@]}" --graph_from $RUN/x_${g#ins_}/graph.hnsw --slcfg "$(cfgs)" --query $QC --gt "$GC" --ks $KS --build_only 1 --out $G/arc_build.json
    run_logged $G/arc_count.log ./$BUILD/arc_search "${B[@]}" --slcfg "$(cfgs)" --query $QC --gt "$GC" --ks $KS --count_only 1 --count_threads $THREADS --select $SELECT --out $G/arc_count.json
    loaded $G/arc_count.log $LC; tr -d '\r' < $G/arc_count_sel.txt > $G/arc_sel.txt
  elif [ $LOWK = 1 ]; then   # rebuild group, k below 8: no cells of the s1 jobs; selected here as for the ins groups and put in front of the s1 cells
    run_logged $G/arc_count.log ./$BUILD/arc_search "${B[@]}" --slcfg "$(cfgs)" --query $QC --gt "$GC" --ks $KLOW --count_only 1 --count_threads $THREADS --select $SELECT --out $G/arc_count.json
    loaded $G/arc_count.log $LC; { tr -d '\r' < $G/arc_count_sel.txt; cat $G/arc_sel.txt; } > $G/arc_sel.tmp; mv $G/arc_sel.tmp $G/arc_sel.txt
  fi
  slcfg_of $G/arc_sel.txt > $G/slcfg.txt; echo "group $g: $(wc -l < $G/arc_sel.txt) cells, slcfg $(cat $G/slcfg.txt)"
  run_logged $G/arc_load.log ./$BUILD/arc_search "${B[@]}" --slcfg "$(cat $G/slcfg.txt)" --query $QT --gt "$GT" --ks $KS --build_only 1 --out $G/arc_load.json
  loaded $G/arc_load.log $LC
done

# ---- timed query cells, interleaved per k over the groups
quiet_node
manifest arc_time
for k in ${KS//,/ }; do for g in $GROUPS_; do
  G=$OUT/$g; LC=$(echo "$(bf $g)" | awk '{for (i = 1; i < NF; i++) if ($i == "--index_cache") print $(i + 1)}')
  V=$(awk -F= '$1 == "VARIANTS" {print $2}' $G/group.env); FT=$([ $V = ft ] && echo 1 || echo 0)
  B=(--base $DIR/base.fbin --name $name --threads $THREADS --tmp $RUN --filters c2m48 --col "$RUN/none_k{k}.bin" --M $M --efC $EFC --fixed 0 --targets $TARGETS \
     --slkpd $KPD --slp $W --slkey 2 $(bf $g) --slcfg "$(cat $G/slcfg.txt)")
  while read -r kk key gg; do
    [ "$kk" = $k ] || continue
    tag=k${kk}_$(echo "$key" | cut -d: -f3- | tr ':' '-')_g$gg; st=$G/cells/arc_${V}_$tag
    [ -f $st.done ] && continue
    echo "$kk $key $gg" > $st.sel
    timed "$g $(basename $st)" $st.log $NUMA_ARC ./$BUILD/arc_search --pin $PIN "${B[@]}" --fast_tail $FT --cells_from $st.sel --query $QT --gt "$GT" --ks $kk \
      --rounds $ROUNDS --selfcheck 0 --count_threads 1 --out $st.json
    loaded $st.log $LC; echo "host=$(hostname) job=$JT date=$(date -Is)" > $st.done
  done < $G/arc_sel.txt
done; done
manifest end
rc=0
for g in $GROUPS_; do python rankdomain/jobs/n2f_cells.py merge $OUT/$g $RD || rc=1; done
python rankdomain/ins_readout.py $OUT > $OUT/readout.md 2>&1 || rc=1
rm -f $RUN/arcidx_*.idx $RUN/arcidx_*.idx.sum $RUN/gA_*.hnsw $RUN/hsnap_*.idx
echo "job done (rc $rc)"; exit $rc
