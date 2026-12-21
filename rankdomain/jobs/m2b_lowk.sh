#!/usr/bin/env bash
# Queries at k = 1, 2, 4 (k below 8): Arc with the stored first seven radii (rankdomain/lowk.py, 14 B per point, arc_search --lowk)
# against HRNN, both methods on one node. rankdomain/jobs/m2a_lowk.sh with these differences:
#   LOWK=1                 the export writes lowk_<code>.bin and every arc call gets --lowk; the filter is the code (no ARC_FILTERS=col),
#                          so one run serves every k: stored radii below k = 8, the code from 8 on
#   ARC_FT=1               table decode of the tail, as in the paper's cells
#   KS = KS_TIMED = 1,2,4,8,10   k = 8 and 10 are the anchors against the known cells (code path unchanged)
#   SELECT=5, PATIENCE with 24 and 48   fixed before the run: the recall at k = 1 is a mean over few
#                          answering queries, and with three cells and patience in powers of two a selection error cost Arc a full step
#   HRNN_K=10,50,100,256,500   every index of the paper's "fastest index" plus K = 10
#   HRNN_THETA_MIN=1       theta below k allowed at every k
# Timing: the driver same_node_job.sh in place of the n2f protocol (one process per cell); the numbers go to the supplement,
# and both methods are timed in one job on one node. An n2f re-time of the selected cells is possible afterwards (CELLS_FROM).
#   rc run cluster --name m2b_<set> --time <limit> --cpus 32 --mem <MB> --env OMP_NUM_THREADS=32 \
#     -- 'bash rankdomain/jobs/m2b_lowk.sh <set>'
#   set: sift 08:00:00 120000; gist 12:00:00 160000; t2i 06:00:00 120000; msmarco 06:00:00 160000; msong 06:00:00 160000;
#   dbpedia 10:00:00 200000 (m2a_<set> took 2 h 14 min, 5 h 05 min, 24 min, 22 min, 40 min, 1 h 52 min with three indexes and four k).
# Smoke first (about 15 min): --name m2b_smoke --time 01:00:00 --mem 120000 -- 'bash rankdomain/jobs/m2b_lowk.sh smoke'; check in its
# out dir: "lowk ...: 14 B/pt" and "graph loaded from" in the arc logs, cells at k = 1, 2, 4, 8, 10 for both methods.
set -euo pipefail
declare -A DSOF=([sift]=sift-128-euclidean [gist]=gist-960-euclidean [t2i]=t2i_holdout2 [msmarco]=msmarco_holdout [msong]=msong_holdout2 [dbpedia]=dbpedia_holdout)
set=${1:?usage: m2b_lowk.sh <sift|gist|t2i|msmarco|msong|dbpedia|smoke>}; ds=${DSOF[$set]:-$set}
if [ "$set" = smoke ]; then
  ds=sift-128-euclidean-smoke; SM=data/hrnn/$ds; SRC=data/hrnn/sift-128-euclidean
  for f in base.fbin hrnn_K10.idx hrnn_K100.idx hrnn_K256.idx; do ln -sfn "$(readlink -f $SRC/$f)" $SM/$f; done   # as rankdomain/jobs/m2a_lowk.sh
  export SLE=${SLE:-8,16} SLL=${SLL:-3} PATIENCE=${PATIENCE:-0,16,64} ROUNDS=1 PASSES=1 HRNN_SELECT=2 SELECT=2 QUIET_WAIT=${QUIET_WAIT:-30}
  export KS=${KS:-1,2,4,8} KS_TIMED=${KS_TIMED:-1,2,4,8} HRNN_K=${HRNN_K:-10,100,256}   # the smoke directory has truth at k = 1, 2, 4, 8
fi
export QSPLIT=both HRNN_SERVE=1 HRNN_SELECT=${HRNN_SELECT:-10} SELECT=${SELECT:-5} KREF=100 W=64 KPD=100 TIER=compact CODE_NAME=c2m48 CODE_FMT=P1 KH=64 CODE_DROP=1
export LOWK=1 ARC_FT=1 LOCAL_CACHE=1 HRNN_THETA_MIN=${HRNN_THETA_MIN:-1}
export PATIENCE=${PATIENCE:-0,4,8,16,24,32,48,64,96,128,192,256,384}
export KS=${KS:-1,2,4,8,10} KS_TIMED=${KS_TIMED:-1,2,4,8,10} HRNN_K=${HRNN_K:-10,50,100,256,500}
export HRNN_GRID=${HRNN_GRID:-"ef=10,20,50,100,200,400,800;theta=1,2,4,8,10,20,30,50,100,200,256,300,500;m=1,3,5,10,20,30,50,100,150,200,400"}
exec bash rankdomain/same_node_job.sh "$ds"
