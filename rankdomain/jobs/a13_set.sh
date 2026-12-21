#!/usr/bin/env bash
# The CPU-only build from HRNN's NN-descent graph (rankdomain/jobs/a13_sift.sh) on the other five sets, plus
# HRNN's own builds at K = 256 and K = 500 in the same job, so the build-cost table has both methods from one node type
# (32 CPUs, AMD EPYC 7313). Per set, all on the node's CPUs, no GPU, no exact kNN table in the build:
#   build_K256  hrnn_build K_knng 256 (driver flags of same_node_job.sh: M 16, efc 400, nn_iters 10, nn_sample 50, THREADS threads),
#               timed by rss_time.py (build_K256.time: elapsed_s, max_rss_kb); its NN-descent lists are the arc path's kNN graph
#   build_K500  hrnn_build K_knng 500, same flags, timed the same way (build_K500.time); index removed after its size is recorded
#   extract     NN-descent lists from the K = 256 index -> data/cache/rd_<key>_nd_knn{I256.i32,D2_256.f32}, <key>_nd_knn256_f64.npy
#   radii       r_nd vs the exact table (quality, not a build stage)
#   code        codepack CLI on the CPU (c2m48, P1, K_H 64, knot drop) -> data/cache/code_<key>_nd.npz, compared with code_<key>.npz
#   heldout     test half, nine k, recall / precision of col, col_nd, code_ex, code_nd against the exact table (quality)
#   edges       pd_lists.py <key>_nd 100 c64: k_pd 100 lists written at W 64 directly (the W 64 cut included) -> rd_<key>_nd_pdc100_W64
#   sim         simulator, compact tier, arc graph k_ref 100 M 16 efC 200 built on the node (graph_wall_s = the arc-graph build stage),
#               k in {10, 100, 256}, tuning half, exact-build vs NN-descent-build distance computations (quality)
# SIFT has the arc stages from rankdomain/jobs/a13_sift.sh (job a13_sift); its job here (name a13_sift_hrnn) runs only build_K256 and build_K500.
# Each stage writes $OUT/stage_<s>.time (bash time: wall / user / sys) and its log; a stage whose $OUT/stage_<s>.ok exists is
# skipped (resubmitting with the same --name reuses runs/<name>/out); FORCE=1 redoes every stage.
#   bash rankdomain/jobs/a13_set.sh ship   <set|all>   lists what the job reads
#   bash rankdomain/jobs/a13_set.sh launch <set|all>   prints the rc run line(s)
#   bash rankdomain/jobs/a13_set.sh run    <set>       the job itself (on the node, from the rev dir)
# <set>: sift gist t2i msmarco msong dbpedia (or the full key, e.g. t2i_holdout2).
# Env (run): THREADS [SLURM_CPUS_PER_TASK or 32], STAGES [build_K256 build_K500 extract radii code heldout edges sim; sift:
#   build_K256 build_K500], HRNN_K [256 500] (build order), SIM_NQ [2000], KEEP [0] (1: keep the work tree and the K = 256 index), FORCE [0].
# NN_ITERS [10]: NN-descent iterations of hrnn_build. Another value changes the job name to
#   a13_<set>_it<N> and the cache tag to <key>_nd<N>, so the files of the runs with 10 iterations stay, and the K = 500 build is
#   left out (defaults STAGES without build_K500, HRNN_K 256). Launch line: NN_ITERS=20 bash rankdomain/jobs/a13_set.sh launch gist
set -euo pipefail
RC="rc"
HOST=${HOST:-cluster}
SETS="gist t2i msmarco msong dbpedia sift"
declare -A KEY=([sift]=sift [gist]=gist [t2i]=t2i_holdout2 [msmarco]=msmarco_holdout [msong]=msong_holdout2 [dbpedia]=dbpedia_holdout)
declare -A EXACT=([sift]=data/cache/sift_knn256_f64.npy [gist]=data/cache/gist_knn256_f64.npy [t2i]=data/cache/rd_t2i_holdout2_knn257.npy
                  [msmarco]=data/cache/rd_msmarco_holdout_knn256.npy [msong]=data/cache/rd_msong_holdout2_knn257.npy [dbpedia]=data/cache/rd_dbpedia_holdout_knn257.npy)
# Time limits from estimates: SIFT stage times scaled by n and d, HRNN builds from earlier runs (gist K = 500 and sift K = 500
# extrapolated). Wall about gist 1.2 h, t2i 0.5 h, msmarco 1.1 h, msong 0.6 h, dbpedia 1.3 h, sift 0.13 h (4.8 node-hours); limits 3.5-8x.
declare -A TIME=([gist]=05:00:00 [t2i]=02:00:00 [msmarco]=04:00:00 [msong]=02:30:00 [dbpedia]=05:00:00 [sift]=01:00:00)
declare -A MEM=([gist]=160000 [t2i]=120000 [msmarco]=160000 [msong]=120000 [dbpedia]=160000 [sift]=64000)
what=${1:-}; set=${2:-}
for a in "${!KEY[@]}"; do [ "${KEY[$a]}" = "$set" ] && set=$a; done   # full key -> short name
usage() { echo "usage: $0 ship|launch <set|all> | run <set>   (set: $SETS)"; exit 2; }
[ "$set" = all ] && [ "$what" != run ] && { for s in $SETS; do bash "$0" "$what" $s; done; exit 0; }
[ -n "${KEY[$set]:-}" ] || usage
key=${KEY[$set]}; case $key in sift) ds=sift-128-euclidean;; gist) ds=gist-960-euclidean;; *) ds=$key;; esac
name=a13_$set; [ "$set" = sift ] && name=a13_sift_hrnn   # runs/a13_sift holds the SIFT arc stages
NN_ITERS=${NN_ITERS:-10}; NDSUF=; ITENV=
if [ "$NN_ITERS" != 10 ]; then NDSUF=$NN_ITERS; name=${name}_it$NN_ITERS; ITENV="--env NN_ITERS=$NN_ITERS "; fi
DIR=data/hrnn/$ds; TAG=${key}_nd$NDSUF; REF=data/cache/code_$key.npz; EDGES=data/cache/rd_${key}_pdc100_W64; EX=${EXACT[$set]}
inputs() { echo $DIR/base.fbin; [ "$set" = sift ] && return 0
           echo $DIR/query_test.fbin $DIR/query_tune.fbin $DIR/rknn_gt_tune_k{10,100,256}.bin $EX $REF $EDGES.off $EDGES.i32; }

case $what in
  ship)
    echo "# $set: nothing to ship; the job reads (already on the cluster):"
    for f in $(inputs); do echo "#   $f"; done
    echo "# read-only check: $RC sh $HOST -- 'cd /cluster/arc-rknn && stat -c \"%s %n\" $(inputs | tr '\n' ' ')'"
    exit 0;;
  launch)
    echo "$RC run $HOST --name $name --time ${TIME[$set]} --cpus 32 --mem ${MEM[$set]} --env OMP_NUM_THREADS=32 $ITENV-- 'bash rankdomain/jobs/a13_set.sh run $set'"
    exit 0;;
  run) ;;
  *) usage;;
esac

# ------------------------------------------------------------------------------------------------------------- job (on the node)
export PYTHONUNBUFFERED=1 CUDA_VISIBLE_DEVICES=-1
RUN=${RC_RUN_DIR:-rankdomain/a13_local_$set}; OUT=$RUN/out; WORK=$RUN/work; mkdir -p "$OUT" "$WORK"
THREADS=${THREADS:-${SLURM_CPUS_PER_TASK:-32}}
export THREADS OMP_NUM_THREADS=$THREADS MKL_NUM_THREADS=$THREADS OPENBLAS_NUM_THREADS=$THREADS NUMBA_NUM_THREADS=$THREADS
if [ "$set" = sift ]; then DEFST="build_K256 build_K500"; else DEFST="build_K256 build_K500 extract radii code heldout edges sim"; fi
[ "$NN_ITERS" = 10 ] || { DEFST=${DEFST/build_K500 /}; HRNN_K=${HRNN_K:-256}; }   # another NN_ITERS: the arc path only, no K = 500 build
STAGES=" ${STAGES:-$DEFST} "; on() { [[ "$STAGES" == *" $1 "* ]]; }
HRNN_K=${HRNN_K:-256 500}; SIM_NQ=${SIM_NQ:-2000}; KEEP=${KEEP:-0}; FORCE=${FORCE:-0}
A13="python rankdomain/a13_nndescent.py"; COM="--tag $TAG --out $OUT --threads $THREADS"
TIMEFORMAT="wall_s %R user_s %U sys_s %S"
{ echo "# a13_set $set $(date -Is) on $(hostname) job ${SLURM_JOB_ID:-local} rev $(basename "${RC_REV_DIR:-?}")"
  for v in set key ds STAGES DIR TAG EX REF EDGES THREADS HRNN_K NN_ITERS SIM_NQ KEEP FORCE SLURM_CPUS_PER_TASK SLURM_MEM_PER_NODE; do echo "$v=${!v:-}"; done
  { lscpu 2>/dev/null | grep -E "Model name|^CPU\(s\)|NUMA node\(s\)" || true; }; } | tee -a "$OUT/a13.env"
for f in $(inputs); do [ -f "$f" ] || { echo "missing $f"; exit 2; }; done
[ -s "$OUT/inputs.md5" ] || md5sum $(inputs) | tee "$OUT/inputs.md5"
ok() { [ "$FORCE" != 1 ] && [ -f "$OUT/stage_$1.ok" ]; }
stage() { local s=$1; shift
          if ok $s; then echo "=== $s done earlier, skipped: $(tr '\n' ' ' < "$OUT/stage_$s.time")"; return 0; fi
          echo "=== $s $(date -Is)"; rm -f "$OUT/stage_$s.ok"
          { time "$@" > "$OUT/stage_$s.log" 2>&1 ; } 2> "$OUT/stage_$s.time" || { tail -30 "$OUT/stage_$s.log"; exit 1; }
          touch "$OUT/stage_$s.ok"; grep -vE "^\s*$" "$OUT/stage_$s.log" | tail -${TAILN:-12}; cat "$OUT/stage_$s.time"; }

# HRNN builds first, one at a time, on the otherwise idle node (unpinned, THREADS threads)
IDX=$WORK/hrnn_K256.idx
need_build() { local K=$1; on build_K$K || return 1; ok build_K$K || return 0
               [ $K = 256 ] && [ "$set" != sift ] && on extract && ! ok extract && [ ! -f $IDX ] && { rm -f "$OUT/stage_build_K256.ok"; return 0; }   # index needed again
               return 1; }
NB=""; for K in $HRNN_K; do need_build $K && NB="$NB $K"; done
if [ -n "$NB" ]; then
  BUILD=data/hrnn/build-a13x-${SLURM_JOB_ID:-local}
  bash rskip/experiments/hrnn/build_cluster.sh $BUILD > "$OUT/compile.log" 2>&1 || { tail -20 "$OUT/compile.log"; exit 1; }
  for K in $NB; do
    [ -f "$OUT/build_K$K.time" ] && mv "$OUT/build_K$K.time" "$OUT/build_K$K.time.prev"   # an earlier attempt's time is kept, not overwritten
    TAILN=3 stage build_K$K python rskip/experiments/hrnn/rss_time.py "$OUT/build_K$K.time" ./$BUILD/hrnn_build --base $DIR/base.fbin \
      --index_path $WORK/hrnn_K$K.idx --M 16 --ef_construction 400 --K_knng $K --nn_iters $NN_ITERS --nn_sample 50 --num_threads $THREADS
    cat "$OUT/build_K$K.time"; stat -c '%s %n' $WORK/hrnn_K$K.idx | tee -a "$OUT/index_bytes.txt"
    if [ $K != 256 ] || [ "$set" = sift ]; then [ "$KEEP" = 1 ] || rm -f $WORK/hrnn_K$K.idx; fi   # timing only
  done
  rm -rf $BUILD
fi
[ "$set" = sift ] && { [ "$KEEP" = 1 ] || rm -rf "$WORK"; echo "a13_set $set done $(date -Is)"; exit 0; }

# arc path from the K = 256 index's NN-descent lists (CPU), then the quality checks against the exact pipeline
on extract && TAILN=4 stage extract $A13 extract $COM --idx $IDX --base $DIR/base.fbin
on radii && TAILN=12 stage radii $A13 radii $COM --exact $EX
on code && TAILN=6 stage code $A13 code $COM --ref $REF --codepack rankdomain/codepack.py
on heldout && TAILN=12 stage heldout $A13 heldout $COM --exact $EX --ref $REF --base $DIR/base.fbin --query $DIR/query_test.fbin
on edges && TAILN=3 stage edges $A13 edges $COM --exact_edges $EDGES
on sim && TAILN=12 stage sim $A13 sim $COM --work "$WORK/sim" --ref $REF --exact_edges $EDGES --base $DIR/base.fbin \
  --query $DIR/query_tune.fbin --gt "$DIR/rknn_gt_tune_k{k}.bin" --nq $SIM_NQ --ks 10,100,256
[ "$KEEP" = 1 ] || rm -rf "$WORK"
{ ls -la data/cache/*${TAG}* || true; } | tee "$OUT/nd_files.txt"
echo "a13_set $set done $(date -Is)"
