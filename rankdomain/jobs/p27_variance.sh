#!/usr/bin/env bash
# Build-to-build variance on SIFT: the compact-tier cells of the s1 job (k_ref 100) re-timed on three arc graphs in one
# job on one node: seed 1 (the s1 graph from the cache), seeds 2 and 3 (new builds). Counting is copied from the s1 run
# (RESUME_FROM), HRNN is not re-timed (HRNN=0). One driver run per seed, outputs in $RC_RUN_DIR/s<seed>/out.
#   rc run cluster --name p27_sift --time 04:00:00 --cpus 32 --mem 120000 --env OMP_NUM_THREADS=32 -- 'bash rankdomain/jobs/p27_variance.sh'
set -euo pipefail
# DS and S1_OUT select the set, e.g. DS=gist-960-euclidean S1_OUT=<runs>/s1_gist_resume/out.
BASE=${RC_RUN_DIR:?}; S1=${S1_OUT:-/cluster/arc-rknn/runs/s1_sift/out}; DS=${DS:-sift-128-euclidean}
export QSPLIT=both KREF=100 W=64 KPD=100 TIER=compact HRNN=0 SELECT=3 CODE_NAME=c2m48 CODE_FMT=P1 KH=64 CODE_DROP=1 RESUME_FROM=$S1
for s in ${SEEDS:-1 2 3}; do
  RC_RUN_DIR=$BASE/s$s SEED=$s bash rankdomain/same_node_job.sh $DS
done
mkdir -p "$BASE/out"; for s in ${SEEDS:-1 2 3}; do cp -r "$BASE/s$s/out" "$BASE/out/s$s"; done   # rc fetch brings back $RC_RUN_DIR/out
echo "p27 done"
