#!/usr/bin/env bash
# The untuned-k steps of one or more sets in sequence (Git Bash on Windows, repo root as cwd; at most 6 threads at a time):
# truth at k 20, 30, 75 on the CPU (w16_truth.py), arc_export.py (as n2f_decode.sh), then w16_run.sh in WSL (graph build, counting run).
#   bash rankdomain/w16_queue.sh gist msmarco t2i msong dbpedia        log: data/w16b/queue.log
set -uo pipefail
PY=rskip/.venv/Scripts/python.exe; export PYTHONIOENCODING=utf-8 W16_THREADS=6 OMP_NUM_THREADS=6 MKL_NUM_THREADS=6
mkdir -p data/w16b; LOG=data/w16b/queue.log
for S in "$@"; do
  case $S in sift) DS=sift;; gist) DS=gist;; msmarco) DS=msmarco_holdout;; t2i) DS=t2i_holdout2;; msong) DS=msong_holdout2;; dbpedia) DS=dbpedia_holdout;; esac
  echo "$(date -Is) $S truth" >> $LOG
  $PY -I rankdomain/w16_truth.py $S > data/w16b/truth_$S.log 2>&1 || { echo "$(date -Is) $S truth FAILED" >> $LOG; continue; }
  tail -4 data/w16b/truth_$S.log >> $LOG
  if [ ! -f data/w16b/arcin_$DS/extra_arc_kref100_dec.bin ]; then
    echo "$(date -Is) $S export" >> $LOG
    KREF=100 DEC=c2m48 OMP_NUM_THREADS=1 $PY rankdomain/arc_export.py $DS 10,50,100,256 data/w16b/arcin_$DS --fmt P1 --kh 64 --kref 100 --drop > data/w16b/export_$S.log 2>&1 \
      || { echo "$(date -Is) $S export FAILED" >> $LOG; continue; }
  fi
  CFG=$($PY rankdomain/w16_untuned.py cfg $S | tr -d '\r')
  echo "$(date -Is) $S run ($CFG)" >> $LOG
  wsl -d Ubuntu -- bash -lc "cd /path/to/arc-rknn && sed 's/\r\$//' rankdomain/w16_run.sh > ~/agw16b/w16_run.sh && bash ~/agw16b/w16_run.sh $S $CFG" 2>&1 | tr -d '\0' >> $LOG
  echo "$(date -Is) $S finished" >> $LOG
done
echo "$(date -Is) queue done" >> $LOG
