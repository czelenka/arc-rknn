#!/usr/bin/env bash
# Lift ablation of Table 7 on Msong, T2I and DBpedia. sim_job.sh with the protocol of the dp0 run
# (rankdomain/jobs/sim_gpuhost.sh: SIM_CODE c2m48:64:drop, kref 256, M 16, tuning queries, k 10/100/256), arms arc raw plain,
# tiers graph and compact only (the list tier and the queue-key ablation a14 are not part of the lift rows), W 16/32/64 (the dp2 readout of sim_search.py --dp reads W <= 64).
# CPU only, 6 threads. Resumable (sim_job.sh skips cached graphs and finished units).
#   bash rankdomain/w16_job.sh <ds> [arm...]            one set, default arms arc raw plain; env KPDS, WS (default 16,32,64)
#   bash rankdomain/w16_job.sh queue                    pass A: graph tier + compact kpd 100 / W 64 (the paper's ARC-64 setting) on
#                                                       every set and arm; pass B: the other compact units (kpd 256, W 16, 32) that
#                                                       the dp2 readout "best over kpd and W <= 64" needs
#   -> rankdomain/out/w16/topo_<ds>_<arm>_M16_kref256.json, logs next to them; readout: rankdomain/w16_lift_table.py
set -uo pipefail
export SIM_CODE=c2m48:64:drop SIM_OUT=rankdomain/out/w16 THREADS=${THREADS:-6} PYTHON=rskip/.venv/Scripts/python.exe
export TIERS=graph,compact WS=${WS:-16,32,64} PYTHONIOENCODING=utf-8 CUDA_VISIBLE_DEVICES=
mkdir -p $SIM_OUT
one() { ds=$1; shift; echo "$(date '+%F %T') start $ds $* KPDS=${KPDS:-} WS=$WS"; bash rankdomain/sim_job.sh $ds ${@:-arc raw plain}; echo "$(date '+%F %T') end $ds $* rc=$?"; }
if [ "$1" = queue ]; then
  export KPDS=100 WS=64
  one t2i_holdout2 arc raw plain; one msong_holdout2 arc raw plain; one dbpedia_holdout arc raw; one dbpedia_holdout plain
  echo "$(date '+%F %T') pass A done"
  unset KPDS; export WS=16,32,64
  one t2i_holdout2 arc raw plain; one msong_holdout2 arc raw plain; one dbpedia_holdout arc raw; one dbpedia_holdout plain
  echo "$(date '+%F %T') pass B done"
else one "$@"; fi
echo "w16_job done"
