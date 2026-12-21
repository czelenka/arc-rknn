#!/usr/bin/env bash
# Memory at k_max = K = 500 for one 1M set, measured, so that the column k_max = 500 of the paper's memory
# table (rankdomain/tab_memory.py <- rankdomain/p4_memory.py) needs no formula. No timing protocol: no quiet node, no pinning.
#   bash rankdomain/jobs/mem500.sh <set>          the job (on a node; <set> = sift|gist|t2i|msmarco|msong|dbpedia)
#   bash rankdomain/jobs/mem500.sh ship <set>     prints the rc put lines of the input files of the set
#   bash rankdomain/jobs/mem500.sh launch <set>   prints the rc run line
# (a) Our index with the k_max 500 code c2m48k500 (P1, K_H 64, knot drop: 82 B row), arc k_ref 100, M 16, efC 200: a build-only run
#     of arc_search writes the size of the saved index per point (index_B_pt, arc_build_arc_kref100_dec.json) = the block of all three
#     tiers; the lists of the compact tier (rd_<key>_pdc100_W64) and of the list tier (rd_<key>_pdc256_W512) are the sizes of their
#     files (list_bytes.txt; arc_search's pd_B_pt is the same number, 4 B per entry + 8 B per offset), the stored first seven radii
#     the size of lowk_c2m48k500.bin (arc_export.py --lowk; arc_search --lowk checks its size). The graph cache is copied
#     into the job directory or built there; the shared cache in data/cache is only read.
#     Inputs of the build: a pre-built export data/cache/mem500_arcin_<key>/ (T2I, Msong, DBpedia: written by rankdomain/arc_export.py
#     beforehand) or, without it, arc_export.py on the node from code_<key>.npz and the K = 512 table (SIFT, GIST, MSMARCO: the inputs
#     of the runs at k = 500, rankdomain/jobs/p25_k500.sh ship).
# (b) HRNN at K = 500 in the served layout: hrnn_search --max_k_serve 500 on hrnn.idx, one cell on 100 test queries. Its log holds
#     the compaction line (element size, k-distance matrix), the line "[mem] ..." (bytes of the level-0 array, the k-distance matrix,
#     the RkNN graph CSR entries and offsets, the upper-level links; printed by hrnn_search.cpp) and the resident
#     memory after loading ("[thp] hrnn_search Rss"); hrnn_serve_K500.time holds the peak RSS, index_bytes.txt the file size.
# Outputs in $RC_RUN_DIR/out, read by rankdomain/p4_memory.py when results/mem500_<set>/out exists.
set -euo pipefail
export PYTHONUNBUFFERED=1
declare -A DSN=([sift]=sift-128-euclidean [gist]=gist-960-euclidean [t2i]=t2i_holdout2 [msmarco]=msmarco_holdout [msong]=msong_holdout2 [dbpedia]=dbpedia_holdout)
declare -A MEM=([sift]=120000 [gist]=160000 [t2i]=120000 [msmarco]=160000 [msong]=160000 [dbpedia]=200000)   # as rankdomain/jobs/stage1_template.sh
CODE_NAME=c2m48k500; VARIANT=${CODE_NAME}_P1_KH64_drop; KREF=100; M=${M:-16}; EFC=${EFC:-200}
if [ "${1:-}" = ship ] || [ "${1:-}" = launch ]; then
  what=$1; set=${2:-}; [ -n "${DSN[$set]:-}" ] || { echo "usage: $0 ship|launch <sift|gist|t2i|msmarco|msong|dbpedia>"; exit 2; }
  RC="rc"; HOST=${HOST:-cluster}; ds=${DSN[$set]}; key=${ds%%-*}
  if [ $what = launch ]; then
    echo "$RC run $HOST --name mem500_$set --time 01:30:00 --cpus 32 --mem ${MEM[$set]} --env OMP_NUM_THREADS=32 -- bash rankdomain/jobs/mem500.sh $set"
    echo "# readout: $RC fetch mem500_$set; rskip/.venv/Scripts/python.exe -I rankdomain/p4_memory.py; rskip/.venv/Scripts/python.exe -I rankdomain/tab_memory.py"
  elif [ -d data/cache/mem500_arcin_$key ]; then
    for f in meta.json extra_arc_kref${KREF}_dec.bin code_${CODE_NAME}_{blk,hi,ks,cls,cen,eta,bits,hd}.bin code_${CODE_NAME}_fmt.txt lowk_${CODE_NAME}.bin; do   # rc put ships one file
      g=data/cache/mem500_arcin_$key/$f; [ -f $g ] && echo "$RC put $HOST $g $g   # $(stat -c %s $g) B" || echo "# MISSING locally: $g"
    done
    echo "# on the cluster already: base.fbin, query_{tune,test}.fbin, rknn_gt_{tune,test}_k256.bin, hrnn.idx (K = 500), rd_${key}_pdc100_W64.*, rd_${key}_pdc256_W512.*"
  else
    echo "# $set: nothing to ship if P2.5 / P4 M2 left code_$key.npz (with the c2m48k500 keys) and rd_${key}_knn512.npy on the cluster; else:"
    for f in data/cache/code_$key.npz data/cache/rd_${key}_knn512.npy; do [ -f $f ] && echo "#   $RC put $HOST $f $f   # $(stat -c %s $f) B" || echo "#   MISSING locally: $f"; done
  fi
  exit 0
fi

set=${1:?set}; DS=${DSN[$set]:-$set}; DIR=data/hrnn/$DS; SHORT=${DS%%-*}
RUN=${RC_RUN_DIR:-rankdomain/mem500_local}; OUT=$RUN/out; mkdir -p "$OUT"
THREADS=${THREADS:-${SLURM_CPUS_PER_TASK:-32}}
BUILD=${BUILD:-data/hrnn/build-mem500-${SLURM_JOB_ID:-local}}
JOB=$(basename "$RUN")_${SLURM_JOB_ID:-local}; FAIL=0
{ echo "# $JOB $(date -Is) $DS on $(hostname)"; for v in DS SHORT CODE_NAME VARIANT KREF M EFC THREADS BUILD ARCIN_FROM RC_RUN_DIR RC_REV_DIR SLURM_JOB_ID SLURM_CPUS_PER_TASK; do echo "$v=${!v:-}"; done; echo "HRNN_SERVE=2"; echo "HRNN_K=500"; } > "$OUT/$JOB.env"
run_logged() {  # LOG CMD...: stdout + stderr into LOG, exit code into LOG and exit_codes.txt; a failure is counted, the job goes on
  local log=$1 rc=0; shift
  "$@" > "$log" 2>&1 || rc=$?
  echo "exit $rc" >> "$log"; echo "exit $rc $(date -Is) $log: $*" >> "$OUT/exit_codes.txt"
  [ $rc = 0 ] || { echo "FAILED (exit $rc): $*"; tail -5 "$log"; FAIL=1; }
  return 0
}
hostname | tee "$OUT/node.txt"; lscpu | grep "Model name" | tee -a "$OUT/node.txt" || true
[ -x "$BUILD/arc_search" ] && [ -x "$BUILD/hrnn_search" ] || bash rskip/experiments/hrnn/build_cluster.sh "$BUILD"

# ---- (a) our index, k_max 500 code: export, build-only run, list files
ARCIN=${ARCIN_FROM:-data/cache/mem500_arcin_$SHORT}
if [ -f "$ARCIN/meta.json" ]; then
  for f in extra_arc_kref${KREF}_dec.bin code_${CODE_NAME}_{blk,hi,ks,cls,cen,eta,bits,hd}.bin code_${CODE_NAME}_fmt.txt; do [ -f "$ARCIN/$f" ] || { echo "missing $ARCIN/$f"; exit 2; }; done
  grep -q "\"variant\": \"${VARIANT#${CODE_NAME}_}\"" "$ARCIN/meta.json" || { echo "$ARCIN/meta.json: not the variant $VARIANT"; exit 2; }
  echo "pre-built export $ARCIN" | tee "$OUT/arc_export.log"
else
  ARCIN=$RUN/arcin
  run_logged "$OUT/arc_export.log" env KTAB=512 KREF=$KREF DEC=$CODE_NAME python rankdomain/arc_export.py $SHORT 256 $ARCIN --fmt P1 --kh 64 --kref $KREF --drop --lowk
fi
LK=(); [ -f "$ARCIN/lowk_$CODE_NAME.bin" ] && LK=(--lowk "$ARCIN/lowk_$CODE_NAME.bin")   # stored r_1 .. r_7 (rankdomain/lowk.py): loaded and size-checked by arc_search, outside the index file
cp "$ARCIN/meta.json" "$OUT/arc_export_meta.json" 2>/dev/null || true
md5sum "$DIR/base.fbin" "$ARCIN"/extra_arc_kref${KREF}_dec.bin "$ARCIN"/code_${CODE_NAME}_* 2>/dev/null | tee "$OUT/inputs.md5" || true
name=arc_kref${KREF}_dec; SHARED=data/cache/arcidx_${SHORT}_${name}_M${M}_efC${EFC}_${VARIANT}.idx; CACHE=$RUN/idx/$(basename $SHARED); mkdir -p "$RUN/idx"
if [ -f $SHARED ] && [ -f $SHARED.sum ] && [ ! -f "$CACHE" ]; then cp $SHARED "$CACHE"; cp $SHARED.sum "$CACHE.sum"; echo "graph cache copied from $SHARED"; fi
run_logged "$OUT/arc_build_$name.log" "$BUILD/arc_search" --base $DIR/base.fbin --extra $ARCIN/extra_$name.bin --name $name --threads $THREADS --tmp "$RUN" --index_cache "$CACHE" \
  --filters $CODE_NAME --col "$ARCIN/col_k{k}.bin" --code $ARCIN/code --M $M --efC $EFC --seed 1 --fixed 0 "${LK[@]}" \
  --query $DIR/query_tune.fbin --gt "$DIR/rknn_gt_tune_k{k}.bin" --ks 256 --build_only 1 --out "$OUT/arc_build_$name.json"
grep -E "^arc_search|^code |graph loaded|^built |^loaded |^graph:" "$OUT/arc_build_$name.log" || true
stat -L -c '%s %n' "$CACHE" 2>/dev/null | tee "$OUT/arc_index_bytes.txt" || true
: > "$OUT/list_bytes.txt"
for l in pdc100_W64 pdc256_W512; do for x in off i32; do
  f=data/cache/rd_${SHORT}_$l.$x; { stat -L -c '%s %n' $f 2>/dev/null || echo "MISSING $f"; } | tee -a "$OUT/list_bytes.txt"
done; done
{ stat -L -c '%s %n' "$ARCIN/lowk_$CODE_NAME.bin" 2>/dev/null || echo "MISSING $ARCIN/lowk_$CODE_NAME.bin"; } | tee -a "$OUT/list_bytes.txt"

# ---- (b) HRNN, K = 500, served layout
stat -L -c '%s %n' "$DIR/hrnn.idx" | tee "$OUT/index_bytes.txt" || true
echo "256 100 500 10" > "$OUT/hrnn_cells.txt"   # k ef theta m: one cell, so that the driver runs its usual path after loading
run_logged "$OUT/hrnn_serve_K500.log" env OMP_NUM_THREADS=1 python rskip/experiments/hrnn/rss_time.py "$OUT/hrnn_serve_K500.time" "$BUILD/hrnn_search" --index_path "$DIR/hrnn.idx" \
  --query $DIR/query_test.fbin --gt "$DIR/rknn_gt_test_k{k}.bin" --cells "$OUT/hrnn_cells.txt" --passes 1 --max_queries 100 --max_k_serve 500 --out_csv "$OUT/hrnn_serve_K500.csv"
grep -E "K_knng=|compactForServing|^\[mem\]|hrnn_search Rss" "$OUT/hrnn_serve_K500.log" || true
cat "$OUT/hrnn_serve_K500.time" 2>/dev/null || true
rm -rf "$RUN/idx"   # the job-local graph copy (its size is in arc_index_bytes.txt and in the json)
[ $FAIL = 0 ] && echo "job done" || { echo "job done with failures (exit_codes.txt)"; exit 1; }
