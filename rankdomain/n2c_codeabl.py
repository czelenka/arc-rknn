# End-to-end cost of the k-distance code: the same configurations of the compact tier timed with the
# 78 B code (arm "code") and with the exact r_k column in its place (arm "col", no decode), from the jobs n2c2_<set>
# (rankdomain/jobs/n2c_decode.sh). No new run. Per set and k, over the cells timed in both
# arms: recall (macro), precision (macro over the queries with a returned answer, from the per-query records of the counted
# cells), distance computations and time. The col arm reads the radius from a separate float64 array and applies no ratio gate,
# so its time is not that of an index with 1,024 B of floats per row; the count and the recall are the comparison.
#   python rankdomain/n2c_codeabl.py  -> rankdomain/out/n2c_codeabl.md
import csv, glob, json, statistics as st, struct, pathlib

JOBS = [("SIFT", "n2c2_sift"), ("T2I", "n2c2_t2i"), ("MSMARCO", "n2c2_msmarco"), ("SIFT, k_max 500", "n2c2_sift500")]
norm = lambda key: key.replace(":c2m48k500", "").replace(":c2m48", "")
med = st.median


def arm(job, a):
    f = glob.glob(f"results/{job}/out/arc_cpp_*_dec_{a}.json")[0]
    J = json.load(open(f))
    base = f[:-len(".json")]
    cells = list(csv.DictReader(open(base + "_cells.csv")))
    cid = {(int(c["k"]), norm(c["key"])): int(c["cell"]) for c in cells}
    prec = {}                                  # cell -> (sum of precision, queries with a returned answer)
    raw = open(base + "_pqc.bin", "rb").read()
    for off in range(0, len(raw), 48):         # u32 cell, u32 q, f32 recall, f32 precision, 7 x u32, f32 ms
        c, q, rec, pr = struct.unpack_from("<IIff", raw, off)
        if pr >= 0:
            s = prec.setdefault(c, [0.0, 0]); s[0] += pr; s[1] += 1
    runs = {}
    for k, d in J["runs"].items():
        for key, v in d.items():
            r = next(iter(v.values()))
            c = cid.get((int(k), norm(key)))
            p = prec[c][0] / prec[c][1] if c in prec else float("nan")
            runs[(int(k), norm(key))] = (r["macro_recall"], p, r["ndc"], r["ms_mean"])
    return runs


L = ["# End-to-end cost of the k-distance code: the same configurations with the code and with exact radii", "",
     "Source `rankdomain/n2c_codeabl.py`, results of the jobs n2c2_<set> (2026-10-18). Compact tier (k_ref 100, W 64), the cells of",
     "Stage 1 timed in both arms in one job. code = 78 B code (82 B at k_max 500); exact = the exact r_k column in its place.",
     "Medians over the cells timed in both arms; recall and precision are macro averages on the test half. The time of the exact",
     "arm is that of a lookup in a separate array, not of an index that stores 1,024 B of floats per point.", "",
     "| set | k | cells | recall code | recall exact | difference (median, max) | highest recall code | highest recall exact | precision code | precision exact | distance computations code / exact | time code / exact |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for name, job in JOBS:
    C, X = arm(job, "code"), arm(job, "col")
    for k in sorted({k for k, _ in C}):
        com = sorted(x for x in set(C) & set(X) if x[0] == k)
        if not com: continue
        d = [X[x][0] - C[x][0] for x in com]
        L.append(f"| {name} | {k} | {len(com)} | {med([C[x][0] for x in com]):.4f} | {med([X[x][0] for x in com]):.4f} | {med(d):.4f}, {max(d):.4f} | "
                 f"{max(C[x][0] for x in com):.4f} | {max(X[x][0] for x in com):.4f} | {med([C[x][1] for x in com]):.4f} | {med([X[x][1] for x in com]):.4f} | "
                 f"{med([C[x][2] / X[x][2] for x in com]):.3f} | {med([C[x][3] / X[x][3] for x in com]):.2f} |")
# The cost at equal recall, with the rule of the paper (the cheapest configuration that reaches the target in its arm)
L += ["", "## Fewest distance computations that reach a recall target, code / exact", "",
      "Per arm the configuration with the fewest distance computations among those that reach the target (macro recall, test half);",
      "ratio code / exact of these counts. 14 to 20 configurations per set and k, so a ratio away from 1 is one step of this grid:",
      "the configuration that reaches the target with exact radii misses it with the code.", "",
      "| set | k | 0.9 | 0.95 | 0.98 | 0.99 |", "|---|---|---|---|---|---|"]
R = []
for name, job in JOBS:
    C, X = arm(job, "code"), arm(job, "col")
    com = set(C) & set(X)
    for k in sorted({k for k, _ in com}):
        row = []
        for t in (0.9, 0.95, 0.98, 0.99):
            c = [C[x][2] for x in com if x[0] == k and C[x][0] >= t]; e = [X[x][2] for x in com if x[0] == k and X[x][0] >= t]
            if c and e: R.append(min(c) / min(e)); row.append(f"{R[-1]:.3f} ({min(c):.0f} / {min(e):.0f})")
            else: row.append("-")
        L.append(f"| {name} | {k} | " + " | ".join(row) + " |")
L += ["", f"{len(R)} combinations: within 1 % of 1 in {sum(abs(r - 1) <= 0.01 for r in R)}, above 1.01 in {sum(r > 1.01 for r in R)} "
      f"(largest {max(R):.2f}), below 0.99 in {sum(r < 0.99 for r in R)} (smallest {min(R):.2f})."]
out = pathlib.Path("rankdomain/out/n2c_codeabl.md")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L)); print("wrote", out)
