#!/usr/bin/env bash
# Timed run of one Arc configuration per recall target. Cells: rankdomain/jobs/w19_cells.py (rankdomain/jobs/w19/o_<set>).
#   bash rankdomain/jobs/w19_launch.sh print       the rc run lines      bash rankdomain/jobs/w19_launch.sh submit      submit them
# w19o_<set>: at k 10, 50, 100, 256 and the targets 0.9-0.99, Arc with one configuration per target, Arc's per-k cell and HRNN's fastest cell,
# timed in one job on one node (n2f_decode.sh, group o). Inputs as the n2f jobs (truth at the tuned k, HRNN indexes, graph and list caches).
# Limits: estimate of the timed part (w19_cells.py: 14, 32, 5, 6, 18, 11 min) + build, export, quiet check and cache copy, x 2 or more.
set -euo pipefail
RC="rc"
n2f() {  # <set> <time> <mem>
  echo "$RC run cluster --name w19o_$1 --time $2 --cpus 32 --mem $3 --env OMP_NUM_THREADS=32 --env N2F_CELLS=rankdomain/jobs/w19/o_$1 -- 'bash rankdomain/jobs/n2f_decode.sh $1'"
}
lines() {
  n2f sift 01:00:00 120000; n2f gist 01:30:00 160000; n2f t2i 00:45:00 120000
  n2f msong 00:45:00 160000; n2f dbpedia 01:00:00 200000; n2f msmarco 00:45:00 160000
}
case ${1:-print} in
  print) lines;;
  submit) lines | while IFS= read -r l; do echo "+ $l"; eval "$l"; done;;
  *) echo "usage: $0 print|submit"; exit 2;;
esac
