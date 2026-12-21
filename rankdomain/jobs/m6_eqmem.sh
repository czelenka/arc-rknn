#!/usr/bin/env bash
# HRNN at equal memory (small K, shortened reverse lists): HRNN at Arc's memory and HRNN at its published
# default K = 100, against Arc, both methods on one node. One job per set with rankdomain/same_node_job.sh in the settings of
# the jobs s1_<set> (compact tier, k_ref 100, W 64, k_pd 100, M 16, code c2m48 with the table decode): counting on the tuning half,
# selection, timed runs on the test half. Differences to s1_<set>:
#   HRNN_K=32,50,100,256   K = 32: 140 + 8 * 32 + 8 = 404 B per point, the size of Arc's structure (388 to 470), serves k <= 32;
#                          built here. K = 50 and 100 with the lists cut at rank theta are the form of
#                          HRNN's own equal-memory experiment (PVLDB 20(4), Exp-5: K = 100, theta = 50 or 10): 140 + 4 K + 4 theta + 8,
#                          388 B at K = 50, theta = 10 and 588 B at K = 100, theta = 10; read from the cells with theta up to the cut
#                          (with theta = 10 allowed at every k, see HRNN_THETA_MIN). K = 100 at k = 10, 50, 100 is HRNN
#                          at its published default. K = 256 is the anchor against the known cells.
#   KS = KS_TIMED = 10,32,50,100
#   HRNN_GRID              theta with 32 added; m with 400, the largest value of HRNN's published grid
#   HRNN_THETA_MIN=10      theta from 10 at every k (same_node_job.sh keeps k <= theta <= K without it). HRNN's published grid is
#                          theta in {10, 50, 100} at every k up to 90, so it uses theta below k. The count
#                          files answer whether a cell with theta below k reaches a target with fewer distance computations.
#   ARC_FT=1, LOCAL_CACHE=1
# HRNN is the vendored build, as in every timed number of the paper.
#   rc run cluster --name m6_<set> --time <limit> --cpus 32 --mem <MB> --env OMP_NUM_THREADS=32 \
#     -- 'bash rankdomain/jobs/m6_eqmem.sh <set>'
#   set: sift 08:00:00 120000; gist 12:00:00 160000; msmarco 08:00:00 160000; msong 10:00:00 160000 (limits of s1_<set>; the jobs
#   m2a_<set> with three indexes and four small k took 2 h 14 min, 5 h 05 min, 22 min and 40 min).
# Env passed on: every variable of same_node_job.sh that is not set here, and KS, KS_TIMED, HRNN_K, HRNN_GRID.
set -euo pipefail
declare -A DSOF=([sift]=sift-128-euclidean [gist]=gist-960-euclidean [t2i]=t2i_holdout2 [msmarco]=msmarco_holdout [msong]=msong_holdout2 [dbpedia]=dbpedia_holdout)
set=${1:?usage: m6_eqmem.sh <sift|gist|t2i|msmarco|msong|dbpedia>}; ds=${DSOF[$set]:?unknown set}
export QSPLIT=both HRNN_SERVE=1 HRNN_SELECT=${HRNN_SELECT:-10} SELECT=${SELECT:-3} KREF=100 W=64 KPD=100 TIER=compact CODE_NAME=c2m48 CODE_FMT=P1 KH=64 CODE_DROP=1
export ARC_FT=1 LOCAL_CACHE=1 HRNN_THETA_MIN=${HRNN_THETA_MIN:-10}
export KS=${KS:-10,32,50,100} KS_TIMED=${KS_TIMED:-10,32,50,100} HRNN_K=${HRNN_K:-32,50,100,256}
export HRNN_GRID=${HRNN_GRID:-"ef=10,20,50,100,200,400,800;theta=10,20,30,32,50,100,200,256;m=1,3,5,10,20,30,50,100,150,200,400"}
exec bash rankdomain/same_node_job.sh "$ds"
