#!/usr/bin/env bash
# HRNN at K = 256 on SIFT, counting pass on the tuning half at k = 256 with the grid
# ef {10,20,50,100,200,400,800}, Theta {256}, m {1,3,5,10,20,30,50,100,150,200}; 16 threads; an informative row
# (HRNN's distance computations against the compact tier's). Untimed: no quiet-node gate, no numactl.
# Inputs (under the repo root): data/hrnn/sift-128-euclidean/{base.fbin, query_tune.fbin, rknn_gt_tune_k256.bin},
# rskip/third_party/hrnn (the binaries are built on the node by build_cluster.sh). Runs as an untimed CPU job
# or on a local machine (nice, 12 threads: THREADS=12):
#   rc run cluster --name p010_hrnn_k256 --time 03:00:00 --cpus 16 --mem 64000 \
#     --env OMP_NUM_THREADS=16 -- bash rankdomain/jobs/p010_hrnn_k256.sh
#   THREADS=12 nice bash rankdomain/jobs/p010_hrnn_k256.sh
# Output: $OUT/hrnn_count_K256.csv (one line per cell: ndc, ndc_nav, ndc_verify, candidates, macro recall and precision),
# $OUT/hrnn_count_K256_k256_pqc.bin + _cells.csv (per-query records), $OUT/hrnn_res_K256_k256/ (returned ids), build_K256.time.
set -euo pipefail
export PYTHONUNBUFFERED=1
DS=sift-128-euclidean; DIR=data/hrnn/$DS; K=256; k=256
OUT=${RC_RUN_DIR:-rankdomain}/out; mkdir -p "$OUT"
BUILD=data/hrnn/build-p010-${SLURM_JOB_ID:-local}
THREADS=${THREADS:-${SLURM_CPUS_PER_TASK:-16}}
EF=${EF:-10,20,50,100,200,400,800}; THETA=${THETA:-256}; MS=${MS:-1,3,5,10,20,30,50,100,150,200}
for f in $DIR/base.fbin $DIR/query_tune.fbin $DIR/rknn_gt_tune_k$k.bin; do [ -f $f ] || { echo "missing $f"; exit 2; }; done
{ echo "# p010 $(date -Is) on $(hostname)"; for v in DS K k THREADS EF THETA MS RC_RUN_DIR SLURM_JOB_ID; do echo "$v=${!v:-}"; done; } > "$OUT/p010.env"
bash rskip/experiments/hrnn/build_cluster.sh $BUILD
[ -f $DIR/hrnn_K$K.idx ] || python rskip/experiments/hrnn/rss_time.py "$OUT/build_K$K.time" ./$BUILD/hrnn_build --base $DIR/base.fbin --index_path $DIR/hrnn_K$K.idx \
    --M 16 --ef_construction 400 --K_knng $K --nn_iters 10 --nn_sample 50 --num_threads $THREADS
stat -c '%s %n' $DIR/hrnn_K$K.idx | tee "$OUT/index_bytes.txt"
md5sum $DIR/base.fbin $DIR/query_tune.fbin $DIR/rknn_gt_tune_k$k.bin | tee "$OUT/inputs.md5"
rm -f "$OUT/hrnn_count_K${K}.csv"
./$BUILD/hrnn_search --index_path $DIR/hrnn_K$K.idx --query $DIR/query_tune.fbin --gt "$DIR/rknn_gt_tune_k{k}.bin" --k $k --ef_grid $EF --K_prime_grid $THETA --m $MS \
  --count --threads $THREADS --out_csv "$OUT/hrnn_count_K$K.csv" --pq "$OUT/hrnn_count_K${K}_k$k" --dump_results "$OUT/hrnn_res_K${K}_k$k" | tee "$OUT/hrnn_count_K${K}_k$k.log"
python rankdomain/jobs/select_cells.py "$OUT/hrnn_count_K$K.csv" "$OUT/hrnn_cells_K$K.txt" --select 3 --ks $k --targets 0.9,0.95,0.98,0.99,0.995 | tee "$OUT/hrnn_select_K$K.txt"
echo "p010 done"
