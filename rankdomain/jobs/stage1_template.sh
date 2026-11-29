#!/usr/bin/env bash
# Same-node jobs s1_<set>: one job per set, 32 CPUs, run from the repo root.
# The job script is rankdomain/same_node_job.sh (its header lists every variable). This file holds the launch lines and the
# data each set needs; it is a template: edit the variables, then run the lines by hand.
#   bash rankdomain/jobs/stage1_template.sh ship <set>     prints the rc put commands for the set's inputs (local files only)
#   bash rankdomain/jobs/stage1_template.sh launch <set>   prints the rc run line
# <set>: sift gist t2i msmarco (first batch), msong dbpedia (later batch), or the full key (t2i_holdout2, msmarco_holdout, ...).
set -euo pipefail
RC="rc"
HOST=${HOST:-cluster}
W=${W:-32}; KPD=${KPD:-256}; KREF=${KREF:-32,100,256}; HRNN_K=${HRNN_K:-50,100,256,500}
CODE_NAME=${CODE_NAME:-c2m48}; CODE_FMT=${CODE_FMT:-P1}; KH=${KH:-64}; CODE_DROP=${CODE_DROP:-1}   # export variant (same_node_job.sh header); KH 64, knot drop
declare -A KEY=([sift]=sift [gist]=gist [t2i]=t2i_holdout2 [msmarco]=msmarco_holdout [msong]=msong_holdout2 [dbpedia]=dbpedia_holdout)
declare -A MEM=([sift]=120000 [gist]=160000 [t2i]=120000 [msmarco]=160000 [msong]=160000 [dbpedia]=200000)
declare -A TIME=([sift]=08:00:00 [gist]=10:00:00 [t2i]=10:00:00 [msmarco]=08:00:00 [msong]=10:00:00 [dbpedia]=12:00:00)   # t2i/msong/dbpedia: HRNN K=500 is built in the job too
declare -A EXTRA=([sift]="" [gist]="--env M=${GIST_M:-16} --env EFC=${GIST_EFC:-200}" [t2i]="" [msmarco]="" [msong]="" [dbpedia]="")   # GIST_M / GIST_EFC: graph parameters for GIST
what=${1:-launch}; set=${2:-sift}
for a in "${!KEY[@]}"; do [ "${KEY[$a]}" = "$set" ] && set=$a; done   # full key -> short name
[ -n "${KEY[$set]:-}" ] || { echo "usage: $0 ship|launch <sift|gist|t2i|msmarco|msong|dbpedia>"; exit 2; }
key=${KEY[$set]}; case $key in sift) ds=sift-128-euclidean;; gist) ds=gist-960-euclidean;; *) ds=$key;; esac   # ds = data/hrnn dir = the job's argument
put() { if [ -f "$1" ]; then echo "$RC put $HOST $1 $1"; else echo "# MISSING locally: $1${2:+ ($2)}"; fi; }
case $what in
  ship)
    # rc put overwrites a remote file whose size differs (rc.py cmd_put): never ship a local subset over a cluster file.
    # HRNN's base: only the bases prepared locally at full size (re-splits of split_prep.py, sixth set of sixth_prep.py).
    # The local sift and gist base.fbin may be 100K subsets or absent; the job needs the 1M bases.
    case $key in
      t2i_holdout2|msong_holdout2|msmarco_holdout|dbpedia_holdout) put data/hrnn/$ds/base.fbin "the cluster copy is used";;
      *) echo "# base.fbin: cluster copy (not shipped; the local file is a subset or absent)";;
    esac
    for s in tune test; do   # split files and truth for both halves at the nine k
      put data/hrnn/$ds/query_$s.fbin
      for k in 8 10 16 32 50 100 150 200 256; do put data/hrnn/$ds/rknn_gt_${s}_k$k.bin; done
    done
    put data/cache/code_$key.npz   # the code (codepack.py); arc_export.py runs on the node (DEC=$CODE_NAME --fmt $CODE_FMT --kh $KH)
    for f in off i32; do put data/cache/rd_${key}_pdc${KPD}_W$W.$f; done   # compact tier lists (TIER=list also needs _pdc${KPD}_W512 and rd_${key}_pd${KPD}_P64.i32)
    # tables arc_export.py reads (codepack.base_table, arcdata.load)
    case $key in
      *_holdout2) put data/cache/rd_${key}_knn257.npy; put data/cache/rd_${key}_cols.npz;;
      *_holdout)  if [ -f data/cache/rd_${key}_knn256.npy ]; then put data/cache/rd_${key}_knn256.npy; else put data/cache/rd_${key}_knn257.npy; fi
                  put data/cache/rd_${key}_cols.npz
                  echo "# arcdata.load($key) also reads the raw ${key%_holdout} data set (rskip.data.load_dataset): must exist on the cluster (not shipped here)";;
      *)          put data/cache/${key}_knn256_f64.npy "arcdata.load and codepack.base_table read it"
                  echo "# arcdata.load($key) also reads data/$ds.hdf5 via rskip.data: must exist on the cluster (not shipped here)";;
    esac
    case $key in t2i_holdout2|msong_holdout2|dbpedia_holdout) echo "# no HRNN index on the cluster yet: the job builds K = $HRNN_K (TIME ${TIME[$set]})";; esac;;
  launch)
    echo "$RC run $HOST --name s1_$set --time ${TIME[$set]} --cpus 32 --mem ${MEM[$set]} --env OMP_NUM_THREADS=32 \\"
    echo "  --env QSPLIT=both --env HRNN_K=$HRNN_K --env HRNN_SERVE=1 --env HRNN_SELECT=10 --env SELECT=3 --env KREF=$KREF \\"
    echo "  --env W=$W --env KPD=$KPD --env TIER=compact --env CODE_NAME=$CODE_NAME --env CODE_FMT=$CODE_FMT --env KH=$KH --env CODE_DROP=$CODE_DROP \\"
    echo "  ${EXTRA[$set]} -- bash rankdomain/same_node_job.sh $ds"
    echo "# readout: $RC fetch <job>; python rankdomain/stage_table.py results/s1_$set/out (AG-7)";;
  *) echo "usage: $0 ship|launch <set>"; exit 2;;
esac
