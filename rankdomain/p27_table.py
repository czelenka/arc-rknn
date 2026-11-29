# Build-to-build variance: SIFT compact tier (k_ref 100) re-timed with the Stage-1 cells on three arc graphs (seed 1 = the Stage-1
# graph, seeds 2 and 3 new builds) in one job on one node (results/p27_sift/out/s<seed>). Per cell (k in {10, 50, 100, 256} x
# targets 0.9-0.99): the fastest timed cell reaching the target on each graph; the arc time relative to seed 1 on the same node; the
# Stage-1 speed ratio (HRNN reference / arc, rankdomain/out/stage1_s1_sift.csv) scaled by arc(seed 1) / arc(seed s).
#   python rankdomain/p27_table.py  -> rankdomain/out/p27_sift.md
import json, csv, pathlib, statistics, sys
SET = sys.argv[1] if len(sys.argv) > 1 else "sift"   # sift or gist; Stage-1 csv per set below
FT = len(sys.argv) > 2 and sys.argv[2] == "f"   # f: job p27f_<set> (table decode); base ratio = the table-decode ratio against HRNN's matched index (dp6) of n2f_<set>@s1 (n2f_bootstrap.csv)
S1CSV = {"sift": "stage1_s1_sift.csv", "gist": "stage1_s1_gistm.csv"}[SET]
R = pathlib.Path(f"results/p27{'f' if FT else ''}_{SET}/out"); KS, TS = (10, 50, 100, 256), (0.9, 0.95, 0.98, 0.99)
def best(s):
    js = json.load(open(next((R / f"s{s}").glob("arc_cpp_*_arc_kref100_dec.json"))))
    out = {}
    for k, per in js["runs"].items():
        for key, mm in per.items():
            for g, o in mm.items():
                for t in TS:
                    if o["macro_recall"] >= t and (int(k), t) not in out or o["macro_recall"] >= t and o["ms_mean"] < out[(int(k), t)][0]:
                        out[(int(k), t)] = (o["ms_mean"], o["macro_recall"], f"{key.split(':', 2)[-1]} g{g}")
    return out
B = {s: best(s) for s in (1, 2, 3)}
S1 = {(int(r["k"]), float(r["target"])): float(r["ratio"]) for r in csv.DictReader(open(f"rankdomain/out/{S1CSV}")) if r["kref"] == "100" and r["ratio"] not in ("", "nan")}
if FT:
    S1 = {(int(r["k"]), float(r["target"])): float(r["ratio"]) for r in csv.DictReader(open("rankdomain/out/n2f_bootstrap.csv"))
          if r["job"] == f"n2f_{SET}@s1" and r["variant"] == "ft" and r["reference"] == "dp6" and r["ratio"] not in ("", "nan")}
L = [f"# P2.7 {SET.upper()} build-to-build variance (compact tier, k_ref 100, Stage-1 cells, one node)", "",
     "| k | target | arc ms seed 1 | seed 2 / seed 1 | seed 3 / seed 1 | Stage-1 ratio | ratio seed 2 | ratio seed 3 |", "|---|---|---|---|---|---|---|---|"]
rel, lo = [], []
for k in KS:
    for t in TS:
        a = [B[s].get((k, t)) for s in (1, 2, 3)]; r1 = S1.get((k, t))
        if not a[0]: L.append(f"| {k} | {t} | - | | | {r1} | | |"); continue
        q = [x[0] / a[0][0] if x else None for x in a[1:]]
        rr = [r1 * a[0][0] / x[0] if (x and r1) else None for x in a[1:]]
        rel += [v for v in q if v]; lo += [v for v in [r1] + rr if v]
        f = lambda v: "-" if v is None else f"{v:.3f}"
        L.append(f"| {k} | {t} | {a[0][0]:.3f} | {f(q[0])} | {f(q[1])} | {f(r1)} | {f(rr[0])} | {f(rr[1])} |")
L += ["", f"arc time seed s / seed 1 over the cells: min {min(rel):.3f}, median {statistics.median(rel):.3f}, max {max(rel):.3f}; "
      f"speed ratios over all graphs: min {min(lo):.3f}, cells below 1.0: {sum(v < 1 for v in lo)} of {len(lo)}"]
open(f"rankdomain/out/p27{'f' if FT else ''}_{SET}.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
