# The steps of ln r_k on the head's lattice for k = 1 .. 16, per data set. Local, CPU.
# The head of the code stores g_k = ceil(ln r_k / u), u = eta / m of the point's class (codepack.head_encode), from k = 8 on as
# one byte per increment g_{k+1} - g_k. This script measures the same increments also below k = 8 and puts them next to the
# model of a locally uniform density in dimension m: the volumes V_k ~ r_k^m of the k nearest neighbours follow a Poisson
# process, so m ln(r_{k+1} / r_k) is exponential with mean 1 / k and the increment in lattice steps is exponential with mean
# 1 / (eta k) = 200 / k (eta = 0.005): median 139 / k, 99th percentile 921 / k, share above 255 exp(-1.275 k), entropy of the
# rounded value about log2(e 200 / k) = 9.09 - log2 k bits.
#   python rankdomain/lowk_steps.py [set ...]   -> rankdomain/out/lowk/steps.md, steps.csv   (sets: the six 1M sets by default)
# Radii as the encoders see them (codepack.floored: duplicates get the floor 1e-3 median r_1); points whose r_k sits on the floor
# are counted separately, and the mean leaves them out, since their increment is the distance to the floor and not a step.
import sys, os, numpy as np
sys.path.insert(0, "rankdomain")
from codepack import base_table, floored

SETS = {"sift": "SIFT", "gist": "GIST", "t2i_holdout2": "T2I", "msmarco_holdout": "MSMARCO", "msong_holdout2": "Msong", "dbpedia_holdout": "DBpedia"}
CODE, KMAX, OUT = "c2m48", 16, "rankdomain/out/lowk"
os.makedirs(OUT, exist_ok=True)
sets = sys.argv[1:] or list(SETS)
rows, summ = [], []
for ds in sets:
    z = np.load(f"data/cache/code_{ds}.npz"); eta = float(z[f"{CODE}_eta"]); mq = z["cen"][z["cls"]]; u = eta / mq
    Tn, fl = floored(base_table(ds)); Tn = np.asarray(Tn[:, :KMAX + 1], np.float64); n = len(Tn)
    g = np.ceil(np.log(Tn) / u[:, None] - 1e-9).astype(np.int64)   # as head_encode
    assert np.array_equal(g[:, 7], z[f"{CODE}_head64"][:, 0]), "g_8 differs from the stored head"
    S = np.diff(g, axis=1)                                          # S[:, k - 1]: increment from r_k to r_{k+1}
    H = []
    for k in range(1, KMAX + 1):
        s = S[:, k - 1]; onfl = Tn[:, k - 1] <= fl; v = s[~onfl]
        c = np.bincount(np.minimum(s, 1 << 16)); p = c[c > 0] / n; ent = float(-(p * np.log2(p)).sum()); H.append(ent)
        rows.append(dict(set=SETS.get(ds, ds), k=k, model_mean=1 / (eta * k), mean=float(v.mean()), median=float(np.median(s)), p99=float(np.percentile(s, 99)),
                         over255=float((s > 255).mean()), model_over255=float(np.exp(-255 * eta * k)), over65535=float((s > 65535).mean()),
                         on_floor=float(onfl.mean()), entropy_bits=ent, model_bits=float(np.log2(np.e / (eta * k)))))
    low = S[:, :7]; off8 = g[:, 7:8] - g[:, :7]                     # offsets of g_1 .. g_7 below g_8
    summ.append(dict(set=SETS.get(ds, ds), n=n, m_med=float(np.median(mq)), floor_r1=float((Tn[:, 0] <= fl).mean()),
                     any_over255=float((low > 255).any(1).mean()), any_over65535=float((off8 > 65534).any(1).mean()),
                     ent_bytes=sum(H[:7]) / 8, model_bytes=sum(np.log2(np.e / (eta * k)) for k in range(1, 8)) / 8,
                     over255_k8=float((S[:, 7] > 255).mean()), over255_k8_16=float((S[:, 7:] > 255).any(1).mean())))
    print(f"{ds}: n {n}, floor {fl:.4g}, on the floor at k=1 {summ[-1]['floor_r1']:.4f}", flush=True)

import csv
with open(f"{OUT}/steps.csv", "w", newline="") as f:
    w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
L = ["# Steps of ln r_k on the head's lattice, k = 1 .. 16 (rankdomain/lowk_steps.py)", "",
     "Increment from r_k to r_{k+1} in lattice steps u = eta / m (eta = 0.005), over all base points. Model: exponential with mean 200 / k.",
     "One byte holds an increment up to 255.", "",
     "## Share of increments above 255 (not storable in one byte)", "",
     "| k | model | " + " | ".join(s["set"] for s in summ) + " |", "|---|---|" + "---|" * len(summ)]
for k in range(1, KMAX + 1):
    r = [x for x in rows if x["k"] == k]; L.append(f"| {k} | {r[0]['model_over255']:.2%} | " + " | ".join(f"{x['over255']:.2%}" for x in r) + " |")
L += ["", "## Median increment (99th percentile in brackets)", "", "| k | model | " + " | ".join(s["set"] for s in summ) + " |", "|---|---|" + "---|" * len(summ)]
for k in range(1, KMAX + 1):
    r = [x for x in rows if x["k"] == k]
    L.append(f"| {k} | {139 / k:.0f} ({921 / k:.0f}) | " + " | ".join(f"{x['median']:.0f} ({x['p99']:.0f})" for x in r) + " |")
L += ["", "## Mean increment (points on the radius floor left out) and entropy of the increment in bits", "",
      "| k | model | " + " | ".join(s["set"] for s in summ) + " |", "|---|---|" + "---|" * len(summ)]
for k in range(1, KMAX + 1):
    r = [x for x in rows if x["k"] == k]
    L.append(f"| {k} | {r[0]['model_mean']:.0f}, {r[0]['model_bits']:.1f} b | " + " | ".join(f"{x['mean']:.0f}, {x['entropy_bits']:.1f} b" for x in r) + " |")
L += ["", "## The first seven radii (increments k = 1 .. 7 below g_8)", "",
      "| set | n | median m | r_1 on the floor | a point has an increment above 255 | entropy of the seven increments (bytes) | model (bytes) | "
      "an offset to g_8 above 65534 | increment 8 above 255 | any of 8 .. 16 above 255 |", "|---|---|---|---|---|---|---|---|---|---|"]
for s in summ:
    L.append(f"| {s['set']} | {s['n']} | {s['m_med']:.1f} | {s['floor_r1']:.2%} | {s['any_over255']:.1%} | {s['ent_bytes']:.2f} | {s['model_bytes']:.2f} | "
             f"{s['any_over65535']:.3%} | {s['over255_k8']:.3%} | {s['over255_k8_16']:.3%} |")
open(f"{OUT}/steps.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L))
