#!/usr/bin/env bash
# The index built without a GPU, SIFT 1M, CPU only, untimed (build-cost row). Code (c2m48, P1,
# K_H 64, knot drop) and edges (k_pd 100, W 64) from HRNN's own NN-descent kNN graph, which hrnn_build stores in its index
# file (KNNG slot of every level-0 record); compared with the exact GPU build. rankdomain/a13_nndescent.py does the stages.
# Launch:
#   rc run cluster --name a13_sift --time 05:00:00 --cpus 32 --mem 96000 \
#     --env OMP_NUM_THREADS=32 -- bash rankdomain/jobs/a13_sift.sh
# Stages (each writes $OUT/a13_<tag>_<stage>.json with wall and CPU seconds):
#   1 code_exact  exact path: codepack CLI on the CPU on sift_knn256_f64.npy in a work tree, rows compared byte for byte with
#                 the shipped GPU code_sift.npz (fails within a minute if the codepack CLI cannot encode a 256-column table)
#   2 build       hrnn_build K_knng 256 (same flags as same_node_job.sh: M 16, efc 400, nn_iters 10, nn_sample 50), timed;
#                 IDX=<index> reuses an existing index with K_knng >= 256 instead (then the build row comes from its log)
#   3 extract     NN-descent lists (labels, float64 distances) -> data/cache/rd_sift_nd_knn{I256.i32,D2_256.f32}, sift_nd_knn256_f64.npy
#   4 radii       r_nd vs r_exact per k (mean relative error, fraction exact, list recall)
#   5 code        codepack CLI on the nd table -> data/cache/code_sift_nd.npz (rows compared with code_sift.npz)
#   6 heldout     test half, nine k: recall / precision of col, col_nd, code_ex, code_nd (code_heldout.py's measure, CPU)
#   7 edges       pd_lists.py sift_nd 100 c64 -> data/cache/rd_sift_nd_pdc100_W64.{off,i32}; overlap with rd_sift_pdc100_W64
#   8 sim         (SIM=1) simulator, compact tier, k in {10, 100, 256}, arc graph k_ref 100 M 16, SIM_NQ tuning queries, exact vs nd
#   9 k500        (K500=1, if data/hrnn/sift-128-euclidean/hrnn.idx exists) radii of HRNN's published K = 500 build (first 256)
# Env: THREADS [SLURM_CPUS_PER_TASK or 32], IDX [] , CODEPACK [rankdomain/codepack.py], EXACT_PATH [1], SIM [1], SIM_NQ [2000],
#      K500 [1], KEEP [0] (1: keep the work trees and the built index), STAGES [all of code_exact build extract radii code heldout
#      edges sim k500] (a subset re-runs those stages only, e.g. after a failure; EXACT_PATH=0 / SIM=0 / K500=0 drop one stage),
#      DIR / TAG / EXACT / REF / EDGES (inputs, defaults below; used by the local flow smoke on the 100K subset).
# Outputs: $OUT (json, logs, build times); data/cache/*sift_nd* (kept: table, kNN cache, code, edges; about 5 GB).
set -euo pipefail
export PYTHONUNBUFFERED=1 CUDA_VISIBLE_DEVICES=-1
RUN=${RC_RUN_DIR:-rankdomain/a13_local}; OUT=$RUN/out; WORK=$RUN/work; mkdir -p "$OUT" "$WORK"
THREADS=${THREADS:-${SLURM_CPUS_PER_TASK:-32}}
export THREADS OMP_NUM_THREADS=$THREADS MKL_NUM_THREADS=$THREADS OPENBLAS_NUM_THREADS=$THREADS NUMBA_NUM_THREADS=$THREADS
DIR=${DIR:-data/hrnn/sift-128-euclidean}; TAG=${TAG:-sift_nd}; EXACT=${EXACT:-data/cache/sift_knn256_f64.npy}; REF=${REF:-data/cache/code_sift.npz}; EDGES=${EDGES:-data/cache/rd_sift_pdc100_W64}
STAGES=" ${STAGES:-code_exact build extract radii code heldout edges sim k500} "; on() { [[ "$STAGES" == *" $1 "* ]]; }
IDX=${IDX:-}; CODEPACK=${CODEPACK:-rankdomain/codepack.py}; EXACT_PATH=${EXACT_PATH:-1}; SIM=${SIM:-1}; SIM_NQ=${SIM_NQ:-2000}; K500=${K500:-1}; KEEP=${KEEP:-0}
# codepack.py asserts r_{K+1} for every code; c2m48 on a 256-column table needs the r_257 fallback
# that the same file keeps. If that unconditional assert is still in, run a copy with it limited to the KMAX codes (no other
# line changed; stage code_exact checks the bytes against the shipped code_sift.npz).
if [ "$CODEPACK" = rankdomain/codepack.py ] && grep -q '^    assert Tab.shape\[1\] > K, ' rankdomain/codepack.py; then
  mkdir -p "$RUN/cp"; cp rankdomain/codec.py "$RUN/cp/"
  sed 's/^    assert Tab.shape\[1\] > K, /    assert Tab.shape[1] > K or pname not in KMAX, /' rankdomain/codepack.py > "$RUN/cp/codepack.py"
  diff --strip-trailing-cr rankdomain/codepack.py "$RUN/cp/codepack.py" > "$OUT/codepack_copy.diff" || true; CODEPACK=$RUN/cp/codepack.py
  echo "CODEPACK copy $CODEPACK (assert limited to KMAX codes):"; cat "$OUT/codepack_copy.diff"
fi
A13="python rankdomain/a13_nndescent.py"; COM="--tag $TAG --out $OUT --threads $THREADS"
TIMEFORMAT="wall_s %R user_s %U sys_s %S"
{ echo "# a13_sift $(date -Is) on $(hostname) job ${SLURM_JOB_ID:-local} rev $(basename "${RC_REV_DIR:-?}")"
  for v in STAGES DIR TAG EXACT REF EDGES THREADS IDX CODEPACK EXACT_PATH SIM SIM_NQ K500 KEEP SLURM_CPUS_PER_TASK; do echo "$v=${!v:-}"; done; { lscpu 2>/dev/null | grep -E "Model name|^CPU\(s\)" || true; }; } | tee "$OUT/a13.env"
for f in $DIR/base.fbin $DIR/query_test.fbin $DIR/query_tune.fbin $EXACT $REF $EDGES.off $EDGES.i32 $( [ "$SIM" = 1 ] && echo $DIR/rknn_gt_tune_k{10,100,256}.bin ); do
  [ -f "$f" ] || { echo "missing $f"; exit 2; }; done
md5sum $DIR/base.fbin $DIR/query_test.fbin $DIR/query_tune.fbin $EXACT $REF $EDGES.off $EDGES.i32 | tee "$OUT/inputs.md5"
stage() { local s=$1; shift; echo "=== $s $(date -Is)"; { time "$@" > "$OUT/stage_$s.log" 2>&1 ; } 2> "$OUT/stage_$s.time" || { tail -30 "$OUT/stage_$s.log"; exit 1; }
          grep -vE "^\s*$" "$OUT/stage_$s.log" | tail -${TAILN:-12}; cat "$OUT/stage_$s.time"; }

# 1 exact path first: fails fast if the encoder CLI rejects the 256-column table
[ "$EXACT_PATH" = 1 ] && on code_exact && stage code_exact $A13 code $COM --work "$WORK/ex" --exact $EXACT --ds sift --ref $REF --codepack $CODEPACK

# 2 HRNN's NN-descent graph on this node (CPU, THREADS threads)
IDX0=$IDX; [ -z "$IDX" ] && IDX=$WORK/hrnn_nd_K256.idx
if [ -z "$IDX0" ] && on build; then
  BUILD=data/hrnn/build-a13-${SLURM_JOB_ID:-local}
  bash rskip/experiments/hrnn/build_cluster.sh $BUILD > "$OUT/compile.log" 2>&1 || { tail -20 "$OUT/compile.log"; exit 1; }
  stage build python rskip/experiments/hrnn/rss_time.py "$OUT/build_K256.time" ./$BUILD/hrnn_build --base $DIR/base.fbin --index_path $IDX \
    --M 16 --ef_construction 400 --K_knng 256 --nn_iters 10 --nn_sample 50 --num_threads $THREADS
  cat "$OUT/build_K256.time"; rm -rf $BUILD
fi
on extract && TAILN=4 stage extract $A13 extract $COM --idx $IDX --base $DIR/base.fbin
on radii && TAILN=12 stage radii $A13 radii $COM --exact $EXACT
on code && TAILN=6 stage code $A13 code $COM --ref $REF --codepack $CODEPACK
on heldout && TAILN=12 stage heldout $A13 heldout $COM --exact $EXACT --ref $REF --base $DIR/base.fbin --query $DIR/query_test.fbin
on edges && TAILN=3 stage edges $A13 edges $COM --exact_edges $EDGES
[ "$SIM" = 1 ] && on sim && TAILN=12 stage sim $A13 sim $COM --work "$WORK/sim" --ref $REF --exact_edges $EDGES --base $DIR/base.fbin \
  --query $DIR/query_tune.fbin --gt "$DIR/rknn_gt_tune_k{k}.bin" --nq $SIM_NQ --ks 10,100,256
if [ "$K500" = 1 ] && on k500 && [ -f $DIR/hrnn.idx ]; then
  TAILN=2 stage extract500 $A13 extract --tag sift_nd500 --out $OUT --threads $THREADS --idx $DIR/hrnn.idx --base $DIR/base.fbin
  TAILN=12 stage radii500 $A13 radii --tag sift_nd500 --out $OUT --threads $THREADS --exact $EXACT
  rm -f data/cache/rd_sift_nd500_knnI256.i32 data/cache/rd_sift_nd500_knnD2_256.f32 data/cache/sift_nd500_knn256_f64.npy
fi
[ "$KEEP" = 1 ] || rm -rf "$WORK"
ls -la data/cache/*${TAG}* | tee "$OUT/nd_files.txt"
echo "a13_sift done $(date -Is)"
