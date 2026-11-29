"""One ARC configuration per recall target for all tuned k (readout, no run).

Input: results/<job>/out/arc_count_<set>_arc_kref100_dec.json (counting pass of the s1 / p21 jobs on the tuning queries, cluster
graphs, compact tier): explore[k][key]["64"] with r (macro recall) and ndc (mean distance computations) for the 252
configurations of E, L, patience and queue key.
Per set and target: "tuned per k" = the fewest distance computations among the configurations that reach the target at that k;
"one configuration" = among those that reach the target at all of k = 10, 50, 100, 256, the one with the smallest geometric mean
of ndc / tuned-per-k. Cells of the table: that ratio at each k.
  python rankdomain/w19_onecfg.py   -> rankdomain/out/w19/onecfg.md, .csv
"""
import csv, glob, json, math, os, statistics as st

JOBS = {"SIFT": "s1_sift", "GIST": "s1_gistm", "T2I": "s1_t2i", "Msong": "p21_msong", "DBpedia": "p21_dbpedia", "MSMARCO": "s1_msmarco"}
KS = ["10", "50", "100", "256"]; TS = [0.9, 0.95, 0.98, 0.99]
OUT = "rankdomain/out/w19"

rows, allr, permax = [], [], {}
for name, job in JOBS.items():
    f = glob.glob(f"results/{job}/out/arc_count_*_arc_kref100_dec.json"); assert len(f) == 1, f
    ex = json.load(open(f[0]))["explore"]
    tab = {k: {key: (v["64"]["r"], v["64"]["ndc"]) for key, v in ex[k].items() if "64" in v} for k in KS}
    keys = set.intersection(*(set(tab[k]) for k in KS)); assert len(keys) == 252, len(keys)
    for t in TS:
        best = {k: min(n for r, n in tab[k].values() if r >= t) for k in KS}
        ok = [c for c in keys if all(tab[k][c][0] >= t for k in KS)]; assert ok, (name, t)
        c = min(ok, key=lambda c: sum(math.log(tab[k][c][1] / best[k]) for k in KS))
        rat = [tab[k][c][1] / best[k] for k in KS]
        allr += rat; permax[name] = max(permax.get(name, 0.0), max(rat))
        rows.append([name, t, len(ok), c.split(":")[2]] + [round(tab[k][c][1]) for k in KS] + [round(x, 3) for x in rat])

os.makedirs(OUT, exist_ok=True)
head = ["set", "target", "n_reach_all_k", "config"] + [f"ndc_k{k}" for k in KS] + [f"ratio_k{k}" for k in KS]
with open(f"{OUT}/onecfg.csv", "w", newline="") as h:
    w = csv.writer(h); w.writerow(head); w.writerows(rows)
with open(f"{OUT}/onecfg.md", "w") as h:
    h.write("One ARC configuration per recall target for all tuned k: distance computations relative to tuning per k "
            "(tuning queries, compact tier; rankdomain/w19_onecfg.py)\n\n")
    h.write("| set | target | configs reaching all k | configuration | k = 10 | k = 50 | k = 100 | k = 256 |\n|---|---|---|---|---|---|---|---|\n")
    for r in rows:
        h.write(f"| {r[0]} | {r[1]} | {r[2]} of 252 | {r[3]} | " + " | ".join(f"{x:.2f}" for x in r[8:]) + " |\n")
    h.write(f"\nMedian ratio over the {len(allr)} cells: {st.median(allr):.3f}; cells at most 1.05: {sum(x <= 1.05 for x in allr)}.\n")
    h.write("Largest ratio per set: " + ", ".join(f"{k} {v:.2f}" for k, v in permax.items()) + ".\n")
print(open(f"{OUT}/onecfg.md").read())
