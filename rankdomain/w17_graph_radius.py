"""Radius similarity of graph neighbours in the cached simulator graphs (readout).

Question: does the arc make graph neighbours more similar in radius, and does the bottom-layer degree differ between the arms?
Input: data/cache/sim_<set>_<arm>_kref256_M16.npz (adj0 = bottom-layer links, ee = R^2 - r^2 with the decoded r at k_ref 256).
Output: rankdomain/out/w17/graph_radius.md. Run from the repo root: python rankdomain/w17_graph_radius.py
"""
import os
import numpy as np

SETS = ["sift", "gist", "msmarco_holdout", "msong_holdout2", "t2i_holdout2", "dbpedia_holdout"]
ARMS = ["raw", "plain", "arc"]


def stats(path):
    z = np.load(path)
    adj, ee, R = z["adj0"], z["ee"], float(z["R"])
    r = np.sqrt(np.maximum(R * R - ee, 0.0))
    n = len(r)
    q = np.argsort(np.argsort(r)) / (n - 1)  # radius quantile
    valid = adj >= 0
    qa = np.where(valid, q[np.clip(adj, 0, n - 1)], np.nan)
    top1 = q >= 0.99
    v1 = valid[top1]
    return {
        "degree": valid.sum(1).mean(),
        "top10": np.mean((qa[top1] >= 0.90)[v1]),  # neighbours of the top-1 % points that are in the top 10 %
        "top1": np.mean((qa[top1] >= 0.99)[v1]),
        "dq": np.nanmean(np.abs(qa - q[:, None])),  # mean quantile difference along an edge (random pairs: 1/3)
    }


rows = []
for ds in SETS:
    for arm in ARMS:
        p = f"data/cache/sim_{ds}_{arm}_kref256_M16.npz"
        if os.path.exists(p):
            s = stats(p)
            rows.append(f"| {ds} | {arm} | {s['degree']:.1f} | {s['top10']:.3f} | {s['top1']:.3f} | {s['dq']:.3f} |")

os.makedirs("rankdomain/out/w17", exist_ok=True)
head = (
    "# Radius similarity of graph neighbours (rankdomain/w17_graph_radius.py)\n\n"
    "Simulator graphs (M 16, k_ref 256, code c2m48:64:drop), bottom layer. Arms raw = graph over the original points, plain = plain lift,\n"
    "arc = arc lift; only the arms cached locally. top-10 % / top-1 %: share of the graph neighbours of the points in the top 1 % of the\n"
    "radius that are themselves in the top 10 % / 1 %. dq: mean difference of the radius quantile along an edge (random pairs: 0.333).\n\n"
    "| set | arm | mean degree | nb in top-10 % | nb in top-1 % | dq |\n|---|---|---|---|---|---|\n"
)
with open("rankdomain/out/w17/graph_radius.md", "w", encoding="utf-8", newline="\n") as f:
    f.write(head + "\n".join(rows) + "\n")
print(head + "\n".join(rows))
