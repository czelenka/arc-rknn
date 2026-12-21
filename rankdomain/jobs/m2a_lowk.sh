#!/usr/bin/env bash
# Queries at k = 1, 2, 4 with exact radii, Arc and HRNN: does the search work at k below 8. One job per set with
# rankdomain/same_node_job.sh in the settings of the jobs s1_<set> (compact tier, k_ref 100, W 64, k_pd 100, M 16, their grids), both
# methods on one node: counting on the tuning half, selection, timed runs on the test half. Differences to s1_<set>:
#   KS = KS_TIMED = 1,2,4,8      k = 8 is the anchor against the known cells
#   ARC_FILTERS=col              membership from the exact r_k (col_k<k>.bin, one float64 per candidate from a separate array, the
#                                access pattern of a side array of stored radii); the code has no value below k = 8. The blocks hold the
#                                rows of c2m48 as in every other run (arc_search --rows), so the graph cache of the set is loaded.
#   LOCAL_CACHE=1                job-local copy of the graph cache; the job stops if it was not loaded
#   HRNN_K=10,100,256            existing indexes, none built here; K = 10 is HRNN's smallest index that serves k <= 8
#   HRNN_GRID                    theta extended downwards by 1,2,4,8 (the driver keeps k <= theta <= K), ef as in s1_<set>, m as in
#                                s1_<set> plus 400, the largest value of HRNN's published grid (PVLDB 20(4))
# Needs: data/hrnn/<ds>/rknn_gt_{tune,test}_k{1,2,4}.bin (rankdomain/w16_truth.py <set> 1,2,4 both), the inputs of the job
# s1_<set> (rankdomain/jobs/stage1_template.sh ship <set>) and data/cache/arcidx_<short>_arc_kref100_dec_M16_efC200_c2m48_P1_KH64_drop.idx.
#   rc run cluster --name m2a_<set> --time <limit> --cpus 32 --mem <MB> --env OMP_NUM_THREADS=32 \
#     -- 'bash rankdomain/jobs/m2a_lowk.sh <set>'
#   set: sift 06:00:00 120000; gist 08:00:00 160000; t2i 06:00:00 120000; msmarco 06:00:00 160000; msong 06:00:00 160000;
#   dbpedia 08:00:00 200000 (memory as rankdomain/jobs/stage1_template.sh; limits until a first run gives the times).
# Smoke (run before the six jobs; about 15 min): the same path on the 200-query directory data/hrnn/sift-128-euclidean-smoke (truth at
# k = 1, 2, 4, 8 from rankdomain/jobs/p09_smoke_prep.py 200 1,2,4,8), small arc grid, one pass, one round, HRNN's full grid:
#   rc run cluster --name m2a_smoke --time 01:00:00 --cpus 32 --mem 120000 --env OMP_NUM_THREADS=32 \
#     -- 'bash rankdomain/jobs/m2a_lowk.sh smoke'
# Env passed on: every variable of same_node_job.sh that is not set here (e.g. HRNN=0, CPP=0, RESUME_FROM, QUIET_WAIT), and KS,
# KS_TIMED, HRNN_K, HRNN_GRID, which only have other defaults here.
set -euo pipefail
declare -A DSOF=([sift]=sift-128-euclidean [gist]=gist-960-euclidean [t2i]=t2i_holdout2 [msmarco]=msmarco_holdout [msong]=msong_holdout2 [dbpedia]=dbpedia_holdout)
set=${1:?usage: m2a_lowk.sh <sift|gist|t2i|msmarco|msong|dbpedia|smoke>}; ds=${DSOF[$set]:-$set}
if [ "$set" = smoke ]; then
  ds=sift-128-euclidean-smoke; SM=data/hrnn/$ds; SRC=data/hrnn/sift-128-euclidean
  for f in base.fbin hrnn_K10.idx hrnn_K100.idx hrnn_K256.idx; do ln -sfn "$(readlink -f $SRC/$f)" $SM/$f; done   # as rankdomain/jobs/d12_smoke.sh
  export SLE=${SLE:-8,16} SLL=${SLL:-3} PATIENCE=${PATIENCE:-0,16,64} ROUNDS=1 PASSES=1 HRNN_SELECT=2 SELECT=2 QUIET_WAIT=${QUIET_WAIT:-30}
fi
export QSPLIT=both HRNN_SERVE=1 HRNN_SELECT=${HRNN_SELECT:-10} SELECT=${SELECT:-3} KREF=100 W=64 KPD=100 TIER=compact CODE_NAME=c2m48 CODE_FMT=P1 KH=64 CODE_DROP=1
export ARC_FILTERS=col LOCAL_CACHE=1
export KS=${KS:-1,2,4,8} KS_TIMED=${KS_TIMED:-1,2,4,8} HRNN_K=${HRNN_K:-10,100,256}
export HRNN_GRID=${HRNN_GRID:-"ef=10,20,50,100,200,400,800;theta=1,2,4,8,10,20,30,50,100,200,256;m=1,3,5,10,20,30,50,100,150,200,400"}
exec bash rankdomain/same_node_job.sh "$ds"
