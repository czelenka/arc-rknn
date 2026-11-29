#!/usr/bin/env bash
# SIFT-10M. One same-node job: HRNN K = 256 (served) and K = 500 (built if it
# fits the job's memory; a failed build is recorded, not fatal: HRNN_OPTIONAL), the arc graph k_ref 100 (M 16, efC 200) with the fixed
# configuration (code c2m48 P1, exact head K_H 64, knot drop; compact tier k_pd 100, W 64), counting on the tuning half, timing on the
# test half, k in {10, 100, 256}, targets 0.95 / 0.99. The 10^7 x 257 table stays local: the arc export is built locally
# (big_prep.py export sift10m -> data/sift10m/arcin_sift10m) and shipped; the driver links it (ARCIN_FROM of
# rankdomain/same_node_job.sh).
#   bash rankdomain/jobs/p23_sift10m.sh ship      prints the rc put lines (about 9 GB, or 13 GB with BASE=fbin)
#   bash rankdomain/jobs/p23_sift10m.sh launch    prints the rc run line
#   bash rankdomain/jobs/p23_sift10m.sh run       on the node (what the rc run line executes): base.fbin from the shipped uint8 range read
#                                                 if missing (big_prep.py files, 1-2 min), md5 check of every input, then same_node_job.sh
# Budget (from s1_sift, 1M, 6 h 09 min: HRNN timed passes 14 / 29 / 52 / 59 min at K 50 / 100 / 256 / 500 with 5,000 test queries and
# 4 timed k): here 2 HRNN K and 1 k_ref, 3 counted and 3 timed k, per-query cost at 10^7 taken as 2-3x the 1M cost: HRNN builds about
# 20 min (K 256) + 40 min (K 500), arc graph 30-60 min, HRNN counting 2 x 30-40 min, arc counting about 25 min, HRNN timed about
# 110 + 130 min, arc timed about 40 min: about 8-9 h. Limit 20 h (more than 2x; RESUME_FROM covers a
# TIMEOUT in the timed stages). Memory: HRNN index at K = 500 about 67 GB (1M: 6.67 GB), K = 256 about 37 GB; the K = 256 build peaked at
# 5.8 GB on 1M (rankdomain/jobs/p010_hrnn_k256.sh) -> about 60 GB here, K = 500 about 110-120 GB. --mem 240000.
set -euo pipefail
RC="rc"
HOST=${HOST:-cluster}; DS=${DS:-sift10m}; NAME=${NAME:-p23_sift10m}   # DS=sift10m_s1m: the 10^6-row smoke key
TIME=${TIME:-36:00:00}; MEM=${MEM:-240000}; PART=${PART:-}
ENVS=(QSPLIT=both HRNN_K=256,500 HRNN_OPTIONAL=500 HRNN_SERVE=2 HRNN_SELECT=10 SELECT=3 KREF=100 KS=10,100,256 KS_TIMED=10,100,256
      TARGETS=0.95,0.99 W=64 KPD=100 TIER=compact CODE_NAME=c2m48 CODE_FMT=P1 KH=64 CODE_DROP=1 M=16 EFC=200
      ARCIN_FROM=data/sift10m/arcin_$DS OMP_NUM_THREADS=32)
MAN=data/sift10m/manifest_$DS.md5   # md5sum -c list of every input (written locally by `big_prep.py manifest sift10m`; base.fbin is checked after the rebuild)
put() { if [ -f "$1" ]; then echo "$RC put $HOST $1 $1"; else echo "# MISSING locally: $1"; fi; }
case ${1:-launch} in
  ship)
    echo "# rc put overwrites a remote file whose size differs; all paths below are new on the cluster (key sift10m)"
    if [ "${BASE:-raw}" = fbin ]; then put data/hrnn/$DS/base.fbin   # 5.12 GB
    else put data/sift10m/raw/base.10M.u8bin; echo "# base.fbin (5.12 GB) is rebuilt on the node from the 1.28 GB range read (run mode), md5-checked"; fi
    for f in query_tune.fbin query_test.fbin qid_tune.npy qid_test.npy; do put data/hrnn/$DS/$f; done
    for s in tune test; do for k in 10 100 256; do put data/hrnn/$DS/rknn_gt_${s}_k$k.bin; done; done
    for f in off i32; do put data/cache/rd_${DS}_pdc100_W64.$f; done
    for f in data/sift10m/arcin_$DS/*; do put "$f"; done
    put $MAN
    echo "# not shipped: data/cache/rd_sift10m_knn257.npy (20.6 GB), rd_sift10m_knnI256.i32, code_sift10m.npz (local inputs of the export and edges)";;
  launch)
    e=; for v in "${ENVS[@]}"; do e="$e --env $v"; done
    echo "$RC run $HOST --name $NAME --time $TIME --cpus 32 --mem $MEM${PART:+ --partition $PART}$e -- bash rankdomain/jobs/p23_sift10m.sh run"
    echo "# before launch: apply review/agents/AG-9_driver.diff to rankdomain/same_node_job.sh (ARCIN_FROM, HRNN_OPTIONAL) and commit/push the rev"
    echo "# readout: $RC fetch $NAME; python rankdomain/stage1_table.py results/$NAME/out; python rankdomain/check_timing.py results/$NAME/out";;
  run)
    D=data/hrnn/$DS
    if [ ! -f $D/base.fbin ]; then python rankdomain/big_prep.py files $DS; fi   # from data/sift10m/raw (uint8 range read), queries already shipped are kept
    if [ -f data/sift10m/raw/base.10M.u8bin ]; then md5sum -c --quiet $MAN; else grep -v " data/sift10m/raw/" $MAN | md5sum -c --quiet; fi || { echo "input md5 mismatch"; exit 2; }
    echo "inputs ok ($(wc -l < $MAN) files)"
    for v in "${ENVS[@]}"; do export "$v"; done
    [ -n "${DRY:-}" ] && { echo "DRY: bash rankdomain/same_node_job.sh $DS"; env | grep -E "^(HRNN_|ARCIN_FROM|KREF|KS|TARGETS|CODE_|KPD|W=)" | sort; exit 0; }
    exec bash rankdomain/same_node_job.sh $DS;;
  *) echo "usage: $0 ship|launch|run"; exit 2;;
esac
