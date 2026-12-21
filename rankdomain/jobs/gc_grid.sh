#!/usr/bin/env bash
# Grid check: the comparison with both tuning grids refined. This is the source job of the re-time:
# rankdomain/same_node_job.sh in the settings of the first batch of jobs, s1_<set> (compact tier,
# k_ref 100, W 64, k_pd 100, M 16, code c2m48 with the table decode), counting on the tuning half over the finer grids, selection,
# timed runs on the test half, both methods on one node. The paper's cells come afterwards from an n2f job on the cells selected here
# (rankdomain/jobs/n2f_cells.py with these jobs as the source), as the cells with the paper's grids came from the jobs s1_<set>.
# Grids (the paper's in brackets):
#   HRNN theta   10 12 15 18 22 26 30 36 43 50 60 70 85 100 120 150 175 200 225 256 300 350 400 450 500, steps of about 1.2
#                [10 20 30 50 100 200 256 300 500], and from half of k on (HRNN_THETA_FRAC=0.5) [from k on]
#   HRNN m       1 2 3 5 7 10 15 20 30 40 50 70 100 150 200 300 400, steps of at most 1.5 [1 3 5 10 20 30 50 100 150 200]
#   HRNN ef      10 20 50 100 200 400 800 [the same]
#   HRNN index   K = 50, 100, 256, 500 on every set [256 and 500 everywhere, 100 on three sets, 50 on one]
#   Arc patience 0 4 6 8 12 16 24 32 48 64 96 128 192 256 384 [0 4 8 16 32 64 96 128 192 256 384]; beam and seeds as before
#   cells timed  Arc 5 per family, k and target [3]; HRNN 10 per index, k and target [10]
# k = 10, 50, 100, 256 (the s1 group of the paper); k = 500 and SIFT-10M have their own source jobs and are not covered here.
#   rc run cluster --name gc_<set> --time <limit> --cpus 32 --mem <MB> --env OMP_NUM_THREADS=32 \
#     -- 'bash rankdomain/jobs/gc_grid.sh <set>'
#   set: sift 1-00:00:00 120000; gist 2-00:00:00 160000; t2i 12:00:00 120000; msmarco 12:00:00 160000; msong 16:00:00 160000;
#   dbpedia 1-12:00:00 200000. Estimates from m2b_<set> (HRNN's counting 2 h 12 min on sift and 4 h 04 min on gist with a third of
#   the cells per index and k): sift about 10 h, gist about 26 h. A job that runs into its limit in the timed stages is resumed with
#   --env RESUME_FROM=<its out dir> and a new name (counting and selection are reused).
set -euo pipefail
declare -A DSOF=([sift]=sift-128-euclidean [gist]=gist-960-euclidean [t2i]=t2i_holdout2 [msmarco]=msmarco_holdout [msong]=msong_holdout2 [dbpedia]=dbpedia_holdout)
set=${1:?usage: gc_grid.sh <sift|gist|t2i|msmarco|msong|dbpedia>}; ds=${DSOF[$set]:?unknown set}
export QSPLIT=both HRNN_SERVE=1 HRNN_SELECT=${HRNN_SELECT:-10} SELECT=${SELECT:-5} KREF=100 W=64 KPD=100 TIER=compact CODE_NAME=c2m48 CODE_FMT=P1 KH=64 CODE_DROP=1
export ARC_FT=1 LOCAL_CACHE=1 HRNN_THETA_FRAC=${HRNN_THETA_FRAC:-0.5}
export PATIENCE=${PATIENCE:-0,4,6,8,12,16,24,32,48,64,96,128,192,256,384}
export KS=${KS:-10,50,100,256} KS_TIMED=${KS_TIMED:-10,50,100,256} HRNN_K=${HRNN_K:-50,100,256,500}
export HRNN_GRID=${HRNN_GRID:-"ef=10,20,50,100,200,400,800;theta=10,12,15,18,22,26,30,36,43,50,60,70,85,100,120,150,175,200,225,256,300,350,400,450,500;m=1,2,3,5,7,10,15,20,30,40,50,70,100,150,200,300,400"}
exec bash rankdomain/same_node_job.sh "$ds"
