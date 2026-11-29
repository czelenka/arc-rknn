#!/usr/bin/env bash
# Ablation of the queue (pop) key: compact tier at kpd 100, W 64 on the
# arc graph (kref 256, M 16, as the a14 tier of sim_job.sh) with the continuation popped in D / kk (power distance) and pl (plain d^2).
#   bash rankdomain/jobs/a14pk_local.sh  -> rankdomain/out/a14pk/topo_<ds>_arc_M16_kref256.json (unit a14pk|kpd100|W64|k<k>)
set -euo pipefail
export SIM_CODE=c2m48:64:drop SIM_OUT=rankdomain/out/a14pk THREADS=${THREADS:-8} TIERS=a14pk KPDS=100 WS=64 KS=10,100,256
export PYTHON=${PYTHON:-rskip/.venv/Scripts/python.exe}
for ds in sift gist msmarco_holdout; do bash rankdomain/sim_job.sh $ds arc; done
echo "a14pk done"
