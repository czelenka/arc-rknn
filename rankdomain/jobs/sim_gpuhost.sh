#!/usr/bin/env bash
# Simulator runs on a GPU host: a subset first (k = 256, compact and list tiers on the arc arm
# of SIFT, then GIST), then the full arms (incl. the queue-key ablation a14). SIM_CODE decodes the index row (c2m48 tail, exact head
# K_H 64, knot drop). Output under data/sim_out (data/ is shared by all rc runs), so a restart skips finished units.
#   rc run <host> --name sim_sift_gist --env OMP_NUM_THREADS=12 --env NUMBA_NUM_THREADS=12 -- bash rankdomain/jobs/sim_gpuhost.sh
# Limits: 12 threads, nice (sim_job.sh default nice -n 10), well under 32 GB.
set -euo pipefail
export SIM_CODE=${SIM_CODE:-c2m48:64:drop} SIM_OUT=${SIM_OUT:-data/sim_out} THREADS=${THREADS:-12}
KS=256 TIERS=compact,list bash rankdomain/sim_job.sh sift arc
KS=256 TIERS=compact,list bash rankdomain/sim_job.sh gist arc
bash rankdomain/sim_job.sh sift arc raw plain
bash rankdomain/sim_job.sh gist arc raw plain arc:256:32
echo "sim_gpuhost done"
