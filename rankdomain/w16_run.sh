#!/usr/bin/env bash
# Untuned-k counting run of one set, local (WSL Ubuntu, repo root as cwd), no timing.
#   bash rankdomain/w16_run.sh <set> <slcfg list>        set in sift gist msmarco t2i msong dbpedia; slcfg from `w16_untuned.py cfg <set>`
# Needs: ~/agw16b/build/arc_search (cmake of rskip/third_party/hrnn), data/w16b/arcin_<short> (arc_export.py, as n2f_decode.sh:
# KREF=100 DEC=c2m48 ... 10,50,100,256 --fmt P1 --kh 64 --kref 100 --drop), the 1M base (.fbin), truth of the test half at every k of KS.
# Steps: (1) arc graph k_ref 100, M 16, efC 200, seed 1, THREADS threads, cached in ~/agw16b/arcidx_<set>.idx (--build_only 1);
# (2) arc_search --count_only 1 --fast_tail 1 on the test queries: every configuration of the list at every k of KS, per-query records.
# Output: results/w16b_<set>/out/arc_build_<set>.{json,log}, arc_count_<set>.{json,log} + _cells.csv, _pqc.bin, _sel.txt (unused).
set -euo pipefail
S=${1:?set}; CFG=${2:?slcfg}; THREADS=${THREADS:-6}; KS=${KS:-10,20,30,50,75,100,150,200,256}
case $S in sift) DS=sift-128-euclidean;; gist) DS=gist-960-euclidean;; msmarco) DS=msmarco_holdout;; t2i) DS=t2i_holdout2;; msong) DS=msong_holdout2;; dbpedia) DS=dbpedia_holdout;; *) echo "set $S"; exit 2;; esac
SHORT=${DS%%-*}; DIR=data/hrnn/$DS; ARCIN=data/w16b/arcin_$SHORT; W=$HOME/agw16b; OUT=results/w16b_$S/out; mkdir -p "$OUT" "$W/tmp_$S"
BASE=$DIR/base.fbin; [ -f data/w16b/${S}_base.fbin ] && BASE=data/w16b/${S}_base.fbin
for k in ${KS//,/ }; do [ -f "$DIR/rknn_gt_test_k$k.bin" ] || { echo "missing truth k=$k"; exit 2; }; done
BF=(--base $BASE --extra $ARCIN/extra_arc_kref100_dec.bin --name arc_kref100_dec --threads $THREADS --tmp $W/tmp_$S --index_cache $W/arcidx_$S.idx --filters c2m48
    --code $ARCIN/code --M 16 --efC 200 --fixed 0 --targets 0.9,0.95,0.98,0.99 --pdc "data/cache/rd_${SHORT}_pdc{kpd}_W64" --slkpd 100 --slp 64 --slkey 2
    --slcfg "$CFG" --query $DIR/query_test.fbin --gt "$DIR/rknn_gt_test_k{k}.bin" --ks $KS --fast_tail 1)
export OMP_NUM_THREADS=$THREADS
if [ ! -f "$OUT/arc_build_$S.json" ] || [ ! -f "$W/arcidx_$S.idx" ]; then
  echo "$(date -Is) build $S"; "$W/build/arc_search" "${BF[@]}" --build_only 1 --out "$OUT/arc_build_$S.json" > "$OUT/arc_build_$S.log" 2>&1 || { tail -5 "$OUT/arc_build_$S.log"; exit 1; }
fi
echo "$(date -Is) count $S"
"$W/build/arc_search" "${BF[@]}" --count_only 1 --count_threads $THREADS --out "$OUT/arc_count_$S.json" > "$OUT/arc_count_$S.log" 2>&1 || { tail -5 "$OUT/arc_count_$S.log"; exit 1; }
grep -q "graph loaded from $W/arcidx_$S.idx" "$OUT/arc_count_$S.log" || { echo "graph cache not loaded in the counting run"; exit 4; }
echo "$(date -Is) done $S: $(tail -1 "$OUT/arc_count_$S.log")"
