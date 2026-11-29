#!/usr/bin/env bash
# Launch lines of the baseline jobs: one job per set, 32 CPUs; run from the repo root.
#   bash rankdomain/jobs/p22_template.sh launch <set>   prints the rc run line      bash rankdomain/jobs/p22_template.sh ship <set>   prints rc put lines for missing inputs
#   bash rankdomain/jobs/p22_template.sh all            prints every launch line
# <set>: sift gist t2i msmarco msong dbpedia (or the full key). Job script: rankdomain/baselines_job.sh (header lists the variables).
# TIME = sum of the caps + builds + loads/gates + margin ([I] = estimate; the per-cell budget is CAP_MIN = 30 min per (set, method, k)):
#   no-HAMG sets: 2 methods x 2 k x 30 min = 2:00 caps; knn_build M16 efC400 with 32 threads [I] 0:15 (t2i) / 0:40 (gist, msmarco) / 1:00 (dbpedia); compile 0:05; index loads
#   (13 cells x 4 grids) + two gates + md5 0:30; margin 0:30-0:45.
#   HAMG sets (sift, msong): + 2 x 30 min caps = 3:00; hamg_build is killed after HAMG_BUILD_CAP_H = 4 h (build time measured on 100K points); load of the
#   33 GB index per k (a few minutes); knn_build 0:10-0:15; margin 0:45 -> 9 h.
# MEM (MB): HAMG sets 120000 (33 GB index in RAM during build and search plus page cache); others 64000 (dbpedia: 6 GB base + 6.5 GB graph + page cache 96000).
# Disk: HAMG index about 33 GB per set under data/hrnn/<ds> (KEEP_HAMG=0 deletes it); HNSW index 0.7-6.6 GB.
set -euo pipefail
RC="rc"; HOST=${HOST:-cluster}
declare -A KEY=([sift]=sift-128-euclidean [gist]=gist-960-euclidean [t2i]=t2i_holdout2 [msmarco]=msmarco_holdout [msong]=msong_holdout2 [dbpedia]=dbpedia_holdout)
declare -A TIME=([sift]=09:00:00 [gist]=04:00:00 [t2i]=03:30:00 [msmarco]=04:00:00 [msong]=09:00:00 [dbpedia]=04:30:00)
declare -A MEM=([sift]=120000 [gist]=64000 [t2i]=64000 [msmarco]=64000 [msong]=120000 [dbpedia]=96000)
launch() { echo "$RC run $HOST --name p22_$1 --time ${TIME[$1]} --cpus 32 --mem ${MEM[$1]} -- bash rankdomain/baselines_job.sh ${KEY[$1]}"; }
ship() {  # inputs are those of the same-node jobs; only what the baselines read
  local ds=${KEY[$1]}; for f in base.fbin query_test.fbin rknn_gt_test_k10.bin rknn_gt_test_k100.bin; do
    [ -f data/hrnn/$ds/$f ] && echo "# $RC put $HOST data/hrnn/$ds/$f data/hrnn/$ds/$f   (only if the cluster lacks it; base.fbin of sift/gist: cluster copy)" || echo "# MISSING locally: data/hrnn/$ds/$f"; done; }
what=${1:-all}; set=${2:-}
for a in "${!KEY[@]}"; do [ "${KEY[$a]}" = "$set" ] && set=$a; done
case $what in
  launch) launch $set;; ship) ship $set;;
  all) for s in sift msong gist t2i msmarco dbpedia; do launch $s; done;;
  *) echo "usage: $0 launch|ship <set> | all"; exit 2;;
esac
