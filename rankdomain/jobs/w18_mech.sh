#!/usr/bin/env bash
# Mechanism readout of the arc (rankdomain/w18_mechanism.py) on the k_ref 100 simulator graphs built by the
# w18sim_* jobs (data/cache/sim_<ds>_<arm>_kref100_M<M>.npz), all six sets, tuning queries (first NQ), k = 100. Run after those jobs.
#   rc run cluster --name w18mech --time 02:00:00 --cpus 16 --mem 64000 -- 'bash rankdomain/jobs/w18_mech.sh'
#   -> $RC_RUN_DIR/out/mech_<ds>_<arm>_kref100_M<M>.json, mechanism.md
set -euo pipefail
export PYTHONUNBUFFERED=1 OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-16} MKL_NUM_THREADS=${SLURM_CPUS_PER_TASK:-16} OPENBLAS_NUM_THREADS=${SLURM_CPUS_PER_TASK:-16}
export SIM_CODE=c2m48:64:drop
OUT=${RC_RUN_DIR:+$RC_RUN_DIR/out}; OUT=${OUT:-rankdomain/out/w18}; NQ=${NQ:-1000}
for ds in sift gist msmarco_holdout t2i_holdout2 msong_holdout2 dbpedia_holdout; do
  arms="arc:100:16 raw:100:16 plain:100:16"
  case $ds in gist|msong_holdout2) arms="$arms raw:100:20 raw:100:24";; esac
  for a in $arms; do
    IFS=: read -r arm kref M <<< "$a"
    [ -f data/cache/sim_${ds}_${arm}_kref${kref}_M${M}.npz ] || { echo "missing graph $ds $a"; continue; }
    python rankdomain/w18_mechanism.py $ds $a --nq $NQ --out "$OUT" 2>&1 | tail -2
  done
done
python rankdomain/w18_mechanism.py --table --out "$OUT"
