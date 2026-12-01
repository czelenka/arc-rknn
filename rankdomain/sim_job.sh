#!/usr/bin/env bash
# Simulator job: HNSW builds of the requested arms, then the tier searches (graph, compact, queue-key ablation, list) at
# k in {10, 100, 256} on the tuning half, then the --dp readout. Resumable: graphs are cached as data/cache/sim_<ds>_<arm>_kref<kref>_M<M>.npz
# (skipped when present), every (tier, kpd, W, k) unit is one entry of <out>/topo_<ds>_<arm>_M<M>_kref<kref>.json, flushed after
# each unit and skipped when present. One python process per arm and stage, so memory is freed between arms.
#   bash rankdomain/sim_job.sh <ds> <arm[:kref[:M]]>...       arms run in the order given; kref default 256, M default 16
#     e.g.:       THREADS=12 bash rankdomain/sim_job.sh sift arc raw plain
#                 THREADS=12 bash rankdomain/sim_job.sh gist arc raw plain arc:256:32 raw:256:32 plain:256:32
#                 THREADS=16 bash rankdomain/sim_job.sh msmarco_holdout arc raw plain     (untimed CPU job)
# env: STAGE=all|build|search (build can run before the tuning files exist), THREADS (default 12), NICE (default "nice -n 10"),
#      QUERY / GT (default data/hrnn/<stem>/query_tune.fbin and rknn_gt_tune_k{k}.bin; the job stops if they are missing unless
#      DEFAULT_QUERIES=1, which uses the standard queries and brute-force truth), NQ, KS, TIERS (default: graph,compact,a14,list
#      for arc, graph,compact,list for raw / plain), KPDS, WS, PYTHON, SIM_CODE (e.g. c2m48:64; graphs and units of another
#      code are rebuilt / redone, the code is stored in every unit).
# Output under $SIM_OUT if set, else $RC_RUN_DIR/out if set, else rankdomain/out. SIM_OUT=data/sim_out (data/ is shared by
# all rc runs) keeps the units across rc runs, so a later or restarted run skips the finished ones.
set -euo pipefail
export PYTHONUNBUFFERED=1
DS=$1; shift
export SIM_CODE=${SIM_CODE:-}                   # code of the radius: <name>:<KH> (packed tail + exact head), <name>, unset = c2m
TH=${THREADS:-12}; export NUMBA_NUM_THREADS=$TH OMP_NUM_THREADS=$TH MKL_NUM_THREADS=$TH OPENBLAS_NUM_THREADS=$TH
OUT=${SIM_OUT:-${RC_RUN_DIR:+$RC_RUN_DIR/out}}; OUT=${OUT:-rankdomain/out}; mkdir -p "$OUT"
PY=${PYTHON:-python}; NICE=${NICE-nice -n 10}; STAGE=${STAGE:-all}
TV=""; [ -x /usr/bin/time ] && TV="/usr/bin/time -v"
case $DS in sift) STEM=sift-128-euclidean;; gist) STEM=gist-960-euclidean;; *) STEM=$DS;; esac
Q=${QUERY:-data/hrnn/$STEM/query_tune.fbin}; GT=${GT:-data/hrnn/$STEM/rknn_gt_tune_k\{k\}.bin}
ARGS=()
if [ "$STAGE" != build ]; then
  if [ -f "$Q" ] && [ -f "${GT//\{k\}/256}" ]; then ARGS+=(--query "$Q" --gt "$GT")
  elif [ "${DEFAULT_QUERIES:-0}" = 1 ]; then echo "tuning files missing: standard queries, brute-force truth"
  else echo "missing $Q or ${GT//\{k\}/256} (set QUERY/GT or DEFAULT_QUERIES=1)"; exit 1; fi
fi
[ -n "${NQ:-}" ] && ARGS+=(--nq "$NQ"); [ -n "${KS:-}" ] && ARGS+=(--ks "$KS")
[ -n "${KPDS:-}" ] && ARGS+=(--kpds "$KPDS"); [ -n "${WS:-}" ] && ARGS+=(--ws "$WS")
{ hostname; date; nproc; { free -g 2>/dev/null || true; } | head -2; echo "DS=$DS arms=$* THREADS=$TH STAGE=$STAGE SIM_CODE=${SIM_CODE:-unset (c2m)} ${ARGS[*]}"; } | tee -a "$OUT/sim_job_$DS.node.txt"
for spec in "$@"; do
  IFS=: read -r arm kref M <<< "$spec"; kref=${kref:-256}; M=${M:-16}; tag=${DS}_${arm}_kref${kref}_M${M}
  if [ "$STAGE" != search ]; then
    $TV $NICE $PY rankdomain/sim_graph.py "$DS" "$arm" "$kref" "$M" --threads "$TH" > "$OUT/sim_graph_$tag.log" 2>&1 \
      || { tail -30 "$OUT/sim_graph_$tag.log"; exit 1; }
    grep -E "built|saved|exists|reused|Maximum resident|Elapsed" "$OUT/sim_graph_$tag.log" || true
  fi
done
if [ "$STAGE" != build ]; then
  for spec in "$@"; do
    IFS=: read -r arm kref M <<< "$spec"; kref=${kref:-256}; M=${M:-16}; tag=${DS}_${arm}_kref${kref}_M${M}
    T=${TIERS:-}; [ -z "$T" ] && { [ "$arm" = arc ] && T=graph,compact,a14,list || T=graph,compact,list; }   # a14 (ablation of the queue key) only on the arc arm
    $TV $NICE $PY rankdomain/sim_search.py "$DS" "$arm" "$kref" "$M" ${ARGS[@]+"${ARGS[@]}"} --tiers "$T" --out "$OUT" >> "$OUT/sim_search_$tag.log" 2>&1 \
      || { tail -30 "$OUT/sim_search_$tag.log"; exit 1; }
    grep -E "best|Maximum resident|Elapsed" "$OUT/sim_search_$tag.log" | tail -40 || true
  done
  $PY rankdomain/sim_search.py --dp --out "$OUT" | tee "$OUT/dp0_$DS.txt" || true
fi
echo "sim_job $DS done"
