# Readout of rankdomain/jobs/m1_upstream.sh. Per HRNN cell the time of binary a (the code of
# the paper's runs) and b (upstream 7145a98 with our patches), each REPS times in one job on one node.
#   python rankdomain/m1_readout.py results/m1_<set>/out [--group s1]        -> markdown on stdout
# ms of a run = fastest pass (lowest ms_mean; HRNN_STAT=median: median over the passes), warm-up row of every pass dropped (as stage1_table.load_hrnn).
# ratio of a cell = geometric mean over the repetitions of ms_b / ms_a; repeat spread = ms of the last over the first repetition.
# Pass rule: median ratio within 0.95 to 1.05, no cell outside 0.90 to 1.10, answers of a and b identical.
import sys, re, csv, glob, math, pathlib, argparse, os, statistics as st
HSTAT = st.median if os.environ.get("HRNN_STAT") == "median" else min   # fastest pass for HRNN as for Arc; HRNN_STAT=median: median over the passes

ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--group", default="s1"); a = ap.parse_args()
D = pathlib.Path(a.out) / a.group / "cells"
ANS = ["macro_recall", "micro_recall", "macro_precision", "returned"]
NAME = re.compile(r"hrnn_K(\d+)_k(\d+)_ef(\d+)_th(\d+)_m(\d+)_([ab])(\d+)\.csv$")

runs = {}   # (K, k, ef, th, m) -> {(v, rep): (ms, answers)}
for f in sorted(glob.glob(str(D / "hrnn_K*.csv"))):
    m = NAME.search(f)
    if not m: continue
    rows = list(csv.DictReader(open(f)))
    cell = rows[1::2]   # per pass: warm-up row, then the cell
    if not cell: continue
    ms = HSTAT(float(r["ms_mean"]) for r in cell)
    ans = tuple(cell[0][c] for c in ANS)
    runs.setdefault(tuple(int(x) for x in m.groups()[:5]), {})[m[6], int(m[7])] = (ms, ans)

rows, bad_ans, incomplete = [], [], 0
for key, r in sorted(runs.items()):
    reps = sorted({rep for _, rep in r})
    pairs = [rep for rep in reps if ("a", rep) in r and ("b", rep) in r]
    if not pairs: incomplete += 1; continue
    ratio = math.exp(sum(math.log(r["b", p][0] / r["a", p][0]) for p in pairs) / len(pairs))
    spread = {v: r[v, pairs[-1]][0] / r[v, pairs[0]][0] for v in "ab"} if len(pairs) > 1 else {}
    if len({r[v, p][1] for v in "ab" for p in pairs}) != 1: bad_ans.append(key)
    rows.append(dict(key=key, a=st.mean(r["a", p][0] for p in pairs), b=st.mean(r["b", p][0] for p in pairs), ratio=ratio, spread=spread,
                     recall=r["a", pairs[0]][1][0], n=len(pairs)))


def summary(sel, label):
    if not sel: return
    q = [x["ratio"] for x in sel]
    line = (f"| {label} | {len(sel)} | {st.median(q):.3f} | {min(q):.3f} | {max(q):.3f} | {sum(0.95 <= x <= 1.05 for x in q)} | "
            f"{sum(not 0.90 <= x <= 1.10 for x in q)} |")
    for v in "ab":
        s = [x["spread"][v] for x in sel if x["spread"]]
        line += f" {st.median(s):.3f} ({min(s):.3f} .. {max(s):.3f}) |" if s else " n/a |"
    print(line)


print(f"# HRNN upstream (b) against the code of the paper's runs (a), {a.out}\n")
if not rows: print("no complete cell"); sys.exit(1)
print("| cells | n | median b / a | min | max | within 0.95-1.05 | outside 0.90-1.10 | repeat a (last / first) | repeat b |")
print("|---|---|---|---|---|---|---|---|---|")
summary(rows, "all")
for K in sorted({x["key"][0] for x in rows}): summary([x for x in rows if x["key"][0] == K], f"K = {K}")
q = [x["ratio"] for x in rows]; out = sum(not 0.90 <= x <= 1.10 for x in q)
sa = [x["spread"]["a"] for x in rows if x["spread"]]; noisy = sum(not 0.90 <= x <= 1.10 for x in sa)
ok = 0.95 <= st.median(q) <= 1.05 and out == 0 and not bad_ans
print(f"\nanswers (recall, precision, returned) identical in a and b: {len(rows) - len(bad_ans)} of {len(rows)} cells"
      + (f"; DIFFERENT in {bad_ans[:5]}" if bad_ans else ""))
print(f"cells without a complete pair: {incomplete}; cells whose repeat of a is itself outside 0.90-1.10: {noisy}")
print(f"\nverdict: {'PASS' if ok else 'FAIL'} (median {st.median(q):.3f}, {out} cells outside 0.90-1.10)"
      + (" -- the repeat of a is outside the band in some cells, so the cell bound is not decided by this run" if noisy and not ok else ""))
print("\n| K | k | ef | theta | m | recall | ms a | ms b | b / a | repeat a | repeat b |\n|---|---|---|---|---|---|---|---|---|---|---|")
for x in sorted(rows, key=lambda x: -abs(math.log(x["ratio"]))):
    s = x["spread"]
    print("| " + " | ".join(map(str, x["key"])) + f" | {float(x['recall']):.4f} | {x['a']:.4f} | {x['b']:.4f} | {x['ratio']:.3f} | "
          + (f"{s['a']:.3f} | {s['b']:.3f} |" if s else "n/a | n/a |"))
