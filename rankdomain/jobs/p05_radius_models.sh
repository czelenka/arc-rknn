#!/usr/bin/env bash
# Radius-model table: CPU job, one process per set, then the merge. No GPU needed.
# Launch, e.g. 16 CPUs, 96 GB (GIST/MSMARCO hold base 4 GB + table 2 GB + fit arrays ~6 GB + one 2 GB array per model while it is evaluated):
#   rc run cluster --name p05_radius --time 06:00:00 --cpus 16 --mem 96000 \
#     -- bash rankdomain/jobs/p05_radius_models.sh
# Variables: SETS ["sift gist msmarco_holdout"], NQ [100000 = all of query_test.fbin], SAMPLE [100000] regressor training rows,
#   GROUPS_ [cols,sisap,ob], OB_EPOCHS [200], THREADS [SLURM_CPUS_PER_TASK or 16], TAG [] (output file suffix).
# Inputs (paths relative to the repo root, under the linked data/):
#   data/modern/sift-128-euclidean.hdf5 (525 MB) | data/modern/gist-960-euclidean.hdf5 (3.84 GB) | data/msmarco/msmarco_v2.1_doc_segmented_00.npy (3.60 GB)   [rskip.data.load_dataset]
#   data/cache/sift_knn256_f64.npy (2.05 GB) | data/cache/gist_knn256_f64.npy (2.05 GB; else rd_gist_knn400.npy 3.2 GB) | data/cache/rd_msmarco_holdout_knn256.npy (2.05 GB)
#   data/cache/code_{sift,gist,msmarco_holdout}.npz (140 / 133 / 67 MB)
#   data/hrnn/{sift-128-euclidean,gist-960-euclidean,msmarco_holdout}/query_test.fbin (2.6 / 3.8 / 4.1 MB; test halves from rankdomain/split_prep.py)
#   data/cache/sift_coeffs.npy (16 MB, optional: cross-check of the MRkNNCoP line fit; sets other than SIFT skip it)
# Output: $RC_RUN_DIR/out/radius_models_<ds>.json (one per set, skipped if present), radius_models.json (merged), logs per set.
set -euo pipefail
export PYTHONUNBUFFERED=1
OUT=${RC_RUN_DIR:-rankdomain}/out; mkdir -p "$OUT"; export RM_OUT=$OUT
THREADS=${THREADS:-${SLURM_CPUS_PER_TASK:-16}}
export OMP_NUM_THREADS=$THREADS MKL_NUM_THREADS=$THREADS OPENBLAS_NUM_THREADS=$THREADS NUMBA_NUM_THREADS=$THREADS NO_GPU=1
SETS=${SETS:-"sift gist msmarco_holdout"}; NQ=${NQ:-100000}; SAMPLE=${SAMPLE:-100000}; GROUPS_=${GROUPS_:-cols,sisap,ob}; OB_EPOCHS=${OB_EPOCHS:-200}; TAG=${TAG:-}
TAGARG=""; [ -n "$TAG" ] && TAGARG="--tag $TAG"
{ echo "# $(date -Is) $(hostname)"; for v in SETS NQ SAMPLE GROUPS_ OB_EPOCHS TAG THREADS SLURM_JOB_ID SLURM_CPUS_PER_TASK; do echo "$v=${!v:-}"; done; } > "$OUT/p05.env"
for ds in $SETS; do
  case $ds in sift) stem=sift-128-euclidean;; gist) stem=gist-960-euclidean;; *) stem=$ds;; esac
  ls -l data/hrnn/$stem/query_test.fbin data/cache/code_$ds.npz >> "$OUT/p05.env"
  echo "=== $ds $(date -Is)"
  python rankdomain/radius_models.py $ds --nq "$NQ" --sample "$SAMPLE" --groups "$GROUPS_" --ob_epochs "$OB_EPOCHS" $TAGARG 2>&1 | tee -a "$OUT/radius_models_$ds.log"
done
python rankdomain/radius_models.py --merge $TAGARG
echo "done $(date -Is)"
