#!/usr/bin/env bash
# Ablations of Table 7 on graphs with the index's k_ref = 100 (earlier runs: k_ref 256), one set per
# job, untimed (counts of the simulator, tuning queries, code c2m48:64:drop, k 10 / 100 / 256).
#   arc arm   (arc:100:16):   tiers graph (Arc-0), compact (Arc-64: k_pd 100, W 64, incl. "no continuation"), a14pk (pop key D / kk / pl)
#   raw arm   (raw:100:16):   graph, compact   (graph over the original points, "no lift")
#   plain arm (plain:100:16): graph, compact   (plain lift)
#   degree control (Msong and GIST only, DEG=1): raw graphs with M 20 and 24, graph and compact, so that a raw graph of
#   the same bottom-layer degree as the arc graph is among them (Msong raw 16.7 against arc 20.3 links at M 16, k_ref 256).
# Units are cached per (tier, kpd, W, k) in $SIM_OUT/topo_<ds>_<arm>_M<M>_kref100.json and graphs in data/cache/sim_*_kref100_M*.npz, so a
# resubmission with the same SIM_OUT continues. Readout: rankdomain/w18_sim_table.py.
#   rc run cluster --name w18sim_<set> --time 05:00:00 --cpus 16 --mem 80000 \
#     -- 'bash rankdomain/jobs/w18_sim.sh <ds>'        ds: sift gist msmarco_holdout t2i_holdout2 msong_holdout2 dbpedia_holdout
set -euo pipefail
DS=${1:?usage: w18_sim.sh <ds>}
OUTD=${RC_RUN_DIR:+$RC_RUN_DIR/out}; export SIM_CODE=c2m48:64:drop SIM_OUT=${SIM_OUT:-${OUTD:-data/w18_sim}} THREADS=${THREADS:-${SLURM_CPUS_PER_TASK:-16}} KS=10,100,256 KPDS=100 WS=64
mkdir -p "$SIM_OUT"
case $DS in msong_holdout2|gist) DEG=${DEG:-1};; *) DEG=${DEG:-0};; esac
echo "$(date -Is) w18_sim $DS DEG=$DEG THREADS=$THREADS SIM_OUT=$SIM_OUT host $(hostname)"
TIERS=graph,compact,a14pk bash rankdomain/sim_job.sh "$DS" arc:100:16
TIERS=graph,compact bash rankdomain/sim_job.sh "$DS" raw:100:16 plain:100:16
[ "$DEG" = 1 ] && TIERS=graph,compact bash rankdomain/sim_job.sh "$DS" raw:100:20 raw:100:24
echo "$(date -Is) w18_sim $DS done"
