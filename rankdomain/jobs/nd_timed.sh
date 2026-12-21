#!/usr/bin/env bash
# Query time and recall of Arc built from HRNN's approximate kNN graph ("nd": the NN-descent lists of
# hrnn_build at K = 256, extracted by rankdomain/a13_nndescent.py in the jobs a13_<set>), against HRNN and against Arc built from the
# exact table, all three timed in one job on one node with the driver rankdomain/same_node_job.sh (unchanged).
# The driver times one Arc index per call (one export, one code variant, one graph cache name per data set), so the job makes
# up to three driver passes, each with its own RC_RUN_DIR (pass/<name>) whose out/ is a link to out/<name> (rc fetch brings out/):
#   nd     Arc (nd) only (HRNN=0): export, graph build, counting on the tuning half, selection, timed cells on the test half. Runs in
#          a work tree ($RUN/ndtree) whose data/cache holds only links: code_<key>.npz -> code_<key>_nd.npz, the k-distance table
#          under every name codepack.base_table opens (<key>_knn256_f64.npy, rd_<key>_knn256.npy, rd_<key>_knn257.npy) ->
#          <key>_nd_knn256_f64.npy, rd_<key>_pdc100_W64.{off,i32} -> rd_<key>_nd_pdc100_W64.{off,i32}; data/hrnn, rankdomain and
#          rskip are links to the shipped tree. The driver's own arc_export.py call then writes, from nd inputs only: lift
#          coordinates from the nd code's decoded r_100 (extra_arc_kref100_dec.bin, as the exact index uses the exact code's decoded
#          r_100), code rows of code_<key>_nd.npz (byte check against its packed variant), stored first radii r_1 .. r_7 from the nd
#          table on the nd code's lattice (lowk_c2m48.bin), col_k<k> from the nd table (not used by the code filter). The graph
#          cache is built in ndtree/data/cache (the shared cache is not written; LOCAL_CACHE is off in this pass because the
#          driver's local copy needs an existing cache). Queries, ground truth and base are the usual files (exact truth).
#          Gate after the pass: col_k100 of the export equals the nd table's column and differs from the exact table's, else exit 5.
#   exact  the paper's configuration: HRNN (K = 256 and 500: builds present, counting, selection, timed) and Arc (exact) from the
#          shared cache (LOCAL_CACHE=1), then the HRNN sentinel. Same settings as the nd pass.
#   ndre   (ND_RETIME=1, default) Arc (nd) re-timed after the exact pass on its own selected cells (RESUME_FROM=out/nd: counting
#          skipped, graph loaded from the work tree): drift anchor, and a timing of Arc (nd) next to Arc (exact)'s.
# Order: nd first, so that a problem of the nd inputs stops the job before the long HRNN stages. Each pass compiles HRNN and
# arc_search into the same per-job build dir (same sources, flags and node). Not covered by the HRNN sentinel: the nd pass;
# the ndre pass is its anchor.
# Settings (the paper's comparison, Arc-64): compact tier, k_ref 100, W 64, k_pd 100, M 16, efC 200, code c2m48 P1 K_H 64
# knot drop with the table decode (ARC_FT=1) and the stored first radii (LOWK=1); k = 10, 50, 100, 256 counted and timed; targets
# 0.9, 0.95, 0.98, 0.99; HRNN K = 256 (served) and 500, the driver's default grid (theta from k), 10 cells per (k, target);
# Arc 3 cells per (k, target) (SELECT=3, as in the jobs s1_<set>), default beam / seeds / patience; ROUNDS 3, PASSES 3. Env overrides pass on.
# Launch (limits from s1_<set>, gc_<set>, m2b_<set>):
#   rc run cluster --name nd_<set> --time <limit> --cpus 32 --mem <MB> --env OMP_NUM_THREADS=32 \
#     -- 'bash rankdomain/jobs/nd_timed.sh <set>'
#   set: sift 08:00:00 120000 (estimate 3 h 30 min); gist 12:00:00 160000 (estimate 7 h 30 min); stage times taken from
#   s1_<set> / s1_gist_resume (HRNN K = 256, 500 counting and timing, scaled to four k and four targets), gc_<set> and m6_sift
#   (Arc counting and timing at k_ref 100) and the arc graph build times in the cache .sum files (179 s sift, 230 s gist).
# Smoke (about 25 min): --name nd_smoke --time 01:00:00 --mem 120000 -- 'bash rankdomain/jobs/nd_timed.sh smoke' (SIFT base, smoke
# queries, k = 8, HRNN K = 256, few cells); check out/nd_tree.txt, out/nd_gate.txt, "graph loaded from" in out/*/arc_cpp_*.log.
# Readout: python rankdomain/nd_timed_readout.py results/nd_<set>
set -euo pipefail
export PYTHONUNBUFFERED=1
declare -A DSOF=([sift]=sift-128-euclidean [gist]=gist-960-euclidean [t2i]=t2i_holdout2 [msmarco]=msmarco_holdout [msong]=msong_holdout2 [dbpedia]=dbpedia_holdout)
set=${1:?usage: nd_timed.sh <sift|gist|t2i|msmarco|msong|dbpedia|smoke>}; ds=${DSOF[$set]:-$set}
if [ "$set" = smoke ]; then   # as rankdomain/jobs/m2b_lowk.sh: the SIFT base and index linked into the smoke dir (truth at k = 1, 2, 4, 8)
  ds=sift-128-euclidean-smoke; SM=data/hrnn/$ds; SRC=data/hrnn/sift-128-euclidean
  for f in base.fbin hrnn_K256.idx; do ln -sfn "$(readlink -f $SRC/$f)" $SM/$f; done
  export SLE=${SLE:-8,16} SLL=${SLL:-3} PATIENCE=${PATIENCE:-0,16,64} ROUNDS=1 PASSES=1 HRNN_SELECT=2 SELECT=2 QUIET_WAIT=${QUIET_WAIT:-30}
  export KS=${KS:-8} KS_TIMED=${KS_TIMED:-8} HRNN_K=${HRNN_K:-256}
fi
key=${ds%%-*}   # the driver's SHORT: sift, gist, t2i_holdout2, msmarco_holdout, msong_holdout2, dbpedia_holdout
export QSPLIT=both HRNN_SERVE=1 HRNN_SELECT=${HRNN_SELECT:-10} SELECT=${SELECT:-3} KREF=100 W=64 KPD=100 TIER=compact CODE_NAME=c2m48 CODE_FMT=P1 KH=64 CODE_DROP=1
export LOWK=1 ARC_FT=1 M=16 EFC=200
export KS=${KS:-10,50,100,256} KS_TIMED=${KS_TIMED:-10,50,100,256} TARGETS=${TARGETS:-0.9,0.95,0.98,0.99} HRNN_K=${HRNN_K:-256,500}
unset KTAB ARCIN_FROM ARC_FILTERS RESUME_FROM CELLS_FROM SEED 2>/dev/null || true   # none of these may reach a pass by accident
ND_RETIME=${ND_RETIME:-1}

REPO=$PWD; RUN=$(readlink -f "${RC_RUN_DIR:-rankdomain/nd_local}"); mkdir -p "$RUN/out" "$RUN/pass"
C=$(readlink -f data/cache); H=$(readlink -f data/hrnn); WT=$RUN/ndtree
{ echo "# nd_timed $set ($ds, key $key) $(date -Is) on $(hostname) job ${SLURM_JOB_ID:-local} rev $(basename "${RC_REV_DIR:-?}")"
  for v in QSPLIT HRNN_K HRNN_SERVE HRNN_SELECT SELECT KREF W KPD TIER CODE_NAME CODE_FMT KH CODE_DROP LOWK ARC_FT M EFC KS KS_TIMED TARGETS SLE SLL PATIENCE ROUNDS PASSES HRNN_GRID ND_RETIME QUIET_WAIT; do echo "$v=${!v:-}"; done; } | tee "$RUN/out/nd_timed.env"

# ---- the work tree of the nd passes
ND_SRC=("code_${key}_nd.npz" "${key}_nd_knn256_f64.npy" "rd_${key}_nd_pdc100_W64.off" "rd_${key}_nd_pdc100_W64.i32")
for f in "${ND_SRC[@]}"; do [ -f "$C/$f" ] || { echo "missing $C/$f (job a13_$set)"; exit 2; }; done
rm -rf "$WT"; mkdir -p "$WT/data/cache"
ln -s "$REPO/rankdomain" "$WT/rankdomain"; ln -s "$REPO/rskip" "$WT/rskip"; ln -s "$H" "$WT/data/hrnn"
ln -s "$C/code_${key}_nd.npz" "$WT/data/cache/code_${key}.npz"
for t in "${key}_knn256_f64.npy" "rd_${key}_knn256.npy" "rd_${key}_knn257.npy"; do ln -s "$C/${key}_nd_knn256_f64.npy" "$WT/data/cache/$t"; done
for x in off i32; do ln -s "$C/rd_${key}_nd_pdc100_W64.$x" "$WT/data/cache/rd_${key}_pdc100_W64.$x"; done
[ -f "$C/rd_${key}_cols.npz" ] && ln -s "$C/rd_${key}_cols.npz" "$WT/data/cache/"   # read by arcdata.load for the "_holdout" sets (its X / Q check only; the columns are discarded)
{ echo "work tree $WT (links, target, size):"; for f in "$WT"/data/cache/* "$WT"/data/hrnn "$WT"/rankdomain "$WT"/rskip; do echo "$f -> $(readlink -f "$f") $(stat -Lc %s "$f" 2>/dev/null || echo -)"; done
  ls -la --time-style=full-iso "${ND_SRC[@]/#/$C/}"; } | tee "$RUN/out/nd_tree.txt"

pass() {  # $1 = name, $2 = cwd, rest: env assignments; RC_RUN_DIR = pass/<name>, its out = out/<name>
  local name=$1 cwd=$2; shift 2
  mkdir -p "$RUN/out/$name" "$RUN/pass/$name"; ln -sfn "$RUN/out/$name" "$RUN/pass/$name/out"
  echo "=== pass $name $(date -Is) in $cwd: $*" | tee -a "$RUN/out/passes.txt"
  local rc=0; (cd "$cwd" && env RC_RUN_DIR="$RUN/pass/$name" "$@" bash rankdomain/same_node_job.sh "$ds") || rc=$?
  echo "=== pass $name exit $rc $(date -Is)" | tee -a "$RUN/out/passes.txt"; [ $rc = 0 ] || exit $rc
}

# ---- 1 Arc (nd)
pass nd "$WT" HRNN=0 LOCAL_CACHE=
# gate: the export holds the nd radii, not the exact ones
kg=${KS##*,}; [ "$set" = smoke ] || kg=100   # a column the export wrote (smoke: k = 8)
if ! python - "$RUN/pass/nd/arcin/col_k$kg.bin" "$C/${key}_nd_knn256_f64.npy" "$key" "$kg" <<'EOF' 2>&1 | tee "$RUN/out/nd_gate.txt"
import sys, numpy as np
sys.path.insert(0, "rankdomain")
from codepack import base_table
f, tnd, key, k = sys.argv[1:5]; k = int(k)
c = np.fromfile(f, np.float64); n = np.load(tnd, mmap_mode="r")[:, k - 1]; x = np.asarray(base_table(key)[:, k - 1], np.float64)
eq_nd, ne_ex = bool(np.array_equal(c, n)), int((c != x).sum())
print(f"col_k{k} of the nd export: equal to the nd table {eq_nd}; differs from the exact table at {ne_ex} of {len(c)} points; "
      f"mean nd / exact - 1 = {float(np.mean(c[x > 0] / x[x > 0] - 1)):.3e}")
sys.exit(0 if eq_nd and ne_ex > 0 else 5)
EOF
then echo "nd gate failed: the nd export does not hold the nd radii"; exit 5; fi

# ---- 2 HRNN and Arc (exact), the paper's configuration, from the shipped tree
pass exact "$REPO" LOCAL_CACHE=1

# ---- 3 Arc (nd) re-timed on its selected cells
[ "$ND_RETIME" = 1 ] && pass ndre "$WT" HRNN=0 LOCAL_CACHE= RESUME_FROM="$RUN/out/nd"

ls -la --time-style=full-iso "$WT"/data/cache/arcidx_* | tee -a "$RUN/out/nd_tree.txt"   # the nd graph (kept for an n2f re-time)
echo "nd_timed done $(date -Is)" | tee -a "$RUN/out/passes.txt"
