#!/usr/bin/env bash
# Cluster smoke run: the same-node driver (rankdomain/same_node_job.sh) end to end on a
# 200-query SIFT directory, k in {10, 256}, one arc graph (k_ref 256), small grids, one HRNN pass and one arc round; then every counting
# command once more with one thread (outputs under out/det) and a file-by-file comparison with the 32-thread records.
# Exercised: binaries built on the node, export byte check and --selfcheck (decode equality), index cache (build_only, then count and
# timed stage reload it), served HRNN at K < 500, per-query records and dumps, counting determinism (det/compare.txt: every line "same").
# Inputs: data/hrnn/sift-128-euclidean-smoke/ from rankdomain/jobs/p09_smoke_prep.py, plus symlinks made here to the 1M base
# and the K = 50 / 256 HRNN indexes of sift-128-euclidean; code, lists and kNN table of sift as for the s1 jobs.
# Launch: rc run cluster --name p09_smoke --time 01:30:00 --cpus 32 --mem 96000 --env OMP_NUM_THREADS=32 -- bash rankdomain/jobs/p09_smoke.sh
set -euo pipefail
SM=data/hrnn/sift-128-euclidean-smoke; SRC=data/hrnn/sift-128-euclidean
for f in base.fbin hrnn_K50.idx hrnn_K256.idx; do [ -e $SM/$f ] || ln -s "$PWD/$SRC/$f" $SM/$f; done
ls -laL $SM
export QSPLIT=both HRNN_K=${HRNN_K:-50,256} HRNN_SERVE=1 HRNN_GRID=${HRNN_GRID:-"ef=50,100;theta=50,256;m=5,20"} HRNN_SELECT=2 SELECT=2
export KREF=${KREF:-256} KS=10,256 KS_TIMED=10,256 ROUNDS=1 PASSES=1 SLE=${SLE:-8,16} SLL=${SLL:-3} PATIENCE=${PATIENCE:-0,16,64} W=${W:-32} KPD=256 TIER=compact
export QUIET_WAIT=${QUIET_WAIT:-30}
bash rankdomain/same_node_job.sh sift-128-euclidean-smoke

OUT=${RC_RUN_DIR:-rankdomain}/out; DET=$OUT/det; rm -rf "$DET"; mkdir -p "$DET"
echo "== determinism: counting commands again with one thread"
grep -E "/(hrnn_count_K[0-9]+_k[0-9]+|arc_count_sift_arc_kref[0-9]+_dec)\.log: " "$OUT/exit_codes.txt" | sed -E 's/^exit [0-9]+ [^ ]+ [^ ]+\.log: //' > "$DET/cmds.txt"
while IFS= read -r cmd; do
  c=$(echo "$cmd" | sed -E "s/--threads [0-9]+/--threads 1/; s/--count_threads [0-9]+/--count_threads 1/; s#$OUT/#$DET/#g")
  echo "+ $c"; bash -c "$c" > /dev/null 2> "$DET/stderr.txt" || { echo "det run failed: $c"; tail -5 "$DET/stderr.txt"; exit 4; }
done < "$DET/cmds.txt"
( cd "$OUT" && find . -path ./det -prune -o -type f \( -name 'hrnn_count_K*' -o -name 'hrnn_res_K*' -o -name 'arc_count_sift_*' \) ! -name '*.log' -print | sort \
  | while read -r f; do g="det/$f"; if [ ! -e "$g" ]; then echo "MISSING $f"; elif cmp -s "$f" "$g"; then echo "same $f"; else echo "DIFF $f"; fi; done ) | tee "$DET/compare.txt"
python - "$OUT" <<'EOF'
import json, sys, glob, os
out = sys.argv[1]
for f in sorted(glob.glob(f"{out}/arc_count_sift_*.json")):
    g = f"{out}/det/{os.path.basename(f)}"
    if not os.path.exists(g): print("MISSING", g); continue
    a, b = json.load(open(f)), json.load(open(g))
    def walk(x, y, p=""):
        if isinstance(x, dict) and isinstance(y, dict):
            for k in sorted(set(x) | set(y)): walk(x.get(k), y.get(k), f"{p}/{k}")
        elif isinstance(x, list) and isinstance(y, list) and len(x) == len(y):
            for i, (u, v) in enumerate(zip(x, y)): walk(u, v, f"{p}[{i}]")
        elif x != y: print(f"json field differs {os.path.basename(f)} {p}: {str(x)[:60]} vs {str(y)[:60]}")
    walk(a, b); print("json compared", os.path.basename(f))
EOF
echo "det summary: $(grep -c '^same' "$DET/compare.txt") same, $(grep -c '^DIFF' "$DET/compare.txt") differ, $(grep -c '^MISSING' "$DET/compare.txt") missing"
echo "p09 smoke done"
