#!/usr/bin/env bash
# Brute-force RkNN baseline: linear scan with stored exact k-distances, all six 1M sets on one node (32 CPUs booked so that the node is quiet), single
# thread, CPU 0 / NUMA node 0 as rankdomain/baselines_job.sh. Exact by construction; its memory is 4 bytes per point and supported k.
# Per set: untimed float32 columns r_k^2 (rankdomain/jobs/bf_prep.py), quiet-node gate, then rankdomain/jobs/bf_scan.cpp on the first NQ test
# queries at every k of KS, PASSES passes (the time is the lowest pass mean, the statistic of arc_search).
# Launch:
#   rc run cluster --name bf_scan --time 03:00:00 --cpus 32 --mem 32000 -- bash rankdomain/jobs/bf_job.sh
# Environment: SETS [all six]  KS [10,100,256]  NQ [200]  PASSES [3]  QUIET_MAX [0.5]  QUIET_WAIT [60]
# Output in $RC_RUN_DIR/out: bf_scan.csv (label = <set>_k<k>), bf_<set>_k<k>.log, prep_<set>.log, node.txt, node_load.txt, inputs.md5, exit_codes.txt
set -euo pipefail
OUT=${RC_RUN_DIR:-rankdomain}/out; mkdir -p "$OUT"
SCR=${TMPDIR:-/tmp}/bf_${SLURM_JOB_ID:-local}; mkdir -p "$SCR"
SETS=${SETS:-sift-128-euclidean:sift_knn512 gist-960-euclidean:gist_knn512 t2i_holdout2:t2i_holdout2_knn257 msmarco_holdout:msmarco_holdout_knn512 msong_holdout2:msong_holdout2_knn257 dbpedia_holdout:dbpedia_holdout_knn257}
KS=${KS:-10,100,256}; NQ=${NQ:-200}; PASSES=${PASSES:-3}; QUIET_MAX=${QUIET_MAX:-0.5}
echo "node $(hostname)"; { lscpu | grep "Model name" || true; } | tee "$OUT/node.txt"; hostname >> "$OUT/node.txt"
g++ -O3 -march=native -ffast-math -std=c++17 -o "$SCR/bf_scan" rankdomain/jobs/bf_scan.cpp
busy_cpus() { echo "$1 $2" | awk -v s="$3" -v hz="$(getconf CLK_TCK)" '{u = ($13 + $14 + $15 + $18 + $19 + $20) - ($2 + $3 + $4 + $7 + $8 + $9); printf "%.2f", u / (s * hz)}'; }
quiet_node() {
  local i a b nb
  for i in $(seq 1 ${QUIET_WAIT:-60}); do
    a=$(head -1 /proc/stat); sleep 10; b=$(head -1 /proc/stat); nb=$(busy_cpus "$a" "$b" 10)
    echo "quiet check $i ($1): $nb CPUs busy over 10 s" | tee -a "$OUT/node_load.txt"
    awk -v b="$nb" -v m="$QUIET_MAX" 'BEGIN {exit !(b < m)}' && return 0
  done
  echo "node $(hostname) not quiet, stopping"; exit 3
}
NUMA_CMD=""; command -v numactl >/dev/null && NUMA_CMD="numactl --physcpubind=0 --membind=0"
echo "label,n,d,nq,passes,ms_min_pass,ms_median_pass,recall_macro,precision_macro,avg_results,mean_gt" > "$OUT/bf_scan.csv"
for st in $SETS; do
  ds=${st%%:*}; tab=data/cache/rd_${st##*:}.npy; dir=data/hrnn/$ds
  md5sum "$dir/base.fbin" "$dir/query_test.fbin" | tee -a "$OUT/inputs.md5"
  python -I rankdomain/jobs/bf_prep.py "$tab" "$SCR/$ds" ${KS//,/ } > "$OUT/prep_$ds.log" 2>&1
  echo "exit $? prep $ds" >> "$OUT/exit_codes.txt"
  quiet_node "$ds"
  for k in ${KS//,/ }; do
    rc=0; $NUMA_CMD env OMP_NUM_THREADS=1 "$SCR/bf_scan" "$dir/base.fbin" "$dir/query_test.fbin" "$SCR/$ds/r2_k$k.f32" "$dir/rknn_gt_test_k$k.bin" \
      $NQ $PASSES "$OUT/bf_scan.csv" "${ds}_k$k" > "$OUT/bf_${ds}_k$k.log" 2>&1 || rc=$?
    echo "exit $rc $(date -Is) bf $ds k=$k" >> "$OUT/exit_codes.txt"; tail -1 "$OUT/bf_${ds}_k$k.log"
  done
  rm -rf "${SCR:?}/$ds"
done
cat "$OUT/bf_scan.csv"
