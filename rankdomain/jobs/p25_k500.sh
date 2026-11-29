#!/usr/bin/env bash
# k = 500 spot check: one same-node job per set (SIFT, MSMARCO) through the
# driver rankdomain/same_node_job.sh with these settings: HRNN K = 500 only (the published setting, hrnn.idx),
# counting at k in {10, 100, 256, 500}, timing at k = 500 for targets 0.95 / 0.99, compact tier (W 64, k_pd 100) on the arc graph
# k_ref = 100 with the k_max = 500 code c2m48k500 (P1, K_H 64, knot drop; 82 B row) read from the K = 512 table (KTAB=512).
# This file prints the lines.
#   bash rankdomain/jobs/p25_k500.sh ship sift|msmarco|gist rc put lines for the files this check adds or changes
#   bash rankdomain/jobs/p25_k500.sh launch sift|msmarco|gist  the rc run line
# The code (codepack.py KTAB / c2m48k500, arc_export.py, arc_search.cpp selfcheck range) must be committed and pushed first.
# gist added (K = 512 table, truth k = 500, c2m48k500 in code_gist.npz from rankdomain/jobs/p25_prep.py / codepack.py).
# The launch line takes JOBNAME, HRNN_SERVE, KS, TARGETS from the environment (defaults: the values above), e.g. the re-time p4m2_gist:
#   JOBNAME=p4m2_gist HRNN_SERVE=1 KS=500 TARGETS=0.9,0.95,0.98,0.99 bash rankdomain/jobs/p25_k500.sh launch gist
set -euo pipefail
RC="rc"
HOST=${HOST:-cluster}
declare -A KEY=([sift]=sift [msmarco]=msmarco_holdout [gist]=gist)
declare -A DS=([sift]=sift-128-euclidean [msmarco]=msmarco_holdout [gist]=gist-960-euclidean)
# Time estimate from the s1 jobs (results/s1_*/out/exit_codes.txt): SIFT HRNN K 500 count 41 min for nine k, arc count 25 min per graph for nine k,
# HRNN K 500 timed pass 59 min for 4 k x 5 targets x 10 cells x 3 passes, arc timed 17 min; MSMARCO 14 / 8 / 5 / 2 min. This check counts
# four k on one HRNN index and one graph and times one k x 2 targets: SIFT about 1-1.5 h, MSMARCO about 45 min, plus the quiet-node
# wait (up to 10 min) and the binaries (3 min).
# gist (KS=500, KS_TIMED=500, four targets): s1 jobs (results/s1_gist{,_resume}/out/exit_codes.txt) HRNN K 500 count
# 165 min for nine k (k = 256: 12 min), arc build 4 min, arc count 25 min for nine k, HRNN K 500 timed 157 min for about 200 cells
# (0.78 min per cell), arc timed 16 min; p25_sift / s1_sift ratios at k = 500 (count 0.44 x the k = 256 count, HRNN timed
# 2.5 x and arc timed 2.7 x the per-cell mean, arc count 3 x the per-k mean) give: wait + binaries 13, HRNN count 5-12, export 2,
# arc build 4, arc count 10, HRNN timed about 40 cells x 0.78 x 2.5 = 78, arc timed 12 cells x 0.27 x 2.7 = 9, sentinel 1: about
# 2.2 h; limit 5 h. Memory as s1_gist (160 GB).
declare -A MEM=([sift]=120000 [msmarco]=160000 [gist]=160000)
declare -A TIME=([sift]=03:00:00 [msmarco]=02:30:00 [gist]=05:00:00)
what=${1:-launch}; set=${2:-sift}
[ -n "${KEY[$set]:-}" ] || { echo "usage: $0 ship|launch <sift|msmarco|gist>"; exit 2; }
key=${KEY[$set]}; ds=${DS[$set]}
JOBNAME=${JOBNAME:-p25_$set}; HS=${HRNN_SERVE:-2}; KSL=${KS:-10,100,256,500}; TG=${TARGETS:-0.95,0.99}   # overridable; defaults of the k = 500 check
put() { if [ -f "$1" ]; then echo "$RC put $HOST $1 $1"; else echo "# MISSING locally: $1"; fi; }
case $what in
  ship)
    for s in tune test; do put data/hrnn/$ds/rknn_gt_${s}_k500.bin; done   # truth at k = 500 (p25_prep.py)
    put data/cache/code_$key.npz   # changed: the c2m48k500 keys were added (rc put overwrites when the size differs)
    put data/cache/rd_${key}_knn512.npy   # 4.1 GB: arc_export.py on the node reads r_500 (col_k500.bin) and r_100 (k_ref) from it (KTAB=512)
    echo "# on the cluster already (Stage 1): base.fbin, query_{tune,test}.fbin, rknn_gt_{tune,test}_k{10,100,256}.bin, rd_${key}_pdc100_W64.*, hrnn.idx (K = 500)"
    [ $set = gist ] && echo "# gist also needs data/cache/gist_knn256_f64.npy on the node (arcdata.load opens it; Stage 1 used it, so it is there)"; true;;
  launch)
    echo "$RC run $HOST --name $JOBNAME --time ${TIME[$set]} --cpus 32 --mem ${MEM[$set]} --env OMP_NUM_THREADS=32 \\"
    echo "  --env QSPLIT=both --env HRNN_K=500 --env HRNN_SERVE=$HS --env HRNN_SELECT=10 --env SELECT=3 --env KREF=100 \\"
    echo "  --env KS=$KSL --env KS_TIMED=500 --env TARGETS=$TG --env W=64 --env KPD=100 --env TIER=compact \\"
    echo "  --env CODE_NAME=c2m48k500 --env CODE_FMT=P1 --env KH=64 --env CODE_DROP=1 --env KTAB=512 -- bash rankdomain/same_node_job.sh $ds"
    echo "# readout: $RC fetch $JOBNAME; python rankdomain/stage1_table.py --job $JOBNAME";;
  *) echo "usage: $0 ship|launch <sift|msmarco|gist>"; exit 2;;
esac
