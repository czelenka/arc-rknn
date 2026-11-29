#!/usr/bin/env bash
# Smoke run of the options ARC_FT (table decode of the tail in the timed arc calls) and LOCAL_CACHE (job-local graph-cache copy, load check) of
# rankdomain/same_node_job.sh and rankdomain/jobs/p33_throughput.sh, on the 200-query SIFT smoke directory with the shared SIFT graph cache.
# Part 1: same_node_job.sh, all three tiers, no HRNN, small grids, one round. Part 2: p33_throughput.sh SMOKE=1, T 1 / 4.
# Checks afterwards: every arc log says "graph loaded from <job-local copy>", the timed jsons record fast_tail 1, the shared
# cache files are unchanged (md5 before / after in out/cache_md5.txt).
#   rc run cluster --name d12_smoke --time 01:00:00 --cpus 32 --mem 120000 --env OMP_NUM_THREADS=32 -- 'bash rankdomain/jobs/d12_smoke.sh'
set -euo pipefail
BASE=${RC_RUN_DIR:?}; mkdir -p "$BASE/out"
SM=data/hrnn/sift-128-euclidean-smoke; SRC=data/hrnn/sift-128-euclidean
for f in base.fbin hrnn_K50.idx hrnn_K256.idx; do ln -sfn "$(readlink -f $SRC/$f)" $SM/$f; done   # re-linked: the earlier links pointed into a pruned rev
ls -laL $SM
C=data/cache/arcidx_sift_arc_kref100_dec_M16_efC200_c2m48_P1_KH64_drop.idx
md5sum $C $C.sum | sed 's/^/before /' > "$BASE/out/cache_md5.txt"
( export RC_RUN_DIR=$BASE/sn QSPLIT=both HRNN=0 KREF=100 KS=10,256 KS_TIMED=10,256 ROUNDS=1 PASSES=1 SLE=8 SLL=3 PATIENCE=0,16 W=64 KPD=100 \
         TIER=compact,list,graph SELECT=2 ARC_FT=1 LOCAL_CACHE=1 QUIET_WAIT=30
  bash rankdomain/same_node_job.sh sift-128-euclidean-smoke )
( export RC_RUN_DIR=$BASE/tp SMOKE=1 REF=1 THREADS=1,4 PASSES=1 TP_MIN_MS=300 QUIET_WAIT=6 ARC_FT=1 LOCAL_CACHE=1
  bash rankdomain/jobs/p33_throughput.sh run sift )
md5sum $C $C.sum | sed 's/^/after /' >> "$BASE/out/cache_md5.txt"
cp -r "$BASE/sn/out" "$BASE/out/sn"; cp -r "$BASE/tp/out" "$BASE/out/tp"
grep -H "graph loaded from" "$BASE"/out/sn/arc_*.log "$BASE"/out/tp/arc_*.log | sed 's/(.*//' > "$BASE/out/loaded.txt" || true
cat "$BASE/out/cache_md5.txt" "$BASE/out/loaded.txt"
echo "d12 smoke done"
