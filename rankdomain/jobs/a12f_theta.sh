#!/usr/bin/env bash
# HRNN with rank thresholds theta just below k, on a finer grid. The jobs a12_<set> (theta from the paper's grid 10, 20, 30, 50,
# 100, 200, 256, 300, 500, any theta allowed) found a gain
# for HRNN in 2 of 60 combinations, both at k = 256 with theta = 200, the one grid value just below k.
# This job bounds the effect: HRNN only (CPP=0), its two fastest indexes K = 256 and 500, k = 100, 256 (and 500
# where the truth exists and the paper has cells: sift, msmarco), theta at 0.6, 0.7, 0.8, 0.9 of each k next to the paper's values
# from k on; ef and m as in the paper's grid; 20 timed cells per index, k and target.
#   rc run cluster --name a12f_<set> --time <limit> --cpus 32 --mem <MB> --env OMP_NUM_THREADS=32 \
#     -- 'bash rankdomain/jobs/a12f_theta.sh <set>'
#   set: sift 08:00:00 120000; gist 12:00:00 160000; t2i 04:00:00 120000; msmarco 04:00:00 160000; msong 04:00:00 160000;
#   dbpedia 08:00:00 200000 (a12_<set>: 4 h 14 min, over 10 h, 39 min, 35 min, 1 h 09 min, 3 h 00 min).
# Readout: python rankdomain/a12_theta.py results/a12f_<set>/out ...   (writes rankdomain/out/a12_theta.md; pass every dir wanted)
set -euo pipefail
declare -A DSOF=([sift]=sift-128-euclidean [gist]=gist-960-euclidean [t2i]=t2i_holdout2 [msmarco]=msmarco_holdout [msong]=msong_holdout2 [dbpedia]=dbpedia_holdout)
set=${1:?usage: a12f_theta.sh <sift|gist|t2i|msmarco|msong|dbpedia>}; ds=${DSOF[$set]:?unknown set}
case $set in sift|msmarco) ks=100,256,500;; *) ks=100,256;; esac   # k = 500: ground truth exists for sift, gist, msmarco; gist left out (its ratios at k = 500 are 2.6 to 3.1, and the job is the longest)
export CPP=0 QSPLIT=both HRNN_SERVE=1 HRNN_SELECT=${HRNN_SELECT:-20} TARGETS=${TARGETS:-0.9,0.95,0.98,0.99}
export KS=${KS:-$ks} KS_TIMED=${KS_TIMED:-$ks} HRNN_K=${HRNN_K:-256,500} HRNN_THETA_MIN=${HRNN_THETA_MIN:-60}
export HRNN_GRID=${HRNN_GRID:-"ef=10,20,50,100,200,400,800;theta=60,70,80,90,100,150,175,200,225,256,300,350,400,450,500;m=1,3,5,10,20,30,50,100,150,200"}
exec bash rankdomain/same_node_job.sh "$ds"
